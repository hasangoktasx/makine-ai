"""Teknik resim seti (A3, çok sayfalı PDF): genel montaj, parça listeli izometrik, kesit ve detay, imal parça
resimleri. Ayrıca görünüşlerin 1:1 DXF'i ve sac parçaların lazer DXF'i.

Görünüşler modelin kendisinden üretilir (cekirdek/gorunus.py): gerçek geometri, gizli çizgiler ayıklanmış, dönel
parçalarda eksen çizgisi. Ölçek ISO 5455 dizisinden, sayfaya sığan en büyük ölçek olarak seçilir; uzun makinede
ön ve üst görünüş kırılarak çizilir. Paket hiçbir şey vermese de set çıkar; verdiği bilgiler (istasyonlar, kot,
özellikler, kesit düzlemi) varsa kullanılır:

  resim_bilgisi(istek, s, h) -> dict(urun, istasyonlar, kot, boy, faydali_genislik, ozellikler)   hepsi isteğe bağlı
  kesitler(istek, s, h)      -> [dict(nokta=(x,y,z), normal=(nx,ny,nz), ust=(0,0,1), baslik="...")]  isteğe bağlı
"""
import datetime
import math
import re
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image, ImageDraw

from . import gorunus as GV
from .sayfa import COK_INCE, EN_KALIN, INCE, KALIN, ORTA, Sayfa, pdf_yaz, sigdir, yazi_eni

YON = {
    "on": ((0, -1, 0), (0, 0, 1)),
    "ust": ((0, 0, 1), (0, 1, 0)),
    "yan": ((-1, 0, 0), (0, 0, 1)),
    "izo": ((-1.0, -1.3, 0.75), (0, 0, 1)),
}
OLCEKLER = (1, 2, 5, 10, 20, 50, 100, 200)
A3 = (420.0, 297.0)
SOL, UST, SAG, ALT = 20.0, 10.0, 410.0, 287.0       # çizim alanı (sol kenar dosyalama payı)
ANTET_Y = 245.0                                      # antet ve özellik şeridinin üst kenarı
GRI = (85, 85, 85)
UYARI = "Otomatik üretilmiştir. İmalattan önce bir makine mühendisi tarafından kontrol edilmelidir."


def malzeme_bul(tanim, tur=None, nesne=None):
    """Parçanın malzemesi: parçada yazılıysa o; yoksa tanımdaki kalite adı; o da yoksa imal parçada S235JR."""
    m = getattr(nesne, "malzeme", None) if nesne is not None else None
    if m:
        return str(m)
    t = str(tanim)
    bul = re.search(r"AISI\s*\d{3}L?|EN\s*AW[- ]?\d{4}|S\d{3}J[R02]\w*|1\.\d{4}", t)
    if bul:
        return bul.group(0)
    k = t.lower()
    if "paslanmaz" in k:
        return "Paslanmaz çelik"
    if "alüminyum" in k:
        return "Alüminyum"
    return "S235JR" if tur in ("profil", "sac") else ""


def _sayi(x):
    """Ölçü yazısı: tam sayıysa ondalıksız, değilse bir ondalık."""
    return f"{x:.0f}" if abs(x - round(x)) < 0.05 else f"{x:.1f}".replace(".", ",")


class Yer:
    """Bir görünüşün kâğıttaki yeri. Kırık görünüşte aynı görünüşün birkaç u aralığı yan yana basılır."""

    def __init__(self, G, S, px, py, v0=None, v1=None, kutu=None):
        self.G, self.S, self.px, self.py = G, S, px, py
        self.kutu = tuple(kutu) if kutu is not None else tuple(G.kutu)
        self.v0 = self.kutu[1] if v0 is None else v0
        self.v1 = self.kutu[3] if v1 is None else v1
        self.dilim = [(self.kutu[0], self.kutu[2], px, G)]      # (ua, ub, kâğıttaki x, o dilimin görünüşü)
        self.daire = None                                       # (u, v, r) detay görünüşünde daireye kırpma

    def kir(self, parca_boyu, bosluk=7.0, uret=None):
        """Görünüşü iki uçtan parca_boyu kadar gösterir. uret((ua, ub)) verilirse her dilim ayrı üretilir
        (uzun parçanın tamamını taramamak için); verilmezse tek görünüş kırpılır."""
        u0, u1 = self.kutu[0], self.kutu[2]
        a, b = (u0, u0 + parca_boyu), (u1 - parca_boyu, u1)
        self.dilim = [(a[0], a[1], self.px, uret(a) if uret else self.G),
                      (b[0], b[1], self.px + parca_boyu / self.S + bosluk, uret(b) if uret else self.G)]

    @property
    def en(self):
        ua, ub, x, _ = self.dilim[-1]
        return x + (ub - ua) / self.S - self.px

    @property
    def yuk(self):
        return (self.v1 - self.v0) / self.S

    def x(self, u):
        for k, (ua, ub, x, _) in enumerate(self.dilim):
            if u <= ub or k == len(self.dilim) - 1:
                if u < ua and k > 0:
                    a0, b0, x0, _ = self.dilim[k - 1]
                    xe = x0 + (b0 - a0) / self.S
                    return xe + (u - b0) / (ua - b0) * (x - xe)
                return x + (u - ua) / self.S
        return self.px

    def y(self, v):
        return self.py + (self.v1 - v) / self.S

    def gorunur(self, u):
        return any(ua - 1e-6 <= u <= ub + 1e-6 for ua, ub, _, _ in self.dilim)

    def nokta(self, p):
        """Dünya noktası -> kâğıt."""
        u, v = self.dilim[0][3].nokta(p)
        return self.x(u), self.y(v)


def _kirp_u(p, ua, ub):
    """Çoklu çizgiyi u aralığına kırpar; parçalar listesi."""
    cikti, simdiki = [], []
    for i in range(len(p) - 1):
        a, b = p[i], p[i + 1]
        if (a[0] < ua and b[0] < ua) or (a[0] > ub and b[0] > ub):
            if simdiki:
                cikti.append(simdiki)
                simdiki = []
            continue
        t0, t1 = 0.0, 1.0
        d = b[0] - a[0]
        if abs(d) > 1e-12:
            ta, tb = (ua - a[0]) / d, (ub - a[0]) / d
            t0, t1 = max(t0, min(ta, tb)), min(t1, max(ta, tb))
        q0, q1 = a + t0 * (b - a), a + t1 * (b - a)
        if simdiki and t0 <= 1e-9:
            simdiki.append(q1)
        else:
            if simdiki:
                cikti.append(simdiki)
            simdiki = [q0, q1]
        if t1 < 1 - 1e-9:
            cikti.append(simdiki)
            simdiki = []
    if simdiki:
        cikti.append(simdiki)
    return cikti


