"""
Reddit爬虫Flask API服务器
提供所有后端API端点
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import json
import logging
import traceback
from datetime import datetime, timedelta
from pathlib import Path
import os
import threading
from typing import Dict, List, Optional

# 导入自定义模块
try:
    # 尝试相对导入（用于包模式）
    from .database import db
    from .reddit_crawler import RedditCrawler, CrawlConfig
    from .feishu_push import FeishuPushManager
    from .scheduler import TaskScheduler
    from .config_manager import config_manager
    from .auth import AuthManager, get_current_user, require_auth
except ImportError:
    # 回退到绝对导入（用于直接运行）
    from backend.database import db
    from backend.reddit_crawler import RedditCrawler, CrawlConfig
    from backend.feishu_push import FeishuPushManager
    from backend.scheduler import TaskScheduler
    from backend.config_manager import config_manager
    from backend.auth import AuthManager, get_current_user, require_auth

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/api.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# 创建Flask应用
app = Flask(__name__)

# 自定义CORS处理，支持所有来源 + credentials
@app.after_request
def after_request(response):
    origin = request.headers.get('Origin')
    if origin:
        response.headers['Access-Control-Allow-Origin'] = origin
        response.headers['Access-Control-Allow-Credentials'] = 'true'
        response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
    return response

# 全局变量
config = {}
reddit_crawler = None
feishu_pusher = None
task_scheduler = None
auth_manager = None

def load_config():
    """加载配置文件"""
    global config
    config = config_manager.config
    logger.info("配置已从统一配置管理器加载")

def save_config_to_file():
    """保存配置到文件"""
    try:
        config_manager.save_config()
        logger.info("配置已通过统一配置管理器保存")
        return True
    except Exception as e:
        logger.error(f"保存配置失败: {e}")
        return False

def init_services():
    """初始化服务"""
    global reddit_crawler, feishu_pusher, task_scheduler, auth_manager
    
    try:
        # 初始化认证管理器
        auth_manager = AuthManager(db)
        logger.info("认证管理器初始化成功")
        
        # 确保配置已加载
        if not config:
            logger.warning("配置为空，重新加载配置")
            load_config()
        
        # 初始化Reddit爬虫
        reddit_config = config.get('reddit', {})
        if reddit_config.get('client_id') and reddit_config.get('client_secret'):
            try:
                reddit_crawler = RedditCrawler(config)
                logger.info("Reddit爬虫初始化成功")
            except Exception as e:
                logger.error(f"Reddit爬虫初始化失败: {e}")
                reddit_crawler = None
        else:
            logger.warning("Reddit配置不完整，跳过初始化")
            reddit_crawler = None
        
        # 初始化飞书推送
        feishu_config = config.get('feishu', {})
        if feishu_config.get('webhook_url'):
            try:
                feishu_pusher = FeishuPushManager(config)
                logger.info("飞书推送初始化成功")
            except Exception as e:
                logger.error(f"飞书推送初始化失败: {e}")
                feishu_pusher = None
        else:
            logger.warning("飞书配置不完整，跳过初始化")
            feishu_pusher = None
        
        # 初始化任务调度器
        scheduler_config = config.get('scheduler', {})
        if scheduler_config.get('enabled', True):
            try:
                task_scheduler = TaskScheduler(config, reddit_crawler, feishu_pusher, db)
                task_scheduler.start()
                logger.info("任务调度器初始化成功")
            except Exception as e:
                logger.error(f"任务调度器初始化失败: {e}")
                task_scheduler = None
        else:
            logger.info("任务调度器已禁用")
            task_scheduler = None
            
    except Exception as e:
        logger.error(f"服务初始化失败: {e}")
        reddit_crawler = None
        feishu_pusher = None
        task_scheduler = None

# ==================== 错误处理 ====================

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'API端点不存在'}), 404

@app.errorhandler(500)
def internal_error(error):
    logger.error(f"内部服务器错误: {error}")
    return jsonify({'error': '内部服务器错误'}), 500

@app.errorhandler(Exception)
def handle_exception(e):
    logger.error(f"未处理的异常: {e}\n{traceback.format_exc()}")
    logger.error(f"异常类型: {type(e)}")
    logger.error(f"请求路径: {request.path}")
    logger.error(f"请求方法: {request.method}")
    return jsonify({'error': f'服务器异常: {str(e)}'}), 500

# ==================== 基础API ====================

@app.route('/api/health', methods=['GET'])
def health_check():
    """健康检查"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'services': {
            'reddit_crawler': reddit_crawler is not None,
            'feishu_pusher': feishu_pusher is not None,
            'task_scheduler': task_scheduler is not None,
            'database': True,
            'auth': auth_manager is not None
        }
    })

# ==================== 用户认证API ====================

@app.route('/api/auth/register', methods=['POST'])
def register():
    """用户注册"""
    try:
        data = request.get_json()
        email = data.get('email', '').strip()
        password = data.get('password', '')
        
        # 简单验证：默认密码必须是123
        if password != '123':
            return jsonify({
                'success': False,
                'error': '密码必须是123'
            }), 400
        
        result = auth_manager.register(email, password)
        
        if result['success']:
            return jsonify(result), 201
        else:
            return jsonify(result), 400
            
    except Exception as e:
        logger.error(f"注册失败: {e}")
        return jsonify({
            'success': False,
            'error': f'注册失败: {str(e)}'
        }), 500

@app.route('/api/auth/login', methods=['POST'])
def login():
    """用户登录"""
    try:
        data = request.get_json()
        email = data.get('email', '').strip()
        password = data.get('password', '')
        
        result = auth_manager.login(email, password)
        
        if result['success']:
            response = jsonify(result)
            # 设置Cookie
            response.set_cookie(
                'session_token',
                result['session_token'],
                httponly=True,
                max_age=7*24*60*60,  # 7天
                samesite='Lax'
            )
            return response, 200
        else:
            return jsonify(result), 401
            
    except Exception as e:
        logger.error(f"登录失败: {e}")
        return jsonify({
            'success': False,
            'error': f'登录失败: {str(e)}'
        }), 500

@app.route('/api/auth/logout', methods=['POST'])
def logout():
    """用户登出"""
    try:
        # 从Cookie或Authorization header获取token
        token = request.cookies.get('session_token')
        if not token:
            auth_header = request.headers.get('Authorization')
            if auth_header and auth_header.startswith('Bearer '):
                token = auth_header[7:]
        
        if not token:
            return jsonify({
                'success': False,
                'error': '未找到会话令牌'
            }), 400
        
        result = auth_manager.logout(token)
        
        if result['success']:
            response = jsonify(result)
            # 清除Cookie
            response.set_cookie('session_token', '', expires=0)
            return response, 200
        else:
            return jsonify(result), 400
            
    except Exception as e:
        logger.error(f"登出失败: {e}")
        return jsonify({
            'success': False,
            'error': f'登出失败: {str(e)}'
        }), 500

@app.route('/api/auth/me', methods=['GET'])
def get_current_user_info():
    """获取当前登录用户信息"""
    try:
        user = get_current_user(db)
        if not user:
            return jsonify({
                'success': False,
                'error': '未登录',
                'code': 'UNAUTHORIZED'
            }), 401
        
        return jsonify({
            'success': True,
            'user': {
                'user_id': user['user_id'],
                'email': user['email']
            }
        }), 200
        
    except Exception as e:
        logger.error(f"获取用户信息失败: {e}")
        return jsonify({
            'success': False,
            'error': f'获取用户信息失败: {str(e)}'
        }), 500

@app.route('/api/auth/verify', methods=['POST'])
def verify_session():
    """验证会话"""
    try:
        data = request.get_json()
        token = data.get('session_token')
        
        if not token:
            # 尝试从Cookie获取
            token = request.cookies.get('session_token')
        
        if not token:
            return jsonify({
                'success': False,
                'error': '未提供会话令牌'
            }), 400
        
        result = auth_manager.verify_session(token)
        return jsonify(result), 200 if result['success'] else 401
        
    except Exception as e:
        logger.error(f"验证会话失败: {e}")
        return jsonify({
            'success': False,
            'error': f'验证会话失败: {str(e)}'
        }), 500

# ==================== 配置API（需要认证）====================

