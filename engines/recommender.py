"""Generate cleaning recommendations from Data Detective issue patterns."""

import pandas as pd


def _recommendation(issue, affected, recommendation, priority, columns, description):
    return {
        "Issue": issue,
        "Affected Records": int(affected),
        "Recommendation": recommendation,
        "Priority": priority,
        "Columns": list(columns),
        "Description": description,
    }


def generate_recommendations(df):
    recommendations = []

    missing_columns = [
        column for column in df.columns if df[column].isna().any()
    ]
    if missing_columns:
        missing_count = int(df[missing_columns].isna().sum().sum())
        recommendations.append(_recommendation(
            "Missing Values",
            missing_count,
            "Fill Missing Values",
            "High",
            missing_columns,
            "Fill numeric columns with their median. Text values are not guessed.",
        ))

    duplicate_count = int(df.duplicated().sum())
    if duplicate_count:
        recommendations.append(_recommendation(
            "Duplicate Rows",
            duplicate_count,
            "Remove Duplicate Rows",
            "High",
            list(df.columns),
            "Remove rows identical across all columns; keep the first occurrence.",
        ))

    text_columns = df.select_dtypes(include=["object", "string"]).columns
    for column in text_columns:
        if "email" in str(column).lower():
            continue

        values = df[column].dropna().astype("string")
        if values.empty:
            continue

        trimmed = values.str.strip()
        counts = trimmed.value_counts()
        normalized = counts.index.to_series().str.casefold()
        has_case_variants = any(len(group) > 1 for _, group in counts.groupby(normalized))
        has_whitespace = bool(
            values.str.contains(r"^\s|\s$|\s{2,}", regex=True, na=False).any()
        )

        if has_case_variants or has_whitespace:
            affected = int(
                (values != trimmed).sum()
                + max(0, len(values) - trimmed.nunique())
            )
            recommendations.append(_recommendation(
                f"Inconsistent Text in {column}",
                affected,
                "Standardize Text Values",
                "Medium",
                [column],
                "Trim/collapse whitespace and unify case-only variants. Email columns are excluded.",
            ))

    for column in df.select_dtypes(include="number").columns:
        series = df[column].dropna()
        if len(series) < 4:
            continue

        q1, q3 = series.quantile([0.25, 0.75])
        iqr = q3 - q1
        if pd.isna(iqr) or iqr == 0:
            continue

        lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        count = int((series.lt(lower) | series.gt(upper)).sum())
        if count:
            recommendations.append(_recommendation(
                f"Potential Outliers in {column}",
                count,
                "Handle Outliers",
                "Medium",
                [column],
                f"Potential outliers found using IQR bounds [{lower:g}, {upper:g}]. Review before capping or setting missing.",
            ))

    for column in text_columns:
        name = str(column).lower()
        if "email" in name:
            continue

        values = df[column].dropna().astype("string").str.strip()
        values = values[values.ne("")]
        if len(values) < 2:
            continue

        date_hint = any(word in name for word in ("date", "time", "dob", "birth"))
        numeric_hint = any(
            word in name
            for word in ("age", "price", "salary", "amount", "quantity",
                         "count", "total", "number", "score", "year")
        )

        if date_hint:
            parsed = pd.to_datetime(values, errors="coerce", dayfirst=True)
            rate = float(parsed.notna().mean())
            if rate >= 0.8:
                recommendations.append(_recommendation(
                    f"Date Values Stored as Text in {column}",
                    int(parsed.isna().sum()) or len(values),
                    "Fix Date Formats",
                    "Medium",
                    [column],
                    "Parse recognizable date strings. Unparseable values become missing; verify day/month order.",
                ))
            continue

        parsed = pd.to_numeric(values, errors="coerce")
        rate = float(parsed.notna().mean())
        if rate >= 0.8 and (numeric_hint or rate == 1.0):
            recommendations.append(_recommendation(
                f"Possible Numeric Stored as Text in {column}",
                len(values),
                "Convert Data Types",
                "Medium",
                [column],
                "Convert this column to Numeric. Unparseable values will become missing.",
            ))

    for column in df.columns:
        if "email" not in str(column).lower():
            continue
        values = df[column].dropna().astype("string").str.strip()
        invalid = ~values.str.match(r"^[\w.+-]+@[\w-]+\.[\w.-]+$", na=False)
        count = int(invalid.sum())
        if count:
            recommendations.append(_recommendation(
                f"Invalid Email Format in {column}",
                count,
                "Manual Review",
                "High",
                [column],
                "Review invalid email values manually. No automatic email correction is available.",
            ))

    for column in df.columns:
        if any(word in str(column).lower() for word in ("age", "price", "salary")):
            numeric_values = pd.to_numeric(df[column], errors="coerce")
            count = int(numeric_values.lt(0).sum())
            if count:
                recommendations.append(_recommendation(
                    f"Negative Values in {column}",
                    count,
                    "Manual Review",
                    "High",
                    [column],
                    "Negative values are not automatically classified as outliers. Confirm whether they are valid.",
                ))

    return pd.DataFrame(
        recommendations,
        columns=[
            "Issue", "Affected Records", "Recommendation", "Priority",
            "Columns", "Description",
        ],
    )
