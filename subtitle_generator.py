"""
字幕生成模块
负责将语音识别结果转换为标准SRT字幕格式
支持自定义时间轴、字幕格式优化
"""

import os
import re
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import logging
from datetime import timedelta

logger = logging.getLogger(__name__)


class SubtitleGenerator:
    """
    字幕生成器类
    将语音识别结果转换为SRT格式字幕文件
    """
    
    def __init__(
        self,
        min_segment_duration: float = 0.5,
        max_segment_duration: float = 8.0,
        min_sentence_length: int = 5,
        break_on_punctuation: bool = True,
        remove_silence_segments: bool = True,
        silence_threshold: float = 0.8,
    ):
        """
        初始化字幕生成器
        
        Args:
            min_segment_duration: 最短字幕段时长（秒）
            max_segment_duration: 最长字幕段时长（秒），超过则可能需要拆分
            min_sentence_length: 最短句子长度（字符数）
            break_on_punctuation: 是否在标点符号处断句
            remove_silence_segments: 是否移除静音段
            silence_threshold: 静音概率阈值，超过此值认为是静音
        """
        self.min_segment_duration = min_segment_duration
        self.max_segment_duration = max_segment_duration
        self.min_sentence_length = min_sentence_length
        self.break_on_punctuation = break_on_punctuation
        self.remove_silence_segments = remove_silence_segments
        self.silence_threshold = silence_threshold
        
        # 中文标点符号（用于断句）
        self.cn_punctuation = ['。', '！', '？', '；', '：', '，', '、']
        # 英文标点符号
        self.en_punctuation = ['.', '!', '?', ';', ':', ',']
        # 所有断句标点
        self.sentence_end_punctuation = ['。', '！', '？', '.', '!', '?']
    
    def format_time(self, seconds: float) -> str:
        """
        将秒数转换为SRT时间格式 (HH:MM:SS,mmm)
        
        Args:
            seconds: 时间（秒）
            
        Returns:
            SRT格式的时间字符串
        """
        td = timedelta(seconds=seconds)
        total_seconds = int(td.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60
        milliseconds = int((td.total_seconds() - total_seconds) * 1000)
        
        return f"{hours:02d}:{minutes:02d}:{seconds:02d},{milliseconds:03d}"
    
    def parse_time(self, time_str: str) -> float:
        """
        解析SRT时间格式字符串为秒数
        
        Args:
            time_str: SRT格式时间字符串 (HH:MM:SS,mmm)
            
        Returns:
            秒数
        """
        time_str = time_str.strip()
        time_str = time_str.replace(',', '.')
        
        parts = time_str.split(':')
        if len(parts) == 3:
            hours = int(parts[0])
            minutes = int(parts[1])
            seconds = float(parts[2])
            return hours * 3600 + minutes * 60 + seconds
        elif len(parts) == 2:
            minutes = int(parts[0])
            seconds = float(parts[1])
            return minutes * 60 + seconds
        else:
            return float(time_str)
    
    def _is_silence_segment(self, segment: Dict[str, Any]) -> bool:
        """
        判断是否为静音段
        
        Args:
            segment: 字幕段信息
            
        Returns:
            是否为静音段
        """
        no_speech_prob = segment.get('no_speech_prob', 0.0)
        text = segment.get('text', '').strip()
        
        # 检查静音概率
        if no_speech_prob > self.silence_threshold:
            return True
        
        # 检查文本是否为空或只有标点
        if not text or all(c in self.cn_punctuation + self.en_punctuation for c in text):
            return True
        
        return False
    
    def _merge_short_segments(self, segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        合并过短的字幕段
        
        Args:
            segments: 原始字幕段列表
            
        Returns:
            合并后的字幕段列表
        """
        if not segments:
            return []
        
        merged = []
        current_segment = None
        
        for seg in segments:
            duration = seg['end'] - seg['start']
            
            if current_segment is None:
                current_segment = seg.copy()
                continue
            
            # 如果当前段太短，或者合并后仍未超过最大时长
            if (duration < self.min_segment_duration or 
                (current_segment['end'] - current_segment['start'] + duration) < self.max_segment_duration):
                
                # 合并时间和文本
                current_segment['end'] = seg['end']
                current_segment['text'] = current_segment['text'].strip() + ' ' + seg['text'].strip()
                current_segment['no_speech_prob'] = max(
                    current_segment.get('no_speech_prob', 0),
                    seg.get('no_speech_prob', 0)
                )
            else:
                # 无法合并，保存当前段并开始新段
                merged.append(current_segment)
                current_segment = seg.copy()
        
        # 添加最后一段
        if current_segment:
            merged.append(current_segment)
        
        return merged
    
    def _split_long_segments(self, segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        拆分过长的字幕段（基于标点符号）
        
        Args:
            segments: 原始字幕段列表
            
        Returns:
            拆分后的字幕段列表
        """
        if not segments:
            return []
        
        result = []
        
        for seg in segments:
            duration = seg['end'] - seg['start']
            text = seg['text'].strip()
            
            # 如果时长在合理范围内，直接保留
            if duration <= self.max_segment_duration:
                result.append(seg)
                continue
            
            # 尝试按标点符号拆分
            if self.break_on_punctuation and len(text) > self.min_sentence_length:
                # 查找所有句子结束标点
                split_points = []
                for punct in self.sentence_end_punctuation:
                    for match in re.finditer(re.escape(punct), text):
                        split_points.append(match.end())
                
                split_points = sorted(set(split_points))
                
                if split_points:
                    # 根据拆分点分割文本和时间
                    total_chars = len(text)
                    start_time = seg['start']
                    total_duration = duration
                    
                    prev_idx = 0
                    for idx in split_points:
                        if idx - prev_idx >= self.min_sentence_length:
                            # 计算时间比例
                            char_ratio = (idx - prev_idx) / total_chars
                            segment_duration = total_duration * char_ratio
                            
                            new_seg = {
                                'id': len(result),
                                'start': start_time,
                                'end': start_time + segment_duration,
                                'text': text[prev_idx:idx].strip(),
                                'no_speech_prob': seg.get('no_speech_prob', 0.0),
                            }
                            
                            result.append(new_seg)
                            start_time = new_seg['end']
                            prev_idx = idx
                    
                    # 处理剩余部分
                    if prev_idx < total_chars:
                        remaining_text = text[prev_idx:].strip()
                        if remaining_text:
                            new_seg = {
                                'id': len(result),
                                'start': start_time,
                                'end': seg['end'],
                                'text': remaining_text,
                                'no_speech_prob': seg.get('no_speech_prob', 0.0),
                            }
                            result.append(new_seg)
                else:
                    # 无法找到合适的拆分点，直接添加原始段
                    result.append(seg)
            else:
                # 不按标点拆分，直接添加
                result.append(seg)
        
        return result
    
    def _optimize_segments(self, segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        优化字幕段
        - 移除静音段
        - 合并过短的段
        - 拆分过长的段
        
        Args:
            segments: 原始字幕段列表
            
        Returns:
            优化后的字幕段列表
        """
        # 1. 移除静音段
        if self.remove_silence_segments:
            segments = [seg for seg in segments if not self._is_silence_segment(seg)]
        
        # 2. 合并过短的段
        segments = self._merge_short_segments(segments)
        
        # 3. 拆分过长的段
        segments = self._split_long_segments(segments)
        
        # 4. 重新分配ID
        for idx, seg in enumerate(segments):
            seg['id'] = idx
        
        return segments
    
    def generate_srt_content(
        self,
        segments: List[Dict[str, Any]],
        optimize: bool = True,
        add_index: bool = True,
    ) -> str:
        """
        生成SRT格式的字幕内容
        
        Args:
            segments: 字幕段列表，每个段需要包含:
                - 'id': 段索引
                - 'start': 开始时间（秒）
                - 'end': 结束时间（秒）
                - 'text': 字幕文本
            optimize: 是否优化字幕段
            add_index: 是否在输出中添加序号
            
        Returns:
            SRT格式的字幕字符串
        """
        if not segments:
            logger.warning("没有字幕段可生成")
            return ""
        
        # 优化字幕段
        if optimize:
            segments = self._optimize_segments(segments)
        
        srt_lines = []
        
        for seg in segments:
            seg_id = seg.get('id', 0) + 1 if add_index else 0
            start_time = seg.get('start', 0.0)
            end_time = seg.get('end', 0.0)
            text = seg.get('text', '').strip()
            
            # 跳过空文本
            if not text:
                continue
            
            # 格式化时间
            start_str = self.format_time(start_time)
            end_str = self.format_time(end_time)
            
            # 构建SRT块
            if add_index:
                srt_lines.append(str(seg_id))
            srt_lines.append(f"{start_str} --> {end_str}")
            srt_lines.append(text)
            srt_lines.append("")  # 空行分隔
        
        return '\n'.join(srt_lines)
    
    def generate_srt_file(
        self,
        segments: List[Dict[str, Any]],
        output_path: str,
        optimize: bool = True,
        encoding: str = 'utf-8',
    ) -> str:
        """
        生成SRT字幕文件
        
        Args:
            segments: 字幕段列表
            output_path: 输出文件路径
            optimize: 是否优化字幕段
            encoding: 文件编码
            
        Returns:
            输出文件路径
        """
        output_path = Path(output_path).resolve()
        
        # 确保输出目录存在
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 生成SRT内容
        srt_content = self.generate_srt_content(segments, optimize)
        
        # 写入文件
        try:
            with open(output_path, 'w', encoding=encoding) as f:
                f.write(srt_content)
            
            logger.info(f"SRT字幕文件已生成: {output_path}")
            logger.info(f"字幕段数量: {len(segments)}")
            
            return str(output_path)
            
        except Exception as e:
            logger.exception(f"写入SRT文件失败: {e}")
            raise
    
    def parse_srt_file(self, srt_path: str, encoding: str = 'utf-8') -> List[Dict[str, Any]]:
        """
        解析SRT字幕文件
        
        Args:
            srt_path: SRT文件路径
            encoding: 文件编码
            
        Returns:
            字幕段列表
        """
        srt_path = Path(srt_path).resolve()
        if not srt_path.exists():
            raise FileNotFoundError(f"SRT文件不存在: {srt_path}")
        
        segments = []
        
        try:
            with open(srt_path, 'r', encoding=encoding) as f:
                content = f.read()
            
            # 按空行分割块
            blocks = re.split(r'\n\n+', content.strip())
            
            for block in blocks:
                lines = block.strip().split('\n')
                if len(lines) < 2:
                    continue
                
                # 解析时间行
                time_line_idx = 0
                if lines[0].strip().isdigit():
                    # 第一行是序号
                    seg_id = int(lines[0].strip())
                    time_line_idx = 1
                else:
                    seg_id = len(segments)
                
                if time_line_idx >= len(lines):
                    continue
                
                # 解析时间
                time_line = lines[time_line_idx]
                time_match = re.match(r'(\d{2}:\d{2}:\d{2}[,.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,.]\d{3})', time_line)
                
                if time_match:
                    start_time = self.parse_time(time_match.group(1))
                    end_time = self.parse_time(time_match.group(2))
                    
                    # 解析文本
                    text_lines = lines[time_line_idx + 1:]
                    text = '\n'.join(text_lines).strip()
                    
                    segment = {
                        'id': seg_id,
                        'start': start_time,
                        'end': end_time,
                        'text': text,
                    }
                    segments.append(segment)
            
            logger.info(f"成功解析SRT文件: {srt_path}，共 {len(segments)} 段")
            return segments
            
        except Exception as e:
            logger.exception(f"解析SRT文件失败: {e}")
            raise
    
    def merge_srt_files(
        self,
        srt_files: List[str],
        output_path: str,
        time_offsets: Optional[List[float]] = None,
    ) -> str:
        """
        合并多个SRT字幕文件
        
        Args:
            srt_files: SRT文件路径列表
            output_path: 输出文件路径
            time_offsets: 时间偏移列表（秒），每个文件对应一个偏移
            
        Returns:
            输出文件路径
        """
        if not srt_files:
            raise ValueError("没有指定要合并的SRT文件")
        
        if time_offsets is None:
            time_offsets = [0.0] * len(srt_files)
        
        if len(time_offsets) != len(srt_files):
            raise ValueError("时间偏移列表长度必须与文件列表长度相同")
        
        all_segments = []
        
        for srt_file, offset in zip(srt_files, time_offsets):
            segments = self.parse_srt_file(srt_file)
            
            # 应用时间偏移
            for seg in segments:
                seg['start'] += offset
                seg['end'] += offset
                seg['id'] = len(all_segments)
                all_segments.append(seg)
        
        # 按开始时间排序
        all_segments.sort(key=lambda x: x['start'])
        
        # 重新分配ID
        for idx, seg in enumerate(all_segments):
            seg['id'] = idx
        
        # 生成合并后的SRT文件
        return self.generate_srt_file(all_segments, output_path, optimize=False)
    
    def shift_subtitle_timing(
        self,
        segments: List[Dict[str, Any]],
        shift_seconds: float,
    ) -> List[Dict[str, Any]]:
        """
        调整字幕时间轴（整体偏移）
        
        Args:
            segments: 字幕段列表
            shift_seconds: 偏移时间（秒），正数为延迟，负数为提前
            
        Returns:
            调整后的字幕段列表
        """
        shifted = []
        for seg in segments:
            new_seg = seg.copy()
            new_seg['start'] = max(0.0, new_seg['start'] + shift_seconds)
            new_seg['end'] = max(0.0, new_seg['end'] + shift_seconds)
            shifted.append(new_seg)
        
        logger.info(f"字幕时间轴已调整: 偏移 {shift_seconds} 秒")
        return shifted
    
    def convert_to_format(
        self,
        segments: List[Dict[str, Any]],
        format_type: str = 'srt',
    ) -> str:
        """
        转换为其他字幕格式（预留接口）
        
        Args:
            segments: 字幕段列表
            format_type: 目标格式 ('srt', 'vtt', 'ass'等)
            
        Returns:
            格式化的字幕内容
        """
        format_type = format_type.lower()
        
        if format_type == 'srt':
            return self.generate_srt_content(segments, optimize=False)
        elif format_type == 'vtt':
            # WebVTT格式
            lines = ['WEBVTT', '']
            for seg in segments:
                start_str = self.format_time(seg['start']).replace(',', '.')
                end_str = self.format_time(seg['end']).replace(',', '.')
                lines.append(f"{start_str} --> {end_str}")
                lines.append(seg['text'])
                lines.append('')
            return '\n'.join(lines)
        else:
            logger.warning(f"不支持的格式: {format_type}，使用SRT格式")
            return self.generate_srt_content(segments, optimize=False)
    
    def get_subtitle_statistics(self, segments: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        获取字幕统计信息
        
        Args:
            segments: 字幕段列表
            
        Returns:
            统计信息字典
        """
        if not segments:
            return {
                'segment_count': 0,
                'total_characters': 0,
                'total_duration': 0.0,
                'avg_segment_duration': 0.0,
                'min_segment_duration': 0.0,
                'max_segment_duration': 0.0,
            }
        
        durations = [seg['end'] - seg['start'] for seg in segments]
        total_chars = sum(len(seg.get('text', '')) for seg in segments)
        
        stats = {
            'segment_count': len(segments),
            'total_characters': total_chars,
            'total_duration': sum(durations),
            'avg_segment_duration': sum(durations) / len(durations),
            'min_segment_duration': min(durations),
            'max_segment_duration': max(durations),
        }
        
        return stats
