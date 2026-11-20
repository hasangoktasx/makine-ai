#!/bin/bash
# Sunucudaki Ollama konteynerinin (stok-llm) bellek ve işlemci sınırını yükseltir, serbest tasarım için
# ücretsiz açık modelleri indirir. Kullanıcı kararı (18.11.2026): STOK'un konteynerine dokunulabilir.
# Kullanım: ./kur/llm_kur.sh [ssh-hedefi]      sudo ve parola gerekmez (kullanıcı docker grubunda)
set -uo pipefail
HEDEF="${1:-cerbel-llm}"
ssh "$HEDEF" 'bash -s' <<'UZAK'
set -uo pipefail
echo "== 1/3 sınırlar: 34 GB bellek, 14 çekirdek (önce: 13 GB, 8 çekirdek)"
docker update --memory 34g --memory-swap 34g --cpus 14 stok-llm >/dev/null && echo "   tamam"
docker inspect stok-llm --format '   şimdi: bellek {{.HostConfig.Memory}} bayt, işlemci {{.HostConfig.NanoCpus}}'
echo "== 2/3 modeller (her biri 13–20 GB, indirme birkaç dakika sürer)"
for m in qwen3-coder:30b nemotron-3-nano:30b gpt-oss:20b; do
  echo "-- $m"
  if docker exec stok-llm ollama pull "$m" 2>&1 | tail -1; then :; fi
done
echo "== 3/3 kurulu modeller"
docker exec stok-llm ollama list
echo "MODEL KURULUMU BİTTİ"
UZAK
