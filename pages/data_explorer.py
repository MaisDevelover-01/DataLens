import streamlit as st
import pandas as pd
import numpy as np

st.title("Data Explorer")
st.write("Explore, search and filter your dataset.")

if ("original_df" not in st.session_state or st.session_state.original_df is None):
    st.info("Please load a dataset from the Home page first.")
    st.stop()

df = st.session_state.original_df.copy()
st.divider()
st.subheader("Dataset Overview")

col1, col2 = st.columns(2)
col1.metric("Rows", f"{df.shape[0]:,}")
col2.metric("Columns", f"{df.shape[1]:,}")
st.divider()
#Reset filters
if st.button("Reset All Filters", key="explorer_reset_all"):
    keys_to_reset =[
        "explorer_seledted_columns",
        "explorer_search",
        "explorer_numeric_filter_columns",
        "explorer_categorical_filter_columns",
        "explorer_sort_column",
        "explorer_sort_descending"
    ]
    for key in list(st.session_state.keys()):
        if (key in keys_to_reset or key.startswith("explorer_numeric_range_")
            or key.startswith("explorer_categorical_values")):
            del st.session_state[key]

    st.rerun()

active_filters = []

st.divider()
st.subheader("Explore Your Dataset")
#column selection
all_columns = df.columns.tolist()
selected_columns = st.multiselect(
    "Select Columns to Display",
    options=all_columns,
    default=all_columns,
    key="explorer_selected_collumns"
)
if selected_columns:
    #search
    search_quary = st.text_input(
        "Search Dataset",
        placeholder="Search for a value...",
        key="explorer_search"
    )
    if search_quary.strip():
        active_filters.append(f"Search: {search_quary}")
    #filter Data
    filtered_df = df[selected_columns].copy()
    if search_quary.strip():
        search_mask = pd.Series(False, index=filtered_df.index)
        
        for column in selected_columns:
            matches = (
                filtered_df[column].astype("string").str.contains(
                    search_quary, case=False, na=False, regex=False
                )
            )
            search_mask |= matches

        filtered_df = filtered_df[search_mask]

    #sorting
    st.subheader("Sort Data")
    col1, col2 = st.columns(2)
    with col1:
        sort_column = st.selectbox(
            "Sort By", 
            options=["None"] + selected_columns,
            key="explorer_sort_column"
        )
    with col2:
        sort_descending = st.checkbox(
            "Decending Order",
            value="False",
            key="explorer_sort_descending"
        )
    #apply sorting
    if sort_column != "None":
        try:
            filtered_df = filtered_df.sort_values(
                by=sort_column,
                ascending=not sort_descending,
                na_position="last",
                kind="stable"
            ) 
        except (TypeError, ValueError) as error:
            st.warning(f"Could not sort this column: {error}")
    #Result Overview
    col1, col2 = st.columns(2)
    col1.metric("Displayed Rows", f"{len(filtered_df):,}")
    col2.metric("Displayed Columns", f"{len(selected_columns):,}")
    #desplay table
    st.dataframe(filtered_df, hide_index=True, width="stretch")
else:
    st.info("Please Select at least one column to display.")

# Advanced Filters
with st.expander("Advanced Filters", expanded=False):

    # 1. Numeric Filterin
    st.subheader("Numeric Filters")
    numeric_columns = [
        column for column in selected_columns
        if (
            (
                pd.api.types.is_integer_dtype(df[column])
                or pd.api.types.is_float_dtype(df[column])
            )
            and not pd.api.types.is_bool_dtype(df[column])
        )
    ]

    selected_numeric_filters = st.multiselect(
        "Select Numeric Columns",
        options=numeric_columns,
        key="explorer_numeric_filter_columns"
    )

    for i, column in enumerate(selected_numeric_filters):

        numeric_values = pd.to_numeric(df[column], errors="coerce").dropna()
        numeric_values = numeric_values[np.isfinite(numeric_values)]

        if numeric_values.empty:
            st.info(f"No valid numeric values in {column}.")
            continue

        min_value = numeric_values.min()
        max_value = numeric_values.max()

        if min_value == max_value:
            st.caption(
                f"{column}: All valid values are equal to {min_value}.")
            continue

        # Integer or Float Range
        if pd.api.types.is_integer_dtype(df[column]):
            min_value = int(min_value)
            max_value = int(max_value)
            step = 1

        else:
            min_value = float(min_value)
            max_value = float(max_value)
            step = (max_value - min_value) / 100

        selected_range = st.slider(
            f"Filter {column}",
            min_value=min_value,
            max_value=max_value,
            value=(min_value, max_value),
            step=step,
            key=f"explorer_numeric_range_{i}"
        )
        if selected_range != (min_value, max_value):
            active_filters.append(f"{column}: {selected_range[0]} to {selected_range[1]}") 
        # Apply Numeric Filter
        current_values = pd.to_numeric(
            filtered_df[column],
            errors="coerce"
        )

        mask = (
            current_values.between(selected_range[0], selected_range[1])
        )
        filtered_df = filtered_df.loc[mask]

    st.divider()
    # 2. Categorical Filtering
    st.subheader("Categorical Filters")
    categorical_columns = [
        column for column in selected_columns
        if (
            pd.api.types.is_object_dtype(df[column])
            or pd.api.types.is_string_dtype(df[column])
            or isinstance(df[column].dtype, pd.CategoricalDtype)
            or pd.api.types.is_bool_dtype(df[column])
        )
    ]
    selected_categorical_filters = st.multiselect(
        "Select Categorical Columns",
        options=categorical_columns,
        key="explorer_categorical_filter_columns"
    )

    for i, column in enumerate(selected_categorical_filters):
        unique_values = (df[column].dropna().drop_duplicates().tolist())

        if len(unique_values) > 100:
            st.info(f"{column} has {len(unique_values):,} unique values.")
            continue

        selected_values = st.multiselect(
            f"Select Values in {column}",
            options=unique_values,
            key=f"explorer_categorical_values_{i}"
        )

        if selected_values:
            # Apply Filter
            mask = filtered_df[column].isin(selected_values)
            filtered_df = filtered_df.loc[mask]
            # Add to Active Filters
            active_filters.append(
                f"Categorical | {column}: "
                f"{', '.join(map(str, selected_values))}"
            )

 # Filter Summary

