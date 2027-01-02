#!/usr/bin/env bash
# 本 repo 的接棒與交棒 hook（AGENTS.md 例外 5），不是範本副本。
# 用法：repo-handoff-turn.sh prompt（UserPromptSubmit）｜title（set_session_title 的 PreToolUse 與 PostToolUse）
# Codex 與 Antigravity 只接 prompt，後面多一個參數 codex 或 antigravity。
# 每則訊息都會觸發，所以先用字串篩掉無關的：不輸出任何東西、不起 Python，對話不會因此變長。
payload=$(cat)
case "$1:$payload" in
  prompt:*接棒*|prompt:*交棒*|prompt:*u63a5*|prompt:*u4ea4*|title:*↗*|title:*u2197*) ;;
  *) exit 0 ;;
esac
cd "$(dirname "$0")/../.." || exit 0
# Windows 的 python3 可能只是一個 PATH 找得到、實際執行會失敗的別名。
for py in python3 python; do
  if "$py" -c '' 2>/dev/null; then
    printf '%s' "$payload" | "$py" -X utf8 tools/handoff_turn.py "$@"
    exit 0
  fi
done
exit 0
