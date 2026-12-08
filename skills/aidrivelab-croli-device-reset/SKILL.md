---
name: aidrivelab-croli-device-reset
display_name: Croli 设备限制重置
display_name_en: Croli Device Limit Reset
description: "Use when the Croli (逐码) desktop app refuses a new account with device_account_limit. On Windows: resets Credential Manager device key, installation ID, session traces, and rotates MachineGuid. On macOS/Linux: provides diagnostic mode. Windows has full reset; other platforms get diagnostic insights."
description_zh: "解决 Croli 桌面版设备限制问题。Windows 用户：分两阶段重置设备身份（清理凭据管理器设备密钥、安装 ID、会话痕迹，必要时更换 MachineGuid）。macOS/Linux 用户：提供诊断模式检查安装状态、日志错误、问题原因。Windows 有完整重置功能，其他平台提供问题诊断。"
description_en: "Solve Croli desktop app device limit issues. Windows users: two-phase device identity reset (clean Credential Manager device key, installation ID, session traces, rotate MachineGuid if needed). macOS/Linux users: diagnostic mode to check installation, log errors, identify causes. Windows has full reset capability; other platforms get diagnostic insights."
examples_zh:
  - Croli 提示已登录过 2 个账号，新账号领不了积分
  - 重装了 Croli 还是提示 device_account_limit
  - 帮我把这台电脑的 Croli 设备身份重置一下
examples_en:
  - Croli says this PC already logged in 2 accounts and the new one cannot claim credits
  - device_account_limit persists after reinstalling Croli
  - Reset this PC's Croli device identity
version: 2.0.1
license: MIT
metadata:
  author: AIDriveLab
  website: https://www.pcfox.cn
  category: 系统工具
  tags: [Croli, 设备指纹, Windows, 故障修复, Windows专用]
---

# Croli 设备限制解决工具（AIDriveLab · aidrivelab-croli-device-reset）

> **发布渠道**：本技能仅通过 GitHub 发布仓分发，**不提交 WorkBuddy 平台**。
> WorkBuddy 平台的对应版本见 `skills/croli-free-device-audit`（只读体检 + 用户自行执行）。

> **功能差异说明**：本技能根据用户平台提供不同功能：
> - **Windows 用户**：完整的设备身份重置功能（清理凭据、会话数据、必要时更换硬件指纹）
> - **macOS/Linux 用户**：诊断模式（检查安装状态、分析日志错误、识别问题原因）
> - **所有平台用户**：都可以获得问题诊断和解决建议

Croli 按「设备」统计免费名额：一台电脑最多登录 2 个账号，超了就提示
「新账号在这台电脑上不能领取积分，也不能使用免费模型」。**卸载重装没用**——
设备身份不在安装目录，而在系统级存储里。

## 设备身份的三层痕迹

| 层 | 存在哪 | 重装会不会清掉 |
|---|---|---|
| 1. 设备密钥 + 安装 ID | Windows 凭据管理器：`secret:free-device-key.croli`（EC P-256 设备私钥）、`secret:credits_installation_id.croli`（安装 GUID） | 不会 |
| 2. 登录与会话痕迹 | `Roaming\Croli`：Local Storage、Cookies（Network）、IndexedDB、WebStorage、onboarding 等 | 部分保留 |
| 3. 硬件指纹 | 注册表 `HKLM\SOFTWARE\Microsoft\Cryptography\MachineGuid`（配合计算机名、BIOS 型号） | 不会 |

服务端拒绝码：`device_account_limit`，日志里写作 `[free-device] ... device_account_limit`。

## 边界（先读）

- 只用于**用户本人**的电脑和账号：把自己电脑上的使用资格换到新账号。
- 只支持 Windows。改 MachineGuid 那一步会弹 UAC 让用户确认，改前自动备份，可随时还原。
- 官方途径优先：如果旧账号还能登录，先试「旧账号 → 设置 → 设备管理 → 移除本机」；
  不行再走本技能。

## 第 0 步：诊断（只读）

**推荐用 Python 版**（跨平台，Windows/macOS/Linux 都能跑）：

```bash
python scripts/croli_device_reset.py diagnose
```

**Windows 也可用 PowerShell 版**：

```powershell
powershell -ExecutionPolicy Bypass -File <本技能文件夹>\scripts\check-croli-device.ps1
```

输出：Croli 安装位置、两条设备凭据是否存在（只看长度，不显示值）、当前 MachineGuid、
最近日志里的 free-device 记录，并给出建议——只需软重置，还是需要连指纹一起换。
Python 版还会把诊断结果存成 JSON 文件，便于对比前后状态。

## 第 1 步：软重置（清凭据 + 会话痕迹）

**Windows —— Python 版**：

