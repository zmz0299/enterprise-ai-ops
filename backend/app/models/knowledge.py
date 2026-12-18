"""RAG 企业知识库文档（knowledge_documents）与切片（knowledge_chunks）ORM 模型。"""

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.config import get_settings
from app.db.base import Base

# 从统一配置读取向量维度，不写死具体模型维度
EMBEDDING_DIMENSION = get_settings().embedding_dimension


class KnowledgeDocumentStatus(StrEnum):
    """知识库文档入库处理状态枚举。"""

    PENDING = "pending"  # 已上传待解析
    CHUNKED = "chunked"  # 已解析并切分完成（待向量化）
    INDEXED = "indexed"  # 已完成 Embedding 向量入库，可用于语义检索
    FAILED = "failed"  # 解析或向量化失败


class KnowledgeDocument(Base):
    """对应 PostgreSQL 中的 knowledge_documents 知识文档主表。"""

    __tablename__ = "knowledge_documents"

    # UUID 主键
    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )
    # 文档展示标题
    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    # 用户上传时的原始文件名
    original_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    # 文件 MIME 类型（如 text/plain、application/pdf）
    mime_type: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
    )
    # 文档在服务端存储的相对路径
    file_path: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )
    # 文件内容 SHA-256 指纹（64 位十六进制），用于查重与版本追踪
    checksum: Mapped[str] = mapped_column(
        String(64),
        index=True,
        nullable=False,
    )
    # 文档版本号，默认从 1 开始
    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
    )
    # 当前入库处理状态
    status: Mapped[str] = mapped_column(
        String(32),
        index=True,
        nullable=False,
        default=KnowledgeDocumentStatus.PENDING.value,
    )
    # 上传人外键（关联 users.id；RESTRICT 防误删上传过文档的用户）
    uploaded_by: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    # 上传创建时间（带时区）
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


class KnowledgeChunk(Base):
    """对应 PostgreSQL 中的 knowledge_chunks 文本切片与向量表。"""

    __tablename__ = "knowledge_chunks"
    __table_args__ = (
        # 联合唯一约束：同一篇文档内切片序号绝不重复
        UniqueConstraint(
            "document_id",
            "chunk_index",
            name="uq_knowledge_chunks_document_chunk_index",
        ),
    )

    # UUID 主键
    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )
    # 所属文档外键（CASCADE：删除主文档时数据库自动级联清理所有切片）
    document_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("knowledge_documents.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    # 切片在原文档中的顺序编号（从 0 开始）
    chunk_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    # 切片正文内容
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    # 估算的 Token 数量（便于控制大模型上下文窗口长度）
    token_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    # 切片附加元数据（注意：metadata 是 SQLAlchemy 保留属性名，Python 属性用 chunk_metadata，
    # 数据库列名映射为 "metadata"，类似 Android Room 的 @ColumnInfo(name="metadata")）
    chunk_metadata: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        default=dict,
    )
    # 文本语义向量列（维度由 EMBEDDING_DIMENSION 配置决定；Task 09 先允许为空，Task 10 写入）
    embedding: Mapped[list[float] | None] = mapped_column(
        Vector(EMBEDDING_DIMENSION),
        nullable=True,
    )
    # 创建时间（带时区）
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
