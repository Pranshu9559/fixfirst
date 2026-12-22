import os
import lizard

# Folders we don't want to scan (libraries, build output, git data)
SKIP_DIRS = {"venv", "node_modules", ".git", "__pycache__", "build", "dist"}

FOLDER = "."   # "." means the current folder (your project)

rows = []

for root, dirs, files in os.walk(FOLDER):
    # Remove skipped folders so os.walk doesn't enter them
    dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
    for name in files:
        path = os.path.join(root, name)
        result = lizard.analyze_file(path)
        for func in result.function_list:
            rows.append((func.cyclomatic_complexity, func.nloc, func.name, path))

rows.sort(reverse=True)   # highest complexity first

print(f"Found {len(rows)} functions\n")
print(f"{'CCN':<5} {'Lines':<6} {'Function':<20} File")
for ccn, nloc, name, path in rows[:10]:
    print(f"{ccn:<5} {nloc:<6} {name:<20} {path}")