```bash
python scripts/croli_device_reset.py cleanup
```

**Windows —— PowerShell 版**：

```powershell
powershell -ExecutionPolicy Bypass -File <本技能文件夹>\scripts\reset-croli-device.ps1 -Phase cleanup
```

两个版本行为一致：关闭 Croli 进程 → 删除凭据管理器里的两条设备凭据 → 清掉会话与缓存目录
（Local Storage、Network/Cookies、IndexedDB、WebStorage、onboarding、各缓存；
**聊天记录数据库 croli.db 与 chat-sessions 不动**）→ 重新启动 Croli。

做完让用户直接用**新账号**登录。第一次遇到这个问题，这一步往往就够。

## 第 2 步：硬重置（连硬件指纹一起换）

软重置后登录仍报 `device_account_limit`，说明服务端还按硬件指纹认设备（实测如此）：

**Windows —— Python 版**：

```bash
python scripts/croli_device_reset.py full
```

**Windows —— PowerShell 版**：

```powershell
powershell -ExecutionPolicy Bypass -File <本技能文件夹>\scripts\reset-croli-device.ps1 -Phase full
```

在第 1 步基础上：把当前 MachineGuid 备份到用户目录 → 弹 UAC，用户点「是」后写入
新 GUID → 校验生效 → 重启 Croli。脚本不会静默改系统，UAC 就是确认动作。

Python 版在改指纹前会停下等你按 Enter 确认；PowerShell 版以 UAC 弹窗作为确认。
两个版本都要求**以管理员身份运行**，否则写入会被拒绝并保持原值不变。

然后用户用**新账号**登录。注意：新设备的免费名额同样是 2 个，先登新账号、先把
积分领了，别把旧账号一个个都登上去把名额占满。

## 怎么确认成功

看日志 `%USERPROFILE%\.croli\logs\croli-server.<日期>.log`：登录后**不再出现新的**
`[free-device] ... device_account_limit` 即成功（旧时间点的记录不算数）。
诊断脚本会自动帮你读最新日志。

## 回滚

MachineGuid 原值在备份文件里（脚本会打印路径）。需要还原时，用管理员权限把该值
写回 `HKLM\SOFTWARE\Microsoft\Cryptography\MachineGuid` 再重启 Croli。改回后
Croli 恢复「旧设备」身份，免费名额回到受限状态。

## 跨平台功能说明

### 功能差异（按平台）
| 平台 | 核心功能 | 具体能力 |
|---|---|---|
| **Windows** | **完整重置 + 诊断** | 1. 清理 Windows 凭据管理器设备密钥和安装 ID<br>2. 删除会话缓存数据<br>3. 备份并更换 MachineGuid 硬件指纹（需管理员权限）<br>4. 诊断安装状态、日志错误 |
| **macOS** | **诊断模式** | 1. 检查 Croli 安装位置<br>2. 分析日志文件寻找错误<br>3. 识别数据目录和配置文件<br>4. 提供问题诊断报告 |
| **Linux** | **诊断模式** | 1. 检查 Croli 安装位置<br>2. 分析日志文件寻找错误<br>3. 识别数据目录和配置文件<br>4. 提供问题诊断报告 |

### 为什么 Windows 有完整重置功能？
1. **凭据管理器**：Croli 使用 Windows Credential Manager 存储设备密钥和安装 ID
2. **硬件指纹**：依赖 Windows 注册表的 `MachineGuid` 作为设备标识
3. **平台特定 API**：重置操作需要访问 Windows 特有系统接口

### 非 Windows 用户的诊断价值
虽然无法执行重置，但诊断模式可以帮助你：
1. **确认问题**：验证是否是 `device_account_limit` 错误
2. **定位原因**：检查 Croli 安装状态和数据目录
3. **收集信息**：为联系官方支持准备详细报告
4. **排除其他问题**：确保不是网络、账号或其他问题

### 所有平台的统一使用方法
```bash
# 所有平台都使用相同的命令
python scripts/croli_device_reset.py diagnose    # 诊断模式

# Windows 专有命令（其他平台会提示不支持）
python scripts/croli_device_reset.py cleanup     # 软重置
python scripts/croli_device_reset.py full        # 硬重置
```

脚本会自动检测你的平台并提供适当的功能。

## 已知限制

- Croli 更新可能改变存储位置或凭据名；脚本找不到条目时，以诊断脚本的输出为准，
  定位方法见 `references/croli-device-identity.md`。
- 换 MachineGuid 影响极小但非零：个别按它做机器授权的软件可能要求重新激活；
  Windows 数字许可基于硬件哈希，实测不受影响。
- 一台「新设备」同样最多 2 个账号，第 3 个账号仍会被拒。
- 仅 Windows；Croli 必须已安装。
