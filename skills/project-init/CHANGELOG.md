# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/zh-CN/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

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