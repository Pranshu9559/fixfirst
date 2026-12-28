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
    "FixFirst formula": None,          # weighted mix, calculated below
    "lines of code only": "loc",
    "complexity only": "max_ccn",
    "changes only": "changes",
    "authors only": "authors",
    "past bug fixes only": "past_fixes",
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


def main():
    by_repo = load()
    repos = list(by_repo)
    print(f"{'AUC (0.5 = coin flip)':<22}" + "".join(f"{r:>10}" for r in repos) + f"{'average':>10}")
    for label, column in METHODS.items():
        values = []
        for repo in repos:
            rows = by_repo[repo]
            values.append(auc(scores_for(column, rows), [r["label"] for r in rows]))
        good = [v for v in values if v is not None]
        avg = sum(good) / len(good)
        cells = "".join(f"{v:>10.2f}" if v is not None else f"{'-':>10}" for v in values)
        print(f"{label:<22}{cells}{avg:>10.2f}")

    # Practical view: look only at the 20% of files the formula ranks highest
    top_hits = top_total = all_hits = all_total = 0
    for rows in by_repo.values():
        scores = scores_for(None, rows)
        order = sorted(range(len(rows)), key=lambda i: scores[i], reverse=True)
        top = order[: max(1, len(rows) // 5)]
        top_hits += sum(rows[i]["label"] for i in top)
        top_total += len(top)
        all_hits += sum(r["label"] for r in rows)
        all_total += len(rows)
    print(f"\nFiles fixed later overall:                {100 * all_hits / all_total:.0f}%")
    print(f"Files fixed later in the formula's top 20%: {100 * top_hits / top_total:.0f}%")


if __name__ == "__main__":
    main()