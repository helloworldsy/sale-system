#!/usr/bin/env bash
# Auto-setup and run the stack on macOS (local Python + Docker for Postgres/Redis).
# Usage:
#   ./dev-mac.sh                      # postgres+redis in Docker, API on :8000
#   ./dev-mac.sh --with-celery        # also worker + beat
#   ./dev-mac.sh --with-frontend      # also Vite on :5173
#   ./dev-mac.sh --no-docker          # no containers — you must have Postgres/Redis on localhost
#   ./dev-mac.sh --no-docker --docker-db   # API local, but start only Postgres+Redis via Docker
#
# If pulls from docker.io time out:
#   DEV_MAC_REGISTRY_MIRROR=1 ./dev-mac.sh
#
# Python deps must NOT go on system site-packages: use project venv (default) or conda.
# Default: creates/uses backend/.venv. To use conda (or another env), activate it and:
#   export SALE_PYTHON="$(command -v python)"
#   ./dev-mac.sh
#
# Host Python for venv: prefers Homebrew python@3.12 even when PATH still has old python3.
# Override: export SALE_HOST_PYTHON3="$(brew --prefix python@3.12)/bin/python3.12"
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND="$ROOT/backend"

if [[ -n "${SALE_PYTHON:-}" ]]; then
  PY="$SALE_PYTHON"
  if [[ ! -x "$PY" ]]; then
    echo "SALE_PYTHON is not an executable interpreter: $PY" >&2
    echo "Example after conda activate sale-system: export SALE_PYTHON=\"\$(command -v python)\"" >&2
    exit 1
  fi
  echo "Using SALE_PYTHON (isolated env, no backend/.venv): $PY"
else
  VENV="$BACKEND/.venv"
  PY="$VENV/bin/python"
fi

# --no-docker alone: do not start any containers (must have DB/Redis already).
# --docker-db: start postgres+redis via Compose (even if --no-docker is set).
NO_DOCKER=0
DOCKER_DB=0
WITH_CELERY=0
WITH_FRONTEND=0

for arg in "$@"; do
  case "$arg" in
    --no-docker) NO_DOCKER=1 ;;
    --docker-db) DOCKER_DB=1 ;;
    --with-celery) WITH_CELERY=1 ;;
    --with-frontend) WITH_FRONTEND=1 ;;
    -h|--help)
      cat <<'EOF'
Usage: ./dev-mac.sh [options]

  (default)        Start Postgres+Redis via Docker, venv, migrate, API on :8000
  --no-docker      Do not start Docker (Postgres must listen on 127.0.0.1:5432)
  --docker-db      Start only Postgres+Redis via Docker (use with --no-docker for
                   local API + frontend while DB runs in containers)
  --with-celery    Celery worker + beat (needs Redis on 127.0.0.1:6379)
  --with-frontend  npm install + Vite on :5173
  -h, --help       Show this help

Examples:
  ./dev-mac.sh --with-frontend
  ./dev-mac.sh --no-docker --docker-db --with-frontend   # common: no full stack in Docker

If Compose is not detected, set e.g.  export DEV_MAC_DOCKER_COMPOSE="docker compose"
  or  export DEV_MAC_DOCKER_COMPOSE="/opt/homebrew/bin/docker-compose"

If Docker Hub is slow/unreachable:  export DEV_MAC_REGISTRY_MIRROR=1
EOF
      exit 0
      ;;
    *)
      echo "Unknown option: $arg (try --help)" >&2
      exit 1
      ;;
  esac
done

CREATE_VENV_PYTHON=""
if [[ -z "${SALE_PYTHON:-}" ]]; then
  _MAC_SH_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  # shellcheck source=mac-resolve-python3.sh
  source "$_MAC_SH_DIR/mac-resolve-python3.sh"
  if ! CREATE_VENV_PYTHON="$(mac_resolve_python3)"; then
    CREATE_VENV_PYTHON=""
  fi
fi

