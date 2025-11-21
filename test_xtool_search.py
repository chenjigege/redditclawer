#!/usr/bin/env python3
"""
测试xtool关键词搜索逻辑
"""

import requests
import json
import time

def test_xtool_search():
    """测试xtool关键词搜索"""
    print("🔍 测试xtool关键词搜索...")
    
    # 测试不同的搜索策略
    test_cases = [
        {
            "name": "在xToolOfficial subreddit中搜索xtool",
            "data": {
                "query": "xtool",
                "search_type": "subreddit",
                "subreddit_names": ["xToolOfficial"],
                "sort": "relevance",
                "time_filter": "all",
                "limit": 10,
                "syntax": "lucene",
                "save_results": False
            }
        },
        {
            "name": "在xToolOfficial subreddit中搜索xTool",
            "data": {
                "query": "xTool",
                "search_type": "subreddit",
                "subreddit_names": ["xToolOfficial"],
                "sort": "relevance",
                "time_filter": "all",
                "limit": 10,
                "syntax": "lucene",
                "save_results": False
            }
        },
        {
            "name": "全站搜索xtool",
            "data": {
                "query": "xtool",
                "search_type": "global",
                "subreddit_names": [],
                "sort": "relevance",
                "time_filter": "all",
                "limit": 5,
                "syntax": "lucene",
                "save_results": False
            }
        },
        {
            "name": "在xToolOfficial subreddit中搜索激光切割",
            "data": {
                "query": "激光切割",
                "search_type": "subreddit",
                "subreddit_names": ["xToolOfficial"],
                "sort": "relevance",
                "time_filter": "all",
                "limit": 10,
                "syntax": "lucene",
                "save_results": False
            }
        },
        {
            "name": "在xToolOfficial subreddit中搜索laser",
            "data": {
                "query": "laser",
                "search_type": "subreddit",
                "subreddit_names": ["xToolOfficial"],
                "sort": "relevance",
                "time_filter": "all",
                "limit": 10,
                "syntax": "lucene",
                "save_results": False
            }
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n📋 测试 {i}: {test_case['name']}")
        print(f"   搜索词: '{test_case['data']['query']}'")
        print(f"   搜索类型: {test_case['data']['search_type']}")
        if test_case['data']['subreddit_names']:
            print(f"   Subreddit: {', '.join(test_case['data']['subreddit_names'])}")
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
                        title = post.get('title', '无标题')[:60]
                        author = post.get('author', 'unknown')
                        score = post.get('score', 0)
                        print(f"      {j+1}. {title}... (作者: {author}, 分数: {score})")
                        
                    if posts_found == 0:
                        print(f"   ⚠️  没有找到结果，可能的原因:")
                        print(f"      - Reddit API限制")
                        print(f"      - 搜索词不匹配")
                        print(f"      - Subreddit不存在或为空")
                        print(f"      - 时间过滤器太严格")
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
    
    print("\n" + "=" * 60)
    print("📊 xtool搜索测试完成")

def test_subreddit_existence():
    """测试subreddit是否存在"""
    print("\n🔍 测试xToolOfficial subreddit是否存在...")
    
    try:
        # 测试获取subreddit信息
        response = requests.get('http://localhost:5002/api/subreddits', timeout=30)
        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                subreddits = result.get('subreddits', [])
                print(f"✅ 成功获取 {len(subreddits)} 个subreddit")
                
                # 查找xToolOfficial
                xtool_subreddit = None
                for subreddit in subreddits:
                    if subreddit.get('name', '').lower() == 'xtoolofficial':
                        xtool_subreddit = subreddit
                        break
                
                if xtool_subreddit:
                    print(f"✅ 找到xToolOfficial subreddit:")
                    print(f"   名称: {xtool_subreddit.get('name')}")
                    print(f"   标题: {xtool_subreddit.get('title', 'N/A')}")
                    print(f"   订阅者: {xtool_subreddit.get('subscribers', 'N/A')}")
                else:
                    print(f"❌ 未找到xToolOfficial subreddit")
                    print(f"   可用的subreddit: {[s.get('name') for s in subreddits[:5]]}")
            else:
                print(f"❌ 获取subreddit列表失败: {result.get('error')}")
        else:
            print(f"❌ HTTP错误: {response.status_code}")
    except Exception as e:
        print(f"❌ 测试subreddit存在性失败: {e}")

if __name__ == "__main__":
    print("🚀 开始测试xtool关键词搜索逻辑...")
    print("=" * 60)
    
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
    
    # 测试subreddit存在性
    test_subreddit_existence()
    
    # 测试xtool搜索
    test_xtool_search()






