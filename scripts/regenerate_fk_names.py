"""Bulk-regenerate FK constraint names across a SchemaMap workspace.

Walks every ``<TABLE>.json`` under ``<workspace>/<system>/<module>/``
and rewrites ``foreign_keys[*].constraint_name`` using
:func:`core.fk_naming.generate_fk_constraint_name`. The new name
is the 1-based positional index of the FK inside the source table's
``foreign_keys`` array, prefixed by ``FK_<TABLE>_<NN>``.

The script never touches ``queries.json``, ``metadata.json``,
``*.values.json`` or any file whose top-level JSON is not a table
object. A file is only written when at least one FK name actually
changes (idempotent on re-run).

Usage:
    python scripts/regenerate_fk_names.py --workspace PATH [--prefix FK] [--dry-run]

The default workspace is the ``schema`` directory under
``~/git/schemamap-insurance-pension-core`` (the bundled insurance /
pension workspace).
"""
import argparse
import json
import os
import sys
from typing import Any, Dict, List, Tuple

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from core.fk_naming import generate_fk_constraint_name


DEFAULT_WORKSPACE = os.path.expanduser(
    "~/git/schemamap-insurance-pension-core/schema"
)


def _is_skippable_file(name: str) -> bool:
    if name == "queries.json" or name == "metadata.json":
        return True
    if name.endswith(".values.json"):
        return True
    return False


def _iter_table_files(workspace: str):
    for system_id in sorted(os.listdir(workspace)):
        sys_dir = os.path.join(workspace, system_id)
        if not os.path.isdir(sys_dir):
            continue
        for module_id in sorted(os.listdir(sys_dir)):
            mod_dir = os.path.join(sys_dir, module_id)
            if not os.path.isdir(mod_dir):
                continue
            for fname in sorted(os.listdir(mod_dir)):
                if not fname.endswith(".json") or _is_skippable_file(fname):
                    continue
                yield system_id, module_id, os.path.join(mod_dir, fname)


def _process_file(path: str, dry_run: bool) -> Tuple[int, List[Tuple[str, str, int]]]:
    """Return (changed_count, [(old_name, new_name, pos), ...])."""
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        return 0, []
    fks = data.get("foreign_keys")
    if not isinstance(fks, list) or not fks:
        return 0, []
    local_table = data.get("table_name") or os.path.splitext(os.path.basename(path))[0]

    changes: List[Tuple[str, str, int]] = []
    for pos, fk in enumerate(fks):
        if not isinstance(fk, dict):
            continue
        try:
            new_name = generate_fk_constraint_name(local_table, pos)
        except ValueError:
            continue
        old_name = fk.get("constraint_name", "")
        if old_name != new_name:
            changes.append((old_name, new_name, pos + 1))
            fk["constraint_name"] = new_name

    if changes and not dry_run:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False, sort_keys=False)
            f.write("\n")
    return len(changes), changes


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--workspace", default=DEFAULT_WORKSPACE,
                        help="Path to the workspace root (default: %(default)s)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Report changes without writing any file")
    args = parser.parse_args(argv)

    workspace = args.workspace
    if not os.path.isdir(workspace):
        raise SystemExit("Workspace not found: {}".format(workspace))

    files_touched = 0
    fks_renamed = 0
    for system_id, module_id, path in _iter_table_files(workspace):
        changed, changes = _process_file(path, args.dry_run)
        if not changed:
            continue
        files_touched += 1
        fks_renamed += changed
        for old, new, pos in changes:
            tag = "DRY-RUN" if args.dry_run else "RENAMED"
            print("[{}] {}/{}/{} :: {} -> {} (pos #{})".format(
                tag, system_id, module_id, os.path.basename(path), old, new, pos
            ))

    verb = "would rename" if args.dry_run else "renamed"
    print("{} {} FK(s) across {} file(s)".format(verb, fks_renamed, files_touched))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
