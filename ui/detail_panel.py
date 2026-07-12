import tkinter as tk
from tkinter import ttk

from core.workspace import Workspace
from ui.general_tab import GeneralTab
from ui.columns_tab import ColumnsTab
from ui.keys_tab import KeysTab
from ui.queries_tab import QueriesTab
from ui.rules_tab import RulesTab


_PADDING = 2


class DetailPanel(ttk.Frame):
    def __init__(self, parent: tk.Widget, workspace: Workspace) -> None:
        super().__init__(parent, padding=_PADDING)
        self._workspace = workspace

        self._notebook = ttk.Notebook(self)
        self._notebook.pack(fill=tk.BOTH, expand=True)

        self._placeholder = ttk.Frame(self._notebook)
        ttk.Label(self._placeholder, text="Select a system, module, or table",
                  anchor=tk.CENTER, justify=tk.CENTER).pack(expand=True)

        self._general_tab  = GeneralTab(self._notebook, workspace)
        self._columns_tab  = ColumnsTab(self._notebook, workspace)
        self._keys_tab     = KeysTab(self._notebook, workspace)
        self._queries_tab  = QueriesTab(self._notebook, workspace)
        self._rules_tab    = RulesTab(self._notebook, workspace)

        self._notebook.add(self._placeholder,   text="")
        self._notebook.add(self._general_tab,   text="General")
        self._notebook.add(self._columns_tab,   text="Columns")
        self._notebook.add(self._keys_tab,      text="Keys/Indexes")
        self._notebook.add(self._queries_tab,   text="Queries")
        self._notebook.add(self._rules_tab,     text="\u2699 Rules")

        self.show_placeholder()

    # ------------------------------------------------------------------

    def _hide_all(self) -> None:
        for tab in (self._general_tab, self._columns_tab,
                    self._keys_tab, self._queries_tab):
            self._notebook.tab(tab, state="hidden")
        self._notebook.tab(self._placeholder, state="normal")

    def _show_tabs(self, *tabs: ttk.Frame) -> None:
        self._notebook.tab(self._placeholder, state="hidden")
        for tab in (self._general_tab, self._columns_tab,
                    self._keys_tab, self._queries_tab):
            self._notebook.tab(tab, state="hidden")
        for tab in tabs:
            self._notebook.tab(tab, state="normal")

    # ------------------------------------------------------------------

    def show_placeholder(self) -> None:
        self._hide_all()
        self._notebook.select(self._placeholder)

    def show_system(self, sys_id: str) -> None:
        self._general_tab.show_system(sys_id)
        self._show_tabs(self._general_tab)
        self._notebook.select(self._general_tab)

    def show_module(self, sys_id: str, mod_id: str) -> None:
        self._queries_tab.show_module(sys_id, mod_id)
        self._show_tabs(self._queries_tab)
        self._notebook.select(self._queries_tab)

    def show_table(self, sys_id: str, mod_id: str, table_name: str) -> None:
        self._general_tab.show_table(sys_id, mod_id, table_name)
        self._columns_tab.show_table(sys_id, mod_id, table_name)
        self._keys_tab.show_table(sys_id, mod_id, table_name)
        self._show_tabs(self._general_tab, self._columns_tab, self._keys_tab)
        self._notebook.select(self._general_tab)
        self._notebook.update_idletasks()
