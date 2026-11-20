"""Teknik resim görünüşleri: montajın bir yönden görünen çizgileri, eksen çizgileri, kesit ve tarama.

Sahne parçaları ve çizim verilerini tutar; gorunus() bir bakış yönü, ölçek ve istenirse pencere / kesit düzlemi
için kâğıda basılacak çizgileri üretir. Çizgiler model biriminde (mm), görünüş düzleminde (u sağa, v yukarı).
"""
import math

import numpy as np

from . import gizli
from .govde_veri import Onbellek

KALITE = 0.07          # kâğıtta bir pikselin karşılığı, mm
EN_COK_PIKSEL = 26_000_000


def _birim(v):
    v = np.asarray(v, dtype=float)
    return v / np.linalg.norm(v)


def cerceve(yon, ust):
    """yon: sahneden göze doğru. Satırları (sağ, yukarı, derinlik) olan 3x3 matris."""
    d = -_birim(yon)
    r = _birim(np.cross(d, np.asarray(ust, dtype=float)))
    u = np.cross(r, d)
    return np.array([r, u, d])


class Sahne:
    def __init__(self, parcalar):
        self.parcalar = list(parcalar)
        self.ob = Onbellek()
        self._a, self._s, self._kutu, self._kesit, self._mil, self._izd = {}, {}, {}, {}, {}, {}

    def ayrinti(self, i):
        if i not in self._a:
            self._a[i] = self.ob.al(self.parcalar[i].sekil)
        return self._a[i]

    def sade(self, i):
        p = self.parcalar[i]
        if p.sade is None:
            return self.ayrinti(i)
        if i not in self._s:
            self._s[i] = self.ob.al(p.sade)
        return self._s[i]

    def kutu(self, i):
        """Parçanın dünya eksenlerindeki sınır kutusu (2,3)."""
        if i not in self._kutu:
            g, M = self.ayrinti(i)
            if len(g.V) == 0:
                self._kutu[i] = np.zeros((2, 3))
            else:
                a, b = g.kutu
                k = np.array([[x, y, z] for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])])
                k = k @ M[:3, :3].T + M[:3, 3]
                self._kutu[i] = np.array([k.min(0), k.max(0)])
        return self._kutu[i]

    def izdusum(self, R):
        """Montajın R çerçevesindeki gerçek izdüşüm kutusu (u0, v0, u1, v1): düğümlerden, sınır kutusundan değil."""
        anahtar = tuple(np.round(R, 6).reshape(-1))
        if anahtar not in self._izd:
            alt, ust = np.full(2, np.inf), np.full(2, -np.inf)
            for i in range(len(self.parcalar)):
                g, M = self.ayrinti(i)
                if len(g.V) == 0:
                    continue
                q = g.V @ (R[:2] @ M[:3, :3]).T + R[:2] @ M[:3, 3]
                alt, ust = np.minimum(alt, q.min(0)), np.maximum(ust, q.max(0))
            self._izd[anahtar] = (float(alt[0]), float(alt[1]), float(ust[0]), float(ust[1]))
        return self._izd[anahtar]

    def zarf(self, secim=None):
        k = np.array([self.kutu(i) for i in (secim if secim is not None else range(len(self.parcalar)))])
        return np.array([k[:, 0].min(0), k[:, 1].max(0)])

    def sec(self, i, olcek):
        """Bu ölçekte parçanın hangi biçimi çizilir: ayrıntılı, sade ya da hiç (None)."""
        p = self.parcalar[i]
        g, M = self.ayrinti(i)
        if len(g.V) == 0:
            return None
        boyut = np.sort(g.kutu[1] - g.kutu[0])
        if p.donanim and boyut[2] / olcek < 2.2:
            return None
        if p.sade is not None and g.kenar:
            yogunluk = (g.kenar_toplam / olcek) / max(boyut[2] * boyut[1] / olcek ** 2, 1.0)
            # iç katıların kenarları da sayıldığı için eşik yüksek: kâğıtta görünen çizgi aralığı ~1 mm'nin altına
            # düşecekse (dişler, soğutma kanatları, zincir baklaları) sade biçim çizilir
            if g.kenar_medyan / olcek < 0.6 or yogunluk > 5.5:
                return self.sade(i)
        return g, M

    # --- kesit
    def kesilmez(self, g, ki, nl, pl):
        """Boyuna kesilen dolu mil kesilmez, tam görünüşüyle çizilir (teknik resim uzlaşımı)."""
        anahtar = (g.anahtar, ki)
        if anahtar not in self._mil:
            eks = [e for e in g.eksen if e["kati"] == ki and not e["delik"]]
            bilgi = None
            if eks:
                e = max(eks, key=lambda e: e["r"] * (e["t1"] - e["t0"]))
                dugum = np.unique(g.T[g.TK == ki])
                iz = g.V[dugum] @ e["yon"]
                boy = float(iz.max() - iz.min())
                rmax = max(x["r"] for x in eks if abs(float(np.dot(x["yon"], e["yon"]))) > 0.999
                           and np.linalg.norm(x["p0"] - e["p0"]) < 0.05)
                silindir = math.pi * rmax ** 2 * boy
                if boy > 3.0 * rmax and 0.55 * silindir < g.hacim(ki) < 1.03 * silindir:
                    bilgi = (e["p0"], e["yon"], rmax)
            self._mil[anahtar] = bilgi
        b = self._mil[anahtar]
        if b is None:
            return False
        p0, yon, r = b
        return abs(float(np.dot(nl, yon))) < 0.05 and abs(float(np.dot(nl, p0 - pl))) < 0.2 * r

    def kesit_yuzleri(self, g, ki, nl, pl):
        """Katının düzlemle arakesiti: [dict(halka=[(k,3)...], V, T)] gövdenin kendi eksen takımında."""
        anahtar = (g.anahtar, ki, tuple(np.round(nl, 5) + 0.0), round(float(np.dot(nl, pl)), 3))
        if anahtar not in self._kesit:
            try:
                self._kesit[anahtar] = _arakesit(g.kati[ki] if g.kati else None, nl, pl, g.kutu)
            except Exception:
                self._kesit[anahtar] = []
        return self._kesit[anahtar]


