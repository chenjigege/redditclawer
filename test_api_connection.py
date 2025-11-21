#!/usr/bin/env python3
"""
测试前端API连接
"""

import requests
import json

def test_api_connection():
    """测试API连接"""
    print("🔍 测试API连接...")
    
    # 测试健康检查
    try:
        response = requests.get('http://localhost:5002/api/health', timeout=10)
        print(f"健康检查: {response.status_code}")
        if response.status_code == 200:
            print("✅ 后端服务正常")
        else:
            print("❌ 后端服务异常")
            return False
    except Exception as e:
        print(f"❌ 健康检查失败: {e}")
        return False
    
    # 测试配置API
    try:
        response = requests.get('http://localhost:5002/api/config', timeout=10)
        print(f"配置API: {response.status_code}")
        if response.status_code == 200:
            config = response.json()
            print(f"✅ 配置API正常: {config.get('environment', 'unknown')}")
        else:
            print("❌ 配置API异常")
    except Exception as e:
        print(f"❌ 配置API失败: {e}")
    
    # 测试端口配置API
    try:
        response = requests.get('http://localhost:5002/api/config/ports', timeout=10)
        print(f"端口配置API: {response.status_code}")
        if response.status_code == 200:
            ports = response.json()
            print(f"✅ 端口配置: {ports}")
        else:
            print("❌ 端口配置API异常")
    except Exception as e:
        print(f"❌ 端口配置API失败: {e}")
    
    return True

def test_simple_search():
    """测试简单搜索"""
    print("\n🔍 测试简单搜索...")
    
    # 最简单的搜索测试
    test_data = {
        "query": "test",
        "search_type": "subreddit",
        "subreddit_names": ["test"],
        "sort": "relevance",
        "time_filter": "all",
        "limit": 1,
        "syntax": "cloudsearch",
        "save_results": False
    }
    
    try:
        print("发送搜索请求...")
        response = requests.post(
            'http://localhost:5002/api/search/posts',
            json=test_data,
            timeout=30
        )
        
        print(f"搜索响应: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ 搜索成功: {result.get('success', False)}")
            print(f"结果数量: {result.get('posts_found', 0)}")
        else:
            print(f"❌ 搜索失败: {response.text}")
            
    except Exception as e:
        print(f"❌ 搜索请求失败: {e}")

if __name__ == "__main__":
    print("🚀 开始测试API连接...")
    print("=" * 50)
    
    # 测试API连接
    if test_api_connection():
        # 测试简单搜索
        test_simple_search()
    
    print("\n" + "=" * 50)
    print("📊 测试完成")






