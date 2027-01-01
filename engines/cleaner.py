
import pandas as pd


def remove_duplicates(df):
    cleaned_df = df.copy(deep=True)
    original_rows = len(cleaned_df)
    cleaned_df = cleaned_df.drop_duplicates().copy()
    return cleaned_df, original_rows - len(cleaned_df)


def fill_missing_values(
    df,
    columns=None,
    numeric_only=True,
    methods=None,
    custom_values=None,
):
    cleaned_df = df.copy(deep=True)
    selected = list(columns) if columns is not None else list(cleaned_df.columns)
    methods = methods or {}
    custom_values = custom_values or {}

    filled_count = 0
    fill_details = []

    for column in selected:
        if column not in cleaned_df.columns:
            continue

        series = cleaned_df[column]
        missing_count = int(series.isna().sum())

        if missing_count == 0:
            continue

        if pd.api.types.is_datetime64_any_dtype(series):
            data_type = "Date/Time"
        elif pd.api.types.is_numeric_dtype(series):
            data_type = "Numeric"
        else:
            data_type = "Text"

        if numeric_only and data_type != "Numeric":
            continue

        default_methods = {
            "Numeric": "Median",
            "Text": "Mode",
            "Date/Time": "Mode",
        }

        method = methods.get(column, default_methods[data_type])

        if method == "Leave Missing":
            continue

        if method == "Mean":
            if data_type != "Numeric":
                raise ValueError(f"Mean is only supported for numeric columns: {column}")
            replacement = series.mean()

        elif method == "Median":
            if data_type != "Numeric":
                raise ValueError(f"Median is only supported for numeric columns: {column}")
            replacement = series.median()

        elif method == "Mode":
            modes = series.mode(dropna=True)
            if modes.empty:
                continue
            replacement = modes.iloc[0]

        elif method == "Custom Value":
            if column not in custom_values:
                raise ValueError(f"Custom value is missing for column: {column}")

            raw_value = custom_values[column]

            try:
                if data_type == "Numeric":
                    replacement = pd.to_numeric(raw_value, errors="raise")
                elif data_type == "Date/Time":
                    replacement = pd.to_datetime(raw_value, errors="raise")
                else:
                    replacement = str(raw_value)

            except (TypeError, ValueError):
                raise ValueError(
                    f"Invalid custom value for column '{column}': {raw_value}"
                )

        else:
            raise ValueError(
                f"Unsupported filling method '{method}' for column '{column}'."
            )

        if pd.isna(replacement):
            continue

        cleaned_df[column] = series.fillna(replacement)

        actual_filled = missing_count - int(cleaned_df[column].isna().sum())

        if actual_filled:
            filled_count += actual_filled

            fill_details.append({
                "Operation": "Fill Missing Values",
                "Column": str(column),
                "Changes": actual_filled,
                "Filled Value": str(replacement),
                "Reason": f"{data_type} column filled using {method}.",
            })

    return cleaned_df, filled_count, fill_details


def standardize_text(df, columns=None, return_details=False):
    cleaned_df = df.copy(deep=True)
    selected = list(columns) if columns is not None else list(
        cleaned_df.select_dtypes(include=["object", "string"]).columns
    )
    changed_count = 0
    details = []

    for column in selected:
        if column not in cleaned_df.columns or "email" in str(column).lower():
            continue

        if not (
            pd.api.types.is_object_dtype(cleaned_df[column])
            or pd.api.types.is_string_dtype(cleaned_df[column])
        ):
            continue

        original = cleaned_df[column].copy()

        normalized = (
            cleaned_df[column]
            .astype("string")
            .str.replace(r"\s+", " ", regex=True)
            .str.strip()
        )

        counts = normalized.value_counts(dropna=True)
        replacements = {}

        if not counts.empty:
            groups = counts.groupby(
                counts.index.to_series().str.casefold()
            )

            for _, group in groups:
                canonical = group.index[group.values.argmax()]

                for variant in group.index:
                    replacements[variant] = canonical

        cleaned_df[column] = normalized.replace(replacements)

        changed = int(
            (
                original.fillna("<NA>").astype(str)
                != cleaned_df[column].fillna("<NA>").astype(str)
            ).sum()
        )

        changed_count += changed

        details.append({
            "Operation": "Standardize Text",
            "Column": str(column),
            "Changes": changed,
            "Filled Value": "-",
            "Reason": "Collapsed whitespace and unified case-only variants.",
        })

    if return_details:
        return cleaned_df, changed_count, details

    return cleaned_df, changed_count


