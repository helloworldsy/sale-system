# Production deployment and security checklist

Deploy the stack (FastAPI, Celery, Postgres, Redis, React admin UI) on a cloud VM with Docker Compose. **Do not** expose Postgres or Redis to the public internet.

## Architecture (summary)

- **Edge**: TLS termination + static files + reverse proxy to the API (see [deploy/nginx.example.conf](deploy/nginx.example.conf)).
- **App**: [docker-compose.prod.yml](docker-compose.prod.yml) (standalone production file; dev remains [docker-compose.yml](docker-compose.yml)).
- **Secrets**: copy [`.env.production.example`](.env.production.example) to `.env` on the server; never commit real values.

---

## 1. Cloud firewall / security groups (required)

Configure the provider security group (or `ufw` / `firewalld`) so that:

| Rule | Action |
|------|--------|
| **Inbound TCP 80, 443** | Allow from `0.0.0.0/0` (or CDN only if you terminate TLS upstream). |
| **Inbound TCP 22 (SSH)** | Allow **only** your IP / bastion / use vendor “session manager” instead of open SSH. |
| **Inbound TCP 5432, 6379, 8000** | **Deny** from the internet. Postgres and Redis must be reachable only on the Docker internal network. The API should be reached via Nginx on 443, not raw `:8000`. |

With [docker-compose.prod.yml](docker-compose.prod.yml), Postgres and Redis have **no** published host ports. The API is bound to **127.0.0.1:8000** so only the host’s Nginx (or another local proxy) can reach Uvicorn.

**Verification**: from an external host, `nmap -p 5432,6379,8000 your-server` should show filtered/closed.

---

## 2. First-time server setup (non-code)

1. Install Docker Engine + Docker Compose plugin.
2. Clone the repo (or deploy artifacts only).
3. Copy `.env.production.example` → `.env` and fill **all** secrets (see file comments).
4. Build frontend: `cd frontend && npm ci && npm run build` — deploy `frontend/dist` behind Nginx (or build in CI and rsync). If the API is on another origin, set `VITE_API_BASE=https://api.example.com` for that build so the SPA calls the correct host.
5. TLS: use Let’s Encrypt (e.g. `certbot` with Nginx) or Caddy; enable **HSTS** once stable.
6. OS: unattended upgrades or patch cadence; disable password SSH if using keys; consider `fail2ban` or vendor brute-force protection.

---

## 3. Start the stack

From the repository root:

```bash
docker compose -f docker-compose.prod.yml --env-file .env build
docker compose -f docker-compose.prod.yml --env-file .env run --rm app alembic upgrade head
docker compose -f docker-compose.prod.yml --env-file .env up -d
```

Point Nginx at `http://127.0.0.1:8000` for `/api/` (see example config).

---

## 4. Environment / secrets (rotation)

Rotate periodically and after any suspected leak:

- `POSTGRES_PASSWORD`, `REDIS_PASSWORD`
- `ADMIN_API_TOKEN` (update the value stored in the browser localStorage after change)
- `SECRET_KEY`, `FERNET_KEY`

Prefer a **secrets manager** (AWS Secrets Manager, GCP Secret Manager, etc.) or inject env from your orchestrator instead of long-lived plain `.env` on disk.

---

## 5. Backups and monitoring

### PostgreSQL backup

Example (run via cron on the host; set `COMPOSE_PROJECT_NAME` if needed):

```bash
./deploy/backup-postgres.sh
```

Defaults: writes `backup-YYYYmmdd-HHMM.sql.gz` under `./data/backups`. **Test restore** to a scratch database quarterly.

### Monitoring

- Uptime: HTTP GET `https://your-domain/health` (liveness) and optionally `GET /api/v1/system/health` (includes DB check; keep frequency low).
- Disk: alert on volume use for `./data/postgres`, `./data/images`, logs.
- Application logs: JSON logs include `trace_id`; aggregate with your log stack if desired.

---

## 6. Application hardening (already in repo)

| Item | Configuration |
|------|-----------------|
| CORS | Set `CORS_ORIGINS` to comma-separated frontend origins (no `*` in production). |
| OpenAPI / Swagger | Set `EXPOSE_OPENAPI=false` to disable `/docs`, `/redoc`, and `/openapi.json`. |
| Security headers | `SECURITY_HEADERS_ENABLED=true` (default): `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`. |
| Admin API | Set a strong `ADMIN_API_TOKEN`; front-end sends `Authorization: Bearer …`. |
| Rate limiting | Use `limit_req` in Nginx (example file); tune for your traffic. |

---

## 7. Pre-flight checklist (print and tick)

- [ ] Security group: only 80/443 (and restricted SSH) open to the world.
- [ ] No public ports for Postgres, Redis, or raw Uvicorn.
- [ ] `.env` on server uses strong passwords and tokens; not in git.
- [ ] `DEBUG=false`, `EXPOSE_OPENAPI=false` (if you do not want public API docs).
- [ ] `CORS_ORIGINS` matches the real admin UI origin(s).
- [ ] TLS certificate valid and auto-renewed.
- [ ] `alembic upgrade head` applied after deploy.
- [ ] Backup job scheduled; restore tested once.
- [ ] Frontend built with correct `VITE_API_BASE` if API and UI are on different origins.

---

## 8. Optional next steps

- Managed RDS / managed Redis instead of containers.
- WAF / DDoS protection from the cloud vendor.
- Multi-user auth (OAuth2 / JWT) instead of a single shared admin token.
