import pandas as pd

xl2 = pd.ExcelFile('SDTMIG Rule Test Case.xlsx')

# ── Test Case sheet — full SD0002 row ────────────────────────────────────────
print('=== Test Case sheet — SD0002 full row ===')
df_tc = pd.read_excel(xl2, sheet_name='Test Case', header=0)
sd = df_tc[df_tc['Rule ID'] == 'SD0002']
if not sd.empty:
    for col in df_tc.columns:
        val = sd.iloc[0][col]
        print(f'  {col}: {repr(val)}')

# ── Study sheet — SD0002 full row ────────────────────────────────────────────
print('\n=== Study sheet — SD0002 full row ===')
df_st = pd.read_excel(xl2, sheet_name='Study', header=0)
sd_st = df_st[df_st['Rule ID'] == 'SD0002']
if not sd_st.empty:
    for col in df_st.columns:
        val = sd_st.iloc[0][col]
        if pd.notna(val):
            print(f'  {col}: {repr(val)}')

# ── Rule Cases sheet — context around SD0002 ─────────────────────────────────
print('\n=== Rule Cases sheet — SD0002 context (rows 3100-3115) ===')
df_rc = pd.read_excel(xl2, sheet_name='Rule Cases', header=None)
print('Row 0 (headers):', list(df_rc.iloc[0]))
print('Row 1:', list(df_rc.iloc[1]))
# Find SD0002 row
for idx, row in df_rc.iterrows():
    if 'SD0002' in str(row.iloc[1]):
        print(f'\nSD0002 context — rows {max(0,idx-5)} to {idx+10}:')
        for i in range(max(0, idx-5), min(len(df_rc), idx+11)):
            non_null = [(j, v) for j, v in enumerate(df_rc.iloc[i]) if pd.notna(v)]
            if non_null:
                print(f'  Row {i}: {non_null}')
        break

# ── Traceability sheet — ALL1 study context ──────────────────────────────────
print('\n=== Traceability sheet — ALL1 row ===')
df_tr = pd.read_excel(xl2, sheet_name='Tracebility', header=0)
all1 = df_tr[df_tr['Study ID'] == 'ALL1']
if not all1.empty:
    for col in df_tr.columns:
        val = all1.iloc[0][col]
        if pd.notna(val):
            print(f'  {col}: {repr(val)}')

# ── Error Case sheet — SD0002 ─────────────────────────────────────────────────
print('\n=== Error Case sheet — SD0002 rows ===')
df_ec = pd.read_excel(xl2, sheet_name='Error Case', header=None)
print('Headers:', list(df_ec.iloc[0]))
mask = df_ec.apply(lambda r: r.astype(str).str.contains('SD0002', na=False).any(), axis=1)
hits = df_ec[mask]
for idx, row in hits.iterrows():
    non_null = [(df_ec.iloc[0, j], v) for j, v in enumerate(row) if pd.notna(v)]
    print(f'  Row {idx}: {non_null}')
