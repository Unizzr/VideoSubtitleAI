# -*- coding: utf-8 -*-
"""
测试 Web API 接口
"""
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import httpx
import json

BASE_URL = "http://127.0.0.1:8000"

def test_api_config():
    """测试配置接口"""
    print("Testing GET /api/config...")
    try:
        response = httpx.get(f"{BASE_URL}/api/config", timeout=10.0)
        print(f"  Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"  Models: {data.get('models', [])}")
            print(f"  Languages: {data.get('languages', [])[:5]}...")
            print(f"  Max file size: {data.get('max_file_size_mb', 0)} MB")
            return True
    except Exception as e:
        print(f"  Error: {e}")
    return False

def test_api_tasks():
    """测试任务列表接口"""
    print("\nTesting GET /api/tasks...")
    try:
        response = httpx.get(f"{BASE_URL}/api/tasks", timeout=10.0)
        print(f"  Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"  Total tasks: {data.get('total', 0)}")
            return True
    except Exception as e:
        print(f"  Error: {e}")
    return False

def test_root_page():
    """测试主页"""
    print("\nTesting GET / (home page)...")
    try:
        response = httpx.get(f"{BASE_URL}/", timeout=10.0)
        print(f"  Status: {response.status_code}")
        if response.status_code == 200:
            content = response.text[:200]  # 只显示前200字符
            print(f"  Content preview (first 200 chars):")
            print(f"  {content}")
            return True
    except Exception as e:
        print(f"  Error: {e}")
    return False

def test_upload_invalid():
    """测试上传无效文件"""
    print("\nTesting POST /api/upload with invalid file...")
    try:
        files = {"file": ("test.txt", b"This is not a valid media file", "text/plain")}
        response = httpx.post(f"{BASE_URL}/api/upload", files=files, timeout=10.0)
        print(f"  Status: {response.status_code}")
        if response.status_code == 400:
            print(f"  Expected: Invalid file format rejected")
            return True
    except Exception as e:
        print(f"  Error: {e}")
    return False

def main():
    print("=" * 60)
    print("API Integration Test")
    print(f"Target: {BASE_URL}")
    print("=" * 60)
    
    results = []
    
    # 1. 测试配置接口
    results.append(("/api/config", test_api_config()))
    
    # 2. 测试任务列表
    results.append(("/api/tasks", test_api_tasks()))
    
    # 3. 测试主页
    results.append(("/", test_root_page()))
    
    # 4. 测试无效文件上传
    results.append(("/api/upload (invalid)", test_upload_invalid()))
    
    # 总结
    print("\n" + "=" * 60)
    print("Test Summary:")
    print("=" * 60)
    
    passed = 0
    failed = 0
    for endpoint, result in results:
        status = "PASS" if result else "FAIL"
        if result:
            passed += 1
        else:
            failed += 1
        print(f"  [{status}] {endpoint}")
    
    print(f"\n  Total: {len(results)} | Passed: {passed} | Failed: {failed}")
    
    if failed == 0:
        print("\n  All tests passed! Server is running correctly.")
    else:
        print(f"\n  {failed} test(s) failed.")
    
    print("=" * 60)

if __name__ == "__main__":
    main()
