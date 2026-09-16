from pymongo import MongoClient, ASCENDING
from pymongo.errors import DuplicateKeyError
from config import MONGODB_URI, MONGODB_DB
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class Database:
    def __init__(self):
        self.client = MongoClient(MONGODB_URI)
        self.db = self.client[MONGODB_DB]
        self._init_collections()
    
    def _init_collections(self):
      
        if 'news' not in self.db.list_collection_names():
            self.db.create_collection('news')
        
        
        self.db.news.create_index([('news_hash', ASCENDING)], unique=True, sparse=True)
        self.db.news.create_index([('category', ASCENDING)])
        self.db.news.create_index([('source', ASCENDING)])
        self.db.news.create_index([('published_date', ASCENDING)])
        self.db.news.create_index([('latitude', ASCENDING), ('longitude', ASCENDING)])
    
    def save_news(self, news_data):
       
        try:
            news_data['created_at'] = datetime.utcnow()
            news_data['updated_at'] = datetime.utcnow()
            
            result = self.db.news.insert_one(news_data)
            logger.info(f"Haber kaydedildi: {result.inserted_id}")
            return result.inserted_id
        except DuplicateKeyError:
            logger.warn(f"Tekrar eden haber: {news_data.get('title')}")
            return None
        except Exception as e:
            logger.error(f"Haber kaydedilirken hata: {str(e)}")
            return None
    
    def update_news_geocoding(self, news_id, latitude, longitude):
        
        try:
            result = self.db.news.update_one(
                {'_id': news_id},
                {'$set': {
                    'latitude': latitude,
                    'longitude': longitude,
                    'updated_at': datetime.utcnow()
                }}
            )
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Geocoding güncellenirken hata: {str(e)}")
            return False
    
    def get_news_by_filters(self, category=None, district=None, days=3):
        
        from datetime import timedelta
        import pytz
        
        query = {}
        
        if category:
            query['category'] = category
        
        if district:
            query['district'] = district
        
      
        start_date = datetime.utcnow() - timedelta(days=days)
        query['published_date'] = {'$gte': start_date}
        
        
        query['latitude'] = {'$exists': True, '$ne': None}
        query['longitude'] = {'$exists': True, '$ne': None}
        
        try:
            news_list = list(self.db.news.find(query).sort('published_date', -1))
            return news_list
        except Exception as e:
            logger.error(f"Haber sorgulanırken hata: {str(e)}")
            return []
    
    def check_duplicate(self, news_hash):
        
        try:
            result = self.db.news.find_one({'news_hash': news_hash})
            return result is not None
        except Exception as e:
            logger.error(f"Duplicate kontrol edilirken hata: {str(e)}")
            return False
    
    def get_all_categories(self):
        
        try:
            return list(self.db.news.distinct('category'))
        except Exception as e:
            logger.error(f"Kategoriler alınırken hata: {str(e)}")
            return []
    
    def get_news_sources(self):
        
        try:
            return list(self.db.news.distinct('source'))
        except Exception as e:
            logger.error(f"Kaynaklar alınırken hata: {str(e)}")
            return []
    
    def get_aggregated_map_data(self, category=None, district=None, days=30):
       
        from datetime import timedelta
        from collections import defaultdict
        import math
        
        query = {
            'latitude': {'$exists': True, '$ne': None},
            'longitude': {'$exists': True, '$ne': None},
            'published_date': {'$gte': datetime.utcnow() - timedelta(days=days)}
        }
        
        if category:
            query['category'] = category
        if district:
            query['district'] = district
        
        try:
            articles = list(self.db.news.find(query).sort('published_date', -1))
            
          
            location_groups = defaultdict(list)
            for art in articles:
                lat_rounded = round(art['latitude'], 3)
                lng_rounded = round(art['longitude'], 3)
                location_key = (lat_rounded, lng_rounded)
                location_groups[location_key].append(art)
            
            
            markers = []
            for location_key, location_articles in location_groups.items():
                base_lat, base_lng = location_key
                
                for i, art in enumerate(location_articles):
                  
                    if len(location_articles) > 1 and i > 0:
                        angle = (2 * math.pi * i) / min(len(location_articles), 12)
                        radius = 0.003 * (1 + i // 12) 
                        lat = base_lat + radius * math.cos(angle)
                        lng = base_lng + radius * math.sin(angle)
                    else:
                        lat = base_lat
                        lng = base_lng
                    
                    markers.append({
                        'id': str(art['_id']),
                        'lat': lat,
                        'lng': lng,
                        'title': art['title'],
                        'content': art['content'][:150] if art.get('content') else '',
                        'category': art.get('category', 'Diğer'),
                        'location': art.get('location_display', '') or art.get('location', ''),
                        'district': art.get('district', ''),
                        'neighborhood': art.get('neighborhood', ''),
                        'street': art.get('street', ''),
                        'published_date': art['published_date'].isoformat() if art.get('published_date') else '',
                        'source': art.get('source', ''),
                        'sources': art.get('sources', []),
                        'link': art.get('link', ''),
                        'articles_count': 1,
                        'articles_at_location': [{
                            'title': art['title'],
                            'category': art.get('category', 'Diğer'),
                            'source': art.get('source', ''),
                            'sources': art.get('sources', []),
                            'published_date': art['published_date'].isoformat() if art.get('published_date') else '',
                            'link': art.get('link', '')
                        }]
                    })
            
            return markers
        except Exception as e:
            logger.error(f"Harita verisi hatası: {str(e)}")
            return []
    
    def get_statistics(self):
        
        try:
            total = self.db.news.count_documents({})
            categories = {}
            sources = set()
            
            for doc in self.db.news.find({}):
                cat = doc.get('category', 'Bilinmiyor')
                categories[cat] = categories.get(cat, 0) + 1
                if doc.get('source'):
                    sources.add(doc['source'])
            
            return {
                'total_news': total,
                'categories_count': categories,
                'unique_sources': len(sources)
            }
        except Exception as e:
            logger.error(f"İstatistik hesaplanırken hata: {str(e)}")
            return {'total_news': 0, 'categories_count': {}, 'unique_sources': 0}
    
    def close(self):
        
        self.client.close()



_db_instance = None

def get_database():
    global _db_instance
    if _db_instance is None:
        _db_instance = Database()
    return _db_instance
