#!/bin/bash

# 批量管理所有用户
ACTION=$1

# 颜色输出
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

if [ -z "$ACTION" ]; then
    echo "用法: $0 <start|stop|restart|status>"
    exit 1
fi

echo -e "${GREEN}📋 批量操作: $ACTION${NC}"
echo ""

# 查找所有用户
for compose_file in docker-compose.*.yml; do
    if [ -f "$compose_file" ] && [[ ! "$compose_file" =~ (fast|prod|multi-user) ]]; then
        user=$(echo "$compose_file" | sed 's/docker-compose\.\(.*\)\.yml/\1/')
        
        case "$ACTION" in
            start)
                echo -e "🚀 启动用户: ${GREEN}$user${NC}"
                docker-compose -f "$compose_file" up -d
                ;;
            stop)
                echo -e "🛑 停止用户: ${YELLOW}$user${NC}"
                docker-compose -f "$compose_file" down
                ;;
            restart)
                echo -e "🔄 重启用户: ${YELLOW}$user${NC}"
                docker-compose -f "$compose_file" restart
                ;;
            status)
                echo -e "📊 用户: ${GREEN}$user${NC}"
                docker-compose -f "$compose_file" ps
                echo ""
                ;;
            *)
                echo "未知操作: $ACTION"
                exit 1
                ;;
        esac
    fi
done

echo ""
echo -e "${GREEN}✅ 批量操作完成！${NC}"





