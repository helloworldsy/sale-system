# Sale System — Requirements and Implementation Reference

This document describes the **outdoor gear price monitoring and reselling** stack: intended behavior, module boundaries, API catalog, data model, and implementation details. It is the canonical reference for engineers and AI assistants refining or extending the system.

---

## 1. Purpose and Scope

### 1.1 Business Intent

The system supports a **personal-scale** cross-border reselling operation:

1. **Price monitoring** — Crawl configured outdoor-gear retail sites (REI, Backcountry, generic), record price and availability history on a schedule, and re-fetch periodically.
2. **Smart alerting** — Fire Telegram notifications when configurable rules trigger (price below threshold, percentage drop, restock, historic low).
3. **Catalog structure** — Organize data as **logical products** (canonical items) → **product variants** (SKU-level, with normalized attributes) → **variant URLs** (per-site tracking links).
4. **Entity resolution** — Match new/ambiguous variants to existing logical products via UPC/EAN, SKU prefix, and fuzzy name matching, with a human review queue for uncertain matches.
5. **Operations pipeline** — Record **purchase orders** with foreign currency + FX conversion, track **inventory** lots through transit → in-stock → locked → sold, and generate **Xianyu listing packages** (title, description, tags, pricing) for manual marketplace publish.
6. **Cost management** — Compute landed CNY unit costs from foreign prices, exchange rates, and allocated shipping/tax/other costs.

### 1.2 Non-Goals (Current Codebase)

- **Not** multi-tenant SaaS: single shared `ADMIN_API_TOKEN` for all API protection.
- **Not** full OAuth/user accounts: no per-user sessions (browser stores token in `localStorage`).
- **`CRAWLER_USE_PLAYWRIGHT`** exists in config but is **not wired** into any adapter; crawling is HTTP-only (aiohttp).
- **Compliance** with retailer ToS / robots.txt is the operator's responsibility; not enforced in code.

---

## 2. High-Level Architecture

```mermaid
flowchart TB
  subgraph client [Admin Client]
    UI["React + Ant Design SPA"]
  end
  subgraph host [Application Host]
    API["FastAPI / Uvicorn"]
    W[Celery Worker]
    B[Celery Beat]
  end
  subgraph data [Data Layer]
    PG[(PostgreSQL)]
    RD[(Redis)]
  end
  subgraph external [External Services]
    Retail[Retail Websites]
    TG[Telegram Bot API]
  end
  UI -->|"HTTPS / Bearer token"| API
  API --> PG
  API --> RD
  W --> PG
  W --> RD
  B -->|"schedule tasks"| RD
  W -->|"crawl"| Retail
  API -->|"ingest/collect"| Retail
  API -->|"alert fire"| TG
```

- **FastAPI** serves `/api/v1/*`; settings loaded from environment via `pydantic-settings`.
- **PostgreSQL** is the system of record (SQLAlchemy 2.x async for API; sync URL for Alembic).
- **Redis** backs Celery broker + result backend (separate logical DB indexes).
- **Celery Beat** runs a 60-second schedule task that queries due variants and dispatches collection tasks.

### 2.1 Data Flow: Price Collection

```mermaid
sequenceDiagram
  participant Beat as Celery Beat
  participant Worker as Celery Worker
  participant DB as PostgreSQL
  participant Site as Retail Site
  participant TG as Telegram

  Beat->>Worker: run_due_collections (every 60s)
  Worker->>DB: SELECT due variants (next_check_at <= now)
  loop each variant
    Worker->>DB: Load variant URLs + site config
    loop each URL
      Worker->>Site: HTTP GET (via SessionManager)
      Site-->>Worker: HTML response
      Worker->>Worker: Parse (JSON-LD / adapter)
      Worker->>DB: INSERT price_history
    end
    Worker->>DB: UPDATE variant (best price, next_check_at)
    Worker->>DB: Evaluate alert rules
    alt rule fires
      Worker->>TG: Send notification
    end
  end
```

### 2.2 Data Flow: URL Ingest

```mermaid
sequenceDiagram
  participant UI as Admin UI
  participant API as FastAPI
  participant DB as PostgreSQL
  participant Site as Retail Site

  UI->>API: POST /variants/ingest-url {url, site_id?}
  API->>DB: Check duplicate VariantUrl
  API->>Site: Reachability check (httpx GET)
  API->>Site: Fetch + parse (adapter pipeline)
  API->>DB: Find/create LogicalProduct
  API->>DB: Find/create ProductVariant
  API->>DB: Create VariantUrl
  API-->>UI: {logical_product_id, variant_ids}
```

### 2.3 Data Flow: Purchase → Listing

```mermaid
sequenceDiagram
  participant UI as Admin UI
  participant API as FastAPI
  participant DB as PostgreSQL

  UI->>API: POST /purchases (foreign cost + FX)
  API->>DB: Create PurchaseOrder + Inventory (in_transit)
  UI->>API: POST /inventory/:id/arrive
  API->>DB: Status → in_stock, lock costs
  UI->>API: POST /channels/xianyu/package
  API->>DB: Load variant + latest PO cost
  API-->>UI: Markdown + JSON listing package
  UI->>API: POST /channels/listings (draft)
  UI->>API: PATCH /channels/listings/:id/external
  API->>DB: Status → published
```

