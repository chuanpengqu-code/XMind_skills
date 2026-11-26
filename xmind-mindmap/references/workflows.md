# Workflows and operations

## Operation format

`edit` accepts a JSON array. Each operation is applied in order and the workbook is validated after each operation.

```json
[
  {"op": "rename", "target": "goal", "title": "Goals and scope"},
  {"op": "add", "parent": "plan", "node": {"id": "milestone", "title": "Milestone", "children": []}, "index": 0},
  {"op": "move", "target": "risk", "parent": "plan", "index": 1},
  {"op": "delete", "target": "obsolete"},
  {"op": "replace_children", "target": "plan", "children": [{"title": "Phase 1"}]}
]
```

`target` and `parent` resolve by ID first, then by exact title. An exact title that matches more than one node is an error; use `inspect` and choose an ID. A sheet root cannot be deleted or moved. A node cannot be moved below itself or one of its descendants.

## Recommended conversation behavior

- For a new map, summarize the inferred tree before generating only if the request is complex; otherwise generate directly.
- For an edit, say which sheet/node IDs will change before writing when the request could affect multiple nodes.
- Prefer a new output file named with `_edited` or a timestamp-like suffix. Never silently replace the original.
- If the user asks to “delete all” or “reorganize everything,” confirm the intended scope unless the uploaded map is clearly disposable.
- After editing, relay the script's `changes` array and the validation status.

## Compatibility boundary

A valid XMind ZIP may contain images, attachments, and other package members. The edit command copies those members unchanged and replaces only `content.json`. Legacy XML-only packages are detected as unsupported because they do not contain `content.json`.
