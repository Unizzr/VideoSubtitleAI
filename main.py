"""
VideoSubtitleAI - 本地离线音视频转字幕工具
主程序入口，提供命令行接口
改进版：添加依赖检查，提供更友好的错误信息和安装指南
"""

import os
import sys
import argparse
import traceback
from pathlib import Path
from typing import Optional, List, Dict, Any, Callable, Tuple


def check_dependencies_and_exit() -> bool:
    """
    检查依赖并在必要时退出
    
    Returns:
        所有依赖是否满足
    """
    try:
        from dependency_checker import check_dependencies, DependencyChecker, DependencyStatus
        
        all_ok, checker = check_dependencies()
        
        if not all_ok:
            # 有缺失的依赖
            print("\n" + "=" * 60)
            print("              ⚠️  依赖检查失败")
            print("=" * 60)
            
            missing = checker.get_missing_dependencies()
            warnings = checker.get_warning_dependencies()
            
            for dep in missing:
                print(f"\n✗ {dep.display_name}: {dep.error_message}")
                if dep.install_guide:
                    print("  安装指南:")
                    for line in dep.install_guide:
                        print(f"    {line}")
            
            if warnings:
                print(f"\n⚠  {len(warnings)} 个可选依赖未安装（不影响核心功能）:")
                for dep in warnings:
                    print(f"  - {dep.display_name}")
            
            print("\n" + "=" * 60)
            print("请安装上述缺失的依赖后重试。")
            print("=" * 60 + "\n")
            return False
        else:
            print("✓ 所有必需依赖已满足")
            return True
            
    except ImportError as e:
        print(f"\n✗ 依赖检查模块加载失败: {e}")
        print("这通常表示 Python 包未正确安装。")
        print("\n请确保已安装以下必需包:")
        print("  1. PyTorch: pip install torch torchvision torchaudio")
        print("  2. Whisper: pip install openai-whisper")
        print("  3. NumPy: pip install numpy")
        print("\n同时请确保 FFmpeg 已安装:")
        print("  Windows: winget install Gyan.FFmpeg")
        print("  macOS: brew install ffmpeg")
        print("  Linux: sudo apt install ffmpeg")
        return False


# 导入自定义模块（在依赖检查后）
try:
    from audio_processor import AudioProcessor, FFmpegNotFoundError, FFmpegError
    from speech_recognizer import SpeechRecognizer
    from subtitle_generator import SubtitleGenerator
    from batch_processor import BatchProcessor, BatchProgress
    from progress_logger import ProgressLogger, ConsoleLogger
    MODULES_LOADED = True
except ImportError as e:
    print(f"\n✗ 模块加载失败: {e}")
    MODULES_LOADED = False


