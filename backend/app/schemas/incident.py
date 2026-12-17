"""IT 故障创建、更新与分页查询的 Pydantic 数据模型（类似 Kotlin DTO data class）。"""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.incident import IncidentSeverity, IncidentStatus


class IncidentCreateRequest(BaseModel):
    """员工或运维提交新故障的请求体。"""

    title: str = Field(
        min_length=2,
        max_length=200,
        description="故障简短标题，例如“ERP 系统登录超时”",
    )
    description: str = Field(
        min_length=5,
        max_length=5000,
        description="故障现象详细描述",
    )
    service_name: str | None = Field(
        default=None,
        max_length=100,
        description="涉及的服务名称（可选，例如 erp-service）",
    )
    severity: IncidentSeverity = Field(
        default=IncidentSeverity.MEDIUM,
        description="故障严重等级（low / medium / high / critical），默认 medium",
    )


class IncidentUpdateRequest(BaseModel):
    """运维工程师或管理员局部更新故障的请求体（未传字段保持不变）。"""

    title: str | None = Field(
        default=None,
        min_length=2,
        max_length=200,
        description="更新后的故障标题（可选）",
    )
    description: str | None = Field(
        default=None,
        min_length=5,
        max_length=5000,
        description="更新后的故障描述（可选）",
    )
    service_name: str | None = Field(
        default=None,
        max_length=100,
        description="更新后的涉及服务名称（可选）",
    )
    severity: IncidentSeverity | None = Field(
        default=None,
        description="更新后的严重等级（可选）",
    )
    status: IncidentStatus | None = Field(
        default=None,
        description="更新后的处理状态（可选）",
    )
    assigned_to: uuid.UUID | None = Field(
        default=None,
        description="指派处理的运维工程师 UUID；显式传 null 可取消指派",
    )
    diagnosis_summary: str | None = Field(
        default=None,
        max_length=5000,
        description="人工或 AI 补充的诊断摘要（可选）",
    )


class IncidentResponse(BaseModel):
    """对外返回的单条故障详情模型（支持直接从 SQLAlchemy ORM 对象转换）。"""

    # 允许直接读取 ORM 实例属性，类似从 Room Entity 映射成 Network DTO
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID = Field(description="故障唯一标识 UUID")
    incident_no: str = Field(description="可读故障单号，例如 INC-20261217-A1B2C3")
    title: str = Field(description="故障标题")
    description: str = Field(description="故障详细描述")
    service_name: str | None = Field(description="涉及的服务名称")
    severity: str = Field(description="故障严重等级")
    status: str = Field(description="故障当前状态")
    created_by: uuid.UUID = Field(description="提交人用户 UUID")
    assigned_to: uuid.UUID | None = Field(description="当前指派人用户 UUID")
    graph_thread_id: str | None = Field(description="LangGraph 工作流线程 ID（预留）")
    diagnosis_summary: str | None = Field(description="诊断摘要")
    final_report: dict[str, Any] | None = Field(
        description="结构化最终诊断报告（JSONB）"
    )
    created_at: datetime = Field(description="创建时间")
    updated_at: datetime = Field(description="最后更新时间")


class IncidentListResponse(BaseModel):
    """故障分页列表响应模型（类似 Android 分页接口常见的 total + items 包装类）。"""

    total: int = Field(description="符合当前筛选条件的总记录数")
    items: list[IncidentResponse] = Field(description="当前页的故障列表")
