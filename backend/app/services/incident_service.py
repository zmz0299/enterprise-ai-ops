"""IT 故障管理核心业务逻辑模块（类似 Android Clean Architecture 的 UseCase）。"""

import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.incident import Incident, IncidentSeverity, IncidentStatus
from app.models.user import User, UserRole
from app.repositories.incident_repository import IncidentRepository
from app.repositories.user_repository import UserRepository
from app.schemas.incident import IncidentCreateRequest, IncidentUpdateRequest

# 更新时绝不允许被显式置空的必填字段集合
NON_NULLABLE_UPDATE_FIELDS = {"title", "description", "severity", "status"}


class IncidentService:
    """协调故障仓储与用户仓储，落地数据级权限隔离和业务校验。"""

    def __init__(
        self,
        incident_repo: IncidentRepository | None = None,
        user_repo: UserRepository | None = None,
    ) -> None:
        """初始化故障仓储与用户仓储依赖。"""
        self.incident_repo = incident_repo or IncidentRepository()
        self.user_repo = user_repo or UserRepository()

    def _generate_incident_no(self) -> str:
        """生成人类可读的唯一故障单号，格式如 INC-20261217-3F9A1C。"""
        date_str = datetime.now(timezone.utc).strftime("%Y%m%d")
        short_hex = uuid.uuid4().hex[:6].upper()
        return f"INC-{date_str}-{short_hex}"

    def create_incident(
        self,
        db: Session,
        *,
        current_user: User,
        payload: IncidentCreateRequest,
    ) -> Incident:
        """创建新故障：提交人强制绑定当前登录用户，不信任前端传入。"""
        cleaned_service = (
            payload.service_name.strip()
            if payload.service_name is not None and payload.service_name.strip()
            else None
        )
        return self.incident_repo.create(
            db,
            incident_no=self._generate_incident_no(),
            title=payload.title.strip(),
            description=payload.description.strip(),
            service_name=cleaned_service,
            severity=payload.severity,
            created_by=current_user.id,
        )

    def list_incidents(
        self,
        db: Session,
        *,
        current_user: User,
        status_filter: IncidentStatus | None = None,
        severity: IncidentSeverity | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[Incident], int]:
        """查询故障列表：普通员工只能看自己提交的故障，工程师和管理员可看全部。"""
        # 数据级权限隔离核心判断
        owner_filter = (
            current_user.id if current_user.role == UserRole.EMPLOYEE.value else None
        )
        return self.incident_repo.list_incidents(
            db,
            created_by=owner_filter,
            status=status_filter,
            severity=severity,
            skip=skip,
            limit=limit,
        )

    def get_incident(
        self,
        db: Session,
        *,
        current_user: User,
        incident_id: uuid.UUID,
    ) -> Incident:
        """查询单条故障详情：普通员工试图查看他人故障时返回 403。"""
        incident = self.incident_repo.get_by_id(db, incident_id)
        if incident is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="故障记录不存在",
            )

        if (
            current_user.role == UserRole.EMPLOYEE.value
            and incident.created_by != current_user.id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="普通员工仅可查看自己提交的故障",
            )

        return incident

    def update_incident(
        self,
        db: Session,
        *,
        incident_id: uuid.UUID,
        payload: IncidentUpdateRequest,
    ) -> Incident:
        """运维工程师或管理员局部更新故障信息与指派人。"""
        incident = self.incident_repo.get_by_id(db, incident_id)
        if incident is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="故障记录不存在",
            )

        # 仅提取客户端实际传过来的字段，未传字段保持原样不动
        raw_updates: dict[str, Any] = payload.model_dump(exclude_unset=True)
        cleaned_updates: dict[str, Any] = {}

        for field_name, value in raw_updates.items():
            if field_name in NON_NULLABLE_UPDATE_FIELDS and value is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"字段 {field_name} 不能为空",
                )

            if field_name in {
                "title",
                "description",
                "service_name",
                "diagnosis_summary",
            }:
                cleaned_updates[field_name] = (
                    value.strip() if isinstance(value, str) else value
                )
            elif field_name == "severity" and isinstance(value, IncidentSeverity):
                cleaned_updates[field_name] = value.value
            elif field_name == "status" and isinstance(value, IncidentStatus):
                cleaned_updates[field_name] = value.value
            elif field_name == "assigned_to":
                if value is not None:
                    # 校验被指派的用户必须真实存在，避免触发外键 500 报错
                    assignee = self.user_repo.get_by_id(db, value)
                    if assignee is None:
                        raise HTTPException(
                            status_code=status.HTTP_404_NOT_FOUND,
                            detail="指派的目标用户不存在",
                        )
                cleaned_updates[field_name] = value
            else:
                cleaned_updates[field_name] = value

        if not cleaned_updates:
            return incident

        return self.incident_repo.update(db, incident, cleaned_updates)

    def delete_incident(self, db: Session, *, incident_id: uuid.UUID) -> None:
        """管理员删除指定故障记录。"""
        incident = self.incident_repo.get_by_id(db, incident_id)
        if incident is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="故障记录不存在",
            )
        self.incident_repo.delete(db, incident)
