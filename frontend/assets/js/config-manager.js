/**
 * 配置管理器
 * 处理配置管理和推送管理功能
 */

class ConfigManager {
    constructor() {
        this.currentConfig = {};
        this._configPromise = null;
        this.apiEndpoint = null;
        this.init();
    }
    
    async _getConfig() {
        if (!this._configPromise) {
            this._configPromise = Config.getConfig();
        }
        return await this._configPromise;
    }
    
    async _getApiEndpoint() {
        if (!this.apiEndpoint) {
            const config = await this._getConfig();
            this.apiEndpoint = config.apiEndpoint;
        }
        return this.apiEndpoint;
    }
    
    async _makeApiRequest(endpoint, options = {}) {
        const apiEndpoint = await this._getApiEndpoint();
        return fetch(`${apiEndpoint}${endpoint}`, options);
    }

    init() {
        this.bindEvents();
        this.loadConfig();
    }

    bindEvents() {
        // 配置管理标签切换
        document.querySelectorAll('.config-tab').forEach(tab => {
            tab.addEventListener('click', (e) => {
                this.switchConfigTab(e.target.dataset.config);
            });
        });

        // Reddit API配置
        document.getElementById('saveRedditConfig')?.addEventListener('click', () => this.saveRedditConfig());
        document.getElementById('resetRedditConfig')?.addEventListener('click', () => this.resetRedditConfig());
        document.getElementById('testRedditApi')?.addEventListener('click', () => this.testRedditApi());

        // 飞书推送配置
        document.getElementById('saveFeishuConfig')?.addEventListener('click', () => this.saveFeishuConfig());
        document.getElementById('resetFeishuConfig')?.addEventListener('click', () => this.resetFeishuConfig());
        document.getElementById('testFeishuWebhook')?.addEventListener('click', () => this.testFeishuWebhook());

        // 定时任务配置
        document.getElementById('saveSchedulerConfig')?.addEventListener('click', () => this.saveSchedulerConfig());
        document.getElementById('resetSchedulerConfig')?.addEventListener('click', () => this.resetSchedulerConfig());
        document.getElementById('testSchedulerConfig')?.addEventListener('click', () => this.testSchedulerConfig());
        
        // 任务类型切换
        document.getElementById('taskTypeFull')?.addEventListener('change', () => this.switchTaskType('full'));
        document.getElementById('taskTypeWeekly')?.addEventListener('change', () => this.switchTaskType('weekly'));

        // 系统配置
        document.getElementById('saveSystemConfig')?.addEventListener('click', () => this.saveSystemConfig());
        document.getElementById('resetSystemConfig')?.addEventListener('click', () => this.resetSystemConfig());
        document.getElementById('exportConfig')?.addEventListener('click', () => this.exportConfig());
        document.getElementById('importConfig')?.addEventListener('click', () => this.importConfig());

        // 飞书推送管理
        document.getElementById('saveFeishuSettings')?.addEventListener('click', () => this.saveFeishuSettings());
        document.getElementById('resetFeishuSettings')?.addEventListener('click', () => this.resetFeishuSettings());
        document.getElementById('testFeishuConnection')?.addEventListener('click', () => this.testFeishuConnection());
        document.getElementById('processQueue')?.addEventListener('click', () => this.processQueue());
        document.getElementById('clearQueue')?.addEventListener('click', () => this.clearQueue());
        document.getElementById('clearPushHistory')?.addEventListener('click', () => this.clearPushHistory());
        document.getElementById('savePushSettings')?.addEventListener('click', () => this.savePushSettings());
        document.getElementById('refreshPushHistory')?.addEventListener('click', () => this.loadPushHistory());
    }

    switchConfigTab(configType) {
        // 更新标签状态
        document.querySelectorAll('.config-tab').forEach(tab => {
            tab.classList.remove('active', 'bg-orange-500', 'text-white');
            tab.classList.add('bg-zinc-700', 'hover:bg-zinc-600', 'text-zinc-300');
        });
        
        const activeTab = document.querySelector(`[data-config="${configType}"]`);
        if (activeTab) {
            activeTab.classList.remove('bg-zinc-700', 'hover:bg-zinc-600', 'text-zinc-300');
            activeTab.classList.add('active', 'bg-orange-500', 'text-white');
        }

        // 隐藏所有配置区域
        document.querySelectorAll('.config-section').forEach(section => {
            section.classList.add('hidden');
        });

        // 显示选中的配置区域
        const targetSection = document.getElementById(`${configType}Config`);
        if (targetSection) {
            targetSection.classList.remove('hidden');
        }

        // 重新填充配置字段
        this.populateConfigFields();
    }

