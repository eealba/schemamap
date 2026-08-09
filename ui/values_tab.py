import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Dict, List, Optional

from core.models import ColumnDef, LookupValue, LookupValueSet
from core.workspace import Workspace, resolve_key_column


_PADDING = 4


class ValuesTab(ttk.Frame):
    """Grid + form editor for the values (seed data) of any table.

    Columns are derived from the selected table's definition at render
    time: the key column (business key / PK) first, then the remaining
    columns in definition order. Each row may provide any subset of the
    columns; validation happens in `Workspace.save_values` against the
    sibling table.
    """
    def __init__(self, parent: tk.Widget, workspace: Workspace) -> None:
        super().__init__(parent, padding=_PADDING)
        self._workspace = workspace
        self._sys_id: Optional[str] = None
        self._mod_id: Optional[str] = None
        self._table_name: Optional[str] = None
        self._key_column: Optional[str] = None
        self._columns: List[ColumnDef] = []
        self._value_set: Optional[LookupValueSet] = None
        self._vars: Dict[str, tk.Variable] = {}
        self._editing_key: Optional[Any] = None  # None = "new row"

        self._build()

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------

    def _build(self) -> None:
        self.columnconfigure(0, weight=3)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        # Left: grid + empty state
        left = ttk.Frame(self)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, _PADDING))
        left.rowconfigure(0, weight=1)
        left.columnconfigure(0, weight=1)

        self._tree = ttk.Treeview(left, show="headings", selectmode="browse")
        self._tree.grid(row=0, column=0, sticky="nsew")
        ysb = ttk.Scrollbar(left, orient=tk.VERTICAL, command=self._tree.yview)
        ysb.grid(row=0, column=1, sticky="ns")
        self._tree.configure(yscrollcommand=ysb.set)
        self._tree.bind("<<TreeviewSelect>>", self._on_select_row)

        self._empty_label = ttk.Label(left, text="No values yet", anchor=tk.CENTER)
        # shown via grid when empty

        # Right: form
        right = ttk.Frame(self)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(1, weight=1)
        self._form_frame = ttk.Frame(right)
        self._form_frame.grid(row=0, column=0, columnspan=2, sticky="nsew")
        self._form_frame.columnconfigure(1, weight=1)

        # Buttons
        btns = ttk.Frame(right)
        btns.grid(row=1, column=0, columnspan=2, pady=(8, 0), sticky="ew")
        ttk.Button(btns, text="Add", command=self._on_add).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(btns, text="Save", command=self._on_save).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(btns, text="Delete", command=self._on_delete).pack(side=tk.LEFT)
        ttk.Button(btns, text="Clear Form", command=self._clear_form).pack(side=tk.RIGHT)

        self._status_var = tk.StringVar(value="")
        ttk.Label(right, textvariable=self._status_var, foreground="#666").grid(
            row=2, column=0, columnspan=2, sticky="w", pady=(8, 0)
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def bind_notebook(self, notebook: ttk.Notebook) -> None:
        self._notebook = notebook
        notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed, add="+")

    def show_table(self, sys_id: str, mod_id: str, table_name: str) -> None:
        self._sys_id = sys_id
        self._mod_id = mod_id
        self._table_name = table_name
        table = self._workspace.get_table(sys_id, mod_id, table_name)
        if table is None:
            self.clear()
            return
        self._columns = list(table.columns)
        self._key_column = resolve_key_column(table.to_dict())
        self._load_if_active()

    def clear(self) -> None:
        self._sys_id = None
        self._mod_id = None
        self._table_name = None
        self._key_column = None
        self._columns = []
        self._value_set = None
        self._editing_key = None
        self._rebuild_form()
        self._rebuild_grid()
        self._refresh_empty()

    # ------------------------------------------------------------------
    # Lazy load
    # ------------------------------------------------------------------

    def _is_active_tab(self) -> bool:
        nb = getattr(self, "_notebook", None)
        if nb is None:
            return False
        try:
            return nb.select() == str(self)
        except tk.TclError:
            return False

    def _load_if_active(self) -> None:
        if not (self._sys_id and self._mod_id and self._table_name):
            self.clear()
            return
        if not self._is_active_tab():
            # Defer until the user opens the tab.
            return
        try:
            self._value_set = self._workspace.get_values(
                self._sys_id, self._mod_id, self._table_name
            )
        except Exception as e:  # WorkspaceError or parse error
            self._value_set = None
            self._status_var.set("Load error: {}".format(e))
        self._editing_key = None
        self._rebuild_form()
        self._rebuild_grid()
        self._refresh_empty()

    def _on_tab_changed(self, _event=None) -> None:
        if self._is_active_tab():
            self._load_if_active()

    # ------------------------------------------------------------------
    # Grid
    # ------------------------------------------------------------------

    def _grid_columns(self) -> List[str]:
        names = [c.name for c in self._columns]
        if self._key_column and self._key_column in names:
            names = [self._key_column] + [n for n in names if n != self._key_column]
        return names

    def _rebuild_form(self) -> None:
        # Drop any previous per-column widgets.
        for child in self._form_frame.winfo_children():
            if child.winfo_class() in ("TLabel", "TEntry", "TCheckbutton"):
                child.destroy()
        self._vars = {}
        cols = self._grid_columns()
        for i, name in enumerate(cols):
            col = next((c for c in self._columns if c.name == name), None)
            ttk.Label(self._form_frame, text="{}:".format(name)).grid(
                row=i, column=0, sticky="w", pady=2
            )
            if col is not None and _is_bool(col.col_type):
                var = tk.BooleanVar()
                ttk.Checkbutton(self._form_frame, text="", variable=var).grid(
                    row=i, column=1, sticky="w", pady=2
                )
            else:
                var = tk.StringVar()
                ttk.Entry(self._form_frame, textvariable=var).grid(
                    row=i, column=1, sticky="ew", pady=2
                )
            self._vars[name] = var

    def _rebuild_grid(self) -> None:
        cols = self._grid_columns()
        self._tree.configure(columns=cols)
        for col in cols:
            self._tree.heading(col, text=col)
            self._tree.column(col, width=180, anchor=tk.W)
        for iid in self._tree.get_children():
            self._tree.delete(iid)
        if not self._value_set or not self._key_column:
            return
        rows = sorted(self._value_set.values,
                      key=lambda v: str(v.data.get(self._key_column, "")))
        for v in rows:
            key = v.data.get(self._key_column)
            row = [v.data.get(c) for c in cols]
            self._tree.insert("", tk.END, iid=str(key), values=row)

    def _refresh_empty(self) -> None:
        if self._value_set and self._value_set.values:
            self._empty_label.grid_remove()
            self._tree.grid()
        else:
            self._tree.grid_remove()
            self._empty_label.grid(row=0, column=0, sticky="nsew")

    # ------------------------------------------------------------------
    # Form
    # ------------------------------------------------------------------

    def _clear_form(self) -> None:
        self._editing_key = None
        for name, var in self._vars.items():
            if isinstance(var, tk.BooleanVar):
                var.set(False)
            else:
                var.set("")

    def _populate_form(self, value: LookupValue) -> None:
        self._editing_key = value.data.get(self._key_column)
        for name, var in self._vars.items():
            if isinstance(var, tk.BooleanVar):
                var.set(bool(value.data.get(name, False)))
            else:
                var.set("" if value.data.get(name) is None else str(value.data.get(name)))

    def _row_from_form(self) -> dict:
        row: dict = {}
        for name, var in self._vars.items():
            col = next((c for c in self._columns if c.name == name), None)
            if isinstance(var, tk.BooleanVar):
                row[name] = bool(var.get())
                continue
            raw = var.get().strip()
            if not raw:
                continue  # empty value -> column omitted (subset row)
            if col is None or _is_number(col.col_type):
                try:
                    row[name] = float(raw) if "." in raw else int(raw)
                except ValueError:
                    row[name] = raw
            elif col is not None and _is_integer(col.col_type):
                try:
                    row[name] = int(raw)
                except ValueError:
                    row[name] = raw
            else:
                row[name] = raw
        return row

    def _on_select_row(self, _event=None) -> None:
        sel = self._tree.selection()
        if not sel or not self._value_set or not self._key_column:
            return
        existing = self._value_set.by_code(sel[0])
        if existing is not None:
            self._populate_form(existing)

    def _on_add(self) -> None:
        self._clear_form()
        self._status_var.set("Fill the form and click Save to add a new row.")

    def _on_save(self) -> None:
        if self._value_set is None or not self._key_column:
            return
        row = self._row_from_form()
        if row.get(self._key_column) in (None, ""):
            messagebox.showerror("Save", "Key column '{}' is required.".format(self._key_column))
            return
        key = row[self._key_column]
        if self._editing_key is not None and self._editing_key != key:
            if self._value_set.by_code(key) is not None:
                messagebox.showerror("Save", "Key '{}' already exists.".format(key))
                return
        new_value = LookupValue(data=row, key_column=self._key_column)
        if self._editing_key is None or self._editing_key == key:
            if self._editing_key is None:
                if self._value_set.by_code(key) is not None:
                    messagebox.showerror("Save", "Key '{}' already exists.".format(key))
                    return
                self._value_set.values.append(new_value)
            else:
                for i, v in enumerate(self._value_set.values):
                    if v.data.get(self._key_column) == self._editing_key:
                        self._value_set.values[i] = new_value
                        break
        else:
            # Editing -> renaming key: remove old, append new
            self._value_set.remove(self._editing_key)
            self._value_set.values.append(new_value)
        try:
            self._workspace.save_values(self._value_set)
        except Exception as e:
            messagebox.showerror("Save failed", str(e))
            return
        self._editing_key = key
        self._rebuild_grid()
        self._refresh_empty()
        if self._tree.exists(str(key)):
            self._tree.selection_set(str(key))
            self._tree.see(str(key))
        self._status_var.set("Saved.")

    def _on_delete(self) -> None:
        if self._value_set is None or not self._key_column:
            return
        key = self._editing_key
        if key is None:
            sel = self._tree.selection()
            if sel:
                key = sel[0]
        if key is None:
            messagebox.showinfo("Delete", "Select a row first.")
            return
        if not messagebox.askyesno("Delete value", "Delete row '{}'?".format(key)):
            return
        self._value_set.remove(key)
        try:
            self._workspace.save_values(self._value_set)
        except Exception as e:
            messagebox.showerror("Delete failed", str(e))
            return
        self._clear_form()
        self._rebuild_grid()
        self._refresh_empty()
        self._status_var.set("Deleted '{}'.".format(key))


def _is_bool(col_type: str) -> bool:
    return (col_type or "").upper() == "BOOLEAN"


def _is_number(col_type: str) -> bool:
    return (col_type or "").upper() in ("NUMBER", "DECIMAL", "FLOAT", "DOUBLE")


def _is_integer(col_type: str) -> bool:
    return (col_type or "").upper() in ("INT", "INTEGER", "BIGINT", "SMALLINT")
