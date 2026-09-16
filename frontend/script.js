

const API_BASE_URL = 'http://localhost:5000/api';

const CATEGORY_ICONS = {
    'Trafik Kazası': '🚗',
    'Yangın': '🔥',
    'Elektrik Kesintisi': '⚡',
    'Hırsızlık': '🔒',
    'Kültürel Etkinlikler': '🎭',
    'Diğer': '📍'
};

const CATEGORY_COLORS = {
    'Trafik Kazası': '#e74c3c',
    'Yangın': '#f39c12',
    'Elektrik Kesintisi': '#f1c40f',
    'Hırsızlık': '#8e44ad',
    'Kültürel Etkinlikler': '#16a085'
};

const SOURCE_URLS = {
    'Çağdaş Kocaeli': 'https://www.cagdaskocaeli.com.tr',
    'Özgür Kocaeli': 'https://www.ozgurkocaeli.com.tr',
    'Ses Kocaeli': 'https://www.seskocaeli.com',
    'Yeni Kocaeli': 'https://yenikocaeli.com',
    'Bizim Yaka': 'https://bizimyaka.com'
};


const KOCAELI_CENTER = { lat: 40.7669, lng: 29.9394 };



let map;
let markers = [];
let infoWindows = [];
let allNews = [];



function initMap() {
    
    map = new google.maps.Map(document.getElementById('map'), {
        zoom: 10,
        center: KOCAELI_CENTER,
        mapTypeId: 'roadmap',
        styles: getMapStyles()
    });

  
    document.getElementById('filterBtn').addEventListener('click', applyFilters);
    document.getElementById('refreshBtn').addEventListener('click', loadNews);
    document.getElementById('scrapeBtn').addEventListener('click', triggerScrape);
    
 
    document.getElementById('categoryFilter').addEventListener('change', applyFilters);
    document.getElementById('districtFilter').addEventListener('change', applyFilters);
    document.getElementById('daysFilter').addEventListener('change', applyFilters);

    loadNews();
    loadStats();
}


function getMapStyles() {
    return [
        {
            "featureType": "poi",
            "elementType": "labels",
            "stylers": [{ "visibility": "off" }]
        }
    ];
}



async function loadNews() {
    try {
        showLoading(true);

        const category = document.getElementById('categoryFilter').value;
        const district = document.getElementById('districtFilter').value;
        const days = document.getElementById('daysFilter').value;

        const params = new URLSearchParams();
        if (category) params.append('category', category);
        if (district) params.append('district', district);
        params.append('days', days);

        const response = await fetch(`${API_BASE_URL}/map-data?${params}`);
        const data = await response.json();

        console.log('API Response:', data);
        console.log('Markers count:', data.markers ? data.markers.length : 0);

        if (data.success) {
            allNews = data.markers;
            updateMap(data.markers);
            updateNewsList(data.markers);
            document.getElementById('mapMarkerCount').textContent = data.count;
        } else {
            showError('Haberler yüklenirken hata oluştu');
        }
    } catch (error) {
        console.error('Hata:', error);
        showError('Bağlantı hatası: ' + error.message);
    } finally {
        showLoading(false);
    }
}



function updateMap(markers_data) {
    console.log(`updateMap called with ${markers_data.length} markers`);
    
   
    clearMarkers();

  
    markers_data.forEach((news, index) => {
        if (index < 3 || index >= markers_data.length - 1) {
            console.log(`Adding marker ${index + 1}/${markers_data.length}: ${news.title.substring(0, 30)}`);
        }
        const markerIcon = getMarkerIcon(news.category);
        
      
        let markerTitle = news.title;
        if (news.articles_count > 1) {
            markerTitle = `${news.location} - ${news.articles_count} haber`;
        }

        const marker = new google.maps.Marker({
            position: { lat: news.lat, lng: news.lng },
            map: map,
            title: markerTitle,
            icon: markerIcon,
            animation: google.maps.Animation.DROP
        });

        markers.push(marker);

    
        const infoContent = createInfoWindowContent(news);
        const infoWindow = new google.maps.InfoWindow({
            content: infoContent
        });

        infoWindows.push(infoWindow);

        
        marker.addListener('click', () => {
            closeAllInfoWindows();
            infoWindow.open(map, marker);
        });
    });

    
    if (markers_data.length > 0) {
        console.log(`Total markers on map: ${markers.length}`);
        fitBounds(markers_data);
    }
}

