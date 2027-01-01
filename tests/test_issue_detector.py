
import pandas as pd

from engines.issue_detector import detect_issues


def test_detect_missing_values():

    df = pd.DataFrame({
        "Name": ["Ali", None, "Mona"],
        "Age": [20, 25, 30]
    })

    issues = detect_issues(df)

    assert isinstance(issues, pd.DataFrame)
    assert not issues.empty


def test_detect_duplicate_rows():

    df = pd.DataFrame({
        "Name": ["Ali", "Mona", "Ali"],
        "Age": [20, 25, 20]
    })

    issues = detect_issues(df)

    assert isinstance(issues, pd.DataFrame)
    assert not issues.empty
