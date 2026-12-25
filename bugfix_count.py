"""
bugfix_count.py - check how much bug-fix data each repo has.

Run from the project folder, after cloning the repos into the repos folder:
    python bugfix_count.py
"""
import os
import re
import subprocess

REPO_FOLDERS = ["click", "flask", "requests", "pytest", "werkzeug", "scrapy"]
LABEL_MONTHS = 12      # fixes in this window are what we will try to predict
HISTORY_MONTHS = 24    # commits counted for context

# A commit message that looks like a bug fix
FIX_WORDS = re.compile(r"\b(fix|fixes|fixed|bug|bugfix|defect|hotfix|regression)\b", re.I)
# Messages that mention "fix" but are not about code behaviour
NOISE_WORDS = re.compile(
    r"\b(typos?|docs?|documentation|readme|changelog|ci|lint|linting|pre-commit|"
    r"bump|release|dependabot|spelling|comments?|badges?|workflow|actions?|links?|"
    r"typing|annotations?|examples?|formatting|style)\b", re.I)


def git_log(repo, args):
    result = subprocess.run(["git", "-C", repo, "log"] + args,
                            capture_output=True, text=True, encoding="utf-8",
                            errors="replace")
    return result.stdout


def count_repo(repo):
    # 1. Subjects of all commits in the history window
    out = git_log(repo, [f"--since={HISTORY_MONTHS}.months.ago", "--no-merges",
                         "--pretty=format:%s"])
    subjects = [s for s in out.splitlines() if s.strip()]
    fixes = [s for s in subjects if FIX_WORDS.search(s)]
    strict = [s for s in fixes if not NOISE_WORDS.search(s)]

    # 2. Python files touched by strict fixes inside the label window
    out = git_log(repo, [f"--since={LABEL_MONTHS}.months.ago", "--no-merges",
                         "--name-only", "--pretty=format:@@%s"])
    touched = set()
    is_strict_fix = False
    for line in out.splitlines():
        if line.startswith("@@"):
            subject = line[2:]
            is_strict_fix = bool(FIX_WORDS.search(subject)) and not NOISE_WORDS.search(subject)
        elif line.strip() and is_strict_fix and line.endswith(".py"):
            touched.add(line.strip())
    return len(subjects), len(fixes), len(strict), len(touched)


def main():
    print(f"Commits from the last {HISTORY_MONTHS} months; "
          f"files touched by fixes in the last {LABEL_MONTHS} months\n")
    print(f"{'Repo':<10} {'Commits':>8} {'Fix':>6} {'Strict':>7} {'Fix %':>6} {'Files fixed (.py)':>18}")
    for name in REPO_FOLDERS:
        path = os.path.join("repos", name)
        if not os.path.isdir(path):
            print(f"{name:<10} folder not found: {path}")
            continue
        total, fix, strict, files = count_repo(path)
        pct = f"{100 * strict / total:.0f}%" if total else "-"
        print(f"{name:<10} {total:>8} {fix:>6} {strict:>7} {pct:>6} {files:>18}")
    print("\nFix = message mentions fix/bug words.")
    print("Strict = Fix, minus messages about docs, CI, typos, releases and similar.")


if __name__ == "__main__":
    main()