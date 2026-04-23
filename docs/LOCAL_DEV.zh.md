# 本地开发（不用 Docker）

在 Mac 上直接用本机 PostgreSQL + Redis + Python 跑 API。

**一键检查 / 安装依赖**（仓库根目录）：

```bash
./check-setup-mac.sh                  # 只检查
./check-setup-mac.sh --install        # 创建 backend/.venv，只在 venv 里 pip install（不装到系统 Python）
./check-setup-mac.sh --install --conda   # 用 conda 创建/使用环境 sale-system（backend/environment.yml），再 pip install
./check-setup-mac.sh --install --brew-runtime   # 再尝试用 brew 装并启动 postgresql@16、redis、node
```

**原则：** 项目依赖只装进 **venv** 或 **conda 环境**，不要对系统自带的 `python3` / `pip` 执行 `pip install -r backend/requirements.txt`。

## 1. 安装并启动数据库

### PostgreSQL（Homebrew）

**必须先安装，再启动。** 若出现 `Formula postgresql@16 is not installed`，说明还没执行下面的 `brew install`。

```bash
brew install postgresql@16
brew services start postgresql@16
```

把客户端命令加入 PATH（二选一，按芯片选路径；装完后 `brew info postgresql@16` 也会提示）：

```bash
# Apple Silicon
echo 'export PATH="/opt/homebrew/opt/postgresql@16/bin:$PATH"' >> ~/.zshrc && source ~/.zshrc
# Intel Mac
echo 'export PATH="/usr/local/opt/postgresql@16/bin:$PATH"' >> ~/.zshrc && source ~/.zshrc
```

创建数据库（库名与项目一致：`reseller`）：

```bash
createdb reseller
```

若仍提示找不到 `createdb`，执行：`brew link postgresql@16 --force`。

**不想指定 16？** 也可以装当前默认版：`brew install postgresql`，然后 `brew services start postgresql`，同样用 `createdb reseller`；连接串不变（仍是本机 `5432` 与 `reseller`）。

### Redis（Celery 需要；只跑 API 可先跳过）

```bash
brew install redis
brew services start redis
```

默认监听 `127.0.0.1:6379`。

## 2. 连接串（`.env`）

在仓库根目录复制模板并编辑：

```bash
cp .env.example .env
```

把数据库改成**本机用户**（Homebrew 默认常用「当前 macOS 用户名 + 无密码」）：

```env
DATABASE_URL=postgresql+asyncpg://你的用户名@127.0.0.1:5432/reseller
DATABASE_URL_SYNC=postgresql+psycopg://你的用户名@127.0.0.1:5432/reseller

REDIS_URL=redis://127.0.0.1:6379/0
CELERY_BROKER_URL=redis://127.0.0.1:6379/1
CELERY_RESULT_BACKEND=redis://127.0.0.1:6379/2
```

把 `你的用户名` 换成 `whoami` 的输出。若你建了专用角色和密码，写成：

`postgresql+asyncpg://用户:密码@127.0.0.1:5432/reseller`（密码里的特殊字符需 URL 编码）。

`ADMIN_API_TOKEN` 建议设一个字符串，前端里填「Save token」调用 API。

生产环境请设置 `CORS_ORIGINS` 为实际管理端域名（逗号分隔）；本地不设则后端仍允许任意来源（`*`，且不启用带 cookie 的 CORS）。详见仓库根目录 [DEPLOY.md](../DEPLOY.md)。

## 3. Python 与迁移

### 方式 A：venv（推荐，与 `./dev-local.sh` 默认一致）

`./check-setup-mac.sh`、`./dev-mac.sh` 会通过 `brew --prefix python@3.12` 等自动选用 **>=3.10** 的解释器创建 `backend/.venv`，不依赖 `which python3` 是否已是 3.12。手动建 venv 时若 PATH 里仍是旧版，请用绝对路径，例如：

`$(brew --prefix python@3.12)/bin/python3.12 -m venv .venv`

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt

# 从仓库根目录加载 .env 时，需在 backend 目录执行并带上环境变量。
# 简便做法：在仓库根目录执行下面一节脚本，或手动 export：
set -a && source ../.env && set +a
python -m alembic upgrade head
```

### 方式 B：conda

```bash
cd backend
conda env create -f environment.yml   # 已存在则跳过，或: conda activate sale-system
conda activate sale-system
python -m pip install -r requirements.txt
set -a && source ../.env && set +a
python -m alembic upgrade head
```

用 conda 跑一键脚本时，需在**同一终端**先指定解释器（子进程不会继承 `conda activate`）：

```bash
conda activate sale-system
export SALE_PYTHON="$(command -v python)"
./dev-local.sh
```

## 4. 启动 API

在 `backend` 目录、且已激活 venv 或 conda：

```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

浏览器打开：<http://127.0.0.1:8000/docs>

## 5. 可选：前端

另开一个终端：

```bash
cd frontend
npm install
npm run dev
```

浏览器：<http://127.0.0.1:5173>（通过 Vite 代理访问 `/api`）。

## 6. 可选：Celery（定时抓价）

需本机 Redis 已启动，在项目根目录：

```bash
export PYTHONPATH=backend:worker
cd worker
../backend/.venv/bin/python -m celery -A celery_app worker --loglevel=INFO
```

再开一个终端：

```bash
export PYTHONPATH=backend:worker
cd worker
../backend/.venv/bin/python -m celery -A celery_app beat --loglevel=INFO
```

若使用 conda，把 `../backend/.venv/bin/python` 换成该环境下的 `python`（或先 `conda activate` 后用 `python -m celery`）。

## 一键脚本（不碰 Docker）

在仓库根目录：

```bash
./dev-local.sh
```

会先检查 `5432` 是否有服务，再创建 venv、安装依赖、`alembic upgrade`、启动 Uvicorn。根目录 `.env` 若仍是 Docker 模板（`postgres@postgres` 或 `postgres@127.0.0.1`），脚本会自动改成本机用户 `$(whoami)@127.0.0.1`。**若在 `backend` 里直接跑 `uvicorn` 而不经过 `./dev-local.sh`，不会触发上述改写**，需自行把 `DATABASE_URL` / `DATABASE_URL_SYNC` 改成与 `psql` 一致的用户（一般为当前 macOS 用户名、无密码）。

---

常见问题：

- **`connection refused`**：PostgreSQL 未启动 → `brew services list` 确认 `postgresql@16` 为 `started`。
- **`database "reseller" does not exist`**：执行 `createdb reseller`。
- **`role "postgres" does not exist`**：本机 Homebrew 默认没有 Docker 里的 `postgres` 用户。把连接串里的用户改成 `whoami`（见上文 §2），或用 `./dev-local.sh` 启动 API。
- **`password authentication failed`**：`.env` 里用户/密码与 `psql` 能登录的方式保持一致。
