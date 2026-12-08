# Croli 设备身份的存储位置与服务端判定机制

适用对象：Croli Windows 桌面版。实测版本：0.0.21（Electron 外壳 + Rust
sidecar `croli-server.exe`），Windows 11。

## 一、身份数据存放在哪里

| 内容 | 位置 | 说明 |
|---|---|---|
| 设备私钥 | Windows 凭据管理器 `secret:free-device-key.croli` | EC P-256 私钥，blob 为 UTF-16LE 编码的 PEM（`MIGHAgEA...` 开头），首次登录时随机生成 |
| 积分安装 ID | 凭据管理器 `secret:credits_installation_id.croli` | 安装 GUID，同样 UTF-16LE 存储 |
| 主数据目录 | `%APPDATA%\Croli`（Roaming） | `croli.db`（聊天 SQLite，保留勿删）、Local Storage、Network/Cookies、IndexedDB、WebStorage、onboarding、各类缓存 |
| sidecar 数据与日志 | `%USERPROFILE%\.croli\logs\croli-server.<日期>.log` | free-device 相关记录都在这里 |
| 程序目录 | `%LOCALAPPDATA%\Programs\Croli` | 不含设备身份 |
| 更新器缓存 | `%LOCALAPPDATA%\croli-updater` | 仅安装包 |

凭据条目在系统凭据管理器里，**卸载重装程序不会触碰**——这就是「重装无效」的原因。
删除凭据可用 `CredDelete('secret:free-device-key.croli', 1, 0)`（类型 1 = Generic）。

## 二、服务端怎么判定同一台电脑（实测结论）

2026-12-07 实测记录：

1. 只删两条凭据 + 清会话痕迹后重新登录：凭据管理器里出现**全新的**设备私钥和
   安装 ID（前后值比对确认不同），但服务端仍拒绝 `device_account_limit`
   → 身份不只由凭据决定。
2. `croli-server.exe` 二进制里存在一组相邻常量：
   `SOFTWARE\Microsoft\Cryptography`、`MachineGuid`、`COMPUTERNAME`、
   `HARDWARE\DESCRIPTION\System\BIOS`、`SystemProductName`
   → 客户端派生硬件指纹（MachineGuid 为主，配合计算机名与 BIOS 型号）。
3. 备份并更换 MachineGuid、删除凭据后重新登录：注册成功，免费额度恢复。

结论：服务端以「设备密钥 + 安装 ID + 硬件指纹」综合判定同一台电脑。
**三层全部换新，服务器才会视为全新设备。**

## 三、相关日志行

- `[free-device] sign-in register refused: device_account_limit` —— 登录时注册被拒
- `[free-device] register failed: device_account_limit` —— 后台重试/拉取免费模型时被拒
- 成功注册为静默行为，没有专门的成功日志；「不再出现新的拒绝记录」即成功判据

## 四、官方腾名额途径

外壳带 IPC 命令 `free_device_list` / `free_device_remove` / `free_device_local_id` /
`free_device_account_limited`，对应设置页里的设备管理。登录旧账号移除本机即可
释放名额——但实测错误文案「Too many accounts have used the free ...」可能按
历史使用计数，解绑是否清零取决于服务端逻辑，不保证有效；本技能的本地重置方案
不依赖它。

## 五、还原路径

管理员 PowerShell：

```powershell
Set-ItemProperty -Path 'HKLM:\SOFTWARE\Microsoft\Cryptography' -Name MachineGuid -Value '<备份的原值>'
```

重启 Croli（必要时重启电脑）。还原后 Croli 恢复「旧设备」身份，免费名额回到受限状态。

## 六、风险与影响面

- MachineGuid 是 Windows 的机器 GUID（`HKLM\SOFTWARE\Microsoft\Cryptography`）。
  Windows 数字许可激活基于硬件哈希，实测不受影响；个别按 MachineGuid 做机器
  授权的第三方软件可能要求重新激活。改前备份、随时可还原。
- 凭据删除只影响 Croli 自己的设备注册，不影响其他应用。
- 会话清理会让 Croli 需要重新登录；聊天记录数据库不动。
