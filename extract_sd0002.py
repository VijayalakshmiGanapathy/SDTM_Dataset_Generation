import pandas as pd

xl = pd.ExcelFile('FDA Validator Rules Test.xlsx')

for sheet in xl.sheet_names:
    df = pd.read_excel(xl, sheet_name=sheet, header=None)
    if df.empty:
        continue

    # Find SD0002 in any cell of any row
    mask = df.apply(lambda row: row.astype(str).str.contains('SD0002', na=False).any(), axis=1)
    hits = df[mask]

    if not hits.empty:
        print(f'\n{"="*70}')
        print(f'SHEET: {sheet}')
        print(f'{"="*70}')
        # Print header row (row 0 or row 1 depending on sheet)
        print(f'COLUMNS: {list(df.iloc[0])}')
        print(f'\nSD0002 ROWS:')
        for idx, row in hits.iterrows():
            print(f'\n  [Row {idx}]')
            for col_idx, val in enumerate(row):
                col_name = df.iloc[0, col_idx] if col_idx < len(df.columns) else f'Col{col_idx}'
                if pd.notna(val):
                    print(f'    {col_name}: {val}')
