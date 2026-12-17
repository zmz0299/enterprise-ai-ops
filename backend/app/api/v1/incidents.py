"""API v1 故障管理 CRUD 路由模块（含 RBAC 与数据级权限控制）。"""

import uuid

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.incident import Incident, IncidentSeverity, IncidentStatus
from app.models.user import User, UserRole
from app.schemas.incident import (
    IncidentCreateRequest,
    IncidentListResponse,
    IncidentResponse,
    IncidentUpdateRequest,
)
from app.services.incident_service import IncidentService

router = APIRouter(prefix="/incidents", tags=["故障管理"])
incident_service = IncidentService()

# 复用 Task 05 通用 RBAC 守卫：更新故障需工程师或管理员；删除故障仅限管理员
require_engineer_or_admin = require_roles(UserRole.ENGINEER, UserRole.ADMIN)
require_admin = require_roles(UserRole.ADMIN)


@router.post(
    "",
    response_model=IncidentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="提交新故障",
)
def create_incident(
    payload: IncidentCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Incident:
    """任意已登录用户均可提交故障单，提交人自动记录为当前用户。"""
    return incident_service.create_incident(
        db,
        current_user=current_user,
        payload=payload,
    )


@router.get(
    "",
    response_model=IncidentListResponse,
    summary="查询故障列表",
)
def list_incidents(
    status_filter: IncidentStatus | None = Query(
        default=None,
        alias="status",
        description="按故障状态筛选（可选）",
    ),
    severity: IncidentSeverity | None = Query(
        default=None,
        description="按严重等级筛选（可选）",
    ),
    skip: int = Query(
        default=0,
        ge=0,
        description="分页偏移量（跳过前 N 条）",
    ),
    limit: int = Query(
        default=20,
        ge=1,
        le=100,
        description="每页最大返回条数（1~100）",
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> IncidentListResponse:
    """分页查询故障列表：普通员工仅看自己，运维工程师与管理员看全部。"""
    items, total = incident_service.list_incidents(
        db,
        current_user=current_user,
        status_filter=status_filter,
        severity=severity,
        skip=skip,
        limit=limit,
    )
    return IncidentListResponse(
        total=total,
        items=[IncidentResponse.model_validate(item) for item in items],
    )


@router.get(
    "/{incident_id}",
    response_model=IncidentResponse,
    summary="查看故障详情",
)
def get_incident(
    incident_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Incident:
    """查看单条故障详情（普通员工无权查看他人提交的故障）。"""
    return incident_service.get_incident(
        db,
        current_user=current_user,
        incident_id=incident_id,
    )


@router.patch(
    "/{incident_id}",
    response_model=IncidentResponse,
    summary="更新故障信息",
)
def update_incident(
    incident_id: uuid.UUID,
    payload: IncidentUpdateRequest,
    db: Session = Depends(get_db),
    _operator: User = Depends(require_engineer_or_admin),
) -> Incident:
    """运维工程师或管理员更新故障状态、等级、诊断摘要或指派处理人。"""
    return incident_service.update_incident(
        db,
        incident_id=incident_id,
        payload=payload,
    )


@router.delete(
    "/{incident_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="删除故障记录",
)
def delete_incident(
    incident_id: uuid.UUID,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> Response:
    """仅限系统管理员删除指定故障记录，成功后返回 204 无内容响应。"""
    incident_service.delete_incident(db, incident_id=incident_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
