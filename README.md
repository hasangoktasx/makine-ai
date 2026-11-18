# Makine tasarım motoru

İhtiyaç cümlesinden mühendislik hesabına, 3B modele, teknik resme ve teklife.

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python calistir.py ornekler/konveyor-koli.json   # sonuç: cikti/konveyor-koli/
./baslat.sh                                                # arayüz: http://127.0.0.1:8770
```

Windows'ta `.venv\Scripts\python` ve `baslat.cmd`. Python 3.11–3.14.

Proje bağlamı, kurallar ve sıradaki iş: [CLAUDE.md](CLAUDE.md).

`fiyatlar.json` içindeki fiyatlar örnektir, gerçek değildir. Üretilen tasarım imalattan önce bir makine
mühendisi tarafından kontrol edilmelidir.
