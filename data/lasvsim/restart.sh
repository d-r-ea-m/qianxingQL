#!/bin/bash
# 定义PID文件路径
PID_FILE="lasvsim.pid"
INSTALL_DIR=/home/hxf/rubbish/qianxingRL/data/lasvsim

# 检查PID文件是否存在
if [ -f "$PID_FILE" ]; then
    # 读取PID文件中的PID
    OLD_PID=$(cat "$PID_FILE")
    
    # 检查PID对应的进程是否存在并杀死它
    if ps -p $OLD_PID > /dev/null 2>&1; then
        echo "kill旧程序占用PID $OLD_PID"
        kill -9 $OLD_PID
    fi
fi

# 随眠，等端口释放
sleep 10

# 切换到安装目录
cd "$INSTALL_DIR" || {
    echo "切换安装目录失败: $INSTALL_DIR"
    exit 1
}

# 启动服务并使用nohup运行，重定向输出到日志文件
nohup ./opensim run --log_level WarnLevel --addr :8290 --saas_endpoint https://qianxing-api.risenlighten.com > output.log 2>&1 &

# 获取新的PID并保存到PID文件中
NEW_PID=$!
echo $NEW_PID > "$PID_FILE"

echo "opensim启动的PID $NEW_PID"