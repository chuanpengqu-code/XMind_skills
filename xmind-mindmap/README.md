# XMind Mindmap Codex Skill

这个技能把自然语言需求生成可编辑的 `.xmind` 思维导图，也可以读取用户提供的现代 XMind 文件并执行结构化编辑。

## 安装到 Codex

将整个 `xmind-mindmap` 文件夹复制到：

```text
%USERPROFILE%\.codex\skills\xmind-mindmap
```

复制后重新加载 Codex 的技能发现（通常重启 Codex 最稳妥）。技能不需要安装第三方 Python 包，要求 Python 3.9 或更高版本。

## 使用示例

向 Codex 说：

> 把这份产品发布方案整理成 XMind 思维导图，一级分支包括调研、执行计划、风险，并给我一个可下载的 xmind 文件。

或者上传一个 `.xmind` 文件并说：

> 把“执行计划”改名为“上线执行”，在它下面新增“复盘”，并把“风险”移动到最后。

技能会先检查结构，再输出新的 `.xmind` 文件，不默认覆盖原文件。

## 直接调用脚本

```powershell
python scripts\xmind_tool.py create --spec examples\generate-project.json --output product-launch.xmind
python scripts\xmind_tool.py inspect product-launch.xmind
python scripts\xmind_tool.py validate product-launch.xmind
```

编辑示例：

```json
[
  {"op": "rename", "target": "project-plan", "title": "上线执行"},
  {"op": "add", "parent": "project-plan", "node": {"id": "review", "title": "复盘", "children": []}}
]
```

```powershell
python scripts\xmind_tool.py edit product-launch.xmind --operations operations.json --output product-launch_edited.xmind
```

## 设计来源与边界

本技能综合了两个参考仓库的方向：以技能说明驱动自然语言到思维导图的流程，以及用脚本读写 XMind 包并提供创建/查看/编辑命令。实现聚焦现代 XMind Zen 的 `content.json`，并生成新版 XMind 桌面端可识别的完整包结构（`metadata.json`、`cache.json`、`content.xml`、缩略图、主题和 `file-entries` 清单）；编辑时会保留其它 ZIP 成员，但不解释复杂布局、图片或旧版 XML-only 文件。
