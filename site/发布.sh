#!/usr/bin/env bash
# 一条命令：重建 + 发布到 Cloudflare Pages
#   ./发布.sh                 用当前版本号发布
#   ./发布.sh --version v1.2  升版本号同时发布
set -euo pipefail
cd "$(dirname "$0")"

NODE_BIN="/Users/alex/.dsh/dsh-runtimes/dsh-next-primary-runtime/dependencies/node/bin"
export PATH="$NODE_BIN:$PATH"

WR="$(command -v wrangler 2>/dev/null || true)"
if [ -z "$WR" ]; then
  WR="$(ls -1 "$HOME"/.npm/_npx/*/node_modules/.bin/wrangler 2>/dev/null | head -1)"
fi
if [ -z "$WR" ]; then
  echo "找不到 wrangler。先跑一次：npx wrangler --version" >&2
  exit 1
fi

python3 build.py "$@"

echo "→ 发布…"
script -q /dev/null "$WR" pages deploy _site \
  --project-name=dsh-frontend-kit --branch=main --commit-dirty=true 2>&1 |
  grep -E "Success|complete|pages.dev" | tail -3

echo
echo "线上地址：https://dsh-frontend-kit.pages.dev"
echo "给 AI 的入口：https://dsh-frontend-kit.pages.dev/for-agents.md"
