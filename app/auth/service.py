"""
认证服务 - 处理登录、注册、验证码等
"""
import random
import re
from datetime import datetime
from typing import Optional, Tuple
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from app.auth.models import (
    User, VerificationCode, Session, UserDatabase,
    RegisterRequest, LoginRequest, SendCodeRequest, LoginResponse
)
from app.logger import logger


class AuthService:
    """认证服务"""

    def __init__(self):
        self.db = UserDatabase()

    def _hash_password(self, password: str) -> str:
        """哈希密码"""
        import hashlib
        return hashlib.sha256(password.encode()).hexdigest()

    def _validate_email(self, email: str) -> bool:
        """验证邮箱格式"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None

    def _validate_phone(self, phone: str) -> bool:
        """验证手机号格式（中国大陆）"""
        pattern = r'^1[3-9]\d{9}$'
        return re.match(pattern, phone) is not None

    def _generate_code(self, length: int = 6) -> str:
        """生成验证码"""
        return ''.join(random.choices('0123456789', k=length))

    def _send_email_code(self, email: str, code: str, code_type: str) -> bool:
        """
        发送邮箱验证码
        注意：这是演示实现，生产环境需要配置真实的 SMTP 服务器
        """
        try:
            # 这里应该配置真实的 SMTP 服务器
            # smtp_server = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
            # smtp_port = int(os.getenv('SMTP_PORT', 587))
            # smtp_user = os.getenv('SMTP_USER')
            # smtp_password = os.getenv('SMTP_PASSWORD')

            # 演示：记录到日志
            logger.info(f"[EMAIL] 验证码发送到 {email}: {code} (类型: {code_type})")

            # 实际生产环境应该发送真实邮件
            # msg = MIMEMultipart()
            # msg['From'] = smtp_user
            # msg['To'] = email
            # msg['Subject'] = '验证码'
            # msg.attach(MIMEText(f'您的验证码是: {code}', 'plain'))

            # with smtplib.SMTP(smtp_server, smtp_port) as server:
            #     server.starttls()
            #     server.login(smtp_user, smtp_password)
            #     server.send_message(msg)

            return True
        except Exception as e:
            logger.error(f"发送邮件失败: {e}")
            return False

    def _send_sms_code(self, phone: str, code: str, code_type: str) -> bool:
        """
        发送短信验证码
        注意：这是演示实现，生产环境需要接入短信服务商
        """
        try:
            # 这里应该接入真实的短信服务商 API
            # 例如：阿里云短信、腾讯云短信等

            # 演示：记录到日志
            logger.info(f"[SMS] 验证码发送到 {phone}: {code} (类型: {code_type})")
            logger.warning(f"[SMS] 短信服务未配置，验证码已记录到日志: {code}")

            # 实际生产环境示例（阿里云）：
            # from aliyunsdkcore.client import AcsClient
            # from aliyunsdkcore.request import CommonRequest

            # client = AcsClient('your-access-key', 'your-secret-key', 'cn-hangzhou')
            # request = CommonRequest()
            # request.set_method('POST')
            # request.set_domain('dysmsapi.aliyuncs.com')
            # request.set_version('2017-05-25')
            # request.set_action('SendSms')
            # request.add_query_param('PhoneNumbers', phone)
            # request.add_query_param('SignName', '你的签名')
            # request.add_query_param('TemplateCode', '你的模板CODE')
            # request.add_query_param('TemplateParam', f'{{"code":"{code}"}}')

            # response = client.do_action_with_exception(request)

            return True
        except Exception as e:
            logger.error(f"发送短信失败: {e}")
            return False

    def send_verification_code(self, request: SendCodeRequest) -> Tuple[bool, str]:
        """
        发送验证码
        返回: (成功, 消息)
        """
        # 验证输入
        has_email = request.email is not None
        has_phone = request.phone is not None

        if not (has_email or has_phone):
            return False, "请提供邮箱或手机号"

        if has_email and not self._validate_email(request.email):
            return False, "邮箱格式不正确"

        if has_phone and not self._validate_phone(request.phone):
            return False, "手机号格式不正确"

        # 检查是否已存在（登录时需要检查，注册时不应该存在）
        identifier = request.email or request.phone

        if request.type == 'register':
            # 注册：检查用户是否已存在
            if request.email and self.db.get_user_by_email(request.email):
                return False, "该邮箱已被注册"
            if request.phone and self.db.get_user_by_phone(request.phone):
                return False, "该手机号已被注册"
        elif request.type == 'login':
            # 登录：检查用户是否存在
            user = None
            if request.email:
                user = self.db.get_user_by_email(request.email)
            elif request.phone:
                user = self.db.get_user_by_phone(request.phone)

            if not user:
                return False, "用户不存在"

        # 生成验证码
        code = self._generate_code()

        # 创建验证码记录
        self.db.create_verification_code(
            identifier=identifier,
            code_type=request.type,
            code=code,
            expires_minutes=5
        )

        # 发送验证码
        success = False
        if request.email:
            success = self._send_email_code(request.email, code, request.type)
        elif request.phone:
            success = self._send_sms_code(request.phone, code, request.type)

        if success:
            return True, "验证码已发送"
        else:
            return False, "验证码发送失败，请稍后重试"

    def register(self, request: RegisterRequest) -> Tuple[bool, str, Optional[User]]:
        """
        用户注册
        返回: (成功, 消息, 用户对象)
        """
        # 验证输入
        has_email = request.email is not None
        has_phone = request.phone is not None

        if not (has_email or has_phone):
            return False, "请提供邮箱或手机号", None

        if has_email and not self._validate_email(request.email):
            return False, "邮箱格式不正确", None

        if has_phone and not self._validate_phone(request.phone):
            return False, "手机号格式不正确", None

        # 检查密码
        if len(request.password) < 6:
            return False, "密码长度至少为6位", None

        # 检查是否已存在
        if request.email and self.db.get_user_by_email(request.email):
            return False, "该邮箱已被注册", None

        if request.phone and self.db.get_user_by_phone(request.phone):
            return False, "该手机号已被注册", None

        # 验证验证码
        identifier = request.email or request.phone
        code_record = self.db.get_valid_code(identifier, request.verification_code, 'register')

        if not code_record:
            return False, "验证码错误或已过期", None

        # 创建用户
        user = User(
            email=request.email,
            phone=request.phone,
            password_hash=self._hash_password(request.password),
            nickname=request.nickname or (request.email or request.phone).split('@')[0],
            is_verified=True
        )

        # 标记验证码已使用
        self.db.mark_code_used(code_record.id)

        # 保存用户
        self.db.create_user(user)

        logger.info(f"新用户注册: {user.email or user.phone}")
        return True, "注册成功", user

    def login(self, request: LoginRequest) -> Tuple[bool, str, Optional[Session], Optional[User]]:
        """
        用户登录
        支持密码登录和验证码登录
        返回: (成功, 消息, 会话对象, 用户对象)
        """
        # 验证输入
        has_email = request.email is not None
        has_phone = request.phone is not None

        if not (has_email or has_phone):
            return False, "请提供邮箱或手机号", None, None

        # 查找用户
        user = None
        if request.email:
            user = self.db.get_user_by_email(request.email)
        elif request.phone:
            user = self.db.get_user_by_phone(request.phone)

        if not user:
            return False, "用户不存在", None, None

        # 验证方式1：密码登录
        if request.password:
            if user.password_hash != self._hash_password(request.password):
                return False, "密码错误", None, None

        # 验证方式2：验证码登录
        elif request.verification_code:
            identifier = request.email or request.phone
            code_record = self.db.get_valid_code(identifier, request.verification_code, 'login')

            if not code_record:
                return False, "验证码错误或已过期", None, None

            # 标记验证码已使用
            self.db.mark_code_used(code_record.id)

        else:
            return False, "请提供密码或验证码", None, None

        # 创建会话
        session = self.db.create_session(user.id)

        # 更新最后登录时间
        user.last_login = datetime.now()
        self.db.update_user(user)

        logger.info(f"用户登录: {user.email or user.phone}")
        return True, "登录成功", session, user

    def verify_token(self, token: str) -> Optional[User]:
        """验证 token 并返回用户"""
        session = self.db.get_session_by_token(token)

        if not session:
            return None

        user = self.db.get_user_by_id(session.user_id)
        return user

    def logout(self, token: str) -> bool:
        """登出"""
        try:
            self.db.delete_session(token)
            return True
        except:
            return False


# 全局认证服务实例
auth_service = AuthService()
