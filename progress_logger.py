"""
进度显示和日志模块
提供控制台进度条、详细日志记录、错误追踪功能
"""

import os
import sys
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, Callable
from enum import Enum


class LogLevel(Enum):
    """日志级别枚举"""
    DEBUG = logging.DEBUG
    INFO = logging.INFO
    WARNING = logging.WARNING
    ERROR = logging.ERROR
    CRITICAL = logging.CRITICAL


class ProgressBar:
    """
    进度条类
    在控制台显示进度条
    """
    
    def __init__(
        self,
        total: int = 100,
        width: int = 50,
        prefix: str = "进度",
        suffix: str = "完成",
        fill: str = "█",
        empty: str = "-",
        show_percent: bool = True,
        show_count: bool = True,
        show_eta: bool = True,
    ):
        """
        初始化进度条
        
        Args:
            total: 总进度值
            width: 进度条宽度
            prefix: 前缀文本
            suffix: 后缀文本
            fill: 填充字符
            empty: 空字符
            show_percent: 是否显示百分比
            show_count: 是否显示计数
            show_eta: 是否显示预计剩余时间
        """
        self.total = total
        self.width = width
        self.prefix = prefix
        self.suffix = suffix
        self.fill = fill
        self.empty = empty
        self.show_percent = show_percent
        self.show_count = show_count
        self.show_eta = show_eta
        
        self.current = 0
        self.start_time = time.time()
        self.last_update_time = self.start_time
        self._is_finalized = False
    
    def update(
        self,
        current: Optional[int] = None,
        increment: int = 1,
        force: bool = False,
    ):
        """
        更新进度
        
        Args:
            current: 当前进度值（如为None则使用增量）
            increment: 增量值
            force: 是否强制刷新
        """
        if self._is_finalized:
            return
        
        # 更新当前值
        if current is not None:
            self.current = current
        else:
            self.current += increment
        
        # 限制范围
        self.current = max(0, min(self.current, self.total))
        
        # 显示
        self._display()
    
    def _display(self):
        """显示进度条"""
        if self.total <= 0:
            return
        
        # 计算百分比
        percent = self.current / self.total
        filled_length = int(self.width * percent)
        
        # 构建进度条
        bar = self.fill * filled_length + self.empty * (self.width - filled_length)
        
        # 构建额外信息
        extra_parts = []
        
        if self.show_percent:
            extra_parts.append(f"{percent * 100:.1f}%")
        
        if self.show_count:
            extra_parts.append(f"{self.current}/{self.total}")
        
        if self.show_eta and self.current > 0:
            elapsed = time.time() - self.start_time
            eta = elapsed / self.current * (self.total - self.current)
            extra_parts.append(f"ETA: {eta:.0f}s")
        
        extra = " | ".join(extra_parts)
        
        # 构建完整行
        line = f"\r{self.prefix}: [{bar}] {extra}"
        
        # 输出
        sys.stdout.write(line)
        sys.stdout.flush()
        
        # 如果完成，换行
        if self.current >= self.total:
            sys.stdout.write("\n")
            sys.stdout.flush()
            self._is_finalized = True
    
    def reset(self, total: Optional[int] = None):
        """
        重置进度条
        
        Args:
            total: 新的总进度值
        """
        if total is not None:
            self.total = total
        self.current = 0
        self.start_time = time.time()
        self._is_finalized = False
    
    def finish(self):
        """完成进度条"""
        self.current = self.total
        self._display()


