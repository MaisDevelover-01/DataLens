import pandas as pd
import streamlit as st
from io import BytesIO
from pathlib import Path
from datalens.cleaning import (fill_missing_values, count_duplicate_rows, remove_duplicate_rows, detect_outliers_IQR, detect_outliers_Z_Score, convert_column_types, treat_outlier)
from datalens.history import create_history_entry

st.title("Data Cleaning 🧹")
st.write("Clean and prepare your dataset for further analysis.")

if "original_df" not in st.session_state:
    st.info("Please upload a dataset first.")
    st.stop()

if st.session_state.original_df is None:
    st.info("Please upload a dataset first.")
    st.stop()

if "cleaning_history" not in st.session_state:
    st.session_state.cleaning_history = []

if st.button("Reset to Original Dataset"):
    before_reset = st.session_state.cleaned_df.copy(deep=True)
    restored_df = st.session_state.original_df.copy(deep=True)
    st.session_state.cleaned_df = restored_df
    #record reset in clening history
    history_entry = create_history_entry(
        operation="Reset Dataset",
        before_df= before_reset,
        after_df= restored_df,
        method= "Resetore Original Dataset"
    )
    st.session_state.cleaning_history.append(history_entry)
    st.success("Dataset restored succssfully!")
    st.rerun()


df = st.session_state.cleaned_df
st.divider()

st.header("Missing Values")

missing_columns = df.columns[df.isna().any()].tolist()

if not missing_columns:
    st.success("No missing values found!")
else:
    st.write("Select a column to inspect and clean its missing values.")

    selected_column = st.selectbox("Select Column", missing_columns, key="missing_column")
    selected_series = df[selected_column]
    missing_count = selected_series.isna().sum()
    total_count = len(selected_series)
    valid_count = selected_series.notna().sum()
    missing_percentage = ((missing_count / total_count) * 100 if total_count > 0 else 0)
    
    numeric_series = pd.to_numeric(selected_series, errors="coerce")
    is_numeric =(
        not pd.api.types.is_bool_dtype(selected_series)
        and valid_count > 0
        and numeric_series.notna().sum() == valid_count
    )
    has_valid_values = df[selected_column].notna().any()

    st.subheader(f"Analysis of {selected_column}")

    col1, col2, col3 = st.columns(3)
    with col1: st.metric("Missing Values", f"{missing_count:,}")
    with col2: st.metric("Valid Value", f"{valid_count},")
    with col3: st.metric("Missing Percentage", f"{missing_percentage:2f}%")
    
    st.caption(f"Data Type: {selected_series.dtype}")
    st.progress(missing_percentage / 100)

    with st.expander("Preview Rows With Missing Values"):
        missing_rows = df.loc[selected_series.isna()]
        st.write(F"Total rows containig missing values: {len(missing_rows)}")

        st.dataframe(missing_rows.head(10), use_container_width= True)
        if len(missing_rows) > 10:
            st.caption("Showing only first 10 rows.")
        if is_numeric and has_valid_values:
            st.markdown("### Numeric Columnd Statistics")

            col1, col2, col3 = st.columns(3)
            with col1: st.metric("Mean", f"{selected_series.mean():.3f}")
            with col2: st.metric("Median", f"{selected_series.median():.3f}")
            with col3:
                mode_values = selected_series.mode()
                mode_value = (mode_values.iloc[0] if not mode_values.empty else "N/A")
                st.metric("Mode", str(mode_value))

    st.divider()
    st.subheader("Missing Values Treatment")
    strategy_options = {}

    if is_numeric and has_valid_values:
        strategy_options["Mean"] = "mean"
        strategy_options["Median"] = "median"

    if has_valid_values:
        strategy_options["Mode"] = "mode"

    strategy_options["Custom Value"] = "constant"
    strategy_options["Drop Rows"] = "drop_rows"

    selected_strategy = st.selectbox(
        "Select Cleaning Strategy",
        list(strategy_options.keys()),
        key="missing_strategy"
    )
    strategy = strategy_options[selected_strategy]
    custom_value = None

    if strategy == "constant":
        if is_numeric:
            custom_value = st.number_input(
                "Enter replacement value",
                value=0.0
            )
        else:
            custom_value = st.text_input(
                "Enter replacement value",
                value="Unknown"
            )

    if st.button("Apply Missing Value Treatment"):
        try:
            #save the dataset before cleaning
            before_df = st.session_state.cleaned_df.copy(deep=True)
            #@apply cleaning
            cleaned_df, changed_count = fill_missing_values(
                before_df.copy(deep=True),
                selected_column,
                strategy,
                custom_value
            )
            #update the cleaned dataset
            st.session_state.cleaned_df = cleaned_df
            df = cleaned_df
            #recored cleaning history
            history_entery = create_history_entry(
                operation= "Missing Values Treatment",
                before_df= before_df,
                after_df= cleaned_df,
                column= selected_column,
                method= selected_strategy,
                affected_count= changed_count 
            )
            st.session_state.cleaning_history.append(history_entery)
            
            if strategy == "drop_rows":
                st.success(f"{changed_count} rows removed succesfully!")
            else:
                st.success(f"{changed_count} missing values filled successfully!")
        
        except (ValueError, TypeError) as error:
            st.error(str(error))


