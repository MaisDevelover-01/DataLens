from datetime import datetime
import pandas as pd

def create_history_entry(operation, before_df, after_df, column=None, method=None, affected_count=None):
    if not isinstance(before_df, pd.DataFrame):
        raise TypeError("before_df must be a pandas dataframe.")
    if not isinstance(after_df, pd.DataFrame):
        raise TypeError("after_df must be a pandas dataframe.")

    #get column data types befor and after conversion\
    dtypes_before = (str(before_df[column].dtype)
        if column in before_df.columns else "-"
        ) if column is not None else "-"
    
    dtypes_after = (str(after_df[column].dtype)
        if column in after_df.columns else "-"          
        ) if column is not None else "-"

    entry = {
        "Time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "Operation": operation,
        "Column": column if column is not None else "All Columns",
        "Method": method if method is not None else "-",
        "Affected Count": (int(affected_count)if affected_count is not None else "-"), 
        "Rows Before": len(before_df),
        "Rows After": len(after_df),
        "Missing Before": int(before_df.isna().sum().sum()),
        "Missing After": int(after_df.isna().sum().sum()),
        "Duplicate Before": int(before_df.duplicated().sum()),
        "Duplicate After": int(after_df.duplicated().sum()),
        "Data Type Before": dtypes_before,
        "Data Type After": dtypes_after
    }
    return entry

def create_dataset_comparison(original_df, cleaned_df):
    if not isinstance(original_df, pd.DataFrame):
        raise TypeError("Original dataset must be a pandas DataFrame")
    if not isinstance(cleaned_df, pd.DataFrame):
        raise TypeError("Cleaned dataset must be a pandas DataFrame")

    def get_summary(dataframe):
        total_cells = dataframe.size
        missing_count = int(dataframe.isna().sum().sum())
        missing_percentage = (missing_count / total_cells * 100 if total_cells > 0 else 0)
        completeness = (100 - missing_percentage if total_cells > 0 else 0)
        return {
            "Rows": len(dataframe),
            "Columns": len(dataframe.columns),
            "Missing Values": missing_count,
            "Missing Percentage (%)": round(missing_percentage, 2),
            "Completeness (%)": round(completeness, 2),
            "Dubplicate Rows": int(dataframe.duplicated().sum()) 
        }
    before = get_summary(original_df)
    after = get_summary(cleaned_df)
    comparison =[]

    for metric in before:
        comparison.append({
            "Metric": metric,
            "Before": before[metric],
            "After": after[metric],
            "Difference": round(after[metric] - before[metric], 2)
        })

    return pd.DataFrame(comparison)