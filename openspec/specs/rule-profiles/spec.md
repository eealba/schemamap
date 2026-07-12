# Rule Profiles

## Purpose

Manages rule profiles as `rules.json` files. Includes bundled default profiles (English/Spanish) that users can load into the workspace, plus UI for adding, editing, deleting, and saving custom rules.

## Requirements

### Requirement: Bundle default profiles
The system SHALL bundle `profiles/espanol.json` and `profiles/english.json` as default rule profiles. These SHALL contain pre-configured rules matching each language's naming conventions.

#### Scenario: Local profiles exist
- **WHEN** inspecting the application's `profiles/` directory
- **THEN** `espanol.json` and `english.json` exist

### Requirement: Load Default Profile button
The Rules Tab SHALL have a "Load Default" button that lets the user select a bundled profile and copies it to the workspace's `rules.json`.

#### Scenario: Load Spanish profile
- **WHEN** user clicks "Load Default" and selects "Español"
- **THEN** workspace `rules.json` is overwritten with the contents of `profiles/espanol.json`

#### Scenario: Load English profile
- **WHEN** user clicks "Load Default" and selects "English"
- **THEN** workspace `rules.json` is overwritten with the contents of `profiles/english.json`

### Requirement: User can add/edit/delete rules
The Rules Tab SHALL provide UI to add new rules, edit existing rule parameters, and delete rules from the profile.

#### Scenario: Add new rule
- **WHEN** user clicks "Add Rule"
- **THEN** a form appears with rule type, target, params based on rule type, and severity

#### Scenario: Edit rule
- **WHEN** user selects a rule row and clicks "Edit"
- **THEN** the edit form is populated with the rule's current values

#### Scenario: Delete rule
- **WHEN** user selects a rule row and clicks "Delete"
- **THEN** the rule is removed from the list

### Requirement: Save rules to workspace
The system SHALL provide a "Save Profile" button that writes the current rule list to the workspace's `rules.json`.

#### Scenario: Save profile
- **WHEN** user edits rules and clicks "Save Profile"
- **THEN** `workspace/rules.json` is rewritten with the current rule list

### Requirement: Business sequence prefix rule
The Spanish profile SHALL include a `business_sequence_prefix` rule requiring `is_app_sequence` columns to match `^num_[a-z][a-z0-9_]*$`. The English profile SHALL include the same pattern.

#### Scenario: Spanish profile includes num_ prefix
- **WHEN** inspecting the Spanish default profile
- **THEN** a rule of type `business_sequence_prefix` with pattern `^num_[a-z][a-z0-9_]*$` exists

#### Scenario: English profile includes num_ prefix
- **WHEN** inspecting the English default profile
- **THEN** a rule of type `business_sequence_prefix` with pattern `^num_[a-z][a-z0-9_]*$` exists
