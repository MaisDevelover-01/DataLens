import streamlit as st
import pandas as pd
from datalens.quality import (get_quality_summary, get_column_quality, get_constant_columns,
     get_missing_value_analysis, get_duplicate_analysis, get_column_profile, detect_data_issues,
     get_outlier_details)


st.title("Data Quality 🔍")
st.write("Analyze the quality of your dataset.")

if "original_df" not in st.session_state:
    st.info("Please upload a dataset first")
    st.stop()

df = st.session_state.cleaned_df

if df is None:
    st.info("Please upload a dataset first.")
    st.stop()

# Calculate quality metrics
summary = get_quality_summary(df)

# Display general metrics
st.subheader("Quality Overview")

col1, col2, col3= st.columns(3)
col1.metric("Total Cell", f"{summary['total_cells']:,}")
col2.metric("Total Rows", f"{summary['total_rows']:,}")
col3.metric("Total Columns", f"{summary['total_columns']:,}")

st.divider()
col1, col2, col3 =st.columns(3)
col1.metric("Complete Cells",         
    f"{summary['complete_cells']:,}",
    f"{summary['completeness_percentage']:.1f}% complete",
    delta_color="green"
    )
col2.metric("Missing Cells",
    f"{summary['missing_cells']:,}",
    f"{summary['missing_percentage']:.1f}% missing", 
    delta_color="inverse"
)
col3.metric("Duplicate Rows",
    f"{summary['duplicate_rows']:,}",
    f"{summary['duplicate_percentage']:.1f}% duplicate",
    delta_color="inverse"
)
#Missing values Analysis
st.divider()
st.subheader("Missing Values Analysis")
missing_analysis = get_missing_value_analysis(df)

missing_report= missing_analysis["report"]
#general missing values mitric
col1, col2 = st.columns(2)
col1.metric("Rows with Missing Values", f"{missing_analysis['rows_with_missing']:,}")
col2.metric("Rows with Missing (%)", f"{missing_analysis['rows_missing_percentage']:,}")
#filter columns that contain missing values 
columns_with_missing = missing_report[missing_report["Missing Values"] > 0]

if not columns_with_missing.empty:
    st.write("**Missing Values by Column**")
    #bar chart
    chart_data = columns_with_missing.set_index("Column")[["Missing (%)"]]
    st.bar_chart(chart_data)
    #Detailed report
    st.write("**Detailed Missing Values REport**")
    st.dataframe(
        columns_with_missing,
        hide_index=True,
        width="stretch"
    )
else:
    st.success("No missing values found in the dataset")

#duplicate Analysis
st.divider()
st.subheader("Duplicate Analysis")
st.write(
    "Analyze duplicate rows across the entire dataset "
    "or based on selected columns"
)
#select colmn for duplicate datection
selected_columns = st.multiselect(
    "Select columns to check for duplication",
    options=df.columns.tolist(),
    help="Leave empty to check duplicates across all columns."
    )
#run duplicate analysis
if selected_columns:
    duplicate_analysis = get_duplicate_analysis(df, subset=selected_columns)
    analysis_type = "Selected Columns"
else:
    duplicate_analysis = get_duplicate_analysis(df)
    analysis_type = "Full Row"

st.caption(f"Analysis Type: {analysis_type}")
#display metrics
col1, col2, col3 = st.columns(3)
col1.metric("Duplicate Count", f"{duplicate_analysis['duplicate_count']:,}")
col2.metric("Rows Involved", f"{duplicate_analysis['rows_involved']:,}")
col3.metric("Duplicate Percentage", f"{duplicate_analysis['duplicate_percentage']:.1f}%")
#Display duplicate rows
st.divider()
duplicate_rows = duplicate_analysis["duplicate_rows"]
if not duplicate_rows.empty:
    st.warning(f"{len(duplicate_rows)} rows belong to duplicate groups.")
    st.write("**Duplicate Rows Preview**")
    st.dataframe(duplicate_rows, width="stretch")
else:
    st.success("No duplicate rows found.")

