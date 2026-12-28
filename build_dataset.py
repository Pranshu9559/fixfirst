"""
build_dataset.py - build the data for the ML experiment.

For each repo it travels back LABEL_MONTHS in time and, for every source file
that existed then, records:
  - what FixFirst could have measured at that moment (size, complexity,
    changes and authors in the 24 months before)
  - the answer we want to predict: did the file get a bug-fix commit in the
    months AFTER that moment? (1 = yes, 0 = no)

Run from the project folder:
    python build_dataset.py
Result: ml_data.csv
"""
import csv
import subprocess
from collections import defaultdict

import lizard

from bugfix_count import FIX_WORDS, NOISE_WORDS
from fixfirst import SKIP_DIRS, is_test_file

REPOS = ["click", "flask", "requests", "pytest", "werkzeug", "scrapy"]
LABEL_MONTHS = 12      # fixes in this window after the cutoff are the label
FEATURE_MONTHS = 24    # history measured before the cutoff
EXTRA_SKIP = {"docs", "doc", "examples", "example", "benchmarks", "bench"}
COLUMNS = ["repo", "file", "loc", "max_ccn", "changes", "authors", "past_fixes", "label"]


def git(repo, args):
    result = subprocess.run(["git", "-C", repo] + args, capture_output=True,
                            text=True, encoding="utf-8", errors="replace")
    return result.stdout


def is_strict_fix(subject):
    return bool(FIX_WORDS.search(subject)) and not NOISE_WORDS.search(subject)


def history_before_cutoff(repo):
    """Per file: changes, authors and bug-fix commits in the window BEFORE the cutoff."""
    since = f"--since={LABEL_MONTHS + FEATURE_MONTHS}.months.ago"
    until = f"--until={LABEL_MONTHS}.months.ago"
    out = git(repo, ["log", since, until, "--no-merges", "--name-only",
                     "--pretty=format:@@%ae|%s"])
    changes, authors, fixes = defaultdict(int), defaultdict(set), defaultdict(int)
    email, fix = "", False
    for line in out.splitlines():
        if line.startswith("@@"):
            email, _, subject = line[2:].partition("|")
            fix = is_strict_fix(subject)
        elif line.strip():
            path = line.strip()
            changes[path] += 1
            authors[path].add(email)
            if fix:
                fixes[path] += 1
    return changes, authors, fixes


def files_fixed_after_cutoff(repo):
    """Files touched by a bug-fix commit in the window AFTER the cutoff."""
    out = git(repo, ["log", f"--since={LABEL_MONTHS}.months.ago", "--no-merges",
                     "--name-only", "--pretty=format:@@%s"])
    touched, fix = set(), False
    for line in out.splitlines():
        if line.startswith("@@"):
            fix = is_strict_fix(line[2:])
        elif line.strip() and fix:
            touched.add(line.strip())
    return touched


def source_files_at(repo, commit):
    """Python source files (no tests, docs or examples) that existed at the commit."""
    names = git(repo, ["ls-tree", "-r", "--name-only", commit]).splitlines()
    keep = []
    for name in names:
        parts = name.split("/")
        if not name.endswith(".py"):
            continue
        if set(parts[:-1]) & (SKIP_DIRS | EXTRA_SKIP) or is_test_file(name):
            continue
        keep.append(name)
    return keep


def measure_at(repo, commit, name):
    """Size and complexity of one file as it was at the commit."""
    code = git(repo, ["show", f"{commit}:{name}"])
    info = lizard.analyze_file.analyze_source_code(name, code)
    if not info.function_list:
        return None
    return info.nloc, max(f.cyclomatic_complexity for f in info.function_list)


def build_repo(name):
    repo = f"repos/{name}"
    commit = git(repo, ["rev-list", "-1", f"--before={LABEL_MONTHS}.months.ago", "HEAD"]).strip()
    if not commit:
        print(f"{name}: no history that old, skipped")
        return []
    changes, authors, fixes = history_before_cutoff(repo)
    fixed_later = files_fixed_after_cutoff(repo)
    rows = []
    for path in source_files_at(repo, commit):
        measured = measure_at(repo, commit, path)
        if measured is None:
            continue
        loc, ccn = measured
        rows.append([name, path, loc, ccn, changes.get(path, 0), len(authors.get(path, ())),
                     fixes.get(path, 0), 1 if path in fixed_later else 0])
    return rows


def main():
    all_rows = []
    print(f"{'Repo':<10} {'Files':>6} {'Fixed later':>12} {'Rate':>6}")
    for name in REPOS:
        rows = build_repo(name)
        positives = sum(r[-1] for r in rows)
        rate = f"{100 * positives / len(rows):.0f}%" if rows else "-"
        print(f"{name:<10} {len(rows):>6} {positives:>12} {rate:>6}")
        all_rows += rows
    with open("ml_data.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(COLUMNS)
        writer.writerows(all_rows)
    total_pos = sum(r[-1] for r in all_rows)
    print(f"\nSaved {len(all_rows)} files to ml_data.csv ({total_pos} fixed later)")


if __name__ == "__main__":
    main()