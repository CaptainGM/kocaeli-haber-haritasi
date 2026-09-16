import re
from unidecode import unidecode
import logging

logger = logging.getLogger(__name__)

class DataCleaner:
    
    @staticmethod
    def clean_html(text):
       
        text = re.sub(r'<script.*?</script>', '', text, flags=re.DOTALL)
        text = re.sub(r'<style.*?</style>', '', text, flags=re.DOTALL)
        
      
        text = re.sub(r'<[^>]+>', '', text)
        
        
        text = text.replace('&nbsp;', ' ')
        text = text.replace('&amp;', '&')
        text = text.replace('&lt;', '<')
        text = text.replace('&gt;', '>')
        text = text.replace('&quot;', '"')
        text = text.replace('&#39;', "'")
        
        return text
    
    @staticmethod
    def remove_extra_whitespace(text):
       
       
        text = text.strip()
        
        
        text = re.sub(r'\s+', ' ', text)
        
        
        text = re.sub(r'\n+', '\n', text)
        
        return text
    
    @staticmethod
    def remove_special_characters(text, keep_turkish=True):
        
        if keep_turkish:
           
            text = re.sub(r'[^a-zA-Z0-9_\s\.\,\!\?\-\:\;\'\"\(\)çğıöşüÇĞİÖŞÜ]', '', text)
        else:
            text = re.sub(r'[^a-zA-Z0-9_\s\.\,\!\?\-\:\;\'\"\(\)]', '', text)
        
        return text
    
    @staticmethod
    def normalize_text(text):
       
      
        text = text.lower()
        
       
        text = text.strip()
        
        return text
    
    @staticmethod
    def remove_urls(text):
        
        text = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', text)
        return text
    
    @staticmethod
    def remove_emails(text):
        
        text = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '', text)
        return text
    
    @staticmethod
    def remove_ads_content(text):
       
        
        paragraphs = text.split('\n')
        content = '\n'.join(paragraphs[:10])  
        
       
        ad_keywords = ['reklam', 'ilan', 'duyuru', 'sponsor', 'ticari', 'pazarlama']
        for keyword in ad_keywords:
            content = re.sub(rf'\b{keyword}.*?\n', '', content, flags=re.IGNORECASE)
        
        return content
    
    @classmethod
    def clean_news_content(cls, text):
        
        try:
            #
            text = cls.clean_html(text)
            text = cls.remove_urls(text)
            text = cls.remove_emails(text)
            text = cls.remove_extra_whitespace(text)
            text = cls.remove_special_characters(text, keep_turkish=True)
            text = cls.remove_ads_content(text)
            text = cls.normalize_text(text)
            
            return text
        except Exception as e:
            logger.error(f"Veri temizlenirken hata: {str(e)}")
            return text
    
    @staticmethod
    def clean_title(text):
        
        text = DataCleaner.clean_html(text)
        text = DataCleaner.remove_urls(text)
        text = DataCleaner.remove_extra_whitespace(text)
        text = DataCleaner.normalize_text(text)
        return text


# Test
if __name__ == "__main__":
    test_html = """
    <p>Bu test &nbsp;<b>metni</b></p>
    <script>var x = 1;</script>
    <a href="https://example.com">Link</a>
    """
    cleaner = DataCleaner()
    print(cleaner.clean_news_content(test_html))
