#!/usr/bin/env bash
# 本地跑 API：不用 Docker。需要本机 PostgreSQL 已在 127.0.0.1:5432 监听，且 .env 中连接串正确。
# 用法：./dev-local.sh
#      ./dev-local.sh --with-frontend
#      ./dev-local.sh --with-celery   # 需要本机 Redis :6379
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "$ROOT/dev-mac.sh" --no-docker "$@"