def _kirp_daire(p, cu, cv, r):
    cikti, simdiki = [], []
    for i in range(len(p) - 1):
        a, b = p[i] - (cu, cv), p[i + 1] - (cu, cv)
        d = b - a
        A = float(d @ d)
        if A < 1e-18:
            continue
        B, C = 2 * float(a @ d), float(a @ a) - r * r
        disk = B * B - 4 * A * C
        if disk <= 0:
            if simdiki:
                cikti.append(simdiki)
                simdiki = []
            continue
        k = math.sqrt(disk)
        t0, t1 = max(0.0, (-B - k) / (2 * A)), min(1.0, (-B + k) / (2 * A))
        if t0 >= t1:
            if simdiki:
                cikti.append(simdiki)
                simdiki = []
            continue
        q0, q1 = a + t0 * d + (cu, cv), a + t1 * d + (cu, cv)
        if simdiki and t0 <= 1e-9:
            simdiki.append(q1)
        else:
            if simdiki:
                cikti.append(simdiki)
            simdiki = [q0, q1]
        if t1 < 1 - 1e-9:
            cikti.append(simdiki)
            simdiki = []
    if simdiki:
        cikti.append(simdiki)
    return cikti


def _kirp_cokgen(h, sinir):
    """Çokgeni dışbükey bir sınır çokgenine (saat yönünün tersine) kırpar (Sutherland–Hodgman)."""
    cikti = [tuple(p) for p in h]
    n = len(sinir)
    for i in range(n):
        a, b = sinir[i], sinir[(i + 1) % n]
        girdi, cikti = cikti, []
        if not girdi:
            break
        dx, dy = b[0] - a[0], b[1] - a[1]

        def yan(p):
            return dx * (p[1] - a[1]) - dy * (p[0] - a[0])
        for j in range(len(girdi)):
            p, q = girdi[j], girdi[(j + 1) % len(girdi)]
            sp, sq = yan(p), yan(q)
            if sp >= 0 and sq >= 0:
                cikti.append(q)
            elif (sp >= 0) != (sq >= 0):
                t = sp / (sp - sq)
                cikti.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
                if sq >= 0:
                    cikti.append(q)
    return cikti


BICIM = {"t": (COK_INCE, False), "e": (COK_INCE, "eksen"), "h": (INCE, True), "g": (KALIN, False), "k": (EN_KALIN, False)}


def bas(sf, yer, kalin=KALIN, kategoriler="tehgk"):
    """Görünüşü kâğıda basar."""
    S = yer.S
    for ua, ub, x, G in yer.dilim:
        tam = ua <= G.kutu[0] + 1e-6 and ub >= G.kutu[2] - 1e-6 and yer.daire is None

        def donustur(q):
            return [(x + (u - ua) / S, yer.py + (yer.v1 - v) / S) for u, v in q]

        for _, halkalar in G.dolgu:
            if tam:
                sf.dolgu([donustur(h) for h in halkalar])
                continue
            if yer.daire is not None:
                cu, cv, r = yer.daire
                sinir = [(cu + r * math.cos(2 * math.pi * k / 64), cv + r * math.sin(2 * math.pi * k / 64)) for k in range(64)]
            else:
                sinir = [(ua, yer.v0), (ub, yer.v0), (ub, yer.v1), (ua, yer.v1)]
            kirpik = [q for q in (_kirp_cokgen(h, sinir) for h in halkalar) if len(q) >= 3]
            if kirpik:
                sf.dolgu([donustur(h) for h in kirpik])
        for kat in kategoriler:
            kal, kesik = BICIM[kat]
            if kat == "g":
                kal = kalin
            for _, p in G.cizgi[kat]:
                if tam:
                    sf.cizgi(donustur(p), kal, kesik)
                    continue
                parcalar = [p]
                if yer.daire is not None:
                    parcalar = [np.array(q) for q in _kirp_daire(p, *yer.daire)]
                else:
                    parcalar = [np.array(q) for q in _kirp_u(p, ua, ub)]
                for q in parcalar:
                    if len(q) >= 2:
                        sf.cizgi(donustur(q), kal, kesik)
    # kırık çizgileri
    for k in range(len(yer.dilim) - 1):
        ua, ub, x, _ = yer.dilim[k]
        xe = x + (ub - ua) / S
        xb = yer.dilim[k + 1][2]
        for xx in (xe, xb):
            y0, y1 = yer.py - 2.5, yer.py + yer.yuk + 2.5
            ym = (y0 + y1) / 2
            sf.cizgi([(xx, y0), (xx, ym - 1.6), (xx - 1.2, ym - 0.8), (xx + 1.2, ym + 0.8), (xx, ym + 1.6), (xx, y1)], INCE)


def _cerceve(sf):
    sf.kutu(SOL, UST, SAG - SOL, ALT - UST, 0.7)
    for x, y, dx, dy in ((A3[0] / 2, UST, 0, -5), (A3[0] / 2, ALT, 0, 5), (SOL, A3[1] / 2, -5, 0), (SAG, A3[1] / 2, 5, 0)):
        sf.cizgi([(x, y), (x + dx, y + dy)], 0.5)       # ortalama işaretleri (ISO 5457)


def _izdusum_simgesi(sf, x, y):
    """Birinci açı (ISO-E) izdüşüm simgesi; (x, y) simgenin sol-orta noktası."""
    a, b, w = 1.4, 2.6, 6.0
    sf.cizgi([(x, y - a), (x + w, y - b), (x + w, y + b), (x, y + a), (x, y - a)], ORTA)
    sf.cizgi([(x - 1.2, y), (x + w + 1.2, y)], COK_INCE, "eksen")
    cx = x + w + 5.5
    sf.daire(cx, y, a, ORTA)
    sf.daire(cx, y, b, ORTA)
    sf.cizgi([(cx - b - 1.2, y), (cx + b + 1.2, y)], COK_INCE, "eksen")
    sf.cizgi([(cx, y - b - 1.2), (cx, y + b + 1.2)], COK_INCE, "eksen")