def _arakesit(kati, nl, pl, kutu):
    from OCP.BRep import BRep_Tool
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.BRepTools import BRepTools_WireExplorer
    from OCP.GCPnts import GCPnts_TangentialDeflection
    from OCP.gp import gp_Dir, gp_Pln, gp_Pnt
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED, TopAbs_WIRE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS

    if kati is None:
        return []
    R = float(np.linalg.norm(kutu[1] - kutu[0])) * 1.5 + 10.0
    orta = (kutu[0] + kutu[1]) / 2
    c = orta - np.dot(orta - pl, nl) * nl                 # kutu ortasının düzlemdeki izdüşümü
    duzlem = gp_Pln(gp_Pnt(*c), gp_Dir(*nl))
    yuz = BRepBuilderAPI_MakeFace(duzlem, -R, R, -R, R).Face()
    islem = BRepAlgoAPI_Common(kati, yuz)
    islem.Build()
    if not islem.IsDone():
        return []
    sonuc = islem.Shape()
    BRepMesh_IncrementalMesh(sonuc, 0.1, False, 0.25, True)
    cikti = []
    yk = TopExp_Explorer(sonuc, TopAbs_FACE)
    while yk.More():
        f = TopoDS.Face(yk.Current())
        yk.Next()
        halkalar = []
        wk = TopExp_Explorer(f, TopAbs_WIRE)
        while wk.More():
            tel = TopoDS.Wire(wk.Current())
            wk.Next()
            nokta = []
            ke = BRepTools_WireExplorer(tel, f)
            while ke.More():
                kenar = ke.Current()
                ke.Next()
                egri = BRepAdaptor_Curve(kenar)
                d = GCPnts_TangentialDeflection(egri, 0.1, 0.01)
                p = [[q.X(), q.Y(), q.Z()] for q in (d.Value(i) for i in range(1, d.NbPoints() + 1))]
                if kenar.Orientation() == TopAbs_REVERSED:
                    p.reverse()
                nokta.extend(p if not nokta else p[1:])
            if len(nokta) >= 3:
                halkalar.append(np.array(nokta))
        konum = TopLoc_Location()
        ag = BRep_Tool.Triangulation_s(f, konum)
        if ag is None or not halkalar:
            continue
        tr = konum.Transformation()
        V = np.array([[q.X(), q.Y(), q.Z()] for q in (ag.Node(i).Transformed(tr) for i in range(1, ag.NbNodes() + 1))])
        T = np.array([[x - 1 for x in ag.Triangle(i).Get()] for i in range(1, ag.NbTriangles() + 1)], dtype=np.int64)
        # dış halka en büyük alanlı olandır
        halkalar.sort(key=lambda h: -_alan3(h, nl))
        cikti.append(dict(halka=halkalar, V=V, T=T))
    return cikti