function getMarkerIcon(category) {
    const color = CATEGORY_COLORS[category] || '#3498db';
    
    
    let emoji = '📍';
    switch(category) {
        case 'Trafik Kazası':   emoji = '🚗'; break;
        case 'Yangın':          emoji = '🔥'; break;
        case 'Hırsızlık':       emoji = '🔒'; break;
        case 'Kültürel Etkinlikler': emoji = '🎭'; break;
        case 'Elektrik Kesintisi':   emoji = '⚡'; break;
    }
    

    const svgMarker = `
        <svg xmlns="http://www.w3.org/2000/svg" width="48" height="62" viewBox="0 0 48 62">
            <!-- Gölge (elips) -->
            <ellipse cx="24" cy="58" rx="8" ry="3" fill="rgba(0,0,0,0.25)"/>
            <!-- Pin gövdesi (damla şekli) -->
            <path d="M24 56 C24 56 44 34 44 20 C44 9 35 0 24 0 C13 0 4 9 4 20 C4 34 24 56 24 56 Z"
                  fill="${color}" stroke="#fff" stroke-width="2.5"/>
            <!-- İç beyaz daire -->
            <circle cx="24" cy="19" r="14" fill="white" opacity="0.95"/>
            <!-- Kategori emojisi -->
            <text x="24" y="25" text-anchor="middle" font-size="17" font-family="Segoe UI Emoji, Apple Color Emoji, sans-serif">${emoji}</text>
        </svg>
    `;
    
    const encodedSvg = encodeURIComponent(svgMarker.trim());
    
    return {
        url: 'data:image/svg+xml;charset=UTF-8,' + encodedSvg,
        scaledSize: new google.maps.Size(44, 56),
        origin: new google.maps.Point(0, 0),
        anchor: new google.maps.Point(22, 56)
    };
}



function getCategoryEmoji(category) {
    const emojis = {
        'Trafik Kazası': '🚗',
        'Yangın': '🔥',
        'Elektrik Kesintisi': '⚡',
        'Hırsızlık': '🔒',
        'Kültürel Etkinlikler': '🎭'
    };
    return emojis[category] || '📍';
}

function getFullUrl(link, source) {
    if (!link) return '#';
    if (link.startsWith('http')) return link; 
    
    const baseUrl = SOURCE_URLS[source] || 'https://yenikocaeli.com';
    return baseUrl + link; 
}

