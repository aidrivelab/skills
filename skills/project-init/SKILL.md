---
name: project-init
display_name: 多 Agent 项目初始化
display_name_en: Multi-Agent Project Initialization
description: Use when initializing a project, scaffolding multi-agent governance, isolating agent workspaces, or preventing missing commits and dirty-worktree false positives. Provides both Bash and PowerShell scripts.
description_zh: 用于初始化项目、搭建多 Agent 协作规范、隔离 Agent 工作区，并防止依赖漏提交和脏目录假验收；提供行为等价的 Bash 与 PowerShell 双版本脚本，Windows 无 bash 环境可只用 pwsh 跑通全流程。
description_en: Initialize multi-agent project governance, isolate agent worktrees, and verify committed snapshots before delivery. Includes equivalent Bash and PowerShell scripts.
examples_zh:
  - 初始化当前项目的多 Agent 协作规范
  - 为项目生成治理宪章、任务看板和架构决策模板
  - 解决多个 Agent 共用目录导致的漏提交和假绿灯问题
  - 在 Windows 上用 PowerShell 走通初始化、隔离工作区、完整提交和干净快照验收
examples_en:
  - Initialize multi-agent project governance
  - Generate governance charter and task board
  - Prevent missing commits and false positives
  - Run the full worktree and clean-snapshot verification flow on Windows with PowerShell
version: 1.1.0
license: MIT
metadata:
  author: AIDriveLab
  website: https://www.pcfox.cn
  category: 开发工具
  tags: [项目管理, 协作, 开发流程, 治理, worktree, powershell, bash]
---

# 多 Agent 项目初始化

## 核心功能

为多 Agent 协作项目提供标准化的初始化模板、治理框架和隔离工作区脚本，解决 Agent 协作中的漏提交、脏目录假验收问题，并保证交付物在干净提交快照里可复现。

## 解决的问题

1. **漏提交问题**：Agent 工作在不同目录，忘记提交关键文件
2. **假验收问题**：本地测试通过，但未提交的更改、被忽略目录或本机缓存被测试“借用”
3. **协作混乱**：多个 Agent 没有统一的规范和沟通机制
4. **Windows 无法使用**：只有 bash 脚本，Windows 没有 bash 时跑不起来
5. **换行差异导致校验失败**：Windows 检出把文本转成 CRLF，按字节计算的哈希/校验在干净快照里失败

## 技能内容

```text
skills/project-init/
├── SKILL.md                              # 本文件
├── README.md                             # 使用说明
├── CHANGELOG.md                          # 变更日志
├── references/
│   ├── governance.md                     # 多 Agent 治理指南
│   └── clean-snapshot-checklist.md       # 干净快照可复现必检清单
├── templates/
│   ├── AGENTS.template.md                # 项目治理宪章模板
│   ├── CLAUDE.template.md                # Agent 指引入口模板
│   ├── ACTIVE_TASKS.template.md          # 动态任务看板模板
│   └── ADR.template.md                   # 架构决策记录模板
└── scripts/
    ├── init-project.sh / .ps1            # 初始化项目脚手架
    ├── new-agent-worktree.sh / .ps1      # 创建隔离 Agent worktree
    ├── finish-agent-worktree.sh / .ps1   # 完整暂存并提交当前 worktree
    └── verify-committed.sh / .ps1        # 在干净提交快照中验收
```

## 环境要求

- 必须已安装 Git。
- **Windows**：PowerShell 7+（命令 `pwsh`）。不需要安装 bash，全套流程都可用 `.ps1` 脚本完成。
- **Linux / macOS / Git Bash / WSL**：Bash。脚本无需额外依赖。
- 两套脚本参数语义一致、行为等价；初始化脚本会把 `.sh` 和 `.ps1` 两套辅助脚本都复制到目标项目的 `scripts/` 目录。

## 完整使用步骤

