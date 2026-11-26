# XMind Mindmap Codex Skill Design

## Goal
Create an installable Codex skill that converts natural-language requirements into editable `.xmind` files and applies natural-language edits to user-supplied `.xmind` files.

## Scope
- Support modern XMind Zen packages whose `content.json` is JSON, including multi-sheet workbooks.
- Generate a valid `.xmind` ZIP package using only Python standard-library modules.
- Inspect, edit, and validate workbook content without overwriting the input file.
- Preserve unsupported package members and unmodified sheet/node properties where practical.
- Provide a skill prompt that tells Codex how to infer a tree, ask only necessary clarification questions, and report output paths and change summaries.

## Non-goals
- Rendering a visual preview of the map.
- Editing binary attachments, images, or relationships beyond preserving them.
- Guaranteeing support for legacy XMind XML-only packages; detect and report them as unsupported rather than corrupting them.

## User-visible modes
1. Generate: create a workbook from a title and a nested JSON/tree model prepared by Codex.
2. Inspect: list sheets and a readable outline with stable node IDs.
3. Edit: rename, add, delete, move, or replace nodes using stable IDs or unique titles; copy all unchanged package members.
4. Validate: check ZIP integrity, required `content.json`, valid JSON, and node/sheet shape.

## Data model
Each node has `id`, `title`, optional `notes`, `labels`, `markers`, `children`, and optional `style` fields. Sheets have `id`, `title`, and `rootTopic`. The generator emits a topic tree rooted at the sheet title or an explicit central topic.

## Safety and quality
- Never overwrite source files by default; use an explicit output path.
- Reject path traversal in package members and malformed JSON.
- Use deterministic IDs only when supplied; otherwise generate UUIDs.
- Validate after every write and print a concise summary suitable for Codex to relay.