st.divider()
st.header("Duplicate Rows")
duplicate_columns = st.multiselect(
    "Select columns for duplicate detection (optional)",
    options=df.columns.tolist(),
    help="Leave empty to check entire rows.",
    key="duplicate_columns"
)

subset = duplicate_columns if duplicate_columns else None
duplicate_count = count_duplicate_rows(df, subset=subset)
st.metric("Duplicate Rows Found",duplicate_count)

if duplicate_count > 0:
    keep_option = st.selectbox(
        "Which duplicate row should be kept?",
        ["First", "Last", "None"],
        key="duplicate_keep"
        )
    keep_mapping = {
        "First": "first",
        "Last": "last",
        "None": False
    }
    if st.button("Remove Duplicate Rows"):

        cleaned_df, removed_count = remove_duplicate_rows(
            df,
            subset=subset,
            keep=keep_mapping[keep_option]
        )
        st.session_state.cleaned_df = cleaned_df
        df = cleaned_df
        st.success(f"{removed_count} duplicate rows removed!")

else:
    st.success("No duplicate rows found!")

st.divider()
st.header("Outlier Detection & Treatment")
df = st.session_state.cleaned_df 
if "cleaning_notice" in st.session_state:
    st.success(st.session_state.pop("cleaning_notice"))
    
numeric_columns = df.select_dtypes(include = "number").columns.tolist()

if not numeric_columns:
    st.info("No numeric columns available for outlier detection.")
