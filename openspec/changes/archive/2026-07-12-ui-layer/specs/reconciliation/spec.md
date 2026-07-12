## ADDED Requirements

### Requirement: Reconciliation dialog shows workspace drift
When `detect_changes()` returns mismatches, the system SHALL display a Reconciliation dialog.
The dialog SHALL list orphan modules and broken refs.
For ≤10 total mismatches, the dialog SHALL show individual rows with radio buttons:
- Integrate (add orphan to systems.json)
- Remove (remove broken ref from systems.json)
- Keep (leave as-is)
For >10 mismatches, the dialog SHALL show a summary with bulk actions:
- "Integrate all orphans"
- "Remove all broken refs"
- "Skip"

#### Scenario: Show reconciliation with few mismatches
- **WHEN** `detect_changes()` returns 3 orphans and 1 broken ref
- **THEN** dialog shows 4 rows, each with Integrate/Remove/Keep options

#### Scenario: Bulk reconciliation with many mismatches
- **WHEN** `detect_changes()` returns 20 orphans
- **THEN** dialog shows summary "20 orphan modules found" with "Integrate all" and "Skip" buttons

### Requirement: Reconciliation executes user choices
When user confirms, the system SHALL call `reconcile()` with the user's resolution.
The Treeview SHALL refresh after reconciliation.

#### Scenario: Apply reconciliation
- **WHEN** user selects "Integrate" for 2 orphans and clicks Confirm
- **THEN** `reconcile()` is called with those integrations
- **AND** the Treeview refreshes to show the integrated modules
