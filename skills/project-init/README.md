# 🛠️ Project Init Skill (多 Agent 软件工程规约脚手架)

> **适用场景**：任何新项目创建、新仓库开荒、旧工程多 Agent 协同标准化改造时使用。
> **平台**：Windows（PowerShell 7+，无需 bash）与 Linux / macOS / Git Bash / WSL（Bash）均可使用，两套脚本行为等价。

---

## 🌟 核心价值

解决多 Agent 协同（Antigravity、Claude Code、Qoder、Cursor、Trae 等）在同一个工程中作业时的**三无问题**，并防止共享脏目录造成漏提交和假绿灯：

- **无状态感知** ➡️ 引入 `docs/handoff/ACTIVE_TASKS.md` 动态看板（当前谁在干、交付了啥、下一步做啥）；
- **无历史避坑** ➡️ 引入 `docs/decisions/` 架构决策记录（ADR，写明“为什么这么做”，设立不可推翻的技术底线）；
- **无收工规约** ➡️ 引入 `AGENTS.md` 与 DoD 完工红线（未改看板、未沉淀 ADR 视为交付未完成）；
- **共享脏目录** ➡️ 每个任务独立 Git worktree，完整 `git add -A` 提交，并在提交快照的临时干净 worktree 中验收；
- **干净快照可复现** ➡️ 固定的 `.gitattributes` 换行规则 + 不依赖被忽略目录的验证方式，避免本机过、干净检出挂。

---

## 📁 技能目录结构

```text
skills/project-init/
├── SKILL.md                              # 核心 Skill 规则定义（Agent 执行遵循标准）
├── README.md                             # 本说明文档
├── CHANGELOG.md                          # 变更日志
├── references/
│   ├── governance.md                     # 多 Agent 治理指南
│   └── clean-snapshot-checklist.md       # 干净快照可复现必检清单
├── templates/                            # 脚手架标准模板库
│   ├── AGENTS.template.md                # 项目治理宪章模板
│   ├── CLAUDE.template.md                # CLI Agent 引导入口模板
│   ├── ACTIVE_TASKS.template.md          # 动态任务看板模板
│   └── ADR.template.md                   # 架构决策记录 ADR 模板
└── scripts/                              # 自动化辅助脚本（Bash 与 PowerShell 各一份）
    ├── init-project.sh / .ps1            # 一键脚手架初始化脚本
    ├── new-agent-worktree.sh / .ps1      # 为 Agent 任务创建独立 Git worktree
    ├── finish-agent-worktree.sh / .ps1   # 完整暂存并提交当前 Agent worktree
    └── verify-committed.sh / .ps1        # 在提交快照中执行干净验收
```

初始化完成后，三个辅助脚本（`.sh` 与 `.ps1`）会被复制到目标项目的 `scripts/` 目录；`templates/` 留在技能目录里用于渲染初始文档，不需要复制进业务项目。

---

## 🚀 快速初始化目标项目

在目标新项目根目录下运行（把 `<技能目录>` 替换为本目录的实际路径）：

Windows（PowerShell 7+，不需要 bash）：

```powershell
pwsh -NoProfile -File "<技能目录>\scripts\init-project.ps1" -ProjectName "my-project" -ProjectDescription "项目说明"
```

Linux / macOS / Git Bash：

```bash
bash "<技能目录>/scripts/init-project.sh" --project-name "my-project" --project-description "项目说明"
```

初始化会生成 `AGENTS.md`、`CLAUDE.md`、`docs/handoff/ACTIVE_TASKS.md`、`docs/decisions/01-adr-initial-architecture.md`，补齐 `docs/` 与 `scripts/` 目录，复制辅助脚本，并在缺少时生成 `.gitattributes` 与 `.gitignore`（已存在的文件不覆盖）。

随后提交初始脚手架（新仓库必须先有这个提交，隔离工作区才能从 `HEAD` 拉出包含脚本的干净基线）：

```powershell
git add -A
git commit -m "chore: initialize multi-agent project scaffold"
```

也可以直接在 Agent 会话中输入：
> **“请使用 project-init 技能为当前项目搭建工程规范与交接看板。”**

---

## 多 Agent 日常使用

初始化并提交脚手架后，每个 Agent 先在项目根目录执行（脚本已复制到项目 `scripts/` 下）：

Windows（PowerShell）：

```powershell
pwsh -NoProfile -File .\scripts\new-agent-worktree.ps1 -TaskName "reader-tools" -AgentName "YourAgent"
```

Linux / macOS / Git Bash：

```bash
bash ./scripts/new-agent-worktree.sh --task-name "reader-tools" --agent-name "YourAgent"
```

Agent 只进入脚本输出的 `Path` 目录工作。完成修改后在该目录内执行：

Windows（PowerShell）：

```powershell
pwsh -NoProfile -File .\scripts\finish-agent-worktree.ps1 -CommitMessage "feat: complete reader tools"

pwsh -NoProfile -File .\scripts\verify-committed.ps1 `
  -SetupCommand "npm ci" `
  -VerificationCommand "npm run typecheck", "npm test"
```

Linux / macOS / Git Bash：

```bash
bash ./scripts/finish-agent-worktree.sh --commit-message "feat: complete reader tools"

bash ./scripts/verify-committed.sh \
  --setup-command "npm ci" \
  --verification-command "npm run typecheck" \
  --verification-command "npm test"
```

验证脚本从目标 commit 在系统临时目录创建临时干净 worktree（成功或失败都会自动删除），所以主目录中未提交的文件、被忽略的目录都不会被测试“借用”。没有 Node 的工程把 `--setup-command` / `-SetupCommand` 和 `--verification-command` / `-VerificationCommand` 换成自己的安装、构建和测试命令即可。

---

## ✅ 干净快照可复现必检清单

- 验证命令不得依赖被 `.gitignore` 忽略的目录（如 `.temp/`、`node_modules/`）、未提交文件或本机残留缓存；临时目录由脚本自己创建并在结束时清理。
- 项目里只要有哈希、大小或逐字节比较，必须在 `.gitattributes` 固定文本换行（如 `* text=auto` + `*.json text eol=lf`），并把图片等二进制文件标为 `binary`。
- Windows 上必须专门用干净 worktree 复验一次（运行 `verify-committed.ps1` 或 Git Bash 下的 `verify-committed.sh`）。

完整清单、原理和自查命令见 [`references/clean-snapshot-checklist.md`](./references/clean-snapshot-checklist.md)。

---

## 平台说明

- **Windows**：使用 `.ps1` 脚本，需要 PowerShell 7+（`pwsh`），不要求安装 bash。
- **Linux / macOS / Git Bash / WSL**：使用 `.sh` 脚本（Bash）。
- 两套脚本参数语义一致、行为等价；`.ps1` 在非 Windows 平台运行需要安装 PowerShell 7+。
- 若在非 Windows 平台想用 `.ps1`，或在 Windows 的 Git Bash 中想用 `.sh`，都可以，脚本各自独立完成同样的检查与清理。