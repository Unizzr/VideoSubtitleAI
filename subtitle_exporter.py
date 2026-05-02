"""
字幕导出模块
支持SRT、ASS、VTT多格式字幕导出
支持样式美化和双语字幕
"""

import logging
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
from datetime import timedelta
import re

from subtitle_models import (
    SubtitleSegment, 
    SubtitleDocument, 
    SubtitleStyle,
    SubtitleFormat,
)

logger = logging.getLogger(__name__)


SUPPORTED_EXPORT_FORMATS = {
    'srt': 'SubRip字幕格式',
    'ass': 'Advanced SubStation Alpha字幕格式',
    'ssa': 'SubStation Alpha字幕格式',
    'vtt': 'WebVTT字幕格式',
}


class SubtitleExporter:
    """
    字幕导出器类
    支持多种字幕格式导出，包括样式美化
    """
    
    def __init__(self, document: Optional[SubtitleDocument] = None):
        self.document = document or SubtitleDocument()
    
    def load_document(self, document: SubtitleDocument):
        self.document = document
    
    def load_from_segments(self, segments: List[Any]):
        from subtitle_models import SubtitleSegment
        
        doc_segments = []
        for seg in segments:
            if isinstance(seg, dict):
                doc_segments.append(SubtitleSegment.from_dict(seg))
            else:
                doc_segments.append(seg)
        
        self.document = SubtitleDocument(segments=doc_segments)
    
    def format_time_srt(self, seconds: float) -> str:
        td = timedelta(seconds=seconds)
        total_seconds = int(td.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        secs = total_seconds % 60
        milliseconds = int((td.total_seconds() - total_seconds) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"
    
    def format_time_vtt(self, seconds: float) -> str:
        td = timedelta(seconds=seconds)
        total_seconds = int(td.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        secs = total_seconds % 60
        milliseconds = int((td.total_seconds() - total_seconds) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}.{milliseconds:03d}"
    
    def format_time_ass(self, seconds: float) -> str:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        centiseconds = int((seconds - int(seconds)) * 100)
        return f"{hours}:{minutes:02d}:{secs:02d}.{centiseconds:02d}"
    
    def _get_segment_display_text(
        self,
        segment: SubtitleSegment,
        format_type: str,
        bilingual_order: Optional[str] = None,
    ) -> str:
        if segment.is_bilingual:
            order = bilingual_order or segment.bilingual_order or "zh_en"
            
            text_zh = segment.text_zh
            text_en = segment.text_en
            
            has_zh = bool(text_zh and text_zh.strip())
            has_en = bool(text_en and text_en.strip())
            
            if has_zh and has_en:
                if format_type == "ass":
                    if order == "zh_en":
                        return f"{text_zh}\\N{text_en}"
                    else:
                        return f"{text_en}\\N{text_zh}"
                else:
                    if order == "zh_en":
                        return f"{text_zh}\n{text_en}"
                    else:
                        return f"{text_en}\n{text_zh}"
            
            elif has_zh:
                return text_zh
            elif has_en:
                return text_en
            else:
                return segment.text
        
        return segment.text
    
    def generate_srt_content(
        self,
        segments: Optional[List[SubtitleSegment]] = None,
        bilingual_order: Optional[str] = None,
    ) -> str:
        segs = segments or self.document.segments
        
        if not segs:
            logger.warning("没有字幕段可生成")
            return ""
        
        lines = []
        
        for idx, seg in enumerate(segs, 1):
            start_str = self.format_time_srt(seg.start)
            end_str = self.format_time_srt(seg.end)
            text = self._get_segment_display_text(seg, "srt", bilingual_order)
            
            lines.append(str(idx))
            lines.append(f"{start_str} --> {end_str}")
            lines.append(text)
            lines.append("")
        
        return '\n'.join(lines)
    
    def generate_vtt_content(
        self,
        segments: Optional[List[SubtitleSegment]] = None,
        bilingual_order: Optional[str] = None,
        add_style: bool = True,
    ) -> str:
        segs = segments or self.document.segments
        
        if not segs:
            logger.warning("没有字幕段可生成")
            return ""
        
        lines = []
        
        lines.append("WEBVTT")
        lines.append("")
        
        if add_style and self.document.styles:
            lines.append("STYLE")
            lines.append("::cue {")
            lines.append("  background-color: transparent;")
            lines.append("  color: white;")
            lines.append("  font-family: 'Microsoft YaHei', sans-serif;")
            lines.append("  font-size: 24px;")
            lines.append("  text-shadow: 2px 2px 4px rgba(0,0,0,0.8);")
            lines.append("}")
            lines.append("")
        
        for idx, seg in enumerate(segs, 1):
            start_str = self.format_time_vtt(seg.start)
            end_str = self.format_time_vtt(seg.end)
            text = self._get_segment_display_text(seg, "vtt", bilingual_order)
            
            lines.append(f"{idx:05d}")
            lines.append(f"{start_str} --> {end_str}")
            lines.append(text)
            lines.append("")
        
        return '\n'.join(lines)
    
    def generate_ass_content(
        self,
        segments: Optional[List[SubtitleSegment]] = None,
        title: str = "",
        video_resolution: Tuple[int, int] = (1920, 1080),
        bilingual_order: Optional[str] = None,
        default_style: Optional[SubtitleStyle] = None,
    ) -> str:
        segs = segments or self.document.segments
        
        if not segs:
            logger.warning("没有字幕段可生成")
            return ""
        
        width, height = video_resolution
        
        lines = []
        
        lines.append("[Script Info]")
        lines.append(f"; Script generated by VideoSubtitleAI")
        lines.append(f"Title: {title or self.document.title or 'Untitled'}")
        lines.append("Original Script: VideoSubtitleAI")
        lines.append("ScriptType: v4.00+")
        lines.append("Collisions: Normal")
        lines.append(f"PlayResX: {width}")
        lines.append(f"PlayResY: {height}")
        lines.append("Timer: 100.0000")
        lines.append("")
        
        lines.append("[V4+ Styles]")
        lines.append("Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding")
        
        styles = self.document.styles.copy()
        
        if default_style:
            styles['Default'] = default_style
        elif 'Default' not in styles:
            styles['Default'] = SubtitleStyle.create_default_style()
        
        for style_name, style in styles.items():
            lines.append(style.to_ass_style_line())
        
        lines.append("")
        
        lines.append("[Events]")
        lines.append("Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text")
        
        for seg in segs:
            start_str = self.format_time_ass(seg.start)
            end_str = self.format_time_ass(seg.end)
            text = self._get_segment_display_text(seg, "ass", bilingual_order)
            
            style_name = seg.style_name or 'Default'
            
            margin_l = 0
            margin_r = 0
            margin_v = 0
            
            lines.append(f"Dialogue: 0,{start_str},{end_str},{style_name},,{margin_l},{margin_r},{margin_v},,{text}")
        
        return '\n'.join(lines)
    
    def export_to_file(
        self,
        output_path: str,
        format_type: Optional[str] = None,
        encoding: str = 'utf-8',
        **kwargs,
    ) -> str:
        output_path = Path(output_path).resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        if format_type is None:
            ext = output_path.suffix.lower()
            if ext == '.srt':
                format_type = 'srt'
            elif ext == '.ass' or ext == '.ssa':
                format_type = 'ass'
            elif ext == '.vtt':
                format_type = 'vtt'
            else:
                format_type = 'srt'
        
        format_type = format_type.lower()
        
        if format_type == 'srt':
            content = self.generate_srt_content(
                bilingual_order=kwargs.get('bilingual_order'),
            )
        elif format_type == 'vtt':
            content = self.generate_vtt_content(
                bilingual_order=kwargs.get('bilingual_order'),
                add_style=kwargs.get('add_style', True),
            )
        elif format_type == 'ass':
            content = self.generate_ass_content(
                title=kwargs.get('title', ''),
                video_resolution=kwargs.get('video_resolution', (1920, 1080)),
                bilingual_order=kwargs.get('bilingual_order'),
                default_style=kwargs.get('default_style'),
            )
        else:
            raise ValueError(f"不支持的字幕格式: {format_type}")
        
        try:
            if format_type == 'ass':
                with open(output_path, 'w', encoding=encoding) as f:
                    f.write('\ufeff')
                    f.write(content)
            else:
                with open(output_path, 'w', encoding=encoding) as f:
                    f.write(content)
            
            logger.info(f"字幕文件已生成: {output_path}")
            return str(output_path)
            
        except Exception as e:
            logger.exception(f"写入字幕文件失败: {e}")
            raise
    
    def export_to_srt(
        self,
        document: Optional[SubtitleDocument] = None,
        output_path: str = "",
        encoding: str = 'utf-8',
        **kwargs,
    ) -> str:
        if document:
            self.load_document(document)
        
        if not output_path:
            raise ValueError("需要指定输出路径")
        
        return self.export_to_file(
            output_path=output_path,
            format_type='srt',
            encoding=encoding,
            **kwargs,
        )
    
    def export_to_vtt(
        self,
        document: Optional[SubtitleDocument] = None,
        output_path: str = "",
        encoding: str = 'utf-8',
        **kwargs,
    ) -> str:
        if document:
            self.load_document(document)
        
        if not output_path:
            raise ValueError("需要指定输出路径")
        
        return self.export_to_file(
            output_path=output_path,
            format_type='vtt',
            encoding=encoding,
            **kwargs,
        )
    
    def export_to_ass(
        self,
        document: Optional[SubtitleDocument] = None,
        output_path: str = "",
        default_style: Optional[SubtitleStyle] = None,
        encoding: str = 'utf-8',
        **kwargs,
    ) -> str:
        if document:
            self.load_document(document)
        
        if default_style and 'Default' not in self.document.styles:
            self.document.styles['Default'] = default_style
        
        if not output_path:
            raise ValueError("需要指定输出路径")
        
        return self.export_to_file(
            output_path=output_path,
            format_type='ass',
            encoding=encoding,
            default_style=default_style,
            **kwargs,
        )
    
    def export_multiple_formats(
        self,
        base_path: str,
        formats: List[str] = ['srt', 'ass', 'vtt'],
        encoding: str = 'utf-8',
        **kwargs,
    ) -> Dict[str, str]:
        base_path = Path(base_path).resolve()
        base_dir = base_path.parent
        base_name = base_path.stem
        
        results = {}
        
        for fmt in formats:
            fmt = fmt.lower()
            ext = f".{fmt}"
            output_path = base_dir / f"{base_name}{ext}"
            
            try:
                result = self.export_to_file(
                    str(output_path),
                    format_type=fmt,
                    encoding=encoding,
                    **kwargs,
                )
                results[fmt] = result
            except Exception as e:
                logger.error(f"导出 {fmt} 格式失败: {e}")
                results[fmt] = None
        
        return results


class SubtitleImporter:
    """
    字幕导入器类
    支持从SRT、ASS、VTT文件导入字幕
    """
    
    def __init__(self):
        pass
    
    def parse_srt(self, content: str) -> List[SubtitleSegment]:
        segments = []
        
        blocks = re.split(r'\n\n+', content.strip())
        
        for block in blocks:
            lines = block.strip().split('\n')
            if len(lines) < 2:
                continue
            
            seg_id = len(segments)
            time_line_idx = 0
            
            if lines[0].strip().isdigit():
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
                
                is_bilingual = False
                text_zh = ""
                text_en = ""
                
                if '\n' in text:
                    parts = text.split('\n')
                    if len(parts) == 2:
                        is_bilingual = True
                        if self._is_chinese(parts[0]):
                            text_zh = parts[0]
                            text_en = parts[1]
                        else:
                            text_en = parts[0]
                            text_zh = parts[1]
                
                segment = SubtitleSegment(
                    id=seg_id,
                    start=start_time,
                    end=end_time,
                    text=text,
                    is_bilingual=is_bilingual,
                    text_zh=text_zh,
                    text_en=text_en,
                )
                segments.append(segment)
        
        return segments
    
    def parse_vtt(self, content: str) -> List[SubtitleSegment]:
        segments = []
        
        lines = content.strip().split('\n')
        
        in_cue = False
        current_id = 0
        start_time = 0.0
        end_time = 0.0
        text_lines = []
        
        for line in lines:
            line = line.strip()
            
            if not line:
                if in_cue and text_lines:
                    text = '\n'.join(text_lines).strip()
                    
                    is_bilingual = False
                    text_zh = ""
                    text_en = ""
                    
                    if '\n' in text:
                        parts = text.split('\n')
                        if len(parts) == 2:
                            is_bilingual = True
                            if self._is_chinese(parts[0]):
                                text_zh = parts[0]
                                text_en = parts[1]
                            else:
                                text_en = parts[0]
                                text_zh = parts[1]
                    
                    segment = SubtitleSegment(
                        id=current_id,
                        start=start_time,
                        end=end_time,
                        text=text,
                        is_bilingual=is_bilingual,
                        text_zh=text_zh,
                        text_en=text_en,
                    )
                    segments.append(segment)
                    current_id += 1
                    
                    in_cue = False
                    text_lines = []
                continue
            
            if line.startswith("WEBVTT") or line.startswith("STYLE") or line.startswith("::cue"):
                continue
            
            time_match = re.match(
                r'(\d{2}:\d{2}:\d{2}[,.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,.]\d{3})',
                line
            )
            
            if time_match:
                start_time = self._parse_time_str(time_match.group(1))
                end_time = self._parse_time_str(time_match.group(2))
                in_cue = True
                text_lines = []
                continue
            
            if in_cue:
                if not line.isdigit():
                    text_lines.append(line)
        
        if in_cue and text_lines:
            text = '\n'.join(text_lines).strip()
            segment = SubtitleSegment(
                id=current_id,
                start=start_time,
                end=end_time,
                text=text,
            )
            segments.append(segment)
        
        return segments
    
    def parse_ass(self, content: str) -> List[SubtitleSegment]:
        segments = []
        
        styles = {}
        in_events = False
        
        lines = content.split('\n')
        
        for line in lines:
            line = line.strip()
            
            if line.startswith("[Events]"):
                in_events = True
                continue
            
            if line.startswith("[V4+ Styles]") or line.startswith("[V4 Styles]"):
                in_events = False
                continue
            
            if line.startswith("Style:"):
                style_data = self._parse_ass_style(line)
                if style_data:
                    styles[style_data['name']] = style_data
                continue
            
            if not in_events:
                continue
            
            if line.startswith("Dialogue:"):
                seg_data = self._parse_ass_dialogue(line)
                if seg_data:
                    segment = SubtitleSegment(
                        id=len(segments),
                        start=seg_data['start'],
                        end=seg_data['end'],
                        text=seg_data['text'],
                        style_name=seg_data.get('style'),
                    )
                    segments.append(segment)
        
        return segments
    
    def _parse_ass_style(self, line: str) -> Optional[Dict[str, Any]]:
        try:
            if not line.startswith("Style:"):
                return None
            
            style_part = line[6:].strip()
            parts = style_part.split(',')
            
            if len(parts) < 22:
                return None
            
            return {
                'name': parts[0],
                'font_name': parts[1],
                'font_size': int(parts[2]),
                'primary_color': parts[3],
                'secondary_color': parts[4],
                'outline_color': parts[5],
                'back_color': parts[6],
                'bold': int(parts[7]),
                'italic': int(parts[8]),
                'underline': int(parts[9]),
                'strike_out': int(parts[10]),
                'scale_x': int(parts[11]),
                'scale_y': int(parts[12]),
                'spacing': int(parts[13]),
                'angle': int(parts[14]),
                'border_style': int(parts[15]),
                'outline': int(parts[16]),
                'shadow': int(parts[17]),
                'alignment': int(parts[18]),
                'margin_l': int(parts[19]),
                'margin_r': int(parts[20]),
                'margin_v': int(parts[21]),
                'encoding': int(parts[22]) if len(parts) > 22 else 1,
            }
        except Exception:
            return None
    
    def _parse_ass_dialogue(self, line: str) -> Optional[Dict[str, Any]]:
        try:
            if not line.startswith("Dialogue:"):
                return None
            
            dialogue_part = line[9:].strip()
            parts = dialogue_part.split(',', 9)
            
            if len(parts) < 10:
                return None
            
            start_str = parts[1]
            end_str = parts[2]
            style = parts[3]
            text = parts[9]
            
            text = text.replace('\\N', '\n').replace('\\n', ' ')
            
            import re
            text = re.sub(r'\{[^}]+\}', '', text)
            
            return {
                'start': self._parse_ass_time(start_str),
                'end': self._parse_ass_time(end_str),
                'style': style,
                'text': text.strip(),
            }
        except Exception:
            return None
    
    def _parse_ass_time(self, time_str: str) -> float:
        time_str = time_str.strip()
        
        match = re.match(r'(\d+):(\d{2}):(\d{2})\.(\d{2})', time_str)
        if match:
            hours = int(match.group(1))
            minutes = int(match.group(2))
            seconds = int(match.group(3))
            centiseconds = int(match.group(4))
            return hours * 3600 + minutes * 60 + seconds + centiseconds / 100.0
        
        return 0.0
    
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
    
    def _is_chinese(self, text: str) -> bool:
        if not text:
            return False
        
        chinese_count = 0
        for char in text:
            if '\u4e00' <= char <= '\u9fff':
                chinese_count += 1
        
        if len(text) == 0:
            return False
        
        return chinese_count / len(text) > 0.3
    
    def import_from_file(
        self,
        file_path: str,
        encoding: str = 'utf-8',
    ) -> SubtitleDocument:
        file_path = Path(file_path).resolve()
        
        if not file_path.exists():
            raise FileNotFoundError(f"字幕文件不存在: {file_path}")
        
        ext = file_path.suffix.lower()
        
        try:
            with open(file_path, 'r', encoding=encoding) as f:
                content = f.read()
        except UnicodeDecodeError:
            try:
                with open(file_path, 'r', encoding='gbk') as f:
                    content = f.read()
            except Exception:
                raise ValueError(f"无法解码文件: {file_path}，尝试了 utf-8 和 gbk 编码")
        
        if ext == '.srt':
            segments = self.parse_srt(content)
        elif ext == '.vtt':
            segments = self.parse_vtt(content)
        elif ext in ['.ass', '.ssa']:
            segments = self.parse_ass(content)
        else:
            segments = self.parse_srt(content)
        
        document = SubtitleDocument(segments=segments)
        document.title = file_path.stem
        
        logger.info(f"成功导入字幕文件: {file_path}，共 {len(segments)} 段")
        return document


def create_styled_ass_style(
    font_name: str = "Microsoft YaHei",
    font_size: int = 48,
    primary_color: str = "#FFFFFF",
    outline_color: str = "#000000",
    outline_width: int = 2,
    alignment: int = 2,
    bold: bool = False,
) -> SubtitleStyle:
    style = SubtitleStyle(
        name="Default",
        font_name=font_name,
        font_size=font_size,
        border_style=1,
        outline=outline_width,
        alignment=alignment,
        bold=1 if bold else 0,
    )
    
    style.update_color_from_hex(primary_color, "primary")
    style.update_color_from_hex(outline_color, "outline")
    
    return style


def create_bilingual_style(
    chinese_font: str = "Microsoft YaHei",
    chinese_size: int = 48,
    english_font: str = "Arial",
    english_size: int = 36,
) -> Dict[str, SubtitleStyle]:
    chinese_style = SubtitleStyle(
        name="Chinese",
        font_name=chinese_font,
        font_size=chinese_size,
        primary_color="&H00FFFFFF",
        outline_color="&H00000000",
        outline=2,
        shadow=1,
        alignment=2,
        margin_v=60,
    )
    
    english_style = SubtitleStyle(
        name="English",
        font_name=english_font,
        font_size=english_size,
        primary_color="&H00FFFF00",
        outline_color="&H00000000",
        outline=2,
        shadow=1,
        alignment=2,
        margin_v=20,
    )
    
    return {
        'Chinese': chinese_style,
        'English': english_style,
    }


def hex_to_ass_color(hex_color: str, alpha: str = "00") -> str:
    """
    将十六进制RGB颜色转换为ASS格式颜色
    
    ASS颜色格式: &HAABBGGRR
    - AA: Alpha透明度 (00=完全透明, FF=完全不透明)
    - BB: 蓝色分量
    - GG: 绿色分量
    - RR: 红色分量
    
    Args:
        hex_color: 十六进制颜色，如 "#FFFFFF" 或 "FFFFFF"
        alpha: 透明度，默认为 "00" (完全不透明)
    
    Returns:
        ASS格式的颜色字符串，如 "&H00FFFFFF"
    """
    hex_color = hex_color.strip().lstrip('#')
    
    if len(hex_color) == 3:
        hex_color = ''.join([c * 2 for c in hex_color])
    
    if len(hex_color) != 6:
        raise ValueError(f"无效的颜色格式: {hex_color}，应为6位十六进制")
    
    r = hex_color[0:2]
    g = hex_color[2:4]
    b = hex_color[4:6]
    
    return f"&H{alpha}{b}{g}{r}"


def ass_color_to_hex(ass_color: str) -> Tuple[str, str]:
    """
    将ASS格式颜色转换为十六进制RGB颜色
    
    Args:
        ass_color: ASS格式颜色，如 "&H00FFFFFF" 或 "00FFFFFF"
    
    Returns:
        (hex_color, alpha) 元组，如 ("#FFFFFF", "00")
    """
    ass_color = ass_color.strip().lstrip('&H').lstrip('&h')
    
    if len(ass_color) == 6:
        alpha = "00"
        bgr = ass_color
    elif len(ass_color) == 8:
        alpha = ass_color[0:2]
        bgr = ass_color[2:8]
    else:
        return "#FFFFFF", "00"
    
    b = bgr[0:2]
    g = bgr[2:4]
    r = bgr[4:6]
    
    return f"#{r}{g}{b}", alpha
