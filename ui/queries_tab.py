import tkinter as tk
import tkinter.messagebox as tkmb
import tkinter.simpledialog as tksd
from tkinter import ttk
from typing import Optional

from core.models import QuerySet, Query
from core.workspace import Workspace


_PADDING = 2


class QueriesTab(ttk.Frame):
    def __init__(self, parent: tk.Widget, workspace: Workspace) -> None:
        super().__init__(parent, padding=_PADDING)
        self._workspace = workspace
        self._sys_id: Optional[str] = None
        self._mod_id: Optional[str] = None

        self._tree = ttk.Treeview(self, columns=("name", "sql"), show="headings")
        self._tree.heading("name", text="Query Name")
        self._tree.heading("sql",  text="SQL")
        self._tree.column("name", width=150)
        self._tree.column("sql",  width=500)
        vsb = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self._tree.yview)
        self._tree.configure(yscrollcommand=vsb.set)
        self._tree.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        bf = ttk.Frame(self)
        bf.pack(fill=tk.X, pady=(_PADDING, 0))
        ttk.Button(bf, text="Add Query", command=self._add).pack(side=tk.LEFT, padx=1)
        ttk.Button(bf, text="Edit",      command=self._edit).pack(side=tk.LEFT, padx=1)
        ttk.Button(bf, text="Delete",    command=self._delete).pack(side=tk.LEFT, padx=1)

    def clear(self) -> None:
        self._tree.delete(*self._tree.get_children())

    def show_module(self, sys_id: str, mod_id: str) -> None:
        self._sys_id = sys_id
        self._mod_id = mod_id
        self._refresh()

    def _refresh(self) -> None:
        self.clear()
        if not (self._sys_id and self._mod_id):
            return
        qs = self._workspace.get_queries(self._sys_id, self._mod_id)
        if qs is None:
            return
        for q in qs.queries:
            preview = q.sql[:80] + "..." if len(q.sql) > 80 else q.sql
            self._tree.insert("", tk.END, values=(q.name, preview))

    def _load_qs(self) -> Optional[QuerySet]:
        if not (self._sys_id and self._mod_id):
            return None
        return self._workspace.get_queries(self._sys_id, self._mod_id)

    def _save_qs(self, qs: QuerySet) -> None:
        try:
            self._workspace.put_queries(qs)
            self._refresh()
        except ValueError as e:
            tkmb.showerror("Validation Error", str(e))

    def _add(self) -> None:
        qs = self._load_qs()
        if qs is None:
            return
        name = tksd.askstring("Add Query", "Query name:")
        if not name:
            return
        sql = tksd.askstring("Add Query", "SQL statement:")
        if not sql:
            return
        qs.queries.append(Query(name=name, sql=sql))
        self._save_qs(qs)

    def _edit(self) -> None:
        sel = self._tree.selection()
        if not sel:
            return
        qs = self._load_qs()
        if qs is None:
            return
        idx = self._tree.index(sel[0])
        if not (0 <= idx < len(qs.queries)):
            return
        q = qs.queries[idx]
        name = tksd.askstring("Edit Query", "Query name:", initialvalue=q.name)
        if name is None:
            return
        sql = tksd.askstring("Edit Query", "SQL:", initialvalue=q.sql)
        if sql is None:
            return
        qs.queries[idx] = Query(name=name, sql=sql)
        self._save_qs(qs)

    def _delete(self) -> None:
        sel = self._tree.selection()
        if not sel:
            return
        qs = self._load_qs()
        if qs is None:
            return
        idx = self._tree.index(sel[0])
        if not (0 <= idx < len(qs.queries)):
            return
        if not tkmb.askyesno("Confirm", "Delete query \"{}\"?".format(qs.queries[idx].name)):
            return
        qs.queries.pop(idx)
        self._save_qs(qs)
