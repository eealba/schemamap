import os
import time
import tkinter as tk
import tkinter.messagebox as tkmb
from tkinter import ttk
from typing import Any, Dict, List, Optional

from core import __version__
from core.workspace import Workspace
from ui.config import Config
from ui.detail_panel import DetailPanel
from ui.nav_tree import NavTree
from ui.folder_chooser import FolderChooser
from ui.reconciliation import ReconciliationDialog


_POLL_INTERVAL_MS = 5000


class MainWindow:
    def __init__(self, root: tk.Tk, workspace: Workspace, config: Config) -> None:
        self._root = root
        self._workspace = workspace
        self._config = config
        self._modal_open = False
        self._last_mtime = self._get_systems_mtime()

        # PanedWindow for resizable split
        self._paned = ttk.PanedWindow(root, orient=tk.HORIZONTAL)
        self._paned.pack(fill=tk.BOTH, expand=True)

        self._nav = NavTree(self._paned, workspace, self._on_select)
        self._paned.add(self._nav, weight=1)

        self._detail = DetailPanel(self._paned, workspace)
        self._paned.add(self._detail, weight=3)

        # Status bar
        self._status_frame = ttk.Frame(root)
        self._status_frame.pack(fill=tk.X, side=tk.BOTTOM)
        self._status_label = ttk.Label(self._status_frame,
                                       text="SchemaMap v{}  |  Workspace: {}".format(
                                           __version__, workspace._root))
        self._status_label.pack(side=tk.LEFT, padx=4)
        ttk.Button(self._status_frame, text="Change\u2026",
                   command=self._change_workspace).pack(side=tk.RIGHT, padx=2)

        # Restore state
        self._restore_ui_state()

        # Check drift on startup (after UI is built, schedule for next tick)
        self._root.after(100, self._startup_drift_check)

        # File watcher
        self._schedule_poll()

    def _startup_drift_check(self) -> None:
        changes = self._workspace.detect_changes()
        total = len(changes.get("orphans", [])) + len(changes.get("broken_refs", []))
        if total == 0:
            return
        self._modal_open = True
        dialog = ReconciliationDialog(self._root, self._workspace, changes)
        self._root.wait_window(dialog)
        self._modal_open = False
        self._reload()

    def _on_select(self, sys_id: Optional[str], mod_id: Optional[str],
                   table_name: Optional[str]) -> None:
        if sys_id and mod_id and table_name:
            self._detail.show_table(sys_id, mod_id, table_name)
        elif sys_id and mod_id:
            self._detail.show_module(sys_id, mod_id)
        elif sys_id:
            self._detail.show_system(sys_id)
        else:
            self._detail.show_placeholder()

    def _get_systems_mtime(self) -> float:
        path = self._workspace._systems_path
        try:
            return os.stat(str(path)).st_mtime
        except OSError:
            return 0.0

    def _schedule_poll(self) -> None:
        self._poll_workspace()
        self._root.after(_POLL_INTERVAL_MS, self._schedule_poll)

    def _poll_workspace(self) -> None:
        if self._modal_open:
            return

        mtime = self._get_systems_mtime()
        if mtime == self._last_mtime:
            return

        self._last_mtime = mtime
        changes = self._workspace.detect_changes()
        total = len(changes.get("orphans", [])) + len(changes.get("broken_refs", []))
        if total == 0:
            return

        if tkmb.askyesno("Workspace Changed",
                         "Workspace changed externally. Review changes?"):
            self._modal_open = True
            dialog = ReconciliationDialog(self._root, self._workspace, changes)
            self._root.wait_window(dialog)
            self._modal_open = False
            self._reload()

    def _reload(self) -> None:
        self._nav._load_systems()
        self._detail.show_placeholder()

    def _change_workspace(self) -> None:
        self._modal_open = True
        path = FolderChooser.choose(self._root, str(self._workspace._root))
        if path:
            try:
                ws = Workspace(path)
            except Exception as e:
                tkmb.showerror("Error", str(e))
                self._modal_open = False
                return
            self._workspace = ws
            self._config.workspace_path = path
            self._config.save()
            self._status_label.configure(text="Workspace: {}".format(path))
            self._reload()
            self._last_mtime = self._get_systems_mtime()
        self._modal_open = False

    def _restore_ui_state(self) -> None:
        state = self._config.ui_state
        expanded_systems = state.get("expanded_systems", [])
        selected = state.get("selected_item")
        self._nav.restore_state(expanded_systems, [])
        if selected:
            self._nav.select_iid(selected)

    def get_ui_state(self) -> Dict[str, Any]:
        return {
            "expanded_systems": self._nav.expanded_systems,
            "selected_item": self._nav.selected_iid() or "",
        }
