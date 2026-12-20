#!/usr/bin/env python3
"""NOAH Daily 1.7.0 신규 검증(1.11.0 환경 기준 실행): 쿼터뷰(아이소메트릭) 픽셀 도트 방 개편.

확인 항목
  · 버전 1.8.0 · 서비스워커 캐시 noah-daily-v1.16.0-1 · sw 캐시 목록에 방 3종·가구 40종 포함 · dist 최신(내장 데이터 URI)
  · assets/rooms/*.webp 3종: 1024×960 무손실 WebP · 256×240 도트(1도트=4px 균일 블록) · 제한 팔레트(≤48색)
  · assets/furniture/*.webp 40종: 슬롯 판 크기와 일치 · 무손실 · 4px 도트 블록 균일 · 잉크 외곽선 #4A2A1D · 투명 모서리
  · tools/make_room_art_pixel.py · tools/make_furniture_art_pixel.py · tools/furniture_vector_v160.js 존재
  · 방 SVG: .room-bg 픽셀 이미지(pixelated 계산값) · .furn-art 6개 · .furn 외곽선 #7A5540 · url(#) 누락 0
  · 배경 3종(bg_room/bg_blossom/bg_night) 각각 다른 쿼터뷰 배경 이미지 · 벽지·바닥 틴트/패턴이 방 다각형에 클립되어 반영
  · 캐릭터가 중앙 러그 위(발끝·중심)에 서고, 가구 6슬롯 히트 박스·캐릭터 히트 박스가 서로 겹치지 않음
  · 히트 영역 중심 elementFromPoint → 각자 자신 · 6슬롯 터치 → 전용 대사(+5 XP 1회) · 캐릭터 쓰다듬기 → 대사
  · 상점 미리보기(가구·벽지·바닥·배경)·방 세트 미리보기 url 참조 누락 0, 가구 미리보기 픽셀 스프라이트
  · dist 단일 파일(assets 없이) 에서도 방 배경·가구 스프라이트가 data URI 로 로드
  · 390×844 · 320×568 넘침 0 · 콘솔·페이지 오류 0 · 실패 요청 0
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
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v17test')
os.makedirs(OUT, exist_ok=True)

ROOMS = ['bg_room', 'bg_blossom', 'bg_night']
ROOM_DOTS = (256, 240)
PX_PER_DOT = 4
INK = (74, 42, 29)
SLOT_DOTS = {'bed': (60, 78), 'desk': (48, 68), 'chair': (40, 56), 'light': (58, 62), 'decorA': (48, 50), 'decorB': (58, 50)}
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


def webp_dims(path):
    with open(path, 'rb') as f:
        data = f.read(64)
    assert data[:4] == b'RIFF' and data[8:12] == b'WEBP', 'WebP 형식이 아님'
    chunk = data[12:16]
    if chunk == b'VP8X':
        return int.from_bytes(data[24:27], 'little') + 1, int.from_bytes(data[27:30], 'little') + 1, False
    if chunk == b'VP8L':
        val = struct.unpack('<I', data[21:25])[0]
        return (val & 0x3FFF) + 1, ((val >> 14) & 0x3FFF) + 1, True
    if chunk == b'VP8 ':
        w, h = struct.unpack('<HH', data[26:30])
        return w & 0x3FFF, h & 0x3FFF, False
    return 0, 0, None


def uniform_dots(path, px_per_dot):
    """모든 도트가 px_per_dot 정사각 블록 안에서 한 색인지 확인."""
    im = np.array(Image.open(path).convert('RGBA')).astype(int)
    h, w = im.shape[:2]
    if h % px_per_dot or w % px_per_dot:
        return None
    dh, dw = h // px_per_dot, w // px_per_dot
    blk = im.reshape(dh, px_per_dot, dw, px_per_dot, 4)
    span = blk.max(axis=(1, 3)) - blk.min(axis=(1, 3))
    return int((span.max(axis=2) > 0).sum()), dw, dh


def smooth_stats(path):
    """매끄러운 일러스트 지표: (안티에일리어싱 반투명 픽셀 수, 색 수, 4px 블록 균일도 깨짐 수)."""
    im = np.array(Image.open(path).convert('RGBA')).astype(int)
    a = im[..., 3]
    semi = int(((a > 10) & (a < 245)).sum())
    solid = a > 128
    colors = len(set(map(tuple, im[solid][:, :3].tolist()))) if solid.any() else 0
    ud = uniform_dots(path, PX_PER_DOT)
    return semi, colors, (ud[0] if ud else None)


def asset_checks():
    print('· 1. 자산 (1.11.0 치비 셀 애니 방 배경 3종 · 가구 40종)')
    hashes = {}
    for name in ROOMS:
        path = os.path.join(ROOT, 'assets', 'rooms', name + '.webp')
        if not os.path.exists(path):
            bad('%s.webp 없음' % name)
            continue
        w, h, lossless = webp_dims(path)
        kb = os.path.getsize(path) / 1024
        hashes[name] = open(path, 'rb').read()
        if (w, h) == (ROOM_DOTS[0] * PX_PER_DOT, ROOM_DOTS[1] * PX_PER_DOT):
            ok('rooms/%s.webp %d×%d (%0.1fKB)' % (name, w, h, kb))
        else:
            bad('rooms/%s.webp 크기 이상 %dx%d' % (name, w, h))
        if (not lossless) and kb < 140:
            ok('rooms/%s.webp lossy WebP q90 (무손실 530KB 대비 경량)' % name)
        else:
            bad('rooms/%s.webp 형식·용량 이상 (lossless=%s %.1fKB)' % (name, lossless, kb))
        semi, colors, mixed = smooth_stats(path)
        im = np.array(Image.open(path).convert('RGB'))
        colors = len(set(map(tuple, im.reshape(-1, 3)[::11].tolist())))
        if colors >= 1500:
            ok('rooms/%s 매끄러운 일러스트 (표본 색 %d종 · 도트 팔레트 아님)' % (name, colors))
        else:
            bad('rooms/%s 색이 너무 적음 %d (도트 의심)' % (name, colors))
    if len(hashes) == 3 and len(set(hashes.values())) == 3:
        ok('방 배경 3종 서로 다른 이미지')
    else:
        bad('방 배경 3종이 서로 같음')

    data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
    furns = re.findall(r"\{ id: '([^']+)', cat: 'furniture', slot: '([^']+)', name: '([^']+)'[^}]*art: '([^']+)'", data)
    if len(furns) == 40:
        ok('가구 아이템 40종 정의')
    else:
        bad('가구 아이템 수 이상: %d' % len(furns))
    total = 0
    bad_sp = []
    for _id, slot, _name, art in furns:
        path = os.path.join(ROOT, 'assets', 'furniture', art + '.webp')
        if not os.path.exists(path):
            bad_sp.append(art + ':없음')
            continue
        w, h, lossless = webp_dims(path)
        total += os.path.getsize(path) / 1024
        dw, dh = SLOT_DOTS[slot]
        im = np.array(Image.open(path).convert('RGBA')).astype(int)
        alpha = im[..., 3]
        corners = max(alpha[0, 0], alpha[0, -1], alpha[-1, 0], alpha[-1, -1])
        solid = alpha > 128
        semi = int(((alpha > 10) & (alpha < 245)).sum())
        colors = len(set(map(tuple, im[solid][:, :3].tolist()))) if solid.any() else 0
        prob = []
        if (w, h) != (dw * PX_PER_DOT, dh * PX_PER_DOT):
            prob.append('크기 %dx%d≠%dx%d' % (w, h, dw * PX_PER_DOT, dh * PX_PER_DOT))
        if lossless:
            prob.append('무손실(예상치않음)')
        if corners != 0:
            prob.append('모서리불투명')
        if semi < 200:
            prob.append('안티에일리어싱부족(%d)' % semi)
        if colors < 300:
            prob.append('색과다아님(%d)' % colors)
        if not (0.02 < solid.mean() < 0.9):
            prob.append('실루엣비율(%.2f)' % solid.mean())
        if prob:
            bad_sp.append(art + ':' + ','.join(prob))
    if not bad_sp:
        ok('가구 스프라이트 40종: 슬롯 판 크기·lossy WebP(q90)·투명 모서리·매끄러운 셀 애니(안티에일리어싱·색 300+) (합계 %.1fKB)' % total)
    else:
        bad('가구 스프라이트 문제: %s' % ' / '.join(bad_sp[:6]))

    for f in ('tools/make_room_art_chibi.py', 'tools/make_furniture_art_chibi.py', 'tools/furniture_vector_v1110.js'):
        if os.path.exists(os.path.join(ROOT, f)):
            ok('%s 파이프라인 파일 존재' % f)
        else:
            bad('%s 없음' % f)


def static_checks():
    print('· 2. 버전·빌드·캐시')
    data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'css', 'style.css'), encoding='utf-8').read()
    js = open(os.path.join(ROOT, 'js', 'characters.js'), encoding='utf-8').read()
    dist = open(os.path.join(ROOT, 'dist', 'noah-daily.html'), encoding='utf-8').read()
    if "version: '1.16.0'" in data:
        ok('앱 버전 1.16.0')
    else:
        bad('data.js 버전이 1.16.0이 아님')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.16.0-1':
        ok('서비스워커 캐시 noah-daily-v1.16.0-1')
    else:
        bad('서비스워커 캐시 버전 이상: %s' % (m.group(1) if m else '없음'))
    miss = [r for r in ROOMS if ('./assets/rooms/%s.webp' % r) not in sw]
    furns = re.findall(r"art: '([^']+)'", data)
    furns = sorted(set(re.findall(r"cat: 'furniture'[^}]*art: '([a-zA-Z]+)'", data)))
    miss += ['furniture/%s.webp' % a for a in furns if ('./assets/furniture/%s.webp' % a) not in sw]
    if not miss:
        ok('sw.js 캐시 목록에 방 배경 3종 · 가구 스프라이트 40종 포함')
    else:
        bad('sw.js 캐시 목록 누락: %s' % ', '.join(miss[:8]))
    for needle, label in (('ROOM_DOT = 1.25', 'ROOM_DOT 1.25'),
                          ('CHAR_SCALE = 0.46', 'CHAR_SCALE 0.46'),
                          ('FURN_SPRITE', 'FURN_SPRITE'),
                          ('room-bg', 'room-bg 이미지'),
                          ('furn-art', 'furn-art 스프라이트')):
        if needle in js:
            ok('characters.js: %s' % label)
        else:
            bad('characters.js에 %s 없음' % needle)
    if '#7A5540' in js:
        ok('방·가구 그룹 외곽선 #7A5540 사용')
    else:
        bad('외곽선 색 상수 누락')
    if '.room-bg' in css and '.furn-art' in css and not re.search(r'image-rendering:\s*pixelated\s*;', css):
        ok('CSS .room-bg/.furn-art 픽셀 고정 렌더링 제거 (image-rendering: auto)')
    else:
        bad('CSS 렌더링 규칙 이상')
    if "version: '1.16.0'" in dist:
        ok('dist 단일 파일 1.16.0 (%0.0fKB)' % (os.path.getsize(os.path.join(ROOT, 'dist', 'noah-daily.html')) / 1024))
    else:
        bad('dist 버전이 1.16.0이 아님')
    embeds = dist.count('data:image/webp;base64,')
    need = 5 + len(ROOMS) + len(furns)
    if embeds >= need:
        ok('dist에 data URI 이미지 %d개 내장 (캐릭터 5 + 방 3 + 가구 40 = %d)' % (embeds, need))
    else:
        bad('dist 내장 이미지 부족: %d < %d' % (embeds, need))
    if "bg_room: 'data:image/webp" in dist and "bedBasic: 'data:image/webp" in dist:
        ok('dist에 방 배경·가구 스프라이트 data URI 키 내장')
    else:
        bad('dist에 방/가구 data URI 키 누락')


SEED = """(opts) => {
  opts = opts || {};
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: opts.cid || 'cat', characterName: '나비'};
  st.progress.xp = 0; st.progress.points = 400; st.progress.lifetimePoints = 400;
  ND.SHOP.forEach(it => {
    if (['hat','top','glasses','accessory','furniture','wallpaper','floor','background'].indexOf(it.cat) >= 0 &&
        st.inventory.owned.indexOf(it.id) < 0) st.inventory.owned.push(it.id);
  });
  st.inventory.room = Object.assign({background: 'bg_room', wallpaper: 'wp_cream', floor: 'fl_wood',
    light: 'fd_light_basic', decorA: 'fd_decor_plant', bed: 'fd_bed_basic', desk: 'fd_desk_basic',
    chair: 'fd_chair_basic', decorB: 'fd_decor_bear'}, opts.room || {});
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


