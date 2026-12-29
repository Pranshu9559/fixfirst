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
pip install -r requirements.txt
```

On Mac or Linux, activate the environment with `source venv/bin/activate` instead.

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

Paste a repository on the Home page, click Scan, and the Results page shows the riskiest files as a chart and a table, with filters and an explanation for each file.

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

## Evaluation

I tested whether the score predicts which files get a bug-fix commit later. For 13 open-source projects (6 Python, 4 Java, 3 JavaScript), each source file was measured as it was 12 months ago. A file is labelled 1 if a bug-fix commit touched it in the following 12 months. Bug fixes are found from commit messages, so the labels are imperfect. The dataset has 1,795 files, 331 of them fixed later.

Average AUC by language:

| Method | Python | Java | JavaScript | All 13 |
|---|---|---|---|---|
| Lines of code only | 0.76 | 0.81 | 0.81 | 0.79 |
| Logistic regression | 0.75 | 0.80 | 0.81 | 0.78 |
| FixFirst formula | 0.74 | 0.78 | 0.78 | 0.76 |
| Random forest | 0.73 | 0.71 | 0.78 | 0.73 |

AUC is the chance that a file fixed later is ranked above one that was not (0.5 is a coin flip, 1.0 is perfect). The models were always tested on a repository they had not seen during training.

What this shows:

- The formula ranks files above chance in 12 of the 13 projects, in all three languages. In Python, 67% of the files in its top 20% were fixed later, against 38% of all files. In Java it was 19% against 7%.
- Training a model did not improve on the formula, and ranking by file size alone was as good or better in every language.
- Some projects have very lopsided labels (almost every file fixed later in axios, almost none in mockito), so single-project scores are noisy. The averages are more reliable than any one row.
- Labels tend to favour large files, which are touched by more commits of every kind. A label that adjusts for size is the next thing to try.

To repeat it, clone these projects into a folder named `repos`: click, flask, requests, pytest, werkzeug, scrapy, gson, commons-lang, junit5, mockito, axios, Chart.js and fastify. Then run `python build_dataset.py`, `python evaluate_baseline.py` and `python train_model.py`. The dataset is saved as `ml_data.csv` and was built in December 2026. The time windows are relative to the day you run it, so rebuilding later gives slightly different numbers.

## Tests

The project has 10 automated tests (pytest) for the scoring, ranking and test-file detection.

```
python -m pytest -q
```

## Limits

- The weights are a first guess. A test on 13 repositories in three languages (see Evaluation) shows the score beats chance but is no better than ranking by file size alone.
- The evaluation covers Python, Java and JavaScript only. The scanner can read other languages that Lizard supports, but those have not been tested against bug-fix data.
- Test files are detected by name and folder and hidden by default. Detection is a guess, so unusual naming styles may be missed. Benchmarks and example code are not detected yet.
- Only files with functions that Lizard can parse are scored, so some file types are skipped.
- Only changes inside the chosen history window are counted (24 months by default), so old repositories need a larger `--months` value.
- Scores are relative to the other files in the same repository, so very small repositories give extreme scores (100 and 0) that should not be over-read.
- Public repositories only so far.

## Roadmap

- [x] Dashboard (Streamlit)
- [x] Handle test files separately
- [x] Test whether an ML model beats the formula (it did not, on 13 repositories)
- [x] Test on more repositories and other languages
- [ ] Try a label that adjusts for file size
- [ ] Put the dashboard online

## Tech

Python, Lizard, PyDriller, SQLite, Streamlit, pandas, pytest, scikit-learn.