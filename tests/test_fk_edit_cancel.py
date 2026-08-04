"""Self-check: FK/Index edit cancel does not mutate the table.

We can't drive a real Toplevel's Save/Cancel button click without an X server
harness, so we monkeypatch `ForeignKeyEditor.__init__` and `IndexEditor.__init__`
to short-circuit UI construction and just produce a stand-in object with the
`result` attribute set per scenario. We then call `KeysTab._add_fk`,
`_edit_fk`, `_add_index`, `_edit_index` directly — the bug was in these callers
and in the original `ForeignKeyEditor._save` (which used to mutate the list).
"""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import tkinter as tk

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.models import ColumnDef, ForeignKey, IndexDef, TableData
from core.workspace import Workspace
from ui import keys_tab as kt
from ui.foreign_key_editor import ForeignKeyEditor


def _make_workspace():
    tmp = Path(tempfile.mkdtemp(suffix="_schemamap_fkedit_test"))
    (tmp / "systems.json").write_text(json.dumps({
        "systems": [
            {
                "system_id": "crm_system",
                "system_name": "CRM",
                "modules": [
                    {"module_id": "mod_customers", "module_name": "Customers"},
                ],
            },
        ],
    }) + "\n")
    (tmp / "crm_system").mkdir()
    (tmp / "crm_system" / "mod_customers").mkdir()
    return tmp


def _seed_table(ws: Workspace) -> TableData:
    td = TableData(
        table_name="ORDERS",
        system_id="crm_system",
        module_id="mod_customers",
        description="orders",
        columns=[ColumnDef(name="ID", col_type="NUMBER", nullable=False, is_hidden=False)],
        primary_key=["ID"],
        foreign_keys=[
            ForeignKey(constraint_name="FK_A", columns=["ID"],
                       target_system="crm_system", target_module="mod_customers",
                       target_table="CUSTOMER_REFS", target_columns=["ID"]),
            ForeignKey(constraint_name="FK_B", columns=["ID"],
                       target_system="crm_system", target_module="mod_customers",
                       target_table="CUSTOMER_REFS", target_columns=["ID"]),
        ],
        indexes=[
            IndexDef(index_name="IDX_A", is_unique=False, columns=[("ID", "ASC")]),
        ],
    )
    ws.put_table(td)
    return td


def _fresh_table(ws: Workspace) -> TableData:
    return ws.get_table("crm_system", "mod_customers", "ORDERS")


def _make_tab(root: tk.Tk, ws: Workspace) -> kt.KeysTab:
    tab = kt.KeysTab(root, ws)
    tab.show_table("crm_system", "mod_customers", "ORDERS")
    # short-circuit modal wait: the test fakes the editor and the caller
    # only cares about post-wait_window behavior
    tab.wait_window = lambda w: None  # type: ignore[method-assign]
    return tab


def _fake_editor(result):
    """Build a stand-in object that mimics ForeignKeyEditor / IndexEditor.

    `__init__` does the UI work in real life; here we just attach a
    `result` attribute and let the caller's `wait_window` be a no-op.
    """
    return SimpleNamespace(result=result, destroy=lambda: None)


