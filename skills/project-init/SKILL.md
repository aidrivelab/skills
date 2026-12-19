---
name: aidrivelab-project-init
display_name: 多 Agent 项目初始化
display_name_en: Multi-Agent Project Initialization
description: Use when initializing a project, scaffolding multi-agent governance, isolating agent workspaces, syncing AgentMCP live parallel status into the task board, or preventing missing commits and dirty-worktree false positives. Provides equivalent Bash, PowerShell and Node.js cross-platform scripts.
description_zh: 用于初始化项目、搭建多 Agent 协作规范、隔离 Agent 工作区、同步 AgentMCP 实时并行状态到任务看板，并防止依赖漏提交和脏目录假验收；提供行为等价的 Bash、PowerShell 与 Node.js 跨平台脚本，Windows 无 bash 也可只用 pwsh/node 跑通全流程。
description_en: Initialize multi-agent project governance, isolate agent worktrees, sync AgentMCP live parallel status into the task board, and verify committed snapshots before delivery. Includes equivalent Bash, PowerShell and Node.js scripts.
examples_zh:
  - 初始化当前项目的多 Agent 协作规范与任务看板
  - 用 AgentMCP 管理隔离 worktree 并自动刷新 ACTIVE_TASKS.md 实时状态
  - 解决多个 Agent 共用目录导致的漏提交和假绿灯问题（含 Windows 仅 PowerShell 流程）
examples_en:
  - Initialize multi-agent project governance and the task board
  - Use AgentMCP worktrees and auto-refresh live status in ACTIVE_TASKS.md
  - Prevent missing commits and false positives (including Windows PowerShell-only flow)
version: 1.2.1
license: MIT
metadata:
  author: AIDriveLab
  website: https://www.pcfox.cn
  category: 开发工具
  tags: [项目管理, 协作, 开发流程, 治理, worktree, powershell, bash, agentmcp, nodejs]
---

# 多 Agent 项目初始化

## 核心功能

为多 Agent 协作项目提供标准化的初始化模板、治理框架、隔离工作区脚本和 AgentMCP 实时状态同步能力，解决 Agent 协作中的漏提交、脏目录假验收、白板锁状态靠手工维护易失真等问题，并保证交付物在干净提交快照里可复现。

## 解决的问题

1. **漏提交问题**：Agent 工作在不同目录，忘记提交关键文件
2. **假验收问题**：本地测试通过，但未提交的更改、被忽略目录或本机缓存被测试“借用”
3. **协作混乱**：多个 Agent 没有统一的规范和沟通机制
4. **Windows 无法使用**：只有 bash 脚本，Windows 没有 bash 时跑不起来
5. **换行差异导致校验失败**：Windows 检出把文本转成 CRLF，按字节计算的哈希/校验在干净快照里失败
6. **白板状态失真**：`ACTIVE_TASKS.md` 里的运行状态靠手工维护，容易和 AgentMCP 真实锁状态不一致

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
│   ├── ACTIVE_TASKS.template.md          # 动态任务看板模板（含 AgentMCP 实时状态标记块）
│   └── ADR.template.md                   # 架构决策记录模板
└── scripts/
    ├── init-project.sh / .ps1            # 初始化项目脚手架
    ├── new-agent-worktree.sh / .ps1      # 创建隔离 Agent worktree
    ├── finish-agent-worktree.sh / .ps1   # 完整暂存并提交当前 worktree
    ├── verify-committed.sh / .ps1        # 在干净提交快照中验收
    └── sync-agentmcp-status.mjs / .sh / .ps1  # 同步 AgentMCP 实时状态到看板标记块（跨平台）
