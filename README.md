# Outdoor gear reselling — monitoring & ops

Personal-scale stack: **FastAPI** (async API), **PostgreSQL**, **Redis**, **Celery + Beat** (collection schedule), **React + Ant Design** (admin UI).

For a full **requirements and implementation reference** (modules, APIs, data model, deployment), see **[docs/SYSTEM_REFERENCE.md](docs/SYSTEM_REFERENCE.md)**.

### 不用 Docker，本机直接跑（macOS）

1. 用 Homebrew 安装并启动 PostgreSQL、（可选）Redis，并创建库 `reseller`。  
2. 复制 `.env.example` → `.env`；若仍指向 Docker 里的 `postgres` / `redis` 主机名，可不用改——[`./dev-local.sh`](dev-local.sh) 会自动改成本机 `127.0.0.1` 与当前系统用户。  
3. 仓库根目录执行：`./dev-local.sh`（可加 `--with-frontend`）。

详细步骤与排错见 **[docs/LOCAL_DEV.zh.md](docs/LOCAL_DEV.zh.md)**。环境自检：`./check-setup-mac.sh`（`--install` 只在 `backend/.venv` 里装包；也可用 `--install --conda`）。不要用系统全局 `pip` 装本项目依赖。

### Docker Hub pull timeouts (`context deadline exceeded`)

Plain `docker compose pull` only reads `docker-compose.yml`; it still uses `postgres:16-alpine` / `redis:7-alpine` from Docker Hub unless you override them.

**Fastest fix — second compose file** (defaults to **AWS Public ECR** copies of Docker’s official `postgres` / `redis` images, not docker.io):

```bash
cd /path/to/sale_system
docker compose -f docker-compose.yml -f docker-compose.registry-mirror.yml pull
docker compose -f docker-compose.yml -f docker-compose.registry-mirror.yml up -d postgres redis
```

If you still see **TLS handshake timeout** on a mirror CDN (e.g. DaoCloud’s `*.daocloud.vip`), either try the command above (ECR defaults), or in `.env` set `POSTGRES_MIRROR_IMAGE` / `REDIS_MIRROR_IMAGE` to another registry, or use **VPN** and set them to `postgres:16-alpine` / `redis:7-alpine` so layers come from Docker Hub only.

**Or** run the dev script with:

```bash
export DEV_MAC_REGISTRY_MIRROR=1
./dev-mac.sh
```

You can also put `DEV_MAC_REGISTRY_MIRROR=1` in `.env` (it is loaded before Compose runs in `dev-mac.sh`).

**Other options:**

1. **Registry mirror** in Docker Desktop → *Settings* → *Docker Engine* → `"registry-mirrors": ["https://…"]`.  
2. **Override images** in `.env` (Compose substitutes `${POSTGRES_IMAGE}` / `${REDIS_IMAGE}` in `docker-compose.yml`):

   ```bash
   POSTGRES_IMAGE=docker.m.daocloud.io/library/postgres:16-alpine
   REDIS_IMAGE=docker.m.daocloud.io/library/redis:7-alpine
   ```

   Then `docker compose pull` from the repo root picks those up automatically.

## Production (cloud VM)

See **[DEPLOY.md](DEPLOY.md)** for firewall rules, TLS, [docker-compose.prod.yml](docker-compose.prod.yml), [deploy/nginx.example.conf](deploy/nginx.example.conf), and [`.env.production.example`](.env.production.example).

## Quick start (Docker)

1. Copy env template and set secrets:

   ```bash
   cp .env.example .env
   ```

   Fill at least `DATABASE_URL` / `DATABASE_URL_SYNC` if you change Postgres credentials. For Telegram alerts set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`. Set `ADMIN_API_TOKEN` for API auth (send as `Authorization: Bearer <token>` or `X-Admin-Token`).

2. Build and start:

   ```bash
   docker compose up -d --build postgres redis
   docker compose run --rm app alembic upgrade head
   docker compose up -d
   ```

3. API: `http://localhost:8000/docs`  
   UI: `http://localhost:5173` (when using the `frontend` dev service below) or build the static bundle.

### Services

| Service   | Role                                      |
|-----------|-------------------------------------------|
| `app`     | FastAPI + OpenAPI                         |
| `worker`  | Celery worker (collection tasks)          |
| `beat`    | Celery beat (due-variant sweep each minute) |
| `postgres`| Primary database                          |
| `redis`   | Celery broker/backend                     |

## Local development (Python)

On macOS you can automate Docker (Postgres + Redis), an isolated Python env (`backend/.venv` by default), migrations, and Uvicorn. To use **conda** instead, activate your env and run with `export SALE_PYTHON="$(command -v python)"` before `./dev-mac.sh` / `./dev-local.sh` (see `backend/environment.yml`).

```bash
./dev-mac.sh                              # Postgres+Redis in Docker, API on :8000
./dev-mac.sh --with-celery                # + scheduled collection
./dev-mac.sh --with-frontend              # + Vite UI on :5173
./dev-mac.sh --no-docker --docker-db --with-frontend   # DB in Docker, API+Vite on host (avoids “connection refused” on :5432)
```

`--no-docker` alone expects Postgres on `127.0.0.1:5432` already. If you skipped Docker entirely, use **`--docker-db`** with `--no-docker` to start only Postgres+Redis containers, or run **`./dev-mac.sh`** without `--no-docker`.

**Docker Compose not found:** install/enable Compose (Docker Desktop → Settings → General → “Use Docker Compose V2”), or `brew install docker-compose`, or point the script at your binary:

```bash
export DEV_MAC_DOCKER_COMPOSE="docker compose"
# or: export DEV_MAC_DOCKER_COMPOSE="/opt/homebrew/bin/docker-compose"
./dev-mac.sh
```

Manual steps:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/reseller
export DATABASE_URL_SYNC=postgresql+psycopg://postgres:postgres@localhost:5432/reseller
python -m alembic upgrade head
python -m uvicorn app.main:app --reload
```

Celery (from repo root, `PYTHONPATH` must include `backend` and `worker`):

```bash
export PYTHONPATH=backend:worker
python -m celery -A celery_app worker -l INFO --workdir worker
python -m celery -A celery_app beat -l INFO --workdir worker
```

## Frontend

```bash
cd frontend
npm install
npm run dev
```

`vite.config.ts` proxies `/api` to `http://localhost:8000`.

## Compliance

Respect each retailer’s **terms of service** and **robots.txt**. Keep request rates modest; this project includes jitter and configurable concurrency. Do not store buyer PII from marketplaces.

## Layout

- [`backend/app`](backend/app) — API, models, crawler adapters, alerts, matcher, channels  
- [`worker`](worker) — Celery app and tasks  
- [`frontend`](frontend) — Admin UI  
