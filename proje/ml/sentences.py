"""Sentetik veri seti için cümle havuzları.

Her alt konu için 6 "durum" (situ) ve 4 "talep" (req) cümlesi vardır.
İlk 4 durum + 3 talep yalnızca EĞİTİM verisinde, kalan 2 durum + 1 talep
yalnızca DOĞRULAMA verisinde kullanılır. Böylece model doğrulamada daha önce
hiç görmediği ifadelerle sınanır.
"""

CATEGORY_LABELS = {
    "not_itirazi": "Not İtirazı",
    "mazeret_sinavi": "Mazeret Sınavı",
    "ders_kayit": "Ders ve Kayıt İşlemleri",
    "burs_harc": "Burs ve Mali İşlemler",
    "staj": "Staj İşlemleri",
    "belge_talebi": "Belge Talebi",
    "bilgi_islem": "Bilgi İşlem Destek",
    "idari_yazisma": "İdari Yazışma",
    "teknik_dokuman": "Teknik Doküman",
}

DERSLER = [
    "Veri Yapıları", "Matematik II", "Fizik I", "İşletim Sistemleri", "Veritabanı Yönetimi",
    "Algoritma Analizi", "Diferansiyel Denklemler", "Devre Teorisi", "Termodinamik",
    "Yazılım Mühendisliği", "Olasılık ve İstatistik", "Bilgisayar Ağları", "Lineer Cebir",
    "Mikroişlemciler", "Türk Dili", "Mukavemet", "İktisada Giriş", "Nesne Yönelimli Programlama",
]
BOLUMLER = [
    "Bilgisayar Mühendisliği", "Elektrik-Elektronik Mühendisliği", "Makine Mühendisliği",
    "Endüstri Mühendisliği", "İnşaat Mühendisliği", "İşletme", "Yazılım Mühendisliği",
    "Matematik", "Fizik", "İktisat",
]
DONEMLER = ["güz", "bahar", "yaz"]

