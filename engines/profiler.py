
import pandas as pd


def profile_dataset(df, date_format="US", version=2):
    
    dayfirst = date_format == "UK"

    missing_values = df.isnull().sum()
    row_count = len(df)

    # Dataset Summary
    column_profile = pd.DataFrame({
        "Column": df.columns,
        "Data Type": df.dtypes.astype(str).values,
        "Missing Values": missing_values.values,
        "Missing %": (
            missing_values.div(row_count).mul(100).round(2).values
            if row_count > 0
            else [0] * len(df.columns)
        ),
        "Unique Values": df.nunique().values
    })

    profile = {
        "total_rows": row_count,
        "total_columns": len(df.columns),
        "duplicate_rows": int(df.duplicated().sum()),
        "memory_usage": round(
            df.memory_usage(deep=True).sum() / 1024,
            2
        )
    }

    # Numeric Statistics
    numeric_columns = df.select_dtypes(include="number")

    if not numeric_columns.empty:

        numeric_profile = numeric_columns.describe().T

        numeric_profile = numeric_profile.rename(columns={
            "count": "Count",
            "mean": "Mean",
            "std": "Standard Deviation",
            "min": "Minimum",
            "25%": "Q1",
            "50%": "Median",
            "75%": "Q3",
            "max": "Maximum"
        })

        iqr_values = []
        lower_bounds = []
        upper_bounds = []
        outlier_counts = []
        outlier_percentages = []
        outlier_values = []

        for column in numeric_columns.columns:

            series = numeric_columns[column].dropna()

            if series.empty:
                q1 = q3 = iqr = lower_bound = upper_bound = float("nan")
                outliers = []

            else:
                q1 = series.quantile(0.25)
                q3 = series.quantile(0.75)

                iqr = q3 - q1

                lower_bound = q1 - (1.5 * iqr)
                upper_bound = q3 + (1.5 * iqr)

                outliers = series[
                    (series < lower_bound) |
                    (series > upper_bound)
                ].tolist()

            outlier_count = len(outliers)

            outlier_percentage = (
                (outlier_count / len(series)) * 100
                if not series.empty
                else 0
            )

            iqr_values.append(iqr)
            lower_bounds.append(lower_bound)
            upper_bounds.append(upper_bound)
            outlier_counts.append(outlier_count)
            outlier_percentages.append(outlier_percentage)
            outlier_values.append(outliers)

        numeric_profile["IQR"] = iqr_values
        numeric_profile["Lower Bound"] = lower_bounds
        numeric_profile["Upper Bound"] = upper_bounds
        numeric_profile["Outlier Count"] = outlier_counts
        numeric_profile["Outlier %"] = outlier_percentages
        numeric_profile["Outlier Values"] = outlier_values

        numeric_profile = numeric_profile.round(2)
        numeric_profile.index.name = "Column"
        numeric_profile = numeric_profile.reset_index()

    else:
        numeric_profile = pd.DataFrame(columns=[
            "Column", "Count", "Mean", "Standard Deviation",
            "Minimum", "Q1", "Median", "Q3", "Maximum",
            "IQR", "Lower Bound", "Upper Bound",
            "Outlier Count", "Outlier %", "Outlier Values"
        ])

    # Categorical Statistics
    categorical_columns = df.select_dtypes(
        include=["object", "category", "string"]
    )

    categorical_data = []

    for column in categorical_columns.columns:

        series = categorical_columns[column].dropna()

        if series.empty:
            most_frequent = None
            frequency = 0
            percentage = 0

        else:
            value_counts = series.value_counts()

            most_frequent = value_counts.index[0]
            frequency = int(value_counts.iloc[0])
            percentage = round(
                (frequency / len(series)) * 100,
                2
            )

        categorical_data.append({
            "Column": column,
            "Count": len(series),
            "Unique Values": series.nunique(),
            "Most Frequent Value": most_frequent,
            "Most Frequent Frequency": frequency,
            "Most Frequent %": percentage
        })

    categorical_profile = pd.DataFrame(categorical_data)

    if categorical_profile.empty:
        categorical_profile = pd.DataFrame(columns=[
            "Column", "Count", "Unique Values",
            "Most Frequent Value",
            "Most Frequent Frequency", "Most Frequent %"
        ])

    # Datetime Statistics
    datetime_data = []

    for column in df.columns:

        series = df[column]

        if pd.api.types.is_datetime64_any_dtype(series):
            date_series = pd.to_datetime(
                series,
                errors="coerce"
            )

        elif (
            pd.api.types.is_object_dtype(series)
            or isinstance(series.dtype, pd.StringDtype)
        ):
            non_missing = series.dropna()

            if non_missing.empty:
                continue

            parsed = pd.to_datetime(
                non_missing,
                errors="coerce",
                format="mixed",
                dayfirst=dayfirst
            )

            if parsed.notna().all():
                date_series = pd.to_datetime(
                    series,
                    errors="coerce",
                    format="mixed",
                    dayfirst=dayfirst
                )
            else:
                continue

        else:
            continue

        valid_dates = date_series.dropna()

        if valid_dates.empty:
            continue

        date_counts = valid_dates.value_counts()

        earliest = valid_dates.min()
        latest = valid_dates.max()

        datetime_data.append({
            "Column": column,
            "Count": len(valid_dates),
            "Unique Dates": valid_dates.nunique(),
            "Earliest Date": earliest,
            "Latest Date": latest,
            "Date Range (Days)": (latest - earliest).days,
            "Most Frequent Date": date_counts.index[0],
            "Most Frequent Frequency": int(date_counts.iloc[0])
        })

    datetime_profile = pd.DataFrame(datetime_data)

    if datetime_profile.empty:
        datetime_profile = pd.DataFrame(columns=[
            "Column", "Count", "Unique Dates",
            "Earliest Date", "Latest Date",
            "Date Range (Days)", "Most Frequent Date",
            "Most Frequent Frequency"
        ])

    return (
        profile,
        column_profile,
        numeric_profile,
        categorical_profile,
        datetime_profile
    )
