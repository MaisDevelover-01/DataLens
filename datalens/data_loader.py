import pandas as pd

def load_csv(uploaded_file, nrows=None):
    uploaded_file.seek(0)
    df = pd.read_csv(uploaded_file, nrows=nrows)
    return df

def get_excel_sheets(uploaded_file):
    uploaded_file.seek(0)
    with pd.ExcelFile(uploaded_file) as excel_file:
        return excel_file.sheet_names

def load_excel(uploaded_file, sheet_name=0, nrows=None):
    uploaded_file.seek(0)
    df = pd.read_excel(
        uploaded_file,
        sheet_name=sheet_name,
        nrows=nrows
    )
    return df

def load_dataset(uploaded_file, sheet_name=None, nrows=None):
    file_extension = uploaded_file.name.split(".")[-1].lower()

    if file_extension == "csv":
        return load_csv(uploaded_file, nrows=nrows)
    elif file_extension in ["xlsx", "xls"]:
        if sheet_name is None:
            sheet_name = 0
        return load_excel(uploaded_file, sheet_name=sheet_name, nrows=nrows)
    else:
        raise ValueError("Unsupported file format.")