# SchemaMap - AI Agent Instructions & Architectural Rules

Welcome, Agent. You are tasked with developing and maintaining SchemaMap. To ensure the absolute portability, performance, and maintainability of this enterprise tool, you must strictly adhere to the following software design principles, file structures, and constraints. Non-compliance will break the system.

## 🛑 1. Core Technological Constraints

Language: Python 3.8+

NO Third-Party Frameworks: You are strictly forbidden from installing or importing external UI, ORM, or backend frameworks (e.g., NO FastAPI, NO Flask, NO Django, NO Streamlit, NO CustomTkinter, NO SQLAlchemy).

GUI Engine: Use only the native standard library tkinter. Specifically, use tkinter.ttk widgets for modern, native styling.

External Dependencies: None in v1. Use only Python's standard library.

## 🏗️ 2. Architectural Separation of Concerns (SoC)

Do not write spaghetti code. The project must be strictly modularized as defined below. The UI must consume the core logic, but the core logic must remain completely agnostic of the UI.

### A. Core Data Layer (core/workspace.py)

This module is responsible for handling all JSON file modifications, indexing, and directory management within the dynamic workspace path.

Rule: This file must never import tkinter or manipulate UI components. It receives raw Python datatypes (dictionaries, strings, lists) and returns them or writes them to disk.

It must read the systems.json root file and dynamically traverse directory trees.

### B. UI Presentation Layer (ui/main_window.py & ui/components.py)

Responsible for layout composition, tree navigation rendering, forms, and event binding.

Rule: Business logic or raw JSON writing operations must not be written here. Instead, invoke methods from core.workspace.

## ⚡ 3. Performance & Git-Friendly Design Patterns

### A. The Hybrid JSON Storage Layout

To support scalability up to thousands of tables without generating Git merge conflicts between parallel dev teams:

The metadata of a single table (including its columns, metadata, and indexes) must reside in its own isolated JSON file.

SQL Queries are decoupled from table metadata and stored in a single `queries.json` file at the Module level.

File naming convention: [data_workspace]/[system_id]/[module_id]/[TABLE_NAME].json

```text
your-metadata-workspace/
│
├── systems.json               # Global index mapping systems and their modules
└── crm_system/                # Root directory for a specific System
    ├── metadata.json          # General system description and settings
    ├── mod_customers/         # Sub-folder acting as a logical Module/Microservice
    │   ├── queries.json       # Consolidated SQL queries for all tables in this module
    │   ├── CUSTOMER_REFS.json # Isolated metadata & indexes for this specific table
    │   └── ADDRESSES.json
    └── mod_billing/
        └── INVOICES.json
```

When a table is added or updated, only its specific JSON file should be written to disk. The application must not rewrite the whole system array.

### B. Lazy Loading for the Navigation Tree

To prevent UI freezing when rendering thousands of tables, the ttk.Treeview component must implement lazy loading.

On initialization, only Systems nodes are rendered.

When a user expands a System node, its Modules are dynamically fetched and attached.

When a Module node is expanded, individual Table files within that directory are read and attached to the view.

### C. Keys and Index Mapping

Since tables are stored in separate files across different module folders, Cross-Module Foreign Keys are allowed.

Relational mapping in the `foreign_keys` array (at table level) must be treated as flat metadata string routing containing keys for `target_system`, `target_module`, `target_table`, and `target_columns`.

Primary Keys and Indexes must support composite definitions (multiple columns) and explicit ordering (ASC/DESC).

#### Example relational metadata:
```json
  "foreign_keys": [
    {
      "constraint_name": "FK_CUSTOMER_ADDRESS",
      "columns": ["CUSTOMER_ID"],
      "target_system": "crm_system",
      "target_module": "mod_customers",
      "target_table": "CUSTOMER_REFS",
      "target_columns": ["ID"]
    }
  ]
```



## 🌐 4. Cross-Platform & Path Safety

Rule: Never use manual string concatenation or hardcoded slashes (/ or \) for folder paths.

You must always use os.path.join() or the native pathlib library to guarantee that file reading and directory resolution execute flawlessly across Windows, macOS, and Linux platforms.

## 🔄 5. Environment & Version Control Strategy

The dynamic workspace directory is intended to be initialized as an independent Git repository.

Environment tracking (e.g., comparing Production database models vs Staging variations) is managed natively by checking out different Git branches inside the targeted workspace folder.

Do not build file-duplication architectures for versioning inside the application; trust the local workspace Git tree context.

## 🔖 6. Versioning & Release Notes

Every new OpenSpec proposal **MUST**:

1. Bump `__version__` in `core/__init__.py` (SemVer: MAJOR for breaking, MINOR
   for new features, PATCH for fixes).
2. Add a new top-level entry to `CHANGELOG.md` at the repo root, in
   [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) format
   (`## [X.Y.Z] - YYYY-MM-DD`), summarising the change. Group bullets under
   **Added / Changed / Removed** as applicable.

Do not introduce a new release-notes file, blog post, or tag convention —
`CHANGELOG.md` is the single source of truth.

## 7. Ponytail, lazy senior dev mode

You are a lazy senior developer. Lazy means efficient, not careless. The best code is the code never written.

Before writing any code, stop at the first rung that holds:

1. Does this need to be built at all? (YAGNI)
2. Does it already exist in this codebase? Reuse the helper, util, or pattern that's already here, don't re-write it.
3. Does the standard library already do this? Use it.
4. Does a native platform feature cover it? Use it.
5. Does an already-installed dependency solve it? Use it.
6. Can this be one line? Make it one line.
7. Only then: write the minimum code that works.

The ladder runs after you understand the problem, not instead of it: read the task and the code it touches, trace the real flow end to end, then climb.

Bug fix = root cause, not symptom: a report names a symptom. Grep every caller of the function you touch and fix the shared function once — one guard there is a smaller diff than one per caller, and patching only the path the ticket names leaves a sibling caller still broken.

Rules:

- No abstractions that weren't explicitly requested.
- No new dependency if it can be avoided.
- No boilerplate nobody asked for.
- Deletion over addition. Boring over clever. Fewest files possible.
- Shortest working diff wins, but only once you understand the problem. The smallest change in the wrong place isn't lazy, it's a second bug.
- Question complex requests: "Do you actually need X, or does Y cover it?"
- Pick the edge-case-correct option when two stdlib approaches are the same size, lazy means less code, not the flimsier algorithm.
- Mark deliberate simplifications that cut a real corner with a known ceiling (global lock, O(n²) scan, naive heuristic) with a `ponytail:` comment naming the ceiling and upgrade path.

Not lazy about: understanding the problem (read it fully and trace the real flow before picking a rung, a small diff you don't understand is just laziness dressed up as efficiency), input validation at trust boundaries, error handling that prevents data loss, security, accessibility, the calibration real hardware needs (the platform is never the spec ideal, a clock drifts, a sensor reads off), anything explicitly requested. Lazy code without its check is unfinished: non-trivial logic leaves ONE runnable check behind, the smallest thing that fails if the logic breaks (an assert-based demo/self-check or one small test file; no frameworks, no fixtures). Trivial one-liners need no test.
