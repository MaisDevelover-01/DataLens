import streamlit as st
import pandas as pd
from datalens.data_loader import get_excel_sheets, load_dataset

st.title("DataLens")
st.write("Your personal data analysis and machine learning platform.")
st.write("Import your dataset and start exploring your data.")
st.divider()
st.subheader("Import Dataset")
uploaded_file = st.file_uploader( "Upload your dataset", type=["csv", "xlsx", "xls"])

if uploaded_file is not None:
    try:
        file_extension = uploaded_file.name.split(".")[-1].lower()
        selected_sheet = None

        # Excel Sheet Selection
        if file_extension in ["xlsx", "xls"]:
            sheet_names = get_excel_sheets(uploaded_file)
            selected_sheet = st.selectbox(
                "Select Excel Sheet",
                options=sheet_names,
                key="excel_sheet_selector"
            )

        # Preview
        preview_df = load_dataset(uploaded_file, sheet_name=selected_sheet, nrows=10)

        st.subheader("Import Preview")
        st.caption(f"Showing first 10 rows of {uploaded_file.name}")
        st.dataframe(preview_df, hide_index=True, width="stretch")

        # Load Dataset
        if st.button("Load Dataset"):

            uploaded_df = load_dataset(uploaded_file, sheet_name=selected_sheet)

            st.session_state.original_df = uploaded_df.copy()
            st.session_state.cleaned_df = uploaded_df.copy()
            st.session_state.cleaning_history = []
            st.session_state.dataset_name = uploaded_file.name
            st.session_state.dataset_sheet = selected_sheet

            st.success("Dataset loaded successfully!")

    except Exception as error:
        st.error(f"Could not read the file: {error}")

# Current Dataset
if ("original_df" in st.session_state and st.session_state.original_df is not None):
    df = st.session_state.original_df

    st.divider()
    st.subheader("Current Dataset")

    col1, col2, col3 = st.columns(3)
    col1.metric("Rows", f"{df.shape[0]:,}")
    col2.metric("Columns", f"{df.shape[1]:,}")
    col3.metric("File", st.session_state.get("dataset_name", "Unknown"))

else:
    st.info("No dataset loaded yet. Upload a file to get started.")