"""Serbest tasarım yolu (DENEYSEL): hazır ailesi olmayan bir makine için dil modeline tarif yazdırır.

Tarif, cekirdek/yapi.py kurucusuna karşı yazılmış kısa bir Python betiğidir. Akış:
  1. Model istek cümlesinden tarif yazar (yalnız aşağıdaki sözlükle; import yok).
  2. Tarif sınırlı çalıştırılır: sözdizimi ağacı beyaz listeden geçer, yalnız izinli adlar görünür, ayrı bir
     süreçte ve süre sınırıyla çalışır.
  3. Kurulan makine paketlerle aynı geometri denetiminden geçer (çakışma, zemine bağlanma, zemin kotu).
  4. Hata ya da kalan denetim modele geri verilir; düzeltmesi istenir (en çok 'tur' kez).

Hesap yoktur: bu yol yalnız geometri kurar ve denetler; mukavemet, güç, kapasite hesabı yapılmaz. Sonucu bir
mühendisin elden geçirmesi gerekir. Sağlayıcı ayarlar.json'dan okunur (anla.py ile aynı; 'serbest_model' anahtarı).

Komut satırı:
  .venv/bin/python -m cekirdek.serbest "istek cümlesi" [--tur 3] [--model ad]     modele yazdırır
  .venv/bin/python -m cekirdek.serbest --tarif dosya.py --ad deneme                hazır tarifi kurar
"""
import ast
import json
import pathlib
import subprocess
import sys
import time
import urllib.request

KOK = pathlib.Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------- sınırlı çalıştırma
_IZINLI_DUGUM = (
    ast.Module, ast.Expr, ast.Assign, ast.AugAssign, ast.AnnAssign, ast.For, ast.While, ast.If, ast.With, ast.withitem,
    ast.Pass, ast.Break, ast.Continue, ast.FunctionDef, ast.Return, ast.arguments, ast.arg, ast.Lambda,
    ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare, ast.IfExp, ast.Call, ast.keyword, ast.Name, ast.Attribute,
    ast.Constant, ast.List, ast.Tuple, ast.Dict, ast.Set, ast.Subscript, ast.Slice, ast.Starred,
    ast.ListComp, ast.GeneratorExp, ast.DictComp, ast.SetComp, ast.comprehension, ast.JoinedStr, ast.FormattedValue,
    ast.Load, ast.Store, ast.Del, ast.operator, ast.unaryop, ast.boolop, ast.cmpop, ast.expr_context,
)
_YASAK_AD = {"eval", "exec", "compile", "open", "input", "getattr", "setattr", "delattr", "globals", "locals", "vars",
             "dir", "type", "object", "super", "breakpoint", "exit", "quit", "help", "memoryview", "classmethod",
             "staticmethod", "property", "id", "hash", "callable", "issubclass", "iter", "next"}
_YAPI_TASLARI = {"range": range, "len": len, "min": min, "max": max, "abs": abs, "round": round, "sum": sum,
                 "enumerate": enumerate, "zip": zip, "float": float, "int": int, "str": str, "list": list,
                 "dict": dict, "tuple": tuple, "sorted": sorted, "reversed": reversed, "bool": bool,
                 "True": True, "False": False, "None": None, "print": lambda *a, **k: None}


def denetle_kod(kod):
    """Tarifin sözdizimi ağacını beyaz listeden geçirir; sorun varsa ValueError."""
    agac = ast.parse(kod)
    for d in ast.walk(agac):
        if not isinstance(d, _IZINLI_DUGUM):
            raise ValueError(f"Tarifte izin verilmeyen yapı: {type(d).__name__} (satır {getattr(d, 'lineno', '?')})")
        ad = d.id if isinstance(d, ast.Name) else d.attr if isinstance(d, ast.Attribute) else None
        # tek başına "_" (for _ in range) zararsızdır; "_x" ve "__x__" iç yapılara erişim yolu olduğundan yasak
        if ad and ((ad.startswith("_") and ad != "_") or ad in _YASAK_AD):
            raise ValueError(f"Tarifte izin verilmeyen ad: {ad} (satır {d.lineno})")
    return agac


def _ad_alani(ad):
    """Tarifin gördüğü adlar: Makine nesnesi 'm', temel katılar, yerleştirme, standart parçalar, matematik."""
    import math

    from build123d import Pos, Rot

    from . import katalog as K
    from . import standart as S
    from . import yapi as Y

    def profil_olculeri(ad_):
        """Kutu profilin kenarı ve et kalınlığı: (a, t)."""
        return K.KUTU[ad_]["a"], K.KUTU[ad_]["t"]

    alan = dict(_YAPI_TASLARI)
    alan.update(
        m=Y.Makine(ad), Pos=Pos, Rot=Rot, math=math, pi=math.pi, sin=math.sin, cos=math.cos, tan=math.tan,
        radians=math.radians, sqrt=math.sqrt, ceil=math.ceil, floor=math.floor,
        plaka=Y.plaka, disk=Y.disk, silindir=Y.silindir, boru=Y.boru, kutu=Y.kutu, kutu_profil=Y.kutu_profil,
        upn=Y.upn, lama=Y.lama, halka=S.halka_z, donel=S.donel, ustune=Y.ustune, zarf=Y.zarf, dairesel=Y.dairesel,
        profil_olculeri=profil_olculeri, KUTU_PROFILLER=list(K.KUTU), UPN_PROFILLER=list(K.UPN),
        flans=S.flans, kelebek_vana=S.kelebek_vana, rezistans=S.rezistans, yatak_ucfl=S.yatak_ucfl,
        reduktor=S.reduktor, motor=S.motor, civata_boyu=S.civata_boyu,
    )
    from . import standart_parca as SP
    alan.update(SP.ISLEVLER)
    from . import eleman as EL
    alan.update(EL.ISLEVLER)
    alan["__builtins__"] = {}
    return alan


