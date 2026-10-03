# Kocaeli Haber Haritası

Kocaeli'deki yerel haberleri toplayıp kategorilere ayıran, haberin geçtiği yeri bulup harita üzerinde gösteren bir uygulama.

İzmit çevresinde olaylar kategorisine göre renkli pinlerle gösteriliyor (trafik kazası, yangın, elektrik kesintisi, hırsızlık):

![Harita](calisan-harita.jpeg)

## Nasıl çalışıyor

1. Scraper yerel haber sitelerinden haberleri çekiyor (BeautifulSoup, Selenium)
2. Classifier haberi kategoriye ayırıyor (scikit-learn)
3. Haber metninden konum çıkarılıp Google Geocoding API ile koordinata çevriliyor
4. Benzer ya da tekrar eden haberler ayıklanıyor
5. Sonuçlar MongoDB'ye yazılıyor
6. Flask API haberleri veriyor, arayüz bunları Google Maps üzerinde gösteriyor

## Kullanılanlar

Python (Flask, BeautifulSoup4, Selenium, scikit-learn, geopy, pymongo), MongoDB, HTML/CSS/JS, Google Maps JavaScript API

## Çalıştırma

Docker ile:

```
docker compose up
```

API `http://localhost:5000` adresinde açılır, MongoDB de beraber kalkar.

Docker olmadan:

```
pip install -r requirements.txt
copy .env.example .env
python main.py
```

`.env` içine iki şey yazılmalı:

- `MONGODB_URI`: MongoDB bağlantı adresi
- `GOOGLE_GEOCODING_API_KEY`: Google Cloud'dan alınan Geocoding API anahtarı

Harita görünsün diye `frontend/index.html` içindeki `YOUR_GOOGLE_MAPS_API_KEY_HERE` yerine kendi Google Maps API anahtarınızı yazmanız gerekiyor. Windows'ta `START.bat` ile de başlatılabilir.

## Not

`sentence-transformers` ve `transformers` paketlerinin çok yeni sürümleri bazı `torch` kurulumlarıyla çalışmıyor (`DTensor` import hatası). Bu durumda harita ve filtre arayüzü yine çalışıyor, sadece `/api/scrape` (benzerlik kontrollü haber toplama) çalışmıyor. `backend/api.py` bu hatayı yakaladığı için uygulama çökmüyor.
