// Service Worker للتخزين المؤقت
const CACHE_NAME = 'anime4u-cache-v1.5';
const STATIC_CACHE = 'anime4u-static-v1.5';
const DYNAMIC_CACHE = 'anime4u-dynamic-v1.5';
const IMAGE_CACHE = 'anime4u-images-v1.5';

// الملفات التي سيتم تخزينها في التخزين المؤقت الثابت
const STATIC_FILES = [
    '/',
    '/index.html',
    '/anime.html',
    '/favorites.html',
    '/watchlist.html',
    '/anime-details.html',
    '/css/anime.css',
    '/css/favorites.css',
    '/css/watchlist.css',
    '/css/anime-details.css',
    '/js/all_images.js',
    '/js/anime-image-loader.js',
    '/js/jikan-api.js',
    '/logo.png',
    '/Favicon.png',
    'https://cdn.tailwindcss.com',
    'https://fonts.googleapis.com/css2?family=Tajawal:wght@300;400;500;700&family=Poppins:wght@400;500;600;700&display=swap',
    'https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css'
];

// تثبيت Service Worker
self.addEventListener('install', event => {
    console.log('Service Worker: Installing...');
    
    event.waitUntil(
        Promise.all([
            // تخزين الملفات الثابتة
            caches.open(STATIC_CACHE).then(cache => {
                console.log('Service Worker: Caching static files');
                return cache.addAll(STATIC_FILES);
            }),
            // تخزين ملفات JSON
            caches.open(DYNAMIC_CACHE).then(cache => {
                console.log('Service Worker: Caching JSON files');
                const jsonFiles = Array.from({length: 63}, (_, i) => `/json/anime_data_part${i+1}.json`);
                return cache.addAll(jsonFiles);
            })
        ])
    );
    
    // تفعيل Service Worker فوراً
    self.skipWaiting();
});

// تفعيل Service Worker
self.addEventListener('activate', event => {
    console.log('Service Worker: Activating...');
    
    event.waitUntil(
        Promise.all([
            // تنظيف التخزين المؤقت القديم
            caches.keys().then(cacheNames => {
                return Promise.all(
                    cacheNames.map(cacheName => {
                        if (cacheName !== STATIC_CACHE && 
                            cacheName !== DYNAMIC_CACHE && 
                            cacheName !== IMAGE_CACHE) {
                            console.log('Service Worker: Deleting old cache:', cacheName);
                            return caches.delete(cacheName);
                        }
                    })
                );
            }),
            // السيطرة على جميع الصفحات المفتوحة
            self.clients.claim()
        ])
    );
});

// اعتراض الطلبات
self.addEventListener('fetch', event => {
    const { request } = event;
    const url = new URL(request.url);
    
    // تجاهل طلبات POST
    if (request.method !== 'GET') {
        return;
    }
    
    // استراتيجية التخزين المؤقت للصور
    if (request.destination === 'image') {
        event.respondWith(handleImageRequest(request));
        return;
    }
    
    // استراتيجية التخزين المؤقت للملفات JSON
    if (url.pathname.includes('/json/')) {
        event.respondWith(handleJsonRequest(request));
        return;
    }
    
    // استراتيجية التخزين المؤقت للملفات الثابتة
    if (STATIC_FILES.includes(url.href) || STATIC_FILES.includes(url.pathname)) {
        event.respondWith(handleStaticRequest(request));
        return;
    }
    
    // استراتيجية التخزين المؤقت للطلبات الديناميكية
    event.respondWith(handleDynamicRequest(request));
});