function createInfoWindowContent(news) {
    
    if (news.articles_count > 1 && news.articles_at_location) {
        let articlesHtml = '<div style="max-height: 300px; overflow-y: auto;">';
        
        news.articles_at_location.forEach((article, idx) => {
            const date = article.published_date ? new Date(article.published_date).toLocaleDateString('tr-TR') : 'Bilinmiyor';
            const categoryColor = CATEGORY_COLORS[article.category] || '#95a5a6';
            const categoryEmoji = getCategoryEmoji(article.category);
            
            articlesHtml += `
                <div style="padding: 12px; border-bottom: 1px solid #ecf0f1; margin-bottom: 10px; background: #f8f9fa; border-radius: 6px;">
                    <div style="font-weight: 700; color: #2c3e50; font-size: 0.95rem; margin-bottom: 8px; line-height: 1.3;">
                        ${article.title.substring(0, 50)}...
                    </div>
                    <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 6px; flex-wrap: wrap;">
                        <span style="background: ${categoryColor}; color: white; padding: 4px 10px; border-radius: 20px; font-size: 0.75rem; font-weight: 600; display: inline-flex; align-items: center; gap: 4px;">
                            ${categoryEmoji} ${article.category || 'Diğer'}
                        </span>
                    </div>
                    <div style="font-size: 0.8rem; color: #7f8c8d; margin-bottom: 3px;">
                        📰 <strong>Kaynak:</strong> ${article.source}
                    </div>
                    <div style="font-size: 0.8rem; color: #7f8c8d; margin-bottom: 8px;">
                        📅 <strong>Tarih:</strong> ${date}
                    </div>
                    <a href="${getFullUrl(article.link, article.source)}" target="_blank" style="font-size: 0.85rem; color: #ffffff; background: ${categoryColor}; padding: 6px 12px; border-radius: 4px; text-decoration: none; cursor: pointer; display: inline-block; transition: opacity 0.2s;">
                        🔗 Habere Git
                    </a>
                </div>
            `;
        });
        
        articlesHtml += '</div>';
        
        const html = `
            <div class="info-window">
                <div class="info-window-content" style="max-width: 350px;">
                    <div style="font-weight: 700; font-size: 1rem; margin-bottom: 0.5rem; color: #2c3e50; background: #3498db; color: white; padding: 6px; border-radius: 4px;">
                        📍 ${news.location} - ${news.articles_count} HABER
                    </div>
                    ${articlesHtml}
                </div>
            </div>
        `;
        return html;
    }
    
    
    const date = news.published_date ? new Date(news.published_date).toLocaleDateString('tr-TR') : 'Bilinmiyor';
    const categoryColor = CATEGORY_COLORS[news.category] || '#95a5a6';
    const categoryEmoji = getCategoryEmoji(news.category);

    
    let sourcesHtml = '';
    if (news.sources && news.sources.length > 1) {
        sourcesHtml = '<div style="margin-top: 8px; padding: 8px; background: #eef6ff; border-radius: 6px; border-left: 3px solid #3498db;">';
        sourcesHtml += '<div style="font-size: 0.8rem; font-weight: 700; color: #2c3e50; margin-bottom: 6px;">📰 Haber Kaynakları (' + news.sources.length + '):</div>';
        news.sources.forEach(function(src) {
            const srcUrl = getFullUrl(src.link, src.name);
            sourcesHtml += '<div style="margin-bottom: 4px;"><a href="' + srcUrl + '" target="_blank" style="font-size: 0.8rem; color: #2980b9; text-decoration: none;">🔗 ' + src.name + '</a></div>';
        });
        sourcesHtml += '</div>';
    }

    const sourceDisplay = (news.sources && news.sources.length > 1)
        ? news.sources.map(function(s) { return s.name; }).join(', ')
        : news.source;

    const html = `
        <div class="info-window">
            <div class="info-window-content">
                <div style="font-weight: 700; font-size: 1.05rem; margin-bottom: 10px; color: #2c3e50; line-height: 1.3;">
                    ${news.title}
                </div>
                <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 10px;">
                    <span style="background: ${categoryColor}; color: white; padding: 6px 12px; border-radius: 20px; font-size: 0.85rem; font-weight: 600; display: inline-flex; align-items: center; gap: 4px;">
                        ${categoryEmoji} ${news.category || 'Diğer'}
                    </span>
                </div>
                <div class="info-window-meta">
                    <div>📰 <strong>Kaynak:</strong> ${sourceDisplay}</div>
                    <div>📅 <strong>Tarih:</strong> ${date}</div>
                    <div>📍 <strong>Konum:</strong> ${news.location || 'Belirtilmemiş'}</div>
                </div>
                ${sourcesHtml}
                <a href="${getFullUrl(news.link, news.source)}" target="_blank" class="info-window-button" style="background: ${categoryColor}; border-color: ${categoryColor};">
                    🔗 Habere Git
                </a>
            </div>
        </div>
    `;

    return html;
}

function fitBounds(markers_data) {
    if (markers_data.length === 0) return;

    const bounds = new google.maps.LatLngBounds();

    markers_data.forEach(news => {
        bounds.extend({ lat: news.lat, lng: news.lng });
    });

    map.fitBounds(bounds);

    
    const zoomChangeListener = map.addListener('zoom_changed', () => {
        if (map.getZoom() > 15) {
            map.setZoom(15);
        }
        google.maps.event.removeListener(zoomChangeListener);
    });
}

function clearMarkers() {
    markers.forEach(marker => marker.setMap(null));
    markers = [];

    infoWindows.forEach(iw => iw.close());
    infoWindows = [];
}

function closeAllInfoWindows() {
    infoWindows.forEach(iw => iw.close());
}