def tarif_calistir(kod, ad):
    """Tarifi BU süreçte çalıştırır: (Makine, denetim sonuçları). Dışarıdan gelen tarif için tarif_kur kullanın."""
    from .motor import _model_denetimi

    agac = denetle_kod(kod)
    alan = _ad_alani(ad)
    exec(compile(agac, "<tarif>", "exec"), alan)          # noqa: S102 - ağaç beyaz listeden geçti, ad alanı sınırlı
    m = alan["m"]
    if not m.parcalar:
        raise ValueError("Tarif hiç parça eklemedi (m.ekle çağrılmadı)")
    m.duzeltmeler = m.duzelt()                  # küçük kaçıklıklar atölyedeki gibi düzeltilir (kertik, oturtma)
    den, girisim, ist = _model_denetimi(_SerbestPaket, dict(ad=ad), {}, m.parcalar)
    return m, den, girisim, ist


class _SerbestPaket:
    """Çıktı yazıcının beklediği paket arayüzü, hesabı olmayan serbest tarif için."""
    AD = "Serbest tasarım"
    VARSAYIMLAR = ["Bu tasarım dil modelinin yazdığı tariften kuruldu. Geometrisi denetlendi (çakışma, zemine bağlanma); "
                   "yükü bildirilen kolon, kiriş, aşık ve dikmeler yaklaşık yöntemle hesaplandı (σ ≤ fy/1,5, sehim L/200–L/250, "
                   "burkulma EN 1993 eğri b). Bağlantılar, kaynaklar, temel ve deprem hesabı YAPILMADI; bir mühendis elden geçirmelidir."]

    @staticmethod
    def secim_ozeti(s):
        return "serbest tarif"

    @staticmethod
    def rapor_ozeti(istek, s, h):
        hs = h.get("hesaplar") or []
        hesap = (", ".join(f"{x['eleman'].split(' (')[0]} {x['kesit']}" for x in hs[:6]) + " (yükten seçildi)") if hs \
            else "yapılmadı (yalnız geometri denetimi)"
        return [["İstek", istek.get("cumle", "")], ["Parça / alt montaj", f"{h['parca']} parça, {h['grup']} alt montaj"],
                ["Tarifi yazan", h.get("model", "elle")], ["Hesap", hesap]]

    @staticmethod
    def resim_bilgisi(istek, s, h):
        x0, y0, z0, x1, y1, z1 = h["zarf"]
        return dict(urun=_SerbestPaket.AD, istasyonlar=[], kot=z1, boy=x1 - x0, faydali_genislik=y1 - y0,
                    detay=dict(x=(x0, min(x1, x0 + 600.0)), z=(z0, min(z1, z0 + 400.0)),
                               olcu=(x0, min(x1, x0 + 600.0), z0, f"{min(x1 - x0, 600.0):.0f}")),
                    ust_not="", ozellikler=[tuple(x) for x in _SerbestPaket.rapor_ozeti(istek, s, h)])

    @staticmethod
    def kesim_notlari(istek, s, h):
        return []


def _cocuk(tarif_yolu, ad, klasor, cumle, model):
    """Alt süreç: tarifi kurar, denetler, çıktıları yazar; özetini JSON olarak basar."""
    from build123d import Pos

    from . import cikti

    kod = pathlib.Path(tarif_yolu).read_text(encoding="utf-8")
    t0 = time.time()
    m, den, girisim, ist = tarif_calistir(kod, ad)
    x0, y0, z0, x1, y1, _z1 = ist["zarf"]
    for h_ in getattr(m, "hesaplar", []):          # sistemin yaptığı eleman hesapları da denetim sayılır
        den.append(dict(kod="hesap", ad=f"{h_['eleman']}: {h_['kesit']}", deger=h_["kullanim"], sinir="≤ 1",
                        sonuc="GEÇTİ" if h_["gecti"] else "KALDI", aciklama=h_["aciklama"]))
    kalan = [d for d in den if d["sonuc"] == "KALDI"]
    ozet = dict(parca=len(m.parcalar), kg=round(m.toplam_kg(), 1), sure_model=round(time.time() - t0, 1),
                duzeltmeler=getattr(m, "duzeltmeler", []),
                hesaplar=getattr(m, "hesaplar", []),
                karar_gereken=list({h_["soru"]: dict(soru=h_["soru"], secenekler=h_["secenekler"], eleman=h_["eleman"])
                                    for h_ in getattr(m, "hesaplar", []) if not h_["gecti"] and h_.get("secenekler")}.values()),
                kalan=[f"{d['ad']}: {d['deger']} (sınır {d['sinir']}) {d['aciklama']}" for d in kalan], basarili=not kalan)
    if not kalan:
        try:
            ozet["goruntuler"] = _goruntuler(m, KOK / "cikti" / "_tarif" / ad)
            ozet["parca_ozeti"] = _parca_ozeti(m)
        except Exception as hata:  # görüntü çıkmazsa görsel denetim atlanır, tasarım yine geçer
            ozet["goruntu_hatasi"] = f"{type(hata).__name__}: {hata}"
    if klasor and not kalan:
        m.tasi(Pos(-x0, -(y0 + y1) / 2.0, 0))             # çizim kökeni: sol kenar x=0, eksen y=0
        _, _, ist = m.denetle()
        h = dict(parca=len(m.parcalar), grup=len({p.grup for p in m.parcalar}), zarf=ist["zarf"], model=model,
                 hesaplar=getattr(m, "hesaplar", []))
        sonuc = dict(istek=dict(ad=ad, cumle=cumle, paket="serbest"), secim={}, hesap=h, parcalar=m.parcalar,
                     denetimler=den, turlar=[], zarf=ist["zarf"], basarili=True, komsu=ist["komsu"])
        t1 = time.time()
        rapor = cikti.yaz(sonuc, _SerbestPaket, pathlib.Path(klasor), {})
        ozet.update(sure_cikti=round(time.time() - t1, 1), dosyalar=[d["dosya"] for d in rapor["dosyalar"]])
    print("\n@@OZET@@" + json.dumps(ozet, ensure_ascii=False))


