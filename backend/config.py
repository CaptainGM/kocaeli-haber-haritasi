import os
from dotenv import load_dotenv

load_dotenv()


MONGODB_URI = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/')
MONGODB_DB = os.getenv('MONGODB_DB', 'kocaeli_news')


MAX_NEWS_AGE_DAYS = 3


GOOGLE_GEOCODING_API_KEY = os.getenv('GOOGLE_GEOCODING_API_KEY')


NEWS_SOURCES = [
    'https://www.cagdaskocaeli.com.tr/',
    'https://www.ozgurkocaeli.com.tr/',
    'https://www.seskocaeli.com/',
    'https://yenikocaeli.com',
    'https://bizimyaka.com'
]


NEWS_CATEGORIES = {
    'Trafik Kazası': [
        'trafik kazası', 'trafik kazas', 'kaza yapan', 'kazada',
        'çarpışma', 'çarpıştı', 'çarptı', 'çarparak',
        'araç kazası', 'otobüs kazası', 'kamyon kazası', 'minibüs kaza',
        'otoyol kazası', 'yol kazası', 'zincirleme kaza',
        'takla attı', 'takla atan', 'devrildi', 'devrilme',
        'motosiklet kazası', 'motorsiklet', 'bisiklet kazası',
        'kaldırıma çıktı', 'bariyerlere çarptı', 'şarampole yuvarlandı',
        'trafik kazasında', 'trafik'
    ],
    'Yangın': [
        'yangın', 'yangını', 'yangında', 'yangınında',
        'alev', 'alevler', 'alev alev', 'alevlere teslim',
        'itfaiye', 'söndürme', 'söndürüldü',
        'fabrika yangın', 'ev yangın', 'orman yangın', 'araç yangın',
        'yanarak', 'yandı', 'yanıyor', 'tutuştu',
        'duman', 'kül oldu',
        'yangın çıktı', 'yangın faciası', 'yangın mağduru'
    ],
    'Elektrik Kesintisi': [
        'elektrik kesintisi', 'elektrik kesinti', 'elektrik kesildi',
        'kesinti yapılacak', 'kesintisi yaşanacak',
        'enerji kesintisi', 'elektrik arızası',
        'trafo patladı', 'trafo arızası',
        'elektrik hattı', 'tel koptu', 'enerji nakil',
        'karanlıkta kaldı', 'elektriksiz',
        'elektrik akımı', 'akım kesildi',
        'elektrikler yok', 'elektrikler kesildi',
        'saattir elektrik'
    ],
    'Hırsızlık': [
        'hırsızlık', 'hırsız', 'çaldı', 'çalındı', 'çalıntı', 'çalan',
        'soygun', 'soydu', 'soyuldu', 'soygunu',
        'gasp', 'gaspçı', 'gasp etti',
        'dolandırıcı', 'dolandırıcılık', 'napıy',
        'kapkaç', 'kapkaççı',
        'hırsız yakalandı', 'hırsız tutuklandı',
        'uyuşturucu operasyonu', 'uyuşturucu',
        'sahtecilik', 'kalpazan',
        'kaçakçılık', 'kaçak silah',
        'aranan şahıs', 'firari',
        'hapis cezası bulunan', 'hükümlü yakalandı'
    ],
    'Kültürel Etkinlikler': [
        'festival', 'festivali', 'festivalde',
        'konser', 'konseri', 'konserler',
        'sergi', 'sergisi', 'sergileniyor',
        'tiyatro', 'tiyatrosu', 'tiyatro oyunu',
        'müze', 'müzesi',
        'etkinlik', 'etkinliği', 'etkinlikler',
        'kültür merkezi', 'kültür sanat',
        'sanat galerisi', 'sanat sergisi',
        'kutlama', 'kutlaması',
        'anma töreni', 'anma programı',
        'fuar', 'fuarı',
        'ödül töreni',
        'söyleşi', 'panel', 'sempozyum'
    ]
}


CATEGORY_EXCLUDE = {
    'Yangın': [
        'toplantı', 'toplantısı', 'mücadele toplantı',
        'tatbikat', 'tatbikatı', 'yangın tatbikat',
        'önlem', 'önlemi', 'tedbir', 'tedbirler',
        'ot biçme', 'otlar kesildi', 'ot temizliği', 'ot biçildi',
        'budama', 'budandı', 'budanıyor',
        'eğitim', 'eğitimi', 'seminer', 'bilgilendirme',
        'denetim', 'denetlendi', 'ruhsat',
        'sigorta', 'tazminat', 'davasında', 'davası', 'mahkeme',
        'anma töreni', 'anıldı', 'yıl dönümü', 'yıldönümü',
        'bağış', 'yardım kampanyası',
        'ihale', 'proje', 'planla',
        'sinema', 'film', 'vizyona', 'fragman', 'dizi',
    ],
    'Trafik Kazası': [
        'toplantı', 'seminer', 'eğitim','İhlal'
        'denetim', 'denetlendi', 'ceza yazıldı',
        'trafik sigortası', 'sigorta',
        'plaka sorgulama',
        'sinema', 'film', 'vizyona', 'fragman', 'dizi',
    ],
    'Hırsızlık': [
        'toplantı', 'seminer', 'eğitim',
        'önlem', 'güvenlik kamerası kuruldu',
        'istatistik', 'rapor','hırsızlıktan şüpheleniliyor', 'hırsızlık şüphesiyle',
        'suçlanıyor', 'iddia ediliyor', 'iddiası', 'haberci',
        'sinema', 'film', 'vizyona', 'fragman', 'dizi',
    ],
    'Elektrik Kesintisi': [
        'toplantı', 'yatırım', 'proje', 'zam', 'parti',
        'ihale', 'açılış','elektrik faturası', 'elektrik fiyatı', 'tarife', 'ücret',
        'borç', 'borçlu', 'yangından kesinti', 'ödeme kesintisi',
        'elektrik çalışması', 'elektrik kurulum', 'enerji verimliliği'
    ],
}


