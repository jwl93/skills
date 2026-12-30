# jwl93 技能库

自维护的 AI Agent 技能库（[Tern 技能市场](https://github.com/jwl93/tern-related/tree/main/plugins/skill-market) 的默认数据源）。目前收录：

- 飞书官方 [`larksuite/cli`](https://github.com/larksuite/cli) 的 25 个 Agent Skills（`lark-*`）
- Obsidian 官方 [`obsidianmd/obsidian-skills`](https://github.com/obsidianmd/obsidian-skills) 的 7 个技能：`obsidian-markdown`、`obsidian-cli`、`obsidian-bases`、`json-canvas`、`obsidian-headless`、`defuddle`、`knap`
- Blender 3D 建模相关的 5 个技能：`blender-modeler`（迭代建模工作流）、`blender-modeling-modifiers`、`blender-geometry-nodes`、`blender-python-scripting`、`blender-scene-rendering`

后续持续补充好用、可审计的技能。Blender 官方目前只提供 MCP Server（[blender.org/lab/mcp-server](https://www.blender.org/lab/mcp-server/)，仓库中没有 `SKILL.md`），所以这里的 Blender 技能来自社区 MIT 许可项目，并在 `NOTICE.md` 标明固定 commit 与来源。

## 结构

```text
catalog.json          技能索引（schema 2），插件读取这个文件
skills/<id>/          技能源文件，每个目录根部有 SKILL.md
dist/<id>.zip         安装包（由 scripts/build.py 生成）
scripts/build.py      同步元数据、校验目录并打包 dist/
sources/<repo>/       上游 LICENSE 与来源声明
```

## catalog schema 2

```jsonc
{
  "schema": 2,
  "name": "jwl93 技能库",
  "repo": "jwl93/skills",
  "homepage": "https://github.com/jwl93/skills",
  "updatedAt": "2026-12-30",
  "categories": [{ "id": "docs", "name": "文档与数据", "icon": "doc" }],
  "sources": {
    "larksuite-cli": {
      "name": "飞书官方 lark-cli",
      "repo": "larksuite/cli",
      "url": "https://github.com/larksuite/cli",
      "author": "LarkSuite",
      "license": "MIT",
      "official": true
    }
  },
  "distribution": {
    "type": "zip",
    "urls": [
      "https://cdn.jsdelivr.net/gh/jwl93/skills@main/dist/{id}.zip",
      "https://raw.githubusercontent.com/jwl93/skills/main/dist/{id}.zip"
    ]
  },
  "skills": [
    {
      "id": "lark-im",
      "name": "飞书消息",
      "summary": "一句话说明",
      "category": "comm",
      "tags": ["飞书", "消息"],
      "icon": "message",
      "source": "larksuite-cli",
      "official": true,
      "featured": true,
      "dependsOn": ["lark-shared"],
      "version": "1.0.0",
      "requires": { "bins": ["lark-cli"] }
    }
  ]
}
```

- `version`、`requires`、`dependsOn` 由 `scripts/build.py` 从 `skills/<id>/SKILL.md` 的 frontmatter 同步；`dependsOn` 会合并 frontmatter 的 `metadata.requires.skills` 以及 `../lark-shared/SKILL.md` 引用。
- `distribution.urls` 里 `{id}` 会替换成技能 id，安装时按顺序尝试镜像。
- `icon` 使用 Tern 内置图标名，例如 `doc`、`database`、`calendar`、`message`、`shield`、`code`。

## 添加或更新技能

1. 把技能目录放到 `skills/<id>/`（根部必须有 `SKILL.md`）。
2. 在 `catalog.json` 的 `skills` 里增加条目（至少 `id`、`name`、`summary`、`category`、`source`，以及 `icon`、`tags`、`official`、`featured` 等展示字段）。
3. 运行 `python3 scripts/build.py`：同步版本、依赖并生成 `dist/<id>.zip`。
4. 提交并推送。Tern 技能市场会在 10 分钟缓存过期后（或点刷新）更新。

## 来源与许可

- 本仓库的索引与构建脚本采用 MIT 许可（见 `LICENSE`）。
- `skills/lark-*` 来自 [`larksuite/cli`](https://github.com/larksuite/cli)（MIT），原样收录；上游许可见 `sources/larksuite-cli/LICENSE`。
- `skills/obsidian-*`、`skills/json-canvas`、`skills/defuddle`、`skills/knap` 来自 [`obsidianmd/obsidian-skills`](https://github.com/obsidianmd/obsidian-skills)（MIT，v1.2.4）：从 `plugins/obsidian/skills/` 原样复制，每个技能附带上游 `LICENSE`；上游许可见 `sources/obsidianmd-obsidian-skills/LICENSE`。
- `skills/blender-modeler` 来自 [`calebrisc/blender-modeler`](https://github.com/calebrisc/blender-modeler)（MIT）；仅收 `SKILL.md`、`references/`、`scripts/` 与 `LICENSE`，省略示例图与测试。
- `skills/blender-modeling-modifiers`、`skills/blender-geometry-nodes`、`skills/blender-python-scripting`、`skills/blender-scene-rendering` 来自 [`ra100/blender-claude-plugin`](https://github.com/ra100/blender-claude-plugin)（MIT）；为独立打包将 `docs/blender-mcp-setup.md` 的相对路径改为 `references/blender-mcp-setup.md`。
- 本仓库不包含任何账号、密钥或用户数据。