st.divider()
st.subheader("Filter Summary")

total_rows = len(df)
result_rows = len(filtered_df)
removed_rows = total_rows - result_rows

col1, col2, col3 = st.columns(3)

col1.metric("Original Rows", f"{total_rows:,}")
col2.metric("Filtered Rows", f"{result_rows:,}")
col3.metric("Removed Rows", f"{removed_rows:,}")

# Active Filters
if active_filters:
    st.write("**Active Filters**")
    for filter_description in active_filters:
        st.markdown(f"- {filter_description}")
else:
    st.info("No filters are currently applied.")

# Sorting Information
if sort_column != "None":
    sort_order = ("Descending" if sort_descending else "Ascending")
    st.caption(f"Sorted by: {sort_column} ({sort_order})")   

st.divider()
st.subheader("Column Insights")
with st.expander("Explore Column Staistics", expanded=False):
    if filtered_df.empty:
        st.info("No data available for analysis.")
    else:
        selected_insight_column = st.selectbox(
            "Select a Column to analyze",
            options=filtered_df.columns.tolist(),
            key="explorer_insight_column"
        )
        series = filtered_df[selected_insight_column]
        non_null_values = series.dropna()

        #general statistics
        st.write("**General Statistics**")
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Rows", f"{len(series):,}")
        col2.metric("Missing Values", f"{series.isna().sum():,}")
        col3.metric("Unique Values", f"{series.nunique(dropna=True):,}")
        
        st.divider()
        #Numeric column statistics
        if(pd.api.types.is_numeric_dtype(series) and not pd.api.types.is_bool_dtype(series)):
            st.write("**Numerical Statistics")
            if not non_null_values.empty:
                col1, col2, col3, col4 = st.columns(4)
                col1.metric("Mean", f"{series.mean():,.2f}")
                col2.metric("Median", f"{series.median():,.2f}")
                col3.metric("Minimum", f"{series.min():,.2f}")
                col4.metric("Maximum", f"{series.max():,.2f}")

                col1, col2, col3 = st.columns(3)
                col1.metric("Standard Deviation", f"{series.std():,.2f}"
                    if pd.notna(series.std()) else "N/A"
                )
                col2.metric("Q1", f"{series.quantile(0.25):,.2f}")
                col3.metric("Q3", f"{series.quantile(0.75):,.2f}")
            else:
                st.info("No valid numerical values available.")

        #Datetime column statistics
        elif pd.api.types.is_datetime64_any_dtype(series):
            st.write("**Date Statistics**")
            if not non_null_values.empty:
                col1, col2 = st.columns(2)
                col1.metric("Earliest Date", str(series.min()))
                col2.metric("Latest Date", str(series).max())
            else:
                st.info("No valid dates available.")
        # Categorical
        else:
            st.write("**Categorical Statistics**")
            if not non_null_values.empty:
                value_counts =(
                    series.value_counts(dropna=True).head(10).rename_axis("Vlues").reset_index(name="Count")
                )
                st.write("Top 10 Most Frequent Values")
                st.dataframe(value_counts, hide_index=True, width="stretch")
            else:
                st.info("No valid categorical values available.")


st.divider()
st.subheader("Filtered Dataset")

if not filtered_df.empty:
    st.dataframe(
        filtered_df,
        hide_index=True,
        width="stretch"
    )
else:
    st.warning("No rows match the selected filters.")