class VideoSubtitleAI:
    """
    VideoSubtitleAI 主类
    整合所有模块，提供统一的字幕生成接口
    """
    
    def __init__(
        self,
        model_name: str = 'base',
        device: Optional[str] = None,
        model_dir: Optional[str] = None,
        log_dir: Optional[str] = None,
        verbose: bool = False,
        ffmpeg_path: Optional[str] = None,
    ):
        """
        初始化 VideoSubtitleAI
        
        Args:
            model_name: Whisper模型名称
            device: 运行设备 ('cpu' 或 'cuda')
            model_dir: 模型目录
            log_dir: 日志目录
            verbose: 是否输出详细日志
            ffmpeg_path: FFmpeg可执行文件路径（可选）
        """
        self.model_name = model_name
        self.device = device
        self.model_dir = model_dir
        self.log_dir = log_dir
        self.verbose = verbose
        self.ffmpeg_path = ffmpeg_path
        
        # 初始化组件
        self.audio_processor: Optional[AudioProcessor] = None
        self.speech_recognizer: Optional[SpeechRecognizer] = None
        self.subtitle_generator: Optional[SubtitleGenerator] = None
        self.progress_logger: Optional[ProgressLogger] = None
        
        # 初始化状态
        self._initialized = False
    
    def initialize(self):
        """
        初始化所有组件
        """
        if self._initialized:
            return
        
        # 初始化进度日志器
        self.progress_logger = ProgressLogger(
            log_dir=self.log_dir,
            log_to_console=True,
            log_to_file=bool(self.log_dir),
        )
        
        # 初始化音频处理器
        try:
            self.progress_logger.info("正在初始化音频处理器...", "初始化")
            self.audio_processor = AudioProcessor(ffmpeg_path=self.ffmpeg_path)
            
            # 显示 FFmpeg 信息
            ffmpeg_info = self.audio_processor.get_ffmpeg_info()
            if ffmpeg_info['version']:
                self.progress_logger.info(f"FFmpeg版本: {ffmpeg_info['version']}", "初始化")
            self.progress_logger.success("音频处理器初始化成功", "初始化")
            
        except FFmpegNotFoundError as e:
            # 显示详细的错误信息和解决方案
            print("\n" + "=" * 60)
            print("              ❌ FFmpeg 未找到")
            print("=" * 60)
            print(f"\n错误: {e}")
            print("\n" + e.get_detailed_message())
            print("=" * 60 + "\n")
            
            if self.progress_logger:
                self.progress_logger.error(f"音频处理器初始化失败: {e}", "初始化")
            raise
            
        except Exception as e:
            if self.progress_logger:
                self.progress_logger.error(f"音频处理器初始化失败: {e}", "初始化")
            raise
        
        # 初始化语音识别器
        try:
            self.progress_logger.info("正在初始化语音识别器...", "初始化")
            self.speech_recognizer = SpeechRecognizer(
                model_name=self.model_name,
                device=self.device,
                model_dir=self.model_dir,
            )
            self.progress_logger.success(f"语音识别器初始化成功，模型: {self.model_name}", "初始化")
        except ImportError as e:
            print("\n" + "=" * 60)
            print("              ❌ Whisper 模型加载失败")
            print("=" * 60)
            print(f"\n错误: {e}")
            print("\n请确保已安装 Whisper:")
            print("  pip install openai-whisper")
            print("=" * 60 + "\n")
            raise
        except Exception as e:
            if self.progress_logger:
                self.progress_logger.error(f"语音识别器初始化失败: {e}", "初始化")
            raise
        
        # 初始化字幕生成器
        self.subtitle_generator = SubtitleGenerator()
        self.progress_logger.info("字幕生成器初始化成功", "初始化")
        
        # 显示设备信息
        self._show_device_info()
        
        self._initialized = True
    
    def _show_device_info(self):
        """
        显示设备信息
        """
        if self.speech_recognizer:
            info = self.speech_recognizer.get_device_info()
            self.progress_logger.info(f"运行设备: {info['current_device']}", "设备信息")
            
            if info['gpu_available']:
                self.progress_logger.info(f"GPU: {info['gpu_name']} ({info['gpu_memory']})", "设备信息")
            else:
                self.progress_logger.warning("GPU不可用，将使用CPU运行（速度较慢）", "设备信息")
                print("\n" + "=" * 60)
                print("              ⚠️  GPU 不可用")
                print("=" * 60)
                print("\n未检测到可用的 NVIDIA GPU，将使用 CPU 运行。")
                print("CPU 模式运行速度较慢，建议安装 CUDA 版本的 PyTorch。")
                print("\n安装 CUDA 版本 PyTorch:")
                print("  pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118")
                print("=" * 60 + "\n")
    
    def load_model(self, force_reload: bool = False):
        """
        加载Whisper模型
        """
        if not self._initialized:
            self.initialize()
        
        self.progress_logger.info(f"正在加载模型: {self.model_name}...", "模型加载")
        self.progress_logger.info("首次运行会自动下载模型，请耐心等待...", "模型加载")
        
        try:
            self.speech_recognizer.load_model(force_reload=force_reload)
            self.progress_logger.success("模型加载完成", "模型加载")
        except Exception as e:
            self.progress_logger.error(f"模型加载失败: {e}", "模型加载")
            print("\n" + "=" * 60)
            print("              ❌ 模型加载失败")
            print("=" * 60)
            print(f"\n错误: {e}")
            print("\n可能的原因:")
            print("  1. 网络连接问题（首次运行需要下载模型）")
            print("  2. 磁盘空间不足")
            print("  3. 内存不足")
            print("\n解决方案:")
            print("  - 检查网络连接")
            print("  - 确保有足够的磁盘空间（模型大小从 39MB 到 1.5GB）")
            print("  - 尝试使用更小的模型: -m tiny 或 -m base")
            print("=" * 60 + "\n")
            raise
    
    def unload_model(self):
        """
        卸载模型，释放显存
        """
        if self.speech_recognizer:
            self.speech_recognizer.unload_model()
            if self.progress_logger:
                self.progress_logger.info("模型已卸载", "模型管理")
    
    def process_single_file(
        self,
        input_path: str,
        output_path: Optional[str] = None,
        language: str = 'auto',
        task: str = 'transcribe',
        optimize_subtitle: bool = True,
        cleanup_temp: bool = True,
    ) -> Dict[str, Any]:
        """
        处理单个音视频文件
        
        Args:
            input_path: 输入文件路径
            output_path: 输出字幕文件路径（如为None则与输入同目录）
            language: 语言代码
            task: 任务类型 ('transcribe' 或 'translate')
            optimize_subtitle: 是否优化字幕
            cleanup_temp: 是否清理临时文件
            
        Returns:
            处理结果字典
        """
        if not self._initialized:
            self.initialize()
        
        input_path = Path(input_path).resolve()
        
        if not input_path.exists():
            raise FileNotFoundError(f"输入文件不存在: {input_path}")
        
        # 检查文件格式
        if not self.audio_processor.is_supported_format(str(input_path)):
            raise ValueError(
                f"不支持的文件格式: {input_path.suffix}\n"
                f"支持的视频格式: {', '.join(sorted(self.audio_processor.SUPPORTED_VIDEO_FORMATS))}\n"
                f"支持的音频格式: {', '.join(sorted(self.audio_processor.SUPPORTED_AUDIO_FORMATS))}"
            )
        
        # 确定输出路径
        if output_path is None:
            output_path = input_path.parent / f"{input_path.stem}.srt"
        else:
            output_path = Path(output_path).resolve()
            output_path.parent.mkdir(parents=True, exist_ok=True)
        
        self.progress_logger.info(f"开始处理: {input_path.name}", "处理")
        
        temp_audio_path = None
        is_temp = False
        
        try:
            # 1. 音频处理（提取/转换）
            self.progress_logger.info("正在处理音频...", "音频处理")
            temp_audio_path, is_temp = self.audio_processor.process_media_file(str(input_path))
            
            # 2. 语音识别
            self.progress_logger.info("正在进行语音识别...", "语音识别")
            recognition_result = self.speech_recognizer.recognize(
                audio_path=temp_audio_path,
                language=language,
                task=task,
                verbose=self.verbose,
            )
            
            # 3. 生成字幕
            self.progress_logger.info("正在生成字幕...", "字幕生成")
            segments = recognition_result.get('segments', [])
            
            srt_path = self.subtitle_generator.generate_srt_file(
                segments=segments,
                output_path=str(output_path),
                optimize=optimize_subtitle,
            )
            
            # 4. 统计信息
            stats = self.subtitle_generator.get_subtitle_statistics(segments)
            
            result = {
                'success': True,
                'input_path': str(input_path),
                'output_path': str(output_path),
                'srt_path': srt_path,
                'language': recognition_result.get('language'),
                'language_name': recognition_result.get('language_name'),
                'segment_count': len(segments),
                'total_characters': stats['total_characters'],
                'statistics': stats,
            }
            
            self.progress_logger.success(f"处理完成: {output_path.name}", "处理")
            self.progress_logger.info(f"  - 检测语言: {result['language_name']}", "统计")
            self.progress_logger.info(f"  - 字幕段数: {result['segment_count']}", "统计")
            self.progress_logger.info(f"  - 总字数: {result['total_characters']}", "统计")
            
            return result
            
        except FFmpegError as e:
            self.progress_logger.error(f"FFmpeg执行失败: {e}", "错误")
            print("\n" + "=" * 60)
            print("              ❌ 音频处理失败")
            print("=" * 60)
            print(f"\nFFmpeg执行错误 (返回码: {e.return_code})")
            print(f"错误信息: {e.stderr}")
            print("\n可能的原因:")
            print("  1. 输入文件损坏或格式不兼容")
            print("  2. FFmpeg版本太旧")
            print("  3. 磁盘空间不足")
            print("=" * 60 + "\n")
            raise
        except Exception as e:
            self.progress_logger.error(f"处理失败: {e}", "错误")
            raise
            
        finally:
            # 清理临时文件
            if cleanup_temp and is_temp and temp_audio_path:
                self.audio_processor.cleanup_temp_file(temp_audio_path)
    
    def process_folder(
        self,
        input_folder: str,
        output_folder: Optional[str] = None,
        recursive: bool = False,
        language: str = 'auto',
        task: str = 'transcribe',
        optimize_subtitle: bool = True,
        skip_existing: bool = True,
        max_workers: int = 1,
    ) -> Dict[str, Any]:
        """
        批量处理文件夹中的音视频文件
        
        Args:
            input_folder: 输入文件夹路径
            output_folder: 输出文件夹路径（如为None则与输入相同）
            recursive: 是否递归处理子文件夹
            language: 语言代码
            task: 任务类型
            optimize_subtitle: 是否优化字幕
            skip_existing: 是否跳过已存在字幕的文件
            max_workers: 最大并发数
            
        Returns:
            批量处理结果
        """
        if not self._initialized:
            self.initialize()
        
        input_folder = Path(input_folder).resolve()
        
        if not input_folder.exists():
            raise FileNotFoundError(f"输入文件夹不存在: {input_folder}")
        
        if not input_folder.is_dir():
            raise NotADirectoryError(f"输入路径不是文件夹: {input_folder}")
        
        # 确定输出文件夹
        if output_folder:
            output_folder = Path(output_folder).resolve()
            output_folder.mkdir(parents=True, exist_ok=True)
        
        self.progress_logger.info(f"开始批量处理: {input_folder}", "批量处理")
        self.progress_logger.info(f"  - 输出目录: {output_folder or '同输入目录'}", "批量处理")
        self.progress_logger.info(f"  - 递归处理: {'是' if recursive else '否'}", "批量处理")
        self.progress_logger.info(f"  - 跳过已有字幕: {'是' if skip_existing else '否'}", "批量处理")
        
        # 创建批量处理器
        batch_processor = BatchProcessor(
            max_workers=max_workers,
            skip_existing=skip_existing,
        )
        
        # 扫描文件
        file_pairs = batch_processor.scan_files(
            str(input_folder),
            recursive=recursive,
            output_dir=str(output_folder) if output_folder else None,
        )
        
        if not file_pairs:
            self.progress_logger.warning("没有找到待处理的文件", "批量处理")
            print("\n" + "=" * 60)
            print("              ⚠️  未找到待处理文件")
            print("=" * 60)
            print(f"\n在 {input_folder} 中未找到支持的音视频文件。")
            print(f"\n支持的视频格式: {', '.join(sorted(self.audio_processor.SUPPORTED_VIDEO_FORMATS))}")
            print(f"支持的音频格式: {', '.join(sorted(self.audio_processor.SUPPORTED_AUDIO_FORMATS))}")
            print("=" * 60 + "\n")
            return {
                'success': True,
                'total_files': 0,
                'message': '没有找到待处理的文件',
            }
        
        self.progress_logger.info(f"找到 {len(file_pairs)} 个待处理文件", "批量处理")
        
        # 创建进度条
        self.progress_logger.create_progress_bar("batch", total=len(file_pairs), prefix="批量处理")
        
        # 定义处理函数
        def process_file(input_path: str, output_path: str) -> Dict[str, Any]:
            """处理单个文件的回调函数"""
            try:
                result = self.process_single_file(
                    input_path=input_path,
                    output_path=output_path,
                    language=language,
                    task=task,
                    optimize_subtitle=optimize_subtitle,
                    cleanup_temp=True,
                )
                # 更新进度
                self.progress_logger.update_progress("batch")
                return result
            except Exception as e:
                self.progress_logger.update_progress("batch")
                raise
        
        # 执行批量处理
        try:
            progress = batch_processor.process_files(file_pairs, process_file)
            
            # 生成报告
            report_path = None
            if self.log_dir:
                report_file = Path(self.log_dir) / f"batch_report_{input_folder.name}.txt"
                batch_processor.generate_report(progress, str(report_file))
                report_path = str(report_file)
            
            result = {
                'success': True,
                'total_files': progress.total_files,
                'completed_files': progress.completed_files,
                'failed_files': progress.failed_files,
                'skipped_files': progress.skipped_files,
                'success_rate': f"{progress.success_rate:.1f}%",
                'elapsed_time': f"{progress.elapsed_time:.1f} 秒",
                'report_path': report_path,
                'results': progress.results,
                'errors': progress.errors,
            }
            
            self.progress_logger.info("批量处理完成", "批量处理")
            self.progress_logger.print_summary()
            
            return result
            
        except Exception as e:
            self.progress_logger.error(f"批量处理失败: {e}", "错误")
            raise
    
    def detect_language(
        self,
        input_path: str,
    ) -> Dict[str, Any]:
        """
        检测音视频文件的语言
        
        Args:
            input_path: 输入文件路径
            
        Returns:
            语言检测结果
        """
        if not self._initialized:
            self.initialize()
        
        input_path = Path(input_path).resolve()
        
        if not input_path.exists():
            raise FileNotFoundError(f"输入文件不存在: {input_path}")
        
        self.progress_logger.info(f"检测语言: {input_path.name}", "语言检测")
        
        temp_audio_path = None
        is_temp = False
        
        try:
            # 处理音频
            temp_audio_path, is_temp = self.audio_processor.process_media_file(str(input_path))
            
            # 检测语言
            result = self.speech_recognizer.detect_language(temp_audio_path)
            
            self.progress_logger.info(f"检测到: {result['language_name']} (置信度: {result['confidence']:.2%})", "语言检测")
            
            return result
            
        finally:
            # 清理临时文件
            if is_temp and temp_audio_path:
                self.audio_processor.cleanup_temp_file(temp_audio_path)
    
    def get_info(self) -> Dict[str, Any]:
        """
        获取系统信息
        
        Returns:
            系统信息字典
        """
        info = {
            'version': '1.0.0',
            'model_name': self.model_name,
            'initialized': self._initialized,
        }
        
        if self.speech_recognizer:
            info['device_info'] = self.speech_recognizer.get_device_info()
            info['model_info'] = self.speech_recognizer.get_model_info()
        
        if self.audio_processor:
            info['ffmpeg_info'] = self.audio_processor.get_ffmpeg_info()
        
        return info


