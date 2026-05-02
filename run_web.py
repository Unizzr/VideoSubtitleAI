"""
VideoSubtitleAI Web 版启动脚本
一键启动 Web 界面
"""
import uvicorn
import sys
from pathlib import Path

web_dir = Path(__file__).parent
sys.path.insert(0, str(web_dir.parent))


def main():
    print("=" * 60)
    print("  VideoSubtitleAI Web 版启动中...")
    print("=" * 60)
    print()
    print("  请确保已安装所有依赖:")
    print("    pip install fastapi uvicorn jinja2 python-multipart")
    print()
    print("  访问地址: http://localhost:8000")
    print("=" * 60)
    print()
    
    uvicorn.run(
        "web.server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )


if __name__ == "__main__":
    main()
