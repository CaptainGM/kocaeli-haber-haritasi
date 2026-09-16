import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from config import NEWS_SOURCES, SCRAPE_TIMEOUT, MAX_RETRIES, REQUEST_DELAY, SEARCH_KEYWORDS, SEARCH_URLS
from data_cleaning import DataCleaner
import time
import hashlib
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


_uc_drivers = {}
_drivers_lock = None

def _get_drivers_lock():
    
    global _drivers_lock
    if _drivers_lock is None:
        import threading
        _drivers_lock = threading.Lock()
    return _drivers_lock

def _get_uc_driver(site_name=None):
    
    key = site_name or '_default'
    if key in _uc_drivers and _uc_drivers[key] is not None:
        return _uc_drivers[key]

    lock = _get_drivers_lock()
    with lock:
       
        if key in _uc_drivers and _uc_drivers[key] is not None:
            return _uc_drivers[key]
        try:
            import undetected_chromedriver as uc
            options = uc.ChromeOptions()
           
            options.add_argument('--window-position=-2400,-2400')
            options.add_argument('--window-size=1920,1080')
            driver = uc.Chrome(options=options, version_main=146)
            _uc_drivers[key] = driver
            logger.info(f"✅ Chrome başlatıldı: {key}")
            return driver
        except Exception as e:
            logger.error(f"❌ Chrome başlatılamadı ({key}): {e}")
            return None

def _close_uc_driver():
    
    global _uc_drivers
    for key, driver in list(_uc_drivers.items()):
        try:
            if driver:
                driver.quit()
        except:
            pass
    _uc_drivers = {}

