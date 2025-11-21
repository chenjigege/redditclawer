#!/usr/bin/env python3
"""
测试Reddit API搜索语法和参数
"""

import requests
import json
import time

def test_search_syntax():
    """测试不同的搜索语法"""
    print("🔍 测试Reddit API搜索语法...")
    
    # 测试不同的搜索策略
    test_cases = [
        {
            "name": "基础搜索 - xtool",
            "data": {
                "query": "xtool",
                "search_type": "subreddit",
                "subreddit_names": ["xToolOfficial"],
                "sort": "relevance",
                "time_filter": "all",
                "limit": 5,
                "syntax": "lucene",
                "save_results": False
            }
        },
        {
            "name": "CloudSearch语法 - xtool",
            "data": {
                "query": "xtool",
                "search_type": "subreddit",
                "subreddit_names": ["xToolOfficial"],
                "sort": "relevance",
                "time_filter": "all",
                "limit": 5,
                "syntax": "cloudsearch",
                "save_results": False
            }
        },
        {
            "name": "按时间排序 - xtool",
            "data": {
                "query": "xtool",
                "search_type": "subreddit",
                "subreddit_names": ["xToolOfficial"],
                "sort": "new",
                "time_filter": "all",
                "limit": 5,
                "syntax": "lucene",
                "save_results": False
            }
        },
        {
            "name": "按热度排序 - xtool",
            "data": {
                "query": "xtool",
                "search_type": "subreddit",
                "subreddit_names": ["xToolOfficial"],
                "sort": "hot",
                "time_filter": "all",
                "limit": 5,
                "syntax": "lucene",
                "save_results": False
            }
        },
        {
            "name": "限制时间范围 - xtool",
            "data": {
                "query": "xtool",
                "search_type": "subreddit",
                "subreddit_names": ["xToolOfficial"],
                "sort": "relevance",
                "time_filter": "year",
                "limit": 5,
                "syntax": "lucene",
                "save_results": False
            }
        },
        {
            "name": "全站搜索 - xtool",
            "data": {
                "query": "xtool",
                "search_type": "global",
                "subreddit_names": [],
                "sort": "relevance",
                "time_filter": "all",
                "limit": 3,
                "syntax": "lucene",
                "save_results": False
            }
        },
        {
            "name": "搜索xTool (大写T)",
            "data": {
                "query": "xTool",
                "search_type": "subreddit",
                "subreddit_names": ["xToolOfficial"],
                "sort": "relevance",
                "time_filter": "all",
                "limit": 5,
                "syntax": "lucene",
                "save_results": False
            }
        },
        {
            "name": "搜索XTOOL (全大写)",
            "data": {
                "query": "XTOOL",
                "search_type": "subreddit",
                "subreddit_names": ["xToolOfficial"],
                "sort": "relevance",
                "time_filter": "all",
                "limit": 5,
                "syntax": "lucene",
                "save_results": False
            }
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n📋 测试 {i}: {test_case['name']}")
        print(f"   搜索词: '{test_case['data']['query']}'")
        print(f"   语法: {test_case['data']['syntax']}")
        print(f"   排序: {test_case['data']['sort']}")
        print(f"   时间过滤: {test_case['data']['time_filter']}")
        
        try:
            start_time = time.time()
            response = requests.post(
                'http://localhost:5002/api/search/posts',
                json=test_case['data'],
                timeout=60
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
                    for j, post in enumerate(posts[:2]):
                        title = post.get('title', '无标题')[:50]
                        author = post.get('author', 'unknown')
                        print(f"      {j+1}. {title}... (作者: {author})")
                        
                    if posts_found == 0:
                        print(f"   ⚠️  没有找到结果")
                else:
                    print(f"   ❌ 搜索失败: {result.get('error', '未知错误')}")
            else:
                print(f"   ❌ HTTP错误: {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   错误信息: {error_data.get('error', '未知错误')}")
                except:
                    print(f"   响应内容: {response.text[:100]}...")
                    
        except requests.exceptions.Timeout:
            print(f"   ⏰ 请求超时 (超过60秒)")
        except Exception as e:
            print(f"   ❌ 请求失败: {e}")
    
    print("\n" + "=" * 60)
    print("📊 搜索语法测试完成")

def test_direct_reddit_search():
    """测试直接使用Reddit API搜索"""
    print("\n🔍 测试直接Reddit API搜索...")
    
    try:
        # 测试获取xToolOfficial的最新帖子
        response = requests.get('http://localhost:5002/api/posts?subreddit=xToolOfficial&limit=5', timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                posts = result.get('posts', [])
                print(f"✅ 成功获取 {len(posts)} 个xToolOfficial帖子")
                
                # 检查帖子标题中是否包含xtool
                xtool_posts = []
                for post in posts:
                    title = post.get('title', '').lower()
                    if 'xtool' in title:
                        xtool_posts.append(post)
                
                print(f"📊 标题中包含'xtool'的帖子: {len(xtool_posts)} 个")
                
                for i, post in enumerate(xtool_posts[:3]):
                    title = post.get('title', '无标题')
                    print(f"   {i+1}. {title}")
            else:
                print(f"❌ 获取帖子失败: {result.get('error')}")
        else:
            print(f"❌ HTTP错误: {response.status_code}")
    except Exception as e:
        print(f"❌ 测试失败: {e}")

if __name__ == "__main__":
    print("🚀 开始测试Reddit API搜索语法...")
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
    
    # 测试直接获取帖子
    test_direct_reddit_search()
    
    # 测试搜索语法
    test_search_syntax()






