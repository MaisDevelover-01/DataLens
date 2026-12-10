from io import BytesIO
import pandas as pd
from datalens.history import create_dataset_comparison

def create_data_profile(dataframe):
    total_rows = len(dataframe)

    profile = pd.DataFrame({
        "Column": dataframe.columns.astype(str),
        "Data Type": [str(dtype) for dtype in dataframe.dtypes],
        "Total Values": [total_rows] * len(dataframe.columns),
        "Missing Values": dataframe.isna().sum().values,
        "Missing Percentage": (dataframe.isna().mean() * 100).round(2).values,
        "Unique Values": (dataframe.nunique(dropna=True).values)
    })
    return profile

def export_cleaning_report(original_df, cleaned_df, cleaning_history):
    if not isinstance(original_df, pd.DataFrame):
        raise TypeError("Original dataset must be a DataFrame.")
    if not isinstance(cleaned_df, pd.DataFrame):
        raise TypeError("Cleaned dataset must be a DataFrame.")

    #create report tables
    comparison_df = create_dataset_comparison(original_df, cleaned_df)

    history_columns =[
        "Time",
        "Operation",
        "Column",
        "Method",
        "Afected Items",
        "Rows Before",
        "Rows After",
        "Missing Before",
        "Missing After",
        "Duplicate Before",
        "Duplicate After",
        "Data Type Before", 
        "Data Type After"
    ]

    if cleaning_history:
        history_df = pd.DataFrame(cleaning_history)
    else:
        history_df = pd.DataFrame(columns=history_columns)

    profile_df = create_data_profile(cleaned_df)
    #create excel file in memory
    excel_buffer = BytesIO()
    with pd.ExcelWriter(excel_buffer, engine="xlsxwriter") as writer:
        sheets ={
            "Before & After": comparison_df,
            "Cleaning History": history_df,
            "Final Data Profile": profile_df
        }

        workbook = writer.book
        header_format = workbook.add_format({
            "bold": True,
            "bg_color":"#21A360",
            "border": 1,
            "align": "center",
            "valign": "vcenter"
        })

        for sheet_name, dataframe in sheets.items():
            dataframe.to_excel(writer, sheet_name=sheet_name, index=False)

            worksheet = writer.sheets[sheet_name]
            worksheet.freeze_panes(1, 0)
            if len(dataframe) > 0:
                worksheet.autofilter(0, 0, len(dataframe), len(dataframe.columns))
                #format headers and columns
                for col_num, column in enumerate(dataframe.columns):
                    worksheet.write(0, col_num, column, header_format)

                    values = dataframe[column].head(1000).fillna("")
                    max_length = max([len(str(column))] + [len(str(value)) for value in values])
                    worksheet.set_column(col_num, col_num, min(max(max_length + 3, 12), 35))

    return excel_buffer.getvalue()