def _goruntuler(m, onek):
    """Kurulan modelin üç çizgi görünüşü (izometrik, önden, üstten) PNG olarak: görerek denetim bunlara bakar."""
    import numpy as np
    from PIL import Image, ImageDraw

    from . import gorunus as GV
    sahne = GV.Sahne(m.parcalar)
    z = sahne.zarf()
    olcek = max(float(np.max(z[1] - z[0])) / 300.0, 1.0)
    yollar = []
    for ad, yon, ust in (("izo", (-0.62, -0.78, 0.42), (0, 0, 1)), ("on", (0, -1, 0), (0, 0, 1)), ("ust", (0, 0, 1), (0, 1, 0))):
        G = GV.gorunus(sahne, yon, ust, olcek, eksen=False)
        u0, v0, u1, v1 = G.kutu
        en, pay = 1100, 30
        k = (en - 2 * pay) / max(u1 - u0, v1 - v0, 1e-6)
        img = Image.new("RGB", (en, en), "white")
        c = ImageDraw.Draw(img)
        for _, p in G.cizgi["g"]:
            c.line([(pay + (u - u0) * k, en - pay - (v - v0) * k) for u, v in p], fill=(20, 30, 45), width=2)
        yol = f"{onek}_{ad}.png"
        img.save(yol)
        yollar.append(yol)
    return yollar


def _parca_ozeti(m):
    """Görerek denetime giden metin: her farklı parçanın adedi ve dış ölçüsü, ve bütün yapının zarfı."""
    from collections import OrderedDict
    g = OrderedDict()
    for p in m.parcalar:
        if p.donanim:
            continue
        b = p.kaba().bounding_box()
        k = (p.tanim, round(b.size.X), round(b.size.Y), round(b.size.Z))
        g[k] = g.get(k, 0) + 1
    _, _, ist = m.denetle()
    z = ist["zarf"]
    satir = [f"Yapının dış ölçüsü: X {z[3] - z[0]:.0f} × Y {z[4] - z[1]:.0f} × Z {z[5] - z[2]:.0f} mm (z=0 zemin)"]
    satir += [f"{n} × {t} — {x}×{y}×{zz} mm" for (t, x, y, zz), n in list(g.items())[:60]]
    hs = getattr(m, "hesaplar", [])
    if hs:
        satir.append("\nSİSTEMİN HESAPLADIKLARI (kesin):")
        satir += [f"- {h['eleman']}: {h['kesit']}; {h['aciklama']}" for h in hs[:30]]
    return "\n".join(satir)


ELESTIRI = """Sen deneyimli bir makine ve çelik yapı mühendisisin. Bir sistem aşağıdaki isteğe göre bir model kurdu. Sana modelin üç
çizgi görünüşünü (izometrik, önden, üstten; gizli çizgiler yok, ince sac kenardan tek çizgi görünür), parça listesini ve
SİSTEMİN HESAPLADIĞI DEĞERLERİ veriyorum. Hesaplanan değerler kesindir; görüntüden sayı tahmin edip onlarla çelişme.
Döşeme, merdiven, korkuluk, kolon, kiriş gibi sistem araçlarıyla kurulan elemanların İÇ AYRINTISINI (basamak bağlantısı,
rıht ölçüsü, kaynak, köşebent) sorgulama; bunlar standarda göre üretilir.
Yalnız şunlara bak: istenen ölçüler tutuyor mu; kullanıcının istediği her eleman var mı; istenmeyen eleman eklenmiş mi;
yerleşim mantıklı mı (ör. merdiven platforma bağlanıyor mu, korkuluk girişi merdivenin olduğu yerde mi); açık bir tehlike var mı.
Her sorunu "kritik" (isteğe aykırı, eksik/fazla eleman, yanlış ölçü, tehlike) ya da "kucuk" (iyileştirme önerisi) diye ayır.
Emin olmadığın şeyi kritik sayma. YALNIZ şu JSON'u döndür:
{"sorunlar": [{"metin": "kısa, düzeltilecek şekilde", "onem": "kritik" | "kucuk"}]}"""


def elestir(cumle, ozet, ayar, model):
    """Görerek denetim: modelin görüntüleri ve parça özeti istekle karşılaştırılır. dict(uygun, sorunlar, dolar)."""
    import base64
    icerik = [{"type": "text", "text": "İSTEK VE KARARLAR:\n" + cumle + "\n\nPARÇA LİSTESİ:\n" + ozet.get("parca_ozeti", "")}]
    for yol in ozet.get("goruntuler", []):
        veri = base64.b64encode(pathlib.Path(yol).read_bytes()).decode()
        icerik.append({"type": "image_url", "image_url": {"url": "data:image/png;base64," + veri}})
    metin, _, _ = modele_yazdir([{"role": "system", "content": ELESTIRI}, {"role": "user", "content": icerik}], ayar, model)
    d = _json_ayikla(metin)
    sorunlar = [x for x in (d.get("sorunlar") or []) if isinstance(x, dict)]
    kritik = [x["metin"] for x in sorunlar if x.get("onem") == "kritik"]
    return dict(uygun=not kritik, sorunlar=kritik, oneriler=[x["metin"] for x in sorunlar if x.get("onem") != "kritik"],
                dolar=getattr(modele_yazdir, "son_dolar", 0.0) or 0.0)