以下命令里的 `<技能目录>` 指本 `project-init` 技能所在目录（例如解压后的 `skills/project-init`），目标项目根目录指要初始化的项目目录。

### 第 1 步：初始化项目（在目标项目根目录执行）

Windows（PowerShell）：

```powershell
pwsh -NoProfile -File "<技能目录>\scripts\init-project.ps1" -ProjectName "my-project" -ProjectDescription "项目说明"
```

Linux / macOS / Git Bash：

```bash
bash "<技能目录>/scripts/init-project.sh" --project-name "my-project" --project-description "项目说明"
```

`-ProjectName` / `--project-name` 和 `-ProjectDescription` / `--project-description` 可省略（默认取当前目录名和 `Multi-agent collaboration project`）。

初始化会创建并生成：

- 目录：`docs/handoff`、`docs/decisions`、`docs/design`、`docs/dev`、`docs/review`、`docs/plans`、`docs/archive`、`docs/assets`、`scripts`、`.temp`
- 文档：`AGENTS.md`、`CLAUDE.md`、`docs/handoff/ACTIVE_TASKS.md`、`docs/decisions/01-adr-initial-architecture.md`（已存在的文件会跳过，不覆盖）
- 脚本：把 `new-agent-worktree`、`finish-agent-worktree`、`verify-committed` 的 `.sh` 和 `.ps1` 版本复制到目标项目 `scripts/`（已存在的脚本会跳过）
- 配置：缺少 `.gitattributes` 时生成通用换行/二进制规则；缺少 `.gitignore` 时生成忽略 `.temp/` 的规则。若两个文件已存在，会跳过并提示人工核对。

### 第 2 步：提交初始脚手架

新仓库还没有提交，而隔离工作区默认从 `HEAD` 创建，所以先把第 1 步生成的文件提交（已有仓库按正常分支流程提交即可）：

```powershell
git add -A
git commit -m "chore: initialize multi-agent project scaffold"
```

### 第 3 步：创建隔离工作区（在项目根目录执行）

Windows（PowerShell）：

```powershell
pwsh -NoProfile -File .\scripts\new-agent-worktree.ps1 -TaskName "reader-tools" -AgentName "YourAgent"
```

Linux / macOS / Git Bash：

```bash
bash ./scripts/new-agent-worktree.sh --task-name "reader-tools" --agent-name "YourAgent"
```

脚本会在 `<项目目录>.agent-worktrees/` 下创建独立 worktree 和新分支，并打印 `Path` / `Branch` / `Base`。之后**只进入脚本输出的 Path 目录内改文件**，不要在项目主目录施工。可选参数：

- `-BaseRef <REF>` / `--base-ref <REF>`：指定基线，默认 `HEAD`
- `-WorktreeRoot <PATH>` / `--worktree-root <PATH>`：指定 worktree 存放目录

### 第 4 步：在隔离工作区修改文件

进入第 3 步输出的目录，正常编辑、运行开发命令。

### 第 5 步：完整提交（在隔离工作区目录内执行）

Windows（PowerShell）：

```powershell
pwsh -NoProfile -File .\scripts\finish-agent-worktree.ps1 -CommitMessage "feat: complete reader tools"
```

Linux / macOS / Git Bash：

```bash
bash ./scripts/finish-agent-worktree.sh --commit-message "feat: complete reader tools"
```

脚本会执行 `git add -A` 暂存全部变更、检查空白错误、提交并确认工作区干净；在项目主 worktree 中运行会被拒绝（主目录只做协调）。

### 第 6 步：干净快照验收（在隔离工作区目录内执行）

Windows（PowerShell）：

```powershell
pwsh -NoProfile -File .\scripts\verify-committed.ps1 `
  -SetupCommand "npm ci" `
  -VerificationCommand "npm run typecheck", "npm test"
```

Linux / macOS / Git Bash：

```bash
bash ./scripts/verify-committed.sh \
  --setup-command "npm ci" \
  --verification-command "npm run typecheck" \
  --verification-command "npm test"
```

