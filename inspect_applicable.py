import pandas as pd

xl = pd.ExcelFile('FDA Validator Rules Test.xlsx')

# Read Applicable with no header to see raw structure
df = pd.read_excel(xl, sheet_name='Applicable', header=None)

print('=== Applicable sheet — rows 0 to 3 (raw, all columns) ===')
for i in range(min(4, len(df))):
    print(f'\nRow {i}:')
    for j, val in enumerate(df.iloc[i]):
        if pd.notna(val):
            print(f'  Col {j}: {repr(val)}')

# Find SD0002 row index
sd_row = None
for idx, row in df.iterrows():
    if str(row.iloc[0]) == 'SD0002':
        sd_row = idx
        break

print(f'\n=== SD0002 is at row index: {sd_row} ===')
if sd_row is not None:
    print('\nAll non-null values in SD0002 row:')
    for j, val in enumerate(df.iloc[sd_row]):
        if pd.notna(val):
            # Get header from row 0
            h0 = df.iloc[0, j]
            print(f'  Col {j} [{h0}]: {repr(val)}')

# Also check what the domain-category columns (15-26) contain for ALL rows
print('\n=== Domain category columns (15-26) header rows ===')
for i in range(3):
    print(f'Row {i}, cols 15-26: {list(df.iloc[i, 15:27])}')

# Print a few rows around SD0002 to understand the domain column pattern
print('\n=== Rows 3-8 cols 15-26 (context around SD0002) ===')
for i in range(3, min(9, len(df))):
    row_id = df.iloc[i, 0]
    domain_cols = list(df.iloc[i, 15:27])
    if any(pd.notna(v) for v in domain_cols):
        print(f'  Row {i} [{row_id}]: {domain_cols}')
