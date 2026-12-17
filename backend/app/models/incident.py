"""IT 故障（incidents）数据库 ORM 模型定义。"""

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import DateTime, ForeignKey, String, Text, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class IncidentSeverity(StrEnum):
    """故障严重等级枚举。"""

    LOW = "low"  # 低危：偶发或局部轻微影响
    MEDIUM = "medium"  # 中危：影响部分功能或用户体验
    HIGH = "high"  # 高危：核心业务明显受阻
    CRITICAL = "critical"  # 致命：核心系统不可用或大面积中断


class IncidentStatus(StrEnum):
    """故障处理生命周期状态枚举。"""

    OPEN = "open"  # 待处理（刚提交）
    INVESTIGATING = "investigating"  # 诊断排查中
    WAITING_APPROVAL = "waiting_approval"  # 等待工程师人工审批高风险操作
    RESOLVED = "resolved"  # 已解决待确认
    CLOSED = "closed"  # 已关闭归档


class Incident(Base):
    """对应 PostgreSQL 中的 incidents 故障表。"""

    __tablename__ = "incidents"

    # UUID 主键
    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )
    # 人类可读的全局唯一故障单号（例如 INC-20261217-A1B2C3）
    incident_no: Mapped[str] = mapped_column(
        String(40),
        unique=True,
        index=True,
        nullable=False,
    )
    # 故障简短标题
    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )
    # 故障现象详细描述（使用 Text 支持长文本）
    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    # 涉及的 IT 服务名称（如 erp-service，提交时可为空，后续由运维或 Agent 补充）
    service_name: Mapped[str | None] = mapped_column(
        String(100),
        index=True,
        nullable=True,
    )
    # 故障严重等级，默认 medium
    severity: Mapped[str] = mapped_column(
        String(20),
        index=True,
        nullable=False,
        default=IncidentSeverity.MEDIUM.value,
    )
    # 故障处理状态，默认 open
    status: Mapped[str] = mapped_column(
        String(32),
        index=True,
        nullable=False,
        default=IncidentStatus.OPEN.value,
    )
    # 故障提交人外键（关联 users.id；RESTRICT 防止误删已提交过故障的用户）
    created_by: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    # 指派处理的运维工程师外键（可为空；若账号被删则自动置空）
    assigned_to: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    # 预留字段：LangGraph 工作流唯一线程 ID（Phase 4 断点恢复使用）
    graph_thread_id: Mapped[str | None] = mapped_column(
        String(128),
        unique=True,
        nullable=True,
    )
    # 预留字段：AI 或人工填写的诊断摘要
    diagnosis_summary: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    # 预留字段：结构化最终诊断报告（PostgreSQL 原生 JSONB 类型）
    final_report: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB,
        nullable=True,
    )
    # 创建时间（带时区），由数据库服务端自动填充
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    # 最后更新时间（带时区），每次更新记录时自动刷新
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
