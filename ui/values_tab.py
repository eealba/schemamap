import os
import tkinter as tk
from tkinter import messagebox, ttk
from typing import List, Optional

from core.models import LookupValue, LookupValueSet
from core.workspace import Workspace
from ui._lang_codes import lang_code_for_profile


_PADDING = 4


def _profiles_dir() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(os.path.dirname(here), "profiles")


def _discover_lang_codes() -> List[str]:
    pdir = _profiles_dir()
    if not os.path.isdir(pdir):
        return []
    codes: List[str] = []
    for name in sorted(os.listdir(pdir)):
        if not name.endswith(".json"):
            continue
        codes.append(lang_code_for_profile(name))
    return codes


class ValuesTab(ttk.Frame):
    """Grid + form editor for the values of a catalog / lookup table.

    Columns are derived from `profiles/*.json` at render time. The first
    column is always `cod_<table>`. The grid is sorted by code ascending.
    Add / Save / Delete operate on the in-memory `LookupValueSet` and
    commit through `Workspace.save_values`.
    """
    def __init__(self, parent: tk.Widget, workspace: Workspace) -> None:
        super().__init__(parent, padding=_PADDING)
        self._workspace = workspace
        self._sys_id: Optional[str] = None
        self._mod_id: Optional[str] = None
        self._table_name: Optional[str] = None
        self._value_set: Optional[LookupValueSet] = None
        self._lang_codes: List[str] = _discover_lang_codes()
        self._editing_code: Optional[str] = None  # None = "new row"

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

        ttk.Label(right, text="Code:").grid(row=0, column=0, sticky="w", pady=2)
        self._code_var = tk.StringVar()
        self._code_entry = ttk.Entry(right, textvariable=self._code_var)
        self._code_entry.grid(row=0, column=1, sticky="ew", pady=2)

        self._desc_entries: dict = {}
        for i, code in enumerate(self._lang_codes, start=1):
            ttk.Label(right, text="descripcion_{}:".format(code)).grid(
                row=i, column=0, sticky="w", pady=2
            )
            var = tk.StringVar()
            entry = ttk.Entry(right, textvariable=var)
            entry.grid(row=i, column=1, sticky="ew", pady=2)
            self._desc_entries[code] = var

        # Buttons
        btns = ttk.Frame(right)
        btns.grid(row=len(self._lang_codes) + 2, column=0, columnspan=2, pady=(8, 0), sticky="ew")
        ttk.Button(btns, text="Add", command=self._on_add).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(btns, text="Save", command=self._on_save).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(btns, text="Delete", command=self._on_delete).pack(side=tk.LEFT)
        ttk.Button(btns, text="Clear Form", command=self._clear_form).pack(side=tk.RIGHT)

        self._status_var = tk.StringVar(value="")
        ttk.Label(right, textvariable=self._status_var, foreground="#666").grid(
            row=len(self._lang_codes) + 3, column=0, columnspan=2, sticky="w", pady=(8, 0)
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
        self._load_if_active()

    def clear(self) -> None:
        self._sys_id = None
        self._mod_id = None
        self._table_name = None
        self._value_set = None
        self._editing_code = None
        self._clear_form()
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
        self._editing_code = None
        self._clear_form()
        self._rebuild_grid()
        self._refresh_empty()

    def _on_tab_changed(self, _event=None) -> None:
        if self._is_active_tab():
            self._load_if_active()

    # ------------------------------------------------------------------
    # Grid
    # ------------------------------------------------------------------

    def _cod_column_name(self) -> str:
        return "cod_{}".format((self._table_name or "").lower())

    def _rebuild_grid(self) -> None:
        columns = [self._cod_column_name()] + [
            "descripcion_{}".format(c) for c in self._lang_codes
        ]
        self._tree.configure(columns=columns)
        for col in columns:
            self._tree.heading(col, text=col)
            self._tree.column(col, width=180, anchor=tk.W)
        # Reset rows
        for iid in self._tree.get_children():
            self._tree.delete(iid)
        if not self._value_set:
            return
        rows = sorted(self._value_set.values, key=lambda v: v.code)
        for v in rows:
            row = [v.code] + [v.descriptions.get(code, "") for code in self._lang_codes]
            self._tree.insert("", tk.END, iid=v.code, values=row)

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
        self._editing_code = None
        self._code_var.set("")
        for var in self._desc_entries.values():
            var.set("")

    def _populate_form(self, value: LookupValue) -> None:
        self._editing_code = value.code
        self._code_var.set(value.code)
        for code, var in self._desc_entries.items():
            var.set(value.descriptions.get(code, ""))

    def _on_select_row(self, _event=None) -> None:
        sel = self._tree.selection()
        if not sel or not self._value_set:
            return
        code = sel[0]
        existing = self._value_set.by_code(code)
        if existing is not None:
            self._populate_form(existing)

    def _on_add(self) -> None:
        self._clear_form()
        self._status_var.set("Fill the form and click Save to add a new row.")

    def _on_save(self) -> None:
        if self._value_set is None:
            return
        code = self._code_var.get().strip()
        if not code:
            messagebox.showerror("Save", "Code is required.")
            return
        if self._editing_code is not None and self._editing_code != code:
            if self._value_set.by_code(code) is not None:
                messagebox.showerror("Save", "Code '{}' already exists.".format(code))
                return
        descriptions = {}
        for lang, var in self._desc_entries.items():
            text = var.get().strip()
            if text:
                descriptions[lang] = text
        new_value = LookupValue(code=code, descriptions=descriptions)
        if self._editing_code is None or self._editing_code == code:
            # Add or update
            if self._editing_code is None:
                if self._value_set.by_code(code) is not None:
                    messagebox.showerror("Save", "Code '{}' already exists.".format(code))
                    return
                self._value_set.values.append(new_value)
            else:
                # replace in place to keep order
                for i, v in enumerate(self._value_set.values):
                    if v.code == self._editing_code:
                        self._value_set.values[i] = new_value
                        break
        else:
            # Editing -> renaming code: remove old, append new
            self._value_set.remove(self._editing_code)
            self._value_set.values.append(new_value)
        try:
            self._workspace.save_values(self._value_set)
        except Exception as e:
            messagebox.showerror("Save failed", str(e))
            return
        self._editing_code = code
        self._rebuild_grid()
        self._refresh_empty()
        # Re-select the saved row
        if self._tree.exists(code):
            self._tree.selection_set(code)
            self._tree.see(code)
        self._status_var.set("Saved.")

    def _on_delete(self) -> None:
        if self._value_set is None:
            return
        code = self._editing_code
        if code is None:
            sel = self._tree.selection()
            if sel:
                code = sel[0]
        if not code:
            messagebox.showinfo("Delete", "Select a row first.")
            return
        if not messagebox.askyesno("Delete value", "Delete row '{}'?".format(code)):
            return
        self._value_set.remove(code)
        try:
            self._workspace.save_values(self._value_set)
        except Exception as e:
            messagebox.showerror("Delete failed", str(e))
            return
        self._clear_form()
        self._rebuild_grid()
        self._refresh_empty()
        self._status_var.set("Deleted '{}'.".format(code))
