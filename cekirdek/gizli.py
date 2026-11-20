"""Gizli çizgi ayıklama: derinlik tamponu ve çizgi görünürlüğü. Yalnız numpy.

Üçgenler ekran düzlemine (x sağa, y yukarı, z derinlik: küçük olan göze yakın) izdüşürülmüş gelir. Önce bir
derinlik tamponu doldurulur; sonra her çizgi piksel aralığıyla örneklenir ve örneğin derinliği tampondaki
değerle karşılaştırılır. Süre parça sayısıyla doğrusal artar; CAD çekirdeğinin kesin gizli çizgi algoritması
yüzlerce parçalı montajda dakikalar sürdüğü için bu yol seçildi. Doğruluk bir pikseldir (kâğıtta 0,06 mm).
"""
import numpy as np


def tampon(U, kim, x0, y0, px, W, H, parca=6_000_000):
    """U: (n,3,3) ekran koordinatlı üçgenler, kim: (n,) parça numarası. Piksel (satır j, sütun i) merkezi
    x = x0 + (i+0.5)·px, y = y0 + (j+0.5)·px. (derinlik, kimlik) tamponlarını döndürür.

    Tarama çizgisi yöntemi: her üçgenin her satırdaki aralığı bulunur, pikseller o aralıklardan üretilir.
    İş yükü kapsanan piksel sayısı kadardır (uzun ince üçgenlerde sınır kutusu taramak çok pahalıydı)."""
    zb = np.full(W * H, np.inf, dtype=np.float32)
    ib = np.full(W * H, -1, dtype=np.int32)
    if len(U) == 0:
        return zb.reshape(H, W), ib.reshape(H, W)
    X = (U[:, :, 0] - x0) / px
    Y = (U[:, :, 1] - y0) / px
    Z = U[:, :, 2].astype(np.float64)
    K = np.asarray(kim, dtype=np.int32)
    det = (X[:, 1] - X[:, 0]) * (Y[:, 2] - Y[:, 0]) - (X[:, 2] - X[:, 0]) * (Y[:, 1] - Y[:, 0])
    ic = ((X.max(1) > 0) & (X.min(1) < W) & (Y.max(1) > 0) & (Y.min(1) < H) & (np.abs(det) > 1e-9))
    X, Y, Z, K, det = X[ic], Y[ic], Z[ic], K[ic], det[ic]
    if len(X) == 0:
        return zb.reshape(H, W), ib.reshape(H, W)
    # derinlik düzlemi: z = Z0 + ga·(x - X0) + gb·(y - Y0)
    ga = ((Z[:, 1] - Z[:, 0]) * (Y[:, 2] - Y[:, 0]) - (Z[:, 2] - Z[:, 0]) * (Y[:, 1] - Y[:, 0])) / det
    gb = ((Z[:, 2] - Z[:, 0]) * (X[:, 1] - X[:, 0]) - (Z[:, 1] - Z[:, 0]) * (X[:, 2] - X[:, 0])) / det
    X0, Y0, Z0 = X[:, 0].copy(), Y[:, 0].copy(), Z[:, 0].copy()
    zalt, zust = Z.min(1), Z.max(1)
    sira = np.argsort(Y, axis=1)
    Xs, Ys = np.take_along_axis(X, sira, 1), np.take_along_axis(Y, sira, 1)
    e = 1e-6
    j0 = np.maximum(np.ceil(Ys[:, 0] - 0.5 - e).astype(np.int64), 0)
    j1 = np.minimum(np.floor(Ys[:, 2] - 0.5 + e).astype(np.int64), H - 1)
    h = j1 - j0 + 1
    var = h > 0
    Xs, Ys, K, ga, gb, X0, Y0, Z0, zalt, zust, j0, h = (a[var] for a in (Xs, Ys, K, ga, gb, X0, Y0, Z0, zalt, zust,
                                                                       j0, h))
    if len(h) == 0:
        return zb.reshape(H, W), ib.reshape(H, W)
    yuk = h + 0.5 * (Xs.max(1) - Xs.min(1)) * (Ys[:, 2] - Ys[:, 0])
    sinir = np.searchsorted(np.cumsum(yuk), np.arange(parca, yuk.sum() + parca, parca))
    bas = 0
    for son in sinir:
        son = min(int(son) + 1, len(h))
        if son <= bas:
            continue
        s = slice(bas, son)
        bas = son
        hh = h[s]
        nt = len(hh)
        t = np.repeat(np.arange(nt), hh)
        ofs = np.concatenate([[0], np.cumsum(hh)[:-1]])
        j = j0[s][t] + (np.arange(len(t)) - ofs[t])
        yc = j + 0.5
        xa, xb, xc = Xs[s, 0][t], Xs[s, 1][t], Xs[s, 2][t]
        ya, yb, y3 = Ys[s, 0][t], Ys[s, 1][t], Ys[s, 2][t]
        with np.errstate(divide="ignore", invalid="ignore"):
            u = np.clip(np.where(y3 - ya > 1e-12, (yc - ya) / (y3 - ya), 0.0), 0.0, 1.0)
            xu = xa + u * (xc - xa)
            u1 = np.clip(np.where(yb - ya > 1e-12, (yc - ya) / (yb - ya), 1.0), 0.0, 1.0)
            u2 = np.clip(np.where(y3 - yb > 1e-12, (yc - yb) / (y3 - yb), 0.0), 0.0, 1.0)
        xk = np.where(yc >= yb, xb + u2 * (xc - xb), xa + u1 * (xb - xa))
        i0 = np.maximum(np.ceil(np.minimum(xu, xk) - 0.5 - e).astype(np.int64), 0)
        i1 = np.minimum(np.floor(np.maximum(xu, xk) - 0.5 + e).astype(np.int64), W - 1)
        w = i1 - i0 + 1
        dolu = w > 0
        if not dolu.any():
            continue
        t, j, yc, i0, w = t[dolu], j[dolu], yc[dolu], i0[dolu], w[dolu]
        gas = ga[s][t]
        za, zu = zalt[s][t], zust[s][t]
        # satırın ilk ve son pikselindeki derinlik üçgenin derinlik aralığına sıkıştırılır (kenardaki taşma için),
        # aradaki pikseller doğrusal: piksel başına iş en aza iner
        z0 = np.clip(Z0[s][t] + gas * (i0 + 0.5 - X0[s][t]) + gb[s][t] * (yc - Y0[s][t]), za, zu)
        z1 = np.clip(z0 + gas * (w - 1), za, zu)
        dz = ((z1 - z0) / np.maximum(w - 1, 1)).astype(np.float32)
        n = int(w.sum())
        k = (np.arange(n, dtype=np.int32) - np.repeat((np.cumsum(w) - w).astype(np.int32), w)).astype(np.float32)
        idx = np.repeat((j * W + i0).astype(np.int32), w) + k.astype(np.int32)
        z = np.repeat(z0.astype(np.float32), w) + np.repeat(dz, w) * k
        np.minimum.at(zb, idx, z)
        esit = z <= zb[idx]
        ib[idx[esit]] = np.repeat(K[s][t], w)[esit]
    return zb.reshape(H, W), ib.reshape(H, W)


