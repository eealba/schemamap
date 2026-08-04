import tkinter as tk
from tkinter import ttk

from core.workspace import Workspace, is_lookup_table_name
from ui.columns_tab import ColumnsTab
from ui.general_tab import GeneralTab
from ui.keys_tab import KeysTab
from ui.queries_tab import QueriesTab
from ui.relations_tab import RelationsTab
from ui.rules_tab import RulesTab
from ui.values_tab import ValuesTab


_PADDING = 2


class DetailPanel(ttk.Frame):
    def __init__(self, parent: tk.Widget, workspace: Workspace) -> None:
        super().__init__(parent, padding=_PADDING)
        self._workspace = workspace
        # Last known set of visible table names from the left-side list; used
        # to scope the All Tables module graph.
        self._allowed_names = None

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
        self._relations_tab = RelationsTab(self._notebook, workspace)
        self._relations_tab.bind_notebook(self._notebook)
        self._values_tab    = ValuesTab(self._notebook, workspace)
        self._values_tab.bind_notebook(self._notebook)

        self._notebook.add(self._placeholder,    text="")
        self._notebook.add(self._general_tab,    text="General")
        self._notebook.add(self._columns_tab,    text="Columns")
        self._notebook.add(self._keys_tab,       text="Keys/Indexes")
        self._notebook.add(self._queries_tab,    text="Queries")
        self._notebook.add(self._relations_tab,  text="Relations")
        self._notebook.add(self._rules_tab,      text="\u2699 Rules")
        self._notebook.add(self._values_tab,     text="Values")

        self._table_only_tabs = (
            self._general_tab, self._columns_tab, self._keys_tab,
            self._relations_tab, self._values_tab,
        )

        self.show_placeholder()

    # ------------------------------------------------------------------

    def _hide_all(self) -> None:
        for tab in (self._general_tab, self._columns_tab,
                    self._keys_tab, self._queries_tab,
                    self._relations_tab, self._rules_tab,
                    self._values_tab):
            self._notebook.tab(tab, state="hidden")
        self._notebook.tab(self._placeholder, state="normal")

    def _show_tabs(self, *tabs: ttk.Frame) -> None:
        self._notebook.tab(self._placeholder, state="hidden")
        for tab in (self._general_tab, self._columns_tab,
                    self._keys_tab, self._queries_tab,
                    self._relations_tab, self._rules_tab,
                    self._values_tab):
            self._notebook.tab(tab, state="hidden")
        for tab in tabs:
            self._notebook.tab(tab, state="normal")

    # ------------------------------------------------------------------

    def show_placeholder(self) -> None:
        self._relations_tab.clear()
        self._values_tab.clear()
        self._hide_all()
        self._notebook.select(self._placeholder)

    def show_system(self, sys_id: str) -> None:
        self._relations_tab.clear()
        self._values_tab.clear()
        self._general_tab.show_system(sys_id)
        self._show_tabs(self._general_tab)
        self._notebook.select(self._general_tab)

    def show_module(self, sys_id: str, mod_id: str) -> None:
        self._values_tab.clear()
        self._queries_tab.show_module(sys_id, mod_id)
        if self._relations_tab.get_mode() == "all_tables":
            self._relations_tab.show_module_graph(sys_id, mod_id, self._allowed_names)
            self._show_tabs(self._queries_tab, self._relations_tab)
            self._notebook.select(self._relations_tab)
        else:
            self._relations_tab.clear()
            self._show_tabs(self._queries_tab)
            self._notebook.select(self._queries_tab)

    # ------------------------------------------------------------------
    # Relations mode + filter forwarding
    # ------------------------------------------------------------------

    def get_relations_mode(self) -> str:
        return self._relations_tab.get_mode()

    def set_relations_mode(self, mode: str) -> None:
        self._relations_tab.set_mode(mode)

    def on_filter_change(self, names) -> None:
        self._allowed_names = names
        self._relations_tab.update_filter(names)

    def _current_tab_widget(self) -> "ttk.Frame | None":
        try:
            sel = self._notebook.select()
        except tk.TclError:
            return None
        if not sel:
            return None
        try:
            return self._notebook.nametowidget(sel)
        except KeyError:
            return None

    def show_table(self, sys_id: str, mod_id: str, table_name: str) -> None:
        prev = self._current_tab_widget()
        self._general_tab.show_table(sys_id, mod_id, table_name)
        self._columns_tab.show_table(sys_id, mod_id, table_name)
        self._keys_tab.show_table(sys_id, mod_id, table_name)
        self._relations_tab.show_table(sys_id, mod_id, table_name)
        self._values_tab.show_table(sys_id, mod_id, table_name)
        is_lookup = is_lookup_table_name(table_name)
        tabs = list(self._table_only_tabs)
        if not is_lookup:
            tabs = [t for t in tabs if t is not self._values_tab]
            self._values_tab.clear()
        self._show_tabs(*tabs)
        # Preserve the previously active tab across table changes so the user
        # doesn't lose the Relations view when selecting a different table.
        target = prev if prev in tabs else self._general_tab
        self._notebook.select(target)
        self._notebook.update_idletasks()
