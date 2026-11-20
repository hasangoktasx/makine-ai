"""Birleşim hesaplarının testi (cekirdek/baglanti_hesap.py). Sunucu gerekmez.

  .venv/bin/python testler/baglanti_test.py

Her durumda sonuç elle yapılmış hesapla karşılaştırılır (hesap adımları yorumlarda). Yükler kullanma yükü; çelik
birleşimlerde tasarım yükü 1.4 × yük, γM2 = 1.25.
"""
import math
import pathlib
import sys

KOK = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))
sys.stdout.reconfigure(encoding="utf-8")

from cekirdek import baglanti_hesap as BH  # noqa: E402

hata = []


def bekle(kosul, mesaj):
    if not kosul:
        hata.append(mesaj)
        print("   ✗", mesaj)


def yakin(a, b, mesaj, tol=0.01):
    bekle(a is not None and abs(a - b) <= tol * max(abs(b), 1e-9), f"{mesaj}: {a} ≠ {b}")


def secenek_duzeni(s, ad):
    sec = s.get("secenekler")
    bekle(sec is not None, f"{ad}: kalan hesapta secenekler yok")
    if sec:
        bekle(sum(1 for x in sec if x["oneri"]) == 1, f"{ad}: tam bir oneri olmalı")
        for x in sec:
            bekle(all(k in x for k in ("etiket", "aciklama", "oneri", "karar")), f"{ad}: şık alanı eksik {x}")


# ---------------------------------------------------------------- 1. köşe kaynağı
print("1. köşe kaynağı")
# a = 6, l = 200, enine 80 kN. Tasarım 112 kN, etkin boy 200 − 12 = 188, a·l = 1128 mm².
# σ⊥ = τ⊥ = 112000/√2/1128 = 70.21 MPa; eşdeğer √(σ² + 3τ²) = 2·70.21 = 140.4; sınır 360/(0.8·1.25) = 360.
s = BH.kose_kaynagi(6, 200, F_enine=80_000, t_min=10, t_max=10)
print("  ", s["aciklama"])
bekle(s["gecti"], "6 mm × 200 mm, 80 kN geçmeli")
yakin(s["gerilme"], 140.4, "yönlü eşdeğer gerilme")
yakin(s["kullanim"], 140.4 / 360, "yönlü kullanım")
yakin(s["a_maks"], 7.0, "a ≤ 0.7·t")
# Basit yöntem: 112000/1128 = 99.29 MPa; sınır 360/(√3·0.8·1.25) = 207.8 MPa → 0.478
s = BH.kose_kaynagi(6, 200, F_enine=80_000, yontem="basit")
yakin(s["kullanim"], 99.29 / 207.85, "basit yöntem kullanımı")
# Boyuna kuvvette iki yöntem aynı: √3·99.29 = 172.0 / 360 = 0.478
s = BH.kose_kaynagi(6, 200, F_boyuna=80_000)
yakin(s["kullanim"], 0.4776, "boyuna yükte yönlü yöntem")
# Yetmeyen kaynak: a = 3, l = 100, 80 kN boyuna; etkin 94, τ∥ = 112000/282 = 397 MPa, √3·397 = 688 → 1.91
s = BH.kose_kaynagi(3, 100, F_boyuna=80_000, t_min=10, t_max=10)
print("  ", s["aciklama"])
bekle(not s["gecti"], "3 mm × 100 mm geçmemeli")
yakin(s["kullanim"], 1.911, "yetmeyen kaynak kullanımı")
secenek_duzeni(s, "kaynak")
for x in s["secenekler"]:
    print("     şık:", x["etiket"], "(öneri)" if x["oneri"] else "")
bekle(s["secenekler"][0]["etiket"] == "Kaynak dikişini a=7 mm yap", "önerilen şık a=7 mm olmalı")
bekle(BH.kose_kaynagi(7, 100, F_boyuna=80_000, t_min=10, t_max=10)["gecti"], "önerilen a=7 mm gerçekten geçmeli")
# Kural: 20 mm sacda a = 3 küçük (√20 − 0.5 = 3.97); 8 mm sacda a = 8 büyük (0.7·8 = 5.6)
bekle(not BH.kose_kaynagi(3, 200, F_boyuna=1000, t_max=20)["gecti"], "kalın sacda ince kaynak kural dışı")
bekle(not BH.kose_kaynagi(8, 200, F_boyuna=1000, t_min=8)["gecti"], "ince sacda kalın kaynak kural dışı")
bekle(not BH.kose_kaynagi(5, 25, F_boyuna=1000)["gecti"], "30 mm'den kısa dikiş kural dışı")
# S355: sınır 510/(0.9·1.25) = 453.3
yakin(BH.kose_kaynagi(6, 200, F_enine=80_000, malzeme="S355")["sinir"], 453.3, "S355 kaynak sınırı")

