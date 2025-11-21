#!/usr/bin/env python3
"""
修复Reddit API网络连接问题
"""

import praw
import prawcore
import time
import json
import sys
import os
import urllib3
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# 禁用SSL警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# 添加backend目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

def create_robust_session():
    """创建具有重试机制的robust session"""
    session = requests.Session()
    
    # 设置重试策略
    retry_strategy = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
    )
    
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    
    # 设置超时
    session.timeout = 30
    
    return session

def test_reddit_with_fixes():
    """使用修复措施测试Reddit API"""
    print("🔧 使用修复措施测试Reddit API...")
    
    # 读取配置
    config_path = os.path.join(os.path.dirname(__file__), 'backend', 'config', 'reddit_config.json')
    with open(config_path, 'r') as f:
        config = json.load(f)
    
    reddit_config = config['reddit']
    
    try:
        # 创建robust session
        session = create_robust_session()
        
        # 初始化Reddit客户端，使用自定义session
        reddit = praw.Reddit(
            client_id=reddit_config['client_id'],
            client_secret=reddit_config['client_secret'],
            user_agent=reddit_config['user_agent'],
            requestor_kwargs={'session': session}
        )
        
        print(f"✅ Reddit客户端初始化成功 (使用robust session)")
        
        # 测试基本连接
        print("\n🔍 测试基本API连接...")
        try:
            subreddit = reddit.subreddit('test')
            print(f"✅ 成功连接到subreddit: r/{subreddit.display_name}")
        except Exception as e:
            print(f"❌ 基本连接测试失败: {e}")
            return False
        
        # 测试搜索功能 - 使用更简单的搜索
        print("\n🔍 测试搜索功能...")
        try:
            # 使用更简单的搜索词和更小的限制
            search_query = "test"
            subreddit_name = "test"
            
            print(f"   搜索: '{search_query}' 在 r/{subreddit_name} (限制: 3)")
            
            subreddit = reddit.subreddit(subreddit_name)
            
            # 使用生成器，避免一次性加载太多数据
            search_generator = subreddit.search(search_query, limit=3)
            
            count = 0
            for post in search_generator:
                count += 1
                print(f"   {count}. {post.title[:50]}...")
                if count >= 3:
                    break
            
            print(f"✅ 搜索成功，找到 {count} 个结果")
            return True
                
        except prawcore.exceptions.TooManyRequests as e:
            print(f"⚠️  Reddit API限制: {e}")
            print("   建议等待1-2分钟后重试")
            return False
        except prawcore.exceptions.ServerError as e:
            print(f"❌ Reddit服务器错误: {e}")
            return False
        except Exception as e:
            print(f"❌ 搜索测试失败: {e}")
            print(f"   错误类型: {type(e).__name__}")
            return False
        
    except Exception as e:
        print(f"❌ Reddit API连接失败: {e}")
        return False

def test_direct_reddit_access():
    """测试直接访问Reddit网站"""
    print("\n🌐 测试直接访问Reddit...")
    
    try:
        session = create_robust_session()
        
        # 测试访问Reddit主页
        response = session.get('https://www.reddit.com', timeout=30)
        print(f"✅ 成功访问Reddit主页 (状态码: {response.status_code})")
        
        # 测试访问Reddit API
        response = session.get('https://www.reddit.com/api/v1/me', timeout=30)
        print(f"✅ Reddit API端点可访问 (状态码: {response.status_code})")
        
        return True
    except Exception as e:
        print(f"❌ 直接访问Reddit失败: {e}")
        return False

def suggest_network_fixes():
    """建议网络修复方案"""
    print("\n💡 网络连接修复建议:")
    print("   1. 检查防火墙设置，确保允许HTTPS连接")
    print("   2. 检查系统代理设置")
    print("   3. 尝试使用VPN或更换网络环境")
    print("   4. 检查DNS设置，尝试使用8.8.8.8或1.1.1.1")
    print("   5. 重启网络服务或路由器")
    print("   6. 检查是否有企业网络限制")

if __name__ == "__main__":
    print("🚀 开始Reddit API网络修复测试...")
    print("=" * 60)
    
    # 测试直接访问
    direct_access = test_direct_reddit_access()
    
    # 测试Reddit API
    reddit_api = test_reddit_with_fixes()
    
    print("\n" + "=" * 60)
    print("📊 修复测试结果:")
    print(f"   直接访问Reddit: {'✅ 正常' if direct_access else '❌ 异常'}")
    print(f"   Reddit API: {'✅ 正常' if reddit_api else '❌ 异常'}")
    
    if not direct_access:
        suggest_network_fixes()
    elif not reddit_api:
        print("\n💡 Reddit API特定问题:")
        print("   1. 检查Reddit API访问限制")
        print("   2. 验证client_id和client_secret")
        print("   3. 检查user_agent格式")
        print("   4. 尝试使用不同的搜索参数")

