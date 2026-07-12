import re
import tkinter as tk
import tkinter.messagebox as tkmb
import tkinter.simpledialog as tksd
from tkinter import ttk
from typing import Any, Callable, Dict, List, Optional, Tuple

from core.workspace import Workspace


_PADDING = 2

_ID_RE = re.compile(r"[^a-z0-9_-]")


def _normalize_id(raw: str) -> str:
    s = raw.lower()
    s = _ID_RE.sub("-", s)
    s = re.sub(r"-+", "-", s)
    s = s.strip("-")
    return s


class NavTree(ttk.Frame):
    def __init__(self, parent: tk.Widget, workspace: Workspace,
                 on_select: Callable[[Optional[str], Optional[str], Optional[str]], None]) -> None:
        super().__init__(parent, padding=_PADDING)
        self._workspace = workspace
        self._on_select = on_select
        self._expanded_systems: List[str] = []
        self._expanded_modules: List[str] = []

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

        self._tree = ttk.Treeview(self, columns=(), selectmode="browse")
        vsb = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self._tree.yview)
        self._tree.configure(yscrollcommand=vsb.set)
        self._tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        self._tree.bind("<<TreeviewOpen>>", self._on_node_expand)
        self._tree.bind("<<TreeviewSelect>>", self._on_select_event)

        self._context_menu = tk.Menu(self._tree, tearoff=0)
        self._context_menu.add_command(label="Add Module", command=self._add_module)
        self._context_menu.add_command(label="Add Table", command=self._add_table)
        self._context_menu.add_separator()
        self._context_menu.add_command(label="Move Table\u2026", command=self._move_table)
        self._context_menu.add_separator()
        self._context_menu.add_command(label="Delete", command=self._delete_item)
        self._tree.bind("<Button-3>", self._on_context_menu)

        self._load_systems()

    def _iid_system(self, sys_id: str) -> str:
        return "system:{}".format(sys_id)

    def _iid_module(self, sys_id: str, mod_id: str) -> str:
        return "system:{}/module:{}".format(sys_id, mod_id)

    def _iid_table(self, sys_id: str, mod_id: str, table_name: str) -> str:
        return "system:{}/module:{}/table:{}".format(sys_id, mod_id, table_name)

    def _parse_iid(self, iid: str) -> Tuple[Optional[str], Optional[str], Optional[str]]:
        parts = iid.split("/")
        sys_id = None
        mod_id = None
        table_name = None
        for p in parts:
            if p.startswith("system:"):
                sys_id = p[7:]
            elif p.startswith("module:"):
                mod_id = p[7:]
            elif p.startswith("table:"):
                table_name = p[6:]
        return sys_id, mod_id, table_name

    def _load_systems(self) -> None:
        self._tree.delete(*self._tree.get_children())
        for s in self._workspace.get_systems():
            display = "{} — {}".format(s.system_id, s.system_name) if s.system_name else s.system_id
            iid = self._iid_system(s.system_id)
            self._tree.insert("", tk.END, iid=iid, text=display, values=(s.system_id,))
            # placeholder so the expand arrow appears
            self._tree.insert(iid, tk.END, iid=iid + "/__placeholder__", text="")

    def _on_node_expand(self, event: Any) -> None:
        iid = self._tree.focus()
        sys_id, mod_id, table_name = self._parse_iid(iid)

        if sys_id and mod_id is None and table_name is None:
            self._load_modules(iid, sys_id)

        elif sys_id and mod_id and table_name is None:
            self._load_tables(iid, sys_id, mod_id)

    def _load_modules(self, parent_iid: str, sys_id: str) -> None:
        # already loaded (placeholder replaced by real children)
        children = self._tree.get_children(parent_iid)
        if children and not children[0].endswith("/__placeholder__"):
            return

        # remove placeholder
        for c in children:
            self._tree.delete(c)

        if parent_iid not in self._expanded_systems:
            self._expanded_systems.append(parent_iid)

        try:
            modules = self._workspace.get_modules(sys_id)
        except ValueError:
            return

        for m in modules:
            display = "{} — {}".format(m.module_id, m.module_name) if m.module_name else m.module_id
            mod_iid = self._iid_module(sys_id, m.module_id)
            self._tree.insert(parent_iid, tk.END, iid=mod_iid,
                              text=display, values=(sys_id, m.module_id))
            # placeholder so module can be expanded to show tables
            self._tree.insert(mod_iid, tk.END, iid=mod_iid + "/__placeholder__", text="")

    def _load_tables(self, parent_iid: str, sys_id: str, mod_id: str) -> None:
        children = self._tree.get_children(parent_iid)
        if children and not children[0].endswith("/__placeholder__"):
            return

        for c in children:
            self._tree.delete(c)

        tables = self._workspace.list_tables(sys_id, mod_id)
        for t in tables:
            display = "{} — {}".format(t.table_name, t.description) if t.description else t.table_name
            self._tree.insert(parent_iid, tk.END,
                              iid=self._iid_table(sys_id, mod_id, t.table_name),
                              text=display, values=(sys_id, mod_id, t.table_name))

    def _on_select_event(self, event: Any) -> None:
        sel = self._tree.selection()
        if not sel:
            self._on_select(None, None, None)
            self._btn_add_mod.configure(state=tk.DISABLED)
            self._btn_add_table.configure(state=tk.DISABLED)
            self._btn_move.configure(state=tk.DISABLED)
            self._btn_delete.configure(state=tk.DISABLED)
            return

        iid = sel[0]
        sys_id, mod_id, table_name = self._parse_iid(iid)
        self._on_select(sys_id, mod_id, table_name)

        self._btn_delete.configure(state=tk.NORMAL)
        self._btn_move.configure(state=tk.NORMAL if table_name else tk.DISABLED)
        if sys_id and mod_id is None and table_name is None:
            self._btn_add_mod.configure(state=tk.NORMAL)
            self._btn_add_table.configure(state=tk.NORMAL)
        elif sys_id and mod_id and table_name is None:
            self._btn_add_mod.configure(state=tk.DISABLED)
            self._btn_add_table.configure(state=tk.NORMAL)
        elif sys_id and mod_id and table_name:
            self._btn_add_mod.configure(state=tk.DISABLED)
            self._btn_add_table.configure(state=tk.DISABLED)

    def _on_context_menu(self, event: Any) -> None:
        iid = self._tree.identify_row(event.y)
        if iid:
            self._tree.selection_set(iid)
            sys_id, mod_id, table_name = self._parse_iid(iid)
            self._context_menu.entryconfigure("Add Module", state=tk.NORMAL if sys_id and mod_id is None else tk.DISABLED)
            self._context_menu.entryconfigure("Add Table", state=tk.NORMAL if sys_id and mod_id and table_name is None else tk.DISABLED)
            self._context_menu.entryconfigure("Move Table\u2026", state=tk.NORMAL if table_name else tk.DISABLED)
            self._context_menu.entryconfigure("Delete", state=tk.NORMAL)
            self._context_menu.post(event.x_root, event.y_root)

    def _add_system(self) -> None:
        raw = tksd.askstring("Add System", "System name:")
        if not raw:
            return
        sys_id = _normalize_id(raw)
        if not sys_id:
            tkmb.showerror("Error", "Could not derive a valid system ID from that name.")
            return
        sys_name = raw
        try:
            self._workspace.add_system(sys_id, sys_name)
        except ValueError as e:
            tkmb.showerror("Error", str(e))
            return
        self._load_systems()

    def _add_module(self) -> None:
        sel = self._tree.selection()
        if not sel:
            return
        sys_id, _, _ = self._parse_iid(sel[0])
        if not sys_id:
            return

        raw = tksd.askstring("Add Module", "Module name:")
        if not raw:
            return
        mod_id = _normalize_id(raw)
        if not mod_id:
            tkmb.showerror("Error", "Could not derive a valid module ID from that name.")
            return
        mod_name = raw
        try:
            self._workspace.add_module(sys_id, mod_id, mod_name)
        except ValueError as e:
            tkmb.showerror("Error", str(e))
            return

        parent_iid = self._iid_system(sys_id)
        # wipe children (real + placeholder) and reload with fresh placeholders
        for c in self._tree.get_children(parent_iid):
            self._tree.delete(c)
        self._load_modules(parent_iid, sys_id)

    def _add_table(self) -> None:
        sel = self._tree.selection()
        if not sel:
            return
        sys_id, mod_id, _ = self._parse_iid(sel[0])
        if not sys_id:
            return

        default_module = "mod_default"
        if not mod_id:
            try:
                self._workspace.ensure_module(sys_id, default_module, "Default module")
            except ValueError as e:
                tkmb.showerror("Error", str(e))
                return
            mod_id = default_module
            parent_iid = self._iid_system(sys_id)
            for c in self._tree.get_children(parent_iid):
                self._tree.delete(c)
            self._load_modules(parent_iid, sys_id)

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

        parent_iid = self._iid_module(sys_id, mod_id)
        for c in self._tree.get_children(parent_iid):
            self._tree.delete(c)
        self._load_tables(parent_iid, sys_id, mod_id)

    def _move_table(self) -> None:
        sel = self._tree.selection()
        if not sel:
            return
        sys_id, mod_id, table_name = self._parse_iid(sel[0])
        if not sys_id or not table_name:
            return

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
            self._load_systems()

        ok_btn.configure(command=_do_move)
        dialog.update()
        dialog.geometry("+{}+{}".format(self.winfo_rootx() + 80, self.winfo_rooty() + 100))

    def _delete_item(self) -> None:
        sel = self._tree.selection()
        if not sel:
            return
        iid = sel[0]
        sys_id, mod_id, table_name = self._parse_iid(iid)

        if table_name:
            label = "table \"{}\"".format(table_name)
        elif mod_id:
            label = "module \"{}\"".format(mod_id)
        else:
            label = "system \"{}\"".format(sys_id)

        if not tkmb.askyesno("Confirm Delete", "Delete {}? This cannot be undone.".format(label)):
            return

        try:
            if table_name:
                self._workspace.delete_table(sys_id, mod_id, table_name)
            elif mod_id:
                self._workspace.remove_module(sys_id, mod_id)
            else:
                self._workspace.remove_system(sys_id)
        except (ValueError, FileNotFoundError) as e:
            tkmb.showerror("Error", str(e))
            return
        self._load_systems()

    @property
    def expanded_systems(self) -> List[str]:
        return self._expanded_systems

    @expanded_systems.setter
    def expanded_systems(self, value: List[str]) -> None:
        self._expanded_systems = value

    @property
    def expanded_modules(self) -> List[str]:
        return self._expanded_modules

    @expanded_modules.setter
    def expanded_modules(self, value: List[str]) -> None:
        self._expanded_modules = value

    def restore_state(self, expanded_systems: List[str], expanded_modules: List[str]) -> None:
        for sys_iid in expanded_systems:
            sys_id, _, _ = self._parse_iid(sys_iid)
            if not sys_id:
                continue
            try:
                self._tree.item(sys_iid)  # raises TclError if not in tree
            except tk.TclError:
                continue
            self._load_modules(sys_iid, sys_id)
            self._tree.item(sys_iid, open=True)

    def selected_iid(self) -> Optional[str]:
        sel = self._tree.selection()
        return sel[0] if sel else None

    def select_iid(self, iid: str) -> None:
        try:
            self._tree.selection_set(iid)
            self._tree.see(iid)
        except tk.TclError:
            pass
