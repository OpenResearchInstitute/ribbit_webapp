const CACHE_NAME = 'ribbit-cache-v14';  // bump on every release
const urlsToCache = [
    '/',
    '/index.html',
    '/ribbit.webmanifest',
    // the ROBUSTO modem and its audio code (modem/README.md); both sample
    // rates, so the app works offline whichever rate the phone's audio uses
    '/modem/robusto.js',
    '/modem/base40.js',
    '/modem/wasm.js',
    '/modem/receiver.js',
    '/modem/transmitter.js',
    '/modem/decoder_worker.js',
    '/modem/capture_worklet.js',
    '/modem/robusto_encoder_44100.wasm',
    '/modem/robusto_encoder_48000.wasm',
    '/modem/robusto_decoder_44100.wasm',
    '/modem/robusto_decoder_48000.wasm',
    '/icons/ribbiticon-32.png',
    '/icons/ribbiticon-64.png',
    '/icons/ribbiticon-128.png',
    '/icons/ribbiticon-192.png',
    '/icons/ribbiticon-256.png',
    '/icons/ribbiticon-512.png'
];

// Install: fetch every file fresh from the network ("reload" skips the
// browser's own HTTP cache, which could hand back files from the previous
// release), then take over right away instead of waiting for every copy
// of the app to be closed. The page shows "Ribbit has been updated".
self.addEventListener('install', event => {
    event.waitUntil(
        caches.open(CACHE_NAME)
            .then(cache => cache.addAll(urlsToCache.map(url => new Request(url, { cache: 'reload' }))))
            .then(() => self.skipWaiting())
    );
});

// Activate: delete caches left over from earlier versions, and start
// serving pages that are already open.
self.addEventListener('activate', event => {
    event.waitUntil(
        caches.keys()
            .then(names => Promise.all(names.filter(n => n !== CACHE_NAME).map(n => caches.delete(n))))
            .then(() => self.clients.claim())
    );
});

self.addEventListener('fetch', event => {
    event.respondWith(
        caches.match(event.request).then(response => response || fetch(event.request))
    );
});
