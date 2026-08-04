import tkinter as tk
import tkinter.messagebox as tkmb
from tkinter import ttk
from typing import Any, Optional

from core.models import TableData, ForeignKey
from core.workspace import Workspace


class ForeignKeyEditor(tk.Toplevel):
    """Modal FK editor.

    The editor is a pure value producer. It never mutates
    `TableData.foreign_keys`. Callers MUST check `self.result` after
    `wait_window`: if non-None, the user confirmed; if None, cancelled.
    """
    def __init__(self, parent: tk.Widget, workspace: Workspace,
                 td: TableData, sys_id: str, mod_id: str,
                 prefill: Optional[ForeignKey] = None) -> None:
        super().__init__(parent)
        self.title("Edit Foreign Key" if prefill else "Add Foreign Key")
        self.transient(parent)
        self.grab_set()
        self.result: Optional[ForeignKey] = None
        self._workspace = workspace
        self._td = td

        frame = ttk.Frame(self, padding=8)
        frame.pack(fill=tk.BOTH, expand=True)

        def lbl_row(text: str, r: int) -> None:
            ttk.Label(frame, text=text + ":").grid(row=r, column=0, sticky=tk.W, pady=2)

        row = 0
        lbl_row("Constraint Name", row)
        self._constraint_var = tk.StringVar(
            value=prefill.constraint_name if prefill else "FK_{}".format(td.table_name))
        ttk.Entry(frame, textvariable=self._constraint_var).grid(row=row, column=1, sticky=(tk.W, tk.E))
        row += 1

        lbl_row("Source Column", row)
        self._src_var = tk.StringVar(
            value=prefill.columns[0] if prefill and prefill.columns else "")
        ttk.Combobox(frame, textvariable=self._src_var,
                     values=[c.name for c in td.columns],
                     state="readonly").grid(row=row, column=1, sticky=(tk.W, tk.E))
        row += 1

        lbl_row("Target System", row)
        self._tsys_var = tk.StringVar(
            value=prefill.target_system if prefill else "")
        self._tsys_cb = ttk.Combobox(frame, textvariable=self._tsys_var,
                                     values=[s.system_id for s in workspace.get_systems()],
                                     state="readonly")
        self._tsys_cb.grid(row=row, column=1, sticky=(tk.W, tk.E))
        self._tsys_cb.bind("<<ComboboxSelected>>", self._on_sys)
        row += 1

        lbl_row("Target Module", row)
        self._tmod_var = tk.StringVar(
            value=prefill.target_module if prefill else "")
        self._tmod_cb = ttk.Combobox(frame, textvariable=self._tmod_var, state="readonly")
        self._tmod_cb.grid(row=row, column=1, sticky=(tk.W, tk.E))
        self._tmod_cb.bind("<<ComboboxSelected>>", self._on_mod)
        row += 1

        lbl_row("Target Table", row)
        self._ttbl_var = tk.StringVar(
            value=prefill.target_table if prefill else "")
        self._ttbl_cb = ttk.Combobox(frame, textvariable=self._ttbl_var, state="readonly")
        self._ttbl_cb.grid(row=row, column=1, sticky=(tk.W, tk.E))
        self._ttbl_cb.bind("<<ComboboxSelected>>", self._on_tbl)
        row += 1

        lbl_row("Target Column", row)
        self._tcol_var = tk.StringVar(
            value=prefill.target_columns[0] if prefill and prefill.target_columns else "")
        self._tcol_cb = ttk.Combobox(frame, textvariable=self._tcol_var, state="readonly")
        self._tcol_cb.grid(row=row, column=1, sticky=(tk.W, tk.E))
        row += 1

        bf = ttk.Frame(frame)
        bf.grid(row=row, column=0, columnspan=2, pady=(8, 0))
        ttk.Button(bf, text="Save",   command=self._save).pack(side=tk.LEFT, padx=2)
        ttk.Button(bf, text="Cancel", command=self.destroy).pack(side=tk.LEFT, padx=2)
        frame.columnconfigure(1, weight=1)

        # populate cascading dropdowns if prefill provided
        if prefill:
            self._populate_for_prefill(prefill)

        self.update()
        self.geometry("+{}+{}".format(parent.winfo_rootx() + 50, parent.winfo_rooty() + 50))

    def _populate_for_prefill(self, fk: ForeignKey) -> None:
        """Pre-populate cascading dropdowns without clearing vars."""
        try:
            mods = self._workspace.get_modules(fk.target_system)
            self._tmod_cb["values"] = [m.module_id for m in mods]
        except ValueError:
            pass
        tables = self._workspace.list_tables(fk.target_system, fk.target_module)
        self._ttbl_cb["values"] = [t.table_name for t in tables]
        td = self._workspace.get_table(fk.target_system, fk.target_module, fk.target_table)
        self._tcol_cb["values"] = [c.name for c in td.columns] if td else []

    def _on_sys(self, _: Any = None) -> None:
        sys_id = self._tsys_var.get()
        try:
            mods = self._workspace.get_modules(sys_id)
            self._tmod_cb["values"] = [m.module_id for m in mods]
        except ValueError:
            self._tmod_cb["values"] = []
        self._tmod_var.set("")
        self._ttbl_var.set("")
        self._tcol_var.set("")
        self._ttbl_cb["values"] = []
        self._tcol_cb["values"] = []

    def _on_mod(self, _: Any = None) -> None:
        sys_id = self._tsys_var.get()
        mod_id = self._tmod_var.get()
        tables = self._workspace.list_tables(sys_id, mod_id)
        self._ttbl_cb["values"] = [t.table_name for t in tables]
        self._ttbl_var.set("")
        self._tcol_var.set("")
        self._tcol_cb["values"] = []

    def _on_tbl(self, _: Any = None) -> None:
        sys_id = self._tsys_var.get()
        mod_id = self._tmod_var.get()
        tbl = self._ttbl_var.get()
        td = self._workspace.get_table(sys_id, mod_id, tbl)
        self._tcol_cb["values"] = [c.name for c in td.columns] if td else []
        self._tcol_var.set("")

    def _save(self) -> None:
        vals = {
            "Constraint Name": self._constraint_var.get().strip(),
            "Source Column":   self._src_var.get().strip(),
            "Target System":   self._tsys_var.get().strip(),
            "Target Module":   self._tmod_var.get().strip(),
            "Target Table":    self._ttbl_var.get().strip(),
            "Target Column":   self._tcol_var.get().strip(),
        }
        missing = [k for k, v in vals.items() if not v]
        if missing:
            tkmb.showerror("Validation Error",
                           "{} required.".format(", ".join(missing)), parent=self)
            return
        self.result = ForeignKey(
            constraint_name=vals["Constraint Name"],
            columns=[vals["Source Column"]],
            target_system=vals["Target System"],
            target_module=vals["Target Module"],
            target_table=vals["Target Table"],
            target_columns=[vals["Target Column"]],
        )
        self.destroy()

