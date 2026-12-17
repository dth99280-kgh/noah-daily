/* NOAH Daily — sw.js
 * 오프라인 캐싱 (앱 셸 우선 캐시, 네비게이션은 네트워크 우선 후 캐시 폴백)
 */
'use strict';

const VERSION = 'noah-daily-v1.5.0-1';
const SHELL = [
  './',
  './index.html',
  './manifest.json',
  './css/style.css',
  './assets/characters/rabbit.webp',
  './assets/characters/cat.webp',
  './assets/characters/dog.webp',
  './assets/characters/bear.webp',
  './assets/characters/fox.webp',
  './js/data.js',
  './js/storage.js',
  './js/logic.js',
  './js/characters.js',
  './js/sharecard.js',
  './js/sound.js',
  './js/app.js',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/icon-180.png'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(VERSION).then((cache) => cache.addAll(SHELL)).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) => Promise.all(
      keys.filter((k) => k !== VERSION).map((k) => caches.delete(k))
    )).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;

  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  if (req.mode === 'navigate') {
    event.respondWith(
      fetch(req).then((res) => {
        const copy = res.clone();
        caches.open(VERSION).then((cache) => cache.put(req, copy)).catch(() => {});
        return res;
      }).catch(() => caches.match(req).then((hit) => hit || caches.match('./index.html')))
    );
    return;
  }

  event.respondWith(
    caches.match(req).then((hit) => {
      if (hit) return hit;
      return fetch(req).then((res) => {
        if (res && res.status === 200 && res.type === 'basic') {
          const copy = res.clone();
          caches.open(VERSION).then((cache) => cache.put(req, copy)).catch(() => {});
        }
        return res;
      }).catch(() => hit);
    })
  );
});
