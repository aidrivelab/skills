# 🛠️ Project Init Skill (多 Agent 软件工程规约脚手架)

> **适用场景**：任何新项目创建、新仓库开荒、旧工程多 Agent 协同标准化改造时使用。
> **平台**：Windows（PowerShell 7+，无需 bash）与 Linux / macOS / Git Bash / WSL（Bash）均可使用，两套脚本行为等价；看板实时状态同步脚本基于 Node.js，全平台通用。

---

## 🌟 核心价值

解决多 Agent 协同（Antigravity、Claude Code、Qoder、Cursor、Trae 等）在同一个工程中作业时的**三无问题**，并防止共享脏目录造成漏提交和假绿灯：

- **无状态感知** ➡️ 引入 `docs/handoff/ACTIVE_TASKS.md` 动态看板（当前谁在干、交付了啥、下一步做啥），并可用脚本自动同步 AgentMCP 真实锁状态；
- **无历史避坑** ➡️ 引入 `docs/decisions/` 架构决策记录（ADR，写明“为什么这么做”，设立不可推翻的技术底线）；
- **无收工规约** ➡️ 引入 `AGENTS.md` 与 DoD 完工红线（未改看板、未沉淀 ADR 视为交付未完成）；
- **共享脏目录** ➡️ 每个任务独立 Git worktree，完整 `git add -A` 提交，并在提交快照的临时干净 worktree 中验收；
- **干净快照可复现** ➡️ 固定的 `.gitattributes` 换行规则 + 不依赖被忽略目录的验证方式，避免本机过、干净检出挂；
- **AgentMCP 并行治理联动** ➡️ `manage_agent_worktree` / Hub REST 与本地脚本功能等价，白板实时状态由脚本自动刷新，不再靠手工填写锁状态。

---

## 📁 技能目录结构

```text
skills/project-init/
├── SKILL.md                                   # 核心 Skill 规则定义（Agent 执行遵循标准）
├── README.md                                  # 本说明文档
├── CHANGELOG.md                               # 变更日志
├── references/
│   ├── governance.md                          # 多 Agent 治理指南
│   └── clean-snapshot-checklist.md            # 干净快照可复现必检清单
├── templates/                                 # 脚手架标准模板库
│   ├── AGENTS.template.md                     # 项目治理宪章模板
│   ├── CLAUDE.template.md                     # CLI Agent 引导入口模板
│   ├── ACTIVE_TASKS.template.md               # 动态任务看板模板（含 AgentMCP 实时状态标记块）
│   └── ADR.template.md                        # 架构决策记录 ADR 模板
└── scripts/                                   # 自动化辅助脚本（Bash / PowerShell / Node 跨平台）
    ├── init-project.sh / .ps1                 # 一键脚手架初始化脚本
    ├── new-agent-worktree.sh / .ps1           # 为 Agent 任务创建独立 Git worktree
    ├── finish-agent-worktree.sh / .ps1        # 完整暂存并提交当前 Agent worktree
    ├── verify-committed.sh / .ps1             # 在提交快照中执行干净验收
    └── sync-agentmcp-status.mjs / .sh / .ps1  # 同步 AgentMCP 实时状态到白板标记块
```

初始化完成后，辅助脚本（`.sh`、`.ps1`、`.mjs`）会被复制到目标项目的 `scripts/` 目录；`templates/` 留在技能目录里用于渲染初始文档，不需要复制进业务项目。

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

初始化会生成 `AGENTS.md`、`CLAUDE.md`、`docs/handoff/ACTIVE_TASKS.md`（含 `<!-- AGENTMCP:LIVE_STATE:START -->` / `END` 标记块）、`docs/decisions/01-adr-initial-architecture.md`，补齐 `docs/` 与 `scripts/` 目录，复制辅助脚本（含 `sync-agentmcp-status.mjs` / `.sh` / `.ps1`），并在缺少时生成 `.gitattributes` 与 `.gitignore`（已存在的文件不覆盖）。

随后提交初始脚手架（新仓库必须先有这个提交，隔离工作区才能从 `HEAD` 拉出包含脚本的干净基线）：

```powershell
git add -A
git commit -m "chore: initialize multi-agent project scaffold"
```

也可以直接在 Agent 会话中输入：
> **“请使用 project-init 技能为当前项目搭建工程规范与交接看板。”**

---

## 🔄 刷新 AgentMCP 实时状态（白板自动同步）

`docs/handoff/ACTIVE_TASKS.md` 中有一块由固定标记包裹的“AgentMCP 实时状态”区块（`<!-- AGENTMCP:LIVE_STATE:START -->` 到 `<!-- AGENTMCP:LIVE_STATE:END -->`）。运行同步脚本即可把 AgentMCP Hub 的真实状态写入该区块，**标记块以外的手工内容不会被改动**。

