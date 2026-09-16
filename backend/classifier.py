import re
from config import NEWS_CATEGORIES
import logging

logger = logging.getLogger(__name__)


try:
    from config import CATEGORY_EXCLUDE
except ImportError:
    CATEGORY_EXCLUDE = {}

class NewsClassifier:
    
    def __init__(self):
        self.categories = NEWS_CATEGORIES
        self.excludes = CATEGORY_EXCLUDE
    
    @staticmethod
    def normalize_for_matching(text):
        
        text = text.lower()
        text = re.sub(r'[^a-zçğıöşüA-ZÇĞİÖŞÜ0-9\s]', '', text)
        return text
    
    def _is_excluded(self, category, title, content):
       
        exclude_keywords = self.excludes.get(category, [])
        if not exclude_keywords:
            return False
        title_lower = title.lower()
        content_lower = content.lower() if content else ""
        for exc in exclude_keywords:
            exc_lower = exc.lower()
            if exc_lower in title_lower or exc_lower in content_lower:
                logger.info(f"⛔ Dışlama: '{title[:50]}...' → '{exc}' bulundu, {category} değil")
                return True
        return False
    
    def classify_news(self, title, content):
      
        combined_text = f"{title} {content}".lower()
        title_lower = title.lower()
        
        category_scores = {}
        
        for category, keywords in self.categories.items():
            score = 0
            for keyword in keywords:
                kw = keyword.lower()
                
                count = combined_text.count(kw)
                
                if count > 0:
                    
                    if kw in title_lower:
                        score += count * 3
                    else:
                        score += count * 1
            
            
            if score > 0 and self._is_excluded(category, title, content):
                score = 0
            
            if score > 0:
                category_scores[category] = score
        
        if not category_scores:
            return "Diğer"
        
       
        category = max(category_scores, key=category_scores.get)
        logger.info(f"Haber sınıflandırıldı: {category} (skor: {category_scores[category]})")
        return category
    
    def get_category_confidence(self, title, content):
       
        combined_text = f"{title} {content}".lower()
        title_lower = title.lower()
        
        category_scores = {}
        
        for category, keywords in self.categories.items():
            score = 0
            for keyword in keywords:
                kw = keyword.lower()
                count = combined_text.count(kw)
                
                if count > 0:
                    if kw in title_lower:
                        score += count * 3
                    else:
                        score += count * 1
            
            if score > 0:
                category_scores[category] = score
        
        if not category_scores:
            return 0.0
        
        total = sum(category_scores.values())
        max_score = max(category_scores.values())
        
        
        confidence = min(max_score / max(1, total / 2), 1.0)
        return confidence



if __name__ == "__main__":
    classifier = NewsClassifier()
    
    test_title = "İzmit'te trafik kazası"
    test_content = "İzmit'te bir kazası meydana geldi. İki araç çarpıştı."
    
    result = classifier.classify_news(test_title, test_content)
    confidence = classifier.get_category_confidence(test_title, test_content)
    
    print(f"Kategori: {result}")
    print(f"Güvenlik: {confidence:.2f}")
