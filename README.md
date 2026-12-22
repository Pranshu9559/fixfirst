# FixFirst

Find out which files in a codebase to fix first, in any language.

FixFirst scans a Git repository, measures how complex each file is, checks how often it changes and how many people edit it, and ranks files by risk. It works on a GitHub URL or a local folder.

## Why

Large or messy codebases have too many problems to fix at once. Files that are complex, big and frequently changed tend to be the best place to start. Similar commercial tools exist (for example CodeScene); FixFirst is a free, simple version aimed at students and small teams.

## Install

```
git clone https://github.com/Pranshu9559/fixfirst.git
cd fixfirst
python -m venv venv
venv\Scripts\activate
pip install lizard pydriller
```

## Use

```
python fixfirst.py https://github.com/google/gson --top 5 --months 36
python fixfirst.py path\to\local\repo
```

## Example output

Running `python fixfirst.py repos\click --top 2` on the [click](https://github.com/pallets/click) project gave:

```
Score  CCN  Lines  Chg  Auth  File
99.8   36   2163   110  18    src/click/core.py
95.6   20   610    29   13    src/click/_termui_impl.py
```

## How the score works

Each file gets a rank for four measures, compared with other files in the same repo:

| Measure | Weight |
|---|---|
| Highest function complexity (CCN) | 35% |
| Number of changes | 35% |
| Lines of code | 15% |
| Number of authors | 15% |

The weighted result is a score from 0 to 100. Results are also saved in `results.db` (SQLite).

## Limits

- The weights are a first guess and have not been validated against real bug data yet.
- Test files can rank high, since they are often large and change with the code.
- Only files with functions that Lizard can parse are scored, so some file types are skipped.
- Public repositories only so far.

## Roadmap

- [ ] Dashboard (Streamlit)
- [ ] Handle test files separately
- [ ] ML model to predict bug-prone files

## Tech

Python, Lizard, PyDriller, SQLite, pytest.