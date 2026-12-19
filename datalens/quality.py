import pandas as pd
from datalens.cleaning import (detect_outliers_IQR, detect_outliers_Z_Score)

def get_quality_summary(df):
    """
    Calculate general data quality metrics.
    """
    total_rows = df.shape[0]
    total_columns = df.shape[1]
    total_cells = total_rows * total_columns
    missing_cells = int(df.isna().sum().sum())
    duplicate_rows = int(df.duplicated().sum())
    complete_cells = total_cells - missing_cells

    if total_cells > 0:
        missing_percentage = (missing_cells / total_cells) * 100
        completeness_percentage =(complete_cells / total_cells) * 100
    else:
        missing_percentage = 0
        completeness_percentage = 0

    #duplicate percentage
    if total_rows > 0:
        duplicate_percentage = (duplicate_rows / total_rows) * 100
    else:
        duplicate_percentage = 0

    return {
        "total_rows": total_rows,
        "total_columns": total_columns,
        "total_cells": total_cells,
        "missing_cells": missing_cells,
        "missing_percentage": missing_percentage,
        "duplicate_rows": duplicate_rows,
        "duplicate_percentage": duplicate_percentage,
        "complete_cells": complete_cells,
        "completeness_percentage": completeness_percentage
    }

def get_column_quality(df):
    """
    Generate a detailed quality report for each column.
    """
    total_rows = len(df)
    missing_by_column = df.isna().sum()
    non_null_by_columns = df.notna().sum()
    unique_by_columns = df.nunique(dropna=True)

    if total_rows > 0:
        missing_percentages = (missing_by_column / total_rows * 100).round(2)
        completeness_percentage = (non_null_by_columns / total_rows * 100).round(2)
        unique_percnetage = (unique_by_columns / total_rows * 100).round(2)
    else:
        missing_percentages = pd.Series(0.0, index=df.columns)
        completeness_percentage = pd.Series(0.0, index=df.columns)
        unique_percnetage = pd.Series(0.0, index=df.columns)

    quality_report = pd.DataFrame({
        "Column": df.columns,
        "Data Type": df.dtypes.astype(str).to_numpy(),
        "Non-null Values": non_null_by_columns.to_numpy(),
        "Missing Values": missing_by_column.to_numpy(),
        "Missing (%)": missing_percentages.to_numpy(),
        "Unique Values": unique_by_columns.to_numpy(),
        "Unique (%)": unique_percnetage.to_numpy(),
        "Completness (%)": completeness_percentage.to_numpy()
    })

    return quality_report

def get_constant_columns(df):
    """
    Identify columns containing only one unique non-null value (columns with only NaNs are not considered constant).
    """
    constant_columns = []
    for column in df.columns:
        if df[column].nunique(dropna=True) == 1:
            constant_columns.append(column)
            
    return constant_columns

def get_missing_value_analysis(df):
    """
    Analiyze missing values across columns and rows
    """
    total_rows = df.shape[0]
    missing_by_column = df.isna().sum()
    missing_percentage =(
        (missing_by_column / total_rows) * 100 if total_rows > 0 else missing_by_column.astype(float) 
    )
    missing_report = pd.DataFrame({
        "Column": df.columns,
        "Missing Values": missing_by_column.to_numpy(),
        "Missing (%)": missing_percentage.to_numpy(),
        "Non-null Values": df.notna().sum().to_numpy()
    })
    #sort columns by missing percentage
    missing_report = missing_report.sort_values(
        by="Missing (%)",
        ascending=False
    ).reset_index(drop=True)

    #tows contaiing at least one missing value
    rows_with_missing = int(df.isna().any(axis=1).sum())

    if total_rows > 0:
        rows_missing_percentage =(rows_with_missing / total_rows) * 100
    else:
        rows_missing_percentage = 0

    return{
        "report": missing_report,
        "rows_with_missing": rows_with_missing,
        "rows_missing_percentage": rows_missing_percentage
    }

def get_duplicate_analysis(df, subset=None):
    """
    Analysis duplicate rows in dataset
    subset:
    None -> compare all columns.
    list -> compare only selected columns
    """
    #count extra duplicate occurences
    duplicate_count = int(df.duplicated(subset=subset).sum())
    #identify all rows taht belong to duplicate groups
    duplicate_mask = df.duplicated(subset=subset, keep=False)
    duplicate_rows = df.loc[duplicate_mask].copy()
    rows_involved = int(duplicate_mask.sum())
    total_rows = len(df)

    if total_rows > 0:
        duplicate_percentage =(duplicate_count / total_rows) *100
        rows_involved_percentage =(rows_involved / total_rows) * 100
    else:
        duplicate_percentage = 0
        rows_involved_percentage =0

    return {
        "duplicate_count" : duplicate_count,
        "duplicate_percentage": duplicate_percentage,
        "rows_involved": rows_involved,
        "rows_involved_percentage": rows_involved_percentage,
        "duplicate_rows": duplicate_rows
    }

