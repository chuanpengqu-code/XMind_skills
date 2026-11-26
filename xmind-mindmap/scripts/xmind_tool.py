#!/usr/bin/env python3
"""Create, inspect, validate, and edit modern XMind workbooks.

The helper intentionally uses only Python's standard library. Modern XMind
workbooks are ZIP packages whose primary model is content.json.
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
import uuid
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple


class XMindError(Exception):
    """A user-correctable XMind input or operation error."""


def new_id(prefix: str = "id") -> str:
    return f"{prefix}-{uuid.uuid4().hex}"


def _children(topic: Dict[str, Any]) -> List[Dict[str, Any]]:
    raw = topic.get("children")
    if raw is None:
        return []
    if isinstance(raw, dict):
        attached = raw.get("attached", [])
        if not isinstance(attached, list):
            raise XMindError(f"节点 {topic.get('id', '<unknown>')} 的 children.attached 必须是数组")
        return attached
    if isinstance(raw, list):
        return raw
    raise XMindError(f"节点 {topic.get('id', '<unknown>')} 的 children 必须是对象或数组")


def _set_children(topic: Dict[str, Any], children: List[Dict[str, Any]]) -> None:
    raw = topic.get("children")
    if isinstance(raw, dict):
        raw["attached"] = children
    elif isinstance(raw, list):
        topic["children"] = children
    else:
        topic["children"] = {"attached": children}


def _topic_from_spec(spec: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(spec, dict):
        raise XMindError("每个节点必须是 JSON 对象")
    title = spec.get("title")
    if title is None:
        raise XMindError("每个节点必须包含 title")
    topic: Dict[str, Any] = copy.deepcopy(spec)
    topic["id"] = str(spec.get("id") or new_id("topic"))
    topic["class"] = spec.get("class", "topic")
    if isinstance(topic.get("notes"), str):
        topic["notes"] = {"plain": {"content": topic["notes"]}}
    raw_children = spec.get("children", [])
    if isinstance(raw_children, dict):
        raw_children = raw_children.get("attached", [])
    if not isinstance(raw_children, list):
        raise XMindError(f"节点 {title!r} 的 children 必须是数组")
    topic["children"] = {"attached": [_topic_from_spec(child) for child in raw_children]}
    return topic


def build_workbook(spec: Dict[str, Any]) -> List[Dict[str, Any]]:
    if not isinstance(spec, dict):
        raise XMindError("地图规格必须是 JSON 对象")
    sheets_spec = spec.get("sheets")
    if sheets_spec is None:
        root_spec = spec.get("rootTopic") or {"title": spec.get("title", "思维导图"), "children": spec.get("children", [])}
        sheets_spec = [{"title": spec.get("title", root_spec.get("title", "思维导图")), "rootTopic": root_spec}]
    if not isinstance(sheets_spec, list) or not sheets_spec:
        raise XMindError("sheets 必须是至少包含一个元素的数组")
    sheets: List[Dict[str, Any]] = []
    for sheet_spec in sheets_spec:
        if not isinstance(sheet_spec, dict):
            raise XMindError("每个 sheet 必须是 JSON 对象")
        root = sheet_spec.get("rootTopic")
        if root is None:
            root = {"title": sheet_spec.get("title", "思维导图"), "children": sheet_spec.get("children", [])}
        sheet = copy.deepcopy(sheet_spec)
        sheet["id"] = str(sheet_spec.get("id") or new_id("sheet"))
        sheet["class"] = sheet_spec.get("class", "sheet")
        sheet["title"] = str(sheet_spec.get("title") or root.get("title") or "思维导图")
        sheet["rootTopic"] = _topic_from_spec(root)
        sheet.pop("children", None)
        sheets.append(sheet)
    validate_content(sheets)
    return sheets


def validate_content(content: Any) -> None:
    if not isinstance(content, list) or not content:
        raise XMindError("content.json 必须是非空数组")
    seen_ids: set[str] = set()

    def visit(topic: Any, path: str) -> None:
        if not isinstance(topic, dict):
            raise XMindError(f"{path} 必须是对象")
        if not topic.get("id"):
            raise XMindError(f"{path} 缺少 id")
        if str(topic["id"]) in seen_ids:
            raise XMindError(f"发现重复节点 id: {topic['id']}")
        seen_ids.add(str(topic["id"]))
        if "title" not in topic:
            raise XMindError(f"{path} 缺少 title")
        children = _children(topic)
        for index, child in enumerate(children):
            visit(child, f"{path}.children[{index}]")

    for index, sheet in enumerate(content):
        if not isinstance(sheet, dict):
            raise XMindError(f"sheet[{index}] 必须是对象")
        if not sheet.get("id"):
            raise XMindError(f"sheet[{index}] 缺少 id")
        if "rootTopic" not in sheet:
            raise XMindError(f"sheet[{index}] 缺少 rootTopic")
        visit(sheet["rootTopic"], f"sheet[{index}].rootTopic")


def _safe_member(name: str) -> None:
    path = Path(name)
    if path.is_absolute() or ".." in path.parts:
        raise XMindError(f"拒绝不安全的 ZIP 成员路径: {name}")


def read_package(path: Path) -> Tuple[List[Dict[str, Any]], Dict[str, bytes]]:
    try:
        with zipfile.ZipFile(path, "r") as archive:
            names = archive.namelist()
            if "content.json" not in names:
                raise XMindError("XMind 包缺少 content.json；当前工具只支持现代 XMind Zen 包")
            members: Dict[str, bytes] = {}
            for name in names:
                _safe_member(name)
                if name in members:
                    raise XMindError(f"ZIP 包包含重复成员: {name}")
                members[name] = archive.read(name)
    except zipfile.BadZipFile as exc:
        raise XMindError(f"不是有效的 ZIP/XMind 文件: {path}") from exc
    try:
        content = json.loads(members["content.json"].decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise XMindError(f"content.json 不是有效的 UTF-8 JSON: {exc}") from exc
    validate_content(content)
    return content, members


def _default_theme() -> Dict[str, Any]:
    theme_path = Path(__file__).resolve().parents[1] / "templates" / "default-theme.json"
    try:
        return json.loads(theme_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        # Keep a small fallback so the helper remains usable if the optional
        # template resource is missing.
        return {"map": {"id": new_id("theme-map"), "properties": {}}}


def _ensure_modern_envelope(content: List[Dict[str, Any]]) -> None:
    for sheet in content:
        sheet.setdefault("revisionId", str(uuid.uuid4()))
        sheet.setdefault("class", "sheet")
        sheet.setdefault("relationships", [])
        sheet.setdefault("topicOverlapping", "overlap")
        sheet.setdefault("floatingTopicAutoColor", "auto")
        sheet.setdefault("relationshipAutoColor", "auto")
        sheet.setdefault("arrangeableLayerOrder", [])
        sheet.setdefault("zones", [])
        sheet.setdefault("extensions", [])
        sheet.setdefault("theme", _default_theme())
        root = sheet["rootTopic"]
        root.setdefault("structureClass", "org.xmind.ui.logic.right")
        root.setdefault("summaries", [])


def _legacy_content_xml(content: List[Dict[str, Any]]) -> bytes:
    namespace = "urn:xmind:xmap:xmlns:content:2.0"
    ET.register_namespace("", namespace)
    root_xml = ET.Element(f"{{{namespace}}}xmap-content", {"version": "2.0"})

    def add_topic(parent: ET.Element, topic: Dict[str, Any]) -> None:
        topic_xml = ET.SubElement(
            parent,
            f"{{{namespace}}}topic",
            {
                "id": str(topic["id"]),
                "structure-class": str(topic.get("structureClass", "org.xmind.ui.logic.right")),
            },
        )
        ET.SubElement(topic_xml, f"{{{namespace}}}title").text = str(topic.get("title", ""))
        children = _children(topic)
        if children:
            children_xml = ET.SubElement(topic_xml, f"{{{namespace}}}children")
            topics_xml = ET.SubElement(children_xml, f"{{{namespace}}}topics", {"type": "attached"})
            for child in children:
                add_topic(topics_xml, child)

    for sheet in content:
        sheet_xml = ET.SubElement(root_xml, f"{{{namespace}}}sheet", {"id": str(sheet["id"])})
        add_topic(sheet_xml, sheet["rootTopic"])
        ET.SubElement(sheet_xml, f"{{{namespace}}}title").text = str(sheet.get("title", ""))
    return ET.tostring(root_xml, encoding="utf-8", xml_declaration=True)


def write_package(path: Path, content: List[Dict[str, Any]], members: Optional[Dict[str, bytes]] = None) -> None:
    validate_content(content)
    _ensure_modern_envelope(content)
    path.parent.mkdir(parents=True, exist_ok=True)
    output_members = dict(members or {})
    output_members["content.json"] = json.dumps(content, ensure_ascii=False, indent=2).encode("utf-8")
    metadata = {"dataStructureVersion": "3", "layoutEngineVersion": "5", "creator": {"name": "XMind", "version": "26.05.01107"}}
    if "metadata.json" in output_members:
        try:
            existing_metadata = json.loads(output_members["metadata.json"].decode("utf-8"))
            if isinstance(existing_metadata, dict):
                metadata.update(existing_metadata)
        except (UnicodeDecodeError, json.JSONDecodeError):
            pass
    output_members["metadata.json"] = json.dumps(metadata, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    output_members.setdefault("cache.json", b"{}")
    thumbnail_path = Path(__file__).resolve().parents[1] / "templates" / "thumbnail.png"
    if "Thumbnails/thumbnail.png" not in output_members and thumbnail_path.exists():
        output_members["Thumbnails/thumbnail.png"] = thumbnail_path.read_bytes()
    output_members["content.xml"] = _legacy_content_xml(content)
    # XMind expects the hyphenated manifest key and enumerates the modern core
    # members (content, metadata, cache and thumbnail).
    entries = {
        name: {}
        for name in output_members
        if name != "manifest.json" and name != "content.xml" and not name.endswith("/")
    }
    output_members["manifest.json"] = json.dumps(
        {"file-entries": entries}, ensure_ascii=False, separators=(",", ":")
    ).encode("utf-8")
    # Store entries without compression for maximum compatibility with XMind
    # desktop versions and other ZIP-based readers.
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, data in output_members.items():
            _safe_member(name)
            archive.writestr(name, data)
    # Re-open immediately so every write is checked before being reported as successful.
    read_package(path)


def write_workbook(path: Path, workbook: List[Dict[str, Any]]) -> None:
    write_package(path, workbook)


def read_workbook(path: Path) -> List[Dict[str, Any]]:
    return read_package(path)[0]


def validate_workbook(path: Path) -> None:
    read_package(path)


def _outline_topic(topic: Dict[str, Any]) -> Dict[str, Any]:
    result: Dict[str, Any] = {"id": topic["id"], "title": topic.get("title", "")}
    for key in ("notes", "labels", "markers", "style"):
        if key in topic:
            result[key] = copy.deepcopy(topic[key])
    result["children"] = [_outline_topic(child) for child in _children(topic)]
    return result


def outline_workbook(workbook: List[Dict[str, Any]]) -> Dict[str, Any]:
    return {"sheets": [{"id": sheet["id"], "title": sheet.get("title", ""), "rootTopic": _outline_topic(sheet["rootTopic"])} for sheet in workbook]}


def _iter_nodes(workbook: List[Dict[str, Any]]) -> Iterable[Tuple[Dict[str, Any], Optional[Dict[str, Any]], Optional[List[Dict[str, Any]]], Optional[int], Dict[str, Any]]]:
    def walk(topic: Dict[str, Any], parent: Optional[Dict[str, Any]], siblings: Optional[List[Dict[str, Any]]], index: Optional[int], sheet: Dict[str, Any]):
        yield topic, parent, siblings, index, sheet
        children = _children(topic)
        for child_index, child in enumerate(children):
            yield from walk(child, topic, children, child_index, sheet)
    for sheet in workbook:
        yield from walk(sheet["rootTopic"], None, None, None, sheet)


def _resolve_target(workbook: List[Dict[str, Any]], target: Any) -> Tuple[Dict[str, Any], Optional[Dict[str, Any]], Optional[List[Dict[str, Any]]], Optional[int], Dict[str, Any]]:
    text = str(target)
    by_id = [item for item in _iter_nodes(workbook) if str(item[0].get("id")) == text]
    if len(by_id) == 1:
        return by_id[0]
    if len(by_id) > 1:
        raise XMindError(f"节点 id 不唯一: {target}")
    by_title = [item for item in _iter_nodes(workbook) if str(item[0].get("title")) == text]
    if not by_title:
        raise XMindError(f"找不到目标节点: {target}")
    if len(by_title) > 1:
        ids = ", ".join(str(item[0].get("id")) for item in by_title)
        raise XMindError(f"标题 {target!r} 对应多个节点，请改用 id（候选: {ids}）")
    return by_title[0]


def _make_node(node: Dict[str, Any]) -> Dict[str, Any]:
    return _topic_from_spec(node)


def apply_operations(workbook: List[Dict[str, Any]], operations: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[str]]:
    if not isinstance(operations, list):
        raise XMindError("operations 必须是数组")
    changes: List[str] = []
    for operation in operations:
        if not isinstance(operation, dict):
            raise XMindError("每个 operation 必须是对象")
        op = operation.get("op")
        if op == "rename":
            node, *_ = _resolve_target(workbook, operation.get("target"))
            if "title" not in operation:
                raise XMindError("rename 操作缺少 title")
            old = node.get("title", "")
            node["title"] = str(operation["title"])
            changes.append(f"重命名 {old!r} -> {node['title']!r}")
        elif op == "add":
            parent_key = operation.get("parent")
            parent, *_ = _resolve_target(workbook, parent_key)
            node = _make_node(operation.get("node") or {})
            children = _children(parent)
            index = operation.get("index")
            if index is None:
                children.append(node)
            else:
                if not isinstance(index, int) or index < 0 or index > len(children):
                    raise XMindError("add.index 必须是有效的非负整数")
                children.insert(index, node)
            _set_children(parent, children)
            changes.append(f"在 {parent.get('title', parent_key)!r} 下新增 {node['title']!r}")
        elif op == "delete":
            node, parent, siblings, index, _ = _resolve_target(workbook, operation.get("target"))
            if parent is None or siblings is None or index is None:
                raise XMindError("不能删除 sheet 的根主题")
            siblings.pop(index)
            changes.append(f"删除 {node.get('title', '')!r}")
        elif op == "move":
            node, parent, siblings, index, _ = _resolve_target(workbook, operation.get("target"))
            if parent is None or siblings is None or index is None:
                raise XMindError("不能移动 sheet 的根主题")
            destination, *_ = _resolve_target(workbook, operation.get("parent"))
            if destination is node:
                raise XMindError("不能把节点移动到自身下面")
            descendant_ids = {str(item[0].get("id")) for item in _iter_subtree(node)}
            if str(destination.get("id")) in descendant_ids:
                raise XMindError("不能把节点移动到自己的后代下面")
            siblings.pop(index)
            dest_children = _children(destination)
            dest_index = operation.get("index")
            if dest_index is None:
                dest_children.append(node)
            else:
                if not isinstance(dest_index, int) or dest_index < 0 or dest_index > len(dest_children):
                    raise XMindError("move.index 必须是有效的非负整数")
                dest_children.insert(dest_index, node)
            _set_children(parent, siblings)
            _set_children(destination, dest_children)
            changes.append(f"移动 {node.get('title', '')!r} -> {destination.get('title', '')!r}")
        elif op == "replace_children":
            node, *_ = _resolve_target(workbook, operation.get("target"))
            raw = operation.get("children")
            if not isinstance(raw, list):
                raise XMindError("replace_children.children 必须是数组")
            new_children = [_make_node(child) for child in raw]
            _set_children(node, new_children)
            changes.append(f"替换 {node.get('title', '')!r} 的子主题（{len(new_children)} 个）")
        else:
            raise XMindError(f"不支持的操作: {op!r}")
        validate_content(workbook)
    return workbook, changes


def _iter_subtree(topic: Dict[str, Any]) -> Iterable[Tuple[Dict[str, Any], Optional[Dict[str, Any]], Optional[List[Dict[str, Any]]], Optional[int], Dict[str, Any]]]:
    dummy_sheet = {"id": "", "title": "", "rootTopic": topic}
    yield from _iter_nodes([dummy_sheet])


def cmd_create(args: argparse.Namespace) -> int:
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    workbook = build_workbook(spec)
    write_workbook(Path(args.output), workbook)
    print(json.dumps({"output": str(Path(args.output).resolve()), "sheets": len(workbook), "status": "validated"}, ensure_ascii=False))
    return 0


def cmd_inspect(args: argparse.Namespace) -> int:
    workbook = read_workbook(Path(args.input))
    print(json.dumps(outline_workbook(workbook), ensure_ascii=False, indent=2))
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    validate_workbook(Path(args.input))
    print(json.dumps({"input": str(Path(args.input).resolve()), "status": "valid"}, ensure_ascii=False))
    return 0


def cmd_edit(args: argparse.Namespace) -> int:
    source = Path(args.input)
    workbook, members = read_package(source)
    operations = json.loads(Path(args.operations).read_text(encoding="utf-8"))
    workbook, changes = apply_operations(workbook, operations)
    write_package(Path(args.output), workbook, members)
    print(json.dumps({"output": str(Path(args.output).resolve()), "status": "validated", "changes": changes}, ensure_ascii=False))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Create and edit modern XMind workbooks")
    sub = parser.add_subparsers(dest="command", required=True)
    create = sub.add_parser("create", help="create an XMind package from JSON")
    create.add_argument("--spec", required=True)
    create.add_argument("--output", required=True)
    create.set_defaults(func=cmd_create)
    inspect = sub.add_parser("inspect", help="print a readable JSON outline")
    inspect.add_argument("input")
    inspect.set_defaults(func=cmd_inspect)
    validate = sub.add_parser("validate", help="validate an XMind package")
    validate.add_argument("input")
    validate.set_defaults(func=cmd_validate)
    edit = sub.add_parser("edit", help="apply JSON operations to an XMind package")
    edit.add_argument("input")
    edit.add_argument("--operations", required=True)
    edit.add_argument("--output", required=True)
    edit.set_defaults(func=cmd_edit)
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    try:
        args = build_parser().parse_args(argv)
        return args.func(args)
    except (XMindError, OSError, json.JSONDecodeError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())



