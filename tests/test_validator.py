
import pandas as pd

from engines.validator import validate_dataset


def test_required_rule():

    df = pd.DataFrame({
        "Name": ["Ali", None, "Mona"]
    })

    rules = [
        {"column": "Name", "type": "Required"}
    ]

    results = validate_dataset(df, rules)

    assert results.iloc[0]["Affected Rows"] == 1
    assert results.iloc[0]["Status"] == "Failed"


def test_unique_rule():

    df = pd.DataFrame({
        "ID": [1, 2, 2, 3]
    })

    rules = [
        {"column": "ID", "type": "Unique"}
    ]

    results = validate_dataset(df, rules)

    assert results.iloc[0]["Affected Rows"] == 2


def test_numeric_range_rule():

    df = pd.DataFrame({
        "Age": [20, 30, 150, 10]
    })

    rules = [
        {
            "column": "Age",
            "type": "Numeric Range",
            "min": 18,
            "max": 100
        }
    ]

    results = validate_dataset(df, rules)

    assert results.iloc[0]["Affected Rows"] == 2


def test_email_format_rule():
    df = pd.DataFrame({"email": ["valid@example.com", "not-an-email", None]})
    result = validate_dataset(df, [{"column": "email", "type": "Email Format"}])
    assert result.iloc[0]["Affected Rows"] == 1
    assert result.iloc[0]["Status"] == "Failed"
