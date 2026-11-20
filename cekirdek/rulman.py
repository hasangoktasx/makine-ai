"""Rulman kataloğu ve seçimi.

Veri: cekirdek/veri/rulman_katalog.json — SKF 17000 kataloğundan (bilyalı, makaralı, iğneli, eksenel) ve NTN 2203/E
kataloğundan (UCP, UCF, UCFL yataklı üniteler) ayıklanmış 20 seri, 390 satır; ölçüler NTN ile çapraz denetlendi.
Ölçüler standarttır (ISO 15 ve benzeri), taşıma sayıları üreticiye göre ±%10 değişebilir.

Seçim: dinamik eşdeğer yük P ve devirden L10h ömrü = (C/P)^p · 10^6 / (60 n); bilyalıda p = 3, makaralıda p = 10/3.
İstenen ömrü veren, mil çapına uyan en hafif rulman seçilir.
"""
import json
import pathlib
from functools import lru_cache

YOL = pathlib.Path(__file__).resolve().parent / "veri" / "rulman_katalog.json"
MAKARALI = ("konik", "silindirik", "oynak", "iğneli", "igneli", "makaralı")
# Türe göre aday seriler (hafiften ağıra); kullanıcı tür söylemezse sabit bilyalı ile başlanır
TUR_SERI = {
    "sabit_bilyali": ["618xx", "619xx", "60xx", "62xx", "63xx"],
    "egik_bilyali": ["72xx B", "73xx B"],
    "konik": ["302xx", "322xx", "303xx"],
    "silindirik": ["NU2xx", "NU3xx"],
    "oynak": ["222xx", "223xx"],
    "igneli": ["NA49xx"],
    "eksenel": ["511xx", "512xx"],
    "yatakli_ayakli": ["UCP2xx"],
    "yatakli_flansli": ["UCF2xx"],
    "yatakli_oval": ["UCFL2xx"],
}


@lru_cache(maxsize=None)
def katalog():
    return json.loads(YOL.read_text(encoding="utf-8"))["seri"]


def satirlar(seri):
    return katalog()[seri]["satirlar"]


def bul(ad):
    """Tanımından rulman satırı: '6205', 'NU 206 ECP', 'UCFL205'..."""
    ad_ = ad.replace(" ", "").upper()
    for seri, s in katalog().items():
        for r in s["satirlar"]:
            if r["ad"].replace(" ", "").upper().startswith(ad_):
                return seri, r
    raise KeyError(f"'{ad}' katalogda yok")


def omur_saat(r, seri, P, devir):
    """L10h (saat). P: eşdeğer dinamik yük (N), devir: d/dk."""
    if P <= 0 or devir <= 0:
        return float("inf")
    p = 10.0 / 3.0 if any(k in katalog()[seri]["tur"] for k in MAKARALI) else 3.0
    return (r["C"] * 1000.0 / P) ** p * 1e6 / (60.0 * devir)


def sec(d, Fr=0.0, Fa=0.0, devir=100.0, omur=20000.0, tur="sabit_bilyali"):
    """Mil çapı d (mm), radyal Fr ve eksenel Fa yük (N), devir (d/dk), istenen ömür (saat).
    (seri, satır, ömür_saat) döndürür; olmazsa ValueError (nedenini söyler)."""
    adaylar = []
    for seri in TUR_SERI[tur]:
        for r in satirlar(seri):
            if abs(r["d"] - d) > 0.01:
                continue
            P = Fr if Fa <= 0.3 * Fr else 0.56 * Fr + 1.5 * Fa      # bilyalı için kaba eşdeğer yük
            L = omur_saat(r, seri, P, devir)
            if L >= omur and (r.get("n_lim") is None or devir <= r["n_lim"]):
                adaylar.append((r.get("kg") or 0.0, seri, r, L))
    if not adaylar:
        caplar = sorted({r["d"] for s in TUR_SERI[tur] for r in satirlar(s)})
        raise ValueError(f"Ø{d:g} mil için {tur} türünde istenen ömrü veren rulman yok. Bu türde mil çapları: {caplar}")
    _, seri, r, L = min(adaylar, key=lambda x: x[0])
    return seri, r, L


def disc_olculer(r):
    """Çizim için (d, D, genişlik)."""
    return r["d"], r.get("D", r.get("L", 0)), r.get("B", r.get("T", r.get("H", 0)))
