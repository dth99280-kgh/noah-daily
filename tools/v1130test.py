#!/usr/bin/env python3
"""NOAH Daily 1.16.0 신규 검증: 내 방 자랑 카드 (방 스냅샷 1080×1440 PNG).

확인 항목
  · 정적: 버전 1.18.0 · sw 캐시 noah-daily-v1.18.0-1 · characters(ensureRoomImages·embed) ·
    sharecard(roomStats·activeRoomSet·buildRoom·roomPng·roomFileName·roomSystemShare) ·
    app(roomCardEntryHtml·openRoomShare·modalRoomShare·room-card-open·room-share-save·room-share-system·roomshare) ·
    css(.room-card-link) · docs/v1.13.0.md·docs/v1.13.0-references.md·README · dist 1.18.0/data URI 93/용량
  · 로직: roomStats(테마 세트 감지·기본 방·빈 방·세트 일부 변경·캐릭터·Lv·종·이름·날짜) ·
    buildRoom SVG(1080×1440·NOAH Daily 배지·「내 방」·날짜·이름/Lv/종·테마 이름·푸터·embed data URI·상대경로 0·XML 파싱) ·
    빈 방(가구 0)·벽지/바닥 null · 6개 테마 세트 전부 · 테마별 카드 차이 · 앱 테마(accent) 색 반영 ·
    파일 이름 noah-daily-room-YYYYMMDD.png · 카드 글자 겹침 0(getBBox: 일반·긴 이름·빈 방·별밤)
  · 화면(390×844·320×568): 「방 꾸미기」 입구(방 프리셋·방 테마 세트와 안 겹침) → 미리보기 시트 →
    「PNG 저장」 다운로드(1080×1440 · 픽셀 검사: 배지·방·캐릭터·가구·테마·정보 패널·푸터) ·
    카드 픽셀 차이(캐릭터/가구/테마) · 미리보기 닫기(✕·닫기·바깥·ESC → 방 화면 복귀) ·
    지원 기기 공유 스텁(navigator.share) · 빈 방 카드 · 고아 줄·단어 중간 줄바꿈 0 · 넘침 0 · 콘솔 0
  · dist 단일 파일(assets 없이): 1.18.0 실행·방 자랑 카드 PNG
"""
import base64
import functools
import http.server
import os
import re
import socketserver
import sys
import threading

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v1130test')
os.makedirs(OUT, exist_ok=True)

issues, checks = [], []


def ok(msg):
    checks.append(msg)
    print('  ✓ ' + msg)


def bad(msg):
    issues.append(msg)
    print('  ✗ ' + msg)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


SPRING_ROOM = {'background': 'bg_blossom', 'wallpaper': 'wp_petal', 'floor': 'fl_grass',
               'light': 'fd_light_basic', 'decorA': 'fd_decor_petal', 'bed': 'fd_bed_basic',
               'desk': 'fd_desk_basic', 'chair': 'fd_chair_basic', 'decorB': 'fd_decor_plant'}
STARRY_ROOM = {'background': 'bg_night', 'wallpaper': 'wp_stars', 'floor': 'fl_marble',
               'light': 'fd_light_basic', 'decorA': 'fd_decor_mobile', 'bed': 'fd_bed_basic',
               'desk': 'fd_desk_basic', 'chair': 'fd_chair_basic', 'decorB': None}
EMPTY_ROOM = {'background': 'bg_room', 'wallpaper': 'wp_cream', 'floor': 'fl_wood',
              'light': None, 'decorA': None, 'bed': None, 'desk': None, 'chair': None, 'decorB': None}
EQ = {'hat': 'ht_straw', 'glasses': 'gl_round', 'top': 'tp_knit', 'accessory': 'ac_scarf'}

ROOM_SEED = r"""(opts) => {
  opts = opts || {};
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: opts.cid || 'cat', characterName: opts.name || '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  ND.SHOP.forEach(it => {
    if (['hat','top','glasses','accessory','furniture','wallpaper','floor','background'].indexOf(it.cat) >= 0 &&
        st.inventory.owned.indexOf(it.id) < 0) st.inventory.owned.push(it.id);
  });
  const eq = opts.eq || {};
  ['hat','glasses','top','accessory'].forEach(k => { st.inventory.equipped[k] = eq[k] || null; });
  if (opts.room) Object.keys(opts.room).forEach(k => { if (k in st.inventory.room) st.inventory.room[k] = opts.room[k]; });
  if (opts.roomSet !== undefined) st.inventory.roomSet = opts.roomSet;
  if (opts.accent) st.settings.accent = opts.accent;
  ND.Storage.save(st); ND.App.setState(st); window.__st = st;
  const n = document.querySelector('.nav-item[data-tab="character"]'); if (n) n.click();
  const rt = document.querySelector('[data-act="char-tab"][data-tab="room"]'); if (rt) rt.click();
}"""

CLIP_CHECK = """() => {
  const vw = window.innerWidth;
  const res = {sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, over: []};
  function scrollableAncestor(el) {
    let p = el.parentElement;
    while (p) {
      const cs = getComputedStyle(p);
      if ((cs.overflowX === 'auto' || cs.overflowX === 'scroll') && p.getBoundingClientRect().width <= vw + 1) return p;
      if (p === document.body) break;
      p = p.parentElement;
    }
    return null;
  }
  document.querySelectorAll('#screen *, .modal *').forEach(el => {
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) return;
    const cs = getComputedStyle(el);
    if (cs.position === 'fixed' || cs.visibility === 'hidden' || cs.display === 'none') return;
    const interactive = ['BUTTON', 'A', 'INPUT', 'TEXTAREA', 'SELECT', 'LABEL'].indexOf(el.tagName) >= 0 ||
      el.getAttribute('role') === 'button';
    if (r.right > vw + 1 && interactive && !scrollableAncestor(el)) {
      res.over.push(el.tagName + '.' + String(el.className).slice(0, 24));
    }
  });
  return res;
}"""

# 고아 줄(마지막 줄이 한두 글자이거나 최대 줄 폭의 22% 미만) · 단어 중간 줄바꿈 탐지
LINE_ANALYZE = r"""(rootSel) => {
  const root = document.querySelector(rootSel);
  if (!root) return {orphans: [], mids: [], blocks: 0};
  const orphans = [], mids = [];
  let blocks = 0;
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = walker.nextNode())) {
    const txt = n.textContent || '';
    if (txt.trim().length < 2) continue;
    const el = n.parentElement;
    if (!el) continue;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || cs.opacity === '0') continue;
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) continue;
    const lines = [];
    for (let i = 0; i < txt.length; i++) {
      const range = document.createRange();
      range.setStart(n, i); range.setEnd(n, i + 1);
      const rects = range.getClientRects();
      if (!rects.length) continue;
      const top = Math.round(rects[0].top + rects[0].height / 2);
      const left = rects[0].left, right = rects[0].right;
      if (!lines.length || Math.abs(lines[lines.length - 1].top - top) > 4) {
        lines.push({top: top, left: left, right: right, chars: txt[i]});
      } else {
        const ln = lines[lines.length - 1];
        ln.left = Math.min(ln.left, left); ln.right = Math.max(ln.right, right); ln.chars += txt[i];
      }
    }
    if (lines.length < 2) continue;
    blocks++;
    const isHangul = ch => ch && ch >= '가' && ch <= '힣';
    for (let i = 0; i < lines.length - 1; i++) {
      const rawCur = lines[i].chars, cur = rawCur.replace(/\s+$/, ''), nxt = lines[i + 1].chars.replace(/^\s+/, '');
      if (/\s$/.test(rawCur)) continue;
      if (isHangul(cur[cur.length - 1]) && isHangul(nxt[0])) {
        mids.push({cls: String(el.className).slice(0, 40), text: txt.trim().slice(0, 50), end: cur.slice(-8), next: nxt.slice(0, 8)});
        break;
      }
    }
    const last = lines[lines.length - 1], w = lines.map(l => l.right - l.left);
    const maxW = Math.max(...w), lastW = w[w.length - 1];
    const lastChars = last.chars.trim();
    if ((lastChars.length <= 2 || lastW < maxW * 0.22) && maxW > 60) {
      orphans.push({cls: String(el.className).slice(0, 40), text: txt.trim().slice(0, 50), last: lastChars.slice(0, 10)});
    }
  }
  return {orphans: orphans, mids: mids, blocks: blocks};
}"""

