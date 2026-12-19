# 🤖 {{PROJECT_NAME}} — Agent 协作行为准则与软件工程规范 (AGENTS.md)

> **文档状态**：`现行 📌`  
> **文档定位**：本项目最高工程治理宪章（SSOT），所有参与本项目的 AI Agent 开工前必须完整阅读并无条件服从。  
> **更新时间**：{{CURRENT_DATE}}  

---

## 一、项目定位与物理路径矩阵（SSOT）

本项目为 **{{PROJECT_NAME}}**，主要功能为：{{PROJECT_DESCRIPTION}}。

```
+-----------------------------------------------------------------------------------+
|                            核心物理路径矩阵 (绝对基准)                            |
+-----------------------------------------------------------------------------------+
| 本项目开发根目录     | {{PROJECT_ROOT_PATH}}                                      |
+-----------------------------------------------------------------------------------+
```

### 多 Agent 代码工作区隔离（硬规则）

- **主工作目录只做协调，不做施工**：多个 Agent 不得在同一个本地目录里同时修改源码。
- **每个任务使用独立 Git worktree**：开工前在项目根目录运行隔离工作区脚本（脚本在 `scripts/` 下，Windows 用 PowerShell，Linux/macOS/Git Bash 用 Bash）：
  - Windows：`pwsh -NoProfile -File .\scripts\new-agent-worktree.ps1 -TaskName "..." -AgentName "..."`
  - Linux/macOS/Git Bash：`bash ./scripts/new-agent-worktree.sh --task-name "..." --agent-name "..."`
  - 之后只在脚本输出的目录内读写和运行开发命令。
- **看板锁不是文件隔离**：`docs/handoff/ACTIVE_TASKS.md` 只记录任务状态，不能替代 worktree；不能因为看板显示空闲就直接在主目录开工。
- **基线必须是已提交 commit**：不得把主目录中别人的未提交文件当作本任务依赖或验收依据。

### 干净快照可复现（硬规则）

- **验证命令不依赖被忽略目录、未提交文件或本机残留缓存**：`node_modules`、`.temp` 等目录在干净 worktree 中可能不存在，需要临时目录时由脚本自己创建（系统临时目录或自己创建的目录）并在结束时清理。
- **文本换行必须固定**：项目里只要有哈希、大小或逐字节比较（如资源校验、快照测试），必须在 `.gitattributes` 中为文本固定 `text eol=lf`，并把图片、压缩包、字体等标为 `binary`。
- **Windows 上必须用干净 worktree 复验一次**：不能只在主目录跑通就宣布完成。

---

## 二、源码与文档存储目录规范（绝对铁律）

### 1. 严禁根目录文件污染
- **绝对禁止**在工程根目录下随意创建未分类的临时脚本、测试文件或散落的 Markdown 记录。
- 根目录只允许保留标准配置文件以及全局入口规范文件（`AGENTS.md`, `CLAUDE.md`, `README.md`）。

### 2. 源码开发目录划分
所有功能源码严格按照软件工程分层存放于 `src/`、`scripts/`、`test/` 等目录。

### 3. 项目文档严格分类落盘目录（`docs/`）
```text
docs/
├── design/       # 📐 架构设计、核心协议、时序流转规范
├── decisions/    # ⚖️ 架构决策记录 (ADR)，记录“为什么这么做”与防踩坑底线
├── dev/          # 🛠️ 开发者手册、本地环境对齐与维护运维 SOP
├── handoff/      # 🤝 跨 Agent 实时任务交接、动态状态看板 (ACTIVE_TASKS.md)
├── review/       # 🔍 多 Agent 架构审计、一致性核验与证据链报告
├── plans/        # 📋 实施方案与里程碑计划书（历史计划归档区）
├── archive/      # 🗄️ 历史淘汰、已作废或重构替代的文档物理隔离区
└── assets/       # 🖼️ 系统架构图、UI 截图与设计视觉素材
```

