"""Serbest tasarım yolunu birkaç modelle ölçer: her istek için süre, tur sayısı, geçti mi.

  .venv/bin/python -u testler/serbest_olc.py qwen3-coder:30b nemotron-3-nano:30b gpt-oss:20b
Sonuç: cikti/_olcum/serbest.json ve ekrana özet.
"""
import json
import pathlib
import sys
import time

KOK = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))
sys.stdout.reconfigure(encoding="utf-8")
from cekirdek import serbest  # noqa: E402

ISTEKLER = [
    ("raf", "İki katlı çelik raf: 1500 x 500 mm, 1800 mm yüksek, 4 ayak 40x40x2 kutu profil; 3 mm sac iki raf "
            "400 mm ve 1200 mm kotta, ayakların arasında."),
    ("masa", "1200x800 mm tablalı, 900 mm yüksek kaynaklı çelik masa; ayaklar 60x60x3 kutu profil, tabla 5 mm sac, "
             "ayakların arasında yerden 150 mm yukarıda enine ve boyuna alt bağlantı 40x40x2."),
    ("tank", "Ø600 mm, 800 mm boyunda paslanmaz silindirik tank, 3 mm sac gövde, 5 mm düz taban ve üst kapak; "
             "üç adet 60x60x3 kutu profil ayak üstünde, tank tabanı yerden 300 mm yukarıda."),
    ("araba", "2000 mm boyunda, 600 mm genişliğinde, 700 mm yüksek taşıma arabası iskeleti: 60x60x3 kutu profil "
              "çevre çerçeve, dört köşede 60x60x3 dik ayak, ayak altlarında 150x150x10 taban plakası, üstte 4 mm sac."),
]

ISTEKLER2 = [
    ("platform", "Bakım platformu: 3 m x 2 m, döşeme kotu 2.5 m, 4 kolon, döşeme kirişleri üstünde 5 mm baklavalı sac, "
                 "kenarlarında 1100 mm korkuluk (üst ve orta küpeşte), bir yanında 45 derece çelik merdiven."),
    ("palet_rafi", "Palet rafı: 3 göz, her göz 2700 mm genişlik, 1100 mm derinlik, 3 kat (zemin + 2 kiriş katı), "
                   "kat aralığı 1500 mm, dikmeler 100x100x4, her kiriş katı 2 palet x 1000 kg taşıyacak."),
    ("boru_koprusu", "Boru köprüsü: 4 aks, aks aralığı 6 m, genişlik 3 m, yükseklik 4 m; kolonların başında enine kiriş, "
                     "enine kirişlerin üstünde boyuna iki kiriş boyunca uzanan 3 adet DN100 boru (Ø114.3x4)."),
    ("koruma_kafesi", "Makine koruma kafesi: 2000 x 1500 x 1800 mm, 40x40x2 kutu profil çerçeve, yanları 2 mm delikli sac "
                      "panel, önünde menteşeli kapı açıklığı 900 mm, ayaklarında 150x150x8 taban plakası."),
    ("asma_kat", "Depo asma katı: 8 m x 6 m, döşeme kotu 3 m, kolonlar 4 m aralıklı aks üzerinde (3x2 göz), ana kirişler "
                 "kolon başlarında, tali kirişler 1 m arayla, üstte 40 mm OSB döşeme yerine 6 mm sac."),
]
if sys.argv[1:2] == ["--set2"]:
    ISTEKLER = ISTEKLER2
    sys.argv.pop(1)
modeller = sys.argv[1:] or ["qwen3-coder:30b"]
cikti = KOK / "cikti" / "_olcum"
cikti.mkdir(parents=True, exist_ok=True)
sonuclar = []
def kalan_dolar():
    import urllib.request
    anahtar = serbest.OPENROUTER_ANAHTAR.read_text(encoding="utf-8").strip()
    r = urllib.request.Request("https://openrouter.ai/api/v1/key", headers={"Authorization": f"Bearer {anahtar}"})
    return json.loads(urllib.request.urlopen(r, timeout=20).read())["data"]["limit_remaining"]


ESIK = 1.5        # OpenRouter bakiyesi bunun altına inerse sıradaki pahalı deneme başlamaz
for model in modeller:
    for ad, cumle in ISTEKLER:
        if model.startswith("openrouter:"):
            k = kalan_dolar()
            if k < ESIK:
                print(f"\n=== {model} | {ad}: ATLANDI, bakiye ${k:.2f} (eşik ${ESIK})")
                continue
        print(f"\n=== {model} | {ad}")
        t0 = time.time()
        try:
            kayit = serbest.tasarla(cumle, ad=f"olc-{model.replace(':', '_').replace('/', '_')}-{ad}", tur=3, model=model)
            gecti = any(k["sonuc"].get("basarili") for k in kayit)
            hata = None
        except Exception as e:  # model ulaşılamaz, yanıt bozuk...
            kayit, gecti, hata = [], False, f"{type(e).__name__}: {e}"[:300]
            print("   HATA:", hata)
        sonuclar.append(dict(model=model, istek=ad, gecti=gecti, tur=len(kayit), sure=round(time.time() - t0),
                             model_sure=[k["model_sure"] for k in kayit], hata=hata,
                             dolar=round(sum(k.get("dolar", 0) for k in kayit), 4),
                             son=(kayit[-1]["sonuc"] if kayit else None)))
        (cikti / (sys.argv[0] and "serbest-" + str(abs(hash(tuple(modeller))) % 10000) + ".json")).write_text(json.dumps(sonuclar, ensure_ascii=False, indent=1), encoding="utf-8")

print("\nÖZET")
for m in modeller:
    s = [x for x in sonuclar if x["model"] == m]
    print(f"  {m:24s} geçen {sum(x['gecti'] for x in s)}/{len(s)}  "
          + f"  ${sum(x.get('dolar') or 0 for x in s):.3f}  "
          + "  ".join(f"{x['istek']}:{'✓' if x['gecti'] else '✗'}{x['tur']}tur/{x['sure']}sn" for x in s))
