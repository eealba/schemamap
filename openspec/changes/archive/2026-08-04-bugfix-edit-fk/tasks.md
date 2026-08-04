## 1. Editor: expose result instead of mutating list

- [x] 1.1 In `ui/foreign_key_editor.py`, add `self.result = None` in `__init__` (before widget build).
- [x] 1.2 In `_save`, replace the `self._td.foreign_keys.append(ForeignKey(...))` block with `self.result = ForeignKey(...)`. Keep the validation block; remove the `td` reference from the append.
- [x] 1.3 Add a class docstring noting callers MUST check `self.result` after `wait_window`.

## 2. Caller: fix _add_fk and _edit_fk

- [x] 2.1 In `ui/keys_tab.py`, update `_add_fk` to read `editor.result` and append only when not None before `_save_td(td)`.
- [x] 2.2 In `ui/keys_tab.py`, rewrite `_edit_fk`: remove the pre-emptive `pop` and the length-check restore. Open editor with `prefill=td.foreign_keys[idx]`, then `if editor.result is not None: td.foreign_keys[idx] = editor.result`. Always call `_save_td(td)`.
- [x] 2.3 Verify no other call site uses `ForeignKeyEditor` (grep `ForeignKeyEditor(`); update any found.

## 3. Self-check

- [x] 3.1 Create `tests/test_fk_edit_cancel.py` — assert-based, no test framework. Build a temp workspace, a `TableData` with 2 foreign keys and 1 index. Monkey-patch `ForeignKeyEditor` / `IndexEditor` to short-circuit Cancel (result stays None) and Confirm (return a mutated copy). Assert list state for: FK edit cancel, FK edit confirm (in-place, no duplicate), index edit cancel, index edit confirm.
- [x] 3.2 Run `python tests/test_fk_edit_cancel.py` — must exit 0.

## 4. Bump version and changelog

- [x] 4.1 Bump `__version__` in `core/__init__.py` (PATCH bump).
- [x] 4.2 Add top-level `## [X.Y.Z] - YYYY-MM-DD` entry in `CHANGELOG.md` under **Fixed**: "Cancel on FK edit no longer deletes the foreign key; edit now replaces in place on Confirm."
