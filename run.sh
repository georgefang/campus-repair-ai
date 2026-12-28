#!/usr/bin/env bash
# 本机后台运行管理：./run.sh [start|stop|restart|status|logs]
set -euo pipefail

PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"
RUNTIME_DIR="$PROJECT_DIR/runtime"
PID_FILE="$RUNTIME_DIR/app.pid"
LOG_FILE="$RUNTIME_DIR/app.log"
LOCK_DIR="$RUNTIME_DIR/run.lock"
PYTHON_BIN="${PYTHON_BIN:-python3}"
if [[ -x "$PROJECT_DIR/.venv/bin/python" && "$PYTHON_BIN" == python3 ]]; then
    PYTHON_BIN="$PROJECT_DIR/.venv/bin/python"
fi

usage() {
    echo "用法：$0 {start|stop|restart|status|logs}（默认 start）"
    echo "日志：$LOG_FILE"
}

# 同时检查 PID 和进程命令，避免误操作其他程序。
is_running() {
    [[ -f "$PID_FILE" ]] || return 1
    PID="$(cat "$PID_FILE")"
    [[ "$PID" =~ ^[0-9]+$ && "$PID" -gt 1 ]] || return 1
    kill -0 "$PID" 2>/dev/null || return 1
    local command_line
    command_line="$(ps -p "$PID" -o command= 2>/dev/null)" || return 1
    [[ "$command_line" == *"-m campus_repair"* ]]
}

start_app() {
    if is_running; then
        echo "服务已在运行，PID=$PID"
        return 0
    fi
    rm -f "$PID_FILE"
    if [[ ! -f .env ]]; then
        echo "缺少 .env，请先执行：cp .env.example .env，并按需修改配置。" >&2
        return 1
    fi
    command -v "$PYTHON_BIN" >/dev/null 2>&1 || {
        echo "找不到 Python：$PYTHON_BIN" >&2
        return 1
    }
    # 只检查配置；不在 shell 中 source .env。
    "$PYTHON_BIN" -c 'from campus_repair.config import Settings; Settings.from_env()'
    nohup "$PYTHON_BIN" -u -m campus_repair >> "$LOG_FILE" 2>&1 < /dev/null &
    PID=$!
    echo "$PID" > "$PID_FILE"
    sleep 1
    if is_running; then
        echo "服务已在后台启动，PID=$PID"
        echo "访问地址与运行日志：$LOG_FILE"
    else
        rm -f "$PID_FILE"
        echo "服务启动失败，最近日志：" >&2
        tail -n 20 "$LOG_FILE" >&2
        return 1
    fi
}

stop_app() {
    if ! is_running; then
        rm -f "$PID_FILE"
        echo "服务未运行。"
        return 0
    fi
    kill -TERM "$PID"
    for ((i=0; i<50; i++)); do
        if ! is_running; then
            rm -f "$PID_FILE"
            echo "服务已停止。"
            return 0
        fi
        sleep 0.1
    done
    echo "服务未在 5 秒内退出，保留 PID 文件，请检查日志。" >&2
    return 1
}

ACTION="${1:-start}"
case "$ACTION" in
    -h|--help|help) usage; exit 0 ;;
    start|stop|restart|status|logs) ;;
    *) usage >&2; exit 2 ;;
esac
mkdir -p "$RUNTIME_DIR"
if [[ "$ACTION" == logs ]]; then
    touch "$LOG_FILE"
    exec tail -n 100 -f "$LOG_FILE"
fi
# 防止多个管理命令同时修改 PID 文件。
if ! mkdir "$LOCK_DIR" 2>/dev/null; then
    echo "另一个管理命令正在运行。若上次异常中断，请确认后删除 $LOCK_DIR。" >&2
    exit 1
fi
trap 'rmdir "$LOCK_DIR" 2>/dev/null || true' EXIT
case "$ACTION" in
    start) start_app ;;
    stop) stop_app ;;
    restart) stop_app; start_app ;;
    status)
        if is_running; then
            echo "服务正在运行，PID=$PID"
        else
            echo "服务未运行。"
            exit 1
        fi
        ;;
esac
