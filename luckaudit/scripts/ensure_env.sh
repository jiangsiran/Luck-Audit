#!/usr/bin/env bash
# ensure_env.sh — 自动定位 Python 3 并确保安装 lunar-python==1.4.8
set -euo pipefail
SKILL_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_DIR="$SKILL_ROOT/.venv"
VENV_PY="$VENV_DIR/bin/python"

if [ -x "$VENV_PY" ] && "$VENV_PY" "$SKILL_ROOT/scripts/check_env.py" >/dev/null 2>&1; then
  echo "$VENV_PY"
  exit 0
fi

for cmd in "${LUCKAUDIT_PYTHON:-python3}" python3 python; do
  if command -v "$cmd" >/dev/null 2>&1; then
    PY_PATH="$(command -v "$cmd")"
    if ! "$PY_PATH" -c 'import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)' >/dev/null 2>&1; then
      continue
    fi
    if "$PY_PATH" "$SKILL_ROOT/scripts/check_env.py" >/dev/null 2>&1; then
      echo "$PY_PATH"
      exit 0
    fi
    BASE_PY="${BASE_PY:-$PY_PATH}"
  fi
done

if [ -z "${BASE_PY:-}" ]; then
  echo "未找到可用的 Python 3 环境，请先安装 Python 3.9+。" >&2
  exit 2
fi

[ -x "$VENV_PY" ] || "$BASE_PY" -m venv "$VENV_DIR"
"$VENV_PY" -X utf8 -m pip install --disable-pip-version-check -q -r "$SKILL_ROOT/requirements.txt" >&2
"$VENV_PY" "$SKILL_ROOT/scripts/check_env.py" >/dev/null
echo "$VENV_PY"
