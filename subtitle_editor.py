"""
字幕编辑模块
提供字幕时间轴调整、文本修改、分句合并/拆分等编辑功能
"""

import logging
from typing import List, Dict, Any, Optional, Tuple, Callable
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
import re

from subtitle_models import SubtitleSegment, SubtitleDocument, SubtitleStyle

logger = logging.getLogger(__name__)


class EditOperation(Enum):
    """编辑操作类型枚举"""
    ADD = "add"
    DELETE = "delete"
    MODIFY = "modify"
    SPLIT = "split"
    MERGE = "merge"
    SHIFT = "shift"
    STYLE = "style"


@dataclass
class EditHistoryItem:
    """编辑历史记录项"""
    operation: EditOperation
    index: int
    old_data: Optional[Dict[str, Any]] = None
    new_data: Optional[Dict[str, Any]] = None
    description: str = ""
    timestamp: float = 0.0


class SubtitleEditor:
    """
    字幕编辑器类
    提供完整的字幕编辑功能：
    - 时间轴调整（整体偏移、单个调整）
    - 文本修改
    - 分句合并/拆分
    - 撤销/重做
    """
    
    def __init__(self, document: Optional[SubtitleDocument] = None):
        self.document = document or SubtitleDocument()
        self._history: List[EditHistoryItem] = []
        self._history_index: int = -1
        self._max_history: int = 100
    
    def load_document(self, document: SubtitleDocument):
        self.document = document
        self._history.clear()
        self._history_index = -1
    
    def load_from_segments(self, segments: List[Any]):
        from subtitle_models import SubtitleSegment
        
        doc_segments = []
        for seg in segments:
            if isinstance(seg, dict):
                doc_segments.append(SubtitleSegment.from_dict(seg))
            else:
                doc_segments.append(seg)
        
        self.document = SubtitleDocument(segments=doc_segments)
        self._history.clear()
        self._history_index = -1
    
    def load_from_srt(self, srt_path: str, encoding: str = 'utf-8'):
        segments = self._parse_srt_file(srt_path, encoding)
        self.load_from_segments(segments)
    
    def _parse_srt_file(self, srt_path: str, encoding: str = 'utf-8') -> List[SubtitleSegment]:
        srt_path = Path(srt_path).resolve()
        if not srt_path.exists():
            raise FileNotFoundError(f"SRT文件不存在: {srt_path}")
        
        segments = []
        
        with open(srt_path, 'r', encoding=encoding) as f:
            content = f.read()
        
        blocks = re.split(r'\n\n+', content.strip())
        
        for block in blocks:
            lines = block.strip().split('\n')
            if len(lines) < 2:
                continue
            
            seg_id = len(segments)
            time_line_idx = 0
            
            if lines[0].strip().isdigit():
                seg_id = int(lines[0].strip()) - 1
                time_line_idx = 1
            
            if time_line_idx >= len(lines):
                continue
            
            time_line = lines[time_line_idx]
            time_match = re.match(
                r'(\d{2}:\d{2}:\d{2}[,.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,.]\d{3})',
                time_line
            )
            
            if time_match:
                start_time = self._parse_time_str(time_match.group(1))
                end_time = self._parse_time_str(time_match.group(2))
                
                text_lines = lines[time_line_idx + 1:]
                text = '\n'.join(text_lines).strip()
                
                segment = SubtitleSegment(
                    id=seg_id,
                    start=start_time,
                    end=end_time,
                    text=text,
                )
                segments.append(segment)
        
        logger.info(f"成功解析SRT文件: {srt_path}，共 {len(segments)} 段")
        return segments
    
    def _parse_time_str(self, time_str: str) -> float:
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
    
    def _record_history(
        self,
        operation: EditOperation,
        index: int,
        old_data: Optional[Dict[str, Any]] = None,
        new_data: Optional[Dict[str, Any]] = None,
        description: str = "",
    ):
        if self._history_index < len(self._history) - 1:
            self._history = self._history[:self._history_index + 1]
        
        import time
        item = EditHistoryItem(
            operation=operation,
            index=index,
            old_data=old_data,
            new_data=new_data,
            description=description,
            timestamp=time.time(),
        )
        
        self._history.append(item)
        self._history_index = len(self._history) - 1
        
        if len(self._history) > self._max_history:
            self._history = self._history[-self._max_history:]
            self._history_index = self._max_history - 1
    
    def undo(self) -> bool:
        if self._history_index < 0:
            logger.warning("没有可撤销的操作")
            return False
        
        item = self._history[self._history_index]
        
        if item.operation == EditOperation.ADD:
            if 0 <= item.index < len(self.document.segments):
                self.document.segments.pop(item.index)
                self.document._reindex_segments()
        
        elif item.operation == EditOperation.DELETE:
            if item.old_data:
                from subtitle_models import SubtitleSegment
                seg = SubtitleSegment.from_dict(item.old_data)
                self.document.segments.insert(item.index, seg)
                self.document._reindex_segments()
        
        elif item.operation == EditOperation.MODIFY:
            if item.old_data and 0 <= item.index < len(self.document.segments):
                from subtitle_models import SubtitleSegment
                seg = SubtitleSegment.from_dict(item.old_data)
                self.document.segments[item.index] = seg
        
        elif item.operation == EditOperation.SPLIT:
            if 0 <= item.index < len(self.document.segments) - 1:
                self.document.merge_adjacent_segments(item.index, gap_threshold=0)
        
        elif item.operation == EditOperation.MERGE:
            if item.old_data and 'segments' in item.old_data:
                from subtitle_models import SubtitleSegment
                self.document.segments.pop(item.index)
                for i, seg_data in enumerate(item.old_data['segments']):
                    seg = SubtitleSegment.from_dict(seg_data)
                    self.document.segments.insert(item.index + i, seg)
                self.document._reindex_segments()
        
        elif item.operation == EditOperation.SHIFT:
            if item.old_data and 'shift_seconds' in item.old_data:
                shift_back = -item.old_data['shift_seconds']
                self.document.shift_all_timings(shift_back)
        
        self._history_index -= 1
        logger.info(f"已撤销: {item.description}")
        return True
    
    def redo(self) -> bool:
        if self._history_index >= len(self._history) - 1:
            logger.warning("没有可重做的操作")
            return False
        
        self._history_index += 1
        item = self._history[self._history_index]
        
        logger.info(f"已重做: {item.description}")
        return True
    
    @property
    def can_undo(self) -> bool:
        return self._history_index >= 0
    
    @property
    def can_redo(self) -> bool:
        return self._history_index < len(self._history) - 1
    
    def get_segment(self, index: int) -> Optional[SubtitleSegment]:
        return self.document.get_segment(index)
    
    def update_segment_text(self, index: int, new_text: str) -> bool:
        if index < 0 or index >= len(self.document.segments):
            return False
        
        segment = self.document.segments[index]
        old_data = segment.to_dict()
        
        segment.text = new_text
        
        self._record_history(
            operation=EditOperation.MODIFY,
            index=index,
            old_data=old_data,
            new_data=segment.to_dict(),
            description=f"修改第 {index + 1} 段文本",
        )
        
        logger.info(f"已修改第 {index + 1} 段文本")
        return True
    
    def update_segment_bilingual_text(
        self,
        index: int,
        text_zh: Optional[str] = None,
        text_en: Optional[str] = None,
    ) -> bool:
        if index < 0 or index >= len(self.document.segments):
            return False
        
        segment = self.document.segments[index]
        old_data = segment.to_dict()
        
        if text_zh is not None:
            segment.text_zh = text_zh
        if text_en is not None:
            segment.text_en = text_en
        
        segment.is_bilingual = True
        
        self._record_history(
            operation=EditOperation.MODIFY,
            index=index,
            old_data=old_data,
            new_data=segment.to_dict(),
            description=f"修改第 {index + 1} 段双语文本",
        )
        
        return True
    
    def update_segment_time(self, index: int, start: Optional[float] = None, end: Optional[float] = None) -> bool:
        if index < 0 or index >= len(self.document.segments):
            return False
        
        segment = self.document.segments[index]
        old_data = segment.to_dict()
        
        if start is not None:
            segment.start = max(0.0, start)
        if end is not None:
            segment.end = max(segment.start, end)
        
        self._record_history(
            operation=EditOperation.MODIFY,
            index=index,
            old_data=old_data,
            new_data=segment.to_dict(),
            description=f"调整第 {index + 1} 段时间轴",
        )
        
        logger.info(f"已调整第 {index + 1} 段时间轴: {segment.start:.3f} -> {segment.end:.3f}")
        return True
    
    def shift_all_segments(self, seconds: float) -> int:
        if seconds == 0:
            return 0
        
        old_data = {'shift_seconds': seconds}
        
        self.document.shift_all_timings(seconds)
        
        count = len(self.document.segments)
        
        self._record_history(
            operation=EditOperation.SHIFT,
            index=0,
            old_data=old_data,
            description=f"整体偏移时间轴: {seconds:+.3f} 秒",
        )
        
        logger.info(f"已整体偏移 {count} 个字幕段: {seconds:+.3f} 秒")
        return count
    
    def shift_segments_range(self, start_index: int, end_index: int, seconds: float) -> int:
        if seconds == 0:
            return 0
        
        if start_index < 0 or end_index >= len(self.document.segments) or start_index > end_index:
            return 0
        
        old_data = {
            'segments': [self.document.segments[i].to_dict() for i in range(start_index, end_index + 1)]
        }
        
        count = 0
        for i in range(start_index, end_index + 1):
            seg = self.document.segments[i]
            seg.start = max(0.0, seg.start + seconds)
            seg.end = max(seg.start, seg.end + seconds)
            count += 1
        
        self._record_history(
            operation=EditOperation.SHIFT,
            index=start_index,
            old_data=old_data,
            description=f"偏移第 {start_index + 1}-{end_index + 1} 段时间轴: {seconds:+.3f} 秒",
        )
        
        return count
    
    def split_segment(self, index: int, split_seconds: float) -> Tuple[bool, int]:
        if index < 0 or index >= len(self.document.segments):
            return False, -1
        
        old_data = self.document.segments[index].to_dict()
        
        success, new_index = self.document.split_segment(index, split_seconds)
        
        if success:
            self._record_history(
                operation=EditOperation.SPLIT,
                index=index,
                old_data=old_data,
                description=f"拆分第 {index + 1} 段（在 {split_seconds:.3f} 秒处）",
            )
            logger.info(f"已拆分第 {index + 1} 段，新段索引: {new_index + 1}")
        
        return success, new_index
    
    def split_segment_at_ratio(self, index: int, ratio: float = 0.5) -> Tuple[bool, int]:
        if index < 0 or index >= len(self.document.segments):
            return False, -1
        
        segment = self.document.segments[index]
        duration = segment.end - segment.start
        split_seconds = segment.start + duration * ratio
        
        return self.split_segment(index, split_seconds)
    
    def merge_adjacent_segments(self, index: int, gap_threshold: float = 0.5) -> bool:
        if index < 0 or index >= len(self.document.segments) - 1:
            return False
        
        old_data = {
            'segments': [
                self.document.segments[index].to_dict(),
                self.document.segments[index + 1].to_dict(),
            ]
        }
        
        success = self.document.merge_adjacent_segments(index, gap_threshold)
        
        if success:
            self._record_history(
                operation=EditOperation.MERGE,
                index=index,
                old_data=old_data,
                description=f"合并第 {index + 1} 和 {index + 2} 段",
            )
            logger.info(f"已合并第 {index + 1} 和 {index + 2} 段")
        
        return success
    
    def merge_multiple_segments(self, start_index: int, end_index: int) -> bool:
        if start_index < 0 or end_index >= len(self.document.segments) or start_index >= end_index:
            return False
        
        old_data = {
            'segments': [self.document.segments[i].to_dict() for i in range(start_index, end_index + 1)]
        }
        
        merged_text = []
        merged_text_zh = []
        merged_text_en = []
        start_time = self.document.segments[start_index].start
        end_time = self.document.segments[end_index].end
        is_bilingual = any(seg.is_bilingual for seg in self.document.segments[start_index:end_index + 1])
        
        for i in range(start_index, end_index + 1):
            seg = self.document.segments[i]
            merged_text.append(seg.text)
            if seg.is_bilingual:
                merged_text_zh.append(seg.text_zh)
                merged_text_en.append(seg.text_en)
        
        for _ in range(start_index, end_index):
            self.document.segments.pop(start_index)
        
        merged_seg = self.document.segments[start_index]
        merged_seg.start = start_time
        merged_seg.end = end_time
        merged_seg.text = ' '.join(merged_text)
        if is_bilingual:
            merged_seg.text_zh = ' '.join(merged_text_zh)
            merged_seg.text_en = ' '.join(merged_text_en)
            merged_seg.is_bilingual = True
        
        self.document._reindex_segments()
        
        self._record_history(
            operation=EditOperation.MERGE,
            index=start_index,
            old_data=old_data,
            description=f"合并第 {start_index + 1}-{end_index + 1} 段",
        )
        
        logger.info(f"已合并第 {start_index + 1}-{end_index + 1} 段")
        return True
    
    def add_segment(self, index: int, segment: SubtitleSegment) -> bool:
        success = self.document.insert_segment(index, segment)
        
        if success:
            self._record_history(
                operation=EditOperation.ADD,
                index=index,
                new_data=segment.to_dict(),
                description=f"在位置 {index + 1} 插入新段",
            )
            logger.info(f"已在位置 {index + 1} 插入新段")
        
        return success
    
    def delete_segment(self, index: int) -> bool:
        if index < 0 or index >= len(self.document.segments):
            return False
        
        old_data = self.document.segments[index].to_dict()
        
        success = self.document.remove_segment(index)
        
        if success:
            self._record_history(
                operation=EditOperation.DELETE,
                index=index,
                old_data=old_data,
                description=f"删除第 {index + 1} 段",
            )
            logger.info(f"已删除第 {index + 1} 段")
        
        return success
    
    def delete_segments_range(self, start_index: int, end_index: int) -> int:
        if start_index < 0 or end_index >= len(self.document.segments) or start_index > end_index:
            return 0
        
        old_data = {
            'segments': [self.document.segments[i].to_dict() for i in range(start_index, end_index + 1)]
        }
        
        count = 0
        for _ in range(start_index, end_index + 1):
            if start_index < len(self.document.segments):
                self.document.segments.pop(start_index)
                count += 1
        
        self.document._reindex_segments()
        
        self._record_history(
            operation=EditOperation.DELETE,
            index=start_index,
            old_data=old_data,
            description=f"删除第 {start_index + 1}-{end_index + 1} 段",
        )
        
        logger.info(f"已删除 {count} 个段")
        return count
    
    def find_segments_by_text(self, keyword: str, case_sensitive: bool = False) -> List[int]:
        results = []
        
        for idx, seg in enumerate(self.document.segments):
            text = seg.text
            if not case_sensitive:
                text = text.lower()
                keyword = keyword.lower()
            
            if keyword in text:
                results.append(idx)
                continue
            
            if seg.is_bilingual:
                text_zh = seg.text_zh
                text_en = seg.text_en
                if not case_sensitive:
                    text_zh = text_zh.lower()
                    text_en = text_en.lower()
                
                if keyword in text_zh or keyword in text_en:
                    results.append(idx)
        
        return results
    
    def replace_text(self, old_text: str, new_text: str, case_sensitive: bool = False) -> int:
        count = 0
        
        for idx, seg in enumerate(self.document.segments):
            old_data = seg.to_dict()
            modified = False
            
            text = seg.text
            if case_sensitive:
                if old_text in text:
                    seg.text = text.replace(old_text, new_text)
                    modified = True
            else:
                import re
                pattern = re.compile(re.escape(old_text), re.IGNORECASE)
                if pattern.search(text):
                    seg.text = pattern.sub(new_text, text)
                    modified = True
            
            if seg.is_bilingual:
                if case_sensitive:
                    if old_text in seg.text_zh:
                        seg.text_zh = seg.text_zh.replace(old_text, new_text)
                        modified = True
                    if old_text in seg.text_en:
                        seg.text_en = seg.text_en.replace(old_text, new_text)
                        modified = True
                else:
                    if pattern.search(seg.text_zh):
                        seg.text_zh = pattern.sub(new_text, seg.text_zh)
                        modified = True
                    if pattern.search(seg.text_en):
                        seg.text_en = pattern.sub(new_text, seg.text_en)
                        modified = True
            
            if modified:
                count += 1
                self._record_history(
                    operation=EditOperation.MODIFY,
                    index=idx,
                    old_data=old_data,
                    new_data=seg.to_dict(),
                    description=f"替换第 {idx + 1} 段文本: '{old_text}' -> '{new_text}'",
                )
        
        logger.info(f"已替换 {count} 个段中的文本")
        return count
    
    def adjust_segment_gaps(self, min_gap: float = 0.1, max_gap: float = 2.0) -> int:
        count = 0
        
        for i in range(len(self.document.segments) - 1):
            current = self.document.segments[i]
            next_seg = self.document.segments[i + 1]
            
            gap = next_seg.start - current.end
            
            if gap < min_gap:
                old_data = {
                    'segments': [current.to_dict(), next_seg.to_dict()]
                }
                
                current.end = next_seg.start - min_gap
                
                self._record_history(
                    operation=EditOperation.MODIFY,
                    index=i,
                    old_data=old_data,
                    description=f"调整第 {i + 1} 和 {i + 2} 段间隔 (扩大)",
                )
                count += 1
            
            elif gap > max_gap:
                old_data = {
                    'segments': [current.to_dict(), next_seg.to_dict()]
                }
                
                extension = (gap - max_gap) / 2
                current.end += extension
                next_seg.start -= extension
                
                self._record_history(
                    operation=EditOperation.MODIFY,
                    index=i,
                    old_data=old_data,
                    description=f"调整第 {i + 1} 和 {i + 2} 段间隔 (缩小)",
                )
                count += 1
        
        logger.info(f"已调整 {count} 个段间隔")
        return count
    
    def set_segment_style(self, index: int, style_name: str) -> bool:
        if index < 0 or index >= len(self.document.segments):
            return False
        
        if style_name not in self.document.styles:
            logger.warning(f"样式 '{style_name}' 不存在")
            return False
        
        segment = self.document.segments[index]
        old_data = segment.to_dict()
        
        segment.style_name = style_name
        
        self._record_history(
            operation=EditOperation.STYLE,
            index=index,
            old_data=old_data,
            new_data=segment.to_dict(),
            description=f"设置第 {index + 1} 段样式为 '{style_name}'",
        )
        
        return True
    
    def add_style(self, style: SubtitleStyle):
        self.document.add_style(style)
        logger.info(f"已添加样式: {style.name}")
    
    def get_statistics(self) -> Dict[str, Any]:
        return {
            'segment_count': self.document.segment_count,
            'total_duration': self.document.total_duration,
            'total_characters': self.document.total_characters,
            'is_bilingual': self.document.is_bilingual,
            'original_language': self.document.original_language,
            'translated_language': self.document.translated_language,
            'style_count': len(self.document.styles),
            'history_items': len(self._history),
            'can_undo': self.can_undo,
            'can_redo': self.can_redo,
        }
    
    def export_to_document(self) -> SubtitleDocument:
        return SubtitleDocument.from_dict(self.document.to_dict())


def create_editor_from_segments(
    segments: List[Any],
    is_bilingual: bool = False,
) -> SubtitleEditor:
    """
    从字幕段列表创建编辑器
    
    Args:
        segments: 字幕段列表（可以是字典、SubtitleSegment对象等）
        is_bilingual: 是否为双语字幕
    
    Returns:
        SubtitleEditor实例
    """
    from subtitle_models import create_document_from_segments
    
    document = create_document_from_segments(segments, is_bilingual=is_bilingual)
    return SubtitleEditor(document=document)
