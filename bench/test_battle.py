import json
from pathlib import Path
import run

def test_cases_are_valid_and_unique():
    ids=[c["id"] for c in run.CASES["cases"]]
    assert ids and len(ids)==len(set(ids))
    for case in run.CASES["cases"]:
        assert case["prompt"].strip()
        assert case["category"].strip()
        assert isinstance(case["checks"], dict)

def test_scoring_basic():
    points,total=run.score("17 x 6 = 94", {"contains":["94"],"forbid":["erreur"]})
    assert (points,total)==(2,2)
    points,total=run.score("x = 3", {"forbid":["x = 3"]})
    assert (points,total)==(0,1)
