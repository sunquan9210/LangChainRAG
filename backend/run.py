# -*- coding: utf-8 -*-
"""启动脚本：uvicorn 启动后端服务。

用法：
    python run.py           # 开发模式，自动热重载
"""
import uvicorn

from app.core.config import settings

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=settings.port,
        reload=settings.environment == "development",
        log_level="info",
    )
