/**
 * HFT Trading System Service Worker
 * Provides offline functionality and caching for better performance
 */

const CACHE_NAME = 'hft-trading-v1';
const STATIC_CACHE_NAME = 'hft-static-v1';
const DYNAMIC_CACHE_NAME = 'hft-dynamic-v1';

// Assets to cache on install
const STATIC_ASSETS = [
  '/',
  '/hft',
  '/hft/backtesting',
  '/hft/optimization',
  '/hft/live-trading',
  '/hft/risk-management',
  '/hft/performance',
  '/manifest.json',
];

// API endpoints that should be cached
const CACHEABLE_APIS = [
  '/api/v1/hft/system/status',
  '/api/v1/hft/strategies',
  '/api/v1/hft/backtesting/history',
];

// Install event - cache static assets
self.addEventListener('install', (event) => {
  console.log('[SW] Installing service worker...');
  
  event.waitUntil(
    caches.open(STATIC_CACHE_NAME)
      .then((cache) => {
        console.log('[SW] Caching static assets');
        return cache.addAll(STATIC_ASSETS);
      })
      .then(() => {
        console.log('[SW] Static assets cached successfully');
        return self.skipWaiting();
      })
      .catch((error) => {
        console.error('[SW] Failed to cache static assets:', error);
      })
  );
});

// Activate event - clean up old caches
self.addEventListener('activate', (event) => {
  console.log('[SW] Activating service worker...');
  
  event.waitUntil(
    caches.keys()
      .then((cacheNames) => {
        return Promise.all(
          cacheNames.map((cacheName) => {
            if (cacheName !== STATIC_CACHE_NAME && 
                cacheName !== DYNAMIC_CACHE_NAME &&
                cacheName !== CACHE_NAME) {
              console.log('[SW] Deleting old cache:', cacheName);
              return caches.delete(cacheName);
            }
          })
        );
      })
      .then(() => {
        console.log('[SW] Service worker activated');
        return self.clients.claim();
      })
  );
});

// Fetch event - handle requests with caching strategy
self.addEventListener('fetch', (event) => {
  const { request } = event;
  const url = new URL(request.url);

  // Skip non-GET requests
  if (request.method !== 'GET') {
    return;
  }

  // Skip WebSocket connections
  if (url.protocol === 'ws:' || url.protocol === 'wss:') {
    return;
  }

  // Skip real-time API endpoints (these should always be fresh)
  if (isRealTimeEndpoint(url.pathname)) {
    return;
  }

  event.respondWith(
    handleRequest(request)
  );
});

/**
 * Handle request with appropriate caching strategy
 */
async function handleRequest(request) {
  const url = new URL(request.url);
  
  try {
    // Static assets - cache first
    if (isStaticAsset(url.pathname)) {
      return await cacheFirst(request, STATIC_CACHE_NAME);
    }
    
    // API endpoints - network first with cache fallback
    if (isApiEndpoint(url.pathname)) {
      return await networkFirst(request, DYNAMIC_CACHE_NAME);
    }
    
    // Pages - stale while revalidate
    return await staleWhileRevalidate(request, DYNAMIC_CACHE_NAME);
    
  } catch (error) {
    console.error('[SW] Request failed:', error);
    
    // Return offline page for navigation requests
    if (request.mode === 'navigate') {
      return await getOfflinePage();
    }
    
    // Return cached response if available
    const cachedResponse = await caches.match(request);
    if (cachedResponse) {
      return cachedResponse;
    }
    
    // Return network error
    return new Response('Network error', { 
      status: 408,
      statusText: 'Network timeout' 
    });
  }
}

/**
 * Cache first strategy - check cache first, then network
 */
async function cacheFirst(request, cacheName) {
  const cache = await caches.open(cacheName);
  const cachedResponse = await cache.match(request);
  
  if (cachedResponse) {
    return cachedResponse;
  }
  
  const networkResponse = await fetch(request);
  if (networkResponse.ok) {
    cache.put(request, networkResponse.clone());
  }
  
  return networkResponse;
}

