/**
 * 主题管理器 - Reddit爬虫数据中心核心模块
 * 支持主题切换、数据过滤、统计展示等功能
 */

class ThemeManager {
    constructor() {
        this.currentTheme = 'all';
        this.isComparisonMode = false;
        this.selectedThemes = [];
        this.themeConfigs = {};
        this.themeCounts = {};
        this.lastUpdateTimes = {};
        
        // 使用统一配置管理
        this.apiBase = Config.getApiBaseUrl();
        
        console.log('🎨 主题管理器初始化...');
        this.init();
    }
    
    async init() {
        try {
            // 加载主题配置
            await this.loadThemeConfigs();
            
            // 绑定事件监听器
            this.bindEventListeners();
            
            // 加载用户偏好
            await this.loadUserPreferences();
            
            // 更新主题统计
            await this.updateThemeStats();
            
            console.log('✅ 主题管理器初始化完成');
        } catch (error) {
            console.error('❌ 主题管理器初始化失败:', error);
        }
    }
    
    async loadThemeConfigs() {
        try {
            const response = await fetch(`${this.apiBase}/api/themes/list`);
            const data = await response.json();
            
            if (data.success) {
                data.themes.forEach(theme => {
                    this.themeConfigs[theme.theme_id] = theme;
                });
                console.log('📋 主题配置加载完成:', Object.keys(this.themeConfigs));
            }
        } catch (error) {
            console.error('❌ 加载主题配置失败:', error);
        }
    }
    
    bindEventListeners() {
        // 键盘快捷键支持
        document.addEventListener('keydown', (e) => {
            if (e.altKey) {
                switch(e.key) {
                    case '1': this.switchTheme('all'); break;
                    case '2': this.switchTheme('eufyMakeOfficial'); break;
                    case '3': this.switchTheme('lego'); break;
                    case '4': this.switchTheme('xToolOfficial'); break;
                    case '5': this.switchTheme('cricut'); break;
                }
            }
        });
        
        // 定期更新主题统计
        setInterval(() => {
            this.updateThemeStats();
        }, 30000); // 每30秒更新一次
    }
    
    async switchTheme(themeId) {
        if (themeId === this.currentTheme && !this.isComparisonMode) {
            return;
        }
        
        console.log(`🎯 切换到主题: ${themeId}`);
        
        try {
            // 显示加载状态
            this.showLoadingState();
            
            // 更新当前主题
            this.currentTheme = themeId;
            
            // 更新UI状态
            this.updateActiveThemeTab(themeId);
            this.updateCurrentThemeInfo(themeId);
            
            // 加载主题数据
            await this.loadThemeData(themeId);
            
            // 保存用户偏好
            await this.saveUserPreference();
            
            // 触发主题切换事件
            this.dispatchThemeChangeEvent(themeId);
            
        } catch (error) {
            console.error('❌ 主题切换失败:', error);
            this.showError('主题切换失败，请重试');
        } finally {
            this.hideLoadingState();
        }
    }
    
    async loadThemeData(themeId) {
        try {
            const response = await fetch(`${this.apiBase}/api/datacenter/theme/${themeId}`);
            const data = await response.json();
            
            if (data.success) {
                // 触发数据更新事件
                window.dispatchEvent(new CustomEvent('themeDataUpdated', {
                    detail: { themeId, data: data.data }
                }));
                
                console.log(`📊 主题数据加载完成: ${themeId}`);
                return data;
            } else {
                throw new Error(data.error || '数据加载失败');
            }
        } catch (error) {
            console.error(`❌ 加载主题数据失败 (${themeId}):`, error);
            throw error;
        }
    }
    
    updateActiveThemeTab(themeId) {
        // 移除所有活动状态
        document.querySelectorAll('.theme-tab').forEach(tab => {
            tab.classList.remove('active');
        });
        
        // 添加当前主题的活动状态
        const currentTab = document.querySelector(`.theme-tab[data-theme="${themeId}"]`);
        if (currentTab) {
            currentTab.classList.add('active');
        }
    }
    
    updateCurrentThemeInfo(themeId) {
        const config = this.themeConfigs[themeId];
        if (!config) return;
        
        const nameElement = document.getElementById('currentThemeName');
        const descElement = document.getElementById('currentThemeDesc');
        const timeElement = document.getElementById('lastUpdateTime');
        
        if (nameElement) nameElement.textContent = config.theme_name;
        if (descElement) descElement.textContent = config.theme_description;
        if (timeElement) {
            const now = new Date().toLocaleTimeString('zh-CN');
            timeElement.textContent = now;
            this.lastUpdateTimes[themeId] = now;
        }
    }
    
