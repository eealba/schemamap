## Why

In the table editor, clicking "Edit" on a Foreign Key opens a panel and, on **Cancel**, the FK is silently removed from the table. Edit must never delete — only Confirm applies changes. The same risk must be audited for the Index edit flow.

## What Changes

- Fix `KeysTab._edit_fk` so Cancel no longer removes the FK from `td.foreign_keys`. The editor must work on a working copy (or the original) and only commit to the table list on Confirm.
- Fix the same handler so Confirm replaces the FK in place at its original index, not appends a duplicate.
- Audit the Index edit flow (`KeysTab._edit_index` / `IndexEditor`); confirm Cancel is a no-op. If any pre-emptive mutation exists, apply the same pattern.
- Add a self-check (one small test or assert-based demo) covering: open FK editor → Cancel → FK still present at original index; open FK editor → Confirm edited values → FK replaced in place, no duplicate.

## Capabilities

### New Capabilities
- `fk-edit-cancel-safety`: Edit dialogs for foreign keys (and indexes, by extension) must never mutate the underlying table list on Cancel; they only commit on Confirm.

### Modified Capabilities
- *(none — this is a bug fix; the requirement it enforces is implicit in any edit dialog and will be captured as a new spec under the new capability above.)*

## Impact

- `ui/keys_tab.py` — `_edit_fk` handler (root cause at line ~138 pre-emptive `pop` + broken restore).
- `ui/foreign_key_editor.py` — `_save` currently only `append`s; caller must replace in place.
- `ui/keys_tab.py` — `_edit_index` (audit only; current behavior is safe).
- `ui/components/keys_tab.py` `IndexEditor` (audit only; current Cancel is safe).
- Persistence: `workspace.put_table(td)` via `_save_td` — no change; it correctly persists whatever the list holds once the mutation is fixed upstream.
- No public API change. No third-party deps. Tk-only.
