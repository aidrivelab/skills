#!/usr/bin/env python3
"""
Croli 设备身份诊断与重置工具（跨平台版）

主要功能：
1. 诊断模式：检查 Croli 安装、凭据状态、日志错误（跨平台）
2. Windows 重置：执行两阶段设备身份重置（仅 Windows）
3. 平台检测：自动识别操作系统并提供适当功能

使用方式：
  python croli_device_reset.py diagnose    # 诊断模式（所有平台）
  python croli_device_reset.py cleanup     # 软重置（仅 Windows）
  python croli_device_reset.py full        # 硬重置（仅 Windows）
"""

import os
import sys
import platform
import json
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple

# 控制台统一按 UTF-8 输出：Windows 默认 GBK 编码无法输出中文与符号，会抛 UnicodeEncodeError。
# reconfigure 在 Python 3.7+ 可用，失败时回退到 errors="replace" 以避免整段输出中断。
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except (ValueError, OSError):
            pass


class PlatformDetector:
    """平台检测器"""
    
    @staticmethod
    def get_platform() -> str:
        """获取当前平台"""
        system = platform.system().lower()
        if system == "windows":
            return "windows"
        elif system == "darwin":
            return "macos"
        elif system == "linux":
            return "linux"
        else:
            return "unknown"
    
    @staticmethod
    def is_windows() -> bool:
        """是否 Windows 系统"""
        return PlatformDetector.get_platform() == "windows"
    
    @staticmethod
    def is_macos() -> bool:
        """是否 macOS 系统"""
        return PlatformDetector.get_platform() == "macos"
    
    @staticmethod
    def is_linux() -> bool:
        """是否 Linux 系统"""
        return PlatformDetector.get_platform() == "linux"