# ── 로직 검증: roomStats · buildRoom SVG · 글자 겹침(getBBox) ─────────────────
LOGIC_JS = r"""async () => {
  const OUTFIT = {hat:'ht_straw', glasses:'gl_round', top:'tp_knit', accessory:'ac_scarf'};
  const SPRING = {background:'bg_blossom', wallpaper:'wp_petal', floor:'fl_grass', light:'fd_light_basic',
    decorA:'fd_decor_petal', bed:'fd_bed_basic', desk:'fd_desk_basic', chair:'fd_chair_basic', decorB:'fd_decor_plant'};
  const STARRY = {background:'bg_night', wallpaper:'wp_stars', floor:'fl_marble', light:'fd_light_basic',
    decorA:'fd_decor_mobile', bed:'fd_bed_basic', desk:'fd_desk_basic', chair:'fd_chair_basic', decorB:null};
  const EMPTY = {background:'bg_room', wallpaper:'wp_cream', floor:'fl_wood', light:null, decorA:null, bed:null, desk:null, chair:null, decorB:null};
  function base(room, eq, cid, name) {
    const s = ND.createState(); s.onboarded = true;
    s.profile = {nickname: '기헌', characterId: cid || 'cat', characterName: name || '나비'};
    s.createdAt = '2026-11-08T00:00:00.000Z';
    s.progress.xp = 1240; s.progress.points = 860; s.progress.lifetimePoints = 1180; s.progress.bestLevel = 5;
    if (eq) Object.keys(eq).forEach(k => { s.inventory.equipped[k] = eq[k]; });
    if (room) Object.keys(room).forEach(k => { if (k in s.inventory.room) s.inventory.room[k] = room[k]; });
    return s;
  }
  const out = {};
  const A = base(SPRING, OUTFIT);
  const sa = ND.ShareCard.roomStats(A);
  out.A = {themeId: sa.themeId, themeName: sa.themeName, hasTheme: sa.hasTheme, roomLabel: sa.roomLabel,
    bgName: sa.bgName, wallpaperName: sa.wallpaperName, floorName: sa.floorName, furnCount: sa.furnCount,
    furnNames: sa.furnNames, wearCount: sa.wearCount, species: sa.species, characterName: sa.characterName,
    level: sa.level, shortDate: sa.shortDate, dateLabel: sa.dateLabel, key: sa.key};
  const B = base(null, null);
  const sb = ND.ShareCard.roomStats(B);
  out.B = {themeId: sb.themeId, themeName: sb.themeName, hasTheme: sb.hasTheme, roomLabel: sb.roomLabel,
    furnCount: sb.furnCount, wearCount: sb.wearCount, species: sb.species, characterName: sb.characterName};
  const C = base(EMPTY, {});
  const sc = ND.ShareCard.roomStats(C);
  out.C = {themeId: sc.themeId, hasTheme: sc.hasTheme, roomLabel: sc.roomLabel, furnCount: sc.furnCount,
    furnNames: sc.furnNames, wearCount: sc.wearCount, bgName: sc.bgName};
  const D = base(STARRY, {hat:'ht_straw'}, 'fox', '여우별');
  const sd = ND.ShareCard.roomStats(D);
  out.D = {themeId: sd.themeId, themeName: sd.themeName, hasTheme: sd.hasTheme, roomLabel: sd.roomLabel,
    furnCount: sd.furnCount, wearCount: sd.wearCount, species: sd.species, characterName: sd.characterName, level: sd.level};
  const E = base(Object.assign({}, SPRING, {decorA: 'fd_decor_plant'}), OUTFIT);
  const se = ND.ShareCard.roomStats(E);
  out.E = {themeId: se.themeId, hasTheme: se.hasTheme, roomLabel: se.roomLabel, bgName: se.bgName, furnCount: se.furnCount};

  /* 파일 이름 */
  out.fileName = ND.ShareCard.roomFileName(A);
  out.today = ND.Logic.todayKey();
  out.fileRule = /^noah-daily-room-\d{8}\.png$/.test(out.fileName) && out.fileName === 'noah-daily-room-' + out.today.replace(/-/g, '') + '.png';

  /* buildRoom SVG — 실제 앱 흐름처럼 ensureRoomImages(데이터 URI 로드)를 먼저 마칩니다 */
  async function buildFor(s) { await ND.Art.ensureRoomImages(s); return ND.ShareCard.buildRoom(s); }
  const svgA = await buildFor(A);
  const svgC = await buildFor(C);
  const svgD = await buildFor(D);
  const countData = (svg) => (svg.match(/data:image\/webp;base64,/g) || []).length;
  const parseOk = (svg) => { try { const doc = new DOMParser().parseFromString(svg, 'image/svg+xml'); return !doc.querySelector('parsererror'); } catch (e) { return false; } };
  const svgHeader = svgA.slice(0, 240);
  out.svg = {
    lenA: svgA.length, lenC: svgC.length, dataA: countData(svgA), dataC: countData(svgC), dataD: countData(svgD),
    assetsInA: svgA.indexOf('assets/') >= 0, assetsInC: svgC.indexOf('assets/') >= 0,
    parseA: parseOk(svgA), parseC: parseOk(svgC), parseD: parseOk(svgD),
    header: svgHeader,
    hasBrand: svgA.indexOf('>NOAH Daily<') >= 0,
    hasTitle: svgA.indexOf('>내 방<') >= 0,
    hasDate: svgA.indexOf(sa.dateLabel) >= 0,
    hasShortDate: svgA.indexOf(sa.shortDate) >= 0,
    hasName: svgA.indexOf('>' + sa.characterName + '<') >= 0,
    hasLevel: svgA.indexOf('Lv.' + sa.level + '<') >= 0,
    hasSpecies: svgA.indexOf(' · ' + sa.species + '<') >= 0,
    hasTheme: svgA.indexOf('>' + sa.themeName + '<') >= 0,
    hasFooter: svgA.indexOf('오늘도 한 걸음, NOAH Daily') >= 0 && svgA.indexOf('dth99280-kgh.github.io/noah-daily') >= 0,
    hasClip: svgA.indexOf('roomclip') >= 0,
    nested: svgA.indexOf('x="72" y="308" width="936" height="877.5"') >= 0,
    panelH: (svgA.match(/height="877\.5"/g) || []).length,
    emptyNoFurn: svgC.indexOf('furn-art') < 0,
    emptyHasRoomBg: svgC.indexOf('class="room-bg"') >= 0,
    emptyHasChar: svgC.indexOf('class="char-art"') >= 0,
    starryTheme: svgD.indexOf('>' + sd.themeName + '<') >= 0,
    themeDiff: svgA !== svgD.replace(sd.characterName, sa.characterName) && countData(svgD) >= 8,
    defaultFont: svgA.indexOf('Noto Sans KR') >= 0,
    /* 테마(accent) 색 반영 */
    accentMint: (() => { const s = base(SPRING, OUTFIT); s.settings.accent = 'mint'; return ND.ShareCard.buildRoom(s).indexOf('#5FB394') >= 0; })(),
    /* 같은 방을 두 번 그리면 같은 그림 (uid 제외) */
    deterministic: (() => { const strip = (x) => x.replace(/rm[a-z0-9]{6}/g, 'rmU').replace(/nd\d+_/g, 'ndN_'); return strip(ND.ShareCard.buildRoom(A)) === strip(ND.ShareCard.buildRoom(A)); })()
  };
  /* 6개 방 테마 세트 전부 */
  const sv = out.svg;
  sv.setCards = [];
  for (const set of ND.ROOM_SETS) {
    const s = base(null, null); Object.keys(set.items).forEach(k => { s.inventory.room[k] = set.items[k]; }); s.inventory.roomSet = set.id;
    try { const g = await buildFor(s); sv.setCards.push(parseOk(g) && g.indexOf('>' + set.name + '<') >= 0); } catch (e) { sv.setCards.push(false); }
  }
  /* 벽지/바닥이 비어(null) 있어도 기본 벽지·바닥으로 정상 그림 */
  try {
    const s0 = base({background:'bg_room', wallpaper:null, floor:null, light:null, decorA:null, bed:null, desk:null, chair:null, decorB:null}, {});
    const g0 = await buildFor(s0); sv.nullSurfaces = parseOk(g0) && g0.indexOf('room-bg') >= 0 && g0.indexOf('char-art') >= 0;
  } catch (e) { sv.nullSurfaces = false; }


  /* 카드 글자 겹침 0 — DOM에 카드를 넣어 text getBBox 로 측정 */
  function bboxOf(svg) {
    const host = document.createElement('div');
    host.style.cssText = 'position:fixed;left:-9999px;top:0;width:1080px;height:1440px;visibility:hidden;';
    host.innerHTML = svg;
    document.body.appendChild(host);
    const root = host.querySelector('svg');
    const nodes = Array.from(root.querySelectorAll('text')).filter(t => t.ownerSVGElement === root);
    const boxes = nodes.map(t => { const b = t.getBBox(); return {txt: (t.textContent || '').trim().slice(0, 26), x: b.x, y: b.y, w: b.width, h: b.height}; });
    host.remove();
    return boxes;
  }
  function analyze(boxes, nameNeedle) {
    const overlaps = [];
    for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
      const a = boxes[i], b = boxes[j];
      const ox = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x);
      const oy = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y);
      if (ox > 2 && oy > 2) overlaps.push([a.txt, b.txt, Math.round(ox), Math.round(oy)]);
    }
    const outOfCanvas = boxes.filter(b => b.x < 0 || b.y < 0 || b.x + b.w > 1080 || b.y + b.h > 1440).map(b => b.txt);
    const find = (needle) => boxes.filter(b => b.txt.indexOf(needle) >= 0)[0] || null;
    return {n: boxes.length, overlaps: overlaps, outOfCanvas: outOfCanvas, boxes: boxes,
      name: find(nameNeedle), pill: find(sa.themeName), title: find('내 방'), lv: find('Lv.')};
  }
  const longName = '가나다라마바사아자차';
  const F = base(SPRING, OUTFIT, 'cat', longName);
  const svgF = await buildFor(F);
  out.textA = analyze(bboxOf(svgA), sa.characterName);
  out.textC = analyze(bboxOf(svgC), sc.characterName);
  out.textD = analyze(bboxOf(svgD), sd.characterName);
  const tf = analyze(bboxOf(svgF), longName);
  tf.longName = longName;
  tf.full10 = svgF.indexOf('>' + longName + '<') >= 0;
  out.textF = tf;
  /* 10자를 넘는 이름(20자)은 9자 + 말줄임으로 잘림 (clip 10) */
  const G = base(SPRING, OUTFIT, 'cat', '가나다라마바사아자차카타파하가나다라마바');
  const sg = await buildFor(G);
  out.long20Clipped = sg.indexOf('가나다라마바사아자…') >= 0 && sg.indexOf('카타파하') < 0;
  return out;
}"""

