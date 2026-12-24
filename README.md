# FixFirst

Find out which files in a codebase to fix first, in any language.

FixFirst scans a Git repository, measures how complex each file is, checks how often it changes and how many people edit it, and ranks files by risk. It works on a GitHub URL or a local folder, from the command line or from a web dashboard.

## Why

Large or messy codebases have too many problems to fix at once. Files that are complex, big and frequently changed tend to be the best place to start. Similar commercial tools exist (for example CodeScene); FixFirst is a free, simple version aimed at students and small teams.

## Install

```
git clone https://github.com/Pranshu9559/fixfirst.git
cd fixfirst
python -m venv venv
venv\Scripts\activate
pip install lizard pydriller streamlit
```

## Use

From the command line:

```
python fixfirst.py https://github.com/google/gson --top 5 --months 36
python fixfirst.py path\to\local\repo
```

Test files are hidden by default. Add `--include-tests` to show them.

To use the web dashboard instead:

```
python -m streamlit run app.py
```

## Dashboard

Paste a repository on the Home page, click Scan, and the Results page shows the riskiest files as a chart and a table, with filters and an 
explanation for each file.

![FixFirst dashboard](docs/dashboard.png)

## Example output

Running `python fixfirst.py repos\click --top 2` on the [click](https://github.com/pallets/click) project gave:

```
Score  CCN  Lines  Chg  Auth  File
100.0  36   2163   110  18    src/click/core.py
92.4   20   610    29   13    src/click/_termui_impl.py
```

Scores are relative: the top file in a repository always gets close to 100, and the others are compared with it.

## How the score works

Each file gets a rank for four measures, compared with other files in the same repo:

| Measure | Weight |
|---|---|
| Highest function complexity (CCN) | 35% |
| Number of changes | 35% |
| Lines of code | 15% |
| Number of authors | 15% |

The weighted result is a score from 0 to 100. Test files are scored separately from normal code, so large tests do not push real code down the ranking. Results are also saved in `results.db` (SQLite), which the dashboard reads.

## Tests

```
python -m pytest -q
```

## Limits

- The weights are a first guess and have not been validated against real bug data yet.
- Test files are detected by name and folder and hidden by default. Detection is a guess, so unusual naming styles may be missed. Benchmarks and example code are not detected yet.
- Only files with functions that Lizard can parse are scored, so some file types are skipped.
- Public repositories only so far.

## Roadmap

- [x] Dashboard (Streamlit)
- [x] Handle test files separately
- [ ] ML model to predict bug-prone files

## Tech

Python, Lizard, PyDriller, SQLite, Streamlit, pandas, pytest.