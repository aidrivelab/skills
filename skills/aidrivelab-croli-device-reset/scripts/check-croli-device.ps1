#Requires -Version 5.1
# check-croli-device.ps1 - Croli 设备身份诊断（只读，不改动任何状态）
# 输出：安装位置 / 凭据条目 / MachineGuid / 日志 free-device 记录 / 阶段建议
$ErrorActionPreference = 'SilentlyContinue'

function Info { param($m) Write-Host "[INFO] $m" }
function Warn { param($m) Write-Host "[WARN] $m" }

# 1. 安装目录
$localAppData = [Environment]::GetFolderPath('LocalApplicationData')
$installCandidates = @(
    "$localAppData\Programs\Croli",
    "$env:ProgramFiles\Croli",
    "${env:ProgramFiles(x86)}\Croli"
)
$install = $installCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if ($install) { Info "Croli 安装目录: $install" }
else { Warn "未找到 Croli 安装目录（可能未安装或装在非默认位置）" }

# 2. 凭据管理器条目（只读长度，不显示密钥值）
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public class CroliCredCheck {
  [DllImport("advapi32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
  static extern bool CredRead(string target, int type, int flags, out IntPtr credPtr);
  [DllImport("advapi32.dll")]
  static extern void CredFree(IntPtr cred);
  [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)]
  struct CREDENTIAL {
    public int Flags; public int Type; public string TargetName; public string Comment;
    public System.Runtime.InteropServices.ComTypes.FILETIME LastWritten;
    public int CredentialBlobSize; public IntPtr CredentialBlob; public int Persist;
    public int AttributeCount; public IntPtr Attributes; public string TargetAlias; public string UserName;
  }
  public static int BlobSize(string target) {
    IntPtr p;
    if (!CredRead(target, 1, 0, out p)) return -1;
    var c = (CREDENTIAL)Marshal.PtrToStructure(p, typeof(CREDENTIAL));
    CredFree(p);
    return c.CredentialBlobSize;
  }
}
'@ -ErrorAction SilentlyContinue

foreach ($t in 'secret:free-device-key.croli', 'secret:credits_installation_id.croli') {
    $sz = [CroliCredCheck]::BlobSize($t)
    if ($sz -ge 0) { Info "凭据条目存在: $t（$sz 字节，值不显示）" }
    else { Warn "凭据条目不存在: $t（登录时会重新生成）" }
}

# 3. MachineGuid
$mg = (Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Cryptography').MachineGuid
Info "当前 MachineGuid: $mg"

# 4. 日志里的 free-device 记录
$logDir = Join-Path ([Environment]::GetFolderPath('UserProfile')) '.croli\logs'
$refusals = 0
if (Test-Path $logDir) {
    $log = Get-ChildItem $logDir -Filter 'croli-server.*.log' |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($log) {
        Info "最新日志: $($log.FullName)"
        $hits = Select-String -Path $log.FullName -Pattern 'free-device' | Select-Object -Last 5
        foreach ($h in $hits) {
            $ts = ''
            if ($h.Line -match '"timestamp":"([^"]+)"') { $ts = $Matches[1] }
            if ($h.Line -match 'device_account_limit') {
                Info ("  [{0}] 被拒: device_account_limit" -f $ts)
                $refusals++
            }
            else { Info ("  [{0}] free-device 记录" -f $ts) }
        }
        if (-not $hits) { Info "  本日志中没有 free-device 记录" }
    }
    else { Warn "$logDir 下没有 croli-server 日志" }
}
else { Warn "日志目录不存在: $logDir（Croli 可能未安装或从未运行）" }

# 5. 建议
Write-Host ''
if ($refusals -gt 0) {
    Write-Host '[建议] 日志中存在 device_account_limit 拒绝记录。'
    Write-Host '  若 Croli 现在仍报此错：先跑软重置 reset-croli-device.ps1 -Phase cleanup，'
    Write-Host '  登录新账号仍被拒再跑硬重置 -Phase full。'
    Write-Host '  若这些记录发生在最近一次重置之前，则无需处理。'
}
else {
    Write-Host '[建议] 最新日志中没有拒绝记录。'
    Write-Host '  若 Croli 仍报 device_account_limit，请确认报错时间与日志日期是否一致，'
    Write-Host '  或直接按 SKILL.md 第 1 步执行软重置。'
}
