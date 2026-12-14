import math
import pandas as pd
import numpy as np
import plotly.express as px


def get_numeric_columns(df):
    """Return numerical column names, excluding boolean columns."""
    return [
        col
        for col in df.select_dtypes(include="number").columns
        if not pd.api.types.is_bool_dtype(df[col])
    ]

def _safe_float(value):
    """Convert a numerical result to float, returning None for non-finite values."""
    value = float(value)
    return value if math.isfinite(value) else None

def calculate_statistics(series):
    """Calculate descriptive statistics for a numerical pandas Series."""
    data = pd.to_numeric(series, errors="coerce").dropna()
    if data.empty:
        return None

    count = int(data.count())
    modes = data.mode().tolist()

    return {
        "count": count,
        "mean": _safe_float(data.mean()),
        "median": _safe_float(data.median()),
        "mode": [_safe_float(value) for value in modes],
        "std": _safe_float(data.std()) if count > 1 else None,
        "variance": _safe_float(data.var()) if count > 1 else None,
        "min": _safe_float(data.min()),
        "max": _safe_float(data.max()),
        "q1": _safe_float(data.quantile(0.25)),
        "q2": _safe_float(data.quantile(0.50)),
        "q3": _safe_float(data.quantile(0.75)),
        "skewness": _safe_float(data.skew()) if count >= 3 else None,
        "kurtosis": _safe_float(data.kurt()) if count >= 4 else None,
    }

def create_histogram(series, column_name, bins=20):
    """Create an interactive histogram using Plotly Express."""
    data = series.dropna()
    fig = px.histogram(
        x=data,
        nbins=bins,
        title=f"Distribution of {column_name}",
    )
    fig.update_layout(xaxis_title=column_name, yaxis_title="Frequency")
    return fig

def create_box_plot(series, column_name):
    """Create an interactive box plot."""
    data = series.dropna()
    fig = px.box(
        x=data,
        points="outliers",
        title=f"Box Plot of {column_name}",
    )
    fig.update_layout(xaxis_title=column_name, yaxis_title="")
    return fig

def get_categorical_column(df):
    #return the name of categorical column Includes obkject, string, category, boolean
    return df.select_dtypes(include=["object", "string", "category", "bool"]).columns.tolist()

def calculate_category_frequency(series, top_n=20):
    """Calculate category counts and percentages, with missing values included."""
    if not isinstance(series, pd.Series):
        raise TypeError("Input must be a pandas Series.")
    if not isinstance(top_n, int) or isinstance(top_n, bool) or top_n < 1:
        raise ValueError("top_n must be at least 1.")

    values = series.astype("string").fillna("Missing")
    if values.empty:
        return pd.DataFrame(columns=["Category", "Count", "Percentage"])

    counts = values.value_counts(dropna=False)
    top_counts = counts.head(top_n).copy()

    # Combine all lower-frequency categories into a single row.
    other_count = int(counts.iloc[top_n:].sum())
    if other_count > 0:
        top_counts.loc["Other (remaining)"] = other_count

    total_count = len(values)
    frequency_df = pd.DataFrame({
        "Category": top_counts.index.astype(str),
        "Count": top_counts.values.astype(int),
        "Percentage": (top_counts.values / total_count * 100).round(2),
    })
    return frequency_df

def create_categorical_bar_chart(series, column_name, top_n=20):
    """Create a horizontal bar chart for categorical values."""
    frequency_df = calculate_category_frequency(series, top_n)
    fig = px.bar(
        frequency_df,
        x="Count",
        y="Category",
        orientation="h",
        text="Count",
        title=f"Category Frequency of {column_name}",
    )
    fig.update_layout(
        xaxis_title="Frequency",
        yaxis_title=column_name,
        yaxis={"categoryorder": "total ascending"},
    )
    return fig

def create_categorical_pie_chart(series, column_name, top_n=10):
    """Create a pie chart for categorical values."""
    frequency_df = calculate_category_frequency(series, top_n)
    fig = px.pie(
        frequency_df,
        names="Category",
        values="Count",
        title=f"Category Distribution of {column_name}",
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    return fig

def calculate_correlation_matrix(df, columns=None, method="pearson"):
    """
    Calculate the correlation matrix for selected numerical columns.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")
    if method not in ["pearson", "spearman"]:
        raise ValueError("Method must be Pearson or Spearman.")
    if columns is None:
        columns = get_numeric_columns(df)
    if len(columns) < 2:
        raise ValueError("Select at least two numerical columns.")
    # Validate selected columns
    for column in columns:
        if column not in df.columns:
            raise ValueError(f"Column '{column}' does not exist.")
        if column not in get_numeric_columns(df):
            raise TypeError(
                f"Column '{column}' is not numerical."
            )
    # Prepare selected data
    data = df[columns].copy()
    data = data.replace([np.inf, -np.inf], np.nan)

    # Remove columns with insufficient variation
    valid_columns = [
        col for col in data.columns
        if data[col].notna().sum() >= 2
        and data[col].nunique(dropna=True) > 1
    ]

    if len(valid_columns) < 2:
        raise ValueError("At least two columns with valid and varying values are required.")

    correlation_matrix = data[valid_columns].corr(method=method)
    return correlation_matrix

def create_correlation_heatmap(correlation_matrix, method="pearson"):
    """
    Create an interactive correlation heatmap.
    """
    if correlation_matrix.empty:
        raise ValueError("Correlation matrix is empty.")

    fig = px.imshow(
        correlation_matrix,
        text_auto=".2f",
        aspect="auto",
        color_continuous_scale="RdBu_r",
        zmin=-1,
        zmax=1,
        title=f"{method.capitalize()} Correlation Heatmap"
    )
    fig.update_layout(
        height=max(450, 45 * len(correlation_matrix)),
        xaxis_title="Columns",
        yaxis_title="Columns"
    )
    return fig

def create_scatter_plot(df, x_column, y_column, max_points=5000):
    """
    Create an interactive scatter plot for two numerical columns.
    Samples large datasets to improve performance.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")
    if x_column not in df.columns or y_column not in df.columns:
        raise ValueError("Selected columns do not exist.")
    if x_column == y_column:
        raise ValueError("Please select two different columns.")

    numeric_columns = get_numeric_columns(df)
    if x_column not in numeric_columns or y_column not in numeric_columns:
        raise TypeError("Both columns must be numerical.")
    if max_points < 1:
        raise ValueError("max_points must be positive.")

    # Select and prepare data
    data = df[[x_column, y_column]].copy()
    data = data.replace([np.inf, -np.inf], np.nan)

    # Remove rows with missing values in either selected column
    data = data.dropna()
    total_count = len(data)

    if total_count == 0:
        raise ValueError("No valid rows available for scatter plot.")

    # Sample large datasets
    if total_count > max_points:
        data = data.sample(n=max_points, random_state=42)

    fig = px.scatter(
        data,
        x=x_column,
        y=y_column,
        opacity=0.65,
        title=f"{y_column} vs {x_column}"
    )
    fig.update_layout(
        xaxis_title=x_column,
        yaxis_title=y_column,
        height=550
    )
    return fig, total_count, len(data)