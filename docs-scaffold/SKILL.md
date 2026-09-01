---
name: docs-scaffold
description: >
  一键初始化「AI 友好 docs 目录标准」的完整结构：根目录三件套（AGENTS.md/CLAUDE.md/GEMINI.md）+
  docs/ 十一个必选目录 + 每目录 README（目标、边界、命名格式、内容格式）+ 中文业务文档名 + 必选文件骨架 +
  docs/templates/ADR模板.md + 按实际技术栈固化原生命令入口，并在 AGENTS.md（Behavior 段）与
  AI编码指南（行为准则章）内置写码行为准则（先想后写、简单优先、外科手术式修改、目标驱动验证），
  已存在的这两个文件仅在缺失对应段落时插入补齐，其余内容不动；同时建立 50/80 方案或阶段实施完成后
  先展示清单、经用户确认再收敛事实并归档到 99，以及本地超过 7 天即提醒的维护约定和
  60/70/99 默认保护边界。检测到项目根存在
  .trae/design/ 原型目录时，同步创建 90-ui-ux/原型索引.md 并在 AGENTS.md 补原型边界声明；
  检测到智能体/LLM 语义决策路径时，生成唯一权威的智能体边界规范、决策清单及 AI 编码入口引用，
  防止确定性代码越权和多套合同。建完即跑校验自证合规。
  Use when user asks to "初始化文档结构", "建 docs 目录", "按标准建文档", "scaffold docs",
  "初始化十目录", "初始化十一目录", "docs 脚手架", "建原型索引", "初始化智能体边界文档",
  "Agent 系统规范", "防止多套合同", or mentions "docs-scaffold" / "AI 友好 docs".
---

# docs-scaffold — AI 友好 Docs 标准结构脚手架

> 把当前《AI 编码友好型 Docs 目录结构与命令入口固化方案》一次性落地到任意项目根目录。**十一个目录全必选**。
>
> 判断标准始终只有一个：AI 或新成员能否在 3 分钟内自主找到需求、约束、命令与禁止事项，并把新内容放对目录。

## 这个 Skill 做什么

在项目根创建标准约定的全部文件与目录，让上述判断标准从结构上成立，并按项目类型固化 `docs:check` / `ai:check` 校验闸门。建完即自证合规。

## Critical Rules（必须遵守）

