#!/bin/sh
# Sunucuda çalışan tasarım motorunu bu bilgisayarda açar (SSH tüneli). Durdurmak için Ctrl+C.
# Sunucudaki program yalnız kendi 127.0.0.1'ini dinler; ağa açık değildir, erişim bu tünelden olur.
HEDEF="${1:-cerbel-llm}"
KAPI="${KAPI:-8780}"
echo "Sunucudaki tasarım motoru: http://127.0.0.1:$KAPI"
exec ssh -N -o ExitOnForwardFailure=yes -L "$KAPI:127.0.0.1:8770" "$HEDEF"