SUBTOPICS = {
    # ------------------------------------------------------------------ NOT İTİRAZI
    "not_itirazi": {
        "sinav_notu": {
            "situ": [
                "{ders} dersinin vize sınavından aldığım notun beklediğimden çok düşük olduğunu gördüm.",
                "Final sınavında tüm soruları yanıtlamama rağmen {ders} dersinden düşük puan aldım.",
                "{ders} dersi sınav sonucum açıklandı ancak cevap kağıdımda bir değerlendirme hatası olduğunu düşünüyorum.",
                "Cevap anahtarı ile kendi yanıtlarımı karşılaştırdığımda puanlamada eksiklik olduğunu fark ettim.",
                "{ders} sınavımda üçüncü sorunun hiç okunmamış olabileceğinden şüpheleniyorum.",
                "İlan edilen puanım, sınavda yaptığım çözümlerle uyuşmuyor.",
            ],
            "req": [
                "Sınav kağıdımın yeniden incelenmesini arz ederim.",
                "Notuma itiraz ediyor, kağıdımın tekrar okunmasını talep ediyorum.",
                "Maddi hata kontrolü yapılarak sınav notumun düzeltilmesini saygılarımla arz ederim.",
                "Cevap kağıdımı ilgili öğretim üyesiyle birlikte görmeme izin verilmesini rica ederim.",
            ],
        },
        "odev_proje_notu": {
            "situ": [
                "{ders} dersi için teslim ettiğim dönem projesine sıfır puan verilmiş.",
                "Ödevimi süresi içinde sisteme yüklediğim halde {ders} dersinde teslim edilmedi olarak görünüyor.",
                "Grup projemizde diğer arkadaşlarım tam not alırken bana belirgin şekilde düşük not verildi.",
                "Laboratuvar raporlarımın notları {ders} dersinin genel ortalamasına eklenmemiş.",
                "Proje sunumumu yapmama karşın değerlendirme listesinde sunum puanım boş bırakılmış.",
                "Kısa sınav ve ödev puanlarım dönem içi nota yanlış ağırlıkla yansıtılmış.",
            ],
            "req": [
                "Proje değerlendirmemin yeniden yapılmasını arz ederim.",
                "Ödev notumun gözden geçirilerek gerekli düzeltmenin yapılmasını talep ediyorum.",
                "Puanlama ölçütlerinin tarafıma açıklanmasını ve notumun yeniden hesaplanmasını rica ederim.",
                "Eksik yansıtılan puanlarımın not dökümüne işlenmesini saygılarımla arz ederim.",
            ],
        },
        "harf_notu": {
            "situ": [
                "{ders} dersinden harf notum FF olarak girilmiş, oysa ortalamam geçme sınırının üzerinde.",
                "Öğrenci bilgi sisteminde {donem} dönemi harf notum yanlış görünüyor.",
                "Devamsız sayılarak DZ notu verilmiş, ancak derslere düzenli olarak katıldım.",
                "Bağıl değerlendirme sonucunda oluşan harf notumun hatalı hesaplandığını düşünüyorum.",
                "Vize ve final puanlarımın ağırlıklı ortalaması ilan edilen harf notuyla örtüşmüyor.",
                "Aynı puanı alan arkadaşım CC ile geçerken benim notum DD olarak işlenmiş.",
            ],
            "req": [
                "Harf notumun yeniden hesaplanmasını arz ederim.",
                "Yanlış girilen notumun sistemde düzeltilmesini talep ediyorum.",
                "Devam çizelgelerinin kontrol edilerek notumun güncellenmesini rica ederim.",
                "Bağıl değerlendirme tablosunun incelenmesini ve itirazımın kurulda görüşülmesini arz ederim.",
            ],
        },
    },
    # ------------------------------------------------------------------ MAZERET SINAVI
    "mazeret_sinavi": {
        "saglik_raporu": {
            "situ": [
                "Yüksek ateş ve grip nedeniyle {ders} vize sınavına katılamadım.",
                "Sınav günü acil serviste tedavi gördüğüm için {ders} sınavına giremedim.",
                "Geçirdiğim ameliyat sebebiyle doktorum bir hafta istirahat önerdi ve sınavımı kaçırdım.",
                "Hastaneden aldığım sağlık raporu sınav tarihini kapsamaktadır.",
                "Ani bir rahatsızlık geçirdiğimden {ders} dersinin ara sınavında bulunamadım.",
                "Bulaşıcı hastalık tanısı konulduğu için evde karantinada kaldım ve final sınavına gelemedim.",
            ],
            "req": [
                "Raporumun kabul edilerek mazeret sınavı hakkı tanınmasını arz ederim.",
                "Kaçırdığım sınav için telafi sınavına girmek istiyorum.",
                "Sağlık mazeretimin fakülte yönetim kurulunda değerlendirilmesini talep ediyorum.",
                "Ek sınav tarihi belirlenerek tarafıma bildirilmesini rica ederim.",
            ],
        },
        "vefat_ailevi": {
            "situ": [
                "Birinci derece yakınımın vefatı nedeniyle {ders} sınavına katılamadım.",
                "Dedemin cenaze töreni için şehir dışında bulunduğumdan sınavı kaçırdım.",
                "Ailemde yaşanan ani bir kaza sebebiyle sınav saatinde kampüste olamadım.",
                "Annemin ağır hastalığı yüzünden refakatçi olarak yanında kalmak zorundaydım.",
                "Evimizde çıkan yangın nedeniyle {ders} ara sınavına gelemedim.",
                "Ailevi bir zorunluluk sonucunda memleketime gitmem gerekti ve sınava yetişemedim.",
            ],
            "req": [
                "Mazeretimin kabulü ile mazeret sınavına alınmamı arz ederim.",
                "Belgemi ekte sunuyor, sınav hakkımın korunmasını talep ediyorum.",
                "Telafi sınavı yapılması hususunda gereğini saygılarımla arz ederim.",
                "Durumumun anlayışla karşılanarak bana yeni bir sınav günü verilmesini rica ederim.",
            ],
        },
        "sinav_cakismasi": {
            "situ": [
                "{ders} dersinin sınavı, alttan aldığım başka bir dersin sınavıyla aynı saate denk geliyor.",
                "İki zorunlu sınavımın tarih ve saati çakıştığı için ikisine birden girmem mümkün değil.",
                "Üniversiteyi temsilen katıldığım spor müsabakası {ders} sınav günüyle aynı tarihe rastladı.",
                "Görevlendirildiğim ulusal yarışma nedeniyle ilan edilen sınav tarihinde şehirde olmayacağım.",
                "Sınav programında aynı gün ve saatte iki ayrı salonda bulunmam isteniyor.",
                "Resmi kurumdaki zorunlu işlemim {ders} sınavının yapıldığı saate denk geldi.",
            ],
            "req": [
                "Çakışan sınavlardan biri için mazeret sınavı yapılmasını arz ederim.",
                "Sınav saatinin yeniden düzenlenmesini veya ek sınav hakkı verilmesini talep ediyorum.",
                "Görevlendirme yazım ekte olup mazeret sınavına kabulümü rica ederim.",
                "Uygun başka bir günde sınava alınabilmem için gereğini arz ederim.",
            ],
        },
    },
    # ------------------------------------------------------------------ DERS VE KAYIT
    "ders_kayit": {
        "ders_ekle_birak": {
            "situ": [
                "Ders kayıt haftasında sistem hatası nedeniyle {ders} dersini seçemedim.",
                "{donem} döneminde aldığım {ders} dersinin kontenjanı dolduğu için kaydım yapılamadı.",
                "Danışman onayı sırasında {ders} dersi listemden düşmüş.",
                "Ekle-sil haftasını kaçırdığım için ders programımda değişiklik yapamadım.",
                "Haftalık programımda iki ders üst üste geldiğinden şube değiştirmem gerekiyor.",
                "Mezuniyet için gereken seçmeli ders kredim eksik kalıyor.",
            ],
            "req": [
                "{ders} dersine kaydımın yapılmasını arz ederim.",
                "Ders ekleme ve bırakma işlemimin gerçekleştirilmesini talep ediyorum.",
                "Kontenjan artırılarak derse yazılmama izin verilmesini rica ederim.",
                "Şube değişikliğimin onaylanması hususunda gereğini arz ederim.",
            ],
        },
        "kayit_dondurma": {
            "situ": [
                "Maddi sıkıntılarım nedeniyle bu {donem} döneminde öğrenimime ara vermek zorundayım.",
                "Uzun süreli tedavim yüzünden bir yarıyıl derslere devam edemeyeceğim.",
                "Yurt dışında dil eğitimi alacağım için bir dönem okuldan uzak kalacağım.",
                "Askerlik ve ailevi yükümlülüklerim nedeniyle eğitimimi geçici olarak durdurmak istiyorum.",
                "Çalışmak zorunda olduğumdan önümüzdeki yarıyıl ders alamayacağım.",
                "Bakmakla yükümlü olduğum yakınım için bir akademik yıl izinli sayılmaya ihtiyacım var.",
            ],
            "req": [
                "Kaydımın bir dönem süreyle dondurulmasını arz ederim.",
                "Bir yarıyıl izinli sayılmamı talep ediyorum.",
                "Öğrenim süremden sayılmaksızın kayıt dondurma isteğimin kabulünü rica ederim.",
                "Akademik izin başvurumun yönetim kurulunda görüşülmesini arz ederim.",
            ],
        },
        "ders_muafiyeti": {
            "situ": [
                "Daha önce okuduğum üniversitede {ders} dersini başarıyla tamamlamıştım.",
                "Yatay geçiş ile {bolum} bölümüne geldim ve önceki derslerimin sayılmasını istiyorum.",
                "Dikey geçiş öğrencisi olarak ön lisansta {ders} içeriğini zaten almıştım.",
                "Elimdeki onaylı ders içerikleri {ders} dersiyle birebir örtüşmektedir.",
                "İkinci kez üniversite kazandığım için eski programdan geçtiğim derslerden tekrar sorumlu tutulmak istemiyorum.",
                "Uluslararası dil sınavından aldığım puan yabancı dil dersinden muaf olmaya yeterlidir.",
            ],
            "req": [
                "{ders} dersinden muaf tutulmamı arz ederim.",
                "Muafiyet ve intibak işlemlerimin yapılmasını talep ediyorum.",
                "Ekteki transkript ve ders içeriklerine göre kredilerimin transfer edilmesini rica ederim.",
                "Başvurumun intibak komisyonunda değerlendirilmesini arz ederim.",
            ],
        },
    },
    # ------------------------------------------------------------------ BURS VE MALİ
    "burs_harc": {
        "burs_basvurusu": {
            "situ": [
                "Ailemin gelir durumu yetersiz olduğu için eğitim masraflarımı karşılamakta güçlük çekiyorum.",
                "Babam işsiz kaldığından öğrenim hayatımı sürdürebilmek için desteğe ihtiyacım var.",
                "Genel not ortalamam yüksek olup başarı bursu koşullarını sağlıyorum.",
                "Üniversitemizin ilan ettiği burs programına başvurmak istiyorum.",
                "Kardeşlerim de okuduğu için hanemizde kişi başına düşen aylık gelir oldukça azdır.",
                "Şehir dışından geldiğim için kira ve ulaşım giderlerini karşılayamıyorum.",
            ],
            "req": [
                "Burs başvurumun değerlendirmeye alınmasını arz ederim.",
                "Tarafıma karşılıksız burs bağlanmasını talep ediyorum.",
                "Gelir belgelerim ektedir, burs imkanından yararlandırılmamı rica ederim.",
                "Başarı bursu listesine dahil edilmem için gereğini arz ederim.",
            ],
        },
        "harc_iadesi": {
            "situ": [
                "{donem} dönemi katkı payını yanlışlıkla iki kez yatırdım.",
                "Banka hesabımdan öğrenim ücreti mükerrer olarak tahsil edilmiş.",
                "Burslu statüde olmama rağmen benden tam ücret alındı.",
                "Kayıt sildirdiğim dönem için yatırdığım ücret henüz geri ödenmedi.",
                "Normal öğrenim süresinde olduğum halde sistem adıma harç borcu çıkarmış.",
                "Ödeme dekontu elimde olmasına karşın borçlu görünüyorum ve ders seçemiyorum.",
            ],
            "req": [
                "Fazla yatırdığım tutarın hesabıma iade edilmesini arz ederim.",
                "Öğrenim ücretinin geri ödenmesini talep ediyorum.",
                "Dekontlarım incelenerek borç kaydımın silinmesini rica ederim.",
                "Ücret iadesi işleminin mali işler birimince yapılması için gereğini arz ederim.",
            ],
        },
        "kismi_zamanli": {
            "situ": [
                "Kütüphanede kısmi zamanlı öğrenci olarak çalışmak istiyorum.",
                "Üniversite yemekhanesinden ücretsiz yararlanmaya ihtiyacım var.",
                "Ders saatlerim dışında haftada on saat görev alabilirim.",
                "Geçen dönem çalıştığım saatlerin ücreti hesabıma eksik yatırıldı.",
                "Yemek yardımı alan öğrenciler arasına girmek için belgelerimi hazırladım.",
                "Bölüm laboratuvarında yarı zamanlı asistanlık yaparak harçlığımı çıkarmak istiyorum.",
            ],
            "req": [
                "Kısmi zamanlı çalışma başvurumun kabul edilmesini arz ederim.",
                "Yemek bursundan faydalandırılmamı talep ediyorum.",
                "Eksik ödenen çalışma ücretimin yatırılmasını rica ederim.",
                "Öğrenci çalıştırma programına alınmam hususunda gereğini arz ederim.",
            ],
        },
    },
    # ------------------------------------------------------------------ STAJ
    "staj": {
        "staj_basvurusu": {
            "situ": [
                "Zorunlu yaz stajımı özel bir yazılım firmasında yapmak istiyorum.",
                "Bir sanayi kuruluşu beni yirmi iş günü stajyer olarak kabul edeceğini bildirdi.",
                "{bolum} bölümü müfredatındaki otuz günlük stajı tamamlamam gerekiyor.",
                "Şirketten aldığım kabul yazısını ve staj yeri bilgilerini ekte sunuyorum.",
                "Gönüllü stajımı bir kamu kurumunun bilgi işlem müdürlüğünde yapacağım.",
                "Staj yapacağım işletme üniversiteden onaylı başvuru formu istiyor.",
            ],
            "req": [
                "Staj başvurumun onaylanmasını arz ederim.",
                "Staj yerimin staj komisyonunca uygun görülmesini talep ediyorum.",
                "Zorunlu staj yazımın imzalanarak tarafıma verilmesini rica ederim.",
                "Belirtilen tarihlerde stajıma başlayabilmem için gereğini arz ederim.",
            ],
        },
        "staj_defteri": {
            "situ": [
                "Yaz döneminde tamamladığım stajın defterini hazırladım.",
                "Staj raporum komisyon tarafından eksik bulunarak reddedilmiş.",
                "İşyeri yetkilisinin doldurduğu değerlendirme formu kapalı zarf içindedir.",
                "Staj defterimi teslim süresi içinde bölüm sekreterliğine ulaştıramadım.",
                "Yirmi günlük çalışmamın yalnızca on beş günü kabul edilmiş görünüyor.",
                "Stajda yaptığım işleri günlük olarak rapor haline getirdim.",
            ],
            "req": [
                "Staj defterimin değerlendirmeye alınmasını arz ederim.",
                "Düzeltilmiş raporumun yeniden incelenmesini talep ediyorum.",
                "Geç teslim ettiğim staj evrakının kabul edilmesini rica ederim.",
                "Staj günlerimin tamamının sayılması hususunda gereğini arz ederim.",
            ],
        },
        "staj_sigorta": {
            "situ": [
                "Staj süresince iş kazası sigortamın üniversite tarafından başlatılması gerekiyor.",
                "Staja başlayacağım halde SGK giriş bildirgem henüz düzenlenmedi.",
                "İşyeri, sigortalılık belgesi olmadan beni fabrikaya alamayacağını söylüyor.",
                "Genel sağlık sigortası müstahaklık belgemi ve müracaat formunu hazırladım.",
                "Staj tarihlerim değiştiği için sigorta kaydımın da güncellenmesi lazım.",
                "Yaz stajım için prim ödemelerinin fakülte tarafından yapılacağı bildirildi.",
            ],
            "req": [
                "Staj sigorta girişimin yapılmasını arz ederim.",
                "SGK işe giriş belgemin tarafıma iletilmesini talep ediyorum.",
                "Sigorta tarihlerimin yeni staj dönemine göre düzeltilmesini rica ederim.",
                "Sigorta işlemlerimin staj başlamadan tamamlanması için gereğini arz ederim.",
            ],
        },
    },
    # ------------------------------------------------------------------ BELGE TALEBİ
    "belge_talebi": {
        "transkript": {
            "situ": [
                "Yüksek lisans başvurusunda kullanmak üzere not döküm belgeme ihtiyacım var.",
                "Başvuracağım kurum ıslak imzalı transkript istiyor.",
                "Erasmus başvurum için İngilizce not çizelgesi sunmam gerekiyor.",
                "Aldığım tüm dersleri ve ortalamamı gösteren resmi döküme gereksinim duyuyorum.",
                "İşe alım sürecinde genel akademik ortalamamı belgelemem isteniyor.",
                "Yurt dışındaki bir program mühürlü kapalı zarfta not dökümü talep ediyor.",
            ],
            "req": [
                "Onaylı transkript belgemin düzenlenmesini arz ederim.",
                "İki nüsha not döküm belgesi verilmesini talep ediyorum.",
                "İngilizce transkriptimin hazırlanmasını rica ederim.",
                "Belgenin adresime posta ile gönderilmesi için gereğini arz ederim.",
            ],
        },
        "ogrenci_belgesi": {
            "situ": [
                "Askerlik tecil işlemlerim için öğrenci olduğumu gösteren belge gerekiyor.",
                "Babamın iş yerine verilmek üzere halen kayıtlı olduğuma dair yazı istiyorum.",
                "Vize başvurusunda konsolosluğa sunacağım öğrencilik belgesine ihtiyacım var.",
                "Yurt kaydım sırasında üniversitede okuduğumu kanıtlamam isteniyor.",
                "Toplu taşıma indirim kartı için aktif öğrenci olduğumu belgelemeliyim.",
                "Banka, hesap açarken {bolum} bölümünde kayıtlı olduğuma dair resmi yazı istedi.",
            ],
            "req": [
                "Tarafıma öğrenci belgesi verilmesini arz ederim.",
                "İmzalı ve mühürlü öğrencilik yazısının hazırlanmasını talep ediyorum.",
                "İlgili makama hitaben kayıtlı öğrenci olduğuma dair belge düzenlenmesini rica ederim.",
                "Belgemin elektronik imzalı olarak iletilmesi hususunda gereğini arz ederim.",
            ],
        },
        "diploma": {
            "situ": [
                "Geçen {donem} döneminde mezun oldum ancak diplomamı henüz teslim alamadım.",
                "Diplomamı taşınma sırasında kaybettim ve ikinci nüsha gerekiyor.",
                "Mezuniyet törenine katılamadığım için diplomam öğrenci işlerinde kaldı.",
                "Diploma ekinde soyadım eski haliyle yazılmış.",
                "Diplomam hazır olana kadar kullanacağım geçici mezuniyet belgesine ihtiyacım var.",
                "Yurt dışında çalışabilmem için diploma suretimin onaylanması gerekiyor.",
            ],
            "req": [
                "Diplomamın tarafıma verilmesini arz ederim.",
                "Kayıp nedeniyle yeni diploma düzenlenmesini talep ediyorum.",
                "Geçici mezuniyet belgemin hazırlanmasını rica ederim.",
                "Diplomadaki bilgilerin düzeltilerek yeniden basılması için gereğini arz ederim.",
            ],
        },
    },
    # ------------------------------------------------------------------ BİLGİ İŞLEM
    "bilgi_islem": {
        "kablosuz_ag": {
            "situ": [
                "Kampüsteki kablosuz ağa bağlanırken sürekli kimlik doğrulama hatası alıyorum.",
                "Kütüphane katında eduroam bağlantısı birkaç dakikada bir kopuyor.",
                "Bilgisayarım Wi-Fi ağını görüyor fakat IP adresi alamıyor.",
                "Derslikteki internet hızı çok düşük olduğundan çevrim içi uygulamalar açılmıyor.",
                "Yurt binasında modem arızası yüzünden iki gündür ağ erişimi yok.",
                "VPN bağlantısı kurulamadığı için kampüs dışından veritabanlarına erişemiyorum.",
            ],
            "req": [
                "Ağ bağlantısı sorununun giderilmesini rica ederim.",
                "Kablosuz erişim noktasının kontrol edilmesini talep ediyorum.",
                "Teknik ekibin yerinde inceleme yapmasını arz ederim.",
                "Ağ ayarları için tarafıma destek verilmesini rica ederim.",
            ],
        },
        "sifre_eposta": {
            "situ": [
                "Öğrenci e-posta hesabımın şifresini unuttum ve sıfırlama bağlantısı gelmiyor.",
                "Bilgi sistemine giriş yapmaya çalıştığımda hesabımın kilitlendiği uyarısını görüyorum.",
                "Kurumsal posta kutum dolduğu için yeni iletiler geri dönüyor.",
                "Hesabıma tanımadığım bir konumdan giriş yapıldığına dair uyarı aldım.",
                "İki aşamalı doğrulama kodu eski telefon numarama gönderiliyor.",
                "Uzaktan eğitim portalına kullanıcı adım ve parolamla giremiyorum.",
            ],
            "req": [
                "Parolamın sıfırlanmasını rica ederim.",
                "Hesabımın yeniden etkinleştirilmesini talep ediyorum.",
                "E-posta kotamın artırılması hususunda gereğini arz ederim.",
                "Giriş sorunumun çözülmesi için yardımınızı rica ederim.",
            ],
        },
        "yazilim_lisans": {
            "situ": [
                "Laboratuvar bilgisayarlarındaki MATLAB lisansının süresi dolmuş.",
                "Derste kullanacağımız CAD programı bölüm bilgisayarlarında kurulu değil.",
                "Üniversitenin sağladığı ofis paketini kişisel bilgisayarımda etkinleştiremiyorum.",
                "Antivirüs yazılımı güncelleme hatası veriyor ve çalışmıyor.",
                "Araştırma için gereken istatistik paketinin kampüs lisansı olup olmadığını öğrenmek istiyorum.",
                "Derleyici ve geliştirme ortamının yeni sürümü laboratuvara yüklenmemiş.",
            ],
            "req": [
                "Gerekli yazılımın kurulmasını rica ederim.",
                "Lisansın yenilenmesini talep ediyorum.",
                "Etkinleştirme anahtarının tarafıma iletilmesini arz ederim.",
                "Program kurulumunun ders başlamadan yapılması için gereğini rica ederim.",
            ],
        },
        "donanim_ariza": {
            "situ": [
                "B blok 204 numaralı derslikteki projeksiyon cihazı görüntü vermiyor.",
                "Laboratuvardaki üç bilgisayar açılışta mavi ekran hatası veriyor.",
                "Bölüm sekreterliğindeki yazıcı kağıt sıkıştırıyor ve çıktı alınamıyor.",
                "Ofis bilgisayarımın fanı aşırı ses çıkarıyor ve kendiliğinden kapanıyor.",
                "Amfideki hoparlör ve mikrofon sistemi ders sırasında devre dışı kaldı.",
                "Monitörde çizgiler oluştu, klavyenin bazı tuşları da basmıyor.",
            ],
            "req": [
                "Arızalı cihazın onarılmasını rica ederim.",
                "Teknisyen görevlendirilmesini talep ediyorum.",
                "Bozuk donanımın yenisiyle değiştirilmesini arz ederim.",
                "Arıza kaydı açılarak bakımının yapılması için gereğini rica ederim.",
            ],
        },
    },
    # ------------------------------------------------------------------ İDARİ YAZIŞMA
    "idari_yazisma": {
        "toplanti": {
            "situ": [
                "Fakülte akademik kurulu gelecek hafta dekanlık toplantı salonunda bir araya gelecektir.",
                "Bölüm kurulunun gündeminde yeni ders planı ve sınav takvimi bulunmaktadır.",
                "Kalite komisyonu dönem değerlendirme toplantısı çarşamba günü saat on dörtte yapılacaktır.",
                "Akreditasyon hazırlıklarını görüşmek üzere tüm öğretim elemanlarının katılımı beklenmektedir.",
                "Senato gündemine alınacak maddelerin cuma gününe kadar rektörlüğe bildirilmesi gerekmektedir.",
                "Önceki toplantıda alınan kararların tutanağı imzaya açılmıştır.",
            ],
            "req": [
                "Toplantıya katılımınız hususunda bilgilerinizi ve gereğini rica ederim.",
                "Gündem önerilerinizi yazılı olarak iletmenizi önemle rica ederim.",
                "İlgili birim personeline duyurulmasını arz ederim.",
                "Katılamayacak üyelerin mazeretlerini sekreterliğe bildirmesi rica olunur.",
            ],
        },
        "gorevlendirme": {
            "situ": [
                "Dönem sonu sınavlarında gözetmen olarak araştırma görevlileri görevlendirilecektir.",
                "Bölümümüz öğretim üyesinin uluslararası kongreye katılmak üzere izinli sayılması teklif edilmiştir.",
                "Mezuniyet töreni organizasyon komisyonunda görev alacak personel belirlenmiştir.",
                "2547 sayılı Kanunun 39. maddesi uyarınca yolluklu yevmiyeli görevlendirme talebi alınmıştır.",
                "Satın alma muayene ve kabul komisyonuna üç asil iki yedek üye atanmıştır.",
                "Tercih döneminde tanıtım fuarında üniversitemizi temsil edecek ekip oluşturulmuştur.",
            ],
            "req": [
                "Görevlendirmenin uygunluğunu onaylarınıza arz ederim.",
                "İsmi belirtilen personele tebligat yapılmasını rica ederim.",
                "Yönetim kurulu kararının rektörlük makamına sunulmasını arz ederim.",
                "Görev listesinin ilgililere dağıtılması hususunda gereğini rica ederim.",
            ],
        },
        "satinalma": {
            "situ": [
                "Bölüm laboratuvarının ihtiyaç duyduğu sarf malzemeleri ekteki listede belirtilmiştir.",
                "Yeni mali yıl bütçesine konulacak demirbaş taleplerinin toplanmasına başlanmıştır.",
                "Derslikler için sıra ve yazı tahtası alımı planlanmaktadır.",
                "Piyasa fiyat araştırması yapılarak üç firmadan teklif alınmıştır.",
                "Kırtasiye stoklarımız tükenmek üzere olduğundan temin edilmesine ihtiyaç duyulmaktadır.",
                "Ödenek yetersizliği nedeniyle bazı alım kalemleri gelecek döneme ertelenmiştir.",
            ],
            "req": [
                "Söz konusu malzemelerin satın alınması hususunu olurlarınıza arz ederim.",
                "İhtiyaç listenizi ay sonuna kadar göndermenizi rica ederim.",
                "Gerekli ödeneğin ayrılmasını arz ederim.",
                "Alım işleminin ilgili mevzuata göre başlatılmasını rica ederim.",
            ],
        },
    },
    # ------------------------------------------------------------------ TEKNİK DOKÜMAN
    "teknik_dokuman": {
        "yazilim_tasarim": {
            "situ": [
                "Sistem üç katmanlı mimariye göre sunum, iş mantığı ve veri erişim katmanlarından oluşur.",
                "REST servisleri JSON biçiminde yanıt döner ve her istek bir erişim belirteci ile doğrulanır.",
                "Veritabanı şeması üçüncü normal forma uygun olarak kullanıcı, belge ve kategori tablolarını içerir.",
                "Sık sorgulanan sütunlarda indeks tanımlanarak yanıt süresi düşürülmüştür.",
                "Modüller arasındaki bağımlılıklar arayüzler üzerinden tanımlanmış ve sınıf diyagramında gösterilmiştir.",
                "Uç noktalar kaynak odaklı adlandırılmış, hata durumlarında uygun HTTP durum kodları kullanılmıştır.",
            ],
            "req": [
                "Bu bölümde bileşenlerin kurulum ve yapılandırma adımları açıklanmaktadır.",
                "Sürüm değişikliklerinde API sözleşmesi geriye dönük uyumluluğu korumalıdır.",
                "Geliştiriciler yeni modül eklerken mevcut katman yapısına uymalıdır.",
                "Ayrıntılı veri sözlüğü dokümanın ekinde verilmiştir.",
            ],
        },
        "test_raporu": {
            "situ": [
                "Birim testleri sürekli entegrasyon hattında otomatik olarak çalıştırılmış ve kapsama oranı ölçülmüştür.",
                "Yük testinde eşzamanlı beş yüz kullanıcı altında ortalama yanıt süresi kaydedilmiştir.",
                "Sınır değer analiziyle hazırlanan senaryolarda iki adet kritik hata tespit edilmiştir.",
                "Regresyon testi sonucunda önceki sürümde kapatılan kusurların tekrarlamadığı görülmüştür.",
                "Test ortamı üretim sunucusuyla aynı işletim sistemi ve bellek yapılandırmasına sahiptir.",
                "Sınıflandırma modelinin doğruluk, kesinlik, duyarlılık ve F1 değerleri tabloda sunulmuştur.",
            ],
            "req": [
                "Açık kalan kusurlar önem derecesine göre önceliklendirilmelidir.",
                "Ölçüm sonuçları grafiklerle birlikte raporun devamında verilmiştir.",
                "Bir sonraki sürümden önce test senaryoları güncellenecektir.",
                "Kabul ölçütlerini karşılamayan maddeler için düzeltme planı hazırlanmıştır.",
            ],
        },
        "gomulu_sistem": {
            "situ": [
                "Mikrodenetleyici sıcaklık sensöründen I2C hattı üzerinden saniyede bir veri okumaktadır.",
                "Devre kartı 3,3 voltla beslenmekte ve regülatör çıkışına filtre kondansatörü eklenmiştir.",
                "Ölçülen değerler MQTT protokolüyle ağ geçidine iletilmektedir.",
                "Gömülü yazılım düşük güç kipine geçerek pil ömrünü uzatacak şekilde tasarlanmıştır.",
                "PWM sinyalinin görev döngüsü değiştirilerek motor hızı kontrol edilmektedir.",
                "UART arayüzünden alınan hata kodları seri port ekranında izlenebilir.",
            ],
            "req": [
                "Pin bağlantı şeması ve malzeme listesi ekte yer almaktadır.",
                "Kalibrasyon adımları cihaz ilk kez çalıştırılmadan önce uygulanmalıdır.",
                "Donanım sürümü değiştiğinde aygıt yazılımı yeniden derlenmelidir.",
                "Ölçüm sonuçları osiloskop çıktılarıyla doğrulanmıştır.",
            ],
        },
    },
}

