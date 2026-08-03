import pandas as pd

xl = pd.ExcelFile('FDA Validator Rules Test.xlsx')

# ── Sheet: FDA Validator Rules v1.6 ──────────────────────────────────────────
print('\n' + '='*70)
print('SHEET: FDA Validator Rules v1.6 — full header row')
print('='*70)
df = pd.read_excel(xl, sheet_name='FDA Validator Rules v1.6', header=None)
print('Row 0 (version):', list(df.iloc[0]))
print('Row 1 (headers):', list(df.iloc[1]))
# Find SD0002
for idx, row in df.iterrows():
    if str(row.iloc[0]) == 'SD0002':
        print(f'\nSD0002 row ({idx}):')
        for col_idx, val in enumerate(row):
            header = df.iloc[1, col_idx]
            print(f'  [{col_idx}] {header}: {val}')

# ── Sheet: Applicable — full column headers ───────────────────────────────────
print('\n' + '='*70)
print('SHEET: Applicable — all column headers')
print('='*70)
df2 = pd.read_excel(xl, sheet_name='Applicable', header=0)
print('Columns:', list(df2.columns))
print('\nSD0002 row:')
sd = df2[df2['FDA Validator Rule ID'] == 'SD0002']
if not sd.empty:
    for col in df2.columns:
        val = sd.iloc[0][col]
        if pd.notna(val):
            print(f'  {col}: {val}')

# ── Sheet: All — Comments column ─────────────────────────────────────────────
print('\n' + '='*70)
print('SHEET: All — SD0002 with Comments')
print('='*70)
df3 = pd.read_excel(xl, sheet_name='All', header=0)
sd3 = df3[df3['FDA Validator Rule ID'] == 'SD0002']
if not sd3.empty:
    for col in df3.columns:
        val = sd3.iloc[0][col]
        if pd.notna(val):
            print(f'  {col}: {val}')

# ── Check Interventions / Findings / Events for SD0002 ───────────────────────
for sheet in ['Interventions', 'Findings', 'Events', 'Not-in-Scope']:
    df_s = pd.read_excel(xl, sheet_name=sheet, header=0)
    if 'FDA Validator Rule ID' in df_s.columns:
        hit = df_s[df_s['FDA Validator Rule ID'] == 'SD0002']
        if not hit.empty:
            print(f'\nFound in {sheet}:', hit.to_dict('records'))
        else:
            print(f'\n{sheet}: SD0002 NOT present')
