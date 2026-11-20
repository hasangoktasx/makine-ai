#!/bin/sh
# Tasarım motorunu başlatır (tarayıcı kendiliğinden açılmaz; adresi kendiniz açın) (macOS / Linux). Durdurmak için Ctrl+C.
cd "$(dirname "$0")" || exit 1
exec .venv/bin/python sunucu.py
