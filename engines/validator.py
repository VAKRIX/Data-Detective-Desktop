
import pandas as pd
import pandera.pandas as pa


def _build_rule_check(rule):
    """Build a Pandera check for one validation rule."""

    rule_type = rule.get("type")

    if rule_type == "Required":

        def check(series):
            return (
                series.notna()
                & series.astype("string").str.strip().ne("").fillna(False)
            )

    elif rule_type == "Unique":

        def check(series):
            return ~(series.notna() & series.duplicated(keep=False))

    elif rule_type == "Data Types":

        expected_type = rule.get("expected_type")

        if expected_type == "Integer":

            def check(series):
                numeric = pd.to_numeric(series, errors="coerce")
                return (
                    numeric.notna() & (numeric % 1 == 0)
                ) | series.isna()

        elif expected_type == "Float":

            def check(series):
                return (
                    pd.to_numeric(series, errors="coerce").notna()
                    | series.isna()
                )

        elif expected_type == "String":

            def check(series):
                return series.map(
                    lambda value: isinstance(value, str) if pd.notna(value) else True
                )

        elif expected_type == "Date":

            def check(series):
                return (
                    pd.to_datetime(series, errors="coerce").notna()
                    | series.isna()
                )

        else:
            raise ValueError(
                f"Unsupported expected data type: {expected_type}"
            )

    elif rule_type == "Numeric Range":

        minimum = rule["min"]
        maximum = rule["max"]

        def check(series):
            numeric = pd.to_numeric(series, errors="coerce")

            return (
                numeric.notna()
                & numeric.ge(minimum)
                & numeric.le(maximum)
            ) | series.isna()

    elif rule_type == "Allowed Values":

        allowed = {
            str(value).strip().casefold()
            for value in rule.get("values", [])
        }

        def check(series):
            normalized = (
                series.astype("string")
                .str.strip()
                .str.casefold()
            )

            return normalized.isin(allowed) | series.isna()

    elif rule_type == "Email Format":

        def check(series):
            values = series.astype("string").str.strip()

            return (
                values.str.match(
                    r"^[\w.+-]+@[\w-]+(?:\.[\w-]+)+$",
                    na=False
                )
                | series.isna()
            )

    else:
        raise ValueError(f"Unsupported rule type: {rule_type}")

    return check


def _validate_rule_with_pandera(df, rule):
    """Validate one rule using a dynamically generated Pandera schema."""

    column = rule.get("column")

    if column not in df.columns:
        return len(df)

    check = _build_rule_check(rule)


    schema = pa.DataFrameSchema(
        {
            column: pa.Column(
                checks=pa.Check(check),
                nullable=rule.get("type") != "Required"
            )
        },
        strict=False
    )


    try:
        schema.validate(df[[column]], lazy=True)
        return 0

    except pa.errors.SchemaErrors as exc:
        failure_cases = exc.failure_cases

        if failure_cases is not None and not failure_cases.empty:
            return len(failure_cases)

        return 1

    except pa.errors.SchemaError as exc:
        failure_cases = exc.failure_cases

        if failure_cases is not None and not failure_cases.empty:
            return len(failure_cases)

        return 1


def validate_dataset(df, rules):
    """
    Validate a DataFrame using Pandera.
    Never modifies the original DataFrame.
    """

    results = []

    for rule in rules:

        column = rule.get("column")
        rule_type = rule.get("type")

        if column not in df.columns:

            results.append({
                "Column": column,
                "Rule": rule_type,
                "Affected Rows": len(df),
                "Status": "Failed",
                "Details": "Column does not exist."
            })

            continue

        try:
            affected_rows = _validate_rule_with_pandera(df, rule)

            if affected_rows == 0:
                status = "Passed"
            else:
                status = "Failed"

            if rule_type == "Required":
                details = "Missing or empty values"

            elif rule_type == "Unique":
                details = "Duplicate values"

            elif rule_type == "Data Types":
                details = (
                    f"Values must match the "
                    f"{rule.get('expected_type')} data type"
                )

            elif rule_type == "Numeric Range":
                details = (
                    f"Values must be between "
                    f"{rule['min']} and {rule['max']}"
                )

            elif rule_type == "Allowed Values":
                details = (
                    "Values outside the allowed list "
                    "(case-insensitive)"
                )

            elif rule_type == "Email Format":
                details = "Invalid email address format"

            else:
                details = f"Unsupported rule type: {rule_type}"

            results.append({
                "Column": column,
                "Rule": rule_type,
                "Affected Rows": affected_rows,
                "Status": status,
                "Details": details
            })

        except (ValueError, KeyError, TypeError) as exc:

            results.append({
                "Column": column,
                "Rule": rule_type,
                "Affected Rows": len(df),
                "Status": "Failed",
                "Details": str(exc)
            })

    return pd.DataFrame(
        results,
        columns=[
            "Column",
            "Rule",
            "Affected Rows",
            "Status",
            "Details"
        ]
    )


def validate_with_pandera(df, column_rules):
    """
    Compatibility wrapper for the previous column_rules format.
    Returns validation status and failed rule records.
    """

    rules = []

    for item in column_rules:

        column = item["column"]

        if item.get("required", False):
            rules.append({
                "column": column,
                "type": "Required"
            })

        if item.get("unique", False):
            rules.append({
                "column": column,
                "type": "Unique"
            })

        if "min" in item or "max" in item:

            if "min" not in item or "max" not in item:
                raise ValueError(
                    "Numeric Range requires both min and max."
                )

            rules.append({
                "column": column,
                "type": "Numeric Range",
                "min": item["min"],
                "max": item["max"]
            })

        if "allowed_values" in item:
            rules.append({
                "column": column,
                "type": "Allowed Values",
                "values": item["allowed_values"]
            })

        if item.get("dtype") is not None:
            rules.append({
                "column": column,
                "type": "Data Types",
                "expected_type": item["dtype"]
            })

    results = validate_dataset(df, rules)

    failed_results = results[
        results["Status"] == "Failed"
    ].copy()

    return failed_results.empty, failed_results