def antet(sf, c, baslik, sayfa, olcek, malzeme="—", agirlik=None):
    """ISO 7200 düzeninde antet; sağ alt köşe."""
    ax, ay, aw = 230.0, ANTET_Y, 180.0
    r = [0.0, 14.0, 24.0, 33.0, 42.0]
    sf.kutu(ax, ay, aw, r[-1], 0.5)
    for y in r[1:-1]:
        sf.cizgi([(ax, ay + y), (ax + aw, ay + y)], ORTA)

    def hucre(x0, x1, satir, etiket, deger, boyut=2.7, kalin=False):
        if x0 > 0:
            sf.cizgi([(ax + x0, ay + r[satir]), (ax + x0, ay + r[satir + 1])], ORTA)
        sf.yazi(ax + x0 + 1.2, ay + r[satir] + 2.7, etiket, 1.7, renk=GRI)
        if deger:
            sf.yazi(ax + x0 + 1.2, ay + r[satir + 1] - 2.0, sigdir(deger, boyut, x1 - x0 - 2.4, kalin), boyut, kalin=kalin)

    hucre(0, 46, 0, "Firma", "")
    hucre(46, 132, 0, "Başlık", "")
    sf.yazi(ax + 47.2, ay + 7.6, sigdir(c.urun, 3.5, 83, True), 3.5, kalin=True)
    sf.yazi(ax + 47.2, ay + 12.2, sigdir(baslik, 2.6, 83), 2.6)
    hucre(132, 180, 0, "Resim no", "")
    sf.yazi(ax + 133.2, ay + 9.6, sigdir(f"{c.ad}-{sayfa:03d}", 3.3, 45.5, True), 3.3, kalin=True)
    hucre(0, 34, 1, "Çizen", "Tasarım motoru", 2.4)
    hucre(34, 62, 1, "Kontrol", "", 2.4)
    hucre(62, 90, 1, "Onay", "", 2.4)
    hucre(90, 116, 1, "Tarih", c.tarih, 2.6)
    hucre(116, 138, 1, "Ölçek", olcek, 2.8, True)
    hucre(138, 156, 1, "Kâğıt", "A3", 2.6)
    hucre(156, 180, 1, "Sayfa", f"{sayfa} / {c.sayfa_sayisi}", 2.8, True)
    hucre(0, 46, 2, "Genel tolerans", "ISO 2768-m", 2.6)
    hucre(46, 104, 2, "Malzeme", malzeme, 2.5)
    hucre(104, 138, 2, "Ağırlık", agirlik or "", 2.6)
    hucre(138, 180, 2, "İzdüşüm", "", 2.4)
    _izdusum_simgesi(sf, ax + 152.0, ay + r[2] + 5.2)
    sf.yazi(ax + 1.2, ay + r[3] + 3.6, UYARI, 2.05)
    sf.yazi(ax + 1.2, ay + r[3] + 7.4, "Ölçüler mm. Belirtilmeyen keskin kenarlar kırılır. Kaynak ve yüzey işlemi imalatçı talimatına göre.",
            1.9, renk=GRI)


class Baglam:
    """Bir çizim setinin ortak verisi."""

    def __init__(self, sonuc, paket, liste, rapor):
        self.sonuc, self.paket, self.liste, self.rapor = sonuc, paket, liste or [], rapor or {}
        self.istek = sonuc.get("istek", {})
        self.parcalar = sonuc["parcalar"]
        self.sahne = GV.Sahne(self.parcalar)
        self.ad = str(self.istek.get("ad", "tasarim"))
        self.tarih = datetime.date.today().strftime("%d.%m.%Y")
        self.sayfa_sayisi = 1
        bilgi = {}
        if hasattr(paket, "resim_bilgisi"):
            try:
                bilgi = paket.resim_bilgisi(self.istek, sonuc.get("secim"), sonuc.get("hesap")) or {}
            except Exception:
                bilgi = {}
        self.bilgi = bilgi
        self.urun = str(bilgi.get("urun") or getattr(paket, "AD", "Makine"))
        z = sonuc.get("zarf")
        self.zarf = np.array([z[:3], z[3:]], dtype=float) if z is not None else self.sahne.zarf()
        self.toplam_kg = self.rapor.get("toplam_kg")
        if self.toplam_kg is None:
            self.toplam_kg = round(sum(e.get("toplam_kg", 0) for e in self.liste), 1)
        # parça -> poz numarası (malzeme listesindeki sıra)
        poz = {}
        for e in self.liste:
            poz[(e.get("tur"), e.get("tanim"), e.get("boy_mm") or "")] = e.get("no")
        self.poz = []
        for p in self.parcalar:
            self.poz.append(poz.get((p.tur, p.tanim, round(p.boy, 1) if p.boy else "")))
        self.kesitler = self._kesitler()
        self.sure = {}

    def kose(self):
        a, b = self.zarf
        return np.array([[x, y, z] for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])])

    def kutu2(self, R):
        """Montajın bu çerçevedeki izdüşüm kutusu (u0, v0, u1, v1)."""
        return self.sahne.izdusum(R)

    def _kesitler(self):
        if hasattr(self.paket, "kesitler"):
            try:
                ks = self.paket.kesitler(self.istek, self.sonuc.get("secim"), self.sonuc.get("hesap"))
                if ks:
                    return [dict(k) for k in ks][:2]
            except Exception:
                pass
        e = GV.ana_eksen(self.sahne)
        if e is None:
            return []
        o, y = e
        if abs(y[2]) > 0.9:                       # düşey eksen (tank, kule): önden bakılan düzlem
            return [dict(nokta=o, normal=(0.0, -1.0, 0.0), ust=(0, 0, 1))]
        n = np.cross(y, (0.0, 0.0, 1.0))
        n = n / np.linalg.norm(n)
        orta = self.zarf.mean(0)
        if float(n @ (o - orta)) < 0:             # makinenin yakın ucundan bakılsın
            n = -n
        return [dict(nokta=o, normal=tuple(n), ust=(0, 0, 1))]


def _olcek_yazi(S):
    return f"1:{S:g}"


