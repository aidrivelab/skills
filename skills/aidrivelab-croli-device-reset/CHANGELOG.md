# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).


## [2.0.1] - 2026-12-08
### Added
- 新功能描述

### Changed
- 改进描述

### Fixed
- 修复描述

## [2.0.1] - 2026-12-08

### Fixed
- `croli_device_reset.py` 在 Windows GBK 控制台输出 `✓`/`✗`/`⚠` 时抛 `UnicodeEncodeError`
  导致诊断中途崩溃；改为启动时把 stdout/stderr 重设为 UTF-8，失败回退 `errors="replace"`。
- 日志错误扫描把相邻的无关 INFO 行（如 `[Experts] install ok`）误报为错误记录，
  且多关键字重复命中同一行；改为逐行匹配、去重，只显示命中行本身。
  实机验证：误报从 12 条降至 7 条，全部为真实 `[free-device]` 拒绝记录。

### Changed
- `SKILL.md` 三个步骤补齐 Python 版命令，此前只写 PowerShell 版，
  而 Python 版才是跨平台主脚本；补充两版的行为差异（Python 版按 Enter 确认，
  PowerShell 版以 UAC 作为确认）。

### Verified
- Python 语法检查通过；两个 PowerShell 脚本 Parser 零错误。
- 诊断模式实机运行通过，正确识别安装位置、数据目录（241 MB）、7 条拒绝记录。
- 只读探测确认凭据可读（368 / 72 字节）、注册表可读、`psutil` 可用。
- `WindowsCroliResetter` 7 个核心方法齐全。
- 静态审查确认：`croli.db` 不在待删清单；无 `ShellExecute`/`runas`/`Start-Process` 静默提权；
  MachineGuid 改前自动备份。

## [2.0.0] - 2026-12-07

### Added
- 跨平台 Python 脚本 `croli_device_reset.py`，取代原有的 PowerShell 脚本
- 平台检测功能：自动识别 Windows/macOS/Linux 系统
- 诊断模式（所有平台）：检查 Croli 安装、数据目录、日志错误
- 完整的平台限制说明，明确仅 Windows 支持重置功能

### Changed
- 更新 SKILL.md 文档，明确平台限制并添加跨平台说明章节
- 版本号升级至 2.0.0 以反映重大架构变更
- 遵循 AGENTS.md 新规：所有技能应尽可能跨平台

### Deprecated
- 原有的 PowerShell 脚本 (`check-croli-device.ps1`, `reset-croli-device.ps1`) 保留但标记为 Windows 专用
- 非 Windows 用户现可使用诊断模式了解问题原因

## [1.0.0] - 2026-12-07

### Added
- 两阶段设备身份重置方法：阶段一清理 Windows 凭据管理器设备密钥（`secret:free-device-key.croli`）、安装 ID（`secret:credits_installation_id.croli`）与会话痕迹；阶段二在服务端仍按硬件指纹拒绝时，备份并更换 MachineGuid。
- `scripts/check-croli-device.ps1` 只读诊断：安装位置、凭据条目存在性（不显示密钥值）、MachineGuid、日志 free-device 记录与阶段建议。
- `scripts/reset-croli-device.ps1` 重置动作：`-Phase cleanup` / `-Phase full`，MachineGuid 自动备份、UAC 确认、改后校验，聊天记录数据库不动。
- `references/croli-device-identity.md`：设备身份存储位置与服务端判定机制实测结论。
- Windows 11 + Croli 0.0.21 实测：仅清凭据与痕迹仍被拒（密钥与安装 ID 会重新生成），更换 MachineGuid 后注册成功、免费额度恢复。