def _buyut(zb):
    """3x3 en büyük değer süzgeci (kenar örnekleri kendi yüzeyine takılmasın diye)."""
    H, W = zb.shape
    g = np.full((H + 2, W + 2), np.inf, dtype=zb.dtype)
    g[1:-1, 1:-1] = zb
    s = np.maximum(np.maximum(g[:, :-2], g[:, 1:-1]), g[:, 2:])
    return np.maximum(np.maximum(s[:-2], s[1:-1]), s[2:])


class Sinama:
    """Çizgilerin görünen (ve istenirse gizli) parçalarını verir."""

    def __init__(self, zb, x0, y0, px, eps=0.25):
        self.zm = _buyut(zb)
        self.x0, self.y0, self.px, self.eps = x0, y0, px, eps
        self.H, self.W = zb.shape

    def ayir(self, A, B, gizli=False, adim=1.0, sahip=None, kimlik=None):
        """A, B: (m,3) doğru parçası uçları (ekran x, y, z). Döndürür: gorunur (k,5) = (parça no, t0, t1) yerine
        doğrudan uç noktaları: dizi (k,4) x0,y0,x1,y1 ve kaynak parça sırası (k,). gizli=True ise ikinci çift."""
        m = len(A)
        bos = (np.zeros((0, 4)), np.zeros(0, dtype=np.int64))
        if m == 0:
            return (bos, bos) if gizli else bos
        d = B - A
        boy = np.hypot(d[:, 0], d[:, 1]) / self.px
        ns = np.maximum(1, np.ceil(boy / adim).astype(np.int64))
        say = ns + 1
        bas = np.concatenate([[0], np.cumsum(say)])
        N = int(bas[-1])
        seg = np.repeat(np.arange(m), say)
        yer = np.arange(N) - bas[seg]
        t = yer / ns[seg]
        x = A[seg, 0] + t * d[seg, 0]
        y = A[seg, 1] + t * d[seg, 1]
        z = A[seg, 2] + t * d[seg, 2]
        ix = np.floor((x - self.x0) / self.px).astype(np.int64)
        iy = np.floor((y - self.y0) / self.px).astype(np.int64)
        ic = (ix >= 0) & (ix < self.W) & (iy >= 0) & (iy < self.H)
        gor = np.zeros(N, dtype=bool)
        gor[ic] = z[ic] <= self.zm[iy[ic], ix[ic]] + self.eps
        if sahip is not None:          # yalnız kendi alanında görünür (üst üste binen kesit yüzeylerinde tarama)
            gor[ic] &= sahip[iy[ic], ix[ic]] == kimlik[seg[ic]]
        sonuc = [self._araliklar(gor, seg, yer, ns, bas, A, d, m)]
        if gizli:
            sonuc.append(self._araliklar(ic & ~gor, seg, yer, ns, bas, A, d, m))
            return tuple(sonuc)
        return sonuc[0]

    @staticmethod
    def _araliklar(gor, seg, yer, ns, bas, A, d, m):
        N = len(gor)
        v = np.zeros(N + m + 1, dtype=bool)          # her parçanın ardına bir ayırıcı (False)
        v[np.arange(N) + seg + 1] = gor
        fark = np.diff(v.astype(np.int8))
        ilk = np.nonzero(fark == 1)[0]               # v[ilk+1] ilk görünen
        son = np.nonzero(fark == -1)[0]              # v[son] son görünen
        if len(ilk) == 0:
            return np.zeros((0, 4)), np.zeros(0, dtype=np.int64)
        # v dizinini örnek dizinine çevir: g = dizin - 1 - seg. seg bilinmediği için arama ile bulunur
        sinir = bas[:-1] + np.arange(m) + 1          # parçanın v içindeki ilk örnek dizini
        s = np.searchsorted(sinir, ilk + 1, side="right") - 1
        i0 = (ilk + 1) - sinir[s]
        i1 = son - sinir[s]
        n = ns[s].astype(float)
        t0 = np.clip((i0 - 0.5) / n, 0.0, 1.0)
        t1 = np.clip((i1 + 0.5) / n, 0.0, 1.0)
        tek = (i0 == i1) & (n > 1)                    # tek örneklik görünürlük: gürültü
        s, t0, t1 = s[~tek], t0[~tek], t1[~tek]
        P = np.column_stack([A[s, 0] + t0 * d[s, 0], A[s, 1] + t0 * d[s, 1],
                             A[s, 0] + t1 * d[s, 0], A[s, 1] + t1 * d[s, 1]])
        return P, s


def zincirle(P, kaynak, grup):
    """Aynı çoklu çizginin ardışık görünen parçalarını tek çoklu çizgide birleştirir.

    P: (k,4) uçlar, kaynak: (k,) doğru parçası sırası (artan), grup: (m,) her doğru parçasının çoklu çizgi
    numarası. Döndürür: [(çoklu çizgi no, (n,2) noktalar)]."""
    cikti = []
    if len(P) == 0:
        return cikti
    g = grup[kaynak]
    devam = np.zeros(len(P), dtype=bool)
    devam[1:] = ((g[1:] == g[:-1]) & (kaynak[1:] == kaynak[:-1] + 1)
                 & (np.abs(P[1:, 0] - P[:-1, 2]) < 1e-6) & (np.abs(P[1:, 1] - P[:-1, 3]) < 1e-6))
    bas = np.nonzero(~devam)[0]
    son = np.concatenate([bas[1:], [len(P)]])
    for a, b in zip(bas, son):
        if b - a == 1:
            cikti.append((int(g[a]), P[a].reshape(2, 2)))
        else:
            cikti.append((int(g[a]), np.vstack([P[a:b, 0:2], P[b - 1, 2:4]])))
    return cikti
