from geopy.geocoders import GoogleV3
from geopy.exc import GeocoderTimedOut, GeocoderUnavailable
from config import GOOGLE_GEOCODING_API_KEY, KOCAELI_LANDMARKS
import logging
import time

logger = logging.getLogger(__name__)

class GeocodingService:
    
    def __init__(self):
        self.cache = {}  
        
        if GOOGLE_GEOCODING_API_KEY:
            try:
                self.geocoder = GoogleV3(api_key=GOOGLE_GEOCODING_API_KEY, timeout=10)
                self.available = True
            except Exception as e:
                logger.warning(f"Google Geocoding API başlatılamadı: {str(e)}")
                self.available = False
        else:
            logger.warning("Google Geocoding API Key ayarlanmamış")
            self.available = False
    
    def geocode_location(self, location_text):
       
        if not location_text:
            return None
        
        
        if location_text in self.cache:
            return self.cache[location_text]
        
      
        has_detail = any(kw in location_text.lower() for kw in [
            'mahallesi', 'caddesi', 'cadde', 'sokak', 'sokağı', 'bulvarı', 'bulvar',
            'mah.', 'cad.', 'sk.', 'blv.'
        ])
        
       
        if has_detail and self.available:
            try:
                if 'kocaeli' in location_text.lower():
                    search_text = f"{location_text}, Türkiye"
                else:
                    search_text = f"{location_text}, Kocaeli, Türkiye"
                
                location = self.geocoder.geocode(search_text)
                
                if location:
                    result = {
                        'latitude': location.latitude,
                        'longitude': location.longitude,
                        'address': location.address,
                        'source': 'google'
                    }
                    self.cache[location_text] = result
                    logger.info(f"📍 Geocode (detaylı): {location_text} -> {location.latitude}, {location.longitude}")
                    return result
                else:
                    logger.warning(f"Detaylı geocode başarısız, landmark'a düşülüyor: {location_text}")
            except Exception as e:
                logger.error(f"Geocoding hatası: {str(e)}")
        
      
        for landmark, coords in KOCAELI_LANDMARKS.items():
            if landmark.lower() in location_text.lower():
                result = {'latitude': coords[0], 'longitude': coords[1], 'source': 'landmark'}
                self.cache[location_text] = result
                return result
        
        
        if self.available:
            try:
                
                if 'kocaeli' in location_text.lower():
                    search_text = f"{location_text}, Türkiye"
                else:
                    search_text = f"{location_text}, Kocaeli, Türkiye"
                
                location = self.geocoder.geocode(search_text)
                
                if location:
                    result = {
                        'latitude': location.latitude,
                        'longitude': location.longitude,
                        'address': location.address,
                        'source': 'google'
                    }
                    self.cache[location_text] = result
                    logger.info(f"Geocode başarılı: {location_text} -> {location.latitude}, {location.longitude}")
                    return result
                else:
                    logger.warning(f"Geocode başarısız: {location_text}")
                    return None
                
            except GeocoderTimedOut:
                logger.error(f"Geocoding timeout: {location_text}")
                return None
            except GeocoderUnavailable:
                logger.error(f"Geocoding service kullanılamıyor")
                return None
            except Exception as e:
                logger.error(f"Geocoding hatası: {str(e)}")
                return None
        else:
          
            logger.warning(f"API Key olmadan geocoding yapılamıyor: {location_text}")
            return None
    
    def reverse_geocode(self, latitude, longitude):
        """Koordinattan adres çıkar"""
        if not self.available:
            return None
        
        try:
            location = self.geocoder.reverse(f"{latitude}, {longitude}")
            return location.address
        except Exception as e:
            logger.error(f"Reverse geocoding hatası: {str(e)}")
            return None
    
    def is_in_kocaeli(self, latitude, longitude):
       
        
        if 40.55 <= latitude <= 40.98 and 29.20 <= longitude <= 30.05:
            return True
        return False



if __name__ == "__main__":
    geocoder = GeocodingService()
    
    test_location = "İzmit, Kocaeli"
    result = geocoder.geocode_location(test_location)
    
    if result:
        print(f"Konum: {test_location}")
        print(f"Latitude: {result['latitude']}")
        print(f"Longitude: {result['longitude']}")
        print(f"Kaynak: {result.get('source', 'unknown')}")
    else:
        print("Geocoding başarısız")
