#!/usr/bin/env python3
"""
测试前端搜索参数传递
"""

import requests
import json

def test_frontend_search_params():
    """测试前端搜索参数"""
    print("🔍 测试前端搜索参数传递...")
    
    # 模拟前端发送的搜索请求（全站搜索）
    test_data = {
        "query": "eufymake",
        "search_type": "global",
        "subreddit_names": [],  # 全站搜索时为空数组
        "sort": "relevance",
        "time_filter": "all",
        "limit": 50,
        "syntax": "cloudsearch",
        "save_results": False
    }
    
    print(f"发送的搜索参数: {json.dumps(test_data, indent=2)}")
    
    try:
        response = requests.post(
            'http://localhost:5002/api/search/posts',
            json=test_data,
            timeout=60
        )
        
        print(f"状态码: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"响应: {json.dumps(result, indent=2, ensure_ascii=False)}")
        else:
            print(f"错误响应: {response.text}")
            
    except Exception as e:
        print(f"请求失败: {e}")

def test_different_search_types():
    """测试不同的搜索类型"""
    print("\n🔍 测试不同搜索类型...")
    
    test_cases = [
        {
            "name": "全站搜索 - eufymake",
            "data": {
                "query": "eufymake",
                "search_type": "global",
                "subreddit_names": [],
                "sort": "relevance",
                "time_filter": "all",
                "limit": 10,
                "syntax": "cloudsearch",
                "save_results": False
            }
        },
        {
            "name": "单个subreddit搜索 - eufymake",
            "data": {
                "query": "eufymake",
                "search_type": "subreddit",
                "subreddit_names": ["eufyMakeOfficial"],
                "sort": "relevance",
                "time_filter": "all",
                "limit": 10,
                "syntax": "cloudsearch",
                "save_results": False
            }
        },
        {
            "name": "多subreddit搜索 - eufymake",
            "data": {
                "query": "eufymake",
                "search_type": "multiple",
                "subreddit_names": ["eufyMakeOfficial", "laser"],
                "sort": "relevance",
                "time_filter": "all",
                "limit": 10,
                "syntax": "cloudsearch",
                "save_results": False
            }
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n📋 测试 {i}: {test_case['name']}")
        print(f"   搜索词: '{test_case['data']['query']}'")
        print(f"   搜索类型: {test_case['data']['search_type']}")
        print(f"   Subreddit: {test_case['data']['subreddit_names']}")
        
        try:
            response = requests.post(
                'http://localhost:5002/api/search/posts',
                json=test_case['data'],
                timeout=60
            )
            
            print(f"   状态码: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                if result.get('success'):
                    posts_found = result.get('posts_found', 0)
                    print(f"   ✅ 搜索成功！找到 {posts_found} 个结果")
                    
                    # 显示前几个结果
                    posts = result.get('posts', [])
                    for j, post in enumerate(posts[:2]):
                        title = post.get('title', '无标题')[:50]
                        print(f"      {j+1}. {title}...")
                else:
                    print(f"   ❌ 搜索失败: {result.get('error', '未知错误')}")
            else:
                print(f"   ❌ HTTP错误: {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   错误信息: {error_data.get('error', '未知错误')}")
                except:
                    print(f"   响应内容: {response.text[:100]}...")
                    
        except Exception as e:
            print(f"   ❌ 请求失败: {e}")

if __name__ == "__main__":
    print("🚀 开始测试前端搜索参数...")
    print("=" * 60)
    
    # 测试前端搜索参数
    test_frontend_search_params()
    
    # 测试不同搜索类型
    test_different_search_types()






