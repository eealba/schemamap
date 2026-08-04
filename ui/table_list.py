import re
import tkinter as tk
import tkinter.messagebox as tkmb
import tkinter.simpledialog as tksd
from tkinter import ttk
from typing import Any, Callable, Dict, List, Optional, Tuple

from core.workspace import Workspace, KINGDOM_LABELS, UNCLASSIFIED_LABEL, kingdom_label


_PADDING = 2

_ID_RE = re.compile(r"[^a-z0-9_-]")

_KINGDOM_BUCKETS: List[Tuple[str, Optional[int]]] = [(label, k) for k, label in KINGDOM_LABELS.items()] + [
    (UNCLASSIFIED_LABEL, None),
]


def _normalize_id(raw: str) -> str:
    s = raw.lower()
    s = _ID_RE.sub("-", s)
    s = re.sub(r"-+", "-", s)
    s = s.strip("-")
    return s


def _kingdom_bucket(kingdom: Optional[int]) -> Optional[int]:
    if kingdom in KINGDOM_LABELS:
        return kingdom
    return None


class TableList(ttk.Frame):
    def __init__(self, parent: tk.Widget, workspace: Workspace,
                 on_select: Callable[[Optional[str], Optional[str], Optional[str]], None],
                 on_workspace_changed: Optional[Callable[[], None]] = None) -> None:
        super().__init__(parent, padding=_PADDING)
        self._workspace = workspace
        self._on_select = on_select
        self._on_workspace_changed = on_workspace_changed

        self._rows: List[Dict[str, Any]] = []
        self._row_iid_by_key: Dict[str, str] = {}
        # Single-slot listener notified (debounced) with the set of visible
        # table names whenever the left-side filters change.
        self._filter_listener: Optional[Callable[[set], None]] = None
        self._filter_debounce_id: Optional[str] = None
        self._visible_table_names: set = set()

        toolbar = ttk.Frame(self)
        toolbar.pack(fill=tk.X, pady=(0, 2))

        self._btn_add_sys = ttk.Button(toolbar, text="+ System", command=self._add_system)
        self._btn_add_sys.pack(side=tk.LEFT, padx=1)

        self._btn_add_mod = ttk.Button(toolbar, text="+ Module", command=self._add_module, state=tk.DISABLED)
        self._btn_add_mod.pack(side=tk.LEFT, padx=1)

        self._btn_add_table = ttk.Button(toolbar, text="+ Table", command=self._add_table, state=tk.DISABLED)
        self._btn_add_table.pack(side=tk.LEFT, padx=1)

        self._btn_move = ttk.Button(toolbar, text="Move", command=self._move_table, state=tk.DISABLED)
        self._btn_move.pack(side=tk.LEFT, padx=1)

        self._btn_delete = ttk.Button(toolbar, text="Delete", command=self._delete_item, state=tk.DISABLED)
        self._btn_delete.pack(side=tk.LEFT, padx=1)

        selector_bar = ttk.Frame(self)
        selector_bar.pack(fill=tk.X, pady=(0, 2))

        ttk.Label(selector_bar, text="Module:").pack(side=tk.LEFT, padx=(0, 2))
        self._module_var = tk.StringVar()
        self._module_cb = ttk.Combobox(selector_bar, textvariable=self._module_var,
                                       state="readonly", width=40)
        self._module_cb.pack(side=tk.LEFT, padx=(0, 8))
        self._module_cb.bind("<<ComboboxSelected>>", self._on_module_change)

        ttk.Label(selector_bar, text="Name:").pack(side=tk.LEFT, padx=(0, 2))
        self._name_var = tk.StringVar()
        self._name_entry = ttk.Entry(selector_bar, textvariable=self._name_var, width=20)
        self._name_entry.pack(side=tk.LEFT, padx=(0, 8))
        self._name_var.trace_add("write", lambda *_: self._apply_filters())

        filters_frame = ttk.Frame(self)
        filters_frame.pack(fill=tk.X, pady=(0, 2))

        self._kingdom_vars: Dict[Optional[int], tk.BooleanVar] = {}
        for label, bucket in _KINGDOM_BUCKETS:
            var = tk.BooleanVar(value=False)
            cb = ttk.Checkbutton(filters_frame, text=label, variable=var,
                                 command=self._apply_filters)
            cb.pack(side=tk.LEFT, padx=2)
            self._kingdom_vars[bucket] = var

        grid_frame = ttk.Frame(self)
        grid_frame.pack(fill=tk.BOTH, expand=True)

        self._grid = ttk.Treeview(grid_frame, columns=("name", "kingdom", "description"),
                                  show="headings", selectmode="browse")
        self._grid.heading("name", text="Name")
        self._grid.heading("kingdom", text="Kingdom")
        self._grid.heading("description", text="Description")
        self._grid.column("name", width=220, anchor=tk.W)
        self._grid.column("kingdom", width=260, anchor=tk.W)
        self._grid.column("description", width=320, anchor=tk.W)
        vsb = ttk.Scrollbar(grid_frame, orient=tk.VERTICAL, command=self._grid.yview)
        self._grid.configure(yscrollcommand=vsb.set)
        self._grid.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        self._grid.bind("<<TreeviewSelect>>", self._on_row_select)

        self._context_menu = tk.Menu(self._grid, tearoff=0)
        self._classify_menu = tk.Menu(self._context_menu, tearoff=0)
        for label, bucket in _KINGDOM_BUCKETS:
            self._classify_menu.add_command(
                label=label,
                command=lambda b=bucket: self._classify_selected(b),
            )
        self._context_menu.add_cascade(label="Classify \u2192", menu=self._classify_menu)
        self._context_menu.add_command(label="Add Module", command=self._add_module)
        self._context_menu.add_command(label="Add Table", command=self._add_table)
        self._context_menu.add_separator()
        self._context_menu.add_command(label="Move Table\u2026", command=self._move_table)
        self._context_menu.add_separator()
        self._context_menu.add_command(label="Delete", command=self._delete_item)
        self._grid.bind("<Button-3>", self._on_context_menu)

        self._load_modules()
        # Defer auto-select until the parent is fully constructed so the
        # on_select callback (which may touch the detail panel) is safe.
        self.after_idle(self._auto_select_single_module)

    def _load_modules(self) -> None:
        self._module_options: List[Tuple[str, str, str]] = []
        labels: List[str] = []
        for s in self._workspace.get_systems():
            try:
                modules = self._workspace.get_modules(s.system_id)
            except ValueError:
                continue
            for m in modules:
                sys_disp = s.system_name or s.system_id
                mod_disp = m.module_name or m.module_id
                label = "{} \u2014 {}".format(sys_disp, mod_disp)
                labels.append(label)
                self._module_options.append((label, s.system_id, m.module_id))
        self._module_cb["values"] = labels
        if not labels:
            self._module_var.set("")
        elif self._module_var.get() not in labels:
            self._module_var.set("")

    def _auto_select_single_module(self) -> None:
        if len(self._module_options) == 1:
            label, _, _ = self._module_options[0]
            self._module_var.set(label)
            self._on_module_change()

    def _selected_module(self) -> Optional[Tuple[str, str]]:
        label = self._module_var.get()
        for opt_label, sys_id, mod_id in self._module_options:
            if opt_label == label:
                return sys_id, mod_id
        return None

    def _on_module_change(self, _: Any = None) -> None:
        self._load_rows()
        self._apply_filters()
        sel = self._selected_module()
        if sel:
            self._on_select(sel[0], sel[1], None)
        else:
            self._on_select(None, None, None)
        self._update_button_states()

    def _load_rows(self) -> None:
        self._rows = []
        sel = self._selected_module()
        if not sel:
            return
        sys_id, mod_id = sel
        for t in self._workspace.list_tables(sys_id, mod_id):
            self._rows.append({
                "system_id": sys_id,
                "module_id": mod_id,
                "table_name": t.table_name,
                "description": t.description,
                "kingdom": t.kingdom,
            })

    def _apply_filters(self) -> None:
        for iid in self._grid.get_children():
            self._grid.delete(iid)
        self._row_iid_by_key.clear()

        name_q = self._name_var.get().strip().lower()
        checked_buckets = {b for b, v in self._kingdom_vars.items() if v.get()}
        show_all_kingdoms = not checked_buckets

        sorted_rows = sorted(self._rows, key=lambda r: r["table_name"].lower())
        visible = []
        for row in sorted_rows:
            if name_q and not row["table_name"].lower().startswith(name_q):
                continue
            bucket = _kingdom_bucket(row["kingdom"])
            if not show_all_kingdoms and bucket not in checked_buckets:
                continue
            visible.append(row)

        for row in visible:
            key = "{}/{}/{}".format(row["system_id"], row["module_id"], row["table_name"])
            iid = self._grid.insert("", tk.END, iid=key,
                                    values=(row["table_name"], kingdom_label(row["kingdom"]), row["description"]))
            self._row_iid_by_key[key] = iid

        sel = self._grid.selection()
        if not sel:
            self._btn_move.configure(state=tk.DISABLED)
            self._btn_delete.configure(state=tk.DISABLED)

        self._visible_table_names = {row["table_name"] for row in visible}
        self._notify_filter_listener()

    def set_filter_listener(self, listener: Optional[Callable[[set], None]]) -> None:
        """Register a single callback invoked with the visible-name set on
        each filter change (debounced to coalesce keystrokes)."""
        self._filter_listener = listener

    def _notify_filter_listener(self) -> None:
        if self._filter_listener is None:
            return
        if self._filter_debounce_id is not None:
            try:
                self.after_cancel(self._filter_debounce_id)
            except (ValueError, tk.TclError):
                pass
        names = set(self._visible_table_names)
        self._filter_debounce_id = self.after(
            150, lambda: self._filter_listener and self._filter_listener(names)
        )

    def _on_row_select(self, _: Any) -> None:
        sel = self._grid.selection()
        if not sel:
            self._on_select(None, None, None)
            self._btn_move.configure(state=tk.DISABLED)
            self._btn_delete.configure(state=tk.DISABLED)
            return
        key = sel[0]
        parts = key.split("/")
        if len(parts) >= 3:
            sys_id, mod_id, table_name = parts[0], parts[1], "/".join(parts[2:])
            self._on_select(sys_id, mod_id, table_name)
        self._btn_move.configure(state=tk.NORMAL)
        self._btn_delete.configure(state=tk.NORMAL)

    def _on_context_menu(self, event: Any) -> None:
        iid = self._grid.identify_row(event.y)
        if not iid:
            return
        self._grid.selection_set(iid)
        sel = self._selected_module()
        has_module = sel is not None
        self._classify_menu.entryconfigure(0, state=tk.NORMAL)
        self._context_menu.entryconfigure("Add Module", state=tk.NORMAL if has_module else tk.DISABLED)
        self._context_menu.entryconfigure("Add Table", state=tk.NORMAL if has_module else tk.DISABLED)
        self._context_menu.entryconfigure("Move Table\u2026", state=tk.NORMAL)
        self._context_menu.entryconfigure("Delete", state=tk.NORMAL)
        self._context_menu.post(event.x_root, event.y_root)

    def _update_button_states(self) -> None:
        sel = self._selected_module()
        self._btn_add_mod.configure(state=tk.NORMAL if sel else tk.DISABLED)
        self._btn_add_table.configure(state=tk.NORMAL if sel else tk.DISABLED)
        if not self._grid.selection():
            self._btn_move.configure(state=tk.DISABLED)
            self._btn_delete.configure(state=tk.DISABLED)

    def _add_system(self) -> None:
        raw = tksd.askstring("Add System", "System name:")
        if not raw:
            return
        sys_id = _normalize_id(raw)
        if not sys_id:
            tkmb.showerror("Error", "Could not derive a valid system ID from that name.")
            return
        try:
            self._workspace.add_system(sys_id, raw)
        except ValueError as e:
            tkmb.showerror("Error", str(e))
            return
        self._load_modules()
        if self._on_workspace_changed:
            self._on_workspace_changed()

    def _add_module(self) -> None:
        sel = self._selected_module()
        if not sel:
            systems = self._workspace.get_systems()
            if not systems:
                tkmb.showerror("Error", "Add a system first.")
                return
            sys_id = systems[0].system_id
        else:
            sys_id = sel[0]

        raw = tksd.askstring("Add Module", "Module name:")
        if not raw:
            return
        mod_id = _normalize_id(raw)
        if not mod_id:
            tkmb.showerror("Error", "Could not derive a valid module ID from that name.")
            return
        try:
            self._workspace.add_module(sys_id, mod_id, raw)
        except ValueError as e:
            tkmb.showerror("Error", str(e))
            return
        self._load_modules()
        if self._on_workspace_changed:
            self._on_workspace_changed()

    def _add_table(self) -> None:
        sel = self._selected_module()
        if not sel:
            tkmb.showerror("Error", "Select or add a module first.")
            return
        sys_id, mod_id = sel

        table_name = tksd.askstring("Add Table", "Table name:")
        if not table_name:
            return
        desc = tksd.askstring("Add Table", "Description (optional):") or ""
        data = {
            "table_name": table_name,
            "system_id": sys_id,
            "module_id": mod_id,
            "description": desc,
            "columns": [],
            "primary_key": [],
            "foreign_keys": [],
            "indexes": [],
        }
        try:
            self._workspace.save_table(sys_id, mod_id, data)
        except ValueError as e:
            tkmb.showerror("Error", str(e))
            return
        self._reload_module_data()

    def _move_table(self) -> None:
        sel = self._grid.selection()
        if not sel:
            return
        key = sel[0]
        parts = key.split("/")
        if len(parts) < 3:
            return
        sys_id, mod_id, table_name = parts[0], parts[1], "/".join(parts[2:])

        try:
            modules = self._workspace.get_modules(sys_id)
        except ValueError:
            return

        choices = [m.module_name if m.module_name else m.module_id for m in modules]
        current_label = next((m.module_name for m in modules if m.module_id == mod_id), mod_id)

        dialog = tk.Toplevel(self)
        dialog.title("Move Table")
        dialog.transient(self)
        dialog.grab_set()
        f = ttk.Frame(dialog, padding=8)
        f.pack()
        ttk.Label(f, text="Move '{}' from '{}' to:".format(table_name, current_label)).pack(pady=4)
        var = tk.StringVar()
        cb = ttk.Combobox(f, textvariable=var, values=choices, state="readonly", width=30)
        cb.pack(pady=4)
        cb.bind("<<ComboboxSelected>>", lambda e: ok_btn.configure(state=tk.NORMAL))
        bf = ttk.Frame(f)
        bf.pack(pady=4)
        ok_btn = ttk.Button(bf, text="Move", state=tk.DISABLED)
        ok_btn.pack(side=tk.LEFT, padx=2)
        ttk.Button(bf, text="Cancel", command=dialog.destroy).pack(side=tk.LEFT, padx=2)

        def _do_move():
            target_name = var.get()
            target = next((m for m in modules if (m.module_name if m.module_name else m.module_id) == target_name), None)
            if target is None or target.module_id == mod_id:
                tkmb.showerror("Error", "Select a different module.", parent=dialog)
                return
            try:
                self._workspace.move_table(sys_id, mod_id, target.module_id, table_name)
            except (ValueError, FileNotFoundError, OSError) as e:
                tkmb.showerror("Error", str(e), parent=dialog)
                return
            dialog.destroy()
            self._reload_module_data()

        ok_btn.configure(command=_do_move)
        dialog.update()
        dialog.geometry("+{}+{}".format(self.winfo_rootx() + 80, self.winfo_rooty() + 100))

    def _delete_item(self) -> None:
        sel = self._grid.selection()
        if sel:
            key = sel[0]
            parts = key.split("/")
            if len(parts) < 3:
                return
            sys_id, mod_id, table_name = parts[0], parts[1], "/".join(parts[2:])
            label = "table \"{}\"".format(table_name)
        else:
            tkmb.showerror("Error", "Select a table to delete.")
            return

        if not tkmb.askyesno("Confirm Delete", "Delete {}? This cannot be undone.".format(label)):
            return

        try:
            self._workspace.delete_table(sys_id, mod_id, table_name)
        except (ValueError, FileNotFoundError) as e:
            tkmb.showerror("Error", str(e))
            return
        self._reload_module_data()

    def _classify_selected(self, bucket: Optional[int]) -> None:
        sel = self._grid.selection()
        if not sel:
            return
        key = sel[0]
        parts = key.split("/")
        if len(parts) < 3:
            return
        sys_id, mod_id, table_name = parts[0], parts[1], "/".join(parts[2:])
        td = self._workspace.get_table(sys_id, mod_id, table_name)
        if td is None:
            tkmb.showerror("Error", "Table not found.")
            return
        td.kingdom = bucket
        try:
            self._workspace.put_table(td)
        except ValueError as e:
            tkmb.showerror("Validation Error", str(e))
            return
        self._reload_module_data()
        if self._on_workspace_changed:
            self._on_workspace_changed()

    def _reload_module_data(self) -> None:
        self._load_rows()
        self._apply_filters()
        self._on_select(None, None, None)
        self._update_button_states()

    def reload(self) -> None:
        self._load_modules()
        self._auto_select_single_module()
        self._reload_module_data()

    def selected_table(self) -> Optional[Tuple[str, str, str]]:
        sel = self._grid.selection()
        if not sel:
            return None
        parts = sel[0].split("/")
        if len(parts) < 3:
            return None
        return parts[0], parts[1], "/".join(parts[2:])

    def get_ui_state(self) -> Dict[str, Any]:
        sel = self._grid.selection()
        return {
            "selected_module": self._module_var.get(),
            "name_filter": self._name_var.get(),
            "kingdom_filters": {str(b): v.get() for b, v in self._kingdom_vars.items()},
            "selected_table": sel[0] if sel else "",
        }