function updateNewsList(markers_data) {
    const newsList = document.getElementById('newsList');
    newsList.innerHTML = '';

    if (markers_data.length === 0) {
        newsList.innerHTML = '<p style="text-align: center; color: #7f8c8d; padding: 1rem;">Haber bulunamadı</p>';
        return;
    }

    markers_data.forEach(news => {
        const date = news.published_date ? new Date(news.published_date).toLocaleDateString('tr-TR', {
            year: 'numeric',
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        }) : 'Bilinmiyor';

        const categoryClass = getCategoryClass(news.category);
        const categoryColor = CATEGORY_COLORS[news.category] || '#3498db';
        const categoryEmoji = CATEGORY_ICONS[news.category] || '📍';

        const sourceText = (news.sources && news.sources.length > 1)
            ? news.sources.map(function(s) { return s.name; }).join(', ')
            : news.source;

        const newsItem = document.createElement('div');
        newsItem.className = 'news-item';
        newsItem.style.borderLeftColor = categoryColor;
        newsItem.innerHTML = `
            <div class="news-item-category ${categoryClass}">
                ${categoryEmoji} ${news.category}
            </div>
            <div class="news-item-title">${news.title}</div>
            <div class="news-item-meta">
                <div>📰 <strong>Kaynak:</strong> ${sourceText}</div>
                <div>📅 <strong>Tarih:</strong> ${date}</div>
                <div>📍 <strong>Konum:</strong> ${news.location || 'Belirtilmemiş'}</div>
            </div>
        `;

        newsItem.addEventListener('click', () => {
            
            const markerIndex = markers_data.indexOf(news);
            if (markerIndex >= 0 && markers[markerIndex]) {
                closeAllInfoWindows();
                map.setCenter({ lat: news.lat, lng: news.lng });
                map.setZoom(14);
                infoWindows[markerIndex].open(map, markers[markerIndex]);
            }
        });

        newsList.appendChild(newsItem);
    });
}

function getCategoryClass(category) {
    const classMap = {
        'Trafik Kazası': 'traffic',
        'Yangın': 'fire',
        'Elektrik Kesintisi': 'power',
        'Hırsızlık': 'theft',
        'Kültürel Etkinlikler': 'culture'
    };
    return classMap[category] || 'default';
}



function applyFilters() {
    loadNews();
}



async function triggerScrape() {
    try {
        const btn = document.getElementById('scrapeBtn');
        btn.disabled = true;
        btn.textContent = '⏳ Güncelleniyor...';

        const response = await fetch(`${API_BASE_URL}/scrape`, {
            method: 'POST'
        });

        const data = await response.json();

        if (data.success) {
            const merged = data.result.merged || 0;
            alert(`✅ Güncelleme tamamlandı!\n\nSonuçlar:\n- Çekilen: ${data.result.total_scraped}\n- İşlenen: ${data.result.processed}\n- Kaydedilen: ${data.result.saved}\n- Birleştirilen (benzer): ${merged}\n- Tekrar edenler: ${data.result.duplicates}`);
            
            
            loadNews();
            loadStats();
        } else {
            alert('❌ Güncelleme başarısız: ' + data.error);
        }
    } catch (error) {
        console.error('Hata:', error);
        alert('❌ Güncelleme sırasında hata oluştu: ' + error.message);
    } finally {
        const btn = document.getElementById('scrapeBtn');
        btn.disabled = false;
        btn.textContent = '⬇️ Haberleri Güncelle';
    }
}



async function loadStats() {
    try {
        const response = await fetch(`${API_BASE_URL}/stats`);
        const data = await response.json();

        if (data.success) {
            document.getElementById('totalNewsCount').textContent = data.total_news;
            document.getElementById('sourceCount').textContent = data.unique_sources;
        }
    } catch (error) {
        console.error('İstatistik yükleme hatası:', error);
    }
}


function showLoading(show) {
    const indicator = document.getElementById('loadingIndicator');
    if (show) {
        indicator.classList.add('active');
    } else {
        indicator.classList.remove('active');
    }
}

function showError(message) {
    alert('⚠️ ' + message);
}



document.addEventListener('DOMContentLoaded', () => {
 
    if (document.querySelector('script[src*="maps.googleapis.com"]')) {
        
        window.initMap = initMap;
        initMap();
    } else {
        console.error('Google Maps API script not found. Update your API key in index.html');
    }
});

//
document.addEventListener('keydown', (e) => {
    if (e.key === 'F5' || (e.ctrlKey && e.key === 'r')) {
        location.reload();
    }
});
