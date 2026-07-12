import tkinter as tk
import tkinter.messagebox as tkmb
from tkinter import ttk
from typing import List, Optional

from core.models import TableData, ColumnDef
from core.workspace import Workspace
from ui.column_editor import ColumnEditor


_PADDING = 2


class ColumnsTab(ttk.Frame):
    def __init__(self, parent: tk.Widget, workspace: Workspace) -> None:
        super().__init__(parent, padding=_PADDING)
        self._workspace = workspace
        self._sys_id: Optional[str] = None
        self._mod_id: Optional[str] = None
        self._table_name: Optional[str] = None

        cols = ("name", "type", "nullable", "hidden", "autoinc", "app_seq", "unique", "check", "length", "precision", "scale")
        self._tree = ttk.Treeview(self, columns=cols, selectmode="browse", show="headings")
        widths = (140, 160, 55, 50, 55, 55, 50, 120, 55, 65, 55)
        headers = ("Name", "Type", "Null", "Hid", "AI", "Seq", "UQ", "Check", "Len", "Prec", "Scale")
        for col, w, h in zip(cols, widths, headers):
            self._tree.heading(col, text=h)
            self._tree.column(col, width=w)

        vsb = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self._tree.yview)
        self._tree.configure(yscrollcommand=vsb.set)
        self._tree.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        bf = ttk.Frame(self)
        bf.pack(fill=tk.X, pady=(_PADDING, 0))
        ttk.Button(bf, text="Add",    command=self._add).pack(side=tk.LEFT, padx=1)
        ttk.Button(bf, text="Edit",   command=self._edit).pack(side=tk.LEFT, padx=1)
        ttk.Button(bf, text="Delete", command=self._delete).pack(side=tk.LEFT, padx=1)
        ttk.Separator(bf, orient=tk.VERTICAL).pack(side=tk.LEFT, padx=4, fill=tk.Y)
        ttk.Button(bf, text="▲ Up",   command=self._move_up).pack(side=tk.LEFT, padx=1)
        ttk.Button(bf, text="▼ Down", command=self._move_down).pack(side=tk.LEFT, padx=1)

    # ------------------------------------------------------------------

    def clear(self) -> None:
        self._tree.delete(*self._tree.get_children())

    def show_table(self, sys_id: str, mod_id: str, table_name: str) -> None:
        self._sys_id = sys_id
        self._mod_id = mod_id
        self._table_name = table_name
        self._refresh()

    def _refresh(self) -> None:
        sel_idx = self._selected_index()
        self.clear()
        if not (self._sys_id and self._mod_id and self._table_name):
            return
        td = self._workspace.get_table(self._sys_id, self._mod_id, self._table_name)
        if td is None:
            return
        pk_set = set(td.primary_key)
        for col in td.columns:
            tag = "pk" if col.name in pk_set else ""
            check_preview = col.check_constraint[:30] + "\u2026" if col.check_constraint and len(col.check_constraint) > 30 else (col.check_constraint or "")
            self._tree.insert("", tk.END,
                              values=(col.name, col.col_type,
                                      "Yes" if col.nullable else "No",
                                      "Yes" if col.is_hidden else "No",
                                      "Yes" if col.is_autoincrement else "",
                                      "Yes" if col.is_app_sequence else "",
                                      "Yes" if col.unique_constraint else "",
                                      check_preview,
                                      col.length or "", col.precision or "", col.scale or ""),
                              tags=(tag,) if tag else ())
        self._tree.tag_configure("pk", font=("TkDefaultFont", 0, "bold"))
        # restore selection
        if sel_idx is not None:
            children = self._tree.get_children()
            if children and sel_idx < len(children):
                self._tree.selection_set(children[sel_idx])

    def _selected_index(self) -> Optional[int]:
        sel = self._tree.selection()
        return self._tree.index(sel[0]) if sel else None

    def _load_td(self) -> Optional[TableData]:
        if not (self._sys_id and self._mod_id and self._table_name):
            return None
        return self._workspace.get_table(self._sys_id, self._mod_id, self._table_name)

    def _save_td(self, td: TableData, keep_idx: Optional[int] = None) -> None:
        try:
            self._workspace.put_table(td)
            self._refresh()
            if keep_idx is not None:
                children = self._tree.get_children()
                if children and keep_idx < len(children):
                    self._tree.selection_set(children[keep_idx])
        except ValueError as e:
            tkmb.showerror("Validation Error", str(e))

    # ------------------------------------------------------------------

    def _add(self) -> None:
        td = self._load_td()
        if td is None:
            return
        editor = ColumnEditor(self, td)
        self.wait_window(editor)
        self._save_td(td)

    def _edit(self) -> None:
        idx = self._selected_index()
        if idx is None:
            return
        td = self._load_td()
        if td is None or not (0 <= idx < len(td.columns)):
            return
        editor = ColumnEditor(self, td, edit_index=idx)
        self.wait_window(editor)
        self._save_td(td, keep_idx=idx)

    def _delete(self) -> None:
        idx = self._selected_index()
        if idx is None:
            return
        td = self._load_td()
        if td is None or not (0 <= idx < len(td.columns)):
            return
        col_name = td.columns[idx].name

        # guard: check PK, FKs, indexes
        refs: List[str] = []
        if col_name in td.primary_key:
            refs.append("Primary Key")
        for fk in td.foreign_keys:
            if col_name in fk.columns:
                refs.append("FK \"{}\"".format(fk.constraint_name))
        for ix in td.indexes:
            if col_name in (c for c, _ in ix.columns):
                refs.append("Index \"{}\"".format(ix.index_name))

        if refs:
            tkmb.showerror(
                "Cannot delete",
                "Column \"{}\" is in use:\n  • {}".format(
                    col_name, "\n  • ".join(refs)
                )
            )
            return

        if not tkmb.askyesno("Confirm", "Delete column \"{}\"?".format(col_name)):
            return
        td.columns.pop(idx)
        self._save_td(td)

    def _move_up(self) -> None:
        idx = self._selected_index()
        if idx is None or idx == 0:
            return
        td = self._load_td()
        if td is None or not (0 < idx < len(td.columns)):
            return
        td.columns[idx - 1], td.columns[idx] = td.columns[idx], td.columns[idx - 1]
        self._save_td(td, keep_idx=idx - 1)

    def _move_down(self) -> None:
        idx = self._selected_index()
        if idx is None:
            return
        td = self._load_td()
        if td is None or not (0 <= idx < len(td.columns) - 1):
            return
        td.columns[idx], td.columns[idx + 1] = td.columns[idx + 1], td.columns[idx]
        self._save_td(td, keep_idx=idx + 1)