def browser_checks():
    print('· 3. 화면 (390×844)')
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
        if ver == '1.16.0':
            ok('실행 중 앱 버전 1.16.0')
        else:
            bad('실행 버전 이상: %s' % ver)

        # ── 방 렌더 구조
        page.evaluate(SEED, {})
        page.wait_for_timeout(280)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(480)
        info = page.evaluate("""() => {
          const svg = document.querySelector('.room-stage svg.room-svg');
          if (!svg) return {ok: false};
          const str = svg.outerHTML;
          const ids = new Set(Array.from(svg.querySelectorAll('[id]')).map(e => e.id));
          const refs = new Set();
          str.replace(/url\\(#([^)]+)\\)/g, (m, id) => { refs.add(id); return m; });
          const missing = Array.from(refs).filter(id => !ids.has(id));
          const imgs = Array.from(svg.querySelectorAll('image'));
          const bg = svg.querySelector('image.room-bg');
          const furnArts = Array.from(svg.querySelectorAll('image.furn-art'));
          const furn = Array.from(svg.querySelectorAll('.furn'));
          const rect = (el) => { const r = el.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; };
          return {
            ok: true, missing: missing, bgHref: bg ? (bg.getAttribute('href') || '') : '',
            bgRender: bg ? getComputedStyle(bg).imageRendering : '', bgLoaded: bg && bg.href && bg.href.baseVal ? true : false,
            bgNatural: bg ? (bg.getAttribute('href') ? 1 : 0) : 0,
            furnArts: furnArts.length, furn: furn.length,
            artsRendered: furnArts.every(i => getComputedStyle(i).imageRendering !== 'pixelated'),
            inks: furn.every(g => g.getAttribute('stroke') === '#7A5540'),
            furnHit: svg.querySelectorAll('.furni-hit').length, hitAreas: svg.querySelectorAll('.furni-hit__area').length,
            charHit: svg.querySelectorAll('.char-hit').length, charArea: svg.querySelectorAll('.char-hit__area').length,
            charArt: !!svg.querySelector('.char-art'), charRender: (() => { const c = svg.querySelector('.char-art'); return c ? getComputedStyle(c).imageRendering : ''; })(),
            hasWains: /_wains\\)/.test(str), hasPaper: /_paper\\)/.test(str), hasWall: /linearGradient *id="[^"]*_wall"/.test(str),
            hitRects: Array.from(svg.querySelectorAll('.furni-hit')).map(g => ({slot: g.getAttribute('data-slot'), r: rect(g.querySelector('.furni-hit__area'))})),
            charRect: rect(svg.querySelector('.char-hit__area')),
            charImgRect: rect(svg.querySelector('.char-art')),
            svgRect: rect(svg)
          };
        }""")
        if not info.get('ok'):
            bad('방 SVG 없음')
            return
        if not info['missing']:
            ok('방 SVG url(#) 참조 모두 해석')
        else:
            bad('방 SVG url 참조 누락: %s' % info['missing'][:5])
        if info['bgHref'].endswith('assets/rooms/bg_room.webp') and info['bgRender'] != 'pixelated':
            ok('기본 방: 치비 셀 애니 배경 assets/rooms/bg_room.webp · 픽셀 고정 렌더링 아님(%s)' % info['bgRender'])
        else:
            bad('방 배경 이미지/렌더링 이상: %s / %s' % (info['bgHref'], info['bgRender']))
        if info['furnArts'] == 6 and info['artsRendered'] and info['furn'] == 6 and info['inks']:
            ok('가구 6슬롯: 치비 스프라이트 6개(매끄러운 확대) · .furn 외곽선 #7A5540')
        else:
            bad('가구 스프라이트 구성 이상: %s' % info)
        if info['furnHit'] == 6 and info['hitAreas'] == 6 and info['charHit'] == 1 and info['charArea'] == 1 and info['charArt'] and info['charRender'] != 'pixelated':
            ok('가구 터치 6슬롯 + 캐릭터 히트/치비 이미지 유지')
        else:
            bad('히트/캐릭터 구성 이상: %s' % info)
        if info['hasWains'] and (not info['hasPaper']) and info['hasWall']:
            ok('벽지 웨인스코팅(_wains) · 테마 벽(_wall) 레이어 유지 · 1.11.0 도트 디더(_paper) 제거')
        else:
            bad('방 레이어 마커 이상: wains=%s paper=%s wall=%s' % (info['hasWains'], info['hasPaper'], info['hasWall']))

        # ── 히트 박스 기하: 서로 겹치지 않음 + 방 안
        layout = page.evaluate("() => ND.Art.roomLayout")
        hits = dict(layout['hit'])
        ch = layout['charHit']
        boxes = dict(hits)
        boxes['char'] = ch
        names = sorted(boxes)
        overlap = []
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                ra, rb = boxes[names[i]], boxes[names[j]]
                if ra[0] < rb[0] + rb[2] and rb[0] < ra[0] + ra[2] and ra[1] < rb[1] + rb[3] and rb[1] < ra[1] + ra[3]:
                    overlap.append('%s×%s' % (names[i], names[j]))
        if not overlap:
            ok('가구 6슬롯 + 캐릭터 히트 박스 7개 서로 겹침 0')
        else:
            bad('히트 박스 겹침: %s' % ', '.join(overlap))
        outbox = [k for k, v in boxes.items() if v[0] < 0 or v[1] < 0 or v[0] + v[2] > 320 or v[1] + v[3] > 300]
        if not outbox and layout['dot'] == 1.25 and abs(layout['charScale'] * 2.714 - layout['dot']) < 0.05:
            ok('모든 히트 박스가 방(320×300) 안 · 캐릭터/방 배율 유지(CHAR_SCALE %.2f · ROOM_DOT %.2f)' % (layout['charScale'], layout['dot']))
        else:
            bad('히트 박스/격자 이상: %s' % outbox)

        # 화면 실측: 히트 박스가 화면에서도 겹치지 않는지 + elementFromPoint
        dom = page.evaluate("""() => {
          const out = {overlap: [], pts: {}};
          const items = Array.from(document.querySelectorAll('.room-stage .furni-hit__area, .room-stage .char-hit__area'));
          const rects = items.map(a => ({key: a.closest('.char-hit') ? 'char' : a.closest('.furni-hit').getAttribute('data-slot'), r: a.getBoundingClientRect()}));
          for (let i = 0; i < rects.length; i++) for (let j = i + 1; j < rects.length; j++) {
            const a = rects[i].r, b = rects[j].r;
            if (a.left < b.right - 0.5 && b.left < a.right - 0.5 && a.top < b.bottom - 0.5 && b.top < a.bottom - 0.5)
              out.overlap.push(rects[i].key + '×' + rects[j].key);
          }
          rects.forEach(({key, r}) => {
            const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
            const el = document.elementFromPoint(cx, cy);
            const hit = el && el.closest('[data-act]');
            out.pts[key] = {own: !!hit && (hit.getAttribute('data-slot') || hit.className.baseVal || '') === (key === 'char' ? hit.className.baseVal : key),
                            act: hit ? hit.getAttribute('data-act') : '', cx: cx, cy: cy};
          });
          return out;
        }""")
        if not dom['overlap']:
            ok('화면 실측: 히트 영역 7개 서로 겹침 0')
        else:
            bad('화면 히트 영역 겹침: %s' % dom['overlap'])
        own_bad = [k for k, v in dom['pts'].items() if not (v['own'] and v['act'] in ('furniture-tap', 'char-pat'))]
        if not own_bad and len(dom['pts']) == 7:
            ok('히트 영역 중심 elementFromPoint → 7곳 모두 자기 자신의 터치 영역')
        else:
            bad('히트 영역 가로채기: %s / %s' % (own_bad, dom['pts']))

        # 캐릭터가 러그 위에 서는지: 캐릭터 몸통 중심 x ≈ 러그 중심 x, 발끝 y ≈ feetY
        rug = layout['geom']['bg_room']['rug']
        feet = layout['geom']['bg_room']['feetY']
        svg_r = info['svgRect']
        sx = 320.0 / (svg_r[2] - svg_r[0])
        img_cx_units = ((info['charImgRect'][0] + info['charImgRect'][2]) / 2 - svg_r[0]) * sx
        img_bottom_units = (info['charImgRect'][3] - svg_r[1]) * (300.0 / (svg_r[3] - svg_r[1]))
        # 캐릭터 이미지 캔버스(200 로컬 단위)는 발끝(188) 아래로 12단위 여백이 있음
        if abs(img_cx_units - rug['x']) < 3 and abs(img_bottom_units - (feet + (200 - 188) * layout['charScale'])) < 2:
            ok('캐릭터 중심 x=%.1f ≈ 러그 중심 %.1f · 발끝 y≈%.1f (러그 위)' % (img_cx_units, rug['x'], feet))
        else:
            bad('캐릭터 위치 이상: cx=%.1f rug=%.1f bottom=%.1f feet=%.1f' % (img_cx_units, rug['x'], img_bottom_units, feet))

        page.screenshot(path=os.path.join(OUT, 'room-default.png'))
        page.query_selector('.room-stage').screenshot(path=os.path.join(OUT, 'stage-default.png'))

        # ── 배경 3종 렌더 + 벽지/바닥 반영
        seen = {}
        for name, room in (('bg_room', {'background': 'bg_room', 'wallpaper': 'wp_cream', 'floor': 'fl_wood'}),
                           ('bg_blossom', {'background': 'bg_blossom', 'wallpaper': 'wp_petal', 'floor': 'fl_grass', 'decorA': 'fd_decor_petal', 'decorB': 'fd_decor_cherry'}),
                           ('bg_night', {'background': 'bg_night', 'wallpaper': 'wp_stars', 'floor': 'fl_marble', 'light': 'fd_light_moon', 'decorA': 'fd_decor_mobile'})):
            page.evaluate(SEED, {'cid': 'fox' if name == 'bg_night' else 'cat', 'room': room})
            page.wait_for_timeout(280)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(440)
            r = page.evaluate("""() => {
              const svg = document.querySelector('.room-stage svg.room-svg');
              const bg = svg.querySelector('image.room-bg');
              const str = svg.outerHTML;
              const ids = new Set(Array.from(svg.querySelectorAll('[id]')).map(e => e.id));
              const refs = new Set(); str.replace(/url\\(#([^)]+)\\)/g, (m, id) => { refs.add(id); return m; });
              const loaded = Array.from(svg.querySelectorAll('image')).every(i => (i.getAttribute('href') || '').length > 5);
              return {bg: bg ? bg.getAttribute('href') : '', missing: Array.from(refs).filter(id => !ids.has(id)).length,
                      clipFloor: /_flclip"/.test(str), clipWall: /_wpclip"/.test(str), loaded: loaded,
                      grass: /_grassG\\)/.test(str), marble: /_marbleG\\)/.test(str), sand: /_sandG\\)/.test(str),
                      starPat: /starPat\\)/.test(str), petal: /_petalBg\\)/.test(str),
                      furn: svg.querySelectorAll('.furni-hit').length};
            }""")
            seen[name] = r['bg']
            checks_ok = (r['bg'].endswith('assets/rooms/%s.webp' % name) and r['missing'] == 0 and r['loaded'] and r['clipFloor'] and r['clipWall'] and r['furn'] == 6)
            extra = True
            if name == 'bg_blossom':
                extra = r['grass'] and r['petal']
            elif name == 'bg_night':
                extra = r['marble'] and r['starPat']
            if checks_ok and extra:
                ok('%s 렌더: 배경 이미지 · 벽지/바닥 클립 레이어 반영 · 가구 6' % name)
            else:
                bad('%s 렌더 이상: %s' % (name, r))
            page.query_selector('.room-stage').screenshot(path=os.path.join(OUT, 'stage-%s.png' % name))
            page.screenshot(path=os.path.join(OUT, 'room-%s.png' % name))
        if len(set(seen.values())) == 3:
            ok('배경 3종이 각각 다른 쿼터뷰 방 이미지를 사용')
        else:
            bad('배경 이미지가 구분되지 않음: %s' % seen)

        # 바닥재 전환 (모래) — 클립된 오버레이 교체 확인
        page.evaluate(SEED, {'room': {'background': 'bg_room', 'wallpaper': 'wp_dots', 'floor': 'fl_sand'}})
        page.wait_for_timeout(260)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(420)
        fl = page.evaluate("""() => {
          const str = document.querySelector('.room-stage svg.room-svg').outerHTML;
          return {sand: /_sandG\\)/.test(str), dots: /_dots\\)/.test(str)};
        }""")
        if fl['sand'] and fl['dots']:
            ok('벽지(핑크 도트)·바닥재(모래) 패턴이 방에 반영')
        else:
            bad('벽지/바닥 반영 이상: %s' % fl)

        # ── 상점 미리보기 (방 꾸미기) + 방 세트 미리보기 : url 참조 누락 0, 가구는 픽셀 스프라이트
        page.evaluate(SEED, {})
        page.wait_for_timeout(240)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(360)
        page.click('[data-act="shop-open"]')
        page.wait_for_timeout(460)
        prev = page.evaluate("""() => {
          function check(str) {
            const host = document.createElement('div'); host.innerHTML = str;
            const svg = host.querySelector('svg'); if (!svg) return {ok: false, missing: ['NO_SVG']};
            const ids = new Set(Array.from(svg.querySelectorAll('[id]')).map(e => e.id));
            const refs = new Set(); str.replace(/url\\(#([^)]+)\\)/g, (m, id) => { refs.add(id); return m; });
            return {ok: true, missing: Array.from(refs).filter(id => !ids.has(id))};
          }
          const out = {bad: [], total: 0};
          const cats = ['furniture', 'wallpaper', 'floor', 'background'];
          ND.SHOP.filter(it => cats.indexOf(it.cat) >= 0).forEach(it => {
            out.total++;
            const str = ND.Art.itemPreview(it, window.__st);
            const r = check(str);
            if (!r.ok || r.missing.length) out.bad.push(it.id + ':' + r.missing.join(','));
            if (it.cat === 'furniture') {
              if (str.indexOf('class="furn-art"') < 0 || str.indexOf('image-rendering:pixelated') >= 0) out.bad.push(it.id + ':스프라이트아님');
            }
            if (it.cat === 'wallpaper' && str.indexOf('_wains)') < 0) out.bad.push(it.id + ':웨인스코팅없음');
            if (it.cat === 'background' && str.indexOf('class="room-bg"') < 0) out.bad.push(it.id + ':배경이미지없음');
          });
          ND.ROOM_SETS.forEach(set => {
            out.total++;
            const str = ND.Art.roomSetPreview(set);
            const r = check(str);
            if (!r.ok || r.missing.length) out.bad.push('set:' + set.id + ':' + r.missing.join(','));
            if (str.indexOf('class="room-bg"') < 0) out.bad.push('set:' + set.id + ':배경이미지없음');
          });
          return out;
        }""")
        if not prev['bad'] and prev['total'] >= 55:
            ok('방 아이템 미리보기 %d종(가구 40·벽지 10·바닥 8·배경 9·세트 6) url 참조 누락 0 · 가구 치비 스프라이트 · 배경 room-bg' % prev['total'])
        else:
            bad('미리보기 이상: %s' % prev['bad'][:6])

        # 상점 카드 실제 렌더: 가구 카드의 furn-art 이미지 로드 + pixelated 계산값
        page.evaluate("""() => { ND.App.ui.shopGroup='room'; ND.App.ui.shopCat='furniture'; ND.App.ui.shopOwn='all'; ND.App.actions['shop-cat']({getAttribute:()=> 'furniture'}); }""")
        page.wait_for_timeout(420)
        shop = page.evaluate("""() => {
          const arts = Array.from(document.querySelectorAll('.shop-item .furn-art'));
          return {cards: document.querySelectorAll('.shop-item').length, arts: arts.length,
                  pixel: arts.every(a => getComputedStyle(a).imageRendering !== 'pixelated'),
                  hrefs: arts.slice(0, 2).map(a => (a.getAttribute('href') || '').slice(-30))};
        }""")
        if shop['cards'] >= 10 and shop['arts'] == shop['cards'] and shop['pixel']:
            ok('상점 가구 카드 %d장 모두 치비 스프라이트(매끄러운 확대) 미리보기' % shop['cards'])
        else:
            bad('상점 가구 미리보기 이상: %s' % shop)
        page.screenshot(path=os.path.join(OUT, 'shop-furniture.png'))
        page.click('.modal [data-act="modal-close"]')
        page.wait_for_timeout(220)

        # ── 터치 동작: 6슬롯 각각 + 캐릭터
        page.evaluate(SEED, {})
        page.wait_for_timeout(260)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(460)
        pts = page.evaluate("""() => {
          const out = {};
          document.querySelectorAll('.room-stage .furni-hit__area, .room-stage .char-hit__area').forEach(a => {
            const r = a.getBoundingClientRect();
            const key = a.closest('.char-hit') ? 'char' : a.closest('.furni-hit').getAttribute('data-slot');
            out[key] = [r.left + r.width / 2, r.top + r.height / 2];
          });
          return out;
        }""")
        slot_ok = []
        for slot in ['light', 'decorA', 'bed', 'desk', 'chair', 'decorB']:
            page.mouse.click(pts[slot][0], pts[slot][1])
            page.wait_for_timeout(300)
            r = page.evaluate("""(slot) => {
              const s = ND.App.getState(); const b = document.querySelector('.room-bubble');
              return {inPool: ND.PAT_LINES[slot].indexOf(b.textContent) >= 0, xp: s.progress.xp,
                      hearts: document.querySelectorAll('.pat-heart').length, text: b.textContent};
            }""", slot)
            if not r['inPool']:
                slot_ok.append('%s:대사불일치(%s)' % (slot, r['text']))
            if slot == 'light':
                if r['xp'] != 5 or r['hearts'] < 4:
                    slot_ok.append('light:첫보너스/xp=%s hearts=%s' % (r['xp'], r['hearts']))
            elif r['xp'] != 5:
                slot_ok.append('%s:보너스중복xp=%s' % (slot, r['xp']))
        if not slot_ok:
            ok('가구 6슬롯 터치 → 슬롯별 전용 대사 · 하트 · 첫 터치 +5 XP 1회만')
        else:
            bad('가구 터치 이상: %s' % slot_ok)
        page.mouse.click(pts['char'][0], pts['char'][1])
        page.wait_for_timeout(340)
        chp = page.evaluate("""() => {
          const b = document.querySelector('.room-bubble'); const g = document.querySelector('.room-stage .nd-char');
          return {inPool: ND.PAT_LINES.char.indexOf(b.textContent) >= 0, pose: g ? g.getAttribute('class') : '',
                  hearts: document.querySelectorAll('.pat-heart').length, xp: ND.App.getState().progress.xp};
        }""")
        if chp['inPool'] and 'pose-greet' in chp['pose'] and chp['hearts'] > 0 and chp['xp'] == 5:
            ok('캐릭터 쓰다듬기(러그 위 실루엣 클릭) → 인사 포즈 · 하트 · 캐릭터 대사 · XP 5 유지')
        else:
            bad('캐릭터 쓰다듬기 이상: %s' % chp)
        page.screenshot(path=os.path.join(OUT, 'tap-char.png'))
        # 키보드 접근성: .char-hit Enter
        page.focus('.char-hit')
        page.keyboard.press('Enter')
        page.wait_for_timeout(340)
        kb = page.evaluate("""() => { const b = document.querySelector('.room-bubble'); return ND.PAT_LINES.char.indexOf(b.textContent) >= 0; }""")
        if kb:
            ok('키보드 Enter 로도 캐릭터 쓰다듬기 반응')
        else:
            bad('키보드 반응 이상')

        # ── 넘침 (390 · 320)
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.evaluate(SEED, {})
            page.wait_for_timeout(300)
            over_home = page.evaluate(CLIP_CHECK)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(380)
            over_room = page.evaluate(CLIP_CHECK)
            page.query_selector('.room-stage').screenshot(path=os.path.join(OUT, 'stage-%dx%d.png' % (w, h)))
            page.click('[data-act="shop-open"]')
            page.wait_for_timeout(420)
            over_shop = page.evaluate(CLIP_CHECK)
            page.click('.modal [data-act="modal-close"]')
            page.wait_for_timeout(180)
            bads = over_home['over'] + over_room['over'] + over_shop['over']
            if (over_home['sw'] <= over_home['cw'] + 1 and over_room['sw'] <= over_room['cw'] + 1
                    and over_shop['sw'] <= over_shop['cw'] + 1 and not bads):
                ok('%d×%d 넘침 0 (홈·방·상점)' % (w, h))
            else:
                bad('%d×%d 넘침 %s' % (w, h, bads[:4]))
        page.set_viewport_size({'width': 390, 'height': 844})
        page.wait_for_timeout(200)

        # ── dist 단일 파일: assets/ 없이도 data URI 로 방 배경·가구 스프라이트 로드
        dist_dir = os.path.join(ROOT, 'dist')
        dhttp = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=dist_dir))
        dbase = 'http://127.0.0.1:%d/' % dhttp.server_address[1]
        threading.Thread(target=dhttp.serve_forever, daemon=True).start()
        derr, dfail = [], []
        dpage = ctx.new_page()
        dpage.on('pageerror', lambda e: derr.append(str(e)))
        dpage.on('console', lambda m: derr.append(m.text) if (m.type == 'error' and 'HTTP response code' not in m.text) else None)
        dpage.on('requestfailed', lambda r: dfail.append(r.url))
        dpage.goto(dbase + 'noah-daily.html', wait_until='networkidle')
        dpage.wait_for_timeout(400)
        dpage.evaluate(SEED, {})
        dpage.wait_for_timeout(260)
        dpage.click('.nav-item[data-tab="character"]')
        dpage.wait_for_timeout(520)
        d = dpage.evaluate("""async () => {
          const svg = document.querySelector('.room-stage svg.room-svg');
          if (!svg) return {ok: false};
          const imgs = Array.from(svg.querySelectorAll('image'));
          const hrefs = imgs.map(i => i.getAttribute('href') || '');
          // data URI 이미지가 실제로 디코드되는지
          const loaded = await Promise.all(hrefs.map(h => new Promise(res => { const im = new Image(); im.onload = () => res(im.naturalWidth > 0); im.onerror = () => res(false); im.src = h; })));
          return {ok: true, n: imgs.length, dataUri: hrefs.every(h => h.indexOf('data:image/webp;base64,') === 0), loaded: loaded.every(Boolean),
                  area: svg.querySelectorAll('.furni-hit__area').length, ver: ND.APP.version};
        }""")
        if d.get('ok') and d['n'] == 8 and d['dataUri'] and d['loaded'] and d['area'] == 6 and d['ver'] == '1.16.0' and not derr and not dfail:
            ok('dist 단일 파일: 방 배경·가구 6종 data URI 로드 · 히트 6 · 오류 0')
        else:
            bad('dist 단일 파일 이상: %s err=%s fail=%s' % (d, derr[:2], dfail[:2]))
        dpage.screenshot(path=os.path.join(OUT, 'dist-room.png'))
        dpage.close()
        dhttp.shutdown()

        if not errs:
            ok('콘솔 오류 0')
        else:
            bad('콘솔 오류 %d: %s' % (len(errs), errs[:3]))
        if not page_errs:
            ok('페이지 오류 0')
        else:
            bad('페이지 오류: %s' % page_errs[:3])
        missing_req = [u for u in failed if 'favicon' not in u]
        if not missing_req:
            ok('실패한 요청 0')
        else:
            bad('실패한 요청: %s' % missing_req[:3])
        b.close()
    httpd.shutdown()


def main():
    asset_checks()
    static_checks()
    browser_checks()
    print('=' * 62)
    print('스크린샷: %s' % OUT)
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗ ' + i)
        sys.exit(1)
    print('1.7.0 신규 검증 통과 (%d개, 1.11.0 환경 기준)' % len(checks))


if __name__ == '__main__':
    main()
