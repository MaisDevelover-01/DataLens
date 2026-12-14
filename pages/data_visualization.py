import streamlit as st
import pandas as pd
from datalens.visualization import ( 
    get_numeric_columns, calculate_statistics, create_histogram, create_box_plot,
    get_categorical_column, calculate_category_frequency, create_categorical_bar_chart, create_categorical_pie_chart,
    calculate_correlation_matrix, create_correlation_heatmap, create_scatter_plot
    )

st.title("Data Visualization 📊")
st.write("Explore statistical information and data distributions.")

if "original_df" not in st.session_state:
    st.info("Please upload a dataset first")
    st.stop()

#dataset validation
df =st.session_state.get("cleaned_df")

if df is None:
    st.info("Please upload a dataset first.")
    st.stop()

if not isinstance(df, pd.DataFrame):
    st.info("Please upload a dataset first.")

# --------------------------------------------------
# numerical analysis
st.header("Numerical Analysis")
numeric_columns = get_numeric_columns(df)

if not numeric_columns:
    st.info("No numerical columns found in this dataset.")
else:
    selected_column = st.selectbox("Select a numerical column:", numeric_columns, key="visualization_column")

    # Calculate statistics
    statistics = calculate_statistics(df[selected_column])

    if statistics is None:
        st.warning("This column has no valid numerical values.")
    else:

        def format_stat(value):
            if value is None:
                return "N/A"
            return f"{value:,.2f}"

        #Statistical Summary
        st.divider()
        st.subheader("Descriptive Statistics")

        col1, col2, col3 = st.columns(3)
        col1.metric("Count", f"{statistics["count"]:,}")
        col2.metric("Mean", f"{statistics["mean"]:,.2f}")
        col3.metric("Mode",
            (
                ", ".join(format_stat(value) for value in statistics["mode"][:3])
                if statistics["mode"] else "N/A"
            )
        )

        col1, col2, col3 = st.columns(3)
        col1.metric("Standard Devision", format_stat(statistics["std"]))
        col2.metric("Variance", format_stat(statistics["variance"]))
        col3.metric("Skewness", format_stat(statistics["skewness"]))

        col1, col2, col3 = st.columns(3)
        col1.metric("Q1", format_stat(statistics["q1"]))
        col2.metric("Q2 (Median)", format_stat(statistics["q2"]))
        col3.metric("Q3", format_stat(statistics["q3"]))

        col1, col2, col3 = st.columns(3)
        col1.metric("Minimum", format_stat(statistics["min"]))
        col2.metric("Maximum", format_stat(statistics["max"]))
        col3.metric("Kurtosis", format_stat(statistics["kurtosis"]))

        # Histogram
        st.divider()
        st.subheader("Hostogram")
        bins =st.slider(
            "Number of bins",
            min_value=5,
            max_value=100,
            value=20,
            step=5
            )
        histogram_fig = create_histogram(df[selected_column], selected_column, bins)
        st.plotly_chart(histogram_fig, width="stretch")

        #Box Plot
        st.divider()
        st.subheader("Box Plot")
        box_fig = create_box_plot(df[selected_column], selected_column)
        st.plotly_chart(box_fig, width="stretch")

# --------------------------------------------------
#categorical analysis
st.divider()
st.header("Categorical Analysis")
categorical_columns = get_categorical_column(df)
if not categorical_columns:
    st.info("No categorical columns found in this dataset.")
else:
    selected_category = st.selectbox(
        "Select a categorical column:",
        categorical_columns,
        key="categorical_columns"
    )
    selected_series = df[selected_category]
    #basic category info
    unique_count = selected_series.nunique(dropna=True)
    missing_count = int(selected_series.isna().sum())
    valid_values = selected_series.dropna().astype("string")
    if valid_values.empty:
        most_frequent = "N/A"
        most_frequent_count = 0
    else:
        category_count = valid_values.value_counts()
        most_frequent = str(category_count.index[0])
        most_frequent_count =int(category_count.iloc[0])

    st.slider("Category Summary")
    col1, col2, col3 = st.columns(3)
    col1.metric("Unique Categories", f"{unique_count}")
    col2.metric("Missing Values", f"{missing_count:,}")
    col3.metric("Most Frequent Category", most_frequent, help=f"{most_frequent_count,} occurrences")
    
    #select number of categories
    st.divider()
    top_n = st.slider(
        "Number of Categories to Display",
        min_value=5,
        max_value=50,
        value=10,
        step=5,
        key="category_top_n"
    )
    #frequency Distribution
    frequency_df = calculate_category_frequency(selected_series, top_n)
    st.subheader("Frequency Distribution")
    st.dataframe(frequency_df, width="stretch", hide_index=True)
    #categorical chart
    st.divider()
    st.subheader("Categorical Visualization")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### Bar Chart")
        bar_fig = create_categorical_bar_chart(selected_series, selected_category, top_n)
        st.plotly_chart(bar_fig, width="stretch")
    with col2:
        st.markdown("### Pie Chart")
        pie_fig = create_categorical_pie_chart(selected_series, selected_category, top_n)
        st.plotly_chart(pie_fig, width="stretch")


# --------------------------------------------------
# 3. Correlation Analysis
st.divider()
st.header("Correlation Analysis")
if len(numeric_columns) < 2:
    st.info("At least two numerical columns are required for correlation analysis.")
else:
    # Select columns
    default_columns = numeric_columns[:min(10, len(numeric_columns))]
    selected_corr_columns = st.multiselect(
        "Select columns for correlation:",
        numeric_columns,
        default=default_columns,
        key="correlation_columns"
    )
    # Select correlation method
    correlation_method = st.selectbox("Correlation Method", ["Pearson", "Spearman"], key="correlation_method")

    if len(selected_corr_columns) < 2:
        st.warning("Please select at least two numerical columns.")
    elif len(selected_corr_columns) > 20:
        st.warning(
            "Please select at most 20 columns to keep the heatmap readable."
        )
    else:
        try:
            correlation_matrix = calculate_correlation_matrix(df, selected_corr_columns, correlation_method.lower())
            st.subheader("Correlation Heatmap")
            correlation_fig = create_correlation_heatmap(correlation_matrix, correlation_method.lower())
            st.plotly_chart(correlation_fig, width="stretch")
            with st.expander("View Correlation Values"):
                st.dataframe(correlation_matrix.style.format("{:.2f}"), width="stretch")

        except (ValueError, TypeError) as error:
            st.warning(str(error))
            
# --------------------------------------------------
# 4. Scatter Plot
st.divider()
st.header("Scatter Plot")
if len(numeric_columns) < 2:
    st.info("At least two numerical columns are required for Scatter Plot.")
else:
    col1, col2 = st.columns(2)
    with col1:
        x_column = st.selectbox(
            "Select X-axis:",
            numeric_columns,
            index=0,
            key="scatter_x_column"
        )
    y_options = [
        col for col in numeric_columns
        if col != x_column
    ]
    with col2:
        y_column = st.selectbox(
            "Select Y-axis:",
            y_options,
            index=0,
            key="scatter_y_column"
        )
    try:
        scatter_fig, total_points, displayed_points = (
            create_scatter_plot(
                df,
                x_column,
                y_column,
                max_points=5000
            )
        )
        st.caption(
            f"Showing {displayed_points:,} points "
            f"out of {total_points:,} valid rows."
        )
        st.plotly_chart(scatter_fig, width="stretch")

    except (ValueError, TypeError) as error:
        st.warning(str(error))