def parse_args():
    """
    解析命令行参数
    """
    parser = argparse.ArgumentParser(
        description='VideoSubtitleAI - 本地离线音视频转字幕工具（增强版）',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
基本用法示例:
  # 检查依赖
  python main.py --check-deps
  
  # 处理单个视频，生成SRT字幕
  python main.py -i video.mp4 -m base
  
  # 生成双语字幕（中英文）
  python main.py -i video.mp4 --bilingual --bilingual-order zh_en
  
  # 导出多种格式（SRT + ASS + VTT）
  python main.py -i video.mp4 --formats srt,ass,vtt
  
  # 字幕硬嵌入到视频中
  python main.py -i video.mp4 --embed-video
  
  # 自定义字幕样式（黄色大字体）
  python main.py -i video.mp4 --style yellow --font-size 48
  
  # 处理整个文件夹
  python main.py -i ./videos -o ./subtitles --recursive -m small

高级用法示例:
  # 完整流程：识别 + 双语 + ASS样式 + 硬嵌入
  python main.py -i video.mp4 --bilingual --formats srt,ass --embed-video --style chinese_large
  
  # 使用GPU加速硬嵌入
  python main.py -i video.mp4 --embed-video --embed-gpu
  
  # 仅导出字幕文件（已有识别结果时使用）
  python main.py --export-only -s existing.srt --formats ass,vtt
        '''
    )
    
    # 输入输出参数
    parser.add_argument('-i', '--input', required=False, default=None,
                        help='输入文件或文件夹路径（使用 --check-deps 时可选）')
    parser.add_argument('-o', '--output', default=None, help='输出文件或文件夹路径（可选）')
    
    # 模型参数
    parser.add_argument('-m', '--model', default='base', 
                        choices=['tiny', 'base', 'small', 'medium', 'large', 'large-v2', 'large-v3'],
                        help='Whisper模型大小 (默认: base)')
    parser.add_argument('--model-dir', default=None, help='模型存储目录（可选）')
    parser.add_argument('--device', default=None, choices=['cpu', 'cuda'],
                        help='运行设备 (默认: 自动选择)')
    
    # FFmpeg 参数
    parser.add_argument('--ffmpeg-path', default=None,
                        help='FFmpeg可执行文件路径（可选，如未指定则从系统PATH中查找）')
    
    # 语言参数
    parser.add_argument('-l', '--language', default='auto',
                        help='语言代码 (默认: auto自动检测，可选: zh, en, ja等)')
    parser.add_argument('--translate', action='store_true',
                        help='翻译为英文（默认是转录原语言）')
    
    # 批量处理参数
    parser.add_argument('-r', '--recursive', action='store_true',
                        help='递归处理子文件夹')
    parser.add_argument('--skip-existing', action='store_true', default=True,
                        help='跳过已存在字幕的文件 (默认: True)')
    parser.add_argument('--no-skip-existing', action='store_false', dest='skip_existing',
                        help='不跳过已存在字幕的文件')
    
    # ========== 新增：双语字幕参数 ==========
    bilingual_group = parser.add_argument_group('双语字幕选项')
    bilingual_group.add_argument('--bilingual', action='store_true',
                        help='启用双语字幕生成')
    bilingual_group.add_argument('--source-language', default='zh',
                        help='源语言代码 (默认: zh)')
    bilingual_group.add_argument('--target-language', default='en',
                        help='目标语言代码 (默认: en)')
    bilingual_group.add_argument('--bilingual-order', default='zh_en',
                        choices=['zh_en', 'en_zh'],
                        help='双语显示顺序: zh_en(中文在上英文在下) 或 en_zh(英文在上中文在下) (默认: zh_en)')
    
    # ========== 新增：导出格式参数 ==========
    export_group = parser.add_argument_group('字幕导出选项')
    export_group.add_argument('--formats', type=str, default='srt',
                        help='导出格式列表，逗号分隔 (支持: srt, ass, vtt; 默认: srt)')
    export_group.add_argument('--export-only', action='store_true',
                        help='仅导出字幕模式，配合 -s/--subtitle 使用已有字幕文件')
    export_group.add_argument('-s', '--subtitle', default=None,
                        help='已有字幕文件路径（用于--export-only模式）')
    export_group.add_argument('--video-resolution', type=str, default='1920x1080',
                        help='视频分辨率，用于ASS样式 (默认: 1920x1080)')
    
    # ========== 新增：字幕硬嵌入参数 ==========
    embed_group = parser.add_argument_group('字幕硬嵌入选项')
    embed_group.add_argument('--embed-video', action='store_true',
                        help='将字幕硬嵌入到视频中')
    embed_group.add_argument('--embed-output', default=None,
                        help='硬嵌入输出视频路径（可选）')
    embed_group.add_argument('--embed-quality', default='high',
                        choices=['fast', 'normal', 'high', 'lossless'],
                        help='硬嵌入视频质量 (默认: high)')
    embed_group.add_argument('--embed-gpu', action='store_true',
                        help='使用GPU加速硬嵌入（需要NVIDIA显卡和支持NVENC的FFmpeg）')
    
    # ========== 新增：样式美化参数 ==========
    style_group = parser.add_argument_group('字幕样式选项')
    style_group.add_argument('--style', default='default',
                        help='预设样式名称 (default, chinese_large, english, yellow, cyan, top)')
    style_group.add_argument('--font-name', default=None,
                        help='字幕字体名称 (默认: Microsoft YaHei)')
    style_group.add_argument('--font-size', type=int, default=None,
                        help='字幕字体大小 (默认: 48)')
    style_group.add_argument('--font-color', type=str, default=None,
                        help='字体颜色 (十六进制，如: #FFFFFF 表示白色)')
    style_group.add_argument('--outline-color', type=str, default=None,
                        help='描边颜色 (十六进制，如: #000000 表示黑色)')
    style_group.add_argument('--outline-width', type=int, default=None,
                        help='描边宽度 (默认: 2)')
    style_group.add_argument('--position', type=str, default='bottom',
                        choices=['top', 'middle', 'bottom'],
                        help='字幕位置 (默认: bottom)')
    style_group.add_argument('--margin-v', type=int, default=None,
                        help='垂直边距（像素）(默认: 40)')
    
    # 其他参数
    parser.add_argument('--log-dir', default=None, help='日志目录（可选）')
    parser.add_argument('-v', '--verbose', action='store_true', help='输出详细日志')
    parser.add_argument('--detect-language-only', action='store_true',
                        help='仅检测语言，不生成字幕')
    parser.add_argument('--info', action='store_true',
                        help='显示系统信息')
    parser.add_argument('--check-deps', action='store_true',
                        help='检查依赖并退出')
    parser.add_argument('--list-styles', action='store_true',
                        help='列出所有可用的预设样式')
    parser.add_argument('--list-formats', action='store_true',
                        help='列出所有支持的导出格式')
    
    return parser.parse_args()


def handle_exception(e: Exception, verbose: bool = False):
    """
    处理异常，提供友好的错误信息
    
    Args:
        e: 异常对象
        verbose: 是否显示详细堆栈
    """
    print("\n" + "=" * 60)
    print("              ❌ 程序执行失败")
    print("=" * 60)
    print(f"\n错误类型: {type(e).__name__}")
    print(f"错误信息: {e}")
    
    if verbose:
        print("\n详细错误信息:")
        traceback.print_exc()
    
    print("\n" + "=" * 60)
    print("如有问题，请检查:")
    print("  1. 所有依赖是否已正确安装")
    print("  2. 输入文件是否存在且格式正确")
    print("  3. 是否有足够的磁盘空间")
    print("=" * 60 + "\n")


def list_preset_styles():
    """列出所有预设样式"""
    print("\n" + "=" * 60)
    print("              可用的预设样式")
    print("=" * 60)
    
    styles = {
        'default': '默认样式（微软雅黑，48号字，底部）',
        'chinese_large': '中文大字体（微软雅黑，48号字，大描边）',
        'english': '英文字体（Arial，28号字）',
        'yellow': '黄色字幕（微软雅黑，48号字，黄色）',
        'cyan': '青色字幕（微软雅黑，48号字，青色）',
        'top': '顶部显示（微软雅黑，40号字，顶部）',
    }
    
    for name, desc in styles.items():
        print(f"\n  {name}")
        print(f"    说明: {desc}")
    
    print("\n" + "=" * 60)
    print("使用方式: --style <样式名>")
    print("自定义覆盖: --font-name, --font-size, --font-color 等参数")
    print("=" * 60 + "\n")


def list_supported_formats():
    """列出所有支持的导出格式"""
    print("\n" + "=" * 60)
    print("              支持的导出格式")
    print("=" * 60)
    
    formats = {
        'srt': {
            'name': 'SubRip 字幕',
            'description': '最通用的字幕格式，纯文本无样式',
            'features': ['简单文本', '时间轴', '兼容所有播放器'],
        },
        'ass': {
            'name': 'Advanced SubStation Alpha',
            'description': '高级字幕格式，支持丰富的样式定义',
            'features': ['字体样式', '颜色', '描边', '位置', '动画效果'],
        },
        'vtt': {
            'name': 'WebVTT 字幕',
            'description': 'Web视频文本轨道，HTML5原生支持',
            'features': ['Web兼容', '简单CSS样式', '时间轴'],
        },
    }
    
    for fmt, info in formats.items():
        print(f"\n  {fmt.upper()} - {info['name']}")
        print(f"    说明: {info['description']}")
        print(f"    特性: {', '.join(info['features'])}")
    
    print("\n" + "=" * 60)
    print("使用方式: --formats <格式1,格式2>")
    print("示例: --formats srt,ass,vtt")
    print("=" * 60 + "\n")


def parse_export_formats(formats_str: str) -> List[str]:
    """解析导出格式字符串"""
    formats = []
    for fmt in formats_str.split(','):
        fmt = fmt.strip().lower()
        if fmt in ['srt', 'ass', 'ssa', 'vtt']:
            formats.append('ssa' if fmt == 'ass' else fmt)
        else:
            print(f"警告: 不支持的格式 '{fmt}'，已跳过")
    return formats if formats else ['srt']


def parse_video_resolution(res_str: str) -> Tuple[int, int]:
    """解析视频分辨率字符串"""
    try:
        if 'x' in res_str:
            w, h = res_str.lower().split('x')
            return (int(w.strip()), int(h.strip()))
    except:
        pass
    return (1920, 1080)


def main():
    """
    主函数入口
    """
    args = parse_args()
    
    # 检查依赖
    if args.check_deps:
        print("\n" + "=" * 60)
        print("              VideoSubtitleAI 依赖检查")
        print("=" * 60 + "\n")
        
        check_dependencies_and_exit()
        
        try:
            from dependency_checker import print_dependency_report
            print("")
            print_dependency_report(show_ok=True)
        except Exception:
            pass
        
        sys.exit(0)
    
    # 列出预设样式
    if args.list_styles:
        list_preset_styles()
        sys.exit(0)
    
    # 列出支持的格式
    if args.list_formats:
        list_supported_formats()
        sys.exit(0)
    
    # 仅导出模式：不需要输入视频
    if args.export_only:
        if not args.subtitle:
            print("\n错误: --export-only 模式需要指定 -s/--subtitle 参数")
            print("使用方式: python main.py --export-only -s existing.srt --formats ass,vtt")
            sys.exit(1)
        
        subtitle_path = Path(args.subtitle)
        if not subtitle_path.exists():
            print(f"\n错误: 字幕文件不存在: {subtitle_path}")
            sys.exit(1)
        
        try:
            from video_subtitle_enhanced import VideoSubtitleAIEnhanced
            from subtitle_exporter import SubtitleImporter, SubtitleExporter
            from subtitle_models import create_default_style
            
            print(f"\n" + "=" * 60)
            print("              📤 仅导出模式")
            print("=" * 60)
            print(f"\n  输入字幕: {subtitle_path}")
            
            formats = parse_export_formats(args.formats)
            video_res = parse_video_resolution(args.video_resolution)
            
            print(f"  导出格式: {', '.join([f.upper() for f in formats])}")
            print(f"  视频分辨率: {video_res[0]}x{video_res[1]}")
            
            importer = SubtitleImporter()
            doc = importer.import_from_file(str(subtitle_path))
            
            output_base = args.output if args.output else str(subtitle_path.parent / subtitle_path.stem)
            
            enhancer = VideoSubtitleAIEnhanced()
            preset_styles = enhancer.get_preset_styles()
            style = preset_styles.get(args.style, create_default_style())
            
            if args.font_name:
                style.font_name = args.font_name
            if args.font_size:
                style.font_size = args.font_size
            if args.font_color:
                from subtitle_exporter import hex_to_ass_color
                style.primary_color = hex_to_ass_color(args.font_color)
            if args.outline_color:
                from subtitle_exporter import hex_to_ass_color
                style.outline_color = hex_to_ass_color(args.outline_color)
            if args.outline_width is not None:
                style.outline = args.outline_width
            if args.margin_v is not None:
                style.margin_v = args.margin_v
            
            if args.position == 'top':
                style.alignment = 8
            elif args.position == 'middle':
                style.alignment = 5
            else:
                style.alignment = 2
            
            output_files = enhancer.export_to_multiple_formats(
                document=doc,
                base_output_path=output_base,
                formats=formats,
                default_style=style,
                video_resolution=video_res,
            )
            
            print(f"\n  ✅ 导出完成!")
            print(f"\n  生成的文件:")
            for fmt, path in output_files.items():
                print(f"    - {fmt.upper()}: {path}")
            
            print("\n" + "=" * 60 + "\n")
            sys.exit(0)
            
        except Exception as e:
            handle_exception(e, args.verbose)
            sys.exit(1)
    
    # 检查必需参数
    if args.input is None:
        print("\n错误: 缺少必需参数 -i/--input")
        print("使用 --help 查看帮助信息")
        sys.exit(1)
    
    # 检查输入
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"\n错误: 输入路径不存在: {input_path}")
        sys.exit(1)
    
    # 确定任务类型
    task = 'translate' if args.translate else 'transcribe'
    
    # 检查模块是否加载
    if not MODULES_LOADED:
        print("\n错误: 核心模块加载失败，请确保所有依赖已正确安装。")
        print("运行 --check-deps 检查依赖状态。")
        sys.exit(1)
    
    # 解析导出格式
    export_formats = parse_export_formats(args.formats)
    video_resolution = parse_video_resolution(args.video_resolution)
    
    try:
        # 创建增强版实例
        from video_subtitle_enhanced import VideoSubtitleAIEnhanced
        from subtitle_models import create_default_style
        
        # 创建基础实例
        ai = VideoSubtitleAI(
            model_name=args.model,
            device=args.device,
            model_dir=args.model_dir,
            log_dir=args.log_dir,
            verbose=args.verbose,
            ffmpeg_path=args.ffmpeg_path,
        )
        
        # 显示信息
        if args.info:
            ai.initialize()
            info = ai.get_info()
            print("\n" + "=" * 60)
            print("                    系统信息")
            print("=" * 60)
            print(f"  版本: {info['version']}")
            print(f"  模型: {info['model_name']}")
            if 'device_info' in info:
                dev = info['device_info']
                print(f"  设备: {dev['current_device']}")
                if dev['gpu_available']:
                    print(f"  GPU: {dev['gpu_name']}")
            if 'ffmpeg_info' in info:
                ffmpeg = info['ffmpeg_info']
                print(f"  FFmpeg: {ffmpeg.get('version', 'unknown')}")
                print(f"  FFmpeg路径: {ffmpeg.get('ffmpeg_path', 'unknown')}")
            print("=" * 60 + "\n")
            return
        
        # 仅检测语言
        if args.detect_language_only:
            ai.initialize()
            if input_path.is_file():
                result = ai.detect_language(str(input_path))
                print(f"\n检测结果:")
                print(f"  语言: {result['language_name']}")
                print(f"  代码: {result['detected_language']}")
                print(f"  置信度: {result['confidence']:.2%}")
                print("\nTop 5 可能语言:")
                for i, lang in enumerate(result['top_languages'], 1):
                    print(f"  {i}. {lang['language_name']}: {lang['confidence']:.2%}")
            else:
                print("错误: --detect-language-only 仅支持单个文件")
                sys.exit(1)
            return
        
        # 初始化并加载模型
        ai.initialize()
        ai.load_model()
        
        # 获取样式
        enhancer = VideoSubtitleAIEnhanced(
            base_recognizer=ai.speech_recognizer,
            whisper_model=ai.speech_recognizer.model if ai.speech_recognizer else None,
            ffmpeg_path=args.ffmpeg_path,
            verbose=args.verbose,
        )
        
        preset_styles = enhancer.get_preset_styles()
        style = preset_styles.get(args.style, create_default_style())
        
        # 覆盖样式参数
        if args.font_name:
            style.font_name = args.font_name
        if args.font_size:
            style.font_size = args.font_size
        if args.font_color:
            from subtitle_exporter import hex_to_ass_color
            style.primary_color = hex_to_ass_color(args.font_color)
        if args.outline_color:
            from subtitle_exporter import hex_to_ass_color
            style.outline_color = hex_to_ass_color(args.outline_color)
        if args.outline_width is not None:
            style.outline = args.outline_width
        if args.margin_v is not None:
            style.margin_v = args.margin_v
        
        if args.position == 'top':
            style.alignment = 8
        elif args.position == 'middle':
            style.alignment = 5
        else:
            style.alignment = 2
        
        # 处理单个文件
        if input_path.is_file():
            print(f"\n" + "=" * 60)
            print("              🎬 处理单个文件")
            print("=" * 60)
            print(f"\n  输入文件: {input_path}")
            print(f"  模型: {args.model}")
            print(f"  语言: {args.language}")
            print(f"  任务: {'翻译' if task == 'translate' else '转录'}")
            print(f"  导出格式: {', '.join([f.upper() for f in export_formats])}")
            if args.bilingual:
                print(f"  双语字幕: 是 ({args.bilingual_order})")
                print(f"    源语言: {args.source_language}")
                print(f"    目标语言: {args.target_language}")
            if args.embed_video:
                print(f"  硬嵌入: 是")
                print(f"    质量: {args.embed_quality}")
                print(f"    GPU加速: {'是' if args.embed_gpu else '否'}")
            print(f"  样式: {args.style}")
            
            # 基础处理
            base_result = ai.process_single_file(
                input_path=str(input_path),
                output_path=args.output,
                language=args.language,
                task=task,
            )
            
            # 增强处理
            print(f"\n  📝 增强处理中...")
            
            # 获取识别结果
            temp_audio_path = None
            is_temp = False
            try:
                temp_audio_path, is_temp = ai.audio_processor.process_media_file(str(input_path))
                recognition_result = ai.speech_recognizer.recognize(
                    audio_path=temp_audio_path,
                    language=args.language,
                    task=task,
                    verbose=args.verbose,
                )
            finally:
                if is_temp and temp_audio_path:
                    ai.audio_processor.cleanup_temp_file(temp_audio_path)
            
            # 增强处理
            enhanced_result = enhancer.process_single_file_enhanced(
                recognition_result=recognition_result,
                input_path=str(input_path),
                output_path=args.output,
                enable_bilingual=args.bilingual,
                source_language=args.source_language,
                target_language=args.target_language,
                bilingual_order=args.bilingual_order,
                export_formats=export_formats,
                enable_embedding=args.embed_video,
                embedding_output_path=args.embed_output,
                style=style,
                video_quality=args.embed_quality,
                use_gpu_for_embedding=args.embed_gpu,
            )
            
            # 输出结果
            print(f"\n  ✅ 处理完成!")
            print(f"\n  处理结果:")
            print(f"    - 检测语言: {base_result.get('language_name', '未知')}")
            print(f"    - 字幕段数: {base_result.get('segment_count', 0)}")
            print(f"    - 总字数: {base_result.get('total_characters', 0)}")
            
            if enhanced_result.language_detection.get('is_mixed'):
                langs = enhanced_result.language_detection.get('languages', [])
                print(f"\n  ⚠️  检测到多语言混合场景: {', '.join(langs)}")
            
            if enhanced_result.output_files:
                print(f"\n  📂 生成的文件:")
                for fmt, path in enhanced_result.output_files.items():
                    if fmt == 'embedded_video':
                        print(f"    - [视频] 硬嵌入视频: {path}")
                    else:
                        print(f"    - [字幕] {fmt.upper()}: {path}")
            
            if enhanced_result.warnings:
                print(f"\n  ⚠️  警告:")
                for w in enhanced_result.warnings:
                    print(f"    - {w}")
            
            if enhanced_result.errors:
                print(f"\n  ❌ 错误:")
                for e in enhanced_result.errors:
                    print(f"    - {e}")
            
            print("\n" + "=" * 60 + "\n")
            
        else:
            # 文件夹批量处理
            print(f"\n" + "=" * 60)
            print("              📁 批量处理文件夹")
            print("=" * 60)
            print(f"\n  输入文件夹: {input_path}")
            print(f"  模型: {args.model}")
            print(f"  语言: {args.language}")
            print(f"  递归处理: {'是' if args.recursive else '否'}")
            print(f"  跳过已有: {'是' if args.skip_existing else '否'}")
            print(f"  导出格式: {', '.join([f.upper() for f in export_formats])}")
            if args.bilingual:
                print(f"  双语字幕: 是 ({args.bilingual_order})")
            
            result = ai.process_folder(
                input_folder=str(input_path),
                output_folder=args.output,
                recursive=args.recursive,
                language=args.language,
                task=task,
                skip_existing=args.skip_existing,
            )
            
            print(f"\n" + "=" * 60)
            print("              ✅ 批量处理完成!")
            print("=" * 60)
            print(f"\n  总文件数: {result['total_files']}")
            print(f"  成功处理: {result['completed_files']}")
            print(f"  处理失败: {result['failed_files']}")
            print(f"  跳过: {result['skipped_files']}")
            print(f"  成功率: {result['success_rate']}")
            print(f"  总耗时: {result['elapsed_time']}")
            
            if result['errors']:
                print(f"\n  失败的文件:")
                for err in result['errors']:
                    print(f"    - {Path(err['input_path']).name}: {err.get('error', '未知错误')}")
            
            print("\n" + "=" * 60)
            print("  注意: 增强版功能（双语字幕、多格式导出、硬嵌入）")
            print("        目前仅支持单文件处理模式。")
            print("=" * 60 + "\n")
            
    except FFmpegNotFoundError as e:
        sys.exit(1)
    except Exception as e:
        handle_exception(e, args.verbose)
        sys.exit(1)
    
    finally:
        # 卸载模型
        try:
            if 'ai' in locals():
                ai.unload_model()
        except Exception:
            pass


if __name__ == '__main__':
    main()
