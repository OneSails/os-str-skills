---
name: docs-scaffold
description: >
  一键初始化「AI 友好 docs 目录标准」的完整结构：根目录三件套（AGENTS.md/CLAUDE.md/GEMINI.md）+
  docs/ 十一个必选目录 + 每目录 README（目标、边界、命名格式、内容格式）+ 中文业务文档名 + 必选文件骨架 +
  docs/templates/ADR模板.md + 按实际技术栈固化原生命令入口，并建立 50/80 增量文档按日、周收敛到
  当前事实目录、授权后归档到 99 的维护约定，以及 60/70/99 的默认保护边界。检测到项目根存在
  .trae/design/ 原型目录时，同步创建 90-ui-ux/原型索引.md 并在 AGENTS.md 补原型边界声明。建完即跑校验自证合规。
  Use when user asks to "初始化文档结构", "建 docs 目录", "按标准建文档", "scaffold docs",
  "初始化十目录", "初始化十一目录", "docs 脚手架", "建原型索引", or mentions "docs-scaffold" / "AI 友好 docs".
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
8. **50/80 日周收敛**：`80-dev/` 文件必须使用 `YYYY-MM-DD-<中文主题>.md`，例如 `2026-07-26-来源管理统一工作台问题修复方案.md`；不得含空格，日期后只有一个连接符，主题不得为空。正文至少含「问题与目标 / 当前实际情况 / 优化方案」，验证结果和待同步文档放在「优化方案」。`50-planning/` 临时计划同样使用日期前缀。每日检查当天增量、每周检查未收敛存量，把已验证信息更新进允许访问的事实目录。
9. **保护 60/70**：除非用户明确授权对应目录，AI 不得读取、创建、修改、移动、重命名或删除 `60-marketing/`、`70-research/` 中的文件。普通任务、日周维护和深度审查均默认跳过其内容；只允许不读取内容的路径存在性检查。
10. **保护 99**：`99-archive/` 是冷归档区，普通任务无需读取或处理。新增或移动文件到 99 必须先获得用户明确授权；已有归档文件不得被自动更新、整理、重命名或删除，只有用户明确指定具体文件和操作时才可处理。同名冲突只报告，不读取目标文件。
11. **按实际技术栈固化校验**：先识别语言、包管理器、README/CI 已用命令和现有 runner，再选择入口。Node 用 `package.json` scripts；Python 优先 `pyproject.toml` 对应工具、`tox`/`nox` 或现有 `Makefile`；Rust 优先 Cargo/现有 runner；Go 项目仅在已经采用 go-task 时扩展 `Taskfile.yml`。不要为了 docs 标准给非 Go 项目新建 Taskfile；没有统一 runner 时用 `scripts/docs/*.sh`。
12. **必选文件非空**：每个骨架文件至少含 YAML frontmatter（`status / owner / last-reviewed`）+ 唯一一级标题 + 按目录内容格式给出的结构提示，杜绝「touch 空文件」和流水账式占位。
13. **建完即验**：最后运行刚固化的项目原生 `docs:check` 与 `ai:check` 入口，两绿才算完成。校验默认不得打开 60/70/99 的文件内容。
14. **原型目录只读关联（条件）**：仅当项目根存在 `.trae/design/` 时执行：创建 `docs/90-ui-ux/原型索引.md` 登记现有原型（相对链接 `../../.trae/design/…`，对应正式页面无法判定时填「待确认」）；AGENTS.md 的 Constraints 补一行原型边界声明，已存在的 AGENTS.md 仅在缺失该行时插入这一行（视为补缺失项）；只读取 `.trae/design/` 用于登记，不在其中创建、修改或删除任何文件，也不把原型内容写入 `src/ app/ pages/ components/ public/ assets/`，不把 `.trae/design` 加入 `.gitignore`。目录不存在（含仅有 `.trae/` 无 `design/`）时本条全部跳过，零影响。

## 执行流程

### Step 1 — 定位与盘点
- 确认当前目录是项目根（含根标志文件）。
- 扫描已存在的 `AGENTS.md / CLAUDE.md / GEMINI.md / README.md / docs/`，记录已存在项（后续 Step 中跳过）；对 60/70/99 只检查路径，不读取存量文件。
- 检查项目根是否存在 `.trae/design/`（trae worker 原型区）。存在则记录「原型目录关联开启」，后续 Step 2/4/5 执行对应条件项；仅有 `.trae/` 无 `design/` 视为不存在。

