import json
import os
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
ADRES = os.environ.get("ADRES", "http://127.0.0.1:8770")


def post(yol, veri):
    r = urllib.request.Request(ADRES + yol, data=json.dumps(veri).encode("utf-8"),
                               headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=400))


t = time.time()
a = post("/api/anla", {"cumle": "4 metrelik, 50 cm genişliğinde, 70 cm yükseklikte motorlu rulolu konveyör. "
                                "25 kiloluk 30x40 santim kasalar, saatte 900 kasa."})
print("1) cümle", round(time.time() - t, 1), "sn:", json.dumps(a, ensure_ascii=False))

t = time.time()
b = post("/api/anla", {"cumle": "yüksekliği 90 santim yap, boyu da 5 metreye çıkar", "mevcut": a["degerler"]})
print("2) değişiklik", round(time.time() - t, 1), "sn. değişen alanlar:",
      {k: (a["degerler"][k], b["degerler"][k]) for k in a["degerler"] if a["degerler"][k] != b["degerler"][k]},
      "| eksik:", b["eksik"], "| hata:", b["hata"])

t = time.time()
s = post("/api/tasarla", {"degerler": b["degerler"], "cumle": "deneme"})
r = s["rapor"]
print("3) tasarım", round(time.time() - t, 1), "sn | başarılı:", r["basarili"], "| tur:", len(r["turlar"]), "|", r["secim"])
print("  ", r["zarf_mm"], r["toplam_kg"], "kg | süre", r["sure"], "| dosya:", len(r["dosyalar"]), "|", s["klasor"])
for tur in r["turlar"]:
    print("   tur", tur["tur"], tur["asama"], "->", tur["duzeltme"])

print("4) sınır dışı ve eksik:", json.dumps(
    post("/api/tasarla", {"degerler": {**b["degerler"], "boy_mm": 99999, "yuk_en_mm": None}, "cumle": "x"}),
    ensure_ascii=False))
print("KLASOR", s["klasor"])