# ---------------------------------------------------------------- 2. cıvata
print("2. cıvata grubu")
# IPE 300 alın bağlantısı: 60 kN kesme, 4×M16 8.8, gövde 7.1 mm. Tasarım 84 kN → cıvata başına 21 kN.
# Fv,Rd = 0.6·800·157/1.25 = 60288 N. Ezilme: e1 = 2·18 = 36, αb = 36/54 = 0.667, k1 = 2.5;
# Fb,Rd = 2.5·0.667·360·16·7.1/1.25 = 54528 N → kullanım 21000/54528 = 0.385.
s = BH.civata_grubu("M16", "8.8", 4, kesme=60_000, levha_t=7.1)
print("  ", s["aciklama"])
bekle(s["gecti"], "IPE 300 4×M16 geçmeli")
yakin(s["FvRd"], 60288, "M16 8.8 kesme taşıma")
yakin(s["FbRd"], 54528, "ezilme taşıma")
yakin(s["kullanim"], 0.385, "IPE 300 bağlantı kullanımı")
bekle(s["yonetim"] == "ezilme", "ince gövdede ezilme yönetmeli")
# Çekme + kesme: 40 kN kesme, 80 kN çekme → cıvata başına 14 / 28 kN. Ft,Rd = 0.9·800·157/1.25 = 90432.
# Birlikte 14000/60288 + 28000/(1.4·90432) = 0.2322 + 0.2212 = 0.4534
s = BH.civata_grubu("M16", "8.8", 4, kesme=40_000, cekme=80_000)
yakin(s["FtRd"], 90432, "M16 8.8 çekme taşıma")
yakin(s["oranlar"]["birlesik"], 0.4534, "kesme + çekme etkileşimi")
# 10.9'da αv = 0.5: 0.5·1000·157/1.25 = 62800
yakin(BH.civata_grubu("M16", "10.9", 1, kesme=1)["FvRd"], 62800, "10.9 kesme taşıma")
# Yetmeyen: 200 kN → cıvata başına 70 kN
s = BH.civata_grubu("M16", "8.8", 4, kesme=200_000, levha_t=7.1)
print("  ", s["aciklama"])
bekle(not s["gecti"], "200 kN'da 4×M16 geçmemeli")
secenek_duzeni(s, "cıvata")
for x in s["secenekler"]:
    print("     şık:", x["etiket"], "(öneri)" if x["oneri"] else "")
bekle(all(o not in x["etiket"] for x in s["secenekler"] for o in ("M22", "M27")), "az bulunan ölçü önerilmemeli")
bekle(BH.civata_grubu("M24", "8.8", 4, kesme=200_000, levha_t=7.1)["gecti"], "önerilen M24 gerçekten geçmeli")
# Dışmerkez: tek sıra 4 cıvata (y = 0, 70, 140, 210), 60 kN düşey, yük 100 mm yanda.
# Tasarım 84 kN, M = 8.4 kNm; Σr² = 2(105² + 35²) = 24500; uç cıvata: yatay 8.4e6·105/24500 = 36000,
# düşey 21000 → √(36000² + 21000²) = 41677 N
s = BH.civata_dismerkez([(0, 0), (0, 70), (0, 140), (0, 210)], "M16", "8.8", Vy=60_000, yuk_noktasi=(100, 105),
                        levha_t=10)
print("  ", s["aciklama"])
yakin(s["en_buyuk_kuvvet"], 41677, "dışmerkez en büyük cıvata kuvveti")
yakin(s["moment"], 8.4e6, "dışmerkez moment")
bekle(s["gecti"], "dışmerkez 4×M16 geçmeli")
s = BH.civata_dismerkez([(0, 0), (0, 70), (0, 140), (0, 210)], "M16", "8.8", Vy=150_000, yuk_noktasi=(150, 105),
                        levha_t=10)
bekle(not s["gecti"], "büyük dışmerkez yük geçmemeli")
secenek_duzeni(s, "dışmerkez cıvata")

