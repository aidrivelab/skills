# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/zh-CN/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.2.1] - 2026-12-19
### Fixed
- 修正 WorkBuddy 平台资产 name：`SKILL.md` 的 `name` 由 `project-init` 改回平台已有资产标识 `aidrivelab-project-init`（平台 name 不可变）
- WorkBuddy 打包 ZIP 根层目录同步改为 `aidrivelab-project-init/`；仓库目录与本地技能目录仍保持 `project-init`（已在 `dev/PUBLISH-CHECKLIST.md` 记录该例外）

## [1.2.0] - 2026-12-19
### Added
- `templates/ACTIVE_TASKS.template.md` 新增用 `<!-- AGENTMCP:LIVE_STATE:START -->` / `<!-- AGENTMCP:LIVE_STATE:END -->` 包裹的“AgentMCP 实时状态”区块，保留原有手工填写内容，块外内容不被脚本改动
- 新增跨平台同步脚本 `scripts/sync-agentmcp-status.mjs`（Node.js 18+，附 `.sh` / `.ps1` 薄包装）：请求 AgentMCP `GET /projects/parallel-status`，幂等刷新白板标记块，展示 Hub 版本/在线状态、锁状态、当前工单、排队数、主工作区未提交改动数、同仓库其他 worktree 在途工单数、是否可并行及原因/建议、脏基线告警、重叠文件、刷新时间
- 同步脚本支持 `--project-path`、`--hub-url`（默认 `http://127.0.0.1:8201/api/v1`，可用 `AGENTMCP_HUB_URL` 覆盖）、`--files`、`--offline-check`、`--timeout-ms`、`--help`
- Hub 离线或请求失败时写入“AgentMCP 离线/状态未知”并在块内保留上次刷新内容，退出码仍为 0，不破坏白板；白板缺少标记块时仅在末尾追加，不改动原内容
- 初始化脚本（bash / PowerShell）同步复制 `sync-agentmcp-status.mjs` / `.sh` / `.ps1` 到目标项目 `scripts/`
- SKILL.md 与 README 新增 AgentMCP v0.2.5+ 并行治理对齐说明：Windows 标准流程（status → create → 派单指向 worktreePath → finish → verify）、`WORKSPACE_LOCKED` / `PATH_OVERLAP_RISK` / 脏基线告警处理规则、同仓库并行文件不得重叠，以及 `manage_agent_worktree` / REST 接口与现有 bash / PowerShell 脚本的等价关系和一致的命名约定

### Changed
- 技能版本号 1.1.0 → 1.2.0
- SKILL.md / README 补充同步脚本用法、参数表、离线与幂等约定和排查项

## [1.1.0] - 2026-12-19
### Added
- 新增与 Bash 行为等价的 PowerShell 脚本：`scripts/init-project.ps1`、`scripts/new-agent-worktree.ps1`、`scripts/finish-agent-worktree.ps1`、`scripts/verify-committed.ps1`，Windows 无 bash 环境可只用 pwsh 走通全流程
- 新增 `references/clean-snapshot-checklist.md`「干净快照可复现必检清单」
- 初始化脚本复制 `.sh` 与 `.ps1` 两套辅助脚本到目标项目 `scripts/`，并在缺少时生成 `.gitattributes`（固定文本换行、标记二进制）与 `.gitignore`（忽略 `.temp/`）
- SKILL.md 补充可直接照做的分平台命令、常见排查与平台支持说明

### Changed
- 初始化脚本更名为 `scripts/init-project.sh`（替代只建目录的 `scripts/init.sh`），与文档统一，并真正生成治理文档与脚本
- `verify-committed.sh` 的临时验证 worktree 改到系统临时目录创建，无论成功失败都清理并 prune
- 模板 `AGENTS.template.md`、`CLAUDE.template.md`、`ACTIVE_TASKS.template.md` 的命令示例同时给出 PowerShell 与 Bash 版本，并补充干净快照硬规则
- 修正 README / SKILL.md 中不存在的脚本路径（`scripts/init-project.sh` 与 `dev/scripts/...` 混写）以及失实的“跨平台兼容”表述，改为明确说明 Bash 与 PowerShell 双版本

### Removed
- 移除仅创建少量目录的旧 `scripts/init.sh`

## [1.0.0] - 2026-12-04
### Added
- 初始版本发布
- 多 Agent 项目治理框架
- Git 工作流配置模板
- 依赖管理和验证工具
- 标准文档模板

### Features
- 项目宪章和协作规范
- 解决漏提交和假验收问题
- 灵活的模板系统
- 跨平台兼容