```powershell
# Windows（PowerShell 包装脚本或直接 node，二者等价）
pwsh -NoProfile -File .\scripts\sync-agentmcp-status.ps1 --project-path . --files "src/a.ts,docs/b.md"
node .\scripts\sync-agentmcp-status.mjs --project-path . --files "src/a.ts,docs/b.md"
```

```bash
# Linux / macOS / Git Bash
bash ./scripts/sync-agentmcp-status.sh --project-path . --files "src/a.ts,docs/b.md"
node ./scripts/sync-agentmcp-status.mjs --project-path . --files "src/a.ts,docs/b.md"
```

常用参数：

| 参数 | 说明 |
| :--- | :--- |
| `--project-path <路径>` | 目标项目目录，默认当前目录 |
| `--hub-url <URL>` | AgentMCP Hub API 基地址，默认 `http://127.0.0.1:8201/api/v1`（或环境变量 `AGENTMCP_HUB_URL`） |
| `--files <a,b,...>` | 本单元计划改动的文件（逗号分隔，可重复传入），用于重叠风险检查 |
| `--offline-check` | 强制离线模式刷新（不请求 Hub），用于验证离线降级行为 |
| `--timeout-ms <毫秒>` | Hub 请求超时，默认 `3000` |
| `-h` / `--help` | 显示用法 |

刷新内容包含：Hub 版本/在线状态、锁状态、当前工单、排队数、主工作区未提交改动数、同仓库其他 worktree 在途工单数、是否可并行及 `reason` / `message` / `suggestion`、脏基线告警、计划改动文件、重叠文件、刷新时间。

离线与幂等约定：

- Hub 未启动或请求失败时，写入 `⚠️ AgentMCP 离线/状态未知`，并在块内保留上次刷新内容；脚本正常退出（退出码 0），不会破坏白板。
- 重复运行只替换同一个标记块，不会产生重复内容；块外手工内容逐字节保持不变。
- 白板缺少标记块时，在文件末尾追加完整标记块，不改动已有内容；白板文件不存在时会自动创建。

---

## 🤖 AgentMCP 并行治理标准流程（Windows 也可只用 pwsh + AgentMCP）

AgentMCP v0.2.5+ 的 MCP 工具 `manage_agent_worktree`（`status` / `create` / `finish` / `verify`）和 Hub REST 接口与本技能脚本功能等价、命名一致，可以互相替代或混用。Windows 默认 PATH 没有 bash 时，用 PowerShell 版脚本或 AgentMCP 均可。

**标准流程：先查 status → create 建独立 worktree → 派单指向 worktreePath → finish 提交 → verify 干净快照验收。**

1. **查 status（并行可行性 + 脏基线检查）**

   - MCP：`manage_agent_worktree(action:"status", project_path:"<主项目路径>", files:["src/a.ts","docs/b.md"])`
   - REST：`GET http://127.0.0.1:8201/api/v1/projects/parallel-status?project_path=<路径>&files=src/a.ts,docs/b.md`
   - PowerShell 示例：

     ```powershell
     $p = [uri]::EscapeDataString((Get-Location).Path)
     Invoke-RestMethod "http://127.0.0.1:8201/api/v1/projects/parallel-status?project_path=$p&files=src/a.ts,docs/b.md"
     ```

   - 同时运行 `node .\scripts\sync-agentmcp-status.mjs --project-path . --files "src/a.ts,docs/b.md"` 把结果刷新到白板。
   - 关注 `parallelizable`、`parallel.reason`（`WORKSPACE_IDLE` / `WORKTREE_ISOLATED` / `WORKSPACE_LOCKED` / `PATH_OVERLAP_RISK`）、`parallel.message` / `suggestion`、`dirtyBaselineCount` / `dirtyBaselineWarning`、`sameRepoActiveTasks`。

2. **出现告警必须调整计划，不能忽略**

   - `WORKSPACE_LOCKED`：主工作区被在途工单占用。为该单元创建独立 worktree 后再派单或排队。
   - `PATH_OVERLAP_RISK`：同仓库其他 worktree 的在途工单与本次声明文件重叠（`overlappingFiles`）。调整拆分或文件归属消除重叠后再并行。
   - 同仓库多 worktree 并行时，**各单元改动文件不得重叠**。
   - `dirtyBaselineCount > 0`：主工作区有未提交改动，先提交冻结基线，否则新 worktree 缺少这部分改动。

3. **create 创建独立 worktree + 分支**

   - MCP：`manage_agent_worktree(action:"create", project_path:"<主项目路径>", task_name:"reader-tools", agent_name:"YourAgent")`
   - REST：`POST http://127.0.0.1:8201/api/v1/projects/worktrees`，JSON 体 `{"projectPath":"<主项目路径>","taskName":"reader-tools","agentName":"YourAgent"}`（可选 `baseRef`）
   - PowerShell 示例：

     ```powershell
     $body = @{ projectPath = (Get-Location).Path; taskName = "reader-tools"; agentName = "YourAgent" } | ConvertTo-Json
     Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8201/api/v1/projects/worktrees" -ContentType "application/json" -Body $body
     ```

   - 返回 `worktreePath`、`branch`、`baseCommit`、`dirtyBaselineCount`、`warning`。