```

## 环境要求

- 必须已安装 Git。
- **Windows**：PowerShell 7+（命令 `pwsh`）。不需要安装 bash，全套流程都可用 `.ps1` 脚本或 AgentMCP 完成。
- **Linux / macOS / Git Bash / WSL**：Bash。脚本无需额外依赖。
- **同步看板状态**：Node.js 18+（`node`），仅 `sync-agentmcp-status.mjs` 需要。
- **AgentMCP（可选）**：默认 Hub API 为 `http://127.0.0.1:8201/api/v1`，可用 `--hub-url` 或环境变量 `AGENTMCP_HUB_URL` 覆盖；Hub 未启动时同步脚本会写“离线/状态未知”并保留上次内容。
- Bash、PowerShell、Node 三套脚本行为等价；初始化脚本会把辅助脚本（`.sh`、`.ps1`、`.mjs`）都复制到目标项目的 `scripts/` 目录。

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
- 文档：`AGENTS.md`、`CLAUDE.md`、`docs/handoff/ACTIVE_TASKS.md`（含 `<!-- AGENTMCP:LIVE_STATE:START -->` / `END` 标记块）、`docs/decisions/01-adr-initial-architecture.md`（已存在的文件会跳过，不覆盖）
- 脚本：把 `new-agent-worktree`、`finish-agent-worktree`、`verify-committed` 的 `.sh` 和 `.ps1` 版本，以及 `sync-agentmcp-status.mjs` / `.sh` / `.ps1` 复制到目标项目 `scripts/`（已存在的脚本会跳过）
- 配置：缺少 `.gitattributes` 时生成通用换行/二进制规则；缺少 `.gitignore` 时生成忽略 `.temp/` 的规则。若两个文件已存在，会跳过并提示人工核对。

### 第 2 步：提交初始脚手架

新仓库还没有提交，而隔离工作区默认从 `HEAD` 创建，所以先把第 1 步生成的文件提交（已有仓库按正常分支流程提交即可）：

```powershell
git add -A
git commit -m "chore: initialize multi-agent project scaffold"
```

### 第 3 步：提交计划前先查并行状态并刷新白板（推荐）

在项目根目录执行同步脚本，它会请求 AgentMCP `GET /projects/parallel-status`，只更新 `docs/handoff/ACTIVE_TASKS.md` 标记块内的实时状态（Hub 版本/在线状态、锁状态、当前工单、排队数、主工作区未提交改动数、同仓库其他 worktree 在途工单数、是否可并行及原因/建议、刷新时间）。标记块外的手工内容不会被改动。

```powershell
# Windows（PowerShell 包装脚本或直接 node，二者等价）
pwsh -NoProfile -File .\scripts\sync-agentmcp-status.ps1 --project-path . --files "src/a.ts,docs/b.md"
node .\scripts\sync-agentmcp-status.mjs --project-path . --files "src/a.ts,docs/b.md"

# 离线降级自检（不请求 Hub，验证“AgentMCP 离线/状态未知”写入且保留上次内容）
node .\scripts\sync-agentmcp-status.mjs --project-path . --offline-check
```

Linux / macOS / Git Bash：

```bash
bash ./scripts/sync-agentmcp-status.sh --project-path . --files "src/a.ts,docs/b.md"
node ./scripts/sync-agentmcp-status.mjs --project-path . --files "src/a.ts,docs/b.md"
```

参数说明：

| 参数 | 说明 |
| :--- | :--- |
| `--project-path <路径>` | 目标项目目录，默认当前目录；白板固定为 `<项目>/docs/handoff/ACTIVE_TASKS.md` |
| `--hub-url <URL>` | AgentMCP Hub API 基地址，默认 `http://127.0.0.1:8201/api/v1`（也可用环境变量 `AGENTMCP_HUB_URL`） |
| `--files <a,b,...>` | 本单元计划改动的文件列表，逗号分隔，可重复传入；用于 `PATH_OVERLAP_RISK` 重叠检查 |
| `--offline-check` | 不请求 Hub，强制按离线模式刷新白板（用于验证 Hub 未启动时的降级行为） |
| `--timeout-ms <毫秒>` | 请求 Hub 的超时时间，默认 `3000` |
| `-h` / `--help` | 显示用法 |

