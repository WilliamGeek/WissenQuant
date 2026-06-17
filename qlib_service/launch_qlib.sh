#!/bin/bash
# Qlib 服务启动脚本（在 WSL2 内部执行）
# 由 start_qlib_wsl.ps1 或 start.bat 调用

ACTION="${1:-start}"

export PYTHONPATH='/mnt/d/VS Code Creation/qlib'
export QLIB_SERVICE_PORT="${QLIB_SERVICE_PORT:-8100}"
LOG_FILE="/tmp/qlib_service.log"

case "$ACTION" in
    stop)
        echo "Stopping Qlib service..."
        pkill -f 'python3 main.py' 2>/dev/null
        sleep 1
        echo "Qlib service stopped"
        exit 0
        ;;
    start)
        ;;
    *)
        echo "Usage: $0 {start|stop}"
        exit 1
        ;;
esac

# 清理旧进程
pkill -f 'python3 main.py' 2>/dev/null
sleep 2

# 清空旧日志
> "$LOG_FILE"

# 启动服务
cd /mnt/f/WissenQuant/qlib_service || exit 1
source /home/debian/qlib_svc_venv/bin/activate

# 使用 setsid 确保进程独立于父会话
setsid python3 main.py >> "$LOG_FILE" 2>&1 &

# 等待服务就绪（最多60秒）
for i in $(seq 1 60); do
    if curl -sf "http://localhost:$QLIB_SERVICE_PORT/health" > /dev/null 2>&1; then
        echo "Qlib service started successfully on port $QLIB_SERVICE_PORT"
        exit 0
    fi
    sleep 1
done

echo "ERROR: Qlib service failed to start within 60 seconds"
tail -20 "$LOG_FILE"
exit 1