# Start DB containers unless user disabled Docker entirely without --docker-db
START_DB_CONTAINERS=1
if [[ "$NO_DOCKER" -eq 1 && "$DOCKER_DB" -eq 0 ]]; then
  START_DB_CONTAINERS=0
fi

PIDS=()
cleanup() {
  for pid in "${PIDS[@]:-}"; do
    if kill -0 "$pid" 2>/dev/null; then
      kill "$pid" 2>/dev/null || true
    fi
  done
}
trap cleanup EXIT INT TERM

need_cmd() {
  command -v "$1" >/dev/null 2>&1 || {
    echo "Missing required command: $1" >&2
    exit 1
  }
}

if [[ -z "${SALE_PYTHON:-}" ]]; then
  if [[ -z "$CREATE_VENV_PYTHON" ]]; then
    echo "No Python >= 3.10 found for creating backend/.venv." >&2
    echo "Install: brew install python@3.12" >&2
    echo "Then: export PATH=\"\$(brew --prefix python@3.12)/bin:\$PATH\"" >&2
    echo "Or: export SALE_HOST_PYTHON3=\"\$(brew --prefix python@3.12)/bin/python3.12\"" >&2
    exit 1
  fi
fi

wait_for_tcp() {
  local host="$1" port="$2" label="$3" max="${4:-45}"
  local i=0
  while [[ "$i" -lt "$max" ]]; do
    if nc -z "$host" "$port" 2>/dev/null; then
      return 0
    fi
    sleep 1
    i=$((i + 1))
  done
  echo "Timed out waiting for $label (${host}:${port})." >&2
  return 1
}

# Sets global DC as array: e.g. (docker compose) or (/opt/homebrew/bin/docker-compose)
pick_docker_compose() {
  DC=()
  if [[ -n "${DEV_MAC_DOCKER_COMPOSE:-}" ]]; then
    # shellcheck disable=SC2206
    DC=(${DEV_MAC_DOCKER_COMPOSE})
    if "${DC[@]}" version &>/dev/null || "${DC[@]}" --version &>/dev/null; then
      return 0
    fi
    echo "DEV_MAC_DOCKER_COMPOSE is set but not working: ${DEV_MAC_DOCKER_COMPOSE}" >&2
    DC=()
  fi

  if command -v docker >/dev/null 2>&1; then
    if docker compose version &>/dev/null; then
      DC=(docker compose)
      return 0
    fi
  fi

  local c
  for c in docker-compose /usr/local/bin/docker-compose /opt/homebrew/bin/docker-compose; do
    if command -v "$c" >/dev/null 2>&1 || [[ -x "$c" ]]; then
      if "$c" version &>/dev/null || "$c" --version &>/dev/null; then
        DC=("$c")
        return 0
      fi
    fi
  done

  echo "Docker Compose was not found." >&2
  echo "" >&2
  if ! command -v docker >/dev/null 2>&1; then
    echo "  • Install Docker Desktop for Mac: https://docs.docker.com/desktop/install/mac-install/" >&2
    echo "  • Start Docker Desktop, then retry." >&2
  else
    echo "  Docker is installed, but the Compose plugin/command is missing. Try one of:" >&2
    echo "  • Docker Desktop → Settings → General → enable \"Use Docker Compose V2\"" >&2
    echo "  • Or:  brew install docker-compose" >&2
    echo "  • Or set the command explicitly, e.g.:" >&2
    echo "      export DEV_MAC_DOCKER_COMPOSE=\"docker compose\"" >&2
    echo "      export DEV_MAC_DOCKER_COMPOSE=\"/opt/homebrew/bin/docker-compose\"" >&2
    echo "" >&2
    echo "Diagnostics (docker compose):" >&2
    docker compose version 2>&1 | sed 's/^/    /' >&2 || true
  fi
  exit 1
}

if [[ "$START_DB_CONTAINERS" -eq 1 ]]; then
  need_cmd docker
  pick_docker_compose
fi

if [[ ! -f "$ROOT/.env" ]]; then
  echo "Creating .env from .env.example ..."
  cp "$ROOT/.env.example" "$ROOT/.env"
  echo "Edit $ROOT/.env for secrets (Telegram, ADMIN_API_TOKEN, etc.)."
