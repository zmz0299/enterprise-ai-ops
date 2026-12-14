"""应用配置加载与 Pydantic 校验的自动化测试。"""

from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_default_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    """测试未设置环境变量时，配置类能提供合理的默认值。"""
    # 清除可能存在的环境变量，确保测试只验证纯默认值
    for key in ("APP_NAME", "APP_ENV", "SERVICE_NAME", "API_V1_PREFIX", "DEBUG"):
        monkeypatch.delenv(key, raising=False)

    settings = Settings(_env_file=None)

    assert settings.app_env == "development"
    assert settings.service_name == "enterprise-ai-ops"
    assert settings.api_v1_prefix == "/api/v1"
    assert settings.debug is False


def test_settings_override_by_env_vars(monkeypatch: pytest.MonkeyPatch) -> None:
    """测试系统环境变量能覆盖默认配置并完成布尔类型自动转换。"""
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("SERVICE_NAME", "ops-prod")
    monkeypatch.setenv("DEBUG", "true")

    settings = Settings(_env_file=None)

    assert settings.app_env == "production"
    assert settings.service_name == "ops-prod"
    assert settings.debug is True


def test_settings_load_from_env_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """测试从指定 .env 文件中正确读取配置项。"""
    for key in ("APP_ENV", "SERVICE_NAME", "DEBUG"):
        monkeypatch.delenv(key, raising=False)

    env_file = tmp_path / ".env"
    env_file.write_text(
        "APP_ENV=testing\nSERVICE_NAME=ops-from-file\nDEBUG=true\n",
        encoding="utf-8",
    )

    settings = Settings(_env_file=env_file)

    assert settings.app_env == "testing"
    assert settings.service_name == "ops-from-file"
    assert settings.debug is True


def test_invalid_app_env_raises_validation_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """测试传入非法 APP_ENV 时，Pydantic 应立即抛出校验异常。"""
    monkeypatch.setenv("APP_ENV", "invalid_env")

    with pytest.raises(ValidationError):
        Settings(_env_file=None)