DISTRICTS = [
    'İzmit', 'Körfez', 'Darıca', 'Gebze', 'Çayırova', 
    'Dilovası', 'Gölcük', 'Kandıra', 'Başiskele', 'Karamürsel', 'Derince', 'Kartepe'
]


OTHER_CITIES = [
    'Adana', 'Adıyaman', 'Afyon', 'Ağrı', 'Aksaray', 'Amasya', 'Ankara', 'Antalya',
    'Ardahan', 'Artvin', 'Aydın', 'Balıkesir', 'Bartın', 'Batman', 'Bayburt',
    'Bilecik', 'Bingöl', 'Bitlis', 'Bolu', 'Burdur', 'Bursa', 'Çanakkale',
    'Çankırı', 'Çorum', 'Denizli', 'Diyarbakır', 'Düzce', 'Edirne', 'Elazığ',
    'Erzincan', 'Erzurum', 'Eskişehir', 'Gaziantep', 'Giresun', 'Gümüşhane',
    'Hakkari', 'Hatay', 'Iğdır', 'Isparta', 'İstanbul', 'İzmir', 'Kahramanmaraş',
    'Karabük', 'Karaman', 'Kars', 'Kastamonu', 'Kayseri', 'Kırıkkale', 'Kırklareli',
    'Kırşehir', 'Kilis', 'Konya', 'Kütahya', 'Malatya', 'Manisa', 'Mardin',
    'Mersin', 'Muğla', 'Muş', 'Nevşehir', 'Niğde', 'Ordu', 'Osmaniye', 'Rize',
    'Sakarya', 'Samsun', 'Siirt', 'Sinop', 'Sivas', 'Şanlıurfa', 'Şırnak',
    'Tekirdağ', 'Tokat', 'Trabzon', 'Tunceli', 'Uşak', 'Van', 'Yalova', 'Yozgat',
    'Zonguldak',
   
    'Kadıköy', 'Beşiktaş', 'Beyoğlu', 'Üsküdar', 'Bakırköy', 'Pendik', 'Gayrettepe',
    'Okmeydanı', 'Esenyurt', 'Beylikdüzü', 'Tuzla',
]


SEARCH_KEYWORDS = {
    'Trafik Kazası': {
        'search': ['trafik'],
        'must_contain': ['kaza'],
    },
    'Yangın': {
        'search': ['yangın'],
        'must_contain': None,
    },
    'Elektrik Kesintisi': {
        'search': ['elektrik kesintisi'],
        'must_contain': None,
    },
    'Hırsızlık': {
        'search': ['hırsız'],
        'must_contain': None,
    },
    'Kültürel Etkinlikler': {
        'search': ['etkinlik', 'tiyatro'],
        'must_contain': None,
    },
}


SEARCH_URLS = {
    'Çağdaş Kocaeli': {
        'url': 'https://www.cagdaskocaeli.com.tr/ara',
        'param': 'key',
        'method': 'GET',
        'cloudflare': True,
    },
    'Özgür Kocaeli': {
        'url': 'https://www.ozgurkocaeli.com.tr/ara',
        'param': 'key',
        'method': 'GET',
        'cloudflare': True,
    },
    'Ses Kocaeli': {
        'url': 'https://www.seskocaeli.com/ara',
        'param': 'key',
        'method': 'GET',
        'cloudflare': True,
    },
    'Bizim Yaka': {
        'url': 'https://www.bizimyaka.com/ara',
        'param': 'key',
        'method': 'GET',
        'cloudflare': False,
    },
}


SIMILARITY_THRESHOLD = 0.90


SCRAPE_TIMEOUT = 15
MAX_RETRIES = 3
REQUEST_DELAY = 1  


FLASK_HOST = '0.0.0.0'
FLASK_PORT = 5000
DEBUG = os.getenv('FLASK_DEBUG', True)


KOCAELI_LANDMARKS = {
    'İzmit': (40.7669, 29.9394),
    'Körfez': (40.8000, 29.8000),
    'Gebze': (40.8897, 29.4667),
    'Gölcük': (40.6500, 29.7500),
    'Darıca': (40.9000, 29.5500),
    'Çayırova': (40.8300, 29.3700),
    'Dilovası': (40.7900, 29.5300),
    'Kandıra': (41.0700, 30.1500),
    'Başiskele': (40.7200, 29.8500),
    'Karamürsel': (40.6900, 29.6100),
    'Derince': (40.7500, 29.8300),
    'Kartepe': (40.6800, 30.0500),
}
