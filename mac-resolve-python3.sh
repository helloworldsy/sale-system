# shellcheck shell=bash
# macOS: find a Python >= 3.10 for venv / checks when `python3` on PATH is still the old system one.
#
# Override: export SALE_HOST_PYTHON3=/opt/homebrew/opt/python@3.12/bin/python3.12
#
# Usage (after sourcing):  py="$(mac_resolve_python3)"  # exit 0 and prints one absolute path, or exit 1

mac_resolve_python3() {
  if [[ -n "${SALE_HOST_PYTHON3:-}" ]] && [[ -x "${SALE_HOST_PYTHON3}" ]]; then
    if "${SALE_HOST_PYTHON3}" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
      printf '%s\n' "${SALE_HOST_PYTHON3}"
      return 0
    fi
  fi

  local bp_prefix candidate
  if command -v brew >/dev/null 2>&1; then
    for formula_minor in 13 12 11; do
      bp_prefix="$(brew --prefix "python@3.${formula_minor}" 2>/dev/null || true)"
      if [[ -z "$bp_prefix" ]] || [[ ! -d "$bp_prefix" ]]; then
        continue
      fi
      for candidate in "${bp_prefix}/bin/python3.${formula_minor}" "${bp_prefix}/bin/python3"; do
        if [[ -x "$candidate" ]] \
          && "$candidate" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
          printf '%s\n' "$candidate"
          return 0
        fi
      done
    done
  fi

  for candidate in \
    /opt/homebrew/opt/python@3.13/bin/python3.13 \
    /opt/homebrew/opt/python@3.12/bin/python3.12 \
    /opt/homebrew/opt/python@3.11/bin/python3.11 \
    /opt/homebrew/opt/python@3.13/bin/python3 \
    /opt/homebrew/opt/python@3.12/bin/python3 \
    /opt/homebrew/opt/python@3.11/bin/python3 \
    /usr/local/opt/python@3.13/bin/python3.13 \
    /usr/local/opt/python@3.12/bin/python3.12 \
    /usr/local/opt/python@3.11/bin/python3.11 \
    /usr/local/opt/python@3.13/bin/python3 \
    /usr/local/opt/python@3.12/bin/python3 \
    /usr/local/opt/python@3.11/bin/python3; do
    if [[ -x "$candidate" ]] \
      && "$candidate" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
      printf '%s\n' "$candidate"
      return 0
    fi
  done

  for py_cmd in python3.13 python3.12 python3.11 python3.10; do
    if command -v "$py_cmd" >/dev/null 2>&1; then
      py_bin_path="$(command -v "$py_cmd")"
      if [[ -x "$py_bin_path" ]] \
        && "$py_bin_path" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
        printf '%s\n' "$py_bin_path"
        return 0
      fi
    fi
  done

  if command -v python3 >/dev/null 2>&1; then
    candidate="$(command -v python3)"
    if [[ -x "$candidate" ]] \
      && "$candidate" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
      printf '%s\n' "$candidate"
      return 0
    fi
  fi

  return 1
}
