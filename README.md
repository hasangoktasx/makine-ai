# Makine tasarım motoru

İhtiyaç cümlesinden mühendislik hesabına, seçeneklere, 3B modele, teknik resme ve teklife.

Sistem bir ihtiyaç için bütün birleşimleri (rulo, adım, yan profil, ayak, istasyon sayısı, motor) hesapla
dener, geçerli olanları fiyatlandırır ve seçenek sunar: ekonomik, hafif ve yük yedeği kademeleri. 3B model,
teknik resim ve teklif yalnız seçilen için üretilir.

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python calistir.py ornekler/konveyor-koli.json                    # tarar, ekonomiği kurar: cikti/konveyor-koli/ekonomik/
.venv/bin/python calistir.py ornekler/konveyor-koli.json --secenek hepsi    # bütün seçenekleri kurar
.venv/bin/python anla.py "6 metre boyunda, 60 cm genişlikte, 80 cm yüksekte konveyör, 50 kiloluk 40x60 koliler, saatte 600"
./baslat.sh                                                                 # arayüz: http://127.0.0.1:8770
```

Testler (sunucu gerekmez): `.venv/bin/python testler/tarama_test.py` ve `.venv/bin/python testler/anla_test.py`.

Windows'ta `.venv\Scripts\python` ve `baslat.cmd`. Python 3.11–3.14.

Proje bağlamı, kurallar ve sıradaki iş: [CLAUDE.md](CLAUDE.md).

`fiyatlar.json` içindeki fiyatlar örnektir, gerçek değildir. Üretilen tasarım imalattan önce bir makine
mühendisi tarafından kontrol edilmelidir.
