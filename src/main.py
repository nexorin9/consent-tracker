"""FastAPI 主入口 - 知情同意书流转追踪系统"""
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import os

from .api.routes import router as consents_router

# 创建 FastAPI 应用
app = FastAPI(
    title="知情同意书流转追踪系统",
    description="用 OCR + 状态机追踪纸质知情同意书流转节点，减少漏签风险",
    version="1.0.0"
)

# 配置 CORS middleware：允许前端跨域访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应限制为具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载 /static 静态文件目录
static_dir = os.path.join(os.path.dirname(__file__), "..", "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

# 注册路由
app.include_router(consents_router)


@app.get("/api/health")
def health_check():
    """健康检查端点"""
    return {
        "status": "ok",
        "service": "consent-tracker",
        "version": "1.0.0"
    }


if __name__ == "__main__":
    import uvicorn
    # 配置 uvicorn 启动参数
    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )