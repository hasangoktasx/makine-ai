"""Bir gövdenin çizim verisi: üçgen ağ, keskin kenarlar, yumuşak (siluet adayı) kenarlar, dönel eksenler.

Teknik resim görünüşleri bu veriden üretilir (cekirdek/gorunus.py). Aynı gövdenin taşınmış kopyaları (50 rulo,
50 zincir halkası) aynı veriyi paylaşır: veri gövdenin kendi eksen takımında bir kez çıkarılır, her kopya yalnız
kendi konumuyla çarpılır.
"""
import math

import numpy as np
from OCP.BRep import BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface
from OCP.BRepGProp import BRepGProp, BRepGProp_Face
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.collections import IndexedDataMap_TopoDS_Shape_List_TopoDS_Shape_TopTools_ShapeMapHasher
from OCP.GCPnts import GCPnts_TangentialDeflection
from OCP.GeomAbs import GeomAbs_Circle, GeomAbs_Cone, GeomAbs_Cylinder, GeomAbs_Line
from OCP.GeomAPI import GeomAPI_ProjectPointOnSurf
from OCP.gp import gp_Pnt, gp_Vec
from OCP.GProp import GProp_GProps
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_REVERSED, TopAbs_SOLID
from OCP.TopExp import TopExp, TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS

TEGET_COS = math.cos(math.radians(12.0))     # iki yüz arasındaki açı bundan küçükse kenar teğettir, çizilmez
YUMUSAK_COS = math.cos(math.radians(40.0))   # ağ kenarında iki üçgen arası açı bundan küçükse siluet adayıdır


class Govde:
    """V: düğümler (n,3). T: üçgenler (m,3), dışa bakan sırada. N: üçgen normalleri. TK: üçgenin katı sırası.
    sil: yumuşak ağ kenarları (k,4) = (düğüm, düğüm, üçgen, üçgen). kenar: keskin kenarlar, her biri
    dict(p=(k,3), tip='d'|'c'|'e', kati, [merkez, eksen, r, tam]). eksen: tam dönel yüzeylerin eksenleri,
    dict(p0, yon, r, t0, t1, delik, kati). kati: katıların TopoDS gövdeleri (kesit için)."""

    def __init__(self):
        self.V = np.zeros((0, 3))
        self.T = np.zeros((0, 3), dtype=np.int64)
        self.N = np.zeros((0, 3))
        self.TK = np.zeros(0, dtype=np.int32)
        self.sil = np.zeros((0, 4), dtype=np.int64)
        self.kenar, self.eksen, self.kati = [], [], []
        self.kutu = np.zeros((2, 3))
        self.kenar_toplam, self.kenar_medyan = 0.0, 0.0
        self.kapali = False
        self._hacim = {}

    def hacim(self, ki):
        if ki not in self._hacim:
            g = GProp_GProps()
            BRepGProp.VolumeProperties_s(self.kati[ki], g)
            self._hacim[ki] = abs(g.Mass())
        return self._hacim[ki]


def _matris(konum):
    t = konum.Transformation()
    return np.array([[t.Value(i, j) for j in range(1, 5)] for i in range(1, 4)] + [[0.0, 0.0, 0.0, 1.0]])


def konum_matrisi(sekil):
    """build123d şeklinin konumu, 4x4."""
    return _matris(sekil.wrapped.Location())


def _yuz_normali(yuz, p):
    """Yüzün p noktasındaki dış normali (yönlenme hesaba katılır). Bulunamazsa None."""
    try:
        pr = GeomAPI_ProjectPointOnSurf(p, BRep_Tool.Surface_s(yuz))
        if pr.NbPoints() < 1:
            return None
        u, v = pr.LowerDistanceParameters()
        nokta, n = gp_Pnt(), gp_Vec()
        BRepGProp_Face(yuz).Normal(u, v, nokta, n)
        b = n.Magnitude()
        return None if b < 1e-12 else np.array([n.X() / b, n.Y() / b, n.Z() / b])
    except Exception:
        return None


def _ornekle(egri, aci=0.1, sapma=0.01):
    d = GCPnts_TangentialDeflection(egri, aci, sapma)
    return np.array([[q.X(), q.Y(), q.Z()] for q in (d.Value(i) for i in range(1, d.NbPoints() + 1))])


def _yon_anahtari(y):
    """Yönü işaretten bağımsız tek anahtara indirger."""
    y = np.asarray(y, dtype=float)
    i = int(np.argmax(np.abs(y) > 1e-6))
    if y[i] < 0:
        y = -y
    return tuple(np.round(y, 4) + 0.0)


def cikar(sekil, dogrusal=0.12, acisal=0.25):
    """sekil: konumu sıfırlanmış TopoDS gövdesi."""
    g = Govde()
    BRepMesh_IncrementalMesh(sekil, dogrusal, False, acisal, True)
    kesif = TopExp_Explorer(sekil, TopAbs_SOLID)
    while kesif.More():
        g.kati.append(TopoDS.Solid(kesif.Current()))
        kesif.Next()
    govdeler = g.kati or [sekil]
    V, T, TK, kaydir = [], [], [], 0
    for ki, kati in enumerate(govdeler):
        eksen_grubu = {}
        yk = TopExp_Explorer(kati, TopAbs_FACE)
        while yk.More():
            yuz = TopoDS.Face(yk.Current())
            yk.Next()
            konum = TopLoc_Location()
            ag = BRep_Tool.Triangulation_s(yuz, konum)
            if ag is not None and ag.NbTriangles():
                tr = konum.Transformation()
                n = ag.NbNodes()
                for i in range(1, n + 1):
                    q = ag.Node(i).Transformed(tr)
                    V.append((q.X(), q.Y(), q.Z()))
                ters = yuz.Orientation() == TopAbs_REVERSED
                for i in range(1, ag.NbTriangles() + 1):
                    a, b, c = ag.Triangle(i).Get()
                    T.append((a + kaydir - 1, c + kaydir - 1, b + kaydir - 1) if ters
                             else (a + kaydir - 1, b + kaydir - 1, c + kaydir - 1))
                    TK.append(ki)
                kaydir += n
            _eksen_topla(yuz, eksen_grubu)
        for e in eksen_grubu.values():
            if e["aci"] >= 2 * math.pi - 0.06 and e["t1"] - e["t0"] > 1e-6:
                g.eksen.append(dict(p0=e["p0"], yon=e["yon"], r=e["r"], t0=e["t0"], t1=e["t1"], delik=e["delik"],
                                    koni=e["koni"], kati=ki))
        _kenarlar(kati, ki, g)
    if not V:
        return g
    V = np.array(V)
    T = np.array(T, dtype=np.int64)
    TK = np.array(TK, dtype=np.int32)
    # Düğümleri konuma göre kaynat (katı başına): yüzler arası komşuluk siluet için gerekir
    anahtar = np.concatenate([np.round(V / 2e-3).astype(np.int64), _dugum_katisi(T, TK, len(V))], axis=1)
    _, ilk, ters = np.unique(anahtar, axis=0, return_index=True, return_inverse=True)
    ters = ters.reshape(-1)
    g.V = V[ilk]
    T = ters[T]
    gecerli = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])
    T, TK = T[gecerli], TK[gecerli]
    a, b, c = g.V[T[:, 0]], g.V[T[:, 1]], g.V[T[:, 2]]
    # Katının yüzleri içe dönükse (işaretli hacim eksi) çevir: arka yüz ayıklaması buna güvenir
    hacim = np.einsum("ij,ij->i", a, np.cross(b, c))
    for ki in np.unique(TK):
        m = TK == ki
        if hacim[m].sum() < 0:
            T[m] = T[m][:, [0, 2, 1]]
    a, b, c = g.V[T[:, 0]], g.V[T[:, 1]], g.V[T[:, 2]]
    N = np.cross(b - a, c - a)
    boy = np.linalg.norm(N, axis=1)
    iyi = boy > 1e-12
    T, TK, N = T[iyi], TK[iyi], N[iyi] / boy[iyi, None]
    g.T, g.TK, g.N = T, TK, N
    g.kutu = np.array([g.V.min(0), g.V.max(0)])
    # Yumuşak ağ kenarları: tam iki üçgenin paylaştığı ve arasındaki açı küçük olan kenarlar
    m = len(T)
    uc = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    uc.sort(axis=1)
    hangi = np.tile(np.arange(m), 3)
    sira = np.lexsort((uc[:, 1], uc[:, 0]))
    uc, hangi = uc[sira], hangi[sira]
    ayni = (uc[1:] == uc[:-1]).all(axis=1)
    cift = ayni.copy()
    cift[1:] &= ~ayni[:-1]          # üçlü ve fazlası (çok katmanlı kenar) dışarıda
    cift[:-1] &= ~ayni[1:]
    i = np.nonzero(cift)[0]
    g.kapali = bool(len(uc) and 2 * len(i) == len(uc))      # her kenarı tam iki üçgen paylaşıyor: kapalı kabuk
    t0, t1 = hangi[i], hangi[i + 1]
    yumusak = (N[t0] * N[t1]).sum(1) > YUMUSAK_COS
    i, t0, t1 = i[yumusak], t0[yumusak], t1[yumusak]
    g.sil = np.column_stack([uc[i, 0], uc[i, 1], t0, t1])
    if g.kenar:
        boylar = np.array([np.linalg.norm(np.diff(k["p"], axis=0), axis=1).sum() for k in g.kenar])
        g.kenar_toplam, g.kenar_medyan = float(boylar.sum()), float(np.median(boylar))
    return g


def _dugum_katisi(T, TK, n):
    """Her düğümün ait olduğu katı (kaynatma anahtarına eklenir; katılar arası düğüm birleşmez)."""
    k = np.zeros(n, dtype=np.int64)
    if len(T):
        k[T.reshape(-1)] = np.repeat(TK, 3)
    return k.reshape(-1, 1)


def _eksen_topla(yuz, grup):
    try:
        ya = BRepAdaptor_Surface(yuz)
        tip = ya.GetType()
        if tip == GeomAbs_Cylinder:
            s = ya.Cylinder()
            r = s.Radius()
        elif tip == GeomAbs_Cone:
            s = ya.Cone()
            r = s.RefRadius()
        else:
            return
        ek = s.Axis()
        o, y = ek.Location(), ek.Direction()
        o = np.array([o.X(), o.Y(), o.Z()])
        y = np.array([y.X(), y.Y(), y.Z()])
        u0, u1, v0, v1 = ya.FirstUParameter(), ya.LastUParameter(), ya.FirstVParameter(), ya.LastVParameter()
        if tip == GeomAbs_Cone:
            c = math.cos(s.SemiAngle())
            v0, v1 = v0 * c, v1 * c
            r = max(abs(r + ya.FirstVParameter() * math.sin(s.SemiAngle())),
                    abs(r + ya.LastVParameter() * math.sin(s.SemiAngle())))
        yk = _yon_anahtari(y)
        isaret = 1.0 if np.dot(np.array(yk), y) > 0 else -1.0
        if isaret < 0:
            y, v0, v1 = -y, -v1, -v0
        taban = o - np.dot(o, y) * y                       # eksenin orijine en yakın noktası
        kaydirma = float(np.dot(o, y))
        anahtar = (yk, tuple(np.round(taban, 2) + 0.0), round(r, 2))
        um, vm = (u0 + u1) / 2, (ya.FirstVParameter() + ya.LastVParameter()) / 2
        nokta, n = gp_Pnt(), gp_Vec()
        BRepGProp_Face(yuz).Normal(um, vm, nokta, n)
        p = np.array([nokta.X(), nokta.Y(), nokta.Z()])
        isin = p - taban - np.dot(p - taban, y) * y
        delik = float(np.dot(isin, np.array([n.X(), n.Y(), n.Z()]))) < 0
        e = grup.setdefault(anahtar, dict(p0=taban, yon=y, r=r, t0=1e30, t1=-1e30, aci=0.0, delik=delik,
                                          koni=tip == GeomAbs_Cone))
        e["aci"] += abs(u1 - u0)
        e["t0"] = min(e["t0"], kaydirma + min(v0, v1))
        e["t1"] = max(e["t1"], kaydirma + max(v0, v1))
    except Exception:
        return


def _kenarlar(kati, ki, g):
    harita = IndexedDataMap_TopoDS_Shape_List_TopoDS_Shape_TopTools_ShapeMapHasher()
    TopExp.MapShapesAndAncestors_s(kati, TopAbs_EDGE, TopAbs_FACE, harita)
    for i in range(1, harita.Extent() + 1):
        kenar = TopoDS.Edge(harita.FindKey(i))
        if BRep_Tool.Degenerated_s(kenar):
            continue
        liste = harita.FindFromIndex(i)          # listeyi Python'da gezmek çok yavaş; ilk ve son yeter
        yuzler = [TopoDS.Face(liste.First())] + ([TopoDS.Face(liste.Last())] if liste.Size() >= 2 else [])
        try:
            egri = BRepAdaptor_Curve(kenar)
        except Exception:
            continue
        if len(yuzler) >= 2 and all(yuzler[0].IsSame(f) for f in yuzler[1:]):
            continue                                        # dikiş kenarı (silindirin kendi kendine birleştiği yer)
        if len(yuzler) == 1 and BRep_Tool.IsClosed_s(kenar, yuzler[0]):
            continue
        if len(yuzler) >= 2:
            orta = egri.Value((egri.FirstParameter() + egri.LastParameter()) / 2.0)
            n1, n2 = _yuz_normali(yuzler[0], orta), _yuz_normali(yuzler[1], orta)
            if n1 is not None and n2 is not None and float(np.dot(n1, n2)) > TEGET_COS:
                continue                                    # teğet geçiş: çizilmez
        tip = egri.GetType()
        try:
            p = _ornekle(egri)
        except Exception:
            continue
        if len(p) < 2:
            continue
        k = dict(p=p, tip="e", kati=ki)
        if tip == GeomAbs_Line:
            k["tip"] = "d"
            k["p"] = p[[0, -1]]
        elif tip == GeomAbs_Circle:
            c = egri.Circle()
            o, y = c.Location(), c.Axis().Direction()
            k.update(tip="c", merkez=np.array([o.X(), o.Y(), o.Z()]), eksen=np.array([y.X(), y.Y(), y.Z()]),
                     r=c.Radius(),
                     tam=abs(abs(egri.LastParameter() - egri.FirstParameter()) - 2 * math.pi) < 1e-6)
        g.kenar.append(k)


class Onbellek:
    """Tekil gövde başına bir Govde. Anahtar: konumu sıfırlanmış gövdenin kimliği (aynı TShape)."""

    def __init__(self):
        self._h = {}

    def al(self, sekil):
        """build123d şekli -> (Govde, 4x4 konum)."""
        w = sekil.wrapped
        yalin = w.Located(TopLoc_Location())
        liste = self._h.setdefault(hash(yalin), [])
        for s, g in liste:
            if s.IsSame(yalin):
                return g, _matris(w.Location())
        g = cikar(yalin)
        g.anahtar = (hash(yalin), len(liste))
        liste.append((yalin, g))
        return g, _matris(w.Location())