行为约定：

- **幂等更新**：重复运行只替换标记块，不会复制出多个块；块外内容逐字节保持不变。
- **Hub 离线/请求失败**：写入 `⚠️ AgentMCP 离线/状态未知`，并在块内 `<!-- AGENTMCP:PREV_SNAPSHOT:START -->` / `END` 之间保留上次刷新内容；退出码仍为 0，不报错、不破坏白板（只有参数错误或写文件失败才返回非 0）。
- **白板缺标记块**：不会改动原有内容，在文件末尾追加一个完整标记块；文件不存在时会自动创建。
- **仅刷新状态，不改计划**：脚本不会修改 `ACTIVE_TASKS.md` 里的手工记录（认领信息、交接历史、待办池等），也不会改动任何业务计划文档。

### 第 4 步：创建隔离工作区（在项目根目录执行）

两种方式等价，任选其一：

**方式 A：project-init 脚本**

Windows（PowerShell）：

```powershell
pwsh -NoProfile -File .\scripts\new-agent-worktree.ps1 -TaskName "reader-tools" -AgentName "YourAgent"
```

Linux / macOS / Git Bash：

```bash
bash ./scripts/new-agent-worktree.sh --task-name "reader-tools" --agent-name "YourAgent"
```

**方式 B：AgentMCP（Windows 无 bash 推荐）**

- MCP 工具：`manage_agent_worktree(action:"create", project_path:"<主项目路径>", task_name:"reader-tools", agent_name:"YourAgent")`
- REST：`POST http://127.0.0.1:8201/api/v1/projects/worktrees`，JSON 体 `{"projectPath":"<主项目路径>","taskName":"reader-tools","agentName":"YourAgent"}`（可选 `baseRef`）

两种方式都会在主仓库同级 `<仓库名>.agent-worktrees/<task>-<agent>-<时间戳>` 创建独立 worktree 和新分支 `agent/<agent>/<task>-<时间戳>`，并返回 `worktreePath`（脚本版为 `Path`）、`branch`、`baseCommit`（脚本版为 `Base`）以及主工作区脏基线告警（`dirtyBaselineCount` / `warning`）。之后**只进入返回的 worktree 目录内改文件**，不要在项目主目录施工。

### 第 5 步：在隔离工作区修改文件

进入第 4 步返回的 worktree 目录，正常编辑、运行开发命令。AgentMCP 派单时把 `project_path` 指向该 `worktreePath`（不要指向主仓库），并在 `files` / `relevantFiles` 中声明本单元计划改动的文件。

### 第 6 步：完整提交（在隔离工作区目录内执行）

Windows（PowerShell）：

```powershell
pwsh -NoProfile -File .\scripts\finish-agent-worktree.ps1 -CommitMessage "feat: complete reader tools"
```

Linux / macOS / Git Bash：

```bash
bash ./scripts/finish-agent-worktree.sh --commit-message "feat: complete reader tools"
```

或使用 AgentMCP：

- MCP：`manage_agent_worktree(action:"finish", worktree_path:"<worktreePath>", message:"feat: complete reader tools")`
- REST：`POST /api/v1/projects/worktrees/finish`，JSON 体 `{"worktreePath":"<worktreePath>","message":"feat: complete reader tools"}`

脚本与 AgentMCP 都会执行 `git add -A` 提交 worktree 全部改动并返回 commit；脚本版会拒绝在项目主 worktree 中运行（主目录只做协调）。

### 第 7 步：干净快照验收（在隔离工作区目录内执行）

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

或使用 AgentMCP：

- MCP：`manage_agent_worktree(action:"verify", project_path:"<worktreePath>", commit:"<commit>", setup_commands:["npm ci"], verification_commands:["npm run typecheck","npm test"])`
- REST：`POST /api/v1/projects/worktrees/verify`，JSON 体 `{"projectPath":"<worktreePath>","commit":"<commit>","setupCommands":["npm ci"],"verificationCommands":["npm run typecheck","npm test"]}`

