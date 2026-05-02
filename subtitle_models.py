"""
字幕数据模型模块
定义字幕段、样式、双语字幕等核心数据结构
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
from datetime import timedelta
from enum import Enum
import re


class SubtitleFormat(Enum):
    """字幕格式枚举"""
    SRT = "srt"
    ASS = "ass"
    VTT = "vtt"


class Language(Enum):
    """常用语言枚举"""
    AUTO = "auto"
    CHINESE = "zh"
    ENGLISH = "en"
    JAPANESE = "ja"
    KOREAN = "ko"
    FRENCH = "fr"
    GERMAN = "de"
    SPANISH = "es"
    RUSSIAN = "ru"
    PORTUGUESE = "pt"
    ITALIAN = "it"


class TextStyle(Enum):
    """文字样式枚举"""
    NORMAL = "normal"
    BOLD = "bold"
    ITALIC = "italic"
    UNDERLINE = "underline"


class HorizontalAlignment(Enum):
    """水平对齐方式"""
    LEFT = 1
    CENTER = 2
    RIGHT = 3


class VerticalAlignment(Enum):
    """垂直对齐方式"""
    BOTTOM = 2
    MIDDLE = 5
    TOP = 8


@dataclass
class SubtitleSegment:
    """
    字幕段数据模型
    代表单个字幕条目，包含时间、文本、样式等信息
    """
    id: int = 0
    start: float = 0.0
    end: float = 0.0
    text: str = ""
    language: str = "unknown"
    
    text_zh: str = ""
    text_en: str = ""
    
    style_name: Optional[str] = None
    is_bilingual: bool = False
    bilingual_order: str = "zh_en"
    
    tokens: List[int] = field(default_factory=list)
    avg_logprob: float = 0.0
    no_speech_prob: float = 0.0
    word_timestamps: List[Dict[str, Any]] = field(default_factory=list)
    
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def duration(self) -> float:
        return self.end - self.start

    @property
    def display_text(self) -> str:
        if not self.is_bilingual:
            return self.text
        
        if self.bilingual_order == "zh_en":
            zh = self.text_zh or self.text
            en = self.text_en or ""
            if en:
                return f"{zh}\n{en}"
            return zh
        else:
            en = self.text_en or self.text
            zh = self.text_zh or ""
            if zh:
                return f"{en}\n{zh}"
            return en

    def format_time_srt(self, seconds: float) -> str:
        td = timedelta(seconds=seconds)
        total_seconds = int(td.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60
        milliseconds = int((td.total_seconds() - total_seconds) * 1000)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d},{milliseconds:03d}"

    def format_time_vtt(self, seconds: float) -> str:
        td = timedelta(seconds=seconds)
        total_seconds = int(td.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60
        milliseconds = int((td.total_seconds() - total_seconds) * 1000)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{milliseconds:03d}"

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'start': self.start,
            'end': self.end,
            'text': self.text,
            'language': self.language,
            'text_zh': self.text_zh,
            'text_en': self.text_en,
            'style_name': self.style_name,
            'is_bilingual': self.is_bilingual,
            'bilingual_order': self.bilingual_order,
            'tokens': self.tokens,
            'avg_logprob': self.avg_logprob,
            'no_speech_prob': self.no_speech_prob,
            'word_timestamps': self.word_timestamps,
            'metadata': self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SubtitleSegment':
        return cls(
            id=data.get('id', 0),
            start=data.get('start', 0.0),
            end=data.get('end', 0.0),
            text=data.get('text', ''),
            language=data.get('language', 'unknown'),
            text_zh=data.get('text_zh', ''),
            text_en=data.get('text_en', ''),
            style_name=data.get('style_name'),
            is_bilingual=data.get('is_bilingual', False),
            bilingual_order=data.get('bilingual_order', 'zh_en'),
            tokens=data.get('tokens', []),
            avg_logprob=data.get('avg_logprob', 0.0),
            no_speech_prob=data.get('no_speech_prob', 0.0),
            word_timestamps=data.get('word_timestamps', []),
            metadata=data.get('metadata', {}),
        )

    @classmethod
    def from_whisper_segment(cls, whisper_segment: Dict[str, Any]) -> 'SubtitleSegment':
        return cls(
            id=whisper_segment.get('id', 0),
            start=round(float(whisper_segment.get('start', 0)), 3),
            end=round(float(whisper_segment.get('end', 0)), 3),
            text=whisper_segment.get('text', '').strip(),
            language=whisper_segment.get('language', 'unknown'),
            tokens=whisper_segment.get('tokens', []),
            avg_logprob=whisper_segment.get('avg_logprob', 0.0),
            no_speech_prob=whisper_segment.get('no_speech_prob', 0.0),
            word_timestamps=whisper_segment.get('words', []),
        )


@dataclass
class SubtitleStyle:
    """
    字幕样式数据模型
    用于ASS格式字幕的样式定义
    """
    name: str = "Default"
    
    font_name: str = "Microsoft YaHei"
    font_size: int = 48
    primary_color: str = "&H00FFFFFF"
    secondary_color: str = "&H000000FF"
    outline_color: str = "&H00000000"
    back_color: str = "&H00000000"
    
    bold: int = 0
    italic: int = 0
    underline: int = 0
    strike_out: int = 0
    scale_x: int = 100
    scale_y: int = 100
    spacing: int = 0
    angle: int = 0
    
    border_style: int = 1
    outline: int = 2
    shadow: int = 1
    
    alignment: int = 2
    margin_l: int = 10
    margin_r: int = 10
    margin_v: int = 40
    
    encoding: int = 1

    def to_ass_style_line(self) -> str:
        return (
            f"Style: {self.name},{self.font_name},{self.font_size},{self.primary_color},"
            f"{self.secondary_color},{self.outline_color},{self.back_color},{self.bold},"
            f"{self.italic},{self.underline},{self.strike_out},{self.scale_x},{self.scale_y},"
            f"{self.spacing},{self.angle},{self.border_style},{self.outline},{self.shadow},"
            f"{self.alignment},{self.margin_l},{self.margin_r},{self.margin_v},{self.encoding}"
        )

    @classmethod
    def create_default_style(cls) -> 'SubtitleStyle':
        return cls()

    @classmethod
    def create_chinese_style(cls) -> 'SubtitleStyle':
        return cls(
            name="Chinese",
            font_name="Microsoft YaHei",
            font_size=48,
            primary_color="&H00FFFFFF",
            outline_color="&H00000000",
            outline=2,
            shadow=1,
            alignment=2,
            margin_v=40,
        )

    @classmethod
    def create_english_style(cls) -> 'SubtitleStyle':
        return cls(
            name="English",
            font_name="Arial",
            font_size=36,
            primary_color="&H00FFFF00",
            outline_color="&H00000000",
            outline=2,
            shadow=1,
            alignment=2,
            margin_v=80,
        )

    @classmethod
    def create_top_style(cls) -> 'SubtitleStyle':
        return cls(
            name="Top",
            font_name="Microsoft YaHei",
            font_size=48,
            alignment=8,
            margin_v=40,
        )

    @classmethod
    def create_bottom_style(cls) -> 'SubtitleStyle':
        return cls(
            name="Bottom",
            font_name="Microsoft YaHei",
            font_size=48,
            alignment=2,
            margin_v=40,
        )

    def update_color_from_hex(self, hex_color: str, color_type: str = "primary"):
        hex_color = hex_color.lstrip('#')
        if len(hex_color) == 6:
            rgb = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
            bgr_color = f"&H00{rgb[2]:02X}{rgb[1]:02X}{rgb[0]:02X}"
        elif len(hex_color) == 8:
            rgb = tuple(int(hex_color[i:i+2], 16) for i in (2, 4, 6))
            alpha = int(hex_color[0:2], 16)
            bgr_color = f"&H{alpha:02X}{rgb[2]:02X}{rgb[1]:02X}{rgb[0]:02X}"
        else:
            raise ValueError(f"无效的颜色格式: {hex_color}")
        
        if color_type == "primary":
            self.primary_color = bgr_color
        elif color_type == "secondary":
            self.secondary_color = bgr_color
        elif color_type == "outline":
            self.outline_color = bgr_color
        elif color_type == "back":
            self.back_color = bgr_color


@dataclass
class SubtitleDocument:
    """
    字幕文档数据模型
    包含多个字幕段、样式集合和元数据
    """
    segments: List[SubtitleSegment] = field(default_factory=list)
    styles: Dict[str, SubtitleStyle] = field(default_factory=dict)
    
    title: str = ""
    original_language: str = "unknown"
    translated_language: Optional[str] = None
    is_bilingual: bool = False
    
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if not self.styles:
            self.styles['Default'] = SubtitleStyle.create_default_style()

    @property
    def segment_count(self) -> int:
        return len(self.segments)

    @property
    def total_duration(self) -> float:
        if not self.segments:
            return 0.0
        return self.segments[-1].end - self.segments[0].start

    @property
    def total_characters(self) -> int:
        return sum(len(seg.text) for seg in self.segments)

    def add_segment(self, segment: SubtitleSegment) -> int:
        segment.id = len(self.segments)
        self.segments.append(segment)
        return segment.id

    def add_style(self, style: SubtitleStyle):
        self.styles[style.name] = style

    def get_segment(self, index: int) -> Optional[SubtitleSegment]:
        if 0 <= index < len(self.segments):
            return self.segments[index]
        return None

    def remove_segment(self, index: int) -> bool:
        if 0 <= index < len(self.segments):
            self.segments.pop(index)
            self._reindex_segments()
            return True
        return False

    def insert_segment(self, index: int, segment: SubtitleSegment) -> bool:
        if 0 <= index <= len(self.segments):
            self.segments.insert(index, segment)
            self._reindex_segments()
            return True
        return False

    def _reindex_segments(self):
        for idx, seg in enumerate(self.segments):
            seg.id = idx

    def sort_segments_by_time(self):
        self.segments.sort(key=lambda x: x.start)
        self._reindex_segments()

    def merge_adjacent_segments(self, index: int, gap_threshold: float = 0.5) -> bool:
        if index < 0 or index >= len(self.segments) - 1:
            return False
        
        current = self.segments[index]
        next_seg = self.segments[index + 1]
        
        if next_seg.start - current.end > gap_threshold:
            return False
        
        merged = SubtitleSegment(
            id=index,
            start=current.start,
            end=next_seg.end,
            text=f"{current.text} {next_seg.text}",
            language=current.language,
            text_zh=f"{current.text_zh} {next_seg.text_zh}" if current.is_bilingual else "",
            text_en=f"{current.text_en} {next_seg.text_en}" if current.is_bilingual else "",
            is_bilingual=current.is_bilingual,
            bilingual_order=current.bilingual_order,
            style_name=current.style_name,
        )
        
        self.segments[index] = merged
        self.segments.pop(index + 1)
        self._reindex_segments()
        return True

    def split_segment(self, index: int, split_seconds: float) -> Tuple[bool, int]:
        if index < 0 or index >= len(self.segments):
            return False, -1
        
        segment = self.segments[index]
        
        if split_seconds <= segment.start or split_seconds >= segment.end:
            return False, -1
        
        duration = segment.end - segment.start
        ratio = (split_seconds - segment.start) / duration
        
        text_1, text_2 = self._split_text_by_ratio(segment.text, ratio)
        text_zh_1, text_zh_2 = self._split_text_by_ratio(segment.text_zh, ratio)
        text_en_1, text_en_2 = self._split_text_by_ratio(segment.text_en, ratio)
        
        seg1 = SubtitleSegment(
            id=index,
            start=segment.start,
            end=split_seconds,
            text=text_1,
            language=segment.language,
            text_zh=text_zh_1,
            text_en=text_en_1,
            is_bilingual=segment.is_bilingual,
            bilingual_order=segment.bilingual_order,
            style_name=segment.style_name,
        )
        
        seg2 = SubtitleSegment(
            id=index + 1,
            start=split_seconds,
            end=segment.end,
            text=text_2,
            language=segment.language,
            text_zh=text_zh_2,
            text_en=text_en_2,
            is_bilingual=segment.is_bilingual,
            bilingual_order=segment.bilingual_order,
            style_name=segment.style_name,
        )
        
        self.segments[index] = seg1
        self.segments.insert(index + 1, seg2)
        self._reindex_segments()
        
        return True, index + 1

    def _split_text_by_ratio(self, text: str, ratio: float) -> Tuple[str, str]:
        if not text:
            return "", ""
        
        total_chars = len(text)
        split_pos = int(total_chars * ratio)
        
        punctuations = ['。', '！', '？', '，', '；', '：', '.', '!', '?', ',', ';', ':', ' ']
        
        search_range = min(20, total_chars - split_pos)
        for i in range(split_pos, min(split_pos + search_range, total_chars)):
            if text[i] in punctuations:
                split_pos = i + 1
                break
        
        search_range = min(20, split_pos)
        for i in range(split_pos - 1, max(0, split_pos - search_range), -1):
            if text[i] in punctuations:
                split_pos = i + 1
                break
        
        return text[:split_pos].strip(), text[split_pos:].strip()

    def shift_all_timings(self, seconds: float):
        for seg in self.segments:
            seg.start = max(0.0, seg.start + seconds)
            seg.end = max(0.0, seg.end + seconds)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'segments': [seg.to_dict() for seg in self.segments],
            'styles': {name: vars(style) for name, style in self.styles.items()},
            'title': self.title,
            'original_language': self.original_language,
            'translated_language': self.translated_language,
            'is_bilingual': self.is_bilingual,
            'metadata': self.metadata,
        }

    def to_json(self) -> str:
        import json
        return json.dumps(self.to_dict(), ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SubtitleDocument':
        segments = [SubtitleSegment.from_dict(s) for s in data.get('segments', [])]
        
        styles = {}
        for name, style_data in data.get('styles', {}).items():
            styles[name] = SubtitleStyle(**style_data)
        
        return cls(
            segments=segments,
            styles=styles,
            title=data.get('title', ''),
            original_language=data.get('original_language', 'unknown'),
            translated_language=data.get('translated_language'),
            is_bilingual=data.get('is_bilingual', False),
            metadata=data.get('metadata', {}),
        )


def create_document_from_segments(
    segments: List[Any],
    is_bilingual: bool = False,
) -> SubtitleDocument:
    """
    从识别结果的段列表创建字幕文档
    
    Args:
        segments: 段列表（可以是字典或SubtitleSegment对象）
        is_bilingual: 是否为双语字幕
    
    Returns:
        SubtitleDocument实例
    """
    doc_segments = []
    
    for idx, seg in enumerate(segments):
        if isinstance(seg, SubtitleSegment):
            doc_segments.append(seg)
        elif isinstance(seg, dict):
            doc_seg = SubtitleSegment(
                id=seg.get('id', idx),
                start=seg.get('start', 0.0),
                end=seg.get('end', 0.0),
                text=seg.get('text', '').strip(),
                language=seg.get('language', 'unknown'),
                tokens=seg.get('tokens', []),
                avg_logprob=seg.get('avg_logprob', 0.0),
                no_speech_prob=seg.get('no_speech_prob', 0.0),
                text_zh=seg.get('text_zh', ''),
                text_en=seg.get('text_en', ''),
                is_bilingual=seg.get('is_bilingual', is_bilingual),
                bilingual_order=seg.get('bilingual_order', 'zh_en'),
                style_name=seg.get('style_name'),
            )
            doc_segments.append(doc_seg)
    
    document = SubtitleDocument(segments=doc_segments)
    document.is_bilingual = is_bilingual
    
    return document


def create_default_style() -> SubtitleStyle:
    """创建默认样式"""
    return SubtitleStyle.create_default_style()
