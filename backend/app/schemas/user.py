"""管理员用户管理接口的 Pydantic 请求数据模型。"""

from pydantic import BaseModel, Field

from app.models.user import UserRole


class UserRoleUpdateRequest(BaseModel):
    """修改用户角色的请求体（仅允许预定义的有效角色枚举值）。"""

    role: UserRole = Field(
        description="目标角色（employee / engineer / admin）",
    )


class UserStatusUpdateRequest(BaseModel):
    """启用或停用用户账号的请求体。"""

    is_active: bool = Field(
        description="账号启用状态：true 为启用，false 为停用",
    )
