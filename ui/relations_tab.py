import tkinter as tk
from tkinter import ttk
from typing import Optional

from core.models import ModuleRelations, RelationEdge, TableInfo, TableRelations
from core.workspace import Workspace, kingdom_label


_PADDING = 4
_NODE_W = 178
_H_GAP = 26
_V_GAP = 70
_MARGIN = 24
_NAME_Y = 16
_KING_Y = 32
_BODY_START = 48
_LINE_H = 15

# Kingdom importance order: lower index = more important = closer to center.
_KINGDOM_ORDER = [1, 2, 3, None]


_KINGDOM_FILL = {
    1: "#dbe9ff",   # Entities
    2: "#fde4cf",   # Roles/Associations
    3: "#dff5d8",   # Catalogs/Lookups
}
_KINGDOM_OUTLINE = {
    1: "#3a64c0",
    2: "#c97a1f",
    3: "#3f8a2e",
}
_DEFAULT_FILL = "#f0f0f0"
_DEFAULT_OUTLINE = "#888888"
_CENTER_FILL = "#fff4b8"
_CENTER_OUTLINE = "#a07a00"
_EDGE_COLOR = "#555555"
_TEXT_COLOR = "#222222"
_MUTED_COLOR = "#999999"


def dependency_levels(names, deps: dict) -> dict:
    """Longest-dependency-chain level for each name within a group.

    `deps[name]` is the set of tables `name` depends on (its FK targets).
    Only dependencies that are also in `names` count. Level 0 = depends on
    nobody in the group; level N depends on something at level N-1. Cycles are
    broken by treating a back-edge as level 0.
    """
    group = set(names)
    cache: dict = {}

    def _lvl(n: str, stack: frozenset) -> int:
        if n in cache:
            return cache[n]
        if n in stack:                      # cycle guard
            return 0
        intra = [d for d in deps.get(n, ()) if d in group]
        lvl = 0 if not intra else 1 + max(_lvl(d, stack | {n}) for d in intra)
        cache[n] = lvl
        return lvl

    return {n: _lvl(n, frozenset()) for n in names}