---

## 3. Repository Layout

| Path | Role |
|------|------|
| `backend/` | FastAPI app (`app.main:app`), SQLAlchemy models, services, crawler, alerts, matcher, Alembic migrations |
| `worker/` | Celery app (`celery_app`), task modules (`tasks/collection.py`) — imports `app.*` via `PYTHONPATH` |
| `frontend/` | Vite + React + Ant Design admin UI |
| `docker-compose.yml` | Development stack: Postgres/Redis ports published, app bind-mounts, `uvicorn --reload` |
| `docker-compose.prod.yml` | Production stack: no DB/Redis host ports, Redis password, `127.0.0.1:8000`, multi-worker Uvicorn |
| `Dockerfile` | Python 3.12 slim image; copies `backend/` and `worker/`; default CMD uvicorn |
| `deploy/` | Nginx example (TLS, rate limit, API proxy), Postgres backup script |
| `DEPLOY.md` | Operational checklist: firewall, TLS, secrets, backups |
| `docs/` | This reference doc, Chinese local dev guide |
| `.env.example` / `.env.production.example` | Environment templates |

---

## 4. Technology Stack

| Layer | Choice | Version |
|-------|--------|---------|
| API framework | FastAPI + Pydantic v2 + pydantic-settings | ≥0.100 |
| ASGI server | Uvicorn (standard extras) | ≥0.24 |
| ORM | SQLAlchemy 2.x async (asyncpg + psycopg binary) | ≥2.0 |
| Migrations | Alembic | ≥1.13 |
| HTTP client (crawler) | aiohttp (via SessionManager) | ≥3.9 |
| URL reachability | httpx | ≥0.25 |
| Task queue | Celery 5 + Redis | ≥5.3 |
| Logging | structlog + context vars (trace_id) | ≥23.0 |
| Fuzzy matching | rapidfuzz (token_set_ratio) | ≥3.0 |
| Image processing | Pillow | ≥10.0 |
| Frontend | React 18 + React Router 6 + Ant Design 5 + axios | — |
| Container base | `python:3.12-slim-bookworm` | 3.12 |

**Python**: project targets ≥ 3.10; Docker and docs assume 3.12.

---

## 5. Data Model (PostgreSQL)

Schema defined in Alembic revision `20260320_0001` (`backend/alembic/versions/20260320_0001_initial_schema.py`). Extension `pg_trgm` enabled for trigram GIN index.

### 5.1 Entity-Relationship Overview

```mermaid
erDiagram
  sites ||--o{ variant_urls : "tracked on"
  categories ||--o{ logical_products : "categorizes"
  logical_products ||--o{ product_variants : "has"
  product_variants ||--o{ variant_urls : "monitored via"
  product_variants ||--o{ price_history : "observed as"
  product_variants ||--o{ purchase_orders : "bought via"
  product_variants ||--o{ inventory : "stocked as"
  product_variants ||--o{ channel_listings : "listed on"
  purchase_orders ||--o{ inventory : "creates"
  inventory ||--o{ channel_listings : "reserved for"
  product_variants ||--o{ entity_match_candidates : "source"
  logical_products ||--o{ entity_match_candidates : "target"
```

### 5.2 Table Details

#### `sites`
| Column | Type | Notes |
|--------|------|-------|
| `id` | VARCHAR(20) PK | e.g. `rei`, `backcountry`, `generic` |
| `name`, `domain` | VARCHAR | Display name, base domain |
| `base_url` | VARCHAR | Optional base URL |
| `currency` | VARCHAR(10) | Default `USD` |
| `timezone` | VARCHAR(50) | Default `UTC` |
| `adapter_class` | VARCHAR(100) | Python adapter class name |
| `request_config` | JSONB | Headers, UA, timeouts |
| `anti_detection_config` | JSONB | Delay, rotation settings |
| `rate_limits` | JSONB | `{max_per_minute: N}` — **exists in schema but not yet consumed by collection** |
| `is_active` | BOOLEAN | Default `true` |
| `health_score` | INTEGER | Default 100 |
| `last_success_at` | TIMESTAMP(tz) | Updated on successful crawl |

Seeded rows: `rei`, `backcountry`, `generic`.

#### `categories`
| Column | Type | Notes |
|--------|------|-------|
| `id` | SERIAL PK | |
| `name` | VARCHAR | |
| `parent_id` | FK → `categories.id` | `ON DELETE SET NULL`; self-referential hierarchy |
| `attributes_def` | JSONB | Default `{}` |

