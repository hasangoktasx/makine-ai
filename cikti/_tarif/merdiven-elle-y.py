ay = m.kose_ayaklari("AYAK", "100x100x4", 3000, 2000, 2000)
d = m.doseme("DOSEME", ay, 2500, alan_yuku=300)
kenar = min(d["kusaklar"], key=lambda p: zarf(p.sekil)[1])
m.merdiven("MERDIVEN", kenar, 2500, yon="-y")
