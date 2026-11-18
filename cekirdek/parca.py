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

    def agirlik(self) -> float:
        if self.kutle is not None:
            return self.kutle
        return self.sekil.volume * K.RHO_CELIK
