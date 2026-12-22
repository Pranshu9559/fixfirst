import os
from collections import defaultdict
from datetime import datetime, timedelta
import lizard
from pydriller import Repository

REPO = r"repos\click"                         # repo to analyse
SINCE = datetime.now() - timedelta(days=730)  # last 2 years of history
SKIP_DIRS = {"venv", "node_modules", ".git", "__pycache__", "build", "dist"}

def clean(path):
    """Make Windows and Linux paths look the same so they can be matched."""
    return os.path.normpath(path).replace("\\", "/")

# 1. Git history: changes and authors per file
changes = defaultdict(int)
authors = defaultdict(set)
for commit in Repository(REPO, since=SINCE).traverse_commits():
    for mod in commit.modified_files:
        path = mod.new_path or mod.old_path
        if path:
            changes[clean(path)] += 1
            authors[clean(path)].add(commit.author.email)

# 2. Code measurements: only files that contain functions
files = {}
for root, dirs, names in os.walk(REPO):
    dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
    for name in names:
        path = os.path.join(root, name)
        result = lizard.analyze_file(path)
        if not result.function_list:
            continue                       # skips notes, configs, lock files
        rel = clean(os.path.relpath(path, REPO))
        files[rel] = {
            "max_ccn": max(f.cyclomatic_complexity for f in result.function_list),
            "loc": result.nloc,
            "changes": changes.get(rel, 0),
            "authors": len(authors.get(rel, ())),
        }

# 3. Turn each metric into a 0-1 rank so different scales can be mixed
def rank01(values):
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    for pos, i in enumerate(order):
        ranks[i] = pos / max(len(values) - 1, 1)
    return ranks

names = list(files)
WEIGHTS = {"max_ccn": 0.35, "changes": 0.35, "loc": 0.15, "authors": 0.15}
ranks = {k: rank01([files[n][k] for n in names]) for k in WEIGHTS}

for i, n in enumerate(names):
    files[n]["score"] = round(100 * sum(WEIGHTS[k] * ranks[k][i] for k in WEIGHTS), 1)

# 4. Print the riskiest files first
ranked = sorted(files.items(), key=lambda kv: kv[1]["score"], reverse=True)
print(f"Scanned {len(files)} code files\n")
print(f"{'Score':<6} {'CCN':<4} {'Lines':<6} {'Chg':<4} {'Auth':<5} File")
for n, m in ranked[:10]:
    print(f"{m['score']:<6} {m['max_ccn']:<4} {m['loc']:<6} {m['changes']:<4} {m['authors']:<5} {n}")

# 5. Save everything to a SQLite database
import sqlite3

con = sqlite3.connect("results.db")
con.execute("""CREATE TABLE IF NOT EXISTS results (
    scan_date TEXT, repo TEXT, file TEXT,
    max_ccn INTEGER, loc INTEGER, changes INTEGER, authors INTEGER, score REAL)""")

now = datetime.now().isoformat(timespec="seconds")
con.executemany(
    "INSERT INTO results VALUES (?,?,?,?,?,?,?,?)",
    [(now, REPO, n, m["max_ccn"], m["loc"], m["changes"], m["authors"], m["score"])
     for n, m in files.items()])
con.commit()

# Read it back to prove it was saved
print("\nSaved to results.db. Top 3 from the database:")
for row in con.execute(
        "SELECT file, score FROM results ORDER BY score DESC LIMIT 3"):
    print(row)
con.close()