#Requires -Version 5.1
# reset-croli-device.ps1 - Croli 设备身份重置
# 用法：
#   powershell -ExecutionPolicy Bypass -File reset-croli-device.ps1 -Phase cleanup   # 软重置：删设备凭据 + 清会话痕迹 + 重启
#   powershell -ExecutionPolicy Bypass -File reset-croli-device.ps1 -Phase full      # 硬重置：软重置 + 备份并更换 MachineGuid（UAC 确认）
[CmdletBinding()]
param(
    [ValidateSet('cleanup', 'full')]
    [string]$Phase = 'cleanup',
    [switch]$SkipRestart
)
$ErrorActionPreference = 'Stop'

function Kill-Croli {
    Get-Process -Name 'Croli', 'croli-server', 'croli-cli', 'croli-updater' -ErrorAction SilentlyContinue |
        Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
    Write-Host '[OK] 已关闭 Croli 相关进程（若有）'
}

function Remove-CroliCredentials {
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public class CroliCredDelete {
  [DllImport("advapi32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
  public static extern bool CredDelete(string target, int type, int flags);
}
'@ -ErrorAction SilentlyContinue
    foreach ($t in 'secret:free-device-key.croli', 'secret:credits_installation_id.croli') {
        if ([CroliCredDelete]::CredDelete($t, 1, 0)) { Write-Host "[OK] 已删除凭据: $t" }
        else { Write-Host "[--] 凭据不存在（跳过）: $t" }
    }
}

function Clean-SessionArtifacts {
    $roam = Join-Path ([Environment]::GetFolderPath('ApplicationData')) 'Croli'
    if (-not (Test-Path $roam)) { Write-Host "[--] 数据目录不存在: $roam"; return }
    $dirs = 'Local Storage', 'Session Storage', 'IndexedDB', 'WebStorage', 'Network', 'onboarding',
    'blob_storage', 'Shared Dictionary', 'Cache', 'Code Cache', 'GPUCache',
    'DawnGraphiteCache', 'DawnWebGPUCache', 'Crashpad'
    foreach ($d in $dirs) {
        $p = Join-Path $roam $d
        if (Test-Path $p) {
            Remove-Item $p -Recurse -Force -ErrorAction SilentlyContinue
            Write-Host "[OK] 已清除: $d"
        }
    }
    foreach ($f in 'error-telemetry.json', '.updaterId', 'git-credential-croli.bat') {
        $p = Join-Path $roam $f
        if (Test-Path $p) {
            Remove-Item $p -Force -ErrorAction SilentlyContinue
            Write-Host "[OK] 已删除文件: $f"
        }
    }
    Write-Host '[OK] 聊天记录（croli.db、chat-sessions、trajectory）保留未动'
}

function Reset-MachineGuid {
    $key = 'HKLM:\SOFTWARE\Microsoft\Cryptography'
    $old = (Get-ItemProperty $key).MachineGuid
    $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
    $backup = Join-Path ([Environment]::GetFolderPath('UserProfile')) "MachineGuid-backup-$stamp.txt"
    Set-Content -Path $backup -Value "MachineGuid 原值（还原时写回 HKLM:\SOFTWARE\Microsoft\Cryptography\MachineGuid）: $old"
    Write-Host "[OK] 已备份旧 MachineGuid 到: $backup"

    $new = [guid]::NewGuid().ToString()
    $tmp = Join-Path $env:TEMP "croli-set-machineguid-$stamp.ps1"
    Set-Content -Path $tmp -Encoding UTF8 -Value "Set-ItemProperty -Path 'HKLM:\SOFTWARE\Microsoft\Cryptography' -Name MachineGuid -Value '$new'"

    $psExe = (Get-Command pwsh -ErrorAction SilentlyContinue).Source
    if (-not $psExe) { $psExe = "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" }

    Write-Host '[..] 准备更换 MachineGuid：即将弹出 UAC 管理员确认框，请点「是」'
    try {
        $p = Start-Process $psExe -Verb RunAs -Wait -PassThru -WindowStyle Hidden `
            -ArgumentList @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$tmp`"")
    }
    catch {
        Remove-Item $tmp -Force -ErrorAction SilentlyContinue
        throw "UAC 被取消或提权失败：MachineGuid 未改动（原值 $old）。前面已完成的凭据与会话清理仍然有效。"
    }
    Remove-Item $tmp -Force -ErrorAction SilentlyContinue
    if ($p.ExitCode -ne 0) { throw "提权写入失败（ExitCode=$($p.ExitCode)），MachineGuid 未改动（原值 $old）。" }

    Start-Sleep -Seconds 1
    $now = (Get-ItemProperty $key).MachineGuid
    if ($now -ne $new) { throw "改后校验失败，当前值: $now" }
    Write-Host "[OK] MachineGuid 已更换: $old -> $now"
    Write-Host "[OK] 备份文件（回滚用）: $backup"
}

function Start-Croli {
    $localAppData = [Environment]::GetFolderPath('LocalApplicationData')
    $exe = @("$localAppData\Programs\Croli\Croli.exe", "$env:ProgramFiles\Croli\Croli.exe") |
        Where-Object { Test-Path $_ } | Select-Object -First 1
    if (-not $exe) { Write-Host '[WARN] 未找到 Croli.exe，请手动启动'; return }
    Start-Process -FilePath $exe -WorkingDirectory (Split-Path $exe)
    Write-Host "[OK] 已启动 Croli: $exe"
}

# ---- 执行 ----
Kill-Croli
Remove-CroliCredentials
Clean-SessionArtifacts
if ($Phase -eq 'full') {
    try { Reset-MachineGuid }
    catch {
        Write-Host "[失败] $_"
        exit 1
    }
}
if (-not $SkipRestart) { Start-Croli }

Write-Host ''
Write-Host '[完成] 现在请用新账号登录 Croli（先登新账号、先领积分，不要把旧账号也登上占满名额）。'
Write-Host '       之后可用 check-croli-device.ps1 或日志确认不再出现 device_account_limit。'
