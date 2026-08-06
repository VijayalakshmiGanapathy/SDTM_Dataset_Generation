# SDTM Dataset Generation Framework - Detailed Project Blueprint

> **Purpose**
>
> This document is the master design document for the SDTM Dataset
> Generation Framework. It explains what has been implemented, why each
> component exists, how the components interact, and what remains to be
> implemented. It is intended to provide enough context for any
> developer (or AI coding assistant such as GitHub Copilot) to continue
> development without prior knowledge of the project.

------------------------------------------------------------------------

# 1. Project Vision

## Objective

Build a reusable, metadata-driven SDTM Dataset Generation Framework
capable of generating:

-   Valid SDTM datasets
-   FDA Validator rule-specific invalid SDTM datasets

for **all SDTM domains** using configuration instead of hardcoded
business logic.

The framework should:

-   Support all SDTM domains
-   Support all FDA Validator rules
-   Minimize code changes when adding domains or rules
-   Be maintainable and extensible

------------------------------------------------------------------------

# 2. High-Level Architecture

``` text
study.yaml
      │
      ▼
Rule YAML (SD0002.yaml)
      │
      ▼
Metadata Provider
      │
      ▼
Rule Analyzer
      │
      ▼
DomainModel
      │
      ▼
RecordBuilder
      │
      ▼
ValueFactory
      │
      ▼
Generators
      │
      ▼
Valid Dataset
      │
      ▼
Rule Mutator
      │
      ▼
Invalid Dataset
      │
      ▼
FDA Validator / Pinnacle 21
```

------------------------------------------------------------------------

# 3. Folder Responsibilities

## config/

Contains configuration only.

### study/

Global study configuration shared by every SDTM domain.

Examples: - Study ID - Subject count - Sites - Arms - Visits - Date
ranges - Demographics - Controlled terminology - Runtime generation
settings

### rules/

Contains one YAML per FDA rule.

Each rule defines: - Rule ID - Description - Domain scope - Variable
filters

No generation logic belongs here.

------------------------------------------------------------------------

## config/metadata/

### domain_metadata.yaml

Contains domain registry.

### providers/

Contains metadata provider interfaces and filesystem implementations.

### variables/

One metadata YAML per SDTM domain.

Each variable defines: - Label - Role - Core - Data type - Origin -
Codelist - Length

Metadata describes variables only.

------------------------------------------------------------------------

# 4. Detailed Phases

## Phase 1 -- Metadata Layer (Completed)

Goal: Create a reusable metadata repository.

Implemented: - Domain registry - 60 domain metadata files - Generic
metadata provider - Lazy loading - Cache - Variable filtering - Required
variable lookup

Outcome: No generator needs to know SDTM variable definitions.

------------------------------------------------------------------------

## Phase 2 -- Rule Analyzer (Completed)

Purpose: Interpret rule YAML.

Workflow: 1. Read rule configuration. 2. Load metadata. 3. Select rule
target variables. 4. Build DomainModel.

DomainModel contains: - All variables - Rule target variables - Domain -
Rule ID

Outcome: Generation and mutation layers work from DomainModel instead of
parsing YAML repeatedly.

------------------------------------------------------------------------

## Phase 3 -- Value Generation Layer (Completed)

Components:

-   IdentifierGenerator
-   NumberGenerator
-   DateGenerator
-   DateTimeGenerator
-   CharGenerator
-   CodelistGenerator

Managed by:

ValueFactory

Responsibility: Choose the correct generator based on metadata.

Future improvement: Remove remaining hardcoded routing and make dispatch
fully metadata-driven.

------------------------------------------------------------------------

## Phase 4 -- Record Builder (Completed)

Purpose: Create exactly one SDTM record.

Responsibilities: - Iterate over DomainModel variables - Call
ValueFactory - Assemble a dictionary representing one row

No filesystem access.

------------------------------------------------------------------------

## Phase 5 -- Dataset Generator (Completed)

Purpose: Generate an entire CSV.

Responsibilities: - Read record count - Call RecordBuilder - Preserve
column order - Write CSV

Output:
data/output/`<RULE>`{=html}/`<RULE>`{=html}\_VALID/`<DOMAIN>`{=html}.csv

------------------------------------------------------------------------

## Phase 6 -- Pipeline (Completed)

Purpose: Coordinate the workflow.

Pipeline steps: 1. Load study.yaml 2. Analyze rule 3. Build DomainModel
4. Generate dataset 5. Save CSV

Business logic remains outside main.py.

------------------------------------------------------------------------

## Phase 7 -- Valid Dataset Generation (Completed)

Current status: DM domain generates successfully.

Characteristics: - All variables included. - Required variables
populated. - Optional variables generated using metadata. - Record count
driven by study.yaml.

------------------------------------------------------------------------

## Phase 8 -- Invalid Dataset Generation (Completed for SD0002)

Purpose: Generate FDA Validator failure scenarios.

Current implementation: - Read valid dataset. - Apply SD0002
mutations. - Produce one invalid dataset containing multiple scenarios.

Examples: - One required variable missing. - Multiple required variables
missing. - All required variables missing.

Output:
data/output/`<RULE>`{=html}/`<RULE>`{=html}\_INVALID/`<DOMAIN>`{=html}.csv

------------------------------------------------------------------------

# 5. Current Technical Debt

Items to improve: - Remove remaining hardcoded variable-name checks. -
Make date generation completely metadata/configuration driven. - Improve
terminology provider. - Generalize mutators.

------------------------------------------------------------------------

# 6. Future Roadmap

## Phase 9

Generic generator refactoring.

## Phase 10

Support every SDTM domain.

## Phase 11

Expand terminology: - MedDRA - WHO Drug - UCUM - Route - Frequency -
Severity - Outcome

## Phase 12

Generic mutator framework.

## Phase 13

Generic execution engine.

## Phase 14

Batch execution for all domains/rules.

## Phase 15

Execution reporting.

## Phase 16
.

## Phase 17

Testing: - Unit tests - Integration tests - Mutation tests - High
coverage

------------------------------------------------------------------------

# 7. Development Principles

-   Metadata over hardcoding
-   Configuration over code
-   Single Responsibility Principle
-   Reusable generators
-   Extensible mutators
-   Clean architecture
-   Production-quality logging
-   Testability

------------------------------------------------------------------------

# 8. Immediate Next Tasks

1.  Remove remaining hardcoded generator logic.
2.  Complete AE support.
3.  Extend to remaining domains.
4.  Build BaseMutator.
5.  Implement additional FDA rules.
6.  Automate batch execution.
7.  Finish testing after framework stabilization.

------------------------------------------------------------------------

This document should be treated as the primary project reference for
future implementation.