else:
    #select column for outlier detection
    selected_column = st.selectbox("Select a column", numeric_columns, key = "outlier_clumn")
    selected_series = df[selected_column]
    #select outlier detection method
    method = st.radio("Detection method", ["Z_score", "IQR"], horizontal= True, key= "outlier_method")

    if method == "IQR":
        multiplier = st.slider("IQR Multiplier", 
            min_value=1.0, 
            max_value=3.0, 
            value=1.5, 
            step=0.1
            )
    else:
        bound = st.slider("Z-Score Threshold",
            min_value=1.0,
            max_value=5.0,
            value=3.0,
            step=0.1
            )

    try:
        #run dtection
        if method == "IQR":
            outlier_result = detect_outliers_IQR(selected_series, multiplier)
        else:
            outlier_result = detect_outliers_Z_Score(selected_series, bound)

        lower_bound = outlier_result["lower_bound"]
        upper_bound = outlier_result["upper_bound"]
        outlier_mask = ((selected_series< lower_bound) | (selected_series > upper_bound)).fillna(False)
        outlier_count = int(outlier_mask.sum())

        col1, col2, col3 = st.columns(3)
        with col1: st.metric("Total Valid Values", f"{outlier_result['total_count']:,}")
        with col2: st.metric("Detected Outliers", f"{outlier_count:,}")
        with col3: st.metric("Outlier Percentage", f"{outlier_result['outliers_percentage']:.2f}%")
        col1, col2 = st.columns(2)
        with col1: st.metric("Lower Bound", f"{lower_bound:.3f}")
        with col2: st.metric("Upper Bound", f"{upper_bound:.3f}")
        #pereview outliers
        if outlier_count >0:
            st.subheader("Detected Outliers")
            outlier_rows = df.loc[outlier_mask]
            st.dataframe(outlier_rows.head(20), use_container_width =True)
            if outlier_count > 20:
                st.caption("Showibt the first 20 detected rows.")
        else:
            st.success("No outliers detected")

        #Tratment section
        st.divider()
        st.subheader("Outlier Treatment")
        treatment_options = {
            "Remove Outlier Rows": "Remove Rows",
            "Replace Outliers with Median": "Replace with Median",
            "Cap at Detection Boundaries": "Capping",
            "Keep Outliers": "Keep"
        }
        selected_treatment = st.selectbox("Select Outlier Treatment Strategy", list(treatment_options.keys()), key="outlier_treatment")
        strategy = treatment_options[selected_treatment]

        treatment_description ={
            "Remove Rows": "Remove all rows cantaining detected outliers.",
            "Replace with Median": "Replace detected outliers with the median of the valid values in the column.",
            "Capping": "limit outlier values to the calculated lower and upper boundaries (winsorization).",\
            "Keep": "Keep all detected outliers without modifuing the dataset."
        }
        st.caption(treatment_description[strategy])

        #Apply treatment
        if st.button("Apply Outlier Treatment",
            disabled=(outlier_count == 0 and strategy != "keep"),
            key = "applly_outlier_treatment"
        ):
            if strategy == "Keep":
                st.session_state["cleaning_notice"] = (
                    "outlier were kept. No changes were made."
                )
                st.reurn()
            else:
                before_df = st.session_state.cleaned_df.copy(deep=True)
                cleaned_df, changed_count = treat_outlier(
                    dataframe= before_df,
                    column= selected_column,
                    lower_bound= lower_bound,
                    upper_bound= upper_bound,
                    strategy= strategy
                )
                st.session_state.cleaned_df = cleaned_df
                history_entry = create_history_entry(
                    operation= "Outlier Treatment",
                    before_df = before_df,
                    after_df = cleaned_df,
                    column= selected_column,
                    method= strategy,
                    affected_count= changed_count
                )
                st.session_state.cleanining_history.append(history_entry)

                if strategy == "Remove Rows":
                    message = (f"{changed_count} rows containing outliers were removed successfully!")
                elif strategy == "Replace with Median":
                    message = (f"{changed_count} outliers replaced with the non-outlier median succesfully!")
                else:
                    message = (f"{changed_count} outliers capped succesfully!")
                st.session_state["cleaning_notice"] = message
                st.rerun()
    except(ValueError, TypeError) as error:
        st.error(str(error))


st.divider()
st.header("Data Type Conversion")
conversion_column = st.selectbox(
    "Select Column to Convert",
    df.columns.tolist(),
    key="type_conversion_column"
)
conversion_series = df[conversion_column]
st.write(f"Current Data Type: {conversion_series.dtype}")
target_types = [
    "Integer",
    "Float",
    "String",
    "Boolean",
    "Datetime",
    "Category"
]
target_type = st.selectbox(
    "Select Target Data Type",
    target_types,
    key="target_data_type"
)
try:
    converted_series, failed_count = convert_column_types(conversion_series, target_type)

    st.subheader("Conversion Preview")

    col1, col2 = st.columns(2)
    with col1:st.metric("Total Values", len(conversion_series))
    with col2: st.metric("Failed Conversions", failed_count)

    preview_df = pd.DataFrame({
        "Original Values": conversion_series.head(10).astype("string"),
        "Converted Values": converted_series.head(10).astype("string")
    })

    st.dataframe(preview_df, use_container_width=True)

    if failed_count > 0:
        st.warning(f"{failed_count} values cannot be converted.")
    else:
        st.success("All non-missing values can be converted.")
    if st.button(
        "Apply Data Type Conversion",
        disabled=failed_count > 0,
        key="apply_type_conversion"
    ):
        try:

            before_df = st.session_state.cleaned_df.copy(deep=True)
            converted_series, apply_failed_count = convert_column_types(before_df[conversion_column], target_type)
            if apply_failed_count > 0:
                st.error(f"{apply_failed_count} values cannot be converted. Conversion aborted.")
            else:
                cleaned_df = before_df.copy(deep=True)
                cleaned_df[conversion_column] = converted_series
                st.session_state.cleaned_df = cleaned_df
                df = cleaned_df
                history_entry = create_history_entry(
                    operation="Data Type Conversion",
                    before_df=before_df,
                    after_df=cleaned_df,
                    column=conversion_column,
                    method=target_type,
                    affected_count= int(before_df[conversion_column].notna().sum())
                )
                st.session_state.cleaning_history.append(history_entry)
                st.success(f"Column '{conversion_column}' converted to {target_type} successfully!")
        except (ValueError, TypeError) as error:
            st.error(str(error))
