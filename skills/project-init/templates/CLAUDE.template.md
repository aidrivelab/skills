# CLAUDE.md - Agent 指引入口

> **文档状态**：`现行 📌`  
> **更新时间**：{{CURRENT_DATE}}  

欢迎进入 **{{PROJECT_NAME}}** 工程。参与本项目的任何 AI Agent（包括 Claude Code、Antigravity、Qoder 等）必须无条件遵守项目根目录的最高工程治理规范：

👉 **[AGENTS.md](AGENTS.md)**

### 开工速查红线：
1. **查阅实时看板**：开工前必须首先阅读 `docs/handoff/ACTIVE_TASKS.md`，了解当前状态与上一个 Agent 的交付物。
2. **遵守文档三态**：
   - `现行 📌`：有效规范，照此办理；
   - `已归档 🗄️`：历史背景，只看不用，严禁当做现行依据；
   - `已作废 ⛔`：错误废弃，严禁触碰引用。
3. **交付前必跑验证**：执行项目构建与全量测试。
4. **主目录不施工**：先运行隔离工作区脚本，只在独立 worktree 中修改代码：
   - Windows：`pwsh -NoProfile -File .\scripts\new-agent-worktree.ps1 -TaskName "..." -AgentName "..."`
   - Linux/macOS/Git Bash：`bash ./scripts/new-agent-worktree.sh --task-name "..." --agent-name "..."`
5. **完整提交再验收**：用完整提交脚本执行 `git add -A` 并提交，再用 verify 脚本在干净提交快照中跑安装、typecheck、build、test：
   - Windows：`pwsh -NoProfile -File .\scripts\finish-agent-worktree.ps1 -CommitMessage "..."`，然后 `pwsh -NoProfile -File .\scripts\verify-committed.ps1 -SetupCommand "..." -VerificationCommand "..."`
   - Linux/macOS/Git Bash：`bash ./scripts/finish-agent-worktree.sh --commit-message "..."`，然后 `bash ./scripts/verify-committed.sh --setup-command "..." --verification-command "..."`
   - 验证命令不得依赖 `.temp/` 等被忽略目录或未提交文件；有逐字节哈希/比较的项目必须用 `.gitattributes` 固定文本换行。
6. **收工必更新**：更新 `docs/handoff/ACTIVE_TASKS.md` 并提交。