def tarif_kur(kod, ad, klasor=None, cumle="", model="elle", sure=240):
    """Tarifi ayrı süreçte, süre sınırıyla kurar. dict(basarili, kalan, parca, kg, ...) ya da dict(hata=...)."""
    try:
        denetle_kod(kod)
    except (ValueError, SyntaxError) as e:
        return dict(basarili=False, hata=f"{type(e).__name__}: {e}")
    gecici = KOK / "cikti" / "_tarif"
    gecici.mkdir(parents=True, exist_ok=True)
    yol = gecici / f"{ad}.py"
    yol.write_text(kod, encoding="utf-8")
    komut = [sys.executable, "-m", "cekirdek.serbest", "--cocuk", str(yol), ad, str(klasor or ""), cumle, model]
    try:
        s = subprocess.run(komut, cwd=KOK, capture_output=True, timeout=sure)
    except subprocess.TimeoutExpired:
        return dict(basarili=False, hata=f"Tarif {sure} saniyede bitmedi")
    cikis = s.stdout.decode("utf-8", "replace")
    if "@@OZET@@" not in cikis:
        son = [x for x in s.stderr.decode("utf-8", "replace").strip().splitlines() if x.strip()][-3:]
        return dict(basarili=False, hata=" | ".join(son)[-600:])
    return json.loads(cikis.split("@@OZET@@", 1)[1])


