
import pandas as pd

from engines.profiler import profile_dataset


def test_profile_dataset():

    df = pd.DataFrame({
        "Name": ["Ali", "Mona", "Ali"],
        "Age": [20, None, 20]
    })

    profile, column_profile, _, _, _ = profile_dataset(df)

    assert profile["total_rows"] == 3
    assert profile["total_columns"] == 2
    assert profile["duplicate_rows"] == 1

    assert "Column" in column_profile.columns
    assert "Missing Values" in column_profile.columns
    assert "Unique Values" in column_profile.columns
