import pandas as pd
import json

xl = pd.ExcelFile('FDA Validator Rules Test.xlsx')
print('SHEETS:', xl.sheet_names)

for sheet in xl.sheet_names:
    df = pd.read_excel(xl, sheet_name=sheet, header=None)
    print(f'\n=== Sheet: {sheet} | Shape: {df.shape} ===')
    print('--- First 3 rows (raw) ---')
    for i, row in df.head(3).iterrows():
        print(f'  Row {i}: {list(row)}')
