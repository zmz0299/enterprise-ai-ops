"""用户注册、登录认证与令牌签发业务逻辑模块。"""

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.schemas.auth import TokenResponse, UserLoginRequest, UserRegisterRequest


class AuthService:
    """认证业务服务，协调仓储层与安全模块完成注册和登录流程。"""

    def __init__(self, user_repo: UserRepository | None = None) -> None:
        """初始化用户仓储依赖。"""
        self.user_repo = user_repo or UserRepository()

    def register_user(self, db: Session, payload: UserRegisterRequest) -> User:
        """注册新用户：邮箱转小写查重、哈希密码并强制分配 employee 角色。"""
        normalized_email = payload.email.strip().lower()

        if self.user_repo.get_by_email(db, normalized_email) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="该邮箱已被注册",
            )

        hashed_password = hash_password(payload.password)

        try:
            return self.user_repo.create(
                db,
                email=normalized_email,
                password_hash=hashed_password,
                full_name=payload.full_name.strip(),
                # 公开注册强制为普通员工，防止越权提权
                role=UserRole.EMPLOYEE,
            )
        except IntegrityError as exc:
            # 防止并发同时注册相同邮箱触发唯一约束冲突
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="该邮箱已被注册",
            ) from exc

    def login_user(self, db: Session, payload: UserLoginRequest) -> TokenResponse:
        """校验邮箱和密码，通过后签发 JWT 访问令牌。"""
        normalized_email = payload.email.strip().lower()
        user = self.user_repo.get_by_email(db, normalized_email)

        # 无论邮箱不存在还是密码错，统一提示“邮箱或密码错误”，防止黑客枚举账号
        if user is None or not verify_password(payload.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="邮箱或密码错误",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="该账号已被停用",
            )

        access_token = create_access_token(
            subject=str(user.id),
            role=user.role,
        )
        return TokenResponse(access_token=access_token, token_type="bearer")
