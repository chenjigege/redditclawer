#!/bin/bash

# 一键部署多用户隔离系统
echo "🚀 开始部署多用户隔离系统..."

# 创建必要的目录
echo "📁 创建目录结构..."
mkdir -p config/users
mkdir -p data/users
mkdir -p logs/users
mkdir -p exports/users

# 设置权限
chmod +x manage-users.sh
chmod +x update-cloud.sh

# 创建示例用户（可选）
read -p "是否创建示例用户？(yes/no): " create_example

if [ "$create_example" == "yes" ]; then
    echo ""
    echo "📝 创建示例用户..."
    
    # 用户1
    read -p "输入第一个用户名 (默认: user1): " user1
    user1=${user1:-user1}
    read -p "输入用户1的端口 (默认: 5002): " port1
    port1=${port1:-5002}
    ./manage-users.sh create "$user1" "$port1"
    
    # 用户2
    read -p "是否创建第二个用户？(yes/no): " create_user2
    if [ "$create_user2" == "yes" ]; then
        read -p "输入第二个用户名 (默认: user2): " user2
        user2=${user2:-user2}
        read -p "输入用户2的端口 (默认: 5003): " port2
        port2=${port2:-5003}
        ./manage-users.sh create "$user2" "$port2"
    fi
    
    # 用户3
    read -p "是否创建第三个用户？(yes/no): " create_user3
    if [ "$create_user3" == "yes" ]; then
        read -p "输入第三个用户名 (默认: user3): " user3
        user3=${user3:-user3}
        read -p "输入用户3的端口 (默认: 5004): " port3
        port3=${port3:-5004}
        ./manage-users.sh create "$user3" "$port3"
    fi
fi

echo ""
echo "✅ 多用户隔离系统部署完成！"
echo ""
echo "📋 管理命令:"
echo "  ./manage-users.sh list                    # 列出所有用户"
echo "  ./manage-users.sh create <用户> <端口>    # 创建新用户"
echo "  ./manage-users.sh start <用户>            # 启动用户服务"
echo "  ./manage-users.sh stop <用户>             # 停止用户服务"
echo "  ./manage-users.sh remove <用户>           # 删除用户"
echo ""
echo "🌐 获取服务器IP: curl ifconfig.me"