def _alan3(h, n):
    a = np.cross(h, np.roll(h, -1, axis=0)).sum(0)
    return abs(float(np.dot(a, n))) / 2.0


def _alan2(h):
    x, y = h[:, 0], h[:, 1]
    return 0.5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def _kirp_z(P, z0):
    """Üçgenleri z >= z0 yarı uzayına kırpar. P: (n,3,3)."""
    ic = P[:, :, 2] >= z0
    say = ic.sum(1)
    parcalar = [P[say == 3]]
    for k in (1, 2):
        Q = P[say == k]
        if len(Q) == 0:
            continue
        m = ic[say == k]
        # tek kalan köşe başa gelsin: k=1'de içerideki, k=2'de dışarıdaki
        tek = (m if k == 1 else ~m).argmax(1)
        sira = np.array([[0, 1, 2], [1, 2, 0], [2, 0, 1]])[tek]
        Q = np.take_along_axis(Q, sira[:, :, None], 1)
        a, b, c = Q[:, 0], Q[:, 1], Q[:, 2]
        tb = ((z0 - a[:, 2]) / (b[:, 2] - a[:, 2]))[:, None]
        tc = ((z0 - a[:, 2]) / (c[:, 2] - a[:, 2]))[:, None]
        ab, ac = a + tb * (b - a), a + tc * (c - a)
        if k == 1:
            parcalar.append(np.stack([a, ab, ac], 1))
        else:
            parcalar.append(np.stack([ab, b, c], 1))
            parcalar.append(np.stack([ab, c, ac], 1))
    return np.concatenate(parcalar) if parcalar else P[:0]


def _kirp_dogru_z(A, B, z0):
    """Doğru parçalarını z >= z0 yarı uzayına kırpar; (A, B, tutulan dizin)."""
    ia, ib = A[:, 2] >= z0, B[:, 2] >= z0
    tut = ia | ib
    A, B, ia, ib = A[tut].copy(), B[tut].copy(), ia[tut], ib[tut]
    kes = ia != ib
    if kes.any():
        t = ((z0 - A[kes, 2]) / (B[kes, 2] - A[kes, 2]))[:, None]
        orta = A[kes] + t * (B[kes] - A[kes])
        a_dis = kes & ~ia
        b_dis = kes & ~ib
        A[a_dis] = orta[(~ia)[kes]]
        B[b_dis] = orta[(~ib)[kes]]
    return A, B, np.nonzero(tut)[0]


def _tarama(halkalar, aci, aralik):
    """Halkaların (dış + delikler) içini verilen açıda paralel çizgilerle doldurur: (k,4) uçlar."""
    c, s = math.cos(aci), math.sin(aci)
    kenar = []
    for h in halkalar:
        q = np.column_stack([h[:, 0] * c + h[:, 1] * s, -h[:, 0] * s + h[:, 1] * c])
        kenar.append(np.stack([q, np.roll(q, -1, axis=0)], 1))
    E = np.concatenate(kenar)
    y0, y1 = E[:, :, 1].min(), E[:, :, 1].max()
    cikti = []
    k0, k1 = math.ceil(y0 / aralik + 1e-9), math.floor(y1 / aralik - 1e-9)
    ya, yb, xa, xb = E[:, 0, 1], E[:, 1, 1], E[:, 0, 0], E[:, 1, 0]
    for k in range(k0, k1 + 1):
        y = k * aralik + 1e-7
        m = (ya <= y) != (yb <= y)
        if m.sum() < 2:
            continue
        x = np.sort(xa[m] + (y - ya[m]) / (yb[m] - ya[m]) * (xb[m] - xa[m]))
        for i in range(0, len(x) - 1, 2):
            if x[i + 1] - x[i] > 1e-6:
                cikti.append((x[i] * c - y * s, x[i] * s + y * c, x[i + 1] * c - y * s, x[i + 1] * s + y * c))
    return np.array(cikti).reshape(-1, 4)


class Gorunus:
    """cizgi: kategori -> [(parça no, (n,2) dizi)]. Kategoriler: 'g' görünen, 'h' gizli, 'k' kesit sınırı,
    't' tarama, 'e' eksen çizgisi. dolgu: ince kesitlerin dolu çokgenleri. kutu: (u0, v0, u1, v1)."""

    def __init__(self):
        self.cizgi = {"g": [], "h": [], "k": [], "t": [], "e": []}
        self.dolgu = []
        self.kutu = (0.0, 0.0, 1.0, 1.0)
        self.R = np.eye(3)
        self.olcek = 1.0
        self.ib = None
        self.raster = None
        self.kesit_halkalari = []       # [(parça no, [(n,2)...])]
        self.z0 = None
        self._alan = None

    def nokta(self, p):
        """Dünya noktası -> (u, v)."""
        q = self.R @ np.asarray(p, dtype=float)
        return float(q[0]), float(q[1])

    def gorunen_alan(self):
        """Parça no -> görünen piksel sayısı."""
        if self.ib is None:
            return {}
        if self._alan is None:
            v = self.ib[self.ib >= 0]
            say = np.bincount(v) if len(v) else np.zeros(0, dtype=int)
            self._alan = {int(i): int(n) for i, n in enumerate(say) if n}
        return self._alan

    def capa(self, parca_nolari):
        """Verilen parçalardan en çok görüneninin iç noktası (u, v) ve görünen alanı (kâğıt mm²). Yoksa None."""
        if self.ib is None:
            return None
        x0, y0, px = self.raster
        alan = self.gorunen_alan()
        aday = [(alan.get(i, 0), i) for i in parca_nolari]
        if not aday:
            return None
        n, i = max(aday)
        if n < 12:
            return None
        ys, xs = np.nonzero(self.ib == i)
        ya, yb, xa, xb = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        maske = np.zeros((yb - ya + 2, xb - xa + 2), dtype=bool)
        maske[ys - ya + 1, xs - xa + 1] = True
        try:
            from scipy import ndimage
            uzak = ndimage.distance_transform_edt(maske)
            j, k = np.unravel_index(int(uzak.argmax()), uzak.shape)
        except Exception:
            o = np.array([ys.mean(), xs.mean()])
            t = int(((ys - o[0]) ** 2 + (xs - o[1]) ** 2).argmin())
            j, k = ys[t] - ya + 1, xs[t] - xa + 1
        u = x0 + (k - 1 + xa + 0.5) * px
        v = y0 + (j - 1 + ya + 0.5) * px
        return (u, v), n * (px / self.olcek) ** 2, i


def gorunus(sahne, yon, ust, olcek, pencere=None, kesit=None, gizli_ciz=False, secim=None, eksen=True,
            tarama_aralik=None):
    """Bir görünüş üretir.

    yon: sahneden göze doğru vektör. pencere: (u0, v0, u1, v1) görünüş düzleminde kırpma. kesit: dict(nokta,
    normal) verilirse düzlemin göz tarafı atılır (yon = normal olmalıdır) ve kesilen yüzeyler taranır.
    secim: çizilecek parça sıraları (None: hepsi)."""
    G = Gorunus()
    R = cerceve(yon, ust)
    G.R, G.olcek = R, olcek
    secim = list(range(len(sahne.parcalar))) if secim is None else list(secim)
    z0 = None
    if kesit is not None:
        kn, kp = _birim(kesit["normal"]), np.asarray(kesit["nokta"], dtype=float)
        z0 = float((R @ kp)[2])
        G.z0 = z0
    ucgen, ukim = [], []
    sA, sB, sgrup, grup_bilgi = [], [], [], []          # doğru parçaları ve çoklu çizgi numaraları
    eksenler = []
    kes_cizgi, kes_tarama, kes_ucgen = [], [], []
    kutular = []
    tarama_sirasi = 0

    def cizgi_ekle(P, i, kat):
        """P: (k,3) çoklu çizgi."""
        gno = len(grup_bilgi)
        grup_bilgi.append((i, kat))
        sA.append(P[:-1])
        sB.append(P[1:])
        sgrup.append(np.full(len(P) - 1, gno, dtype=np.int64))

    for i in secim:
        s = sahne.sec(i, olcek)
        if s is None:
            continue
        g, M = s
        A = R @ M[:3, :3]
        b = R @ M[:3, 3]
        Vv = g.V @ A.T + b
        kb = np.array([Vv.min(0), Vv.max(0)])
        if pencere is not None and (kb[1, 0] < pencere[0] or kb[0, 0] > pencere[2]
                                    or kb[1, 1] < pencere[1] or kb[0, 1] > pencere[3]):
            continue
        p = sahne.parcalar[i]
        kesilen = np.zeros(max(1, len(g.kati)), dtype=bool)
        if kesit is not None and not p.donanim and kb[0, 2] < z0 < kb[1, 2] and g.kati:
            Mi = np.linalg.inv(M)
            nl = M[:3, :3].T @ kn
            pl = Mi[:3, :3] @ kp + Mi[:3, 3]
            for ki in range(len(g.kati)):
                dugum = g.T[g.TK == ki]
                if len(dugum) == 0:
                    continue
                zk = Vv[np.unique(dugum), 2]
                if not (zk.min() < z0 - 1e-6 and zk.max() > z0 + 1e-6):
                    kesilen[ki] = True          # tümü bir yanda: kırpma yeterli
                    continue
                if sahne.kesilmez(g, ki, nl, pl):
                    continue
                kesilen[ki] = True
                yuzler = sahne.kesit_yuzleri(g, ki, nl, pl)
                tarama_sirasi += 1
                for f in yuzler:
                    Fv = f["V"] @ A.T + b
                    Fv[:, 2] = z0
                    ucgen.append(Fv[f["T"]])
                    ukim.append(np.full(len(f["T"]), i, dtype=np.int32))
                    kes_ucgen.append((tarama_sirasi, Fv[f["T"]]))
                    halka2 = []
                    for h in f["halka"]:
                        hv = h @ A.T + b
                        hv[:, 2] = z0
                        kes_cizgi.append((i, np.vstack([hv, hv[:1]])))
                        halka2.append(hv[:, :2])
                    kes_tarama.append((i, tarama_sirasi, halka2))
        elif kesit is not None and kb[1, 2] <= z0 and not p.donanim:
            continue                              # tümü atılan yanda
        elif kesit is not None and not p.donanim:
            kesilen[:] = True                     # tümü kalan yanda; kırpma bir şey değiştirmez
        elif kesit is not None and p.donanim and kb[1, 2] <= z0:
            continue
        kutular.append(kb)
        # üçgenler: kapalı kabukta göze dönük olmayan yüzler hiçbir şeyi örtmez, ayıklanır
        on = (g.N @ A[2]) < 0
        Tg, TKg = (g.T[on], g.TK[on]) if g.kapali else (g.T, g.TK)
        P3 = Vv[Tg]
        if kesit is not None:
            km = kesilen[TKg]
            P3 = np.concatenate([_kirp_z(P3[km], z0), P3[~km]]) if km.any() else P3
        ucgen.append(P3)
        ukim.append(np.full(len(P3), i, dtype=np.int32))
        # keskin kenarlar
        for k in g.kenar:
            P = k["p"] @ A.T + b
            if kesit is not None and kesilen[k["kati"]]:
                if P[:, 2].min() >= z0:
                    cizgi_ekle(P, i, "g")
                elif P[:, 2].max() > z0:
                    Aa, Bb, _ = _kirp_dogru_z(P[:-1], P[1:], z0)
                    if len(Aa):
                        gno = len(grup_bilgi)
                        grup_bilgi.append((i, "g"))
                        sA.append(Aa)
                        sB.append(Bb)
                        sgrup.append(np.full(len(Aa), gno, dtype=np.int64))
            else:
                cizgi_ekle(P, i, "g")
        # siluet: yumuşak ağ kenarlarından, iki yanındaki üçgenlerin biri göze dönük biri değilse
        if len(g.sil):
            m = on[g.sil[:, 2]] != on[g.sil[:, 3]]
            if m.any():
                Aa, Bb = Vv[g.sil[m, 0]], Vv[g.sil[m, 1]]
                if kesit is not None:
                    km = kesilen[g.TK[g.sil[m, 2]]]
                    if km.any():
                        A1, B1, _ = _kirp_dogru_z(Aa[km], Bb[km], z0)
                        Aa, Bb = np.concatenate([Aa[~km], A1]), np.concatenate([Bb[~km], B1])
                if len(Aa):
                    gno = len(grup_bilgi)
                    grup_bilgi.append((i, "s"))
                    sA.append(Aa)
                    sB.append(Bb)
                    # siluet parçaları birbirinden bağımsızdır: zincirleme kaynak sırasına bakar, bitişik değiller
                    sgrup.append(np.full(len(Aa), gno, dtype=np.int64))
        if eksen:
            for e in g.eksen:
                if e["r"] / olcek < (3.0 if p.donanim else 1.4):
                    continue
                y = A @ e["yon"]
                o = A @ e["p0"] + b
                eksenler.append((i, o, y, e["r"], e["t0"], e["t1"], e["delik"]))

    if not ucgen:
        return G
    U = np.concatenate(ucgen)
    K = np.concatenate(ukim)
    if pencere is not None:
        u0, v0, u1, v1 = pencere
    else:
        kk = np.array(kutular)
        u0, v0 = kk[:, 0, 0].min(), kk[:, 0, 1].min()
        u1, v1 = kk[:, 1, 0].max(), kk[:, 1, 1].max()
    pay = 2.0 * olcek * KALITE
    px = olcek * KALITE
    W = int(math.ceil((u1 - u0 + 2 * pay) / px))
    H = int(math.ceil((v1 - v0 + 2 * pay) / px))
    if W * H > EN_COK_PIKSEL:
        px *= math.sqrt(W * H / EN_COK_PIKSEL)
        W = int(math.ceil((u1 - u0 + 2 * pay) / px))
        H = int(math.ceil((v1 - v0 + 2 * pay) / px))
    x0, y0 = u0 - pay, v0 - pay
    zb, ib = gizli.tampon(U, K, x0, y0, px, W, H)
    G.ib, G.raster = ib, (x0, y0, px)
    G.kutu = (u0, v0, u1, v1)
    sin = gizli.Sinama(zb, x0, y0, px, eps=max(0.15, 0.6 * px))

    if sA:
        Aa, Bb, gr = np.concatenate(sA), np.concatenate(sB), np.concatenate(sgrup)
        # siluet gruplarında parçalar ardışık değildir; zincirleme uç eşitliğine de baktığı için sorun olmaz
        if gizli_ciz:
            (Pg, kg), (Ph, kh) = sin.ayir(Aa, Bb, gizli=True)
            for gno, pts in gizli.zincirle(Ph, kh, gr):
                G.cizgi["h"].append((grup_bilgi[gno][0], pts))
        else:
            Pg, kg = sin.ayir(Aa, Bb)
        en_kisa = (0.12 * olcek) ** 2               # kâğıtta 0,12 mm'den kısa tek parça: görünmeyen kırıntı
        for gno, pts in gizli.zincirle(Pg, kg, gr):
            if len(pts) == 2 and (pts[1, 0] - pts[0, 0]) ** 2 + (pts[1, 1] - pts[0, 1]) ** 2 < en_kisa:
                continue
            G.cizgi["g"].append((grup_bilgi[gno][0], pts))

    # kesit sınırları ve tarama
    if kes_cizgi:
        gA, gB, gg, bilgi = [], [], [], []
        for i, hv in kes_cizgi:
            bilgi.append(i)
            gA.append(hv[:-1])
            gB.append(hv[1:])
            gg.append(np.full(len(hv) - 1, len(bilgi) - 1, dtype=np.int64))
        gg = np.concatenate(gg)
        Pk, kk2 = sin.ayir(np.concatenate(gA), np.concatenate(gB))
        for gno, pts in gizli.zincirle(Pk, kk2, gg):
            G.cizgi["k"].append((bilgi[gno], pts))
        # Üst üste binen katılarda (ör. dişli çark ile içinden geçen mil) her nokta tek katıya verilir: kesit
        # alanı küçük olan kazanır. Böylece taramalar birbirinin üstüne binmez.
        alanlar = {}
        for i, sira, halkalar in kes_tarama:
            alanlar[sira] = alanlar.get(sira, 0.0) + abs(_alan2(halkalar[0])) - sum(abs(_alan2(h)) for h in halkalar[1:])
        if kes_ucgen:
            Us = np.concatenate([np.concatenate([t[:, :, :2], np.full((len(t), 3, 1), alanlar.get(sira, 0.0))], axis=2)
                                 for sira, t in kes_ucgen])
            Ks = np.concatenate([np.full(len(t), sira, dtype=np.int32) for sira, t in kes_ucgen])
            _, sahip = gizli.tampon(Us, Ks, x0, y0, px, W, H)
        else:
            sahip = None
        tA, tB, tk, ts = [], [], [], []
        for i, sira, halkalar in kes_tarama:
            G.kesit_halkalari.append((i, halkalar))
            alan = abs(_alan2(halkalar[0])) - sum(abs(_alan2(h)) for h in halkalar[1:])
            cevre = sum(np.linalg.norm(np.diff(np.vstack([h, h[:1]]), axis=0), axis=1).sum() for h in halkalar)
            if alan <= 0 or cevre <= 0:
                continue
            kalinlik = 2.0 * alan / cevre
            if kalinlik / olcek < 0.55:
                G.dolgu.append((i, halkalar))
                continue
            ar = tarama_aralik or min(2.6, max(0.9, math.sqrt(alan) / olcek / 5.0))
            ar *= (1.0, 1.0, 0.72, 0.72)[sira % 4]
            T4 = _tarama(halkalar, math.radians(45 if sira % 2 == 0 else 135), ar * olcek)
            if len(T4):
                tA.append(np.column_stack([T4[:, 0], T4[:, 1], np.full(len(T4), z0)]))
                tB.append(np.column_stack([T4[:, 2], T4[:, 3], np.full(len(T4), z0)]))
                tk.append(np.full(len(T4), i, dtype=np.int64))
                ts.append(np.full(len(T4), sira, dtype=np.int32))
        if tA:
            tA, tB, tk, ts = np.concatenate(tA), np.concatenate(tB), np.concatenate(tk), np.concatenate(ts)
            Pt, kt = sin.ayir(tA, tB, sahip=sahip, kimlik=ts)
            for j in range(len(Pt)):
                G.cizgi["t"].append((int(tk[kt[j]]), Pt[j].reshape(2, 2)))

    # eksen çizgileri ve merkez işaretleri
    if eksen and eksenler:
        _eksen_ciz(G, eksenler, sin, olcek, z0)
    return G


def _eksen_ciz(G, eksenler, sin, olcek, z0):
    cizgi, isaret = {}, {}
    tasma = 2.5 * olcek
    for i, o, y, r, t0, t1, delik in eksenler:
        if abs(y[2]) > 0.995:                         # eksen bakış yönünde: merkez işareti
            zy = min(o[2] + y[2] * t0, o[2] + y[2] * t1)
            if z0 is not None:
                zy = max(zy, z0)
            acilar = np.linspace(0, 2 * math.pi, 12, endpoint=False)
            A = np.column_stack([o[0] + r * np.cos(acilar), o[1] + r * np.sin(acilar), np.full(12, zy)])
            P, _ = sin.ayir(A, A + np.array([1e-6, 0, 0]))
            if len(P) < 4:
                continue
            k = (round(o[0], 1), round(o[1], 1))
            if k not in isaret or isaret[k][2] < r:
                isaret[k] = (o[0], o[1], r, i)
        elif abs(y[2]) < 0.02:                        # eksen görünüş düzleminde: eksen çizgisi
            y2 = y[:2] / np.linalg.norm(y[:2])
            if y2[0] < -1e-9 or (abs(y2[0]) < 1e-9 and y2[1] < 0):
                y2, t0, t1 = -y2, -t1, -t0
                a0 = o[:2] - (o[:2] @ y2) * y2
                kay = float(o[:2] @ y2)
            else:
                a0 = o[:2] - (o[:2] @ y2) * y2
                kay = float(o[:2] @ y2)
            # görünürlük: en yakın ana doğrultu boyunca örnekle
            n = max(3, int((t1 - t0) / (3 * sin.px)))
            ts = np.linspace(t0, t1, min(n, 200))
            bas3 = np.array([o[0], o[1], o[2]])
            yon3 = y if y[:2] @ y2 > 0 else -y
            A = bas3[None, :] + ts[:, None] * yon3[None, :]
            A[:, 2] -= r
            if z0 is not None:
                A[:, 2] = np.maximum(A[:, 2], z0)
            P, _ = sin.ayir(A, A + np.array([1e-6, 0, 0]))
            if len(P) < 0.25 * len(ts):
                continue
            k = (round(float(y2[0]), 4), round(float(y2[1]), 4), round(float(a0[0]), 1), round(float(a0[1]), 1))
            cizgi.setdefault(k, [y2, a0, i, []])[3].append((kay + t0, kay + t1))
    for y2, a0, i, araliklar in cizgi.values():
        araliklar.sort()
        birlesik = [list(araliklar[0])]
        for s0, s1 in araliklar[1:]:
            if s0 <= birlesik[-1][1] + 2 * tasma:
                birlesik[-1][1] = max(birlesik[-1][1], s1)
            else:
                birlesik.append([s0, s1])
        for s0, s1 in birlesik:
            G.cizgi["e"].append((i, np.array([a0 + (s0 - tasma) * y2, a0 + (s1 + tasma) * y2])))
    for x, y, r, i in isaret.values():
        b = r + tasma
        G.cizgi["e"].append((i, np.array([[x - b, y], [x + b, y]])))
        G.cizgi["e"].append((i, np.array([[x, y - b], [x, y + b]])))