#### `logical_products`
| Column | Type | Notes |
|--------|------|-------|
| `id` | SERIAL PK | |
| `core_id` | VARCHAR UNIQUE | `"{brand[:12]}:{sha256[:20]}"` from brand + name |
| `canonical_name` | VARCHAR | GIN trigram index for fuzzy search |
| `brand` | VARCHAR | |
| `family`, `generation`, `variant_type` | VARCHAR | Optional hierarchy fields |
| `category_id` | FK → `categories.id` | `ON DELETE SET NULL` |
| `attributes_schema` | JSONB | |
| `description` | TEXT | |
| `primary_image_url` | VARCHAR | |
| `metadata` (mapped as `metadata_`) | JSONB | |
| `first_seen_at`, `last_synced_at` | TIMESTAMP(tz) | |
| `monitoring_status` | VARCHAR | Default `active` |
| `lifecycle_status` | VARCHAR | Default `monitoring` |

#### `product_variants`
| Column | Type | Notes |
|--------|------|-------|
| `id` | SERIAL PK | |
| `logical_product_id` | FK → `logical_products.id` | `ON DELETE CASCADE` |
| `variant_key` | VARCHAR | From `site_sku` or `default` |
| `normalized_attributes` | JSONB | Size, color, parsed offer data |
| `size_normalized`, `color_normalized` | VARCHAR | Extracted normalized values |
| `site_mappings` | JSONB | `{site_id: {sku, url}}` per site |
| `current_best_price` | NUMERIC(10,2) | |
| `current_best_site` | VARCHAR | |
| `availability_status` | VARCHAR | |
| `priority_score` | INTEGER | Default 50; drives check interval |
| `check_interval_minutes` | INTEGER | Default 60 |
| `last_check_at`, `next_check_at` | TIMESTAMP(tz) | Scheduling fields |
| `last_price_change_at` | TIMESTAMP(tz) | |
| `is_active` | BOOLEAN | Default `true` |
| `upc_ean` | VARCHAR | Indexed; for strong matching |
| `manufacturer_sku` | VARCHAR | Indexed; prefix matching |

**Indexes**: Partial index on `(next_check_at) WHERE is_active = true` for due-collection queries.

#### `variant_urls`
| Column | Type | Notes |
|--------|------|-------|
| `id` | SERIAL PK | |
| `variant_id` | FK → `product_variants.id` | `ON DELETE CASCADE` |
| `site_id` | FK → `sites.id` | `ON DELETE CASCADE` |
| `url` | VARCHAR | Unique with `(site_id, url)` |
| `site_sku` | VARCHAR | Optional; extracted from page |
| `last_checked_at` | TIMESTAMP(tz) | |
| `last_status` | VARCHAR | `ok`, `ingested`, etc. |

#### `price_history`
| Column | Type | Notes |
|--------|------|-------|
| `time` | TIMESTAMP(tz) | Composite PK with variant_id + site_id |
| `variant_id` | FK → `product_variants.id` | Composite PK |
| `site_id` | VARCHAR | Composite PK; **no FK to `sites`** |
| `price` | NUMERIC(10,2) | |
| `original_price` | NUMERIC(10,2) | Optional; pre-discount |
| `currency` | VARCHAR(10) | |
| `availability` | BOOLEAN | |
| `stock_status` | VARCHAR | |
| `discount_info` | JSONB | |
| `raw_response` | JSONB | Title, URL, adapter metadata |

**Note**: `site_id` lacks a foreign key to `sites` — allows orphaned values if a site is deleted.

#### `alert_rules`
| Column | Type | Notes |
|--------|------|-------|
| `id` | SERIAL PK | |
| `name` | VARCHAR | |
| `rule_type` | VARCHAR | Indexed; `price_below`, `price_drop`, `restock`, `lowest_history` |
| `scope_type` | VARCHAR | `all`, `specific_variant`, `category` |
| `scope_id` | INTEGER | Variant or category ID when scoped |
| `conditions` | JSONB | `{threshold, percent}` depending on type |
| `notification_channels` | JSONB | `{telegram: true/false}` |
| `is_active` | BOOLEAN | Default `true` |
| `last_triggered_at` | TIMESTAMP(tz) | |
| `trigger_cooldown_minutes` | INTEGER | Default 1440 (24h) |
| `is_critical` | BOOLEAN | Bypasses night suppression |

#### `entity_match_candidates`
| Column | Type | Notes |
|--------|------|-------|
| `id` | SERIAL PK | |
| `source_variant_id` | FK → `product_variants.id` | `ON DELETE CASCADE` |
| `target_logical_product_id` | FK → `logical_products.id` | `ON DELETE CASCADE` |
| `target_variant_id` | FK → `product_variants.id` | `ON DELETE SET NULL` |
| `confidence_score` | FLOAT | 0–100 |
| `match_tier` | VARCHAR | `strong_upc`, `strong_sku_prefix`, `semantic` |
| `status` | VARCHAR | Default `pending`; → `accepted` / `rejected` |
| `detail` | JSONB | |
| `resolved_at` | TIMESTAMP(tz) | |

