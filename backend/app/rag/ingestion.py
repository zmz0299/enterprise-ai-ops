"""知识库文档上传校验、SHA-256 指纹计算与多格式文本解析模块。"""

import hashlib
import io
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from docx import Document as DocxDocument
from pypdf import PdfReader

# 允许上传的知识库文档后缀白名单及其标准 MIME 类型
ALLOWED_EXTENSIONS: dict[str, str] = {
    ".txt": "text/plain",
    ".md": "text/markdown",
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


class DocumentIngestionError(Exception):
    """文档摄取处理的基础领域异常（解耦 FastAPI HTTP 层）。"""


class UnsupportedFileTypeError(DocumentIngestionError):
    """上传文件格式不在白名单内时抛出的异常。"""


class FileTooLargeError(DocumentIngestionError):
    """上传文件体积超出上限时抛出的异常。"""


class EmptyDocumentError(DocumentIngestionError):
    """上传文件为空或无法提取出有效文字时抛出的异常。"""


@dataclass(frozen=True)
class ParsedDocument:
    """文档解析完成后的不可变结果对象（类似 Kotlin data class）。"""

    # 清洗后的安全文件名
    safe_filename: str
    # 小写文件扩展名（如 .pdf）
    extension: str
    # 标准 MIME 类型
    mime_type: str
    # 文件内容 SHA-256 十六进制指纹（64 位）
    checksum: str
    # 提取并规整后的纯文本内容
    text: str
    # 附加解析元数据（如 PDF 页数、段落数）
    extra_metadata: dict[str, Any] = field(default_factory=dict)


def sanitize_filename(filename: str | None) -> str:
    """提取安全文件名，剥离路径前缀以防止路径穿越攻击。"""
    if not filename or not filename.strip():
        raise UnsupportedFileTypeError("上传文件名不能为空")
    # 兼容 Windows 反斜杠与 Linux 正斜杠，仅保留最后一段文件名
    cleaned = filename.replace("\\", "/").split("/")[-1].strip()
    if not cleaned:
        raise UnsupportedFileTypeError("上传文件名非法")
    return cleaned


def compute_sha256(content: bytes) -> str:
    """计算文件二进制内容的 SHA-256 指纹，用于防重与版本比对。"""
    return hashlib.sha256(content).hexdigest()


def _decode_text_bytes(content: bytes) -> str:
    """解析 TXT/Markdown 字节流，优先 UTF-8，回退 GB18030 兼容中文 Windows 文件。"""
    for encoding in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise DocumentIngestionError("无法识别文本文件编码，请转换为 UTF-8 后重试")


def _extract_pdf_text(content: bytes) -> tuple[str, dict[str, Any]]:
    """使用 pypdf 逐页抽取 PDF 文档纯文本，并记录页数元数据。"""
    try:
        reader = PdfReader(io.BytesIO(content))
    except Exception as exc:
        raise DocumentIngestionError("PDF 文件已损坏或无法解析") from exc

    page_texts: list[str] = []
    for page in reader.pages:
        extracted = page.extract_text() or ""
        if extracted.strip():
            page_texts.append(extracted.strip())

    return "\n\n".join(page_texts), {"page_count": len(reader.pages)}


def _extract_docx_text(content: bytes) -> tuple[str, dict[str, Any]]:
    """使用 python-docx 抽取 Word 正文段落与表格单元格文字。"""
    try:
        doc = DocxDocument(io.BytesIO(content))
    except Exception as exc:
        raise DocumentIngestionError("DOCX 文件已损坏或无法解析") from exc

    blocks: list[str] = []
    for paragraph in doc.paragraphs:
        if paragraph.text.strip():
            blocks.append(paragraph.text.strip())

    # 企业运维手册经常把排查表写在表格里，这里一并抽取
    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                blocks.append(" | ".join(cells))

    return "\n\n".join(blocks), {"paragraph_count": len(doc.paragraphs)}


def parse_document_bytes(
    *,
    filename: str | None,
    content: bytes,
    max_size_mb: int = 10,
) -> ParsedDocument:
    """统一入口：校验文件类型和大小，计算指纹并按格式抽取纯文本。"""
    safe_name = sanitize_filename(filename)
    extension = Path(safe_name).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        allowed_str = ", ".join(sorted(ALLOWED_EXTENSIONS.keys()))
        raise UnsupportedFileTypeError(
            f"不支持的文件格式 {extension or '(无后缀)'}，仅支持：{allowed_str}"
        )

    if not content:
        raise EmptyDocumentError("上传文件内容为空")

    max_bytes = max_size_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise FileTooLargeError(f"文件大小超过上限（最大允许 {max_size_mb} MB）")

    extra_metadata: dict[str, Any] = {}
    if extension in {".txt", ".md"}:
        raw_text = _decode_text_bytes(content)
    elif extension == ".pdf":
        raw_text, extra_metadata = _extract_pdf_text(content)
    elif extension == ".docx":
        raw_text, extra_metadata = _extract_docx_text(content)
    else:
        raise UnsupportedFileTypeError(f"暂不支持解析格式：{extension}")

    # 统一规整换行符并去除首尾空白
    normalized_text = raw_text.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not normalized_text:
        raise EmptyDocumentError("文档中未提取到有效文本内容（如纯扫描图片 PDF）")

    return ParsedDocument(
        safe_filename=safe_name,
        extension=extension,
        mime_type=ALLOWED_EXTENSIONS[extension],
        checksum=compute_sha256(content),
        text=normalized_text,
        extra_metadata=extra_metadata,
    )
