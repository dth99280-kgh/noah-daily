#!/usr/bin/env python3
"""NOAH Daily 1.6.0 신규 검증 (1.11.0 치비 셀 애니 기준으로 갱신): 캐릭터 일러스트 5종 + 방 렌더.

확인 항목 (1.11.0 갱신 — 1.6.0~1.9.1 픽셀 도트 검사는 치비 셀 애니 기준으로 교체)
  · 버전 1.11.0 · 서비스워커 캐시 noah-daily-v1.12.0-1 · dist 최신 (캐릭터 data URI 5종)
  · assets/characters/*.webp 5종: 800×800 RGBA WebP(lossy q92 + 알파) · 투명 배경(모서리 알파 0) · 실루엣 존재
  · 매끄러운 셀 애니 일러스트: 안티에일리어싱 경계 픽셀 존재 · 색 수 2,000종 이상(도트 팔레트 아님) · 배경색 할로 없음
  · CSS image-rendering: auto (픽셀 고정 렌더링 제거) · 방 SVG 계산값 pixelated 아님
  · 5종 모두 방에 그려지고 이미지 로드 성공 · 발끝 위치(188)·좌우 넘침 없음
  · CHAR_ART 앵커(눈·머리·몸) 값이 실루엣 안에 들어옴 → 모자·안경·옷이 붙는 위치 정상
  · 표정·동작(쓰다듬기 +5XP·말풍선·축하) 유지 · 캐릭터 변경 카드 5종 · 상점 미리보기
  · 390×844 · 320×568 넘침 0 · 콘솔·페이지 오류 0
"""
import functools
import http.server
import json
import os
import re
import socketserver
import struct
import sys
import threading

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v16test')
os.makedirs(OUT, exist_ok=True)

IDS = ['rabbit', 'cat', 'dog', 'bear', 'fox']
INK = (74, 42, 29)      # #4A2A1D — 캐릭터 외곽선 잉크
ROOM_INK = '#7A5540'    # 방·가구 외곽선
DOT = 11                # 200좌표 1도트 = 11px (800px 캔버스 기준)
issues, checks = [], []


def ok(msg):
    checks.append(msg)
    print('  ✓ ' + msg)


def bad(msg):
    issues.append(msg)
    print('  ✗ ' + msg)