    async loadConfig() {
        try {
            const response = await this._makeApiRequest('/config');
            if (response.ok) {
                this.currentConfig = await response.json();
                this.populateConfigFields();
                
                // 检查服务状态，如果服务未初始化则尝试重新初始化
                await this.checkAndReinitServices();
                
                // 更新API状态显示 - 延迟执行确保主应用已初始化
                setTimeout(async () => {
                    if (window.redditCrawlerApp && window.redditCrawlerApp.checkApiStatus) {
                        await window.redditCrawlerApp.checkApiStatus();
                    }
                }, 500);
            } else {
                console.error('加载配置失败:', response.statusText);
            }
        } catch (error) {
            console.error('加载配置出错:', error);
        }
    }
    
    async checkAndReinitServices() {
        try {
            const healthResponse = await fetch(`${this.apiEndpoint}/health`);
            if (healthResponse.ok) {
                const health = await healthResponse.json();
                const services = health.services || {};
                
                // 如果Reddit爬虫或飞书推送未初始化，尝试重新初始化
                if (!services.reddit_crawler || !services.feishu_pusher) {
                    console.log('检测到服务未初始化，尝试重新初始化...');
                    await this.reinitServices();
                }
            }
        } catch (error) {
            console.warn('检查服务状态失败:', error);
        }
    }
    
