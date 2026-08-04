## Context

`KeysTab._edit_fk` (ui/keys_tab.py:127) pre-emptively pops the FK from `td.foreign_keys` *before* the editor opens, hoping the editor's `_save` will re-append. The editor's `_save` (ui/foreign_key_editor.py:130) does only `append`, never replace. So:

- **Cancel** → no append happens, the broken "restore" check `if len(td.foreign_keys) == idx` only fires when the FK was the last one. For any non-last FK, the FK is silently deleted, then `_save_td` persists the deletion.
- **Confirm** → editor appends a new FK, but the original slot is gone. The list ends up with a duplicate-ish entry at the end, not an in-place edit.

`KeysTab._edit_index` (ui/keys_tab.py:177) and `IndexEditor` (ui/components/keys_tab.py) already follow the correct pattern: the editor stores its result on `self.result`, the caller decides whether to write. Cancel is a clean no-op. We must not regress this.

The `IndexEditor` in `ui/components/keys_tab.py` is the one used by `_add_index`/`_edit_index` (already safe). There is no `IndexEditor` in `ui/keys_tab.py` itself — only `ForeignKeyEditor` lives there. The audit in proposal.md confirms only the FK path is broken.

## Goals / Non-Goals

**Goals:**
- Cancel on FK edit is a no-op against `td.foreign_keys`.
- Confirm on FK edit replaces the FK in place at its original index.
- Keep `_add_fk` working as it does today.
- Confirm Index edit flow stays correct (no behavior change there).

**Non-Goals:**
- Refactoring `ForeignKeyEditor` into a generic edit/add pattern.
- Changing persistence layer (`workspace.put_table`).
- Changing `_add_fk` add path.

## Decisions

### Decision 1: Mirror the index-edit pattern for FK
Change `KeysTab._edit_fk` to match `_edit_index`:
- Do **not** pop before opening.
- Open the editor with `prefill=td.foreign_keys[idx]`.
- The editor exposes its result via a new `result` attribute (like `IndexEditor`).
- After `wait_window`, if `editor.result is not None`, do `td.foreign_keys[idx] = editor.result`; otherwise leave the list alone.
- Always call `_save_td(td)` afterwards (it writes the current state — same shape as `_edit_index`).

**Why:** Smallest diff, proven pattern already in the same file, symmetric with index flow.

**Alternatives considered:**
- *Pop-then-restore (current)*: broken for non-last index, requires fragile length check. Rejected.
- *Two-step in editor: Save=insert, Cancel=insert-original*: keeps editor dumb, but requires a flag in the editor (`mode="edit"`) and the same fragile length guess. Rejected — leaves two buggy code paths.

### Decision 2: Teach `ForeignKeyEditor` to expose `self.result`
Add `self.result` set by `_save` instead of (or in addition to) the current `append`-to-`td.foreign_keys`. `_save` builds the `ForeignKey` and assigns `self.result = ForeignKey(...)`; remove the `td.foreign_keys.append(...)` line. Cancel leaves `self.result = None` (initial value).

`_add_fk` is currently:
```python
editor = ForeignKeyEditor(self, self._workspace, td, self._sys_id, self._mod_id)
self.wait_window(editor)
self._save_td(td)
```
After the change, it must do:
```python
editor = ForeignKeyEditor(self, self._workspace, td, self._sys_id, self._mod_id)
self.wait_window(editor)
if editor.result is not None:
    td.foreign_keys.append(editor.result)
self._save_td(td)
```

**Why:** Makes the editor a pure value producer. Caller owns list mutation. Removes the add-vs-edit split in the editor entirely.

**Alternatives considered:**
- *Keep `append` in editor, gate by `prefill` flag*: adds branching for the editor. Rejected — leaks mode into the view.

### Decision 3: Index flow stays untouched
Don't change `IndexEditor` or `_edit_index`. Spec covers it (defense in depth) but the audit in the proposal confirms it's already correct.

## Risks / Trade-offs

- **Risk:** `_add_fk` regresses if we forget the `if editor.result is not None` check. → Mitigation: covered by the self-check in tasks.md (open Add dialog → Cancel → list unchanged; open Add → Confirm → appended).
- **Risk:** `ForeignKeyEditor` is referenced from other call sites. → Mitigation: grep for `ForeignKeyEditor(` before the edit; if only `_add_fk` and `_edit_fk` call it, single fix.
- **Risk:** If a future caller forgets to read `editor.result`, the FK is lost. → Mitigation: docstring on `ForeignKeyEditor` saying "MUST check `self.result` after `wait_window`".

## Migration Plan

- Single-file change to `ui/keys_tab.py` (`_edit_fk`, `_add_fk`).
- Single-file change to `ui/foreign_key_editor.py` (`_save` — drop `append`, set `self.result`; init `self.result = None`).
- Add one self-check (`tests/test_fk_edit_cancel.py` — assert-based, no test framework required) covering: open editor for a non-last FK, simulate Cancel, assert list unchanged; simulate Confirm, assert in-place replace.
- No data migration. No on-disk format change. `_save_td` round-trip already preserves whatever list state it gets.

Rollback: revert the three-file diff. No persisted data risk because the bug only overwrites with shorter lists, and the fix only writes correctly.

## Open Questions

- None. Scope is bounded, audit done, spec written.
