/**
 * UI组件模块
 * 负责动态生成和管理界面组件
 */

class UIComponents {
    constructor() {
        this.notifications = new Map();
        this.modals = new Map();
        this.notificationCounter = 0;
    }

    // ==================== 帖子卡片渲染 ====================

    createPostCardHtml(post, isSelected = false, viewMode = 'card') {
        const formattedDate = this.formatDate(post.created_utc);
        const formattedViews = this.formatNumber(post.score);
        const formattedComments = this.formatNumber(post.num_comments);
        const pushStatus = post.push_status || 'pending';
        const statusText = this.getStatusText(pushStatus);

        return `
            <div class="post-card ${isSelected ? 'selected' : ''}" data-post-id="${post.id}">
                <input type="checkbox" class="post-checkbox" ${isSelected ? 'checked' : ''} 
                       onclick="app.togglePostSelection('${post.id}')" />
                
                <div class="post-info">
                    <h3 class="post-title" title="${this.escapeHtml(post.title)}">
                        ${this.escapeHtml(post.title)}
                    </h3>
                    
                    <div class="post-meta">
                        <span class="post-author">👤 ${this.escapeHtml(post.author)}</span>
                        <span class="post-meta-separator"></span>
                        <span class="post-subreddit">📍 r/${this.escapeHtml(post.subreddit)}</span>
                        <span class="post-meta-separator"></span>
                        <span class="post-stats">👍 ${formattedViews}</span>
                        <span class="post-meta-separator"></span>
                        <span class="post-stats">💬 ${formattedComments}</span>
                        <span class="post-meta-separator"></span>
                        <span class="post-stats">📅 ${formattedDate}</span>
                    </div>
                    
                    <div class="post-bottom-row">
                        <span class="post-push-status ${pushStatus}">${statusText}</span>
                        
                        <div class="post-actions">
                            <button class="btn btn-sm btn-info" onclick="app.pushSinglePost('${post.id}')" title="推送到飞书">
                                <span class="icon">🚀</span>
                            </button>
                            <button class="btn btn-sm btn-primary" onclick="app.openPostUrl('${post.permalink}')" title="打开帖子">
                                <span class="icon">🔗</span>
                            </button>
                            <button class="btn btn-sm btn-success" onclick="app.copyPostUrl('${post.permalink}')" title="复制链接">
                                <span class="icon">📋</span>
                            </button>
                            <button class="btn btn-sm btn-warning" onclick="app.viewPostComments('${post.id}')" title="查看评论">
                                <span class="icon">💬</span>
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }

    renderPostsList(posts, container, viewMode = 'card') {
        const postsGrid = container.querySelector('.posts-grid');
        const emptyState = container.querySelector('.empty-state');

        if (!posts || posts.length === 0) {
            postsGrid.style.display = 'none';
            emptyState.style.display = 'block';
            return;
        }

        emptyState.style.display = 'none';
        postsGrid.style.display = 'grid';

        // 更新视图模式class
        postsGrid.className = `posts-grid ${viewMode === 'list' ? 'list-view' : ''}`;

        // 生成HTML
        const postsHtml = posts.map(post => {
            const isSelected = postManager.isPostSelected(post.id);
            return this.createPostCardHtml(post, isSelected, viewMode);
        }).join('');

        postsGrid.innerHTML = postsHtml;

        console.log(`🎨 渲染 ${posts.length} 个帖子 (${viewMode} 视图)`);
    }

    // ==================== 通知系统 ====================

    showNotification(message, type = 'info', duration = 5000, actions = null) {
        const id = `notification-${++this.notificationCounter}`;
        const container = document.getElementById('notificationContainer');

        const notificationHtml = `
            <div class="notification ${type}" id="${id}">
                <div class="notification-content">
                    <div class="notification-icon">${this.getNotificationIcon(type)}</div>
                    <div class="notification-message">
                        <div class="notification-text">${message}</div>
                        ${actions ? `<div class="notification-actions">${actions}</div>` : ''}
                    </div>
                </div>
                <button class="notification-close" onclick="uiComponents.closeNotification('${id}')">&times;</button>
            </div>
        `;

        container.insertAdjacentHTML('afterbegin', notificationHtml);
        
        // 存储通知引用
        this.notifications.set(id, {
            element: document.getElementById(id),
            timer: duration > 0 ? setTimeout(() => this.closeNotification(id), duration) : null
        });

        console.log(`📢 显示通知: ${message} (${type})`);
        return id;
    }

    closeNotification(id) {
        const notification = this.notifications.get(id);
        if (notification) {
            if (notification.timer) {
                clearTimeout(notification.timer);
            }
            
            notification.element.style.animation = 'slideOut 0.3s ease-in forwards';
            setTimeout(() => {
                if (notification.element.parentNode) {
                    notification.element.remove();
                }
                this.notifications.delete(id);
            }, 300);
        }
    }

    getNotificationIcon(type) {
        const icons = {
            success: '✅',
            error: '❌',
            warning: '⚠️',
            info: 'ℹ️'
        };
        return icons[type] || icons.info;
    }

    // ==================== 模态框系统 ====================

    showModal(modalId, data = null) {
        const modal = document.getElementById(modalId);
        const overlay = document.getElementById('modalOverlay');

        if (!modal) {
            console.error(`模态框不存在: ${modalId}`);
            return;
        }

        // 预处理模态框数据
        if (data && modalId === 'settingsModal') {
            this.populateSettingsModal(data);
        }

        modal.classList.add('active');
        overlay.classList.add('active');
        
        // 阻止背景滚动
        document.body.style.overflow = 'hidden';

        console.log(`📱 显示模态框: ${modalId}`);
    }

    hideModal(modalId = null) {
        if (modalId) {
            const modal = document.getElementById(modalId);
            if (modal) {
                modal.classList.remove('active');
            }
        } else {
            // 关闭所有模态框
            document.querySelectorAll('.modal.active').forEach(modal => {
                modal.classList.remove('active');
            });
        }

        const overlay = document.getElementById('modalOverlay');
        overlay.classList.remove('active');
        
        // 恢复背景滚动
        document.body.style.overflow = '';

        console.log(`📱 隐藏模态框: ${modalId || 'all'}`);
    }

    // ==================== 进度模态框 ====================

    showProgressModal(title = '处理中...', cancellable = true) {
        const modal = document.getElementById('progressModal');
        const titleElement = document.getElementById('progressTitle');
        const cancelBtn = document.getElementById('cancelProgressBtn');

        titleElement.textContent = title;
        cancelBtn.style.display = cancellable ? 'block' : 'none';

        this.resetProgressModal();
        this.showModal('progressModal');

        return {
            updateProgress: this.updateProgressModal.bind(this),
            updateTask: this.updateProgressTask.bind(this),
            addLog: this.addProgressLog.bind(this),
            setStatus: this.setProgressStatus.bind(this),
            close: () => this.hideModal('progressModal')
        };
    }

    updateProgressModal(current, total, percentage = null) {
        const progressFill = document.getElementById('progressFill');
        const progressText = document.getElementById('progressText');
        const processedCount = document.getElementById('processedCount');
        const totalCount = document.getElementById('totalCount');

        const percent = percentage !== null ? percentage : Math.round((current / total) * 100);
        
        progressFill.style.width = `${Math.min(percent, 100)}%`;
        progressText.textContent = `${percent}%`;
        processedCount.textContent = current;
        totalCount.textContent = total;
    }

    updateProgressTask(taskText) {
        const currentTaskText = document.getElementById('currentTaskText');
        currentTaskText.textContent = taskText;
    }

    addProgressLog(message, type = 'info') {
        const logContent = document.getElementById('progressLog');
        const logEntry = document.createElement('div');
        logEntry.className = `log-entry ${type}`;
        logEntry.textContent = `${new Date().toLocaleTimeString()}: ${message}`;
        
        logContent.appendChild(logEntry);
        logContent.scrollTop = logContent.scrollHeight;
    }

    setProgressStatus(statusText, statusType = 'processing') {
        const progressStatus = document.getElementById('progressStatus');
        const closeBtn = document.getElementById('closeProgressBtn');
        
        progressStatus.textContent = statusText;
        progressStatus.className = `progress-status ${statusType}`;
        
        if (statusType === 'completed' || statusType === 'error') {
            closeBtn.disabled = false;
        }
    }

    resetProgressModal() {
        this.updateProgressModal(0, 100, 0);
        this.updateProgressTask('准备中...');
        this.setProgressStatus('准备中...', 'processing');
        
        const logContent = document.getElementById('progressLog');
        logContent.innerHTML = '<div class="log-entry">等待开始...</div>';
        
        const counters = ['successCount', 'failedCount'];
        counters.forEach(id => {
            const element = document.getElementById(id);
            if (element) element.textContent = '0';
        });
        
        const closeBtn = document.getElementById('closeProgressBtn');
        closeBtn.disabled = true;
    }

    // ==================== 状态更新 ====================

    updateStatusBar(stats) {
        // 优先使用筛选后的完整统计，否则使用当前页统计
        const filteredStats = stats.filteredStats;
        const elements = {
            totalPostsCount: filteredStats ? filteredStats.total : stats.totalPosts,
            selectedCount: stats.selectedPosts,
            pendingCount: filteredStats ? filteredStats.pending : stats.pendingCount,
            pushedCount: filteredStats ? filteredStats.pushed : stats.pushedCount
        };

        Object.entries(elements).forEach(([id, value]) => {
            const element = document.getElementById(id);
            if (element) {
                element.textContent = value || 0;
            }
        });

        // 更新按钮状态
        this.updateActionButtons(stats, filteredStats);
    }

    updateActionButtons(stats, filteredStats = null) {
        const pushAllBtn = document.getElementById('pushAllToFeishuBtn');
        const pushSelectedBtn = document.getElementById('pushSelectedBtn');
        const exportBtn = document.getElementById('exportBtn');

        // 一键推送按钮 - 使用筛选后的待推送数量
        if (pushAllBtn) {
            const pendingCount = filteredStats ? filteredStats.pending : stats.pendingCount;
            pushAllBtn.disabled = pendingCount === 0;
            const badge = pushAllBtn.querySelector('.btn-badge');
            if (badge) badge.textContent = pendingCount;
        }

        // 推送选中按钮
        if (pushSelectedBtn) {
            pushSelectedBtn.disabled = stats.selectedPosts === 0;
            const badge = pushSelectedBtn.querySelector('.btn-badge');
            if (badge) badge.textContent = stats.selectedPosts;
        }

        // 导出按钮
        if (exportBtn) {
            exportBtn.disabled = stats.totalPosts === 0;
        }
    }

    updateSelectionInfo(selectedCount, totalCount) {
        const selectionInfo = document.getElementById('selectionInfo');
        if (selectionInfo) {
            if (selectedCount === 0) {
                selectionInfo.textContent = '未选择任何帖子';
            } else if (selectedCount === totalCount) {
                selectionInfo.textContent = `已选择全部 ${totalCount} 个帖子`;
            } else {
                selectionInfo.textContent = `已选择 ${selectedCount}/${totalCount} 个帖子`;
            }
        }
    }

    updateLastUpdateTime() {
        const updateTime = document.getElementById('updateTime');
        if (updateTime) {
            updateTime.textContent = `更新于 ${new Date().toLocaleTimeString()}`;
        }
    }

    // ==================== 加载状态 ====================

    showLoading(message = '加载中...') {
        const overlay = document.getElementById('loadingOverlay');
        const loadingText = document.getElementById('loadingText');
        
        if (loadingText) loadingText.textContent = message;
        if (overlay) {
            overlay.classList.add('active');
            console.log(`⏳ 显示加载: ${message}`);
        }
    }

    hideLoading() {
        const overlay = document.getElementById('loadingOverlay');
        if (overlay) {
            overlay.classList.remove('active');
            console.log('✅ 隐藏加载');
        }
    }

    // ==================== 工具方法 ====================

    formatDate(timestamp) {
        try {
            const date = new Date(timestamp * 1000);
            const now = new Date();
            const diffTime = Math.abs(now - date);
            const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));

            if (diffDays === 1) {
                return '今天';
            } else if (diffDays <= 7) {
                return `${diffDays}天前`;
            } else {
                return date.toLocaleDateString('zh-CN');
            }
        } catch (error) {
            return '未知时间';
        }
    }

    formatNumber(num) {
        if (num >= 1000000) {
            return (num / 1000000).toFixed(1) + 'M';
        } else if (num >= 1000) {
            return (num / 1000).toFixed(1) + 'K';
        }
        return num.toString();
    }

    getStatusText(status) {
        const statusMap = {
            pending: '待推送',
            pushed: '已推送',
            failed: '推送失败'
        };
        return statusMap[status] || '未知';
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text || '';
        return div.innerHTML;
    }

    // ==================== 设置表单处理 ====================

    populateSettingsModal(config) {
        const fields = {
            'redditClientId': config.reddit?.client_id || '',
            'redditClientSecret': config.reddit?.client_secret || '',
            'redditUserAgent': config.reddit?.user_agent || '',
            'feishuWebhook': config.feishu?.webhook_url || '',
            'feishuEnabled': config.feishu?.enabled !== false,
            'defaultSubreddits': config.crawler?.subreddits?.join(', ') || '',
            'requestDelay': config.crawler?.request_delay || 1.0
        };

        Object.entries(fields).forEach(([id, value]) => {
            const element = document.getElementById(id);
            if (element) {
                if (element.type === 'checkbox') {
                    element.checked = Boolean(value);
                } else {
                    element.value = value;
                }
            }
        });
    }

    getSettingsFormData() {
        const getValue = (id, type = 'string') => {
            const element = document.getElementById(id);
            if (!element) return type === 'boolean' ? false : type === 'number' ? 0 : '';
            
            if (type === 'boolean') return element.checked;
            if (type === 'number') return parseFloat(element.value) || 0;
            return element.value.trim();
        };

        return {
            reddit: {
                client_id: getValue('redditClientId'),
                client_secret: getValue('redditClientSecret'),
                user_agent: getValue('redditUserAgent')
            },
            feishu: {
                webhook_url: getValue('feishuWebhook'),
                enabled: getValue('feishuEnabled', 'boolean')
            },
            crawler: {
                subreddits: getValue('defaultSubreddits').split(',').map(s => s.trim()).filter(s => s),
                request_delay: getValue('requestDelay', 'number')
            }
        };
    }
}

// 创建全局UI组件实例
window.uiComponents = new UIComponents();