# 🤝 多 Agent 协同动态任务看板与交接本 (ACTIVE_TASKS.md)

> **文档状态**：`现行 📌`  
> **文档编号**：`docs/handoff/ACTIVE_TASKS.md`  
> **所属系统**：{{PROJECT_NAME}} 多 Agent 协同中心  
> **最后修订**：{{CURRENT_DATE}} | 修订 Agent: {{AGENT_NAME}}  

---

## 一、当前全局运行状态 (Live State)

```text
[ 当前全局状态 ]: 🟢 IDLE (空闲，无正在运行的锁，可承接新任务)
[ 当前活动 Agent ]: 无 (None)
[ 当前锁定任务 ]: 无 (None)
[ 分支基线 ]: main
[ 最近构建状态 ]: ✅ Pass
[ 单元测试状态 ]: ✅ Pass
```

### AgentMCP 实时状态（自动刷新）

> 下方标记块由 `scripts/sync-agentmcp-status.mjs` 自动刷新（数据来自 AgentMCP Hub `GET /projects/parallel-status`），**不要手工编辑块内内容**；标记块以外的内容照常手工维护，脚本不会改动。

<!-- AGENTMCP:LIVE_STATE:START -->
> 🤖 **AgentMCP 实时状态**（由 `scripts/sync-agentmcp-status.mjs` 自动刷新，请勿手工编辑本区块；块外内容照常手工维护）
>
> - 当前状态：尚未刷新（运行 `node scripts/sync-agentmcp-status.mjs --project-path .` 获取 Hub 实时状态）
<!-- AGENTMCP:LIVE_STATE:END -->

---

## 二、新 Agent 入场操作指南 (开工协议)

1. **确认物理隔离**：不得在项目主目录施工；先在项目根目录运行隔离工作区脚本，后续所有代码修改只发生在输出目录：
   - Windows：`pwsh -NoProfile -File .\scripts\new-agent-worktree.ps1 -TaskName "..." -AgentName "..."`
   - Linux/macOS/Git Bash：`bash ./scripts/new-agent-worktree.sh --task-name "..." --agent-name "..."`
2. **认领任务**：
   - 将上述 `[ 当前全局状态 ]` 从 `🟢 IDLE` 改为 `🟡 IN_PROGRESS`；
   - 填写 `[ 当前活动 Agent ]` 与 `[ 当前锁定任务 ]`；
3. **查阅避坑**：
   - 检查 `docs/decisions/` 中的架构决策记录（ADR），防止误改核心防御逻辑；
4. **收工交付（DoD）**：
   - 先运行完整提交脚本，用 `git add -A` 提交 worktree 的全部变更：
     - Windows：`pwsh -NoProfile -File .\scripts\finish-agent-worktree.ps1 -CommitMessage "..."`
     - Linux/macOS/Git Bash：`bash ./scripts/finish-agent-worktree.sh --commit-message "..."`
   - 再运行 verify 脚本，在提交快照的临时 worktree 中执行依赖安装、构建、typecheck 与单元测试（验证命令不得依赖被忽略目录或未提交文件）：
     - Windows：`pwsh -NoProfile -File .\scripts\verify-committed.ps1 -SetupCommand "..." -VerificationCommand "...", "..."`
     - Linux/macOS/Git Bash：`bash ./scripts/verify-committed.sh --setup-command "..." --verification-command "..." --verification-command "..."`
   - 在下方【三、最近交接历史 (Recent Handoffs)】追加一条交付记录；
   - 将 `[ 当前全局状态 ]` 改回 `🟢 IDLE` 并提交 Git。

---

## 三、最近交接历史 (Recent Handoffs)

### 📌 {{CURRENT_DATE}} — {{AGENT_NAME}} (初始化脚手架建立)
- **交付目标**：项目工程化脚手架建立，建立“三位一体”多 Agent 协作体系与文档三态规范。
- **涉及核心文件**：`AGENTS.md`, `CLAUDE.md`, `docs/` 目录全家桶。
- **遗留待办 / 提示**：项目基础治理已就绪，可开始承接首批业务需求。

---

## 四、待办任务池 (Backlog)

| 优先级 | 任务主题 | 涉及模块 | 说明 / 触发条件 |
| :--- | :--- | :--- | :--- |
| **P1** | 首期核心业务功能开发 | `src/` | 初始化后的第一个业务迭代 |