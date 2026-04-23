#!/usr/bin/env bash
#
# macOS：检查本机是否具备跑 sale_system 的前后端依赖；可选一键安装能自动完成的部分。
#
#   ./check-setup-mac.sh              只检查，缺项列出来（退出码 1 表示有未就绪项）
#   ./check-setup-mac.sh --install    创建 venv、在该 venv 内 pip install、npm install（不把包装进系统 Python）
#   ./check-setup-mac.sh --install --conda   用 conda 创建/使用环境 sale-system（见 backend/environment.yml），再 pip install
#   ./check-setup-mac.sh --install --brew-runtime   在 --install 基础上，用 brew 安装缺失的 postgresql@16、redis、node
#
# 可选：已激活 conda 或自定义解释器时，导出 SALE_PYTHON=/path/to/python 再运行本脚本，将优先使用该环境做检查。
# 环境名可通过 SALE_CONDA_ENV 覆盖（默认 sale-system）。
# 本机 Python：若 brew 装了 python@3.12 但 PATH 里仍是旧 python3，脚本会通过 brew --prefix 找 3.12；也可
#   export SALE_HOST_PYTHON3="$(brew --prefix python@3.12)/bin/python3.12"
#
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND="$ROOT/backend"
VENV="$BACKEND/.venv"
CONDA_ENV="${SALE_CONDA_ENV:-sale-system}"

INSTALL=0
BREW_RUNTIME=0
USE_CONDA_INSTALL=0
for arg in "$@"; do
  case "$arg" in
    --install) INSTALL=1 ;;
    --brew-runtime) BREW_RUNTIME=1 ;;
    --conda) USE_CONDA_INSTALL=1 ;;
    -h|--help)
      grep '^#' "$0" | head -n 22
      exit 0
      ;;
    *)
      echo "未知参数: $arg （使用 --help）" >&2
      exit 2
      ;;
  esac
done

_MAC_SH_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=mac-resolve-python3.sh
source "$_MAC_SH_DIR/mac-resolve-python3.sh"
HOST_PYTHON3=""
if _resolved="$(mac_resolve_python3)"; then
  HOST_PYTHON3="$_resolved"
fi

# 解析用于后端的解释器：显式 SALE_PYTHON > backend/.venv > conda 环境 $CONDA_ENV
pick_backend_python() {
  PY_EFF=""
  PY_LABEL=""
  if [[ -n "${SALE_PYTHON:-}" ]] && [[ -x "${SALE_PYTHON}" ]]; then
    PY_EFF="$SALE_PYTHON"
    PY_LABEL="SALE_PYTHON"
    return 0
  fi
  if [[ -x "$VENV/bin/python" ]]; then
    PY_EFF="$VENV/bin/python"
    PY_LABEL="venv ($VENV)"
    return 0
  fi
  if command -v conda >/dev/null 2>&1 && conda run -n "$CONDA_ENV" true 2>/dev/null; then
    PY_EFF="$(conda run -n "$CONDA_ENV" python -c 'import sys; print(sys.executable)' 2>/dev/null | tr -d '\r\n')"
    PY_LABEL="conda:${CONDA_ENV}"
    return 0
  fi
  return 1
}

FAILED=0
pass() { echo "  ✓ $*"; }
fail() { echo "  ✗ $*"; FAILED=1; }
warn() { echo "  … $*"; }

need_brew_for_runtime() {
  if ! command -v brew >/dev/null 2>&1; then
    echo "未安装 Homebrew，无法使用 --brew-runtime。请先安装: https://brew.sh" >&2
    exit 1
  fi
}

echo "== sale_system 环境检查 (macOS) =="
echo "项目目录: $ROOT"
echo ""

echo "[1] Homebrew"
if command -v brew >/dev/null 2>&1; then
  pass "已安装 ($(command -v brew))"
else
  fail "未安装 — 可选，用于安装 Postgres/Redis/Node。安装见 https://brew.sh"
fi
echo ""

echo "[2] Python 3（优先 Homebrew python@3.12 等，不只看 PATH 上的 python3）"
if [[ -n "$HOST_PYTHON3" ]]; then
  pyver=""
  pyver=$("$HOST_PYTHON3" -c 'import sys; print("%d.%d" % (sys.version_info[0], sys.version_info[1]))' 2>/dev/null || true)
  pass "Python ${pyver:-?} ($HOST_PYTHON3)"