# ---------------------------------------------------------------- 3. kolon tabanı
print("3. kolon taban plakası")
# HEA 200 (h 190, b 200) kolon 5 m, N = 30 kN, M = 13 kNm, V = 5 kN. Plaka kendiliğinden 300×350 (L = 190 + 2·80),
# 4×M20 4.6, kenar 50 → f = 125. fjd = 2/3·25/1.5 = 11.11 MPa, q = 3333 N/mm.
# P = 42 kN, M = 18.2 kNm, e = 433.3 mm > L/2 − P/2q = 168.7 → ankraj çeker.
# Y = 300 − √(300² − 2·42000·558.3/3333) = 24.4 mm; T = 3333·24.4 − 42000 = 39.5 kN → ankraj başına 19.7 kN.
# Ft,Rd = 0.85·0.9·400·245/1.25 = 59976. Plaka: n = (300 − 160)/2 = 70, fp·n²/2 = 11.11·4900/2 = 27222 Nmm/mm,
# t = √(4·27222/235) = 21.5 mm → 25 mm.
P, Mt = 42_000, 18.2e6
q = 2 / 3 * 25 / 1.5 * 300
Y = 300 - math.sqrt(300**2 - 2 * P * (Mt / P + 125) / q)
T = (q * Y - P) / 2
s = BH.kolon_tabani(30_000, 13e6, 5_000, kolon="HEA 200")
print("  ", s["aciklama"])
bekle(s["gecti"], "HEA 200 tabanı geçmeli")
bekle((s["B"], s["L"]) == (300, 350), f"plaka ölçüsü {s['B']}×{s['L']}")
yakin(s["basinc_boyu"], Y, "basınç bloğu boyu")
yakin(s["ankraj_cekme"], T, "ankraj çekmesi")
yakin(s["ankraj_FtRd"], 59976, "M20 4.6 ankraj çekme taşıma")
yakin(s["t_gerekli"], math.sqrt(4 * (2 / 3 * 25 / 1.5) * 70**2 / 2 / 235), "gereken plaka kalınlığı")
bekle(s["t"] == 25, f"seçilen plaka {s['t']} mm")
bekle(s["ankraj_kesme"] == 0, "kesme sürtünmeyle karşılanmalı (0.2·42 = 8.4 kN > 7 kN)")
s = BH.kolon_tabani(30_000, 13e6, 5_000, kolon="HEA 200", t=12)
print("  ", s["aciklama"])
bekle(not s["gecti"], "12 mm plaka geçmemeli")
secenek_duzeni(s, "taban")
for x in s["secenekler"]:
    print("     şık:", x["etiket"], "(öneri)" if x["oneri"] else "")
bekle(s["secenekler"][0]["etiket"] == "Taban plakasını 25 mm yap", "önerilen şık 25 mm plaka olmalı")
# Küçük dışmerkezlik: N = 300 kN, M = 5 kNm → P = 420 kN, e = 16.7; Y = 350 − 33.3 = 316.7; fp = 420000/(300·316.7) = 4.42
s = BH.kolon_tabani(300_000, 5e6, 0, kolon="HEA 200")
bekle(s["ankraj_cekme"] == 0, "küçük dışmerkezlikte ankraj çekmemeli")
yakin(s["basinc"], 420_000 / (300 * (350 - 2 * 7e6 / 420_000)), "küçük dışmerkezlikte beton basıncı")
# Kalkma: N = −20 kN → 28 kN dört ankraja → 7 kN
yakin(BH.kolon_tabani(-20_000, 0, 0, kolon="HEA 200")["ankraj_cekme"], 7000, "kalkmada ankraj çekmesi")
# Büyük moment, küçük plaka: ankraj yetmez → şık üretilmeli
s = BH.kolon_tabani(30_000, 60e6, 10_000, kolon="HEA 200", ankraj="M16", t=20)
bekle(not s["gecti"], "60 kNm'de M16 ankraj geçmemeli")
secenek_duzeni(s, "büyük momentli taban")
for x in s["secenekler"]:
    print("     şık:", x["etiket"], "(öneri)" if x["oneri"] else "")

# ---------------------------------------------------------------- 4. temel
print("4. tekil temel")
# 80×80×80: G = 0.512·24 = 12.29 kN, Nt = 42.29, Mt = 13 + 5·0.8 = 17 kNm, e = 402 mm > L/3 = 267 → kalmalı
s = BH.temel(30_000, 13e6, 5_000, 800, 800, 800)
print("  ", s["aciklama"])
bekle(not s["gecti"], "80 cm küp blok devrilmeye karşı yetmemeli")
yakin(s["dismerkezlik"], 17e6 / 42_288, "temel dışmerkezliği")
secenek_duzeni(s, "temel")
for x in s["secenekler"]:
    print("     şık:", x["etiket"], "(öneri)" if x["oneri"] else "")