# ------------------------------------------------------------------------------------------ sayfa 1: genel montaj
def _genel_montaj(c):
    sf = Sayfa(*A3)
    _cerceve(sf)
    R = {a: GV.cerceve(*YON[a]) for a in YON}
    kf, kt, ks = c.kutu2(R["on"]), c.kutu2(R["ust"]), c.kutu2(R["yan"])
    Lf, Hf = kf[2] - kf[0], kf[3] - kf[1]
    Wt = kt[3] - kt[1]
    Ws = ks[2] - ks[0]
    # kesit izi üst görünüşü yatay kesiyorsa (ön görünüşte görünmüyorsa) uçlarındaki ok ve harfe yer bırakılır
    iz_kay = 0.0
    for k in c.kesitler:
        nn = np.asarray(k["normal"], dtype=float)
        nn = nn / np.linalg.norm(nn)
        if abs(float(R["on"][2] @ nn)) > 0.03 and abs(float(R["ust"][2] @ nn)) <= 0.03:
            n2 = R["ust"][:2] @ nn
            if abs(n2[1]) > abs(n2[0]):
                iz_kay = 15.0
    sol_pay, ara_x, sag_pay, ust_pay, ara_y = 18.0 + iz_kay, 26.0, 12.0, 8.0, 24.0
    secilen = None
    for S in OLCEKLER:
        hf, ht, ws = Hf / S, Wt / S, Ws / S
        yuk = ust_pay + hf + ara_y + ht + 12.0
        wf_bos = (SAG - SOL) - sol_pay - ara_x - ws - sag_pay
        if yuk > ANTET_Y - UST - 6 or wf_bos < 70 or hf > 150:
            continue
        secilen = (S, Lf / S > wf_bos, wf_bos)
        break
    if secilen is None:
        secilen = (OLCEKLER[-1], False, 300.0)
    S, kirik, wf_bos = secilen
    # uzun makine küçük ölçekte de kırılmadan sığıyorsa ve fark bir kademeyse kırma
    t0 = time.time()
    # Üç görünüş birbirinden bağımsızdır; ağır iş numpy içinde geçtiği için iş parçacıkları gerçekten koşut çalışır.
    # CAD çekirdeğine dokunan veri çıkarma önce tek iş parçacığında yapılır.
    for i in range(len(c.parcalar)):
        c.sahne.sec(i, S)
    with ThreadPoolExecutor(max_workers=3) as havuz:
        G = dict(zip(("on", "ust", "yan"), havuz.map(lambda a: GV.gorunus(c.sahne, *YON[a], S), ("on", "ust", "yan"))))
    c.sure["görünüşler"] = round(time.time() - t0, 2)
    px, py = SOL + sol_pay, UST + ust_pay
    on = Yer(G["on"], S, px, py, kf[1], kf[3])
    ust = Yer(G["ust"], S, px, py + Hf / S + ara_y, kt[1], kt[3])
    if kirik:
        parca = (wf_bos - 7.0) / 2 * S
        on.kir(parca)
        ust.kir(parca)
    yan = Yer(G["yan"], S, px + on.en + ara_x, py, ks[1], ks[3])
    for yer in (on, ust, yan):
        bas(sf, yer)
    zemin = c.zarf[0][2]
    sf.cizgi([(on.px - 5, on.y(zemin)), (on.px + on.en + 5, on.y(zemin))], INCE)
    sf.cizgi([(yan.px - 5, yan.y(zemin)), (yan.px + yan.en + 5, yan.y(zemin))], INCE)

    olculer = {"on": [], "ust": [], "yan": []}          # DXF için: (yön, a, b, öteleme, yazı) model biriminde
    b = c.bilgi
    x0m, x1m = kf[0], kf[2]
    ya = on.py + on.yuk
    ist = [x for x in (b.get("istasyonlar") or []) if x0m - 1e-6 <= x <= x1m + 1e-6]
    if ist:
        nok = sorted(set([round(x0m, 3)] + [round(x, 3) for x in ist] + [round(x1m, 3)]))
        for p, q in zip(nok, nok[1:]):
            olculer["on"].append(("y", (p, kf[1]), (q, kf[1]), -8.0 * S, _sayi(q - p)))
        # kırık görünüşte yalnız görünen istasyonlar ölçülenir; kırığı aşan ölçü gerçek değeri taşır
        gor = [p for p in nok if on.gorunur(p)]
        for p, q in zip(gor, gor[1:]):
            xa, xb = on.x(p), on.x(q)
            if xb - xa < 3.0:
                continue
            ara = [x for x in nok if p < x < q]
            metin = _sayi(q - p)
            if ara:
                adimlar = np.diff([p] + ara + [q])
                if float(np.abs(adimlar - adimlar[0]).max()) < 0.05:
                    metin = f"{len(adimlar)} × {_sayi(float(adimlar[0]))} = {_sayi(q - p)}"
            sf.olcu_yatay(xa, xb, ya + 8.0, metin, ya, ya, 2.2)
    sf.olcu_yatay(on.x(x0m), on.x(x1m), ya + (15.5 if ist else 8.5), _sayi(x1m - x0m), ya, ya)
    olculer["on"].append(("y", (x0m, kf[1]), (x1m, kf[1]), -(15.5 if ist else 8.5) * S, _sayi(x1m - x0m)))
    kot = b.get("kot")
    xs = on.px
    if kot and kf[1] + 1 < zemin + kot < kf[3] - 1:
        sf.olcu_dusey(on.y(zemin + kot), on.y(zemin), xs - 7.0, _sayi(kot), xs, xs)
        olculer["on"].append(("d", (kf[0], zemin), (kf[0], zemin + kot), -7.0 * S, _sayi(kot)))
        sf.olcu_dusey(on.y(kf[3]), on.y(kf[1]), xs - 13.5, _sayi(Hf), xs, xs)
        olculer["on"].append(("d", (kf[0], kf[1]), (kf[0], kf[3]), -13.5 * S, _sayi(Hf)))
    else:
        sf.olcu_dusey(on.y(kf[3]), on.y(kf[1]), xs - 7.5, _sayi(Hf), xs, xs)
        olculer["on"].append(("d", (kf[0], kf[1]), (kf[0], kf[3]), -7.5 * S, _sayi(Hf)))
    xr = ust.px + ust.en
    sf.olcu_dusey(ust.y(kt[3]), ust.y(kt[1]), xr + 8.0 + iz_kay, _sayi(Wt), xr, xr)
    olculer["ust"].append(("d", (kt[2], kt[1]), (kt[2], kt[3]), 8.0 * S, _sayi(Wt)))
    fg = b.get("faydali_genislik")
    if fg and fg < Wt - 1:
        sf.olcu_dusey(ust.y(fg / 2), ust.y(-fg / 2), ust.px - 7.0 - iz_kay, _sayi(fg), ust.px, ust.px)
        olculer["ust"].append(("d", (kt[0], -fg / 2), (kt[0], fg / 2), -7.0 * S, _sayi(fg)))

    # kesit düzleminin izi
    for k in c.kesitler:
        for ad, yer in (("on", on), ("ust", ust), ("yan", yan)):
            if _kesit_izi(sf, yer, R[ad], k):
                break

    # izometrik: kalan en büyük boş dikdörtgene
    alt_blok = ust.py + ust.yuk + 12.0
    sag_blok = max(yan.px + yan.en, ust.px + ust.en) + 16.0
    adaylar = [(SOL + 6, alt_blok, SAG - 6, ANTET_Y - 6),
               (sag_blok, UST + 10, SAG - 6, ANTET_Y - 6),
               (max(yan.px - 6, ust.px + ust.en + 18 + iz_kay), yan.py + yan.yuk + 14, SAG - 6, ANTET_Y - 6)]
    ki = c.kutu2(R["izo"])
    oran = (ki[2] - ki[0]) / (ki[3] - ki[1])

    def puan(d):
        w, h = d[2] - d[0], d[3] - d[1]
        if w < 40 or h < 30:
            return 0
        return min(w, h * oran) * min(h, w / oran)
    bolge = max(adaylar, key=puan)
    izo = None
    if puan(bolge) > 0:
        w, h = bolge[2] - bolge[0], bolge[3] - bolge[1] - 6
        Si = max((ki[2] - ki[0]) / w, (ki[3] - ki[1]) / h)
        t0 = time.time()
        Gi = GV.gorunus(c.sahne, *YON["izo"], Si, eksen=False)
        c.sure["izometrik"] = round(time.time() - t0, 2)
        izo = Yer(Gi, Si, bolge[0] + (w - (ki[2] - ki[0]) / Si) / 2, bolge[1] + 6 + (h - (ki[3] - ki[1]) / Si) / 2, ki[1], ki[3])
        bas(sf, izo, kalin=ORTA)
        sf.yazi(izo.px, izo.py - 3.5, "İzometrik görünüş (ölçeksiz)", 2.5, kalin=True)

    # teknik özellikler
    oz = list(b.get("ozellikler") or c.rapor.get("ozet") or [])
    if oz:
        ox, oy, ow = SOL, ANTET_Y, 205.0
        n = min(len(oz), 8)
        sf.kutu(ox, oy, ow, 42.0, 0.5)
        sf.yazi(ox + 1.5, oy + 4.2, "Teknik özellikler", 2.6, kalin=True)
        sf.cizgi([(ox, oy + 5.8), (ox + ow, oy + 5.8)], ORTA)
        adim = 36.0 / max(n, 6)
        for i, (ad, deger) in enumerate(oz[:n]):
            y = oy + 5.8 + adim * (i + 0.72)
            sf.yazi(ox + 1.5, y, sigdir(ad, 2.2, 62), 2.2, renk=GRI)
            sf.yazi(ox + 66, y, sigdir(deger, 2.2, ow - 68), 2.2)
    antet(sf, c, "Genel montaj", 1, _olcek_yazi(S), agirlik=f"{c.toplam_kg:g} kg".replace(".", ","))
    return sf, dict(G=G, S=S, kutu=dict(on=kf, ust=kt, yan=ks), olcu=olculer, izo=izo)


