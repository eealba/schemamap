import tkinter as tk
import tkinter.messagebox as tkmb
import tkinter.simpledialog as tksd
from tkinter import ttk
from typing import List, Optional, Tuple

from core.fk_naming import generate_index_name
from core.models import TableData, ForeignKey, IndexDef
from core.workspace import Workspace
from ui.foreign_key_editor import ForeignKeyEditor


_PADDING = 2


class KeysTab(ttk.Frame):
    def __init__(self, parent: tk.Widget, workspace: Workspace) -> None:
        super().__init__(parent, padding=_PADDING)
        self._workspace = workspace
        self._sys_id: Optional[str] = None
        self._mod_id: Optional[str] = None
        self._table_name: Optional[str] = None

        pk_frame = ttk.LabelFrame(self, text="Primary Key", padding=_PADDING)
        pk_frame.pack(fill=tk.X, pady=(0, _PADDING))
        self._pk_label = ttk.Label(pk_frame, text="(none)")
        self._pk_label.pack(anchor=tk.W)
        ttk.Button(pk_frame, text="Edit PK", command=self._edit_pk).pack(anchor=tk.W, pady=(_PADDING, 0))

        fk_frame = ttk.LabelFrame(self, text="Foreign Keys", padding=_PADDING)
        fk_frame.pack(fill=tk.BOTH, expand=True, pady=(0, _PADDING))
        fk_cols = ("constraint_name", "columns", "target")
        self._fk_tree = ttk.Treeview(fk_frame, columns=fk_cols, show="headings", height=4)
        for c, w in zip(fk_cols, (160, 150, 200)):
            self._fk_tree.heading(c, text=c.replace("_", " ").title())
            self._fk_tree.column(c, width=w)
        self._fk_tree.pack(fill=tk.BOTH, expand=True)
        fk_bf = ttk.Frame(fk_frame)
        fk_bf.pack(fill=tk.X, pady=(_PADDING, 0))
        ttk.Button(fk_bf, text="Add FK",    command=self._add_fk).pack(side=tk.LEFT, padx=1)
        ttk.Button(fk_bf, text="Edit FK",   command=self._edit_fk).pack(side=tk.LEFT, padx=1)
        ttk.Button(fk_bf, text="Delete FK", command=self._delete_fk).pack(side=tk.LEFT, padx=1)

        idx_frame = ttk.LabelFrame(self, text="Indexes", padding=_PADDING)
        idx_frame.pack(fill=tk.BOTH, expand=True)
        idx_cols = ("index_name", "unique", "columns")
        self._idx_tree = ttk.Treeview(idx_frame, columns=idx_cols, show="headings", height=4)
        for c, w in zip(idx_cols, (160, 60, 200)):
            self._idx_tree.heading(c, text=c.replace("_", " ").title())
            self._idx_tree.column(c, width=w)
        self._idx_tree.pack(fill=tk.BOTH, expand=True)
        idx_bf = ttk.Frame(idx_frame)
        idx_bf.pack(fill=tk.X, pady=(_PADDING, 0))
        ttk.Button(idx_bf, text="Add Index",    command=self._add_index).pack(side=tk.LEFT, padx=1)
        ttk.Button(idx_bf, text="Edit Index",   command=self._edit_index).pack(side=tk.LEFT, padx=1)
        ttk.Button(idx_bf, text="Delete Index", command=self._delete_index).pack(side=tk.LEFT, padx=1)

    def clear(self) -> None:
        self._pk_label.configure(text="(none)")
        self._fk_tree.delete(*self._fk_tree.get_children())
        self._idx_tree.delete(*self._idx_tree.get_children())

    def show_table(self, sys_id: str, mod_id: str, table_name: str) -> None:
        self._sys_id = sys_id
        self._mod_id = mod_id
        self._table_name = table_name
        self._refresh()

    def _refresh(self) -> None:
        self.clear()
        if not (self._sys_id and self._mod_id and self._table_name):
            return
        td = self._workspace.get_table(self._sys_id, self._mod_id, self._table_name)
        if td is None:
            return

        self._pk_label.configure(text=", ".join(td.primary_key) or "(none)")

        for fk in td.foreign_keys:
            self._fk_tree.insert("", tk.END, values=(
                fk.constraint_name,
                ", ".join(fk.columns),
                "{}.{}.{}".format(fk.target_system, fk.target_module, fk.target_table),
            ))

        for idx in td.indexes:
            col_display = ", ".join("{} {}".format(c, o) for c, o in idx.columns)
            self._idx_tree.insert("", tk.END, values=(
                idx.index_name,
                "Yes" if idx.is_unique else "No",
                col_display,
            ))

    def _load_td(self) -> Optional[TableData]:
        if not (self._sys_id and self._mod_id and self._table_name):
            return None
        return self._workspace.get_table(self._sys_id, self._mod_id, self._table_name)

    def _save_td(self, td: TableData) -> None:
        try:
            self._workspace.put_table(td)
            self._refresh()
        except ValueError as e:
            tkmb.showerror("Validation Error", str(e))

    def _edit_pk(self) -> None:
        td = self._load_td()
        if td is None:
            return
        col_names = [c.name for c in td.columns]
        if not col_names:
            tkmb.showinfo("No Columns", "Add columns before setting a primary key.")
            return
        dlg = PKEditor(self, col_names, td.primary_key)
        self.wait_window(dlg)
        if dlg.result is not None:
            td.primary_key = dlg.result
            self._save_td(td)

    def _add_fk(self) -> None:
        td = self._load_td()
        if td is None:
            return
        editor = ForeignKeyEditor(self, self._workspace, td, self._sys_id, self._mod_id)
        self.wait_window(editor)
        if editor.result is not None:
            td.foreign_keys.append(editor.result)
            self._save_td(td)

    def _edit_fk(self) -> None:
        sel = self._fk_tree.selection()
        if not sel:
            return
        td = self._load_td()
        if td is None:
            return
        idx = self._fk_tree.index(sel[0])
        if not (0 <= idx < len(td.foreign_keys)):
            return
        editor = ForeignKeyEditor(self, self._workspace, td,
                                  self._sys_id, self._mod_id,
                                  prefill=td.foreign_keys[idx],
                                  index=idx)
        self.wait_window(editor)
        if editor.result is not None:
            td.foreign_keys[idx] = editor.result
            self._save_td(td)

    def _delete_fk(self) -> None:
        sel = self._fk_tree.selection()
        if not sel:
            return
        td = self._load_td()
        if td is None:
            return
        idx = self._fk_tree.index(sel[0])
        if not (0 <= idx < len(td.foreign_keys)):
            return
        name = td.foreign_keys[idx].constraint_name
        if not tkmb.askyesno("Confirm", "Delete FK \"{}\"?".format(name)):
            return
        td.foreign_keys.pop(idx)
        self._save_td(td)

    def _add_index(self) -> None:
        td = self._load_td()
        if td is None:
            return
        col_names = [c.name for c in td.columns]
        if not col_names:
            tkmb.showinfo("No columns", "Add columns before creating an index.")
            return
        dlg = IndexEditor(self, col_names, td.table_name, len(td.indexes))
        self.wait_window(dlg)
        if dlg.result is not None:
            td.indexes.append(dlg.result)
            self._save_td(td)

    def _edit_index(self) -> None:
        sel = self._idx_tree.selection()
        if not sel:
            return
        td = self._load_td()
        if td is None:
            return
        idx = self._idx_tree.index(sel[0])
        if not (0 <= idx < len(td.indexes)):
            return
        col_names = [c.name for c in td.columns]
        dlg = IndexEditor(self, col_names, td.table_name, idx, prefill=td.indexes[idx])
        self.wait_window(dlg)
        if dlg.result is not None:
            td.indexes[idx] = dlg.result
            self._save_td(td)

    def _delete_index(self) -> None:
        sel = self._idx_tree.selection()
        if not sel:
            return
        td = self._load_td()
        if td is None:
            return
        idx = self._idx_tree.index(sel[0])
        if not (0 <= idx < len(td.indexes)):
            return
        name = td.indexes[idx].index_name
        if not tkmb.askyesno("Confirm", "Delete index \"{}\"?".format(name)):
            return
        td.indexes.pop(idx)
        self._save_td(td)