bekle(s["secenekler"][0]["etiket"] == "Temel bloğunu 110x110x80 cm yap", "önerilen blok 110x110x80 cm olmalı")
# 110×110×80: G = 23.23, Nt = 53.23, e = 319.4 > L/6 → σ = 2·53232/(3·1100·(550 − 319.4)) = 0.1399 MPa
s = BH.temel(30_000, 13e6, 5_000, 1100, 1100, 800)
bekle(s["gecti"], "110 cm blok geçmeli")
yakin(s["zemin_gerilmesi"], 2 * 53_232 / (3 * 1100 * (550 - 17e6 / 53_232)) * 1000, "üçgen dağılımlı zemin gerilmesi")
yakin(s["devrilme"], 53_232 * 550 / 17e6, "devrilme güvenliği")
# Yalnız düşey: 200 kN, 150×150×80 → (200 + 43.2)/2.25 = 108.1 kPa
yakin(BH.temel(200_000, 0, 0, 1500, 1500, 800)["zemin_gerilmesi"], 108.1, "eksenel zemin gerilmesi")
# Kayma: N = 10 kN, H = 20 kN, 80³ → μ·Nt/H = 0.4·22.29/20 = 0.446 < 1.5
s = BH.temel(10_000, 0, 20_000, 800, 800, 800)
yakin(s["kayma"], 0.446, "kayma güvenliği")
bekle(not s["gecti"], "kayan temel geçmemeli")
# Ölçü verilmezse kendisi seçer
s = BH.temel(30_000, 13e6, 5_000)
bekle(s["gecti"] and s["B"] == 1100, f"kendiliğinden seçilen blok {s['B']}")
bekle(BH.temel(30_000, 13e6, 5_000, zemin=100)["B"] >= 1100, "zayıf zeminde blok küçülmemeli")

# ---------------------------------------------------------------- 5. deprem
print("5. eşdeğer deprem yükü (TBDY 2018)")
# SDS 1.0, SD1 0.3, C11 (R 8, D 3), BKS 3, H = 6 m: TpA = 0.08·6^0.75 = 0.3067 > TB = 0.3 → Ra = 8,
# Sae = 0.3/0.3067 = 0.978, SaR = 0.1223 > 0.04 → V = 12.23 kN (W = 100 kN)
s = BH.deprem_yuku(100_000, 6000, "C11", SDS=1.0, SD1=0.3)
print("  ", s["aciklama"])
yakin(s["T"], 0.08 * 6**0.75, "ampirik periyot")
yakin(s["Ra"], 8.0, "Ra (T > TB)")
yakin(s["yatay_kuvvet"], 100_000 * 0.3 / (0.08 * 6**0.75) / 8, "taban kesmesi")
# C16, 5 m, il tablosu (Çerkezköy → SS 1.08, S1 0.30, ZC): FS 1.2, F1 1.5 → SDS 1.296, SD1 0.45.
# TpA = 0.07·5^0.75 = 0.2341 < TB = 0.347; Ra = 2 + (4 − 2)·0.2341/0.3472 = 3.348; V = 1.296/3.348·W
s = BH.deprem_yuku(100_000, 5000, "C16", il="Tekirdağ/Çerkezköy")
print("  ", s["aciklama"])
bekle(s["yaklasik"], "il tablosu yaklaşık işaretli olmalı")
yakin(s["SDS"], 1.296, "Çerkezköy SDS")
TB = 0.45 / 1.296
Ra = 2 + 2 * (0.07 * 5**0.75) / TB
yakin(s["Ra"], Ra, "Ra (T ≤ TB)")
yakin(s["yatay_kuvvet"], 100_000 * 1.296 / Ra, "C16 taban kesmesi")
# SS/S1 + zemin: SS 0.4, S1 0.12 ZC → SDS 0.52, SD1 0.18, DTS 2
s = BH.deprem_yuku(100_000, 5000, "C16", SS=0.4, S1=0.12, zemin="ZC")
yakin(s["SDS"], 0.52, "ZC SDS")
yakin(s["SD1"], 0.18, "ZC SD1")
bekle(s["DTS"] == "2", f"DTS {s['DTS']}")
yakin(BH.tasarim_spektral(0.6, 0.1, "ZD")[0], 0.6 * 1.32, "Tablo 2.1 ara değer (ZD, SS 0.6)")
# BKS 1 (I = 1.5), uzun periyot: Ra = R/I; alt sınır 0.04·I·SDS
s = BH.deprem_yuku(100_000, 30_000, "C11", SDS=0.3, SD1=0.1, BKS=1)
yakin(s["Ra"], 8 / 1.5, "BKS 1 Ra")
yakin(s["katsayi"], max(0.1 / s["T"] / (8 / 1.5), 0.04 * 1.5 * 0.3), "alt sınırlı katsayı", tol=0.002)
# Değer yoksa hesap durur, sorar
s = BH.deprem_yuku(100_000, 5000, "C16", il="Kars")
print("  ", s["aciklama"])
bekle(not s["gecti"] and s["yatay_kuvvet"] is None, "değersiz yer için hesap durmalı")
secenek_duzeni(s, "deprem")

print()
if hata:
    print(f"{len(hata)} HATA")
    sys.exit(1)
print("TAMAM")