# 카드 픽셀 차이: 캐릭터·가구·테마가 실제로 그림에 반영되는지 (브라우저 캔버스에서 비교)
DIFF_JS = r"""async () => {
  const base = JSON.parse(JSON.stringify(ND.App.getState()));
  function mk(patch) {
    const s = JSON.parse(JSON.stringify(base));
    if (patch.cid) s.profile.characterId = patch.cid;
    if (patch.room) Object.keys(patch.room).forEach(k => { s.inventory.room[k] = patch.room[k]; });
    if (patch.eq) s.inventory.equipped = Object.assign({hat:null, glasses:null, top:null, accessory:null}, patch.eq);
    return s;
  }
  async function px(s) {
    const info = await ND.ShareCard.roomPng(s);
    const img = new Image(); img.src = info.dataUrl; await img.decode();
    const c = document.createElement('canvas'); c.width = 1080; c.height = 1440;
    const x = c.getContext('2d'); x.drawImage(img, 0, 0);
    return x.getImageData(0, 0, 1080, 1440).data;
  }
  function diff(a, b, r) {
    let sum = 0, n = 0, big = 0;
    for (let y = r[1]; y < r[1] + r[3]; y += 2) for (let x = r[0]; x < r[0] + r[2]; x += 2) {
      const i = (y * 1080 + x) * 4;
      const d = (Math.abs(a[i] - b[i]) + Math.abs(a[i + 1] - b[i + 1]) + Math.abs(a[i + 2] - b[i + 2])) / 3;
      sum += d; n++; if (d > 24) big++;
    }
    return {mean: Math.round(sum / n * 100) / 100, bigPct: Math.round(big / n * 1000) / 10};
  }
  const cat = await px(mk({}));
  const rabbit = await px(mk({cid: 'rabbit'}));
  const empty = await px(mk({room: {light:null, decorA:null, bed:null, desk:null, chair:null, decorB:null}, eq: {}, cid: 'rabbit'}));
  const starry = await px(mk({room: {background:'bg_night', wallpaper:'wp_stars', floor:'fl_marble', light:'fd_light_basic',
    decorA:'fd_decor_mobile', bed:'fd_bed_basic', desk:'fd_desk_basic', chair:'fd_chair_basic', decorB:null}}));
  const CHAR_BOX = [450, 750, 190, 240];
  const QUIET = [90, 330, 60, 50];
  const BED_BOX = [120, 760, 240, 220];
  const ROOM_BOX = [72, 308, 936, 878];
  return {
    charDiff: diff(cat, rabbit, CHAR_BOX), charQuiet: diff(cat, rabbit, QUIET),
    furnDiff: diff(rabbit, empty, BED_BOX), furnQuiet: diff(rabbit, empty, QUIET),
    themeDiff: diff(cat, starry, ROOM_BOX),
    catVsEmpty: diff(cat, empty, ROOM_BOX)
  };
}"""


