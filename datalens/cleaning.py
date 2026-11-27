import pandas as pd

def fill_missing_values(df, column, strategy, value=None):
    if column not in df.columns:
        raise ValueError("Column does not exist.")

    result = df.copy() #Don't want to change the og dataset
    missing_count = int(result[column].isna().sum())
    if missing_count == 0:
        return result, 0

    valid_values = result[column].dropna() 
    # Mean Imputation
    if strategy == "mean":
        if not pd.api.types.is_numeric_dtype(result[column]):
            raise TypeError("Mean requires numerical data.")
        
        if valid_values.empty:
            raise ValueError("No valid values available.")

        fill_value = valid_values.mean()

    # Median Imputation
    elif strategy == "median":
        if not pd.api.types.is_numeric_dtype(result[column]):
            raise TypeError("Median requires numerical data.")

        if valid_values.empty:
            raise ValueError("No valid values available.")

        fill_value = valid_values.median()

    # Mode Imputation
    elif strategy == "mode":
        modes = valid_values.mode()
        if modes.empty:
            raise ValueError("No valid values available.")

        fill_value = modes.iloc[0]

    # Custom Value Imputation
    elif strategy == "constant":
        if value is None:
            raise ValueError("A replacement value is required.")

        fill_value = value

    # Drop Rows
    elif strategy == "drop_rows":
        result = result.dropna( subset=[column]).copy()
        removed_rows = len(df) - len(result)
        return result, removed_rows

    else:
        raise ValueError("Invalid cleaning strategy.")

    result[column] = result[column].fillna(fill_value)
    return result, missing_count

def count_duplicate_rows(df, subset=None):
    return int(df.duplicated(subset=subset).sum())

def remove_duplicate_rows(df, subset=None, keep="first"):
    result = df.drop_duplicates(subset=subset, keep=keep).copy()
    removed_count = len(df) - len(result)
    return result, removed_count

def detect_outliers_IQR(series, multiplier = 1.5):
    if not isinstance(series, pd.Series):
        raise TypeError("Input must be a panda Series.")
    
    if not pd.api.types.is_numeric_dtype(series) or pd.api.types.is_bool_dtype(series):
        raise TypeError("Outliers requires numerical data.")
    
    valid_series = series.dropna() #before calculating the loutliers drop the missing values for accuracy
    if valid_series.empty:
        raise ValueError("No valid numeric data avalible.")

    q1 = valid_series.quantile(0.25)
    q2 = valid_series.quantile(0.5)
    q3 = valid_series.quantile(0.75)
    iqr = q3 - q1
    lower_bound = q1 - (iqr * multiplier)
    upper_bound = q3 + (iqr * multiplier)
    outliers = valid_series[(valid_series < lower_bound) | (valid_series > upper_bound)]
    total_count = len(valid_series)
    outliers_count = len(outliers)
    outliers_percentage = (outliers_count / total_count) * 100

    return{
        "q1" : q1,
        "q3" : q3,
        "iqr" : iqr,
        "lower_bound" : lower_bound,
        "upper_bound" : upper_bound,
        "Median" : q2,
        "outliers" : outliers,
        "outliers_count" : outliers_count,
        "outliers_percentage" : outliers_percentage,
        "total_count" : total_count
    }

def detect_outliers_Z_Score(series, bound =3):
    if not isinstance(series, pd.Series):
        raise TypeError("Input must be a panda Series.")
    
    if not pd.api.types.is_numeric_dtype(series) or pd.api.types.is_bool_dtype(series):
        raise TypeError("Outliers requires numerical data.")

    valid_series = series.dropna() 
    if valid_series.empty:  
        raise ValueError("No valid numeric data available.")

    if len(valid_series) < 2:
        raise ValueError("At least two valid values are required.")

    mean = valid_series.mean()
    std_dev = valid_series.std() #define the standard deviation of the series
    if std_dev == 0:
        raise ValueError("Standard deviation is zero. Zscore can't be calculated.")
    z_scores = (valid_series - mean) / std_dev
    outliers = valid_series[abs(z_scores) > bound] #abs is used to get the absolute value of the z-scores, and we filter the series to get the outliers based on the specified bound
    lower_bound = mean - (bound * std_dev)
    upper_bound = mean + (bound * std_dev)
    total_count = len(valid_series)
    outliers_count = len(outliers)
    outliers_percentage = (outliers_count / total_count) * 100

    return {
        "mean": mean,
        "std_dev": std_dev,
        "lower_bound" : lower_bound,
        "upper_bound" : upper_bound,
        "z_scores": z_scores,
        "outliers": outliers,
        "outliers_count": outliers_count,
        "outliers_percentage": outliers_percentage,
        "total_count": total_count
    }