4. **派单**：把 AgentMCP 工单的 `project_path` 指向返回的 `worktreePath`，并声明本单元计划改动文件；不同工人在各自 worktree 施工。

5. **finish 完整提交**（在 worktree 内执行）

   - MCP：`manage_agent_worktree(action:"finish", worktree_path:"<worktreePath>", message:"feat: complete reader tools")`
   - REST：`POST /api/v1/projects/worktrees/finish`，JSON 体 `{"worktreePath":"<worktreePath>","message":"feat: complete reader tools"}`
   - 等价脚本：`pwsh -NoProfile -File .\scripts\finish-agent-worktree.ps1 -CommitMessage "..."`（或 `bash ./scripts/finish-agent-worktree.sh --commit-message "..."`）

6. **verify 干净快照验收**（在 worktree 内执行）

   - MCP：`manage_agent_worktree(action:"verify", project_path:"<worktreePath>", commit:"<commit>", setup_commands:["npm ci"], verification_commands:["npm run typecheck","npm test"])`
   - REST：`POST /api/v1/projects/worktrees/verify`，JSON 体 `{"projectPath":"<worktreePath>","commit":"<commit>","setupCommands":["npm ci"],"verificationCommands":["npm run typecheck","npm test"]}`
   - 等价脚本：`pwsh -NoProfile -File .\scripts\verify-committed.ps1 -SetupCommand "npm ci" -VerificationCommand "npm run typecheck", "npm test"`
   - 在干净临时 detached worktree 中执行命令，验收后工作区不干净即判失败，临时 worktree 自动清理。

7. **刷新白板**：再次运行同步脚本，让 `ACTIVE_TASKS.md` 的实时状态与真实锁状态保持一致；手工认领信息、交接历史与待办池照常人工维护。

**等价关系与命名约定：**

| 能力 | project-init 脚本 | AgentMCP MCP 工具 | AgentMCP REST 接口 |
| :--- | :--- | :--- | :--- |
| 并行状态预检 | `sync-agentmcp-status.mjs`（刷白板；事实源来自 Hub） | `manage_agent_worktree(action:"status")` | `GET /api/v1/projects/parallel-status` |
| 创建隔离 worktree | `new-agent-worktree.sh` / `.ps1` | `manage_agent_worktree(action:"create")` | `POST /api/v1/projects/worktrees` |
| 完整提交 | `finish-agent-worktree.sh` / `.ps1` | `manage_agent_worktree(action:"finish")` | `POST /api/v1/projects/worktrees/finish` |
| 干净快照验收 | `verify-committed.sh` / `.ps1` | `manage_agent_worktree(action:"verify")` | `POST /api/v1/projects/worktrees/verify` |

- 分支命名一致：`agent/<agent>/<task>-<时间戳>`
- 目录约定一致：主仓库同级 `<仓库名>.agent-worktrees/<task>-<agent>-<时间戳>`
- 脚本版和 AgentMCP 版都会 `git add -A` 提交全量改动，验收都在干净临时 worktree 中进行。

---

## 多 Agent 日常使用（本地脚本方式）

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
- Windows 上必须专门用干净 worktree 复验一次（运行 `verify-committed.ps1`、AgentMCP `verify` 或 Git Bash 下的 `verify-committed.sh`）。

完整清单、原理和自查命令见 [`references/clean-snapshot-checklist.md`](./references/clean-snapshot-checklist.md)。

---

## 平台说明与限制

- **WorkBuddy 资产名**：平台上架使用的 `name` 为 `aidrivelab-project-init`（平台资产名创建后不可修改）；仓库目录与本地技能目录仍为 `project-init`，WorkBuddy 发布 ZIP 的根层目录名与 `SKILL.md` 的 `name` 一致，均为 `aidrivelab-project-init/`。
- **Windows**：使用 `.ps1` 脚本，需要 PowerShell 7+（`pwsh`），不要求安装 bash；也可以使用 AgentMCP MCP/REST。
- **Linux / macOS / Git Bash / WSL**：使用 `.sh` 脚本（Bash）。
- **同步脚本**：`sync-agentmcp-status.mjs` 需要 Node.js 18+；`.sh` / `.ps1` 只是 node 的薄包装。
- **AgentMCP 为可选增强**：Hub 未启动时脚本会写入“AgentMCP 离线/状态未知”并保留上次内容，不影响基础流程；需要 AgentMCP 的并行锁与重叠检查能力时必须先启动 Hub（默认 `http://127.0.0.1:8201`，版本 v0.2.5+）。
- 两套本地脚本参数语义一致、行为等价；`.ps1` 在非 Windows 平台运行需要安装 PowerShell 7+。
- 脚本只负责初始化、worktree 生命周期和看板实时状态同步，不替项目负责人拆分任务或修改业务计划文档。