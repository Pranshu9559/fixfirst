"""
evaluate_baseline.py - how well does the FixFirst formula predict bug fixes?

Reads ml_data.csv (made by build_dataset.py) and compares the formula with
simple one-measure rankings. The score used is AUC:
  0.5 = no better than a coin flip, 1.0 = perfect.
It means: pick one file that was fixed later and one that was not; AUC is the
chance that the method gave the fixed one the higher risk.

Run:
    python evaluate_baseline.py
"""
import csv
from collections import defaultdict

from fixfirst import WEIGHTS, rank01

METHODS = {
    "formula": None,                   # the FixFirst weighted mix, calculated below
    "lines": "loc",
    "complexity": "max_ccn",
    "changes": "changes",
    "authors": "authors",
    "past fixes": "past_fixes",
}


def auc(scores, labels):
    """Chance that a fixed-later file outranks a not-fixed file (ties count half)."""
    pos = [s for s, y in zip(scores, labels) if y == 1]
    neg = [s for s, y in zip(scores, labels) if y == 0]
    if not pos or not neg:
        return None
    wins = sum(1.0 if p > n else 0.5 if p == n else 0.0 for p in pos for n in neg)
    return wins / (len(pos) * len(neg))


def load(path="ml_data.csv"):
    by_repo = defaultdict(list)
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            for key in ("loc", "max_ccn", "changes", "authors", "past_fixes", "label"):
                row[key] = int(row[key])
            by_repo[row["repo"]].append(row)
    return by_repo


def scores_for(method, rows):
    if method is None:   # the FixFirst formula, ranked inside this repo
        ranks = {k: rank01([r[k] for r in rows]) for k in WEIGHTS}
        return [sum(WEIGHTS[k] * ranks[k][i] for k in WEIGHTS) for i in range(len(rows))]
    return [r[method] for r in rows]


SHORT = {"python": "py", "java": "java", "javascript": "js"}


def language_of(rows):
    return rows[0]["language"]


def print_table(title, table, repos, languages, methods):
    """One row per repo, one column per method, then averages per language."""
    print(title + "\n")
    print(f"{'':<20}" + "".join(f"{m:>12}" for m in methods))
    for repo in repos:
        cells = "".join(f"{table[m][repo]:>12.2f}" if table[m][repo] is not None
                        else f"{'-':>12}" for m in methods)
        print(f"{repo + ' (' + SHORT[languages[repo]] + ')':<20}{cells}")
    print()
    groups = [(lang, [r for r in repos if languages[r] == lang])
              for lang in dict.fromkeys(languages[r] for r in repos)]
    groups.append(("ALL REPOS", list(repos)))
    for name, members in groups:
        cells = ""
        for m in methods:
            good = [table[m][r] for r in members if table[m][r] is not None]
            cells += f"{sum(good) / len(good):>12.2f}"
        print(f"{'avg ' + name:<20}{cells}")


def main():
    by_repo = load()
    repos = list(by_repo)
    languages = {r: language_of(by_repo[r]) for r in repos}
    table = {label: {} for label in METHODS}
    for label, column in METHODS.items():
        for repo in repos:
            rows = by_repo[repo]
            table[label][repo] = auc(scores_for(column, rows), [r["label"] for r in rows])
    print_table("AUC per repo (0.5 = coin flip)", table, repos, languages, list(METHODS))

    # Practical view: look only at the 20% of files the formula ranks highest
    for lang in list(dict.fromkeys(languages.values())) + ["all"]:
        top_hits = top_total = all_hits = all_total = 0
        for repo, rows in by_repo.items():
            if lang != "all" and languages[repo] != lang:
                continue
            scores = scores_for(None, rows)
            order = sorted(range(len(rows)), key=lambda i: scores[i], reverse=True)
            top = order[: max(1, len(rows) // 5)]
            top_hits += sum(rows[i]["label"] for i in top)
            top_total += len(top)
            all_hits += sum(r["label"] for r in rows)
            all_total += len(rows)
        print(f"\n{lang:<11} fixed later overall: {100 * all_hits / all_total:>3.0f}%   "
              f"in the formula's top 20%: {100 * top_hits / top_total:>3.0f}%", end="")
    print()


if __name__ == "__main__":
    main()