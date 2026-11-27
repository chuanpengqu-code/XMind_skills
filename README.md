# XMind_skills

一个面向 Codex 的中文 XMind 思维导图技能，用于把自然语言需求整理成结构化的 `.xmind` 文件，也支持读取、检查和编辑已有的现代 XMind 工作簿。

本项目重点解决两个问题：

1. 将长段落、方案或清单转换为清晰的思维导图树结构。
2. 生成能够被新版 XMind 桌面端正常识别和打开的完整 `.xmind` 文件包，而不是只生成一个通过简单 JSON 校验、但无法被 XMind 打开的 ZIP 文件。

## 功能概览

- 从 JSON 规格创建可编辑的 XMind 思维导图
- 支持中心主题、一级分支和多级子主题
- 支持稳定节点 ID，便于后续精确编辑
- 支持节点备注、标签、标记和常见主题属性
- 查看 XMind 文件的工作簿、Sheet、节点标题和节点 ID
- 校验 XMind ZIP 包、`content.json` 和节点结构
- 重命名节点
- 新增节点
- 删除节点
- 移动节点
- 批量替换节点的子主题
- 编辑时保留原文件，不默认覆盖源文件
- 生成新版 XMind 桌面端所需的完整文件包结构
- 全部实现只依赖 Python 标准库，不需要额外安装第三方 Python 包

## 目录结构

```text
XMind_skills/
├─ README.md                         # 项目说明
├─ docs/                             # 设计和实现记录
└─ xmind-mindmap/                    # 可安装的 Codex 技能
   ├─ SKILL.md                       # 技能使用说明
   ├─ README.md                      # 技能目录说明
   ├─ agents/openai.yaml             # Codex 技能元数据
   ├─ examples/                      # 示例规格文件
   ├─ references/                    # 数据契约和编辑工作流说明
   ├─ scripts/xmind_tool.py          # 创建、检查、校验和编辑脚本
   ├─ templates/                     # XMind 主题和缩略图模板
   └─ tests/                         # 自动化测试
```

## 安装到本地 Codex

将 `xmind-mindmap` 整个目录复制到 Codex 的技能目录：

```text
%USERPROFILE%\.codex\skills\xmind-mindmap
```

在当前 Windows 环境中，对应路径通常是：

```text
C:\Users\Administrator\.codex\skills\xmind-mindmap
```

PowerShell 示例：

```powershell
Copy-Item -Path .\xmind-mindmap -Destination "$env:USERPROFILE\.codex\skills\xmind-mindmap" -Recurse -Force
```

复制完成后，建议重启 Codex，或重新加载技能发现，使新的 `SKILL.md` 和脚本生效。

## 在 Codex 中使用

安装后，可以直接用自然语言提出需求，例如：

```text
把这份产品发布方案整理成 XMind 思维导图，一级分支包括目标、用户画像、功能规划、执行计划和风险。
```

也可以上传已有的 `.xmind` 文件并提出结构化编辑要求：

```text
把“执行计划”改名为“上线执行”，在它下面增加“复盘”，并把“风险”移动到最后。
```

技能的默认工作方式是：

1. 识别中心主题和层级结构。
2. 将自然语言内容转换为结构化节点树。
3. 为节点生成稳定、可追踪的 ID。
4. 生成新的 `.xmind` 文件，不覆盖原文件。
5. 执行 `inspect` 或 `validate` 检查输出。
6. 返回输出文件的绝对路径、结构摘要和校验结果。

## 直接调用脚本

脚本位置：

```text
xmind-mindmap/scripts/xmind_tool.py
```

### 1. 创建 XMind 文件

使用示例规格文件创建思维导图：

```powershell
python xmind-mindmap\scripts\xmind_tool.py create `
  --spec xmind-mindmap\examples\generate-project.json `
  --output product-launch.xmind
```

也可以使用自己的规格文件：

```powershell
python xmind-mindmap\scripts\xmind_tool.py create `
  --spec my-map.json `
  --output my-map.xmind
```

创建成功后，脚本会输出类似结果：

```json
{
  "output": "...\\my-map.xmind",
  "sheets": 1,
  "status": "validated"
}
```

### 2. 查看 XMind 结构

```powershell
python xmind-mindmap\scripts\xmind_tool.py inspect my-map.xmind
```

`inspect` 会输出 Sheet、根主题、节点 ID、节点标题、备注、标签和子节点结构，适合在编辑前确认目标节点的稳定 ID。

### 3. 校验 XMind 文件

```powershell
python xmind-mindmap\scripts\xmind_tool.py validate my-map.xmind
```

校验包括：

- 文件是否为有效 ZIP 包
- 是否包含 `content.json`
- `content.json` 是否为有效 UTF-8 JSON
- 是否为非空工作簿数组
- Sheet 是否包含 `id` 和 `rootTopic`
- 每个节点是否包含唯一 ID 和标题
- 子节点结构是否有效

### 4. 编辑已有 XMind 文件

准备操作文件 `operations.json`：

