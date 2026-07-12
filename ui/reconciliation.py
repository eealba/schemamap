import tkinter as tk
from tkinter import ttk
from typing import Any, Dict, List, Tuple

from core.workspace import Workspace


_PADDING = 4
_BULK_THRESHOLD = 10


class ReconciliationDialog(tk.Toplevel):
    def __init__(self, parent: tk.Widget, workspace: Workspace,
                 changes: Dict[str, List[Dict[str, str]]]) -> None:
        super().__init__(parent)
        self.title("Workspace Changes")
        self.transient(parent)
        self.grab_set()
        self._workspace = workspace
        self._changes = changes
        self._result: Dict[str, List[Dict[str, Any]]] = {"orphans": [], "broken_refs": []}

        total = len(changes.get("orphans", [])) + len(changes.get("broken_refs", []))
        ttk.Label(self, text="The workspace has changed. Review changes below:",
                  padding=_PADDING).pack(fill=tk.X)

        if total <= _BULK_THRESHOLD:
            self._build_per_item()
        else:
            self._build_bulk()

        btn_frame = ttk.Frame(self)
        btn_frame.pack(pady=_PADDING)
        ttk.Button(btn_frame, text="Apply", command=self._apply).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Cancel", command=self.destroy).pack(side=tk.LEFT, padx=2)

        self.update()
        x = parent.winfo_rootx() + 100
        y = parent.winfo_rooty() + 100
        self.geometry("+{}+{}".format(x, y))

    def _build_per_item(self) -> None:
        frame = ttk.Frame(self, padding=_PADDING)
        frame.pack(fill=tk.BOTH, expand=True)

        columns = ("item", "type", "action")
        self._tree = ttk.Treeview(frame, columns=columns, show="headings", height=12)
        self._tree.heading("item", text="Item")
        self._tree.heading("type", text="Type")
        self._tree.heading("action", text="Action")
        self._tree.column("item", width=250)
        self._tree.column("type", width=100)
        self._tree.column("action", width=100)
        self._tree.pack(fill=tk.BOTH, expand=True)

        self._action_vars: List[Tuple[str, str, tk.StringVar]] = []

        for orphan in self._changes.get("orphans", []):
            sys_id = orphan["system_id"]
            mod_id = orphan["module_id"]
            var = tk.StringVar(value="integrate")
            iid = self._tree.insert("", tk.END, values=(
                "{}/{}".format(sys_id, mod_id), "Orphan", "Integrate"))
            self._action_vars.append(("orphan", iid, var))

        for broken in self._changes.get("broken_refs", []):
            sys_id = broken["system_id"]
            mod_id = broken["module_id"]
            var = tk.StringVar(value="remove")
            iid = self._tree.insert("", tk.END, values=(
                "{}/{}".format(sys_id, mod_id), "Broken Ref", "Remove"))
            self._action_vars.append(("broken", iid, var))

        self._tree.bind("<Double-1>", self._toggle_action)

    def _toggle_action(self, event: Any = None) -> None:
        sel = self._tree.selection()
        if not sel:
            return
        iid = sel[0]
        for cat, tid, var in self._action_vars:
            if tid == iid:
                current = var.get()
                if cat == "orphan":
                    new = "skip" if current == "integrate" else "integrate"
                else:
                    new = "skip" if current == "remove" else "remove"
                var.set(new)
                values = list(self._tree.item(iid, "values"))
                values[2] = new.capitalize()
                self._tree.item(iid, values=tuple(values))
                break

    def _build_bulk(self) -> None:
        frame = ttk.Frame(self, padding=_PADDING)
        frame.pack(fill=tk.BOTH, expand=True)

        orphans = self._changes.get("orphans", [])
        broken = self._changes.get("broken_refs", [])

        lines = []
        if orphans:
            lines.append("Orphan modules: {}".format(len(orphans)))
            for o in orphans[:5]:
                lines.append("  {}/{}".format(o["system_id"], o["module_id"]))
            if len(orphans) > 5:
                lines.append("  ... and {} more".format(len(orphans) - 5))
        if broken:
            lines.append("Broken refs: {}".format(len(broken)))
            for b in broken[:5]:
                lines.append("  {}/{}".format(b["system_id"], b["module_id"]))
            if len(broken) > 5:
                lines.append("  ... and {} more".format(len(broken) - 5))

        text = tk.Text(frame, height=12, width=60, wrap=tk.WORD)
        text.insert("1.0", "\n".join(lines))
        text.configure(state=tk.DISABLED)
        text.pack(fill=tk.BOTH, expand=True)

        self._bulk_orphan_var = tk.StringVar(value="integrate_all")
        self._bulk_broken_var = tk.StringVar(value="remove_all")

        if orphans:
            ttk.Label(frame, text="Orphan modules:").pack(anchor=tk.W, pady=(_PADDING, 0))
            ttk.Combobox(frame, textvariable=self._bulk_orphan_var,
                         values=["integrate_all", "skip_all"],
                         state="readonly").pack(anchor=tk.W, fill=tk.X)

        if broken:
            ttk.Label(frame, text="Broken refs:").pack(anchor=tk.W, pady=(_PADDING, 0))
            ttk.Combobox(frame, textvariable=self._bulk_broken_var,
                         values=["remove_all", "skip_all"],
                         state="readonly").pack(anchor=tk.W, fill=tk.X)

    def _apply(self) -> None:
        if hasattr(self, "_action_vars"):
            for cat, iid, var in self._action_vars:
                item_values = self._tree.item(iid, "values")
                parts = item_values[0].split("/", 1)
                entry: Dict[str, str] = {}
                if cat == "orphan":
                    entry = {
                        "system_id": parts[0],
                        "module_id": parts[1] if len(parts) > 1 else "",
                        "action": var.get(),
                    }
                    self._result["orphans"].append(entry)
                elif cat == "broken":
                    entry = {
                        "system_id": parts[0],
                        "module_id": parts[1] if len(parts) > 1 else "",
                        "action": var.get(),
                    }
                    self._result["broken_refs"].append(entry)
        else:
            orphan_action = self._bulk_orphan_var.get() if hasattr(self, "_bulk_orphan_var") else "skip_all"
            broken_action = self._bulk_broken_var.get() if hasattr(self, "_bulk_broken_var") else "skip_all"

            for o in self._changes.get("orphans", []):
                action = "integrate" if orphan_action == "integrate_all" else "skip"
                self._result["orphans"].append({
                    "system_id": o["system_id"],
                    "module_id": o["module_id"],
                    "action": action,
                    "system_name": o.get("system_name", o["system_id"]),
                    "module_name": o.get("module_name", o["module_id"]),
                })
            for b in self._changes.get("broken_refs", []):
                action = "remove" if broken_action == "remove_all" else "skip"
                self._result["broken_refs"].append({
                    "system_id": b["system_id"],
                    "module_id": b["module_id"],
                    "action": action,
                })

        try:
            self._workspace.reconcile(self._result)
        except Exception as e:
            tk.messagebox.showerror("Reconciliation Error", str(e), parent=self)
            return

        self.destroy()
