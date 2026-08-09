import tkinter as tk
import tkinter.messagebox as tkmb
from tkinter import ttk
from typing import Optional

from core.models import TableData, ColumnDef
from core.workspace import Workspace, KINGDOM_LABELS, UNCLASSIFIED_LABEL


_PADDING = 4
_TYPES = ["CHAR", "VARCHAR2", "NUMBER", "DATE", "TIMESTAMP", "CLOB", "BLOB", "BOOLEAN", "UUID", "VIRTUAL"]

_KINGDOM_OPTIONS: list = [(UNCLASSIFIED_LABEL, None)]
_KINGDOM_OPTIONS.extend((label, k) for k, label in KINGDOM_LABELS.items())
_KINGDOM_LABELS_BY_ID: dict = {k: label for label, k in _KINGDOM_OPTIONS}


class GeneralTab(ttk.Frame):
    def __init__(self, parent: tk.Widget, workspace: Workspace) -> None:
        super().__init__(parent, padding=_PADDING)
        self._workspace = workspace
        self._sys_id: Optional[str] = None
        self._mod_id: Optional[str] = None
        self._table_name: Optional[str] = None
        self._desc_widget: Optional[tk.Text] = None
        self._kingdom_var: Optional[tk.StringVar] = None

        self._body = ttk.Frame(self)
        self._body.pack(fill=tk.BOTH, expand=True)
        self._save_btn = ttk.Button(self, text="Save", command=self._save)
        self._save_btn.pack(anchor=tk.W, pady=(_PADDING, 0))

    def _rebuild(self) -> None:
        self._body.destroy()
        self._body = ttk.Frame(self)
        self._body.pack(fill=tk.BOTH, expand=True, before=self._save_btn)
        self._desc_widget = None
        self._kingdom_var = None

    def _row(self, label: str) -> ttk.Frame:
        f = ttk.Frame(self._body)
        f.pack(fill=tk.X, padx=_PADDING, pady=2)
        ttk.Label(f, text=label + ":", width=14, anchor=tk.W).pack(side=tk.LEFT)
        return f

    def _readonly(self, label: str, value: str) -> None:
        f = self._row(label)
        e = ttk.Entry(f)
        e.insert(0, value)
        e.configure(state="readonly")
        e.pack(side=tk.LEFT, fill=tk.X, expand=True)

    def _textarea(self, label: str, value: str) -> tk.Text:
        f = self._row(label)
        t = tk.Text(f, height=5, wrap=tk.WORD)
        t.insert("1.0", value)
        t.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        return t

    def show_system(self, sys_id: str) -> None:
        self._rebuild()
        self._sys_id = sys_id
        self._mod_id = None
        self._table_name = None
        info = self._workspace.get_system(sys_id)
        self._readonly("System ID", info.system_id)
        self._desc_widget = self._textarea("System Name", info.system_name)
        self._body.update_idletasks()

    def show_table(self, sys_id: str, mod_id: str, table_name: str) -> None:
        self._rebuild()
        self._sys_id = sys_id
        self._mod_id = mod_id
        self._table_name = table_name
        td = self._workspace.get_table(sys_id, mod_id, table_name)
        if td is None:
            ttk.Label(self._body, text="Table not found.", foreground="red").pack(pady=20)
            return
        self._readonly("Table Name", td.table_name)
        self._readonly("System",     td.system_id)
        self._readonly("Module",     td.module_id)

        f = self._row("Kingdom")
        self._kingdom_var = tk.StringVar()
        current_label = _KINGDOM_LABELS_BY_ID.get(td.kingdom, UNCLASSIFIED_LABEL)
        cb = ttk.Combobox(f, textvariable=self._kingdom_var, state="readonly",
                          values=[label for label, _ in _KINGDOM_OPTIONS])
        cb.set(current_label)
        cb.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self._desc_widget = self._textarea("Description", td.description)
        self._body.update_idletasks()

    def _save(self) -> None:
        if self._sys_id is None:
            return
        text = self._desc_widget.get("1.0", tk.END).strip() if self._desc_widget else ""

        if self._table_name and self._mod_id:
            td = self._workspace.get_table(self._sys_id, self._mod_id, self._table_name)
            if td is None:
                tkmb.showerror("Error", "Table not found")
                return
            td.description = text
            if self._kingdom_var is not None:
                selected = self._kingdom_var.get()
                td.kingdom = next((k for label, k in _KINGDOM_OPTIONS if label == selected), None)
            try:
                self._workspace.put_table(td)
                tkmb.showinfo("Saved", "Table saved.")
            except ValueError as e:
                tkmb.showerror("Validation Error", str(e))
        else:
            try:
                self._workspace.rename_system(self._sys_id, text)
                tkmb.showinfo("Saved", "System name saved.")
            except ValueError as e:
                tkmb.showerror("Error", str(e))
