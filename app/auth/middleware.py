"""
认证中间件 - 用于保护需要登录的页面
"""
from fastapi import Request, Response, redirect_status
from fastapi.responses import RedirectResponse
from app.auth.service import auth_service
from app.logger import logger


# 完全匹配的公开路径
EXACT_PUBLIC_PATHS = {
    "/",
    "/login",
}

# 前缀匹配的公开路径
PREFIX_PUBLIC_PATHS = {
    "/static",
    "/workspace",
    "/api/auth",
}


async def auth_middleware(request: Request, call_next):
    """认证中间件"""
    path = request.url.path
    logger.debug(f"[AUTH] Checking path: {path}")

    # 1. 检查完全匹配的公开路径
    if path in EXACT_PUBLIC_PATHS:
        logger.debug(f"[AUTH] Public path (exact): {path}")
        return await call_next(request)

    # 2. 检查前缀匹配的公开路径
    if any(path.startswith(prefix) for prefix in PREFIX_PUBLIC_PATHS):
        logger.debug(f"[AUTH] Public path (prefix): {path}")
        return await call_next(request)

    # 3. 需要认证的路径
    # 检查是否是 API 请求
    if path.startswith("/api/"):
        # API 请求：检查 Authorization header
        token = request.headers.get("Authorization", "").replace("Bearer ", "")

        if not token:
            logger.debug(f"[AUTH] API request without token: {path}")
            # 返回 401 未授权
            from fastapi.responses import JSONResponse
            return JSONResponse(
                status_code=401,
                content={"success": False, "message": "未登录"}
            )

        # 验证 token
        user = auth_service.verify_token(token)
        if not user:
            logger.debug(f"[AUTH] API request with invalid token: {path}")
            return JSONResponse(
                status_code=401,
                content={"success": False, "message": "Token 无效或已过期"}
            )

        # 将用户信息添加到 request state
        request.state.user = user
        logger.debug(f"[AUTH] API request authenticated: {path}")

    else:
        # 页面请求：检查 cookie 中的 token
        token = request.cookies.get("auth_token")

        if not token:
            logger.debug(f"[AUTH] Page request without token, redirecting: {path}")
            # 重定向到登录页面
            return RedirectResponse(url="/login", status_code=302)

        # 验证 token
        user = auth_service.verify_token(token)
        if not user:
            logger.debug(f"[AUTH] Page request with invalid token, redirecting: {path}")
            # Token 无效，重定向到登录页面
            return RedirectResponse(url="/login", status_code=302)

        # 将用户信息添加到 request state
        request.state.user = user
        logger.debug(f"[AUTH] Page request authenticated: {path}")

    # 继续处理请求
    return await call_next(request)
