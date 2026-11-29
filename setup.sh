#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  rm -rf .venv
  python3 -m venv .venv 2>/dev/null || {
    rm -rf .venv
    python3 -m venv --without-pip .venv
    python3 -m pip --python .venv/bin/python install --upgrade pip
  }
fi
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m playwright install chromium
[ -f .env ] || touch .env
if [ -d systemd ]; then  # link the project's unit files so the dashboard and systemctl --user can use them
  mkdir -p "$HOME/.config/systemd/user"
  for f in systemd/*; do [ -f "$f" ] && ln -sfn "$PWD/$f" "$HOME/.config/systemd/user/$(basename "$f")"; done
  systemctl --user daemon-reload
fi
[ -d .git ] && git config core.hooksPath .githooks || true
echo "Done. Activate with: source .venv/bin/activate"