def clean_dataset(
    df,
    remove_duplicate_rows=True,
    fill_missing=True,
    standardize=True,
):
    cleaned_df = df.copy(deep=True)
    cleaning_log = []

    if standardize:
        cleaned_df, changed, details = standardize_text(
            cleaned_df,
            return_details=True,
        )

        cleaning_log.extend(details)

        if not details:
            cleaning_log.append({
                "Operation": "Text Standardization",
                "Column": "-",
                "Changes": changed,
                "Filled Value": "-",
                "Reason": "No applicable text columns.",
            })

    if fill_missing:
        cleaned_df, changed, details = fill_missing_values(
            cleaned_df,
            numeric_only=True,
        )

        cleaning_log.extend(details)

        text_missing = [
            str(c)
            for c in cleaned_df.select_dtypes(
                include=["object", "string"]
            ).columns
            if cleaned_df[c].isna().any()
        ]

        if text_missing:
            cleaning_log.append({
                "Operation": "Skipped Text Missing Values",
                "Column": ", ".join(text_missing),
                "Changes": 0,
                "Filled Value": "Left unchanged",
                "Reason": "Text values are not guessed.",
            })

    if remove_duplicate_rows:
        cleaned_df, changed = remove_duplicates(cleaned_df)

        cleaning_log.append({
            "Operation": "Remove Duplicates",
            "Column": "Entire dataset",
            "Changes": changed,
            "Filled Value": "-",
            "Reason": "Removed rows identical across all columns.",
        })

    return cleaned_df, pd.DataFrame(cleaning_log)


def convert_data_types(df, columns, target_type):
    out = df.copy(deep=True)
    details = []

    for column in columns:
        if column not in out.columns:
            continue

        before = out[column].copy()

        if target_type == "Numeric":

            converted = pd.to_numeric(
                before,
                errors="coerce"
            )

        elif target_type == "Date/Time":

            converted = pd.to_datetime(
                before,
                errors="coerce"
            )

        elif target_type == "Text":

            if pd.api.types.is_numeric_dtype(before):

                def format_numeric_value(value):

                    if pd.isna(value):
                        return pd.NA

                    if isinstance(value, float) and value.is_integer():
                        return str(int(value))

                    return str(value)

                converted = before.map(
                    format_numeric_value
                ).astype("string")

            else:
                converted = before.astype("string")

        else:
            raise ValueError(
                f"Unsupported target type: {target_type}"
            )

        if before.dtype != converted.dtype:

            changed = int(before.notna().sum())

        else:

            changed = int(
                (
                    before.astype("string").fillna("<NA>")
                    != converted.astype("string").fillna("<NA>")
                ).sum()
            )

        out[column] = converted

        details.append({
            "Operation": "Convert Data Type",
            "Column": str(column),
            "Changes": changed,
            "Reason": (
                f"Converted to {target_type}; "
                "unparseable values become missing."
            ),
        })

    return out, sum(x["Changes"] for x in details), details


def fix_date_formats(df, columns, dayfirst=False):
    out = df.copy(deep=True)
    details = []

    for column in columns:
        if column not in out.columns:
            continue

        before = out[column].copy()

        converted = pd.to_datetime(
            before,
            errors="coerce",
            dayfirst=dayfirst,
        )

        changed = int(
            (
                before.astype("string").fillna("<NA>")
                != converted.astype("string").fillna("<NA>")
            ).sum()
        )

        out[column] = converted

        details.append({
            "Operation": "Fix Date Formats",
            "Column": str(column),
            "Changes": changed,
            "Reason": "Parsed recognizable date values; invalid dates become missing.",
        })

    return out, sum(x["Changes"] for x in details), details


def handle_outliers(
    df,
    columns,
    method="IQR",
    treatment="Cap",
):
    out = df.copy(deep=True)
    details = []

    for column in columns:
        if (
            column not in out.columns
            or not pd.api.types.is_numeric_dtype(out[column])
        ):
            continue

        series = out[column]

        q1, q3 = series.quantile([0.25, 0.75])
        iqr = q3 - q1

        if pd.isna(iqr) or iqr == 0:
            continue

        lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr

        mask = series.lt(lower) | series.gt(upper)
        count = int(mask.sum())

        if treatment == "Cap":
            out[column] = series.clip(lower, upper)

        elif treatment == "Set missing":
            out.loc[mask, column] = pd.NA

        else:
            raise ValueError(
                f"Unsupported outlier treatment: {treatment}"
            )

        details.append({
            "Operation": f"Handle Outliers ({treatment})",
            "Column": str(column),
            "Changes": count,
            "Reason": f"IQR bounds: [{lower:g}, {upper:g}].",
        })

    return out, sum(x["Changes"] for x in details), details
