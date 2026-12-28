"""
train_model.py - can a trained model beat the FixFirst formula?

Each repository takes a turn as the TEST repo: the models learn from the other
five repos and are then scored on the one they have never seen. That way the
model cannot memorise the answers.

Run:
    pip install scikit-learn
    python train_model.py
"""
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

from evaluate_baseline import auc, load, scores_for
from fixfirst import rank01

FEATURES = ["loc", "max_ccn", "changes", "authors", "past_fixes"]


def features(rows):
    """Turn each measure into its rank inside the repo, so repos are comparable."""
    ranks = [rank01([r[f] for r in rows]) for f in FEATURES]
    return [[ranks[j][i] for j in range(len(FEATURES))] for i in range(len(rows))]


def labels(rows):
    return [r["label"] for r in rows]


def make_models():
    return {
        "Logistic regression": LogisticRegression(max_iter=1000),
        "Random forest": RandomForestClassifier(
            n_estimators=300, min_samples_leaf=5, random_state=0),
    }


def main():
    by_repo = load()
    repos = list(by_repo)
    results = {"FixFirst formula": [], "lines of code only": [],
               "Logistic regression": [], "Random forest": []}

    for test_repo in repos:
        train_rows = [r for name in repos if name != test_repo for r in by_repo[name]]
        # features are ranked inside each repo, then stacked
        x_train = [row for name in repos if name != test_repo
                   for row in features(by_repo[name])]
        y_train = labels(train_rows)
        test_rows = by_repo[test_repo]
        x_test, y_test = features(test_rows), labels(test_rows)

        results["FixFirst formula"].append(auc(scores_for(None, test_rows), y_test))
        results["lines of code only"].append(auc(scores_for("loc", test_rows), y_test))
        for name, model in make_models().items():
            model.fit(x_train, y_train)
            probs = model.predict_proba(x_test)[:, 1]
            results[name].append(roc_auc_score(y_test, probs) if len(set(y_test)) > 1 else None)

    print("AUC on a repo the model has never seen (0.5 = coin flip)\n")
    print(f"{'':<22}" + "".join(f"{r:>10}" for r in repos) + f"{'average':>10}")
    for name, values in results.items():
        good = [v for v in values if v is not None]
        cells = "".join(f"{v:>10.2f}" if v is not None else f"{'-':>10}" for v in values)
        print(f"{name:<22}{cells}{sum(good) / len(good):>10.2f}")

    # Which measures does a model lean on? Trained on all repos together.
    all_rows = [r for name in repos for r in by_repo[name]]
    x_all = [row for name in repos for row in features(by_repo[name])]
    y_all = labels(all_rows)
    logistic = LogisticRegression(max_iter=1000).fit(x_all, y_all)
    forest = RandomForestClassifier(n_estimators=300, min_samples_leaf=5,
                                    random_state=0).fit(x_all, y_all)
    print("\nWhat the models lean on (bigger = more useful for predicting fixes)")
    print(f"{'measure':<14}{'logistic':>10}{'forest':>10}")
    for i, name in enumerate(FEATURES):
        print(f"{name:<14}{logistic.coef_[0][i]:>10.2f}{forest.feature_importances_[i]:>10.2f}")


if __name__ == "__main__":
    main()