st.divider()
st.subheader("Outlier Detection Settings")
detection_method = st.selectbox(
    "Seltect Detection Algorithm", 
    ["IQR", "Z-Score", "Both"],
    index=2,
    key="quality_outlier_method"
)

iqr_multiplier = 1.5
zscore_threshold = 3.0

col1, col2 = st.columns(2)
if detection_method in ["IQR", "Both"]:
    with col1: iqr_multiplier = st.slider(
        "IQR Multiplier",
        min_value=0.5,
        max_value=3.0,
        value=1.5,
        step=0.1,
        key="quality_iqr_multiplier"
    )
if detection_method in ["Z-Score", "Both"]:
    with col2:
        zscore_threshold = st.slider(
            "Z-Score Threshold",
            min_value=1.0,
            max_value=5.0,
            value=3.0,
            step=0.1,
            key="quality_zscore_threshold"
        )
#Generate Outlier REport,
outlier_report = get_outlier_details(df, method=detection_method, iqr_multiplier=iqr_multiplier, zscore_threshold=zscore_threshold)
#outlier details
st.divider()
st.subheader("Outlier Details")
st.write("Explore detected outliers, thier frequency and detection boundries.")
if detection_method in ["IQR", "Both"]:
    st.caption(f"IQR Multiplier: {iqr_multiplier}")
if detection_method in ["Z-Score", "Both"]:
    st.caption(f"Z-Score Threshold: {zscore_threshold}")
if not outlier_report.empty:
    #Summary
    col1, col2 = st.columns(2)
    col1.metric("Detection Results", f"{len(outlier_report):,}")
    col2.metric("Affected Columns", f"{outlier_report['Column'].nunique():,}")
    st.divider()

    #selelc column
    selected_outlier_column = st.selectbox(
        "Select a Column",
        options=outlier_report['Column'].unique().tolist(),
        key="outlier_column_selector"
    )
    column_report = outlier_report[outlier_report["Column"] == selected_outlier_column]

    #select algorithm results
    available_methods = column_report["Method"].drop_duplicates().tolist()

    selected_method = st.selectbox(
        "Select Detection Result",
        options=available_methods,
        key="outlier_method_selector"
    )
    selected_result = column_report[
        column_report["Method"] == selected_method].iloc[0]
    
    selected_result =column_report[column_report["Method"] == selected_method].iloc[0]

    #detection Metrics
    col1, col2, col3 = st.columns(3)
    col1.metric("Outlier Count", f"{selected_result['Outlier Count']:,}")
    col2.metric("Lower Bound", f"{selected_result['Lower Bound']:,.2f}")
    col3.metric("Upper Bound", f"{selected_result['Upper Bound']:,.2f}")
    st.caption(f"Metthod: {selected_method} | Outlier Percentage: {selected_result['Outlier (%)']:.2f}")

    #Outlier Values
    # Display Outlier Values
    st.write("**Detected Outlier Values**")

    outlier_values = selected_result["Outlier Values"]

    if outlier_values:

        outlier_values = selected_result["Outlier Values"]
        outlier_indices = selected_result["Outlier Indices"]

        outlier_value_df = pd.DataFrame({
            "Index": outlier_indices,
            "Outlier Value": outlier_values
        })

        st.dataframe(
            outlier_value_df,
            hide_index=True,
            width="stretch"
        )
    else:
        st.info("No outlier values available.")
else:
    st.success("No potential outliers detected with the selected settings.")

#column Profiling
st.divider()
st.subheader("Column Profiling")
st.write("Explore detaioed statictics and characteristics of individual columns.")

