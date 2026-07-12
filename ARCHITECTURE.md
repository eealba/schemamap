# SchemaMap - System Architecture & Data Contract Specification

This document details the architectural data contracts and file system structures for SchemaMap. Both human developers and AI Agents must treat these specifications as strict, immutable standards.

## 1. Storage Topology (Git-Friendly Folder Tree)

To prevent merge conflicts in multi-team environments, metadata is fully decentralized. The application root reads from a dynamic workspace path containing the following directory structure:

```text
[Workspace Root]/
|
|-- systems.json           (Global index of systems and their respective modules)
|
|-- [system_id]/           (Root folder for a specific platform, e.g., crm_system)
|   |
|   |-- metadata.json      (System-level descriptions and environmental attributes)
|   |
|-- [module_id]/       (Folder representing a microservice or domain, e.g., mod_customers)
|       |
|       |-- queries.json      (Consolidated SQL queries for all tables in this module)
|       |
|       |-- [TABLE_NAME].json (Isolated file containing schema, columns, and indexes for ONE table)
```

## 2. The Core Data Contracts (JSON Schemas)

AI Agents must use these schema specifications to validate data inputs and generate file I/O operations.

### A. Global Systems Index Schema (systems.json)

Located at the root of the data workspace, this file maps the higher-level hierarchy before tables are lazy-loaded.

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "SystemsIndex",
  "type": "object",
  "required": ["systems"],
  "properties": {
    "systems": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["system_id", "system_name", "modules"],
        "properties": {
          "system_id": { "type": "string", "pattern": "^[a-z0-9_]+$" },
          "system_name": { "type": "string" },
          "modules": {
            "type": "array",
            "items": {
              "type": "object",
              "required": ["module_id", "module_name"],
              "properties": {
                "module_id": { "type": "string", "pattern": "^[a-z0-9_]+$" },
                "module_name": { "type": "string" }
              }
            }
          }
        }
      }
    }
  }
}
```

### B. Table Metadata Schema ([TABLE_NAME].json)

Every individual table file inside a module folder must strictly validate against this schema. It includes metadata, columns, keys, and indexes.

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "TableSpecification",
  "type": "object",
  "required": ["table_name", "description", "system_id", "module_id", "columns", "primary_key", "foreign_keys", "indexes"],
  "properties": {
    "table_name": { "type": "string", "pattern": "^[A-Z0-9_]+$" },
    "description": { "type": "string" },
    "system_id": { "type": "string" },
    "module_id": { "type": "string" },
    "columns": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["name", "type", "nullable", "is_hidden"],
        "properties": {
          "name": { "type": "string", "pattern": "^[A-Z0-9_]+$" },
          "type": { 
            "type": "string", 
            "enum": ["CHAR", "VARCHAR2", "NUMBER", "DATE", "TIMESTAMP", "CLOB", "BLOB", "BOOLEAN"] 
          },
          "nullable": { "type": "boolean" },
          "is_hidden": { "type": "boolean" },
          "length": { "type": "integer", "minimum": 0 },
          "precision": { "type": "integer", "minimum": 0 },
          "scale": { "type": "integer", "minimum": 0 }
        }
      }
    },
    "primary_key": {
      "type": "array",
      "items": { "type": "string" },
      "description": "Ordered list of column names forming the primary key"
    },
    "foreign_keys": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["constraint_name", "columns", "target_system", "target_module", "target_table", "target_columns"],
        "properties": {
          "constraint_name": { "type": "string" },
          "columns": { "type": "array", "items": { "type": "string" } },
          "target_system": { "type": "string" },
          "target_module": { "type": "string" },
          "target_table": { "type": "string" },
          "target_columns": { "type": "array", "items": { "type": "string" } }
        }
      }
    },
    "indexes": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["index_name", "is_unique", "columns"],
        "properties": {
          "index_name": { "type": "string" },
          "is_unique": { "type": "boolean" },
          "columns": {
            "type": "array",
            "items": {
              "type": "object",
              "required": ["column_name", "order"],
              "properties": {
                "column_name": { "type": "string" },
                "order": { "type": "string", "enum": ["ASC", "DESC"] }
              }
            }
          }
        }
      }
    }
  }
}
```

### C. Module Queries Schema (queries.json)

Located in each module folder, this file centralizes stored queries for all tables belonging to the module.

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "ModuleQueries",
  "type": "object",
  "required": ["queries"],
  "properties": {
    "queries": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["target_table", "query_name", "sql_text", "description"],
        "properties": {
          "target_table": { "type": "string" },
          "query_name": { "type": "string" },
          "sql_text": { "type": "string" },
          "description": { "type": "string" }
        }
      }
    }
  }
}
```

## 3. Data Integration & Validation Flow

- Read Operations: The UI triggers a directory scan using Python's `os.scandir`. Files are parsed via the native `json` library.
- Write Operations: When saving structural updates, the Core Data Layer (`core/workspace.py`) must guarantee that JSON properties match the order and data types specified in this document.
- Referential Integrity: Cross-module Foreign Keys are treated as structural text pointers. The application resolves these references at runtime in memory without enforcing physical lock constraints on the storage layer.
