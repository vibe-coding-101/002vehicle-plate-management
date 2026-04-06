#!/usr/bin/env bash
set -euo pipefail

# ============================================================
# 车牌管理系统 v0.3.0 一键部署脚本
# 用法: ./deploy.sh [start|stop|restart|status|logs|backup|help]
# ============================================================

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR"

# ---- 颜色定义 ----
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# ---- 工具函数 ----
info()    { echo -e "${CYAN}[INFO]${NC} $*"; }
success() { echo -e "${GREEN}[OK]${NC} $*"; }
warn()    { echo -e "${YELLOW}[WARN]${NC} $*"; }
error()   { echo -e "${RED}[ERROR]${NC} $*"; }

# ---- 清理临时文件 ----
TEMP_FILES=()
cleanup() {
    for f in "${TEMP_FILES[@]:-}"; do
        [ -f "$f" ] && rm -f "$f"
    done
    return 0
}
trap cleanup EXIT

# ---- 前置检查 ----
check_prerequisites() {
    # 检查 docker
    if ! command -v docker &>/dev/null; then
        error "Docker 未安装，请先安装 Docker"
        exit 1
    fi

    # 检查 Docker daemon 是否运行
    if ! docker info &>/dev/null; then
        error "Docker daemon 未运行，请先启动 Docker"
        exit 1
    fi

    # 检查 docker compose（兼容 v1/v2）
    if docker compose version &>/dev/null 2>&1; then
        COMPOSE_CMD="docker compose"
    elif command -v docker-compose &>/dev/null; then
        COMPOSE_CMD="docker-compose"
    else
        error "docker compose 未安装，请先安装 Docker Compose"
        exit 1
    fi

    success "前置检查通过 (compose: $COMPOSE_CMD)"
}

# ---- 环境初始化 ----
init_env() {
    if [ ! -f ".env" ]; then
        if [ ! -f ".env.example" ]; then
            error ".env.example 文件不存在，无法初始化环境"
            exit 1
        fi
        info "未检测到 .env 文件，从 .env.example 复制..."
        cp .env.example .env
        success "已创建 .env 文件"
    fi

    # 检查并自动生成 JWT_SECRET
    if grep -q '^JWT_SECRET=请替换为随机字符串' .env 2>/dev/null; then
        info "检测到 JWT_SECRET 为占位符，自动生成随机密钥..."
        local secret
        secret=$(openssl rand -hex 32)
        # 使用临时文件安全替换（兼容 macOS 和 Linux）
        local tmpfile
        tmpfile=$(mktemp)
        TEMP_FILES+=("$tmpfile")
        sed "s|^JWT_SECRET=请替换为随机字符串|JWT_SECRET=${secret}|" .env > "$tmpfile"
        mv "$tmpfile" .env
        success "JWT_SECRET 已自动生成并写入 .env"
    fi
}

# ---- 构建并启动 ----
do_start() {
    info "开始部署车牌管理系统 v0.3.0..."
    check_prerequisites
    init_env

    # 停止旧容器
    if [ -n "$($COMPOSE_CMD ps -q 2>/dev/null)" ]; then
        info "停止旧容器..."
        $COMPOSE_CMD down --remove-orphans
    fi

    # 构建并启动
    info "构建镜像并启动服务..."
    $COMPOSE_CMD up -d --build

    # 健康检查
    wait_for_healthy

    # 部署摘要
    print_summary
}

# ---- 停止服务 ----
do_stop() {
    info "停止所有服务..."
    $COMPOSE_CMD down --remove-orphans
    success "服务已停止"
}

# ---- 重启服务 ----
do_restart() {
    info "重启服务..."
    check_prerequisites
    $COMPOSE_CMD restart
    wait_for_healthy
    success "服务已重启"
}

# ---- 查看状态 ----
do_status() {
    $COMPOSE_CMD ps
}

# ---- 查看日志 ----
do_logs() {
    $COMPOSE_CMD logs -f --tail 100
}