说明：

- 两套方案都会从目标 commit 创建临时干净 detached worktree 执行命令，验证结束后工作区不干净（受版本控制的文件被改动）即判失败；临时 worktree 无论成功失败都会自动删除。
- 脚本版临时 worktree 位于系统临时目录（Windows 为 `%TEMP%`，Linux/macOS 为 `$TMPDIR` 或 `/tmp`），不在项目目录内落地。
- `-SetupCommand` / `--setup-command` 可省略，通常传一条安装命令；PowerShell 多条安装步骤可写成一条用 `;` 连接的命令（如 `"npm ci; npm run build"`），Bash 重复 `--setup-command`。
- `-VerificationCommand` / `--verification-command` 必填，可传多条：PowerShell 写成 `"命令1", "命令2"`（或用空格分隔），Bash 重复 `--verification-command`。
- `-Commit <REF>` / `--commit <REF>` 可指定要验收的提交，默认 `HEAD`。
- 没有 Node 的项目把示例命令换成自己的安装、构建和测试命令即可。
- 验收完成后可再运行一次第 3 步的同步脚本，让白板上的锁状态和工单数反映最新情况。

## AgentMCP 并行治理对齐（Windows 标准流程）

AgentMCP v0.2.5+ 提供 MCP 工具 `manage_agent_worktree`（`status` / `create` / `finish` / `verify`）与 Hub REST 接口，和本技能脚本功能等价、命名一致，可互相替代或混用。

**Windows（默认 PATH 没有 bash）推荐标准流程：**

1. **查 status**：先看并行可行性，再动手：
   - MCP：`manage_agent_worktree(action:"status", project_path:"<主项目路径>", files:["src/a.ts","docs/b.md"])`
   - REST：`GET http://127.0.0.1:8201/api/v1/projects/parallel-status?project_path=<URL 编码路径>&files=src/a.ts,docs/b.md`
   - 同步脚本：`node .\scripts\sync-agentmcp-status.mjs --project-path . --files "src/a.ts,docs/b.md"`（把结果写进白板标记块）
   - 关注返回字段：`lockState`、`activeTaskId`、`queueLength`、`dirtyBaselineCount`、`dirtyBaselineWarning`、`parallelizable`、`parallel.reason` / `message` / `suggestion`、`sameRepoActiveTasks`。
2. **看告警调整计划**：
   - `parallel.reason = WORKSPACE_LOCKED`：当前工作区被占用，不能并行；先为该单元建独立 worktree，再派单或排队。
   - `parallel.reason = PATH_OVERLAP_RISK`：同仓库其他 worktree 在途工单与本次声明文件重叠（看 `overlappingFiles`）；必须调整拆分或文件归属后再并行，**不得忽略告警硬上**。
   - `dirtyBaselineCount > 0` / `dirtyBaselineWarning`：主工作区有未提交改动，先提交冻结基线，否则新建 worktree 会缺少这部分改动。
   - 同仓库多 worktree 并行时，**各单元改动文件不得重叠**（`WORKTREE_ISOLATED` 才表示可安全并行）。
3. **create**：用 `manage_agent_worktree(action:"create")` 或 `POST /projects/worktrees`（或本技能脚本）创建独立 worktree 与分支。
4. **派单**：把 AgentMCP 工单的 `project_path` 指向返回的 `worktreePath`，并声明本单元改动文件；不同工人在各自 worktree 内施工。
5. **finish** 提交 → **verify** 在干净提交快照验收（见第 6、7 步的 MCP / REST 写法）。
6. **刷新白板**：再次运行 `sync-agentmcp-status.mjs`，让 `ACTIVE_TASKS.md` 的实时状态与真实锁状态保持一致；手工认领信息与交接历史仍按模板手工维护。

