#!/usr/bin/env python3
"""
测试后端Reddit搜索API
"""

import requests
import json
import time

def test_backend_search_api():
    """测试后端搜索API"""
    print("🔍 测试后端Reddit搜索API...")
    
    # 测试数据
    test_cases = [
        {
            "name": "简单搜索测试",
            "data": {
                "query": "test",
                "search_type": "subreddit",
                "subreddit_names": ["test"],
                "sort": "relevance",
                "time_filter": "all",
                "limit": 5,
                "syntax": "lucene",
                "save_results": False
            }
        },
        {
            "name": "全站搜索测试",
            "data": {
                "query": "python",
                "search_type": "global",
                "subreddit_names": [],
                "sort": "relevance",
                "time_filter": "week",
                "limit": 3,
                "syntax": "lucene",
                "save_results": False
            }
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n📋 测试 {i}: {test_case['name']}")
        print(f"   搜索词: '{test_case['data']['query']}'")
        print(f"   搜索类型: {test_case['data']['search_type']}")
        print(f"   限制数量: {test_case['data']['limit']}")
        
        try:
            # 发送搜索请求
            start_time = time.time()
            response = requests.post(
                'http://localhost:5002/api/search/posts',
                json=test_case['data'],
                timeout=120  # 2分钟超时
            )
            end_time = time.time()
            
            duration = end_time - start_time
            print(f"   响应时间: {duration:.2f} 秒")
            print(f"   状态码: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                if result.get('success'):
                    posts_found = result.get('posts_found', 0)
                    print(f"   ✅ 搜索成功！找到 {posts_found} 个结果")
                    
                    # 显示前几个结果
                    posts = result.get('posts', [])
                    for j, post in enumerate(posts[:3]):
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
                    print(f"   响应内容: {response.text[:200]}...")
                    
        except requests.exceptions.Timeout:
            print(f"   ⏰ 请求超时 (超过120秒)")
        except requests.exceptions.ConnectionError:
            print(f"   🔌 连接错误: 无法连接到后端API")
        except Exception as e:
            print(f"   ❌ 请求失败: {e}")
    
    print("\n" + "=" * 50)
    print("📊 后端API测试完成")

if __name__ == "__main__":
    print("🚀 开始测试后端Reddit搜索API...")
    print("=" * 50)
    
    # 首先测试健康检查
    try:
        health_response = requests.get('http://localhost:5002/api/health', timeout=10)
        if health_response.status_code == 200:
            print("✅ 后端服务健康检查通过")
        else:
            print(f"❌ 后端服务健康检查失败: {health_response.status_code}")
            exit(1)
    except Exception as e:
        print(f"❌ 无法连接到后端服务: {e}")
        exit(1)
    
    # 测试搜索API
    test_backend_search_api()

