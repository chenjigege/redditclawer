#!/bin/bash

# Reddit爬虫Docker部署脚本
# 使用方法: ./deploy-docker.sh [dev|prod]

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查Docker是否安装
check_docker() {
    if ! command -v docker &> /dev/null; then
        log_error "Docker未安装，请先安装Docker"
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose未安装，请先安装Docker Compose"
        exit 1
    fi
    
    log_success "Docker环境检查通过"
}

# 检查配置文件
check_config() {
    if [ ! -f "config/reddit_config.json" ]; then
        log_error "配置文件 config/reddit_config.json 不存在"
        exit 1
    fi
    
    # 检查必要的配置项
    if ! grep -q "reddit_client_id" config/reddit_config.json; then
        log_warning "Reddit API配置可能不完整，请检查 config/reddit_config.json"
    fi
    
    if ! grep -q "feishu_webhook_url" config/reddit_config.json; then
        log_warning "飞书Webhook配置可能不完整，请检查 config/reddit_config.json"
    fi
    
    log_success "配置文件检查完成"
}

# 创建必要的目录
create_directories() {
    log_info "创建必要的目录..."
    mkdir -p data logs exports
    log_success "目录创建完成"
}

# 停止现有容器
stop_existing() {
    log_info "停止现有容器..."
    docker-compose -f docker-compose.yml down 2>/dev/null || true
    docker-compose -f docker-compose.prod.yml down 2>/dev/null || true
    log_success "现有容器已停止"
}

# 构建镜像
build_image() {
    log_info "构建Docker镜像..."
    docker build -t reddit-crawler:latest .
    log_success "镜像构建完成"
}

# 部署开发环境
deploy_dev() {
    log_info "部署开发环境..."
    docker-compose -f docker-compose.yml up -d
    log_success "开发环境部署完成"
}

# 部署生产环境
deploy_prod() {
    log_info "部署生产环境..."
    docker-compose -f docker-compose.prod.yml up -d
    log_success "生产环境部署完成"
}

# 检查服务状态
check_status() {
    log_info "检查服务状态..."
    sleep 10
    
    if curl -f http://localhost:5002/api/health > /dev/null 2>&1; then
        log_success "服务启动成功！"
        echo ""
        echo "🌐 访问地址:"
        echo "   - API: http://localhost:5002"
        echo "   - 前端: http://localhost:5002 (通过API服务)"
        echo ""
        echo "📊 健康检查:"
        curl -s http://localhost:5002/api/health | python3 -m json.tool 2>/dev/null || echo "健康检查API响应异常"
    else
        log_error "服务启动失败，请检查日志"
        echo ""
        echo "📋 查看日志命令:"
        echo "   docker-compose logs -f"
        exit 1
    fi
}

# 显示帮助信息
show_help() {
    echo "Reddit爬虫Docker部署脚本"
    echo ""
    echo "使用方法:"
    echo "  $0 [dev|prod]"
    echo ""
    echo "参数:"
    echo "  dev   - 部署开发环境 (默认)"
    echo "  prod  - 部署生产环境"
    echo ""
    echo "示例:"
    echo "  $0        # 部署开发环境"
    echo "  $0 dev    # 部署开发环境"
    echo "  $0 prod   # 部署生产环境"
    echo ""
    echo "其他命令:"
    echo "  docker-compose logs -f     # 查看日志"
    echo "  docker-compose down        # 停止服务"
    echo "  docker-compose restart     # 重启服务"
}

# 主函数
main() {
    local env=${1:-dev}
    
    echo "🚀 Reddit爬虫Docker部署脚本"
    echo "================================"
    
    case $env in
        "dev"|"development")
            log_info "准备部署开发环境..."
            check_docker
            check_config
            create_directories
            stop_existing
            build_image
            deploy_dev
            check_status
            ;;
        "prod"|"production")
            log_info "准备部署生产环境..."
            check_docker
            check_config
            create_directories
            stop_existing
            build_image
            deploy_prod
            check_status
            ;;
        "help"|"-h"|"--help")
            show_help
            ;;
        *)
            log_error "未知环境: $env"
            show_help
            exit 1
            ;;
    esac
    
    echo ""
    log_success "部署完成！🎉"
}

# 执行主函数
main "$@"