class PKEditor(tk.Toplevel):
    def __init__(self, parent: tk.Widget, columns: List[str], current_pk: List[str]) -> None:
        super().__init__(parent)
        self.title("Edit Primary Key")
        self.result: Optional[List[str]] = None
        self.transient(parent)
        self.grab_set()

        ttk.Label(self, text="Select primary key columns:").pack(pady=(_PADDING, 0))
        cf = ttk.Frame(self)
        cf.pack(fill=tk.BOTH, expand=True, padx=_PADDING, pady=_PADDING)

        current_set = set(current_pk)
        self._vars = {c: tk.BooleanVar(value=c in current_set) for c in columns}
        for col, var in self._vars.items():
            ttk.Checkbutton(cf, text=col, variable=var).pack(anchor=tk.W)

        bf = ttk.Frame(self)
        bf.pack(pady=_PADDING)
        ttk.Button(bf, text="OK",     command=self._ok).pack(side=tk.LEFT, padx=2)
        ttk.Button(bf, text="Clear",  command=self._clear).pack(side=tk.LEFT, padx=2)
        ttk.Button(bf, text="Cancel", command=self.destroy).pack(side=tk.LEFT, padx=2)
        self.geometry("300x400")
        x, y = parent.winfo_rootx() + 50, parent.winfo_rooty() + 50
        self.geometry("+{}+{}".format(x, y))

    def _ok(self) -> None:
        self.result = [c for c, v in self._vars.items() if v.get()]
        self.destroy()

    def _clear(self) -> None:
        self.result = []
        self.destroy()