**等价关系与命名约定：**

| 能力 | project-init 脚本 | AgentMCP MCP 工具 | AgentMCP REST 接口 |
| :--- | :--- | :--- | :--- |
| 并行状态预检 | `sync-agentmcp-status.mjs`（刷新白板状态；预检事实源来自 Hub） | `manage_agent_worktree(action:"status")` | `GET /api/v1/projects/parallel-status` |
| 创建隔离 worktree | `new-agent-worktree.sh` / `.ps1` | `manage_agent_worktree(action:"create")` | `POST /api/v1/projects/worktrees` |
| 完整提交 | `finish-agent-worktree.sh` / `.ps1` | `manage_agent_worktree(action:"finish")` | `POST /api/v1/projects/worktrees/finish` |
| 干净快照验收 | `verify-committed.sh` / `.ps1` | `manage_agent_worktree(action:"verify")` | `POST /api/v1/projects/worktrees/verify` |

- 分支命名一致：`agent/<agent>/<task>-<时间戳>`
- 目录约定一致：主仓库同级 `<仓库名>.agent-worktrees/<task>-<agent>-<时间戳>`
- 两套实现都会执行 `git add -A` 提交全量改动；验收都会在干净临时 detached worktree 中执行并在结束后检查快照是否干净。

## 干净快照可复现必检清单

交付前逐条确认（详细说明和自查命令见 `references/clean-snapshot-checklist.md`）：

- [ ] **验证命令不得依赖被忽略目录、未提交文件或本机残留缓存**：`.temp/`、`node_modules/` 等在干净 worktree 里可能不存在；需要临时目录时由脚本自己创建（系统临时目录或自建目录），结束时清理。
- [ ] **只要有哈希、大小或逐字节比较，必须加 `.gitattributes`**：为参与比较的文本固定 `text eol=lf`，并把图片、压缩包、字体等标为 `binary`；避免 Windows 自动转 CRLF 导致 sha256 等校验失败。
- [ ] **Windows 上必须专门用干净 worktree 复验一次**：用 `verify-committed.ps1`（或 AgentMCP `verify` / Git Bash 下的 `verify-committed.sh`）跑完整验证命令，不能只在主目录或本机缓存里跑通就宣布完成。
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
| 白板显示 `AgentMCP 离线/状态未知` | Hub 未启动或 `--hub-url` 不对；启动 AgentMCP Hub（默认 `http://127.0.0.1:8201`）后重新运行同步脚本，上次内容会自动被新快照替换 |
| 出现 `WORKSPACE_LOCKED` / `PATH_OVERLAP_RISK` | 不要忽略告警继续并行：先为单元创建独立 worktree（`WORKSPACE_LOCKED`）或调整工作量拆分与文件归属消除重叠（`PATH_OVERLAP_RISK`） |
| 提示找不到 `node` | 安装 Node.js 18+；只使用 Bash 或 PowerShell 脚本（不刷新白板实时状态）时不需要 Node |

## 平台支持

- Windows：`.ps1` 脚本需 PowerShell 7+（`pwsh`），不需要 bash；也可使用 AgentMCP MCP/REST 完成 worktree 创建、提交和验收。
- Linux / macOS：使用 `.sh` 脚本（Bash）或 AgentMCP；`.ps1` 需安装 PowerShell 7+ 才能运行。
- 三个平台都可以用 Node.js 18+ 运行 `sync-agentmcp-status.mjs` 同步白板实时状态。
- 本技能不依赖特定语言工具链，初始化产物是 Markdown 模板和脚本；AgentMCP 与 Node.js 均为可选增强，不用它们也能完成基础流程。

## 安装使用

详见 GitHub 仓库：https://github.com/aidrivelab/skills/tree/master/skills/project-init

---

**版本**: 1.2.1  
**许可证**: MIT  
**维护者**: AIDriveLab