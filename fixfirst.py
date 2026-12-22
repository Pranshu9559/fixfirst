r"""#The r before the opening quotes makes it a raw string, so backslashes are taken literally
FixFirst - find which files in a repo to fix first.

Usage:
    python fixfirst.py https://github.com/user/repo
    python fixfirst.py path\to\local\repo --top 15 --months 12
"""
import argparse
import os
import shutil
import sqlite3
import stat
import subprocess
import tempfile
from collections import defaultdict
from datetime import datetime, timedelta

import lizard
from pydriller import Repository

SKIP_DIRS = {"venv", "node_modules", ".git", "__pycache__", "build", "dist"}
WEIGHTS = {"max_ccn": 0.35, "changes": 0.35, "loc": 0.15, "authors": 0.15}


def clean(path):
    """Make Windows and Linux paths look the same so they can be matched."""
    return os.path.normpath(path).replace("\\", "/")


def get_repo(source):
    """Return (folder to analyse, temp folder to delete later or None)."""
    if os.path.isdir(source):
        return source, None
    temp = tempfile.mkdtemp(prefix="fixfirst_")
    print(f"Downloading {source} ...")
    subprocess.run(["git", "clone", "--quiet", source, temp], check=True)
    return temp, temp


def remove_folder(path):
    """Delete a folder, even the read-only files Git creates on Windows."""
    def fix_and_retry(func, p, _exc):
        os.chmod(p, stat.S_IWRITE)
        func(p)
    shutil.rmtree(path, onexc=fix_and_retry)


def read_history(repo, months):
    since = datetime.now() - timedelta(days=30 * months)
    changes = defaultdict(int)
    authors = defaultdict(set)
    for commit in Repository(repo, since=since).traverse_commits():
        for mod in commit.modified_files:
            path = mod.new_path or mod.old_path
            if path:
                changes[clean(path)] += 1
                authors[clean(path)].add(commit.author.email)
    return changes, authors


def measure_code(repo, changes, authors):
    files = {}
    for root, dirs, names in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in names:
            path = os.path.join(root, name)
            result = lizard.analyze_file(path)
            if not result.function_list:
                continue
            rel = clean(os.path.relpath(path, repo))
            files[rel] = {
                "max_ccn": max(f.cyclomatic_complexity for f in result.function_list),
                "loc": result.nloc,
                "changes": changes.get(rel, 0),
                "authors": len(authors.get(rel, ())),
            }
    return files


def rank01(values):
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    for pos, i in enumerate(order):
        ranks[i] = pos / max(len(values) - 1, 1)
    return ranks


def add_scores(files):
    names = list(files)
    ranks = {k: rank01([files[n][k] for n in names]) for k in WEIGHTS}
    for i, n in enumerate(names):
        files[n]["score"] = round(
            100 * sum(WEIGHTS[k] * ranks[k][i] for k in WEIGHTS), 1)


def save(files, source):
    con = sqlite3.connect("results.db")
    con.execute("""CREATE TABLE IF NOT EXISTS results (
        scan_date TEXT, repo TEXT, file TEXT,
        max_ccn INTEGER, loc INTEGER, changes INTEGER, authors INTEGER, score REAL)""")
    now = datetime.now().isoformat(timespec="seconds")
    con.executemany(
        "INSERT INTO results VALUES (?,?,?,?,?,?,?,?)",
        [(now, source, n, m["max_ccn"], m["loc"], m["changes"], m["authors"], m["score"])
         for n, m in files.items()])
    con.commit()
    con.close()


def main():
    parser = argparse.ArgumentParser(description="Find which files to fix first.")
    parser.add_argument("source", help="GitHub URL or path to a local repo")
    parser.add_argument("--top", type=int, default=10, help="rows to show")
    parser.add_argument("--months", type=int, default=24, help="history to read")
    args = parser.parse_args()

    repo, temp = get_repo(args.source)
    try:
        print("Reading git history ...")
        changes, authors = read_history(repo, args.months)
        print("Measuring code ...")
        files = measure_code(repo, changes, authors)
        if not files:
            print("No supported code files found.")
            return
        add_scores(files)
        save(files, args.source)

        ranked = sorted(files.items(), key=lambda kv: kv[1]["score"], reverse=True)
        print(f"\nScanned {len(files)} code files\n")
        print(f"{'Score':<6} {'CCN':<4} {'Lines':<6} {'Chg':<4} {'Auth':<5} File")
        for name, m in ranked[:args.top]:
            print(f"{m['score']:<6} {m['max_ccn']:<4} {m['loc']:<6} "
                  f"{m['changes']:<4} {m['authors']:<5} {name}")
    finally:
        if temp:
            remove_folder(temp)


if __name__ == "__main__":
    main()