"""FastAPI 应用入口"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.config import settings
from app.middleware import setup_middleware
from app.database import init_db
from app.exceptions import AppException
from app.common.mixins import Base

# 导入所有模型确保表注册
import app.models  # noqa: F401

# 导入路由
from app.modules.users.router import auth_router, users_router
from app.modules.tenants.router import router as tenant_router
from app.modules.relationships.router import router as relationship_router
from app.modules.inventory.router import router as inventory_router
from app.modules.orders.router import router as order_router
from app.modules.notifications.router import router as notification_router
from app.modules.deals.router import router as deal_router
from app.modules.bom.router import router as bom_router
from app.modules.prices.router import router as price_router
from app.modules.stats.router import router as stats_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期：启动时初始化数据库"""
    await init_db()
    # 初始化权限和角色
    from app.modules.users.service import ensure_permissions_and_roles
    from app.database import async_session_factory
    async with async_session_factory() as session:
        await ensure_permissions_and_roles(session)
        await session.commit()
    print(f"✅ {settings.APP_NAME} v{settings.APP_VERSION} 启动完成")
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="打通上下游供应链的 B2B 五金供应链平台",
    lifespan=lifespan,
)

# 中间件
setup_middleware(app)


# 全局异常处理
@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.status_code, "message": exc.message, "detail": exc.detail},
    )


# 健康检查
@app.get("/health", tags=["系统"])
async def health_check():
    return {"status": "ok", "app": settings.APP_NAME, "version": settings.APP_VERSION}


# 挂载路由
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(tenant_router)
app.include_router(relationship_router)
app.include_router(inventory_router)
app.include_router(order_router)
app.include_router(notification_router)
app.include_router(deal_router)
app.include_router(bom_router)
app.include_router(price_router)
app.include_router(stats_router)


@app.get("/", tags=["系统"])
async def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "redoc": "/redoc",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=settings.DEBUG)