class CroliDiagnostic:
    """Croli 诊断工具（跨平台）"""
    
    def __init__(self):
        self.platform = PlatformDetector.get_platform()
        self.is_windows = PlatformDetector.is_windows()
        self.results = {
            "platform": self.platform,
            "timestamp": datetime.now().isoformat(),
            "diagnostics": {}
        }
    
    def check_croli_installation(self) -> Dict:
        """检查 Croli 安装"""
        diagnostic = {
            "installed": False,
            "locations": [],
            "errors": []
        }
        
        # Windows 安装路径
        if self.is_windows:
            windows_paths = [
                Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Croli",
                Path(os.environ.get("ProgramFiles", "")) / "Croli",
                Path(os.environ.get("ProgramFiles(x86)", "")) / "Croli",
            ]
            
            for path in windows_paths:
                if path.exists():
                    diagnostic["installed"] = True
                    diagnostic["locations"].append(str(path))
        
        # macOS 安装路径
        elif PlatformDetector.is_macos():
            mac_paths = [
                Path("/Applications/Croli.app"),
                Path.home() / "Applications" / "Croli.app",
            ]
            
            for path in mac_paths:
                if path.exists():
                    diagnostic["installed"] = True
                    diagnostic["locations"].append(str(path))
        
        # Linux 安装路径
        elif PlatformDetector.is_linux():
            linux_paths = [
                Path("/opt/croli"),
                Path.home() / ".local" / "share" / "croli",
            ]
            
            for path in linux_paths:
                if path.exists():
                    diagnostic["installed"] = True
                    diagnostic["locations"].append(str(path))
        
        if not diagnostic["installed"]:
            diagnostic["errors"].append("Croli 未在标准位置找到")
        
        return diagnostic
    
    def check_data_directories(self) -> Dict:
        """检查数据目录"""
        diagnostic = {
            "exists": False,
            "paths": [],
            "size_mb": 0
        }
        
        data_paths = []
        
        # Windows 数据目录
        if self.is_windows:
            appdata = Path(os.environ.get("APPDATA", ""))
            if appdata:
                croli_data = appdata / "Croli"
                if croli_data.exists():
                    data_paths.append(croli_data)
        
        # macOS 数据目录
        elif PlatformDetector.is_macos():
            app_support = Path.home() / "Library" / "Application Support"
            croli_data = app_support / "Croli"
            if croli_data.exists():
                data_paths.append(croli_data)
        
        # Linux 数据目录
        elif PlatformDetector.is_linux():
            local_share = Path.home() / ".local" / "share"
            croli_data = local_share / "croli"
            if croli_data.exists():
                data_paths.append(croli_data)
        
        # 检查配置文件目录
        config_home = Path.home() / ".croli"
        if config_home.exists():
            data_paths.append(config_home)
        
        if data_paths:
            diagnostic["exists"] = True
            diagnostic["paths"] = [str(p) for p in data_paths]
            
            # 计算总大小
            total_size = 0
            for path in data_paths:
                for file in path.rglob("*"):
                    if file.is_file():
                        total_size += file.stat().st_size
            
            diagnostic["size_mb"] = round(total_size / (1024 * 1024), 2)
        
        return diagnostic
    
    def check_logs_for_errors(self) -> Dict:
        """检查日志中的错误"""
        diagnostic = {
            "has_errors": False,
            "device_account_limit_found": False,
            "error_messages": [],
            "log_files": []
        }
        
        log_patterns = []
        
        # Windows 日志路径
        if self.is_windows:
            user_profile = Path(os.environ.get("USERPROFILE", ""))
            if user_profile:
                log_dir = user_profile / ".croli" / "logs"
                if log_dir.exists():
                    log_patterns.append(log_dir / "croli-server.*.log")
                    log_patterns.append(log_dir / "croli.*.log")
        
        # macOS/Linux 日志路径
        else:
            log_dir = Path.home() / ".croli" / "logs"
            if log_dir.exists():
                log_patterns.append(log_dir / "croli-server.*.log")
                log_patterns.append(log_dir / "croli.*.log")
        
        # 扫描日志文件
        seen = set()  # 同一日志行只记一次，避免多关键字重复命中
        for pattern in log_patterns:
            for log_file in Path(pattern.parent).glob(pattern.name):
                diagnostic["log_files"].append(str(log_file))
                
                try:
                    content = log_file.read_text(encoding='utf-8', errors='ignore')
                    
                    # 检查常见错误（只匹配真正指向额度拒绝的行）
                    error_indicators = [
                        ("device_account_limit", "设备账号限制"),
                        ("Too many accounts", "账号数量超限"),
                        ("free model service unavailable", "免费模型服务不可用"),
                        ("register refused", "注册被拒"),
                    ]
                    
                    lines = content.split('\n')
                    for i, line in enumerate(lines):
                        for error_en, error_zh in error_indicators:
                            if error_en not in line and error_zh not in line:
                                continue
                            
                            diagnostic["has_errors"] = True
                            if error_en == "device_account_limit":
                                diagnostic["device_account_limit_found"] = True
                            
                            key = (str(log_file.name), i + 1)
                            if key in seen:
                                break
                            seen.add(key)
                            
                            # 只保留命中行本身，避免把相邻的无关 INFO 行显示成"错误"
                            snippet = line.strip()
                            diagnostic["error_messages"].append({
                                "file": str(log_file.name),
                                "line": i + 1,
                                "error": error_en,
                                "context": snippet[:200] + "..." if len(snippet) > 200 else snippet,
                            })
                            break
                
                except Exception as e:
                    diagnostic["error_messages"].append({
                        "file": str(log_file.name),
                        "error": f"读取失败: {e}"
                    })
        
        return diagnostic
    
    def get_platform_specific_info(self) -> Dict:
        """获取平台特定信息"""
        info = {
            "platform": self.platform,
            "python_version": platform.python_version(),
            "architecture": platform.architecture()[0],
            "machine": platform.machine(),
            "croli_support": "full" if self.is_windows else "diagnostic_only"
        }
        
        return info
    
    def run_all_checks(self) -> Dict:
        """运行所有检查"""
        self.results["diagnostics"] = {
            "installation": self.check_croli_installation(),
            "data_directories": self.check_data_directories(),
            "log_errors": self.check_logs_for_errors(),
            "platform_info": self.get_platform_specific_info()
        }
        
        # 汇总建议
        recommendations = []
        
        if not self.results["diagnostics"]["installation"]["installed"]:
            recommendations.append("Croli 未安装或不在标准位置")
        
        if self.results["diagnostics"]["log_errors"]["device_account_limit_found"]:
            if self.is_windows:
                recommendations.append("发现 device_account_limit 错误 - 可尝试使用重置功能")
            else:
                recommendations.append("发现 device_account_limit 错误 - 非 Windows 系统请联系官方支持")
        
        if not self.results["diagnostics"]["data_directories"]["exists"]:
            recommendations.append("未找到 Croli 数据目录 - 可能从未登录过")
        
        self.results["recommendations"] = recommendations
        
        return self.results
    
    def print_results(self):
        """打印诊断结果"""
        print("\n" + "="*60)
        print("Croli 设备诊断报告")
        print("="*60)
        
        diag = self.results["diagnostics"]
        
        print(f"\n平台: {diag['platform_info']['platform']} ({diag['platform_info']['architecture']})")
        print(f"Croli 支持: {diag['platform_info']['croli_support']}")
        
        print(f"\n1. 安装检查:")
        install = diag["installation"]
        if install["installed"]:
            print(f"   ✓ 已安装")
            for loc in install["locations"]:
                print(f"     位置: {loc}")
        else:
            print(f"   ✗ 未在标准位置找到")
            for err in install["errors"]:
                print(f"     提示: {err}")
        
        print(f"\n2. 数据目录:")
        data = diag["data_directories"]
        if data["exists"]:
            print(f"   ✓ 数据目录存在 ({data['size_mb']} MB)")
            for path in data["paths"]:
                print(f"     路径: {path}")
        else:
            print(f"   ✗ 未找到数据目录")
        
        print(f"\n3. 日志错误检查:")
        logs = diag["log_errors"]
        if logs["log_files"]:
            print(f"   ✓ 找到 {len(logs['log_files'])} 个日志文件")
            
            if logs["device_account_limit_found"]:
                print(f"   ⚠ 发现 device_account_limit 错误")
                if self.is_windows:
                    print(f"      建议: 运行重置功能解决")
                else:
                    print(f"      注意: 非 Windows 系统无法使用本工具重置")
            
            if logs["has_errors"]:
                print(f"   ⚠ 发现 {len(logs['error_messages'])} 个错误")
                for i, err in enumerate(logs["error_messages"][:3], 1):
                    print(f"     错误 {i}: {err.get('error', '未知错误')}")
                    if "context" in err:
                        print(f"       上下文: {err['context']}")
        else:
            print(f"   ✗ 未找到日志文件")
        
        print(f"\n4. 建议:")
        if self.results["recommendations"]:
            for i, rec in enumerate(self.results["recommendations"], 1):
                print(f"   {i}. {rec}")
        else:
            print(f"   ✓ 未发现明显问题")
        
        # 平台特定建议
        if not self.is_windows:
            print(f"\n⚠ 平台限制提醒:")
            print(f"   本技能的核心重置功能仅支持 Windows 系统")
            print(f"   当前平台: {self.platform}")
            print(f"   替代方案:")
            print(f"     1. 使用 Windows 虚拟机运行 Croli")
            print(f"     2. 联系 Croli 官方支持")
            print(f"     3. 在其他设备上创建新账号")
        
        print("\n" + "="*60)


