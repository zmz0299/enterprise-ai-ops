"""用户注册、登录与认证响应的 Pydantic 数据模型。"""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserRegisterRequest(BaseModel):
    """用户注册请求体（不开放 role 字段，防止注册时越权提权）。"""

    email: EmailStr = Field(description="用户登录邮箱")
    password: str = Field(
        min_length=8,
        max_length=128,
        description="登录密码，长度 8~128 位",
    )
    full_name: str = Field(
        min_length=1,
        max_length=100,
        description="用户显示姓名",
    )


class UserLoginRequest(BaseModel):
    """用户登录请求体。"""

    email: EmailStr = Field(description="用户登录邮箱")
    password: str = Field(
        min_length=1,
        max_length=128,
        description="登录密码",
    )


class UserResponse(BaseModel):
    """对外返回的用户信息模型（出口筛子：刻意不包含 password_hash）。"""

    # 允许直接从 SQLAlchemy ORM 对象属性转换生成 JSON
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID = Field(description="用户唯一标识 UUID")
    email: EmailStr = Field(description="用户邮箱")
    full_name: str = Field(description="用户姓名")
    role: str = Field(description="用户角色（employee / engineer / admin）")
    is_active: bool = Field(description="账号是否处于启用状态")
    created_at: datetime = Field(description="账号创建时间")


class TokenResponse(BaseModel):
    """登录成功后返回的 JWT 访问令牌响应体。"""

    access_token: str = Field(description="JWT 访问令牌字符串")
    token_type: str = Field(default="bearer", description="令牌类型，固定为 bearer")
