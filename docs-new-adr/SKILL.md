---
name: docs-new-adr
description: 新建或更新中文编号架构决策记录（ADR），说明技术选型与取舍，仅在新决策接受后维护取代链。适用架构、鉴权、技术债和智能体边界决策。
---

# docs-new-adr — 按规范新建架构决策记录（ADR）

> ADR 是「为什么这么决定」的留痕。标准要求：序号制命名、frontmatter 记状态、四段正文。本 skill 确保每条 ADR 都符合规范，并且只在该写的时候写。

## 这个 Skill 做什么

把「记录一个架构决策」变成确定性流程：判定必要性 → 算序号 → 生成文件 → 填四段 → 处理取代链。避免人工算序号出错、漏写 frontmatter、或滥用 ADR 记录琐碎事项。

## 何时该写 ADR（先判定，防滥用）

**满足以下任一条件才写 ADR**：
- 更换核心技术栈或数据库
- 改变系统边界或事实来源（source of truth）
- 改变安全或鉴权策略
- 做出明确的技术债妥协（并说明为何接受）
- 改变智能体路径的 `agentic / workflow / hybrid` 模式、重要决策命题的权威 owner、通用边界政策、唯一正式副作用入口或批准架构级例外

如果用户的决策只是「实现细节」「常规选型」「可逆的小改动」，**先提示**：「这个决策可能不需要 ADR——它更像实现细节。确认仍要记录吗？」让用户决定，不擅自写。

> 判定依据详见 `references/ADR模板.md` 的「ADR 触发条件与写法」。

所有命令、搜索和校验排除 `docs/60-marketing/`、`docs/70-research/`、`docs/99-archive/`，只使用已核实遵守保护边界的入口。尊重工作树改动，写前读架构目录 README 和现有相关 ADR。

## 与日常同步及归档的衔接

决策进入 accepted 后，按授权将已经落地的事实同步到相应架构或工程章节，取舍只在 ADR 维护。任务记录引用 ADR 的 Decision 章节及实施验证结果。提案、废弃或已被取代的 ADR 不作为现行知识承接目标。决策获批本身不能证明已经实施或发布。

## Critical Rules

1. **序号 = 现有最大序号 + 1**：扫描 `docs/20-architecture/decisions/*.md`，取最大序号 +1，`printf "%04d"` 补零。按十进制计算。
2. **中文标题片段**：默认先把决策主题归纳为简洁中文短标题，即使用户描述使用英文；用户明确要求保留原文或项目规范另有要求时例外。只把空白与路径分隔符替换为 `-`，去除首尾 `-`。转换结果为空时停止。
3. **文件名 = `NNNN-中文短标题.md`**：业务文档默认使用中文名。只把空白和路径分隔符替换为 `-`，保留有意义的中文；与模板标题 `ADR-NNNN` 一致。
4. **优先用项目原生命令或脚本**：若项目已有 `docs:new-adr`/`docs-new-adr` 命令入口，按其原生命令体系调用；若已有 `scripts/docs/new-adr.sh`，直接调用脚本；都没有则本 skill 内联等价逻辑生成。
5. **填充 frontmatter**：`adr=<序号>`、`status: proposed`（默认，除非用户明确 accepted）、`date=<今天>`、`superseded-by: ""`。
6. **取代旧决策时更新链**：仅当新 ADR 已 accepted 且明确取代旧 ADR，才把旧 ADR 的 `status` 改为 `superseded`、`superseded-by` 指向新序号。
7. **不回收序号**：序号只增不减，即便某 ADR 被废弃。
8. **智能体边界变更可追溯（条件）**：存在 `docs/00-context/智能体边界规范.md` 时，涉及路径模式、决策 owner、权威政策、正式副作用入口或架构例外的 ADR 必须填写受影响的 `decision-ids` 与 `policy-impact`；普通用户的一次会话确认不能作为批准架构政策的依据。

## 执行流程

### Step 1 — 判定必要性
按「何时该写 ADR」判定，明确要求且依据充分时直接记录。不必要时劝退（用户坚持则照写，但 `status` 留 proposed）。

### Step 2 — 生成序号与中文文件名
先归纳为中文短标题，再调用已核对的项目命令，或 `scripts/docs/new-adr.sh "数据库选型"`。入口已创建文件时，仅编辑它返回的文件，检查文件名、字段和标题，失败后先排查残留文件，禁止盲目重试或重复生成。

没有入口时用下节模板一次性创建。只统计数字前缀，忽略 README，已有重复号或超过 9999 时停止。按规则清理标题并以独占方式创建，遇冲突重新盘点，绝不覆盖。

### Step 3 — 套模板写文件
优先沿用生成文件。缺少入口时从 `references/ADR模板.md` 取模板。核对 frontmatter（`adr: "NNNN"`、`status: proposed`、`date: <今天>`、`superseded-by: ""`），写 `$NUM-$TITLE_PART.md`。标题转换后为空时停止并要求提供有效中文短标题。

若 ADR 影响智能体边界，再填写 `decision-ids` 和 `policy-impact`，并在 Decision 中说明唯一 owner、规范/决策清单更新位置和迁移后的唯一副作用路径。无法确认批准主体或影响范围时保持 `proposed`，不得写成已接受项目政策。

### Step 4 — 引导填四段
向用户提问（或据上下文推断）填实：
- **Context**：为什么需要这个决策？背景、驱动因素、约束。
- **Decision**：决定怎么做？具体方案。
- **Consequences**：收益、代价、风险、后续约束。
- **Alternatives Considered**：考虑过但没采用的方案，及原因（这条最能防止未来重蹈覆辙）。

### Step 5 — 处理取代链（如适用）
新 ADR 仍为 proposed 时只在新文件中链接「拟取代 ADR-OLDNUM」，旧文件继续 accepted，不改状态或指针。缺少批准证据时同样处理。新决策正式 accepted 且明确替代关系后，先核对旧决策仍生效，再在同一变更中联动更新并验证。
- 旧文件 `status: accepted` → `superseded`
- 旧文件 `superseded-by: "ADR-{NEWNUM}"`
- 新文件正文 Context 里说明「取代 ADR-{OLDNUM}，因为……」

生效后核对受影响的总体设计、分层、模块、关键流程、数据、接口或横切设计。按授权在相关章节链接 ADR，ADR 中链接权威设计位置，避免复制整段规则。当前设计只写已落地事实；已接受但尚未实施时，记录迁移范围和临时约束。提案不改变现行设计。同步本次工作记录中的已验证落点，归档不能移走唯一的决策依据。单次打包不触发架构决策。

### Step 6 — 验证
```bash
# 运行项目原生 docs:check 入口，例如：
npm run docs:check
make docs-check
just docs-check
task docs:check
scripts/docs/check.sh

ls docs/20-architecture/decisions/   # 确认序号无重复且新号为历史最大值 + 1
```
`task docs:check` 同样仅限已采用 go-task 的 Go 项目。

## 完成判据

- 文件名 `NNNN-中文短标题.md`，序号无重复且只增不减。
- frontmatter 含 `adr / status / date / superseded-by`。
- 智能体边界 ADR 额外含 `decision-ids / policy-impact`，且批准依据不是普通会话确认。
- 四段正文非空（至少 Context + Decision 有实质内容）。
- 提案未改旧 ADR。已接受的替代决策完成双向引用，取代链目标存在、编号递增且不指向提案。

## 详细模板与写法

ADR 模板全文、四段写作指引、触发条件详述见 `references/ADR模板.md`——按需读取。