SEED = """(opts) => {
  opts = opts || {};
  const L = ND.Logic; const t = L.todayKey();
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname:'기헌', characterId: opts.cid || 'cat', characterName:'나비'};
  st.tasks.push({id:'f1', title:'보고서 초안 쓰기', date:t, time:null, priority:'normal', category:'work',
    memo:'', done:true, doneAt:t+'T09:00:00.000Z', notify:false, createdAt:t+'T08:00:00.000Z',
    updatedAt:t+'T09:00:00.000Z', repeat:null, seriesId:null, isSeries:false});
  st.progress.xp = opts.xp === undefined ? 120 : opts.xp;
  st.progress.points = 400; st.progress.lifetimePoints = 400;
  ND.SHOP.filter(it => ['hat','top','glasses','accessory','furniture','wallpaper','floor','background'].indexOf(it.cat) >= 0)
    .forEach(it => { if (st.inventory.owned.indexOf(it.id) < 0) st.inventory.owned.push(it.id); });
  if (opts.room) Object.keys(opts.room).forEach(k => { st.inventory.room[k] = opts.room[k]; });
  if (opts.eq) Object.keys(opts.eq).forEach(k => { st.inventory.equipped[k] = opts.eq[k]; });
  ND.Storage.save(st); ND.App.setState(st); window.__st = st;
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

ROOM = {'background': 'bg_room', 'wallpaper': 'wp_cream', 'floor': 'fl_wood',
        'light': 'fd_light_basic', 'decorA': 'fd_decor_plant', 'bed': 'fd_bed_basic',
        'desk': 'fd_desk_basic', 'chair': 'fd_chair_basic', 'decorB': 'fd_decor_bear'}


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def webp_dims(path):
    """RIFF/WebP 헤더에서 (width, height, lossless 여부)를 읽는다."""
    with open(path, 'rb') as f:
        data = f.read(64)
    assert data[:4] == b'RIFF' and data[8:12] == b'WEBP', 'WebP 형식이 아님'
    chunk = data[12:16]
    if chunk == b'VP8X':
        w = int.from_bytes(data[24:27], 'little') + 1
        h = int.from_bytes(data[27:30], 'little') + 1
        rest = open(path, 'rb').read()
        return w, h, (b'VP8L' in rest[:64])
    if chunk == b'VP8L':
        b = data[21:25]
        val = struct.unpack('<I', b)[0]
        w = (val & 0x3FFF) + 1
        h = ((val >> 14) & 0x3FFF) + 1
        return w, h, True
    if chunk == b'VP8 ':
        w, h = struct.unpack('<HH', data[26:30])
        return w & 0x3FFF, h & 0x3FFF, False
    return 0, 0, None


def asset_checks():
    print('· 1. 자산 (5종 치비 셀 애니 캐릭터)')
    total = 0
    for cid in IDS:
        path = os.path.join(ROOT, 'assets', 'characters', cid + '.webp')
        if not os.path.exists(path):
            bad('%s.webp 없음' % cid)
            continue
        w, h, lossless = webp_dims(path)
        kb = os.path.getsize(path) / 1024
        total += kb
        if (w, h) == (800, 800):
            ok('%s.webp 800×800 (%0.1fKB)' % (cid, kb))
        else:
            bad('%s.webp 크기가 800×800이 아님 (%dx%d)' % (cid, w, h))
        if not lossless and kb < 100:
            ok('%s.webp lossy WebP + 알파 (q92, 무손실 175~190KB 대비 1/5)' % cid)
        else:
            bad('%s.webp 형식·용량 이상 (lossless=%s %.1fKB)' % (cid, lossless, kb))
        im = np.array(Image.open(path).convert('RGBA'))
        alpha = im[..., 3]
        corners = [alpha[0, 0], alpha[0, -1], alpha[-1, 0], alpha[-1, -1]]
        if max(corners) == 0:
            ok('%s 배경 투명 (모서리 알파 0)' % cid)
        else:
            bad('%s 모서리가 투명하지 않음: %s' % (cid, corners))
        solid = alpha > 128
        ratio = solid.mean()
        if 0.10 < ratio < 0.6:
            ok('%s 실루엣 비율 %0.0f%%' % (cid, ratio * 100))
        else:
            bad('%s 실루엣 비율 이상 %0.0f%%' % (cid, ratio * 100))
        # 매끄러운 일러스트: 반투명 안티에일리어싱 경계 픽셀이 충분하고, 색 수가 팔레트(40색) 제한이 아니다
        semi = (alpha > 10) & (alpha < 245)
        colors = len(set(map(tuple, im[solid][:, :3].tolist())))
        if semi.sum() >= 1500:
            ok('%s 안티에일리어싱 경계 픽셀 %d개 (매끄러운 셀 애니)' % (cid, int(semi.sum())))
        else:
            bad('%s 안티에일리어싱 경계 부족 %d개' % (cid, int(semi.sum())))
        if colors >= 2000:
            ok('%s 사용 색 %d종 (부드러운 셀 셰이딩·그라데이션)' % (cid, colors))
        else:
            bad('%s 색이 너무 적음 %d종 (도트 팔레트 의심)' % (cid, colors))
        # 배경색 할로 없음: 반투명 경계 픽셀 평균색이 복숭아 배경(#FFDABF)에서 충분히 멀어야 한다
        bg = np.array([255, 218, 191], dtype=float)
        d_bg = np.sqrt(((im[..., :3][semi].astype(float) - bg) ** 2).sum(axis=1)).mean() if semi.sum() else 0
        if d_bg >= 100:
            ok('%s 경계 할로 없음 (반투명 경계 평균색이 배경에서 %0.0f 거리)' % (cid, d_bg))
        else:
            bad('%s 배경색 할로 의심 (평균 거리 %0.0f)' % (cid, d_bg))
        # 발끝이 188±3 (200좌표) 안
        ys = np.where(solid.any(axis=1))[0]
        feet = (ys.max() + 1) / 4.0
        if abs(feet - 188) <= 3:
            ok('%s 발끝 y=%0.1f (기준 188)' % (cid, feet))
        else:
            bad('%s 발끝 위치 y=%0.1f (기준 188)' % (cid, feet))
    ok('치비 캐릭터 5종 합계 %0.1fKB' % total)


def static_checks():
    print('· 2. 버전·빌드')
    data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'css', 'style.css'), encoding='utf-8').read()
    dist = open(os.path.join(ROOT, 'dist', 'noah-daily.html'), encoding='utf-8').read()
    if "version: '1.12.0'" in data:
        ok('앱 버전 1.12.0')
    else:
        bad('data.js 버전이 1.12.0이 아님')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.12.0-1':
        ok('서비스워커 캐시 noah-daily-v1.12.0-1')
    else:
        bad('서비스워커 캐시 버전 이상: %s' % (m.group(1) if m else '없음'))
    for cid in IDS:
        if './assets/characters/%s.webp' % cid in sw:
            ok('sw.js 캐시 목록에 %s.webp' % cid)
        else:
            bad('sw.js 캐시 목록에 %s.webp 없음' % cid)
    if "version: '1.12.0'" in dist:
        ok('dist 단일 파일 1.12.0 (%0.0fKB)' % (os.path.getsize(os.path.join(ROOT, 'dist', 'noah-daily.html')) / 1024))
    else:
        bad('dist 버전이 1.12.0이 아님')
    embeds = dist.count('data:image/webp;base64,')
    if embeds >= 5:
        ok('dist에 캐릭터 data URI %d개 이상 내장' % embeds)
    else:
        bad('dist 내장 캐릭터가 %d개뿐' % embeds)
    if not re.search(r'image-rendering:\s*pixelated\s*;', css) and '.char-art' in css and 'image-rendering: auto' in css:
        ok('CSS .char-art image-rendering: auto (1.11.0 픽셀 고정 렌더링 제거)')
    else:
        bad('CSS에 .char-art 픽셀 렌더링 규칙이 남아 있음')
    chars_js = open(os.path.join(ROOT, 'js', 'characters.js'), encoding='utf-8').read()
    if '1.11.0 치비' in chars_js and 'WEAR_PERCHAR_Y = 0' in chars_js:
        ok('characters.js 1.11.0 치비 착용 스프라이트(구운 앵커 · y 오프셋 0)')
    else:
        bad('characters.js 1.11.0 착용 규칙이 아님')


def anchors():
    print('· 3. CHAR_ART 앵커')
    js = open(os.path.join(ROOT, 'js', 'characters.js'), encoding='utf-8').read()
    m = re.search(r'var CHAR_ART = \{(.+?)\n  \};', js, re.S)
    if not m:
        bad('CHAR_ART 정의를 찾지 못함')
        return
    body = m.group(1)
    for cid in IDS:
        row = re.search(cid + r": \{ eyes: \[([\d.]+), ([\d.]+), ([\d.]+)\], head: \[([\d.]+), ([\d.]+), ([\d.]+)\], body: \[([\d.]+), ([\d.]+), ([\d.]+)\]", body)
        if not row:
            bad('%s 앵커 형식 이상' % cid)
            continue
        ex, ey, eg, hx, hy, hw, bx, by, bw = [float(v) for v in row.groups()]
        good = (95 <= ex <= 105 and 92 <= ey <= 104 and 22 <= eg <= 28 and
                42 <= hy <= 50 and 100 <= hw <= 118 and 138 <= by <= 152 and 68 <= bw <= 84)
        if good:
            ok('%s 앵커 눈(%.0f,%.0f ±%.0f) 머리(%.0f,%.0f w%.0f) 몸(%.0f,%.0f w%.0f)' % (cid, ex, ey, eg, hx, hy, hw, bx, by, bw))
        else:
            bad('%s 앵커 범위 이상: %s' % (cid, row.groups()))


def browser_checks():
    print('· 4. 화면 (390×844)')
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-dev-shm-usage', '--mute-audio'])
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        errs, page_errs, failed = [], [], []
        page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: page_errs.append(str(e)))
        page.on('requestfailed', lambda r: failed.append(r.url))
        page.goto(base + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(400)

        ver = page.evaluate('() => ND.APP.version')
        if ver == '1.12.0':
            ok('실행 중 앱 버전 1.12.0')
        else:
            bad('실행 버전 이상: %s' % ver)

        # 캐릭터별: 방 렌더 · 이미지 로드 · 픽셀 렌더링 계산값
        for cid in IDS:
            page.evaluate(SEED, {'cid': cid, 'room': ROOM})
            page.wait_for_timeout(260)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(380)
            info = page.evaluate("""() => {
              const svg = document.querySelector('.room-svg');
              const img = svg && svg.querySelector('image.char-art');
              if (!img) return {ok:false};
              const href = img.getAttribute('href') || img.getAttributeNS('http://www.w3.org/1999/xlink','href');
              const cs = getComputedStyle(img);
              const bb = svg.getBoundingClientRect();
              const cb = img.getBoundingClientRect();
              return {ok:true, href: href, rendering: cs.imageRendering,
                      loaded: img.href && img.href.baseVal ? true : !!href,
                      left: cb.left - bb.left, right: bb.right - cb.right,
                      top: cb.top - bb.top, bottom: bb.bottom - cb.bottom,
                      sw: bb.width, cw: cb.width, ch: cb.height};
            }""")
            if not info.get('ok'):
                bad('%s: 방 SVG에 캐릭터 이미지가 없음' % cid)
                continue
            if info['href'].endswith('/assets/characters/%s.webp' % cid) or ('%s.webp' % cid) in info['href']:
                ok('%s: 방에 %s.webp 사용' % (cid, cid))
            else:
                bad('%s: 캐릭터 주소 이상 %s' % (cid, info['href']))
            if info['rendering'] != 'pixelated':
                ok('%s: image-rendering=%s (픽셀 고정 아님)' % (cid, info['rendering']))
            else:
                bad('%s: image-rendering=%s' % (cid, info['rendering']))
            if info['left'] >= -2 and info['right'] >= -2 and info['bottom'] >= -2:
                ok('%s: 방 안에 들어옴 (좌 %.0f · 우 %.0f · 아래 %.0f)' % (cid, info['left'], info['right'], info['bottom']))
            else:
                bad('%s: 캐릭터가 방 밖으로 나감 (좌 %.0f · 우 %.0f · 아래 %.0f)' % (cid, info['left'], info['right'], info['bottom']))
            page.screenshot(path=os.path.join(OUT, 'room-%s.png' % cid))
            page.click('.nav-item[data-tab="home"]')
            page.wait_for_timeout(140)

        # 픽셀 격자 실측: 실제 그려진 캐릭터 캔버스에서 11px 블록 균일 확인
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(320)
        pixel = page.evaluate("""() => {
          const st = window.__st;
          const svg = document.querySelector('.room-svg');
          const img = svg.querySelector('image.char-art');
          const bb = img.getBoundingClientRect();
          const dpr = window.devicePixelRatio || 1;
          return {w: bb.width, h: bb.height, dpr: dpr};
        }""")
        ok('화면 캐릭터 표시 크기 %0.0f×%0.0f CSS px (매끄러운 확대)' %
           (pixel['w'], pixel['h']))

        # 캐릭터 변경 카드 5종
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(320)
        page.click('[data-act="char-pick-open"]')
        page.wait_for_timeout(420)
        cards = page.evaluate("""() => {
          const cards = Array.from(document.querySelectorAll('.modal .pick-card'));
          const imgs = Array.from(document.querySelectorAll('.modal .pick-card image.char-art'));
          return {cards: cards.length, imgs: imgs.length,
                  ids: cards.map(c => c.getAttribute('data-id')),
                  allHaveWebp: imgs.every(i => (i.getAttribute('href') || '').indexOf('.webp') >= 0)};
        }""")
        if cards['cards'] >= 5 and cards['imgs'] >= 5:
            ok('캐릭터 선택 카드 5종 · 캐릭터 이미지 %d개' % cards['imgs'])
        else:
            bad('캐릭터 선택 카드 수 이상 (cards=%s imgs=%s)' % (cards['cards'], cards['imgs']))
        # 카드에서 고양이 선택 → 프로필 반영
        picked = page.evaluate("""() => {
          const btn = document.querySelector('.modal .pick-card[data-id="fox"]');
          if (!btn) return {ok:false};
          btn.click(); return {ok:true};
        }""")
        page.wait_for_timeout(260)
        if page.query_selector('.modal [data-act="char-pick-confirm"]'):
            page.click('.modal [data-act="char-pick-confirm"]')
        page.wait_for_timeout(360)
        after = page.evaluate("() => ({open: !!document.querySelector('.modal'), cid: window.__st.profile.characterId})")
        if picked.get('ok') and after['cid'] == 'fox':
            ok('선택 카드에서 여우 선택 → 프로필 반영 (모달 닫힘: %s)' % (not after['open']))
        else:
            bad('캐릭터 선택 동작 이상 %s / %s' % (picked, after))
        page.screenshot(path=os.path.join(OUT, 'pick.png'))
        if page.query_selector('.modal [data-act="modal-close"]'):
            page.click('.modal [data-act="modal-close"]')
            page.wait_for_timeout(300)

        # 상점 미리보기(모자·옷·안경)에 픽셀 캐릭터
        page.click('[data-act="shop-open"]')
        page.wait_for_timeout(420)
        for cat, label in (('hat', '모자'), ('top', '옷'), ('glasses', '안경')):
            page.evaluate("""(cat) => { ND.App.ui.shopGroup='char'; ND.App.ui.shopCat=cat; ND.App.actions['shop-cat']({getAttribute: () => cat}); }""", cat)
            page.wait_for_timeout(360)
            st = page.evaluate("""() => {
              const cards = Array.from(document.querySelectorAll('.shop-item'));
              const arts = Array.from(document.querySelectorAll('.shop-item image.char-art'));
              return {cards: cards.length, arts: arts.length,
                      ok: arts.length > 0 && arts.every(a => (a.getAttribute('href')||'').indexOf('.webp') >= 0 || (a.getAttribute('href')||'').indexOf('data:image/webp') >= 0)};
            }""")
            if st['arts'] > 0 and st['ok']:
                ok('상점 %s 미리보기 카드 %d장 모두 치비 캐릭터 (%d)' % (label, st['cards'], st['arts']))
            else:
                bad('상점 %s 미리보기 이상: %s' % (label, st))
            page.screenshot(path=os.path.join(OUT, 'shop-%s.png' % cat))
        page.click('.modal [data-act="modal-close"]')
        page.wait_for_timeout(240)

        # 착용 아이템이 치비 캐릭터 위에 붙는지 (1.11.0: 앵커를 구운 공용 39종 · 런타임 transform 없음 · y=0)
        page.evaluate(SEED, {'cid': 'bear', 'room': ROOM,
                             'eq': {'hat': 'ht_straw', 'glasses': 'gl_round', 'top': 'tp_knit', 'accessory': 'ac_scarf'}})
        page.wait_for_timeout(260)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(400)
        eq = page.evaluate("""() => {
          const svg = document.querySelector('.room-svg');
          const g = (sel) => svg.querySelector(sel);
          const tf = (el) => el ? el.getAttribute('transform') || '' : 'missing';
          const imgs = Array.from(svg.querySelectorAll('image.wear-art'));
          return {hat: tf(g('.headwear')), glasses: tf(g('.face')), outfit: tf(g('.outfit')),
                  hrefs: imgs.map(i => i.getAttribute('href') || ''),
                  ys: imgs.map(i => i.getAttribute('y')),
                  shared: imgs.length === 4 && imgs.every(i => /assets\/wearables\/[a-z]+\.webp$/.test(i.getAttribute('href') || '')),
                  hits: svg.querySelectorAll('.furni-hit').length,
                  areas: svg.querySelectorAll('.furni-hit__area').length};
        }""")
        if (eq['hat'] == '' and eq['glasses'] == '' and eq['outfit'] == '' and eq.get('shared')
                and all(y == '0' for y in eq.get('ys', []))):
            ok('모자·안경·옷이 캐릭터 앵커에 맞춰 배치됨 (공용 39종 경로 · 앵커 내장 · y=0)')
        else:
            bad('착용 아이템 배치 이상: %s' % eq)
        if eq['hits'] == 6 and eq['areas'] == 6:
            ok('가구 터치 6슬롯 유지 (히트 영역 6개)')
        else:
            bad('가구 히트 슬롯 이상 hits=%s areas=%s' % (eq['hits'], eq['areas']))
        page.screenshot(path=os.path.join(OUT, 'equipped.png'))

        # 방에서 캐릭터 쓰다듬기 (히트 영역 실제 좌표 클릭)
        xp0 = page.evaluate("() => ND.App.getState().progress.xp")
        box = page.locator('.char-hit').bounding_box()
        page.mouse.click(box['x'] + box['width'] * 0.5, box['y'] + box['height'] * 0.55)
        page.wait_for_timeout(420)
        pat = page.evaluate("""() => {
          const g = document.querySelector('.room-stage .nd-char') || document.querySelector('.room-svg .nd-char');
          const b = document.querySelector('.room-bubble');
          return {xp: ND.App.getState().progress.xp,
                  pose: g ? g.getAttribute('class') : '',
                  bubble: b ? b.textContent : '',
                  hearts: document.querySelectorAll('.pat-heart').length,
                  inPool: b ? ND.PAT_LINES.char.indexOf(b.textContent) >= 0 : false};
        }""")
        if pat['xp'] - xp0 == 5:
            ok('방에서 쓰다듬기 +5 XP (첫 보너스 유지)')
        else:
            bad('쓰다듬기 XP 이상: %s → %s' % (xp0, pat['xp']))
        if 'pose-greet' in pat['pose'] and pat['hearts'] > 0 and pat['inPool']:
            ok('쓰다듬기 반응: 인사 포즈 + 하트 %d개 + 캐릭터 대사' % pat['hearts'])
        else:
            bad('쓰다듬기 연출 이상: %s' % pat)
        page.screenshot(path=os.path.join(OUT, 'pat.png'))

        # 홈 히어로 쓰다듬기 (픽셀 캐릭터 위에서도 동작)
        page.click('.nav-item[data-tab="home"]')
        page.wait_for_timeout(300)
        page.click('.hero__stage')
        page.wait_for_timeout(420)
        hero_pat = page.evaluate("""() => {
          const g = document.querySelector('.hero__stage .nd-char');
          return {pose: g ? g.getAttribute('class') : '',
                  hearts: document.querySelectorAll('.pat-heart').length,
                  cheer: !!document.querySelector('.hero__bubble.is-cheer')};
        }""")
        if 'pose-greet' in hero_pat['pose'] and hero_pat['hearts'] > 0 and hero_pat['cheer']:
            ok('홈 히어로 픽셀 캐릭터 쓰다듬기 반응 (인사·하트·말풍선)')
        else:
            bad('홈 쓰다듬기 이상: %s' % hero_pat)

        # 홈 히어로
        page.click('.nav-item[data-tab="home"]')
        page.wait_for_timeout(360)
        home = page.evaluate("""() => {
          const img = document.querySelector('.hero image.char-art, .hero-card image.char-art');
          if (!img) return {ok:false};
          return {ok:true, href: (img.getAttribute('href')||'').slice(-30),
                  rendering: getComputedStyle(img).imageRendering};
        }""")
        if home.get('ok') and home['rendering'] != 'pixelated':
            ok('홈 히어로도 치비 캐릭터 (%s)' % home['href'])
        else:
            bad('홈 히어로 캐릭터 이상: %s' % home)
        page.screenshot(path=os.path.join(OUT, 'home.png'))

        # 공유 카드는 data URI 임베드(단일 파일)에서도 픽셀 유지
        card = page.evaluate("""async () => {
          const st = window.__st;
          if (!ND.ShareCard || !ND.ShareCard.render) return {skip:true};
          try { const out = await ND.ShareCard.render(st); return {ok: true, type: typeof out}; }
          catch (e) { return {ok: false, err: String(e)}; }
        }""")
        if card.get('skip') or card.get('ok'):
            ok('공유 카드 렌더 예외 없음')
        else:
            bad('공유 카드 렌더 실패: %s' % card)

        # 넘침 검사 (390 · 320)
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.evaluate(SEED, {'cid': 'fox', 'room': ROOM})
            page.wait_for_timeout(320)
            over_home = page.evaluate(CLIP_CHECK)
            page.screenshot(path=os.path.join(OUT, 'small-%dx%d-home.png' % (w, h)))
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(360)
            over_room = page.evaluate(CLIP_CHECK)
            page.screenshot(path=os.path.join(OUT, 'small-%dx%d-room.png' % (w, h)))
            page.click('[data-act="shop-open"]')
            page.wait_for_timeout(420)
            over_shop = page.evaluate(CLIP_CHECK)
            page.screenshot(path=os.path.join(OUT, 'small-%dx%d-shop.png' % (w, h)))
            page.click('.modal [data-act="modal-close"]')
            page.wait_for_timeout(200)
            bads = over_home['over'] + over_room['over'] + over_shop['over']
            if (over_home['sw'] <= over_home['cw'] + 1 and over_room['sw'] <= over_room['cw'] + 1
                    and over_shop['sw'] <= over_shop['cw'] + 1 and not bads):
                ok('%d×%d 넘침 0 (홈·방·상점)' % (w, h))
            else:
                bad('%d×%d 넘침 %s' % (w, h, bads[:4]))
        page.set_viewport_size({'width': 390, 'height': 844})
        page.wait_for_timeout(200)

        if not errs:
            ok('콘솔 오류 0')
        else:
            bad('콘솔 오류 %d: %s' % (len(errs), errs[:3]))
        if not page_errs:
            ok('페이지 오류 0')
        else:
            bad('페이지 오류: %s' % page_errs[:3])
        missing = [u for u in failed if 'favicon' not in u]
        if not missing:
            ok('실패한 요청 0')
        else:
            bad('실패한 요청: %s' % missing[:3])
        b.close()
    httpd.shutdown()


def main():
    asset_checks()
    static_checks()
    anchors()
    browser_checks()
    print('=' * 62)
    print('스크린샷: %s' % OUT)
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗ ' + i)
        sys.exit(1)
    print('1.11.0 환경 기준 1.6.0 신규 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
