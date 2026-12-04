# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.1] - 2026-12-04
### Changed
- 按已发布的 `project-init` 包对齐 frontmatter：11 个字段（`name`、`display_name`、`display_name_en`、`description`、`description_zh`、`description_en`、`examples_zh`、`examples_en`、`version`、`license`、`metadata`）
- 平台 ID 由 WorkBuddy 生成（`os_...`），不再自填 `slug`；也不写顶层 `displayName`、`summary`、`tags`、`category`、`author`
- 品牌信息回到 `metadata`：`author: AIDriveLab`、`website`、`category`、`tags`
- 中英文示例各 3 条，覆盖「空间体检」与「把硬盘规矩写进去」两类用法
- `display_name_en` 改为 `AI Work Junk Cleanup`，避免被理解成删除 Agent 文件
- `description_zh` 补交付结果与运行条件，并注明 Windows 11 已实测、macOS/Linux 未真机验证
- 移除 `allowed-tools` 白名单，避免挡住规则文件读写
- 新增 `README.md`，发布包与 `project-init` 同构：`SKILL.md`、`README.md`、`CHANGELOG.md`、`references/`、`scripts/`
- 新增 `dev/pack_skill.py` 与 `dev/PUBLISH-CHECKLIST.md`，发布 ZIP 不进入可发布目录

## [1.1.0] - 2026-12-04
### Added
- 剪贴板图片目录（`clipboard-images`、`pasted-images`）纳入「要确认」，按修改时间给三档：保留近 1 个月（清 30 天前）、保留近 3 个月（清 90 天前）、全部删除
- `scan.py` 为剪贴板图片统计每档的文件数与大小，随空间体检一起列出
- `trash.py --older-than <天数>`：批量清理到期文件，文件夹本身保留；批量走回收站，移不进去就停下

## [1.0.0] - 2026-12-04
### Added
- 初始版本发布
- `scripts/scan.py` 空间体检（只读）：按名字和位置把文件分成「直接清 / 要确认 / 不能删」三类
- `scripts/trash.py` 移进回收站：Windows 走 VisualBasic 回收站、macOS 走 Finder、Linux 走 `gio trash` / `trash-put`
- 三类规则写死在代码里：「不能删」加 `--yes` 也拒绝；「要确认」「认不出」不加 `--yes` 不动
- `--auto` 执行前逐项重新判断，24 小时内变过的跳过；移不进回收站就停下，不改成永久删除
- 「转述的同意不算同意」：转述的批准只能用于「直接清」这一类
- `references/rules.md` 七条规矩，使用 `<!-- AIDriveLab clear-agent-file 开始/结束 -->` 标记
- 旧标记 `<!-- 硬盘规矩 开始/结束 -->` 的整段迁移支持（原地替换，不留两份）
- 空间体检五步、压力测试实测错误表、红牌列表写入 SKILL.md
- 多平台支持（Windows、macOS、Linux）

### Changed
- 从原始"disk-rules"重命名为"clear-agent-file"
- frontmatter 按仓库规范整理，品牌标识保留在 `metadata.author` 与正文标题
- 完善文档和示例

### Fixed
- Windows 兼容：`python` / `py -3` 调用、UTF-8 输出、回收站读不到时如实说明
- 修复扫描时重复计数的问题