    async updateThemeStats() {
        try {
            const response = await fetch(`${this.apiBase}/api/datacenter/theme-stats`);
            const stats = await response.json();
            
            // 更新各主题的数据量显示
            Object.keys(stats).forEach(themeId => {
                this.updateThemeCount(themeId, stats[themeId].total);
                
                // 检查是否有新数据
                if (stats[themeId].hasNew) {
                    this.showNewDataIndicator(themeId);
                }
            });
            
        } catch (error) {
            console.warn('⚠️ 主题统计更新失败:', error);
        }
    }
    
    updateThemeCount(themeId, count) {
        this.themeCounts[themeId] = count;
        
        const countElement = document.getElementById(`${this.getThemePrefix(themeId)}-count`);
        if (countElement) {
            countElement.textContent = count;
        }
    }
    
    showNewDataIndicator(themeId) {
        const indicator = document.getElementById(`${this.getThemePrefix(themeId)}-new`);
        if (indicator) {
            indicator.classList.remove('d-none');
            
            // 5秒后自动隐藏
            setTimeout(() => {
                indicator.classList.add('d-none');
            }, 5000);
        }
    }
    
    getThemePrefix(themeId) {
        const prefixMap = {
            'all': 'all',
            'eufyMakeOfficial': 'eufy',
            'lego': 'lego',
            'xToolOfficial': 'xtool',
            'cricut': 'cricut'
        };
        return prefixMap[themeId] || themeId;
    }
    
    toggleThemeComparison() {
        this.isComparisonMode = !this.isComparisonMode;
        
        const wrapper = document.querySelector('.theme-navigation-wrapper');
        if (this.isComparisonMode) {
            wrapper.classList.add('theme-comparison-mode');
            this.selectedThemes = [this.currentTheme];
        } else {
            wrapper.classList.remove('theme-comparison-mode');
            this.selectedThemes = [];
        }
        
        console.log(`📊 对比模式: ${this.isComparisonMode ? '开启' : '关闭'}`);
    }
    
    showLoadingState() {
        const info = document.getElementById('currentThemeInfo');
        if (info) {
            info.style.opacity = '0.6';
        }
    }
    
    hideLoadingState() {
        const info = document.getElementById('currentThemeInfo');
        if (info) {
            info.style.opacity = '1';
        }
    }
    
    showError(message) {
        console.error('❌ 主题管理器错误:', message);
        // 这里可以集成更优雅的错误提示
        alert(message);
    }
    
    async saveUserPreference() {
        try {
            const response = await fetch(`${this.apiBase}/api/themes/switch`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    theme_id: this.currentTheme,
                    user_id: 'default'
                })
            });
            
            const data = await response.json();
            if (!data.success) {
                console.warn('⚠️ 保存主题偏好失败:', data.error);
            }
        } catch (error) {
            console.warn('⚠️ 保存主题偏好失败:', error);
        }
    }
    
    async loadUserPreferences() {
        try {
            const response = await fetch(`${this.apiBase}/api/themes/preferences?user_id=default`);
            const data = await response.json();
            
            if (data.success && data.preferences.last_viewed_theme) {
                const lastTheme = data.preferences.last_viewed_theme;
                if (this.themeConfigs[lastTheme]) {
                    await this.switchTheme(lastTheme);
                }
            }
        } catch (error) {
            console.warn('⚠️ 加载用户偏好失败:', error);
        }
    }
    
    dispatchThemeChangeEvent(themeId) {
        window.dispatchEvent(new CustomEvent('themeChanged', {
            detail: { 
                themeId, 
                config: this.themeConfigs[themeId],
                isComparisonMode: this.isComparisonMode 
            }
        }));
    }
    
    getCurrentThemeConfig() {
        return this.themeConfigs[this.currentTheme];
    }
    
    getCurrentThemeFilters() {
        const config = this.getCurrentThemeConfig();
        return config?.subreddits || [];
    }
}

// 全局主题管理器实例
let themeManager;

// 全局函数，供HTML调用
window.switchTheme = function(themeId) {
    if (themeManager) {
        themeManager.switchTheme(themeId);
    }
};

window.toggleThemeComparison = function() {
    if (themeManager) {
        themeManager.toggleThemeComparison();
    }
};

// 页面加载完成后初始化主题管理器
document.addEventListener('DOMContentLoaded', function() {
    // 延迟初始化，确保其他模块先加载
    setTimeout(() => {
        themeManager = new ThemeManager();
    }, 1000);
});

// 导出给其他模块使用
if (typeof module !== 'undefined' && module.exports) {
    module.exports = ThemeManager;
}