class RelationsTab(ttk.Frame):
    """
    Dependency-graph view for the selected table.
    Render is deferred until this tab is the active notebook tab AND a table
    is selected. See design.md D3/D4.
    """
    def __init__(self, parent: tk.Widget, workspace: Workspace) -> None:
        super().__init__(parent, padding=_PADDING)
        self._workspace = workspace
        self._sys_id: Optional[str] = None
        self._mod_id: Optional[str] = None
        self._table_name: Optional[str] = None
        self._notebook: Optional[ttk.Notebook] = None
        # All Tables mode: None means "all tables in the active module".
        self._allowed_names: Optional[set] = None

        mode_bar = ttk.Frame(self)
        mode_bar.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))
        self._mode_var = tk.StringVar(value="by_table")
        ttk.Radiobutton(mode_bar, text="By Table", value="by_table",
                        variable=self._mode_var).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Radiobutton(mode_bar, text="All Tables", value="all_tables",
                        variable=self._mode_var).pack(side=tk.LEFT)
        self._mode_var.trace_add("write", lambda *_: self._render_if_active())

        self._canvas = tk.Canvas(self, background="white", highlightthickness=0)
        self._vbar = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self._canvas.yview)
        self._hbar = ttk.Scrollbar(self, orient=tk.HORIZONTAL, command=self._canvas.xview)
        self._canvas.configure(yscrollcommand=self._vbar.set, xscrollcommand=self._hbar.set)

        self._canvas.grid(row=1, column=0, sticky="nsew")
        self._vbar.grid(row=1, column=1, sticky="ns")
        self._hbar.grid(row=2, column=0, sticky="ew")
        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)

    # ------------------------------------------------------------------
    # Public API (called by DetailPanel)
    # ------------------------------------------------------------------

    def bind_notebook(self, notebook: ttk.Notebook) -> None:
        self._notebook = notebook
        notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed, add="+")

    def get_mode(self) -> str:
        return self._mode_var.get()

    def set_mode(self, mode: str) -> None:
        if mode not in ("by_table", "all_tables"):
            mode = "by_table"
        # trace on the var triggers _render_if_active
        self._mode_var.set(mode)

    def show_table(self, sys_id: str, mod_id: str, table_name: str) -> None:
        self._sys_id = sys_id
        self._mod_id = mod_id
        self._table_name = table_name
        self._render_if_active()

    def show_module_graph(self, sys_id: str, mod_id: str,
                          allowed_names: Optional[set] = None) -> None:
        self._sys_id = sys_id
        self._mod_id = mod_id
        self._table_name = None
        self._allowed_names = allowed_names
        self._render_if_active()

    def update_filter(self, allowed_names: Optional[set]) -> None:
        """Called by the table list when its filters change. Only re-renders
        in All Tables mode with an active module."""
        self._allowed_names = allowed_names
        if self._mode_var.get() == "all_tables" and self._sys_id and self._mod_id:
            self._render_if_active()

    def clear(self) -> None:
        self._sys_id = None
        self._mod_id = None
        self._table_name = None
        self._allowed_names = None
        self._canvas.delete("all")
        self._canvas.configure(scrollregion=(0, 0, 0, 0))

    # ------------------------------------------------------------------
    # Render guard
    # ------------------------------------------------------------------

    def _is_active_tab(self) -> bool:
        if self._notebook is None:
            return False
        try:
            current = self._notebook.select()
        except tk.TclError:
            return False
        return current == str(self)

    def _render_if_active(self) -> None:
        if not self._is_active_tab():
            self._canvas.delete("all")
            self._canvas.configure(scrollregion=(0, 0, 0, 0))
            return
        if self._mode_var.get() == "all_tables":
            if not (self._sys_id and self._mod_id):
                self._canvas.delete("all")
                self._canvas.configure(scrollregion=(0, 0, 0, 0))
                self._draw_placeholder("Select a module to view module relations")
                return
            module_rel = self._workspace.get_module_relations(
                self._sys_id, self._mod_id, self._allowed_names
            )
            self._draw_module(module_rel)
            return
        # by_table mode
        if not (self._sys_id and self._mod_id and self._table_name):
            self._canvas.delete("all")
            self._canvas.configure(scrollregion=(0, 0, 0, 0))
            return
        relations = self._workspace.get_table_relations(
            self._sys_id, self._mod_id, self._table_name
        )
        self._draw_single(relations)

    def _on_tab_changed(self, _event: tk.Event) -> None:
        self._render_if_active()

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------

    def _draw_single(self, rel: TableRelations) -> None:
        self._canvas.delete("all")

        # (1) dedup: group edges by related table; (3) one box per table.
        dep_nodes = self._group_nodes(rel.dependencies)
        dependent_nodes = self._group_nodes(rel.dependents)

        # (2) split each side into kingdom rows, ordered by importance.
        dep_rows = self._kingdom_rows(dep_nodes)
        dependent_rows = self._kingdom_rows(dependent_nodes)

        def _row_w(row: list) -> int:
            if not row:
                return _NODE_W
            return len(row) * _NODE_W + (len(row) - 1) * _H_GAP

        all_rows = dep_rows + dependent_rows
        content_w = max([_row_w(r) for r in all_rows] + [_NODE_W])
        total_w = max(content_w + 2 * _MARGIN, self._canvas.winfo_width())
        center_x = total_w // 2

        center_info = TableInfo(table_name=rel.table_name,
                                description=rel.description, kingdom=rel.kingdom)
        center_pseudo = {"table": center_info, "edges": []}
        center_h = self._node_height(center_pseudo)

        # ── vertical layout ────────────────────────────────────────
        dep_row_heights = [max(self._node_height(n) for n in row) for row in dep_rows]
        top_stack_h = sum(dep_row_heights) + len(dep_rows) * _V_GAP
        y_center = _MARGIN + top_stack_h

        # dependency rows above center: most important (index 0) closest.
        dep_layouts: list = []
        cursor = y_center - _V_GAP
        for idx, row in enumerate(dep_rows):
            h = dep_row_heights[idx]
            row_top = cursor - h
            dep_layouts.extend(self._layout_row(row, center_x, row_top))
            cursor = row_top - _V_GAP

        center_layout = {
            "node": center_pseudo,
            "x": center_x - _NODE_W // 2, "y": y_center,
            "w": _NODE_W, "h": center_h, "cx": center_x,
        }

        # dependent rows below center: most important (index 0) closest.
        dependent_layouts: list = []
        cursor = y_center + center_h + _V_GAP
        for row in dependent_rows:
            h = max(self._node_height(n) for n in row)
            dependent_layouts.extend(self._layout_row(row, center_x, cursor))
            cursor += h + _V_GAP

        # ── edges (drawn first, nodes on top) ──────────────────────
        cl, cw = center_layout["x"], center_layout["w"]
        # dependency edges: center top border -> parent bottom border
        self._draw_edges(dep_layouts, cl, cw, y_center,
                         center_side_top=True, arrow_at_related=True)
        # dependent edges: child top border -> center bottom border
        self._draw_edges(dependent_layouts, cl, cw, y_center + center_h,
                         center_side_top=False, arrow_at_related=False)

        # ── nodes ──────────────────────────────────────────────────
        if dep_rows:
            for L in dep_layouts:
                self._draw_node(L)
        else:
            self._draw_muted_note(center_x, y_center - _V_GAP // 2, "(no dependencies)")

        self._draw_node(center_layout, accent=True,
                        fill=_CENTER_FILL, outline=_CENTER_OUTLINE)

        if dependent_rows:
            for L in dependent_layouts:
                self._draw_node(L)
        else:
            self._draw_muted_note(center_x, y_center + center_h + _V_GAP // 2,
                                  "(no dependents)")

        total_h = cursor + _MARGIN
        self._canvas.configure(scrollregion=(0, 0, total_w, total_h))

    # ------------------------------------------------------------------
    # Grouping / layout helpers
    # ------------------------------------------------------------------

    def _group_nodes(self, edges: list) -> list:
        """Group edges by related table so a table appears in exactly one box."""
        groups: dict = {}
        order: list = []
        for e in edges:
            key = e.table.table_name
            if key not in groups:
                groups[key] = {"table": e.table, "edges": []}
                order.append(key)
            groups[key]["edges"].append(e)
        return [groups[k] for k in order]

    def _kingdom_rows(self, nodes: list) -> list:
        """Bucket nodes by kingdom, ordered by importance (1 > 2 > 3 > none)."""
        buckets: dict = {}
        for n in nodes:
            buckets.setdefault(n["table"].kingdom, []).append(n)
        rows = [buckets[k] for k in _KINGDOM_ORDER if k in buckets]
        # any unexpected kingdom values fall through at the end
        for k, v in buckets.items():
            if k not in _KINGDOM_ORDER:
                rows.append(v)
        return rows

    def _node_height(self, node: dict) -> int:
        h = _BODY_START + max(0, len(node["edges"])) * _LINE_H + 8
        if node.get("subtitle"):
            h += _LINE_H
        return h

    def _layout_row(self, row: list, center_x: int, y: int) -> list:
        row_w = len(row) * _NODE_W + (len(row) - 1) * _H_GAP
        x = center_x - row_w // 2
        layouts = []
        for node in row:
            h = self._node_height(node)
            layouts.append({"node": node, "x": x, "y": y,
                            "w": _NODE_W, "h": h, "cx": x + _NODE_W // 2})
            x += _NODE_W + _H_GAP
        return layouts

    # ------------------------------------------------------------------
    # Edge / node drawing
    # ------------------------------------------------------------------

    def _draw_edges(self, layouts: list, center_left: int, center_w: int,
                    center_border_y: int, *, center_side_top: bool,
                    arrow_at_related: bool) -> None:
        # flatten to (layout, edge_index_in_node, edge_count, edge)
        flat = []
        for L in layouts:
            edges = L["node"]["edges"]
            for i, e in enumerate(edges):
                flat.append((L, i, len(edges), e))
        k = len(flat)
        for j, (L, i, cnt, edge) in enumerate(flat):
            # center-side endpoint fans across the center border
            cx = center_left + center_w * (j + 1) / (k + 1)
            cy = center_border_y
            # related-side endpoint spreads across the node's facing border
            rx = L["x"] + L["w"] * (i + 1) / (cnt + 1)
            ry = L["y"] + L["h"] if center_side_top else L["y"]
            if arrow_at_related:
                x1, y1, x2, y2 = cx, cy, rx, ry          # arrow head at related
            else:
                x1, y1, x2, y2 = rx, ry, cx, cy          # arrow head at center
            self._canvas.create_line(
                x1, y1, x2, y2,
                fill=_EDGE_COLOR, width=1, arrow=tk.LAST, arrowshape=(9, 11, 4),
            )

    def _draw_node(self, L: dict, *, accent: bool = False,
                   fill: Optional[str] = None,
                   outline: Optional[str] = None) -> None:
        node = L["node"]
        info: TableInfo = node["table"]
        x, y, w, h = L["x"], L["y"], L["w"], L["h"]
        if fill is None:
            fill = _KINGDOM_FILL.get(info.kingdom, _DEFAULT_FILL)
        if outline is None:
            outline = _KINGDOM_OUTLINE.get(info.kingdom, _DEFAULT_OUTLINE)
        self._canvas.create_rectangle(
            x, y, x + w, y + h,
            fill=fill, outline=outline, width=3 if accent else 2,
        )
        # kingdom color stripe on the left edge
        stripe = _KINGDOM_OUTLINE.get(info.kingdom, _DEFAULT_OUTLINE)
        self._canvas.create_rectangle(x, y, x + 6, y + h, fill=stripe, outline=stripe)

        label = info.table_name
        if len(label) > 24:
            label = label[:21] + "…"
        self._canvas.create_text(
            x + w // 2, y + _NAME_Y,
            text=label, font=("TkDefaultFont", 10, "bold"), fill=_TEXT_COLOR,
        )
        self._canvas.create_text(
            x + w // 2, y + _KING_Y,
            text=kingdom_label(info.kingdom), font=("TkDefaultFont", 8),
            fill=_TEXT_COLOR,
        )
        # external nodes (other module) show a module/table subtitle
        subtitle = node.get("subtitle")
        body_start = _BODY_START
        if subtitle:
            self._canvas.create_text(
                x + w // 2, y + _KING_Y + 12, text=subtitle,
                font=("TkDefaultFont", 8, "italic"), fill=_MUTED_COLOR,
            )
            body_start += _LINE_H
        # relation legend (FK constraint names + identifier kind) inside the box body
        yy = y + body_start
        for e in node["edges"]:
            name = e.constraint_name or "FK"
            if len(name) > 30:
                name = name[:27] + "…"
            self._canvas.create_text(
                x + w // 2, yy, text=name,
                font=("TkDefaultFont", 8, "bold"), fill=_TEXT_COLOR,
            )
            yy += _LINE_H
            # ADR-002: show the identifier kind + resolved column for this FK edge
            kind = getattr(e, "matched_identifier_kind", None)
            resolved = getattr(e, "resolved_target_column", None)
            if kind and resolved:
                label = "-> {} {}".format(kind, resolved)
                if len(label) > 30:
                    label = label[:27] + "…"
                self._canvas.create_text(
                    x + w // 2, yy, text=label,
                    font=("TkDefaultFont", 7, "italic"), fill=_MUTED_COLOR,
                )
                yy += _LINE_H

    def _draw_muted_note(self, cx: int, cy: int, text: str) -> None:
        self._canvas.create_text(
            cx, cy, text=text, fill=_MUTED_COLOR,
            font=("TkDefaultFont", 9, "italic"),
        )

    def _draw_placeholder(self, text: str) -> None:
        w = max(self._canvas.winfo_width(), 240)
        h = max(self._canvas.winfo_height(), 120)
        self._canvas.create_text(
            w // 2, h // 2, text=text, fill=_MUTED_COLOR,
            font=("TkDefaultFont", 10, "italic"),
        )
        self._canvas.configure(scrollregion=(0, 0, w, h))

    # ------------------------------------------------------------------
    # Module (All Tables) drawing
    # ------------------------------------------------------------------

    def _draw_module(self, mrel: ModuleRelations) -> None:
        self._canvas.delete("all")

        if not mrel.nodes:
            self._draw_placeholder("No tables match the current filter")
            return

        # node dicts keyed by table name; attach outgoing FKs for the legend
        edges_by_source: dict = {}
        for e in mrel.edges:
            edges_by_source.setdefault(e.source.table_name, []).append(e)
        node_dicts: dict = {
            info.table_name: {"table": info,
                              "edges": edges_by_source.get(info.table_name, []),
                              "subtitle": None}
            for info in mrel.nodes
        }

        # dependency map among visible nodes: source depends on target
        deps: dict = {name: set() for name in node_dicts}
        for e in mrel.edges:
            s, t = e.source.table_name, e.target.table_name
            if s in deps and t in node_dicts and s != t:
                deps[s].add(t)

        # bucket nodes by kingdom in importance order
        buckets: dict = {}
        for name, nd in node_dicts.items():
            buckets.setdefault(nd["table"].kingdom, []).append(name)
        kingdom_order = [k for k in _KINGDOM_ORDER if k in buckets]
        kingdom_order += [k for k in buckets if k not in _KINGDOM_ORDER]

        # per-kingdom rows: dependency level within that kingdom subgraph
        # (row 0 = depends on nobody in the group, row N = depends on row N-1…).
        blocks: list = []   # [(kingdom, [ [names...], ... ])]
        for k in kingdom_order:
            levels = dependency_levels(buckets[k], deps)
            by_level: dict = {}
            for name, lvl in levels.items():
                by_level.setdefault(lvl, []).append(name)
            rows = [sorted(by_level[lvl], key=str.lower) for lvl in sorted(by_level)]
            blocks.append((k, rows))

        def _row_w(names) -> int:
            return len(names) * _NODE_W + (len(names) - 1) * _H_GAP if names else 0

        content_w = max([_row_w(r) for _k, rows in blocks for r in rows] + [_NODE_W])
        total_w = max(content_w + 2 * _MARGIN, self._canvas.winfo_width())
        center_x = total_w // 2

        # layout top-to-bottom: kingdom label, then its dependency rows
        layouts: dict = {}
        y = _MARGIN
        for k, rows in blocks:
            self._canvas.create_text(
                _MARGIN, y, anchor="nw", text=kingdom_label(k),
                font=("TkDefaultFont", 9, "bold"), fill=_MUTED_COLOR,
            )
            y += 18
            for row in rows:
                x = center_x - _row_w(row) // 2
                row_h = max(self._node_height(node_dicts[n]) for n in row)
                for n in row:
                    h = self._node_height(node_dicts[n])
                    layouts[n] = {"node": node_dicts[n], "x": x, "y": y,
                                  "w": _NODE_W, "h": h, "cx": x + _NODE_W // 2}
                    x += _NODE_W + _H_GAP
                y += row_h + _V_GAP
            y += 16   # extra gap between kingdom blocks

        # edges under nodes (arrow points at the dependency/target)
        for e in mrel.edges:
            s = layouts.get(e.source.table_name)
            t = layouts.get(e.target.table_name)
            if s and t and s is not t:
                self._draw_module_edge(s, t)

        for L in layouts.values():
            self._draw_node(L, accent=True)

        total_h = y + _MARGIN
        self._canvas.configure(scrollregion=(0, 0, total_w, total_h))

    def _draw_module_edge(self, s: dict, t: dict) -> None:
        # arrow points at the target; connect facing borders vertically.
        if t["y"] + t["h"] <= s["y"]:            # target above source
            x1, y1 = s["cx"], s["y"]
            x2, y2 = t["cx"], t["y"] + t["h"]
        else:                                     # target below (or same row)
            x1, y1 = s["cx"], s["y"] + s["h"]
            x2, y2 = t["cx"], t["y"]
        self._canvas.create_line(
            x1, y1, x2, y2,
            fill=_EDGE_COLOR, width=1, arrow=tk.LAST, arrowshape=(9, 11, 4),
        )
