from dataclasses import dataclass

from . import katalog as K


@dataclass
class Parca:
    ad: str                      # montaj ağacındaki tekil ad (ASCII)
    sekil: object                # build123d katısı
    tur: str                     # profil | sac | satinalma
    tanim: str                   # malzeme listesi satırı (aynı tanım = aynı kalem)
    kutle: float | None = None   # None ise hacim x çelik yoğunluğu
    renk: tuple = (0.62, 0.64, 0.67)
    boy: float | None = None     # kesim boyu, mm
    fiyat: str | None = None     # fiyat tablosundaki anahtar (satın alma kalemleri)
    # Ayrıntılı şeklin (dişler, bakla konturu, soğutma kanatları) sade karşılığı. Çakışma denetimi ve
    # teknik resim görünüşleri bunu kullanır; STEP ve 3B görünüm ayrıntılı şekli. None ise şeklin kendisi.
    sade: object = None
    donanim: bool = False        # cıvata, pul, dübel: deliğine göre yerleştirilir, çakışma testine girmez
    lazer: bool = True           # sac parça düz plaka mı (lazer konturu çıkarılır); bükümlü sacda False
    olcu: object = None          # ölçü denetiminin baktığı gövde (ör. dişlisiz rulo borusu)
    grup: str = ""               # alt montaj adı (montaj ağacı): "Şase", "Tahrik grubu", "Ceket"...
    # Yüzey sınıfı: 3B görünüm gerçekçi malzemeyi buna göre seçer. boyali (renk parçanın rengi) | galvaniz |
    # celik (işlenmiş çıplak çelik) | siyah (karartılmış çelik) | aluminyum | paslanmaz | plastik | kaucuk | pirinc
    yuzey: str = "boyali"
    # Kaynaklı grup ipucu: bu parça adı bununla başlayan (değdiği) parçaya kaynaklıdır. Boşsa temas kuralı karar verir.
    kaynak: str = ""

    def kaba(self):
        return self.sade if self.sade is not None else self.sekil

    def agirlik(self) -> float:
        if self.kutle is not None:
            return self.kutle
        return self.sekil.volume * K.RHO_CELIK