class ConsoleLogger:
    """
    控制台日志类
    提供彩色输出、格式化日志
    """
    
    # ANSI颜色代码
    COLORS = {
        'reset': '\033[0m',
        'bold': '\033[1m',
        'dim': '\033[2m',
        'italic': '\033[3m',
        'underline': '\033[4m',
        
        'black': '\033[30m',
        'red': '\033[31m',
        'green': '\033[32m',
        'yellow': '\033[33m',
        'blue': '\033[34m',
        'magenta': '\033[35m',
        'cyan': '\033[36m',
        'white': '\033[37m',
        
        'bg_black': '\033[40m',
        'bg_red': '\033[41m',
        'bg_green': '\033[42m',
        'bg_yellow': '\033[43m',
        'bg_blue': '\033[44m',
    }
    
    # 日志级别颜色
    LEVEL_COLORS = {
        'DEBUG': 'cyan',
        'INFO': 'green',
        'WARNING': 'yellow',
        'ERROR': 'red',
        'CRITICAL': 'bg_red',
    }
    
    def __init__(
        self,
        use_color: bool = True,
        show_timestamp: bool = True,
        show_level: bool = True,
        show_module: bool = True,
    ):
        """
        初始化控制台日志
        
        Args:
            use_color: 是否使用彩色
            show_timestamp: 是否显示时间戳
            show_level: 是否显示日志级别
            show_module: 是否显示模块名
        """
        self.use_color = use_color and self._supports_color()
        self.show_timestamp = show_timestamp
        self.show_level = show_level
        self.show_module = show_module
    
    def _supports_color(self) -> bool:
        """
        检查终端是否支持彩色
        
        Returns:
            是否支持彩色
        """
        # Windows 10 及以上支持 ANSI 颜色
        if sys.platform == 'win32':
            try:
                import ctypes
                kernel32 = ctypes.windll.kernel32
                # 检查是否为虚拟终端
                mode = ctypes.c_uint32()
                handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
                if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                    return (mode.value & 0x0004) != 0  # ENABLE_VIRTUAL_TERMINAL_PROCESSING
                return False
            except:
                return False
        
        # Linux/macOS 检查是否为终端
        return hasattr(sys.stdout, 'isatty') and sys.stdout.isatty()
    
    def _colorize(self, text: str, color: str) -> str:
        """
        给文本添加颜色
        
        Args:
            text: 文本
            color: 颜色名称
            
        Returns:
            带颜色的文本
        """
        if not self.use_color:
            return text
        
        color_code = self.COLORS.get(color, '')
        reset_code = self.COLORS.get('reset', '')
        return f"{color_code}{text}{reset_code}"
    
    def format_message(
        self,
        level: str,
        message: str,
        module: str = "",
        timestamp: Optional[datetime] = None,
    ) -> str:
        """
        格式化日志消息
        
        Args:
            level: 日志级别
            message: 消息内容
            module: 模块名
            timestamp: 时间戳
            
        Returns:
            格式化后的消息
        """
        parts = []
        
        # 时间戳
        if self.show_timestamp:
            if timestamp is None:
                timestamp = datetime.now()
            time_str = timestamp.strftime('%Y-%m-%d %H:%M:%S')
            if self.use_color:
                time_str = self._colorize(time_str, 'dim')
            parts.append(time_str)
        
        # 日志级别
        if self.show_level:
            level_str = f"[{level.upper()}]"
            if self.use_color:
                color = self.LEVEL_COLORS.get(level.upper(), 'white')
                level_str = self._colorize(level_str, color)
            parts.append(level_str)
        
        # 模块名
        if self.show_module and module:
            module_str = f"[{module}]"
            if self.use_color:
                module_str = self._colorize(module_str, 'blue')
            parts.append(module_str)
        
        # 消息
        parts.append(message)
        
        return " ".join(parts)
    
    def debug(self, message: str, module: str = ""):
        """输出DEBUG级别日志"""
        print(self.format_message('DEBUG', message, module))
    
    def info(self, message: str, module: str = ""):
        """输出INFO级别日志"""
        print(self.format_message('INFO', message, module))
    
    def warning(self, message: str, module: str = ""):
        """输出WARNING级别日志"""
        print(self.format_message('WARNING', message, module))
    
    def error(self, message: str, module: str = ""):
        """输出ERROR级别日志"""
        print(self.format_message('ERROR', message, module))
    
    def critical(self, message: str, module: str = ""):
        """输出CRITICAL级别日志"""
        print(self.format_message('CRITICAL', message, module))
    
    def success(self, message: str, module: str = ""):
        """输出成功消息（绿色）"""
        if self.use_color:
            message = self._colorize(f"✓ {message}", 'green')
        else:
            message = f"✓ {message}"
        print(self.format_message('INFO', message, module))
    
    def fail(self, message: str, module: str = ""):
        """输出失败消息（红色）"""
        if self.use_color:
            message = self._colorize(f"✗ {message}", 'red')
        else:
            message = f"✗ {message}"
        print(self.format_message('ERROR', message, module))


