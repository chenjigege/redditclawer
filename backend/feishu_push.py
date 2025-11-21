"""
飞书推送模块
使用现有的JSON格式推送Reddit内容到飞书webhook
"""

import requests
import json
import time
import logging
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
import re

logger = logging.getLogger(__name__)

@dataclass
class PushResult:
    """推送结果"""
    success: bool
    message: str
    post_id: str = None
    response_data: str = None
    error: str = None

class FeishuWebhookPusher:
    def __init__(self, webhook_url: str, config: Dict = None):
        """初始化飞书推送器"""
        self.webhook_url = webhook_url
        self.config = config or {}
        self.session = requests.Session()
        self.push_count = 0
        # 自定义业务JSON webhook（统一使用JSON格式）
        cw_cfg = (self.config.get('custom_webhook') or {}) if isinstance(self.config, dict) else {}
        self.custom_enabled: bool = bool(cw_cfg.get('enabled')) and bool(cw_cfg.get('url'))
        self.custom_url: Optional[str] = cw_cfg.get('url')
        self.custom_bearer: Optional[str] = cw_cfg.get('bearer_token')
        
        # 设置请求头
        self.session.headers.update({
            'Content-Type': 'application/json',
            'User-Agent': 'RedditCrawler/1.0'
        })
    
    def is_enabled(self) -> bool:
        """检查飞书推送是否启用"""
        try:
            return bool(self.config.get('feishu', {}).get('enabled', True))
        except Exception:
            return True
    
    def push_single_post(self, post_data: Dict, comments: List[Dict] = None) -> PushResult:
        """推送单个帖子到飞书"""
        try:
            # 构建推送内容 - 使用JSON格式
            business_json = self._build_business_json(post_data, comments or [])
            
            # 发送业务JSON到webhook
            json_ok = True
            json_err = None
            json_resp_data = None
            
            if self.custom_enabled and self.custom_url:
                try:
                    self._post_custom_webhook(business_json)
                except Exception as ce:
                    json_ok = False
                    json_err = str(ce)
            elif self.webhook_url:
                # 如果没有配置custom_webhook，使用默认webhook发送JSON
                try:
                    response = self.session.post(
                        self.webhook_url,
                        json=business_json,
                        timeout=30
                    )
                    if response.status_code == 200:
                        result_data = response.json()
                        json_resp_data = json.dumps(result_data)
                        if result_data.get('code') != 0:
                            json_ok = False
                            json_err = result_data.get('msg', '未知错误')
                    else:
                        json_ok = False
                        json_err = f"HTTP {response.status_code}: {response.text}"
                except Exception as e:
                    json_ok = False
                    json_err = str(e)
            else:
                json_ok = False
                json_err = "未配置webhook URL"

            if json_ok:
                self.push_count += 1
                logger.info(f"成功推送帖子(JSON): {post_data['id']}")
                return PushResult(
                    success=True,
                    message="JSON推送成功",
                    post_id=post_data['id'],
                    response_data=json_resp_data
                )
            else:
                logger.error(f"推送失败: {post_data['id']} - {json_err}")
                return PushResult(
                    success=False,
                    message="JSON推送失败",
                    post_id=post_data['id'],
                    error=json_err
                )
                
        except requests.exceptions.Timeout:
            error_msg = "推送请求超时"
            logger.error(f"推送超时: {post_data['id']}")
            return PushResult(
                success=False,
                message=error_msg,
                post_id=post_data['id'],
                error=error_msg
            )
        except Exception as e:
            error_msg = str(e)
            logger.error(f"推送失败 {post_data['id']}: {error_msg}")
            return PushResult(
                success=False,
                message=f"推送异常: {error_msg}",
                post_id=post_data['id'],
                error=error_msg
            )
    
    def push_batch_posts(self, posts_and_comments: List[Tuple[Dict, List[Dict]]], 
                        delay_between: float = 1.0) -> List[PushResult]:
        """批量推送帖子到飞书"""
        results = []
        total_count = len(posts_and_comments)
        
        logger.info(f"开始批量推送 {total_count} 个帖子到飞书")
        
        for i, (post_data, comments) in enumerate(posts_and_comments):
            try:
                # 推送单个帖子
                result = self.push_single_post(post_data, comments)
                results.append(result)
                
                # 进度日志
                if (i + 1) % 5 == 0 or (i + 1) == total_count:
                    success_count = sum(1 for r in results if r.success)
                    logger.info(f"批量推送进度: {i + 1}/{total_count}, 成功: {success_count}")
                
                # 添加延迟避免频率限制
                if delay_between > 0 and i < total_count - 1:
                    time.sleep(delay_between)
                    
            except Exception as e:
                logger.error(f"批量推送异常 {post_data.get('id', 'unknown')}: {e}")
                results.append(PushResult(
                    success=False,
                    message=f"批量推送异常: {str(e)}",
                    post_id=post_data.get('id'),
                    error=str(e)
                ))
        
        success_count = sum(1 for r in results if r.success)
        logger.info(f"批量推送完成: {success_count}/{total_count} 成功")
        
        return results
    
    
    def _format_timestamp(self, timestamp: int) -> str:
        """格式化时间戳"""
        try:
            dt = datetime.fromtimestamp(timestamp, tz=timezone.utc)
            # 转换为本地时间 (假设UTC+8)
            local_dt = dt + timedelta(hours=8)
            return local_dt.strftime('%Y-%m-%d %H:%M:%S')
        except Exception as e:
            logger.error(f"格式化时间失败: {e}")
            return "未知时间"
    
    def _format_date_only(self, timestamp: int) -> str:
        """格式化时间戳为日期格式"""
        try:
            dt = datetime.fromtimestamp(timestamp, tz=timezone.utc)
            # 转换为本地时间 (假设UTC+8)
            local_dt = dt + timedelta(hours=8)
            return local_dt.strftime('%Y-%m-%d')
        except Exception as e:
            logger.error(f"格式化日期失败: {e}")
            return "未知日期"
    
    def _build_post_and_comments_content(self, post_data: Dict, comments: List[Dict]) -> str:
        """构建合并字段：帖子内容 + 评论内容（多行）"""
        content_lines = []

        # 帖子内容块
        post_body = (post_data.get('content') or '').strip()
        content_lines.append('📄 帖子内容:')
        content_lines.append(post_body)

        # 评论内容块
        content_lines.append('')
        content_lines.append('💬 评论内容:')

        if comments:
            sorted_comments = sorted(comments, key=lambda x: x.get('score', 0), reverse=True)[:10]
            for comment in sorted_comments:
                comment_time = self._format_timestamp(comment.get('created_utc', 0))
                comment_body = self._clean_comment_text(comment.get('body'))
                author = comment.get('author', '未知用户')
                score = comment.get('score', 0)
                content_lines.extend([
                    f'【{author}】 (👍 {score}) - {comment_time}',
                    f'{comment_body}',
                    ''
                ])
            # 去掉末尾多余空行
            if content_lines and content_lines[-1] == '':
                content_lines.pop()
        else:
            content_lines.append('暂无评论')

        return '\n'.join(content_lines)

    def _get_preview_image_url(self, post_data: Dict) -> str:
        """获取首张预览图 URL（无则返回“无”）"""
        try:
            meta = post_data.get('metadata') or {}
            images = meta.get('preview_images') or []
            return images[0] if images else '无'
        except Exception:
            return '无'

    def _build_business_json(self, post_data: Dict, comments: List[Dict]) -> Dict:
        """构建分字段业务JSON（仅帖子+评论合并为一个字段）"""
        preview = self._get_preview_image_url(post_data)
        merged_body = self._build_post_and_comments_content(post_data, comments)
        # 总是使用Reddit原贴链接
        reddit_link = f"https://www.reddit.com{post_data.get('permalink','')}"
        link = reddit_link
        
        return {
            "title": post_data.get("title", ""),
            "preview_image_url": preview,
            "link": link,
            "author": post_data.get("author", ""),
            "publish_time": self._format_timestamp(post_data.get('created_utc', 0)),
            "subreddit": post_data.get("subreddit", ""),
            "num_comments": post_data.get("num_comments", 0),
            "merged_body": merged_body,
        }

    def _post_custom_webhook(self, payload: Dict) -> None:
        """发送业务JSON到自定义webhook（可配置Bearer Token）"""
        if not self.custom_enabled or not self.custom_url:
            return
        headers = {'Content-Type': 'application/json'}
        if self.custom_bearer:
            headers['Authorization'] = f"Bearer {self.custom_bearer}"
        resp = self.session.post(self.custom_url, json=payload, headers=headers, timeout=20)
        if resp.status_code >= 300:
            raise RuntimeError(f"custom webhook HTTP {resp.status_code}: {resp.text[:200]}")
        logger.info("业务JSON已发送到自定义webhook")
    
    def _truncate_text(self, text: str, max_length: int) -> str:
        """截断文本"""
        if not text:
            return ""
        
        # 清理文本
        text = re.sub(r'\s+', ' ', text).strip()
        
        if len(text) <= max_length:
            return text
        
        # 在单词边界截断
        truncated = text[:max_length]
        last_space = truncated.rfind(' ')
        if last_space > max_length * 0.8:  # 如果最后一个空格不是太靠前
            truncated = truncated[:last_space]
        
        return truncated + '...'
    
    def _clean_comment_text(self, text: str) -> str:
        """清理评论文本"""
        if not text:
            return ""
        
        # 移除Reddit特殊标记
        text = re.sub(r'/u/(\w+)', r'@\1', text)  # 用户提及
        text = re.sub(r'/r/(\w+)', r'r/\1', text)  # subreddit提及
        text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)  # 粗体
        text = re.sub(r'\*(.*?)\*', r'\1', text)  # 斜体
        text = re.sub(r'~~(.*?)~~', r'\1', text)  # 删除线
        text = re.sub(r'\[(.*?)\]\(.*?\)', r'\1', text)  # 链接
        
        # 清理换行和空格
        text = re.sub(r'\n+', ' ', text)
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        
        # 限制长度
        return self._truncate_text(text, 300)
    
    def test_webhook(self) -> PushResult:
        """测试webhook连接"""
        try:
            test_data = {
                "title": "测试消息",
                "preview_image_url": "无",
                "link": "https://www.reddit.com/test",
                "author": "RedditCrawler",
                "publish_time": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                "subreddit": "test",
                "num_comments": 0,
                "merged_body": f"Reddit爬虫测试消息 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            }
            
            if self.custom_enabled and self.custom_url:
                # 使用自定义webhook测试
                self._post_custom_webhook(test_data)
                return PushResult(success=True, message="自定义Webhook测试成功")
            elif self.webhook_url:
                # 使用默认webhook测试
                response = self.session.post(
                    self.webhook_url,
                    json=test_data,
                    timeout=10
                )
                
                if response.status_code == 200:
                    result_data = response.json()
                    if result_data.get('code') == 0:
                        return PushResult(success=True, message="Webhook测试成功")
                    else:
                        error_msg = result_data.get('msg', '未知错误')
                        return PushResult(success=False, message=f"Webhook测试失败: {error_msg}", error=error_msg)
                else:
                    return PushResult(success=False, message=f"HTTP {response.status_code}", error=response.text)
            else:
                return PushResult(success=False, message="未配置webhook URL", error="未配置webhook URL")
                
        except Exception as e:
            return PushResult(success=False, message="测试异常", error=str(e))
    
    def get_push_stats(self) -> Dict:
        """获取推送统计"""
        return {
            'total_pushed': self.push_count,
            'webhook_url': self.webhook_url[:50] + '...' if len(self.webhook_url) > 50 else self.webhook_url,
            'session_active': True
        }

class FeishuPushManager:
    """飞书推送管理器"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.webhook_url = config['feishu']['webhook_url']
        self.enabled = config['feishu'].get('enabled', True)
        self.pusher = None
        
        if self.enabled and self.webhook_url:
            self.pusher = FeishuWebhookPusher(self.webhook_url, config)
    
    def is_enabled(self) -> bool:
        """检查推送是否启用"""
        return self.enabled and self.pusher is not None
    
    def push_post_with_comments(self, post_data: Dict, comments: List[Dict]) -> PushResult:
        """推送帖子和评论"""
        if not self.is_enabled():
            return PushResult(success=False, message="飞书推送未启用", post_id=post_data.get('id'))
        
        return self.pusher.push_single_post(post_data, comments)
    
    def push_posts_batch(self, posts_and_comments: List[Tuple[Dict, List[Dict]]]) -> List[PushResult]:
        """批量推送帖子（分批延迟推送避免限流）"""
        if not self.is_enabled():
            return [PushResult(success=False, message="飞书推送未启用") for _ in posts_and_comments]
        
        # 获取推送间隔配置
        push_settings = self.config.get('push_settings', {})
        push_interval = push_settings.get('push_interval', 5)  # 默认5秒间隔
        
        results = []
        total_posts = len(posts_and_comments)
        
        logger.info(f"开始批量推送 {total_posts} 个帖子，推送间隔 {push_interval} 秒")
        
        for i, (post_data, comments) in enumerate(posts_and_comments):
            try:
                result = self.push_post_with_comments(post_data, comments)
                results.append(result)
                
                # 记录推送结果
                if result.success:
                    logger.info(f"推送成功 ({i+1}/{total_posts}): {post_data.get('title', '')[:50]}...")
                else:
                    logger.warning(f"推送失败 ({i+1}/{total_posts}): {result.error}")
                
                # 如果不是最后一个帖子，等待指定间隔
                if i < total_posts - 1:
                    logger.debug(f"等待 {push_interval} 秒后推送下一个帖子...")
                    time.sleep(push_interval)
                    
            except Exception as e:
                logger.error(f"推送帖子时发生异常 ({i+1}/{total_posts}): {e}")
                results.append(PushResult(success=False, error=str(e)))
        
        success_count = sum(1 for r in results if r.success)
        logger.info(f"批量推送完成: {success_count}/{total_posts} 成功")
        
        return results
    
    def test_connection(self) -> PushResult:
        """测试连接"""
        if not self.is_enabled():
            return PushResult(success=False, message="飞书推送未启用")
        
        return self.pusher.test_webhook()
    
    def get_stats(self) -> Dict:
        """获取统计信息"""
        if not self.is_enabled():
            return {'enabled': False, 'message': '飞书推送未启用'}
        
        stats = self.pusher.get_push_stats()
        stats['enabled'] = True
        return stats
    
    def send_test_message(self, message: str) -> bool:
        """发送测试消息"""
        if not self.is_enabled():
            return False
        
        try:
            test_data = {
                "title": "测试消息",
                "preview_image_url": "无",
                "link": "https://www.reddit.com/test",
                "author": "RedditCrawler",
                "publish_time": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                "subreddit": "test",
                "num_comments": 0,
                "merged_body": f"测试消息: {message} - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            }
            
            if self.pusher.custom_enabled and self.pusher.custom_url:
                # 使用自定义webhook发送
                self.pusher._post_custom_webhook(test_data)
                return True
            elif self.webhook_url:
                # 使用默认webhook发送
                response = self.pusher.session.post(
                    self.webhook_url,
                    json=test_data,
                    timeout=10
                )
                return response.status_code == 200 and response.json().get('code') == 0
            else:
                return False
        except Exception as e:
            logger.error(f"发送测试消息失败: {e}")
            return False
    
    def process_queue(self) -> Dict:
        """处理推送队列"""
        # 这里应该实现队列处理逻辑
        # 暂时返回模拟数据
        return {
            'success_count': 0,
            'failed_count': 0,
            'message': '队列处理功能待实现'
        }
    
    def clear_queue(self) -> Dict:
        """清空推送队列"""
        # 这里应该实现队列清空逻辑
        # 暂时返回模拟数据
        return {
            'cleared_count': 0,
            'message': '队列清空功能待实现'
        }
    
    def get_queue(self) -> List[Dict]:
        """获取推送队列"""
        # 这里应该实现获取队列逻辑
        # 暂时返回空列表
        return []