#### `purchase_orders`
| Column | Type | Notes |
|--------|------|-------|
| `id` | SERIAL PK | |
| `variant_id` | FK → `product_variants.id` | `ON DELETE SET NULL` (but column is `nullable=False` — **contradictory**) |
| `source_site` | VARCHAR | |
| `order_date` | DATE | |
| `order_id_external` | VARCHAR | Retailer order number |
| `quantity` | INTEGER | Default 1 |
| `unit_cost_foreign` | NUMERIC(10,2) | |
| `foreign_currency` | VARCHAR(10) | |
| `exchange_rate` | NUMERIC(12,6) | |
| `unit_cost_cny` | NUMERIC(10,2) | `foreign × rate` |
| `shipping_cost_cny`, `tax_cost_cny`, `other_cost_cny` | NUMERIC(10,2) | |
| `total_unit_cost_cny` | NUMERIC(10,2) | All-in per-unit CNY |
| `cost_breakdown` | JSONB | |
| `status` | VARCHAR | Default `ordered` |
| `tracking_number`, `carrier` | VARCHAR | |
| `estimated_arrival`, `actual_arrival` | DATE | |
| `cost_locked_at` | TIMESTAMP(tz) | Set on inventory arrival |
| `notes` | TEXT | |

#### `inventory`
| Column | Type | Notes |
|--------|------|-------|
| `id` | SERIAL PK | |
| `variant_id` | FK → `product_variants.id` | `ON DELETE CASCADE` |
| `purchase_order_id` | FK → `purchase_orders.id` | `ON DELETE CASCADE` |
| `status` | VARCHAR | `in_transit` → `in_stock` |
| `quantity_initial` | INTEGER | |
| `quantity_available` | INTEGER | |
| `quantity_locked` | INTEGER | Reserved for listings |
| `quantity_sold` | INTEGER | |
| `storage_location` | VARCHAR | |
| `received_at` | TIMESTAMP(tz) | |

#### `channel_listings`
| Column | Type | Notes |
|--------|------|-------|
| `id` | SERIAL PK | |
| `variant_id` | FK → `product_variants.id` | `ON DELETE CASCADE` |
| `inventory_id` | FK → `inventory.id` | `ON DELETE SET NULL` |
| `channel_type` | VARCHAR | Default `xianyu` |
| `channel_account` | VARCHAR | Default `default` |
| `external_item_id` | VARCHAR | Marketplace item ID after publish |
| `listing_status` | VARCHAR | `draft` → `published` |
| `publish_data` | JSONB | Generated content package |
| `listed_price`, `floor_price` | NUMERIC(10,2) | |
| `published_at`, `ended_at` | TIMESTAMP(tz) | |
| `stats_snapshot` | JSONB | |
| `last_synced_at` | TIMESTAMP(tz) | |

#### `exchange_rates`
| Column | Type | Notes |
|--------|------|-------|
| `id` | SERIAL PK | |
| `rate_date` | DATE | Unique with `base_currency` |
| `base_currency` | VARCHAR(10) | |
| `quote_currency` | VARCHAR(10) | Default `CNY` |
| `rate` | NUMERIC(12,6) | |
| `source` | VARCHAR | Default `manual` |

---

## 6. API Endpoint Catalog

All endpoints under prefix `/api/v1` (configurable via `API_V1_PREFIX`). Admin-protected routers require `Authorization: Bearer <token>` or `X-Admin-Token` header matching `ADMIN_API_TOKEN`.

### 6.1 System (no auth)

| Method | Path | Description | Response `data` |
|--------|------|-------------|-----------------|
| GET | `/system/health` | DB connectivity check (`SELECT 1`) | `{database: "ok"}` |

### 6.2 Sites

| Method | Path | Description | Response `data` |
|--------|------|-------------|-----------------|
| GET | `/sites` | List configured retail sites | `[{id, name, domain, is_active, health_score, adapter_class}]` |

### 6.3 Products (Logical Products)

| Method | Path | Body | Response `data` |
|--------|------|------|-----------------|
| GET | `/products?brand=&limit=&offset=` | — | `[{id, core_id, canonical_name, brand, monitoring_status, variant_count}]` |
| GET | `/products/:id` | — | `{id, ..., variants: [{id, variant_key}]}` |
| PATCH | `/products/:id` | `{lifecycle_status?, monitoring_status?}` | `{id, lifecycle_status, monitoring_status}` |

### 6.4 Variants

| Method | Path | Body | Response `data` |
|--------|------|------|-----------------|
| GET | `/variants?active_only=&limit=&offset=` | — | `[{id, logical_product_id, variant_key, current_best_price, current_best_site, availability_status, next_check_at, canonical_name}]` |
| GET | `/variants/:id` | — | Full variant detail with URLs |
| POST | `/variants/ingest-url` | `{url, site_id?, skip_reachability_check?}` | `{logical_product_id, variant_ids, site_id}` |
| POST | `/variants/:id/collect` | — | `{variant_id, best_price}` |

### 6.5 Prices

| Method | Path | Description | Response `data` |
|--------|------|-------------|-----------------|
| GET | `/prices/variants/:id?site_id=&limit=` | Price history for variant | `[{time, price, currency, availability, stock_status}]` |

### 6.6 Alert Rules