1. **禁止主动读取保护目录内容**：除非用户明确要求或授权，本 skill 的所有脚本、命令、抽样和搜索均不得主动读取 `docs/60-marketing/`、`docs/70-research/`、`docs/99-archive/` 中任何文件的内容。只允许对这些路径做存在性检查，并统一标记「⏭️ 受保护，已跳过内容检查」。
2. **在项目根执行**：必须有 `.git`、`package.json`、`pyproject.toml`、`go.mod`、`Cargo.toml`、`Makefile`、`justfile`、`Taskfile.yml` 等根标志之一。不在根则先向用户确认目标目录，绝不盲目在子目录建。
3. **幂等、不覆盖**：已存在的同名文件**跳过**并报告，只创建缺失项。绝不破坏用户已有内容。
4. **一次建齐**：根入口三件套 + `docs/README.md` + 十一个目录 + 每目录 README + 全部必选文件骨架 + `docs/templates/ADR模板.md`，缺一不可。用户明确要求初始化完整标准时，视为授权创建 `60-marketing/`、`70-research/`、`99-archive/` 的缺失目录与标准空骨架，但不得读取或改写这些目录中的存量内容，也不得擅自填充项目事实。
5. **业务文档默认中文名**：除 `README.md`、`AGENTS.md`、`CLAUDE.md`、`GEMINI.md`、`SKILL.md`、配置清单、生态固定文件和命令脚本等通用文件外，业务文档使用简洁中文文件名，例如 `架构概览.md`、`命令清单.md`。ADR 使用 `NNNN-中文短标题.md`。不要把存量英文文档静默改名；先检查引用，迁移时同步修复链接。
6. **先读目录要求再写**：创建或更新非保护目录文档前必须先读目标目录的 `README.md`，同时遵守「目标 / 放什么 / 不放什么 / 命名格式 / 内容格式 / 编写要求」。事实目录记录整理后的当前事实、规则和决策，不按时间顺序追加工作流水账。
7. **区分事实与增量**：`00-context/`–`40-operations/` 等目录保存当前事实；`80-dev/` 保存临时实施记录；`50-planning/` 的 `路线图.md`、`变更记录.md` 是事实文件，其他阶段性计划默认是带日期的增量文件。
8. **50/80 完成即请求收敛**：`80-dev/` 文件必须使用 `YYYY-MM-DD-<中文主题>.md`，例如 `2026-07-26-来源管理统一工作台问题修复方案.md`；不得含空格，日期后只有一个连接符，主题不得为空。正文至少含「问题与目标 / 当前实际情况 / 优化方案」，验证结果和待同步文档放在「优化方案」。`50-planning/` 临时计划同样使用日期前缀。AI 在方案或阶段实施完毕时主动判断是否可收敛，但必须先展示确认清单并等待用户确认；本地最后修改时间超过 7 天的增量只做轻量提醒，不建立复杂状态。
9. **保护 60/70**：除非用户明确授权对应目录，AI 不得读取、创建、修改、移动、重命名或删除 `60-marketing/`、`70-research/` 中的文件。普通任务、维护和深度审查均默认跳过其内容；只允许不读取内容的路径存在性检查。
10. **保护 99**：`99-archive/` 是冷归档区，普通任务无需读取或处理。用户确认收敛清单后，该确认仅授权 AI 为清单中的源文件读取必要的归档说明与目标位置，并在事实更新完成后执行移动；不得浏览无关归档或整理历史内容。已有归档文件不得被自动更新、整理、重命名或删除；同名或额外冲突超出清单范围时跳过并报告。
11. **按实际技术栈固化校验**：先识别语言、包管理器、README/CI 已用命令和现有 runner，再选择入口。Node 用 `package.json` scripts；Python 优先 `pyproject.toml` 对应工具、`tox`/`nox` 或现有 `Makefile`；Rust 优先 Cargo/现有 runner；Go 项目仅在已经采用 go-task 时扩展 `Taskfile.yml`。不要为了 docs 标准给非 Go 项目新建 Taskfile；没有统一 runner 时用 `scripts/docs/*.sh`。
12. **必选文件非空**：每个骨架文件至少含 YAML frontmatter（`status / owner / last-reviewed`）+ 唯一一级标题 + 按目录内容格式给出的结构提示，杜绝「touch 空文件」和流水账式占位。
13. **建完即验**：最后运行刚固化的项目原生 `docs:check` 与 `ai:check` 入口，两绿才算完成。校验默认不得打开 60/70/99 的文件内容。
14. **原型目录只读关联（条件）**：仅当项目根存在 `.trae/design/` 时执行：创建 `docs/90-ui-ux/原型索引.md` 登记现有原型（相对链接 `../../.trae/design/…`，对应正式页面无法判定时填「待确认」）；AGENTS.md 的 Constraints 补一行原型边界声明，已存在的 AGENTS.md 仅在缺失该行时插入这一行（视为补缺失项）；只读取 `.trae/design/` 用于登记，不在其中创建、修改或删除任何文件，也不把原型内容写入 `src/ app/ pages/ components/ public/ assets/`，不把 `.trae/design` 加入 `.gitignore`。目录不存在（含仅有 `.trae/` 无 `design/`）时本条全部跳过，零影响。
15. **智能体边界单一规范源（条件）**：用户明确说明项目包含 Agent/LLM 语义决策，或代码、依赖、配置、现有文档明确出现 Agent、Skill、Tool 调用、模型规划或模型驱动副作用时，创建 `docs/00-context/智能体边界规范.md`，其唯一模板源是 `references/智能体与确定性代码边界规范.md`。`AGENTS.md`、`硬约束.md`、`AI编码指南.md` 和 PR/CI 只能引用或校验该文件，不得复制一份可独立修改的边界合同。证据不足时不猜测项目是智能体系统，在报告中列为待确认。
16. **智能体路径先盘点再生成（条件）**：启用智能体边界时，先识别每条路径属于 `agentic / workflow / hybrid`，盘点重要决策命题、当前 owner、权威政策、执行点、UI 投影、失败行为和正式副作用入口。无法从当前事实确认的字段写「待确认」，不得把生成会话中的用户偏好写成永久项目政策。
17. **行为准则无条件内置（存量补缺失）**：所有项目（不区分是否为智能体系统）都在 `AGENTS.md` 的 `## Behavior` 段写入口径的四律摘要，并在 `docs/30-engineering/AI编码指南.md` 的 `## 行为准则（写码四律）` 章写详细展开。已存在的这两个文件按「补缺失项」处理：仅当对应段落（标题级判断）缺失时插入模板段落，插入位置遵循模板结构（Behavior 在 Constraints 之后、行为准则在 Before Any Task 之后），其余内容一律不动；已含等价段落时不重复插入，只在报告中说明。

## 执行流程

