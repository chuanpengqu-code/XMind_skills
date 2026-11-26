---
name: xmind-mindmap
description: Use when the user asks Codex to create a mind map from natural-language requirements, export it as an editable .xmind file, inspect an uploaded .xmind workbook, or make requested structural edits while preserving the original.
---

# XMind Mindmap

将自然语言需求转换为可编辑的 XMind 思维导图，或在用户提供 `.xmind` 文件后按指令进行最小改动编辑。此技能适用于“帮我做一个思维导图”“把这份方案整理成 XMind”“修改我发来的 XMind”等请求。

## 核心原则

- 先把需求整理为结构化树，再写入文件；不要把长段落直接塞进一个节点。
- 用户没有要求时，不要擅自删除、重排或改写已有内容。
- 默认不覆盖源文件；输出到新的 `.xmind` 路径。
- 每次生成或编辑后都必须执行 `validate`，并向用户报告输出绝对路径、变更摘要和校验结果。
- 现代 XMind 文件是 ZIP 包，主数据位于 `content.json`。本技能的脚本只依赖 Python 标准库，并会生成新版 XMind 桌面端需要的元数据、主题、缩略图、缓存和 XML 兼容成员。

## 处理流程

### A. 从需求生成

1. 识别中心主题、一级分支和递进层级。将行动项、负责人、时间、风险、优先级等信息放入备注、标签或 markers；只有在用户表达清楚时才添加这些字段。
2. 如果需求有明显歧义，只问会改变结构的最少问题；若可以合理推断，直接采用常见结构并说明假设。
3. 在工作区创建一个临时 JSON 规格文件，格式参见 `references/content-json-contract.md`。节点应尽量给出稳定的有意义 `id`，便于后续编辑。
4. 执行：
   ```powershell
   python <skill-dir>\scripts\xmind_tool.py create --spec <spec.json> --output <output.xmind>
   python <skill-dir>\scripts\xmind_tool.py inspect <output.xmind>
   ```
5. 只把最终 `.xmind` 文件交付给用户；可同时给出一段简短的结构摘要。

### B. 编辑已有 XMind

1. 先对用户上传的文件运行 `inspect`，获取 sheet、节点标题和稳定 ID；不要凭标题猜测重复节点。
2. 将自然语言要求转换为 operations JSON，支持：`rename`、`add`、`delete`、`move`、`replace_children`。操作格式参见 `references/workflows.md`。
3. 默认将结果写到新文件，例如 `原文件名_edited.xmind`：
   ```powershell
   python <skill-dir>\scripts\xmind_tool.py edit <input.xmind> --operations <operations.json> --output <output.xmind>
   python <skill-dir>\scripts\xmind_tool.py validate <output.xmind>
   ```
4. 如果标题在多个节点中重复，必须改用节点 ID；不能擅自选择一个。
5. 编辑完成后说明：修改了哪些节点、源文件是否保留、输出文件在哪里。

### C. 不支持或失败时

- 如果 ZIP 中没有 `content.json`、JSON 无法解析、节点结构不完整或文件是旧版 XML-only 格式，停止写入并解释原因；不要把它当作空白地图重建。
- 如果需要修改图片、附件、关系文件或特殊布局，先保留这些 ZIP 成员；当前脚本只保证主题树和常见主题属性的结构编辑。
- 不要覆盖源文件，除非用户明确要求且明确给出相同输出路径。

## 命令速查

| 目的 | 命令 |
|---|---|
| 创建 | `python scripts/xmind_tool.py create --spec spec.json --output map.xmind` |
| 查看结构 | `python scripts/xmind_tool.py inspect map.xmind` |
| 编辑 | `python scripts/xmind_tool.py edit map.xmind --operations ops.json --output map_edited.xmind` |
| 校验 | `python scripts/xmind_tool.py validate map.xmind` |

技能目录中的 `README.md` 只用于安装和独立调用说明；当前工作流以本文件为准。
