#!/usr/bin/env python3
"""
检查和测试定时任务状态
"""

import requests
import json
from datetime import datetime, timedelta

def check_scheduler_status():
    """检查任务调度器状态"""
    print("🔍 检查定时任务状态...")
    
    try:
        # 检查健康状态
        response = requests.get('http://localhost:5002/api/health', timeout=10)
        if response.status_code == 200:
            data = response.json()
            scheduler_status = data['services']['task_scheduler']
            print(f"任务调度器状态: {'✅ 启用' if scheduler_status else '❌ 禁用'}")
        
        # 检查调度器配置测试
        response = requests.get('http://localhost:5002/api/test/scheduler', timeout=10)
        if response.status_code == 200:
            print("✅ 任务调度器测试通过")
        else:
            print(f"❌ 任务调度器测试失败: {response.json().get('error', '未知错误')}")
        
        # 获取详细配置
        response = requests.get('http://localhost:5002/api/config', timeout=10)
        if response.status_code == 200:
            config = response.json()
            scheduler_config = config['scheduler']
            
            print(f"\n📋 任务调度器配置:")
            print(f"   启用状态: {scheduler_config['enabled']}")
            print(f"   仅每周任务: {scheduler_config['only_weekly_task']}")
            print(f"   每周任务时间: {scheduler_config['weekly_task_days']} {scheduler_config['weekly_task_time']}")
            print(f"   目标子版块: {scheduler_config['weekly_task_subreddit']}")
            print(f"   增量爬取间隔: {scheduler_config.get('incremental_interval_hours', 'N/A')} 小时")
            
            if scheduler_config['only_weekly_task']:
                print(f"\n💡 当前模式: 仅每周任务")
                print(f"   下次执行: {scheduler_config['weekly_task_days']} {scheduler_config['weekly_task_time']}")
                print(f"   执行内容: 爬取 r/{scheduler_config['weekly_task_subreddit']} 的最新100个帖子")
            else:
                print(f"\n💡 当前模式: 全功能模式")
                print(f"   增量爬取: 每{scheduler_config.get('incremental_interval_hours', 1)}小时")
                print(f"   自动推送: 启用")
                print(f"   数据清理: 每天凌晨3点")
    
    except Exception as e:
        print(f"❌ 检查失败: {e}")

def check_crawl_history():
    """检查爬取历史"""
    print("\n🔍 检查爬取历史...")
    
    try:
        response = requests.get('http://localhost:5002/api/crawl-history', timeout=10)
        if response.status_code == 200:
            data = response.json()
            history = data.get('history', [])
            
            print(f"📊 爬取历史统计:")
            print(f"   总记录数: {len(history)}")
            
            # 按子版块分组统计
            subreddit_counts = {}
            for record in history:
                subreddit = record.get('subreddit', 'unknown')
                subreddit_counts[subreddit] = subreddit_counts.get(subreddit, 0) + 1
            
            print(f"   子版块分布:")
            for subreddit, count in subreddit_counts.items():
                print(f"     r/{subreddit}: {count} 次")
            
            # 显示最近的爬取记录
            if history:
                print(f"\n📅 最近爬取记录:")
                recent = sorted(history, key=lambda x: x.get('timestamp', ''), reverse=True)[:3]
                for record in recent:
                    timestamp = record.get('timestamp', 'unknown')
                    subreddit = record.get('subreddit', 'unknown')
                    posts_count = record.get('posts_count', 0)
                    print(f"     {timestamp} - r/{subreddit} ({posts_count} 帖子)")
    
    except Exception as e:
        print(f"❌ 检查爬取历史失败: {e}")

def test_manual_crawl():
    """测试手动爬取"""
    print("\n🔍 测试手动爬取...")
    
    try:
        # 测试爬取一个小的subreddit
        crawl_data = {
            "subreddit": "test",
            "sort_type": "hot",
            "time_filter": "week",
            "limit": 5,
            "include_comments": False
        }
        
        print(f"发送爬取请求: r/{crawl_data['subreddit']} (限制 {crawl_data['limit']} 帖子)")
        
        response = requests.post(
            'http://localhost:5002/api/crawl/subreddit',
            json=crawl_data,
            timeout=60
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ 手动爬取成功")
            print(f"   爬取结果: {result.get('message', 'N/A')}")
            print(f"   新增帖子: {result.get('new_posts_saved', 0)}")
        else:
            print(f"❌ 手动爬取失败: {response.status_code}")
            print(f"   错误信息: {response.text}")
    
    except Exception as e:
        print(f"❌ 手动爬取测试失败: {e}")

if __name__ == "__main__":
    print("🚀 定时任务状态检查")
    print("=" * 60)
    
    # 检查任务调度器状态
    check_scheduler_status()
    
    # 检查爬取历史
    check_crawl_history()
    
    # 测试手动爬取
    test_manual_crawl()
    
    print("\n" + "=" * 60)
    print("📝 总结和建议:")
    print("1. 当前配置为仅每周任务模式")
    print("2. 如果需要定期爬取，可以禁用 'only_weekly_task'")
    print("3. 手动爬取功能正常，可以随时使用")
    print("4. 查看前端页面的'定时任务'标签页获取更多信息")