class TestFkEditCancel(unittest.TestCase):

    def setUp(self):
        self.tmp = _make_workspace()
        self.ws = Workspace(str(self.tmp))
        _seed_table(self.ws)
        self.root = tk.Tk()
        self.root.withdraw()

    def tearDown(self):
        try:
            self.root.destroy()
        except tk.TclError:
            pass
        shutil.rmtree(str(self.tmp))

    # ---- FK edit ------------------------------------------------------- #

    def test_fk_edit_cancel_preserves_non_last_fk(self):
        """Regression: editing a non-last FK and clicking Cancel used to delete it."""
        tab = _make_tab(self.root, self.ws)
        sel = self.root.children[list(self.root.children)[0]]  # not needed
        # pick the first FK row (index 0) — the broken code popped it
        tab._fk_tree.selection_set(tab._fk_tree.get_children()[0])
        with patch.object(kt, "ForeignKeyEditor", lambda *a, **kw: _fake_editor(None)):
            tab._edit_fk()
        td = _fresh_table(self.ws)
        self.assertEqual(len(td.foreign_keys), 2)
        self.assertEqual(td.foreign_keys[0].constraint_name, "FK_A")
        self.assertEqual(td.foreign_keys[1].constraint_name, "FK_B")

    def test_fk_edit_cancel_preserves_last_fk(self):
        tab = _make_tab(self.root, self.ws)
        tab._fk_tree.selection_set(tab._fk_tree.get_children()[1])
        with patch.object(kt, "ForeignKeyEditor", lambda *a, **kw: _fake_editor(None)):
            tab._edit_fk()
        td = _fresh_table(self.ws)
        self.assertEqual(len(td.foreign_keys), 2)
        self.assertEqual(td.foreign_keys[1].constraint_name, "FK_B")

    def test_fk_edit_confirm_replaces_in_place(self):
        tab = _make_tab(self.root, self.ws)
        tab._fk_tree.selection_set(tab._fk_tree.get_children()[0])
        new_fk = ForeignKey(
            constraint_name="FK_A_EDITED", columns=["ID"],
            target_system="crm_system", target_module="mod_customers",
            target_table="CUSTOMER_REFS", target_columns=["ID"],
        )
        with patch.object(kt, "ForeignKeyEditor", lambda *a, **kw: _fake_editor(new_fk)):
            tab._edit_fk()
        td = _fresh_table(self.ws)
        self.assertEqual(len(td.foreign_keys), 2)
        self.assertEqual(td.foreign_keys[0].constraint_name, "FK_A_EDITED")
        self.assertEqual(td.foreign_keys[1].constraint_name, "FK_B")

    def test_fk_add_confirm_appends(self):
        tab = _make_tab(self.root, self.ws)
        new_fk = ForeignKey(
            constraint_name="FK_C", columns=["ID"],
            target_system="crm_system", target_module="mod_customers",
            target_table="CUSTOMER_REFS", target_columns=["ID"],
        )
        with patch.object(kt, "ForeignKeyEditor", lambda *a, **kw: _fake_editor(new_fk)):
            tab._add_fk()
        td = _fresh_table(self.ws)
        self.assertEqual(len(td.foreign_keys), 3)
        self.assertEqual(td.foreign_keys[2].constraint_name, "FK_C")

    def test_fk_add_cancel_does_not_append(self):
        tab = _make_tab(self.root, self.ws)
        with patch.object(kt, "ForeignKeyEditor", lambda *a, **kw: _fake_editor(None)):
            tab._add_fk()
        td = _fresh_table(self.ws)
        self.assertEqual(len(td.foreign_keys), 2)

    # ---- Index edit (was already correct; lock the behavior in) ------- #

    def test_index_edit_cancel_preserves(self):
        tab = _make_tab(self.root, self.ws)
        tab._idx_tree.selection_set(tab._idx_tree.get_children()[0])
        with patch.object(kt, "IndexEditor", lambda *a, **kw: _fake_editor(None)):
            tab._edit_index()
        td = _fresh_table(self.ws)
        self.assertEqual(len(td.indexes), 1)
        self.assertEqual(td.indexes[0].index_name, "IDX_A")

    def test_index_edit_confirm_replaces_in_place(self):
        tab = _make_tab(self.root, self.ws)
        tab._idx_tree.selection_set(tab._idx_tree.get_children()[0])
        new_idx = IndexDef(index_name="IDX_A_EDITED", is_unique=True,
                           columns=[("ID", "DESC")])
        with patch.object(kt, "IndexEditor", lambda *a, **kw: _fake_editor(new_idx)):
            tab._edit_index()
        td = _fresh_table(self.ws)
        self.assertEqual(len(td.indexes), 1)
        self.assertEqual(td.indexes[0].index_name, "IDX_A_EDITED")
        self.assertTrue(td.indexes[0].is_unique)
        self.assertEqual(td.indexes[0].columns, [("ID", "DESC")])

    # ---- Editor contract: must not mutate the list on Save either ----- #

    def test_fk_editor_save_sets_result_not_list(self):
        """ForeignKeyEditor._save must not touch td.foreign_keys itself."""
        td = _fresh_table(self.ws)
        before = list(td.foreign_keys)
        editor = ForeignKeyEditor.__new__(ForeignKeyEditor)
        editor._td = td
        # call _save with a stand-in that always passes validation
        editor._constraint_var = tk.StringVar(value="FK_X")
        editor._src_var = tk.StringVar(value="ID")
        editor._tsys_var = tk.StringVar(value="crm_system")
        editor._tmod_var = tk.StringVar(value="mod_customers")
        editor._ttbl_var = tk.StringVar(value="ORDERS")
        editor._tcol_var = tk.StringVar(value="ID")
        # build a no-op destroy to avoid Tk widget path
        editor.destroy = lambda: None  # type: ignore[method-assign]
        editor._save()
        self.assertEqual(td.foreign_keys, before)
        self.assertIsNotNone(editor.result)
        self.assertEqual(editor.result.constraint_name, "FK_X")


if __name__ == "__main__":
    unittest.main(verbosity=2)
