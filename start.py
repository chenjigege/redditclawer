#!/usr/bin/env python3
"""
Reddit爬虫工具 - 一键启动脚本
"""

import subprocess
import webbrowser
import time
import sys
import os
import signal
import json
from pathlib import Path

class RedditCrawlerStarter:
    def __init__(self):
        self.api_process = None
        self.frontend_process = None
        # 从环境变量或配置文件获取端口配置
        self.api_port = self._get_port_config('backend_port')
        self.frontend_port = self._get_port_config('frontend_port')
    
    def _get_port_config(self, port_type):
        """获取端口配置，优先级：环境变量 > 配置文件 > 默认值"""
        # 环境变量优先级最高
        env_var = 'BACKEND_PORT' if port_type == 'backend_port' else 'FRONTEND_PORT'
        if os.getenv(env_var):
            return int(os.getenv(env_var))
        
        # 尝试从配置文件读取
        try:
            config_path = Path('config/ports.json')
            if config_path.exists():
                with open(config_path, 'r', encoding='utf-8') as f:
                    ports_config = json.load(f)
                
                # 检测环境
                environment = os.getenv('ENVIRONMENT', 'development')
                if environment in ports_config:
                    return ports_config[environment].get(port_type)
                elif 'default' in ports_config:
                    return ports_config['default'].get(port_type)
        except Exception as e:
            print(f"⚠️  读取端口配置文件失败: {e}")
        
        # 默认值
        return 5002 if port_type == 'backend_port' else 8004
        
    def print_banner(self):
        """打印启动横幅"""
        print("=" * 60)
        print("🔥 Reddit内容爬虫工具")
        print("=" * 60)
        print("专业的Reddit内容爬取和飞书推送工具")
        print("支持增量爬取、评论获取、定时任务等功能")
        print("-" * 60)
    
    def check_environment(self):
        """检查运行环境"""
        print("🔍 检查运行环境...")
        
        # 检查Python版本
        if sys.version_info < (3, 8):
            print("❌ 错误: 需要Python 3.8或更高版本")
            sys.exit(1)
        
        # 检查项目结构
        required_files = [
            'backend/app.py',
            'frontend/index.html',
            'config/reddit_config.json',
            'requirements.txt'
        ]
        
        for file_path in required_files:
            if not Path(file_path).exists():
                print(f"❌ 错误: 找不到必要文件 {file_path}")
                sys.exit(1)
        
        print("✅ 环境检查通过")
    
    def install_dependencies(self):
        """安装Python依赖"""
        print("📦 检查并安装依赖...")
        
        try:
            # 检查是否需要安装依赖
            import flask, praw, apscheduler, requests
            print("✅ 依赖已安装")
        except ImportError:
            print("📥 正在安装依赖...")
            try:
                subprocess.run([
                    sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'
                ], check=True, capture_output=True)
                print("✅ 依赖安装完成")
            except subprocess.CalledProcessError as e:
                print(f"❌ 依赖安装失败: {e}")
                print("请手动运行: pip install -r requirements.txt")
                sys.exit(1)
    
    def create_directories(self):
        """创建必要的目录"""
        dirs = ['logs', 'data', 'exports']
        for dir_name in dirs:
            Path(dir_name).mkdir(exist_ok=True)
        print("✅ 目录结构检查完成")
    
    def check_config(self):
        """检查配置文件"""
        config_path = Path('config/reddit_config.json')
        
        if not config_path.exists():
            print("❌ 配置文件不存在，正在创建默认配置...")
            self.create_default_config()
        
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            # 检查关键配置
            reddit_config = config.get('reddit', {})
            feishu_config = config.get('feishu', {})
            
            if not reddit_config.get('client_id') or not reddit_config.get('client_secret'):
                print("⚠️  Reddit API配置未完成，请在网页界面中配置")
            
            if not feishu_config.get('webhook_url'):
                print("⚠️  飞书推送配置未完成，请在网页界面中配置")
                
            print("✅ 配置文件检查完成")
            
        except Exception as e:
            print(f"❌ 配置文件格式错误: {e}")
            sys.exit(1)
    
    def create_default_config(self):
        """创建默认配置文件"""
        default_config = {
            "reddit": {
                "client_id": "",
                "client_secret": "",
                "user_agent": "RedditCrawler/1.0",
                "username": "",
                "password": ""
            },
            "feishu": {
                "webhook_url": "",
                "enabled": True
            },
            "crawler": {
                "default_limit": 100,
                "max_comments": 1000,
                "comment_depth": 10,
                "request_delay": 1.0,
                "retry_attempts": 3,
                "subreddits": [
                    "Python",
                    "MachineLearning", 
                    "programming"
                ]
            },
            "scheduler": {
                "incremental_interval_hours": 1,
                "push_interval_hours": 2,
                "enabled": True
            },
            "database": {
                "path": "data/reddit.db",
                "backup_enabled": True,
                "backup_interval_days": 7
            },
            "logging": {
                "level": "INFO",
                "file": "logs/reddit_crawler.log",
                "max_size_mb": 10,
                "backup_count": 5
            }
        }
        
        with open('config/reddit_config.json', 'w', encoding='utf-8') as f:
            json.dump(default_config, f, indent=4, ensure_ascii=False)
    
    def start_api_server(self):
        """启动API服务器"""
        print(f"🚀 启动API服务器 (端口 {self.api_port})...")
        
        try:
            self.api_process = subprocess.Popen(
                [sys.executable, 'backend/app.py'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=os.getcwd()
            )
            
            # 等待服务器启动
            time.sleep(3)
            
            # 检查进程是否还在运行
            if self.api_process.poll() is None:
                print("✅ API服务器启动成功")
                return True
            else:
                stdout, stderr = self.api_process.communicate()
                print("❌ API服务器启动失败")
                print(f"错误信息: {stderr.decode()}")
                return False
                
        except Exception as e:
            print(f"❌ 启动API服务器失败: {e}")
            return False
    
    def start_frontend_server(self):
        """启动前端服务器"""
        print(f"🌐 启动前端服务器 (端口 {self.frontend_port})...")
        
        try:
            self.frontend_process = subprocess.Popen(
                [sys.executable, '-m', 'http.server', str(self.frontend_port)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd='frontend'
            )
            
            # 等待服务器启动
            time.sleep(2)
            
            if self.frontend_process.poll() is None:
                print("✅ 前端服务器启动成功")
                return True
            else:
                print("❌ 前端服务器启动失败")
                return False
                
        except Exception as e:
            print(f"❌ 启动前端服务器失败: {e}")
            return False
    
    def open_browser(self):
        """打开浏览器"""
        url = f"http://localhost:{self.frontend_port}"
        print(f"🌐 正在打开浏览器: {url}")
        
        try:
            webbrowser.open(url)
            print("✅ 浏览器已打开")
        except Exception as e:
            print(f"⚠️  无法自动打开浏览器: {e}")
            print(f"请手动访问: {url}")
    
    def print_usage_info(self):
        """打印使用说明"""
        print("\n" + "=" * 60)
        print("🎉 Reddit爬虫工具启动成功！")
        print("=" * 60)
        print(f"📍 前端界面: http://localhost:{self.frontend_port}")
        print(f"🔧 API服务:  http://localhost:{self.api_port}")
        print("-" * 60)
        print("📖 使用指南:")
        print("1. 在设置中配置Reddit API密钥和飞书Webhook")
        print("2. 输入subreddit名称开始爬取内容")
        print("3. 使用'一键推送到飞书'分享内容到团队")
        print("4. 支持增量爬取、历史数据爬取等高级功能")
        print("-" * 60)
        print("🔑 获取Reddit API密钥:")
        print("   访问 https://www.reddit.com/prefs/apps")
        print("🤖 配置飞书机器人:")
        print("   在群聊中添加自定义机器人获取Webhook")
        print("-" * 60)
        print("⏹️  按 Ctrl+C 停止服务")
        print("=" * 60)
    
    def cleanup(self):
        """清理进程"""
        print("\n⏹️  正在停止服务...")
        
        if self.api_process:
            try:
                self.api_process.terminate()
                self.api_process.wait(timeout=5)
                print("✅ API服务器已停止")
            except subprocess.TimeoutExpired:
                self.api_process.kill()
                print("🔥 API服务器已强制停止")
            except Exception as e:
                print(f"⚠️  停止API服务器时出错: {e}")
        
        if self.frontend_process:
            try:
                self.frontend_process.terminate()
                self.frontend_process.wait(timeout=5)
                print("✅ 前端服务器已停止")
            except subprocess.TimeoutExpired:
                self.frontend_process.kill()
                print("🔥 前端服务器已强制停止")
            except Exception as e:
                print(f"⚠️  停止前端服务器时出错: {e}")
        
        print("👋 服务已完全停止")
    
    def signal_handler(self, signum, frame):
        """信号处理器"""
        self.cleanup()
        sys.exit(0)
    
    def run(self):
        """主运行函数"""
        # 设置信号处理
        signal.signal(signal.SIGINT, self.signal_handler)  # Ctrl+C
        signal.signal(signal.SIGTERM, self.signal_handler)  # 终止信号
        
        try:
            # 启动流程
            self.print_banner()
            self.check_environment()
            self.install_dependencies()
            self.create_directories()
            self.check_config()
            
            # 启动服务
            if not self.start_api_server():
                sys.exit(1)
            
            if not self.start_frontend_server():
                self.cleanup()
                sys.exit(1)
            
            # 打开浏览器
            self.open_browser()
            
            # 显示使用说明
            self.print_usage_info()
            
            # 保持运行
            try:
                while True:
                    time.sleep(1)
                    
                    # 检查进程状态
                    if self.api_process and self.api_process.poll() is not None:
                        print("❌ API服务器意外停止")
                        break
                    
                    if self.frontend_process and self.frontend_process.poll() is not None:
                        print("❌ 前端服务器意外停止")
                        break
                        
            except KeyboardInterrupt:
                pass
            
        except Exception as e:
            print(f"❌ 启动失败: {e}")
        finally:
            self.cleanup()

def main():
    """主函数"""
    starter = RedditCrawlerStarter()
    starter.run()

if __name__ == '__main__':
    main()