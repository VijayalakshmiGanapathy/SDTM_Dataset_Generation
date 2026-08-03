import pandas as pd

xl = pd.ExcelFile('FDA Validator Rules Test.xlsx')

# Check SDTMIG Rule Test Case workbook too
print('=== FDA Validator Rules Test.xlsx — All sheet names ===')
print(xl.sheet_names)

# Check the "All" sheet comment in full
print('\n=== All sheet — SD0002 full row ===')
df_all = pd.read_excel(xl, sheet_name='All', header=None)
print('Headers (row 0):', list(df_all.iloc[0]))
for idx, row in df_all.iterrows():
    if str(row.iloc[0]) == 'SD0002':
        print(f'\nRow {idx}:')
        for j, val in enumerate(row):
            h = df_all.iloc[0, j]
            print(f'  [{j}] {h}: {repr(val)}')

# Check the v1.6 sheet — what are ALL the columns?
print('\n=== FDA Validator Rules v1.6 — full column list ===')
df_v = pd.read_excel(xl, sheet_name='FDA Validator Rules v1.6', header=None)
print('Row 0:', list(df_v.iloc[0]))
print('Row 1 (headers):', list(df_v.iloc[1]))
print(f'Total rows: {len(df_v)}, Total cols: {len(df_v.columns)}')

# Print SD0002 row with row 1 as headers
for idx, row in df_v.iterrows():
    if str(row.iloc[0]) == 'SD0002':
        print(f'\nSD0002 at row {idx}:')
        for j, val in enumerate(row):
            h = df_v.iloc[1, j]
            print(f'  [{j}] {h}: {repr(val)}')

# Check SDTMIG Rule Test Case.xlsx for SD0002
import os
if os.path.exists('SDTMIG Rule Test Case.xlsx'):
    xl2 = pd.ExcelFile('SDTMIG Rule Test Case.xlsx')
    print('\n=== SDTMIG Rule Test Case.xlsx sheets ===', xl2.sheet_names)
    for sheet in xl2.sheet_names:
        df2 = pd.read_excel(xl2, sheet_name=sheet, header=None)
        mask = df2.apply(lambda r: r.astype(str).str.contains('SD0002', na=False).any(), axis=1)
        hits = df2[mask]
        if not hits.empty:
            print(f'\nFound SD0002 in sheet: {sheet}')
            print('Headers:', list(df2.iloc[0]))
            for idx2, row2 in hits.iterrows():
                print(f'  Row {idx2}: {list(row2)}')