| Method | Path | Body | Response `data` |
|--------|------|------|-----------------|
| GET | `/alert-rules` | — | `[{id, name, rule_type, scope_type, scope_id, is_active}]` |
| POST | `/alert-rules` | `{name, rule_type, scope_type?, scope_id?, conditions, notification_channels, trigger_cooldown_minutes?, is_critical?}` | `{id}` |
| PATCH | `/alert-rules/:id/toggle` | — | `{id, is_active}` |

### 6.7 Purchases

| Method | Path | Body | Response `data` |
|--------|------|------|-----------------|
| GET | `/purchases?limit=` | — | `[{id, variant_id, status, quantity, total_unit_cost_cny}]` |
| GET | `/purchases/:id` | — | Full PO detail with cost breakdown |
| POST | `/purchases` | `{variant_id, source_site, quantity, unit_cost_foreign, foreign_currency?, exchange_rate, shipping_cost_cny?, tax_cost_cny?, other_cost_cny?, order_id_external?}` | `{id}` |

### 6.8 Inventory

| Method | Path | Body | Response `data` |
|--------|------|------|-----------------|
| GET | `/inventory?limit=` | — | `[{id, variant_id, purchase_order_id, status, quantity_available, quantity_locked, quantity_sold}]` |
| POST | `/inventory/:id/arrive` | `{actual_shipping_cny?, actual_tax_cny?}` | `{id, status}` |
| POST | `/inventory/:id/lock` | `{quantity}` | `{locked: true}` |
| POST | `/inventory/:id/release` | `{quantity}` | `{released: true}` |
| POST | `/inventory/:id/sell` | `{quantity}` | `{sold: true}` |

### 6.9 Channels

| Method | Path | Body | Response `data` |
|--------|------|------|-----------------|
| POST | `/channels/xianyu/package` | `{variant_id, template?, total_cost_cny?}` | `{markdown, json}` |
| POST | `/channels/listings` | `{variant_id, inventory_id?, channel_type?, channel_account?, publish_data, listed_price?, floor_price?}` | `{id}` |
| GET | `/channels/listings?limit=` | — | `[{id, variant_id, channel_type, listing_status, external_item_id}]` |
| PATCH | `/channels/listings/:id/external` | `{external_item_id}` | `{id}` |

### 6.10 Matcher

| Method | Path | Body | Response `data` |
|--------|------|------|-----------------|
| POST | `/matcher/variants/:id/align` | — | `{logical_product_id}` |
| POST | `/matcher/merge` | `{variant_ids, target_logical_product_id}` | `{merged: true}` |
| POST | `/matcher/variants/:id/split` | `{new_canonical_name}` | `{new_logical_product_id}` |
| GET | `/matcher/candidates` | — | `[{id, source_variant_id, target_logical_product_id, confidence_score, match_tier, status}]` |
| POST | `/matcher/candidates/:id/resolve` | `{accept}` | `{resolved: true}` |

### 6.11 Exchange Rates

| Method | Path | Body | Response `data` |
|--------|------|------|-----------------|
| GET | `/rates?limit=` | — | `[{id, rate_date, base_currency, quote_currency, rate, source}]` |
| POST | `/rates` | `{rate_date, base_currency, quote_currency?, rate, source?}` | `{saved: true}` |

---

## 7. Backend Application (`backend/app/`)

### 7.1 Entry and HTTP Stack (`main.py`)

- Builds FastAPI with optional OpenAPI (`EXPOSE_OPENAPI=false` disables `/docs`, `/redoc`, `/openapi.json`).
- **CORS**: `CORS_ORIGINS` comma-separated; empty or `*` → `allow_origins=["*"]`, `allow_credentials=False`; non-empty list → `allow_credentials=True`.
- **Middleware order** (last registered runs first on request): TraceId → Security Headers (if enabled) → CORS (outer).
- **SecurityHeadersMiddleware** (`middleware.py`): `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`.
- **TraceIdMiddleware**: Reads/generates `X-Trace-Id`, binds structlog context, logs `request_completed` with path and latency.
- **Exception handlers**:
  - `ApplicationException` → JSON `ApiError` with HTTP status derived from code prefix.
  - `RequestValidationError` → 422, code `4001`.
  - Generic `Exception` → 500, code `5000`; detail includes repr only if `DEBUG=true`.
- **`GET /health`**: Liveness without DB (root mount, not under `/api/v1`).

### 7.2 Configuration (`config.py`)

`Settings(BaseSettings)` loads from environment and optional `.env` / `.env.development`. Key fields:

| Setting | Default | Notes |
|---------|---------|-------|
| `DATABASE_URL` | — | asyncpg driver |
| `DATABASE_URL_SYNC` | — | psycopg driver (Alembic) |
| `REDIS_URL` | `redis://redis:6379/0` | |
| `CELERY_BROKER_URL` / `CELERY_RESULT_BACKEND` | — | Redis-backed |
| `ADMIN_API_TOKEN` | `""` | Empty = no auth (dev only) |
| `CORS_ORIGINS` | `""` | Comma-separated |
| `EXPOSE_OPENAPI` | `true` | |
| `SECURITY_HEADERS_ENABLED` | `false` | |
| `CRAWLER_CONCURRENCY` | `3` | |
| `CRAWLER_DEFAULT_INTERVAL_MINUTES` | `60` | |
| `PROXY_LIST` | `""` | Comma-separated proxy URLs |
| `CRAWLER_USE_PLAYWRIGHT` | `false` | **Unused** |
| `TIMEZONE` | `America/Los_Angeles` | Night suppression window |
| `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` | `""` | |
| `FERNET_KEY` | `""` | For future field encryption |
| `IMAGES_DIR` | `data/images` | |
| `DEFAULT_PROFIT_MARGIN` | `0.3` | Xianyu pricing |

`get_settings()` is `lru_cache`d — tests may need cache clear.

### 7.3 API Dependencies (`api/deps.py`)

- **`DbSession`**: `Annotated[AsyncSession, Depends(db_session)]` — injects from `get_db()` generator.
- **`require_admin_token`**: Checks `Authorization: Bearer` or `X-Admin-Token` against `ADMIN_API_TOKEN`; no-op when token is unconfigured.

### 7.4 API Envelope (`api/responses.py`)

- **`ApiSuccess[T]`**: `{code: 200, message: "success", data: T, meta?: {page, page_size, total}}`
- **`ApiError`**: `{code: int, message: str, detail: dict}`

### 7.5 Database Layer

- **`db.py`**: `create_async_engine` + `async_sessionmaker` + `get_db` async generator for FastAPI dependency injection.
- **`db_sync.py`**: Sync engine for Alembic and offline scripts.

---

## 8. Crawler Subsystem (`app/crawler/`)

### 8.1 Architecture

- **Adapters** implement `BaseSiteAdapter` (abstract): `detect_strategy(url)`, `build_request(url, strategy)`, `parse_response(url, status, body, strategy)` returning `ParsedPage`.
- **`registry.py`**: Maps `site_id` → adapter class; `infer_site_id_from_url` uses hostname heuristics.
- **`SessionManager`**: aiohttp GET with optional proxy rotation, integrates `AsyncRateLimiter`.
- **`ProxyRotator`**: Round-robin from settings; marks proxy bad on connection errors; clears bad set when exhausted.
- **`AsyncRateLimiter`**: Sliding window, `max_per_minute` cap with sleep-until-reset.

### 8.2 Types (`types.py`)

- **`StrategyType`**: Enum — `API`, `STATIC`, `BROWSER` (only `STATIC` used by adapters).
- **`RequestConfig`**: `url`, `headers`, `proxy`, `timeout_seconds`.
- **`NormalizedVariant`**: `site_sku`, `title`, `price`, `currency`, `availability`, `stock_status`, `original_price`, `normalized_attributes`, `primary_image_url`, optional `upc_ean`, `manufacturer_sku`.
- **`ParsedPage`**: `canonical_name`, `brand`, `variants: list[NormalizedVariant]`, optional `category_hint`.

### 8.3 Parsers

- **`jsonld_extractor.py`**: BeautifulSoup + lxml; extracts `application/ld+json` Product blocks; builds `ParsedPage` from schema.org offers. `guess_brand_from_url` as fallback.
- **`price_normalizer.py`**: Regex + Decimal parsing for price strings.

### 8.4 Concrete Adapters

| Adapter | `site_id` | Strategy | Notes |
|---------|-----------|----------|-------|
| `ReiAdapter` | `rei` | STATIC | Chrome-like UA; falls back brand to `REI` |
| `BackcountryAdapter` | `backcountry` | STATIC | Chrome-like UA; HTTP ≥400 raises `ValueError` |
| `GenericAdapter` | `generic` | STATIC | Generic bot UA; builds placeholder on parse failure |

### 8.5 Operational Parameters

- **Ingest** path: `AsyncRateLimiter(max_per_minute=30)` hardcoded.
- **Collection** path: `AsyncRateLimiter(max_per_minute=45)` hardcoded.
- `Site.rate_limits` JSON exists in schema but is **not read** by collection — global constants used instead.

---

## 9. Scheduling and Collection

### 9.1 Interval Logic (`scheduler/intervals.py`)

`calculate_next_interval_minutes(variant, promotion_mode)`:
- Base from `priority_score`: >80 → 10min, >50 → 30min, else 60min.
- `availability_status == "low_stock"` → `max(5, base × 0.7)`.
- `availability_status == "out_of_stock"` → `base × 2`.
- `promotion_mode` → `max(5, base × 0.3)`.
- Random jitter 0.8–1.2×, clamped to [5, 360] minutes.

### 9.2 Collection Service (`core/services/collection.py`)

`collect_variant(session, variant_id, promotion_mode=False)`:
1. Load variant with eager `urls` → `site`.
2. For each `VariantUrl`: resolve adapter → fetch → parse → take `variants[0]` (only first variant from page).
3. Insert `PriceHistory`; update `VariantUrl.last_checked_at`; update `Site.last_success_at`.
4. Track best price across URLs → update `current_best_price` / `current_best_site`.
5. Detect price change → set `last_price_change_at`.
6. Compute `next_check_at` via scheduler.
7. Call `evaluate_alerts_for_variant`, then commit.

