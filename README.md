# os-str-skills

星轨纵横技能库。这个仓库保存可发布、可安装、可校验的 skill 源码；当前重点是 AI 友好 docs 标准相关技能。

## Skills

| Skill | Path | Purpose |
| --- | --- | --- |
| `audit-code-quality` | `audit-code-quality/` | 证据优先审计需求偏离、冗余/死代码、多套实现与过度防御；条件核对智能体决策 owner、业务 fallback、平行合同和副作用入口 |
| `docs-scaffold` | `docs-scaffold/` | 初始化 lite、standard 或 agent 文档，生成专题阅读导航、开发与发布规范，提供打包记录钩子 |
| `docs-check` | `docs-check/` | quick 快查、diff 变更审查、deep 深入核对代码与文档，只读报告 |
| `docs-sync` | `docs-sync/` | 从 Git 变更定位受影响的文档，按授权同步已验证事实，允许无需更新 |
| `docs-maintain` | `docs-maintain/` | 复核结束满 7 个自然日的记录，按清单提炼设计与经验、验证并归档 |
| `docs-new-adr` | `docs-new-adr/` | 生成中文编号 ADR，提案保留旧决策，正式接受后维护取代链 |

仓库根目录的 `skills.manifest.json` 是发布清单；每个 skill 目录必须包含 `SKILL.md`，并推荐包含 `agents/openai.yaml`。

## 开发中怎么用

| 任务 | 示例 |
| --- | --- |
| 小工具初始化 | `$docs-scaffold lite，初始化这个 CLI 的中文文档。` |
| 业务项目初始化 | `$docs-scaffold standard，补上订单模块与数据模型，保留存量文件。` |
| 智能体项目初始化 | `$docs-scaffold agent，核对模型路径、决策归属和执行入口。` |
| 提交前检查 | `$docs-check quick，检查文档结构与失效链接。` |
| 评审代码变更 | `$docs-check diff，仅检查暂存区，指出文档遗漏及代码证据。` |
| 评估影响 | `$docs-sync 对比 main 到当前分支，先列建议。` |
| 同步文档 | `$docs-sync 根据这次工作区改动更新命令清单和环境说明。` |
| 记录决策 | `$docs-new-adr 记录数据库迁移提案，评审前保留旧决策。` |
| 打包入口 | `$docs-scaffold 将现有 Docker 打包命令接入构建记录钩子，保留参数，不推送、不部署。` |
| 阶段收尾 | `$docs-maintain 核对已完成记录，列出待确认的事实和归档路径。` |
| 深度审查 | `$docs-check deep，对照实现检查命令、接口、模块依赖和数据模型。` |

所有规格都保留 AI 入口、硬约束和校验。lite 只建 00、20、30、80 四个业务目录；standard 为默认十一目录；agent 额外创建单一智能体规范、决策清单与评审清单。已有 `.trae/design/` 时追加 90 和原型索引。规格保存在 `docs/.docs-profile`，旧项目未标注时按 standard 检查。已有项目不会自动迁移。

每次任务先看 AGENTS.md、docs 索引和硬约束，再按任务读取相关文档。模块文档位于 `docs/20-architecture/modules/`。复杂实施记录在 80-dev 的「优化方案」中补充影响范围、验收条件、验证结果、待同步文档和遗留项。60/70/99 默认不读，50/80 的归档仍需确认。内部重构不影响事实和链接时可直接报告无需更新。

### 日常开发与一周复核

1. 新成员从架构概览看系统边界和运行单元，再看分层、模块、流程或横切设计。开发人员和 AI 可以直接从模块的修改指引找到符号、影响面和测试。参考 [专题模板](docs-scaffold/references/专题模板.md) 和 [文档编写规范](docs-scaffold/references/文档编写规范.md)。
2. `50-planning` 只维护路线图和正式版本变更记录。新方案、实施和验收统一进入 `80-dev`，旧 50 日期文件继续兼容。简单任务无需新增记录。
3. 验收后由 `docs-sync` 按授权立即同步现行事实，记下已同步章节、证据和遗留问题。已完成标记 `status: completed`，已取消且复核标记 `status: cancelled`，都填写 `completed-at: YYYY-MM-DD`。重开任务移除日期。
4. 满 7 个自然日后，`docs-maintain` 复核仍有价值的知识。准确内容保持原样，过时内容原位改写，重复内容合并。未解决事项仍依赖原文时暂缓。仅在用户确认具体清单、验证通过后，按源文件指纹逐项归档。active/blocked 和缺日期的记录不会自动归档。

生成项目中运行 `python3 scripts/docs/check_docs.py --candidates` 可生成只读 JSON 报告。可将该命令接到项目现有每周任务，仅保存候选与待复核结果。执行环境按项目时区设置本地日期，未配置调度时按需执行。不要定时调用写入或移动命令。

### 构建成功记录

在目标项目的原打包步骤上加包装器。下面是两种独立用法，执行时会真正打包。普通制品传本次输出的单个文件。裸 `docker build` 不会被系统全局拦截。

```bash
python3 scripts/docs/build_record.py --name api --version v1.2.0 -- docker build -t api:v1.2.0 .
python3 scripts/docs/build_record.py --name web --version v1.2.0 --artifact dist/web.zip -- make package
```

