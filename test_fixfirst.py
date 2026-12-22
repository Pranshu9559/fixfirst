from fixfirst import WEIGHTS, add_scores, clean, rank01


def test_clean_makes_windows_and_linux_paths_match():
    assert clean("src\\click\\core.py") == "src/click/core.py"
    assert clean("src/click/core.py") == "src/click/core.py"


def test_weights_add_up_to_one():
    assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-9


def test_rank01_orders_values_from_0_to_1():
    assert rank01([10, 30, 20]) == [0.0, 1.0, 0.5]


def test_rank01_single_value_does_not_crash():
    assert rank01([5]) == [0.0]


def test_riskiest_file_gets_highest_score():
    files = {
        "risky.py": {"max_ccn": 40, "loc": 2000, "changes": 100, "authors": 20},
        "calm.py": {"max_ccn": 1, "loc": 10, "changes": 1, "authors": 1},
    }
    add_scores(files)
    assert files["risky.py"]["score"] > files["calm.py"]["score"]


def test_scores_stay_between_0_and_100():
    files = {
        "a.py": {"max_ccn": 5, "loc": 50, "changes": 3, "authors": 2},
        "b.py": {"max_ccn": 9, "loc": 90, "changes": 6, "authors": 4},
        "c.py": {"max_ccn": 2, "loc": 20, "changes": 1, "authors": 1},
    }
    add_scores(files)
    for f in files.values():
        assert 0 <= f["score"] <= 100


def test_file_that_tops_every_metric_scores_100():
    files = {
        "top.py": {"max_ccn": 9, "loc": 9, "changes": 9, "authors": 9},
        "low.py": {"max_ccn": 1, "loc": 1, "changes": 1, "authors": 1},
    }
    add_scores(files)
    assert files["top.py"]["score"] == 100.0