// معالجة طلبات الصور
async function handleImageRequest(request) {
    const cache = await caches.open(IMAGE_CACHE);
    
    try {
        // محاولة استرجاع الصورة من التخزين المؤقت
        const cachedResponse = await cache.match(request);
        if (cachedResponse) {
            return cachedResponse;
        }
        
        // تحميل الصورة من الشبكة
        const networkResponse = await fetch(request);
        
        // حفظ الصورة في التخزين المؤقت إذا كانت الطلب ناجح
        if (networkResponse.ok) {
            cache.put(request, networkResponse.clone());
        }
        
        return networkResponse;
    } catch (error) {
        console.log('Service Worker: Image fetch failed:', error);
        
        // إرجاع صورة افتراضية في حالة الفشل
        return new Response(
            `<svg width="300" height="400" xmlns="http://www.w3.org/2000/svg">
                <rect width="100%" height="100%" fill="#1e293b"/>
                <text x="50%" y="50%" text-anchor="middle" fill="#db2777" font-size="48">🎬</text>
                <text x="50%" y="70%" text-anchor="middle" fill="#f1f5f9" font-size="16">صورة غير متوفرة</text>
            </svg>`,
            {
                headers: { 'Content-Type': 'image/svg+xml' }
            }
        );
    }
}

// معالجة طلبات ملفات JSON
async function handleJsonRequest(request) {
    const cache = await caches.open(DYNAMIC_CACHE);
    
    try {
        // محاولة استرجاع البيانات من التخزين المؤقت
        const cachedResponse = await cache.match(request);
        if (cachedResponse) {
            return cachedResponse;
        }
        
        // تحميل البيانات من الشبكة
        const networkResponse = await fetch(request);
        
        // حفظ البيانات في التخزين المؤقت إذا كانت الطلب ناجح
        if (networkResponse.ok) {
            cache.put(request, networkResponse.clone());
        }
        
        return networkResponse;
    } catch (error) {
        console.log('Service Worker: JSON fetch failed:', error);
        throw error;
    }
}

// معالجة الطلبات الثابتة
async function handleStaticRequest(request) {
    const cache = await caches.open(STATIC_CACHE);
    
    try {
        // محاولة استرجاع الملف من التخزين المؤقت
        const cachedResponse = await cache.match(request);
        if (cachedResponse) {
            return cachedResponse;
        }
        
        // تحميل الملف من الشبكة
        const networkResponse = await fetch(request);
        
        // حفظ الملف في التخزين المؤقت إذا كانت الطلب ناجح
        if (networkResponse.ok) {
            cache.put(request, networkResponse.clone());
        }
        
        return networkResponse;
    } catch (error) {
        console.log('Service Worker: Static file fetch failed:', error);
        throw error;
    }
}

// معالجة الطلبات الديناميكية
async function handleDynamicRequest(request) {
    const cache = await caches.open(DYNAMIC_CACHE);
    
    try {
        // محاولة استرجاع البيانات من التخزين المؤقت
        const cachedResponse = await cache.match(request);
        if (cachedResponse) {
            // إرجاع البيانات المخزنة مع تحديث التخزين المؤقت في الخلفية
            fetch(request).then(networkResponse => {
                if (networkResponse.ok) {
                    cache.put(request, networkResponse);
                }
            }).catch(() => {});
            
            return cachedResponse;
        }
        
        // تحميل البيانات من الشبكة
        const networkResponse = await fetch(request);
        
        // حفظ البيانات في التخزين المؤقت إذا كانت الطلب ناجح
        if (networkResponse.ok) {
            cache.put(request, networkResponse.clone());
        }
        
        return networkResponse;
    } catch (error) {
        console.log('Service Worker: Dynamic request failed:', error);
        throw error;
    }
}

// معالجة رسائل الخلفية
self.addEventListener('message', event => {
    if (event.data && event.data.type === 'SKIP_WAITING') {
        self.skipWaiting();
    }
    
    if (event.data && event.data.type === 'CLEAR_CACHE') {
        event.waitUntil(
            caches.keys().then(cacheNames => {
                return Promise.all(
                    cacheNames.map(cacheName => caches.delete(cacheName))
                );
            })
        );
    }
});

// معالجة الأخطاء
self.addEventListener('error', event => {
    console.error('Service Worker Error:', event.error);
});

// معالجة الوعود المرفوضة
self.addEventListener('unhandledrejection', event => {
    console.error('Service Worker Unhandled Rejection:', event.reason);
});
