import json
import os
from pathlib import Path
import tkinter as tk
import tkinter.messagebox as tkmb
from tkinter import ttk
from typing import Any, Dict, List, Optional

from core.workspace import Workspace
from core.rules_engine import _RULE_REGISTRY

_PADDING = 4
_PROFILES_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "profiles")


class RulesTab(ttk.Frame):
    def __init__(self, parent: tk.Widget, workspace: Workspace) -> None:
        super().__init__(parent, padding=_PADDING)
        self._workspace = workspace
        self._rules: List[Dict[str, Any]] = []
        self._editing_index: Optional[int] = None

        self._build_layout()
        self._refresh()

    def _build_layout(self) -> None:
        toolbar = ttk.Frame(self)
        toolbar.pack(fill=tk.X, pady=(0, _PADDING))

        self._add_btn = ttk.Button(toolbar, text="Add", command=self._add_rule, width=4)
        self._add_btn.pack(side=tk.LEFT, padx=(0, 1))

        self._edit_btn = ttk.Button(toolbar, text="Edit", command=self._edit_rule, width=4)
        self._edit_btn.pack(side=tk.LEFT, padx=1)

        self._delete_btn = ttk.Button(toolbar, text="Del", command=self._delete_rule, width=3)
        self._delete_btn.pack(side=tk.LEFT, padx=1)

        self._toggle_btn = ttk.Button(toolbar, text="Toggle", command=self._toggle_rule, width=6)
        self._toggle_btn.pack(side=tk.LEFT, padx=1)

        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=4)

        self._save_btn = ttk.Button(toolbar, text="Save", command=self._save_profile, width=4)
        self._save_btn.pack(side=tk.LEFT, padx=1)

        self._load_default_btn = ttk.Menubutton(toolbar, text="Load\u25be", width=5)
        self._load_default_menu = tk.Menu(self._load_default_btn, tearoff=0)
        self._load_default_menu.add_command(label="Espa\xf1ol", command=lambda: self._load_profile("espanol"))
        self._load_default_menu.add_command(label="English", command=lambda: self._load_profile("english"))
        self._load_default_btn["menu"] = self._load_default_menu
        self._load_default_btn.pack(side=tk.LEFT, padx=1)

        self._validate_all_btn = ttk.Button(toolbar, text="Validate All", command=self._validate_all)
        self._validate_all_btn.pack(side=tk.LEFT, padx=4)

        tree_frame = ttk.Frame(self)
        tree_frame.pack(fill=tk.BOTH, expand=True, pady=(0, _PADDING))

        columns = ("enabled", "type", "target", "params", "severity")
        self._tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=8)
        self._tree.heading("enabled", text="On")
        self._tree.heading("type", text="Rule Type")
        self._tree.heading("target", text="Target")
        self._tree.heading("params", text="Params")
        self._tree.heading("severity", text="Severity")
        self._tree.column("enabled", width=35, anchor=tk.CENTER, stretch=False)
        self._tree.column("type", width=160, stretch=False)
        self._tree.column("target", width=100, stretch=False)
        self._tree.column("params", width=300)
        self._tree.column("severity", width=60, anchor=tk.CENTER, stretch=False)

        scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self._tree.yview)
        self._tree.configure(yscrollcommand=scrollbar.set)
        self._tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self._tree.bind("<Double-1>", lambda e: self._edit_rule())
        self._tree.bind("<<TreeviewSelect>>", lambda e: self._on_select())

        self._form_frame = ttk.LabelFrame(self, text="Rule Form", padding=_PADDING)
        self._form_frame.pack(fill=tk.X)

        f1 = ttk.Frame(self._form_frame)
        f1.pack(fill=tk.X, pady=2)

        ttk.Label(f1, text="Rule Type:", width=12, anchor=tk.W).pack(side=tk.LEFT)
        self._type_var = tk.StringVar()
        self._type_combo = ttk.Combobox(f1, textvariable=self._type_var, state="readonly", width=30)
        rule_types = sorted(_RULE_REGISTRY.keys())
        self._type_combo["values"] = rule_types
        self._type_combo.pack(side=tk.LEFT, padx=(0, 8))
        self._type_combo.bind("<<ComboboxSelected>>", lambda e: self._on_type_changed())

        ttk.Label(f1, text="Severity:", width=8, anchor=tk.W).pack(side=tk.LEFT)
        self._severity_var = tk.StringVar(value="error")
        self._severity_combo = ttk.Combobox(f1, textvariable=self._severity_var,
                                             state="readonly", values=["error", "warning"], width=10)
        self._severity_combo.pack(side=tk.LEFT)

        self._params_frame = ttk.Frame(self._form_frame)
        self._params_frame.pack(fill=tk.X, pady=2)

        btn_f = ttk.Frame(self._form_frame)
        btn_f.pack(fill=tk.X, pady=(2, 0))
        self._form_save_btn = ttk.Button(btn_f, text="Save Rule", command=self._save_rule)
        self._form_save_btn.pack(side=tk.LEFT, padx=(0, 4))
        self._form_cancel_btn = ttk.Button(btn_f, text="Cancel", command=self._cancel_form)
        self._form_cancel_btn.pack(side=tk.LEFT)

    def _refresh(self) -> None:
        self._rules = list(self._workspace.get_rules() or [])
        self._rebuild_tree()
        self._cancel_form()

    def _rebuild_tree(self) -> None:
        for item in self._tree.get_children():
            self._tree.delete(item)
        for i, rule in enumerate(self._rules):
            params_preview = self._params_preview(rule)
            target = rule.get("params", {}).get("target", "")
            self._tree.insert("", tk.END, iid=str(i), values=(
                "Y" if rule.get("enabled", True) else "N",
                rule.get("type", ""),
                target,
                params_preview,
                rule.get("severity", "error"),
            ))

    def _params_preview(self, rule: dict) -> str:
        params = rule.get("params", {})
        parts = []
        for k, v in params.items():
            if k == "target":
                continue
            if isinstance(v, list) and v:
                if isinstance(v[0], dict):
                    items = []
                    for item in v:
                        item_parts = [f"{ik}={iv}" for ik, iv in item.items() if ik != "table_pattern"]
                        items.append("{" + ", ".join(item_parts) + "}")
                    parts.append("{}: {}".format(k, "; ".join(items)))
                else:
                    parts.append("{}: {}".format(k, ", ".join(str(x) for x in v)))
            else:
                parts.append("{}: {}".format(k, v))
        return ", ".join(parts)

    def _on_select(self) -> None:
        pass

    def _add_rule(self) -> None:
        self._editing_index = None
        self._type_var.set("")
        self._severity_var.set("error")
        self._clear_params()

    def _edit_rule(self) -> None:
        sel = self._tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        rule = self._rules[idx]
        self._editing_index = idx
        self._type_var.set(rule.get("type", ""))
        self._severity_var.set(rule.get("severity", "error"))
        self._build_params_form(rule.get("type", ""), rule.get("params", {}))

    def _delete_rule(self) -> None:
        sel = self._tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        if not tkmb.askyesno("Delete Rule", "Remove rule '{}'?".format(self._rules[idx].get("type", ""))):
            return
        del self._rules[idx]
        self._rebuild_tree()
        self._cancel_form()

    def _toggle_rule(self) -> None:
        sel = self._tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        self._rules[idx]["enabled"] = not self._rules[idx].get("enabled", True)
        self._rebuild_tree()

    def _save_rule(self) -> None:
        rule_type = self._type_var.get()
        if not rule_type or rule_type not in _RULE_REGISTRY:
            tkmb.showerror("Error", "Select a valid rule type.")
            return

        reg = _RULE_REGISTRY[rule_type]
        params = self._collect_params(reg.meta.get("params", []))

        rule_entry = {
            "type": rule_type,
            "enabled": True,
            "params": params,
            "severity": self._severity_var.get(),
        }

        if self._editing_index is not None:
            self._rules[self._editing_index] = rule_entry
        else:
            self._rules.append(rule_entry)

        self._rebuild_tree()
        self._cancel_form()

    def _cancel_form(self) -> None:
        self._editing_index = None
        self._type_var.set("")
        self._severity_var.set("error")
        self._clear_params()

    def _clear_params(self) -> None:
        self._params_widgets: Dict[str, tk.Widget] = {}
        for w in self._params_frame.winfo_children():
            w.destroy()

    def _on_type_changed(self) -> None:
        rule_type = self._type_var.get()
        self._build_params_form(rule_type)

    def _build_params_form(self, rule_type: str, existing_params: Optional[dict] = None) -> None:
        self._clear_params()
        if not rule_type or rule_type not in _RULE_REGISTRY:
            return
        meta = _RULE_REGISTRY[rule_type].meta
        params_def = meta.get("params", [])
        targets = meta.get("targets", [])

        if existing_params is None:
            existing_params = {}

        self._params_widgets = {}
        row = 0

        if targets:
            f = ttk.Frame(self._params_frame)
            f.grid(row=row, column=0, sticky=tk.W, pady=2)
            ttk.Label(f, text="Target:", width=12, anchor=tk.W).pack(side=tk.LEFT)
            target_var = tk.StringVar(value=existing_params.get("target", targets[0] if targets else ""))
            target_combo = ttk.Combobox(f, textvariable=target_var, state="readonly", values=list(targets), width=22)
            target_combo.pack(side=tk.LEFT)
            self._params_widgets["target"] = target_var
            row += 1

        for p in params_def:
            pname = p["name"]
            if pname == "target":
                continue
            ptype = p.get("type", "string")

            f = ttk.Frame(self._params_frame)
            f.grid(row=row, column=0, sticky=tk.W, pady=2)
            ttk.Label(f, text="{}:".format(pname), width=12, anchor=tk.W).pack(side=tk.LEFT)

            if ptype == "enum" and "values" in p:
                var = tk.StringVar(value=str(existing_params.get(pname, p["values"][0] if p["values"] else "")))
                combo = ttk.Combobox(f, textvariable=var, state="readonly", values=[str(v) for v in p["values"]], width=22)
                combo.pack(side=tk.LEFT)
                self._params_widgets[pname] = var
            elif ptype in ("integer", "string"):
                default = existing_params.get(pname, p.get("default", ""))
                var = tk.StringVar(value=str(default))
                entry = ttk.Entry(f, textvariable=var, width=25)
                entry.pack(side=tk.LEFT)
                self._params_widgets[pname] = var
            elif ptype == "boolean":
                var = tk.StringVar(value=str(existing_params.get(pname, False)))
                combo = ttk.Combobox(f, textvariable=var, state="readonly", values=["True", "False"], width=22)
                combo.pack(side=tk.LEFT)
                self._params_widgets[pname] = var
            elif ptype == "list":
                f.grid(row=row, column=0, sticky=tk.EW, pady=2)
                ttk.Label(f, text="{}:".format(pname), width=12, anchor=tk.NW).pack(side=tk.LEFT)
                existing = existing_params.get(pname, [])
                display_text = json.dumps(existing, indent=2, ensure_ascii=False) if existing else ""
                text_widget = tk.Text(f, height=5, width=50, wrap=tk.WORD)
                text_widget.insert("1.0", display_text)
                text_widget.pack(side=tk.LEFT, fill=tk.X, expand=True)
                self._params_widgets[pname] = text_widget

            row += 1

    def _collect_params(self, params_def: list) -> dict:
        params: Dict[str, Any] = {}
        for name, widget in self._params_widgets.items():
            for p in params_def:
                if p["name"] == name:
                    if isinstance(widget, tk.Text):
                        raw = widget.get("1.0", tk.END).strip()
                        try:
                            params[name] = json.loads(raw)
                        except (json.JSONDecodeError, ValueError):
                            params[name] = []
                    else:
                        value = widget.get()
                        if p.get("type") == "integer":
                            try:
                                params[name] = int(value)
                            except ValueError:
                                params[name] = value
                        elif p.get("type") == "boolean":
                            params[name] = value.lower() == "true"
                        else:
                            params[name] = value
                    break
        return params

    def _save_profile(self) -> None:
        try:
            self._workspace.save_rules(self._rules)
            tkmb.showinfo("Saved", "Rules profile saved.")
        except OSError as e:
            tkmb.showerror("Error", "Failed to save rules: {}".format(e))

    def _load_profile(self, name: str) -> None:
        path = os.path.join(_PROFILES_DIR, "{}.json".format(name))
        if not os.path.isfile(path):
            tkmb.showerror("Error", "Profile file not found: {}".format(path))
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            rules = data.get("rules", [])
            if not isinstance(rules, list):
                raise ValueError("rules must be a list")
            self._rules = rules
            self._workspace.save_rules(self._rules)
            self._rebuild_tree()
            self._cancel_form()
            tkmb.showinfo("Loaded", "Profile '{}' loaded: {} rules.".format(name, len(rules)))
        except (json.JSONDecodeError, OSError, ValueError) as e:
            tkmb.showerror("Error", "Failed to load profile: {}".format(e))

    def _validate_all(self) -> None:
        from ui.validate_dialog import show_validate_dialog

        self._save_profile()
        results = self._run_batch_validation()
        show_validate_dialog(self, results)

    def _run_batch_validation(self) -> List[Dict[str, Any]]:
        from core.rules_engine import validate_rules, RulesContext
        from core.models import TableData as TD

        rules_config = self._workspace.get_rules()
        if not rules_config:
            tkmb.showinfo("Validation", "No rules configured.")
            return []

        results: List[Dict[str, Any]] = []

        def _ctx_get_table(sid, mid, tname):
            path = self._workspace._table_path(sid, mid, tname)
            if not path.exists():
                return None
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
                return TD.from_dict(raw)
            except Exception:
                return None

        context = RulesContext(_get_table=_ctx_get_table)

        with open(self._workspace._systems_path, "r", encoding="utf-8") as f:
            systems_data = json.load(f)

        for sys_entry in systems_data.get("systems", []):
            sys_id = sys_entry["system_id"]
            for mod_entry in sys_entry.get("modules", []):
                mod_id = mod_entry["module_id"]
                mod_dir = self._workspace._module_path(sys_id, mod_id)
                if not mod_dir.exists():
                    continue
                try:
                    for entry in os.scandir(mod_dir):
                        if not entry.is_file() or not entry.name.endswith(".json"):
                            continue
                        if entry.name in ("queries.json", "metadata.json"):
                            continue
                        table_name = entry.name[:-5]
                        try:
                            raw = json.loads(Path(entry.path).read_text(encoding="utf-8"))
                            td = TD.from_dict(raw)
                        except Exception:
                            continue

                        violations = validate_rules(rules_config, td, context)
                        if violations:
                            results.append({
                                "system_id": sys_id,
                                "module_id": mod_id,
                                "table_name": table_name,
                                "violations": violations,
                            })
                except PermissionError:
                    pass

        return results
