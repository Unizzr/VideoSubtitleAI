"""
依赖检查模块
在程序启动时自动验证所有必需依赖
提供详细的错误信息和安装指南
"""

import os
import sys
import importlib.util
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, field
from enum import Enum


class DependencyStatus(Enum):
    """依赖状态枚举"""
    OK = "ok"
    MISSING = "missing"
    VERSION_TOO_OLD = "version_too_old"
    ERROR = "error"


@dataclass
class DependencyInfo:
    """依赖信息"""
    name: str
    display_name: str
    required: bool = True
    installed: bool = False
    version: Optional[str] = None
    status: DependencyStatus = DependencyStatus.MISSING
    error_message: Optional[str] = None
    install_guide: List[str] = field(default_factory=list)
    
    def is_ok(self) -> bool:
        """检查是否满足要求"""
        return self.status == DependencyStatus.OK


class DependencyChecker:
    """
    依赖检查器
    验证所有必需的依赖是否已安装
    """
    
    # 必需的 Python 包
    REQUIRED_PACKAGES = [
        {
            'name': 'torch',
            'display_name': 'PyTorch',
            'required': True,
            'min_version': '2.0.0',
            'install_guide': [
                "GPU版本 (推荐):",
                "  pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118",
                "",
                "CPU版本:",
                "  pip3 install torch torchvision torchaudio",
            ]
        },
        {
            'name': 'whisper',
            'display_name': 'OpenAI Whisper',
            'required': True,
            'min_version': None,
            'install_guide': [
                "pip install openai-whisper",
            ]
        },
        {
            'name': 'numpy',
            'display_name': 'NumPy',
            'required': True,
            'min_version': '1.20.0',
            'install_guide': [
                "pip install numpy",
            ]
        },
        {
            'name': 'tqdm',
            'display_name': 'tqdm (进度条)',
            'required': False,
            'min_version': None,
            'install_guide': [
                "pip install tqdm",
            ]
        },
    ]
    
    # 系统工具
    SYSTEM_TOOLS = [
        {
            'name': 'ffmpeg',
            'display_name': 'FFmpeg',
            'required': True,
            'install_guide_windows': [
                "方法1: 使用 winget 安装 (推荐)",
                "   以管理员身份打开 PowerShell，运行:",
                "   winget install Gyan.FFmpeg",
                "",
                "方法2: 使用 Chocolatey 安装",
                "   choco install ffmpeg",
                "",
                "方法3: 手动安装",
                "   1. 访问 https://www.gyan.dev/ffmpeg/builds/",
                "   2. 下载 'ffmpeg-release-full.7z'",
                "   3. 解压到 C:\\ffmpeg",
                "   4. 将 C:\\ffmpeg\\bin 添加到系统 PATH 环境变量",
                "",
                "⚠️ 安装后需要重启命令行/IDE才能生效！",
            ],
            'install_guide_macos': [
                "方法1: 使用 Homebrew 安装 (推荐)",
                "   brew install ffmpeg",
                "",
                "方法2: 使用 MacPorts 安装",
                "   sudo port install ffmpeg",
                "",
                "方法3: 手动安装",
                "   从 https://evermeet.cx/ffmpeg/ 下载并安装",
            ],
            'install_guide_linux': [
                "Ubuntu/Debian:",
                "   sudo apt update",
                "   sudo apt install ffmpeg",
                "",
                "Fedora/RHEL:",
                "   sudo dnf install ffmpeg",
                "",
                "Arch Linux:",
                "   sudo pacman -S ffmpeg",
            ],
        }
    ]
    
    def __init__(self):
        """初始化依赖检查器"""
        self.packages: Dict[str, DependencyInfo] = {}
        self.system_tools: Dict[str, DependencyInfo] = {}
        self.python_version_ok: bool = True
        self.python_version_info: Optional[Tuple[int, int, int]] = None
        self._checked: bool = False
    
    def _get_platform(self) -> str:
        """
        获取当前平台
        
        Returns:
            'windows', 'macos', 或 'linux'
        """
        if sys.platform == 'win32':
            return 'windows'
        elif sys.platform == 'darwin':
            return 'macos'
        else:
            return 'linux'
    
    def check_python_version(self) -> bool:
        """
        检查 Python 版本
        
        Returns:
            版本是否满足要求
        """
        self.python_version_info = sys.version_info[:3]
        major, minor, micro = self.python_version_info
        
        # 要求 Python 3.8 - 3.11
        # Whisper 在 Python 3.12+ 可能有兼容性问题
        if (major, minor) < (3, 8):
            self.python_version_ok = False
            return False
        
        if (major, minor) >= (3, 12):
            # Python 3.12+ 可能有兼容性问题，但不直接阻止
            self.python_version_ok = True
            return True
        
        self.python_version_ok = True
        return True
    
    def check_package(self, package_info: dict) -> DependencyInfo:
        """
        检查单个 Python 包
        
        Args:
            package_info: 包信息字典
            
        Returns:
            依赖信息对象
        """
        name = package_info['name']
        display_name = package_info['display_name']
        required = package_info['required']
        min_version = package_info.get('min_version')
        install_guide = package_info.get('install_guide', [])
        
        info = DependencyInfo(
            name=name,
            display_name=display_name,
            required=required,
            install_guide=install_guide,
        )
        
        try:
            # 尝试导入包
            spec = importlib.util.find_spec(name)
            if spec is None:
                info.status = DependencyStatus.MISSING
                info.installed = False
                info.error_message = f"包 {display_name} ({name}) 未安装"
                return info
            
            # 尝试获取版本
            module = importlib.import_module(name)
            info.installed = True
            
            # 获取版本号
            version = None
            if hasattr(module, '__version__'):
                version = module.__version__
            elif name == 'whisper':
                # whisper 可能没有 __version__
                try:
                    import openai_whisper
                    if hasattr(openai_whisper, '__version__'):
                        version = openai_whisper.__version__
                except ImportError:
                    pass
            
            info.version = version
            
            # 检查版本要求
            if min_version and version:
                try:
                    from packaging.version import parse as parse_version
                    if parse_version(version) < parse_version(min_version):
                        info.status = DependencyStatus.VERSION_TOO_OLD
                        info.error_message = f"包 {display_name} 版本 {version} 太旧，要求 >= {min_version}"
                        return info
                except ImportError:
                    # 如果没有 packaging 模块，跳过版本检查
                    pass
            
            info.status = DependencyStatus.OK
            
        except ImportError as e:
            info.status = DependencyStatus.MISSING
            info.installed = False
            info.error_message = f"导入包 {display_name} 失败: {e}"
            
        except Exception as e:
            info.status = DependencyStatus.ERROR
            info.error_message = f"检查包 {display_name} 时发生错误: {e}"
        
        return info
    
    def check_all_packages(self) -> Dict[str, DependencyInfo]:
        """
        检查所有 Python 包
        
        Returns:
            包信息字典
        """
        for package_info in self.REQUIRED_PACKAGES:
            name = package_info['name']
            self.packages[name] = self.check_package(package_info)
        
        return self.packages
    
    def check_ffmpeg(self) -> DependencyInfo:
        """
        检查 FFmpeg
        
        Returns:
            FFmpeg 依赖信息
        """
        tool_info = self.SYSTEM_TOOLS[0]
        name = tool_info['name']
        display_name = tool_info['display_name']
        
        platform = self._get_platform()
        if platform == 'windows':
            install_guide = tool_info['install_guide_windows']
        elif platform == 'macos':
            install_guide = tool_info['install_guide_macos']
        else:
            install_guide = tool_info['install_guide_linux']
        
        info = DependencyInfo(
            name=name,
            display_name=display_name,
            required=True,
            install_guide=install_guide,
        )
        
        try:
            # 使用 audio_processor 中的检查
            from audio_processor import check_ffmpeg_available, FFmpegNotFoundError
            
            available, error_msg = check_ffmpeg_available()
            
            if available:
                info.status = DependencyStatus.OK
                info.installed = True
                
                # 尝试获取版本
                try:
                    from audio_processor import AudioProcessor
                    processor = AudioProcessor()
                    ffmpeg_info = processor.get_ffmpeg_info()
                    info.version = ffmpeg_info.get('version')
                except Exception:
                    pass
            else:
                info.status = DependencyStatus.MISSING
                info.installed = False
                info.error_message = error_msg
                
        except ImportError:
            # 如果无法导入 audio_processor，使用 shutil.which 检查
            import shutil
            ffmpeg_path = shutil.which('ffmpeg')
            
            if ffmpeg_path:
                # 验证是否可执行
                try:
                    import subprocess
                    result = subprocess.run(
                        [ffmpeg_path, '-version'],
                        capture_output=True,
                        text=True,
                        timeout=10
                    )
                    if result.returncode == 0:
                        info.status = DependencyStatus.OK
                        info.installed = True
                        # 尝试解析版本
                        import re
                        first_line = result.stdout.split('\n')[0]
                        version_match = re.search(r'ffmpeg version (\S+)', first_line, re.IGNORECASE)
                        if version_match:
                            info.version = version_match.group(1)
                    else:
                        info.status = DependencyStatus.ERROR
                        info.error_message = f"FFmpeg 执行失败: {result.stderr}"
                except Exception as e:
                    info.status = DependencyStatus.ERROR
                    info.error_message = f"检查 FFmpeg 时发生错误: {e}"
            else:
                info.status = DependencyStatus.MISSING
                info.installed = False
                info.error_message = "未找到 FFmpeg"
        
        self.system_tools[name] = info
        return info
    
    def check_all(self) -> bool:
        """
        执行所有依赖检查
        
        Returns:
            所有必需依赖是否都满足
        """
        self._checked = True
        
        # 检查 Python 版本
        self.check_python_version()
        
        # 检查 Python 包
        self.check_all_packages()
        
        # 检查系统工具
        self.check_ffmpeg()
        
        return self.is_all_ok()
    
    def is_all_ok(self) -> bool:
        """
        检查所有必需依赖是否都满足
        
        Returns:
            是否满足
        """
        if not self.python_version_ok:
            return False
        
        # 检查必需的包
        for name, info in self.packages.items():
            if info.required and not info.is_ok():
                return False
        
        # 检查必需的系统工具
        for name, info in self.system_tools.items():
            if info.required and not info.is_ok():
                return False
        
        return True
    
    def get_missing_dependencies(self) -> List[DependencyInfo]:
        """
        获取缺失或有问题的依赖
        
        Returns:
            有问题的依赖列表
        """
        missing = []
        
        # 检查必需的包
        for name, info in self.packages.items():
            if info.required and not info.is_ok():
                missing.append(info)
        
        # 检查必需的系统工具
        for name, info in self.system_tools.items():
            if info.required and not info.is_ok():
                missing.append(info)
        
        return missing
    
    def get_warning_dependencies(self) -> List[DependencyInfo]:
        """
        获取可选但缺失的依赖（警告级别）
        
        Returns:
            可选但缺失的依赖列表
        """
        warnings = []
        
        for name, info in self.packages.items():
            if not info.required and not info.is_ok():
                warnings.append(info)
        
        return warnings
    
    def generate_report(self, show_ok: bool = False) -> str:
        """
        生成依赖检查报告
        
        Args:
            show_ok: 是否显示状态正常的依赖
            
        Returns:
            报告字符串
        """
        lines = []
        lines.append("=" * 60)
        lines.append("              VideoSubtitleAI 依赖检查报告")
        lines.append("=" * 60)
        lines.append("")
        
        # Python 版本
        lines.append("【Python 版本】")
        if self.python_version_info:
            version_str = f"{self.python_version_info[0]}.{self.python_version_info[1]}.{self.python_version_info[2]}"
            status = "✓ 兼容" if self.python_version_ok else "✗ 不兼容"
            lines.append(f"  当前版本: {version_str}")
            lines.append(f"  状态: {status}")
            if not self.python_version_ok:
                lines.append(f"  要求: Python 3.8 - 3.11")
        lines.append("")
        
        # Python 包
        lines.append("【Python 包】")
        for name, info in self.packages.items():
            if not show_ok and info.is_ok():
                continue
            
            status_icon = "✓" if info.is_ok() else "✗"
            status_text = "OK" if info.is_ok() else f"问题: {info.error_message}"
            required_text = "[必需]" if info.required else "[可选]"
            
            version_str = f" v{info.version}" if info.version else ""
            lines.append(f"  {status_icon} {info.display_name}{version_str} {required_text}")
            if not info.is_ok():
                lines.append(f"     {status_text}")
                if info.install_guide:
                    lines.append(f"     安装指南:")
                    for guide_line in info.install_guide:
                        lines.append(f"       {guide_line}")
            lines.append("")
        
        # 系统工具
        lines.append("【系统工具】")
        for name, info in self.system_tools.items():
            if not show_ok and info.is_ok():
                continue
            
            status_icon = "✓" if info.is_ok() else "✗"
            status_text = "OK" if info.is_ok() else f"问题: {info.error_message}"
            
            version_str = f" v{info.version}" if info.version else ""
            lines.append(f"  {status_icon} {info.display_name}{version_str}")
            if not info.is_ok():
                lines.append(f"     {status_text}")
                if info.install_guide:
                    lines.append(f"     安装指南:")
                    for guide_line in info.install_guide:
                        lines.append(f"       {guide_line}")
            lines.append("")
        
        # 总结
        lines.append("【总结】")
        if self.is_all_ok():
            lines.append("  ✓ 所有必需依赖已满足！")
            warnings = self.get_warning_dependencies()
            if warnings:
                lines.append(f"  ⚠  {len(warnings)} 个可选依赖未安装（不影响核心功能）")
        else:
            missing = self.get_missing_dependencies()
            lines.append(f"  ✗ {len(missing)} 个必需依赖未满足，请安装后重试")
        lines.append("")
        lines.append("=" * 60)
        
        return '\n'.join(lines)
    
    def print_report(self, show_ok: bool = False):
        """
        打印依赖检查报告到控制台
        
        Args:
            show_ok: 是否显示状态正常的依赖
        """
        report = self.generate_report(show_ok=show_ok)
        
        # 添加颜色（如果支持）
        try:
            from colorama import init, Fore, Style
            init()
            
            # 简单的颜色替换
            colored_report = report
            colored_report = colored_report.replace('✓ ', Fore.GREEN + '✓ ' + Style.RESET_ALL)
            colored_report = colored_report.replace('✗ ', Fore.RED + '✗ ' + Style.RESET_ALL)
            colored_report = colored_report.replace('⚠ ', Fore.YELLOW + '⚠ ' + Style.RESET_ALL)
            
            print(colored_report)
        except ImportError:
            print(report)


# 便捷函数
def check_dependencies() -> Tuple[bool, DependencyChecker]:
    """
    便捷函数：检查所有依赖
    
    Returns:
        (是否所有必需依赖都满足, 依赖检查器实例)
    """
    checker = DependencyChecker()
    checker.check_all()
    return checker.is_all_ok(), checker


def print_dependency_report(show_ok: bool = False):
    """
    便捷函数：打印依赖检查报告
    
    Args:
        show_ok: 是否显示状态正常的依赖
    """
    checker = DependencyChecker()
    checker.check_all()
    checker.print_report(show_ok=show_ok)


if __name__ == '__main__':
    # 当直接运行此模块时，执行依赖检查
    print_dependency_report(show_ok=True)
