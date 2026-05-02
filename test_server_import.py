# -*- coding: utf-8 -*-
"""
测试 Web 服务器导入和基本功能
"""
import sys
from pathlib import Path
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "web"))

print("=" * 60)
print("Testing Web server imports...")
print("=" * 60)

# 1. 测试 FastAPI 核心依赖
try:
    from fastapi import FastAPI
    print("[OK] FastAPI imported successfully")
except ImportError as e:
    print(f"[ERROR] FastAPI import failed: {e}")
    sys.exit(1)

# 2. 测试 uvicorn
try:
    import uvicorn
    print("[OK] uvicorn imported successfully")
except ImportError as e:
    print(f"[ERROR] uvicorn import failed: {e}")
    sys.exit(1)

# 3. 测试项目模块
print("\nTesting project modules...")

modules_to_test = [
    ("web.config", "settings"),
    ("web.tasks", "task_manager"),
    ("web.websocket_manager", "ws_manager"),
]

for module_name, _ in modules_to_test:
    try:
        __import__(module_name)
        print(f"[OK] {module_name} imported")
    except Exception as e:
        print(f"[ERROR] {module_name} import failed: {e}")
        import traceback
        traceback.print_exc()

# 4. 测试 processor (可能需要更多依赖)
print("\nTesting processor module (may be slow)...")
try:
    from web import processor
    print("[OK] processor imported")
except Exception as e:
    print(f"[WARNING] processor import issue: {e}")

# 5. 测试创建 app
print("\nTesting FastAPI app creation...")
try:
    from web.server import app
    print(f"[OK] FastAPI app created: {app.title} v{app.version}")
    
    # 打印路由
    print("\nRegistered routes:")
    for route in app.routes:
        if hasattr(route, "methods") and hasattr(route, "path"):
            methods = list(route.methods) if route.methods else ['*']
            print(f"  {methods} {route.path}")
            
except Exception as e:
    print(f"[ERROR] App creation failed: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("Import test completed!")
print("=" * 60)
