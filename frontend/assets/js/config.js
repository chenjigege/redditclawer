/**
 * 统一配置管理
 * 负责前端环境检测和API地址管理
 */

class Config {
    static async getApiBaseUrl() {
        // 优先使用环境变量
        if (window.API_BASE_URL) {
            return window.API_BASE_URL;
        }
        
        // 始终使用当前页面的origin，支持localhost和内网IP访问
        return window.location.origin;
    }
    
    static async getPortConfig() {
        try {
            // 尝试从后端获取端口配置
            const response = await fetch('/api/config/ports');
            if (response.ok) {
                const data = await response.json();
                return data.ports;
            }
        } catch (error) {
            console.warn('无法从后端获取端口配置:', error);
        }
        
        // 回退到默认配置
        return {
            backend_port: window.BACKEND_PORT || 5002,
            frontend_port: window.FRONTEND_PORT || 8004
        };
    }
    
    static getFrontendUrl() {
        if (window.FRONTEND_URL) {
            return window.FRONTEND_URL;
        }
        
        const isDevelopment = this.isDevelopment();
        
        if (isDevelopment) {
            const frontendPort = window.FRONTEND_PORT || '8004';
            return `http://localhost:${frontendPort}`;
        } else {
            return window.location.origin;
        }
    }
    
    static async getApiEndpoint() {
        const baseUrl = await this.getApiBaseUrl();
        return `${baseUrl}/api`;
    }
    
    static isDevelopment() {
        return window.location.hostname === 'localhost' || 
               window.location.hostname === '127.0.0.1' ||
               window.location.hostname === '0.0.0.0';
    }
    
    static isProduction() {
        return !this.isDevelopment();
    }
    
    static getEnvironment() {
        return this.isDevelopment() ? 'development' : 'production';
    }
    
    static async getConfig() {
        return {
            environment: this.getEnvironment(),
            apiBaseUrl: await this.getApiBaseUrl(),
            apiEndpoint: await this.getApiEndpoint(),
            frontendUrl: this.getFrontendUrl(),
            isDevelopment: this.isDevelopment(),
            isProduction: this.isProduction()
        };
    }
}

// 导出给其他模块使用
if (typeof module !== 'undefined' && module.exports) {
    module.exports = Config;
} else {
    window.Config = Config;
}
