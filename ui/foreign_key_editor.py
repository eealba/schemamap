import tkinter as tk
import tkinter.messagebox as tkmb
from tkinter import ttk
from typing import Any, List, Optional

from core.fk_naming import generate_fk_constraint_name
from core.models import TableData, ForeignKey
from core.workspace import Workspace


class ForeignKeyEditor(tk.Toplevel):
    """Modal FK editor.

    The editor is a pure value producer. It never mutates
    `TableData.foreign_keys`. Callers MUST check `self.result` after
    `wait_window`: if non-None, the user confirmed; if None, cancelled.

    On add, the Constraint Name is pre-filled with the next free
    ``FK_<TABLE>_<NN>`` for the source table. The user can accept
    that name or type any other. On edit, the existing name is
    pre-filled and the user is free to change it.
    """
    def __init__(self, parent: tk.Widget, workspace: Workspace,
                 td: TableData, sys_id: str, mod_id: str,
                 prefill: Optional[ForeignKey] = None,
                 index: Optional[int] = None) -> None:
        super().__init__(parent)
        self.title("Edit Foreign Key" if prefill else "Add Foreign Key")
        self.transient(parent)
        self.grab_set()
        self.result: Optional[ForeignKey] = None
        self._workspace = workspace
        self._td = td
        # The 0-based array position this FK will occupy on save.
        # For an add, that's ``len(td.foreign_keys)``; for an edit,
        # the caller passes the actual slot.
        self._fk_index = index if index is not None else len(td.foreign_keys)

        # Pre-fill name: edit -> existing, add -> next free.
        existing_names = {fk.constraint_name for fk in td.foreign_keys}
        if prefill:
            initial_name = prefill.constraint_name
        else:
            try:
                initial_name = generate_fk_constraint_name(td.table_name, self._fk_index)
            except ValueError:
                initial_name = ""
        self._existing_names = existing_names

        frame = ttk.Frame(self, padding=8)
        frame.pack(fill=tk.BOTH, expand=True)

        def lbl_row(text: str, r: int) -> None:
            ttk.Label(frame, text=text + ":").grid(row=r, column=0, sticky=tk.W, pady=2)

        row = 0
        lbl_row("Constraint Name", row)
        self._constraint_var = tk.StringVar(value=initial_name)
        self._constraint_entry = ttk.Entry(frame, textvariable=self._constraint_var)
        self._constraint_entry.grid(row=row, column=1, sticky=(tk.W, tk.E))
        if not prefill:
            self._constraint_entry.select_range(0, tk.END)
            self._constraint_entry.focus_set()
        row += 1

        lbl_row("Source Column", row)
        self._src_var = tk.StringVar(
            value=prefill.columns[0] if prefill and prefill.columns else "")
        self._src_cb = ttk.Combobox(frame, textvariable=self._src_var,
                                    values=[c.name for c in td.columns],
                                    state="readonly")
        self._src_cb.grid(row=row, column=1, sticky=(tk.W, tk.E))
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
        routing = {
            "Source Column":   self._src_var.get().strip(),
            "Target System":   self._tsys_var.get().strip(),
            "Target Module":   self._tmod_var.get().strip(),
            "Target Table":    self._ttbl_var.get().strip(),
            "Target Column":   self._tcol_var.get().strip(),
        }
        missing = [k for k, v in routing.items() if not v]
        if missing:
            tkmb.showerror("Validation Error",
                           "{} required.".format(", ".join(missing)), parent=self)
            return
        name = self._constraint_var.get().strip()
        if not name:
            tkmb.showerror("Validation Error",
                           "Constraint Name required.", parent=self)
            return
        if name in self._existing_names:
            tkmb.showerror("Validation Error",
                           "An FK named '{}' already exists on this table.".format(name),
                           parent=self)
            return
        self.result = ForeignKey(
            constraint_name=name,
            columns=[routing["Source Column"]],
            target_system=routing["Target System"],
            target_module=routing["Target Module"],
            target_table=routing["Target Table"],
            target_columns=[routing["Target Column"]],
        )
        self.destroy()
