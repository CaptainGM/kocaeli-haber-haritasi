import re
from config import DISTRICTS, KOCAELI_LANDMARKS
import logging

logger = logging.getLogger(__name__)

class LocationExtractor:
    
    def __init__(self):
        self.districts = DISTRICTS
        self.landmarks = KOCAELI_LANDMARKS
    
    def extract_locations(self, text):
        
        locations = []
        text_lower = text.lower()
        
        
        for district in self.districts:
            if district.lower() in text_lower:
                locations.append({
                    'location': district,
                    'type': 'district',
                    'confidence': 0.95
                })
        
        
        street_keywords = '|'.join(['sokak', 'cadde', 'bulvar', 'caddesi', 'cad', 'sk', 'blv',
                                     'sokağı', 'caddesinde', 'bulvarı', 'sokağında'])
        street_pattern = rf'([A-Za-zçğıöşüÇĞİÖŞÜ][a-zçğıöşüA-Za-zÇĞİÖŞÜ]+(?:\s+[A-Za-zçğıöşüÇĞİÖŞÜ][a-zçğıöşüA-Za-zÇĞİÖŞÜ]+)*)\s+(?:{street_keywords})'
        
        for match in re.finditer(street_pattern, text, re.IGNORECASE):
            location_text = match.group(0).strip()
            if len(location_text) >= 5:
                locations.append({
                    'location': location_text,
                    'type': 'street',
                    'confidence': 0.85
                })
        
        
        location_keywords = ['hastane', 'okul', 'park', 'otopark', 'stadyum', 'tiyatro', 'müze', 
                           'market', 'alışveriş', 'durak', 'istasyon', 'garı', 'kütüphane', 'merkez', 
                           'restoran', 'kafe', 'catering']
        
        for loc_type in location_keywords:
            pattern = rf'([A-Za-zçğıöşüÇĞİÖŞÜ][a-zçğıöşüA-Za-zÇĞİÖŞÜ]+(?:\s+[A-Za-zçğıöşüÇĞİÖŞÜ][a-zçğıöşüA-Za-zÇĞİÖŞÜ]+)*)\s+{loc_type}'
            
            for match in re.finditer(pattern, text, re.IGNORECASE):
                location_text = match.group(0).strip()
                if len(location_text) >= 5:
                    locations.append({
                        'location': location_text,
                        'type': 'place',
                        'confidence': 0.80
                    })
        
        
        apos_loc = r"['\u2019\u02bc]"
        mahalle_pattern = rf'([A-Za-zçğıöşüÇĞİÖŞÜ]+(?:\s+[A-Za-zçğıöşüÇĞİÖŞÜ]+)*)\s+(?:mahallesi|mahallesinde|mahallesi{apos_loc}nde|mahallesi{apos_loc}ndeki|mah\.)'
        
        for match in re.finditer(mahalle_pattern, text, re.IGNORECASE):
            location_text = match.group(0).strip()
            if len(location_text) >= 5:
                locations.append({
                    'location': location_text,
                    'type': 'neighborhood',
                    'confidence': 0.90
                })
        
       
        seen = set()
        unique_locations = []
        
        for loc in sorted(locations, key=lambda x: x['confidence'], reverse=True):
            key = (loc['location'].lower(), loc['type'])
            if key not in seen:
                seen.add(key)
                unique_locations.append(loc)
        
        return unique_locations
    
    def extract_detailed_location(self, text):
       
        if not text:
            return {
                'full_address': None,
                'neighborhood': None,
                'street': None,
                'district': None,
                'location_text': None
            }
        
        neighborhood = None
        street = None
        district = None
        
        
        apos = r"['\u2019\u02bc]"  
        mahalle_suffix = rf"(?:[Mm]ahallesi|[Mm]ahallesinde|[Mm]ahallesi{apos}nde|[Mm]ahallesi{apos}ndeki|[Mm]ahallesi{apos}ne|[Mm]ah\.)"
        
        mahalle_patterns = [
            
            rf'([A-ZÇĞİÖŞÜ][a-zçğıöşü]+(?:\s+[A-ZÇĞİÖŞÜ][a-zçğıöşü]+){{0,3}})\s+{mahalle_suffix}',
            
            rf'([A-Za-zÇĞİÖŞÜçğıöşü]{{3,}}(?:\s+[A-Za-zÇĞİÖŞÜçğıöşü]{{3,}})+)\s+{mahalle_suffix}',
           
            rf'([A-Za-zÇĞİÖŞÜçğıöşü]{{3,20}})\s+{mahalle_suffix}',
        ]
        
        for pattern in mahalle_patterns:
            match = re.search(pattern, text)
            if match:
                raw = match.group(1).strip()
              
                skip_words = ['de', 'te', 'da', 'ta', 'nde', 'deki', 'ndeki', 
                             'sıralarında', 'ilçesinde', 'ilçesine', 'ilçesi', 'bulunan',
                             'olan', 'yer', 'alan', 'yakın', 'karşı', 'olay',
                             'gece', 'saatlerinde', 'sabah', 'akşam', 'tarihinde',
                             'bağlı', 'tarafından', 'nin', 'nın', 'nün', 'nun',
                             'büyükşehir', 'belediye', 'belediyesi',
                             'zmit', 'ebze', 'ölcük', 'arıca', 'erince']
                words = raw.split()
                
                district_lower = [d.lower() for d in self.districts]
                all_skip = set(skip_words) | set(district_lower)
                while words and words[0].lower() in all_skip:
                    words.pop(0)
                if words:
                    raw = ' '.join(words)
                
                if len(raw) >= 2 and raw.lower() not in ['bir', 'bu', 'o', 'her', 'bazı', 'de', 'te']:
                    
                    neighborhood = ' '.join(w.capitalize() for w in raw.split()) + " Mahallesi"
                    logger.info(f"  📍 Mahalle bulundu: {neighborhood}")
                    break
        
       
        search_text_for_street = text
        if neighborhood:
            mahalle_match = re.search(
                rf'(?:{mahalle_suffix})',
                text, re.IGNORECASE
            )
            if mahalle_match:
                search_text_for_street = text[mahalle_match.end():]
        
       
        cadde_kök = rf"(?:[Cc]addesi|[Cc]addesinde|[Cc]addesi{apos}nde|[Cc]adde(?![a-zçğıöşü])|[Cc]ad\.)"
        sokak_kök = rf"(?:[Ss]okağı|[Ss]okağında|[Ss]okak{apos}ta|[Ss]okak(?![a-zçğıöşüA-ZÇĞİÖŞÜ])|[Ss]k\.)"
        bulvar_kök = rf"(?:[Bb]ulvarı|[Bb]ulvar(?![a-zçğıöşü])|[Bb]lv\.)"
        cadde_suffix = rf"({cadde_kök}|{sokak_kök}|{bulvar_kök})"
        
        street_patterns = [
           
            rf'([A-ZÇĞİÖŞÜ][a-zçğıöşü]+(?:\s+[A-ZÇĞİÖŞÜ][a-zçğıöşü]+){{0,3}})\s+{cadde_suffix}',
            
            rf'([a-zçğıöşü]{{3,}}(?:\s+[a-zçğıöşü]{{3,}})+)\s+{cadde_suffix}',
            
            rf'([a-zçğıöşü]{{3,20}})\s+{cadde_suffix}',
        ]
        
        
        patterns_to_use = street_patterns if neighborhood else street_patterns[:1]
        
        for pattern in patterns_to_use:
           
            for match in re.finditer(pattern, search_text_for_street):
                raw_name = match.group(1).strip()
                raw_type = match.group(2).strip()
                
                
                words = raw_name.split()
                if len(words) > 4:
                    continue
                
            
                if 'mahallesi' in raw_name.lower():
                    continue
                
               
                not_street = {'bir', 'bu', 'her', 'bazı', 'ile', 'ama', 'veya',
                             'olan', 'için', 'gibi', 'daha', 'çok', 'var', 'yok',
                             'gece', 'sabah', 'akşam', 'gün', 'saat'}
                if raw_name.lower() in not_street:
                    continue
                
                if len(raw_name) >= 2:
                    raw_name = ' '.join(w.capitalize() for w in raw_name.split())
                    
                    if 'cadde' in raw_type.lower() or 'cad' in raw_type.lower():
                        street = raw_name + " Caddesi"
                    elif 'sokak' in raw_type.lower() or 'sk' in raw_type.lower():
                        street = raw_name + " Sokak"
                    elif 'bulvar' in raw_type.lower() or 'blv' in raw_type.lower():
                        street = raw_name + " Bulvarı"
                    else:
                        street = raw_name + " " + raw_type
                    logger.info(f"  📍 Cadde/Sokak bulundu: {street}")
                    break
            if street:
                break
        
       
        text_lower = text.lower()
        
        
        first_sentence = text.split('.')[0] if '.' in text else text[:200]
        first_lower = first_sentence.lower()
        
        
        first_match_pos = len(first_lower) + 1
        for d in self.districts:
            pos = first_lower.find(d.lower())
            if pos != -1 and pos < first_match_pos:
                first_match_pos = pos
                district = d
        
        if district:
            logger.info(f"  📍 İlçe bulundu (başlık): {district}")
        else:
            
            first_match_pos = len(text_lower) + 1
            for d in self.districts:
                pos = text_lower.find(d.lower())
                if pos != -1 and pos < first_match_pos:
                    first_match_pos = pos
                    district = d
            if district:
                logger.info(f"  📍 İlçe bulundu (içerik): {district}")
        
       
        address_parts = []
        if neighborhood:
            address_parts.append(neighborhood)
        if street:
            address_parts.append(street)
        if district:
            address_parts.append(district)
        
        
        address_parts.append("Kocaeli")
        
        full_address = ", ".join(address_parts)
        
       
        if neighborhood and street:
            location_text = f"{neighborhood}, {street}"
        elif neighborhood:
            location_text = neighborhood
        elif street:
            location_text = street
        elif district:
            location_text = district
        else:
            location_text = None
        
        result = {
            'full_address': full_address,
            'neighborhood': neighborhood,
            'street': street,
            'district': district if district else 'İzmit',
            'location_text': location_text
        }
        
        logger.info(f"  📍 Detaylı konum: {full_address}")
        return result
    
    def extract_primary_location(self, text):
        
        if not text:
            return None
            
        locations = self.extract_locations(text)
        
        if not locations:
            logger.warning(f"Konum bulunamadı metin için: {text[:50]}")
            return None
        
       
        primary = locations[0]
        
        logger.info(f"✓ Birincil konum bulundu: '{primary['location']}' (type={primary['type']}, conf={primary['confidence']})")
        return primary['location']
    
    def resolve_to_district(self, location_text):
        """Konum metnini ilçeye dönüştür"""
        if not location_text:
            return "İzmit"  
        
        location_lower = location_text.lower()
        
       
        for district in self.districts:
            if district.lower() in location_lower:
                return district
        
        
        first_word = location_lower.split()[0]
        for district in self.districts:
            if district.lower().startswith(first_word):
                return district
        
       
        return "İzmit"
    
    def get_landmark_coordinates(self, location_text):
        """Referans nokta ise koordinatlarını döndür"""
        if not location_text:
            return None
        
        location_lower = location_text.lower()
        
        
        for landmark, coords in self.landmarks.items():
            if landmark.lower() in location_lower:
                return coords
        
        return None



if __name__ == "__main__":
    extractor = LocationExtractor()
    
    tests = [
        "İzmit'te Böbrek Caddesi'nde bir yangın çıktı",
        "Körfez'de Nazende Restoran",
        "körfez'in incisi: nazende restoran",
        "Olay, akşam saat 22.00 sıralarında Yeni Yalı Mahallesi Hamit Kaplan Caddesinde meydana geldi",
        "Gebze ilçesinde Adem Yavuz Mahallesi Fatih Caddesi'nde bir yangın çıktı",
        "Derince'de Çenedağ Mahallesi'ndeki fabrikada yangın",
        "Gölcük'te Değirmendere Mahallesi İstasyon Sokak'ta patlama oldu",
    ]
    
    for text in tests:
        print(f"Text: {text[:80]}...")
        detail = extractor.extract_detailed_location(text)
        print(f"  Mahalle: {detail['neighborhood']}")
        print(f"  Cadde: {detail['street']}")
        print(f"  İlçe: {detail['district']}")
        print(f"  Geocoding adresi: {detail['full_address']}")
        print(f"  Konum metni: {detail['location_text']}")
        print()
