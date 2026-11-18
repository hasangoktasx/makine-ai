# Makine tasarım motoru (ürün adı henüz konmadı)

İhtiyaç cümlesinden teklife giden, yapay zekâ destekli makine tasarım ürünü. Kullanıcı Türkçe yazar;
yanıtlar, kod içindeki adlar ve üretilen belgeler Türkçedir.

Bu dosya, 18.11.2026'da proje Windows bilgisayardan MacBook'a taşınırken yazıldı (Windows makinede
16 GB RAM yetmedi). Önceki oturumların bağlamı buradadır; yeni oturum buradan devam eder.

## Kullanıcıyla çalışma kuralları

- Kullanıcı test etmez ("sen dene ben napıcam"). Her değişikliği kendin çalıştır, çıktıyı (PDF, ekran
  görüntüsü, model) kendin gör. Raporda neyi nasıl doğruladığını ve neyi doğrulayamadığını yaz.
- Kendi bulabileceğin şeyi sorma; karar ver, uygula. Yalnızca gerçekten kullanıcıda olan bilgi sorulur
  (gerçek fiyat, katalog, para ve sunucu kararı).
- Açık bir talimat verildiğinde ön envanter ve denetimle oyalanma. 18.11.2026'da GitHub'a taşıma
  sırasında ön kontrol komutlarını reddetti: "sen dediğimi yap, her şeyi yolla, kontrol etme ne var ne
  yok diye". (Benim yorumum: iş açıkken hız, ön denetimden önce gelir.)
- Bir şeyi göstermek gerekiyorsa kullanıcının kendi ekranında aç (`testler/ui_goster.py`, görünür Chrome).
- Canlı sunucu kuralı: sunucuya kurulum ve yazma kullanıcıdan geçer. Betiği hazırla, kullanıcı
  `! <tek satır>` ile çalıştırsın, sen salt-okunur doğrula. Parola girme (sudo, SSH, ekran), üretilen
  şifreyi ekrana basma. Salt-okunur SSH keşfi serbest. Sohbette onay verilse bile bu kural değişmez.

## Rakip ve isim kısıtı

Rakip: mechagenics.com'daki Mechairon (yazıdan CAD modeli üreten, alfa aşamasında ürün). İki ad da
TÜRKPATENT'te tescilli (2026/052659, 2026/055932). Ürün adında, logoda, arayüz ve belge metinlerinde
bu adları kullanma, benzetme. 17.11.2026'da patent kaydı bulunmadı; yayımlanmamış başvuru görünmez.

Kullanıcının hedefi: "aynısını değil, en ilerisini yapıp önüne geçmek". Kullanıcının çevresi sanayi
bölgesi; gerçek atölyelere, kataloglara, fiyatlara erişimi var.

## Strateji kararları (kullanıcıya anlatıldı, itiraz gelmedi)

- Yeni bir CAD programı yapmıyoruz. Çıktı STEP, DXF, PDF olarak mevcut CAD'lerde açılır.
- Zincir: ihtiyaç cümlesi → mühendislik hesabı → parça seçimi → 3B model → bağımsız denetim ve kendini
  düzeltme → malzeme listesi → maliyet → teklif.
- Ürün aileleri "paket" olarak eklenir (`paketler/`). İlk paket zincir tahrikli rulolu konveyör.
- Üstünlük: rakibin çıktısı çizimde bitiyor; bizimki teklif ve imalat dosyasında bitiyor ve sahadan
  gelen gerçek veriyle besleniyor.
- Dil katmanı ücretli API kullanmaz; yerel ya da kendi sunucumuzdaki ücretsiz model (kullanıcının isteği).

## Kurulum ve çalıştırma

macOS (bu adımlar Windows'ta yazıldı, Mac'te henüz denenmedi):

```sh
git clone https://github.com/hasangoktasx/makine-ai.git && cd makine-ai
python3 -m venv .venv                       # Python 3.11–3.14; CAD çekirdeğinin macOS tekerleği bu sürümlerde var
.venv/bin/pip install -r requirements.txt
.venv/bin/python calistir.py ornekler/konveyor-koli.json    # sonuç: cikti/konveyor-koli/
./baslat.sh                                 # web arayüzü: http://127.0.0.1:8770
```

Windows: aynı komutlar `.venv\Scripts\python` ile; arayüz için `baslat.cmd`.

`konveyor-koli` örneğinin Windows'taki sonucu (taşıma sonrası karşılaştırma için): 3 tur, 21/21 denetim
geçti, 91 parça, 382,4 kg; rulo Ø60x2, adım 125, yan profil UPN 100, ayak 60x60x3, motor 0,18 kW, i=40.
Tasarım yaklaşık 5 sn, çıktılar yaklaşık 4 sn sürüyordu.

