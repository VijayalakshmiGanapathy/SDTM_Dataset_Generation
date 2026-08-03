# Project Structure

## Directory Layout

```
e:\Care2Data\Data_Generation\
├── .amazonq/
│   └── rules/
│       └── memory-bank/          # Amazon Q memory bank documentation
├── validator_sh.py               # Main SHACL validation script
├── Run1.ttl                      # Sample RDF data graph (Turtle format)
├── SD0002 1.ttl                  # SHACL shapes/rules file (Turtle format)
├── SDTMIG Rule Test Case (2).xlsx  # SDTMIG rule test cases (Excel)
├── SDTMIG_v3.4 1.xlsx            # SDTMIG v3.4 specification (Excel)
├── FDA Validator Rules Test 1 2.xlsx  # FDA validator rule definitions (Excel)
└── shacl_report.ttl              # Generated validation report output (runtime artifact)
```

## Core Components

| File | Role |
|------|------|
| `validator_sh.py` | Entry point — loads data and shapes graphs, runs pyshacl validation, writes report |
| `Run1.ttl` | RDF/Turtle data graph representing SDTM study data |
| `SD0002 1.ttl` | SHACL shapes graph encoding validation rules |
| `*.xlsx` | Source rule specifications and test cases (Excel, used for rule authoring reference) |

## Architectural Pattern

- **Script-based pipeline**: Single Python script orchestrates load → validate → report
- **File-path driven**: Input/output paths are hardcoded constants at the top of the script
- **Dual-mode design**: Active code handles simple validation; commented-out block handles extended validation with an auxiliary ontology merged into the data graph
- **Output**: Binary Turtle serialization of the SHACL report written to `shacl_report.ttl`

## Data Flow

```
Run1.ttl (data graph)
        +
SD0002*.ttl (shapes graph)
        │
        ▼
  pyshacl validate()
  (inference='rdfs')
        │
        ▼
shacl_report.ttl  +  console output (conforms, report text)
```
