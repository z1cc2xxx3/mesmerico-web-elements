#!/usr/bin/env bash
# 把本包同步到本机技能目录（DSH 与 Grok 都会读 ~/.agents/skills）
set -euo pipefail
cd "$(dirname "$0")"
DEST="${HOME}/.agents/skills/dsh-web-report"

echo "同步到：${DEST}"
mkdir -p "${DEST}"
# 只同步技能本体，不带 zip / .git
rsync -a --delete \
  --exclude '.git' --exclude '*.zip' --exclude '.DS_Store' --exclude '预览-*.png' --exclude '.gitignore' --exclude '同步到本机.sh' \
  ./ "${DEST}/"

echo "完成。文件清单："
find "${DEST}" -type f | sed "s|${DEST}/||" | sort
echo
echo "DSH 里新开会话即可看到更新（当前会话的技能目录可能已缓存）。"
echo "Grok 命令行同样读 ~/.agents/skills；要放到 Grok 专属目录就再复制一份到 ~/.grok/skills/dsh-web-report。"
