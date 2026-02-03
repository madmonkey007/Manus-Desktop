"""
用户模型和认证相关数据结构
"""
from datetime import datetime, timedelta
from typing import Optional
from pydantic import BaseModel, Field, EmailStr
import secrets
import hashlib


class User(BaseModel):
    """用户模型"""
    id: str = Field(default_factory=lambda: secrets.token_hex(16))
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    password_hash: Optional[str] = None
    nickname: str = ""
    avatar: Optional[str] = None
    is_active: bool = True
    is_verified: bool = False
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    last_login: Optional[datetime] = None

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class VerificationCode(BaseModel):
    """验证码模型"""
    id: str = Field(default_factory=lambda: secrets.token_hex(16))
    identifier: str  # 邮箱或手机号
    code: str
    type: str  # 'register', 'login', 'reset_password'
    expires_at: datetime
    used: bool = False
    created_at: datetime = Field(default_factory=datetime.now)

    def is_valid(self) -> bool:
        """检查验证码是否有效"""
        return not self.used and datetime.now() < self.expires_at


class Session(BaseModel):
    """会话模型"""
    session_id: str = Field(default_factory=lambda: secrets.token_hex(32))
    user_id: str
    token: str = Field(default_factory=lambda: secrets.token_urlsafe(32))
    expires_at: datetime = Field(default_factory=lambda: datetime.now() + timedelta(days=7))
    created_at: datetime = Field(default_factory=datetime.now)

    def is_valid(self) -> bool:
        """检查会话是否有效"""
        return datetime.now() < self.expires_at


# ==================== Request/Response Models ====================

class RegisterRequest(BaseModel):
    """注册请求"""
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    password: str = Field(..., min_length=6)
    nickname: Optional[str] = None
    verification_code: str


class LoginRequest(BaseModel):
    """登录请求"""
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    password: Optional[str] = None  # 密码登录
    verification_code: Optional[str] = None  # 验证码登录


class SendCodeRequest(BaseModel):
    """发送验证码请求"""
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    type: str = Field(..., regex="^(register|login|reset_password)$")


class LoginResponse(BaseModel):
    """登录响应"""
    success: bool
    message: str
    token: Optional[str] = None
    user: Optional[dict] = None


class UserResponse(BaseModel):
    """用户信息响应"""
    id: str
    email: Optional[str] = None
    phone: Optional[str] = None
    nickname: str
    avatar: Optional[str] = None
    is_verified: bool
    created_at: datetime


# ==================== Database ====================

class UserDatabase:
    """简单的用户数据库（基于文件）"""

    def __init__(self, data_dir: str = "data/users"):
        import json
        from pathlib import Path

        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        self.users_file = self.data_dir / "users.json"
        self.sessions_file = self.data_dir / "sessions.json"
        self.codes_file = self.data_dir / "codes.json"

        # 加载数据
        self.users = self._load_json(self.users_file, {})
        self.sessions = self._load_json(self.sessions_file, {})
        self.codes = self._load_json(self.codes_file, {})

    def _load_json(self, path: Path, default):
        """加载 JSON 文件"""
        if path.exists():
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                pass
        return default

    def _save_json(self, path: Path, data):
        """保存 JSON 文件"""
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2, default=str)

    def save(self):
        """保存所有数据"""
        self._save_json(self.users_file, self.users)
        self._save_json(self.sessions_file, self.sessions)
        self._save_json(self.codes_file, self.codes)

    # ==================== User Operations ====================

    def create_user(self, user: User) -> User:
        """创建新用户"""
        self.users[user.id] = user.dict()
        self.save()
        return user

    def get_user_by_email(self, email: str) -> Optional[User]:
        """通过邮箱获取用户"""
        for user_data in self.users.values():
            if user_data.get('email') == email:
                return User(**user_data)
        return None

    def get_user_by_phone(self, phone: str) -> Optional[User]:
        """通过手机号获取用户"""
        for user_data in self.users.values():
            if user_data.get('phone') == phone:
                return User(**user_data)
        return None

    def get_user_by_id(self, user_id: str) -> Optional[User]:
        """通过 ID 获取用户"""
        user_data = self.users.get(user_id)
        if user_data:
            return User(**user_data)
        return None

    def update_user(self, user: User) -> User:
        """更新用户信息"""
        user.updated_at = datetime.now()
        self.users[user.id] = user.dict()
        self.save()
        return user

    # ==================== Verification Code Operations ====================

    def create_verification_code(self, identifier: str, code_type: str, code: str, expires_minutes: int = 5) -> VerificationCode:
        """创建验证码"""
        # 删除该标识符的旧验证码
        self.codes = {
            k: v
            for k, v in self.codes.items()
            if v.get('identifier') != identifier or v.get('type') != code_type
        }

        verification_code = VerificationCode(
            identifier=identifier,
            code=code,
            type=code_type,
            expires_at=datetime.now() + timedelta(minutes=expires_minutes)
        )

        self.codes[verification_code.id] = verification_code.dict()
        self.save()
        return verification_code

    def get_valid_code(self, identifier: str, code: str, code_type: str) -> Optional[VerificationCode]:
        """获取有效的验证码"""
        for code_data in self.codes.values():
            if (code_data.get('identifier') == identifier and
                code_data.get('code') == code and
                code_data.get('type') == code_type):
                vc = VerificationCode(**code_data)
                if vc.is_valid():
                    return vc
        return None

    def mark_code_used(self, code_id: str):
        """标记验证码已使用"""
        if code_id in self.codes:
            self.codes[code_id]['used'] = True
            self.save()

    # ==================== Session Operations ====================

    def create_session(self, user_id: str) -> Session:
        """创建会话"""
        session = Session(user_id=user_id)
        self.sessions[session.session_id] = session.dict()
        self.save()
        return session

    def get_session_by_token(self, token: str) -> Optional[Session]:
        """通过 token 获取会话"""
        for session_data in self.sessions.values():
            if session_data.get('token') == token:
                session = Session(**session_data)
                if session.is_valid():
                    return session
        return None

    def delete_session(self, token: str):
        """删除会话（登出）"""
        self.sessions = {
            k: v
            for k, v in self.sessions.items()
            if v.get('token') != token
        }
        self.save()

    def cleanup_expired(self):
        """清理过期数据"""
        now = datetime.now()

        # 清理过期验证码
        self.codes = {
            k: v
            for k, v in self.codes.items()
            if datetime.fromisoformat(v.get('expires_at', '')) > now
        }

        # 清理过期会话
        self.sessions = {
            k: v
            for k, v in self.sessions.items()
            if datetime.fromisoformat(v.get('expires_at', '')) > now
        }

        self.save()


# 全局数据库实例
db = UserDatabase()