class ProgressLogger:
    """
    进度日志管理器
    整合进度条和日志功能，提供统一的进度追踪接口
    """
    
    def __init__(
        self,
        log_dir: Optional[str] = None,
        log_level: LogLevel = LogLevel.INFO,
        log_to_console: bool = True,
        log_to_file: bool = True,
        console_logger: Optional[ConsoleLogger] = None,
    ):
        """
        初始化进度日志管理器
        
        Args:
            log_dir: 日志目录（如为None则不记录文件日志）
            log_level: 日志级别
            log_to_console: 是否输出到控制台
            log_to_file: 是否输出到文件
            console_logger: 自定义控制台日志器
        """
        self.log_dir = Path(log_dir).resolve() if log_dir else None
        self.log_level = log_level
        self.log_to_console = log_to_console
        self.log_to_file = log_to_file
        
        self.console_logger = console_logger or ConsoleLogger()
        self.logger = self._setup_logger()
        
        # 进度条字典
        self._progress_bars: Dict[str, ProgressBar] = {}
        
        # 统计信息
        self._stats = {
            'start_time': time.time(),
            'files_processed': 0,
            'files_failed': 0,
            'errors': [],
        }
    
    def _setup_logger(self) -> logging.Logger:
        """
        设置标准日志记录器
        
        Returns:
            日志记录器
        """
        logger = logging.getLogger('VideoSubtitleAI')
        logger.setLevel(self.log_level.value)
        
        # 避免重复添加处理器
        if logger.handlers:
            return logger
        
        # 格式化器
        formatter = logging.Formatter(
            '%(asctime)s [%(levelname)s] [%(name)s] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # 控制台处理器
        if self.log_to_console:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(self.log_level.value)
            console_handler.setFormatter(formatter)
            logger.addHandler(console_handler)
        
        # 文件处理器
        if self.log_to_file and self.log_dir:
            self.log_dir.mkdir(parents=True, exist_ok=True)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            log_file = self.log_dir / f"subtitle_ai_{timestamp}.log"
            
            file_handler = logging.FileHandler(log_file, encoding='utf-8')
            file_handler.setLevel(self.log_level.value)
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
            
            # 同时记录错误日志
            error_log_file = self.log_dir / f"subtitle_ai_{timestamp}_error.log"
            error_handler = logging.FileHandler(error_log_file, encoding='utf-8')
            error_handler.setLevel(logging.ERROR)
            error_handler.setFormatter(formatter)
            logger.addHandler(error_handler)
        
        return logger
    
    def log(self, level: LogLevel, message: str, module: str = ""):
        """
        记录日志
        
        Args:
            level: 日志级别
            message: 消息
            module: 模块名
        """
        # 输出到标准日志
        if module:
            self.logger.log(level.value, f"[{module}] {message}")
        else:
            self.logger.log(level.value, message)
        
        # 输出到控制台日志器
        if self.log_to_console:
            level_name = level.name.lower()
            if hasattr(self.console_logger, level_name):
                getattr(self.console_logger, level_name)(message, module)
    
    def debug(self, message: str, module: str = ""):
        self.log(LogLevel.DEBUG, message, module)
    
    def info(self, message: str, module: str = ""):
        self.log(LogLevel.INFO, message, module)
    
    def warning(self, message: str, module: str = ""):
        self.log(LogLevel.WARNING, message, module)
    
    def error(self, message: str, module: str = ""):
        self.log(LogLevel.ERROR, message, module)
        self._stats['errors'].append({
            'time': datetime.now().isoformat(),
            'message': message,
            'module': module,
        })
    
    def critical(self, message: str, module: str = ""):
        self.log(LogLevel.CRITICAL, message, module)
    
    def success(self, message: str, module: str = ""):
        """记录成功消息"""
        self._stats['files_processed'] += 1
        if self.log_to_console:
            self.console_logger.success(message, module)
        self.info(f"SUCCESS: {message}", module)
    
    def fail(self, message: str, module: str = ""):
        """记录失败消息"""
        self._stats['files_failed'] += 1
        if self.log_to_console:
            self.console_logger.fail(message, module)
        self.error(f"FAILED: {message}", module)
    
    def create_progress_bar(
        self,
        name: str,
        total: int = 100,
        **kwargs,
    ) -> ProgressBar:
        """
        创建进度条
        
        Args:
            name: 进度条名称
            total: 总进度值
            **kwargs: 其他进度条参数
            
        Returns:
            进度条对象
        """
        pb = ProgressBar(total=total, **kwargs)
        self._progress_bars[name] = pb
        return pb
    
    def get_progress_bar(self, name: str) -> Optional[ProgressBar]:
        """
        获取进度条
        
        Args:
            name: 进度条名称
            
        Returns:
            进度条对象或None
        """
        return self._progress_bars.get(name)
    
    def update_progress(self, name: str, current: Optional[int] = None, increment: int = 1):
        """
        更新进度条
        
        Args:
            name: 进度条名称
            current: 当前值
            increment: 增量
        """
        pb = self._progress_bars.get(name)
        if pb:
            pb.update(current=current, increment=increment)
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取统计信息
        
        Returns:
            统计信息字典
        """
        elapsed = time.time() - self._stats['start_time']
        
        return {
            'elapsed_time_seconds': elapsed,
            'elapsed_time_formatted': self._format_duration(elapsed),
            'files_processed': self._stats['files_processed'],
            'files_failed': self._stats['files_failed'],
            'error_count': len(self._stats['errors']),
            'errors': self._stats['errors'],
        }
    
    def _format_duration(self, seconds: float) -> str:
        """
        格式化时长
        
        Args:
            seconds: 秒数
            
        Returns:
            格式化的时长字符串
        """
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        seconds = int(seconds % 60)
        
        if hours > 0:
            return f"{hours}时{minutes}分{seconds}秒"
        elif minutes > 0:
            return f"{minutes}分{seconds}秒"
        else:
            return f"{seconds}秒"
    
    def print_summary(self):
        """打印处理摘要"""
        stats = self.get_statistics()
        
        print("\n" + "=" * 60)
        print("                    处理完成摘要")
        print("=" * 60)
        print(f"  总耗时: {stats['elapsed_time_formatted']}")
        print(f"  成功处理: {stats['files_processed']} 个文件")
        print(f"  处理失败: {stats['files_failed']} 个文件")
        
        if stats['error_count'] > 0:
            print(f"\n  错误详情:")
            for err in stats['errors']:
                print(f"    - [{err['module']}] {err['message']}")
        
        print("=" * 60 + "\n")