# ---- 备份数据库 ----
do_backup() {
    check_prerequisites

    # 检查 postgres 容器是否运行
    if ! $COMPOSE_CMD ps postgres --format json 2>/dev/null | grep -q '"running"' \
        && ! $COMPOSE_CMD ps postgres 2>/dev/null | grep -q 'running\|Up'; then
        error "postgres 容器未运行，无法备份"
        exit 1
    fi

    local backup_dir="$PROJECT_DIR/backups"
    local timestamp
    timestamp=$(date +%Y%m%d_%H%M%S)
    local backup_file="$backup_dir/backup_${timestamp}.sql"

    mkdir -p "$backup_dir"
    info "开始备份数据库..."

    # 读取数据库名
    local db_name
    db_name=$(grep '^POSTGRES_DB=' .env | cut -d'=' -f2)
    db_name="${db_name:-vehicle_plate_management}"

    local db_user
    db_user=$(grep '^POSTGRES_USER=' .env | cut -d'=' -f2)
    db_user="${db_user:-postgres}"

    $COMPOSE_CMD exec -T postgres pg_dump -U "$db_user" "$db_name" > "$backup_file"

    local file_size
    file_size=$(du -h "$backup_file" | cut -f1)
    success "数据库备份完成: $backup_file ($file_size)"
}

# ---- 健康检查等待 ----
wait_for_healthy() {
    local max_wait=120
    local interval=5
    local elapsed=0

    info "等待服务健康检查通过（最多 ${max_wait} 秒）..."

    while [ $elapsed -lt $max_wait ]; do
        local all_healthy=true

        # 检查每个服务
        for service in postgres backend frontend; do
            local status
            status=$($COMPOSE_CMD ps "$service" --format "{{.Health}}" 2>/dev/null || echo "unknown")
            if [ "$status" != "healthy" ]; then
                status=$($COMPOSE_CMD ps "$service" 2>/dev/null | tail -1 | awk '{print $NF}' || echo "unknown")
                if echo "$status" | grep -qi "healthy"; then
                    : # healthy
                else
                    all_healthy=false
                fi
            fi
        done

        if $all_healthy; then
            success "所有服务健康检查通过 (耗时 ${elapsed}s)"
            return 0
        fi

        sleep $interval
        elapsed=$((elapsed + interval))
        echo -e "  ${YELLOW}...${NC} 等待中 (${elapsed}s / ${max_wait}s)"
    done

    warn "健康检查超时，部分服务可能未就绪"
    $COMPOSE_CMD ps
    return 1
}

# ---- 部署摘要 ----
print_summary() {
    echo ""
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}  车牌管理系统 v0.3.0 部署完成${NC}"
    echo -e "${GREEN}========================================${NC}"
    echo ""

    # 验证后端 health
    local backend_ok="FAIL"
    if curl -sf http://localhost/api/v1/health >/dev/null 2>&1; then
        backend_ok="OK"
    fi

    # 验证前端
    local frontend_ok="FAIL"
    if curl -sf http://localhost/ >/dev/null 2>&1; then
        frontend_ok="OK"
    fi

    echo -e "  前端访问:  http://localhost        [${backend_ok}]"
    echo -e "  后端 API:  http://localhost/api/v1  [${backend_ok}]"
    echo -e "  健康检查:  http://localhost/api/v1/health"
    echo ""
    echo -e "  默认账号: admin / admin123"
    echo ""
    echo -e "  常用命令:"
    echo -e "    ./deploy.sh status   查看服务状态"
    echo -e "    ./deploy.sh logs     查看实时日志"
    echo -e "    ./deploy.sh stop     停止服务"
    echo -e "    ./deploy.sh backup   备份数据库"
    echo ""
    echo -e "${GREEN}========================================${NC}"
}

# ---- 帮助信息 ----
show_help() {
    echo ""
    echo "车牌管理系统 v0.3.0 部署脚本"
    echo ""
    echo "用法: ./deploy.sh [命令]"
    echo ""
    echo "命令:"
    echo "  start     构建 + 启动 + 健康检查（默认）"
    echo "  stop      停止所有服务"
    echo "  restart   重启所有服务"
    echo "  status    查看服务状态"
    echo "  logs      查看实时日志（最近 100 行）"
    echo "  backup    备份数据库到 backups/ 目录"
    echo "  help      显示此帮助信息"
    echo ""
}

# ---- 主入口 ----
main() {
    local cmd="${1:-start}"

    case "$cmd" in
        start)
            do_start
            ;;
        stop)
            do_stop
            ;;
        restart)
            do_restart
            ;;
        status)
            do_status
            ;;
        logs)
            do_logs
            ;;
        backup)
            do_backup
            ;;
        help|--help|-h)
            show_help
            ;;
        *)
            error "未知命令: $cmd"
            show_help
            exit 1
            ;;
    esac
}

main "$@"
