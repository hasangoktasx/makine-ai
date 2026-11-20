"""Hazır alınan makine elemanları: pnömatik silindir (ISO 15552), hidrolik silindir (ISO 6020-2), V kayış kasnağı
(ISO 4183), triger kasnağı (HTD 5M/8M), elastik kaplin (ROTEX tipi).

Veri: cekirdek/veri/makine_eleman_katalog.json — Festo, Metalwork, Parker, ISO 4183 önizlemesi, BEP, KTR kataloglarından
(kaynaklar dosyada). Modeller bu standart ölçülerle kurulur; üretici modeli değildir ama ölçüleri her üreticide aynıdır.
Silindirlerin içi modellenir (gövde boşluğu, piston, mil, kapaklar) ki kesitte görünsün.

Her `*_sec` işlevi hesapla seçer ve tutmazsa ValueError ile neyin neden olmadığını söyler.
Her geometri işlevi orijinde, ekseni Z'de duran tek bir katı (ağaçsız bileşik) döndürür.
"""
import json
import math
import pathlib
from functools import lru_cache

from build123d import Box, Circle, Cylinder, Polygon, Pos, Rot, extrude, revolve, Plane, Axis

YOL = pathlib.Path(__file__).resolve().parent / "veri" / "makine_eleman_katalog.json"


@lru_cache(maxsize=None)
def katalog():
    return json.loads(YOL.read_text(encoding="utf-8"))["seri"]


def _bilesik(*k):
    from .standart import _bilesik as b
    return b(*k)


def _dis_cap(dis):
    """'M16x1.5' -> 16."""
    try:
        return float(str(dis).upper().lstrip("M").split("X")[0])
    except ValueError:
        return 10.0


# ---------------------------------------------------------------- pnömatik silindir ISO 15552
def pnomatik_sec(kuvvet_N, basinc_bar=6.0, yon="itme", emniyet=1.5):
    """Gereken itme (ya da çekme) kuvvetini verilen basınçta emniyetle sağlayan en küçük silindir. -> katalog satırı."""
    for r in katalog()["iso15552"]["satirlar"]:
        A = r["A_piston_mm2_hesap"] if yon == "itme" else r["A_halka_mm2_hesap"]
        if A * basinc_bar * 0.1 >= kuvvet_N * emniyet:
            return r
    raise ValueError(f"{basinc_bar:g} bar'da {kuvvet_N:.0f} N için ISO 15552 serisinde (Ø32–Ø125) yeterli silindir yok")


def pnomatik_silindir(cap, strok, acik=0.0):
    """ISO 15552 profil silindir. Gövde kare kesit E×E, boyu L8 + strok; mil ucu ön kapaktan WH çıkar (+acik × strok).
    İç yapı: gövde boşluğu, piston, mil, ön ve arka kapak, bağlantı portları. Arka kapak z=0'da, mil +Z'ye uzanır.
    Döndürür: (katı, ölçü sözlüğü)."""
    r = next(x for x in katalog()["iso15552"]["satirlar"] if x["cap"] == cap)
    E, L8, WH, MM = r["E"], r["L8"], r["WH"], r["MM"]
    kapak = max(12.0, (L8 - 20.0) / 4.0)
    govde_boy = L8 + strok
    ic = cap / 2.0
    boru = Pos(0, 0, govde_boy / 2.0) * (Box(E - 4, E - 4, govde_boy - 2 * kapak) - Cylinder(ic, govde_boy))
    arka = Pos(0, 0, kapak / 2.0) * Box(E, E, kapak)
    on = Pos(0, 0, govde_boy - kapak / 2.0) * (Box(E, E, kapak) - Cylinder(MM / 2.0 + 0.5, kapak + 2))
    piston_z = kapak + 8.0 + acik * strok
    piston = Pos(0, 0, piston_z + 8.0) * Cylinder(ic - 0.5, 16.0)
    mil_boy = (govde_boy + WH + acik * strok) - (piston_z + 16.0)
    mil = Pos(0, 0, piston_z + 16.0 + mil_boy / 2.0) * Cylinder(MM / 2.0, mil_boy)
    kk = _dis_cap(r["KK"])
    uc = Pos(0, 0, govde_boy + WH + acik * strok + r.get("AM", 20) / 2.0) * Cylinder(kk / 2.0, r.get("AM", 20))
    portlar = [Pos(E / 2.0 + 3, 0, z) * Rot(0, 90, 0) * Cylinder(6.0, 6.0) for z in (kapak / 2.0, govde_boy - kapak / 2.0)]
    kati = _bilesik(boru, arka, on, piston, mil, uc, *portlar)
    return kati, dict(r=r, boy=govde_boy + WH + acik * strok + r.get("AM", 20), E=E, govde_boy=govde_boy)


