"""RAG 知识库文本智能切片模块（支持段落优先切分与滑动窗口重叠）。"""

import re
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class TextChunk:
    """单个文本切片的不可变结构（类似 Kotlin data class）。"""

    # 在原文档中的顺序编号（从 0 开始）
    chunk_index: int
    # 切片正文内容
    content: str
    # 估算的 Token 数量
    token_count: int
    # 切片元数据（如来源文件名、字符长度等，用于后续引用溯源）
    metadata: dict[str, Any] = field(default_factory=dict)


def estimate_token_count(text: str) -> int:
    """轻量估算文本 Token 数（中文按单字、英文/数字按词近似，避免引入重依赖）。"""
    if not text.strip():
        return 0
    # 统计中文字符数 + 非中文连续词段数
    cjk_chars = re.findall(r"[\u4e00-\u9fff]", text)
    non_cjk_words = re.findall(r"[A-Za-z0-9_]+", text)
    other_punct = re.findall(r"[^\s\u4e00-\u9fffA-Za-z0-9_]", text)
    estimated = len(cjk_chars) + len(non_cjk_words) + len(other_punct) // 2
    return max(estimated, 1)


def _split_long_paragraph(
    paragraph: str, chunk_size: int, chunk_overlap: int
) -> list[str]:
    """当单个自然段超过 chunk_size 时，按句子边界或滑动窗口切分并保留重叠。"""
    # 优先按中英文句末标点切分成句子
    sentences = [
        s.strip() for s in re.split(r"(?<=[。！？.!?\n])", paragraph) if s.strip()
    ]
    if len(sentences) > 1:
        pieces: list[str] = []
        current = ""
        for sentence in sentences:
            if len(sentence) > chunk_size:
                if current:
                    pieces.append(current)
                    current = ""
                # 超长单句退化为滑动窗口切分
                pieces.extend(
                    _sliding_window_split(sentence, chunk_size, chunk_overlap)
                )
            elif len(current) + len(sentence) <= chunk_size:
                current = f"{current}{sentence}"
            else:
                if current:
                    pieces.append(current)
                # 从上一片末尾保留重叠上下文
                overlap_prefix = current[-chunk_overlap:] if chunk_overlap > 0 else ""
                current = f"{overlap_prefix}{sentence}"
                if len(current) > chunk_size:
                    current = sentence
        if current:
            pieces.append(current)
        return pieces

    return _sliding_window_split(paragraph, chunk_size, chunk_overlap)


def _sliding_window_split(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    """保底滑动窗口切分：保证每一步严格向前推进，绝不陷入死循环。"""
    result: list[str] = []
    start = 0
    text_len = len(text)
    while start < text_len:
        end = min(start + chunk_size, text_len)
        piece = text[start:end].strip()
        if piece:
            result.append(piece)
        if end >= text_len:
            break
        # 下一起点回退 chunk_overlap 个字符，同时确保至少前进 1 个字符
        start = max(end - chunk_overlap, start + 1)
    return result


def split_text_into_chunks(
    text: str,
    *,
    chunk_size: int = 500,
    chunk_overlap: int = 50,
    base_metadata: dict[str, Any] | None = None,
) -> list[TextChunk]:
    """将整篇文档文本按自然段优先切分为带重叠上下文的 TextChunk 列表。"""
    if chunk_size <= 0:
        raise ValueError("chunk_size 必须大于 0")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap 必须大于等于 0 且小于 chunk_size")

    cleaned = text.strip()
    if not cleaned:
        return []

    # 1. 按空行拆分为自然段
    raw_paragraphs = [p.strip() for p in re.split(r"\n{2,}", cleaned) if p.strip()]

    # 2. 对超长自然段做二次细分
    normalized_units: list[str] = []
    for para in raw_paragraphs:
        if len(para) <= chunk_size:
            normalized_units.append(para)
        else:
            normalized_units.extend(
                _split_long_paragraph(para, chunk_size, chunk_overlap)
            )

    # 3. 贪心合并相邻短段落至接近 chunk_size，并在切换新片时携带重叠前缀
    raw_chunks: list[str] = []
    current_chunk = ""
    for unit in normalized_units:
        if not current_chunk:
            current_chunk = unit
        elif len(current_chunk) + 2 + len(unit) <= chunk_size:
            current_chunk = f"{current_chunk}\n\n{unit}"
        else:
            raw_chunks.append(current_chunk)
            if chunk_overlap > 0:
                overlap_tail = current_chunk[-chunk_overlap:].strip()
                candidate = f"{overlap_tail}\n{unit}" if overlap_tail else unit
                current_chunk = candidate if len(candidate) <= chunk_size else unit
            else:
                current_chunk = unit

    if current_chunk:
        raw_chunks.append(current_chunk)

    # 4. 组装为带索引、Token 估算与元数据的标准 TextChunk 列表
    common_meta = dict(base_metadata or {})
    chunks: list[TextChunk] = []
    for idx, chunk_text in enumerate(raw_chunks):
        chunk_meta = {
            **common_meta,
            "chunk_index": idx,
            "char_count": len(chunk_text),
        }
        chunks.append(
            TextChunk(
                chunk_index=idx,
                content=chunk_text,
                token_count=estimate_token_count(chunk_text),
                metadata=chunk_meta,
            )
        )
    return chunks
