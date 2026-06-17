#!/bin/bash
# Start Kronos Prediction Service on WSL2
# Port: 8101

# Kill existing service
pkill -f 'kronos_service' 2>/dev/null || true
sleep 2

# Activate venv
source /home/debian/Projects/wissenquant/venv/bin/activate

# Set environment
export HF_ENDPOINT=https://hf-mirror.com
export KRONOS_SERVICE_PORT=8101
export KRONOS_LOG_LEVEL=INFO

# Change to scripts directory
cd /home/debian/Projects/wissenquant/scripts

# Clear old log
> /tmp/kronos_service.log

# Start service in background
echo "Starting Kronos Prediction Service..."
nohup python3 /mnt/f/WissenQuant/scripts/kronos_service.py >> /tmp/kronos_service.log 2>&1 &
SERVICE_PID=$!
echo $SERVICE_PID > /tmp/kronos_service.pid

# Wait for startup
echo "Waiting for service to start..."
sleep 15

# Check if running
if kill -0 $SERVICE_PID 2>/dev/null; then
    echo "Kronos Service started with PID $SERVICE_PID"
    echo "Health: http://localhost:8101/health"
    echo "API Docs: http://localhost:8101/docs"
    echo ""
    echo "Recent logs:"
    tail -10 /tmp/kronos_service.log
else
    echo "Service failed to start!"
    echo "Last 30 lines of log:"
    tail -30 /tmp/kronos_service.log
    exit 1
fi