### Step 1 — 定位与盘点
- 确认当前目录是项目根（含根标志文件）。
- 扫描已存在的 `AGENTS.md / CLAUDE.md / GEMINI.md / README.md / docs/`，记录已存在项（后续 Step 中跳过）；对 60/70/99 只检查路径，不读取存量文件。
- 检查项目根是否存在 `.trae/design/`（trae worker 原型区）。存在则记录「原型目录关联开启」，后续 Step 2/4/5 执行对应条件项；仅有 `.trae/` 无 `design/` 视为不存在。
- 检查项目是否存在智能体/LLM 语义决策路径。优先使用用户明确范围、依赖与入口、模型调用、Tool/Skill 注册、现有架构文档和测试建立证据；命中时记录「智能体边界规范开启」并建立路径盘点，无法确认时列为待确认而不自动启用。

### Step 2 — 根目录入口（仅缺失才建）
按 `references/模板.md`「根入口模板」创建：
- `AGENTS.md`（canonical AI 指令源；**顶部第二行必须**写「本仓库遵循 docs/ 目录规范，开始任务前必须先读 docs/README.md」——这是落地的第一道闸）。
- 存在 `.trae/design/` 时：AGENTS.md 的 Constraints 增加原型边界声明行（模板见 `references/模板.md`）；已存在的 AGENTS.md 缺该行时只插入这一行，其余内容不动。
- 启用智能体边界时：AGENTS.md 的 Constraints 增加 `docs/00-context/智能体边界规范.md` 唯一权威源声明和任务前必读要求；只写引用与执行要求，不复制规范正文。
- `CLAUDE.md`、`GEMINI.md`（各一行桥接，引用 AGENTS.md）。
- `AGENTS.md` 新建时含 `## Behavior（AI 编码行为准则）` 四律摘要段（见 Critical Rule 17）；已存在的 AGENTS.md 缺该段时按模板插入，其余内容不动。
- `README.md`（给人：价值 + 快速开始 + 命令 + 文档入口）。
- `.env.example`（只放占位值）、`.gitignore`（补密钥 / 本地数据 / 日志 / 构建产物）。

### Step 3 — docs/README.md
按模板创建，含 `Read First` 固定读取顺序：`AGENTS.md → 00-context/硬约束.md → 00-context/项目简介.md → 20-architecture/架构概览.md → 30-engineering/命令清单.md → 30-engineering/AI编码指南.md`，并写入“实施完成时请求收敛、超过 7 天即提醒”的维护约定。启用智能体边界时，在硬约束之后加入 `00-context/智能体边界规范.md`，并在架构概览之后加入 `20-architecture/智能体决策清单.md`。

### Step 4 — 十一个目录 + 各 README（含编写要求）
对照 `references/目录结构.md` 创建十一个目录，每个放一个包含「目标 / 放什么 / 不放什么 / 命名格式 / 内容格式 / 编写要求」的 README（内容取自 `references/模板.md`）。十一个目录：`00-context / 10-product / 20-architecture / 30-engineering / 40-operations / 50-planning / 60-marketing / 70-research / 80-dev / 90-ui-ux / 99-archive`。对保护目录只创建缺失的标准骨架，不读取或覆盖存量内容。存在 `.trae/design/` 时，**新建**的 90-ui-ux README 在「放什么」额外提及原型索引；已存在的 README 只在报告中建议补充，不自动改写。

### Step 5 — 必选文件骨架（非空）
对照 `references/目录结构.md`「必选文件清单」，使用中文业务文件名；每个文件至少含 frontmatter + 标题 + 与目录写作标准一致的结构提示。两个重点写实的：
- `00-context/硬约束.md`：技术、安全、架构三类硬约束。
- `30-engineering/AI编码指南.md`：任务前检查、写码四律行为准则、验证、边界、50/80 收敛确认与 7 天提醒、评审清单。已存在的该文件缺 `## 行为准则` 章时按模板插入该章（含四条自检项进评审清单的指引），其余内容不动。
- 启用智能体边界时：
  - 从 `references/智能体与确定性代码边界规范.md` 创建唯一规范源 `docs/00-context/智能体边界规范.md`，替换日期并按已验证项目事实填写采用记录；不删减六条硬约束、三种运行模式、六问门禁、授权边界、测试分层与 Skill 生成要求。
  - 创建 `docs/20-architecture/智能体决策清单.md`，按实际路径登记运行模式、决策命题、唯一 owner、政策源、执行点、投影、失败行为和副作用入口；未知项填「待确认」。该文件记录项目映射，不重新定义通用政策。
  - 创建 `docs/30-engineering/AI变更评审清单.md`，承载 path mode、decision ID、owner、policy source、重复裁决检查、副作用和失败行为等评审字段；它只引用唯一规范源。
  - 在 `硬约束.md`、`AI编码指南.md` 和 AGENTS.md 中加入模板规定的引用块；引用块只指向唯一规范源、决策清单和评审清单，不复制边界规则。
- 存在 `.trae/design/` 时：创建 `docs/90-ui-ux/原型索引.md`（模板见 `references/模板.md`），登记现有原型；无原型时表格仅保留表头。

