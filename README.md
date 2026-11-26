# XMind Skills

A Codex skill for creating, inspecting, validating, and editing modern XMind workbooks.

## Contents

- `xmind-mindmap/` — installable Codex skill
- `docs/` — design and implementation notes

## Install locally

Copy `xmind-mindmap` to `%USERPROFILE%\.codex\skills\xmind-mindmap`, then restart or reload Codex skill discovery.

## Direct usage

```powershell
python xmind-mindmap\scripts\xmind_tool.py create --spec xmind-mindmap\examples\generate-project.json --output product-launch.xmind
python xmind-mindmap\scripts\xmind_tool.py validate product-launch.xmind
```

The generator creates the full modern XMind desktop package envelope, including `content.json`, `metadata.json`, `cache.json`, `content.xml`, a thumbnail, theme data, and a `file-entries` manifest.

## Tests

```powershell
python -m unittest discover -s xmind-mindmap\tests -p test_xmind_tool.py
```
