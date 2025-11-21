/**
 * 端口配置管理
 * 从后端API获取端口配置，避免硬编码
 */

class PortConfig {
    static async getPorts() {
        try {
            // 尝试从后端获取端口配置
            const response = await fetch('/api/config/ports');
            if (response.ok) {
                return await response.json();
            }
        } catch (error) {
            console.warn('无法从后端获取端口配置，使用默认值:', error);
        }
        
        // 回退到默认配置
        return {
            backend_port: window.BACKEND_PORT || 5002,
            frontend_port: window.FRONTEND_PORT || 8004
        };
    }
    
    static async getApiBaseUrl() {
        const ports = await this.getPorts();
        const isDevelopment = this.isDevelopment();
        
        if (isDevelopment) {
            return `http://localhost:${ports.backend_port}`;
        } else {
            return window.location.origin;
        }
    }
    
    static isDevelopment() {
        return window.location.hostname === 'localhost' || 
               window.location.hostname === '127.0.0.1' ||
               window.location.hostname === '0.0.0.0';
    }
}

// 导出给其他模块使用
if (typeof module !== 'undefined' && module.exports) {
    module.exports = PortConfig;
} else {
    window.PortConfig = PortConfig;
}
