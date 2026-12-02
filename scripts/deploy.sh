#!/bin/sh
set -eu
[ -f .env ] || { echo "缺少 .env，请先运行 ./scripts/install.sh"; exit 1; }
if grep -q '^GBP_MONITOR_PASSWORD=change-this-before-running$' .env; then
  echo "请先修改 .env 中的默认密码"; exit 1
fi
docker compose build
docker compose run --rm web python migrate.py
docker compose up -d web collector
docker compose ps
echo "已启动本机服务：http://127.0.0.1:${GBP_MONITOR_HTTP_PORT:-8518}"