### Step 2 — 根目录入口（仅缺失才建）
按 `references/模板.md`「根入口模板」创建：
- `AGENTS.md`（canonical AI 指令源；**顶部第二行必须**写「本仓库遵循 docs/ 目录规范，开始任务前必须先读 docs/README.md」——这是落地的第一道闸）。
- 存在 `.trae/design/` 时：AGENTS.md 的 Constraints 增加原型边界声明行（模板见 `references/模板.md`）；已存在的 AGENTS.md 缺该行时只插入这一行，其余内容不动。
- `CLAUDE.md`、`GEMINI.md`（各一行桥接，引用 AGENTS.md）。
- `README.md`（给人：价值 + 快速开始 + 命令 + 文档入口）。
- `.env.example`（只放占位值）、`.gitignore`（补密钥 / 本地数据 / 日志 / 构建产物）。

### Step 3 — docs/README.md
按模板创建，含 `Read First` 固定读取顺序：`AGENTS.md → 00-context/硬约束.md → 00-context/项目简介.md → 20-architecture/架构概览.md → 30-engineering/命令清单.md → 30-engineering/AI编码指南.md`，并写入每日/每周维护提醒。

### Step 4 — 十一个目录 + 各 README（含编写要求）
对照 `references/目录结构.md` 创建十一个目录，每个放一个包含「目标 / 放什么 / 不放什么 / 命名格式 / 内容格式 / 编写要求」的 README（内容取自 `references/模板.md`）。十一个目录：`00-context / 10-product / 20-architecture / 30-engineering / 40-operations / 50-planning / 60-marketing / 70-research / 80-dev / 90-ui-ux / 99-archive`。对保护目录只创建缺失的标准骨架，不读取或覆盖存量内容。存在 `.trae/design/` 时，**新建**的 90-ui-ux README 在「放什么」额外提及原型索引；已存在的 README 只在报告中建议补充，不自动改写。

### Step 5 — 必选文件骨架（非空）
对照 `references/目录结构.md`「必选文件清单」，使用中文业务文件名；每个文件至少含 frontmatter + 标题 + 与目录写作标准一致的结构提示。两个重点写实的：
- `00-context/硬约束.md`：技术、安全、架构三类硬约束。
- `30-engineering/AI编码指南.md`：任务前检查、验证、边界、日/周文档收敛、评审清单。
- 存在 `.trae/design/` 时：创建 `docs/90-ui-ux/原型索引.md`（模板见 `references/模板.md`），登记现有原型；无原型时表格仅保留表头。

### Step 6 — 决策目录与 ADR 模板
- 建 `docs/20-architecture/decisions/`（用于 ADR，默认命名 `NNNN-中文短标题.md`）。
- 建 `docs/templates/ADR模板.md`（ADR 模板，序号制 frontmatter）。

### Step 7 — 固化项目原生命令入口
按 `references/命令适配.md` 的选择规则，先识别实际技术栈与现有 runner，再把 `docs:check`、`ai:check`、`docs:new-adr` 合并进已有命令体系；没有统一 runner 时创建 `scripts/docs/check.sh`、`scripts/docs/ai-check.sh`、`scripts/docs/new-adr.sh` 作为兜底入口（全部 `chmod +x`）。

### Step 8 — 建立维护闭环
- 在 `docs/README.md`、`50-planning/README.md`、`80-dev/README.md` 和 `30-engineering/AI编码指南.md` 写明每日/每周检查。
- 每日收敛当天 `50/80` 增量；每周检查所有未归档增量及非保护事实文档一致性。
- 命中 60/70 时保留在源文件并列为「等待授权」，不得读取目标目录。
- 临时文档满足归档条件后只列为候选；获得用户明确授权后才移动到 99。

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
- `80-dev/README.md` 明确 `YYYY-MM-DD-<中文主题>.md` 和三段式正文；`50-planning/README.md` 与 `80-dev/README.md` 明确每日/每周收敛、授权后才移入 `99-archive/`。
- 根入口和 AI 指南明确 60/70 默认不读不写、99 默认不读且禁止自动维护已有归档。
- 必选文件全部非空，关键文件 frontmatter 齐全。
- `20-architecture/` 文档按当前架构事实组织，包含边界、职责、关系、约束与图示，不记录实施流水账。
- 项目原生命令入口中的 `docs:check` + `ai:check` 通过。
- `AGENTS.md` 顶部含「遵循 docs/ 目录规范、先读 docs/README.md」的强制声明。
- 项目根存在 `.trae/design/` 时：`原型索引.md` 非空且含「## 原型登记」表，AGENTS.md 含原型边界声明；目录不存在时未创建原型索引。

## 详细模板

文件骨架、目录树见 `references/模板.md` 与 `references/目录结构.md`；技术栈命令适配见 `references/命令适配.md`——**按需读取**，避免常驻上下文。
