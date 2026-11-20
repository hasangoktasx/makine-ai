#!/bin/bash
# Bu bilgisayardaki kodu sunucuya gönderir ve orada kurar/yeniden başlatır. Kod değişince yine bunu çalıştır.
# Kullanım: ./kur/sunucuya_kur.sh [ssh-hedefi]     (varsayılan: cerbel-llm)
# Sunucuda yalnız ~/makine-ai ve makine-ai.service değişir; sudo ve parola gerekmez.
set -euo pipefail
HEDEF="${1:-cerbel-llm}"
cd "$(dirname "$0")/.."
rsync -az --delete \
  --exclude .git --exclude .venv --exclude .lib --exclude cikti --exclude __pycache__ --exclude '*.pyc' \
  --exclude .DS_Store --exclude testler/ui --exclude kurulum.log --exclude ayarlar.json \
  --exclude .requirements.sunucu \
  ./ "$HEDEF:makine-ai/"
# Serbest tasarımın dil modeli anahtarı (OpenRouter): varsa sunucunun ev dizinine, yalnız sahibinin okuyacağı izinle
if [ -f "$HOME/.openrouter_anahtar" ]; then
  ssh "$HEDEF" 'umask 077; cat > ~/.openrouter_anahtar' < "$HOME/.openrouter_anahtar"
  echo "OpenRouter anahtarı sunucuya kopyalandı"
fi
ssh "$HEDEF" 'bash ~/makine-ai/kur/uzak_kur.sh'
