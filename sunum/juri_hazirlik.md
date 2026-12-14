# Demo akışı ve jüri hazırlığı

## Sunumdan önce
- Uygulamayı sunumdan önce başlatın ve bir arama yapın (model belleğe yüklensin).
- İnternet olmadan da çalıştığını bir kez deneyin.
- Kapak slaydındaki ve rapordaki boş alanları (üniversite, bölüm, danışman, öğrenci no) doldurun.
- Kendi bilgisayarınız dışında sunacaksanız kurulumu o bilgisayarda önceden yapın.

## Demo (yaklaşık 4 dakika)
1. **Belge Yükle:** `proje/data/ornek_belgeler/mazeret_dilekcesi.txt` seçin. Maskelenen bilgileri, güven yüzdesini ve etkili kelimeleri gösterin. Kaydedin.
2. `harc_iadesi.docx` ve `ag_arizasi.pdf` ile PDF/Word desteğini gösterin.
3. **Ara:** `kayıt dondurma izin` (kelime sorgusu), sonra `yakınımı kaybettim ve sınavı kaçırdım` (farklı kelimeler). **Yöntemleri karşılaştır** düğmesine basın.
4. **Belgeler:** bir belgeyi açıp kategorisini onaylayın.
5. **Raporlar:** grafikler, PDF indirme, yeniden eğitim.

## Olası sorular ve kısa yanıtlar

**Veriler gerçek mi?**
Hayır. İzinli ve anonim gerçek belge olmadığı için sentetik veri kullanıldı. Test metinleri şablonlardan bağımsız yazıldı ama onlar da gerçek kullanıcılardan toplanmadı. Sonuçlar yöntem karşılaştırması içindir.

**Doğrulama 0,91 iken test neden 0,74-0,80 civarında?**
Doğrulama cümleleri eğitimde yok ama aynı üslupta yazıldı. El yazımı test günlük dille yazıldı; model için daha zor ve daha gerçekçi.

**Seçtiğiniz SVM doğrulama düzeyinde testte 0,74 görünüyor, final neden 0,80?**
Karşılaştırma tablosunda modeller yalnızca eğitim verisiyle eğitildi. Seçilen model sonra eğitim + doğrulama ile yeniden eğitildi.

**Testte daha iyi bir ayar varken neden onu seçmediniz?**
Test sonucuna bakarak seçim yapmak, test kümesini eğitimin parçası yapar ve sonucu olduğundan iyi gösterir.

**Neden karakter n-gram işe yarıyor?**
Türkçe sondan eklemeli. "sınav, sınavı, sınavına" ortak karakter parçalarını paylaşır; yazım hatası ve Türkçe karaktersiz yazıma da dayanıklıdır.

**TF-IDF nedir?**
Bir terim belgede sık, derlemde seyrek geçiyorsa ağırlığı yüksek olur.

**Naive Bayes'in "naive" varsayımı nedir?**
Sınıf bilindiğinde özelliklerin birbirinden bağımsız olduğu varsayımı.

**BM25'in TF-IDF'ten farkı?**
Terim sıklığı doygunlaşır (10 kez geçmek 1 kezin 10 katı sayılmaz) ve belge uzunluğu dengelenir.

**Anlamsal arama nasıl çalışıyor?**
e5 modeli her belgeyi 384 boyutlu vektöre çevirir. Sorgu da vektöre çevrilir; en yakın vektörler (kosinüs benzerliği) döndürülür. Model hazır eğitilmiş, bu projede ince ayar yapılmadı.

**RRF nedir?**
Her listede belgenin sırasına göre 1/(60 + sıra) puanı verilir ve toplanır. Farklı ölçekteki puanları karıştırmaya gerek kalmaz.

**nDCG@10 nedir?**
İlk 10 sonuçta ilgili belgeler ne kadar üstteyse o kadar yüksek; 1 en iyisi.

**"İlgili belge" nasıl belirlendi? Sınırı ne?**
Sorgu ile aynı alt konudaki belge ilgili sayıldı. İnsan değerlendirmesi değildir; kaba bir ölçüttür.

**Milyonlarca belgede ne olur?**
Bellek içi indeksler yetmez. pgvector (yaklaşık en yakın komşu) ve PostgreSQL GIN indeksi kullanılmalı.

**Kişisel veriler nasıl korunuyor?**
Kayıttan önce kural tabanlı maskeleme. Sınırı: serbest metindeki her adı ve sağlık bilgisini ayıklamaz.

**Yapay zekâ aracı kullandınız mı?**
Üniversitenizin kuralına göre dürüstçe yanıtlayın ve kodu kendiniz anlatabilecek kadar okuyun. Başlamak için: `app/preprocess.py`, `app/classifier.py`, `app/search.py`, `ml/train.py`.