class NewsScraper:
    
    def __init__(self):
        self.user_agent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        self.session = self._create_session()
        self.cleaner = DataCleaner()
    
    def _create_session(self):
        
        session = requests.Session()
        
        
        retry_strategy = Retry(
            total=MAX_RETRIES,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=['GET', 'POST']
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount('http://', adapter)
        session.mount('https://', adapter)
        session.headers.update({'User-Agent': self.user_agent})
        
        return session
    
    def _fetch_page(self, url):
       
        try:
            response = self.session.get(url, timeout=SCRAPE_TIMEOUT)
            response.raise_for_status()
            return response.text
        except requests.RequestException as e:
            logger.error(f"Sayfa indirme hatası ({url}): {str(e)}")
            return None
    
    def _parse_turkish_date(self, date_text):

        if not date_text:
            return None
        
        try:
            date_text = date_text.strip().lower()
            
            
            months_tr = {
                'ocak': 1, 'şubat': 2, 'mart': 3, 'nisan': 4,
                'mayıs': 5, 'haziran': 6, 'temmuz': 7, 'ağustos': 8,
                'eylül': 9, 'ekim': 10, 'kasım': 11, 'aralık': 12
            }
            
            
            date_text = date_text.replace('  ', ' ')
            parts = date_text.split()
            
            if len(parts) >= 3:
                day = int(parts[0])
                month_str = parts[1].replace(',', '')
                
               
                month = None
                for tr_month, num in months_tr.items():
                    if tr_month in month_str:
                        month = num
                        break
                
                if not month:
                    return None
                
                
                year_time = parts[2] if len(parts) > 2 else ''
                
               
                if len(year_time) >= 4 and year_time[:4].isdigit():
                    year = int(year_time[:4])
                    
                    
                    if len(year_time) > 4 and year_time[4] == ':':
                        
                        time_parts = year_time[5:].split(':')
                        hour = int(time_parts[0]) if time_parts else 0
                        minute = int(time_parts[1]) if len(time_parts) > 1 else 0
                    elif len(year_time) > 4 and year_time[4].isdigit():
                       
                        time_str = year_time[4:]
                        if ':' in time_str:
                            time_parts = time_str.split(':')
                            hour = int(time_parts[0])
                            minute = int(time_parts[1]) if len(time_parts) > 1 else 0
                        else:
                            hour = minute = 0
                    else:
                        hour = minute = 0
                else:
                   
                    year = 2026
                    hour = minute = 0
                
                return datetime(year, month, day, hour, minute)
        except Exception as e:
            logger.debug(f"Tarih parse hatası: {date_text}, {e}")
        
        return None
    
    def _scrape_with_selectors(self, url, site_name, selectors):
      
        articles = []
        try:
            html = self._fetch_page(url)
            if not html:
                return articles
            soup = BeautifulSoup(html, 'html.parser')
            containers = soup.select(selectors['container'][:50])
            if not containers:
                containers = soup.find_all('article', limit=15) + soup.find_all('div', limit=15)
            
            for article in containers[:15]:
                try:
                    title_elem = article.select_one(selectors['title'])
                    if not title_elem:
                        title_elem = article.find('h3') or article.find('h4')
                    if not title_elem:
                        continue
                    title = title_elem.get_text(strip=True)
                    
                    link_elem = article.select_one(selectors['link'])
                    if not link_elem:
                        link_elem = article.find('a')
                    link = link_elem.get('href', '') if link_elem else ''
                    
                    content_elem = article.select_one(selectors['content'])
                    if not content_elem:
                        content_elem = article.find('p')
                    content = content_elem.get_text(strip=True) if content_elem else ''
                    
                    
                    published_date = None
                    if 'date' in selectors:
                        date_elem = article.select_one(selectors['date'])
                        if date_elem:
                            date_text = date_elem.get_text(strip=True)
                            published_date = self._parse_turkish_date(date_text)
                    
                    
                    if not published_date:
                        for date_selector in ['span.post-date', 'time', 'span.tarih', 'span.date', '.date', '.tarih']:
                            date_elem = article.select_one(date_selector)
                            if date_elem:
                                date_text = date_elem.get_text(strip=True)
                                published_date = self._parse_turkish_date(date_text)
                                if published_date:
                                    break
                    
                    if title and len(title) > 5:
                        articles.append({
                            'title': self.cleaner.clean_title(title),
                            'content': content[:500] if content else title,
                            'link': link,
                            'source': site_name,
                            'published_date': published_date or datetime.utcnow()
                        })
                except Exception as e:
                    logger.debug(f"Parse error: {e}")
                    continue
            logger.info(f"✅ {site_name}: {len(articles)} makale")
            time.sleep(REQUEST_DELAY)
        except Exception as e:
            logger.error(f"❌ {site_name}: {e}")
        return articles
    
    def _extract_date_from_article_page(self, article_url):
        
        try:
            html = self._fetch_page(article_url)
            if not html:
                return None
            soup = BeautifulSoup(html, 'html.parser')
            return self._extract_date_from_soup(soup)
        except Exception as e:
            logger.debug(f"Tarih çekme hatası ({article_url}): {e}")
        return None
    
    def _extract_date_from_url(self, url):
        
        import re
        try:
            
            m = re.search(r'/(\d{4})[/-](\d{2})[/-](\d{2})/', url)
            if m:
                return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            
            
            m = re.search(r'[-_](\d{1,2})[-_](\d{1,2})[-_](\d{4})', url)
            if m:
                day, month, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
                if 2020 <= year <= 2030 and 1 <= month <= 12 and 1 <= day <= 31:
                    return datetime(year, month, day)
        except:
            pass
        return None
    
    def _is_article_too_old(self, url, max_days=None):
        """URL'den tarihi kontrol et — çok eski mi?"""
        if max_days is None:
            from config import MAX_NEWS_AGE_DAYS
            max_days = MAX_NEWS_AGE_DAYS
        url_date = self._extract_date_from_url(url)
        if url_date:
            age = (datetime.utcnow() - url_date).days
            if age > max_days:
                return True, url_date
        return False, None
    
    def _extract_date_from_soup(self, soup):
        """BeautifulSoup nesnesinden yayın tarihini çıkar"""
        try:
            
            meta = soup.find('meta', attrs={'name': 'datePublished'})
            if meta and meta.get('content'):
                return self._parse_iso_date(meta['content'])
            
            
            meta_og = soup.find('meta', attrs={'property': 'article:published_time'})
            if meta_og and meta_og.get('content'):
                return self._parse_iso_date(meta_og['content'])
            
            
            time_tag = soup.find('time', attrs={'datetime': True})
            if time_tag:
                return self._parse_iso_date(time_tag['datetime'])
            
            
            import json
            for script in soup.find_all('script', type='application/ld+json'):
                try:
                    data = json.loads(script.string)
                    if isinstance(data, dict) and 'datePublished' in data:
                        return self._parse_iso_date(data['datePublished'])
                    if isinstance(data, list):
                        for item in data:
                            if isinstance(item, dict) and 'datePublished' in item:
                                return self._parse_iso_date(item['datePublished'])
                except:
                    pass
            
            
            for sel in ['.tarih', '.date', '.post-date', '.newsDate', '.news-date']:
                elem = soup.select_one(sel)
                if elem:
                    text = elem.get_text(strip=True)
                    parsed = self._parse_turkish_date(text)
                    if parsed:
                        return parsed
            
        except Exception as e:
            logger.debug(f"Tarih çıkarma hatası: {e}")
        return None
    
    def _parse_iso_date(self, date_str):
        
        if not date_str:
            return None
        try:
            
            date_str = date_str.strip()
            
            from dateutil import parser as date_parser
            return date_parser.parse(date_str).replace(tzinfo=None)
        except Exception:
            try:
                
                if 'T' in date_str:
                    date_part = date_str.split('T')[0]
                    time_part = date_str.split('T')[1].split('+')[0].split('-')[0] if 'T' in date_str else '00:00:00'
                    return datetime.strptime(f"{date_part} {time_part[:8]}", "%Y-%m-%d %H:%M:%S")
                else:
                    return datetime.strptime(date_str[:10], "%Y-%m-%d")
            except:
                return None
    
    def _scrape_link_based(self, url, site_name):
        """Link-tabanlı scraper: Sayfadaki /haber/ linklerinden başlık ve özet çeker"""
        articles = []
        try:
            html = self._fetch_page(url)
            if not html:
                return articles
            soup = BeautifulSoup(html, 'html.parser')
            
            
            seen_links = set()
            all_links = soup.find_all('a', href=True)
            
            for link_elem in all_links:
                href = link_elem.get('href', '')
                if '/haber/' not in href:
                    continue
                
                if '/yazar/' in href or '/yazarlar' in href or '/makale/' in href:
                    continue
                if '/video/' in href or '/foto/' in href or '/galeri/' in href:
                    continue
                    
              
                if href.startswith('/'):
                    from urllib.parse import urlparse
                    parsed = urlparse(url)
                    href = f"{parsed.scheme}://{parsed.netloc}{href}"
                
                
                if href in seen_links:
                    continue
                seen_links.add(href)
                
                
                title = ''
                
                title_elem = link_elem.find(['h3', 'h4', 'h2'])
                if title_elem:
                    title = title_elem.get_text(strip=True)
                else:
                    title = link_elem.get_text(strip=True)
                
               
                title = title.strip()
                
                title = title.replace(' mask', '').replace('mask ', '').strip()
                
                if not title or len(title) < 10:
                    continue
                    
               
                if len(title) > 200:
                    continue
                
                
                
                content = ''
                parent = link_elem.parent
                if parent:
                    p_elem = parent.find('p')
                    if p_elem:
                        content = p_elem.get_text(strip=True)
                if not content:
                    content = title
                
                articles.append({
                    'title': self.cleaner.clean_title(title),
                    'content': content[:500] if content else title,
                    'link': href,
                    'source': site_name,
                    'published_date': None  
                })
                
                if len(articles) >= 25:  
                    break
            
          
            for article in articles:
                if article['link'] and article['link'].startswith('http'):
                    article['published_date'] = self._extract_date_from_article_page(article['link'])
                if not article['published_date']:
                    article['published_date'] = datetime.utcnow()
            
            logger.info(f"✅ {site_name}: {len(articles)} makale ({url})")
            time.sleep(REQUEST_DELAY)
        except Exception as e:
            logger.error(f"❌ {site_name}: {e}")
        return articles
    
    def _scrape_search(self, site_name, keyword):
        
        articles = []
        site_config = SEARCH_URLS.get(site_name)
        if not site_config:
            logger.warning(f"⚠️ {site_name} için arama URL tanımlı değil")
            return articles
        
        try:
            search_url = site_config['url']
            param_name = site_config['param']
            use_cloudflare = site_config.get('cloudflare', False)
            
            from urllib.parse import urlparse, urlencode
            parsed = urlparse(search_url)
            base_url = f"{parsed.scheme}://{parsed.netloc}/"
            
          
            if use_cloudflare:
                driver = _get_uc_driver(site_name)
                if not driver:
                    logger.error(f"❌ {site_name}: uc driver yok, Cloudflare geçilemedi")
                    return articles
                
                full_url = f"{search_url}?{urlencode({param_name: keyword})}"
                logger.info(f"🌐 {site_name}: uc ile arama → {full_url}")
                driver.get(full_url)
                
              
                for i in range(20):
                    time.sleep(2)
                    title = driver.title
                    if 'moment' not in title.lower() and 'lütfen' not in title.lower() and 'just' not in title.lower():
                        break
                
                html = driver.page_source
                soup = BeautifulSoup(html, 'html.parser')
            else:
                search_session = requests.Session()
                search_session.headers.update({
                    'User-Agent': self.user_agent,
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                    'Accept-Language': 'tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7',
                    'Referer': base_url,
                })
                search_session.get(base_url, timeout=SCRAPE_TIMEOUT)
                time.sleep(0.5)
                resp = search_session.get(search_url, params={param_name: keyword}, timeout=SCRAPE_TIMEOUT)
                resp.raise_for_status()
                soup = BeautifulSoup(resp.text, 'html.parser')
                search_session.close()
            
            
            seen_links = set()
            for link_elem in soup.find_all('a', href=True):
                href = link_elem.get('href', '')
                if '/haber/' not in href:
                    continue
                if any(x in href for x in ['/yazar/', '/yazarlar', '/makale/', '/video/', '/foto/', '/galeri/']):
                    continue
                
                haber_part = href.split('/haber/')[-1] if '/haber/' in href else ''
                if '#' in haber_part:
                    continue
                
                
                if href.startswith('//'):
                    href = 'https:' + href
                elif href.startswith('/'):
                    from urllib.parse import urlparse
                    parsed = urlparse(search_url)
                    href = f"{parsed.scheme}://{parsed.netloc}{href}"
                
                
                too_old, url_date = self._is_article_too_old(href)
                if too_old:
                    continue
                
                
                title = ''
                title_elem = link_elem.find(['h3', 'h4', 'h2'])
                if title_elem:
                    title = title_elem.get_text(strip=True)
                else:
                    title = link_elem.get_text(strip=True)
                
                title = title.strip()
                if not title or len(title) < 10 or len(title) > 200:
                    continue
                
                
                if href in seen_links:
                    continue
                seen_links.add(href)
                
                
                content = ''
                search_date = url_date  
                parent = link_elem.parent
                if parent:
                    p_elem = parent.find('p')
                    if p_elem:
                        content = p_elem.get_text(strip=True)
                  
                    if not search_date:
                        grandparent = parent.parent if parent else None
                        for ctx in [parent, grandparent]:
                            if not ctx:
                                continue
                          
                            time_tag = ctx.find('time', attrs={'datetime': True})
                            if time_tag:
                                search_date = self._parse_iso_date(time_tag['datetime'])
                                break
                            
                            for sel_class in ['tarih', 'date', 'post-date', 'news-date']:
                                date_elem = ctx.find(class_=sel_class)
                                if date_elem:
                                    search_date = self._parse_turkish_date(date_elem.get_text(strip=True))
                                    if search_date:
                                        break
                            if search_date:
                                break
                
                    if search_date:
                        from config import MAX_NEWS_AGE_DAYS
                        age = (datetime.utcnow() - search_date).days
                        if age > MAX_NEWS_AGE_DAYS:
                            continue
                if not content:
                    content = title
                
                articles.append({
                    'title': self.cleaner.clean_title(title),
                    'content': content[:500],
                    'link': href,
                    'source': site_name,
                    'published_date': search_date  
                })
                
                if len(articles) >= 15:
                    break
            
            
            from config import MAX_NEWS_AGE_DAYS
            fresh_articles = []
            for article in articles:
                if article['link'] and article['link'].startswith('http'):
                    try:
                        if use_cloudflare:
                           
                            cf_driver = _get_uc_driver(site_name)
                            if cf_driver:
                                cf_driver.get(article['link'])
                                
                                for i in range(10):
                                    time.sleep(2)
                                    t = cf_driver.title
                                    if 'moment' not in t.lower() and 'lütfen' not in t.lower():
                                        break
                                detail_html = cf_driver.page_source
                                detail_soup = BeautifulSoup(detail_html, 'html.parser')
                                
                               
                                paragraphs = detail_soup.find_all('p')
                                full_content = ' '.join(
                                    p.get_text(strip=True) for p in paragraphs 
                                    if len(p.get_text(strip=True)) > 30
                                )
                                if full_content and len(full_content) > len(article.get('content', '')):
                                    article['content'] = full_content[:2000]
                                
                          
                                if not article.get('published_date'):
                                    article['published_date'] = self._extract_date_from_soup(detail_soup)
                                time.sleep(1)  
                        else:
                            
                            detail_html = self._fetch_page(article['link'])
                            if detail_html:
                                detail_soup = BeautifulSoup(detail_html, 'html.parser')
                                
                          
                                paragraphs = detail_soup.find_all('p')
                                full_content = ' '.join(
                                    p.get_text(strip=True) for p in paragraphs
                                    if len(p.get_text(strip=True)) > 30
                                )
                                if full_content and len(full_content) > len(article.get('content', '')):
                                    article['content'] = full_content[:2000]
                                
                                
                                if not article.get('published_date'):
                                    article['published_date'] = self._extract_date_from_soup(detail_soup)
                    except Exception as e:
                        logger.debug(f"Detay sayfası hatası ({article['link']}): {e}")
                
                if not article.get('published_date'):
                    article['published_date'] = datetime.utcnow()
                
                
                if article.get('published_date'):
                    age = (datetime.utcnow() - article['published_date']).days
                    if age > MAX_NEWS_AGE_DAYS:
                        logger.debug(f"⏭️ Eski haber atlandı ({age} gün): {article['title'][:50]}")
                        continue
                
                fresh_articles.append(article)
            
            if len(fresh_articles) < len(articles):
                logger.info(f"✅ {site_name} [{keyword}]: {len(fresh_articles)} güncel haber ({len(articles) - len(fresh_articles)} eski atlandı)")
            else:
                logger.info(f"✅ {site_name} [{keyword}]: {len(fresh_articles)} haber")
            time.sleep(REQUEST_DELAY)
        except Exception as e:
            logger.error(f"❌ {site_name} [{keyword}]: {e}")
        return fresh_articles
    def scrape_cagdaskocaeli(self):
        
        selectors = {
            'container': 'a[href*="/haber/"]',
            'title': 'h3, h4, .title',
            'link': 'self',
            'content': 'p, .desc, .summary'
        }
        urls = [
            'https://www.cagdaskocaeli.com.tr/',
            'https://www.cagdaskocaeli.com.tr/kocaeli-asayis-haberleri',
            'https://www.cagdaskocaeli.com.tr/kocaeli-son-dakika-haberleri',
        ]
        all_articles = []
        for url in urls:
            all_articles.extend(self._scrape_link_based(url, 'Çağdaş Kocaeli'))
        return all_articles
    
    def scrape_ozgurkocaeli(self):
        
        urls = [
            'https://www.ozgurkocaeli.com.tr/',
            'https://www.ozgurkocaeli.com.tr/kocaeli-asayis-haberleri',
            'https://www.ozgurkocaeli.com.tr/kocaeli-haberleri',
        ]
        all_articles = []
        for url in urls:
            all_articles.extend(self._scrape_link_based(url, 'Özgür Kocaeli'))
        return all_articles
    
    def scrape_seskocaeli(self):
       
        urls = [
            'https://www.seskocaeli.com/',
            'https://www.seskocaeli.com/kocaeli-asayis-haberleri',
            'https://www.seskocaeli.com/kocaeli-son-dakika-haberler',
        ]
        all_articles = []
        for url in urls:
            all_articles.extend(self._scrape_link_based(url, 'Ses Kocaeli'))
        return all_articles
    
    def scrape_yenikocaeli(self):
        
        urls = [
            'https://www.yenikocaeli.com/',
            'https://www.yenikocaeli.com/haber/polis-adliye.html',
            'https://www.yenikocaeli.com/haber/guncel.html',
            'https://www.yenikocaeli.com/haber/kultur-sanat.html',
        ]
        all_articles = []
        for url in urls:
            all_articles.extend(self._scrape_link_based(url, 'Yeni Kocaeli'))
        return all_articles
    
    def scrape_bizimyaka(self):
       
        urls = [
            'https://bizimyaka.com/',
            'https://bizimyaka.com/kocaeli-asayis-haberleri',
            'https://bizimyaka.com/kocaeli-son-dakika-haberleri',
        ]
        all_articles = []
        for url in urls:
            all_articles.extend(self._scrape_link_based(url, 'Bizim Yaka'))
        return all_articles
    
    def scrape_all(self):
        """Tüm kaynaklardan arama tabanlı haber çek - PARALEL (4 site aynı anda)"""
        from concurrent.futures import ThreadPoolExecutor, as_completed
        
        all_articles = []
        seen_titles = set()
        
        logger.info("\n" + "="*60)
        logger.info("🚀 Paralel Arama Tabanlı Scraping - 4 Kocaeli Haber Kaynağı")
        logger.info("="*60)
        
        raw_articles = []
        
       
        def scrape_site(site_name):
            
            import re as _re
            site_results = []
            for category, config in SEARCH_KEYWORDS.items():
                search_words = config.get('search', [])
                must_contain = config.get('must_contain', None)
                for keyword in search_words:
                    results = self._scrape_search(site_name, keyword)
                    if must_contain:
                        mc_pattern = _re.compile(
                            r'\b(' + '|'.join(_re.escape(mc) for mc in must_contain) + r')',
                            _re.IGNORECASE
                        )
                        filtered = []
                        for article in results:
                            content = article.get('content', '').lower()
                            title = article.get('title', '').lower()
                          
                            if content and mc_pattern.search(content):
                                filtered.append(article)
                            elif (not content or content == title) and mc_pattern.search(title):
                                filtered.append(article)
                        logger.info(f"  🔍 must_contain (önce içerik, sonra başlık) filtresi: {len(results)} → {len(filtered)} haber ({keyword})")
                        results = filtered
                    site_results.extend(results)
            return site_name, site_results
        
       
        site_names = list(SEARCH_URLS.keys())
        
        
        logger.info(f"🔧 {len(site_names)} Chrome penceresi başlatılıyor...")
        for site in site_names:
            driver = _get_uc_driver(site)
            if driver:
                logger.info(f"  ✅ {site} Chrome hazır")
            else:
                logger.warning(f"  ⚠️ {site} Chrome başlatılamadı, bu site atlanacak")
        
        with ThreadPoolExecutor(max_workers=len(site_names)) as executor:
            futures = {executor.submit(scrape_site, site): site for site in site_names}
            for future in as_completed(futures):
                try:
                    site_name, results = future.result()
                    raw_articles.extend(results)
                    logger.info(f"✅ {site_name}: {len(results)} haber tamamlandı")
                except Exception as e:
                    logger.error(f"❌ Site scraping hatası: {e}")
        
 
      
        for article in raw_articles:
            title = article['title'].lower().strip()
         
            if title in seen_titles:
                continue
           
            is_similar = False
            for seen_title in seen_titles:
                
                title_words = set(title.split())
                seen_words = set(seen_title.split())
                if len(title_words) > 0 and len(seen_words) > 0:
                    common = title_words & seen_words
                    overlap = len(common) / min(len(title_words), len(seen_words))
                    if overlap >= 0.7: 
                        break
            if not is_similar:
                seen_titles.add(title)
                all_articles.append(article)
        
        logger.info(f"\n✅ Toplam {len(raw_articles)} ham haber çekildi, {len(all_articles)} benzersiz")
        logger.info("="*60 + "\n")
        return all_articles
    
    @staticmethod
    def generate_news_hash(title, content):
        """Haber için benzersiz hash oluştur"""
        combined = f"{title}".lower()
        return hashlib.md5(combined.encode()).hexdigest()
    
    def close(self):
        """Session'ı ve uc driver'ı kapat"""
        self.session.close()
        _close_uc_driver()



if __name__ == "__main__":
    scraper = NewsScraper()
    articles = scraper.scrape_all()
    
    print(f"\nToplamda {len(articles)} makale bulundu:")
    for i, article in enumerate(articles[:3], 1):
        print(f"\n{i}. {article['source']}")
        print(f"   Başlık: {article['title'][:50]}...")
        print(f"   Link: {article['link']}")
    
    scraper.close()