# ---------------------------------------------------------------- hidrolik silindir ISO 6020-2
def hidrolik_sec(kuvvet_N, basinc_bar=160.0, emniyet=1.25):
    for r in katalog()["iso6020_2"]["satirlar"]:
        if r["A_piston_mm2"] * basinc_bar * 0.1 >= kuvvet_N * emniyet:
            return r
    raise ValueError(f"{basinc_bar:g} bar'da {kuvvet_N:.0f} N için ISO 6020-2 serisinde (Ø25–Ø200) yeterli silindir yok")


def hidrolik_silindir(cap, strok, acik=0.0):
    """ISO 6020-2 (160 bar) hidrolik silindir: kare kafalar E×E, arada yuvarlak boru, piston, mil. Arka kafa z=0."""
    r = next(x for x in katalog()["iso6020_2"]["satirlar"] if x["cap"] == cap)
    E = r["E"]
    govde = r.get("govde_boyu_stroksuz_ZJ_eksi_WF") or (r["ZJ"] - r["WF"])
    MM = (r.get("cubuklar") or [{}])[0].get("MM", cap * 0.5)
    kafa = max(20.0, govde * 0.22)
    boy = govde + strok
    ic = cap / 2.0
    dis = cap / 2.0 + max(6.0, cap * 0.12)
    boru = Pos(0, 0, boy / 2.0) * (Cylinder(dis, boy - 2 * kafa) - Cylinder(ic, boy))
    arka = Pos(0, 0, kafa / 2.0) * Box(E, E, kafa)
    on = Pos(0, 0, boy - kafa / 2.0) * (Box(E, E, kafa) - Cylinder(MM / 2.0 + 0.5, kafa + 2))
    pz = kafa + 10.0 + acik * strok
    piston = Pos(0, 0, pz + 12.0) * Cylinder(ic - 0.5, 24.0)
    mil_boy = boy + r["WF"] + acik * strok - (pz + 24.0)
    mil = Pos(0, 0, pz + 24.0 + mil_boy / 2.0) * Cylinder(MM / 2.0, mil_boy)
    portlar = [Pos(E / 2.0 + 4, 0, z) * Rot(0, 90, 0) * Cylinder(8.0, 8.0) for z in (kafa / 2.0, boy - kafa / 2.0)]
    return _bilesik(boru, arka, on, piston, mil, *portlar), dict(r=r, boy=boy + r["WF"] + acik * strok, E=E, MM=MM)


# ---------------------------------------------------------------- V kayış kasnağı ISO 4183
def v_kasnak(kesit, dd, kanal=1, delik=0.0):
    """Dar V kayış kasnağı (SPZ/SPA/SPB/SPC): datum çapı dd, kanal sayısı. Ekseni Z, alt yüzü z=0."""
    s = katalog()[f"kanal_{kesit.upper()}"]
    k = s["kanal"]
    e, f, b, t = k["e"], k.get("f_katalog_nominal") or k["f_min_ISO"], k["b_min"], k["t_toplam_derinlik_b_arti_h"]
    alfa = 34.0 if dd <= float(str(list(k["alfa"].values())[0]).split("<=")[-1]) else 38.0
    F = 2 * f + e * (kanal - 1)
    de = dd + 2 * b
    wd = k["lp_wd"]
    kati = Cylinder(de / 2.0, F)
    for i in range(kanal):
        z = -F / 2.0 + f + i * e
        ust = wd / 2.0 + b * math.tan(math.radians(alfa / 2.0))
        alt = wd / 2.0 - (t - b) * math.tan(math.radians(alfa / 2.0))
        r_ust, r_alt = de / 2.0 + 1.0, de / 2.0 - t
        prof = Polygon((r_ust, z - ust - 0.5), (r_ust, z + ust + 0.5), (r_alt, z + max(alt, 1.0)), (r_alt, z - max(alt, 1.0)), align=None)
        kati = kati - revolve(Plane.XZ * prof, Axis.Z)
    if delik:
        kati = kati - Cylinder(delik / 2.0, F + 2)
    return Pos(0, 0, F / 2.0) * kati, dict(de=de, F=F, alfa=alfa)


