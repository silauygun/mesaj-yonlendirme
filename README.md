# Akıllı Mesaj Yönlendirme

Gelen müşteri mesajını konusuna, duygusuna ve önceliğine göre etiketleyip ilgili birime yönlendiren bir API ve yönetim paneli.

**Canlı demo:** _yayınladıktan sonra bağlantıyı buraya ekle_ (ücretsiz sunucu uykudaysa açılması bir dakika sürebilir)

## Nasıl çalışıyor?

```
mesaj → kişisel bilgiyi maskele → konu (Gemini) → duygu (TF-IDF modeli) → öncelik (kurallar) → SQLite → panel
```

- **Konu:** 6 konudan biri. Gemini cevap vermezse kelime kuralları devreye girer, mesaj kaybolmaz.
- **Duygu:** [turkce-yorum-analizi](https://github.com/silauygun/turkce-yorum-analizi) projesinde eğitilen model.
- **Öncelik:** Açık kurallarla belirlenir. Güvenlik ya da hukuki risk içeren mesajlar her zaman öne alınır.
- **Düzeltme:** Temsilci konuyu değiştirebilir; her düzeltme, sistemin nerede yanıldığını görmek için saklanır.

## API

| İstek | İşi |
|---|---|
| `POST /mesajlar` | Mesajı etiketler ve yönlendirir |
| `GET /mesajlar?konu=&durum=&oncelik=` | Listeler, süzer |
| `PATCH /mesajlar/{id}` | Konuyu düzeltir ya da mesajı kapatır |
| `GET /istatistik` | Birimlere göre özet |
| `GET /saglik` | Servis kontrolü |

Etkileşimli belgeler: `/docs`

## Sonuçlar

Konu tahmini, elle etiketlenen 55 mesajda ölçüldü. Etiketleme sırasında sistemin tahmini gösterilmedi.

| Yöntem | Doğruluk | Makro F1 | Doğru sayısı |
|---|---|---|---|
| Kelime kuralları (yedek) | %58 | 0,62 | 32 / 55 |
| **Gemini** | **%84** | **0,84** | **46 / 55** |

| Mesajın kaynağı | Kelime kuralları | Gemini |
|---|---|---|
| Hazırlanmış örnekler | 20 / 30 | 27 / 30 |
| Öğrencinin sistemi görmeden yazdıkları | 8 / 15 | 11 / 15 |
| Gerçek ürün yorumları | 4 / 10 | 8 / 10 |

## Bulgular

- **Gemini "iade" konusuna fazla kayıyor.** Farklı karar verdiği 9 mesajın 7'sine iade dedi. Örneğin "Kulaklık bozukmuş sol taraf cızırdıyor iade istiyorum" mesajını insan arıza, Gemini iade saydı.
- **Farkların çoğu iki birime birden uyan mesajlar.** "Ürün hem bozuk hem de istediğim ürün değil" gibi. Tek konu seçme zorunluluğu burada sınır oluşturuyor; sonraki adım ikinci bir konu alanı eklemek olurdu.
- **Panelde konu düzeltme bu yüzden var.** Kabaca her 6 mesajdan 1'inde temsilcinin düzeltmesi gerekebilir.

## Bilinen sınırlar

- Test kümesi küçük ve tek kişi etiketledi; başka biri bazı mesajları farklı etiketleyebilirdi.
- Duygu modeli ürün yorumlarıyla eğitildi; destek mesajlarında daha çok yanılabilir.
- Maskeleme bilinen biçimleri yakalar (telefon, e-posta, kart, IBAN, kimlik no). İsim ve adresleri yakalamaz.
- Ücretsiz sunucuda veritabanı kalıcı değildir. Demo için yeterli, gerçek kullanımda PostgreSQL gerekir.
- Panelde kullanıcı girişi yoktur; demo ziyaretçileri yalnızca kendi mesajlarını görür.

## Çalıştırma

```bash
pip install -r requirements.txt
# .env.ornek dosyasını .env adıyla kopyala, Gemini anahtarını yaz
uvicorn uygulama.ana:app
```

Docker ile:

```bash
docker build -t mesaj-yonlendirme .
docker run -p 8000:8000 --env-file .env mesaj-yonlendirme
```

Testler: `pip install -r requirements-test.txt`, sonra `python -m pytest`

## Veri

Test mesajlarının bir kısmı [fthbrmnby/turkish-text-data](https://github.com/fthbrmnby/turkish-text-data) yorumlarındandır (CC BY-SA 4.0).