说明：

- 脚本从目标 commit 创建临时干净 worktree，位置在**系统临时目录**（Windows 为 `%TEMP%`，Linux/macOS 为 `$TMPDIR` 或 `/tmp`），不在项目目录内落地；无论成功还是失败都会自动删除临时 worktree。
- `-SetupCommand` / `--setup-command` 可省略，通常传一条安装命令；PowerShell 多条安装步骤可写成一条用 `;` 连接的命令（如 `"npm ci; npm run build"`），Bash 重复 `--setup-command`。
- `-VerificationCommand` / `--verification-command` 必填，可传多条：PowerShell 写成 `"命令1", "命令2"`（或用空格分隔），Bash 重复 `--verification-command`。
- `-Commit <REF>` / `--commit <REF>` 可指定要验收的提交，默认 `HEAD`。
- 验证结束后如果受版本控制的文件被改动，脚本会判定失败。
- 没有 Node 的项目把示例命令换成自己的安装、构建和测试命令即可。

## 干净快照可复现必检清单

交付前逐条确认（详细说明和自查命令见 `references/clean-snapshot-checklist.md`）：

- [ ] **验证命令不得依赖被忽略目录、未提交文件或本机残留缓存**：`.temp/`、`node_modules/` 等在干净 worktree 里可能不存在；需要临时目录时由脚本自己创建（系统临时目录或自建目录），结束时清理。
- [ ] **只要有哈希、大小或逐字节比较，必须加 `.gitattributes`**：为参与比较的文本固定 `text eol=lf`，并把图片、压缩包、字体等标为 `binary`；避免 Windows 自动转 CRLF 导致 sha256 等校验失败。
- [ ] **Windows 上必须专门用干净 worktree 复验一次**：用 `verify-committed.ps1`（或 Git Bash 下的 `verify-committed.sh`）跑完整验证命令，不能只在主目录或本机缓存里跑通就宣布完成。
- [ ] **验证过程不改动受版本控制的文件**：构建/测试产物输出到临时目录或明确忽略的目录。

## 常用排查

| 现象 | 处理 |
| :--- | :--- |
| `Refusing to commit in the main worktree` | 先运行 `new-agent-worktree` 创建隔离工作区，在输出目录里再执行 `finish-agent-worktree` |
| `There are no changes to commit` | 隔离工作区里还没有改动，或改动未保存 |
| `Verification changed tracked files` | 验证命令改写了已提交文件，把产物改到临时目录或忽略目录 |
| 干净快照里报 `ENOENT` / 找不到 `.temp` 等目录 | 验证命令依赖了被忽略目录，改为由脚本自己创建临时目录；参考 `references/clean-snapshot-checklist.md` |
| Windows 上 JSON/文本 sha256 校验失败，Linux 正常 | 缺少 `.gitattributes` 换行固定，导致检出为 CRLF；补 `.gitattributes` 并 `git add --renormalize .` 后重新提交复验 |
| `Name contains no usable characters` | 任务名/Agent 名去掉特殊字符，只保留字母、数字、`_`、`.`、`-` |
| PowerShell 提示禁止运行脚本或执行策略报错 | 用 `pwsh -NoProfile -ExecutionPolicy Bypass -File .\scripts\xxx.ps1` 调用 |

## 平台支持

- Windows：`.ps1` 脚本需 PowerShell 7+（`pwsh`），不需要 bash；`.sh` 脚本在 Git Bash / WSL 下同样可用。
- Linux / macOS：使用 `.sh` 脚本（Bash）；`.ps1` 脚本需安装 PowerShell 7+ 才能运行。
- 本技能不依赖特定语言工具链，初始化产物是纯 Markdown 模板和脚本。

## 安装使用

详见 GitHub 仓库：https://github.com/aidrivelab/skills/tree/master/skills/project-init

---

**版本**: 1.1.0  
**许可证**: MIT  
**维护者**: AIDriveLab