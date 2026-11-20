"""Tasarım motorunun yerel web arayüzü.

Çalıştırma: ./baslat.sh (Windows: baslat.cmd)   ->  http://127.0.0.1:8770
Yalnızca bu bilgisayardan erişilir (127.0.0.1). Kapı PORT ortam değişkeniyle değiştirilebilir (testler için).

/api/paketler tasarlanabilen ürün aileleri: adı, örnek cümlesi, alanları
/api/anla     cümleyi bir aileye yönlendirir ve alanlarına çevirir
/api/tara     değerlerden tasarım uzayını tarar (model kurmaz), seçenekleri ve adayları döndürür (taramalı aile)
/api/tasarla  bir seçeneği ya da numarası verilen adayı (taramasız ailede doğrudan tasarımı) kurar, denetler, yazar
"""
import collections
import datetime
import json
import mimetypes
import os
import pathlib
import sys
import threading
import time
import traceback
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KOK = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(KOK))
sys.stdout.reconfigure(encoding="utf-8")

import anla  # noqa: E402
from cekirdek import cikti, motor, tarama  # noqa: E402
from cekirdek import paket as P  # noqa: E402

PORT = int(os.environ.get("PORT", 8770))
KILIT = threading.Lock()          # CAD çekirdeği aynı anda tek tasarım kurar
TARAMALAR = collections.OrderedDict()   # ad -> tarama oturumu (son 12 istek)
mimetypes.add_type("model/gltf-binary", ".glb")
mimetypes.add_type("image/vnd.dxf", ".dxf")
mimetypes.add_type("model/step", ".step")


def _fiyat():
    return json.loads((KOK / "fiyatlar.json").read_text(encoding="utf-8"))


def _oturum(kod, degerler, cumle, ad=None):
    """Değerlerin tasarım oturumu. Aynı aile ve değerlerle daha önce açılmışsa onu verir.

    (oturum, None) ya da (None, hata yanıtı) döndürür."""
    try:
        paket = P.yukle(kod)
    except KeyError as e:
        return None, dict(tamam=False, eksik=[], hata=[e.args[0]])
    degerler = {a: degerler.get(a) for a in paket.ALANLAR}
    notlar = P.tamamla(paket, degerler)
    eksik, hata = P.dogrula(paket, degerler)
    if eksik or hata:
        return None, dict(tamam=False, eksik=eksik, hata=hata)
    anahtar = json.dumps([kod, degerler], sort_keys=True)
    o = TARAMALAR.get(ad)
    if o and o["anahtar"] == anahtar:
        return o, None
    ad = "tasarim-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    while ad in TARAMALAR:
        ad += "x"
    istek = anla.istege_cevir(cumle or "Formdan girilen değerler", degerler, ad=ad, paket=kod)
    fiyat = _fiyat()
    o = dict(ad=ad, kod=kod, anahtar=anahtar, istek=istek, paket=paket, fiyat=fiyat, kurulan={}, notlar=notlar,
             tarama=tarama.tara(paket, istek, fiyat) if hasattr(paket, "secenek_uzayi") else None)
    TARAMALAR[ad] = o
    while len(TARAMALAR) > 12:
        TARAMALAR.popitem(last=False)
    return o, None


def tara(kod, degerler, cumle):
    o, hata = _oturum(kod, degerler, cumle)
    if hata:
        return hata
    return dict(tamam=True, ad=o["ad"], paket=kod, notlar=o["notlar"],
                tarama=tarama.ozet(o["tarama"], hepsi=True) if o["tarama"] else None)