else
  pyver=""
  if command -v python3 >/dev/null 2>&1; then
    pyver=$(python3 -c 'import sys; print("%d.%d" % (sys.version_info[0], sys.version_info[1]))' 2>/dev/null || true)
  fi
  _brew_hint=""
  if command -v brew >/dev/null 2>&1; then
    _brew_hint="$(brew --prefix python@3.12 2>/dev/null)/bin"
  fi
  if command -v python3 >/dev/null 2>&1; then
    _py3_path="$(command -v python3)"
    fail "需要 Python >= 3.10；PATH 上 python3 为 ${pyver:-未知} (${_py3_path})。若已 brew install python@3.12: export PATH=\"\$(brew --prefix python@3.12)/bin:\$PATH\" 或 export SALE_HOST_PYTHON3=\"\$(brew --prefix python@3.12)/bin/python3.12\"${_brew_hint:+；常见目录: $_brew_hint}"
  else
    fail "未找到可用的 python3（>=3.10）。建议: brew install python@3.12"
  fi
  if [[ "$INSTALL" -eq 1 ]] && [[ "$BREW_RUNTIME" -eq 1 ]] && command -v brew >/dev/null 2>&1; then
    echo "    → 正在 brew install python@3.12 ..."
    brew install python@3.12
    if _resolved="$(mac_resolve_python3)"; then
      HOST_PYTHON3="$_resolved"
    fi
  fi
fi
echo ""

echo "[3] 后端隔离环境（venv 或 conda，勿对系统 Python 执行 pip install -r）"

if [[ "$INSTALL" -eq 1 ]] && [[ "$USE_CONDA_INSTALL" -eq 1 ]]; then
  if ! command -v conda >/dev/null 2>&1; then
    echo "未找到 conda，无法使用 --conda。见 https://docs.conda.io" >&2
    exit 1
  fi
  if ! conda run -n "$CONDA_ENV" true 2>/dev/null; then
    echo "    → conda env create -f backend/environment.yml ..."
    conda env create -f "$BACKEND/environment.yml"
  fi
  echo "    → 在 conda 环境内: python -m pip install -r requirements.txt ..."
  conda run -n "$CONDA_ENV" python -m pip install -r "$BACKEND/requirements.txt"
fi

if [[ "$INSTALL" -eq 1 ]] && [[ "$USE_CONDA_INSTALL" -eq 0 ]] && [[ ! -x "$VENV/bin/python" ]]; then
  if [[ -n "$HOST_PYTHON3" ]]; then
    echo "    → $HOST_PYTHON3 -m venv $VENV ..."
    "$HOST_PYTHON3" -m venv "$VENV"
    pass "已创建 venv"
  elif command -v python3 >/dev/null 2>&1; then
    echo "    → 未解析到 >=3.10 的 Python，仍用 PATH 上的 python3 创建 venv（可能过旧，不推荐）..."
    python3 -m venv "$VENV"
    pass "已创建 venv"
  fi
fi

pick_backend_python || true

if [[ -z "${PY_EFF:-}" ]] || [[ ! -x "$PY_EFF" ]]; then
  fail "未找到隔离环境（$VENV 或 conda ${CONDA_ENV}）。请: ./check-setup-mac.sh --install  或  --install --conda"
elif "$PY_EFF" -c "import fastapi, sqlalchemy" 2>/dev/null; then
  pass "主要 Python 包已安装 (fastapi, sqlalchemy) — $PY_LABEL"
else
  fail "隔离环境中依赖不完整 — $PY_LABEL"
  if [[ "$INSTALL" -eq 1 ]]; then
    echo "    → $PY_EFF -m pip install -r requirements.txt ..."
    "$PY_EFF" -m pip install -r "$BACKEND/requirements.txt"
    if "$PY_EFF" -c "import fastapi, sqlalchemy" 2>/dev/null; then
      pass "pip 安装完成"
    else
      fail "pip 安装后仍无法 import，请查看上方报错"
    fi
  fi
fi
echo ""

echo "[4] PostgreSQL（本机 127.0.0.1:5432）"
if nc -z 127.0.0.1 5432 2>/dev/null; then
  pass "端口 5432 可连接（请自行确保已有数据库 reseller，createdb reseller）"
