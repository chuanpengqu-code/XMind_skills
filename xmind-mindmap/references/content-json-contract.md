# content.json contract

The helper accepts a compact JSON specification and writes modern XMind `content.json`.

## Create specification

```json
{
  "title": "Project plan",
  "sheets": [
    {
      "id": "sheet-1",
      "title": "Project plan",
      "rootTopic": {
        "id": "root",
        "title": "Project plan",
        "notes": "Optional plain note",
        "labels": ["Q4"],
        "markers": ["priority-1"],
        "children": [
          {"id": "goal", "title": "Goal", "children": []}
        ]
      }
    }
  ]
}
```

`title` is required for every topic. `id` is optional for new maps but should be supplied when a later edit must target a specific node. If `sheets` is omitted, the top-level `title`, `children`, and optional `rootTopic` create one sheet. The output uses XMind's `children.attached` representation while the input specification can use a simple `children` array.

## Supported common properties

The script preserves `notes`, `labels`, `markers`, and `style` dictionaries/lists when present. Other topic or sheet properties are preserved during edit, but the tool does not interpret or synthesize layout-specific properties.

## Validation rules

- The workbook is a non-empty JSON array.
- Every sheet has `id` and `rootTopic`.
- Every topic has a unique `id` and a `title`.
- Children are arrays in the input specification and are validated recursively.
- ZIP member names may not be absolute or contain `..` path segments.
