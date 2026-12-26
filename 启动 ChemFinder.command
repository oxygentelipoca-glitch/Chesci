#!/bin/zsh
set -eu
cd -- "${0:A:h}"
export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$PATH"
if ! command -v uv >/dev/null; then
  echo '需要先安装 uv 和 Python 3.12。详细步骤见 README.md。'
  exit 1
fi
uv sync --locked --no-install-project --python 3.12
echo 'ChemFinder 1.0.0  |  浏览器打开 http://127.0.0.1:'"${CHEMFINDER_PORT:-18850}"'/'
exec uv run --no-sync python serve_release.py
