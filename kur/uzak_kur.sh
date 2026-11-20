#!/bin/bash
# Sunucunun üzerinde çalışır (sunucuya_kur.sh çağırır). sudo istemez; her şey ~/makine-ai ve kullanıcı
# systemd birimi içinde kalır. Başka projelere (ajanda, stok-llm) dokunmaz.
set -euo pipefail
KOK="$HOME/makine-ai"
cd "$KOK"
export PATH="$HOME/.local/bin:$PATH"

echo "== 1/5 uv"
if ! command -v uv >/dev/null; then
  curl -LsSf https://astral.sh/uv/install.sh | env UV_NO_MODIFY_PATH=1 sh
fi
uv --version

echo "== 2/5 sanal ortam ve paketler"
[ -d .venv ] || uv venv --python /usr/bin/python3 .venv
grep -v -i '^playwright' requirements.txt > .requirements.sunucu
uv pip install --python .venv/bin/python -r .requirements.sunucu

echo "== 3/5 CAD çekirdeği yükleniyor mu"
export LD_LIBRARY_PATH="$KOK/.lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
if ! .venv/bin/python -c "import OCP, build123d" 2>.ocp.hata; then
  echo "   sistem kitaplığı eksik: $(tail -1 .ocp.hata)"
  echo "   paketler sudo'suz indirilip $KOK/.lib içine açılıyor"
  rm -rf .deb && mkdir -p .deb .lib
  ( cd .deb && apt-get download libgl1 libglx0 libglvnd0 libopengl0 libegl1 libxrender1 libxfixes3 libxi6 2>&1 | tail -3 )
  for d in .deb/*.deb; do dpkg -x "$d" .deb/ac; done
  find .deb/ac -name '*.so*' -exec cp -a {} .lib/ \;
  rm -rf .deb
  .venv/bin/python -c "import OCP, build123d; print('   CAD çekirdeği yüklendi')"
fi
rm -f .ocp.hata

echo "== 4/5 ayar ve servis"
if [ ! -f ayarlar.json ]; then
  cat > ayarlar.json <<'EOF'
{
  "_not": "Sunucu kopyası: Ollama aynı makinede, doğrudan yerel adresten sorulur. Yalnız çıkarım; Ollama'nın ayarı değişmez.",
  "saglayici": "ollama",
  "adres": "http://127.0.0.1:11434",
  "model": "qwen3:8b"
}
EOF
fi
# Serbest tasarım modeli: sunucunun ayarlar.json'unda yoksa eklenir (anahtar ~/.openrouter_anahtar)
.venv/bin/python -c "import json,pathlib; p=pathlib.Path('ayarlar.json'); a=json.loads(p.read_text(encoding='utf-8')); a.setdefault('serbest_model','openrouter:anthropic/claude-sonnet-5.5'); p.write_text(json.dumps(a,ensure_ascii=False,indent=2),encoding='utf-8')"
mkdir -p "$HOME/.config/systemd/user"
cat > "$HOME/.config/systemd/user/makine-ai.service" <<'EOF'
[Unit]
Description=Makine tasarım motoru (yalnız 127.0.0.1:8770)
After=network-online.target

[Service]
WorkingDirectory=%h/makine-ai
Environment=PORT=8770
Environment=PYTHONUNBUFFERED=1
Environment=LD_LIBRARY_PATH=%h/makine-ai/.lib
ExecStart=%h/makine-ai/.venv/bin/python sunucu.py
Nice=10
Restart=always
RestartSec=3

[Install]
WantedBy=default.target
EOF
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
systemctl --user daemon-reload
systemctl --user enable makine-ai.service >/dev/null 2>&1
systemctl --user restart makine-ai.service

echo "== 5/5 deneme"
for i in $(seq 1 20); do
  curl -s -o /dev/null -m 2 http://127.0.0.1:8770/ && break
  sleep 1
done
echo "   arayüz: HTTP $(curl -s -o /dev/null -w '%{http_code}' -m 5 http://127.0.0.1:8770/)"
systemctl --user is-active makine-ai.service
echo "KURULUM BİTTİ"
