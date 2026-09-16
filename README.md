# Kocaeli Haber Haritası

Kocaeli'ndeki yerel haberleri toplayıp sınıflandıran, konumlarını tespit ederek harita üzerinde neredeyse gerçek zamanlı gösteren bir kent olayları izleme sistemi.

İzmit bölgesinde kategoriye göre renklendirilmiş olay pinleri (trafik kazası, yangın, elektrik kesintisi, hırsızlık):

![Çalışan harita](calisan-harita.jpeg)

## Mimari

```mermaid
flowchart LR
    S[Scraper] --> C[Classifier]
    C --> LE["Location Extractor + Geocoder"]
    LE --> SC[Similarity Checker]
    SC --> DB[(MongoDB)]
    DB --> API[Flask API]
    API --> F["Frontend + Google Maps"]
```

## Nasıl çalışır

1. **Scraper** — yerel haber kaynaklarını tarar (BeautifulSoup / Selenium)
2. **Classifier** — haberleri kategorilere ayırır (scikit-learn)
3. **Location extractor / Geocoder** — haber metninden konum çıkarır, Google Geocoding API ile koordinata çevirir
4. **Similarity checker** — tekrarlayan/benzer haberleri ayıklar
5. **Database** — sonuçlar MongoDB'de saklanır
6. **API + Frontend** — Flask API ve Google Maps tabanlı arayüz ile haberler harita üzerinde gösterilir

## Teknoloji

- Python: Flask, Flask-CORS, BeautifulSoup4, Selenium, lxml, scikit-learn, geopy, google-cloud-translate, pymongo
- MongoDB
- Frontend: HTML/CSS/JS, Google Maps JavaScript API

## 🐳 Hızlı Başlangıç (Docker)

```bash
docker compose up
```

API `http://localhost:5000` adresinde açılır, MongoDB otomatik ayağa kalkar. Haritanın görünmesi için `frontend/index.html` içindeki `YOUR_GOOGLE_MAPS_API_KEY_HERE` yerine kendi Google Maps API anahtarınızı girmeniz gerekir (bkz. Kurulum).

## Manuel Kurulum

```bash
pip install -r requirements.txt
```

`.env.example` dosyasını `.env` olarak kopyalayıp kendi bilgilerinizi girin:

```bash
copy .env.example .env
```

- `MONGODB_URI` — çalışan bir MongoDB instance'ının bağlantı adresi
- `GOOGLE_GEOCODING_API_KEY` — Google Cloud Console'dan alınacak bir Geocoding API anahtarı

Ayrıca `frontend/index.html` içindeki Google Maps script etiketindeki `YOUR_GOOGLE_MAPS_API_KEY_HERE` yerine, Maps JavaScript API'nin açık olduğu kendi anahtarınızı yazmanız gerekir.

## Çalıştırma

```bash
python main.py
```

Windows'ta `START.bat` ile de başlatılabilir.

## Not

`sentence-transformers` / `transformers` paketlerinin çok yeni sürümleri bazı `torch` kurulumlarıyla uyumsuz olabiliyor (`DTensor` import hatası). Bu durumda API sunucusu (harita/filtre arayüzü) yine sorunsuz çalışır, sadece `/api/scrape` (benzerlik kontrollü haber toplama) uç noktası devre dışı kalır — `backend/api.py` bunu zaten yakalayıp uygulamanın çökmesini önler.