def get_outlier_details(df, method="Both", iqr_multiplier=1.5, zscore_threshold=3.0):
    results = []

    if method == "IQR":
        methods = [("IQR", detect_outliers_IQR)]
    elif method == "Z-Score":
        methods = [("Z-Score", detect_outliers_Z_Score)]
    else:
        methods = [("IQR", detect_outliers_IQR),("Z-Score", detect_outliers_Z_Score)]

    numeric_columns = df.select_dtypes(include="number").columns
    for column in numeric_columns:
        if pd.api.types.is_bool_dtype(df[column]):
            continue

        series = df[column]

        for method_name, detector in methods:
            try:
                if method_name == "IQR":
                    detection = detector(series, multiplier=iqr_multiplier)
                else:
                    detection = detector(series, bound=zscore_threshold)

                outliers = detection["outliers"]
                if detection["outliers_count"] > 0:
                    results.append({
                        "Column": column,
                        "Method": method_name,
                        "Outlier Count": detection["outliers_count"],
                        "Outlier (%)": round(detection["outliers_percentage"], 2),
                        "Lower Bound": detection["lower_bound"],
                        "Upper Bound": detection["upper_bound"],
                        "Outlier Values": outliers.tolist(),
                        "Outlier Indices": outliers.index.tolist()
                    })

            except ValueError:
                continue

    return pd.DataFrame(
        results,
        columns=[
            "Column",
            "Method",
            "Outlier Count",
            "Outlier (%)",
            "Lower Bound",
            "Upper Bound",
            "Outlier Values",
            "Outlier Indices"
        ]
    )

def get_column_profile(df, column):
    """Generate a detaled profile for selected column"""
    series = df[column]
    non_null = series.dropna()

    profile = {
        "column": column,
        "data_type": str(series.dtype),
        "total_values": len(series),
        "non_null_values": int(series.notna().sum()),
        "missing_values":int(series.isna().sum()),
        "unique_values": int(series.nunique(dropna=True))
    }
    #numeruc coilumns
    if pd.api.types.is_numeric_dtype(series):
        if not non_null.empty:
            profile.update({
                "mean": non_null.mean(),
                "median": non_null.median(),
                "std": non_null.std(),
                "min": non_null.min(),
                "max": non_null.max(),
                "q1": non_null.quantile(0.25),
                "q3": non_null.quantile(0.75)
            })
    #datetime columns
    elif pd.api.types.is_datetime64_any_dtype(series):
        if not non_null.empty:
            profile.update({
                "erliest": non_null.min(),
                "latest": non_null.max()
            })
    #categorical/ text/ bollean columns
    else:
        if not non_null.empty:
            mode_values = non_null.mode()
            if not mode_values.empty:
                most_frequent = mode_values.iloc[0]

                profile.update({
                    "most_frequent": most_frequent,
                    "most_frequent_count": int((non_null == most_frequent).sum())
                })

    return profile

def detect_data_issues(df, method="Both", iqr_multiplier=1.5, zscore_threshold=3.0):
    """Detect potential data quality issues in a dataset."""

    issues = []
    total_rows = len(df)

    # Select outlier detection methods
    if method == "IQR":
        outlier_methods = ["IQR"]
    elif method == "Z-Score":
        outlier_methods = ["Z-Score"]
    elif method == "Both":
        outlier_methods = ["IQR", "Z-Score"]
    else:
        raise ValueError("Invalid outlier detection method.")

    for column in df.columns:
        series = df[column]
        non_null = series.dropna()
        unique_count = int(series.nunique(dropna=True))

        # 1. Empty Columns
        if non_null.empty:
            issues.append({
                "Column": column,
                "Issue": "Empty Column",
                "Details": "This column contains no valid values.",
                "Severity": "High"
            })
            continue

        # 2. Constant Columns
        if unique_count == 1:
            issues.append({
                "Column": column,
                "Issue": "Constant Column",
                "Details": "This column contains only one unique value.",
                "Severity": "Medium"
            })

        # 3. High Cardinality
        is_categorical = (
            pd.api.types.is_object_dtype(series)
            or isinstance(series.dtype, pd.CategoricalDtype)
            or pd.api.types.is_string_dtype(series)
        )
        unique_percentage = (unique_count / total_rows * 100 if total_rows > 0 else 0)

        if (is_categorical and unique_count >= 50 and unique_percentage >= 50):
            issues.append({
                "Column": column,
                "Issue": "High Cardinality",
                "Details": (
                    f"{unique_count} unique values ({unique_percentage:.1f}% of rows)"
                ),
                "Severity": "Low"
            })

        # 4. Numeric Stored as Text
        if is_categorical:
            converted = pd.to_numeric(non_null, errors="coerce")
            numeric_percentage = converted.notna().mean() * 100

            if numeric_percentage >= 90:
                issues.append({
                    "Column": column,
                    "Issue": "Numeric Stored as Text",
                    "Details": (
                        f"{numeric_percentage:.1f}% of non-null values can be interpreted as numbers."
                    ),
                    "Severity": "Medium"
                })

        # 5. Potential Outliers
        if (pd.api.types.is_numeric_dtype(series) and not pd.api.types.is_bool_dtype(series)):
            for detection_method in outlier_methods:
                try:
                    if detection_method == "IQR":
                        result = detect_outliers_IQR(series, multiplier=iqr_multiplier)
                    else:
                        result = detect_outliers_Z_Score(series, bound=zscore_threshold)

                    if result["outliers_count"] > 0:
                        issues.append({
                            "Column": column,
                            "Issue": f"Potential Outliers ({detection_method})",
                            "Details": (
                                f"{result['outliers_count']} outliers found "
                                f"({result['outliers_percentage']:.1f}%)"
                            ),
                            "Severity": "Low"
                        })

                except ValueError:
                    continue

    return pd.DataFrame(issues, columns=["Column", "Issue", "Details", "Severity"])