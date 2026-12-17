"""IT 故障表（incidents）的数据访问仓储模块（类似 Android Room 的 Dao）。"""

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.incident import Incident, IncidentSeverity, IncidentStatus


class IncidentRepository:
    """封装 incidents 表的底层增删改查与分页统计，不包含业务权限判断。"""

    def get_by_id(self, db: Session, incident_id: uuid.UUID) -> Incident | None:
        """根据 UUID 主键查询单条故障记录，不存在返回 None。"""
        stmt = select(Incident).where(Incident.id == incident_id)
        return db.execute(stmt).scalar_one_or_none()

    def list_incidents(
        self,
        db: Session,
        *,
        created_by: uuid.UUID | None = None,
        status: IncidentStatus | None = None,
        severity: IncidentSeverity | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[Incident], int]:
        """按条件筛选并分页查询故障列表，同时返回符合条件的总条数。"""
        # 动态组装 WHERE 筛选条件列表
        filters = []
        if created_by is not None:
            filters.append(Incident.created_by == created_by)
        if status is not None:
            filters.append(Incident.status == status.value)
        if severity is not None:
            filters.append(Incident.severity == severity.value)

        # 1. 统计符合条件的总记录数（供前端分页组件计算总页数）
        count_stmt = select(func.count()).select_from(Incident).where(*filters)
        total = int(db.execute(count_stmt).scalar_one())

        # 2. 按创建时间倒序查询当前页数据
        list_stmt = (
            select(Incident)
            .where(*filters)
            .order_by(Incident.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        items = list(db.execute(list_stmt).scalars().all())
        return items, total

    def create(
        self,
        db: Session,
        *,
        incident_no: str,
        title: str,
        description: str,
        service_name: str | None,
        severity: IncidentSeverity,
        created_by: uuid.UUID,
    ) -> Incident:
        """向数据库插入一条新故障并提交事务。"""
        incident = Incident(
            incident_no=incident_no,
            title=title,
            description=description,
            service_name=service_name,
            severity=severity.value,
            status=IncidentStatus.OPEN.value,
            created_by=created_by,
        )
        db.add(incident)
        db.commit()
        db.refresh(incident)
        return incident

    def update(
        self,
        db: Session,
        incident: Incident,
        updates: dict[str, Any],
    ) -> Incident:
        """将局部更新字段写入故障对象并提交事务。"""
        for field_name, value in updates.items():
            setattr(incident, field_name, value)
        db.commit()
        db.refresh(incident)
        return incident

    def delete(self, db: Session, incident: Incident) -> None:
        """从数据库物理删除指定故障记录并提交事务。"""
        db.delete(incident)
        db.commit()
