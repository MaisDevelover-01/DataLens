import streamlit as st
import pandas as pd
from pathlib import Path
from datalens.history import create_dataset_comparison
from datalens.reporting import export_cleaning_report

st.header("Cleaning Report")

original_df = st.session_state.original_df
cleaned_df = st.session_state.cleaned_df

if original_df is None or cleaned_df is None:
    st.info("Please upload a dataset first to generate a cleaning report.")
    st.stop()

if (not isinstance(original_df, pd.DataFrame) or not isinstance(cleaned_df, pd.DataFrame)):
    st.error("Invalid dataset. Please upload your dataset again.")
    st.stop()

#befre & after comparison 
st.subheader("Before & After Comparison")
comparison_df = create_dataset_comparison(original_df, cleaned_df)

st.dataframe(comparison_df, width="stretch", hide_index=True)

#cleaning history
st.divider()
st.subheader("Cleaning History")

history = st.session_state.get("cleaning_history", [])
if history:
    history_df = pd.DataFrame(history)
    col1, col2 = st.columns(2)
    with col1: st.metric("Total Operations", len(history_df))
    with col2: st.metric("Rows in Final Dataset", len(cleaned_df))
    
    st.dataframe(history_df, width="stretch", hide_index=True)

else:
    st.info("No Cleaning Operations have been performed yet.")

st.divider()
st.subheader("Export Cleaning Report")

try:
    history = st.session_state.get("cleaning_history", [])
    history_csv = pd.DataFrame(history).to_csv(index=False).encode("utf-8-sig")
    report_data = export_cleaning_report(original_df=original_df, cleaned_df=cleaned_df, cleaning_history=history)
    original_name = (st.session_state.get("dataset_name") or "dataset.csv")
    file_stem = Path(original_name).stem
    report_filename = (f"{file_stem}_cleaning_report.xlsx")

    col1, col2 = st.columns(2)
    with col1: 
        st.download_button(
            label="Download Cleaning Report (Excel)",
            data=report_data,
            file_name=report_filename,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            help="Download Before & After comparison, cleaning history and final data profile",
            width="stretch",
            key="download_cleaning_report",
            use_container_width=True,
        )
    with col2:
        st.download_button(
            label="Download Cleaning History",
            data=history_csv,
            file_name="Cleanig_history.csv",
            mime="text/csv",
            help="Download the cleaning history as CSV.",
            use_container_width=True,
            )
except (ValueError, TypeError, KeyError) as error:
    st.error(f"Could not generate cleaning report: {error}")