# ---------------------------------------------------------------- dil modeli
SOZLUK = '''Bir makineyi Python ile kuruyorsun. Yalnız aşağıdaki adları kullanabilirsin; import YOK, başka kütüphane YOK.
Ölçüler mm, açılar derece. z yukarı; z = 0 zemindir.

Makine:  m  (hazır nesne)
  m.ekle(AD, katı, "malzeme listesi tanımı", tur="sac" | "profil" | "satinalma", yer=Pos(x, y, z))   -> parça ekler
      AD tekil ve BÜYÜK_HARF olmalı (ör. "AYAK_1"). İsteğe bağlı: yuzey="boyali" | "paslanmaz" | "galvaniz", boy=kesim boyu.
  with m.grup("Alt montaj adı"):      bu bloktaki parçalar o alt montaja yazılır
  m.civata(AD, "M10", boy, Pos(x, y, z), somunlu=True, kavrama=kalınlık)   baş +z'de, gövde -z'ye iner

Katılar:
  plaka(x_boyu, y_boyu, kalinlik)            düz sac, ORİJİNDE ORTALI (z'de de ortalı: alt yüzü -kalinlik/2)
  kutu(x, y, z)                              dolu prizma, orijinde ortalı
  silindir(cap, boy, eksen="z")              dolu silindir, orijinde ortalı
  boru(dis_cap, et, boy, eksen="z")          boru, orijinde ortalı
  disk(cap, kalinlik)                        yuvarlak sac, orijinde ortalı
  kutu_profil("60x60x3", boy, eksen="z")     kare kutu profil. eksen="z": TABANI z=0'da, yukarı uzanır.
                                             eksen="x" ya da "y": yatay, orijinde ortalı.
      profiller: "40x40x2", "60x60x3", "80x80x3", "80x80x4", "100x100x4".  profil_olculeri("60x60x3") -> (60, 3)
  halka(dis_yaricap, ic_yaricap, z0, z1)     Z eksenli silindirik sac / çember (z0'dan z1'e)

İLİŞKİYLE KURMA (TERCİH ET: koordinat hesaplama, ölçüyü sistem bulur):
  ayaklar = m.kose_ayaklari("AYAK", "60x60x3", boy_x, en_y, yukseklik)   dört köşe ayak, dış ölçü boy_x × en_y,
                                             tabanı z=0; sıra: sol-ön, sağ-ön, sağ-arka, sol-arka
  m.arasina("AD", "40x40x2", ayak_a, ayak_b, kot)    iki ayak arasına yatay profil; boyu boşluktan hesaplanır;
                                             kot = profilin ALT yüzü
  m.cevre_kusagi("KUSAK", "40x40x2", ayaklar, kot)   ayakları çepeçevre bağlayan dört profil
  m.raf("RAF_1", kalinlik, ayaklar, kot, kusak="40x40x2")   kuşak + üstüne köşeleri kertikli raf sacı;
                                             kot = rafın ÜST yüzü
  m.ustune_koy("AD", katı, alttaki_parca_ya_da_liste, "tanım", tur="sac")   katıyı onların en üst yüzüne oturtur
  Bu yöntemler parça döndürür; döndürdüklerini sonraki satırlarda kullan (ör. tabla = m.ustune_koy(..., ayaklar, ...)).
  Kurduktan sonra sistem küçük kaçıklıkları kendisi düzeltir (2 mm havada kalanı oturtur, sacı kertir), ama
  parçaları doğru ilişkilerle kurman yine senin işin.

ÇELİK YAPI (kolon, kiriş, aşık: kesiti SİSTEM yükten hesaplar; kesit="hesapla" bırak):
  noktalar = m.aks([x1, x2, ...], [y1, y2, ...])            kolon aks noktaları
  kolonlar = m.kolonlar("KOLON", noktalar, ust_kot, cati=(cati_boy, cati_en), il="Tekirdağ")   taban plakası, ankraj,
      temel bloğu ve (il verilirse) TBDY 2018 deprem yükü hesaplanır; il kararlarda/istekte yoksa verme
      karar gelirse: ankraj="M24", ankraj_adet=6, taban=(B, L, t) parametreleriyle uygula
  (BÜTÜN kolonları TEK m.kolonlar çağrısıyla kur: kolon yükü çatı alanı / kolon sayısından hesaplanır)
  k1 = m.kiris("KIRIS_1", kolon_a, kolon_b, yuk_genisligi=mm, tasma=mm)   iki kolonun başına oturur, uçlardan taşar
  aşıklar = m.asiklar("ASIK", kiris_1, kiris_2, aralik=1500, tasma=mm)    iki paralel kirişin üstüne dik
  m.kaplama("KAPLAMA", aşıklar, kalinlik=0.5)                 aşıkların üstünü örten sac
  m.aks([x0, x1], [y0, y1]) sırası: [(x0,y0), (x1,y0), (x0,y1), (x1,y1)]. Yani kolonlar[0]→kolonlar[1] X yönündedir,
      kolonlar[0]→kolonlar[2] Y yönündedir. Kemer hangi yönde kıvrılacaksa o yöndeki iki kolonu ver.
  TONOZ (kemerli) ÇATI: t1 = m.kemer_kiris("TK_1", kolon_a, kolon_b, sehim=500, tasma=1500)   iki kolon başı arası
      dairesel kemer; tasma: kemerin kolonların dışına uzaması (mm). Kemer kolon_a→kolon_b doğrultusunda kıvrılır.
      m.kemer_asiklari("TAS_A", t1, t2, aralik=1000)   iki komşu kemer arasında kemer boyunca aşıklar (her açıklık için çağır)
      m.kemer_kaplama("KAPLAMA")                        bütün açıklıkları örten kavisli kaplama (en sonda bir kez)
  m.alin_saci("ALIN", kaplama_parcasi, yukseklik=600, oluk=True, inis=kolonlar)   çatı kenarını çepeçevre saran alın sacı
      (saçak; marka/tabela şeridi de budur, ayrıca tabela taşıyıcı ekleme). oluk=True alçak kenarlara yağmur oluğu,
      inis=kolonlar her kolon hizasında zemine iniş borusu koyar. Oluk/iniş/tabela için kendin profil ekleme.
  m.capraz("CAPRAZ_1", kolon_a, kolon_b)                    iki kolon arasına X gergi çaprazı (rüzgâr)
  m.boru_dose("BORU_1", "Ø114.3x4", [kiris_1, kiris_2, ...], kaydir=mm)   dayanakların üstüne boydan boya boru
PLATFORM, MERDİVEN, KORKULUK (bunlar için kendin parça kurma, BU ARAÇLARI KULLAN; ölçü ve kesitleri sistem hesaplar):
  ayaklar = m.kose_ayaklari("AYAK", "100x100x4", boy_x, en_y, 1000, taban_plakasi=True)
      yükseklik önemsiz (m.doseme ayakları kendisi uzatır); taban_plakasi=True: taban plakası + ankraj dübeli
      Kolonlar için ayrıca m.kolonlar KULLANMA; platformun ayakları bunlardır.
  d = m.doseme("DOSEME", ayaklar, kot, alan_yuku=300)   çevre kirişi + hesaplı ara kirişler + döşeme sacı; kot = döşeme ÜSTÜ
      döndürür: d["sac"], d["kusaklar"] (kenar kirişleri), d["talilar"]
  m.merdiven("MERDIVEN", kenar_kirisi, kot, genislik=800, yon="+x")   limonlu çelik merdiven, basamak ve korkuluklu;
      kenar_kirisi = d["kusaklar"] içinden merdivenin çıkacağı kenardaki kiriş; yon merdivenin platformdan uzaklaştığı yön
  m.korkuluk("KORKULUK", d["sac"], kenarlar=("+x", "-x", "+y", "-y"), acikliklar=[("+x", 0, 900)])
      çepeçevre 1100 mm korkuluk; merdiven girişine aynı kenarda merdiven genişliği + 100 mm açıklık bırak
YÜK BİLDİRİMİ (ZORUNLU): kendin kurduğun her taşıyıcı için yükü bildir, sistem hesaplar:
  m.yuk(kiris_parcasi, kg, dagilim="yayili" | "tekil", uc="basit" | "konsol")   yatay taşıyıcı (raf/döşeme kirişi)
  m.dikme_yuku(dikme_parcasi, kg)                                              dikme/kolon eksenel yükü
  Hesap kalırsa profili büyüt. Raf, platform, asma kat, sehpa gibi yük taşıyan her yapıda kullan.
  Tasarım yükleri (TS EN 1991-1-1'e göre yaklaşık; istekte daha büyüğü yazıyorsa onu kullan):
    bakım platformu, merdiven sahanlığı 300 kg/m² | depo asma katı 500 kg/m² | ofis 300 kg/m² | çatı (bakım) 100 kg/m²
    palet rafı: palet ağırlığı × adet × 1,2 (darbe) | makine sehpası: makine ağırlığı × 1,5
  Kirişe düşen yük = alan yükü × kirişin taşıdığı şerit genişliği × açıklık (+ döşeme sacının ağırlığı).
  Profil tanımında kesit adı geçmeli: "Kutu profil 100x100x4", "Kiriş IPE 200", "Boru Ø114.3x4".
  KURAL: taşıt ya da insan geçen açıklığa çapraz KONMAZ (kanopi, giriş, yol). Orada kolonlar konsol hesaplanır
  (m.kolonlar bunu zaten yapar). Çaprazı yalnız kapalı duvar hattına, depo/platform yan açıklıklarına koy.
  Profil aileleri: aile="HEA" | "HEB" | "IPE" | "KUTU" | "DIKDORTGEN" | "BORU"; kesit="IPE 300" gibi elle de verilebilir.
STANDART MAKİNE ELEMANLARI (gerçek biçimli, ekseni Z, alt yüzü z=0, orijinde; m.ekle ile yerleştir):
  duz_disli(modul, dis_sayisi, kalinlik, delik)     bölüm çapı = modül × diş sayısı
  helis_disli(modul, dis_sayisi, kalinlik, helis_acisi, delik)
  zincir_dislisi(dis_sayisi, "08B", delik)          06B, 08B, 10B, 12B, 16B
  kama(mil_capi, boy)     segman(mil_capi)     civata_iso("M10", boy)     somun("M10")     pul("M10")
  Yatay mile dizmek için: Pos(x, y, z) * Rot(0, 90, 0) * duz_disli(...)  (ekseni X'e yatırır)
HAZIR ALINAN ELEMANLAR (standart ölçülü, içi modelli; ÖNCE seçim işleviyle boyu bul, sonra modeli kur):
  r = pnomatik_sec(kuvvet_N, basinc_bar=6)  ->  kati, o = pnomatik_silindir(r["cap"], strok, acik=0..1)   ISO 15552
  r = hidrolik_sec(kuvvet_N, basinc_bar=160) -> kati, o = hidrolik_silindir(r["cap"], strok)             ISO 6020-2
  kati, o = v_kasnak("SPA", datum_cap, kanal_sayisi, delik)      kati, o = triger_kasnak("HTD5M", dis, genislik, delik)
  r = kaplin_sec(tork_Nm, devir, mil_cap) -> kati, o = kaplin(r["boy"], d1, d2)                         ROTEX tipi
  Hepsi ekseni Z'de, alt yüzü z=0; Rot ile yatır, m.ekle(..., tur="satinalma") ile koy. o["boy"], o["E"] dış ölçüler.
BİRLEŞİMLER (kanalı, yuvayı, deliği sistem açar; sen yalnız neyi neye bağladığını söyle):
  m.kamali_gecme("KAMA_1", mil, disli)            dişliyi/kasnağı mile DIN 6885 kamayla bağlar (göbek deliği = mil çapı)
  m.rulman_yatakla("RULMAN_1", mil, duvar, yuk=N, devir=d_dk, tur="sabit_bilyali")   rulmanı yük, devir ve 20000 saat
      ömürden KATALOGDAN sistem seçer (SKF/NTN, 390 rulman); tur: sabit_bilyali | egik_bilyali | konik | silindirik |
      oynak | igneli. Mil çapı standart delik olmalı (10, 12, 15, 17, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70...).
      Mil iki duvarda yataklanırsa havada kalmaz.
  m.civatali_baglanti("CIV", ust, alt, "M10", [(x, y), ...])   üst üste iki parçayı düşey cıvata+pul+somunla bağlar

Malzeme: beton, alüminyum, ahşap gibi çelik olmayan parçada m.ekle(..., malzeme="beton"); hazır alınan cihazda
  (pompa, motor, makine) m.ekle(..., tur="satinalma", kutle=katalog_kg).

Yerleştirme:  Pos(x, y, z) * katı      Rot(rx, ry, rz) * katı      Pos(...) * Rot(...) * katı
              m.ekle(..., yer=Pos(x, y, z)) aynı işi yapar.

DENETİM KURALLARI (kurduğun makine otomatik denetlenir):
  1. En alttaki parçaların tabanı tam z = 0'da olmalı.
  2. Hiçbir iki parça birbirinin İÇİNE GİRMEMELİ (ortak hacim olamaz). Bir sac, profillerin geçtiği yerden geçemez.
  3. Her parça zemine ya da zemine bağlı bir parçaya DEĞMELİ: yüzeyleri aynı koordinatta buluşmalı (boşluk 0).
     Üst üste konan parçada üstteki, alttakinin üst kotundan başlar.
KULLANICI KARARLARI: istekte "KULLANICI KARARLARI" varsa onlar KESİNDİR, aynen uy. İstekte ya da kararlarda geçmeyen büyük
bir eleman (merdiven, çapraz, kapı, kapak, korkuluk, ek kat) KENDİ KAFANA GÖRE EKLEME.
Yalnız Python kodu yaz; açıklama yazma, ``` kullanma.
'''
ORNEK = '''İSTEK: 800 x 500 mm, 450 mm yüksekliğinde dört ayaklı sehpa; tablası 5 mm sac, ayaklar 40x40x2 kutu profil,
ayakların arasında yerden 100 mm yukarıda alt kuşak.
KOD:
with m.grup("Şase"):
    ayaklar = m.kose_ayaklari("AYAK", "40x40x2", 800, 500, 450 - 5)
    m.cevre_kusagi("UST_KUSAK", "40x40x2", ayaklar, 450 - 5 - 40)
    m.cevre_kusagi("ALT_KUSAK", "40x40x2", ayaklar, 100)
with m.grup("Tabla"):
    m.ustune_koy("TABLA", plaka(800, 500, 5), ayaklar, "Tabla sacı 800x500x5", tur="sac")
'''


