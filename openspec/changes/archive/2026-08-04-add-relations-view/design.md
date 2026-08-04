# Design: Add Table Relations View

## Context

The app's core is a set of isolated table JSON files, one per table, organized as
`[workspace]/[system]/[module]/[TABLE].json`. Relational metadata lives in each
table's `foreign_keys` array as flat string routing (`target_system`,
`target_module`, `target_table`, `target_columns`). Each table also carries an
optional `kingdom` (`1` Entities, `2` Roles/Associations, `3` Catalogs/Lookups)
with descriptive labels exposed via `core.workspace.kingdom_label()`.

The right-hand `ui.detail_panel.DetailPanel` hosts a `ttk.Notebook` of per-table
tabs (General, Columns, Keys/Indexes, Queries, Rules). `show_table()` is called
by `ui.main_window.MainWindow._on_select()` whenever the navigation grid selects
a table; the other selection modes (`show_system`, `show_module`,
`show_placeholder`) hide those tabs.

Constraints (from AGENTS.md): standard library only, `tkinter.ttk` widgets,
UI must not write JSON directly, core must never import tkinter, always
`os.path.join`/`pathlib`, git-friendly isolated file writes.

## Goals / Non-Goals

**Goals:**
- New **Relations** tab in the detail notebook, visible only when a table is selected.
- Dependency graph: selected table centered; tables it *depends on* (FK targets) rendered above; tables that *depend on it* (reverse FK references) rendered below.
- Nodes highlight the table name, its kingdom label, and the columns involved on each edge.
- Lazy render: the graph is computed and drawn **only** when the Relations tab is the selected/visible notebook tab **and** a table is selected. Tab switches and selection changes trigger a redraw only when those two conditions hold.
- Core-only relationship resolution, reusable and testable without a UI.

**Non-Goals:**
- No recursive/transitive (N-hop) graph traversal; only direct FK edges (out + in).
- No graph auto-layout engine or external diagram library (stdlib only).
- No drag/drop, pan/zoom, or interactive edge editing.
- No changes to the `foreign_keys` data schema.

## Decisions

### D1. Core resolver: `Workspace.get_table_relations()`
Add a typed method in `core/workspace.py` returning a
`TableRelations` dataclass:

```python
@dataclass
class RelationEdge:
    constraint_name: str
    columns: List[str]          # local (FK) columns
    target_columns: List[str]   # referenced columns
    table: TableInfo            # the related table + kingdom

@dataclass
class TableRelations:
    table_name: str
    system_id: str
    module_id: str
    dependencies: List[RelationEdge]   # FK targets of the selected table
    dependents: List[RelationEdge]     # tables whose FK targets the selected table
```

- `dependencies` come from the selected table's own `foreign_keys` array.
- `dependents` come from a **reverse index**: a scan of every table in the
  workspace whose `foreign_keys` target `(system_id, module_id, table_name)`.
- UI-agnostic: returns dataclasses built from `TableData`/`TableInfo`, no tkinter.

*Alternative considered:* putting the resolver in `ui/relations_tab.py`. Rejected —
violates SoC (core must own data traversal) and blocks the required core self-check.

### D2. Reverse-index cache to keep render cheap
Building dependents naively means reading every table file on every render. To
protect UI performance (thousands of tables):

- Workspace keeps `self._reverse_fk_cache: Dict[str, Dict[str, List[RelationEdge]]]`
  keyed by `"sys/mod/table"` → list of incoming edges.
- Built lazily on first `get_table_relations()` call for any table, then reused.
- Invalidated exactly where the existing table cache is already invalidated
  (`_invalidate_module_cache`, called by `save_table`, `delete_table`,
  `move_table`). Because FK metadata only changes through those paths, the
  reverse index stays coherent with zero extra invalidation points.
- Dangling targets (target table file missing) are skipped, matching rules-engine
  behavior.

*Alternative considered:* rebuild index on every render. Rejected — defeats the
performance requirement. *Alternative considered:* extend systems.json watch to
rebuild on external edits. Deferred — the app's existing 5s poll already prompts
a full reload dialog on structural changes; this keeps the diff minimal.

### D3. New `ui/relations_tab.RelationsTab` drawn on a `tk.Canvas`
- `RelationsTab(ttk.Frame)` holds a `tk.Canvas` (with `Scrollbar`s) and draws
  with plain canvas rectangles/ovals/text/lines. No new dependency.
- Layout, in top-to-bottom order on the canvas:
  - **Dependencies** region (top): one box per FK target, labeled with table
    name + kingdom label; edges drawn to the center node annotated with
    `constraint_name` and `columns → target_columns`.
  - **Center node**: selected table, visually distinct (accent fill), with name
    + kingdom label.
  - **Dependents** region (bottom): one box per reverse-referencing table.
- Nodes are color-coded by kingdom via `KINGDOM_LABELS` (Entities / Roles /
  Catalogs / Unclassified), reusing `kingdom_label()`.
- Empty regions render a muted "(none)" note instead of being omitted.

### D4. Render-on-demand guard in `RelationsTab`
The tab exposes `show_table(sys_id, mod_id, table_name)` (same signature as
sibling tabs) that only *stores* the selection, and an internal
`_render_if_active()` that returns early unless **both** hold:
1. the tab is the currently selected notebook tab, and
2. a table is currently selected.

`DetailPanel` wires two triggers:
- On `show_table()` → call `_render_if_active()` (the tab is not yet selected, so
  typically no draw happens immediately).
- Bind `<<NotebookTabChanged>>` on the notebook → call `_render_if_active()` for
  the relations tab. Selecting the tab performs the deferred draw; switching away
  clears the canvas so no stale graph lingers.

*Alternative considered:* always render in `show_table` then hide/show. Rejected —
the whole point is to avoid the reverse-index build unless the user looks at the
tab.

### D5. Wiring in `ui/detail_panel.DetailPanel`
- Construct `RelationsTab` alongside the other tabs.
- Add it to the notebook with text "Relations".
- Extend `_show_tabs`/`_hide_all` to include it so it appears only for table
  selection, consistent with sibling tabs.
- `show_table()` calls `relations_tab.show_table(...)` + `_render_if_active()`;
  `show_system`/`show_module`/`show_placeholder` clear it.

## Risks / Trade-offs

- [Reverse scan of large workspaces on first Relations-tab open] → mitigated by
  the lazily-built, invalidation-synced reverse cache; one-time cost, then O(1).
- [Stale graph after external file edits outside the app] → same class of drift
  the app already tolerates; the 5s poll triggers a reload dialog on structural
  changes. Accepted trade-off, documented.
- [Long table names / many edges overflow canvas] → scrollbars + fixed-ish node
  box sizing with text elision; no auto-layout complexity.
- [Self-referencing FK (table → itself)] → rendered in the dependencies region
  like any other FK edge; the reverse index deduplicates it so it isn't double-counted.
- [Adding a notebook binding touches shared DetailPanel code] → small, localized
  change; existing tab behavior unchanged.

## Migration Plan

- No data migration; `foreign_keys` and `kingdom` schemas are untouched.
- Rollback: remove the Relations tab wiring from `DetailPanel`; core resolver and
  reverse cache are additive and inert if unused.

## Open Questions

- Exact visual styling (colors/box layout) will be confirmed during
  implementation with the actual workspace (`schemamap-insurance-pension-core`).
