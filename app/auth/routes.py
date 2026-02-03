"""
认证 API 路由
"""
from fastapi import HTTPException, Cookie, Response
from typing import Optional

from app.auth.models import LoginRequest, LoginResponse, UserResponse
from app.auth.service import AuthService, auth_service
from app.logger import logger


# ==================== 公开 API ====================

async def api_send_code(request_data: dict) -> dict:
    """发送验证码"""
    from app.auth.models import SendCodeRequest

    try:
        request = SendCodeRequest(**request_data)
        success, message = auth_service.send_verification_code(request)

        return {"success": success, "message": message}

    except Exception as e:
        logger.error(f"发送验证码失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def api_register(request_data: dict) -> dict:
    """用户注册"""
    from app.auth.models import RegisterRequest

    try:
        request = RegisterRequest(**request_data)
        success, message, user = auth_service.register(request)

        if not success:
            raise HTTPException(status_code=400, detail=message)

        # 创建会话
        _, _, session, _ = auth_service.login(LoginRequest(
            email=request.email,
            phone=request.phone,
            password=request.password
        ))

        return {
            "success": True,
            "message": message,
            "token": session.token,
            "user": UserResponse(**user.dict()).dict()
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"注册失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def api_login(request_data: dict, response: Response) -> dict:
    """用户登录"""
    from app.auth.models import LoginRequest

    try:
        request = LoginRequest(**request_data)
        success, message, session, user = auth_service.login(request)

        if not success:
            raise HTTPException(status_code=401, detail=message)

        # 设置 cookie
        response.set_cookie(
            key="auth_token",
            value=session.token,
            httponly=True,
            secure=False,  # 生产环境应该是 True
            samesite="lax",
            max_age=7 * 24 * 60 * 60  # 7天
        )

        return {
            "success": True,
            "message": message,
            "token": session.token,
            "user": UserResponse(**user.dict()).dict()
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"登录失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def api_logout(request_data: dict, response: Response) -> dict:
    """用户登出"""
    try:
        # 从 cookie 中获取 token
        # 注意：这里需要从请求中读取 cookie，在实际实现中需要调整
        token = request_data.get('token')

        if not token:
            raise HTTPException(status_code=401, detail="未登录")

        success = auth_service.logout(token)

        # 清除 cookie
        response.delete_cookie("auth_token")

        return {"success": success, "message": "已登出"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"登出失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def api_get_current_user(token: str) -> dict:
    """获取当前用户信息"""
    try:
        user = auth_service.verify_token(token)

        if not user:
            raise HTTPException(status_code=401, detail="无效的令牌")

        return {
            "success": True,
            "user": UserResponse(**user.dict()).dict()
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取用户信息失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 需要认证的 API ====================

async def api_update_profile(request_data: dict, token: str) -> dict:
    """更新用户资料"""
    try:
        user = auth_service.verify_token(token)

        if not user:
            raise HTTPException(status_code=401, detail="未登录")

        # 更新用户信息
        if 'nickname' in request_data:
            user.nickname = request_data['nickname']

        if 'avatar' in request_data:
            user.avatar = request_data['avatar']

        auth_service.db.update_user(user)

        return {
            "success": True,
            "message": "更新成功",
            "user": UserResponse(**user.dict()).dict()
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新用户资料失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def api_change_password(request_data: dict, token: str) -> dict:
    """修改密码"""
    try:
        user = auth_service.verify_token(token)

        if not user:
            raise HTTPException(status_code=401, detail="未登录")

        old_password = request_data.get('old_password')
        new_password = request_data.get('new_password')

        if not old_password or not new_password:
            raise HTTPException(status_code=400, detail="请提供旧密码和新密码")

        if len(new_password) < 6:
            raise HTTPException(status_code=400, detail="新密码长度至少为6位")

        # 验证旧密码
        if user.password_hash != auth_service._hash_password(old_password):
            raise HTTPException(status_code=400, detail="旧密码错误")

        # 更新密码
        user.password_hash = auth_service._hash_password(new_password)
        auth_service.db.update_user(user)

        return {"success": True, "message": "密码修改成功"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"修改密码失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))