### 9.3 Ingest Service (`core/services/variant_ingest.py`)

`ingest_product_url(session, url, site_id?, skip_reachability_check?)`:
1. Validate URL scheme/host.
2. Resolve `site_id` from URL if not provided; verify site exists in DB.
3. Duplicate check on `(site_id, url)` in `variant_urls`.
4. Optional reachability check via httpx.
5. Fetch + parse via adapter pipeline.
6. If multiple offers: collapse to single cheapest with `alternate_offers` count.
7. Find/create `LogicalProduct` by `core_id` (SHA256 of `brand|name`).
8. Find/create `ProductVariant` per `variant_key` (`site_sku` or `default`).
9. Create `VariantUrl`, update `site_mappings` JSON. Commit.

**Note**: Does not auto-call `align_new_variant`; operator must trigger alignment separately.

---

## 10. Alerts Subsystem (`app/alerts/`)

### 10.1 Engine (`engine.py`)

`evaluate_alerts_for_variant(session, variant_id)` — called after each collection:

1. Load variant + logical product.
2. Load all active `AlertRule` rows.
3. Load latest and previous `PriceHistory` for variant.
4. For each rule: scope match → conditions → cooldown check → night suppression (23:00–08:00 local time, skipped for `is_critical` rules).
5. On fire: build Telegram message, update `last_triggered_at`.

### 10.2 Rule Types

| `rule_type` | Condition | Status |
|-------------|-----------|--------|
| `price_below` | `latest.price <= conditions.threshold` | Implemented |
| `price_drop` | `(previous - latest) / previous × 100 >= conditions.percent` | Implemented |
| `restock` | Previous out-of-stock → now in stock | Implemented |
| `lowest_history` | `latest.price <= MIN(price) from price_history` | Implemented |

### 10.3 Telegram Notifier (`telegram_notifier.py`)

- `send_telegram_message(text, photo_url?)` — httpx POST to Bot API.
- `sendPhoto` with caption (≤1024 chars) if `photo_url` provided, else `sendMessage` (≤4096 chars).
- Returns `False` on missing config or HTTP error.

---

## 11. Matcher and Entity Resolution

### 11.1 Engine (`matcher/engine.py`)

`find_best_match(session, brand, canonical_name, upc_ean?, manufacturer_sku?)`:

1. **UPC/EAN exact**: Match on `ProductVariant.upc_ean` → confidence 100, tier `strong_upc`.
2. **SKU prefix**: First 6 chars of `manufacturer_sku`, `LIKE` query → confidence 95, tier `strong_sku_prefix`.
3. **Fuzzy name**: `rapidfuzz.fuzz.token_set_ratio` on normalized names among same-brand `LogicalProduct` candidates → tier `semantic`.

Thresholds: `AUTO_MERGE_MIN = 90`, `REVIEW_MIN = 70`.

### 11.2 Entity Resolution Service (`core/services/entity_resolution.py`)

- **`align_new_variant`**: Run matcher → auto-merge if ≥90, enqueue review if 70–90, else keep current.
- **`merge_variants_to_logical`**: Force-move variant list to target logical product.
- **`split_variant_to_new_logical`**: Create new logical product and detach variant.
- **`resolve_candidate`**: Accept (reassign variant) or reject pending match candidate.

---

## 12. Purchase Flow, Inventory, Costing

### 12.1 Purchase Flow (`core/services/purchase_flow.py`)

- **`create_purchase_order`**: Validates quantity > 0; computes `total_unit_cost_cny` via `compute_unit_cost_cny`; creates `PurchaseOrder` + `Inventory` row (status `in_transit`, available=0).
- **`mark_inventory_arrived`**: Updates costs if actuals provided; recomputes `total_unit_cost_cny`; sets `cost_locked_at`; moves inventory to `in_stock`.
- **`lock_listing_stock`**: available → locked transfer.
- **`release_listing_stock`**: locked → available transfer.
- **`record_sale`**: locked → sold transfer.

### 12.2 Cost Allocation (`core/services/cost_allocation.py`)

- **`allocate_by_weight`**: Proportional split of total amount across lines by weight; last line absorbs rounding.
- **`compute_unit_cost_cny`**: `(unit_foreign × rate) + (shipping + tax + other) / quantity`, quantized to 0.01.

### 12.3 Exchange Rates

Manual upsert by `(rate_date, base_currency)`; used for CNY conversion in PO creation.

---

## 13. Channels — Xianyu (`app/channels/`)

### 13.1 Content Generation (`xianyu_content.py`)

- **`build_xianyu_package`**: Generates `PublishPackage` (title, description, tags, list/floor price, images).
- List price = `total_cost × (1 + DEFAULT_PROFIT_MARGIN)`; floor = `total_cost × 1.05`.
- Templates: `professional` (detailed) and `minimal` (brief).
- **`package_to_markdown`** / **`package_to_json_dict`**: Serialization helpers.

