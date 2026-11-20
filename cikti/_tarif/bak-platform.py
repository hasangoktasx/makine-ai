with m.grup("Şase"):
    ayaklar = m.kose_ayaklari("KOLON", "100x100x4", 3000, 2000, 2500 - 5)
    m.cevre_kusagi("DOSEME_KIRIS", "80x80x3", ayaklar, 2500 - 5 - 80)

with m.grup("Döşeme"):
    tabla = m.ustune_koy("DOSEME_SACI", plaka(3000, 2000, 5), ayaklar,
                         "Baklavalı döşeme sacı 3000x2000x5", tur="sac")

# Korkuluk
ZD = 2500
DH = 1100
direk_x = [-1480, -493, 493, 1480]
sol_sag_y = [-980, 0, 980]
sag_y = [-980, -460, 460, 980]

with m.grup("Korkuluk"):
    sira = 0
    direkler = []
    for y in (-980, 980):
        for x in direk_x:
            direkler.append((x, y))
    direkler.append((-1480, 0))
    direkler.append((1480, -460))
    direkler.append((1480, 460))
    for (x, y) in direkler:
        sira += 1
        m.ekle("KORKULUK_DIREK_" + str(sira), kutu_profil("40x40x2", DH),
               "Korkuluk direği 40x40x2, boy 1100", tur="profil",
               yer=Pos(x, y, ZD))

    r = 0
    # ön ve arka kenar (x yönünde küpeşte)
    for y in (-980, 980):
        for i in range(len(direk_x) - 1):
            x1 = direk_x[i]
            x2 = direk_x[i + 1]
            L = x2 - x1 - 40
            for kot, ad in ((DH - 20, "UST"), (DH // 2, "ORTA")):
                r += 1
                m.ekle("KUPESTE_" + ad + "_" + str(r),
                       kutu_profil("40x40x2", L, eksen="x"),
                       "Küpeşte 40x40x2, boy " + str(L), tur="profil",
                       yer=Pos((x1 + x2) / 2, y, ZD + kot))
    # sol kenar (y yönünde)
    for i in range(len(sol_sag_y) - 1):
        y1 = sol_sag_y[i]
        y2 = sol_sag_y[i + 1]
        L = y2 - y1 - 40
        for kot, ad in ((DH - 20, "UST"), (DH // 2, "ORTA")):
            r += 1
            m.ekle("KUPESTE_" + ad + "_" + str(r),
                   kutu_profil("40x40x2", L, eksen="y"),
                   "Küpeşte 40x40x2, boy " + str(L), tur="profil",
                   yer=Pos(-1480, (y1 + y2) / 2, ZD + kot))
    # sağ kenar (merdiven girişi açık bırakılır)
    for (y1, y2) in ((-980, -460), (460, 980)):
        L = y2 - y1 - 40
        for kot, ad in ((DH - 20, "UST"), (DH // 2, "ORTA")):
            r += 1
            m.ekle("KUPESTE_" + ad + "_" + str(r),
                   kutu_profil("40x40x2", L, eksen="y"),
                   "Küpeşte 40x40x2, boy " + str(L), tur="profil",
                   yer=Pos(1480, (y1 + y2) / 2, ZD + kot))

# 45 derece merdiven (+x yönünde iner)
s = 0.5 ** 0.5
h = 160
zc = 2455
Px = 1500 + h / 2 * s
Pz = zc + h / 2 * s
C = Px + Pz
Pxb = C - h / 2 * s
Pzb = h / 2 * s
Lk = (Pxb - Px) * 2 ** 0.5
cx = (Px + Pxb) / 2
cz = (Pz + Pzb) / 2

with m.grup("Merdiven"):
    m.ekle("MERDIVEN_KIRIS_1", kutu(Lk, 8, h),
           "Merdiven yan sacı 8x160, 45 derece", tur="sac",
           yer=Pos(cx, -400, cz) * Rot(0, 45, 0))
    m.ekle("MERDIVEN_KIRIS_2", kutu(Lk, 8, h),
           "Merdiven yan sacı 8x160, 45 derece", tur="sac",
           yer=Pos(cx, 400, cz) * Rot(0, 45, 0))
    m.ekle("BASAMAK_0", plaka(168, 792, 5),
           "Merdiven sahanlık sacı 168x792x5", tur="sac",
           yer=Pos(1584, 0, 2497.5))
    rise = 2500 / 12
    for i in range(1, 12):
        ztop = 2500 - i * rise
        xc = C - ztop
        m.ekle("BASAMAK_" + str(i), plaka(200, 792, 5),
               "Baklavalı basamak sacı 200x792x5", tur="sac",
               yer=Pos(xc, 0, ztop - 2.5))
