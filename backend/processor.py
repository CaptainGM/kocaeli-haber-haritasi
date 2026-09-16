from scraper import NewsScraper
from data_cleaning import DataCleaner
from classifier import NewsClassifier
from location_extractor import LocationExtractor
from geocoder import GeocodingService
from database import get_database
from similarity_checker import SimilarityChecker
from config import MAX_NEWS_AGE_DAYS, DISTRICTS
from datetime import datetime, timedelta
import logging
from dateutil import parser as date_parser

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class NewsProcessor:
    
    def __init__(self):
        self.scraper = NewsScraper()
        self.cleaner = DataCleaner()
        self.classifier = NewsClassifier()
        self.location_extractor = LocationExtractor()
        self.geocoder = GeocodingService()
        self.db = get_database()
        self.similarity_checker = SimilarityChecker()
    
    def process_articles(self):
       
        logger.info("===== News Processing Started =====")
        
      
        cutoff_date = datetime.utcnow() - timedelta(days=MAX_NEWS_AGE_DAYS)
        deleted = self.db.db.news.delete_many({'published_date': {'$lt': cutoff_date}})
        if deleted.deleted_count > 0:
            logger.info(f"🗑️ {deleted.deleted_count} eski haber silindi (>{MAX_NEWS_AGE_DAYS} gün)")
        
        
        logger.info("Adım 1: Web Scraping...")
        articles = self.scraper.scrape_all()
        
        if not articles:
            logger.warning("Makale bulunamadı!")
            return {
                'total_scraped': 0,
                'processed': 0,
                'saved': 0,
                'duplicates': 0
            }
        
      
        logger.info(f"Adım 2: {len(articles)} makalenin işlenmesi...")
        processed_articles = []
        
        for article in articles:
            try:
              
                title = self.cleaner.clean_title(article['title'])
                content = self.cleaner.clean_news_content(article['content'])
                
                if not title or len(title) < 5:
                    logger.debug(f"Geçersiz başlık, atlanıyor: {article['title'][:30]}")
                    continue
                
              
                import re
                
                clean_text = re.sub(r'https?://\S+', '', f"{title} {content}")  
                clean_text = re.sub(r'\S+\.com\S*', '', clean_text)  
                clean_text = re.sub(r'\S+\.tr\S*', '', clean_text)   
                
                clean_text = re.sub(r'(?:özgür|çağdaş|ses|yeni)\s*kocaeli\s*(?:gazetesi|haber)?', '', clean_text, flags=re.IGNORECASE)
                clean_text = re.sub(r'kocaeli\s*(?:gazetesi|haber\s*sitesi|haber)', '', clean_text, flags=re.IGNORECASE)
                
                clean_text = re.sub(r'yorum\s+yazarak.*$', '', clean_text, flags=re.IGNORECASE | re.DOTALL)
                clean_text_lower = clean_text.lower()
                KOCAELI_TERMS = ['kocaeli'] + [d.lower() for d in DISTRICTS]
                is_kocaeli = any(term in clean_text_lower for term in KOCAELI_TERMS)
                if not is_kocaeli:
                    logger.info(f"⛔ Kocaeli haberi değil (il/ilçe adı yok): '{title[:60]}...'")
                    continue
                
               
                published_date = article.get('published_date')
                if isinstance(published_date, datetime):
                    cutoff_date = datetime.utcnow() - timedelta(days=MAX_NEWS_AGE_DAYS)
                    if published_date < cutoff_date:
                        logger.debug(f"Eski haber atlandı ({published_date.strftime('%d.%m.%Y')}): {title[:50]}")
                        continue
                
            
                category = self.classifier.classify_news(title, content)
                confidence = self.classifier.get_category_confidence(title, content)
                
               
                VALID_CATEGORIES = ['Trafik Kazası', 'Yangın', 'Elektrik Kesintisi', 'Hırsızlık', 'Kültürel Etkinlikler']
                if category not in VALID_CATEGORIES:
                    logger.debug(f"Kategori dışı haber atlandı: {title[:50]}... -> {category}")
                    continue
                
                
                full_text = f"{title} {content}"  
                detailed = self.location_extractor.extract_detailed_location(full_text)
                
                
                location = detailed['full_address']  
                district = detailed['district'] if detailed['district'] else 'İzmit'
                
                
                location_display = detailed['location_text'] if detailed['location_text'] else district
                
                
                if not location or location == "Kocaeli":
                    location = f"{district}, Kocaeli"
                    location_display = district
                
                
                published_date = article.get('published_date')
                if not isinstance(published_date, datetime):
                    published_date = datetime.utcnow()
                
                processed_articles.append({
                    'title': title,
                    'content': content,
                    'link': article['link'],
                    'source': article['source'],
                    'category': category,
                    'confidence': confidence,
                    'location': location,
                    'location_display': location_display,
                    'district': district,
                    'neighborhood': detailed.get('neighborhood'),
                    'street': detailed.get('street'),
                    'published_date': published_date,
                    'latitude': None,
                    'longitude': None
                })
                
                logger.debug(f"İşlendi: {title[:50]}... -> {category}")
                
            except Exception as e:
                logger.error(f"Makale işlenirken hata: {str(e)}")
                continue
        
        logger.info(f"Adım 2 tamamlandı: {len(processed_articles)} makale işlendi")
        
        
        logger.info("Adım 3: Embedding tabanlı benzerlik analizi...")
        groups = self.similarity_checker.find_similar_groups(processed_articles)
        
       
        logger.info("Adım 4: Kaynak birleştirme ve kayıt...")
        saved_count = 0
        merged_count = 0
        skipped_count = 0
        
        for group in groups:
            try:
                
                primary = group[0]
                
                
                news_hash = NewsScraper.generate_news_hash(primary['title'], primary['content'])
                primary['news_hash'] = news_hash
                
                
                existing = self.db.db.news.find_one({'news_hash': news_hash})
                if existing:
                   
                    existing_sources = existing.get('sources', [])
                    if not existing_sources:
                        
                        existing_sources = [{'name': existing.get('source', ''), 'link': existing.get('link', '')}]
                    
                    existing_source_names = {s['name'] for s in existing_sources}
                    new_sources_added = False
                    
                    for art in group:
                        if art['source'] not in existing_source_names:
                            existing_sources.append({'name': art['source'], 'link': art['link']})
                            existing_source_names.add(art['source'])
                            new_sources_added = True
                    
                    if new_sources_added:
                        self.db.db.news.update_one(
                            {'_id': existing['_id']},
                            {'$set': {'sources': existing_sources, 'updated_at': datetime.utcnow()}}
                        )
                        logger.info(f"Kaynak eklendi: {primary['title'][:40]}... -> {len(existing_sources)} kaynak")
                    
                    skipped_count += 1
                    continue
                
                
                sources = []
                source_names = set()
                for art in group:
                    if art['source'] not in source_names:
                        sources.append({'name': art['source'], 'link': art['link']})
                        source_names.add(art['source'])
                
                primary['sources'] = sources
                
                if len(group) > 1:
                    merged_count += len(group) - 1
                    logger.info(
                        f"Birleştirildi: {primary['title'][:40]}... "
                        f"({len(sources)} kaynak: {', '.join(s['name'] for s in sources)})"
                    )
                
              
                news_id = self.db.save_news(primary)
                
                if news_id:
                    saved_count += 1
                    
                   
                    if primary['location']:
                        self._geocode_news(news_id, primary['location'])
                
            except Exception as e:
                logger.error(f"Kayıt işleminde hata: {str(e)}")
                continue
        
        logger.info(f"Adım 4 tamamlandı: {saved_count} haber kaydedildi, {merged_count} benzer birleştirildi, {skipped_count} duplicate atlandı")
        logger.info("===== News Processing Completed =====")
        
        return {
            'total_scraped': len(articles),
            'processed': len(processed_articles),
            'saved': saved_count,
            'merged': merged_count,
            'duplicates': skipped_count
        }
    
    def _geocode_news(self, news_id, location):
        
        try:
            result = self.geocoder.geocode_location(location)
            
            if result:
                # Kocaeli sınırları kontrol
                if self.geocoder.is_in_kocaeli(result['latitude'], result['longitude']):
                    self.db.update_news_geocoding(
                        news_id,
                        result['latitude'],
                        result['longitude']
                    )
                    logger.debug(f"Geocoding başarılı: {location} -> {result['latitude']}, {result['longitude']}")
                else:
                    logger.warning(f"Koordinat Kocaeli sınırları dışında: {location}")
            else:
                logger.warning(f"Geocoding başarısız: {location}")
        except Exception as e:
            logger.error(f"Geocoding hatası: {str(e)}")


def main():
    
    processor = NewsProcessor()
    
    try:
        result = processor.process_articles()
        
        print("\n" + "="*50)
        print("İŞLEME SONUÇLARI")
        print("="*50)
        print(f"Çekilen makaleler: {result['total_scraped']}")
        print(f"İşlenen makaleler: {result['processed']}")
        print(f"Kaydedilen makaleler: {result['saved']}")
        print(f"Birleştirilen (benzer): {result.get('merged', 0)}")
        print(f"Duplicate atlanılan: {result['duplicates']}")
        print("="*50)
        
    except KeyboardInterrupt:
        logger.info("İşlem kullanıcı tarafından durduruldu")
    except Exception as e:
        logger.error(f"Beklenmedik hata: {str(e)}")
    finally:
        processor.scraper.close()


if __name__ == "__main__":
    main()