## Dil modeli

- `ayarlar.json` → `ollama-ssh`: belediye sunucusundaki Ollama (`stok-llm` konteyneri, GPU yok,
  `qwen3:8b`). İstek `ssh … curl` ile taşınır; cümle başına 17–35 sn. Bu Ollama başka bir projenin
  (STOK); ona yalnızca çıkarım isteği atılır, ayarı değiştirilmez.
- Mac'ten bu yolun çalışması için Mac'in SSH açık anahtarının sunucuda yetkili olması gerekir. Bu
  sunucuya yazmadır; kullanıcı yapar.
- Seçenek: Mac'te yerel Ollama varsa `ayarlar.json` içinde `"saglayici": "ollama"`,
  `"adres": "http://127.0.0.1:11434"`. Kullanıcı istemeden kurma.
- Formla tasarım (`/api/tasarla`, arayüzde "Bu değerlerle tasarla") dil modeli gerektirmez.
- Birim çevirisini model değil kod yapar (`anla.py`): model sayı + birim döndürür. Model "100 cm"yi
  10000 mm yaptığı için böyle kuruldu.
- Sunucu `.236` 16 vCPU / 48 GB'a yükseltilecek (sağlayıcıdan bekleniyor); sonra hız yeniden ölçülecek.

## Dosya haritası

