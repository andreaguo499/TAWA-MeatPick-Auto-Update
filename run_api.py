#!/usr/bin/env python3
"""
API服务启动脚本
"""
import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

if __name__ == "__main__":
    import uvicorn
    from api.main import app
    
    # 默认使用mock模式，可通过环境变量切换
    os.environ.setdefault("API_MODE", "database")
    
    print(f"Starting API server in {os.getenv('API_MODE', 'mock')} mode...")
    print("Frontend URL: http://localhost:3000")
    print("API URL: http://localhost:8000")
    print("API Docs: http://localhost:8000/docs")
    
    uvicorn.run(
        "api.main:app",
        host="0.0.0.0", 
        port=8000,
        reload=True,
        log_level="info"
    ) 