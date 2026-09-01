# os-str-skills

星轨纵横技能库。这个仓库保存可发布、可安装、可校验的 skill 源码；当前重点是 AI 友好 docs 标准相关技能。

## Skills

| Skill | Path | Purpose |
| --- | --- | --- |
| `audit-code-quality` | `audit-code-quality/` | 证据优先审计需求偏离、冗余/死代码、多套实现与过度防御；条件核对智能体决策 owner、业务 fallback、平行合同和副作用入口 |
| `docs-scaffold` | `docs-scaffold/` | 初始化中文业务文档、保护边界、50/80 收敛确认流程与原生校验入口，并在 AGENTS.md（Behavior 段）与 AI编码指南（行为准则章）内置写码四律（先想后写/简单优先/外科手术式修改/目标驱动验证），存量文件仅补缺失段；条件生成原型索引，以及单一权威智能体边界规范、决策清单和 AI 编码入口 |
| `docs-check` | `docs-check/` | 审查命名与内容格式、AGENTS Behavior 段与 AI编码指南行为准则章的成对与一致，并对本地超过 7 天的 50/80 增量做轻量收敛提醒；条件审查原型关联及智能体规范单源、路径模式、决策 owner 与副作用边界 |
| `docs-maintain` | `docs-maintain/` | 在用户确认清单后收敛并归档 50/80 增量；条件维护原型索引和智能体决策清单，不把增量或会话确认收敛成第二套合同 |
| `docs-new-adr` | `docs-new-adr/` | 创建中文短标题编号 ADR、维护 superseded 链，并记录智能体边界模式、owner、政策或副作用入口变更 |

仓库根目录的 `skills.manifest.json` 是发布清单；每个 skill 目录必须包含 `SKILL.md`，并推荐包含 `agents/openai.yaml`。

## Install From GitHub

安装到 Codex：

```bash
python3 /Users/randy/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py \
  --repo OneSails/os-str-skills \
  --path audit-code-quality docs-scaffold docs-check docs-maintain docs-new-adr \
  --ref main
```

安装单个 skill：

```bash
python3 /Users/randy/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py \
  --url https://github.com/OneSails/os-str-skills/tree/main/docs-scaffold
```

安装后重启 Codex，让新技能进入可发现列表。

## Install From Local Checkout

从当前 checkout 安装到默认 Codex skills 目录：

```bash
python3 scripts/install-local.py
```

安装指定技能：

```bash
python3 scripts/install-local.py audit-code-quality
```

覆盖已有本地技能：

```bash
python3 scripts/install-local.py audit-code-quality docs-scaffold docs-check docs-maintain docs-new-adr --replace
```

默认目标目录是 `${CODEX_HOME}/skills`；未设置 `CODEX_HOME` 时使用 `~/.codex/skills`。也可以显式指定：

```bash
python3 scripts/install-local.py --dest ~/.cc-switch/skills --replace
```

## Validate

```bash
make skills-validate
```

或直接运行：

```bash
python3 scripts/validate-skills.py
```

校验覆盖：

- `SKILL.md` frontmatter 只包含 `name` 和 `description`
- skill 目录名与 `name` 一致
- `references/...` 引用文件存在
- `agents/openai.yaml` 存在且 `default_prompt` 包含 `$skill-name`
- `skills.manifest.json` 与实际 skill 目录一致
- 智能体边界规范在仓库中只有一个模板源，相关 Skills 与校验入口均已接入
- 写码四律（先想后写 / 简单优先 / 外科手术式修改 / 目标驱动验证）在 scaffold 模板、check 清单与 ai-check 闸门中保持一致
- 50/80 的“完成时确认收敛、超过 7 天轻量提醒、确认后更新事实并移动源文件”流程在相关 Skills、模板与校验入口中保持一致

## Repository Rules

- 一个 skill 一个目录，目录名使用小写 hyphen-case。
- 仓库根目录保存安装、发布、校验说明；skill 目录内不放 `README.md`。
- 长模板、清单、领域资料放在 `references/`，保持 `SKILL.md` 精简。
- 发布到 GitHub 前必须跑 `python3 scripts/validate-skills.py`（或本仓库 Python 工具链的便捷入口 `make skills-validate`）。
