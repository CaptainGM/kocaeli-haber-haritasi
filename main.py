
import sys
import os
from pathlib import Path


backend_dir = Path(__file__).parent / 'backend'
sys.path.insert(0, str(backend_dir))

from backend.api import app
import threading
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def run_api_server():
    """Flask API sunucusunu başlat"""
    logger.info("Flask API sunucusu başlatılıyor...")
    app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False)

def main():
    """Ana fonksiyon"""
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║      Kocaeli Haber Haritası - İzleme Sistemi             ║
    ║    Kent Olaylarını Gerçek Zamanlı Takip Etme             ║
    ╚═══════════════════════════════════════════════════════════╝
    """)
    
    print("\nMevccut işlemler:")
    print("1. API sunucusunu başlat")
    print("2. Web scraping çalıştır")
    print("3. Her ikisini de çalıştır")
    print("0. Çıkış")
    
    choice = input("\nSeçim yapın (0-3): ").strip()
    
    if choice == '1':
        logger.info("Yalnız API sunucusu başlatılıyor...")
        run_api_server()
    
    elif choice == '2':
        logger.info("Web scraping başlatılıyor...")
        from backend.processor import NewsProcessor
        processor = NewsProcessor()
        
        try:
            result = processor.process_articles()
            print("\n" + "="*50)
            print("İŞLEME SONUÇLARI")
            print("="*50)
            print(f"Çekilen makaleler: {result['total_scraped']}")
            print(f"İşlenen makaleler: {result['processed']}")
            print(f"Kaydedilen makaleler: {result['saved']}")
            print(f"Duplicate atlanılan: {result['duplicates']}")
            print("="*50)
        except KeyboardInterrupt:
            logger.info("İşlem kullanıcı tarafından durduruldu")
        except Exception as e:
            logger.error(f"Hata: {str(e)}")
        finally:
            processor.scraper.close()
    
    elif choice == '3':
        logger.info("API sunucusu ve scraping aynı anda başlatılıyor...")
        
        
        api_thread = threading.Thread(target=run_api_server, daemon=True)
        api_thread.start()
        
       
        import time
        time.sleep(2)

        from backend.processor import NewsProcessor
        processor = NewsProcessor()
        try:
            while True:
                result = processor.process_articles()
                print("\n" + "="*50)
                print("İŞLEME SONUÇLARI")
                print("="*50)
                print(f"Çekilen makaleler: {result['total_scraped']}")
                print(f"İşlenen makaleler: {result['processed']}")
                print(f"Kaydedilen makaleler: {result['saved']}")
                print(f"Duplicate atlanılan: {result['duplicates']}")
                print("="*50)
                
              
                print("\nSonraki güncelleme 1 saat içinde yapılacak...")
                time.sleep(3600)
                
        except KeyboardInterrupt:
            logger.info("İşlem kullanıcı tarafından durduruldu")
        except Exception as e:
            logger.error(f"Hata: {str(e)}")
        finally:
            processor.scraper.close()
    
    elif choice == '0':
        print("Çıkılıyor...")
        sys.exit(0)
    
    else:
        print("Geçersiz seçim!")
        sys.exit(1)

if __name__ == '__main__':
    main()