| Dosya | İş |
|---|---|
| `calistir.py` | Komut satırı: `calistir.py ornekler/<istek>.json` → `cikti/<ad>/` |
| `anla.py` | Cümle → sayılar; `ALANLAR` sınırları, eksik bilgiyi uydurmaz sorar; değişiklik kipi diğer alanları korur |
| `sunucu.py` | Yerel web sunucusu (stdlib, yalnız 127.0.0.1:8770): `/api/anla`, `/api/tasarla`, `/api/alanlar`, `/cikti/…` |
| `arayuz.html` | Tek sayfa arayüz; three.js görüntüleyici (CDN'den yüklenir, internet ister) |
| `ayarlar.json` | Dil modeli bağlantısı |
| `fiyatlar.json` | ÖRNEK birim fiyatlar ve işlem süreleri; gerçek değil |
| `cekirdek/motor.py` | Tasarım döngüsü: seç → hesapla → modelle → denetle → düzelt. Hesap kaldıysa model kurulmadan düzeltilir |
| `cekirdek/denetim.py` | Paketten bağımsız geometri denetimi: ortak hacim (çakışma), zemine bağlanmayan parça, zarf |
| `cekirdek/katalog.py` | UPN, kutu profil, rulo, motor tabloları |
| `cekirdek/cikti.py` | STEP, GLB, malzeme listesi, maliyet, kesim listesi, `rapor.json` |
| `cekirdek/teknik_resim.py` | Gizli çizgi ayıklamalı görünüşler, A3 genel görünüş, görünüş DXF, lazer DXF |
| `cekirdek/sayfa.py` | Kâğıt soyutlaması; aynı içerik SVG ve PDF. Türkçe harf için Arial TTF arar |
| `cekirdek/teklif.py` | A4 teklif PDF |
| `paketler/rulolu_konveyor.py` | İlk ürün ailesi |
| `testler/` | API ve arayüz testleri |
| `cikti/` | Üretilen dosyalar. Windows'taki deneme çıktıları depoda; yeni çıktılar git'e girmez |

Bir paketin sağladıkları: `AD`, `VARSAYIMLAR`, `ilk_secim(istek)`, `hesapla(istek, s)` (içinde
`denetimler` listesi), `modelle(istek, s, h)` → `Parca` listesi, `duzelt(s, kalan, girisimler)` →
yapılan değişikliğin metni ya da `None`, `secim_ozeti(s)`, `olcu_denetimi`, `ek_kalemler`, `iscilik`,
`resim_bilgisi`, `kesim_notlari`.

## Test

- Komut satırı: `calistir.py ornekler/konveyor-koli.json` ve `ornekler/konveyor-agir.json` (800 kg palet;
  Ø89 rulo, UPN 140, Ø40 tahrik miline 7 turda varır).
- API: sunucu açıkken `testler/api_test.py` (dil modeline ulaşım ister).
- Arayüz: `testler/ui_test2.py` (yalnız form, dil modeli gerekmez), `testler/ui_test.py` (uçtan uca),
  `testler/ui_goster.py` (görünür pencerede gösterim). Playwright `channel="chrome"` ile kurulu Chrome'u
  kullanır. Ekran görüntüleri `testler/ui/` altına yazılır; bak, sonra karar ver.
- Claude-in-Chrome eklentisi başka bir bilgisayardaki tarayıcıya bağlı olabilir ve yerel 127.0.0.1'e
  ulaşamaz. Yerel arayüz için Playwright kullan.

## Durum: v1 (18.11.2026)

Çalışan: cümleden tasarım, "yüksekliği 100 cm yap" türü değişiklik (yalnız istenen alan değişir), formla
tasarım, kendini düzeltme döngüsü, 21 denetim, STEP, A3 teknik resim (PDF/SVG), görünüş ve lazer DXF,
kesim listesi, malzeme listesi, teklif PDF, web arayüzü.

Kullanıcının 18.11.2026 değerlendirmesi: "demo olarak iyi ama canlıya alıp zaten piyasada çıkmış bir
şirket için o kadar da iyi değil, biz çok daha iyisini yapabiliriz." Yani sıradaki iş cila değil, sıçrama.

Kodu ve çıktıları yeniden okuyunca gördüğüm "demo" kalan yerler:

1. Model şematik: rulo düz silindir, redüktör küp, motor silindir. Zincir, zincir dişlisi, yatak gövdesi,
   cıvata, muhafaza çizilmiyor. Makineci bakınca oyuncak görür.
2. Tek ürün ailesi var.
3. Tek bir genel görünüş resmi var. Parça imalat resmi, delik tablosu, kaynaklı grup resmi yok.
4. "Kendini düzeltme" tek adımlık bir merdiven; en iyiyi aramıyor, seçenek sunmuyor.
5. Fiyatlar örnek; teklifte firma ve müşteri alanları boş, numara ve revizyon yok.
6. Uygulama tek kullanıcılı yerel sayfa: proje listesi, geçmiş, kalıcı kayıt, ayar ekranı, canlı ilerleme yok.
   Cümleyi anlamak 17–35 sn sürüyor.
7. Hesap sadeleştirilmiş (ruloların üçte ikisi taşır, basit kiriş); formüllü hesap raporu yok, zincir
   boyutlandırılmıyor.
8. Canlıya alma yok: oturum, çok kullanıcı, iş kuyruğu, kurulum paketi.

## Sıradaki iş: v2 (önerdiğim sıra)

A. Tasarım uzayını tarama. Rulo × adım × yan profil × ayak × açıklık birleşimlerinin hepsi yalnız hesapla
   (milisaniyeler) denenir, geçerli olanlar geometri kurulmadan maliyetlendirilir, kullanıcıya üç seçenek
   sunulur: en ucuz, en hafif, en sağlam. Model yalnız seçilen için kurulur. Yazıdan model üreten bir
   araç bunu yapamaz.
B. Standart parça kütüphanesi ve gerçekçi model: ISO 606 zincir ve dişli, flanşlı yatak gövdesi, IEC 60072
   motor gövdeleri, redüktör kataloğu, cıvata, zincir muhafazası, ayar ayağı. Zincir çekme kontrolü.
C. İmalat dosyası: her imal parça için ölçülü resim ve delik tablosu, 6 m boydan profil kesim optimizasyonu
   (kaç boy alınacak, fire yüzdesi), formüllü hesap raporu, hepsi tek ZIP.
D. Uygulama kabuğu: projeler ve revizyonlar (SQLite), firma, müşteri ve fiyat ayarları arayüzden (Excel'den
   içe aktarma), kural tabanlı anında Türkçe çözümleyici (dil modeli yalnız belirsiz cümlede), canlı
   ilerleme, arayüzün baştan tasarımı.
E. İkinci ürün ailesi (bantlı konveyör ya da çelik platform); paket mimarisinin kanıtı.
F. Canlıya alma: oturum, çok kullanıcı, iş kuyruğu, Docker. Sağlayıcıdan istenen ek sanal makine gelince
   kurulur; sunucu kuralı geçerlidir.

Kullanıcıdan beklenenler (sor ama işi bunlara bağlama): gerçek alış fiyatları ve kataloglar, karşılaştırma
için bir atölyenin gerçek eski teklifi, hesap kurallarına bir makine mühendisinin bakması.

## Öğrenilenler

- İçinde `'''` geçen Python kodunu bash heredoc ile çalıştırma; dosyaya yaz, öyle çalıştır.
- Türkçe metni Windows'ta curl ile gönderme (cp1254 gidiyor); Python `urllib` kullan.
- CAD çekirdeği RAM yer; sunucu aynı anda tek tasarım kurar (kilit var).
- Arayüzde `[hidden]` özniteliği flex kuralıyla eziliyordu; `[hidden]{display:none!important}` satırını koru.
- 3B görünümde kamera modelin sınır küresine göre yerleşir; elle uzaklık verme.
- `sunucu.py` yalnız 127.0.0.1'i dinler; ağa açma kararı kullanıcınındır.