class WindowsCroliResetter:
    """Windows 专用 Croli 重置工具"""
    
    def __init__(self):
        if not PlatformDetector.is_windows():
            raise RuntimeError("此功能仅支持 Windows 系统")
        
        import ctypes
        self.advapi32 = ctypes.windll.advapi32
        
    def _cred_delete(self, target_name: str) -> bool:
        """删除凭据管理器中的条目"""
        try:
            # 定义 CredDelete 函数
            self.advapi32.CredDeleteW.argtypes = [
                ctypes.c_wchar_p,  # TargetName
                ctypes.c_uint,     # Type
                ctypes.c_uint      # Flags
            ]
            
            # CRED_TYPE_GENERIC = 1
            result = self.advapi32.CredDeleteW(target_name, 1, 0)
            return bool(result)
        
        except Exception as e:
            print(f"删除凭据失败 {target_name}: {e}")
            return False
    
    def cleanup_credentials(self):
        """清理 Croli 凭据"""
        print("清理 Croli 凭据...")
        
        targets = [
            "secret:free-device-key.croli",
            "secret:credits_installation_id.croli"
        ]
        
        deleted = 0
        for target in targets:
            if self._cred_delete(target):
                print(f"  ✓ 已删除: {target}")
                deleted += 1
            else:
                print(f"  ✗ 不存在或删除失败: {target}")
        
        return deleted > 0
    
    def cleanup_session_data(self):
        """清理会话数据"""
        print("清理会话数据...")
        
        appdata = Path(os.environ.get("APPDATA", ""))
        if not appdata:
            print("  ✗ 无法确定 APPDATA 目录")
            return False
        
        croli_dir = appdata / "Croli"
        if not croli_dir.exists():
            print(f"  ✗ 目录不存在: {croli_dir}")
            return False
        
        # 要清理的目录（聊天记录数据库 croli.db 不清理）
        dirs_to_clean = [
            "Local Storage",
            "Session Storage", 
            "IndexedDB",
            "WebStorage",
            "Network",
            "onboarding",
            "blob_storage",
            "Shared Dictionary",
            "Cache",
            "Code Cache",
            "GPUCache",
            "DawnGraphiteCache",
            "DawnWebGPUCache",
            "Crashpad"
        ]
        
        cleaned = 0
        for dir_name in dirs_to_clean:
            dir_path = croli_dir / dir_name
            if dir_path.exists():
                try:
                    import shutil
                    shutil.rmtree(dir_path, ignore_errors=True)
                    print(f"  ✓ 已清理: {dir_name}")
                    cleaned += 1
                except Exception as e:
                    print(f"  ✗ 清理失败 {dir_name}: {e}")
        
        # 清理个别文件
        files_to_clean = [
            "error-telemetry.json",
            ".updaterId",
            "git-credential-croli.bat"
        ]
        
        for file_name in files_to_clean:
            file_path = croli_dir / file_name
            if file_path.exists():
                try:
                    file_path.unlink()
                    print(f"  ✓ 已删除: {file_name}")
                except Exception as e:
                    print(f"  ✗ 删除失败 {file_name}: {e}")
        
        return cleaned > 0
    
    def backup_machine_guid(self) -> Optional[str]:
        """备份当前 MachineGuid"""
        print("备份 MachineGuid...")
        
        try:
            import winreg
            
            # 打开注册表键
            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"SOFTWARE\Microsoft\Cryptography",
                0,
                winreg.KEY_READ | winreg.KEY_WOW64_64KEY
            )
            
            # 读取 MachineGuid
            guid, _ = winreg.QueryValueEx(key, "MachineGuid")
            winreg.CloseKey(key)
            
            # 保存备份
            backup_file = Path.home() / f"MachineGuid-backup-{datetime.now().strftime('%Y%m%d-%H%M%S')}.txt"
            backup_file.write_text(f"Original MachineGuid: {guid}\nBackup time: {datetime.now().isoformat()}\n")
            
            print(f"  ✓ 已备份到: {backup_file}")
            print(f"    原值: {guid}")
            
            return guid
        
        except Exception as e:
            print(f"  ✗ 备份失败: {e}")
            return None
    
    def rotate_machine_guid(self):
        """更换 MachineGuid"""
        print("更换 MachineGuid...")
        
        # 首先备份
        original_guid = self.backup_machine_guid()
        if not original_guid:
            print("  ✗ 无法备份，停止更换")
            return False
        
        try:
            import winreg
            import uuid
            
            # 生成新 GUID
            new_guid = str(uuid.uuid4())
            
            print(f"  新值: {new_guid}")
            print("  需要管理员权限...")
            
            # 尝试写入（需要管理员权限）
            try:
                key = winreg.OpenKey(
                    winreg.HKEY_LOCAL_MACHINE,
                    r"SOFTWARE\Microsoft\Cryptography",
                    0,
                    winreg.KEY_WRITE | winreg.KEY_WOW64_64KEY
                )
                
                winreg.SetValueEx(key, "MachineGuid", 0, winreg.REG_SZ, new_guid)
                winreg.CloseKey(key)
                
                print(f"  ✓ MachineGuid 已更换")
                print(f"     原值: {original_guid}")
                print(f"     新值: {new_guid}")
                
                # 验证
                key = winreg.OpenKey(
                    winreg.HKEY_LOCAL_MACHINE,
                    r"SOFTWARE\Microsoft\Cryptography",
                    0,
                    winreg.KEY_READ | winreg.KEY_WOW64_64KEY
                )
                verified_guid, _ = winreg.QueryValueEx(key, "MachineGuid")
                winreg.CloseKey(key)
                
                if verified_guid == new_guid:
                    print(f"  ✓ 验证通过")
                    return True
                else:
                    print(f"  ✗ 验证失败: {verified_guid}")
                    return False
            
            except PermissionError:
                print("  ✗ 权限不足，需要以管理员身份运行")
                print("     请右键点击命令行/终端，选择『以管理员身份运行』")
                return False
        
        except Exception as e:
            print(f"  ✗ 更换失败: {e}")
            return False
    
    def kill_croli_processes(self):
        """关闭 Croli 相关进程"""
        print("关闭 Croli 进程...")
        
        try:
            import psutil
            
            processes = []
            for proc in psutil.process_iter(['pid', 'name']):
                try:
                    name = proc.info['name'].lower() if proc.info['name'] else ''
                    if 'croli' in name:
                        processes.append(proc)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            
            if processes:
                for proc in processes:
                    try:
                        proc.terminate()
                        print(f"  ✓ 已终止: {proc.info['name']} (PID: {proc.info['pid']})")
                    except Exception as e:
                        print(f"  ✗ 终止失败 {proc.info['name']}: {e}")
                
                # 等待进程结束
                import time
                time.sleep(2)
            else:
                print("  ✓ 未发现运行的 Croli 进程")
            
            return True
        
        except ImportError:
            print("  ⚠ 未安装 psutil，跳过进程关闭")
            print("     请手动关闭 Croli 应用")
            return False
        except Exception as e:
            print(f"  ✗ 进程关闭失败: {e}")
            return False
    
    def restart_croli(self):
        """重启 Croli"""
        print("重启 Croli...")
        
        # 查找 Croli 可执行文件
        possible_paths = [
            Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Croli" / "Croli.exe",
            Path(os.environ.get("ProgramFiles", "")) / "Croli" / "Croli.exe",
            Path(os.environ.get("ProgramFiles(x86)", "")) / "Croli" / "Croli.exe",
        ]
        
        croli_exe = None
        for path in possible_paths:
            if path.exists():
                croli_exe = path
                break
        
        if croli_exe:
            try:
                subprocess.Popen([str(croli_exe)], shell=True)
                print(f"  ✓ 已启动: {croli_exe}")
                return True
            except Exception as e:
                print(f"  ✗ 启动失败: {e}")
                return False
        else:
            print("  ⚠ 未找到 Croli 可执行文件，请手动启动")
            return False


