
import pandas as pd

from engines.cleaner import (
    remove_duplicates,
    fill_missing_values,
    standardize_text,
    clean_dataset
)


def test_remove_duplicates():

    df = pd.DataFrame({
        "Name": ["Ali", "Mona", "Ali"],
        "Age": [20, 22, 20]
    })

    cleaned_df, removed_count = remove_duplicates(df)

    assert len(cleaned_df) == 2
    assert removed_count == 1


def test_fill_missing_values():

    df = pd.DataFrame({
        "Age": [20, None, 30],
        "City": ["Cairo", None, "Cairo"]
    })

    cleaned_df, filled_count, fill_details = fill_missing_values(df)

    assert cleaned_df.isnull().sum().sum() == 1
    assert filled_count == 1
    assert cleaned_df.loc[1, "Age"] == 25
    assert pd.isna(cleaned_df.loc[1, "City"])
    assert pd.isna(df.loc[1, "Age"])  # Original data remains unchanged.

    assert len(fill_details) == 1
    assert fill_details[0]["Filled Value"] == "25.0"


def test_standardize_text():

    df = pd.DataFrame({
        "Gender": ["Male", "male", " Male "]
    })

    cleaned_df, changed_count = standardize_text(df)

    normalized_values = (
        cleaned_df["Gender"]
        .dropna()
        .str.strip()
        .str.casefold()
        .unique()
    )

    assert len(normalized_values) == 1
    assert changed_count > 0


def test_clean_dataset():

    df = pd.DataFrame({
        "Name": ["Ali", "Mona", "Ali"],
        "Age": [20, None, 20]
    })

    cleaned_df, cleaning_log = clean_dataset(
        df,
        remove_duplicate_rows=True,
        fill_missing=True,
        standardize=True
    )

    assert len(cleaned_df) == 2
    assert cleaned_df.isnull().sum().sum() == 0
    assert len(cleaning_log) >= 3


def test_convert_data_types_does_not_mutate_source():
    from engines.cleaner import convert_data_types
    source = pd.DataFrame({"amount": ["10", "bad", None]})
    result, changed, details = convert_data_types(source, ["amount"], "Numeric")
    assert str(result["amount"].dtype).startswith("float")
    assert pd.isna(result.loc[1, "amount"])
    assert source.loc[1, "amount"] == "bad"
    assert changed >= 1
    assert details[0]["Column"] == "amount"


def test_fix_date_formats_marks_invalid_as_missing():
    from engines.cleaner import fix_date_formats
    source = pd.DataFrame({"date": ["2024-01-02", "not-a-date"]})
    result, changed, _ = fix_date_formats(source, ["date"])
    assert pd.isna(result.loc[1, "date"])
    assert source.loc[1, "date"] == "not-a-date"


def test_handle_outliers_caps_iqr_bounds():
    from engines.cleaner import handle_outliers
    source = pd.DataFrame({"value": [1, 2, 2, 3, 100]})
    result, changed, details = handle_outliers(source, ["value"], treatment="Cap")
    assert changed == 1
    assert result.loc[4, "value"] < 100
    assert source.loc[4, "value"] == 100
    assert details[0]["Reason"].startswith("IQR bounds")