def tasarla(kod, degerler, cumle, ad=None, secenek=None, aday=None):
    o, hata = _oturum(kod, degerler, cumle, ad)
    if hata:
        return hata
    paket, istek, tr = o["paket"], o["istek"], o["tarama"]
    if tr is None:                               # taraması olmayan aile: seçimi paket yapar, doğrudan kurulur
        with KILIT:
            if "dogrudan" in o["kurulan"]:
                return o["kurulan"]["dogrudan"]
            t0 = time.time()
            if hasattr(paket, "sec"):
                sonuc = motor.tasarla_dogrudan(paket, istek, yaz=lambda *_: None)
            else:
                sonuc = motor.tasarla(paket, istek, yaz=lambda *_: None)
            t1 = time.time()
            rapor = cikti.yaz(sonuc, paket, KOK / "cikti" / o["ad"], o["fiyat"])
            rapor["sure"] = dict(tasarim=round(t1 - t0, 1), cikti=round(time.time() - t1, 1))
            yanit = dict(tamam=True, ad=o["ad"], paket=kod, notlar=o["notlar"], rapor=rapor, tarama=None,
                         klasor=f"cikti/{o['ad']}/")
            o["kurulan"]["dogrudan"] = yanit
        return yanit
    if not tr["adaylar"]:
        return dict(tamam=False, eksik=[], hata=[], ad=o["ad"], paket=kod, notlar=o["notlar"],
                    kapanmiyor=tr["en_yakin"], tarama=tarama.ozet(tr, hepsi=True))
    if aday is not None and not (isinstance(aday, int) and 0 <= aday < len(tr["adaylar"])):
        return dict(tamam=False, eksik=[], hata=[f"Aday {aday} taramada yok"])
    with KILIT:
        # Kart olarak sunulan aday, haritadan numarasıyla istense de kendi seçeneği olarak kurulur
        kart = next((k for k in tr["secenekler"] if (k["no"] == aday if aday is not None else secenek in k["kodlar"])),
                    None if aday is not None else tr["secenekler"][0])
        alt = kart["kod"] if kart else f"aday-{aday}"
        if alt in o["kurulan"]:
            return dict(o["kurulan"][alt], tarama=tarama.ozet(tr, hepsi=True))
        t0 = time.time()
        _, sonuc = motor.tasarla_taramali(paket, istek, o["fiyat"], kod=kart["kod"] if kart else None,
                                          no=None if kart else aday, hazir=tr, yaz=lambda *_: None)
        t1 = time.time()
        rapor = cikti.yaz(sonuc, paket, KOK / "cikti" / o["ad"] / alt, o["fiyat"])
        rapor["sure"] = dict(tasarim=round(t1 - t0, 1), cikti=round(time.time() - t1, 1))
        yanit = dict(tamam=True, ad=o["ad"], paket=kod, notlar=o["notlar"], rapor=rapor,
                     klasor=f"cikti/{o['ad']}/{alt}/")
        o["kurulan"][alt] = yanit
    return dict(yanit, tarama=tarama.ozet(tr, hepsi=True))


SERBEST_KILIT = threading.Lock()    # dil modeli aynı anda tek tarif yazar (işlemcide çalışıyor)


def serbest_planla(cumle, cevaplar, tur=1):
    from cekirdek import serbest
    with SERBEST_KILIT:
        return dict(tamam=True, **serbest.planla(cumle, cevaplar, tur=tur))


def serbest_tasarla(cumle, tur=3, kararlar=None):
    """Hazır ailesi olmayan istek: dil modeli tarif yazar, sistem kurar ve denetler, gerekirse düzelttirir."""
    from cekirdek import serbest
    ad = "serbest-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    klasor = KOK / "cikti" / ad
    t0 = time.time()
    if kararlar:
        cumle = cumle + "\n\nKULLANICI KARARLARI (kesin):\n" + "\n".join("- " + k for k in kararlar)
    with SERBEST_KILIT:
        kayit = serbest.tasarla(cumle, ad=ad, tur=tur, klasor=klasor, yaz=lambda *_: None)
    turlar = [dict(tur=k["tur"], model_sure=k["model_sure"], basarili=bool(k["sonuc"].get("basarili")),
                   sorun=k["sonuc"].get("hata") or "; ".join(k["sonuc"].get("kalan", []))) for k in kayit]
    model = kayit[0]["model"] if kayit else None
    son = kayit[-1]["sonuc"] if kayit else {}
    if son.get("karar_gereken") and not son.get("basarili"):
        return dict(tamam=False, model=model, turlar=turlar, sure=round(time.time() - t0), karar_gereken=son["karar_gereken"],
                    hata=["Bazı hesaplar tutmadı; nasıl çözüleceğine siz karar verin."])
    if not (kayit and kayit[-1]["sonuc"].get("basarili")) or not (klasor / "rapor.json").exists():
        return dict(tamam=False, model=model, turlar=turlar, sure=round(time.time() - t0),
                    hata=[f"Yapay zekâ {len(kayit)} denemede denetimden geçen bir model kuramadı."])
    rapor = json.loads((klasor / "rapor.json").read_text(encoding="utf-8"))
    rapor["sure"] = dict(tasarim=round(sum(t["model_sure"] for t in turlar)), cikti=kayit[-1]["sonuc"].get("sure_cikti", 0))
    return dict(tamam=True, ad=ad, paket="serbest", model=model, turlar=turlar, rapor=rapor, tarama=None,
                klasor=f"cikti/{ad}/", sure=round(time.time() - t0), uyarilar=son.get("uyarilar") or [])