if df.shape[1] > 0:
    selected_column = st.selectbox("Select a column to analyze", options=df.columns.tolist())
    profile = get_column_profile(df, selected_column)

    st.write("**General Information**")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Data Type", f"{profile['data_type']}")
    col2.metric("Total Values", f"{profile['total_values']:,}")
    col3.metric("Missing Values", f"{profile['missing_values']:,}")
    col4.metric("Unique Values", f"{profile['unique_values']:,}")
    st.divider()
    #numeric profile
    if pd.api.types.is_numeric_dtype(df[selected_column]):
        st.write("**Numeric Statistics**")
        if "mean" in profile:
            col1, col2, col3 = st.columns(3)
            col1.metric("Mean", f"{profile['mean']:,.2f}")
            col2.metric("Median", f"{profile['median']:,.2f}")
            col3.metric("Std. Devision", f"{profile['std']:,.2f}")
            col1, col2, col3 = st.columns(3)
            col1.metric("Minimum", f"{profile['min']:,.2f}")
            col2.metric("Maximum", f"{profile['max']:,.2f}")
            col3.metric("Range",f"{profile['max'] - profile['min']:,.2f}")

            st.write("**Qurtiles**")
            qurtile_data = pd.DataFrame({
                "Statistics": ["Q1 (25%)", "Median (50%)", "Q3 (75%)"],
                "Value": [profile["q1"], profile["median"], profile["q3"]]
            })
            st.dataframe(qurtile_data, hide_index=True, width="stretch")
        else:
            st.info("This column contains no numerical values.")
    #date time profile
    elif pd.api.types.is_datetime64_any_dtype(df[selected_column]):
        st.write("**Data Statistics**")
        if "erliest" in profile:
            col1, col2 = st.columns(2)
            col1.metric("Erliest Date", str(profile["erliest"]))
            col2.metric("Latest Date", str(profile["latest"]))
        else:
            st.info("This column contains no valid dates.")
    #categorical / text / boolean
    else:
        st.write("**Categorical Statistics**")
        if "most_frequent" in profile:
            col1, col2 = st.columns(2)
            col1.metric("Most Frequent Value", str(profile["most_frequent"]))
            col2.metric("Frequency", f"{profile['most_frequent_count']:,}")
            
            st.write("**Top 10 Values**")
            top_values = (
                df[selected_column]
                .value_counts(dropna=True)
                .head(10)
                .rename_axis("Value")
                .reset_index(name="Count")
            )
            st.dataframe(top_values, hide_index=True, width="stretch")
        else:
            st.info("This column contains no valid values.")
else:
    st.info("The dataset has no columns")

# Display column quality
st.divider()
st.subheader("Column Quality")
if df.shape[1] > 0:
    quality_report = get_column_quality(df)
    st.dataframe(quality_report,hide_index=True, width="stretch")
else:
    st.info("The dataset has no columns.")

# --------------------------------------------------
#Constant Columns
st.divider()
st.subheader("Constant Columns")
constant_columns = get_constant_columns(df)

if constant_columns:
    st.warning(f"{len(constant_columns)} constant columns detected.")

    st.dataframe(
        pd.DataFrame({
            "Column": constant_columns,
            "Value": [df[column].dropna().iloc[0] for column in constant_columns] 
        }),
        hide_index=True,
        width="stretch"
    )
else:
    st.success("No constant columns detected.")

#Data issue detection
st.divider()
st.subheader("Data Issues Detection")
st.write("Automatically detect potentioa data quality issues across your dataset")

issues_report = detect_data_issues(df, method=detection_method, iqr_multiplier=iqr_multiplier, zscore_threshold=zscore_threshold)
if not issues_report.empty:
    #issue summara
    st.write("**Issue Summary**")
    issue_counts =(issues_report["Issue"].value_counts())

    col1, col2, col3 = st.columns(3)
    col1.metric("Total Issues", f"{len(issues_report):,}")
    col2.metric("Affected Columns", f"{issues_report['Column'].nunique():,}")
    col3.metric("High Severity", f"{(issues_report['Severity'] == 'High').sum():,}")
    st.divider()
    #issue distribution
    st.write("**Issues by Type**")
    st.bar_chart(issue_counts)
    #detailed report
    st.write("**Detailed Issues Report**")
    st.dataframe(issues_report, hide_index=True, width="stretch")
else:
    st.success("N potentioal data quality issues detected.")