else
  fail "5432 无监听 — 后端 API 无法连库"
  warn "安装示例: brew install postgresql@16 && brew services start postgresql@16"
  warn "或加参数: ./check-setup-mac.sh --install --brew-runtime"
  if [[ "$INSTALL" -eq 1 ]] && [[ "$BREW_RUNTIME" -eq 1 ]]; then
    need_brew_for_runtime
    if ! brew list postgresql@16 &>/dev/null; then
      echo "    → brew install postgresql@16 ..."
      brew install postgresql@16
    fi
    echo "    → brew services start postgresql@16 ..."
    brew services start postgresql@16
    sleep 2
    if nc -z 127.0.0.1 5432 2>/dev/null; then
      pass "PostgreSQL 已启动"
    else
      fail "启动后仍无法连接 5432，请检查 PATH 与日志: brew services info postgresql@16"
    fi
  fi
fi
echo ""

echo "[5] Redis（127.0.0.1:6379，仅 Celery/定时任务需要）"
if nc -z 127.0.0.1 6379 2>/dev/null; then
  pass "端口 6379 可连接"
else
  warn "6379 无监听 — 只跑 API 可不装；要 Celery 请: brew install redis && brew services start redis"
  if [[ "$INSTALL" -eq 1 ]] && [[ "$BREW_RUNTIME" -eq 1 ]]; then
    need_brew_for_runtime
    if ! brew list redis &>/dev/null; then
      echo "    → brew install redis ..."
      brew install redis
    fi
    brew services start redis 2>/dev/null || true
    sleep 1
    if nc -z 127.0.0.1 6379 2>/dev/null; then
      pass "Redis 已启动"
    else
      warn "Redis 仍未监听 6379"
    fi
  fi
fi
echo ""

echo "[6] Node.js 与 npm（前端）"
if command -v node >/dev/null 2>&1; then
  pass "node $(node -v 2>/dev/null) ($(command -v node))"
else
  fail "未找到 node"
  warn "建议: brew install node  或  https://nodejs.org"
  if [[ "$INSTALL" -eq 1 ]] && [[ "$BREW_RUNTIME" -eq 1 ]]; then
    need_brew_for_runtime
    brew install node
  fi
fi
if command -v npm >/dev/null 2>&1; then
  pass "npm $(npm -v 2>/dev/null)"
else
  fail "未找到 npm（通常随 node 安装）"
fi
echo ""

echo "[7] 前端依赖 (frontend/node_modules)"
if [[ -d "$ROOT/frontend/node_modules" ]] && [[ -d "$ROOT/frontend/node_modules/antd" || -d "$ROOT/frontend/node_modules/vite" ]]; then
  pass "node_modules 已安装"
else
  fail "前端依赖未安装或不完整"
  if [[ "$INSTALL" -eq 1 ]] && command -v npm >/dev/null 2>&1; then
    echo "    → npm install (frontend) ..."
    (cd "$ROOT/frontend" && npm install)
    if [[ -d "$ROOT/frontend/node_modules" ]]; then
      pass "npm install 完成"
    fi
  fi
fi
echo ""

echo "[8] 环境文件 .env"
if [[ -f "$ROOT/.env" ]]; then
  pass "$ROOT/.env 存在（本地开发可用 ./dev-local.sh，会自动改 Docker 主机名）"
else
  fail "缺少 .env — 请: cp .env.example .env"
  if [[ "$INSTALL" -eq 1 ]]; then
    if [[ ! -f "$ROOT/.env" ]]; then
      cp "$ROOT/.env.example" "$ROOT/.env"
      pass "已从 .env.example 复制"
    fi
  fi
fi
echo ""

echo "== 小结 =="
if [[ "$INSTALL" -eq 1 ]] && [[ "$FAILED" -eq 1 ]]; then
  echo "（刚执行过安装步骤时，建议不加参数再运行一次本脚本，确认最终状态。）"
  echo ""
fi
if [[ "$FAILED" -eq 0 ]]; then
  echo "当前检查项均已就绪。"
  echo "启动后端（venv）:  cd $BACKEND && source .venv/bin/activate && python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"
  echo "启动后端（conda）: conda activate $CONDA_ENV && export SALE_PYTHON=\"\$(command -v python)\" && $ROOT/dev-local.sh"
  echo "或一键（默认 .venv）: $ROOT/dev-local.sh"
  echo "前端:      cd $ROOT/frontend && npm run dev"
  exit 0
else
  echo "存在未就绪项。请根据上文 ✗ 处理，或重试:"
  echo "  $ROOT/check-setup-mac.sh --install"
  echo "  $ROOT/check-setup-mac.sh --install --conda"
  echo "  $ROOT/check-setup-mac.sh --install --brew-runtime"
  exit 1
fi