# ---------------------------------------------------------------- triger kasnağı HTD
def triger_kasnak(seri, z, genislik, delik=0.0):
    """HTD 5M/8M triger kasnağı: z diş, kayış genişliği. Diş boşlukları yarım daire oluk olarak. Ekseni Z, alt yüzü z=0."""
    t = katalog()[seri.lower()]
    p = 5.0 if "5" in seri else 8.0
    dp = z * p / math.pi
    do = dp - (1.14 if p == 5.0 else 1.37)
    yuz = {9: 14.5, 15: 20.5, 25: 30.5, 20: 28.0, 30: 38.0, 50: 60.0, 85: 95.0}.get(genislik, genislik + 6)
    kati = Cylinder(do / 2.0, yuz)
    oluk = 0.42 * p
    for i in range(int(z)):
        a = 2 * math.pi * i / z
        kati = kati - Pos(do / 2.0 * math.cos(a), do / 2.0 * math.sin(a), 0) * Cylinder(oluk / 2.0 * 1.15, yuz + 2)
    flans = [Pos(0, 0, s * (yuz / 2.0 + 1.0)) * Cylinder(do / 2.0 + p * 0.6, 2.0) for s in (-1, 1)]
    k = _bilesik(kati, *flans)
    if delik:
        k = k - Cylinder(delik / 2.0, yuz + 10)
    return Pos(0, 0, yuz / 2.0 + 2.0) * k, dict(dp=dp, do=do, yuz=yuz + 4.0)


# ---------------------------------------------------------------- elastik kaplin ROTEX
def kaplin_sec(tork_Nm, devir, d_mil, servis=1.5):
    """Tork (Nm), devir ve mil çapından ROTEX boyu (92 Sh A yıldız). -> satır."""
    for r in katalog()["rotex"]["satirlar"]:
        if r["T_KN_92ShA"] >= tork_Nm * servis and (r.get("d_maks_celik") or 0) >= d_mil and devir <= (r.get("n_maks_30ms") or 1e9):
            return r
    raise ValueError(f"{tork_Nm:.0f} Nm, Ø{d_mil:g} mil için ROTEX 14–90 serisinde uygun kaplin yok")


def kaplin(boy, d1=0.0, d2=0.0):
    """ROTEX tipi elastik kaplin: iki göbek ve arada yıldız. Ekseni Z, alt yüzü z=0, toplam boy L."""
    r = next(x for x in katalog()["rotex"]["satirlar"] if x["boy"] == boy)
    D, L, l1, E = r["D"], r["L"], r["l1"], r["E"]
    gobek1 = Pos(0, 0, l1 / 2.0) * Cylinder(D / 2.0, l1)
    gobek2 = Pos(0, 0, L - l1 / 2.0) * Cylinder(D / 2.0, l1)
    yildiz = Pos(0, 0, l1 + E / 2.0) * Cylinder(D / 2.0 * 0.92, E)
    k = _bilesik(gobek1, gobek2, yildiz)
    if d1:
        k = k - Pos(0, 0, l1 / 2.0) * Cylinder(d1 / 2.0, l1 + 1)
    if d2:
        k = k - Pos(0, 0, L - l1 / 2.0) * Cylinder(d2 / 2.0, l1 + 1)
    return k, dict(r=r, L=L, D=D)


ISLEVLER = dict(pnomatik_sec=pnomatik_sec, pnomatik_silindir=pnomatik_silindir, hidrolik_sec=hidrolik_sec,
                hidrolik_silindir=hidrolik_silindir, v_kasnak=v_kasnak, triger_kasnak=triger_kasnak,
                kaplin_sec=kaplin_sec, kaplin=kaplin)