### Step 6 — 决策目录与 ADR 模板
- 建 `docs/20-architecture/decisions/`（用于 ADR，默认命名 `NNNN-中文短标题.md`）。
- 建 `docs/templates/ADR模板.md`（ADR 模板，序号制 frontmatter）。

### Step 7 — 固化项目原生命令入口
按 `references/命令适配.md` 的选择规则，先识别实际技术栈与现有 runner，再把 `docs:check`、`ai:check`、`docs:new-adr` 合并进已有命令体系；没有统一 runner 时创建 `scripts/docs/check.sh`、`scripts/docs/ai-check.sh`、`scripts/docs/new-adr.sh` 作为兜底入口（全部 `chmod +x`）。

### Step 8 — 建立维护闭环
- 在 `AGENTS.md`、`docs/README.md`、`50-planning/README.md`、`80-dev/README.md` 和 `30-engineering/AI编码指南.md` 写明统一流程：方案或阶段实施完成时主动判断；先展示收敛确认清单；用户确认后才更新事实并把清单中的源文件移动到 99。
- 确认清单必须列出完成证据、待收敛的已验证事实、拟更新或新建的 10/20/30/40 文件、已发现冲突，以及拟移动到 99 的 50/80 文件。没有新事实时也要确认，获准后只归档源文件。
- 写入前读取目标目录 README；与既有事实冲突时交给用户裁决。确认只覆盖清单中的文件与动作，执行中发现的新文件、额外冲突或范围扩大项全部跳过并在报告中列出。
- `docs:check` 对本地最后修改时间超过 7 天、仍留在 50/80 的日期前缀文件输出轻量提醒；不维护“已提醒”状态，也不把提醒升级为失败。
- 命中 60/70 时当作不存在并跳过，除非用户明确要求对应目录；不得改写到其他目录规避授权。
- 用户确认清单后，对 99 的权限仅限读取本次移动所需的说明和目标位置并新增归档；不得浏览、整理或更新无关历史归档。
- 启用智能体边界时，后续事实收敛必须保持 `智能体边界规范.md` 为唯一政策源；实现变化更新 `智能体决策清单.md`，政策、决策 owner、运行模式或正式副作用边界发生长期变更时建立 ADR，不在增量文档或 AI 指南中另建合同。

### Step 9 — 自证合规
```bash
# 运行项目原生命令入口，例如：
npm run docs:check && npm run ai:check
make docs-check ai-check
just docs-check && just ai-check
task docs:check && task ai:check
scripts/docs/check.sh && scripts/docs/ai-check.sh
```
其中 `task ...` 只用于已采用 go-task 的 Go 项目；实际只运行与当前技术栈和仓库既有入口匹配的一组命令。
两绿则完成；有红则按报错回到对应 Step 补齐。

## 完成判据

- 十一个目录齐全，各有非空 README，且包含目录专属命名格式、内容格式和编写要求。
- 业务文档默认使用中文文件名；通用/生态固定文件保持约定名。
- `80-dev/README.md` 明确 `YYYY-MM-DD-<中文主题>.md` 和三段式正文；`AGENTS.md`、docs 总入口、50/80 README 与 AI 指南明确“完成时确认收敛、超过 7 天即提醒、确认后同步事实并移动到 99”。
- 根入口和 AI 指南明确 60/70 默认不读不写、99 默认不读且禁止自动维护已有归档。
- 必选文件全部非空，关键文件 frontmatter 齐全。
- `AGENTS.md` 含 `## Behavior` 四律摘要，`30-engineering/AI编码指南.md` 含 `## 行为准则` 详细章与四条自检项；存量文件只补了缺失段落，未改动其余内容。
- `20-architecture/` 文档按当前架构事实组织，包含边界、职责、关系、约束与图示，不记录实施流水账。
- 项目原生命令入口中的 `docs:check` + `ai:check` 通过。
- `AGENTS.md` 顶部含「遵循 docs/ 目录规范、先读 docs/README.md」的强制声明。
- 项目根存在 `.trae/design/` 时：`原型索引.md` 非空且含「## 原型登记」表，AGENTS.md 含原型边界声明；目录不存在时未创建原型索引。
- 智能体边界条件命中时：唯一规范源、决策清单、AI 变更评审清单及三个 AI 入口引用齐全；`ai:check` 能发现缺失引用、重复 `policy-id` 和结构缺口。条件未命中时不创建无关智能体文档。

## 详细模板

文件骨架、目录树见 `references/模板.md` 与 `references/目录结构.md`；技术栈命令适配见 `references/命令适配.md`。启用智能体边界时必须完整读取 `references/智能体与确定性代码边界规范.md`，它是生成目标项目规范的唯一模板源；未启用时不要加载该长参考。