OPENROUTER_ANAHTAR = pathlib.Path.home() / ".openrouter_anahtar"   # anahtar depoda değil, kullanıcının evinde


def _openrouter(mesajlar, model):
    """OpenRouter (tek anahtarla Claude, GPT, Gemini, Grok, DeepSeek). Model adı 'openrouter:firma/model'.
    (yanıt, süre, çıktı belirteci, dolar) döndürür."""
    anahtar = OPENROUTER_ANAHTAR.read_text(encoding="utf-8").strip()
    # Düşünme bütçesi sınırlı: uzun karar listesinde model bütün belirteçleri düşünmeye harcayıp boş cevap döndürüyordu
    govde = json.dumps({"model": model, "messages": mesajlar, "max_tokens": 24000, "usage": {"include": True},
                        "reasoning": {"effort": "medium", "exclude": True}}).encode()
    istek = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", data=govde, headers={
        "Authorization": f"Bearer {anahtar}", "Content-Type": "application/json", "X-Title": "makine-ai"})
    t0 = time.time()
    with urllib.request.urlopen(istek, timeout=900) as y:
        yanit = json.loads(y.read())
    if "choices" not in yanit:
        raise RuntimeError(f"OpenRouter hata döndürdü: {str(yanit)[:300]}")
    u = yanit.get("usage") or {}
    icerik = yanit["choices"][0]["message"].get("content") or ""
    if not icerik.strip():
        modele_yazdir.son_dolar = u.get("cost")
        raise RuntimeError(f"Dil modeli boş cevap döndürdü (bitiş nedeni: {yanit['choices'][0].get('finish_reason')})")
    return icerik, round(time.time() - t0, 1), u.get("completion_tokens"), u.get("cost")