成功后写 `docs/40-operations/builds/<组件>/<版本>/<标识>.md`。只记录首个成功时间、组件、版本、构建前 Git HEAD 和 Docker IID 或文件 SHA-256。相同身份复用，失败不写成功记录。CI 应保存凭据为制品，Docker 上下文排除历史构建记录和受保护目录。构建不代表已推送、部署或发布。正式发布后按影响更新 50 的版本说明。参见 [构建与发布](docs-scaffold/references/构建与发布.md)。

### 命令行辅助工具

从目标项目根运行，`SKILLS` 指向本仓库或包含已安装技能的目录。脚本使用 Python 3.9+ 标准库。变更分析还需要 Git。

```bash
SKILLS="$HOME/.agents/skills"
python3 "$SKILLS/docs-scaffold/scripts/scaffold.py" --profile standard --storage --module 订单模块 \
  --view 分层设计 --view 接口设计 --flow 订单创建 --concept 事务一致性 --practice 迁移验证 --task 订单重构
python3 "$SKILLS/docs-sync/scripts/changes.py"
python3 "$SKILLS/docs-sync/scripts/changes.py" --staged
python3 "$SKILLS/docs-sync/scripts/changes.py" --commit HEAD
python3 "$SKILLS/docs-sync/scripts/changes.py" --base main --head HEAD
```

脚手架默认预览，加 `--apply` 创建缺失项，`--module` 可重复。已有基础规格后续启用智能体时可加 `--agent`。脚本跳过同名文件，技能再依据项目实际情况补充事实、缺失章节和原生命令。Git 工具只列路径和比较范围，文档影响由技能根据相应版本的代码与测试判断。quick、diff、deep 是技能模式。

生成项目优先沿用原生命令。没有统一入口时使用 `scripts/docs/check.sh`、`scripts/docs/ai-check.sh` 和 `scripts/docs/new-adr.sh "数据库选型"`。Shell 入口共用 Python 实现。已有项目升级时先比较 `docs-scaffold/assets/scripts/` 与项目 `scripts/docs/`，按范围合并整组脚本。默认遇到版本差异跳过整组。`python3 "$SKILLS/docs-scaffold/scripts/scaffold.py" --upgrade-scripts` 可预览仅脚本升级，确认后加 `--apply`，只替换已识别的原版并补齐缺失项。定制脚本需保留原有逻辑。按 [命令适配](docs-scaffold/references/命令适配.md) 检查所有入口与两项基础校验。模板、命令适配和存量文件边界见 [docs-scaffold](docs-scaffold/SKILL.md)。

## 日常检查与深度检查

- `docs-check` 和 `docs-sync` 独立安装后按同一范围比较提交，合并取第一父提交，浅克隆缺少基准时报告限制。
- 初始业务草稿省略复核日期。整页核实后转 current。归档按 [收敛清单](docs-maintain/references/收敛映射.md) 确认，新命令必须提供 `--evidence`，每个 `--target` 指定文件、唯一章节标题和复核后 SHA-256。已覆盖的章节保留原文。不含长期知识且无承接页时才仅归档。
- `python3 scripts/docs/check_docs.py --candidates` 按到期、关注、未到期或正常推进、异常分组。异常返回非零并保留正常结果。
- 日常结构检查跳过历史构建凭据。增量核验用 `python3 scripts/docs/check_docs.py --build "$RECORD"`，普通文件可加 `--artifact "$FILE"`。深度检查另跑 `python3 scripts/docs/check_docs.py --builds`。

## Install From GitHub

安装到 Codex：

```bash
python3 ~/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py \
  --repo OneSails/os-str-skills \
  --path audit-code-quality docs-scaffold docs-check docs-sync docs-maintain docs-new-adr \
  --ref main
```

安装单个 skill：

```bash
python3 ~/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py \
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
python3 scripts/install-local.py audit-code-quality docs-scaffold docs-check docs-sync docs-maintain docs-new-adr --replace
```

默认目标目录是 `${CODEX_HOME}/skills`；未设置 `CODEX_HOME` 时使用 `~/.codex/skills`。也可以显式指定：

```bash
python3 scripts/install-local.py --dest ~/.cc-switch/skills --replace
```

## Validate

```bash
make skills-validate
```

完整校验在临时项目中测试安装、三种规格、专题导航、幂等性、保护目录、日期候选、确认归档、Markdown、原型、智能体、ADR、Git 变更范围和打包钩子。Docker 测试使用模拟 CLI，无需守护进程。可用 `make skills-test` 单独运行集成测试。仅运行静态检查可用以下命令。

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
- 日常同步、到期复核和归档的共同写作规范保持一致。唯一维护源为 `docs-scaffold/references/文档编写规范.md`，修改后运行 `python3 scripts/sync-doc-rules.py` 分发到三个可独立安装的技能。同一命令将 `docs-sync/scripts/changes.py` 分发给 docs-check，校验时逐字节比对

## Repository Rules

- 一个 skill 一个目录，目录名使用小写 hyphen-case。
- 仓库根目录保存安装、发布、校验说明；skill 目录内不放 `README.md`。
- 长模板、清单、领域资料放在 `references/`，保持 `SKILL.md` 精简。
- 发布到 GitHub 前运行 `make skills-validate`。