def _kesit_izi(sf, yer, R, k):
    """Kesit düzlemi bu görünüşte kenardan görünüyorsa izini (ince noktalı çizgi, kalın uçlar, bakış okları) çizer."""
    n = np.asarray(k["normal"], dtype=float)
    n = n / np.linalg.norm(n)
    if abs(float(R[2] @ n)) > 0.03:
        return False
    n2 = R[:2] @ n
    n2 = n2 / np.linalg.norm(n2)
    t2 = np.array([-n2[1], n2[0]])
    p = R[:2] @ np.asarray(k["nokta"], dtype=float)
    u0, v0, u1, v1 = yer.kutu[0], yer.v0, yer.kutu[2], yer.v1
    if abs(t2[1]) > abs(t2[0]):                    # izi düşey
        if not yer.gorunur(p[0]):
            return False
        a, b_ = np.array([p[0], v0]), np.array([p[0], v1])
    else:
        a, b_ = np.array([u0, p[1]]), np.array([u1, p[1]])
    A = np.array([yer.x(a[0]), yer.y(a[1])])
    B = np.array([yer.x(b_[0]), yer.y(b_[1])])
    d = (B - A) / np.linalg.norm(B - A)
    A, B = A - 6.0 * d, B + 6.0 * d
    sf.cizgi([tuple(A), tuple(B)], COK_INCE, "eksen")
    bak = -np.array([n2[0], -n2[1]])               # bakış yönü kâğıtta (y aşağı): göz +n tarafında, -n'ye bakar
    for uc, yon in ((A, d), (B, -d)):
        sf.cizgi([tuple(uc), tuple(uc + 5.0 * yon)], EN_KALIN)
        orta = uc + 2.0 * yon
        sf.cizgi([tuple(orta - 7.0 * bak), tuple(orta)], INCE)   # ok gövdesi bakış yönünün gerisinde
        sf.ok(orta[0], orta[1], bak[0], bak[1], 3.0, 1.0)
        ya = orta - 9.5 * bak
        sf.yazi(ya[0], ya[1] + 1.3, k.get("harf", "A"), 3.5, "orta", kalin=True)
    return True


