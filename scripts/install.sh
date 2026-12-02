#!/bin/sh
set -eu
command -v docker >/dev/null 2>&1 || { echo "请先安装 Docker Engine 与 Compose 插件"; exit 1; }
docker compose version >/dev/null
[ -f .env ] || cp .env.example .env
echo "安装准备完成。请先编辑 .env 中的密码和获准数据源，再运行 ./scripts/deploy.sh"
