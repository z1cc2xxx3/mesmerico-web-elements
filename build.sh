#!/usr/bin/env bash
# 网页元素库 · 构建脚本
#   ./build.sh           构建单文件 HTML
#   ./build.sh --check   只体检，不写文件
#   ./build.sh --release 构建 + 提交 + 打标签（版本号改在 build.py 的 VERSION）
set -euo pipefail
cd "$(dirname "$0")"

if [[ "${1:-}" == "--release" ]]; then
  python3 build.py
  VTAG="$(python3 -c "import re,sys;print(re.search(r\"VERSION = '([^']+)'\",open('build.py').read()).group(1))")"
  git add -A
  git commit -m "release: 元素库 ${VTAG}" || echo "没有改动，跳过提交"
  git tag -f "${VTAG}" >/dev/null
  echo "已打标签 ${VTAG}"
else
  python3 build.py "$@"
fi