def modele_yazdir(mesajlar, ayar, model):
    """Sohbet isteği: (yanıt metni, süre sn, üretilen belirteç sayısı). anla.modele_sor ile aynı taşıma."""
    if model.startswith("openrouter:"):
        metin, sure, belirtec, dolar = _openrouter(mesajlar, model.split(":", 1)[1])
        modele_yazdir.son_dolar = dolar
        return metin, sure, belirtec
    modele_yazdir.son_dolar = 0.0
    istek_govde = {"model": model, "stream": False, "options": {"temperature": 0.2, "num_ctx": 8192},
                   "keep_alive": "20m", "messages": mesajlar}
    if model.startswith("gpt-oss"):
        istek_govde["think"] = "low"           # düşünme belirteçleri işlemcide dakikalar tutar
    elif model.startswith("qwen3:"):          # qwen3-coder düşünme kipini tanımaz
        istek_govde["think"] = False
    govde = json.dumps(istek_govde).encode("utf-8")
    t0 = time.time()
    if ayar["saglayici"] == "ollama-ssh":
        komut = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", *ayar["ssh"],
                 f"curl -s -m 1500 {ayar['adres']}/api/chat -d @-"]
        s = subprocess.run(komut, input=govde, capture_output=True, timeout=1560)
        if s.returncode != 0 or not s.stdout:
            raise RuntimeError("Dil modeline ulaşılamadı: " + s.stderr.decode("utf-8", "replace")[-300:])
        yanit = json.loads(s.stdout)
    else:
        istek = urllib.request.Request(ayar["adres"] + "/api/chat", data=govde, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(istek, timeout=1560) as y:
            yanit = json.loads(y.read())
    if "message" not in yanit:
        raise RuntimeError(f"Dil modeli hata döndürdü: {str(yanit)[:300]}")
    return yanit["message"]["content"], round(time.time() - t0, 1), yanit.get("eval_count")


def _kodu_ayikla(metin):
    if "```" in metin:
        parcalar = metin.split("```")
        metin = max(parcalar[1::2], key=len) if len(parcalar) > 2 else parcalar[-1]
        if metin.lstrip().startswith("python"):
            metin = metin.lstrip()[6:]
    return metin.strip() + "\n"


def tasarla(cumle, ad="serbest", tur=3, model=None, klasor=None, yaz=print):
    """İstek cümlesinden tarif yazdırır, kurar, denetler, gerekirse düzelttirir. Her turun kaydını döndürür."""
    ayar = json.loads((KOK / "ayarlar.json").read_text(encoding="utf-8"))
    model = model or ayar.get("serbest_model") or ayar["model"]
    mesajlar = [{"role": "system", "content": SOZLUK + "\nÖRNEK\n" + ORNEK},
                {"role": "user", "content": "İSTEK: " + cumle + "\nKOD:"}]
    kayit = []
    yedek = None
    for i in range(1, tur + 1):
        metin, sure, belirtec = modele_yazdir(mesajlar, ayar, model)
        kod = _kodu_ayikla(metin)
        sonuc = tarif_kur(kod, f"{ad}-{i}", klasor=klasor, cumle=cumle, model=model)
        kayit.append(dict(tur=i, model=model, model_sure=sure, belirtec=belirtec, satir=kod.count("\n"), sonuc=sonuc,
                          dolar=getattr(modele_yazdir, "son_dolar", 0.0) or 0.0))
        if sonuc.get("basarili") and sonuc.get("goruntuler") and model.startswith("openrouter:"):
            try:
                e = elestir(cumle, sonuc, ayar, model)
                kayit[-1]["elestiri"] = e
                kayit[-1]["dolar"] = (kayit[-1].get("dolar") or 0) + e["dolar"]
                if not e["uygun"] and e["sorunlar"] and i < tur:
                    yedek = dict(kod=kod, tur=i, sorunlar=e["sorunlar"])   # geometri sağlam: sonraki tur bozarsa buna dönülür
                    sonuc["basarili"] = False                 # görerek denetimden kaldı: düzeltmeye geri
                    sonuc["kalan"] = ["Görsel denetim: " + x for x in e["sorunlar"]]
                elif not e["uygun"]:
                    sonuc["uyarilar"] = e["sorunlar"]         # son turda da kaldı: kullanıcıya uyarı olarak gider
            except Exception as hata:
                kayit[-1]["elestiri"] = dict(hata=f"{type(hata).__name__}: {hata}")
        sorun = sonuc.get("hata") or "; ".join(sonuc.get("kalan", []))
        yaz(f"  tur {i}: model {sure} sn, {belirtec} belirteç, {kod.count(chr(10))} satır -> "
            + ("GEÇTİ: " + json.dumps({k: sonuc[k] for k in ('parca', 'kg')}) if sonuc.get("basarili") else "KALDI: " + sorun[:400]))
        if sonuc.get("basarili"):
            break
        # Hesap tutmadı ve çözüm seçenekleri var: model kendi kafasına göre büyütmesin, karar kullanıcıya sorulur
        if sonuc.get("karar_gereken") and not sonuc.get("hata"):
            break                                   # diğer kusurlar çoğunlukla bu karardan doğar; önce kullanıcı karar verir
        mesajlar += [{"role": "assistant", "content": kod},
                     {"role": "user", "content": "Bu kod denetimden kaldı:\n" + sorun[:1500]
                      + "\nSorunu düzelt ve kodun TAMAMINI yeniden yaz. Yalnız kod."}]
    son = kayit[-1]["sonuc"] if kayit else {}
    if yedek and not son.get("basarili") and not son.get("karar_gereken"):
        # düzeltme turları sağlam tasarımı bozdu: görsel denetimden önceki sağlam tarif yeniden kurulur, itirazlar uyarı olur
        sonuc = tarif_kur(yedek["kod"], f"{ad}-{yedek['tur']}b", klasor=klasor, cumle=cumle, model=model)
        if sonuc.get("basarili"):
            sonuc["uyarilar"] = yedek["sorunlar"]
            kayit.append(dict(tur=yedek["tur"], model=model, model_sure=0, belirtec=0, satir=yedek["kod"].count("\n"),
                              sonuc=sonuc, dolar=0.0, geri_donus=True))
            yaz(f"  son tur bozdu; {yedek['tur']}. turun sağlam tasarımı kuruldu, görsel itirazlar uyarı olarak eklendi")
    return kayit


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if a and a[0] == "--cocuk":
        _cocuk(*a[1:6])
    elif a and a[0] == "--tarif":
        ad = a[a.index("--ad") + 1] if "--ad" in a else pathlib.Path(a[1]).stem
        print(json.dumps(tarif_kur(pathlib.Path(a[1]).read_text(encoding="utf-8"), ad, klasor=KOK / "cikti" / ad),
                         ensure_ascii=False, indent=1))
    else:
        tur = int(a[a.index("--tur") + 1]) if "--tur" in a else 3
        model = a[a.index("--model") + 1] if "--model" in a else None
        cumle = next(x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] not in ("--tur", "--model")))
        print("İstek:", cumle)
        for k in tasarla(cumle, tur=tur, model=model):
            print(json.dumps(k, ensure_ascii=False)[:1200])


