from datetime import datetime

def create_history_entry(operation, before_df, after_df, column=None, method=None, affected_count=None):
    #get data types befor and after conversion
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