```json
[
  {
    "op": "rename",
    "target": "project-plan",
    "title": "上线执行"
  },
  {
    "op": "add",
    "parent": "project-plan",
    "node": {
      "id": "review",
      "title": "复盘",
      "children": []
    }
  },
  {
    "op": "move",
    "target": "risk",
    "parent": "project-plan"
  }
]
```

执行编辑：

```powershell
python xmind-mindmap\scripts\xmind_tool.py edit `
  source.xmind `
  --operations operations.json `
  --output source_edited.xmind
```

编辑操作支持：

| 操作 | 作用 | 主要字段 |
|---|---|---|
| `rename` | 修改节点标题 | `target`、`title` |
| `add` | 新增子节点 | `parent`、`node` |
| `delete` | 删除节点 | `target` |
| `move` | 移动节点 | `target`、`parent`、可选 `index` |
| `replace_children` | 替换全部子节点 | `target`、`children` |

如果同名节点不止一个，必须使用节点 ID，不能只使用标题，否则脚本会拒绝选择一个不确定的目标。

## JSON 规格格式

最小规格示例：

```json
{
  "title": "项目规划",
  "sheets": [
    {
      "id": "sheet-project",
      "title": "项目规划",
      "rootTopic": {
        "id": "root-project",
        "title": "项目规划",
        "notes": "项目总体规划和执行路径",
        "labels": ["项目", "规划"],
        "children": [
          {
            "id": "goal",
            "title": "项目目标",
            "children": [
              {
                "id": "goal-1",
                "title": "明确交付范围"
              }
            ]
          },
          {
            "id": "plan",
            "title": "实施计划",
            "children": []
          }
        ]
      }
    }
  ]
}
```

常用字段：

- `title`：节点或 Sheet 标题，必填
- `id`：节点稳定 ID，建议显式提供
- `children`：子节点数组
- `notes`：节点备注，可以使用普通字符串
- `labels`：节点标签数组
- `markers`：节点标记数组
- `style`：常见主题样式属性
- `sheets`：多 Sheet 工作簿数组

## 生成的 XMind 包结构

现代 XMind 文件本质上是一个 ZIP 包。本技能会生成并维护以下成员：

```text
content.json                  # 主要工作簿和节点数据
metadata.json                 # 数据结构和布局引擎版本信息
cache.json                    # XMind 缓存占位文件
content.xml                   # XML 兼容内容
Thumbnails/thumbnail.png     # 缩略图
manifest.json                 # file-entries 文件清单
```

其中 `content.json` 是主要数据来源。为了兼容新版 XMind 桌面端，脚本还会补齐：

- Sheet 的 `revisionId`
- Sheet 的主题对象 `theme`
- Sheet 的布局和自动配色字段
- 根节点的 `structureClass`
- `dataStructureVersion: 3`
- `layoutEngineVersion: 5`
- 正确的 `file-entries` 清单
- 不压缩存储的 ZIP 成员

## 测试

在项目根目录运行：

```powershell
python -m unittest discover `
  -s xmind-mindmap\tests `
  -p test_xmind_tool.py
```

当前测试覆盖：

- 创建 XMind 包
- 检查稳定节点 ID
- 校验非法包
- 校验现代 XMind 桌面端包结构
- 重命名节点
- 新增节点
- 删除节点
- 移动节点
- 拒绝含糊的同名节点操作
- 保留原 ZIP 包中的其它成员
- 创建、检查、编辑的往返流程

## 兼容性验证

本项目曾使用本机安装的 XMind 桌面端进行实际打开验证。生成的文件能够显示思维导图内容，并正确识别节点树。

如果 XMind 仍然提示“无法打开文件”，建议依次检查：

1. 是否使用了最新生成的文件，而不是旧版本文件。
2. 文件扩展名是否为 `.xmind`。
3. 文件是否在下载或传输过程中被改名或损坏。
4. 是否运行了项目中的 `validate` 命令。
5. 是否使用了已更新的本地技能脚本。

## 已知边界

- 当前脚本主要保证主题树和常见主题属性的读写。
- 不负责解释或重建复杂的图片、附件、关系线、边界、概要、自由主题和高级布局。
- 编辑已有文件时会尽量保留其它 ZIP 成员，但不会完整理解所有 XMind 专有扩展。
- 旧版 XML-only XMind 文件不作为空白地图处理；如果缺少 `content.json`，脚本会直接报错。
- 默认不覆盖原始 XMind 文件，编辑结果应写入新的输出路径。
- 节点 ID 在同一个工作簿内必须唯一。

## 故障排查

### 报错：缺少 `content.json`

说明输入文件不是当前脚本支持的现代 XMind 包，或者文件已经损坏。请不要把它当作空白地图重建。

### 报错：发现重复节点 ID

请为每个节点设置唯一的 `id`，或者删除规格中重复的 ID。

### 报错：多个节点匹配目标标题

请在操作文件中使用稳定节点 ID，而不是重复的节点标题。

### XMind 提示文件损坏

请使用最新版本脚本重新生成，并确认包中至少包含：

```text
content.json
metadata.json
cache.json
content.xml
Thumbnails/thumbnail.png
manifest.json
```

## 许可证

当前仓库未单独声明开源许可证。如需对外分发或在团队中复用，建议根据实际使用场景补充 LICENSE 文件。