# ---------------------------------------------------------------- önce sor, sonra kur
PLAN_TALIMAT = """Sen deneyimli bir makine ve çelik yapı tasarım mühendisisin. Karşındaki kullanıcı mühendis DEĞİL; inşaat, makine,
elektrik bilmiyor. Görevin: istekte eksik, belirsiz ya da mantıksız olan KARARLARI bulup ona sade Türkçeyle sorular
sormak. Kullanıcı istemediği hiçbir şey tasarıma girmeyecek; o yüzden tasarımı etkileyen her önemli kararı sor.

SORMA (sistem kendisi hesaplar): profil kesiti, sac kalınlığı, kiriş boyutu, cıvata, kaynak, rıht yüksekliği gibi mühendislik ayrıntısı.
SOR (yalnız kullanıcının bilebileceği/seçeceği şeyler): ne için kullanılacak; ne taşıyacak (kişi, malzeme, araç, kaç kg);
iç mekân mı dış mekân mı; dış mekân ya da bina/çatı/kanopi ise hangi il ve ilçede (deprem ve kar yükü için); altından/içinden araç ya da insan geçecek mi; ölçüler verilmediyse hangi ölçü; merdiven, korkuluk,
kapı, çapraz, kapak gibi eklentiler olsun mu ve nerede; yüzey (boyalı, galvaniz, paslanmaz); sökülüp taşınacak mı.
Mantıksız, çelişkili ya da tehlikeli bir şey varsa (ör. araç geçecek yere kolon/çapraz, korkuluksuz yüksek platform, çok dar
merdiven) bunu "sorunlar"a yaz ve düzeltmek için soru sor.

Kurallar: Bir turda en çok 5 soru, önemli olandan başla. Her soruda 2–4 şık; şıklar somut olsun ve gerekiyorsa ölçü/değer
içersin (ör. "2,5 m — standart bakım platformu"). Tam bir şıkkı "oneri": true yap. Her şıkta kısa "aciklama": seçilirse ne olur.
Kullanıcı her soruda şıkların dışında KENDİ CEVABINI da yazabilir; serbest yazılmış cevabı anla ve kararlara işle; anlaşılmazsa
o konuyu daha açık sor. Daha önce cevaplanmış soruyu tekrar sorma. Yeterli bilgi varsa "hazir": true ve "sorular": [] döndür.
"kararlar": şu ana kadar kesinleşen kararların sade listesi (istekten ve cevaplardan).

YALNIZ şu biçimde JSON döndür, başka metin yazma:
{"anlasilan": "tek cümle", "sorunlar": ["..."], "kararlar": ["..."], "hazir": false,
 "sorular": [{"id": "q1", "soru": "...", "neden": "tek cümle, neden önemli", "coklu": false,
              "secenekler": [{"etiket": "...", "aciklama": "...", "oneri": true}]}]}"""


def _json_ayikla(metin):
    i, j = metin.find("{"), metin.rfind("}")
    if i < 0 or j <= i:
        raise ValueError("Dil modeli JSON döndürmedi")
    return json.loads(metin[i:j + 1])


def planla(cumle, cevaplar=None, model=None, tur=1):
    """İstekteki eksik ve mantıksız kararları bulur, sorular üretir. cevaplar: [{soru, cevap}] (cevap şık ya da serbest
    metin). dict(anlasilan, sorunlar, kararlar, hazir, sorular, sure, dolar) döndürür."""
    ayar = json.loads((KOK / "ayarlar.json").read_text(encoding="utf-8"))
    model = model or ayar.get("serbest_model") or ayar["model"]
    icerik = "İSTEK: " + cumle
    if cevaplar:
        icerik += "\n\nKULLANICININ ŞİMDİYE KADARKİ CEVAPLARI:\n" + "\n".join(f"- {c['soru']} → {c['cevap']}" for c in cevaplar)
    if tur >= 3:
        icerik += ("\n\nBU SON TUR: artık soru sorma. Cevaplanmamış kararları önerilen değerlerle ver, hepsini 'kararlar'a "
                   "yaz ve 'hazir': true döndür.")
    mesaj = [{"role": "system", "content": PLAN_TALIMAT}, {"role": "user", "content": icerik}]
    metin, sure, _ = modele_yazdir(mesaj, ayar, model)
    dolar = getattr(modele_yazdir, "son_dolar", 0.0) or 0.0
    try:
        d = _json_ayikla(metin)
    except (ValueError, json.JSONDecodeError):
        metin, sure2, _ = modele_yazdir(mesaj + [{"role": "assistant", "content": metin},
                                                 {"role": "user", "content": "Yalnız istenen JSON'u döndür."}], ayar, model)
        d, sure = _json_ayikla(metin), sure + sure2
        dolar += getattr(modele_yazdir, "son_dolar", 0.0) or 0.0
    for k in ("sorular", "kararlar", "sorunlar"):
        d.setdefault(k, [])
    d["hazir"] = bool(d.get("hazir")) or not d["sorular"]
    d.update(sure=sure, dolar=dolar, model=model)
    return d
