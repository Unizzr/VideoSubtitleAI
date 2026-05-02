# -*- coding: utf-8 -*-
"""
简化版启动脚本 - 不使用热重载
避免 Windows 上的 reload 问题
"""
import uvicorn
import sys
from pathlib import Path

web_dir = Path(__file__).parent
sys.path.insert(0, str(web_dir))


def main():
    print("=" * 60)
    print("  VideoSubtitleAI Web Server")
    print("=" * 60)
    print()
    print("  Starting server...")
    print("  URL: http://localhost:8000")
    print("  API Docs: http://localhost:8000/docs")
    print()
    print("  Press CTRL+C to stop")
    print("=" * 60)
    print()
    
    uvicorn.run(
        "web.server:app",
        host="127.0.0.1",  # 使用 localhost 而不是 0.0.0.0
        port=8000,
        reload=False,  # 不使用热重载
        log_level="info"
    )


if __name__ == "__main__":
    main()