/**
 * Network first strategy - try network first, fallback to cache
 */
async function networkFirst(request, cacheName) {
  const cache = await caches.open(cacheName);
  
  try {
    const networkResponse = await fetch(request);
    
    if (networkResponse.ok) {
      cache.put(request, networkResponse.clone());
    }
    
    return networkResponse;
  } catch (error) {
    const cachedResponse = await cache.match(request);
    if (cachedResponse) {
      return cachedResponse;
    }
    throw error;
  }
}

/**
 * Stale while revalidate - return cache immediately, update in background
 */
async function staleWhileRevalidate(request, cacheName) {
  const cache = await caches.open(cacheName);
  const cachedResponse = await cache.match(request);
  
  // Fetch in background to update cache
  const fetchPromise = fetch(request).then((networkResponse) => {
    if (networkResponse.ok) {
      cache.put(request, networkResponse.clone());
    }
    return networkResponse;
  });
  
  // Return cached response immediately if available
  if (cachedResponse) {
    return cachedResponse;
  }
  
  // Otherwise wait for network response
  return await fetchPromise;
}

/**
 * Get offline page
 */
async function getOfflinePage() {
  const cache = await caches.open(STATIC_CACHE_NAME);
  const offlinePage = await cache.match('/');
  
  if (offlinePage) {
    return offlinePage;
  }
  
  return new Response(`
    <!DOCTYPE html>
    <html>
      <head>
        <title>HFT Trading System - Offline</title>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
          body { 
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            display: flex;
            align-items: center;
            justify-content: center;
            min-height: 100vh;
            margin: 0;
            background: #f5f5f5;
          }
          .container {
            text-align: center;
            padding: 2rem;
            background: white;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
          }
          h1 { color: #333; margin-bottom: 1rem; }
          p { color: #666; margin-bottom: 1.5rem; }
          button {
            background: #0070f3;
            color: white;
            border: none;
            padding: 0.75rem 1.5rem;
            border-radius: 4px;
            cursor: pointer;
            font-size: 1rem;
          }
          button:hover { background: #0051cc; }
        </style>
      </head>
      <body>
        <div class="container">
          <h1>🔌 You're Offline</h1>
          <p>HFT Trading System is currently unavailable. Please check your internet connection.</p>
          <button onclick="window.location.reload()">Try Again</button>
        </div>
      </body>
    </html>
  `, {
    headers: { 'Content-Type': 'text/html' }
  });
}

/**
 * Check if URL is a static asset
 */
function isStaticAsset(pathname) {
  return pathname.startsWith('/_next/static/') ||
         pathname.startsWith('/static/') ||
         pathname.endsWith('.js') ||
         pathname.endsWith('.css') ||
         pathname.endsWith('.png') ||
         pathname.endsWith('.jpg') ||
         pathname.endsWith('.jpeg') ||
         pathname.endsWith('.gif') ||
         pathname.endsWith('.webp') ||
         pathname.endsWith('.svg') ||
         pathname.endsWith('.ico');
}

/**
 * Check if URL is an API endpoint
 */
function isApiEndpoint(pathname) {
  return pathname.startsWith('/api/') ||
         CACHEABLE_APIS.some(api => pathname.includes(api));
}

/**
 * Check if URL is a real-time endpoint that should not be cached
 */
function isRealTimeEndpoint(pathname) {
  const realTimeEndpoints = [
    '/api/v1/hft/market-data/tick',
    '/api/v1/hft/market-data/level2',
    '/api/v1/hft/order-book/',
    '/api/v1/hft/execution/order',
    '/api/v1/hft/risk/status',
  ];
  
  return realTimeEndpoints.some(endpoint => pathname.includes(endpoint));
}

// Handle messages from main thread
self.addEventListener('message', (event) => {
  if (event.data && event.data.type === 'SKIP_WAITING') {
    self.skipWaiting();
  }
});

console.log('[SW] Service worker loaded successfully');