### 4. 临时文件专属目录（`.temp/`）
- 测试输出、临时中间文件等**必须且只能存放在 `.temp/` 目录下**。使用后应主动清理。
- `.temp/` 被 `.gitignore` 忽略，**不得作为验证命令的前置依赖**（干净 worktree 中不会有它）。

---

## 三、文档生命周期三态标准（Three-State Standard）

所有参与本项目的 Agent 和人类开发者必须严格执行文档三态管理。每篇文档头部必须带有标准元数据块：

```markdown
> **文档状态**：`现行 📌` | `已归档 🗄️` | `已作废 ⛔`
> **文档编号**：docs/<category>/<filename>.md
> **最后修订**：YYYY-MM-DD | 修订 Agent: <AgentName>
```

1. **现行 📌** —— 「这是真的，放心用」 当前唯一有效的真实事实，直接引用照办。
2. **已归档 🗄️** —— 「历史文物，只看不用」 历史记录，保留查因，严禁作为现行依据。
3. **已作废 ⛔** —— 「错的，碰都别碰」 内容失效或有害，任何引用均视为违规。

---

## 四、多 Agent 协作工作流与完工定义（DoD）

### 完工定义（Definition of Done, DoD）铁律
任何 Agent 宣称“任务完成”前，必须完成以下检查，否则视为**交付未完成**：
1. [ ] **工作区隔离**：任务在独立 Git worktree 中完成，主目录未参与施工；
2. [ ] **完整提交**：在任务 worktree 中运行完整提交脚本，由 `git add -A` 提交整个任务，不能手动挑文件：
   - Windows：`pwsh -NoProfile -File .\scripts\finish-agent-worktree.ps1 -CommitMessage "..."`
   - Linux/macOS/Git Bash：`bash ./scripts/finish-agent-worktree.sh --commit-message "..."`
3. [ ] **干净快照构建无错**：从目标 commit 新建的临时 worktree 构建成功，产物无报错；
4. [ ] **干净快照测试全绿**：在同一个临时 worktree 中全量自动化测试用例 100% Pass；
5. [ ] **动态看板交接**：已在 `docs/handoff/ACTIVE_TASKS.md` 记录本次交付物、修改文件清单与后续待办；
6. [ ] **重大决策落盘**：若涉及架构变动或避坑设计，已在 `docs/decisions/` 沉淀对应 ADR；
7. [ ] **文档三态更新**：受影响文档的状态标记与内容已同步更新，无矛盾冲突。

提交后的构建、typecheck 和测试必须通过 verify 脚本在目标 commit 的干净 worktree 中执行；当前工作目录里存在但尚未提交的文件不算验收证据：
- Windows：`pwsh -NoProfile -File .\scripts\verify-committed.ps1 -SetupCommand "..." -VerificationCommand "...", "..."`
- Linux/macOS/Git Bash：`bash ./scripts/verify-committed.sh --setup-command "..." --verification-command "..." --verification-command "..."`

---

## 五、Agent 对话回复铁律

每次回复用户**必须用大白话、不讲废话**，且**必须包含以下 3 个问题**（若用户要求 4 项则按用户要求）：

1. **我（Agent）做了什么？**
2. **我（Agent）下一步做什么？**
3. **需要 Boss（Human）做什么？**
4. **描述任务和改动时必须说清四件事**：
   - **改哪一处**：直接说页面、按钮、列表、接口或用户操作，不许只报内部编号。
   - **现在是什么**：说清当前实际表现或问题。
   - **改成什么**：说清修改后的具体表现。
   - **改完什么后果**：说清用户能感知的好处、风险、限制或副作用。
5. **禁止使用内部编号和方案代号糊弄用户**：如 `A01`、`B01`、`C01`、`S1-A`、`Stage 1`、`Phase 0`、会话编号、任务编号等，不得作为任务名称、主要说明或验收结论。文件路径、接口路径和行号只能作为证据附注，不能代替大白话说明。
6. **派单、交接和汇报同样遵守**：新窗口提示词可以先给必要文件路径，但必须同时用上述四件事讲清工作，不得让执行 Agent 只能靠猜代号理解需求。