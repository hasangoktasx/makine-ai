#!/bin/sh
# Tasarım motorunu başlatır ve tarayıcıda açar (macOS / Linux). Durdurmak için Ctrl+C.
cd "$(dirname "$0")" || exit 1
( sleep 2; if command -v open >/dev/null; then open "http://127.0.0.1:8770/"; else xdg-open "http://127.0.0.1:8770/"; fi ) &
exec .venv/bin/python sunucu.py