@app.route('/api/config', methods=['GET'])
def get_config():
    """获取配置信息（用户隔离）"""
    try:
        # 获取当前用户
        user = get_current_user(db)
        if not user:
            return jsonify({
                'success': False,
                'error': '未登录',
                'code': 'UNAUTHORIZED'
            }), 401
        
        user_id = user['user_id']
        
        # 加载全局默认配置
        config_manager.load_config()
        current_config = config_manager.config
        default_reddit_config = current_config.get('reddit', {})
        
        # 从数据库获取用户配置
        user_config = db.get_user_config(user_id)
        
        if user_config and user_config.get('reddit'):
            # 用户有自己的Reddit配置，使用用户配置
            reddit_config = user_config.get('reddit', {})
            reddit_config['is_custom'] = True  # 标记为自定义配置
        else:
            # 用户没有配置，使用默认配置
            reddit_config = default_reddit_config.copy()
            reddit_config['is_custom'] = False  # 标记为默认配置
        
        # 飞书和调度器配置（必须用户自己配置）
        if user_config:
            feishu_config = user_config.get('feishu', {})
            scheduler_config = user_config.get('scheduler', {})
        else:
            feishu_config = {}
            scheduler_config = {}
        
        # 系统配置（全局共享）
        crawler_config = current_config.get('crawler', {})
        system_config = current_config.get('system', {})
        custom_webhook_config = current_config.get('custom_webhook', {})
        push_settings_config = current_config.get('push_settings', {})
        
        # 返回完整的配置结构，与前端期望一致
        safe_config = {
            'reddit': {
                'client_id': reddit_config.get('client_id', ''),
                'client_secret': reddit_config.get('client_secret', ''),
                'user_agent': reddit_config.get('user_agent', ''),
                'is_custom': reddit_config.get('is_custom', False)
            },
            'feishu': {
                'webhook_url': feishu_config.get('webhook_url', ''),
                'enabled': feishu_config.get('enabled', False)
            },
            'custom_webhook': {
                'enabled': custom_webhook_config.get('enabled', False),
                'url': custom_webhook_config.get('url', ''),
                'bearer_token': custom_webhook_config.get('bearer_token', '')
            },
            'crawler': {
                'request_delay': crawler_config.get('request_delay', 1),
                'max_retries': crawler_config.get('max_retries', 3),
                'timeout': crawler_config.get('timeout', 30),
                'concurrency': crawler_config.get('concurrency', 1),
                'subreddits': crawler_config.get('subreddits', [])
            },
            'scheduler': {
                'enabled': scheduler_config.get('enabled', True),
                'incremental_interval_hours': scheduler_config.get('incremental_interval_hours', 1),
                'auto_start': scheduler_config.get('auto_start', False),
                'max_concurrent_tasks': scheduler_config.get('max_concurrent_tasks', 3),
                'only_weekly_task': scheduler_config.get('only_weekly_task', False),
                'weekly_task_days': scheduler_config.get('weekly_task_days', 'mon,wed,fri'),
                'weekly_task_time': scheduler_config.get('weekly_task_time', '08:30'),
                'weekly_task_subreddit': scheduler_config.get('weekly_task_subreddit', 'xToolOfficial'),
                'weekly_task_max_posts': scheduler_config.get('weekly_task_max_posts', 100),
                'weekly_task_include_comments': scheduler_config.get('weekly_task_include_comments', True),
                'weekly_task_auto_push': scheduler_config.get('weekly_task_auto_push', True)
            },
            'system': {
                'log_level': system_config.get('log_level', 'INFO'),
                'data_retention_days': system_config.get('data_retention_days', 30),
                'auto_backup': system_config.get('auto_backup', 'weekly'),
                'max_cache_size': system_config.get('max_cache_size', 100)
            },
            'push_settings': {
                'push_interval': push_settings_config.get('push_interval', 5),
                'max_retries': push_settings_config.get('max_retries', 3),
                'auto_retry_failed': push_settings_config.get('auto_retry_failed', False),
                'push_notifications': push_settings_config.get('push_notifications', False)
            }
        }
        return jsonify(safe_config)
    
    except Exception as e:
        logger.error(f"获取配置失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/config', methods=['PUT'])
def save_config():
    """保存配置信息（用户隔离）"""
    try:
        # 获取当前用户
        user = get_current_user(db)
        if not user:
            return jsonify({
                'success': False,
                'error': '未登录',
                'code': 'UNAUTHORIZED'
            }), 401
        
        user_id = user['user_id']
        
        new_config = request.json
        if not new_config:
            return jsonify({'error': '无效的配置数据'}), 400
        
        # 验证必要的配置项
        if 'reddit' in new_config:
            reddit_config = new_config['reddit']
            if reddit_config.get('client_id') and not reddit_config.get('client_secret'):
                return jsonify({'error': 'Reddit配置不完整，需要client_id和client_secret'}), 400
        
        if 'feishu' in new_config and new_config['feishu'].get('enabled'):
            if not new_config['feishu'].get('webhook_url'):
                return jsonify({'error': 'Feishu启用时必须提供webhook_url'}), 400
        
        # 保存到用户配置表
        success = True
        if 'reddit' in new_config:
            success = success and db.save_user_config(user_id, 'reddit', new_config['reddit'])
        if 'feishu' in new_config:
            success = success and db.save_user_config(user_id, 'feishu', new_config['feishu'])
        if 'scheduler' in new_config:
            success = success and db.save_user_config(user_id, 'scheduler', new_config['scheduler'])
        
        if not success:
            return jsonify({'error': '保存配置失败'}), 500
        
        logger.info(f"用户 {user['email']} 的配置已保存到数据库")
        
        # 注意：在多用户系统中，服务实例应该在使用时动态创建
        # 而不是全局共享，这样每个用户可以使用自己的配置
        
        return jsonify({
            'success': True,
            'message': '配置保存成功',
            'config_updated': True
        })
        
    except Exception as e:
        logger.error(f"保存配置失败: {e}")
        return jsonify({'error': f'保存配置失败: {str(e)}'}), 500

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """获取系统统计信息"""
    try:
        # 数据库统计
        db_stats = db.get_stats()
        
        # API统计
        api_stats = {}
        if reddit_crawler:
            api_stats = reddit_crawler.get_api_stats()
        
        # 推送统计
        push_stats = {}
        if feishu_pusher:
            push_stats = feishu_pusher.get_stats()
        
        return jsonify({
            'database': db_stats,
            'api': api_stats,
            'push': push_stats,
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        logger.error(f"获取统计信息失败: {e}")
        return jsonify({'error': str(e)}), 500

# ==================== 爬取API ====================

@app.route('/api/crawl/subreddit', methods=['POST'])
def crawl_subreddit():
    """统一爬取接口 - 支持传统时间过滤器和自定义时间范围（用户隔离）"""
    try:
        # 获取当前用户
        user = get_current_user(db)
        if not user:
            return jsonify({
                'success': False,
                'error': '未登录',
                'code': 'UNAUTHORIZED'
            }), 401
        
        user_id = user['user_id']
        
        # 获取用户配置
        user_config = db.get_user_config(user_id)
        
        # 优先使用用户配置，如果没有则使用默认配置
        if user_config and user_config.get('reddit'):
            reddit_config = user_config.get('reddit', {})
            logger.info(f"使用用户 {user['email']} 的自定义Reddit配置")
        else:
            # 使用默认配置
            config_manager.load_config()
            reddit_config = config_manager.config.get('reddit', {})
            logger.info(f"用户 {user['email']} 使用默认Reddit配置")
        
        # 验证配置完整性
        if not reddit_config.get('client_id') or not reddit_config.get('client_secret'):
            return jsonify({'error': 'Reddit配置不完整（缺少client_id或client_secret）'}), 400
        
        # 为当前用户创建临时爬虫实例（需要包含crawler配置）
        config_manager.load_config()
        temp_config = {
            'reddit': reddit_config,
            'crawler': config_manager.config.get('crawler', {})
        }
        user_crawler = RedditCrawler(temp_config)
        
        data = request.json
        logger.info(f"📥 用户 {user['email']} 接收到爬取请求: {data}")
        
        subreddit = data.get('subreddit', '').strip()
        sort_type = data.get('sort_type', 'hot')
        limit = min(int(data.get('limit', 100)), 1000)  # 限制最大数量
        include_comments = data.get('include_comments', True)
        
        logger.info(f"🔧 解析后的参数: subreddit={subreddit}, sort_type={sort_type}, limit={limit}, include_comments={include_comments}")
        
        if not subreddit:
            return jsonify({'error': '请指定subreddit名称'}), 400
        
        # 检查是否使用自定义时间范围
        time_range = data.get('time_range')
        time_filter = data.get('time_filter', 'week')
        posts = []
        
        logger.info(f"⏰ 时间参数: time_range={time_range}, time_filter={time_filter}")
        
        if time_range and 'startTime' in time_range and 'endTime' in time_range:
            # 使用自定义时间范围爬取
            start_time = datetime.fromisoformat(time_range['startTime'].replace('Z', '+00:00'))
            end_time = datetime.fromisoformat(time_range['endTime'].replace('Z', '+00:00'))
            
            logger.info(f"开始按时间范围爬取 r/{subreddit}: {start_time} - {end_time}")
            
            posts = user_crawler.get_posts_by_time_range(
                subreddit, start_time, end_time, max_posts=limit
            )
        else:
            # 使用传统时间过滤器
            logger.info(f"📋 使用传统时间过滤器爬取 r/{subreddit} (过滤器: {time_filter})")
            
            posts = user_crawler.get_subreddit_posts(
                subreddit, sort_type, time_filter, limit
            )
        
        if not posts:
            return jsonify({
                'success': True,
                'message': '没有找到帖子',
                'posts_found': 0,
                'new_posts': 0,
                'posts': []
            })
        
        # 保存帖子到数据库（带user_id）
        try:
            logger.info(f"💾 开始保存 {len(posts)} 个帖子到数据库")
            new_count, updated_count = db.save_posts_batch(posts, user_id=user_id)
            logger.info(f"✅ 帖子保存完成: 新增 {new_count} 个, 更新 {updated_count} 个")
        except Exception as save_error:
            logger.error(f"❌ 保存帖子失败: {save_error}")
            logger.error(traceback.format_exc())
            # 即使保存失败，也继续处理，但记录错误
            new_count, updated_count = 0, 0
        
        # 爬取评论
        comments_crawled = 0
        if include_comments:
            logger.info(f"💬 开始爬取评论 (共 {len(posts)} 个帖子)")
            for idx, post in enumerate(posts, 1):
                try:
                    comments = user_crawler.get_all_comments(post['id'])
                    # 始终保存（即使为0条，也会更新 comments_crawled 标记，避免重复漏抓）
                    saved_count = db.save_comments(post['id'], comments or [])
                    comments_crawled += len(comments or [])
                    if idx % 10 == 0:
                        logger.info(f"📊 评论爬取进度: {idx}/{len(posts)} 个帖子, 已爬取 {comments_crawled} 条评论")
                except Exception as e:
                    logger.error(f"❌ 爬取评论失败 {post['id']}: {e}")
                    # 继续处理下一个帖子，不中断整个流程
        
        logger.info(f"✅ 评论爬取完成: 总计 {comments_crawled} 条评论")
        
        # 记录爬取历史（带user_id）- 即使前面有错误也要记录
        try:
            db.record_crawl_history(
                subreddit=subreddit,
                crawl_type='manual',
                posts_found=len(posts),
                new_posts=new_count,
                updated_posts=updated_count,
                comments_crawled=comments_crawled,
                success=True,
                user_id=user_id
            )
            logger.info("✅ 爬取历史记录成功")
        except Exception as history_error:
            logger.error(f"❌ 记录爬取历史失败: {history_error}")
            # 不影响返回结果
        
        # 返回结果 - 不返回完整的posts列表，避免JSON序列化时内存问题
        # 如果前端需要帖子数据，可以通过 /api/posts 接口获取
        logger.info(f"🎉 爬取完成: r/{subreddit}, {len(posts)} 个帖子, {comments_crawled} 条评论")
        return jsonify({
            'success': True,
            'message': f'成功爬取r/{subreddit}',
            'posts_found': len(posts),
            'new_posts': new_count,
            'updated_posts': updated_count,
            'comments_crawled': comments_crawled
            # 移除 posts 字段，避免返回大量数据导致JSON序列化失败
            # 前端可以通过 /api/posts?subreddit={subreddit} 获取帖子列表
        })
        
    except Exception as e:
        error_msg = str(e)
        logger.error(f"❌ 爬取subreddit失败: {error_msg}")
        logger.error(traceback.format_exc())
        
        # 尝试记录失败历史
        try:
            if 'user_id' in locals() and 'subreddit' in locals():
                db.record_crawl_history(
                    subreddit=subreddit if 'subreddit' in locals() else 'unknown',
                    crawl_type='manual',
                    posts_found=0,
                    new_posts=0,
                    updated_posts=0,
                    comments_crawled=0,
                    success=False,
                    error=error_msg[:500],  # 限制错误信息长度
                    user_id=user_id if 'user_id' in locals() else 0
                )
        except:
            pass  # 忽略记录历史时的错误
        
        return jsonify({
            'error': error_msg,
            'success': False
        }), 500

@app.route('/api/crawl/time-range', methods=['POST'])
def crawl_time_range():
    """按时间范围爬取"""
    if not reddit_crawler:
        return jsonify({'error': 'Reddit爬虫未初始化'}), 500
    
    try:
        data = request.json
        subreddit = data.get('subreddit', '').strip()
        start_time_str = data.get('start_time')
        end_time_str = data.get('end_time')
        include_comments = data.get('include_comments', True)
        skip_existing = data.get('skip_existing', True)
        max_posts = min(int(data.get('max_posts', 1000)), 5000)
        
        if not all([subreddit, start_time_str, end_time_str]):
            return jsonify({'error': '缺少必要参数'}), 400
        
        # 解析时间
        start_time = datetime.fromisoformat(start_time_str.replace('Z', '+00:00'))
        end_time = datetime.fromisoformat(end_time_str.replace('Z', '+00:00'))
        
        if start_time >= end_time:
            return jsonify({'error': '开始时间必须早于结束时间'}), 400
        
        logger.info(f"时间范围爬取: r/{subreddit} ({start_time} - {end_time})")
        
        # 按时间范围爬取
        posts = reddit_crawler.get_posts_by_time_range(
            subreddit, start_time, end_time, max_posts=max_posts
        )
        
        if not posts:
            return jsonify({
                'success': True,
                'message': '指定时间范围内没有找到帖子',
                'posts_found': 0,
                'new_posts': 0
            })
        
        # 过滤已存在的帖子
        filtered_posts = []
        if skip_existing:
            for post in posts:
                if not db.check_post_exists(post['id']):
                    filtered_posts.append(post)
            logger.info(f"过滤后剩余 {len(filtered_posts)}/{len(posts)} 个新帖子")
        else:
            filtered_posts = posts
        
        # 保存帖子
        new_count, updated_count = db.save_posts_batch(filtered_posts)
        
        # 爬取评论
        comments_crawled = 0
        if include_comments and posts:
            # 针对时间范围：即使跳过已存在帖子，也应对“未抓过评论”的旧帖进行评论补抓
            # 选择规则：时间范围内所有帖子中，满足（数据库不存在 或 comments_crawled=0）且 num_comments>0 的帖子
            posts_for_comments = []
            for post in posts:
                try:
                    db_post = db.get_post_by_id(post['id'])
                except Exception:
                    db_post = None
                should_crawl = False
                if not db_post:
                    should_crawl = True
                else:
                    if (not db_post.get('comments_crawled')) and (db_post.get('num_comments', 0) > 0):
                        should_crawl = True
                if (post.get('num_comments', 0) > 0) and should_crawl:
                    posts_for_comments.append(post)

            logger.info(f"开始爬取 {len(posts_for_comments)}/{len(posts)} 个帖子的评论（包含旧帖补抓）")
            for i, post in enumerate(posts_for_comments):
                try:
                    comments = reddit_crawler.get_all_comments(post['id'])
                    # 始终保存，确保 comments_crawled 状态更新
                    db.save_comments(post['id'], comments or [])
                    comments_crawled += len(comments or [])
                    
                    # 进度日志
                    if (i + 1) % 10 == 0:
                        logger.info(f"评论爬取进度: {i + 1}/{len(posts_for_comments)}")
                        
                except Exception as e:
                    logger.error(f"爬取评论失败 {post['id']}: {e}")
        
        # 记录爬取历史
        db.record_crawl_history(
            subreddit=subreddit,
            crawl_type='historical',
            time_start=int(start_time.timestamp()),
            time_end=int(end_time.timestamp()),
            posts_found=len(posts),
            new_posts=new_count,
            updated_posts=updated_count,
            comments_crawled=comments_crawled,
            success=True
        )
        
        return jsonify({
            'success': True,
            'message': f'时间范围爬取完成',
            'posts_found': len(posts),
            'new_posts': new_count,
            'updated_posts': updated_count,
            'comments_crawled': comments_crawled,
            'time_range': {
                'start': start_time.isoformat(),
                'end': end_time.isoformat()
            }
        })
        
    except Exception as e:
        logger.error(f"时间范围爬取失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/crawl/incremental', methods=['POST'])
def crawl_incremental():
    """增量爬取"""
    if not reddit_crawler:
        return jsonify({'error': 'Reddit爬虫未初始化'}), 500
    
    try:
        data = request.json
        subreddit = data.get('subreddit', '').strip()
        
        if not subreddit:
            return jsonify({'error': '请指定subreddit名称'}), 400
        
        # 获取上次爬取时间
        last_crawl_time = db.get_last_crawl_time(subreddit, 'incremental')
        if not last_crawl_time:
            # 如果没有历史记录，使用24小时前
            last_crawl_time = int((datetime.now() - timedelta(hours=24)).timestamp())
        
        logger.info(f"增量爬取 r/{subreddit}，上次爬取: {datetime.fromtimestamp(last_crawl_time)}")
        
        # 获取新帖子
        new_posts = reddit_crawler.get_posts_since(subreddit, last_crawl_time)
        
        if not new_posts:
            # 即使没有新帖子，也记录爬取历史
            db.record_crawl_history(
                subreddit=subreddit,
                crawl_type='incremental',
                time_start=last_crawl_time,
                time_end=int(datetime.now().timestamp()),
                posts_found=0,
                new_posts=0
            )
            
            return jsonify({
                'success': True,
                'message': '没有新帖子',
                'new_posts': 0,
                'updated_posts': 0
            })
        
        # 保存新帖子
        new_count, updated_count = db.save_posts_batch(new_posts)
        
        # 爬取评论
        comments_crawled = 0
        for post in new_posts:
            try:
                comments = reddit_crawler.get_all_comments(post['id'])
                # 始终保存，确保 comments_crawled 状态更新
                db.save_comments(post['id'], comments or [])
                comments_crawled += len(comments or [])
            except Exception as e:
                logger.error(f"爬取评论失败 {post['id']}: {e}")
        
        # 记录爬取历史
        db.record_crawl_history(
            subreddit=subreddit,
            crawl_type='incremental',
            time_start=last_crawl_time,
            time_end=int(datetime.now().timestamp()),
            posts_found=len(new_posts),
            new_posts=new_count,
            updated_posts=updated_count,
            comments_crawled=comments_crawled,
            success=True
        )
        
        return jsonify({
            'success': True,
            'message': f'增量爬取完成',
            'new_posts': new_count,
            'updated_posts': updated_count,
            'comments_crawled': comments_crawled
        })
        
    except Exception as e:
        logger.error(f"增量爬取失败: {e}")
        return jsonify({'error': str(e)}), 500

# ==================== 数据管理API ====================

@app.route('/api/posts', methods=['GET'])
def get_posts():
    """获取帖子列表（支持分页）"""
    try:
        # 检查是否使用新的分页参数
        if 'page' in request.args:
            # 新的分页API
            page = int(request.args.get('page', 1))
            per_page = min(int(request.args.get('per_page', 50)), 100)
            
            # 筛选参数
            subreddit = request.args.get('subreddit')
            push_status = request.args.get('push_status')
            order_by = request.args.get('order_by', 'created_utc DESC')
            
            # 计算偏移量
            offset = (page - 1) * per_page
            
            # 获取总数
            total = db.get_posts_count(subreddit, push_status)
            
            # 获取分页数据
            posts = db.get_posts_paginated(subreddit, offset, per_page, push_status, order_by)
            
            # 计算总页数
            import math
            total_pages = math.ceil(total / per_page) if total > 0 else 1
            
            return jsonify({
                'success': True,
                'posts': posts,
                'pagination': {
                    'page': page,
                    'per_page': per_page,
                    'total': total,
                    'total_pages': total_pages,
                    'has_next': page < total_pages,
                    'has_prev': page > 1
                }
            })
        else:
            # 兼容旧的API（使用limit参数）
            subreddit = request.args.get('subreddit')
            limit = min(int(request.args.get('limit', 100)), 1000)
            push_status = request.args.get('push_status')
            order_by = request.args.get('order_by', 'created_utc DESC')
            
            posts = db.get_posts(subreddit, limit, push_status, order_by)
            
            # 获取符合条件的总数（不受limit限制）
            total_count = db.get_posts_count(subreddit, push_status)
            
            return jsonify({
                'success': True,
                'posts': posts,
                'count': total_count  # 返回数据库中符合条件的总数，而不是返回的帖子数量
            })
        
    except Exception as e:
        logger.error(f"获取帖子列表失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/subreddits', methods=['GET'])
def get_subreddits():
    """获取所有subreddit列表"""
    try:
        subreddits = db.get_subreddits()
        
        return jsonify({
            'success': True,
            'subreddits': subreddits
        })
        
    except Exception as e:
        logger.error(f"获取subreddit列表失败: {e}")
        return jsonify({'error': str(e)}), 500

# ==================== 搜索API ====================

@app.route('/api/search/posts', methods=['POST'])
def api_search_posts():
    """搜索帖子 - 支持单个subreddit、多个subreddit或全站搜索（用户隔离）"""
    try:
        # 获取当前用户
        user = get_current_user(db)
        if not user:
            return jsonify({
                'success': False,
                'error': '未登录',
                'code': 'UNAUTHORIZED'
            }), 401
        
        user_id = user['user_id']
        
        # 获取用户配置（优先用户配置，否则使用默认配置）
        user_config = db.get_user_config(user_id)
        if user_config and user_config.get('reddit'):
            reddit_config = user_config.get('reddit', {})
            logger.info(f"使用用户 {user['email']} 的自定义Reddit配置")
        else:
            config_manager.load_config()
            reddit_config = config_manager.config.get('reddit', {})
            logger.info(f"用户 {user['email']} 使用默认Reddit配置")
        
        if not reddit_config.get('client_id') or not reddit_config.get('client_secret'):
            return jsonify({'error': 'Reddit配置不完整'}), 400
        
        # 创建临时爬虫实例（需要包含crawler配置）
        # 注意：每次搜索都创建新实例以支持用户隔离配置
        config_manager.load_config()
        temp_config = {
            'reddit': reddit_config,
            'crawler': config_manager.config.get('crawler', {})
        }
        
        # 添加重试机制，避免云服务器环境下的初始化失败
        max_init_retries = 2
        user_crawler = None
        for retry in range(max_init_retries):
            try:
                user_crawler = RedditCrawler(temp_config)
                logger.info(f"✅ Reddit爬虫实例创建成功 (尝试 {retry + 1}/{max_init_retries})")
                break
            except Exception as init_error:
                logger.warning(f"⚠️ Reddit爬虫实例创建失败 (尝试 {retry + 1}/{max_init_retries}): {init_error}")
                if retry < max_init_retries - 1:
                    import time
                    time.sleep(1)  # 等待1秒后重试
                else:
                    raise Exception(f"无法初始化Reddit爬虫: {str(init_error)}")
        
        data = request.json
        query = data.get('query', '').strip()
        
        if not query:
            return jsonify({'error': '请输入搜索关键词'}), 400
        
        # 搜索参数
        search_type = data.get('search_type', 'subreddit')  # subreddit, global, multiple
        subreddit_names = data.get('subreddit_names', [])
        sort = data.get('sort', 'relevance')
        time_filter = data.get('time_filter', 'all')
        limit = min(int(data.get('limit', 100)), 500)
        syntax = data.get('syntax', 'lucene')
        save_results = data.get('save_results', True)  # 默认保存搜索结果
        
        logger.info(f"🔍 用户 {user['email']} 搜索请求: type={search_type}, query='{query}', limit={limit}, syntax={syntax}")
        
        posts = []
        search_target = ''
        
        try:
            if search_type == 'global':
                # 全站搜索
                logger.info(f"开始全站搜索: query='{query}'")
                posts = user_crawler.search_posts_global(
                    query=query,
                    sort=sort,
                    time_filter=time_filter,
                    limit=limit,
                    syntax=syntax
                )
                search_target = 'all (全站搜索)'
            elif search_type == 'multiple' and subreddit_names:
                # 多subreddit搜索
                logger.info(f"开始多subreddit搜索: subreddits={subreddit_names}, query='{query}'")
                posts = user_crawler.search_posts_multiple_subreddits(
                    subreddit_names=subreddit_names,
                    query=query,
                    sort=sort,
                    time_filter=time_filter,
                    limit=limit,
                    syntax=syntax
                )
                search_target = '+'.join(subreddit_names)
            elif search_type == 'subreddit' and subreddit_names:
                # 单个subreddit搜索
                subreddit = subreddit_names[0] if subreddit_names else 'all'
                logger.info(f"开始单个subreddit搜索: r/{subreddit}, query='{query}'")
                posts = user_crawler.search_posts(
                    subreddit_name=subreddit,
                    query=query,
                    sort=sort,
                    time_filter=time_filter,
                    limit=limit,
                    syntax=syntax
                )
                search_target = subreddit
            else:
                return jsonify({'error': '搜索参数不完整'}), 400
        except Exception as search_error:
            error_msg = str(search_error)
            logger.error(f"❌ 搜索执行失败: {error_msg}")
            logger.error(traceback.format_exc())
            # 提供更友好的错误信息
            if 'timeout' in error_msg.lower() or 'timed out' in error_msg.lower():
                return jsonify({
                    'error': f'搜索超时，请稍后重试或减少搜索数量。错误详情: {error_msg}'
                }), 500
            elif 'too many requests' in error_msg.lower() or 'rate limit' in error_msg.lower():
                return jsonify({
                    'error': 'Reddit API请求过于频繁，请稍后重试'
                }), 429
            else:
                return jsonify({
                    'error': f'搜索失败: {error_msg}'
                }), 500
        
        # 保存搜索结果到数据库（带user_id）
        new_count = 0
        updated_count = 0
        if save_results and posts:
            new_count, updated_count = db.save_posts_batch(posts, user_id=user_id)
            logger.info(f"保存了 {new_count} 个新帖子到数据库")
        
        # 记录搜索历史（保存到爬取历史表）
        db.record_crawl_history(
            subreddit=search_target,
            crawl_type='keyword_search',  # 新类型：关键词搜索
            posts_found=len(posts),
            new_posts=new_count,
            updated_posts=updated_count,
            comments_crawled=0,
            success=True,
            user_id=user_id,
            search_keyword=query  # 需要添加这个字段
        )
        
        return jsonify({
            'success': True,
            'message': f'搜索完成，找到 {len(posts)} 个结果',
            'query': query,
            'search_type': search_type,
            'search_target': search_target,
            'posts_found': len(posts),
            'new_posts_saved': new_count,
            'updated_posts': updated_count,
            'posts': posts
        })
        
    except Exception as e:
        logger.error(f"搜索失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/search/subreddits', methods=['POST'])
def api_search_subreddits():
    """搜索subreddit名称"""
    if not reddit_crawler:
        return jsonify({'error': 'Reddit爬虫未初始化'}), 500
    
    try:
        data = request.json
        query = data.get('query', '').strip()
        limit = min(int(data.get('limit', 25)), 100)
        
        if not query:
            return jsonify({'error': '请输入搜索关键词'}), 400
        
        logger.info(f"🔍 搜索subreddit: '{query}'")
        
        subreddits = reddit_crawler.search_subreddits(query, limit)
        
        return jsonify({
            'success': True,
            'message': f'找到 {len(subreddits)} 个subreddit',
            'query': query,
            'subreddits_found': len(subreddits),
            'subreddits': subreddits
        })
        
    except Exception as e:
        logger.error(f"搜索subreddit失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/test-crawl-history', methods=['GET'])
def test_crawl_history():
    """测试爬取历史API"""
    return jsonify({
        'success': True,
        'message': '爬取历史API测试成功',
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/subreddit-stats', methods=['GET'])
def get_subreddit_stats():
    """获取Subreddit统计信息"""
    try:
        subreddit = request.args.get('subreddit')
        
        if not subreddit:
            # 获取所有subreddit的统计
            stats = db.get_all_subreddit_stats()
        else:
            # 获取特定subreddit的统计
            stats = db.get_subreddit_stats(subreddit)
        
        return jsonify({
            'success': True,
            'stats': stats
        })
        
    except Exception as e:
        logger.error(f"获取subreddit统计失败: {e}")
        return jsonify({'error': str(e)}), 500

# ==================== 数据删除API ====================

@app.route('/api/posts/batch-delete', methods=['POST'])
def delete_posts():
    """删除指定的帖子"""
    try:
        data = request.json
        post_ids = data.get('post_ids', [])
        
        if not post_ids:
            return jsonify({'error': '请指定要删除的帖子ID'}), 400
        
        # 调用数据库删除方法
        deleted_count = db.delete_posts(post_ids)
        
        if deleted_count > 0:
            logger.info(f"成功删除 {deleted_count} 个帖子")
            return jsonify({
                'success': True,
                'message': f'成功删除 {deleted_count} 个帖子',
                'deleted_count': deleted_count
            })
        else:
            return jsonify({
                'success': False,
                'message': '没有找到要删除的帖子'
            }), 404
            
    except Exception as e:
        logger.error(f"删除帖子失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/posts/<post_id>', methods=['GET'])
def get_post_detail(post_id):
    """获取帖子详情"""
    try:
        post = db.get_post_by_id(post_id)
        if not post:
            return jsonify({'error': '帖子不存在'}), 404
        
        # 获取评论
        comments = db.get_post_comments(post_id)
        
        return jsonify({
            'success': True,
            'post': post,
            'comments': comments,
            'comments_count': len(comments)
        })
        
    except Exception as e:
        logger.error(f"获取帖子详情失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/posts/<post_id>/comments', methods=['POST'])
def crawl_post_comments(post_id):
    """单独爬取帖子评论"""
    if not reddit_crawler:
        return jsonify({'error': 'Reddit爬虫未初始化'}), 500
    
    try:
        # 检查帖子是否存在
        post = db.get_post_by_id(post_id)
        if not post:
            return jsonify({'error': '帖子不存在'}), 404
        
        # 爬取评论
        comments = reddit_crawler.get_all_comments(post_id)
        
        if comments:
            saved_count = db.save_comments(post_id, comments)
            return jsonify({
                'success': True,
                'message': f'成功爬取 {len(comments)} 条评论',
                'comments_count': len(comments),
                'saved_count': saved_count
            })
        else:
            return jsonify({
                'success': True,
                'message': '该帖子没有评论',
                'comments_count': 0
            })
            
    except Exception as e:
        logger.error(f"爬取帖子评论失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/posts/<post_id>/delete', methods=['DELETE'])
def delete_single_post(post_id):
    """删除单个帖子"""
    try:
        if not post_id:
            return jsonify({'error': '请指定要删除的帖子ID'}), 400
        
        # 调用数据库删除方法
        success = db.delete_post(post_id)
        
        if success:
            logger.info(f"成功删除帖子: {post_id}")
            return jsonify({
                'success': True,
                'message': '帖子删除成功'
            })
        else:
            return jsonify({
                'success': False,
                'message': '没有找到要删除的帖子'
            }), 404
            
    except Exception as e:
        logger.error(f"删除帖子失败: {e}")
        return jsonify({'error': str(e)}), 500

# ==================== 推送API ====================

@app.route('/api/push/test', methods=['POST'])
def test_feishu_push():
    """测试飞书推送（使用当前用户配置）"""
    try:
        # 获取当前用户
        user = get_current_user(db)
        if not user:
            return jsonify({
                'success': False,
                'error': '未登录',
                'code': 'UNAUTHORIZED'
            }), 401
        
        # 获取用户配置
        user_config = db.get_user_config(user['user_id'])
        if not user_config or not user_config.get('feishu'):
            return jsonify({'error': '飞书配置不存在'}), 400
        
        feishu_config = user_config.get('feishu', {})
        if not feishu_config.get('enabled') or not feishu_config.get('webhook_url'):
            return jsonify({'error': '飞书推送未启用或Webhook未配置'}), 400
        
        # 创建临时推送器实例
        temp_config = {'feishu': feishu_config}
        temp_pusher = FeishuPushManager(temp_config)
        
        result = temp_pusher.test_connection()
        return jsonify({
            'success': result.success,
            'message': result.message,
            'error': result.error
        })
    except Exception as e:
        logger.error(f"测试飞书推送失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/push/single/<post_id>', methods=['POST'])
def push_single_post(post_id):
    """推送单个帖子（使用当前用户配置）"""
    try:
        # 获取当前用户
        user = get_current_user(db)
        if not user:
            return jsonify({
                'success': False,
                'error': '未登录',
                'code': 'UNAUTHORIZED'
            }), 401
        
        user_id = user['user_id']
        
        # 获取用户配置
        user_config = db.get_user_config(user_id)
        if not user_config or not user_config.get('feishu'):
            return jsonify({'error': '飞书配置不存在'}), 400
        
        feishu_config = user_config.get('feishu', {})
        if not feishu_config.get('webhook_url'):
            return jsonify({'error': 'Webhook未配置'}), 400
        
        # 获取帖子和评论
        post = db.get_post_by_id(post_id)
        if not post:
            return jsonify({'error': '帖子不存在'}), 404
        
        # 验证帖子是否属于当前用户
        # 注意：user_id=0 表示历史数据（用户系统之前的数据），允许所有用户推送
        post_user_id = post.get('user_id', 0)
        if post_user_id != 0 and post_user_id != user_id:
            return jsonify({'error': '无权限推送此帖子'}), 403
        
        comments = db.get_post_comments(post_id)
        
        # 手动推送时强制启用（用户明确点击了推送按钮）
        push_feishu_config = feishu_config.copy()
        push_feishu_config['enabled'] = True
        
        # 创建临时推送器实例并推送
        temp_config = {'feishu': push_feishu_config}
        temp_pusher = FeishuPushManager(temp_config)
        result = temp_pusher.push_post_with_comments(post, comments)
        
        # 更新推送状态
        if result.success:
            db.update_push_status(post_id, 'pushed')
            # 记录推送日志
            db.record_push_log(user_id, post_id, 'single', 'success')
        else:
            db.update_push_status(post_id, 'failed', error=result.error)
            # 记录推送日志
            db.record_push_log(user_id, post_id, 'single', 'failed', error=result.error)
        
        return jsonify({
            'success': result.success,
            'message': result.message,
            'error': result.error
        })
        
    except Exception as e:
        logger.error(f"推送单个帖子失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/push/all', methods=['POST'])
def push_all_pending():
    """一键推送所有待推送帖子（使用当前用户配置，仅推送当前用户的帖子）"""
    try:
        # 获取当前用户
        user = get_current_user(db)
        if not user:
            return jsonify({
                'success': False,
                'error': '未登录',
                'code': 'UNAUTHORIZED'
            }), 401
        
        user_id = user['user_id']
        
        # 获取用户配置
        user_config = db.get_user_config(user_id)
        if not user_config or not user_config.get('feishu'):
            return jsonify({'error': '飞书配置不存在'}), 400
        
        feishu_config = user_config.get('feishu', {})
        if not feishu_config.get('webhook_url'):
            return jsonify({'error': 'Webhook未配置'}), 400
        
        data = request.json or {}
        # 支持按subreddit筛选推送
        subreddit = data.get('subreddit')
        limit = data.get('limit')
        if limit:
            limit = int(limit)
        else:
            limit = None  # None表示获取所有
        
        # 获取待推送帖子（仅当前用户，支持subreddit筛选）
        pending_posts = db.get_pending_posts_by_subreddit(subreddit, limit, user_id=user_id)
        
        if not pending_posts:
            return jsonify({
                'success': True,
                'message': '没有待推送的帖子',
                'pushed_count': 0,
                'total_count': 0
            })
        
        # 准备推送数据
        posts_and_comments = []
        for post in pending_posts:
            comments = db.get_post_comments(post['id'])
            posts_and_comments.append((post, comments))
        
        # 手动推送时强制启用
        push_feishu_config = feishu_config.copy()
        push_feishu_config['enabled'] = True
        
        # 创建临时推送器实例并批量推送
        temp_config = {'feishu': push_feishu_config}
        temp_pusher = FeishuPushManager(temp_config)
        results = temp_pusher.push_posts_batch(posts_and_comments)
        
        # 更新推送状态并记录日志
        success_count = 0
        for result in results:
            if result.post_id:
                if result.success:
                    db.update_push_status(result.post_id, 'pushed')
                    db.record_push_log(user_id, result.post_id, 'batch', 'success')
                    success_count += 1
                else:
                    db.update_push_status(result.post_id, 'failed', error=result.error)
                    db.record_push_log(user_id, result.post_id, 'batch', 'failed', error=result.error)
        
        return jsonify({
            'success': True,
            'message': f'批量推送完成',
            'pushed_count': success_count,
            'total_count': len(pending_posts),
            'failed_count': len(pending_posts) - success_count
        })
        
    except Exception as e:
        logger.error(f"批量推送失败: {e}")
        return jsonify({'error': str(e)}), 500

# ==================== 主题管理API ====================

@app.route('/api/themes/list', methods=['GET'])
def get_themes_list():
    """获取所有主题配置"""
    try:
        themes = db.get_all_themes()
        return jsonify({
            'success': True,
            'themes': themes
        })
    except Exception as e:
        logger.error(f"获取主题列表失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/datacenter/theme-stats', methods=['GET'])
def get_theme_stats():
    """获取主题统计信息"""
    try:
        stats = db.get_theme_stats()
        return jsonify(stats)
    except Exception as e:
        logger.error(f"获取主题统计失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/datacenter/theme/<theme_id>', methods=['GET'])
def get_theme_data(theme_id):
    """获取特定主题的数据"""
    try:
        # 获取查询参数
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        subreddits = request.args.get('subreddits', '').split(',') if request.args.get('subreddits') else None
        
        # 清理空字符串
        if subreddits:
            subreddits = [s.strip() for s in subreddits if s.strip()]
        
        data = db.get_theme_data(theme_id, page, per_page, subreddits)
        return jsonify(data)
    except Exception as e:
        logger.error(f"获取主题数据失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/themes/switch', methods=['POST'])
def switch_theme():
    """切换主题并保存用户偏好"""
    try:
        data = request.get_json()
        theme_id = data.get('theme_id')
        user_id = data.get('user_id', 'default')
        
        if not theme_id:
            return jsonify({'error': '主题ID不能为空'}), 400
        
        # 验证主题是否存在
        themes = db.get_all_themes()
        theme_exists = any(theme['theme_id'] == theme_id for theme in themes)
        
        if not theme_exists:
            return jsonify({'error': '主题不存在或已禁用'}), 404
        
        # 保存用户偏好
        success = db.save_user_theme_preference(user_id, theme_id)
        
        if success:
            return jsonify({
                'success': True,
                'message': f'已切换到主题: {theme_id}',
                'theme_id': theme_id
            })
        else:
            return jsonify({'error': '保存主题偏好失败'}), 500
            
    except Exception as e:
        logger.error(f"切换主题失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/themes/preferences', methods=['GET'])
def get_theme_preferences():
    """获取用户主题偏好"""
    try:
        user_id = request.args.get('user_id', 'default')
        preferences = db.get_user_theme_preferences(user_id)
        
        return jsonify({
            'success': True,
            'preferences': preferences
        })
    except Exception as e:
        logger.error(f"获取主题偏好失败: {e}")
        return jsonify({'error': str(e)}), 500

# ==================== 配置管理API ====================

@app.route('/api/config/reddit', methods=['POST'])
def update_reddit_config():
    """更新Reddit API配置"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': '请求数据为空'}), 400
        
        # 更新配置
        config['reddit'] = {
            'client_id': data.get('client_id', ''),
            'client_secret': data.get('client_secret', ''),
            'user_agent': data.get('user_agent', '')
        }
        
        # 保存到文件
        save_config_to_file()
        
        # 重新初始化Reddit爬虫
        global reddit_crawler
        if config['reddit'].get('client_id'):
            reddit_crawler = RedditCrawler(config)
            logger.info("Reddit爬虫重新初始化成功")
        
        return jsonify({'success': True, 'message': 'Reddit配置更新成功'})
        
    except Exception as e:
        logger.error(f"更新Reddit配置失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/config/feishu', methods=['POST'])
def update_feishu_config():
    """更新飞书推送配置（兼容旧前端，重定向到新API）"""
    try:
        # 获取当前用户
        user = get_current_user(db)
        if not user:
            return jsonify({
                'success': False,
                'error': '未登录',
                'code': 'UNAUTHORIZED'
            }), 401
        
        user_id = user['user_id']
        
        data = request.get_json()
        if not data:
            return jsonify({'error': '请求数据为空'}), 400
        
        # 构造飞书配置
        feishu_config = {
            'webhook_url': data.get('webhook_url', ''),
            'enabled': data.get('enabled', False)
        }
        
        # 保存到数据库
        success = db.save_user_config(user_id, 'feishu', feishu_config)
        
        if success:
            logger.info(f"用户 {user['email']} 的飞书配置已保存")
            return jsonify({'success': True, 'message': '飞书配置更新成功'})
        else:
            return jsonify({'success': False, 'error': '保存配置失败'}), 500
        
    except Exception as e:
        logger.error(f"更新飞书配置失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/config/scheduler', methods=['POST'])
def update_scheduler_config():
    """更新定时任务配置"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': '请求数据为空'}), 400
        
        # 更新配置
        config['scheduler'] = {
            'enabled': data.get('enabled', True),
            'incremental_interval_hours': data.get('incremental_interval_hours', 1),
            'auto_start': data.get('auto_start', False),
            'max_concurrent_tasks': data.get('max_concurrent_tasks', 3)
        }
        
        # 保存到文件
        save_config_to_file()
        
        # 重新初始化任务调度器
        global task_scheduler
        if config['scheduler'].get('enabled'):
            task_scheduler = TaskScheduler(config, reddit_crawler, feishu_pusher, db)
            task_scheduler.start()
            logger.info("任务调度器重新初始化成功")
        
        return jsonify({'success': True, 'message': '定时任务配置更新成功'})
        
    except Exception as e:
        logger.error(f"更新定时任务配置失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/config/system', methods=['POST'])
def update_system_config():
    """更新系统配置"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': '请求数据为空'}), 400
        
        # 更新配置
        config['system'] = {
            'log_level': data.get('log_level', 'INFO'),
            'data_retention_days': data.get('data_retention_days', 30),
            'auto_backup': data.get('auto_backup', 'weekly'),
            'max_cache_size': data.get('max_cache_size', 100)
        }
        
        # 保存到文件
        save_config_to_file()
        
        return jsonify({'success': True, 'message': '系统配置更新成功'})
        
    except Exception as e:
        logger.error(f"更新系统配置失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/config/export', methods=['GET'])
def export_config():
    """导出配置文件"""
    try:
        from flask import send_file
        import tempfile
        
        # 创建临时文件
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
            temp_path = f.name
        
        return send_file(
            temp_path,
            as_attachment=True,
            download_name=f'reddit-crawler-config-{datetime.now().strftime("%Y%m%d")}.json',
            mimetype='application/json'
        )
        
    except Exception as e:
        logger.error(f"导出配置失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/posts/export/excel', methods=['GET'])
def export_posts_excel():
    """导出帖子数据为Excel文件"""
    try:
        from flask import send_file
        import tempfile
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter
        
        # 获取查询参数
        subreddit = request.args.get('subreddit')
        push_status = request.args.get('push_status')
        limit = int(request.args.get('limit', 1000))  # 默认最多1000条
        
        # 获取帖子数据
        posts = db.get_posts(subreddit=subreddit, push_status=push_status, limit=limit)
        
        if not posts:
            return jsonify({'error': '没有找到要导出的数据'}), 404
        
        # 创建Excel工作簿
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Reddit帖子数据"
        
        # 设置表头
        headers = [
            '帖子ID', '标题', '内容', '作者', '子版块', '发布时间', 
            '热度', '支持率', '评论数', '推送状态', '爬取时间', 
            'Reddit链接', '主题标签'
        ]
        
        # 设置表头样式
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center")
        
        # 写入表头
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
        
        # 写入数据
        for row, post in enumerate(posts, 2):
            # 格式化时间
            created_time = datetime.fromtimestamp(post['created_utc']).strftime('%Y-%m-%d %H:%M:%S')
            crawled_time = post.get('first_crawled_at', '')
            if crawled_time:
                try:
                    crawled_time = datetime.fromisoformat(crawled_time.replace('Z', '+00:00')).strftime('%Y-%m-%d %H:%M:%S')
                except:
                    crawled_time = str(crawled_time)
            
            # 格式化推送状态
            status_map = {
                'pending': '待推送',
                'pushed': '已推送', 
                'failed': '推送失败'
            }
            push_status_text = status_map.get(post.get('push_status', 'pending'), '待推送')
            
            # 格式化支持率
            upvote_ratio = f"{post.get('upvote_ratio', 0) * 100:.1f}%"
            
            # 构建Reddit链接
            reddit_link = f"https://reddit.com{post.get('permalink', '')}"
            
            # 写入行数据
            row_data = [
                post.get('id', ''),
                post.get('title', ''),
                post.get('content', ''),
                post.get('author', ''),
                f"r/{post.get('subreddit', '')}",
                created_time,
                post.get('score', 0),
                upvote_ratio,
                post.get('num_comments', 0),
                push_status_text,
                crawled_time,
                reddit_link,
                post.get('theme_tag', 'default')
            ]
            
            for col, value in enumerate(row_data, 1):
                ws.cell(row=row, column=col, value=value)
        
        # 设置列宽
        column_widths = [15, 50, 80, 15, 15, 20, 10, 10, 10, 12, 20, 60, 15]
        for i, width in enumerate(column_widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = width
        
        # 设置边框
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        for row in ws.iter_rows(min_row=1, max_row=len(posts)+1, min_col=1, max_col=len(headers)):
            for cell in row:
                cell.border = thin_border
        
        # 设置文本换行
        for row in ws.iter_rows(min_row=2, max_row=len(posts)+1, min_col=2, max_col=3):
            for cell in row:
                cell.alignment = Alignment(wrap_text=True, vertical="top")
        
        # 保存到临时文件
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp_file:
            wb.save(tmp_file.name)
            temp_path = tmp_file.name
        
        # 生成文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"reddit-posts-{timestamp}.xlsx"
        
        logger.info(f"Excel导出成功: {len(posts)} 条记录")
        
        return send_file(
            temp_path,
            as_attachment=True,
            download_name=filename,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        
    except Exception as e:
        logger.error(f"Excel导出失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/config/import', methods=['POST'])
def import_config():
    """导入配置文件"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': '请求数据为空'}), 400
        
        # 验证配置格式
        required_sections = ['reddit', 'feishu', 'crawler']
        for section in required_sections:
            if section not in data:
                return jsonify({'error': f'配置文件缺少必要部分: {section}'}), 400
        
        # 更新全局配置
        global config
        config.update(data)
        
        # 保存到文件
        save_config_to_file()
        
        # 重新初始化服务
        init_services()
        
        return jsonify({'success': True, 'message': '配置导入成功'})
        
    except Exception as e:
        logger.error(f"导入配置失败: {e}")
        return jsonify({'error': str(e)}), 500

# ==================== 测试API ====================

@app.route('/api/test/reddit', methods=['GET'])
def test_reddit_api():
    """测试Reddit API连接（优先使用用户配置，否则使用默认配置）"""
    try:
        # 获取当前用户
        user = get_current_user(db)
        if not user:
            return jsonify({
                'success': False,
                'error': '未登录',
                'code': 'UNAUTHORIZED'
            }), 401
        
        # 获取用户配置
        user_config = db.get_user_config(user['user_id'])
        
        # 优先使用用户配置，如果没有则使用默认配置
        if user_config and user_config.get('reddit'):
            reddit_config = user_config.get('reddit', {})
            config_source = '自定义配置'
        else:
            # 使用默认配置
            config_manager.load_config()
            reddit_config = config_manager.config.get('reddit', {})
            config_source = '默认配置'
        
        # 验证配置完整性
        if not reddit_config.get('client_id') or not reddit_config.get('client_secret'):
            return jsonify({'error': f'Reddit配置不完整（使用{config_source}）'}), 400
        
        # 创建临时爬虫实例测试（需要包含crawler配置）
        config_manager.load_config()
        temp_config = {
            'reddit': reddit_config,
            'crawler': config_manager.config.get('crawler', {})
        }
        temp_crawler = RedditCrawler(temp_config)
        test_result = temp_crawler.test_connection()
        
        if test_result:
            return jsonify({
                'success': True, 
                'message': f'Reddit API连接正常（使用{config_source}）',
                'config_source': config_source
            })
        else:
            return jsonify({'error': f'Reddit API连接失败（使用{config_source}）'}), 500
            
    except Exception as e:
        logger.error(f"测试Reddit API失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/test/feishu', methods=['POST'])
def test_feishu_webhook():
    """测试飞书Webhook（使用当前用户配置）"""
    try:
        # 获取当前用户
        user = get_current_user(db)
        if not user:
            return jsonify({
                'success': False,
                'error': '未登录',
                'code': 'UNAUTHORIZED'
            }), 401
        
        data = request.get_json()
        if not data or not data.get('message'):
            return jsonify({'error': '测试消息不能为空'}), 400
        
        # 获取用户配置
        user_config = db.get_user_config(user['user_id'])
        if not user_config or not user_config.get('feishu'):
            return jsonify({'error': '飞书配置不存在'}), 400
        
        feishu_config = user_config.get('feishu', {})
        if not feishu_config.get('webhook_url'):
            return jsonify({'error': '飞书Webhook URL未配置'}), 400
        
        # 测试时强制启用（忽略enabled状态）
        test_feishu_config = feishu_config.copy()
        test_feishu_config['enabled'] = True
        
        # 创建临时推送器实例测试
        temp_config = {'feishu': test_feishu_config}
        temp_pusher = FeishuPushManager(temp_config)
        test_result = temp_pusher.send_test_message(data['message'])
        
        if test_result:
            return jsonify({'success': True, 'message': '飞书Webhook测试成功'})
        else:
            return jsonify({'error': '飞书Webhook测试失败'}), 500
            
    except Exception as e:
        logger.error(f"测试飞书Webhook失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/test/scheduler', methods=['GET'])
def test_scheduler_config():
    """测试定时任务配置"""
    try:
        scheduler_config = config.get('scheduler', {})
        
        # 检查配置
        if not scheduler_config.get('enabled'):
            return jsonify({'success': True, 'message': '定时任务已禁用'})
        
        # 检查必要配置
        if not scheduler_config.get('incremental_interval_hours'):
            return jsonify({'error': '缺少增量爬取间隔配置'}), 400
        
        # 检查任务调度器状态
        if task_scheduler:
            return jsonify({'success': True, 'message': '定时任务配置测试成功，调度器运行正常'})
        else:
            return jsonify({'error': '任务调度器未初始化'}), 500
            
    except Exception as e:
        logger.error(f"测试定时任务配置失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/services/reinit', methods=['POST'])
def reinit_services():
    """重新初始化服务"""
    try:
        global reddit_crawler, feishu_pusher, task_scheduler
        
        logger.info("开始重新初始化服务...")
        
        # 重新加载配置
        load_config()
        
        # 重新初始化服务
        init_services()
        
        # 返回服务状态
        return jsonify({
            'success': True,
            'message': '服务重新初始化完成',
            'services': {
                'reddit_crawler': reddit_crawler is not None,
                'feishu_pusher': feishu_pusher is not None,
                'task_scheduler': task_scheduler is not None
            }
        })
        
    except Exception as e:
        logger.error(f"重新初始化服务失败: {e}")
        return jsonify({'error': str(e)}), 500

# ==================== 飞书推送管理API ====================

@app.route('/api/feishu/settings', methods=['POST'])
def update_feishu_settings():
    """更新飞书推送设置"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': '请求数据为空'}), 400
        
        # 更新配置
        config['feishu'].update({
            'webhook_url': data.get('webhook_url', ''),
            'enabled': data.get('enabled', False)
        })
        
        # 保存到文件
        save_config_to_file()
        
        # 重新初始化飞书推送
        global feishu_pusher
        if config['feishu'].get('webhook_url'):
            feishu_pusher = FeishuPushManager(config)
            logger.info("飞书推送重新初始化成功")
        
        return jsonify({'success': True, 'message': '飞书推送设置更新成功'})
        
    except Exception as e:
        logger.error(f"更新飞书推送设置失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/feishu/test', methods=['POST'])
def test_feishu_connection():
    """测试飞书连接"""
    try:
        data = request.get_json()
        if not data or not data.get('message'):
            return jsonify({'error': '测试消息不能为空'}), 400
        
        if not feishu_pusher:
            return jsonify({'error': '飞书推送器未初始化'}), 400
        
        # 发送测试消息
        test_result = feishu_pusher.send_test_message(data['message'])
        
        if test_result:
            return jsonify({'success': True, 'message': '飞书连接测试成功'})
        else:
            return jsonify({'error': '飞书连接测试失败'}), 500
            
    except Exception as e:
        logger.error(f"测试飞书连接失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/feishu/process-queue', methods=['POST'])
def process_push_queue():
    """处理推送队列"""
    try:
        if not feishu_pusher:
            return jsonify({'error': '飞书推送器未初始化'}), 400
        
        # 处理队列
        result = feishu_pusher.process_queue()
        
        return jsonify({
            'success': True,
            'message': '队列处理完成',
            'success_count': result.get('success_count', 0),
            'failed_count': result.get('failed_count', 0)
        })
        
    except Exception as e:
        logger.error(f"处理推送队列失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/feishu/clear-queue', methods=['POST'])
def clear_push_queue():
    """清空推送队列"""
    try:
        if not feishu_pusher:
            return jsonify({'error': '飞书推送器未初始化'}), 400
        
        # 清空队列
        result = feishu_pusher.clear_queue()
        
        return jsonify({
            'success': True,
            'message': '推送队列已清空',
            'cleared_count': result.get('cleared_count', 0)
        })
        
    except Exception as e:
        logger.error(f"清空推送队列失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/feishu/clear-history', methods=['POST'])
def clear_push_history():
    """清理推送历史"""
    try:
        # 清理推送历史记录
        cleared_count = db.clear_push_history()
        
        return jsonify({
            'success': True,
            'message': '推送历史已清理',
            'cleared_count': cleared_count
        })
        
    except Exception as e:
        logger.error(f"清理推送历史失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/feishu/push-settings', methods=['POST'])
def update_push_settings():
    """更新推送设置"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': '请求数据为空'}), 400
        
        # 更新推送设置
        config['push_settings'] = {
            'push_interval': data.get('push_interval', 5),
            'max_retries': data.get('max_retries', 3),
            'auto_retry_failed': data.get('auto_retry_failed', False),
            'push_notifications': data.get('push_notifications', False)
        }
        
        # 保存到文件
        save_config_to_file()
        
        return jsonify({'success': True, 'message': '推送设置更新成功'})
        
    except Exception as e:
        logger.error(f"更新推送设置失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/config/ports', methods=['GET'])
def get_port_config():
    """获取端口配置"""
    try:
        # 读取端口配置文件
        ports_config_path = Path('config/ports.json')
        
        if ports_config_path.exists():
            with open(ports_config_path, 'r', encoding='utf-8') as f:
                ports_config = json.load(f)
        else:
            # 如果配置文件不存在，返回默认配置
            ports_config = {
                "development": {
                    "backend_port": 5002,
                    "frontend_port": 8004
                },
                "production": {
                    "backend_port": 80,
                    "frontend_port": 80
                },
                "default": {
                    "backend_port": 5002,
                    "frontend_port": 8004
                }
            }
        
        # 检测当前环境
        is_development = os.getenv('ENVIRONMENT', 'development') == 'development'
        environment = 'development' if is_development else 'production'
        
        # 返回当前环境的端口配置
        current_config = ports_config.get(environment, ports_config['default'])
        
        # 环境变量优先级最高
        if os.getenv('BACKEND_PORT'):
            current_config['backend_port'] = int(os.getenv('BACKEND_PORT'))
        if os.getenv('FRONTEND_PORT'):
            current_config['frontend_port'] = int(os.getenv('FRONTEND_PORT'))
        
        return jsonify({
            'success': True,
            'environment': environment,
            'ports': current_config,
            'all_configs': ports_config
        })
        
    except Exception as e:
        logger.error(f"获取端口配置失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'ports': {
                'backend_port': int(os.getenv('BACKEND_PORT', '5002')),
                'frontend_port': int(os.getenv('FRONTEND_PORT', '8004'))
            }
        })

@app.route('/api/feishu/history', methods=['GET'])
def get_push_history():
    """获取推送历史"""
    try:
        filter_type = request.args.get('filter', 'all')
        limit = min(int(request.args.get('limit', 50)), 200)
        
        # 从数据库获取推送历史
        history = db.get_push_history(filter_type, limit)
        
        return jsonify({
            'success': True,
            'history': history
        })
        
    except Exception as e:
        logger.error(f"获取推送历史失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/feishu/queue', methods=['GET'])
def get_push_queue():
    """获取推送队列"""
    try:
        if not feishu_pusher:
            return jsonify({'error': '飞书推送器未初始化'}), 400
        
        # 获取队列内容
        queue = feishu_pusher.get_queue()
        
        return jsonify({
            'success': True,
            'queue': queue
        })
        
    except Exception as e:
        logger.error(f"获取推送队列失败: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/feishu/stats', methods=['GET'])
def get_push_stats():
    """获取推送统计"""
    try:
        # 从数据库获取推送统计
        stats = db.get_push_stats()
        
        return jsonify({
            'success': True,
            'stats': stats
        })
        
    except Exception as e:
        logger.error(f"获取推送统计失败: {e}")
        return jsonify({'error': str(e)}), 500


# ==================== 静态文件服务 ====================

@app.route('/')
def index():
    """返回前端页面"""
    return send_from_directory('../frontend', 'index.html')

@app.route('/<path:filename>')
def static_files(filename):
    """服务静态文件"""
    return send_from_directory('../frontend', filename)

# ==================== 应用启动 ====================

def create_app():
    """创建Flask应用"""
    # 确保必要目录存在
    os.makedirs('logs', exist_ok=True)
    os.makedirs('data', exist_ok=True)
    os.makedirs('exports', exist_ok=True)
    
    # 加载配置和初始化服务
    load_config()
    init_services()
    
    # 注册所有路由
    with app.app_context():
        # 这里可以添加路由注册逻辑
        pass
    
    return app

# 确保路由在应用启动前注册
@app.route('/api/crawl-history', methods=['GET'])
def get_crawl_history():
    """获取爬取历史，支持分组和详细列表（用户隔离）"""
    try:
        # 获取当前用户
        user = get_current_user(db)
        if not user:
            return jsonify({
                'success': False,
                'error': '未登录',
                'code': 'UNAUTHORIZED'
            }), 401
        
        user_id = user['user_id']
        subreddit = request.args.get('subreddit')
        limit = min(int(request.args.get('limit', 50)), 200)
        view_type = request.args.get('view', 'grouped')  # 'grouped' or 'detailed'
        
        if subreddit:
            # 获取特定subreddit的爬取历史（仅当前用户）
            history = db.get_crawl_history_by_subreddit(subreddit, limit, user_id=user_id)
        elif view_type == 'detailed':
            # 获取详细的爬取历史列表（包括搜索关键词）
            history = db.get_crawl_history_detailed(limit, user_id=user_id)
        else:
            # 获取所有爬取历史，按subreddit分组（仅当前用户）
            history = db.get_crawl_history_grouped(limit, user_id=user_id)
        
        return jsonify({
            'success': True,
            'history': history
        })
        
    except Exception as e:
        logger.error(f"获取爬取历史失败: {e}")
        return jsonify({'error': str(e)}), 500

# 在模块级别初始化应用（适用于Gunicorn等WSGI服务器）
create_app()

if __name__ == '__main__':
    # 开发模式运行
    # 从环境变量获取端口，默认5002
    port = int(os.getenv('BACKEND_PORT', '5002'))
    
    app.run(
        host='0.0.0.0',
        port=port,
        debug=False,  # 生产环境设为False
        threaded=True,
        use_reloader=False  # 禁用自动重载
    )