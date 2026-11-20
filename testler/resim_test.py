"""Teknik resim setinin denetimi: bir örnek kurulur, çıkan PDF, SVG ve DXF dosyalarına bakılır.

  .venv/bin/python testler/resim_test.py                      konveyor-koli
  .venv/bin/python testler/resim_test.py tank-500 masa-2000   adı verilen örnekler

Bakılanlar: PDF sayfa sayısı rapordaki sayfa listesiyle aynı mı, her sayfanın SVG'si var mı, hiçbir sayfa ya da parça
resmi "üretilemedi" notuyla mı çıkmış, görünüş DXF'inde beklenen katmanlar ve gerçek ölçü nesneleri var mı, lazer
DXF'lerinde kesim konturu var mı. Görsel doğruluk buradan anlaşılmaz; sayfaları PNG'ye çevirip bakmak gerekir:
  sips -s format png -Z 2400 sayfa.pdf --out sayfa.png   (çok sayfalı PDF önce pypdf ile bölünür)
"""
import json
import pathlib
import subprocess
import sys

import ezdxf
from pypdf import PdfReader

KOK = pathlib.Path(__file__).resolve().parent.parent
KATMANLAR = {"GORUNEN", "GIZLI", "EKSEN", "OLCU", "YAZI", "TARAMA", "ANTET"}


def bak(ornek):
    s = subprocess.run([sys.executable, str(KOK / "calistir.py"), str(KOK / "ornekler" / f"{ornek}.json")],
                       capture_output=True, text=True, cwd=KOK)
    assert s.returncode == 0, f"{ornek}: calistir.py hata verdi\n{s.stdout[-800:]}\n{s.stderr[-800:]}"
    kok = KOK / "cikti" / ornek
    # taramalı ailede çıktı alt klasöre (seçenek adı) yazılır; en son yazılan rapor bu çalıştırmanınkidir
    klasor = max(list(kok.glob("rapor.json")) + list(kok.glob("*/rapor.json")), key=lambda p: p.stat().st_mtime).parent
    rapor = json.loads((klasor / "rapor.json").read_text(encoding="utf-8"))
    sayfalar = rapor["resim_sayfalari"]
    pdf = PdfReader(str(klasor / "teknik_resim.pdf"))
    assert len(pdf.pages) == len(sayfalar) >= 2, f"{ornek}: PDF {len(pdf.pages)} sayfa, rapor {len(sayfalar)}"
    for sf in sayfalar:
        assert (klasor / sf["dosya"]).stat().st_size > 2000, f"{ornek}: {sf['dosya']} boş"
    metin = "\n".join(p.extract_text() or "" for p in pdf.pages)
    assert "üretilemedi" not in metin, f"{ornek}: bir sayfa ya da parça resmi üretilemedi"
    for aranan in ("ISO 2768-m", "Parça listesi", "Resim no"):
        assert aranan in metin, f"{ornek}: PDF'te '{aranan}' yok"
    dxf = ezdxf.readfile(str(klasor / "gorunusler.dxf"))
    adlar = {k.dxf.name for k in dxf.layers}
    assert KATMANLAR <= adlar, f"{ornek}: DXF katmanları eksik: {KATMANLAR - adlar}"
    msp = dxf.modelspace()
    olcu = [e for e in msp if e.dxftype() == "DIMENSION"]
    gorunen = sum(1 for e in msp if e.dxf.layer == "GORUNEN")
    assert len(olcu) >= 3 and gorunen > 20, f"{ornek}: DXF'te {len(olcu)} ölçü, {gorunen} görünen çizgi"
    assert not dxf.audit().errors, f"{ornek}: DXF denetimi hata buldu"
    lazer = [d["dosya"] for d in rapor["dosyalar"] if d["dosya"].startswith("lazer/")]
    for yol in lazer:
        k = ezdxf.readfile(str(klasor / yol))
        kesim = [e for e in k.modelspace() if e.dxf.layer == "KESIM"]
        assert kesim, f"{ornek}: {yol} içinde kesim konturu yok"
    sure = rapor.get("resim_suresi", {}).get("toplam")
    print(f"{ornek:16s} {len(sayfalar):2d} sayfa, {len(olcu)} DXF ölçüsü, {len(lazer)} lazer DXF, resim seti {sure} sn")


if __name__ == "__main__":
    for ad in (sys.argv[1:] or ["konveyor-koli"]):
        bak(ad)
    print("\nTAMAM")