### 13.2 Image Processing (`image_processing.py`)

- **`crop_vertical_3_4`**: Center-crop to 3:4 aspect ratio.
- **`save_listing_image`**: Resize, JPEG quality loop for size limits.
- **Status**: Orphaned from API — no endpoint calls these functions currently.

---

## 14. Worker (`worker/`)

### 14.1 Celery App (`celery_app.py`)

- Broker/backend from env or settings. JSON serialization, UTC timezone.
- **Beat schedule**: `run-due-collections` every 60 seconds.

### 14.2 Tasks (`tasks/collection.py`)

- **`run_due_collections`**: Queries due variants (`is_active`, `next_check_at <= now`), dispatches individual `collect_variant_task` Celery tasks for parallel execution across workers.
- **`collect_variant_task`**: Single-variant Celery task — opens async session, runs `collect_variant`, handles errors with retry.

### 14.3 Concurrency

Worker uses `asyncio.run()` per task invocation (new event loop each time). Multiple Celery workers can process collection tasks in parallel.

---

## 15. Frontend Admin UI (`frontend/src/`)

### 15.1 Stack

- Vite 6, React 18, React Router 6, Ant Design 5, axios.
- Custom theme with outdoor/nature color palette via `ConfigProvider`.
- Typed API layer with per-domain modules.

### 15.2 Pages

| Route | Page | Features |
|-------|------|----------|
| `/dashboard` | Dashboard | System health, variant count, active alerts, recent price drops |
| `/variants` | Variants | Ingest URL form, variant list with status tags, collect trigger |
| `/purchases` | Purchases | PO creation form, purchase list |
| `/inventory` | Inventory | Arrival marking, stock lock/release/sell |
| `/channels` | Channels | Xianyu package generator, listing management |
| `/matcher` | Matcher | Match candidate review with confidence bars |
| `/rates` | Rates | FX rate management with date picker |
| `/alerts` | Alert Rules | Rule creation with type selector, toggle active |

### 15.3 API Client (`api/client.ts`)

- axios instance; `baseURL` from `VITE_API_BASE` env or `/api/v1` (dev proxy).
- Request interceptor adds `Authorization: Bearer` from `localStorage.admin_token`.

---

## 16. Deployment

### 16.1 Development (`docker-compose.yml`)

- Exposes 5432, 6379, 8000; `uvicorn --reload`; source bind mounts.

### 16.2 Production (`docker-compose.prod.yml`)

- No DB/Redis host ports; Redis `--requirepass`; app `127.0.0.1:8000`; multi-worker Uvicorn.
- Non-root container user; split prod/dev requirements.

### 16.3 Infrastructure

- **Nginx**: TLS termination, `limit_req`, SPA static files, `/api/` proxy.
- **Backup**: `deploy/backup-postgres.sh` — `pg_dump` via compose → gzipped SQL.
- **Docs**: `DEPLOY.md` — firewall rules, TLS setup, secrets rotation, pre-flight checklist.

---

## 17. Security

| Mechanism | Detail |
|-----------|--------|
| API auth | Shared secret `ADMIN_API_TOKEN`; Bearer or X-Admin-Token header |
| Transport | TLS at reverse proxy (Nginx) |
| CORS | Restricted origins via `CORS_ORIGINS` |
| Security headers | Configurable middleware (X-Content-Type-Options, X-Frame-Options, etc.) |
| Rate limiting | Application-level Redis sliding window + Nginx `limit_req` |
| Information leak | Generic 500 in production; stack traces only if `DEBUG=true` |
| DB/Redis | Production compose keeps off public interfaces |

---

## 18. Quick File Index

| Concern | Primary Files |
|---------|---------------|
| App boot / middleware | `app/main.py`, `app/middleware.py` |
| Settings | `app/config.py` |
| DB session | `app/db.py`, `app/db_sync.py` |
| Auth dependency | `app/api/deps.py` |
| API envelope | `app/api/responses.py` |
| Routes | `app/api/v1/*.py`, `app/api/v1/router.py` |
| Crawl + parse | `app/crawler/**`, `app/core/services/collection.py`, `variant_ingest.py` |
| Scheduling | `app/scheduler/intervals.py` |
| Alerts | `app/alerts/engine.py`, `app/alerts/telegram_notifier.py` |
| Matching | `app/matcher/engine.py`, `app/core/services/entity_resolution.py` |
| PO / inventory | `app/core/services/purchase_flow.py`, `cost_allocation.py` |
| Xianyu content | `app/channels/xianyu_content.py`, `app/channels/image_processing.py` |
| Models | `app/core/models/*.py` |
| Migrations | `backend/alembic/versions/` |
| Worker | `worker/celery_app.py`, `worker/tasks/collection.py` |
| Frontend pages | `frontend/src/pages/*.tsx` |
| Frontend API | `frontend/src/api/` |

---

*End of reference. Keep aligned with code changes.*
