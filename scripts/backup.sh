#!/bin/sh
set -eu
mkdir -p backups
docker compose exec -T web python backup_restore.py backup --destination /data/backups
container=$(docker compose ps -q web)
docker cp "$container:/data/backups/." ./backups/
echo "备份已复制到 ./backups"