# Konudan bağımsız, her dilekçede geçebilecek cümleler
PETITION_INTROS = [
    "Fakülteniz {bolum} bölümü [ÖĞRENCİ NO] numaralı öğrencisiyim.",
    "{bolum} bölümünde {sinif}. sınıf öğrencisiyim.",
    "Ben [AD SOYAD], {bolum} programında okumaktayım.",
    "Üniversiteniz {bolum} bölümünde öğrenim görmekteyim.",
    "",
]
PETITION_FILLERS = [
    "Durumumu bilgilerinize sunmak isterim.",
    "Gerekli belgeler dilekçemin ekindedir.",
    "Konuyla ilgili daha önce sözlü olarak başvurmuştum.",
    "İletişim bilgilerim aşağıda yer almaktadır.",
    "Mağduriyetimin giderilmesi benim için önemlidir.",
    "İlginiz için şimdiden teşekkür ederim.",
]
PETITION_CLOSINGS = [
    "Saygılarımla.", "Gereğini bilgilerinize arz ederim.", "İyi çalışmalar dilerim.",
    "Arz ederim.", "",
]
HEADERS = {
    "petition": [
        "{bolum} Bölüm Başkanlığına", "Mühendislik Fakültesi Dekanlığına",
        "Öğrenci İşleri Daire Başkanlığına", "İlgili Makama", "Sayın Hocam,", "",
    ],
    "it": ["Bilgi İşlem Daire Başkanlığına", "Teknik Destek Birimine", "Merhaba,", "İlgili Makama", ""],
    "official": [
        "T.C. Üniversitesi Rektörlüğü", "Dekanlık Makamına", "{bolum} Bölüm Başkanlığına",
        "Sayı: E-{sayi} Konu: İç yazışma", "DUYURU",
    ],
    "technical": [
        "1. Giriş", "Teknik Rapor", "Proje Dokümantasyonu", "Bölüm {sinif}: Ayrıntılar", "",
    ],
}