# ── 1. 정적 ───────────────────────────────────────────────────────────
def static_checks():
    print('· 1. 정적 (버전·캐시·코드·CSS·문서·dist)')
    data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    chars = open(os.path.join(ROOT, 'js', 'characters.js'), encoding='utf-8').read()
    app = open(os.path.join(ROOT, 'js', 'app.js'), encoding='utf-8').read()
    card = open(os.path.join(ROOT, 'js', 'sharecard.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'css', 'style.css'), encoding='utf-8').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    dist_path = os.path.join(ROOT, 'dist', 'noah-daily.html')
    dist = open(dist_path, encoding='utf-8').read()

    if "version: '1.18.0'" in data:
        ok('앱 버전 1.18.0')
    else:
        bad('data.js 버전이 1.18.0이 아님')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.18.0-1':
        ok('서비스워커 캐시 noah-daily-v1.18.0-1')
    else:
        bad('서비스워커 캐시 이상: %s' % (m.group(1) if m else '없음'))
    if './assets/wearables/straw.webp' in sw and './assets/rooms/bg_night.webp' in sw and '/assets/wearables/cat/' not in sw:
        ok('sw.js SHELL 유지: 방 9종·가구 40종·공용 착용 39종')
    else:
        bad('sw.js SHELL 이상')

    need_chars = ['function ensureRoomImages(state)', 'function furnitureMarkup(slot, itemId, uids, G, embed)',
                  "furnArtSrc(it.art, embed)", "roomArtSrc(bg.artId, embed)", 'embed: embed',
                  'ensureRoomImages: ensureRoomImages', "var ROOM_FURN_SLOTS = ['light', 'decorA', 'bed', 'desk', 'chair', 'decorB']",
                  "fetchDataUri('assets/rooms/' + bgKey + '.webp')", "fetchDataUri('assets/furniture/' + it.art + '.webp')"]
    miss = [x for x in need_chars if x not in chars]
    if not miss:
        ok('characters.js: roomSvg embed 옵션(배경·가구 6칸·캐릭터·착용) + ensureRoomImages(방 배경·가구 data URI 로드)')
    else:
        bad('characters.js 누락: %s' % miss)

    need_card = ['function roomStats(state)', 'function activeRoomSet(state)', 'function buildRoom(state)',
                 'function roomPng(state, cb)', 'function roomFileName(state)', 'function roomSystemShare(state)',
                 'roomStats: roomStats', 'activeRoomSet: activeRoomSet', 'buildRoom: buildRoom', 'roomPng: roomPng',
                 'roomFileName: roomFileName', 'roomSystemShare: roomSystemShare',
                 '>내 방<', "roomclip", "ND.Art.roomSvg(state, { expression: 'happy', pose: 'idle', reduced: true, embed: true })",
                 "'noah-daily-room-'", "ND.Art.ensureRoomImages(state)", "· ' + esc(s.species)", "Lv.' + s.level", 's.roomLabel',
                 "clip(s.characterName, 10)", 'NOAH Daily', '오늘도 한 걸음, NOAH Daily']
    miss = [x for x in need_card if x not in card]
    if not miss:
        ok('sharecard.js: 내 방 자랑 카드 — roomStats·activeRoomSet·buildRoom·roomPng·roomFileName·roomSystemShare(1080×1440, 방 무대 그대로·캐릭터·착용·이름/Lv/종·테마 이름·날짜·푸터)')
    else:
        bad('sharecard.js 누락: %s' % miss)
    if "return 'noah-daily-room-' + String(ND.Logic.todayKey()).replace(/-/g, '') + '.png';" in card:
        ok('sharecard.js: 파일 이름 noah-daily-room-YYYYMMDD.png')
    else:
        bad('sharecard.js 파일 이름 규칙 없음')
    # 기존 공유 카드 톤·캔버스 패턴 재사용 (배경 그라데이션·브랜드 알약·브랜드 테두리·rasterize·toBlob)
    tone_need = ["var PAD = 72;", "var W = 1080;", "var H = 1440;", "var INK = '#3B2F29';", "'<linearGradient id=\"' + uid + 'bg\"",
                 'rx="46" fill="none" stroke=', 'letter-spacing="-1"', 'rasterize(svg, function (err, canvas)', "canvas.toBlob"]
    miss = [x for x in tone_need if x not in card]
    if not miss:
        ok('sharecard.js: 기존 공유 카드 톤(배경 그라데이션·NOAH Daily 알약·브랜드 테두리·잉크 타이틀)과 SVG→캔버스 굽기 흐름 재사용')
    else:
        bad('공유 카드 톤 재사용 확인 누락: %s' % miss)

    need_app = ['function roomCardEntryHtml()', 'function openRoomShare()', 'function modalRoomShare()', "'room-card-open'", "'room-share-save'",
                "'room-share-system'", "m.type === 'roomshare'", 'roomShare: null', 'roomToken: 0',
                "ND.ShareCard.roomPng(state)", "ND.ShareCard.roomFileName(state)", "ND.ShareCard.roomSystemShare(state)",
                '📸', '방 자랑 카드', '내 방 자랑 카드', 'PNG 저장', 'canSystemShare()', 'room-share-system', '이미지 저장을 골라 주세요',
                '지금 꾸민 방을 한 장으로 모았어요']
    miss = [x for x in need_app if x not in app]
    if not miss:
        ok('app.js: 방 자랑 카드 입구·미리보기 시트(roomshare)·PNG 저장·기기 공유 액션')
    else:
        bad('app.js 누락: %s' % miss)
    # 입구 위치: 방 꾸미기 탭 안, 내 방 프리셋·방 테마 세트보다 앞 (겹치지 않는 단독 섹션)
    i_room = app.find("if (ui.charTab === 'room') {")
    i_entry = app.find("html += '<section class=\"section\">' + roomCardEntryHtml() + '</section>';")
    i_preset = app.find("html += '<section class=\"section\">' + roomPresetSectionHtml() + '</section>';")
    i_set = app.find("html += '<div class=\"set-grid\">' + ND.ROOM_SETS.map(roomSetCardHtml).join('')")
    if 0 < i_room < i_entry < i_preset < i_set:
        ok('app.js: 「방 꾸미기」 탭 맨 위에 방 자랑 카드 입구 — 내 방 프리셋·방 테마 세트와 안 겹치는 단독 섹션')
    else:
        bad('방 자랑 카드 입구 위치 이상: %s' % [i_room, i_entry, i_preset, i_set])
    if "'room-card-open': function () { openRoomShare(); }" in app and "ui.modal.type !== 'roomshare'" in app:
        ok('app.js: room-card-open → openRoomShare · roomshare 모달 토큰 가드')
    else:
        bad('room-card-open / roomshare 가드 누락')

    css_need = ['/* ── 1.13.0: 내 방 자랑 카드', '.room-card-link .week-link__sub', 'white-space: normal', 'line-height: 1.45']
    miss = [x for x in css_need if x not in css]
    if not miss:
        ok('style.css: 방 자랑 카드 입구(.room-card-link) — 부제 줄바꿈 허용(이번 달 리포트 입구와 같은 결)')
    else:
        bad('style.css 누락: %s' % miss)

    for fn, min_kb, label in (('v1.13.0.md', 5.0, 'docs/v1.13.0.md'), ('v1.13.0-references.md', 1.0, 'docs/v1.13.0-references.md')):
        p = os.path.join(ROOT, 'docs', fn)
        if os.path.exists(p) and os.path.getsize(p) >= min_kb * 1024:
            ok('%s 문서 존재 (%.1fKB)' % (label, os.path.getsize(p) / 1024))
        else:
            bad('%s 없음/너무 짧음' % label)
    if ('1.18.0' in readme and 'docs/v1.13.0.md' in readme and '방 자랑 카드' in readme and 'v1.13.0-references.md' in readme):
        ok('README.md: 1.18.0·방 자랑 카드·docs 링크(변경 설명·레퍼런스) 반영')
    else:
        bad('README.md 1.18.0 반영 부족')
    if "version: '1.18.0'" in dist and 'buildRoom' in dist and 'roomPng' in dist and 'ensureRoomImages' in dist and 'room-card-link' in dist:
        ok('dist 단일 파일 1.18.0: 방 자랑 카드 코드·스타일 포함')
    else:
        bad('dist 에 1.18.0 방 자랑 카드가 없음')
    dkb = os.path.getsize(dist_path) / 1024
    duri = len(re.findall(r'data:image/(?:webp|png|jpeg);base64,', dist))
    if duri == 93 and 2578.0 < dkb < 2800:
        ok('dist: %.1fKB (1.12.0 2,578.0KB 대비 +%.1fKB) · data URI %d개(그림 자산 그대로) · 2,800KB 미만' % (dkb, dkb - 2578.0, duri))
    else:
        bad('dist 용량/데이터URI 이상: %.1fKB · %d개' % (dkb, duri))


# ── 2. 로직 ───────────────────────────────────────────────────────────
def logic_checks(page):
    r = page.evaluate(LOGIC_JS)
    A = r['A']
    if (A['themeId'] == 'spring' and A['themeName'] == '봄 벚꽃' and A['hasTheme'] and A['roomLabel'] == '봄 벚꽃'
            and A['bgName'] == '벚꽃 정원' and A['wallpaperName'] == '꽃잎 벽지' and A['floorName'] == '잔디 바닥'
            and A['furnCount'] == 6 and len(A['furnNames']) == 6 and A['wearCount'] == 4
            and A['species'] == '고양이' and A['characterName'] == '나비' and A['level'] == 7
            and A['shortDate'] == '2026.12.21' and A['dateLabel'] == '2026년 12월 21일 월요일' and A['key'] == '2026-12-21'):
        ok('roomStats(봄 벚꽃 세트 + 가구 6 + 코디 4): 테마 봄 벚꽃 · 방 이름 봄 벚꽃 · 가구 6 · 코디 4 · 나비 Lv.7 고양이 · 2026.12.21 월요일')
    else:
        bad('roomStats(A) 이상: %s' % A)
    B = r['B']
    if (not B['hasTheme']) and B['themeName'] == '' and B['roomLabel'] == '아늑한 방' and B['furnCount'] == 5 and B['wearCount'] == 0 and B['characterName'] == '나비':
        ok('roomStats(기본 방): 테마 세트 없음 → 방 이름은 배경 이름 「아늑한 방」 · 기본 가구 5칸 · 코디 0')
    else:
        bad('roomStats(B) 이상: %s' % B)
    C = r['C']
    if (not C['hasTheme']) and C['roomLabel'] == '아늑한 방' and C['furnCount'] == 0 and C['furnNames'] == [] and C['wearCount'] == 0:
        ok('roomStats(빈 방): 가구 0칸 · 테마 없음 · 방 이름 「아늑한 방」')
    else:
        bad('roomStats(C) 이상: %s' % C)
    D = r['D']
    if D['themeId'] == 'starry' and D['themeName'] == '별이 빛나는 밤' and D['hasTheme'] and D['roomLabel'] == '별이 빛나는 밤' and D['furnCount'] == 5 and D['wearCount'] == 1 and D['species'] == '여우' and D['characterName'] == '여우별':
        ok('roomStats(별밤 세트 · 여우별): 테마 별이 빛나는 밤 · 가구 5 · 코디 1 · 여우별 Lv.7 여우')
    else:
        bad('roomStats(D) 이상: %s' % D)
    E = r['E']
    if (not E['hasTheme']) and E['themeId'] == '' and E['roomLabel'] == '벚꽃 정원' and E['bgName'] == '벚꽃 정원' and E['furnCount'] == 6:
        ok('roomStats(세트 일부만 바뀐 방): 테마 감지 해제 → 배경 이름 「벚꽃 정원」이 방 이름 (테마 이름은 있으면 표시)')
    else:
        bad('roomStats(E) 이상: %s' % E)
    if r['fileRule']:
        ok('파일 이름: %s (noah-daily-room-YYYYMMDD.png)' % r['fileName'])
    else:
        bad('파일 이름 이상: %s' % r['fileName'])

    sv = r['svg']
    if 'width="1080" height="1440" viewBox="0 0 1080 1440"' in sv['header']:
        ok('buildRoom: SVG 크기 1080×1440 (viewBox 0 0 1080 1440)')
    else:
        bad('buildRoom 크기 이상: %s' % sv['header'][:120])
    if sv['parseA'] and sv['parseC'] and sv['parseD']:
        ok('buildRoom: SVG XML 파싱 성공 (봄 벚꽃·빈 방·별밤)')
    else:
        bad('buildRoom SVG 파싱 오류: %s' % [sv['parseA'], sv['parseC'], sv['parseD']])
    has_all = sv['hasBrand'] and sv['hasTitle'] and sv['hasDate'] and sv['hasShortDate'] and sv['hasName'] and sv['hasLevel'] and sv['hasSpecies'] and sv['hasTheme'] and sv['hasFooter']
    if has_all:
        ok('buildRoom 내용: NOAH Daily 배지 · 「내 방」 제목 · 날짜(2026.12.21 / 2026년 12월 21일 월요일) · 이름 나비 · Lv.7 · 고양이 · 테마 봄 벚꽃 · 푸터')
    else:
        bad('buildRoom 내용 누락: %s' % {k: sv[k] for k in ('hasBrand', 'hasTitle', 'hasDate', 'hasShortDate', 'hasName', 'hasLevel', 'hasSpecies', 'hasTheme', 'hasFooter')})
    if sv['nested'] and sv['hasClip'] and sv['panelH'] >= 4:
        ok('buildRoom: 방 무대(ND.Art.roomSvg)를 936×877.5 둥근 패널(clipPath roomclip) 안에 그대로 배치')
    else:
        bad('방 무대 배치 이상: nested=%s clip=%s panelH=%s' % (sv['nested'], sv['hasClip'], sv['panelH']))
    if sv['dataA'] == 12 and sv['dataC'] == 2 and not sv['assetsInA'] and not sv['assetsInC']:
        ok('buildRoom embed: 봄 벚꽃 방 data URI 12개(배경 1 + 가구 6 + 캐릭터 1 + 착용 4) · 빈 방 2개(배경+캐릭터) · 상대 경로 assets/ 0')
    else:
        bad('embed data URI 이상: dataA=%s dataC=%s assetsA=%s assetsC=%s' % (sv['dataA'], sv['dataC'], sv['assetsInA'], sv['assetsInC']))
    if sv['emptyNoFurn'] and sv['emptyHasRoomBg'] and sv['emptyHasChar']:
        ok('빈 방(가구 0칸): 가구 그림 없이 배경·벽지·바닥·캐릭터만으로 정상 카드')
    else:
        bad('빈 방 카드 이상: %s' % {k: sv[k] for k in ('emptyNoFurn', 'emptyHasRoomBg', 'emptyHasChar')})
    if sv['nullSurfaces']:
        ok('벽지·바닥이 null인 방도 기본 벽지·바닥으로 정상 그림')
    else:
        bad('null 벽지·바닥 카드 실패')
    if sv['starryTheme'] and sv['themeDiff'] and all(sv['setCards']):
        ok('6개 방 테마 세트 전부 카드 생성(테마 이름 표시) · 테마마다 카드 그림 다름(봄 벚꽃 ↔ 별밤)')
    else:
        bad('테마 세트 카드 이상: starry=%s setCards=%s' % (sv['starryTheme'], sv['setCards']))
    if sv['accentMint'] and sv['deterministic'] and sv['defaultFont']:
        ok('카드 색은 앱 테마(accent)를 따름(민트 #5FB394) · 같은 방 두 번 그리면 같은 그림 · 기본 한글 폰트 스택')
    else:
        bad('테마 색/결정성 이상: %s %s %s' % (sv['accentMint'], sv['deterministic'], sv['defaultFont']))

    # 글자 겹침 0 (getBBox)
    for label, tb in (('봄 벚꽃', r['textA']), ('빈 방', r['textC']), ('별밤', r['textD']), ('10자 이름', r['textF'])):
        if tb['overlaps'] or tb['outOfCanvas']:
            bad('%s 카드 글자 겹침/캔버스 밖: %s / %s' % (label, tb['overlaps'][:3], tb['outOfCanvas']))
        else:
            ok('%s 카드 글자 겹침 0 · 캔버스 밖 0 (text %d개)' % (label, tb['n']))
    ta = r['textA']
    name = ta['name'] or {}
    pill = ta['pill'] or {}
    if (name and pill and name['x'] >= 100 and name['x'] + name['w'] <= 700 - 12
            and pill['x'] >= 700 and pill['x'] + pill['w'] <= 980 and pill['y'] >= 1237.5 and pill['y'] + pill['h'] <= 1285.5):
        ok('정보 패널 배치: 이름(나비)은 왼쪽(info 패널 안 · 테마 알약과 12px+ 간격) · 테마 알약 글자(봄 벚꽃)는 알약 안 (x %.0f..%.0f)' % (pill['x'], pill['x'] + pill['w']))
    else:
        bad('정보 패널 배치 이상: name=%s pill=%s' % (name, pill))
    tf = r['textF']
    nf = tf['name'] or {}
    if tf['full10'] and nf and nf['x'] >= 100 and nf['x'] + nf['w'] <= 700 - 12 and r['long20Clipped']:
        ok('이름 10자(%s)는 그대로 표시·테마 알약과 안 겹침(오른쪽 %.0f < 688) · 20자 이름은 「가나다라마바사아자…」로 말줄임' % (tf.get('longName'), nf['x'] + nf['w']))
    else:
        bad('긴 이름 처리 이상: name=%s full10=%s long20=%s' % (nf, tf['full10'], r['long20Clipped']))


# ── 3. PNG 픽셀 ───────────────────────────────────────────────────────
def pixel_checks(png_path):
    im = Image.open(png_path).convert('RGB')
    a = np.asarray(im).astype(np.float32)
    h, w, _ = a.shape
    good = True
    if (w, h) == (1080, 1440):
        ok('방 자랑 카드 PNG 1080×1440 · %.0fKB' % (os.path.getsize(png_path) / 1024))
    else:
        bad('방 자랑 카드 크기 이상: %dx%d' % (w, h)); good = False
    gray = a.mean(axis=2)
    ncol = len(np.unique((a // 8).astype(np.int32).reshape(-1, 3), axis=0))
    if gray.std() > 20 and ncol > 300:
        ok('카드 픽셀: 빈 이미지 아님 (밝기 표준편차 %.0f · 색 %d종+)' % (gray.std(), ncol))
    else:
        bad('카드가 비어 보임 std=%.1f colors=%d' % (gray.std(), ncol)); good = False
    # 상단 브랜드 알약 (NOAH Daily 배지)
    pill = a[72:128, 72:324]
    coral = ((pill[..., 0] > 200) & (pill[..., 1] > 110) & (pill[..., 1] < 180) & (pill[..., 2] < 170)).mean()
    if coral > 0.5:
        ok('NOAH Daily 배지: 브랜드색 %.0f%% (x72..324, y72..128)' % (coral * 100))
    else:
        bad('브랜드 배지 픽셀 이상: %.2f' % coral); good = False
    corner = a[0:20, 0:20].mean(axis=(0, 1))
    if corner.min() > 240:
        ok('카드 배경: 밝은 크림 (모서리 RGB %s)' % [int(v) for v in corner])
    else:
        bad('배경색 이상: %s' % corner); good = False
    # 「내 방」 제목 · 날짜
    title_ink = int((a[170:245, 72:270].max(axis=2) < 120).sum())
    sub_ink = int((a[248:285, 72:430].max(axis=2) < 170).sum())
    short_ink = int((a[85:120, 850:1010].max(axis=2) < 170).sum())
    if title_ink > 800 and sub_ink > 400 and short_ink > 200:
        ok('제목 「내 방」(%d) · 날짜 두 곳(2026년 12월 21일 월요일 %d · 2026.12.21 %d) 글자 잉크 확인' % (title_ink, sub_ink, short_ink))
    else:
        bad('제목/날짜 잉크 부족: %s %s %s' % (title_ink, sub_ink, short_ink)); good = False
    # 방 패널 (x72..1008, y308..1186): 봄 벚꽃 방 — 색 다양·채도
    room = a[308:1186, 72:1008]
    room_std = room.mean(axis=2).std()
    room_col = len(np.unique((room // 8).astype(np.int32).reshape(-1, 3), axis=0))
    mx = room.max(axis=2); mn = room.min(axis=2)
    sat = ((mx - mn) / np.maximum(mx, 1) > 0.16) & (mx < 252)
    if room_std > 20 and room_col > 300 and int(sat.sum()) > 40000:
        ok('방 패널: 방 그림이 채워짐 (표준편차 %.0f · 색 %d종 · 채도 픽셀 %d)' % (room_std, room_col, int(sat.sum())))
    else:
        bad('방 패널이 비어 보임: std=%.1f col=%d sat=%d' % (room_std, room_col, int(sat.sum()))); good = False
    # 캐릭터 — 방 중앙(러그 위): 고양이 얼굴·몸 (cat 색 #F6D9B8 계열 + 갈색 눈)
    cb = a[780:960, 470:610]
    dark_eye = int((cb.max(axis=2) < 150).sum())
    if dark_eye > 1500:
        ok('방 속 캐릭터: 중앙 러그 위 얼굴(눈·안경·외곽선) 어두운 픽셀 %d개 확인' % dark_eye)
    else:
        bad('캐릭터 픽셀 부족: %d' % dark_eye); good = False
    # 정보 패널 (y 1203.5..1319.5)
    info = a[1203:1320, 72:1008]
    white = (info.min(axis=2) > 235).mean()
    name_ink = int((a[1218:1268, 100:690].max(axis=2) < 120).sum())
    lv_ink = int((a[1270:1305, 100:500].max(axis=2) < 170).sum())
    pillr = a[1237:1286, 700:980]
    pill_ink = int((pillr.max(axis=2) < 160).sum())
    pill_fill = pillr[4:10, 20:60].mean(axis=(0, 1))
    if white > 0.5 and name_ink > 300 and lv_ink > 150 and pill_ink > 200 and pill_fill.min() < 245:
        ok('정보 패널: 이름 잉크 %d · Lv.7·고양이 %d · 테마 알약(바탕 RGB %s · 글자 %d)' % (name_ink, lv_ink, [int(v) for v in pill_fill], pill_ink))
    else:
        bad('정보 패널 이상: white=%.2f name=%d lv=%d pill=%d/%s' % (white, name_ink, lv_ink, pill_ink, pill_fill)); good = False
    foot_l = int(((a[1352:1395, 72:500].max(axis=2) - a[1352:1395, 72:500].min(axis=2)) > 40).sum())
    foot_r = int((a[1352:1395, 650:1008].max(axis=2) < 190).sum())
    if foot_l > 800 and foot_r > 800:
        ok('푸터: 브랜드 문구(색 픽셀 %d) · 주소(잉크 %d) 확인' % (foot_l, foot_r))
    else:
        bad('푸터 이상: %d / %d' % (foot_l, foot_r)); good = False
    return good


def browser_checks():
    print('· 2. 로직 (roomStats · buildRoom SVG · 글자 겹침)')
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-dev-shm-usage', '--mute-audio'])
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True, accept_downloads=True)
        page = ctx.new_page()
        errs, perrs, failed = [], [], []
        page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: perrs.append(str(e)))
        page.on('requestfailed', lambda r: failed.append(r.url))
        page.goto(base + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(600)
        logic_checks(page)
        print('· 3. 화면 (390×844)')
        today = page.evaluate("() => ND.Logic.todayKey()")
        n = today.split('-')
        want_file = 'noah-daily-room-%s%s%s.png' % (n[0], n[1], n[2])

        # ── 1. 방 꾸미기 화면 입구
        page.evaluate(ROOM_SEED, {'room': SPRING_ROOM, 'eq': EQ})
        page.wait_for_timeout(560)
        entry = page.evaluate("""() => {
          const b = document.querySelector('[data-act="room-card-open"]');
          if (!b) return {ok: false};
          const r = b.getBoundingClientRect();
          const pre = document.querySelector('.preset-sec--room');
          const setGrid = document.querySelector('.set-grid');
          const tab = document.querySelector('.seg__btn.is-active');
          const p = (x, y) => !!(x && y && (x.compareDocumentPosition(y) & Node.DOCUMENT_POSITION_FOLLOWING));
          return {ok: true, text: b.innerText.replace(/\\s+/g, ' ').trim(), type: b.getAttribute('type'),
            cls: b.className, tab: tab ? tab.innerText.trim() : '',
            beforePreset: p(b, pre), beforeSet: p(b, setGrid),
            gapPreset: pre ? Math.round(pre.getBoundingClientRect().top - r.bottom) : null,
            h: Math.round(r.height), top: Math.round(r.top)};
        }""")
        if entry.get('ok') and entry['type'] == 'button' and '📸' in entry['text'] and '방 자랑 카드' in entry['text'] and entry['tab'] == '방 꾸미기':
            ok('「방 꾸미기」 입구: 「%s」 버튼 (방 꾸미기 탭 안)' % entry['text'])
        else:
            bad('방 자랑 카드 입구 이상: %s' % entry)
        if entry.get('beforePreset') and entry.get('beforeSet') and entry.get('gapPreset', -1) >= 8 and entry.get('h', 0) >= 44:
            ok('입구 배치: 내 방 프리셋·방 테마 세트보다 위 단독 섹션 · 프리셋과 %dpx 간격 · 높이 %dpx(≥44)' % (entry['gapPreset'], entry['h']))
        else:
            bad('입구 배치 이상: %s' % entry)
        if '봄 벚꽃 테마' in entry['text'] and '지금 꾸민 방을 PNG 한 장으로' in entry['text']:
            ok('입구 부제: 현재 방 테마(봄 벚꽃 테마)를 반영')
        else:
            bad('입구 부제 이상: %s' % entry['text'])
        clip = page.evaluate(CLIP_CHECK)
        if clip['sw'] <= clip['cw'] + 1 and not clip['over']:
            ok('390 방 꾸미기 화면 넘침 0')
        else:
            bad('390 방 꾸미기 화면 넘침: %s' % clip)
        page.screenshot(path=os.path.join(OUT, 'room-entry-390.png'))

        # ── 2. 미리보기 시트
        page.click('[data-act="room-card-open"]')
        ready = False
        for _ in range(80):
            page.wait_for_timeout(150)
            if page.evaluate("() => !!document.querySelector('.modal .share-preview img')"):
                ready = True
                break
        if not ready:
            bad('방 자랑 카드 미리보기가 만들어지지 않음')
        else:
            sh = page.evaluate("""() => {
              const img = document.querySelector('.modal .share-preview img');
              const m = document.querySelector('.modal');
              return {prefix: img.src.slice(0, 22), len: img.src.length, w: img.getAttribute('width'), h: img.getAttribute('height'),
                title: (m.querySelector('#modal-title') || {}).innerText, sub: (m.querySelector('.modal__sub') || {}).innerText,
                chips: Array.from(m.querySelectorAll('.share-chip')).map(x => x.innerText.trim()),
                txt: m.innerText.replace(/\\s+/g, ' '),
                foot: Array.from(m.querySelectorAll('.modal__foot .btn')).map(x => x.innerText.trim()),
                headClose: !!m.querySelector('.modal__head [data-act="modal-close"]')};
            }""")
            if sh['prefix'] == 'data:image/png;base64,' and sh['len'] > 150000 and sh['w'] == '1080' and sh['h'] == '1440' and sh['title'] == '내 방 자랑 카드' and sh['sub'] == '지금 꾸민 방을 한 장으로 모았어요' and sh['headClose']:
                ok('미리보기 시트: 「내 방 자랑 카드」 · data:image/png(1080×1440 · data URL %dK자) · ✕ 닫기 버튼' % (sh['len'] // 1024))
            else:
                bad('미리보기 시트 이상: %s' % {k: sh[k] for k in ('prefix', 'len', 'w', 'h', 'title', 'sub', 'headClose')})
            chips = sh['chips']
            if (len(chips) == 4 and '🏠 봄 벚꽃 테마' in chips[0] and '가구 6/6' in chips[1] and '코디 4종' in chips[2] and '나비 Lv.7' in chips[3]):
                ok('요약 칩 4개: %s' % ' · '.join(chips))
            else:
                bad('요약 칩 이상: %s' % chips)
            if '1080×1440 PNG' in sh['txt'] and 'KB' in sh['txt'] and '지금 꾸민 방으로 만든 카드예요' in sh['txt'] and '이미지 저장을 골라 주세요' in sh['txt']:
                ok('미리보기 안내: 1080×1440 PNG · NNNKB · 카드 설명 · 길게 눌러 저장 안내')
            else:
                bad('미리보기 안내 이상: %s' % sh['txt'][-220:])
            if '닫기' in sh['foot'] and 'PNG 저장' in sh['foot']:
                ok('하단 버튼: %s (지원 기기면 공유 버튼도 함께)' % ' · '.join(sh['foot']))
            else:
                bad('하단 버튼 이상: %s' % sh['foot'])
            clip = page.evaluate(CLIP_CHECK)
            if clip['sw'] <= clip['cw'] + 1 and not clip['over']:
                ok('390 미리보기 시트 넘침 0')
            else:
                bad('390 미리보기 시트 넘침: %s' % clip)
            page.screenshot(path=os.path.join(OUT, 'room-share-390.png'))

            # PNG 저장 → 다운로드
            try:
                with page.expect_download(timeout=12000) as dl:
                    page.click('[data-act="room-share-save"]')
                d = dl.value
                fname = d.suggested_filename
                png_path = os.path.join(OUT, 'room-card-390.png')
                d.save_as(png_path)
                if fname == want_file:
                    ok('「PNG 저장」 다운로드 파일 이름: %s' % fname)
                else:
                    bad('다운로드 파일 이름 이상: %s (기대 %s)' % (fname, want_file))
                pixel_checks(png_path)
                toast = page.evaluate("() => (document.querySelector('.toast') || {}).innerText || ''")
                if want_file in toast:
                    ok('저장 토스트: 「%s」' % toast.replace('\\n', ' ').strip()[:60])
                else:
                    bad('저장 토스트 이상: %s' % toast)
            except Exception as e:
                bad('PNG 저장 다운로드 실패: %s' % str(e)[:120])
                try:
                    b64 = page.evaluate("() => (document.querySelector('.modal .share-preview img') || {}).src || ''")
                    data = base64.b64decode(b64.split(',', 1)[1])
                    png_path = os.path.join(OUT, 'room-card-390.png')
                    open(png_path, 'wb').write(data)
                    pixel_checks(png_path)
                except Exception as e2:
                    bad('dataUrl 대체 픽셀 확인도 실패: %s' % str(e2)[:80])

            # 카드 픽셀 차이(캐릭터·가구·테마) — 브라우저 캔버스에서 비교
            df = page.evaluate(DIFF_JS)
            print('    카드 픽셀 차이:', df)
            if df['charDiff']['bigPct'] > 5 and df['charQuiet']['mean'] < 0.5:
                ok('카드 픽셀 차이(캐릭터): 고양이 ↔ 토끼 — 캐릭터 영역 %s%% 픽셀 변화(평균 %.1f) · 방 구석은 그대로(%.2f)' % (
                    df['charDiff']['bigPct'], df['charDiff']['mean'], df['charQuiet']['mean']))
            else:
                bad('캐릭터 픽셀 차이 이상: %s / %s' % (df['charDiff'], df['charQuiet']))
            if df['furnDiff']['bigPct'] > 8 and df['furnQuiet']['mean'] < 0.5:
                ok('카드 픽셀 차이(가구): 가구 있음 ↔ 빈 방 — 침대 영역 %s%% 픽셀 변화 · 구석은 그대로(%.2f)' % (
                    df['furnDiff']['bigPct'], df['furnQuiet']['mean']))
            else:
                bad('가구 픽셀 차이 이상: %s / %s' % (df['furnDiff'], df['furnQuiet']))
            if df['themeDiff']['bigPct'] > 30:
                ok('카드 픽셀 차이(테마): 봄 벚꽃 ↔ 별이 빛나는 밤 — 방 영역 %s%% 픽셀 변화' % df['themeDiff']['bigPct'])
            else:
                bad('테마 픽셀 차이 이상: %s' % df['themeDiff'])

            # ── 3. 닫기 동작 4가지: ✕ · 닫기 · 바깥 · ESC → 방 화면 복귀
            def state_back(tag):
                r = page.evaluate("""() => ({
                  modal: !!document.querySelector('.modal'),
                  tab: document.querySelector('.seg__btn.is-active') ? document.querySelector('.seg__btn.is-active').innerText.trim() : '',
                  roomStage: !!document.querySelector('.room-stage .room-svg'),
                  entry: !!document.querySelector('[data-act="room-card-open"]')
                })""")
                if not r['modal'] and r['tab'] == '방 꾸미기' and r['roomStage'] and r['entry']:
                    ok('%s로 닫기 → 방 꾸미기 화면으로 복귀 (방 무대·입구 그대로)' % tag)
                else:
                    bad('%s 닫기 후 복귀 이상: %s' % (tag, r))

            def reopen():
                page.click('[data-act="room-card-open"]')
                for _ in range(80):
                    page.wait_for_timeout(150)
                    if page.evaluate("() => !!document.querySelector('.modal .share-preview img')"):
                        return True
                return False

            # ✕ (모달 헤드)
            page.click('.modal__head [data-act="modal-close"]')
            page.wait_for_timeout(300)
            state_back('✕')
            # 닫기 (하단)
            assert reopen()
            page.evaluate("() => { const fs = Array.from(document.querySelectorAll('.modal .modal__foot .btn')); const b = fs.find(x => x.innerText.trim() === '닫기'); if (b) b.click(); }")
            page.wait_for_timeout(300)
            state_back('「닫기」 버튼')
            # 바깥(백드롭) — 시트 위 바깥 영역
            assert reopen()
            page.locator('.modal-backdrop').click(position={'x': 16, 'y': 12})
            page.wait_for_timeout(300)
            state_back('바깥(배경) 터치')
            # ESC
            assert reopen()
            page.keyboard.press('Escape')
            page.wait_for_timeout(300)
            state_back('ESC')

        # ── 4. 지원 기기(공유 시트) 스텁: navigator.share 가 있으면 「공유」 버튼과 파일 이름 확인
        page.evaluate("""() => {
          window.__shared = null;
          navigator.canShare = () => true;
          navigator.share = (o) => { const f = o.files && o.files[0]; window.__shared = {n: o.files ? o.files.length : 0, name: f ? f.name : '', type: f ? f.type : '', size: f ? f.size : 0, title: o.title || ''}; return Promise.resolve(); };
        }""")
        page.click('[data-act="room-card-open"]')
        ready = False
        for _ in range(80):
            page.wait_for_timeout(150)
            if page.evaluate("() => !!document.querySelector('.modal .share-preview img')"):
                ready = True
                break
        share_btn = page.evaluate("() => { const b = document.querySelector('.modal [data-act=\"room-share-system\"]'); return b ? b.innerText.trim() : ''; }")
        if ready and share_btn == '공유':
            page.click('[data-act="room-share-system"]')
            for _ in range(60):
                page.wait_for_timeout(150)
                if page.evaluate("() => !!window.__shared"):
                    break
            shared = page.evaluate("() => window.__shared")
            if shared and shared['n'] == 1 and shared['name'] == want_file and shared['type'] == 'image/png' and shared['size'] > 150000 and shared['title'] == 'NOAH Daily — 내 방':
                ok('지원 기기 공유: 「공유」 버튼 → navigator.share(files=[%s · image/png · %dKB · 「NOAH Daily — 내 방」])' % (shared['name'], shared['size'] // 1024))
            else:
                bad('기기 공유 호출 이상: %s' % shared)
        else:
            bad('공유 스텁에서 「공유」 버튼이 안 보임: %s' % share_btn)
        page.keyboard.press('Escape')
        page.wait_for_timeout(250)

        # ── 5. 빈 방 카드 (가구 없음 · 기본 가구 없음)
        page.evaluate(ROOM_SEED, {'room': EMPTY_ROOM, 'eq': {}, 'cid': 'rabbit', 'name': '토리'})
        page.wait_for_timeout(520)
        e_text = page.evaluate("() => document.querySelector('[data-act=\"room-card-open\"]').innerText.replace(/\\s+/g, ' ').trim()")
        if '아늑한 방' in e_text and '지금 꾸민 방을 PNG 한 장으로' in e_text:
            ok('빈 방 입구 부제: 배경 이름 「아늑한 방」 · %s' % e_text)
        else:
            bad('빈 방 입구 부제 이상: %s' % e_text)
        page.click('[data-act="room-card-open"]')
        for _ in range(80):
            page.wait_for_timeout(150)
            if page.evaluate("() => !!document.querySelector('.modal .share-preview img')"):
                break
        page.wait_for_timeout(200)
        echo = page.evaluate("""() => {
          const m = document.querySelector('.modal');
          if (!m) return {ok: false};
          const img = m.querySelector('.share-preview img');
          return {ok: true, chips: Array.from(m.querySelectorAll('.share-chip')).map(x => x.innerText.trim()),
            src: img ? img.src.slice(0, 22) : '', txt: m.innerText.replace(/\\s+/g, ' ')};
        }""")
        if echo.get('ok') and echo['src'] == 'data:image/png;base64,' and any('가구 0/6' in c for c in echo['chips']) and any('기본 모습' in c for c in echo['chips']) and '토리 Lv.7' in ' '.join(echo['chips']):
            ok('빈 방(가구 0칸 · 코디 0) 미리보기: 칩 「%s」' % ' · '.join(echo['chips']))
        else:
            bad('빈 방 미리보기 이상: %s' % echo)
        page.screenshot(path=os.path.join(OUT, 'room-share-empty-390.png'))
        try:
            with page.expect_download(timeout=12000) as dl:
                page.click('[data-act="room-share-save"]')
            pth = os.path.join(OUT, 'room-card-empty-390.png')
            dl.value.save_as(pth)
            im = Image.open(pth).convert('RGB')
            a = np.asarray(im).astype(np.float32)
            arm = a[308:1186, 72:1008]
            cb = a[780:960, 470:610]
            eye = int((cb.max(axis=2) < 110).sum())
            if im.size == (1080, 1440) and arm.mean(axis=2).std() > 15 and eye > 300:
                ok('빈 방 카드 PNG: 1080×1440 · 방 배경·바닥·캐릭터만으로 정상 렌더(표준편차 %.0f · 토끼 눈 픽셀 %d)' % (arm.mean(axis=2).std(), eye))
            else:
                bad('빈 방 PNG 이상: %s std=%.1f eye=%d' % (im.size, arm.mean(axis=2).std(), eye))
        except Exception as e:
            bad('빈 방 PNG 저장 실패: %s' % str(e)[:100])
        page.keyboard.press('Escape')
        page.wait_for_timeout(260)

        # ── 6. 390·320 고아 줄·단어 중간 줄바꿈 0 + 320 넘침 0
        print('· 4. 디테일 (고아 줄·단어 중간 줄바꿈 0 · 320 넘침 0)')
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.wait_for_timeout(260)
            page.evaluate(ROOM_SEED, {'room': SPRING_ROOM, 'eq': EQ})
            page.wait_for_timeout(480)
            res = page.evaluate(LINE_ANALYZE, '#screen')
            orph = ['화면: %s [%s]' % (o['cls'], o['text']) for o in res['orphans']]
            mids = ['화면: %s [%s → %s]' % (m['cls'], m['end'], m['next']) for m in res['mids']]
            blocks = res.get('blocks', 0)
            clip = page.evaluate(CLIP_CHECK)
            if clip['sw'] > clip['cw'] + 1 or clip['over']:
                bad('%d×%d 방 꾸미기 화면 넘침: %s' % (w, h, clip['over'][:3] or clip['sw']))
            page.screenshot(path=os.path.join(OUT, 'room-entry-%d.png' % w))
            if w == 320:
                # 320에서도 지원 기기(3버튼: 닫기 · 공유 · PNG 저장) 하단 버튼이 한 줄로 들어가는지
                page.evaluate("""() => {
                  navigator.canShare = () => true;
                  navigator.share = (o) => { window.__shared = o; return Promise.resolve(); };
                }""")
            page.click('[data-act="room-card-open"]')
            rdy = False
            for _ in range(80):
                page.wait_for_timeout(150)
                if page.evaluate("() => !!document.querySelector('.modal .share-preview img')"):
                    rdy = True
                    break
            if not rdy:
                bad('%d 미리보기 시트가 안 열림' % w)
                continue
            page.wait_for_timeout(200)
            res = page.evaluate(LINE_ANALYZE, '.modal')
            blocks += res.get('blocks', 0)
            orph += ['%d 시트: %s [%s]' % (w, o['cls'], o['text']) for o in res['orphans']]
            mids += ['%d 시트: %s [%s → %s]' % (w, m['cls'], m['end'], m['next']) for m in res['mids']]
            clip = page.evaluate(CLIP_CHECK)
            if clip['sw'] > clip['cw'] + 1 or clip['over']:
                bad('%d×%d 미리보기 시트 넘침: %s' % (w, h, clip['over'][:3] or clip['sw']))
            page.screenshot(path=os.path.join(OUT, 'room-share-%d.png' % w))
            if w == 320:
                foots = page.evaluate("""() => Array.from(document.querySelectorAll('.modal .modal__foot .btn')).map(b => {
                  const r = b.getBoundingClientRect();
                  return {t: b.innerText.trim(), h: Math.round(r.height), w: Math.round(r.width), sw: b.scrollWidth, cw: b.clientWidth};
                })""")
                if len(foots) == 3 and [f['t'] for f in foots] == ['닫기', '공유', 'PNG 저장'] and all(f['h'] <= 54 and '\n' not in f['t'] and f['sw'] <= f['cw'] + 1 for f in foots):
                    ok('320 하단 버튼 3개(닫기 · 공유 · PNG 저장) 한 줄 유지 — 높이 %s' % [f['h'] for f in foots])
                else:
                    bad('320 하단 버튼 줄바꿈/넘침: %s' % foots)
            # 320에서도 저장·닫기 동작
            if w == 320:
                try:
                    with page.expect_download(timeout=12000) as dl:
                        page.click('[data-act="room-share-save"]')
                    if dl.value.suggested_filename == want_file:
                        ok('320 미리보기 시트: 「PNG 저장」 → %s' % want_file)
                    else:
                        bad('320 다운로드 파일 이름 이상: %s' % dl.value.suggested_filename)
                except Exception as e:
                    bad('320 PNG 저장 실패: %s' % str(e)[:100])
                page.click('.modal__head [data-act="modal-close"]')
                page.wait_for_timeout(280)
                back = page.evaluate("() => ({modal: !!document.querySelector('.modal'), tab: document.querySelector('.seg__btn.is-active') ? document.querySelector('.seg__btn.is-active').innerText.trim() : ''})")
                if (not back['modal']) and back['tab'] == '방 꾸미기':
                    ok('320 ✕ 닫기 → 방 꾸미기 화면 복귀')
                else:
                    bad('320 닫기 복귀 이상: %s' % back)
            else:
                page.keyboard.press('Escape')
                page.wait_for_timeout(260)
            if not orph and not mids:
                ok('%d×%d 고아 줄 0 · 단어 중간 줄바꿈 0 (방 꾸미기 화면 + 미리보기 시트 · 여러 줄 문단 %d곳 검사)' % (w, h, blocks))
            else:
                bad('%d×%d 줄바꿈 이상 — 고아 %s / 중간 %s' % (w, h, orph[:4], mids[:4]))
        if not any('넘침' in x for x in issues):
            ok('390×844 · 320×568 방 꾸미기 화면·미리보기 시트 넘침 0')

        # ── 7. dist 단일 파일 (assets 없이)
        print('· 5. dist 단일 파일 (assets 없이)')
        dhttp = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=os.path.join(ROOT, 'dist')))
        dbase = 'http://127.0.0.1:%d/' % dhttp.server_address[1]
        threading.Thread(target=dhttp.serve_forever, daemon=True).start()
        derr, dfail = [], []
        dpage = ctx.new_page()
        dpage.on('pageerror', lambda e: derr.append(str(e)))
        dpage.on('console', lambda m: derr.append(m.text) if (m.type == 'error' and 'HTTP response code' not in m.text) else None)
        dpage.on('requestfailed', lambda r: dfail.append(r.url))
        dpage.set_viewport_size({'width': 390, 'height': 844})
        dpage.goto(dbase + 'noah-daily.html', wait_until='networkidle')
        dpage.wait_for_timeout(500)
        dpage.evaluate(ROOM_SEED, {'room': SPRING_ROOM, 'eq': EQ})
        dpage.wait_for_timeout(520)
        d = dpage.evaluate("() => ({ver: ND.APP.version, entry: !!document.querySelector('[data-act=\"room-card-open\"]')})")
        dpage.click('[data-act="room-card-open"]')
        ready = False
        for _ in range(80):
            dpage.wait_for_timeout(150)
            if dpage.evaluate("() => !!document.querySelector('.modal .share-preview img')"):
                ready = True
                break
        if d['ver'] == '1.18.0' and d['entry'] and ready and not derr and not dfail:
            try:
                with dpage.expect_download(timeout=12000) as dl:
                    dpage.click('[data-act="room-share-save"]')
                pth = os.path.join(OUT, 'room-card-dist.png')
                dl.value.save_as(pth)
                im = Image.open(pth).convert('RGB')
                if dl.value.suggested_filename == want_file and im.size == (1080, 1440):
                    ok('dist 단일 파일: 버전 1.18.0 · 방 꾸미기 입구 → 미리보기 → 「PNG 저장」 %s(1080×1440) (assets 없이) · 오류 0' % want_file)
                else:
                    bad('dist PNG 이상: %s %s' % (dl.value.suggested_filename, im.size))
            except Exception as e:
                bad('dist PNG 저장 실패: %s' % str(e)[:100])
        else:
            bad('dist 이상: %s ready=%s err=%s fail=%s' % (d, ready, derr[:2], dfail[:2]))
        dpage.close()
        dhttp.shutdown()

        if not errs:
            ok('콘솔 오류 0')
        else:
            bad('콘솔 오류 %d: %s' % (len(errs), errs[:3]))
        if not perrs:
            ok('페이지 오류 0')
        else:
            bad('페이지 오류: %s' % perrs[:3])
        missing_req = [u for u in failed if 'favicon' not in u]
        if not missing_req:
            ok('실패한 요청 0')
        else:
            bad('실패한 요청: %s' % missing_req[:3])
        b.close()
    httpd.shutdown()


def main():
    static_checks()
    browser_checks()
    print('=' * 62)
    print('스크린샷·방 자랑 카드 PNG: %s' % OUT)
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗ ' + i)
        sys.exit(1)
    print('1.18.0 내 방 자랑 카드 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
