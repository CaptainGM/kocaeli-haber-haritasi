

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import logging
from bson import ObjectId
from datetime import datetime, timedelta
import os
import sys
import io


sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


BACKEND_DIR = os.path.dirname(__file__)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)


FRONTEND_FOLDER = os.path.join(os.path.dirname(__file__), '..', 'frontend')

app = Flask(__name__)
CORS(app)


app.json.ensure_ascii = False  



logger.info("📡 MongoDB bağlantısı başlatılıyor...")

try:
    from database import get_database
    db = get_database()
    logger.info("✅ MongoDB bağlantısı başarılı")
except Exception as e:
    logger.error(f"❌ MongoDB bağlantı hatası: {e}")
    raise Exception("❌ MongoDB bağlantısı zorunludur. MongoDB'yi başlatınız!")


try:
    from processor import NewsProcessor
    logger.info("✅ NewsProcessor modülü yüklendi")
except Exception as e:
    logger.error(f"❌ NewsProcessor import hatası: {e} (scraping endpoint'i devre dışı, API sunucusu yine de çalışır)")
    NewsProcessor = None



def serialize_news(news):
   
    if isinstance(news, dict):
        news['_id'] = str(news.get('_id', ''))
        if isinstance(news.get('published_date'), datetime):
            news['published_date'] = news['published_date'].isoformat()
        if isinstance(news.get('created_at'), datetime):
            news['created_at'] = news['created_at'].isoformat()
        if isinstance(news.get('updated_at'), datetime):
            news['updated_at'] = news['updated_at'].isoformat()
    return news



@app.route('/', methods=['GET'])
def index():
    
    return send_from_directory(FRONTEND_FOLDER, 'index.html')

@app.route('/<path:filename>', methods=['GET'])
def serve_static(filename):
    
    return send_from_directory(FRONTEND_FOLDER, filename)

@app.route('/api/health', methods=['GET'])
def health_check():
    
    return jsonify({
        'status': 'ok',
        'message': 'Server çalışıyor',
        'timestamp': datetime.utcnow().isoformat()
    })

@app.route('/api/test-links', methods=['GET'])
def test_links():
    
    try:
        markers = db.get_aggregated_map_data(days=30)
        
        
        serialized = []
        for m in markers[:3]:
            serialized.append({
                'title': m.get('title'),
                'link': m.get('link'),
                'link_exists': 'link' in m,
                'link_is_none': m.get('link') is None,
                'link_is_empty': m.get('link') == ''
            })
        
        return jsonify({
            'success': True,
            'test_markers': serialized,
            'total_count': len(markers)
        }), 200
    except Exception as e:
        logger.error(f"Test hatası: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/scrape', methods=['POST'])
def trigger_scrape():
   
    try:
        processor = NewsProcessor()
        result = processor.process_articles()
        
        return jsonify({
            'success': True,
            'message': 'Scraping tamamlandı',
            'result': result
        }), 200
    except Exception as e:
        logger.error(f"Scraping hatası: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/news', methods=['GET'])
def get_news():
    
    try:
       
        category = request.args.get('category')
        district = request.args.get('district')
        days = int(request.args.get('days', 3))
        
      
        news_list = db.get_news_by_filters(
            category=category,
            district=district,
            days=days
        )
        
       
        serialized_news = [serialize_news(news) for news in news_list]
        
        return jsonify({
            'success': True,
            'count': len(serialized_news),
            'news': serialized_news
        }), 200
    except Exception as e:
        logger.error(f"Haber sorgu hatası: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/news/<news_id>', methods=['GET'])
def get_single_news(news_id):
   
    try:
        from bson import ObjectId
        
        
        try:
            obj_id = ObjectId(news_id)
        except:
            return jsonify({
                'success': False,
                'error': 'Geçersiz haber ID'
            }), 400
        
        
        news = db.db.news.find_one({'_id': obj_id})
        
        if not news:
            return jsonify({
                'success': False,
                'error': 'Haber bulunamadı'
            }), 404
        
        return jsonify({
            'success': True,
            'news': serialize_news(news)
        }), 200
    except Exception as e:
        logger.error(f"Haber detayı sorgu hatası: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/categories', methods=['GET'])
def get_categories():
    
    try:
        categories = db.get_all_categories()
        
        return jsonify({
            'success': True,
            'categories': categories
        }), 200
    except Exception as e:
        logger.error(f"Kategori sorgu hatası: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/sources', methods=['GET'])
def get_sources():
    
    try:
        sources = db.get_news_sources()
        
        return jsonify({
            'success': True,
            'sources': sources
        }), 200
    except Exception as e:
        logger.error(f"Kaynak sorgu hatası: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/map-data', methods=['GET'])
def get_map_data():
   
    try:
        category = request.args.get('category')
        district = request.args.get('district')
        days = int(request.args.get('days', 3))
        
       
        markers = db.get_aggregated_map_data(
            category=category,
            district=district,
            days=days
        )
        
        logger.info(f"📍 {len(markers)} aggregated marker gönderiliyor")
        
        return jsonify({
            'success': True,
            'markers': markers,
            'count': len(markers)
        }), 200
    except Exception as e:
        logger.error(f"❌ Harita verisi hatası: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/stats', methods=['GET'])
def get_stats():
    
    try:
        stats = db.get_statistics()
        
        return jsonify({
            'success': True,
            'stats': stats
        }), 200
    except Exception as e:
        logger.error(f"❌ Stats hatası: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/debug', methods=['GET'])
def debug_info():
    
    try:
        all_articles = list(db.db.news.find({}, {
            'title': 1, 'latitude': 1, 'longitude': 1, 'location': 1, 
            'published_date': 1, 'category': 1
        }))
        
        from collections import defaultdict
        coords = defaultdict(list)
        for art in all_articles:
            if art.get('latitude') and art.get('longitude'):
                key = (round(art['latitude'], 4), round(art['longitude'], 4))
                coords[key].append({
                    'title': art['title'][:40],
                    'location': art.get('location', 'N/A')
                })
        
        return jsonify({
            'success': True,
            'total_articles': len(all_articles),
            'unique_locations': len(coords),
            'locations': {
                str(coord): {
                    'count': len(titles),
                    'titles': [t['title'] for t in titles[:2]]
                }
                for coord, titles in sorted(coords.items())
            }
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500



@app.errorhandler(404)
def not_found(error):
    return jsonify({
        'success': False,
        'error': 'Sayfa bulunamadı'
    }), 404

@app.errorhandler(500)
def server_error(error):
    return jsonify({
        'success': False,
        'error': 'Server hatası'
    }), 500



@app.before_request
def before_request():
    
    if not db:
        return jsonify({
            'success': False,
            'error': 'MongoDB bağlantısı koptu'
        }), 503


if __name__ == '__main__':
    logger.info("=" * 60)
    logger.info("🚀 Kocaeli Haber Haritası API")
    logger.info("=" * 60)
    logger.info(f"📍 Frontend: {FRONTEND_FOLDER}")
    logger.info(f"💾 Database: MongoDB")
    logger.info(f"🔗 URL: http://localhost:5000")
    logger.info("=" * 60)
    logger.info("\n⏳ Flask başlatılıyor...\n")
    
  
    app.run(host='127.0.0.1', port=5000, debug=True, use_reloader=False)
