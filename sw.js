/* NOAH Daily — sw.js
 * 오프라인 캐싱 (앱 셸 우선 캐시, 네비게이션은 네트워크 우선 후 캐시 폴백)
 */
'use strict';

const VERSION = 'noah-daily-v1.17.0-1';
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
  './assets/rooms/bg_autumn.webp',
  './assets/rooms/bg_beach.webp',
  './assets/rooms/bg_blossom.webp',
  './assets/rooms/bg_cafe.webp',
  './assets/rooms/bg_forest.webp',
  './assets/rooms/bg_night.webp',
  './assets/rooms/bg_room.webp',
  './assets/rooms/bg_sea.webp',
  './assets/rooms/bg_xmas.webp',
  './assets/furniture/bedBasic.webp',
  './assets/furniture/bedCloud.webp',
  './assets/furniture/bedOcean.webp',
  './assets/furniture/bedStar.webp',
  './assets/furniture/bedXmas.webp',
  './assets/furniture/chairBasic.webp',
  './assets/furniture/chairCafe.webp',
  './assets/furniture/chairMaple.webp',
  './assets/furniture/chairMoon.webp',
  './assets/furniture/chairRibbon.webp',
  './assets/furniture/decorBear.webp',
  './assets/furniture/decorCactus.webp',
  './assets/furniture/decorCherry.webp',
  './assets/furniture/decorClock.webp',
  './assets/furniture/decorCoffee.webp',
  './assets/furniture/decorFrame.webp',
  './assets/furniture/decorGift.webp',
  './assets/furniture/decorLamp.webp',
  './assets/furniture/decorMaple.webp',
  './assets/furniture/decorMenu.webp',
  './assets/furniture/decorMobile.webp',
  './assets/furniture/decorPetal.webp',
  './assets/furniture/decorPlant.webp',
  './assets/furniture/decorRainbow.webp',
  './assets/furniture/decorShell.webp',
  './assets/furniture/decorSnowman.webp',
  './assets/furniture/decorSurf.webp',
  './assets/furniture/decorTree.webp',
  './assets/furniture/decorWreath.webp',
  './assets/furniture/deskBasic.webp',
  './assets/furniture/deskBlossom.webp',
  './assets/furniture/deskCafe.webp',
  './assets/furniture/deskSky.webp',
  './assets/furniture/deskXmas.webp',
  './assets/furniture/lightBasic.webp',
  './assets/furniture/lightCandle.webp',
  './assets/furniture/lightMoon.webp',
  './assets/furniture/lightStar.webp',
  './assets/furniture/lightString.webp',
  './assets/furniture/lightXmas.webp',
  './assets/wearables/apron.webp',
  './assets/wearables/backpack.webp',
  './assets/wearables/beanie.webp',
  './assets/wearables/bell.webp',
  './assets/wearables/beret.webp',
  './assets/wearables/bowtie.webp',
  './assets/wearables/cardigan.webp',
  './assets/wearables/catband.webp',
  './assets/wearables/crown.webp',
  './assets/wearables/earmuff.webp',
  './assets/wearables/flowercrown.webp',
  './assets/wearables/halo.webp',
  './assets/wearables/hanbok.webp',
  './assets/wearables/heart.webp',
  './assets/wearables/hoodie.webp',
  './assets/wearables/knit.webp',
  './assets/wearables/leafpin.webp',
  './assets/wearables/nightcap.webp',
  './assets/wearables/ocean.webp',
  './assets/wearables/overall.webp',
  './assets/wearables/padding.webp',
  './assets/wearables/reindeer.webp',
  './assets/wearables/ribbon.webp',
  './assets/wearables/round.webp',
  './assets/wearables/santa.webp',
  './assets/wearables/santacoat.webp',
  './assets/wearables/scarf.webp',
  './assets/wearables/shell.webp',
  './assets/wearables/shooting.webp',
  './assets/wearables/snow.webp',
  './assets/wearables/space.webp',
  './assets/wearables/star.webp',
  './assets/wearables/starbrooch.webp',
  './assets/wearables/starcrown.webp',
  './assets/wearables/straw.webp',
  './assets/wearables/sun.webp',
  './assets/wearables/swim.webp',
  './assets/wearables/wand.webp',
  './assets/wearables/wings.webp',
  /* 1.11.0: 착용 스프라이트는 5종 공용 39종(치비 앵커를 구운 공용 1벌)만 캐시합니다 */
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
