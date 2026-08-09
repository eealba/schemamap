## 1. Spec update

- [x] 1.1 Verify that the `## MODIFIED Requirements` block in `openspec/changes/relax-case-and-plural-rules/specs/identifier-strategy/spec.md` matches the relaxed behaviour of `core/validation.py` (case-agnostic, plural-agnostic, no word-count enforcement, no naming-convention enforcement).

## 2. Implementation verification

- [x] 2.1 Confirm `core/validation.py::validate_table_rules` no longer references `_NAME_RE`, `_CATALOG_PREFIXES`, `_is_catalog_name`, `_strip_catalog_prefix`, `_word_count`, or any of the four removed rule paths (case regex, plural/singular, word-count, naming convention).
- [x] 2.2 Confirm `tests/fixtures/adr002/` uses lowercase + snake_case + English names and that the fixtures load and validate cleanly.
- [x] 2.3 Confirm `tests/test_adr002_alignment.py` exercises the relaxed behaviour (lowercase names load, save round-trip works, no case-related rejection).

## 3. Versioning and docs

- [x] 3.1 Bump `__version__` in `core/__init__.py` from `0.8.0` to `0.9.0` (MINOR — behaviour change but additive, more permissive).
- [x] 3.2 Add a top-level `## [0.9.0] - YYYY-MM-DD` entry in `CHANGELOG.md` under **Changed** explaining that SchemaMap is now case-agnostic and plural-agnostic, and that case / plural / word-count / naming-convention rules are now workspace concerns.
- [x] 3.3 Update `ARCHITECTURE.md` §4.2 to remove the "English and ASCII" enforcement note and replace it with a pointer to the workspace's own convention document.

## 4. Archive

- [x] 4.1 Run `openspec archive relax-case-and-plural-rules --yes` to apply the delta to `openspec/specs/identifier-strategy/spec.md` and move the change artifacts to `openspec/changes/archive/`.
- [x] 4.2 Commit the implementation + spec update + archive as a single PR.
