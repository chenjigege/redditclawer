#!/usr/bin/env python3
"""
测试Reddit API连接和搜索功能
"""

import praw
import prawcore
import time
import json
import sys
import os

# 添加backend目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

def test_reddit_connection():
    """测试Reddit API连接"""
    print("🔍 测试Reddit API连接...")
    
    # 读取配置
    config_path = os.path.join(os.path.dirname(__file__), 'backend', 'config', 'reddit_config.json')
    with open(config_path, 'r') as f:
        config = json.load(f)
    
    reddit_config = config['reddit']
    
    try:
        # 初始化Reddit客户端
        reddit = praw.Reddit(
            client_id=reddit_config['client_id'],
            client_secret=reddit_config['client_secret'],
            user_agent=reddit_config['user_agent']
        )
        
        print(f"✅ Reddit客户端初始化成功")
        print(f"   User Agent: {reddit_config['user_agent']}")
        print(f"   Client ID: {reddit_config['client_id']}")
        
        # 测试基本连接
        print("\n🔍 测试基本API连接...")
        try:
            # 尝试获取一个简单的subreddit
            subreddit = reddit.subreddit('test')
            print(f"✅ 成功连接到subreddit: r/{subreddit.display_name}")
        except Exception as e:
            print(f"❌ 基本连接测试失败: {e}")
            return False
        
        # 测试搜索功能
        print("\n🔍 测试搜索功能...")
        try:
            # 测试简单搜索
            search_query = "python"
            subreddit_name = "test"
            
            print(f"   搜索: '{search_query}' 在 r/{subreddit_name}")
            
            subreddit = reddit.subreddit(subreddit_name)
            search_results = list(subreddit.search(search_query, limit=5))
            
            print(f"✅ 搜索成功，找到 {len(search_results)} 个结果")
            
            # 显示前几个结果
            for i, post in enumerate(search_results[:3]):
                print(f"   {i+1}. {post.title[:50]}...")
                
        except prawcore.exceptions.TooManyRequests as e:
            print(f"⚠️  Reddit API限制: {e}")
            print("   建议等待1-2分钟后重试")
            return False
        except prawcore.exceptions.ServerError as e:
            print(f"❌ Reddit服务器错误: {e}")
            return False
        except Exception as e:
            print(f"❌ 搜索测试失败: {e}")
            return False
        
        print("\n✅ Reddit API连接和搜索功能正常")
        return True
        
    except prawcore.exceptions.ResponseException as e:
        print(f"❌ Reddit API认证失败: {e}")
        print("   请检查client_id和client_secret是否正确")
        return False
    except Exception as e:
        print(f"❌ Reddit API连接失败: {e}")
        return False

def test_network_connectivity():
    """测试网络连接"""
    print("\n🌐 测试网络连接...")
    
    import urllib.request
    import socket
    
    try:
        # 测试DNS解析
        socket.gethostbyname('www.reddit.com')
        print("✅ DNS解析正常")
        
        # 测试HTTP连接
        response = urllib.request.urlopen('https://www.reddit.com', timeout=10)
        print(f"✅ HTTP连接正常 (状态码: {response.getcode()})")
        
        return True
    except Exception as e:
        print(f"❌ 网络连接失败: {e}")
        return False

def test_backend_api():
    """测试后端API"""
    print("\n🔍 测试后端API...")
    
    import requests
    
    try:
        # 测试健康检查
        response = requests.get('http://localhost:5002/api/health', timeout=10)
        if response.status_code == 200:
            print("✅ 后端API健康检查正常")
            return True
        else:
            print(f"❌ 后端API健康检查失败: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 后端API连接失败: {e}")
        return False

if __name__ == "__main__":
    print("🚀 开始Reddit API诊断...")
    print("=" * 50)
    
    # 测试网络连接
    network_ok = test_network_connectivity()
    
    # 测试后端API
    backend_ok = test_backend_api()
    
    # 测试Reddit API
    reddit_ok = test_reddit_connection()
    
    print("\n" + "=" * 50)
    print("📊 诊断结果:")
    print(f"   网络连接: {'✅ 正常' if network_ok else '❌ 异常'}")
    print(f"   后端API: {'✅ 正常' if backend_ok else '❌ 异常'}")
    print(f"   Reddit API: {'✅ 正常' if reddit_ok else '❌ 异常'}")
    
    if not reddit_ok:
        print("\n💡 建议:")
        print("   1. 检查Reddit API配置是否正确")
        print("   2. 检查网络连接和代理设置")
        print("   3. 检查Reddit API是否有访问限制")
        print("   4. 尝试使用VPN或更换网络环境")

