# AIDriveLab Skills Repository

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Skills](https://img.shields.io/badge/Skills-AI%20Assistant-blue)](./skills/)
[![Author](https://img.shields.io/badge/Author-AIDriveLab-green)](https://www.pcfox.cn)

> 🚀 AIDriveLab 自主开发的 AI 技能共享仓库，用于沉淀、共享和迭代各类技术技能、解决方案与最佳实践。

---

## What This Does

AIDriveLab Skills 是一个开源的 AI 技能库，专注于为开发者提供高质量的 AI 辅助工具。我们致力于：

- **沉淀经验**：将最佳实践转化为可复用的技能
- **共享知识**：开放给社区，共同进步
- **持续迭代**：根据用户反馈不断优化

---

## Key Features

- **多平台兼容**：支持 Claude、Antigravity、Trae、VS Code、OpenCode 等主流 AI IDE
- **即插即用**：零依赖，无需额外安装，直接导入即可使用
- **专业规范**：遵循 Claude Skills 官方规范，确保技能质量
- **持续更新**：根据用户反馈和 AI 技术发展持续优化
- **开源共享**：MIT 许可证，自由使用和修改

---

## Current Skills

### poster-prompt | 拆解生图提示词生成器

将任何实物（人物穿搭、数码产品、汽车等）拆解为专业艺术海报提示词，支持多种 AI 绘图模型。
![拆解小米SU7拆解示例](docs/images/poster-prompt/acbfb38e49944f5a296d9965171675f1.png)

**What It Does:**
- 将实物拆解为专业的艺术海报提示词（Decomposition Art Poster）
- 支持 8+ 主流 AI 绘图模型的提示词优化
- 智能推荐风格和布局，无需专业知识

**Supported Models:**
- 🌍 国外：Midjourney、GPT-image、Nano Banana、DALL-E 3
- 🇨🇳 国内：即梦/Seedream、通义万相、豆包、腾讯混元

**Key Features:**
- 实物拆解展示（爆炸图、网格布局）
- 15+ 预设风格（科技工业、时尚杂志、极简主义等）
- 智能风格推荐
- 多模型提示词适配

[查看详情 →](./skills/poster-prompt/)

---

### photo-sketch-video | 照片转手绘素描视频生成器

将一张人物 / 风景照片转化为「照片 → 素描渐变」的竖屏短视频：基于 VideoGen 让照片自然「活起来」+ ImageGen 保真重绘线稿 + ffmpeg 线性过渡合成，纯本地脚本驱动，无需手动剪辑。
![照片转素描视频效果示意](docs/images/photo-sketch-video/demo.png)

**What It Does:**
- 输入一张照片，自动产出 6 秒竖屏（1080×1920）素描渐变动画
- VideoGen 驱动照片微动（微笑 / 呼吸感），保留人物神韵
- ImageGen 以 `input_fidelity: high` 重绘线稿，规避「龅牙 / 不像本人」
- ffmpeg `blend` 滤镜做照片 ↔ 素描的平滑过渡，素描定格 ≥ 1 秒
- 额外导出一张高清最终素描截图，可直接当封面

**Key Features:**
- 小图也能高清：自动 PIL 放大 → VideoGen 重建 → 截帧当封面，告别糊图
- 去水印策略：用 VideoGen 帧截封面，规避 ImageGen 强制「图片由 AI 生成」水印
- 零手工剪辑：一条命令跑完四步管线（VideoGen → 抽帧 → ImageGen → 过渡合成）
- 跨平台：纯 Python + ffmpeg，Windows / Mac / Linux 通用

**踩坑沉淀（已写入 SKILL.md）：**
- 传统 skeleton tracing / Anime2Sketch 神经网络线稿会毁人像，本 Skill 改用 AI 重绘路线
- ImageGen 无 identity-locking，prompt 禁提「素描」否则变漫画
- VideoGen 拒收 < 300×300 输入，需先放大
- concat 流拷贝会出现帧率异常，须强制 30fps 重编码

[查看详情 →](./skills/photo-sketch-video/)

---

### project-init | 多 Agent 项目初始化

为多 Agent 协作项目生成治理宪章、任务看板、ADR 模板与隔离工作树脚本，解决漏提交、假验收和共享脏目录问题。

**What It Does:**
- 一键生成 `AGENTS.md`、`CLAUDE.md`、`ACTIVE_TASKS.md`、ADR 模板
- 提供 `new-agent-worktree` / `finish-agent-worktree` / `verify-committed` 三个脚本，各含行为等价的 Bash 与 PowerShell 版本，初始化脚本会把辅助脚本复制到项目 `scripts/` 目录
- 提供 `sync-agentmcp-status.mjs`（附 `.sh` / `.ps1` 包装）：读取 AgentMCP `parallel-status`，幂等刷新 `ACTIVE_TASKS.md` 标记块内的实时锁状态，块外手工内容不动；Hub 离线时写入“离线/状态未知”并保留上次内容
- 在提交快照的临时干净 worktree 中验收，避免未提交文件被测试“借用”；临时目录放系统临时目录并自动清理
- 缺少 `.gitattributes` 时生成通用换行/二进制规则，附「干净快照可复现必检清单」防止换行差异和忽略目录导致的假绿灯

**Key Features:**
- 每个 Agent 任务独立 worktree，主目录只做协调
- 看板与 ADR 双轨治理，交付有记录、决策有出处
- 完工定义明确：整树提交、干净快照验收、看板回填
- 双脚本支持：Windows 用 `pwsh` 跑 `.ps1`（不需要 bash），Linux / macOS / Git Bash / WSL 用 `bash` 跑 `.sh`
- 与 AgentMCP v0.2.5+ 并行治理对齐：`manage_agent_worktree` / Hub REST（status / create / finish / verify）与本地脚本功能等价、命名一致，可互相替代；Windows 标准流程为 status → create → 派单指向 worktreePath → finish → verify

[查看详情 →](./skills/project-init/)

---

### clear-agent-file | AI 工作垃圾清理

盘点并清理 AI 编程工具留下的缓存、临时文件、日志和剪贴板图片，按「直接清 / 要确认 / 不能删」三类处理，删除只走系统回收站。

**What It Does:**
- 空间体检：按名字和位置把文件分三类，只读、以脚本判断为准
- 「直接清」自动移回收站；「要确认」列清单等用户点头；「不能删」只报大小不动
- 剪贴板图片按时间给三档（保留近 1 月 / 近 3 月 / 全删）
- 把七条硬盘规矩写进规则文件，以后照做

**Key Features:**
- 删除一律进回收站，「不能删」加 `--yes` 也拒绝
- 转述的「同意」不算同意，「要确认」必须用户本人点头
- Python 3 + Bash，Windows 11 已实测，macOS / Linux 未真机验证

[查看详情 →](./skills/clear-agent-file/)

---

## Installation

### For Claude Users

Copy the skill files to your Claude skills directory:

```bash
# Create the skill directory
mkdir -p ~/.claude/skills/photo-sketch-video

# Copy the files (or download from this repo)
cp -r skills/photo-sketch-video/* ~/.claude/skills/photo-sketch-video/
```

Then use it by typing in Claude:
```
把这张照片做成手绘素描视频
```

### For Trae Users

Place the skill in your Trae skills directory:

```bash
# Create the skill directory
mkdir -p .trae/skills/photo-sketch-video

# Copy the files
cp -r skills/photo-sketch-video/* .trae/skills/photo-sketch-video/
```

### For VS Code + Cline Users

Configure the skills path in your Cline settings:

```json
{
  "cline.skillsPath": "./skills"
}
```

### For Antigravity / OpenCode Users

Download the skill ZIP file and import it through the IDE's skills manager.

---

## Usage

### Basic Workflow

1. **Activate Skill**: Trigger the skill in your IDE (e.g., "把这张照片做成手绘素描视频")
2. **Provide Photo**: Hand the skill a portrait / scenery photo
3. **Run Pipeline**: The skill drives VideoGen → frame extract → ImageGen → ffmpeg transition
4. **Get Video**: Receive a 6s vertical sketch-transition MP4 + a final sketch screenshot
5. **Publish**: Use the screenshot as cover, drop the video into your article / reel

### Example

```
用户：把这张照片做成手绘素描视频
AI：【VideoGen 让照片微动】→【抽帧】→【ImageGen 重绘线稿】→【ffmpeg 合成渐变】
AI：已生成 photo_sketch_final.mp4 + final_sketch_screenshot.png，可直接当封面
```

---

## Files

| File | Purpose |
|------|---------|
| `README.md` | 本文件 |
| `LICENSE` | MIT 许可证 |
| `skills/photo-sketch-video/SKILL.md` | 技能入口文件 |
| `skills/photo-sketch-video/scripts/sketch_video_helper.py` | 四步管线脚本（抽帧 / 过渡 / 拼接 / 截图） |
| `skills/photo-sketch-video/references/pipeline.md` | 管线原理与参数说明 |
| `skills/project-init/SKILL.md` | 技能入口文件（含 Windows / Linux 两套完整命令） |
| `skills/project-init/scripts/init-project.sh` / `.ps1` | 一键生成项目治理文件并复制辅助脚本 |
| `skills/project-init/scripts/new-agent-worktree.sh` / `.ps1` | 创建隔离 Agent worktree |
| `skills/project-init/scripts/finish-agent-worktree.sh` / `.ps1` | 完整暂存并提交当前 worktree |
| `skills/project-init/scripts/verify-committed.sh` / `.ps1` | 在系统临时目录的干净 worktree 中验收 |
| `skills/project-init/scripts/sync-agentmcp-status.mjs` / `.sh` / `.ps1` | 同步 AgentMCP 实时并行状态到 `ACTIVE_TASKS.md` 标记块 |
| `skills/project-init/references/governance.md` | 多 Agent 治理与工作树规范 |
| `skills/project-init/references/clean-snapshot-checklist.md` | 干净快照可复现必检清单 |
| `skills/clear-agent-file/SKILL.md` | 技能入口文件 |
| `skills/clear-agent-file/scripts/scan.py` | 空间体检（只读，分三类） |
| `skills/clear-agent-file/scripts/trash.py` | 移进回收站（按时间/按清单） |
| `skills/clear-agent-file/references/rules.md` | 七条硬盘规矩 |

---

## Philosophy

This repository was built on the belief that:

- **Knowledge should be shared** — Best practices belong to everyone, not locked in private repos
- **Skills should be reusable** — Don't reinvent the wheel every time
- **Quality matters** — Follow official specifications and maintain high standards
- **Community drives progress** — Feedback and contributions make us better

---

## Roadmap

- [x] poster-prompt：拆解生图提示词生成器
- [x] photo-sketch-video：照片转手绘素描视频生成器
- [x] project-init：多 Agent 项目初始化
- [x] clear-agent-file：AI 工作垃圾清理
- [ ] code-review：代码审查助手
- [ ] doc-generator：文档生成器
- [ ] test-writer：测试用例生成器
- [ ] api-designer：API 设计助手

---

## Requirements

- Claude Code CLI 或其他兼容的 AI IDE
- Python 3.10+ 与 ffmpeg（仅 photo-sketch-video 需要）
- PowerShell 7+（Windows 使用 project-init 的 `.ps1` 脚本）或 Bash（Linux / macOS / Git Bash / WSL 使用 `.sh` 脚本）
- Node.js 18+（仅 project-init 同步 AgentMCP 实时状态到白板时需要；AgentMCP Hub 为可选增强）
- 无需额外依赖（零依赖设计）

---

## Contributing

We welcome community contributions! Please follow these steps:

1. Fork this repository
2. Create a feature branch (`git checkout -b feature/amazing-skill`)
3. Commit your changes (`git commit -m 'Add amazing skill'`)
4. Push to the branch (`git push origin feature/amazing-skill`)
5. Open a Pull Request

### Skill Development Guidelines

- Follow [Agent Skills Specification](https://agentskills.io/specification)
- Keep SKILL.md under 500 lines
- Provide clear examples and edge case handling
- Include multi-platform compatibility notes

---

## License

MIT — Use it, modify it, share it.

---

## Credits

Created by [AIDriveLab](https://www.pcfox.cn) with Claude Code.

---

## Links

- 🌐 官网：[www.pcfox.cn](https://www.pcfox.cn)
- 💬 讨论：[GitHub Discussions](../../discussions)
- 🐛 问题反馈：[GitHub Issues](../../issues)

---

<p align="center">
  Made with ❤️ by <a href="https://www.pcfox.cn">AIDriveLab</a>
</p>

### Croli 设备限制重置 | aidrivelab-croli-device-reset

解决 Croli 桌面版设备限制问题。Windows 用户：分两阶段重置设备身份（清理凭据管理器设备密钥、安装 ID、会话痕迹，必要时更换 MachineGuid）。macOS/Linux 用户：提供诊断模式检查安装状态、日志错误、问题原因。Windows 有完整重置功能，其他平台提供问题诊断。

**版本**: 2.0.1
**类别**: 工具

[查看详情 →](./skills/aidrivelab-croli-device-reset/)
