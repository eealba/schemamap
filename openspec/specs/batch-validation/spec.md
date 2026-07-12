# Batch Validation

## Purpose

Provides cross-table batch validation across all tables in the workspace, including rules that require multi-table context (MVD detection, FK integrity checks). Batch validation runs on-demand via a "Validate All Tables" button and displays results in a read-only report dialog.

## Requirements

### Requirement: Validate All Tables runs cross-table rules
The system SHALL provide a "Validate All Tables" button that runs all rules across every table in the workspace, including cross-table rules (MVD, FK integrity).

#### Scenario: Button triggers batch validation
- **WHEN** user clicks "Validate All Tables"
- **THEN** system iterates all tables across all modules and systems

#### Scenario: Results shown in dialog
- **WHEN** batch validation completes
- **THEN** a dialog window displays all violations grouped by table

### Requirement: MVD heuristic flag
The `no_mvd` rule SHALL only run during batch validation (not on single save). It SHALL flag tables that have ≥2 FK columns to different entity tables where none of those FK columns are part of the primary key.

#### Scenario: Table with 2 entity FKs flagged
- **WHEN** a table has FK columns to 2 different entity tables and neither FK column is part of the PK
- **THEN** the rule produces a warning-level violation

#### Scenario: Single FK not flagged
- **WHEN** a table has only 1 FK column
- **THEN** the MVD rule does NOT produce a violation

### Requirement: Batch results are read-only report
The validation results dialog SHALL be read-only. It SHALL display the table path, violation message, severity, and rule name for each violation.

#### Scenario: Results display
- **WHEN** batch validation produces violations
- **THEN** each violation shows: system/module/table path, rule name, severity icon, message

#### Scenario: Empty results
- **WHEN** all tables pass all rules
- **THEN** dialog shows "All tables pass validation"