class IndexEditor(tk.Toplevel):
    """
    Ordered index editor.
    Left list: available columns.  Right list: index columns in order with ASC/DESC.
    Add → moves to right.  Remove → moves back to left.  Up/Down → reorder right list.

    The Index Name is pre-filled with the next free
    ``IX_<TABLE>_<NN>`` on add; on edit it shows the existing name.
    The user can accept the auto-name or type any other. Duplicate
    names on the same table are rejected on save.
    """
    def __init__(self, parent: tk.Widget, columns: List[str],
                 source_table: str, index: int,
                 prefill: Optional[IndexDef] = None,
                 existing_names: Optional[List[str]] = None) -> None:
        super().__init__(parent)
        self.title("Edit Index" if prefill else "Add Index")
        self.result: Optional[IndexDef] = None
        self.transient(parent)
        self.grab_set()

        # Pre-fill name: edit -> existing, add -> next free.
        if prefill:
            initial_name = prefill.index_name
        else:
            try:
                initial_name = generate_index_name(source_table, index)
            except ValueError:
                initial_name = ""
        self._existing_names = set(existing_names or [])

        frame = ttk.Frame(self, padding=8)
        frame.pack(fill=tk.BOTH, expand=True)
        frame.columnconfigure(0, weight=1)
        frame.columnconfigure(2, weight=1)

        # ── Name + Unique ──────────────────────────────────────────────
        top = ttk.Frame(frame)
        top.grid(row=0, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 6))
        top.columnconfigure(1, weight=1)

        ttk.Label(top, text="Index Name:").grid(row=0, column=0, sticky=tk.W, padx=(0, 4))
        self._name_var = tk.StringVar(value=initial_name)
        self._name_entry = ttk.Entry(top, textvariable=self._name_var)
        self._name_entry.grid(row=0, column=1, sticky=(tk.W, tk.E))
        if not prefill:
            self._name_entry.select_range(0, tk.END)
            self._name_entry.focus_set()

        self._unique_var = tk.BooleanVar(value=prefill.is_unique if prefill else False)
        ttk.Checkbutton(top, text="Unique", variable=self._unique_var).grid(
            row=0, column=2, padx=(8, 0))

        # ── Available columns (left) ───────────────────────────────────
        ttk.Label(frame, text="Available").grid(row=1, column=0)
        self._avail_lb = tk.Listbox(frame, selectmode=tk.SINGLE, height=10, exportselection=False)
        self._avail_lb.grid(row=2, column=0, sticky=(tk.N, tk.S, tk.E, tk.W))

        # ── Arrow buttons (center) ─────────────────────────────────────
        mid = ttk.Frame(frame)
        mid.grid(row=2, column=1, padx=4)
        ttk.Button(mid, text="→", width=3, command=self._add_col).pack(pady=2)
        ttk.Button(mid, text="←", width=3, command=self._remove_col).pack(pady=2)

        # ── Index columns (right) ──────────────────────────────────────
        ttk.Label(frame, text="Index columns (ordered)").grid(row=1, column=2)
        self._idx_lb = tk.Listbox(frame, selectmode=tk.SINGLE, height=10, exportselection=False)
        self._idx_lb.grid(row=2, column=2, sticky=(tk.N, tk.S, tk.E, tk.W))

        # ── Order + direction buttons ──────────────────────────────────
        right_ctrl = ttk.Frame(frame)
        right_ctrl.grid(row=3, column=2, sticky=tk.W, pady=(2, 0))
        ttk.Button(right_ctrl, text="▲",   width=3, command=self._move_up).pack(side=tk.LEFT, padx=1)
        ttk.Button(right_ctrl, text="▼",   width=3, command=self._move_down).pack(side=tk.LEFT, padx=1)
        ttk.Button(right_ctrl, text="ASC↔DESC", command=self._toggle_order).pack(side=tk.LEFT, padx=4)

        # ── Save / Cancel ──────────────────────────────────────────────
        bf = ttk.Frame(frame)
        bf.grid(row=4, column=0, columnspan=3, pady=(8, 0))
        ttk.Button(bf, text="Save",   command=self._save).pack(side=tk.LEFT, padx=2)
        ttk.Button(bf, text="Cancel", command=self.destroy).pack(side=tk.LEFT, padx=2)

        frame.rowconfigure(2, weight=1)

        # ── Populate ───────────────────────────────────────────────────
        prefill_cols = list(prefill.columns) if prefill else []   # [(name, order), ...]
        prefill_names = [c for c, _ in prefill_cols]

        for col in columns:
            if col not in prefill_names:
                self._avail_lb.insert(tk.END, col)

        for col_name, order in prefill_cols:
            self._idx_lb.insert(tk.END, "{} {}".format(col_name, order))

        self.update()
        self.geometry("+{}+{}".format(parent.winfo_rootx() + 50, parent.winfo_rooty() + 50))

    # ── Helpers ────────────────────────────────────────────────────────

    def _add_col(self) -> None:
        sel = self._avail_lb.curselection()
        if not sel:
            return
        col = self._avail_lb.get(sel[0])
        self._avail_lb.delete(sel[0])
        self._idx_lb.insert(tk.END, "{} ASC".format(col))

    def _remove_col(self) -> None:
        sel = self._idx_lb.curselection()
        if not sel:
            return
        entry = self._idx_lb.get(sel[0])
        col_name = entry.rsplit(" ", 1)[0]
        self._idx_lb.delete(sel[0])
        self._avail_lb.insert(tk.END, col_name)

    def _move_up(self) -> None:
        sel = self._idx_lb.curselection()
        if not sel or sel[0] == 0:
            return
        i = sel[0]
        val = self._idx_lb.get(i)
        self._idx_lb.delete(i)
        self._idx_lb.insert(i - 1, val)
        self._idx_lb.selection_set(i - 1)

    def _move_down(self) -> None:
        sel = self._idx_lb.curselection()
        if not sel or sel[0] >= self._idx_lb.size() - 1:
            return
        i = sel[0]
        val = self._idx_lb.get(i)
        self._idx_lb.delete(i)
        self._idx_lb.insert(i + 1, val)
        self._idx_lb.selection_set(i + 1)

    def _toggle_order(self) -> None:
        sel = self._idx_lb.curselection()
        if not sel:
            return
        i = sel[0]
        entry = self._idx_lb.get(i)
        col_name, order = entry.rsplit(" ", 1)
        new_order = "DESC" if order == "ASC" else "ASC"
        self._idx_lb.delete(i)
        self._idx_lb.insert(i, "{} {}".format(col_name, new_order))
        self._idx_lb.selection_set(i)

    def _save(self) -> None:
        name = self._name_var.get().strip()
        if not name:
            tkmb.showerror("Error", "Index name required.", parent=self)
            return
        if name in self._existing_names:
            tkmb.showerror("Error",
                           "An index named '{}' already exists on this table.".format(name),
                           parent=self)
            return
        if self._idx_lb.size() == 0:
            tkmb.showerror("Error", "Add at least one column.", parent=self)
            return
        cols: List[Tuple[str, str]] = []
        for i in range(self._idx_lb.size()):
            entry = self._idx_lb.get(i)
            col_name, order = entry.rsplit(" ", 1)
            cols.append((col_name, order))
        self.result = IndexDef(index_name=name, is_unique=self._unique_var.get(),
                               columns=cols)
        self.destroy()
