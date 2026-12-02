#!/bin/sh
set -eu
[ "$#" -eq 1 ] || { echo "用法: ./scripts/restore.sh backups/文件.db"; exit 1; }
[ -f "$1" ] || { echo "找不到备份文件: $1"; exit 1; }
container=$(docker compose ps -q web)
docker cp "$1" "$container:/tmp/restore.db"
docker compose exec -T web python backup_restore.py restore /tmp/restore.db
docker compose restart web collector
echo "恢复完成；恢复前数据库已自动安全备份"
