# Workspace Rules

## Purpose

Loads a `rules.json` rule profile from the workspace root. Evaluates rules on table save with two severity levels: `error` (blocks save) and `warning` (allows save but records violations for UI display).

## Requirements

### Requirement: Workspace loads rules from rules.json
The system SHALL load a `rules.json` file from the workspace root if it exists. If absent, the system SHALL operate with no convention rules (only JSON Schema validation active).

#### Scenario: Load rules on workspace init
- **WHEN** workspace root contains `rules.json`
- **THEN** system parses it as a rule profile and stores it in memory

#### Scenario: No rules file
- **WHEN** workspace root has no `rules.json`
- **THEN** rule validation is skipped entirely (no errors, no warnings)

### Requirement: Rules validate on save
The system SHALL evaluate all enabled rules against the table data before writing to disk. Rule errors SHALL raise `ValueError` and prevent the save. Rule warnings SHALL be collected and stored alongside the table data for UI display.

#### Scenario: Error blocks save
- **WHEN** user saves a table that violates an enabled rule with `severity: error`
- **THEN** the save is rejected with a `ValueError` listing all violations

#### Scenario: Warning allows save
- **WHEN** user saves a table that violates an enabled rule with `severity: warning`
- **THEN** the save succeeds and the warnings are stored in the table cache

### Requirement: Rule violation includes message
Each rule violation SHALL include the rule name, a human-readable message, and the affected field path.

#### Scenario: Violation message format
- **WHEN** a rule fails
- **THEN** the violation contains `rule_name`, `message`, and `field_path`

### Requirement: Error severity blocks save
Any rule with `severity: error` that produces violations SHALL prevent the table from being written. The `ValueError` raised SHALL list all error violations encountered.

#### Scenario: Multiple error violations
- **WHEN** a table violates 3 error-severity rules
- **THEN** the save is rejected and the error message lists all 3 violations

### Requirement: Warning stored and displayed
Warnings SHALL be returned alongside table data on read, and SHALL be shown in the UI when the table is viewed.

#### Scenario: Warning shown in UI
- **WHEN** user selects a table with warning violations
- **THEN** the detail panel displays the warnings in a visible area