# ------------------------------------------------------------------------- sayfa 2: izometrik, balonlar, parça listesi
def _pencere_sec(c, R, bw, bh):
    """Balonlu izometrik için ölçek ve pencere: farklı kalemlerin çoğunu içine alan en ayrıntılı ölçek.
    Makinenin tamamı zaten yeterince büyük çiziliyorsa pencere yok (None)."""
    ana = [i for i, p in enumerate(c.parcalar) if not p.donanim and c.poz[i] is not None]
    if not ana:
        ana = list(range(len(c.parcalar)))
    kutu = []
    for i in ana:
        a, b = c.sahne.kutu(i)
        q = np.array([[x, y, z] for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])]) @ R.T
        kutu.append((q[:, 0].min(), q[:, 1].min(), q[:, 0].max(), q[:, 1].max()))
    kutu = np.array(kutu)
    merkez = np.column_stack([(kutu[:, 0] + kutu[:, 2]) / 2, (kutu[:, 1] + kutu[:, 3]) / 2])
    kalem = np.array([c.poz[i] if c.poz[i] is not None else -1 for i in ana])
    tum = c.kutu2(R)
    S_tam = next((s for s in OLCEKLER if (tum[2] - tum[0]) / s <= bw and (tum[3] - tum[1]) / s <= bh), OLCEKLER[-1])
    farkli = len(set(kalem.tolist()))
    kisa = np.argsort(np.maximum(kutu[:, 2] - kutu[:, 0], kutu[:, 3] - kutu[:, 1]))[:max(8, len(ana) // 3)]
    for S in OLCEKLER:
        if S * 4 > S_tam * 1.01:
            break
        w, h = bw * S, bh * S
        en_iyi, yer = 0, None
        for m in merkez[kisa]:                         # pencere küçük parçaların (tahrik, yatak) çevresinde aranır
            u0, v0 = m[0] - w / 2, m[1] - h / 2
            gu = np.minimum(kutu[:, 2], u0 + w) - np.maximum(kutu[:, 0], u0)
            gv = np.minimum(kutu[:, 3], v0 + h) - np.maximum(kutu[:, 1], v0)
            ic = (gu > 0.3 * np.minimum(kutu[:, 2] - kutu[:, 0], w)) & (gv > 0.3 * np.minimum(kutu[:, 3] - kutu[:, 1], h))
            n = len(set(kalem[ic].tolist()))
            if n > en_iyi:
                en_iyi, yer = n, (u0, v0)
        if yer is not None and en_iyi >= 0.9 * farkli:
            # pencereyi içine düşen parçaların ortasına oturt (boş köşe kalmasın)
            u0, v0 = yer
            for _ in range(2):
                gu = np.minimum(kutu[:, 2], u0 + w) - np.maximum(kutu[:, 0], u0)
                gv = np.minimum(kutu[:, 3], v0 + h) - np.maximum(kutu[:, 1], v0)
                ic = (gu > 0) & (gv > 0)
                if not ic.any():
                    break
                a0 = np.maximum(kutu[ic, 0], u0).min(), np.maximum(kutu[ic, 1], v0).min()
                a1 = np.minimum(kutu[ic, 2], u0 + w).max(), np.minimum(kutu[ic, 3], v0 + h).max()
                u0, v0 = (a0[0] + a1[0]) / 2 - w / 2, (a0[1] + a1[1]) / 2 - h / 2
            return S, (u0, v0, u0 + w, v0 + h)
    return S_tam, None


def _kesisir(a, b, c, d):
    """ab ve cd doğru parçaları kesişiyor mu."""
    def yon(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return yon(a, b, c) * yon(a, b, d) < 0 and yon(c, d, a) * yon(c, d, b) < 0


def _parca_listesi_sayfasi(c, sayfa_no):
    sf = Sayfa(*A3)
    _cerceve(sf)
    liste = c.liste
    n = len(liste)
    satir = 4.2 if n <= 52 else (3.6 if n <= 62 else 3.2)
    boyut = 2.2 if n <= 52 else 2.0
    azami = int((ANTET_Y - UST - 14) / satir) - 1
    gosterilen = liste[:azami]
    enler = [9, 11, 100, 36, 12, 12]
    satirlar = []
    for e in gosterilen:
        tur = {"profil": "Profil", "sac": "Sac", "satinalma": "Satın alma"}.get(e.get("tur"), str(e.get("tur") or ""))
        malzeme = e.get("malzeme") or malzeme_bul(e.get("tanim", ""), e.get("tur"))
        boy = f", L={_sayi(float(e['boy_mm']))}" if e.get("boy_mm") not in ("", None) else ""
        satirlar.append([e.get("no", ""), e.get("adet", ""), f"{e.get('tanim', '')}{boy}",
                         f"{tur}{' · ' + malzeme if malzeme else ''}",
                         f"{e.get('birim_kg', 0):g}".replace(".", ","), f"{e.get('toplam_kg', 0):g}".replace(".", ",")])
    tx = 230.0
    ty = ANTET_Y - 3.0 - (len(satirlar) + 1) * satir
    sf.yazi(tx, ty - 2.0, "Parça listesi", 2.8, kalin=True)
    sf.tablo(tx, ty, enler, satirlar, ["Poz", "Adet", "Tanım", "Tür · malzeme", "kg", "Top. kg"], satir, boyut,
             ["orta", "orta", "sol", "sol", "sag", "sag"])
    if n > azami:
        sf.yazi(tx, ty - 6.0, f"Liste sığmadı: {n - azami} kalem malzeme_listesi.csv dosyasında.", 2.2, renk=GRI)

    # balonlu izometrik
    R = GV.cerceve(*YON["izo"])
    bx0, by0, bx1, by1 = SOL + 14, UST + 16, 224.0 - 14, ALT - 12
    bw, bh = bx1 - bx0, by1 - by0
    S, pencere = _pencere_sec(c, R, bw, bh)
    t0 = time.time()
    G = GV.gorunus(c.sahne, *YON["izo"], S, pencere=pencere, eksen=False)
    c.sure["balonlu izometrik"] = round(time.time() - t0, 2)
    k = pencere or c.kutu2(R)
    G.kutu = k
    yer = Yer(G, S, bx0 + (bw - (k[2] - k[0]) / S) / 2, by0 + (bh - (k[3] - k[1]) / S) / 2, k[1], k[3])
    bas(sf, yer, kalin=ORTA)
    sf.yazi(SOL + 4, UST + 6, ("İzometrik detay" if pencere else "İzometrik görünüş") + f" (1:{S:g})", 2.8, kalin=True)
    # balonlar
    kalem = {}
    for i, pz in enumerate(c.poz):
        if pz is not None:
            kalem.setdefault(pz, []).append(i)
    capalar = []
    for pz, idx in kalem.items():
        s = G.capa(idx)
        if s is None or s[1] < 1.1:
            continue
        (u, v), _alan, _ = s
        capalar.append((pz, yer.x(u), yer.y(v)))
    if pencere:
        sf.kutu(yer.px, yer.py, yer.en, yer.yuk, INCE)
    capalar.sort(key=lambda a: a[1])
    yari = len(capalar) // 2
    for sag, grup in ((False, capalar[:yari]), (True, capalar[yari:])):
        grup = sorted(grup, key=lambda a: a[2])
        if not grup:
            continue
        bx = (yer.px + yer.en + 8.0) if sag else (yer.px - 8.0)
        bx = min(max(bx, SOL + 6), 224.0 - 6)
        ys = [a[2] for a in grup]
        ara = 8.2
        for _ in range(60):                         # üst üste binmesin: aşağı it, taşarsa yukarı çek
            for i in range(1, len(ys)):
                if ys[i] - ys[i - 1] < ara:
                    ys[i] = ys[i - 1] + ara
            tasma = ys[-1] - (ALT - 8)
            if tasma > 0:
                ys = [y - tasma for y in ys]
            for i in range(len(ys) - 2, -1, -1):
                if ys[i + 1] - ys[i] < ara:
                    ys[i] = ys[i + 1] - ara
            if ys[0] >= UST + 12:
                break
            ys = [y + (UST + 12 - ys[0]) for y in ys]
        # kılavuz çizgileri kesişiyorsa balonları değiş tokuş et
        for _ in range(len(grup) * len(grup)):
            degisti = False
            for i in range(len(grup)):
                for j in range(i + 1, len(grup)):
                    if _kesisir((grup[i][1], grup[i][2]), (bx, ys[i]), (grup[j][1], grup[j][2]), (bx, ys[j])):
                        grup[i], grup[j] = grup[j], grup[i]
                        degisti = True
            if not degisti:
                break
        for (pz, x, y), by in zip(grup, ys):
            sf.balon(x, y, pz, bx, by)
    balonlu = {a[0] for a in capalar}
    eksik = [e.get("no") for e in gosterilen if e.get("no") not in balonlu]
    if eksik:
        sf.yazi(SOL + 4, ALT - 3.5, "Bu görünüşte görünmeyen kalemler balonsuzdur: poz "
                + sigdir(", ".join(str(x) for x in eksik), 2.1, 150), 2.1, renk=GRI)
    antet(sf, c, "Montaj ve parça listesi", sayfa_no, _olcek_yazi(S), agirlik=f"{c.toplam_kg:g} kg".replace(".", ","))
    return sf


# ------------------------------------------------------------------------------ sayfa 3: kesit ve detaylar
def _yogun_yer(G, r, disla=()):
    """Detay için en bilgi verici yer: r yarıçaplı pencereye en çok farklı parçanın kesit sınırı düşen nokta
    (eşitlikte sınır çizgisi en uzun olan). (u, v, puan) döndürür."""
    kaynak = G.cizgi["k"] or G.cizgi["g"]
    if not kaynak:
        return None
    P = np.concatenate([(p[:-1] + p[1:]) / 2 for _, p in kaynak])
    Wt = np.concatenate([np.linalg.norm(p[1:] - p[:-1], axis=1) for _, p in kaynak])
    I = np.concatenate([np.full(len(p) - 1, i) for i, p in kaynak])
    hucre = r / 3.0
    u0, v0 = P[:, 0].min(), P[:, 1].min()
    nx = int((P[:, 0].max() - u0) / hucre) + 1
    ny = int((P[:, 1].max() - v0) / hucre) + 1
    jj = ((P[:, 1] - v0) / hucre).astype(int) + 3
    ii = ((P[:, 0] - u0) / hucre).astype(int) + 3
    pen = 6

    def pencere_toplami(H):
        K = np.pad(np.cumsum(np.cumsum(H, 0), 1), ((1, 0), (1, 0)))
        return K[pen:, pen:] - K[:-pen, pen:] - K[pen:, :-pen] + K[:-pen, :-pen]       # 6x6 pencere toplamı

    H = np.zeros((ny + 6, nx + 6))
    np.add.at(H, (jj, ii), Wt)
    uzunluk = pencere_toplami(H)
    farkli = np.zeros_like(uzunluk)
    for i in np.unique(I):
        m = I == i
        B = np.zeros((ny + 6, nx + 6))
        B[jj[m], ii[m]] = 1.0
        farkli += pencere_toplami(B) > 0
    T = farkli + 0.9 * uzunluk / max(float(uzunluk.max()), 1e-9)
    gj, gi = np.mgrid[0:T.shape[0], 0:T.shape[1]]
    cu = u0 + (gi - 3 + pen / 2) * hucre
    cv = v0 + (gj - 3 + pen / 2) * hucre
    for (du, dv, dr) in disla:
        T[(cu - du) ** 2 + (cv - dv) ** 2 < (1.9 * dr) ** 2] = 0
    j, i = np.unravel_index(int(T.argmax()), T.shape)
    return float(cu[j, i]), float(cv[j, i]), float(T[j, i])


def _kesit_sayfasi(c, sayfa_no):
    if not c.kesitler:
        return None
    sf = Sayfa(*A3)
    _cerceve(sf)
    k = c.kesitler[0]
    k.setdefault("harf", "A")
    n = np.asarray(k["normal"], dtype=float)
    R = GV.cerceve(n, k.get("ust", (0, 0, 1)))
    kk = c.kutu2(R)
    bw, bh = 196.0, ANTET_Y - UST - 26
    S = next((s for s in OLCEKLER if (kk[2] - kk[0]) / s <= bw and (kk[3] - kk[1]) / s <= bh), OLCEKLER[-1])
    t0 = time.time()
    G = GV.gorunus(c.sahne, n, k.get("ust", (0, 0, 1)), S, kesit=k)
    c.sure["kesit"] = round(time.time() - t0, 2)
    if not G.cizgi["g"] and not G.cizgi["k"]:
        return None
    gk = G.kutu
    yer = Yer(G, S, SOL + 14 + (bw - (gk[2] - gk[0]) / S) / 2, UST + 14, gk[1], gk[3])
    bas(sf, yer)
    harf = k["harf"]
    sf.yazi(yer.px + yer.en / 2, yer.py - 6, f"KESİT {harf}-{harf}  (1:{S:g})", 3.2, "orta", kalin=True)
    if k.get("baslik"):
        sf.yazi(yer.px + yer.en / 2, yer.py - 2, k["baslik"], 2.3, "orta", renk=GRI)
    # kesit görünüşünde zarf ölçüleri
    ya = yer.py + yer.yuk
    sf.olcu_yatay(yer.x(gk[0]), yer.x(gk[2]), ya + 8, _sayi(gk[2] - gk[0]), ya, ya)
    sf.olcu_dusey(yer.y(gk[3]), yer.y(gk[1]), yer.px - 8, _sayi(gk[3] - gk[1]), yer.px, yer.px)

    # detaylar: kesitin en yoğun yerleri, daha büyük ölçekte
    Sd = max([s for s in OLCEKLER if s <= S / 4] or [1])
    if Sd >= S:
        Sd = max(1, S // 2) if S > 1 else 1
    detaylar = []
    if Sd < S:
        alanlar = [(232.0, UST + 14, SAG - 8, ANTET_Y - 8)]            # sağ sütun
        alt_bos = ANTET_Y - 8 - (ya + 18)
        if alt_bos > 62:
            alanlar.append((SOL + 8, ya + 18, 224.0, ANTET_Y - 8))
        disla = []
        for di, (ax0, ay0, ax1, ay1) in enumerate(alanlar):
            rk = min(ax1 - ax0, ay1 - ay0 - 8) / 2 - 2        # kâğıtta detay dairesinin yarıçapı
            if rk < 22:
                continue
            rm = rk * Sd
            yogun = _yogun_yer(G, rm, disla)
            if yogun is None or (detaylar and yogun[2] < 0.5 * detaylar[0][3]):
                continue
            du, dv, puan = yogun
            du = min(max(du, gk[0] + 0.4 * rm), gk[2] - 0.4 * rm)
            dv = min(max(dv, gk[1] + 0.4 * rm), gk[3] - 0.4 * rm)
            icinde = {i for i, q in G.cizgi["k"] if (((q[:, 0] - du) ** 2 + (q[:, 1] - dv) ** 2) < rm * rm).any()}
            if len(icinde) < 3:
                continue
            disla.append((du, dv, rm))
            dh = chr(ord(harf) + 1 + len(detaylar))
            t0 = time.time()
            Gd = GV.gorunus(c.sahne, n, k.get("ust", (0, 0, 1)), Sd, pencere=(du - rm, dv - rm, du + rm, dv + rm), kesit=k)
            c.sure[f"detay {dh}"] = round(time.time() - t0, 2)
            cx, cy = (ax0 + ax1) / 2, (ay0 + ay1) / 2 + 4
            yd = Yer(Gd, Sd, cx - rk, cy - rk, dv - rm, dv + rm)
            yd.dilim = [(du - rm, du + rm, cx - rk, Gd)]
            yd.daire = (du, dv, rm)
            bas(sf, yd)
            sf.daire(cx, cy, rk, INCE)
            sf.yazi(cx, cy - rk - 3, f"DETAY {dh}  (1:{Sd:g})", 3.0, "orta", kalin=True)
            # ana görünüşte detayın yeri
            px_, py_ = yer.x(du), yer.y(dv)
            sf.daire(px_, py_, rm / S, INCE)
            a = math.radians(40)
            sf.yazi(px_ + (rm / S + 2.2) * math.cos(a), py_ - (rm / S + 2.2) * math.sin(a) + 1, dh, 3.2, "orta", kalin=True)
            detaylar.append((dh, du, dv, puan))
    sf.yazi(SOL + 3, ANTET_Y + 6, "Kesit uzlaşımı", 2.4, kalin=True)
    for i, s in enumerate(("Kesilen parçalar 45° tarama ile gösterilir; komşu parçaların taraması ters yönlüdür.",
                           "Boyuna kesilen dolu miller ve bağlantı elemanları kesilmeden, tam görünüşle çizilir.",
                           "İnce saclar (kâğıtta 0,6 mm'den ince) dolu siyah gösterilir.",
                           "Satın alma parçalarının (redüktör, motor, rulman) iç yapısı gösterim amaçlıdır; üretici ölçüleri esastır.")):
        sf.yazi(SOL + 3, ANTET_Y + 11 + i * 4.2, s, 2.15, renk=GRI)
    olcek = _olcek_yazi(S) + (f" ({', '.join('1:%g' % Sd for _ in detaylar[:1])})" if detaylar else "")
    antet(sf, c, f"Kesit {harf}-{harf} ve detaylar", sayfa_no, olcek, agirlik=f"{c.toplam_kg:g} kg".replace(".", ","))
    return sf


# ------------------------------------------------------------------------------------------------ dosyalar
def onizleme_png(yer_izo, yol, genislik=1800):
    """İzometrik önizleme (teklif ve arayüz için)."""
    if yer_izo is None:
        Image.new("RGB", (genislik, 600), "white").save(yol)
        return
    G = yer_izo.G
    u0, v0, u1, v1 = G.kutu
    pay = 40
    olcek = (genislik - 2 * pay) / max(u1 - u0, 1e-6)
    yukseklik = int((v1 - v0) * olcek + 2 * pay)
    img = Image.new("RGB", (genislik, max(yukseklik, 10)), "white")
    ciz = ImageDraw.Draw(img)
    for _, p in G.cizgi["g"]:
        ciz.line([(pay + (u - u0) * olcek, yukseklik - pay - (v - v0) * olcek) for u, v in p], fill=(20, 30, 45), width=2)
    img.save(yol)


def yaz(sonuc, paket, klasor, rapor=None, liste=None):
    """Çizim setini yazar. Döndürür: dict(dosyalar=[{ad, dosya}], lazer=[...], sayfalar=[{ad, dosya}],
    sure={...}, uyarilar=[...])."""
    from . import dxf_yaz, imalat_resmi, montaj_resmi

    t_bas = time.time()
    klasor.mkdir(parents=True, exist_ok=True)
    c = Baglam(sonuc, paket, liste, rapor)
    imal = imalat_resmi.parcalar(c)
    kesit_var = bool(c.kesitler)
    try:
        kaynakli = montaj_resmi.gruplar(c)
    except Exception:
        kaynakli = []
    c.sayfa_sayisi = 2 + (1 if kesit_var else 0) + imalat_resmi.sayfa_sayisi(imal) + len(kaynakli)
    sayfalar, adlar = [], []
    s1, plan = _genel_montaj(c)
    sayfalar.append(s1)
    adlar.append("Genel montaj")
    uyarilar = []

    def guvenli(ad, uret):
        """Bir sayfa üretilemezse set yine çıkar; sayfanın yerine nedenini yazan boş sayfa konur."""
        try:
            return uret()
        except Exception as hata:
            uyarilar.append(f"{ad}: {type(hata).__name__}: {hata}")
            sf = Sayfa(*A3)
            _cerceve(sf)
            sf.yazi(SOL + 10, UST + 20, f"{ad} sayfası üretilemedi: {type(hata).__name__}: {hata}", 3.0)
            antet(sf, c, ad, len(sayfalar) + 1, "—")
            return sf

    sayfalar.append(guvenli("Montaj ve parça listesi", lambda: _parca_listesi_sayfasi(c, 2)))
    adlar.append("Montaj ve parça listesi")
    if kesit_var:
        t0 = time.time()
        sk = guvenli("Kesit ve detaylar", lambda: _kesit_sayfasi(c, 3))
        c.sure["kesit sayfası"] = round(time.time() - t0, 2)
        if sk is not None:
            sayfalar.append(sk)
            adlar.append("Kesit ve detaylar")
        else:
            c.sayfa_sayisi -= 1
    t0 = time.time()
    for sf, ad in imalat_resmi.sayfalar(c, imal, len(sayfalar) + 1):
        sayfalar.append(sf)
        adlar.append(ad)
    c.sure["imal resimleri"] = round(time.time() - t0, 2)
    t0 = time.time()
    if kaynakli:
        try:
            for sf, ad in montaj_resmi.sayfalar(c, len(sayfalar) + 1):
                sayfalar.append(sf)
                adlar.append(ad)
        except Exception as hata:
            uyarilar.append(f"Kaynaklı grup resimleri: {type(hata).__name__}: {hata}")
    c.sure["kaynaklı grup resimleri"] = round(time.time() - t0, 2)
    t0 = time.time()
    pdf_yaz(sayfalar, klasor / "teknik_resim.pdf", baslik=f"{c.urun} — {c.ad}")
    svgler = []
    for i, sf in enumerate(sayfalar):
        ad = "teknik_resim.svg" if i == 0 else f"teknik_resim_{i + 1}.svg"
        (klasor / ad).write_text(sf.svg(), encoding="utf-8")
        svgler.append(dict(ad=adlar[i], dosya=ad))
    onizleme_png(plan["izo"], klasor / "onizleme.png")
    c.sure["pdf ve svg"] = round(time.time() - t0, 2)
    t0 = time.time()
    dxf_yaz.gorunusler(c, plan, klasor / "gorunusler.dxf")
    lazer = imalat_resmi.lazer_dxf(c, imal, klasor / "lazer")
    c.sure["dxf"] = round(time.time() - t0, 2)
    c.sure["toplam"] = round(time.time() - t_bas, 2)
    dosyalar = [dict(ad=f"Teknik resim seti (PDF, A3, {len(sayfalar)} sayfa)", dosya="teknik_resim.pdf"),
                dict(ad="Görünüşler (DXF, 1:1, katmanlı ve ölçülü)", dosya="gorunusler.dxf")]
    dosyalar += [dict(ad=f"Lazer kesim: {x['tanim']} × {x['adet']}", dosya=x["dosya"]) for x in lazer]
    return dict(dosyalar=dosyalar, lazer=lazer, sayfalar=svgler, sure=c.sure, uyarilar=uyarilar)
