
"""Detect data-quality issues aligned with Data Detective cleaning operations."""

import pandas as pd


ISSUE_COLUMNS = [
    "Issue Type",
    "Column",
    "Affected Rows",
    "Description",
]


def detect_missing_values(df):
    """Separate numeric missing values from text missing values."""

    issues = []

    for column in df.columns:

        count = int(df[column].isna().sum())

        if count == 0:
            continue

        if pd.api.types.is_numeric_dtype(df[column]):

            issues.append({
                "Issue Type": "Missing Values (Numeric)",
                "Column": str(column),
                "Affected Rows": count,
                "Description": (
                    f"{count} missing numeric values found. "
                    "Can be filled automatically using the column median."
                ),
            })

        else:

            issues.append({
                "Issue Type": "Missing Values (Text)",
                "Column": str(column),
                "Affected Rows": count,
                "Description": (
                    f"{count} missing text or non-numeric values found. "
                    "Manual review is required; text values are not guessed."
                ),
            })

    return issues


def detect_duplicate_rows(df):
    """Detect rows identical across all columns."""

    count = int(df.duplicated().sum())

    if count == 0:
        return []

    return [{
        "Issue Type": "Duplicate Rows",
        "Column": "All Columns",
        "Affected Rows": count,
        "Description": (
            f"{count} duplicate rows found. "
            "Can be removed while keeping the first occurrence."
        ),
    }]


def detect_inconsistent_text(df):
    """Detect inconsistent casing and whitespace in text columns."""

    issues = []

    text_columns = df.select_dtypes(
        include=["object", "string"]
    ).columns

    for column in text_columns:

        if "email" in str(column).lower():
            continue

        series = df[column]

        values = series.dropna().astype("string")

        if values.empty:
            continue

        normalized = (
            values.str.replace(r"\s+", " ", regex=True)
            .str.strip()
        )

        whitespace_mask = (
            values.ne(normalized)
        )

        case_variants = 0

        counts = normalized.value_counts(dropna=True)

        normalized_keys = (
            counts.index.to_series()
            .str.casefold()
        )

        for _, group in counts.groupby(normalized_keys):

            if len(group) > 1:
                case_variants += int(group.sum()) - int(group.max())

        whitespace_count = int(whitespace_mask.sum())

        affected = int(
            whitespace_mask.sum()
        ) + case_variants

        if affected:

            issues.append({
                "Issue Type": "Inconsistent Text",
                "Column": str(column),
                "Affected Rows": affected,
                "Description": (
                    f"{affected} text values need standardization. "
                    f"Whitespace issues: {whitespace_count}; "
                    f"case-only variations: {case_variants}. "
                    "Can be fixed using Standardize Text Values."
                ),
            })

    return issues


def detect_invalid_emails(df):
    """Detect invalid email formats without modifying the values."""

    issues = []

    for column in df.columns:

        if "email" not in str(column).lower():
            continue

        values = df[column].dropna().astype("string").str.strip()

        invalid = ~values.str.match(
            r"^[\w.+-]+@[\w-]+\.[\w.-]+$",
            na=False
        )

        count = int(invalid.sum())

        if count:

            issues.append({
                "Issue Type": "Invalid Email Format",
                "Column": str(column),
                "Affected Rows": count,
                "Description": (
                    f"{count} invalid email formats found. "
                    "Manual review is required; automatic email correction "
                    "is not supported."
                ),
            })

    return issues


def detect_negative_values(df):
    """Detect negative values in fields expected to be non-negative."""

    issues = []

    keywords = ("age", "price", "salary")

    for column in df.columns:

        name = str(column).lower()

        if not any(word in name for word in keywords):
            continue

        numeric_values = pd.to_numeric(
            df[column],
            errors="coerce"
        )

        count = int(numeric_values.lt(0).sum())

        if count:

            issues.append({
                "Issue Type": "Negative Values",
                "Column": str(column),
                "Affected Rows": count,
                "Description": (
                    f"{count} negative values found. "
                    "Manual review is required to determine whether "
                    "these values are valid."
                ),
            })

    return issues


def detect_outliers(df):
    """Detect statistical outliers using the IQR method."""

    issues = []

    for column in df.select_dtypes(include="number").columns:

        values = df[column].dropna()

        if len(values) < 4:
            continue

        q1, q3 = values.quantile([0.25, 0.75])

        iqr = q3 - q1

        if pd.isna(iqr) or iqr == 0:
            continue

        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr

        mask = values.lt(lower) | values.gt(upper)

        count = int(mask.sum())

        if count:

            issues.append({
                "Issue Type": "Potential Outliers",
                "Column": str(column),
                "Affected Rows": count,
                "Description": (
                    f"{count} potential outliers detected using IQR "
                    f"bounds [{lower:g}, {upper:g}]. "
                    "Can be treated using Cap or Set missing after review."
                ),
            })

    return issues


def detect_suspicious_data_types(df, minimum_parse_rate=0.8):
    """Detect numeric and date columns stored as text."""

    issues = []

    text_columns = df.select_dtypes(
        include=["object", "string"]
    ).columns

    for column in text_columns:

        name = str(column).lower()

        if "email" in name:
            continue

        values = (
            df[column]
            .dropna()
            .astype("string")
            .str.strip()
        )

        values = values[values.ne("")]

        if len(values) < 2:
            continue

        date_hint = any(
            word in name
            for word in ("date", "time", "dob", "birth")
        )

        numeric_hint = any(
            word in name
            for word in (
                "age", "price", "salary", "amount",
                "quantity", "count", "total",
                "number", "score", "year"
            )
        )

        # Date-like text columns

        if date_hint:

            parsed = pd.to_datetime(
                values,
                errors="coerce",
                dayfirst=True
            )

            parse_rate = float(parsed.notna().mean())

            if parse_rate >= minimum_parse_rate:

                invalid_count = int(parsed.isna().sum())

                issues.append({
                    "Issue Type": "Date Values Stored as Text",
                    "Column": str(column),
                    "Affected Rows": len(values),
                    "Description": (
                        f"Date values are stored as text. "
                        f"{invalid_count} non-empty values could not "
                        "be parsed. Can be converted to Date/Time; "
                        "verify day/month order before applying."
                    ),
                })

            continue

        # Numeric text columns

        parsed = pd.to_numeric(
            values,
            errors="coerce"
        )

        parse_rate = float(parsed.notna().mean())

        if (
            parse_rate >= minimum_parse_rate
            and (numeric_hint or parse_rate == 1.0)
        ):

            invalid_count = int(parsed.isna().sum())

            issues.append({
                "Issue Type": "Numeric Stored as Text",
                "Column": str(column),
                "Affected Rows": len(values),
                "Description": (
                    f"Numeric values are stored as text. "
                    f"{invalid_count} non-empty values could not "
                    "be converted. Can be converted to Numeric; "
                    "unparseable values will become missing."
                ),
            })

    return issues


def detect_issues(df):
    """Run all data-quality detectors and return a standardized DataFrame."""

    if not isinstance(df, pd.DataFrame):
        raise TypeError("detect_issues expects a pandas DataFrame.")

    issues = []

    detectors = [
        detect_missing_values,
        detect_duplicate_rows,
        detect_inconsistent_text,
        detect_invalid_emails,
        detect_negative_values,
        detect_outliers,
        detect_suspicious_data_types,
    ]

    for detector in detectors:
        issues.extend(detector(df))

    return pd.DataFrame(
        issues,
        columns=ISSUE_COLUMNS
    )
