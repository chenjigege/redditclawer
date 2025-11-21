#!/usr/bin/env python3
"""
简化的xtool搜索测试
"""

import requests
import json

def test_simple_search():
    """测试简单的搜索请求"""
    print("🔍 测试简单搜索请求...")
    
    # 最简单的搜索测试
    test_data = {
        "query": "xtool",
        "search_type": "subreddit",
        "subreddit_names": ["xToolOfficial"],
        "sort": "relevance",
        "time_filter": "all",
        "limit": 5,
        "syntax": "lucene",
        "save_results": False
    }
    
    print(f"搜索参数: {json.dumps(test_data, indent=2)}")
    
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

def test_subreddit_list():
    """测试获取subreddit列表"""
    print("\n🔍 测试获取subreddit列表...")
    
    try:
        response = requests.get('http://localhost:5002/api/subreddits', timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            print(f"Subreddit列表: {json.dumps(result, indent=2, ensure_ascii=False)}")
        else:
            print(f"获取失败: {response.text}")
            
    except Exception as e:
        print(f"请求失败: {e}")

if __name__ == "__main__":
    print("🚀 开始简化测试...")
    
    # 测试subreddit列表
    test_subreddit_list()
    
    # 测试简单搜索
    test_simple_search()