def ana_eksen(sahne):
    """Montajın en ağırlıklı dönel ekseni: (nokta, yön). Kesit düzlemi bundan seçilir. Bulunamazsa None.

    Yalnız dış silindirler sayılır (mil, rulo, tank gövdesi); delikler ve bağlantı elemanları sayılmaz. Makineye
    göre çok küçük bir eksen (tek bir pim) kesit için anlamlı değildir, o durumda None döner."""
    agirlik = {}
    z = sahne.zarf()
    orta = float(np.sort(z[1] - z[0])[1])          # makinenin ortanca boyutu (uzun hatlarda boy yanıltır)
    for i, p in enumerate(sahne.parcalar):
        if p.donanim:
            continue
        g, M = sahne.ayrinti(i)
        for e in g.eksen:
            if e["delik"] or e["r"] < 0.01 * orta:
                continue
            y = M[:3, :3] @ e["yon"]
            o = M[:3, :3] @ e["p0"] + M[:3, 3]
            j = int(np.argmax(np.abs(y) > 1e-6))
            if y[j] < 0:
                y = -y
            o = o - (o @ y) * y
            k = (tuple(np.round(y, 3) + 0.0), tuple(np.round(o, 0) + 0.0))
            a = agirlik.setdefault(k, [0.0, y, o])
            a[0] += e["r"] * (e["t1"] - e["t0"])
    if not agirlik:
        return None
    w, y, o = max(agirlik.values(), key=lambda a: a[0])
    if w < 0.01 * orta ** 2:
        return None
    return o, y
