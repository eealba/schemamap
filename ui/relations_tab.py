import tkinter as tk
from tkinter import ttk
from typing import Optional

from core.models import RelationEdge, TableInfo, TableRelations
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

        self._canvas = tk.Canvas(self, background="white", highlightthickness=0)
        self._vbar = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self._canvas.yview)
        self._hbar = ttk.Scrollbar(self, orient=tk.HORIZONTAL, command=self._canvas.xview)
        self._canvas.configure(yscrollcommand=self._vbar.set, xscrollcommand=self._hbar.set)

        self._canvas.grid(row=0, column=0, sticky="nsew")
        self._vbar.grid(row=0, column=1, sticky="ns")
        self._hbar.grid(row=1, column=0, sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

    # ------------------------------------------------------------------
    # Public API (called by DetailPanel)
    # ------------------------------------------------------------------

    def bind_notebook(self, notebook: ttk.Notebook) -> None:
        self._notebook = notebook
        notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed, add="+")

    def show_table(self, sys_id: str, mod_id: str, table_name: str) -> None:
        self._sys_id = sys_id
        self._mod_id = mod_id
        self._table_name = table_name
        self._render_if_active()

    def clear(self) -> None:
        self._sys_id = None
        self._mod_id = None
        self._table_name = None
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
            return
        if not (self._sys_id and self._mod_id and self._table_name):
            self._canvas.delete("all")
            return
        relations = self._workspace.get_table_relations(
            self._sys_id, self._mod_id, self._table_name
        )
        self._draw(relations)

    def _on_tab_changed(self, _event: tk.Event) -> None:
        if not self._is_active_tab():
            self._canvas.delete("all")
            self._canvas.configure(scrollregion=(0, 0, 0, 0))
            return
        if self._sys_id and self._mod_id and self._table_name:
            relations = self._workspace.get_table_relations(
                self._sys_id, self._mod_id, self._table_name
            )
            self._draw(relations)

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------

    def _draw(self, rel: TableRelations) -> None:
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
        return _BODY_START + max(0, len(node["edges"])) * _LINE_H + 8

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
        # relation legend (FK constraint names) inside the box body
        yy = y + _BODY_START
        for e in node["edges"]:
            name = e.constraint_name or "FK"
            if len(name) > 30:
                name = name[:27] + "…"
            self._canvas.create_text(
                x + w // 2, yy, text=name,
                font=("TkDefaultFont", 8, "bold"), fill=_TEXT_COLOR,
            )
            yy += _LINE_H

    def _draw_muted_note(self, cx: int, cy: int, text: str) -> None:
        self._canvas.create_text(
            cx, cy, text=text, fill=_MUTED_COLOR,
            font=("TkDefaultFont", 9, "italic"),
        )