def print_usage():
    """打印使用说明"""
    print("Croli 设备身份诊断与重置工具")
    print("="*50)
    print("使用方法:")
    print("  python croli_device_reset.py diagnose    # 诊断模式（所有平台）")
    print("  python croli_device_reset.py cleanup     # 软重置（仅 Windows）")
    print("  python croli_device_reset.py full        # 硬重置（仅 Windows）")
    print("\n说明:")
    print("  [*] diagnose: 检查 Croli 安装、日志错误、平台兼容性")
    print("  [*] cleanup:  删除凭据 + 清理会话数据 + 重启 Croli")
    print("  [*] full:     cleanup + 备份并更换 MachineGuid（需要管理员权限）")
    print("\n注意:")
    print("  [*] 重置功能仅支持 Windows 系统")
    print("  • 非 Windows 系统只能使用 diagnose 模式")
    print("  • full 模式需要以管理员身份运行")


def main():
    """主函数"""
    if len(sys.argv) != 2:
        print_usage()
        sys.exit(1)
    
    command = sys.argv[1].lower()
    
    # 诊断模式（所有平台）
    if command == "diagnose":
        print("运行 Croli 设备诊断...")
        diagnostic = CroliDiagnostic()
        diagnostic.run_all_checks()
        diagnostic.print_results()
        
        # 保存诊断报告
        report_file = Path.home() / f"croli-diagnostic-{datetime.now().strftime('%Y%m%d-%H%M%S')}.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(diagnostic.results, f, indent=2, ensure_ascii=False)
        
        print(f"\n诊断报告已保存: {report_file}")
    
    # 重置功能（仅 Windows）
    elif command in ["cleanup", "full"]:
        if not PlatformDetector.is_windows():
            print("错误: 重置功能仅支持 Windows 系统")
            print(f"当前平台: {PlatformDetector.get_platform()}")
            print("请使用 'diagnose' 模式进行诊断")
            sys.exit(1)
        
        print(f"运行 Croli 设备重置 ({command})...")
        print("="*60)
        
        try:
            resetter = WindowsCroliResetter()
            
            # 1. 关闭进程
            if not resetter.kill_croli_processes():
                print("警告: 进程关闭可能不完整")
            
            # 2. 清理凭据
            print("\n" + "-"*40)
            if not resetter.cleanup_credentials():
                print("警告: 凭据清理可能不完整")
            
            # 3. 清理会话数据
            print("\n" + "-"*40)
            if not resetter.cleanup_session_data():
                print("警告: 会话数据清理可能不完整")
            
            # 4. 硬重置：更换 MachineGuid
            if command == "full":
                print("\n" + "-"*40)
                print("执行硬重置（更换 MachineGuid）...")
                print("注意: 此操作需要管理员权限")
                print("      将备份当前 MachineGuid 并生成新的")
                print("      按 Ctrl+C 取消，或按 Enter 继续...")
                
                try:
                    input()
                except KeyboardInterrupt:
                    print("\n操作已取消")
                    sys.exit(0)
                
                if not resetter.rotate_machine_guid():
                    print("错误: MachineGuid 更换失败")
                    print("软重置部分已完成，硬重置部分未执行")
            
            # 5. 重启 Croli
            print("\n" + "-"*40)
            resetter.restart_croli()
            
            print("\n" + "="*60)
            print("重置完成！")
            print("\n下一步:")
            print("  1. 用新账号登录 Croli")
            print("  2. 检查是否能领取积分")
            print("  3. 如仍有问题，查看日志确认")
            
            if command == "full":
                print("\n重要:")
                print("  • MachineGuid 已备份到用户目录")
                print("  • 如需还原，可用备份文件中的原值")
        
        except Exception as e:
            print(f"重置过程中出错: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
    
    else:
        print(f"未知命令: {command}")
        print_usage()
        sys.exit(1)


if __name__ == "__main__":
    main()