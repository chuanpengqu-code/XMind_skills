# XMind Codex Skill Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Build an installable Codex skill that creates and edits modern `.xmind` workbooks from natural-language requests.

**Architecture:** A concise `SKILL.md` routes requests into generate/inspect/edit/validate modes. A standalone Python standard-library script owns ZIP/JSON I/O, tree traversal, node edits, deterministic validation, and test fixtures. Supporting references document the JSON contract and user-facing prompting rules.

**Tech Stack:** Markdown skill instructions, Python 3.9+ standard library (`argparse`, `json`, `zipfile`, `uuid`, `tempfile`, `pathlib`), pytest-free `unittest` tests.

**Spec:** `docs/superpowers/specs/2026-11-25-xmind-codex-skill-design.md`

## Global Constraints

- Skill folder name uses lowercase letters, digits, and hyphens only.
- Generated workbooks are modern XMind Zen ZIP packages with `content.json`.
- Input files are never overwritten unless the caller explicitly chooses the same output path.
- No third-party runtime dependency is required by the helper script.
- Every write is followed by structural validation.

---

### Task 1: Scaffold the skill package

**Files:**
- Create: `xmind-mindmap/SKILL.md`
- Create: `xmind-mindmap/agents/openai.yaml`
- Create: `xmind-mindmap/references/content-json-contract.md`
- Create: `xmind-mindmap/references/workflows.md`
- Create: `xmind-mindmap/scripts/xmind_tool.py`
- Create: `xmind-mindmap/tests/test_xmind_tool.py`

**Interfaces:**
- `scripts/xmind_tool.py` exposes CLI subcommands `create`, `inspect`, `edit`, and `validate`.
- `create` consumes a JSON tree file and writes an `.xmind` file.
- `inspect` prints JSON containing sheets and a readable outline.
- `edit` consumes an input workbook plus JSON operations and writes a new workbook.
- `validate` exits 0 for a valid workbook and non-zero with a clear diagnostic otherwise.

- [x] **Step 1: Write failing tests for create, inspect, and validation**

```python
class XMindToolTests(unittest.TestCase):
    def test_create_writes_valid_content_json_package(self): ...
    def test_inspect_returns_stable_outline_with_ids(self): ...
    def test_validate_rejects_package_without_content_json(self): ...
```

- [x] **Step 2: Run the focused tests and confirm they fail for missing implementation**

Run: `python -m unittest discover -s xmind-mindmap/tests -v`
Expected: FAIL because `scripts/xmind_tool.py` does not yet implement the CLI/helpers.

- [x] **Step 3: Implement package primitives and the create/inspect/validate commands**

Implement `write_workbook(path, workbook)`, `read_workbook(path)`, `validate_workbook(path)`, `build_workbook(spec)`, and `outline_workbook(workbook)`. Use `zipfile.ZipFile` with `content.json` and a minimal `metadata.json`; copy no external files for newly generated packages.

- [x] **Step 4: Run tests and confirm the focused tests pass**

Run: `python -m unittest discover -s xmind-mindmap/tests -v`
Expected: PASS for create, inspect, and validation tests.

- [x] **Step 5: Add the skill routing instructions and references**

`SKILL.md` must instruct Codex to first decide generate versus edit, prepare a structured tree, invoke the helper script, preserve input files, and report the output path plus validation result. References must document the exact JSON fields and edit operation format.

- [x] **Step 6: Run the skill validator**

Run: `python C:\Users\Administrator\.codex\skills\.system\skill-creator\scripts\quick_validate.py xmind-mindmap`
Expected: validation succeeds with no scaffold placeholders.

### Task 2: Add editing operations and safety checks

**Files:**
- Modify: `xmind-mindmap/scripts/xmind_tool.py`
- Modify: `xmind-mindmap/tests/test_xmind_tool.py`
- Modify: `xmind-mindmap/references/workflows.md`

**Interfaces:**
- `apply_operations(workbook, operations)` returns `(workbook, changes)`.
- Supported operations: `rename`, `add`, `delete`, `move`, `replace_children`.
- A target may be a node ID or a unique exact title; ambiguous titles must fail with a diagnostic.

- [x] **Step 1: Add failing edit tests**

```python
class EditTests(unittest.TestCase):
    def test_edit_can_rename_add_move_and_delete_nodes(self): ...
    def test_edit_rejects_ambiguous_title_target(self): ...
    def test_edit_preserves_non_content_package_members(self): ...
```

- [x] **Step 2: Run the edit tests and confirm the expected failures**

Run: `python -m unittest discover -s xmind-mindmap/tests -v`
Expected: FAIL because `apply_operations` and edit CLI behavior are absent.

- [x] **Step 3: Implement operation resolution and tree mutation**

Resolve IDs first, then exact titles. Maintain parent links during traversal, reject deleting a sheet root, reject moving a node under itself or one of its descendants, and preserve all other ZIP members when writing the output.

- [x] **Step 4: Run the edit tests and confirm they pass**

Run: `python -m unittest discover -s xmind-mindmap/tests -v`
Expected: PASS.

### Task 3: Add fixtures, packaging docs, and end-to-end verification

**Files:**
- Create: `xmind-mindmap/examples/generate-project.json`
- Create: `xmind-mindmap/README.md`
- Modify: `xmind-mindmap/SKILL.md`
- Modify: `xmind-mindmap/tests/test_xmind_tool.py`

**Interfaces:**
- Example JSON is accepted directly by `create`.
- README documents installation into `%USERPROFILE%\\.codex\\skills\\xmind-mindmap` and direct CLI use.

- [x] **Step 1: Add failing round-trip test for generated example**

```python
class RoundTripTests(unittest.TestCase):
    def test_example_round_trips_through_create_inspect_and_edit(self): ...
```

- [x] **Step 2: Run the new test and verify it fails before fixture/docs integration**

Run: `python -m unittest discover -s xmind-mindmap/tests -v`
Expected: FAIL until the example fixture and end-to-end command path are present.

- [x] **Step 3: Add example and installation documentation**

Document that users can copy the whole skill directory into `%USERPROFILE%\\.codex\\skills\\xmind-mindmap` and restart/reload Codex skill discovery. Include examples for creating a map and editing an uploaded map.

- [x] **Step 4: Run all tests and validator**

Run: `python -m unittest discover -s xmind-mindmap/tests -v`
Run: `python C:\Users\Administrator\.codex\skills\.system\skill-creator\scripts\quick_validate.py xmind-mindmap`
Expected: all tests pass and validator succeeds.

- [x] **Step 5: Perform a manual ZIP/XML/JSON smoke check**

Run the example create command, then open the resulting ZIP with Python `zipfile`, parse `content.json`, inspect the outline, edit it to a second output, and validate the second output. Confirm the source remains byte-for-byte unchanged.