class Istek(BaseHTTPRequestHandler):
    server_version = "TasarimMotoru/0.3"

    def log_message(self, *a):
        pass

    def _json(self, veri, kod=200):
        govde = json.dumps(veri, ensure_ascii=False).encode("utf-8")
        self.send_response(kod)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(govde)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(govde)

    def _dosya(self, yol):
        try:
            veri = yol.read_bytes()
        except OSError:
            self.send_error(404)
            return
        tur = mimetypes.guess_type(yol.name)[0] or "application/octet-stream"
        if tur.startswith("text/") or tur in ("application/json", "image/svg+xml"):
            tur += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", tur)
        self.send_header("Content-Length", str(len(veri)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(veri)

    def do_GET(self):
        yol = urllib.parse.unquote(self.path.split("?")[0])
        if yol in ("/", "/index.html"):
            return self._dosya(KOK / "arayuz.html")
        if yol == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        if yol == "/api/paketler":
            return self._json([P.tanit(kod, m) for kod, m in P.hepsi()])
        if yol == "/api/alanlar":                # eski arayüz için: konveyörün alanları
            return self._json({a: dict(ad=t[0], alt=t[1], ust=t[2], zorunlu=t[3]) for a, t in anla.ALANLAR.items()})
        if yol.startswith("/cikti/"):
            hedef = (KOK / yol.lstrip("/")).resolve()
            if (KOK / "cikti").resolve() in hedef.parents and hedef.is_file():
                return self._dosya(hedef)
        self.send_error(404)

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
            veri = json.loads(self.rfile.read(n) or b"{}")
            if self.path == "/api/anla":
                t0 = time.time()
                s = anla.coz(veri["cumle"], veri.get("mevcut"), veri.get("paket"))
                return self._json(dict(s, sure=round(time.time() - t0, 1)))
            if self.path == "/api/plan":
                return self._json(serbest_planla(veri["cumle"], veri.get("cevaplar") or [], int(veri.get("tur", 1))))
            if self.path == "/api/serbest":
                return self._json(serbest_tasarla(veri["cumle"], int(veri.get("tur", 3)), veri.get("kararlar")))
            kod = veri.get("paket") or anla.KONVEYOR
            if self.path == "/api/tara":
                return self._json(tara(kod, veri["degerler"], veri.get("cumle", "")))
            if self.path == "/api/tasarla":
                return self._json(tasarla(kod, veri["degerler"], veri.get("cumle", ""), veri.get("ad"),
                                          veri.get("secenek"), veri.get("aday")))
            self.send_error(404)
        except Exception as e:  # arayüze okunur bir hata dönsün
            traceback.print_exc()
            self._json(dict(sunucu_hatasi=f"{type(e).__name__}: {e}"), 500)


if __name__ == "__main__":
    print(f"Tasarım motoru hazır: http://127.0.0.1:{PORT}   (durdurmak için Ctrl+C)")
    ThreadingHTTPServer(("127.0.0.1", PORT), Istek).serve_forever()