except (ValueError, TypeError) as error:
    st.error(str(error))

st.divider()
st.header("Current Cleaned Dataset")
st.write(f"Rows: {df.shape[0]:,}")
st.write(f"Columns: {df.shape[1]:,}")
st.dataframe(df, width="stretch")

st.divider()
st.header("Export Cleaned Dataset")
st.write("Download your cleaned dataset in your preferred format.")

export_df = st.session_state.get("cleaned_df", df)
original_name =(st.session_state.get("dataset_name") or "dataset.csv")
file_stem = Path(original_name).stem
#CSV export
csv_data = export_df.to_csv(index=False).encode("utf-8-sig")
csv_filename = f"{file_stem}_cleaned.csv"

 #create DAta Profile
profile_df = pd.DataFrame({
     "Column": export_df.columns.astype(str),
     "Data Type": [str(dtype) for dtype in export_df.dtypes],
     "Total Values": [len(export_df)] * len(export_df.columns),
     "Missing Values": export_df.isna().sum().values,
     "Missing Percentage": (export_df.isna().mean() * 100).round(2).values,
     "Unique Values": export_df.nunique(dropna=True).values
})
#excel export
excel_buffer = BytesIO()
with pd.ExcelWriter(excel_buffer, engine="xlsxwriter") as writer:
    #first sheet: cleaned dataset
    export_df.to_excel(writer, sheet_name="Cleaned Data", index=False)
    #second sheet: Data Profile
    profile_df.to_excel(writer, sheet_name="Data Profile", index=False)
    #excel Formating
    workbook = writer.book
    header_format = workbook.add_format({
        "bold": True,
        "bg_color": "#21A360",
        "border": 1,
        "align": "center"
    })
    #format cleaned data sheet
    data_sheet = writer.sheets["Cleaned Data"]
    data_sheet.freeze_panes(1, 0)
    if len(export_df.columns) > 0:
        data_sheet.autofilter(0, 0, len(export_df), len(export_df.columns) - 1)
    for col_num, column in enumerate(export_df.columns):
        data_sheet.write(0, col_num, column, header_format)
        data_sheet.set_column(
            col_num,
            col_num,
            min(max(len(str(column)) + 3, 12), 30),
        )

    #format data profile sheet
    profile_sheet = writer.sheets["Data Profile"]
    profile_sheet.freeze_panes(1, 0)
    if len(profile_df.columns) > 0:
        profile_sheet.autofilter(0, 0, len(profile_df), len(profile_df.columns) - 1)

    for col_num, column in enumerate(profile_df.columns):
        profile_sheet.write(0, col_num, column, header_format)
        profile_sheet.set_column(
            col_num,
            col_num,
            min(max(len(str(column)) + 3, 12), 30),
        )

excel_data = excel_buffer.getvalue()
excel_filename = f"{file_stem}_cleaned.xlsx"
#download buttons
col1, col2 = st.columns(2)
with col1:
    st.download_button(
        label="Download CSV",
        data=csv_data,
        file_name=csv_filename,
        mime="text/csv",
        help="Download the cleaned dataset as CSV.",
        use_container_width=True,
    )
with col2:
    st.download_button(
        label="Download Excel",
        data=excel_data,
        file_name=excel_filename,
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        help="Download the cleaned dataset with its profile.",
        use_container_width=True,
    )

st.caption("Your original uploaded dataset remains unchanged. The cleaned dataset is available for download in CSV and Excel formats.")