    async reinitServices() {
        try {
            const response = await fetch(`${this.apiEndpoint}/services/reinit`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            });
            
            if (response.ok) {
                const result = await response.json();
                console.log('服务重新初始化成功:', result);
                this.showNotification('服务已重新初始化', 'success');
            } else {
                console.error('服务重新初始化失败:', response.statusText);
            }
        } catch (error) {
            console.error('服务重新初始化异常:', error);
        }
    }

    populateConfigFields() {
        console.log('正在填充配置字段，当前配置:', this.currentConfig);
        
        // Reddit API配置
        if (this.currentConfig.reddit) {
            const clientIdField = document.getElementById('redditClientId');
            const clientSecretField = document.getElementById('redditClientSecret');
            const userAgentField = document.getElementById('redditUserAgent');
            
            if (clientIdField) clientIdField.value = this.currentConfig.reddit.client_id || '';
            if (clientSecretField) clientSecretField.value = this.currentConfig.reddit.client_secret || '';
            if (userAgentField) userAgentField.value = this.currentConfig.reddit.user_agent || '';
        }

        // 飞书推送配置
        if (this.currentConfig.feishu) {
            const webhookUrlField = document.getElementById('feishuWebhookUrl');
            const enabledField = document.getElementById('feishuEnabled');
            
            if (webhookUrlField) webhookUrlField.value = this.currentConfig.feishu.webhook_url || '';
            if (enabledField) enabledField.checked = this.currentConfig.feishu.enabled || false;
            
            // 飞书推送页面
            const webhookUrlInputField = document.getElementById('feishuWebhookUrlInput');
            const enabledInputField = document.getElementById('feishuEnabledInput');
            
            if (webhookUrlInputField) webhookUrlInputField.value = this.currentConfig.feishu.webhook_url || '';
            if (enabledInputField) enabledInputField.checked = this.currentConfig.feishu.enabled || false;
        }

        // 自定义Webhook配置
        if (this.currentConfig.custom_webhook) {
            const customEnabledField = document.getElementById('customWebhookEnabled');
            const customUrlField = document.getElementById('customWebhookUrl');
            const customBearerField = document.getElementById('customWebhookBearer');
            
            if (customEnabledField) customEnabledField.checked = this.currentConfig.custom_webhook.enabled || false;
            if (customUrlField) customUrlField.value = this.currentConfig.custom_webhook.url || '';
            if (customBearerField) customBearerField.value = this.currentConfig.custom_webhook.bearer_token || '';
        }

        // 定时任务配置
        if (this.currentConfig.scheduler) {
            const schedulerEnabledField = document.getElementById('schedulerEnabled');
            const incrementalIntervalField = document.getElementById('incrementalIntervalHours');
            const schedulerAutoStartField = document.getElementById('schedulerAutoStart');
            const maxConcurrentTasksField = document.getElementById('maxConcurrentTasks');
            const weeklyTaskEnabledField = document.getElementById('weeklyTaskEnabled');
            
            // 每周任务配置字段
            const weeklyTaskDaysField = document.getElementById('weeklyTaskDays');
            const weeklyTaskTimeField = document.getElementById('weeklyTaskTime');
            const weeklyTaskSubredditField = document.getElementById('weeklyTaskSubreddit');
            const weeklyTaskMaxPostsField = document.getElementById('weeklyTaskMaxPosts');
            const weeklyTaskIncludeCommentsField = document.getElementById('weeklyTaskIncludeComments');
            const weeklyTaskAutoPushField = document.getElementById('weeklyTaskAutoPush');
            
            // 任务类型选择
            const taskTypeFull = document.getElementById('taskTypeFull');
            const taskTypeWeekly = document.getElementById('taskTypeWeekly');
            const fullTaskConfig = document.getElementById('fullTaskConfig');
            const weeklyTaskConfig = document.getElementById('weeklyTaskConfig');
            
            if (schedulerEnabledField) schedulerEnabledField.checked = this.currentConfig.scheduler.enabled || false;
            if (incrementalIntervalField) incrementalIntervalField.value = this.currentConfig.scheduler.incremental_interval_hours || 1;
            if (schedulerAutoStartField) schedulerAutoStartField.checked = this.currentConfig.scheduler.auto_start || false;
            if (maxConcurrentTasksField) maxConcurrentTasksField.value = this.currentConfig.scheduler.max_concurrent_tasks || 3;
            if (weeklyTaskEnabledField) weeklyTaskEnabledField.checked = this.currentConfig.scheduler.enabled || false;
            
            // 设置每周任务配置字段
            if (weeklyTaskDaysField) weeklyTaskDaysField.value = this.currentConfig.scheduler.weekly_task_days || 'mon,wed,fri';
            if (weeklyTaskTimeField) weeklyTaskTimeField.value = this.currentConfig.scheduler.weekly_task_time || '08:30';
            if (weeklyTaskSubredditField) weeklyTaskSubredditField.value = this.currentConfig.scheduler.weekly_task_subreddit || 'xToolOfficial';
            if (weeklyTaskMaxPostsField) weeklyTaskMaxPostsField.value = this.currentConfig.scheduler.weekly_task_max_posts || 100;
            if (weeklyTaskIncludeCommentsField) weeklyTaskIncludeCommentsField.checked = this.currentConfig.scheduler.weekly_task_include_comments !== false;
            if (weeklyTaskAutoPushField) weeklyTaskAutoPushField.checked = this.currentConfig.scheduler.weekly_task_auto_push !== false;
            
            // 根据only_weekly_task设置任务类型
            const isWeeklyOnly = this.currentConfig.scheduler.only_weekly_task || false;
            if (taskTypeFull && taskTypeWeekly) {
                if (isWeeklyOnly) {
                    taskTypeWeekly.checked = true;
                    if (fullTaskConfig) fullTaskConfig.classList.add('hidden');
                    if (weeklyTaskConfig) weeklyTaskConfig.classList.remove('hidden');
                } else {
                    taskTypeFull.checked = true;
                    if (fullTaskConfig) fullTaskConfig.classList.remove('hidden');
                    if (weeklyTaskConfig) weeklyTaskConfig.classList.add('hidden');
                }
            }
        }

        // 系统配置
        if (this.currentConfig.system) {
            const logLevelField = document.getElementById('logLevel');
            const dataRetentionField = document.getElementById('dataRetentionDays');
            const autoBackupField = document.getElementById('autoBackup');
            const maxCacheField = document.getElementById('maxCacheSize');
            
            if (logLevelField) logLevelField.value = this.currentConfig.system.log_level || 'INFO';
            if (dataRetentionField) dataRetentionField.value = this.currentConfig.system.data_retention_days || 30;
            if (autoBackupField) autoBackupField.value = this.currentConfig.system.auto_backup || 'weekly';
            if (maxCacheField) maxCacheField.value = this.currentConfig.system.max_cache_size || 100;
        }

        console.log('配置字段填充完成');
    }

    async saveRedditConfig() {
        const config = {
            client_id: document.getElementById('redditClientId')?.value || '',
            client_secret: document.getElementById('redditClientSecret')?.value || '',
            user_agent: document.getElementById('redditUserAgent')?.value || ''
        };

        try {
            const response = await this._makeApiRequest('/config/reddit', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(config)
            });

            if (response.ok) {
                this.showNotification('Reddit API配置保存成功', 'success');
                this.currentConfig.reddit = config;
            } else {
                this.showNotification('保存失败: ' + response.statusText, 'error');
            }
        } catch (error) {
            this.showNotification('保存出错: ' + error.message, 'error');
        }
    }

    async saveFeishuConfig() {
        const config = {
            webhook_url: document.getElementById('feishuWebhookUrl')?.value || '',
            enabled: document.getElementById('feishuEnabled')?.checked || false,
        };

        // 自定义Webhook配置
        if (document.getElementById('customWebhookEnabled')?.checked) {
            config.custom_webhook = {
                enabled: true,
                url: document.getElementById('customWebhookUrl')?.value || '',
                bearer_token: document.getElementById('customWebhookBearer')?.value || ''
            };
        }

        try {
            const response = await this._makeApiRequest('/config/feishu', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(config)
            });

            if (response.ok) {
                this.showNotification('飞书推送配置保存成功', 'success');
                this.currentConfig.feishu = config;
                
                // 更新API状态显示
                if (window.redditCrawlerApp && window.redditCrawlerApp.checkApiStatus) {
                    await window.redditCrawlerApp.checkApiStatus();
                }
            } else {
                this.showNotification('保存失败: ' + response.statusText, 'error');
            }
        } catch (error) {
            this.showNotification('保存出错: ' + error.message, 'error');
        }
    }

    switchTaskType(type) {
        const fullTaskConfig = document.getElementById('fullTaskConfig');
        const weeklyTaskConfig = document.getElementById('weeklyTaskConfig');
        
        if (type === 'weekly') {
            if (fullTaskConfig) fullTaskConfig.classList.add('hidden');
            if (weeklyTaskConfig) weeklyTaskConfig.classList.remove('hidden');
        } else {
            if (fullTaskConfig) fullTaskConfig.classList.remove('hidden');
            if (weeklyTaskConfig) weeklyTaskConfig.classList.add('hidden');
        }
    }

    async saveSchedulerConfig() {
        const taskTypeFull = document.getElementById('taskTypeFull');
        const taskTypeWeekly = document.getElementById('taskTypeWeekly');
        const isWeeklyOnly = taskTypeWeekly?.checked || false;
        
        const config = {
            enabled: document.getElementById('schedulerEnabled')?.checked || document.getElementById('weeklyTaskEnabled')?.checked || false,
            auto_start: document.getElementById('schedulerAutoStart')?.checked || false,
            max_concurrent_tasks: parseInt(document.getElementById('maxConcurrentTasks')?.value || 3),
            only_weekly_task: isWeeklyOnly
        };

        // 只有在完整任务模式下才添加增量爬取间隔
        if (!isWeeklyOnly) {
            config.incremental_interval_hours = parseInt(document.getElementById('incrementalIntervalHours')?.value || 1);
        } else {
            // 每周任务模式：添加每周任务特定配置
            config.weekly_task_days = document.getElementById('weeklyTaskDays')?.value || 'mon,wed,fri';
            config.weekly_task_time = document.getElementById('weeklyTaskTime')?.value || '08:30';
            config.weekly_task_subreddit = document.getElementById('weeklyTaskSubreddit')?.value || 'xToolOfficial';
            config.weekly_task_max_posts = parseInt(document.getElementById('weeklyTaskMaxPosts')?.value || 100);
            config.weekly_task_include_comments = document.getElementById('weeklyTaskIncludeComments')?.checked !== false;
            config.weekly_task_auto_push = document.getElementById('weeklyTaskAutoPush')?.checked !== false;
        }

        try {
            const response = await fetch(`${this.apiEndpoint}/config`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ scheduler: config })
            });

            if (response.ok) {
                this.showNotification('定时任务配置保存成功', 'success');
                this.currentConfig.scheduler = config;
                // 重新加载配置以更新UI
                await this.loadConfig();
            } else {
                this.showNotification('保存失败: ' + response.statusText, 'error');
            }
        } catch (error) {
            this.showNotification('保存出错: ' + error.message, 'error');
        }
    }

    async saveSystemConfig() {
        const config = {
            log_level: document.getElementById('logLevel')?.value || 'INFO',
            data_retention_days: parseInt(document.getElementById('dataRetentionDays')?.value || 30),
            auto_backup: document.getElementById('autoBackup')?.value || 'weekly',
            max_cache_size: parseInt(document.getElementById('maxCacheSize')?.value || 100)
        };

        try {
            const response = await fetch(`${this.apiEndpoint}/config/system`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(config)
            });

            if (response.ok) {
                this.showNotification('系统配置保存成功', 'success');
                this.currentConfig.system = config;
            } else {
                this.showNotification('保存失败: ' + response.statusText, 'error');
            }
        } catch (error) {
            this.showNotification('保存出错: ' + error.message, 'error');
        }
    }

    async testRedditApi() {
        const button = document.getElementById('testRedditApi');
        const originalText = button.innerHTML;
        button.innerHTML = '<svg class="animate-spin w-4 h-4" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg> 测试中...';
        button.disabled = true;

        try {
            const response = await fetch(`${this.apiEndpoint}/test/reddit`);
            if (response.ok) {
                this.showNotification('Reddit API连接测试成功', 'success');
            } else {
                this.showNotification('连接测试失败: ' + response.statusText, 'error');
            }
        } catch (error) {
            this.showNotification('测试出错: ' + error.message, 'error');
        } finally {
            button.innerHTML = originalText;
            button.disabled = false;
        }
    }

    async testFeishuWebhook() {
        const button = document.getElementById('testFeishuWebhook');
        const originalText = button.innerHTML;
        button.innerHTML = '<svg class="animate-spin w-4 h-4" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg> 测试中...';
        button.disabled = true;

        try {
            const response = await fetch(`${this.apiEndpoint}/test/feishu`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    message: '这是一条测试消息，用于验证飞书Webhook配置是否正确。'
                })
            });

            if (response.ok) {
                this.showNotification('飞书Webhook测试成功', 'success');
            } else {
                this.showNotification('测试失败: ' + response.statusText, 'error');
            }
        } catch (error) {
            this.showNotification('测试出错: ' + error.message, 'error');
        } finally {
            button.innerHTML = originalText;
            button.disabled = false;
        }
    }

    async testSchedulerConfig() {
        const button = document.getElementById('testSchedulerConfig');
        const originalText = button.innerHTML;
        button.innerHTML = '<svg class="animate-spin w-4 h-4" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg> 测试中...';
        button.disabled = true;

        try {
            const response = await fetch(`${this.apiEndpoint}/test/scheduler`);
            if (response.ok) {
                this.showNotification('定时任务配置测试成功', 'success');
            } else {
                this.showNotification('测试失败: ' + response.statusText, 'error');
            }
        } catch (error) {
            this.showNotification('测试出错: ' + error.message, 'error');
        } finally {
            button.innerHTML = originalText;
            button.disabled = false;
        }
    }

    resetRedditConfig() {
        if (confirm('确定要重置Reddit API配置吗？')) {
            document.getElementById('redditClientId').value = '';
            document.getElementById('redditClientSecret').value = '';
            document.getElementById('redditUserAgent').value = '';
            this.showNotification('Reddit API配置已重置', 'info');
        }
    }

    resetFeishuConfig() {
        if (confirm('确定要重置飞书推送配置吗？')) {
            document.getElementById('feishuWebhookUrl').value = '';
            document.getElementById('feishuEnabled').checked = false;
            document.getElementById('customWebhookEnabled').checked = false;
            document.getElementById('customWebhookUrl').value = '';
            document.getElementById('customWebhookBearer').value = '';
            this.showNotification('飞书推送配置已重置', 'info');
        }
    }

    resetSchedulerConfig() {
        if (confirm('确定要重置定时任务配置吗？')) {
            // 重置为完整任务模式
            document.getElementById('taskTypeFull').checked = true;
            document.getElementById('taskTypeWeekly').checked = false;
            this.switchTaskType('full');
            
            document.getElementById('schedulerEnabled').checked = true;
            document.getElementById('incrementalIntervalHours').value = '1';
            document.getElementById('schedulerAutoStart').checked = false;
            document.getElementById('maxConcurrentTasks').value = '3';
            
            // 重置每周任务配置
            document.getElementById('weeklyTaskEnabled').checked = false;
            document.getElementById('weeklyTaskDays').value = 'mon,wed,fri';
            document.getElementById('weeklyTaskTime').value = '08:30';
            document.getElementById('weeklyTaskSubreddit').value = 'xToolOfficial';
            document.getElementById('weeklyTaskMaxPosts').value = '100';
            document.getElementById('weeklyTaskIncludeComments').checked = true;
            document.getElementById('weeklyTaskAutoPush').checked = true;
            
            this.showNotification('定时任务配置已重置', 'info');
        }
    }

    resetSystemConfig() {
        if (confirm('确定要重置系统配置吗？')) {
            document.getElementById('logLevel').value = 'INFO';
            document.getElementById('dataRetentionDays').value = '30';
            document.getElementById('autoBackup').value = 'weekly';
            document.getElementById('maxCacheSize').value = '100';
            this.showNotification('系统配置已重置', 'info');
        }
    }

    async exportConfig() {
        try {
            const response = await fetch(`${this.apiEndpoint}/config/export`);
            if (response.ok) {
                const blob = await response.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `reddit-crawler-config-${new Date().toISOString().split('T')[0]}.json`;
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
                window.URL.revokeObjectURL(url);
                this.showNotification('配置导出成功', 'success');
            } else {
                this.showNotification('导出失败: ' + response.statusText, 'error');
            }
        } catch (error) {
            this.showNotification('导出出错: ' + error.message, 'error');
        }
    }

    importConfig() {
        const input = document.createElement('input');
        input.type = 'file';
        input.accept = '.json';
        input.onchange = async (e) => {
            const file = e.target.files[0];
            if (file) {
                try {
                    const text = await file.text();
                    const config = JSON.parse(text);
                    
                    const response = await fetch(`${this.apiEndpoint}/config/import`, {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify(config)
                    });

                    if (response.ok) {
                        this.showNotification('配置导入成功', 'success');
                        await this.loadConfig();
                    } else {
                        this.showNotification('导入失败: ' + response.statusText, 'error');
                    }
                } catch (error) {
                    this.showNotification('导入出错: ' + error.message, 'error');
                }
            }
        };
        input.click();
    }

    // 飞书推送管理功能
    async saveFeishuSettings() {
        const settings = {
            webhook_url: document.getElementById('feishuWebhookUrlInput')?.value || '',
            enabled: document.getElementById('feishuEnabledInput')?.checked || false
        };

        try {
            const response = await this._makeApiRequest('/feishu/settings', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(settings)
            });

            if (response.ok) {
                this.showNotification('飞书推送设置保存成功', 'success');
            } else {
                this.showNotification('保存失败: ' + response.statusText, 'error');
            }
        } catch (error) {
            this.showNotification('保存出错: ' + error.message, 'error');
        }
    }

    resetFeishuSettings() {
        if (confirm('确定要重置飞书推送设置吗？')) {
            document.getElementById('feishuWebhookUrlInput').value = '';
            document.getElementById('feishuEnabledInput').checked = false;
            this.showNotification('飞书推送设置已重置', 'info');
        }
    }

    async testFeishuConnection() {
        const button = document.getElementById('testFeishuConnection');
        const originalText = button.innerHTML;
        button.innerHTML = '<svg class="animate-spin w-4 h-4" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg> 测试中...';
        button.disabled = true;

        try {
            const response = await fetch(`${this.apiEndpoint}/feishu/test`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    message: '这是一条测试消息，用于验证飞书连接是否正常。'
                })
            });

            if (response.ok) {
                this.showNotification('飞书连接测试成功', 'success');
            } else {
                this.showNotification('测试失败: ' + response.statusText, 'error');
            }
        } catch (error) {
            this.showNotification('测试出错: ' + error.message, 'error');
        } finally {
            button.innerHTML = originalText;
            button.disabled = false;
        }
    }

    async processQueue() {
        const button = document.getElementById('processQueue');
        const originalText = button.innerHTML;
        button.innerHTML = '<svg class="animate-spin w-4 h-4" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg> 处理中...';
        button.disabled = true;

        try {
                            const response = await fetch(`${this.apiEndpoint}/feishu/process-queue`, { method: 'POST' });
            if (response.ok) {
                const result = await response.json();
                this.showNotification(`队列处理完成，成功推送 ${result.success_count} 条消息`, 'success');
                this.loadPushQueue();
            } else {
                this.showNotification('处理失败: ' + response.statusText, 'error');
            }
        } catch (error) {
            this.showNotification('处理出错: ' + error.message, 'error');
        } finally {
            button.innerHTML = originalText;
            button.disabled = false;
        }
    }

    async clearQueue() {
        if (confirm('确定要清空推送队列吗？此操作不可恢复。')) {
            try {
                const response = await fetch(`${this.apiEndpoint}/feishu/clear-queue`, { method: 'POST' });
                if (response.ok) {
                    this.showNotification('推送队列已清空', 'success');
                    this.loadPushQueue();
                } else {
                    this.showNotification('清空失败: ' + response.statusText, 'error');
                }
            } catch (error) {
                this.showNotification('清空出错: ' + error.message, 'error');
            }
        }
    }

    async clearPushHistory() {
        if (confirm('确定要清理推送历史吗？此操作不可恢复。')) {
            try {
                const response = await fetch(`${this.apiEndpoint}/feishu/clear-history`, { method: 'POST' });
                if (response.ok) {
                    this.showNotification('推送历史已清理', 'success');
                    this.loadPushHistory();
                } else {
                    this.showNotification('清理失败: ' + response.statusText, 'error');
                }
            } catch (error) {
                this.showNotification('清理出错: ' + error.message, 'error');
            }
        }
    }

    async savePushSettings() {
        const settings = {
            push_interval: parseInt(document.getElementById('pushInterval')?.value || 5),
            max_retries: parseInt(document.getElementById('maxPushRetries')?.value || 3),
            auto_retry_failed: document.getElementById('autoRetryFailed')?.checked || false,
            push_notifications: document.getElementById('pushNotifications')?.checked || false
        };

        try {
            const response = await fetch(`${this.apiEndpoint}/feishu/push-settings`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(settings)
            });

            if (response.ok) {
                this.showNotification('推送设置保存成功', 'success');
            } else {
                this.showNotification('保存失败: ' + response.statusText, 'error');
            }
        } catch (error) {
            this.showNotification('保存出错: ' + error.message, 'error');
        }
    }

    async loadPushHistory() {
        try {
            const filter = document.getElementById('pushHistoryFilter')?.value || 'all';
            const response = await fetch(`${this.apiEndpoint}/feishu/history?filter=${filter}`);
            
            if (response.ok) {
                const history = await response.json();
                this.renderPushHistory(history);
            } else {
                console.error('加载推送历史失败:', response.statusText);
            }
        } catch (error) {
            console.error('加载推送历史出错:', error);
        }
    }

    async loadPushQueue() {
        try {
            const response = await fetch(`${this.apiEndpoint}/feishu/queue`);
            
            if (response.ok) {
                const queue = await response.json();
                this.renderPushQueue(queue);
            } else {
                console.error('加载推送队列失败:', response.statusText);
            }
        } catch (error) {
            console.error('加载推送队列出错:', error);
        }
    }

    async loadRecentActivities() {
        try {
            const response = await fetch(`${this.apiEndpoint}/feishu/history?filter=all&limit=5`);
            
            if (response.ok) {
                const history = await response.json();
                this.renderRecentActivities(history.history || []);
            } else {
                console.error('加载最近活动失败:', response.statusText);
            }
        } catch (error) {
            console.error('加载最近活动出错:', error);
        }
    }

    renderRecentActivities(activities) {
        const container = document.getElementById('pushActivitiesList');
        if (!container) return;

        if (activities.length === 0) {
            container.innerHTML = `
                <div class="text-center text-zinc-500 py-4">
                    <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-8 h-8 mx-auto mb-2 text-zinc-600">
                        <path d="M12 8v4l3 3m6-3a9 9 0 1 1-18 0 9 9 0 0 1 18 0z"></path>
                    </svg>
                    <p class="text-sm">暂无最近活动</p>
                </div>
            `;
            return;
        }

        container.innerHTML = activities.map(activity => `
            <div class="flex items-start gap-3">
                <div class="w-2 h-2 rounded-full mt-2 ${activity.success ? 'bg-green-500' : 'bg-red-500'}"></div>
                <div class="flex-1">
                    <p class="text-sm text-zinc-300">${activity.success ? '推送成功' : '推送失败'}: ${activity.title}</p>
                    <p class="text-xs text-zinc-500">${this.formatTimeAgo(activity.created_at)}</p>
                </div>
            </div>
        `).join('');
    }

    formatTimeAgo(timestamp) {
        const now = new Date();
        const time = new Date(timestamp);
        const diffMs = now - time;
        const diffMins = Math.floor(diffMs / 60000);
        const diffHours = Math.floor(diffMs / 3600000);
        const diffDays = Math.floor(diffMs / 86400000);

        if (diffMins < 1) return '刚刚';
        if (diffMins < 60) return `${diffMins}分钟前`;
        if (diffHours < 24) return `${diffHours}小时前`;
        return `${diffDays}天前`;
    }

    renderPushHistory(history) {
        const container = document.getElementById('pushHistoryList');
        if (!container) return;

        if (history.length === 0) {
            container.innerHTML = `
                <div class="text-center text-zinc-500 py-8">
                    <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-12 h-12 mx-auto mb-4 text-zinc-600">
                        <path d="M12 8v4l3 3m6-3a9 9 0 1 1-18 0 9 9 0 0 1 18 0z"></path>
                    </svg>
                    <p>暂无推送历史</p>
                </div>
            `;
            return;
        }

        container.innerHTML = history.map(item => `
            <div class="flex items-center justify-between p-4 bg-zinc-700 rounded-lg">
                <div class="flex items-center gap-3">
                    <div class="w-2 h-2 rounded-full ${item.success ? 'bg-green-500' : 'bg-red-500'}"></div>
                    <div>
                        <p class="text-sm text-zinc-300">${item.title || '未知标题'}</p>
                        <p class="text-xs text-zinc-500">${item.subreddit} • ${new Date(item.timestamp).toLocaleString()}</p>
                    </div>
                </div>
                <div class="text-right">
                    <p class="text-sm font-medium ${item.success ? 'text-green-400' : 'text-red-400'}">
                        ${item.success ? '成功' : '失败'}
                    </p>
                    <p class="text-xs text-zinc-500">${item.response_time || 0}ms</p>
                </div>
            </div>
        `).join('');
    }

    renderPushQueue(queue) {
        const container = document.getElementById('pushQueueList');
        const countElement = document.getElementById('queueCount');
        
        if (!container) return;

        if (countElement) {
            countElement.textContent = `队列中: ${queue.length}`;
        }

        if (queue.length === 0) {
            container.innerHTML = `
                <div class="text-center text-zinc-500 py-8">
                    <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-12 h-12 mx-auto mb-4 text-zinc-600">
                        <path d="M12 8v4l3 3m6-3a9 9 0 1 1-18 0 9 9 0 0 1 18 0z"></path>
                    </svg>
                    <p>推送队列为空</p>
                </div>
            `;
            return;
        }

        container.innerHTML = queue.map(item => `
            <div class="flex items-center justify-between p-4 bg-zinc-700 rounded-lg">
                <div class="flex items-center gap-3">
                    <div class="w-2 h-2 bg-yellow-500 rounded-full"></div>
                    <div>
                        <p class="text-sm text-zinc-300">${item.title || '未知标题'}</p>
                        <p class="text-xs text-zinc-500">${item.subreddit} • 等待推送</p>
                    </div>
                </div>
                <div class="text-right">
                    <p class="text-sm text-zinc-400">重试: ${item.retry_count || 0}</p>
                    <p class="text-xs text-zinc-500">${new Date(item.added_time).toLocaleString()}</p>
                </div>
            </div>
        `).join('');
    }

    showNotification(message, type = 'info') {
        const container = document.getElementById('notificationContainer');
        if (!container) return;

        const notification = document.createElement('div');
        notification.className = `mb-4 p-4 rounded-lg shadow-lg transition-all duration-300 transform translate-x-full ${
            type === 'success' ? 'bg-green-600 text-white' :
            type === 'error' ? 'bg-red-600 text-white' :
            type === 'warning' ? 'bg-yellow-600 text-white' :
            'bg-blue-600 text-white'
        }`;
        
        notification.innerHTML = `
            <div class="flex items-center justify-between">
                <span>${message}</span>
                <button class="ml-4 text-white hover:text-gray-200" onclick="this.parentElement.parentElement.remove()">
                    <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                        <line x1="18" y1="6" x2="6" y2="18"></line>
                        <line x1="6" y1="6" x2="18" y2="18"></line>
                    </svg>
                </button>
            </div>
        `;

        container.appendChild(notification);
        
        // 动画效果
        setTimeout(() => {
            notification.classList.remove('translate-x-full');
        }, 100);

        // 自动移除
        setTimeout(() => {
            notification.classList.add('translate-x-full');
            setTimeout(() => {
                if (notification.parentElement) {
                    notification.remove();
                }
            }, 300);
        }, 5000);
    }
}

// 初始化配置管理器
document.addEventListener('DOMContentLoaded', () => {
    window.configManager = new ConfigManager();
    
    // 监听页面切换事件
    document.addEventListener('click', (e) => {
        if (e.target.classList.contains('nav-link')) {
            const page = e.target.dataset.page;
            if (page === 'config') {
                // 延迟一下确保页面切换完成
                setTimeout(() => {
                    if (window.configManager) {
                        window.configManager.loadConfig();
                    }
                }, 100);
            } else if (page === 'feishu') {
                // 延迟一下确保页面切换完成
                setTimeout(() => {
                    if (window.configManager) {
                        window.configManager.loadPushHistory();
                        window.configManager.loadPushQueue();
                        window.configManager.loadRecentActivities();
                    }
                }, 100);
            }
        }
    });
});
