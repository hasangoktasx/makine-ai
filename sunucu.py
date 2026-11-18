"""Tasarım motorunun yerel web arayüzü.

Çalıştırma: .venv/Scripts/python sunucu.py   ->  http://127.0.0.1:8770
Yalnızca bu bilgisayardan erişilir (127.0.0.1).
"""
import datetime
import importlib
import json
import mimetypes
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
from cekirdek import cikti, motor  # noqa: E402

PORT = 8770
KILIT = threading.Lock()          # CAD çekirdeği aynı anda tek tasarım kurar
mimetypes.add_type("model/gltf-binary", ".glb")
mimetypes.add_type("image/vnd.dxf", ".dxf")
mimetypes.add_type("model/step", ".step")


def tasarla(degerler, cumle):
    eksik, hata = anla.dogrula(degerler)
    if eksik or hata:
        return dict(tamam=False, eksik=eksik, hata=hata)
    ad = "tasarim-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    istek = anla.istege_cevir(cumle or "Formdan girilen değerler", degerler, ad=ad)
    paket = importlib.import_module(f"paketler.{istek['paket']}")
    fiyat = json.loads((KOK / "fiyatlar.json").read_text(encoding="utf-8"))
    gunluk = []
    with KILIT:
        t0 = time.time()
        sonuc = motor.tasarla(paket, istek, yaz=gunluk.append)
        t1 = time.time()
        rapor = cikti.yaz(sonuc, paket, KOK / "cikti" / ad, fiyat)
    rapor["sure"] = dict(tasarim=round(t1 - t0, 1), cikti=round(time.time() - t1, 1))
    return dict(tamam=True, rapor=rapor, klasor=f"cikti/{ad}/")


class Istek(BaseHTTPRequestHandler):
    server_version = "TasarimMotoru/0.2"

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
        if yol == "/api/alanlar":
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
                v, eksik, hata = anla.anla(veri["cumle"], veri.get("mevcut"))
                return self._json(dict(degerler=v, eksik=eksik, hata=hata, sure=round(time.time() - t0, 1)))
            if self.path == "/api/tasarla":
                return self._json(tasarla(veri["degerler"], veri.get("cumle", "")))
            self.send_error(404)
        except Exception as e:  # arayüze okunur bir hata dönsün
            traceback.print_exc()
            self._json(dict(sunucu_hatasi=f"{type(e).__name__}: {e}"), 500)


if __name__ == "__main__":
    print(f"Tasarım motoru hazır: http://127.0.0.1:{PORT}   (durdurmak için Ctrl+C)")
    ThreadingHTTPServer(("127.0.0.1", PORT), Istek).serve_forever()