fi

mkdir -p "$ROOT/data/images" "$ROOT/data/postgres" "$ROOT/data/redis"

# Optional: load secrets from .env; DB hostnames for Compose service names are fixed below for host-side processes.
if [[ -f "$ROOT/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "$ROOT/.env"
  set +a
fi

# DB URLs: with Docker DB containers, force localhost + compose credentials.
# With --no-docker / ./dev-local.sh: keep .env values, or default to current macOS user (Homebrew Postgres).
export IMAGES_DIR="${IMAGES_DIR:-$ROOT/data/images}"
if [[ "$START_DB_CONTAINERS" -eq 1 ]]; then
  export DATABASE_URL="postgresql+asyncpg://postgres:postgres@127.0.0.1:5432/reseller"
  export DATABASE_URL_SYNC="postgresql+psycopg://postgres:postgres@127.0.0.1:5432/reseller"
  export REDIS_URL="redis://127.0.0.1:6379/0"
  export CELERY_BROKER_URL="redis://127.0.0.1:6379/1"
  export CELERY_RESULT_BACKEND="redis://127.0.0.1:6379/2"
else
  _local_user="$(whoami)"
  # Homebrew Postgres has no role "postgres" (Docker does). Rewrite docker-style user when host is already local.
  _db_urls="${DATABASE_URL:-}${DATABASE_URL_SYNC:-}"
  _localhost_postgres_role=0
  if [[ "$_db_urls" == *"://postgres:"*@"127.0.0.1"* ]] || [[ "$_db_urls" == *"://postgres:"*@"localhost"* ]] \
    || [[ "$_db_urls" == *"://postgres@127.0.0.1"* ]] || [[ "$_db_urls" == *"://postgres@localhost"* ]]; then
    _localhost_postgres_role=1
  fi
  if [[ "${DATABASE_URL:-}" == *"@postgres:"* ]] || [[ "${DATABASE_URL_SYNC:-}" == *"@postgres:"* ]]; then
    echo "Local dev: ignoring Docker hostname 'postgres' in .env → ${_local_user}@127.0.0.1 (see docs/LOCAL_DEV.zh.md)." >&2
    export DATABASE_URL="postgresql+asyncpg://${_local_user}@127.0.0.1:5432/reseller"
    export DATABASE_URL_SYNC="postgresql+psycopg://${_local_user}@127.0.0.1:5432/reseller"
  elif [[ "$_localhost_postgres_role" -eq 1 ]]; then
    echo "Local dev: role 'postgres' does not exist on Homebrew Postgres — using ${_local_user}@127.0.0.1 (see docs/LOCAL_DEV.zh.md)." >&2
    export DATABASE_URL="postgresql+asyncpg://${_local_user}@127.0.0.1:5432/reseller"
    export DATABASE_URL_SYNC="postgresql+psycopg://${_local_user}@127.0.0.1:5432/reseller"
  else
    export DATABASE_URL="${DATABASE_URL:-postgresql+asyncpg://${_local_user}@127.0.0.1:5432/reseller}"
    export DATABASE_URL_SYNC="${DATABASE_URL_SYNC:-postgresql+psycopg://${_local_user}@127.0.0.1:5432/reseller}"
  fi
  if [[ "${REDIS_URL:-}" == *"redis://redis:"* ]] || [[ "${CELERY_BROKER_URL:-}" == *"redis://redis:"* ]]; then
    export REDIS_URL="redis://127.0.0.1:6379/0"
    export CELERY_BROKER_URL="redis://127.0.0.1:6379/1"
    export CELERY_RESULT_BACKEND="redis://127.0.0.1:6379/2"
  else
    export REDIS_URL="${REDIS_URL:-redis://127.0.0.1:6379/0}"
    export CELERY_BROKER_URL="${CELERY_BROKER_URL:-redis://127.0.0.1:6379/1}"
    export CELERY_RESULT_BACKEND="${CELERY_RESULT_BACKEND:-redis://127.0.0.1:6379/2}"
  fi
fi

# Extra compose files (relative paths after cd "$ROOT")
COMPOSE_FILES=(docker-compose.yml)
if [[ "${DEV_MAC_REGISTRY_MIRROR:-0}" == "1" ]] || [[ "${DEV_MAC_REGISTRY_MIRROR:-}" =~ ^[Yy]([Ee][Ss])?$ ]]; then
  COMPOSE_FILES+=(docker-compose.registry-mirror.yml)
  echo "Using docker-compose.registry-mirror.yml for Postgres/Redis (see POSTGRES_MIRROR_IMAGE / REDIS_MIRROR_IMAGE in .env)."
fi

compose_run() {
  local args=()
  local f
  for f in "${COMPOSE_FILES[@]}"; do
    args+=(-f "$f")
  done
  (cd "$ROOT" && "${DC[@]}" "${args[@]}" "$@")
}

if [[ "$START_DB_CONTAINERS" -eq 1 ]]; then
  echo "Starting Postgres and Redis (${DC[*]} ${COMPOSE_FILES[*]}) ..."
  compose_run up -d postgres redis

  echo "Waiting for Postgres to accept connections ..."
  for _ in {1..45}; do
    if compose_run exec -T postgres pg_isready -U postgres -d reseller >/dev/null 2>&1; then
      break
    fi
    sleep 1
  done
  if ! compose_run exec -T postgres pg_isready -U postgres -d reseller >/dev/null 2>&1; then
    echo "Postgres did not become ready in time." >&2
    exit 1
  fi
else
  echo "Using existing Postgres/Redis on localhost (no Docker DB startup)."
  if ! wait_for_tcp 127.0.0.1 5432 "Postgres"; then
    echo "" >&2
    echo "Nothing is listening on 127.0.0.1:5432. Fix one of:" >&2
    echo "  1) Start Postgres locally, or" >&2
    echo "  2) Run:  ./dev-mac.sh --docker-db --with-frontend   (adds DB containers; drop --no-docker or pair with --docker-db)" >&2
    echo "  3) Run:  ./dev-mac.sh   (default: starts Postgres+Redis in Docker)" >&2
    exit 1
  fi
  if [[ "$WITH_CELERY" -eq 1 ]]; then
    wait_for_tcp 127.0.0.1 6379 "Redis" 15 || exit 1
  fi
fi

if [[ -z "${SALE_PYTHON:-}" ]]; then
  if [[ ! -x "$PY" ]]; then
    echo "Creating Python venv at $VENV with $CREATE_VENV_PYTHON (never install project deps with system pip) ..."
    "$CREATE_VENV_PYTHON" -m venv "$VENV"
  fi
fi

echo "Installing Python dependencies into this interpreter's environment ..."
"$PY" -m pip install -q -r "$BACKEND/requirements.txt"

echo "Running Alembic migrations ..."
(cd "$BACKEND" && "$PY" -m alembic upgrade head)

if [[ "$WITH_CELERY" -eq 1 ]]; then
  echo "Starting Celery worker + beat ..."
  export PYTHONPATH="$BACKEND:$ROOT/worker"
  (cd "$ROOT/worker" && "$PY" -m celery -A celery_app worker --loglevel=INFO) &
  PIDS+=("$!")
  (cd "$ROOT/worker" && "$PY" -m celery -A celery_app beat --loglevel=INFO) &
  PIDS+=("$!")
fi

if [[ "$WITH_FRONTEND" -eq 1 ]]; then
  need_cmd npm
  echo "Installing frontend deps and starting Vite ..."
  (cd "$ROOT/frontend" && npm install --silent)
  (cd "$ROOT/frontend" && npm run dev -- --host 127.0.0.1) &
  PIDS+=("$!")
fi

echo ""
echo "API:   http://127.0.0.1:8000/docs"
echo "Press Ctrl+C to stop (background Celery/frontend jobs will be stopped)."
echo ""

cd "$BACKEND"
exec "$PY" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
