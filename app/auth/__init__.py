"""
认证模块

包含用户认证、注册、登录等功能
"""
from app.auth.models import User, VerificationCode, Session
from app.auth.service import AuthService, auth_service

__all__ = [
    "User",
    "VerificationCode",
    "Session",
    "AuthService",
    "auth_service",
]
