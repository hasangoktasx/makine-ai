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
- Kendiliğinden pencere ya da tarayıcı açma, Claude-in-Chrome kullanma (18.11.2026: "milletin ekranında
  açıyorsun"). Ekran denetimi başsız Playwright ile; kullanıcıya adresi yaz, kendisi açsın.
- Canlı sunucu kuralı: sunucuya kurulum ve yazma kullanıcıdan geçer. Betiği hazırla, kullanıcı
  `! <tek satır>` ile çalıştırsın, sen salt-okunur doğrula. Parola girme (sudo, SSH, ekran), üretilen
  şifreyi ekrana basma. Salt-okunur SSH keşfi serbest. Sohbette onay verilse bile bu kural değişmez.

## Öncelik (kullanıcı kararı, MacBook'a taşımanın ertesi günü)

"Çizim ve modelleme bizim şu an işimiz ... sahadaki gibi olması lazım." Fiyat ve teklif ayrı, modüler bir
program olarak sonraya kaldı ("onu boşver"); maliyet kodu çalışır durumda tutuluyor ama geliştirilmiyor.
Şimdiki iş modelin ve çizimin sahadaki gerçek makine düzeyinde olması. Kullanıcının bu yöndeki fikirleri:
atölyedeki bütün katalogların sisteme alınması; fotoğraf çekip yükleyince sistemin onu parçalara ayırması;
her makinenin nasıl yapıldığına dair internetteki verinin kullanılması. Katalog fotoğrafı ya da PDF'i
gelirse oturumda okuyup `cekirdek/katalog.py` tablolarına işle; ürünün içinde fotoğraftan içe aktarma
henüz yok.

Aynı gün ikinci uyarı: "sen direkt dışarısının 3d tasarımını yapıp bırakıyorsun ... bir nesneye tıklayınca
sadece onun içini dışını, bağlı olduğu parçaları görebilen bir şey lazım" ve "hâlâ para muhabbetine
takıyorsun kafanı". Yani: (1) raporlarda fiyat konuşma; (2) model kabuk olmayacak, parçaların İÇİ de
modellenecek (kullanıcının örnekleri: hava kanalı, su kanalı, ısıtma yerleri, vidalar); (3) arayüzde parça
bazında inceleme şart. İkisi de yapıldı (aşağıda); yeni ürün ailelerinde iç yapı baştan düşünülmeli.

## Rakip ve isim kısıtı

Rakip: mechagenics.com'daki Mechairon (yazıdan CAD modeli üreten, alfa aşamasında ürün). İki ad da
TÜRKPATENT'te tescilli (2026/052659, 2026/055932). Ürün adında, logoda, arayüz ve belge metinlerinde
bu adları kullanma, benzetme. 17.11.2026'da patent kaydı bulunmadı; yayımlanmamış başvuru görünmez.

Kullanıcının hedefi: "aynısını değil, en ilerisini yapıp önüne geçmek". Kullanıcının çevresi sanayi
bölgesi; gerçek atölyelere, kataloglara, fiyatlara erişimi var.

## Strateji kararları (kullanıcıya anlatıldı, itiraz gelmedi)

- Yeni bir CAD programı yapmıyoruz. Çıktı STEP, DXF, PDF olarak mevcut CAD'lerde açılır.
- Zincir: ihtiyaç cümlesi → bütün birleşimlerin hesapla taranması → seçenekler (fiyat, ağırlık, yük yedeği) →
  seçilenin 3B modeli → bağımsız denetim → malzeme listesi → maliyet → teklif.
- Ürün aileleri "paket" olarak eklenir (`paketler/`). İlk paket zincir tahrikli rulolu konveyör.
- Üstünlük: rakibin çıktısı çizimde bitiyor; bizimki teklif ve imalat dosyasında bitiyor ve sahadan
  gelen gerçek veriyle besleniyor.
- Dil katmanı ücretli API kullanmaz; yerel ya da kendi sunucumuzdaki ücretsiz model (kullanıcının isteği).

## Kurulum ve çalıştırma

macOS (taşımadan sonra MacBook'ta denendi: Python 3.12, arm64; `konveyor-koli` Windows'la aynı sonucu
verdi, teklif PDF'inde Türkçe harfler doğru). Claude Code korumalı alanında `python -m venv` pip'i
kuramıyor (`platform.mac_ver()` boş dönüyor); orada `uv venv --python 3.12 .venv` ve
`uv pip install --python .venv/bin/python -r requirements.txt` kullan:

```sh
git clone https://github.com/hasangoktasx/makine-ai.git && cd makine-ai
python3 -m venv .venv                       # Python 3.11–3.14; CAD çekirdeğinin macOS tekerleği bu sürümlerde var
.venv/bin/pip install -r requirements.txt
.venv/bin/python calistir.py ornekler/konveyor-koli.json    # tarar, seçenekleri yazar, ekonomiği kurar: cikti/konveyor-koli/ekonomik/
./baslat.sh                                 # web arayüzü: http://127.0.0.1:8770
```

Windows: aynı komutlar `.venv\Scripts\python` ile; arayüz için `baslat.cmd`.

`calistir.py` seçenekleri: `--secenek saglam|dengeli|agir|hafif|hepsi`, `--aday N`, `--yalniz-tara`,
`--merdiven` (v1'in adım adım düzelten eski yolu; çıktısı `cikti/<ad>/`).

`konveyor-koli` örneğinin beklenen sonucu (gerçekçi modelle): 11.340 birleşim, 2.064 geçerli (gerçek redüktör kataloğundan sonra; aşağıdaki seçenek rakamları ondan önce yazıldı, yeniden ölç). Seçenekler:
Ekonomik 99.889 TL ×1,59, Sağlam 115.023 TL ×2,04, Ağır hizmet 115.695 TL ×3,13. Ekonomik: 30/30 denetim,
281 parça, 349,1 kg; rulo Ø50x1.5, zincir 08B-1 z=14, adım 127, UPN 100, ayak 60x60x3, motor 0,18 kW,
NMRV 040 i=40. Mac'te tarama 1,6 sn, model ve denetim 9 sn, çıktılar 17 sn; STEP ve GLB yaklaşık 4 MB.
`--merdiven` bu pakette artık yok (paket yalnız taramayla çalışır).

## Cümleyi anlama

- Cümle önce kurallarla çözülür (`anla.kural_coz`): sayı + birim + yanındaki sözcük. Anında olur, dil
  modeli gerekmez. "6 metre boyunda" ve "boyu 6 metre" biçimleri, "40x60" yük ölçüsü, "saatte 600", "12 m/dk",
  "3 buçuk metre", "1,5 ton", değişiklik cümleleri ("yüksekliği 90 yap") çözülür; `testler/anla_test.py`.
- Dil modeline yalnız kuralların yerleştiremediği birimli bir ölçü kalırsa ya da hiçbir şey bulunamazsa
  gidilir. Ulaşılamazsa kuralların bulduğuyla devam edilir ve kullanıcıya not düşülür.
- "40x60" hangi yönde: biri konveyör genişliğine eşitse ya da yalnız biri genişliğe sığıyorsa o endir; ikisi
  de sığıyorsa ilki hareket yönü kabul edilir ve arayüzde uyarı notu çıkar. (Bu benim kabulüm; kullanıcıya
  sorulmadı.)
- Mac'ten sunucuya SSH 18.11.2026'da açıldı (`~/.ssh/config` içinde `cerbel-llm`; `ayarlar.json`daki çıplak adres
  de aynı anahtarı kullanır). Dil modeli yolu Mac'ten çalışıyor ama tek denemede 60 sn sürdü ve sayıları yazıyla
  verilen cümlede boyu ve genişliği yanlış çıkardı; kurallar ana yol.
- `ayarlar.json` → `ollama-ssh`: belediye sunucusundaki Ollama (`stok-llm` konteyneri, GPU yok,
  `qwen3:8b`). İstek `ssh … curl` ile taşınır; cümle başına 17–35 sn. Bu Ollama başka bir projenin
  (STOK). 18.11.2026'da kullanıcı kararı: "STOK'u boşver, dokunsun"; konteynerin sınırları
  yükseltilebilir, model eklenebilir (`kur/llm_kur.sh`). Sunucuya yazma yine kullanıcının çalıştırdığı betikle olur.
- Seçenek: Mac'te yerel Ollama varsa `ayarlar.json` içinde `"saglayici": "ollama"`,
  `"adres": "http://127.0.0.1:11434"`. Kullanıcı istemeden kurma.
- Formla tasarım (`/api/tasarla`, arayüzde "Bu değerlerle tasarla") dil modeli gerektirmez.
- Birim çevirisini model değil kod yapar (`anla.py`): model sayı + birim döndürür. Model "100 cm"yi
  10000 mm yaptığı için böyle kuruldu.
- Sunucu `.236` artık 16 vCPU / 48 GB.

## Sunucuda çalıştırma (.236, 18.11.2026'da kuruldu)

- Program sunucuda `~/makine-ai` içinde, `makine-ai.service` kullanıcı servisi olarak çalışır (yalnız
  127.0.0.1:8770, sunucu açılınca kendiliğinden başlar). sudo kullanılmadı: `uv` kullanıcı klasöründe, CAD
  çekirdeğinin istediği `libGL` ve benzeri kitaplıklar `apt-get download` ile `~/makine-ai/.lib` içine açıldı
  (`LD_LIBRARY_PATH`).
- Kod değişince kullanıcı çalıştırır: `! ~/Desktop/makine-ai/kur/sunucuya_kur.sh` (rsync + kurulum + yeniden
  başlatma; `cikti/` ve sunucunun kendi `ayarlar.json`ı korunur). Depo değil, Mac'teki çalışma kopyası gider.
- Açmak için: `./uzak.sh` (SSH tüneli, Mac'te `http://127.0.0.1:8780`). Ağa açık değil; arayüzde oturum yok.
- Sunucudaki `ayarlar.json` Ollama'ya doğrudan yerel adresten sorar (`saglayici: ollama`).
- Sunucu Mac'ten yavaş: koli örneğinde tarama 3,8 sn (Mac 1,7), model ve denetim 22 sn (Mac 9,5). Sonuçlar
  birebir aynı (2.064 geçerli aday, aynı seçenekler, 281 parça).
- Doğrulamayı dosya yazmadan yap: betiği `ssh cerbel-llm '... python -' < betik.py` ile, `cikti.yaz` çağırmadan.

## 18.11.2026 gece: sistem konveyöre bağlı olmaktan çıktı, ekran ve çizim yenilendi

Kullanıcı sunucudaki sürümü deneyince: "yapay zekâ olduğu çok belli, Solid'de AutoCAD'de böyle değil",
"ekranı göremiyorum, çok kasıyor", "çıktılar doğru değil", "sistem anca bant yapıyor, her şeyi yapması lazım".
Sorunca dördünü de işaretledi (3B görüntü, makine tasarımı, teknik resim ve dosyalar, ekrandaki yazılar), ama
"görünüm CAD programı gibi olsun demedim" dedi: ekran SolidWorks taklidi olmayacak; işin kendisi o düzeyde olacak.

- Aileler: `rulolu_konveyor` (taramalı), `karistirici_tank` (ısıtmalı ceketli karıştırıcılı tank; ceket su
  kanalı, daldırma rezistanslar, karıştırıcı, dalgakıran, gergi pimleri), `celik_masa` (yalnız `yapi` ile yazıldı).
  Ortak çekirdek: `cekirdek/paket.py` (aile kaydı, alan doğrulama), `cekirdek/cumle.py` (cümleyi aileye
  yönlendirme), `cekirdek/yapi.py` (yeni makineyi kısa betikle kurma). Taraması olmayan aile `sec(istek)` ile
  doğrudan kurulur. API: `/api/paketler`; `anla/tara/tasarla` `paket` alır. `parcalar.json`: `grup`, `yuzey`.
- Konveyör: hız ya da kapasite verilmezse 12 m/dk kabul edilir (not düşülür); istenen hız redüktör oranlarıyla
  ±%15 tutmazsa `hiz` denetimi kalır (önceden 1 m/dk istenince sessizce 4 m/dk çıkıyordu).
- Ekran (`arayuz.html`) baştan yazıldı: üstte istek satırı, solda ölçüler ve parça ağacı (gruplar, gizle/göster),
  ortada model, sağda seçili parça / tasarım / çizimler. Tık seçer, çift tık ya da "Ayır" yalnız o parçayı ve
  bağlı olanları bırakır; alt çubukta kesit tüm makineye ya da ayrılan parçaya uygulanır. Fiyat ekranda yok.
  `?ac=cikti/<ad>/<seçenek>/` kurulmuş tasarımı açar.
- Kasma nedeni: GLB'de her CAD yüzü ayrı ağdı (12 m hatta 21.605 çizim çağrısı). Görüntüleyici parça başına
  tek ağa birleştirir (730), kopyalar geometri paylaşır, ekran yalnız değişince çizilir.
- Teknik resim seti (`teknik_resim.py`, `gorunus.py`, `gizli.py`, `imalat_resmi.py`, `dxf_yaz.py`): çok sayfalı
  A3 PDF; genel montaj (birinci açı izdüşüm, kırık görünüş, ISO ölçü), montaj ve poz balonlu parça listesi,
  taramalı kesit A-A ve büyütülmüş detay, imal parça resimleri (delik tablosu), ISO 7200 tarzı antet, katmanlı DXF.
  Sayfa 1 `teknik_resim.svg`, diğerleri `teknik_resim_<n>.svg`. Bu iş yarıda bir kol tarafından yapıldı, kol
  istek sınırına takılıp durdu; çalışır durumda, gözle bakıldı ama son cila yapılmadı.
- Serbest yol (`cekirdek/serbest.py`): dil modelinin `yapi` için tarif yazması, kısıtlı çalıştırma, denetim,
  geri besleme. Sunucudaki `qwen3:14b` ile tek ölçüm: tur başına 3–4 dk, üç turda da başarısız. `gpt-oss:20b`
  `stok-llm` konteynerinin bellek sınırına sığmıyor. Bu yol daha güçlü model ya da GPU olmadan işe yaramaz.
- Testler: `testler/anla_test.py`, `tarama_test.py`, `tank_test.py`, `paket_test.py` (sunucusuz, hepsi TAMAM);
  `testler/ui_akis.py "<cümle>" <etiket>` (yeni ekranda uçtan uca), `testler/ui_bak.py cikti/<..>/ PARCA etiket`
  (kurulmuş tasarımı açar, seçer, ayırır, keser), `testler/ui_goster.py` (görünür pencerede gösterim).
  Eski ekranın testleri silindi.
- Referans: kullanıcının amcasının gerçek atölye resimleri (Tekla Structures, tonoz kiriş TK/2 ve aşıklar TAS/1–4)
  `ornekler/referans/` içinde (DXF'e çevrilmiş). DWG okumak için `dwg2dxf` (LibreDWG, brew ile kurulu).
  Çizim kalitesinin ölçütü bunlar. Sıradaki aday aile: tonoz çatı elemanları (kemer kiriş, aşık).

## 18.11.2026 gece (2): yapay zekâ ile serbest tasarım çalışır oldu

Kullanıcı: "dünyadaki her şey için makine türü olamaz", "benzin istasyonu yapılabilir seviyede olsun" (örnek
olarak; istenen genel yetenek). Kullanıcı kararı: ücretli API serbest; STOK'un Ollama konteynerine dokunulabilir.

- Ölçüm (`testler/serbest_olc.py`, dört test: raf, masa, tank, taşıma arabası):
  - Sunucudaki ücretsiz modeller (konteyner 34 GB / 14 çekirdeğe çıkarıldı, `kur/llm_kur.sh`): qwen3-coder:30b 0/4,
    nemotron-3-nano:30b tek cevap 13 dk ve kaldı. Ekran kartı olmadan bu yol olmuyor.
  - Eski yolla (model koordinat hesaplar) ücretli modeller de batırıyordu: raf havada, ayak sacın içinden geçiyor.
  - İlişkiyle kurma + kendiliğinden düzeltme gelince: Claude Sonnet 5.5 4/4 (7–14 sn, tasarım başına ~1,3 sent),
    DeepSeek V4 Pro 4/4 (~0,9 sent, 5 kat yavaş), Grok 4.7 4/4 (~6,6 sent). Varsayılan: Sonnet 5.5.
- OpenRouter: tek anahtarla bütün firmalar. Anahtar `~/.openrouter_anahtar` (depoda değil; kullanıcı sohbete
  yapıştırmıştı, yenilemesi önerildi). Hesapta 10 dolar sınırı var. `ayarlar.json` → `serbest_model`:
  `openrouter:firma/model`. Pahalı modelleri (GPT-6, Opus) kullanıcı istemedi: "param yetmez".
- `cekirdek/yapi.py` (Makine) ilişkileri: `kose_ayaklari`, `arasina`, `cevre_kusagi`, `raf`, `ustune_koy`; yapı:
  `aks`, `kolonlar`, `kiris`, `asiklar`, `kaplama` (kesit "hesapla" ise yükten seçilir, `m.hesaplar` denetime girer;
  kirişin yük genişliği modelden değil geometriden); birleşim: `kamali_gecme` (DIN 6885), `rulman_yatakla` (62xx,
  yuva açar), `civatali_baglanti`. `duzelt()`: ≤25 mm havada kalanı oturtur, ≤15 mm gömüleni kaldırır, içinden
  geçilen sacı kertir; her düzeltme rapora yazılır. `ekle(..., malzeme="beton")` yoğunluğu malzemeden alır.
- `cekirdek/yapisal.py`: IPE, HEA, HEB, kutu, dikdörtgen, boru; kesit özellikleri ölçüden hesaplanıyor ve katalogla
  birebir tuttu (IPE 220: 26,2 kg/m, Iy 2772 cm⁴). Kiriş (σ ≤ fy/1,5, sehim L/250), kolon (EN 1993 eğri b) seçimi.
  Yükler yaklaşık (kar 0,75 kN/m², rüzgâr 0,6 kN/m²); mühendis kontrolü gerekir.
- `cekirdek/standart_parca.py`: bd_warehouse (Apache 2.0) üstünden düz ve helis dişli, zincir dişlisi, kama, segman,
  o-ring, ISO cıvata, somun, pul.
- Ekranda hazır türe uymayan istek `/api/serbest`e gider (yapay zekâ kurar). Denenenler: benzin istasyonu kanopisi
  (HEA kolon, IPE kiriş, aşık, kaplama, beton adalar, pompalar; 19 sn), tek kademeli dişli kutusu (rulman, kama,
  cıvatalı kapak; 56 sn). Eksikler: kolon-kiriş birleşim plakaları, çaprazlar, serbest tasarımın Tekla tarzı resmi.
- Ekran kuralı: kendiliğinden pencere açma yok; `baslat.sh`/`uzak.sh` artık tarayıcı açmıyor.
- Kaynaklı grup (atölye) resimleri `cekirdek/montaj_resmi.py`: amcanın Tekla resimlerinin düzeni (işaret K/1, KR/1,
  AY/1, S/1..., adet, görünüş ve delik tablosu, P/1.. malzeme listesi: profil, malzeme, adet, boy, boya alanı, ağırlık,
  toplam; kaynak ve delik notları). Gruplama: değen imal parçalar; iki profil ayrı kalır (sahada birleşir); sac en
  geniş değdiği profile; iki parçaya değen cıvata varsa birleşim cıvatalıdır; mil, dişli, rulo, kama vb. kaynaklanmaz.
  Paket ipucu `Parca.kaynak`: "YAN_PROFIL" (adı bununla başlayan değdiği parçaya) ya da "*" (cıvatasız değdiği her
  imal parçaya: kaynaklı şase). Kolonlara başlık plakası eklendi; kiriş alt başlığından 4 cıvatayla bağlanır.
- Serbest tasarımda hesap: yapay zekâ kurduğu taşıyıcıların yükünü `m.yuk(parca, kg)` ve `m.dikme_yuku(parca, kg)`
  ile bildirir (SOZLUK'ta tasarım yükü tablosu var); hesap kalırsa denetim kalır ve model profili büyütür. Ek
  araçlar: `m.capraz` (X gergi; taşıt geçen açıklığa konmaz), `m.alin_saci`, `m.boru_dose`. İkinci test seti
  (`serbest_olc.py --set2`: merdivenli platform, palet rafı, boru köprüsü, koruma kafesi, asma kat) Sonnet ile 5/5
  (asma kat 3. turda), 35 sent. Eksikler: raf çerçevesinde çapraz, rafta ayak plakası, kafes kapısı menteşesi.

## 19.11.2026: önce sor, sonra kur; görerek denetim; hazır yapı araçları

Kullanıcı: "kullanıcı söylememeli, sistem düşünmeli; mantıksız bir şey varsa sormalı, şıklı ve şık dışı yazılabilen sorular
olmalı; istemezse olmamalı; yapay zekâ kendi kafasına göre iş yaparsa kimse kullanmaz". Ürün herkese satılacak (masa, ev,
benzin istasyonu), ürüne özel kalıp değil genel yetenek isteniyor. Rulman gibi standart parçalar: tür başına kalıp + tablo.

- Akış: hazır türe uymayan istek → `/api/plan` (`serbest.planla`): yapay zekâ sade dille en çok 5 soru/tur, şıklar + önerilen +
  "Diğer: kendim yazayım"; mantıksız noktaları "sorunlar"a yazar; 3. turda soru bitirir, kalanı önerilenle kararlaştırır.
  Kararlar `/api/serbest`e "KULLANICI KARARLARI (kesin)" olarak gider; tarif yazarken kararlarda olmayan büyük eleman eklenmez.
  Arayüz: `serbestTasarla`/`planSor`/`planYaz`/`planKur` (arayuz.html); test `testler/ui_soru.py`.
- Görerek denetim (`serbest.elestir`): geçen her tarifin üç çizgi görünüşü + parça özeti + sistemin hesapladıkları modele
  gösterilir; yalnız "kritik" sorunlar tarifi geri çevirir, "küçük"ler öneri. Çizgi görüntüden sayı tahmini yanıltıyordu;
  hesaplanan değerler metin olarak verilir, hazır araçların iç ayrıntısı sorgulanmaz.
- Hazır yapı araçları (yapi.py): `kose_ayaklari(..., taban_plakasi=True)`, `doseme` (çevre kirişi, hesaplı ara kiriş aralığı,
  sac kalınlığı; ayakları kendisi uzatır), `merdiven` (EN ISO 14122-3: limon lama, damalı basamak, taban plakası, korkuluk;
  2r+g≈630, eğim 30–45°), `korkuluk` (1100 mm, ara küpeşte, topuk sacı, açıklıklı). Platform isteği bunlarla 9 satır, 2 sn,
  3 sent; ilk denemede iki denetimden geçti. Ders: yapay zekâya geometriyi değil "ne nerede" kararını bırak.
- OpenRouter isteğinde `reasoning: {effort: medium}`; düşünme sınırsızken uzun karar listesinde boş cevap dönüyordu (90 sent yandı).
- `motor.py` zemin denetimi ± 0,5 mm (eğimli kesim yuvarlaması).
- Rulman kataloğu `cekirdek/veri/rulman_katalog.json` (SKF 17000 + NTN 2203/E; 20 seri, 390 satır: 60/62/63/618/619,
  72B/73B, 302/303/322, NU2/NU3, 222/223, NA49, 511/512, UCP/UCF/UCFL; ölçüler NTN ile 49 satırda tuttu). Seçim
  `cekirdek/rulman.py`: L10h = (C/P)^p·10⁶/(60n), istenen ömrü veren en hafif rulman. `m.rulman_yatakla(..., yuk, devir,
  tur)` bunu kullanır. Ayrıştırma betikleri ve PDF'ler oturumun geçici klasöründeydi (depoda değil).
- Hesap tutmazsa seçenek sorusu (yapi.py `_ekle_secenek`): rulman (makaralı / mili büyüt / kısa ömür), kiriş (güçlü profil /
  orta destek / yük sınırı), dikme (güçlü kesit / ortadan bağla). Hesap kendi seçeneklerini sonuçlarıyla hesaplar; tarif durur,
  `karar_gereken` ekrana soru olur, seçilen şıkkın `karar` metni kesin karar olarak yeniden kurulur.
- Tonoz çatı (yapi.py `_ekle_tonoz`): `kemer_kiris` (dairesel, uçları başlık plakasında yatay kesilir), `kemer_asiklari`,
  `kemer_kaplama`. Amcanın ölçüleriyle (8105 açıklık, 500 sehim) kemer açınımı 8187 çıktı; TK/2 resminin üst ölçü zincirinde de 8187 var.
- Makine elemanları `cekirdek/eleman.py` + `cekirdek/veri/makine_eleman_katalog.json` (Festo/Metalwork ISO 15552 Ø32–125,
  Parker ISO 6020-2 Ø25–200, ISO 4183 SPZ/SPA/SPB/SPC, HTD 5M/8M, taper bush, KTR ROTEX 14–90; kaynaklar dosyada):
  `pnomatik_sec/silindir` (içi modelli: boşluk, piston, mil, kapak), `hidrolik_sec/silindir`, `v_kasnak`, `triger_kasnak`,
  `kaplin_sec/kaplin`. Tarif ad alanında; SOZLUK'ta anlatıldı.
- Bağlantı hesapları `cekirdek/baglanti_hesap.py` (+ `testler/baglanti_test.py`): köşe kaynağı (EN 1993-1-8 yönlü/basit),
  cıvata grubu ve dışmerkez cıvata, kolon taban plakası + ankraj, tekil temel (zemin 150 kPa kabulü), TBDY 2018 eşdeğer deprem
  yükü. Hepsi tutmazsa kendi seçeneklerini üretir. İl tablosu (İstanbul, Tekirdağ, İzmir, Ankara SS/S1) [yaklaşık]: AFAD'dan
  doğrulanamadı; gerçek işte koordinattan SS/S1 verilmeli. `m.kolonlar(..., il=, ankraj=, ankraj_adet=, taban=)`: rüzgâr ile
  depremden büyüğü, taban plakası ve temel bloğu hesaplanır. Kanopi Tekirdağ'da: deprem rüzgârın 3 katı, M20 ankraj 4 adet
  yetmedi → soru "6 ankraj / büyük plaka"; 6 ankrajla geçti.
- Atölye resminde parça işaretleri (montaj_resmi.py `_parca_isaretleri`, `_capa`, `_Harita`): her liste satırı için görünüşte
  "P/2 HEA220" kutusu ve kılavuz çizgisi; nokta ışın testiyle görünür parçanın üstüne, kutular boş yere. Test
  `testler/montaj_resmi_test.py`. Kalan: üstü örtülü parçalar kesik çizgiye işaretlenir (alttan görünüş yok), küçük ölçekte sıkışma.
- Benzin istasyonu ekrandan uçtan uca (testler/ui_soru.py artık hesap sorularını da önerilenle cevaplar): 2 tur soru, 14 karar,
  tonoz kanopi 51 parça, 10/10 denetim. Bu turda düzeltilenler: kemer_kiris `tasma` (kolon dışına uzama); alın sacı kemerin
  alçak ucunu da örter, `oluk=True, inis=kolonlar` oluk ve iniş borusu; kaplama aşık üstünün teğet yükselmesi kadar yukarıda,
  uçta 20 mm saçak; en dış aşık kemerin düşey kesik ucunu geçmez; aks sırası SOZLUK'ta. serbest.tasarla: düzeltme turları
  sağlam tasarımı bozarsa görsel denetimden önceki sağlam tarife dönülür, itirazlar ekranda uyarı olur. Ders: görsel
  eleştiri isteğe uymayan ayrıntı için yapay zekâyı araçsız parça eklemeye itiyor; araç yoksa bozuyor.
  Kalan: iniş borusu kolonun içinde değil yanında; pompa adaları yapay zekâ isterse ekleniyor.
- Sırada: kanopi/istasyon için aynı türden araçlar
  (kolon-kiriş çerçevesi zaten var), sunucuya kurulum.

## 19.11.2026 kapanış: Mac'teki kopya silindi

Kullanıcı isteğiyle bütün program GitHub'a (gizli depo `hasangoktasx/makine-ai`, dal `main`) gönderildi, Mac'teki
`~/Desktop/makine-ai` silindi. Kod artık yalnız burada ve `.236` sunucusundaki `~/makine-ai` kopyasında.
- Yeniden çalışmak için: `git clone https://github.com/hasangoktasx/makine-ai.git`, sonra `uv venv --python 3.12 .venv`
  ve `uv pip install --python .venv/bin/python -r requirements.txt` (Playwright testleri için `playwright` + Chrome).
- Depoya girmeyenler: `cikti/` (641 MB üretilmiş çıktı; yeniden üretilir), `testler/ui/` ekran görüntüleri, `.venv`.
  `cikti/_tarif/*.py` (elle ve yapay zekâyla yazılmış tarifler, deneme malzemesi) zorla eklendi.
- OpenRouter anahtarı depoda değil: Mac'te `~/.openrouter_anahtar`, sunucuda da aynı yerde.
- Son konuşulan yön: tek tek araç yazmak yerine Onshape (PTC) + FeatureScript MCP'yi CAD motoru olarak denemek; kullanıcının
  onshape.com'da hesap açması bekleniyor. Alternatif öneri: önce çelik yapılar alanını bitirmek.

## Dosya haritası

| Dosya | İş |
|---|---|
| `calistir.py` | Komut satırı: `calistir.py ornekler/<istek>.json` → `cikti/<ad>/<seçenek>/` |
| `anla.py` | Cümle → sayılar: önce kurallar (`kural_coz`), gerekirse dil modeli (`coz`); `ALANLAR` sınırları, eksik bilgiyi uydurmaz sorar; değişiklik kipi diğer alanları korur |
| `sunucu.py` | Yerel web sunucusu (stdlib, yalnız 127.0.0.1, kapı `PORT` ya da 8770): `/api/anla`, `/api/tara`, `/api/tasarla`, `/api/alanlar`, `/cikti/…`. Tarama oturumları bellekte (son 12), kurulan seçenek yeniden istenirse hazır döner |
| `arayuz.html` | Tek sayfa arayüz: seçenek kartları, tarama haritası (fiyat – yük yedeği), three.js görüntüleyici (CDN'den yüklenir, internet ister) |
| `ayarlar.json` | Dil modeli bağlantısı |
| `fiyatlar.json` | ÖRNEK birim fiyatlar ve işlem süreleri; gerçek değil |
| `cekirdek/tarama.py` | Tasarım uzayı taraması: bütün seçimler yalnız hesapla denenir, geçerliler modelsiz maliyetlendirilir, yük yedeği bulunur, seçenekler çıkarılır |
| `cekirdek/motor.py` | `tasarla_taramali`: tarar, seçilen adayı kurar, denetler, modelden çıkan ağırlık ve fiyatı tarama öngörüsüyle karşılaştırır; model denetiminden kalan aday elenir. `tasarla`: v1'in merdiven yolu (duruyor) |
| `cekirdek/denetim.py` | Paketten bağımsız geometri denetimi: ortak hacim (çakışma), zemine bağlanmayan parça, zarf |
| `cekirdek/katalog.py` | Standart ve katalog ölçü tabloları: UPN (DIN 1026-1), kutu profil (EN 10219), zincir (ISO 606), dişlili rulo, IEC motor, sonsuz vidalı redüktör, UCFL yatak, cıvata. Her tablonun başında güven durumu yazar: [standart], [katalog], [yaklaşık] |
| `cekirdek/standart.py` | Standart parça kütüphanesi: katalog ölçülerinden gerçek biçimli katılar (eğimli flanşlı UPN, diş profilli zincir dişlisi, bakla konturlu zincir halkası, çift dişlili rulo, UCFL, redüktör, kanatlı motor, cıvata). Her parça bir kez kurulur, taşınarak çoğaltılır |
| `cekirdek/cikti.py` | STEP, GLB, malzeme listesi (modelden ve modelsiz), maliyet, kesim listesi, `rapor.json` |
| `cekirdek/teknik_resim.py` | Gizli çizgi ayıklamalı görünüşler, A3 genel görünüş, görünüş DXF, lazer DXF |
| `cekirdek/sayfa.py` | Kâğıt soyutlaması; aynı içerik SVG ve PDF. Türkçe harf için Arial TTF arar |
| `cekirdek/teklif.py` | A4 teklif PDF; seçenek karşılaştırma tablosu ve yük yedeği içinde |
| `paketler/rulolu_konveyor.py` | İlk ürün ailesi |
| `testler/` | Tarama, çözümleyici, API ve arayüz testleri |
| `cikti/` | Üretilen dosyalar. Windows'taki deneme çıktıları depoda; yeni çıktılar git'e girmez |

Bir paketin sağladıkları: `AD`, `VARSAYIMLAR`, `ilk_secim(istek)`, `hesapla(istek, s)` (içinde
`denetimler` listesi), `modelle(istek, s, h)` → `Parca` listesi, `duzelt(s, kalan, girisimler)` →
yapılan değişikliğin metni ya da `None`, `secim_ozeti(s)`, `olcu_denetimi`, `ek_kalemler`, `iscilik`,
`resim_bilgisi`, `kesim_notlari`.

Tarama için ek olarak: `secenek_uzayi(istek)` (denenecek bütün seçimler), `aday_anahtari`, `secimi_sabitle`
(hesabın seçtiği motoru seçime yazar), `aday_ozeti`, `aday_kisa`, `yuk_olcekle(istek, kat)`,
`kalemler(istek, s, h)` (model kurmadan malzeme listesi), `islem_ongoru`, `yedek_aciklamasi`, `SINIR_ADI`.
Bunlar yoksa paket merdiven yoluyla çalışır.

Tarama nasıl çalışır (rulolu konveyörde 5040 birleşim: 4 rulo × 7 adım × 5 yan profil × 4 ayak × 3 istasyon
sayısı × 3 motor büyüklüğü):

- Yük yedeği: aynı makine (motor sabit) birim yük kaç katına çıkana kadar bütün hesap denetimlerini geçiyor.
  İkiye bölerek bulunur, üst sınır ×5. Sınırlayan denetim de yazılır.
- Seçenekler: Ekonomik (en ucuz), Hafif (en hafif), Dengeli / Sağlam / Ağır hizmet (yük yedeği ×1,5 / ×2 / ×3'e
  ulaşan en ucuz aday). Aynı adaya düşenler tek kartta birleşir; çoğu istekte en ucuz aynı zamanda en hafiftir.
  Kademe eşikleri ve adları benim seçimim (`tarama.KADEMELER`); kullanıcıyla konuşulmadı.
- Modelde çakışacağı hesaptan bilinen durumlar hesaba denetim olarak eklendi (`travers_bosluk`, `tahrik_ayak`),
  yoksa tarama geçersiz adayı geçerli sayardı. Yeni bir çakışma türü çıkarsa aynı yol izlenir.
- Kurulan modelin ağırlığı ve fiyatı tarama öngörüsüyle karşılaştırılır (`ongoru_agirlik`, `ongoru_fiyat`).
  Uyuşmazlık UYARI olur: `kalemler`/`islem_ongoru`, `modelle`/`iscilik` ile ayrışmış demektir.

## Test

- Sunucusuz: `testler/tarama_test.py` (tarama tutarlılığı, altı istek, birkaç saniye; `--model 8` her istekten
  8 adayı kurup model denetiminden ve öngörü karşılaştırmasından geçirir, birkaç dakika),
  `testler/anla_test.py` (çözümleyici cümleleri).
- Komut satırı: `calistir.py ornekler/konveyor-koli.json` ve `ornekler/konveyor-agir.json` (800 kg palet;
  Ø89 rulo, UPN 140, Ø40 tahrik mili, 1,1 kW).
- API: sunucu açıkken `testler/api_test.py`.
- Arayüz: `testler/ui_secenek_test.py koli|palet|kasa|olmaz` (seçenek kartları, harita, seçenek değiştirme,
  haritadan aday kurma, aday çıkmayan istek), `testler/ui_test2.py` (yalnız form), `testler/ui_test.py`
  (cümleyle uçtan uca; artık dil modeli gerektirmez), `testler/ui_goster.py` (görünür pencerede gösterim).
  Playwright `channel="chrome"` ile kurulu Chrome'u kullanır. Ekran görüntüleri `testler/ui/` altına yazılır;
  bak, sonra karar ver.
- Kullanıcının açık sunucusuna dokunmadan denemek için: `PORT=8771 .venv/bin/python sunucu.py`, testlerde
  `ADRES=http://127.0.0.1:8771`. Python kodu değişince sunucu yeniden başlatılmalı (`arayuz.html` için gerekmez).
- Başsız Chrome'da ekran görüntüsü alınırken çıkan "GL Driver Message ... ReadPixels" uyarıları hata değildir.
- Claude-in-Chrome eklentisi başka bir bilgisayardaki tarayıcıya bağlı olabilir ve yerel 127.0.0.1'e
  ulaşamaz. Yerel arayüz için Playwright kullan.

## Durum: v2-A ve gerçekçi model (v2-B'nin ilk yarısı) bitti

### Gerçekçi model: makinenin sahadaki düzeni

v1'in şematik modeli (düz silindir rulo, küp redüktör) yerine standart parçalardan kurulan montaj geldi.
Düzen şöyle; her biri hesapta da bir kural:

- Rulolar çift dişlili, sabit milli; mil ucu iç dişli, şase gövdesine dışarıdan cıvatalı.
- Rulodan ruloya kapalı zincir halkaları, komşu halkalar sırayla iç ve dış diş sırasında. Rulo aralığı
  zincir adımının tam katı (diş sayısı çift seçildi ki bakla sayısı tutsun): 08B'de 76,2 / 88,9 / 101,6 / 127...
- Yan şase UPN, flanşlar dışa. Rulo ekseni gövdenin ORTASINDA; rulo üstü şase üstünden aşağıda kalır,
  dişli ve zincir şase yüksekliğinin içindedir. (v1'de rulo şaseden 3 mm taşıyordu; gerçek kesitte kök
  yarıçapı yüzünden cıvata pulu ve yatak flanşı gövdenin düz bölgesine sığmıyordu.)
- Tahrik: bir rulo canlı milli, iki ucunda UCFL yatak (U'nun içinde, gövdenin dış yüzünde); mil dişli
  tarafında uzar, sonsuz vidalı delik milli redüktör mile geçer; tork kolu, mesafe burcu ve cıvatayla
  flanş uçlarına kaynaklı plakaya bağlanır. Tahrik rulosu ilk açıklıkta, ayak takımından uzakta seçilir.
- Ayak takımı: iki kutu profil ayak, başlık plakası (şase alt flanşına 2 × M10), üstte travers, yüksekse
  altta enine ve boyuna bağlantı; taban plakası ve dübel.
- Dişli tarafının üstünde bükme sac muhafaza.
- Model kurulduktan sonra düşey eksende yarım tur döndürülür: tahrik tarafı öne (-Y), tahrik ucu sağa gelir.

Parça inceleme (arayüz): modelde bir parçaya tıklanınca yalnız o parça ve değdiği parçalar kalır; sol üstteki
panelde parçanın ne olduğu, ağırlığı, makinedeki adedi ve bağlı parçaların listesi (tıklanır) çıkar. "Kesit"
(yandan, önden, üstten ve sürgü) parçayı ve bağlı olduklarını keser; kesilen yüzey dolu boyanır (şablon
tamponu), içi boş parçaların içi görünür. Bağlantı bilgisi denetimin temas çizgesinden gelir, her tasarımda
`parcalar.json` olarak yazılır. Test: `testler/ui_incele_test.py`.

İç yapı (`standart.py`): redüktörde içi boş gövde, delik çıkış mili, dişli çark, sonsuz vida mili (motor mili
girsin diye ucu delik), dört rulman; motorda gövde, kapaklar, stator, sargı başları, rotor, mil, rulmanlar, fan,
davlumbaz; ruloda boru, rulman yuvaları, rulmanlar, iç dişli mil; UCFL'de gövde ve rulman eki. Çark ve vida
ölçüleri eksen aralığından türetilmiş yaklaşık değerlerdir (katalog bunları vermez). Bir parçanın içindeki
katılar tek renktir (parça başına tek renk).

Parça üç biçim taşır (`Parca`): `sekil` ayrıntılı (STEP, 3B), `sade` aynı zarfın temiz katısı (çakışma
denetimi ve teknik resim), `olcu` ölçü denetiminin baktığı gövde. `donanim=True` olan cıvata, pul, dübel
çakışma testine girmez. Arayüzde 3B görünümün sağ üstünde "Muhafazayı gizle", "Tahriğe yaklaş", "Tümü".

Yeni hesap denetimleri: zincir emniyeti (kopma yükü / zincir kuvveti ≥ 8), zincir halkaları arası boşluk,
zincirin şase yüksekliğine sığması, rulo gömme payı, yatağın gövdenin düz bölgesine sığması, redüktör torku
ve motor gövdesi uyumu, tahrik grubunun ayaklarla ve zeminle boşluğu. Redüktör verimi orana göre
(i=40'ta 0,67); v1'deki sabit 0,80 gerçekçi değildi. Toplam 30 denetim.

Katalog doğrulaması: internetten toplanan üretici tablolarıyla karşılaştırıldı (kaynaklı döküm oturumun geçici
klasöründeydi, depoda yok). UPN, kutu profil, zincir, dişli çapları, UCFL, cıvata birebir tuttu. Redüktör
tablosu gerçek katalogla değiştirildi: gövde ölçüleri, oran başına izin verilen tork ve verim, takılabilen
motor gövdeleri; sonsuz vida çıkış milinin ÜSTÜNDE (ilk yazdığımda alttaydı). Motor gövde çapı, boyu ve
kütlesi gerçek bir alüminyum gövdeli seriden. Zincir emniyeti 8 zincir üreticisinin önerisi.
Bilinen eksikler (dürüst): redüktör ve motor tek üreticiden; atölyenin kullandığı marka farklıysa değişir.
Rulonun dişli seçenekleri (hangi boruya hangi zincir ve diş sayısı) benim seçimim.
Kaynak dikişi, kama, tespit bileziği, kablo, yan kılavuz çizilmiyor. Şase yalnız UPN; atölyelerde yaygın
olan sac büküm C şase yok. Muhafaza tek parça ve boydan boya. Teknik resimde hâlâ tek genel görünüş var.
Model ve çıktı süresi 3 sn'den yaklaşık 25 sn'ye çıktı (6 m hat).

### Tarama, seçenekler, çözümleyici

v1'de çalışanlar (cümleden tasarım, değişiklik cümlesi, formla tasarım, STEP, A3 teknik resim, görünüş ve lazer
DXF, kesim listesi, malzeme listesi, teklif PDF, web arayüzü) duruyor. Üstüne eklenenler:

- Tasarım uzayı taraması ve seçenekler (yukarıda "Tarama nasıl çalışır"). Arayüzde seçenek kartları, tarama
  haritası, elenme nedenleri; haritada ya da tabloda tıklanan her aday kurulur. Teklifte seçenek tablosu.
- Kural tabanlı Türkçe çözümleyici: cümle anında çözülür, Mac'te dil modeli olmadan çalışır.

Katalog genişleyince seçenekler gerçekten ayrıştı: koli örneğinde Ekonomik Ø50 rulo + UPN 100 + NMRV 040,
Sağlam Ø60 rulo + UPN 120 + NMRV 050. Yük yedeğini yine çoğunlukla motor gücü sınırlıyor. Fiyatlar örnek.

Kullanıcının v1 değerlendirmesi: "demo olarak iyi ama canlıya alıp zaten piyasada çıkmış bir şirket için o kadar
da iyi değil, biz çok daha iyisini yapabiliriz." Yani sıradaki iş cila değil, sıçrama.

Hâlâ "demo" kalan yerler:

1. Model artık gerçek parçalardan kurulu, ama redüktör kataloğu doğrulanmadı ve şase seçeneği tek (UPN).
2. Tek ürün ailesi var.
3. Tek bir genel görünüş resmi var. Parça imalat resmi, delik tablosu, kaynaklı grup resmi yok.
4. Fiyatlar örnek; teklifte firma ve müşteri alanları boş, numara ve revizyon yok.
5. Uygulama tek kullanıcılı yerel sayfa: proje listesi, geçmiş, kalıcı kayıt, ayar ekranı, canlı ilerleme yok.
6. Hesap sadeleştirilmiş (ruloların üçte ikisi taşır, basit kiriş); formüllü hesap raporu yok, zincir
   boyutlandırılmıyor.
7. Canlıya alma yok: oturum, çok kullanıcı, iş kuyruğu, kurulum paketi.

## Sıradaki iş (önerdiğim sıra)

A. BİTTİ: tasarım uzayı taraması ve seçenekler.
B. İLK YARISI BİTTİ: standart parça kütüphanesi, gerçekçi model, zincir kontrolü. Kalan: katalogların
   doğrulanması ve atölyenin kendi ürünleriyle değiştirilmesi (redüktör, rulo, motor), sac büküm C şase,
   ayar ayağı, yan kılavuz, muhafazanın parçalı ve açılır hali, model ve çıktı süresinin kısaltılması.
C. İmalat dosyası: her imal parça için ölçülü resim ve delik tablosu, 6 m boydan profil kesim optimizasyonu
   (kaç boy alınacak, fire yüzdesi), formüllü hesap raporu, hepsi tek ZIP.
D. Uygulama kabuğu: projeler ve revizyonlar (SQLite), firma, müşteri ve fiyat ayarları arayüzden (Excel'den
   içe aktarma), canlı ilerleme, arayüzün baştan tasarımı. (Kural tabanlı çözümleyici yapıldı.)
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
- Ayrıntılı parçayı `Compound(children=[...])` ile kurma: taşınan her kopya STEP ve GLB'ye baştan yazılır
  (koli örneğinde GLB 133 MB, STEP 68 MB oldu). `standart._bilesik` gibi ağaçsız `Compound([katılar])` kullan;
  kopyalar tek gövdenin örneği olur (aynı model 4 MB).
- Dişli ve zincir gibi iç içe geçen parçalarda çakışma denetimi ayrıntılı şekille yapılmaz: zincirin sade
  biçimi iki yan plaka kuşağıdır, dişler aralarından geçer. Sade biçim ayrıntılı biçimin zarfını doldurmalı.
- Başka bir test dosyasından sabit içe aktarma: testler betik olarak yazıldı, `import` edilince çalışır.
- Tarama her seçimi dener; `hesapla` artık "olmayacak" seçimlerle de çağrılır (yükün altına hiç rulo düşmeyen
  adım gibi). Hesapta bölme ve dizin erişimi bu durumlarda patlamamalı; aday yalnız denetimden kalmalı.
- Çıktısı dosyaya yönlendirilen Python betiği arabelleğe yazar; ilerlemeyi görmek gerekiyorsa `python -u`.
- Düzenli ifadede "40x60"ın ikinci sayısının önünde harf var; "sözcük başı" koşulu onu kaçırır.
