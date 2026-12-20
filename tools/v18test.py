#!/usr/bin/env python3
"""NOAH Daily 1.8.0 신규 검증: 계절 테마 쿼터뷰 픽셀 방 6종 + 창문 벽지 컷아웃 + 캐릭터별 히트 박스.

확인 항목
  · 버전 1.8.0 · 서비스워커 캐시 noah-daily-v1.10.0-1 · sw 캐시 목록에 방 9종·가구 40종 · dist 최신(데이터 URI 54개)
  · assets/rooms/*.webp 9종(기본 3 + 계절 6): 1024×960 무손실 WebP · 256×240 도트(1도트=4px 균일) · 제한 팔레트(기본 ≤48·계절 ≤64)
  · 계절 6종(숲·바닷가 일몰·크리스마스·여름 바다·가을 단풍·카페): 서로·기본 방과 다른 이미지, 기본 방과 같은 방 실루엣(마스크 IoU ≥ 0.9)
  · tools/make_room_art_pixel.py 파이프라인이 9종을 재현(PALETTE_170/180)
  · 방 SVG: 계절 6종 각각 자기 쿼터뷰 배경 이미지(pixelated) · url(#) 누락 0 · 레거시 색 워시 없음 · 벽지/바닥 클립 반영 · 가구 6
  · 벽지 창문 컷아웃: .wpclip-path 가 evenodd 로 창문 모양(ROOM_WINDOW)을 뚫음 · 창문 구멍이 벽면(faceL) 안에 있음 ·
    별밤 벽지(wp_stars)를 발라도 창문 픽셀이 창문 배경과 거의 같고(≤10) 벽 픽셀은 확실히 달라짐(≥20)
  · 9종 배경 각각 다른 이미지 · 상점 배경 미리보기 9종·방 세트 미리보기 6종이 새 배경 반영 · 배경 카드 9장 렌더
  · 캐릭터별 쓰다듬기 히트 박스 5종: 픽셀 아트 알파 실루엣을 덮고 공용 사각형보다 작음 · 5종 폭이 다름 ·
    가구 6슬롯 히트 박스와 9배경×5캐릭터 겹침 0 · 화면 실측 히트 7곳 elementFromPoint → 자기 자신 · 5종 각각 쓰다듬기 반응(+5 XP 1회)
  · 390×844 · 320×568 넘침 0 · 콘솔·페이지 오류 0 · 실패 요청 0
  · dist 단일 파일(assets 없이): 계절 배경 data URI 로드·캐릭터 쓰다듬기·오류 0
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
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v18test')
os.makedirs(OUT, exist_ok=True)

ROOMS = ['bg_room', 'bg_blossom', 'bg_night']
SEASON = ['bg_forest', 'bg_beach', 'bg_xmas', 'bg_sea', 'bg_autumn', 'bg_cafe']
ROOMS9 = ROOMS + SEASON
ROOM_DOTS = (256, 240)
PX_PER_DOT = 4
ART_TO_BG = {
    'room': 'bg_room', 'blossom': 'bg_blossom', 'night': 'bg_night',
    'forest': 'bg_forest', 'beach': 'bg_beach', 'xmas': 'bg_xmas', 'sea': 'bg_sea', 'autumn': 'bg_autumn', 'cafe': 'bg_cafe'
}
BG_ITEM = {
    'bg_room': 'room', 'bg_blossom': 'blossom', 'bg_night': 'night',
    'bg_forest': 'forest', 'bg_beach': 'beach', 'bg_xmas': 'xmas', 'bg_sea': 'sea', 'bg_autumn': 'autumn', 'bg_cafe': 'cafe'
}
FURN_SLOTS = ['light', 'decorA', 'bed', 'desk', 'chair', 'decorB']
OLD_CHAR_HIT = [126, 158, 70, 80]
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
    if chunk == b'VP8L':
        val = struct.unpack('<I', data[21:25])[0]
        return (val & 0x3FFF) + 1, ((val >> 14) & 0x3FFF) + 1, True
    if chunk == b'VP8 ':
        w, h = struct.unpack('<HH', data[26:30])
        return w & 0x3FFF, h & 0x3FFF, False
    return 0, 0, None


def uniform_dots(path, px_per_dot):
    im = np.array(Image.open(path).convert('RGBA')).astype(int)
    h, w = im.shape[:2]
    if h % px_per_dot or w % px_per_dot:
        return None
    dh, dw = h // px_per_dot, w // px_per_dot
    blk = im.reshape(dh, px_per_dot, dw, px_per_dot, 4)
    span = blk.max(axis=(1, 3)) - blk.min(axis=(1, 3))
    return int((span.max(axis=2) > 0).sum()), dw, dh


def dot_grid(path):
    a = np.array(Image.open(path).convert('RGB'))
    return a.reshape(ROOM_DOTS[1], PX_PER_DOT, ROOM_DOTS[0], PX_PER_DOT, 3).mean(axis=(1, 3))


def flood_mask(grid, thr=30):
    h, w, _ = grid.shape
    c = grid[2, 2].astype(np.float32)
    near = np.abs(grid.astype(np.float32) - c).sum(axis=2) < thr
    out = np.zeros((h, w), dtype=bool)
    stack = [(0, x) for x in range(w) if near[0, x]] + [(h - 1, x) for x in range(w) if near[h - 1, x]]
    stack += [(y, 0) for y in range(h) if near[y, 0]] + [(y, w - 1) for y in range(h) if near[y, w - 1]]
    while stack:
        y, x = stack.pop()
        if out[y, x] or not near[y, x]:
            continue
        out[y, x] = True
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            yy, xx = y + dy, x + dx
            if 0 <= yy < h and 0 <= xx < w and not out[yy, xx] and near[yy, xx]:
                stack.append((yy, xx))
    return ~out  # 방 마스크


def point_in_convex(pt, poly):
    """볼록 다각형(시계/반시계 무관) 안쪽 판정."""
    sign = 0
    n = len(poly)
    for i in range(n):
        ax, ay = poly[i]
        bx, by = poly[(i + 1) % n]
        cr = (bx - ax) * (pt[1] - ay) - (by - ay) * (pt[0] - ax)
        if abs(cr) < 1e-9:
            continue
        s = 1 if cr > 0 else -1
        if sign == 0:
            sign = s
        elif s != sign:
            return False
    return True


def asset_checks():
    print('· 1. 자산 (계절 쿼터뷰 방 배경 6종 + 기본 3종)')
    hashes = {}
    grids = {}
    base_grid = None
    for name in ROOMS9:
        path = os.path.join(ROOT, 'assets', 'rooms', name + '.webp')
        if not os.path.exists(path):
            bad('%s.webp 없음' % name)
            continue
        w, h, lossless = webp_dims(path)
        kb = os.path.getsize(path) / 1024
        hashes[name] = open(path, 'rb').read()
        grids[name] = dot_grid(path)
        if (w, h) != (ROOM_DOTS[0] * PX_PER_DOT, ROOM_DOTS[1] * PX_PER_DOT):
            bad('rooms/%s.webp 크기 이상 %dx%d' % (name, w, h))
        if not lossless:
            bad('rooms/%s.webp 무손실이 아님' % name)
        ud = uniform_dots(path, PX_PER_DOT)
        if not (ud and ud[0] == 0 and (ud[1], ud[2]) == ROOM_DOTS):
            bad('rooms/%s 도트 격자 이상: %s' % (name, ud))
        im = np.array(Image.open(path).convert('RGB'))
        colors = len(set(map(tuple, im.reshape(-1, 3)[::7].tolist())))
        limit = 48 if name in ROOMS else 64
        if colors > limit:
            bad('rooms/%s 색이 너무 많음 %d > %d' % (name, colors, limit))
        if (w, h) == (ROOM_DOTS[0] * PX_PER_DOT, ROOM_DOTS[1] * PX_PER_DOT) and lossless and colors <= limit:
            ok('rooms/%s.webp 1024×960 무손실 WebP · 도트 256×240(4px 균일) · %d색 (%.1fKB)' % (name, colors, kb))
        if name == 'bg_room':
            base_grid = grids[name]
    if len(hashes) == 9 and len(set(hashes.values())) == 9:
        ok('방 배경 9종 모두 서로 다른 이미지')
    else:
        bad('방 배경 9종이 서로 겹침 (고유 %d)' % len(set(hashes.values())))

    # 계절 6종: 기본 방과 같은 실루엣(마스크 IoU) — 같은 구도·마름모·단차·러그 위치
    if base_grid is not None:
        base_m = flood_mask(base_grid)
        ious, diff_from_base = {}, {}
        for name in SEASON:
            if name not in grids:
                continue
            m = flood_mask(grids[name])
            iou = float((m & base_m).sum()) / float((m | base_m).sum())
            ious[name] = iou
            diff = float(np.abs(grids[name] - base_grid).mean())
            diff_from_base[name] = diff
        low = {k: round(v, 3) for k, v in ious.items() if v < 0.9}
        same = [k for k, v in diff_from_base.items() if v < 4.0]
        if not low and len(ious) == 6:
            ok('계절 6종 방 실루엣이 기본 방과 일치 (마스크 IoU %s)' % ' · '.join('%s %.3f' % (k[3:], v) for k, v in ious.items()))
        else:
            bad('계절 배경 실루엣이 기본 방과 다름: %s' % low)
        if not same:
            ok('계절 6종 모두 기본 방과 픽셀이 충분히 다름 (평균 차 %s)' % ' · '.join('%s %.0f' % (k[3:], v) for k, v in diff_from_base.items()))
        else:
            bad('기본 방과 거의 같은 계절 배경: %s' % same)

    pipe = os.path.join(ROOT, 'tools', 'make_room_art_pixel.py')
    if os.path.exists(pipe):
        txt = open(pipe, encoding='utf-8').read()
        miss = [n for n in SEASON if ("'" + n + "'") not in txt]
        if not miss and 'PALETTE_170' in txt and 'PALETTE_180' in txt:
            ok('tools/make_room_art_pixel.py: 9종 파이프라인(기본 55색 팔레트 + 계절 확장 팔레트)')
        else:
            bad('make_room_art_pixel.py 에 계절 배경 정보 누락: %s' % miss)
    else:
        bad('tools/make_room_art_pixel.py 없음')


def static_checks():
    print('· 2. 버전·빌드·캐시·코드')
    data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'css', 'style.css'), encoding='utf-8').read()
    js = open(os.path.join(ROOT, 'js', 'characters.js'), encoding='utf-8').read()
    bs = open(os.path.join(ROOT, 'tools', 'build_standalone.py'), encoding='utf-8').read()
    dist = open(os.path.join(ROOT, 'dist', 'noah-daily.html'), encoding='utf-8').read()
    if "version: '1.10.0'" in data:
        ok('앱 버전 1.10.0')
    else:
        bad('data.js 버전이 1.10.0이 아님')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.10.0-1':
        ok('서비스워커 캐시 noah-daily-v1.10.0-1')
    else:
        bad('서비스워커 캐시 버전 이상: %s' % (m.group(1) if m else '없음'))
    miss = [r for r in ROOMS9 if ('./assets/rooms/%s.webp' % r) not in sw]
    furns = sorted(set(re.findall(r"cat: 'furniture'[^}]*art: '([a-zA-Z]+)'", data)))
    miss += ['furniture/%s.webp' % a for a in furns if ('./assets/furniture/%s.webp' % a) not in sw]
    if not miss:
        ok('sw.js 캐시 목록에 방 배경 9종 · 가구 스프라이트 40종 포함')
    else:
        bad('sw.js 캐시 목록 누락: %s' % ', '.join(miss[:8]))
    miss_bs = [r for r in SEASON if ("'" + r + "'") not in bs]
    if not miss_bs:
        ok('build_standalone.py ROOM_IDS 에 계절 배경 6종 포함')
    else:
        bad('build_standalone.py ROOM_IDS 누락: %s' % miss_bs)

    # BG_ART_KEYS 9종 각자 매핑
    bm = re.search(r'var BG_ART_KEYS = \{(.*?)\};', js, re.S)
    if bm:
        pairs = dict(re.findall(r"(\w+): '(\w+)'", bm.group(1)))
        wrong = {a: b for a, b in ART_TO_BG.items() if pairs.get(a) != b}
        if not wrong and len(pairs) == 9:
            ok('BG_ART_KEYS: 배경 9종이 각자의 쿼터뷰 배경 키로 연결')
        else:
            bad('BG_ART_KEYS 잘못된 연결: %s' % wrong)
    else:
        bad('BG_ART_KEYS 정의를 찾지 못함')
    if 'LEGACY_WASH' not in js and 'legacyWash' not in js:
        ok('레거시 색 워시(LEGACY_WASH) 제거 — 계절 배경도 실제 픽셀 방')
    else:
        bad('레거시 색 워시 코드가 남아 있음')
    if 'ROOM_WINDOW' in js and 'clip-rule="evenodd"' in js and 'wpclip-path' in js:
        ok('벽지 창문 컷아웃(evenodd 클립 · ROOM_WINDOW) 코드 존재')
    else:
        bad('벽지 창문 컷아웃 코드 누락')
    if 'CHAR_HITS' in js and js.count('rabbit: [') >= 1 and 'charHitRect' in js:
        ok('캐릭터별 히트 박스(CHAR_HITS · charHitRect) 코드 존재')
    else:
        bad('캐릭터별 히트 박스 코드 누락')
    if "version: '1.10.0'" in dist:
        ok('dist 단일 파일 1.10.0 (%0.0fKB)' % (os.path.getsize(os.path.join(ROOT, 'dist', 'noah-daily.html')) / 1024))
    else:
        bad('dist 버전이 1.10.0이 아님')
    embeds = dist.count('data:image/webp;base64,')
    need = 5 + len(ROOMS9) + len(furns)
    if embeds >= need:
        ok('dist에 data URI 이미지 %d개 내장 (캐릭터 5 + 방 9 + 가구 40 = %d)' % (embeds, need))
    else:
        bad('dist 내장 이미지 부족: %d < %d' % (embeds, need))
    dist_keys = [k for k in SEASON if ("%s: 'data:image/webp" % k) in dist]
    if len(dist_keys) == 6 and 'CHAR_HITS' in dist and 'ROOM_WINDOW' in dist and 'wpclip-path' in dist:
        ok('dist에 계절 방 배경 data URI 6종 · 새 코드 내장')
    else:
        bad('dist에 계절 방 배경/새 코드 누락: %s' % dist_keys)
    if '.room-bg' in css and 'image-rendering: pixelated' in css:
        ok('CSS .room-bg image-rendering: pixelated 유지')
    else:
        bad('CSS 픽셀 렌더링 규칙 누락')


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

THEME_ROOM = {
    'bg_forest': {'background': 'bg_forest', 'wallpaper': 'wp_forest', 'floor': 'fl_wood', 'decorB': 'fd_decor_lamp'},
    'bg_beach': {'background': 'bg_beach', 'wallpaper': 'wp_cream', 'floor': 'fl_sand', 'bed': 'fd_bed_ocean', 'decorA': 'fd_decor_shellframe', 'decorB': 'fd_decor_surf'},
    'bg_xmas': {'background': 'bg_xmas', 'wallpaper': 'wp_snow', 'floor': 'fl_snow', 'light': 'fd_light_xmas', 'decorA': 'fd_decor_wreath', 'bed': 'fd_bed_xmas', 'decorB': 'fd_decor_tree'},
    'bg_sea': {'background': 'bg_sea', 'wallpaper': 'wp_wave', 'floor': 'fl_sand', 'bed': 'fd_bed_ocean', 'decorA': 'fd_decor_shellframe', 'decorB': 'fd_decor_surf'},
    'bg_autumn': {'background': 'bg_autumn', 'wallpaper': 'wp_maple', 'floor': 'fl_autumn', 'decorA': 'fd_decor_mapleframe', 'chair': 'fd_chair_maple'},
    'bg_cafe': {'background': 'bg_cafe', 'wallpaper': 'wp_cafe', 'floor': 'fl_cafe', 'light': 'fd_light_candle', 'decorA': 'fd_decor_menuboard', 'desk': 'fd_desk_cafe', 'chair': 'fd_chair_cafe', 'decorB': 'fd_decor_coffee'},
}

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


def region_mean(png_path, box):
    im = Image.open(png_path).convert('RGB')
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(im.width, x1), min(im.height, y1)
    arr = np.array(im.crop((x0, y0, x1, y1))).astype(float)
    return arr.reshape(-1, 3).mean(axis=0)


def browser_checks():
    print('· 3. 화면 (390×844)')
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch()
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
        if ver == '1.10.0':
            ok('실행 중 앱 버전 1.10.0')
        else:
            bad('실행 버전 이상: %s' % ver)

        # ── 레이아웃 기하: 창문 구멍이 벽면 안 + 히트 박스 겹침 0 (9배경 × 5캐릭터)
        layout = page.evaluate("() => ND.Art.roomLayout")
        face_of = {}
        for k, G in layout['geom'].items():
            face_of[k] = [[G['xmin'] + 5, G['yCornerTop'] + 10], [G['cx'], G['yTop'] + 10],
                          [G['cx'], G['yBack'] - 3], [G['xmin'] + 5, G['yCornerBottom'] - 3]]
        win_keys = list(layout['window'].keys())
        out_hole, bad_hole = [], []
        for k in win_keys:
            for pt in layout['window'][k]:
                if not point_in_convex(pt, face_of[k]):
                    out_hole.append('%s(%.1f,%.1f)' % (k, pt[0], pt[1]))
            if len(layout['window'][k]) < 4:
                bad_hole.append(k)
        if not out_hole and not bad_hole and len(win_keys) >= 3:
            ok('벽지 컷아웃 창문 다각형이 벽면(faceL) 안에 있음 (%s)' % ', '.join(win_keys))
        else:
            bad('창문 구멍이 벽면 밖: %s' % out_hole[:5])

        # 히트 박스: 9배경 × 5캐릭터
        hits = layout['hit']
        ch_hits = layout['charHits']
        sc, dot = layout['charScale'], layout['dot']
        overlap, outside = [], []
        for bgkey, G in layout['geom'].items():
            furn = {}
            for slot in FURN_SLOTS:
                b0 = hits[slot]
                furn[slot] = [b0[0] + G['fdx'] * dot, b0[1] + G['fdy'] * dot, b0[2], b0[3]]
            for cid, lb in ch_hits.items():
                tx = G['rug']['x'] - 100 * sc
                ty = G['feetY'] - 188 * sc
                r = [tx + lb[0] * sc, ty + lb[1] * sc, (lb[2] - lb[0]) * sc, (lb[3] - lb[1]) * sc]
                if r[0] < 0 or r[1] < 0 or r[0] + r[2] > 320 or r[1] + r[3] > 300:
                    outside.append('%s/%s' % (bgkey, cid))
                for slot, fb in furn.items():
                    if r[0] < fb[0] + fb[2] and fb[0] < r[0] + r[2] and r[1] < fb[1] + fb[3] and fb[1] < r[1] + r[3]:
                        overlap.append('%s/%s×%s' % (bgkey, cid, slot))
        if not overlap:
            ok('캐릭터별 히트 박스 5종 × 배경 9종 × 가구 6슬롯 겹침 0')
        else:
            bad('캐릭터·가구 히트 박스 겹침: %s' % overlap[:5])
        if not outside:
            ok('캐릭터별 히트 박스 모두 방(320×300) 안')
        else:
            bad('캐릭터 히트 박스가 방 밖: %s' % outside[:5])

        # 픽셀 아트 실루엣 대비: 알파 bbox를 덮고, 공용 사각형보다 작고, 5종 폭이 다름
        sil = {}
        for cid in ['rabbit', 'cat', 'dog', 'bear', 'fox']:
            im = np.array(Image.open(os.path.join(ROOT, 'assets', 'characters', cid + '.webp')).convert('RGBA'))
            ys, xs = np.where(im[..., 3] > 12)
            sil[cid] = [xs.min() / 4.0, ys.min() / 4.0, (xs.max() + 1) / 4.0, (ys.max() + 1) / 4.0]
        cov_bad, tight_bad, widths = [], [], {}
        for cid, lb in ch_hits.items():
            sb = sil[cid]
            pad_l = sb[0] - lb[0]
            pad_t = sb[1] - lb[1]
            pad_r = lb[2] - sb[2]
            pad_b = lb[3] - sb[3]
            if not (0 <= pad_l <= 6 and 0 <= pad_r <= 6 and 0 <= pad_t <= 6 and 0 <= pad_b <= 6):
                cov_bad.append('%s(여유 %.1f/%.1f/%.1f/%.1f)' % (cid, pad_l, pad_t, pad_r, pad_b))
            # 방 unit 폭·높이
            ws = (lb[2] - lb[0]) * sc
            hs = (lb[3] - lb[1]) * sc
            widths[cid] = round(ws, 1)
            if ws >= OLD_CHAR_HIT[2] - 1 or hs >= OLD_CHAR_HIT[3] - 1 or ws * hs >= OLD_CHAR_HIT[2] * OLD_CHAR_HIT[3] * 0.95:
                tight_bad.append('%s(%.1f×%.1f)' % (cid, ws, hs))
        if not cov_bad and len(ch_hits) == 5:
            ok('캐릭터 5종 히트 박스가 각 픽셀 아트 실루엣을 여유 0~6 로컬 단위로 정확히 감쌈')
        else:
            bad('실루엣 대비 히트 박스 이상: %s' % cov_bad)
        if not tight_bad and len(set(widths.values())) >= 4:
            ok('캐릭터별 히트 박스가 공용 사각형보다 작아짐 · 폭이 캐릭터마다 다름 (%s)' % ' '.join('%s %s' % (k, v) for k, v in widths.items()))
        else:
            bad('히트 박스가 공용 사각형과 다를 바 없음: %s / %s' % (tight_bad, widths))

        # ── 계절 6종 렌더
        print('· 4. 계절 쿼터뷰 방 6종 렌더')
        seen = {}
        for i, key in enumerate(SEASON):
            room = THEME_ROOM[key]
            cid = ['cat', 'rabbit', 'dog', 'fox', 'bear', 'cat'][i]
            page.evaluate(SEED, {'cid': cid, 'room': room})
            page.wait_for_timeout(260)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(460)
            r = page.evaluate("""() => {
              const svg = document.querySelector('.room-stage svg.room-svg');
              if (!svg) return {ok: false};
              const bg = svg.querySelector('image.room-bg');
              const str = svg.outerHTML;
              const ids = new Set(Array.from(svg.querySelectorAll('[id]')).map(e => e.id));
              const refs = new Set(); str.replace(/url\\(#([^)]+)\\)/g, (m, id) => { refs.add(id); return m; });
              const imgs = Array.from(svg.querySelectorAll('image'));
              const wp = svg.querySelector('.wpclip-path') || svg.querySelector('#nd1_wpclip path');
              const clip = svg.querySelector('clipPath[id$="_wpclip"]');
              const cpath = clip ? clip.querySelector('path') : null;
              const d = cpath ? cpath.getAttribute('d') : '';
              const area = svg.querySelector('.char-hit__area');
              const ch = svg.querySelector('.char-hit');
              return {
                ok: true, bg: bg ? (bg.getAttribute('href') || '') : '', bgRender: bg ? getComputedStyle(bg).imageRendering : '',
                missing: Array.from(refs).filter(id => !ids.has(id)).length,
                loaded: imgs.every(i => (i.getAttribute('href') || '').length > 5),
                furn: svg.querySelectorAll('.furni-hit').length,
                furnArt: svg.querySelectorAll('image.furn-art').length,
                clipRule: cpath ? cpath.getAttribute('clip-rule') : '',
                subpaths: (d.match(/M/g) || []).length,
                clipD: d.slice(0, 400),
                area: area ? [parseFloat(area.getAttribute('x')), parseFloat(area.getAttribute('y')),
                              parseFloat(area.getAttribute('width')), parseFloat(area.getAttribute('height'))] : null,
                charId: ch ? ch.getAttribute('data-char') : '',
                hasWains: /_wains\\)/.test(str), hasPaper: /_paper\\)/.test(str), hasWall: /linearGradient *id="[^"]*_wall"/.test(str),
                legacy: /legacy/i.test(str)
              };
            }""")
            seen[key] = r['bg']
            exp_area = None
            G = layout['geom'][key]
            lb = ch_hits[cid]
            tx = G['rug']['x'] - 100 * sc
            ty = G['feetY'] - 188 * sc
            exp_area = [tx + lb[0] * sc, ty + lb[1] * sc, (lb[2] - lb[0]) * sc, (lb[3] - lb[1]) * sc]
            area_ok = r['area'] and all(abs(r['area'][j] - exp_area[j]) < 0.06 for j in range(4))
            win_pts = layout['window'][key]
            hole_ok = win_pts and ('M%.2f %.2f' % (win_pts[0][0], win_pts[0][1])) in r['clipD']
            cond = (r.get('ok') and r['bg'].endswith('assets/rooms/%s.webp' % key) and r['bgRender'] == 'pixelated'
                    and r['missing'] == 0 and r['loaded'] and r['furn'] == 6 and r['furnArt'] == 6
                    and r['clipRule'] == 'evenodd' and r['subpaths'] == 3 and hole_ok
                    and r['hasWains'] and r['hasPaper'] and r['hasWall'] and not r['legacy']
                    and area_ok and r['charId'] == cid)
            if cond:
                ok('%s: 자기 배경 이미지(pixelated) · 벽지/바닥 클립+창문 구멍(evenodd 3갈래) · 가구 6 · 캐릭터 히트 %s' % (key, cid))
            else:
                bad('%s 렌더 이상: %s (exp_area=%s area_ok=%s hole=%s)' % (key, r, [round(x, 2) for x in exp_area], area_ok, hole_ok))
            page.query_selector('.room-stage').screenshot(path=os.path.join(OUT, 'stage-%s.png' % key))
            page.screenshot(path=os.path.join(OUT, 'room-%s.png' % key))
        if len(set(seen.values())) == 6:
            ok('계절 6종이 각각 다른 쿼터뷰 방 이미지를 렌더')
        else:
            bad('계절 배경 렌더가 구분되지 않음: %s' % seen)

        # ── 9종 배경 아이템 개별 렌더(벽지 크림 고정) — 9개 고유 배경
        all_seen = {}
        for bgid, art in BG_ITEM.items():
            page.evaluate(SEED, {'room': {'background': bgid, 'wallpaper': 'wp_cream', 'floor': 'fl_wood'}})
            page.wait_for_timeout(120)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(160)
            href = page.evaluate("() => { const b = document.querySelector('.room-stage svg.room-svg image.room-bg'); return b ? b.getAttribute('href') : ''; }")
            all_seen[bgid] = href
        if len(set(all_seen.values())) == 9 and all(all_seen[k].endswith('assets/rooms/%s.webp' % k) for k in ROOMS9):
            ok('방 배경 아이템 9종 → 각자의 쿼터뷰 배경 이미지 9개 고유 렌더')
        else:
            bad('배경 아이템 렌더 매핑 이상: %s' % all_seen)

        # ── 벽지 창문 컷아웃 픽셀 검증 (별밤 벽지 on 별밤 방)
        print('· 5. 벽지 창문 컷아웃 픽셀 검증')
        shots = {}
        for label, wp in (('stars', 'wp_stars'), ('cream', 'wp_cream')):
            page.evaluate(SEED, {'cid': 'cat', 'room': {'background': 'bg_night', 'wallpaper': wp, 'floor': 'fl_wood', 'light': None, 'decorA': None, 'bed': None, 'desk': None, 'chair': None, 'decorB': None}})
            page.wait_for_timeout(200)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(320)
            rect = page.evaluate("""() => {
              const st = document.querySelector('.room-stage').getBoundingClientRect();
              const sv = document.querySelector('.room-stage svg.room-svg').getBoundingClientRect();
              return {sl: st.left, st: st.top, sw: st.width, sh: st.height, vl: sv.left, vt: sv.top, vw: sv.width, vh: sv.height};
            }""")
            path = os.path.join(OUT, 'cut-%s.png' % label)
            page.query_selector('.room-stage').screenshot(path=path)
            shots[label] = (path, rect)
        def unit_box(label, ux, uy, rad=4):
            path, rc = shots[label]
            dsf = 2.0
            cx = (rc['vl'] - rc['sl'] + ux / 320.0 * rc['vw']) * dsf
            cy = (rc['vt'] - rc['st'] + uy / 300.0 * rc['vh']) * dsf
            r = rad / 320.0 * rc['vw'] * dsf
            return (cx - r, cy - r, cx + r, cy + r)
        win_pt = (86, 108)   # 별밤 창문 유리 한가운데(방 unit)
        wall_pt = (252, 100)  # 오른쪽 벽 한가운데(방 unit)
        w1 = region_mean(*[shots['stars'][0], unit_box('stars', *win_pt)])
        w2 = region_mean(*[shots['cream'][0], unit_box('cream', *win_pt)])
        a1 = region_mean(*[shots['stars'][0], unit_box('stars', *wall_pt)])
        a2 = region_mean(*[shots['cream'][0], unit_box('cream', *wall_pt)])
        win_diff = float(np.abs(w1 - w2).mean())
        wall_diff = float(np.abs(a1 - a2).mean())
        if win_diff <= 10 and wall_diff >= 20:
            ok('wp_stars 벽지: 창문 픽셀 차이 %.1f(≤10, 뚫림) · 벽 픽셀 차이 %.1f(≥20, 패턴 적용)' % (win_diff, wall_diff))
        else:
            bad('창문 컷아웃 픽셀 검증 실패: 창문 %.1f(≤10 기대) · 벽 %.1f(≥20 기대)' % (win_diff, wall_diff))

        # ── 상점 미리보기·방 세트 미리보기
        print('· 6. 상점·방 세트 미리보기')
        page.evaluate(SEED, {})
        page.wait_for_timeout(200)
        prev = page.evaluate("""() => {
          function check(str) {
            const host = document.createElement('div'); host.innerHTML = str;
            const svg = host.querySelector('svg'); if (!svg) return {ok: false, missing: ['NO_SVG']};
            const ids = new Set(Array.from(svg.querySelectorAll('[id]')).map(e => e.id));
            const refs = new Set(); str.replace(/url\\(#([^)]+)\\)/g, (m, id) => { refs.add(id); return m; });
            const bg = svg.querySelector('image.room-bg');
            const clip = svg.querySelector('clipPath[id$="_wpclip"] path');
            return {ok: true, missing: Array.from(refs).filter(id => !ids.has(id)),
                    bg: bg ? (bg.getAttribute('href') || '') : '',
                    subpaths: clip ? ((clip.getAttribute('d') || '').match(/M/g) || []).length : 0,
                    clipRule: clip ? clip.getAttribute('clip-rule') : ''};
          }
          const out = {bad: [], total: 0, bgHrefs: {}, setHrefs: {}};
          const cats = ['furniture', 'wallpaper', 'floor', 'background'];
          ND.SHOP.filter(it => cats.indexOf(it.cat) >= 0).forEach(it => {
            out.total++;
            const str = ND.Art.itemPreview(it, window.__st);
            const r = check(str);
            if (!r.ok || r.missing.length) out.bad.push(it.id + ':' + r.missing.join(','));
            if (it.cat === 'furniture' && (str.indexOf('class="furn-art"') < 0 || str.indexOf('image-rendering:pixelated') < 0)) out.bad.push(it.id + ':스프라이트아님');
            if (it.cat === 'background') {
              out.bgHrefs[it.id] = r.bg;
              if (str.indexOf('class="room-bg"') < 0) out.bad.push(it.id + ':배경이미지없음');
            }
          });
          ND.ROOM_SETS.forEach(set => {
            out.total++;
            const str = ND.Art.roomSetPreview(set);
            const r = check(str);
            out.setHrefs[set.id] = r.bg;
            if (!r.ok || r.missing.length) out.bad.push('set:' + set.id + ':' + r.missing.join(','));
            if (str.indexOf('class="room-bg"') < 0) out.bad.push('set:' + set.id + ':배경이미지없음');
            if (r.clipRule !== 'evenodd' || r.subpaths !== 3) out.bad.push('set:' + set.id + ':창문컷아웃없음');
          });
          return out;
        }""")
        bg_ok = len(prev['bgHrefs']) == 9 and len(set(prev['bgHrefs'].values())) == 9 and all(
            prev['bgHrefs'][k].endswith('assets/rooms/%s.webp' % k) for k in ROOMS9)
        set_exp = {'spring': 'bg_blossom', 'summer': 'bg_sea', 'autumn': 'bg_autumn', 'winter': 'bg_xmas', 'starry': 'bg_night', 'cafe': 'bg_cafe'}
        set_ok = all(prev['setHrefs'].get(k, '').endswith('assets/rooms/%s.webp' % v) for k, v in set_exp.items())
        if not prev['bad'] and prev['total'] >= 55 and bg_ok and set_ok:
            ok('방 아이템 미리보기 %d종(가구 40·벽지 10·바닥 8·배경 9)·방 세트 6종: 배경 9종 각자 이미지 · 세트별 배경 일치 · 창문 컷아웃' % prev['total'])
        else:
            bad('미리보기 이상: bad=%s bg_ok=%s set_ok=%s sets=%s' % (prev['bad'][:5], bg_ok, set_ok, prev['setHrefs']))

        # 상점 방 배경 카테고리 카드 렌더
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(280)
        page.click('[data-act="shop-open"]')
        page.wait_for_timeout(360)
        page.evaluate("""() => { ND.App.ui.shopGroup='room'; ND.App.ui.shopCat='background'; ND.App.ui.shopOwn='all'; ND.App.actions['shop-cat']({getAttribute:()=> 'background'}); }""")
        page.wait_for_timeout(360)
        shop = page.evaluate("""() => {
          const bgs = Array.from(document.querySelectorAll('.shop-item image.room-bg'));
          return {cards: document.querySelectorAll('.shop-item').length, bgs: bgs.length,
                  hrefs: bgs.map(b => b.getAttribute('href') || '')};
        }""")
        if shop['cards'] == 9 and shop['bgs'] == 9 and len(set(shop['hrefs'])) == 9 and all('assets/rooms/bg_' in h for h in shop['hrefs']):
            ok('상점 「방 배경」 카드 9장 모두 각자의 쿼터뷰 배경 미리보기 렌더')
        else:
            bad('상점 배경 카드 이상: %s' % shop)
        page.screenshot(path=os.path.join(OUT, 'shop-background.png'))
        page.click('.modal [data-act="modal-close"]')
        page.wait_for_timeout(200)

        # ── 캐릭터 5종 쓰다듬기 (캐릭터별 히트 박스)
        print('· 7. 캐릭터 5종 히트 박스 · 쓰다듬기')
        tap_bad = []
        for cid in ['rabbit', 'cat', 'dog', 'bear', 'fox']:
            page.evaluate(SEED, {'cid': cid})
            page.wait_for_timeout(220)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(360)
            info = page.evaluate("""(cid) => {
              const svg = document.querySelector('.room-stage svg.room-svg');
              const area = svg.querySelector('.char-hit__area');
              const r = area.getBoundingClientRect();
              const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
              const el = document.elementFromPoint(cx, cy);
              const hit = el && el.closest('[data-act]');
              const rects = Array.from(svg.querySelectorAll('.furni-hit__area, .char-hit__area')).map(a => ({k: a.closest('.char-hit') ? 'char' : a.closest('.furni-hit').getAttribute('data-slot'), r: a.getBoundingClientRect()}));
              let ov = 0;
              for (let i = 0; i < rects.length; i++) for (let j = i + 1; j < rects.length; j++) {
                const a = rects[i].r, b = rects[j].r;
                if (a.left < b.right - 0.5 && b.left < a.right - 0.5 && a.top < b.bottom - 0.5 && b.top < a.bottom - 0.5) ov++;
              }
              return {cx: cx, cy: cy, own: !!hit && hit.getAttribute('data-act') === 'char-pat',
                      box: [parseFloat(area.getAttribute('x')), parseFloat(area.getAttribute('y')), parseFloat(area.getAttribute('width')), parseFloat(area.getAttribute('height'))],
                      overlap: ov};
            }""", cid)
            page.mouse.click(info['cx'], info['cy'])
            page.wait_for_timeout(320)
            res = page.evaluate("""() => {
              const b = document.querySelector('.room-bubble'); const g = document.querySelector('.room-stage .nd-char');
              return {inPool: !!b && ND.PAT_LINES.char.indexOf(b.textContent) >= 0, pose: g ? g.getAttribute('class') : '',
                      hearts: document.querySelectorAll('.pat-heart').length, xp: ND.App.getState().progress.xp, text: b ? b.textContent : ''};
            }""")
            if not (info['own'] and info['overlap'] == 0 and res['inPool'] and 'pose-greet' in res['pose'] and res['hearts'] > 0 and res['xp'] == 5):
                tap_bad.append('%s: own=%s ov=%s res=%s' % (cid, info['own'], info['overlap'], res))
        if not tap_bad:
            ok('캐릭터 5종(토끼·고양이·강아지·곰·여우): 실루엣 히트 박스 중심 터치 → 인사 포즈 · 하트 · 대사 · +5 XP 1회')
        else:
            bad('캐릭터 쓰다듬기 이상: %s' % tap_bad)

        # 꽃 오프셋 배경에서도 히트 박스가 캐릭터를 따라감 (강아지 on 벚꽃 · 여우 on 별밤)
        off_bad = []
        for key, cid in (('bg_blossom', 'dog'), ('bg_night', 'fox')):
            page.evaluate(SEED, {'cid': cid, 'room': {'background': key}})
            page.wait_for_timeout(220)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(360)
            info = page.evaluate("""() => {
              const svg = document.querySelector('.room-stage svg.room-svg');
              const area = svg.querySelector('.char-hit__area');
              const r = area.getBoundingClientRect();
              const el = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
              const hit = el && el.closest('[data-act]');
              return {own: !!hit && hit.getAttribute('data-act') === 'char-pat',
                      box: [parseFloat(area.getAttribute('x')), parseFloat(area.getAttribute('y')), parseFloat(area.getAttribute('width')), parseFloat(area.getAttribute('height'))]};
            }""")
            G = layout['geom'][key]
            lb = ch_hits[cid]
            tx = G['rug']['x'] - 100 * sc
            ty = G['feetY'] - 188 * sc
            exp = [tx + lb[0] * sc, ty + lb[1] * sc, (lb[2] - lb[0]) * sc, (lb[3] - lb[1]) * sc]
            if not (info['own'] and all(abs(info['box'][j] - exp[j]) < 0.06 for j in range(4))):
                off_bad.append('%s/%s %s vs %s' % (key, cid, info, [round(v, 2) for v in exp]))
        if not off_bad:
            ok('벚꽃(dog)·별밤(fox) 배경에서도 히트 박스가 러그·발끝 오프셋을 따라 이동 · 중심 터치 자기 자신')
        else:
            bad('오프셋 배경 히트 박스 이상: %s' % off_bad)

        # ── 넘침 (390 · 320)
        print('· 8. 레이아웃 넘침')
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.evaluate(SEED, {'room': THEME_ROOM['bg_xmas']})
            page.wait_for_timeout(260)
            over_home = page.evaluate(CLIP_CHECK)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(360)
            over_room = page.evaluate(CLIP_CHECK)
            page.query_selector('.room-stage').screenshot(path=os.path.join(OUT, 'stage-xmas-%dx%d.png' % (w, h)))
            page.click('[data-act="shop-open"]')
            page.wait_for_timeout(360)
            over_shop = page.evaluate(CLIP_CHECK)
            page.click('.modal [data-act="modal-close"]')
            page.wait_for_timeout(160)
            bads = over_home['over'] + over_room['over'] + over_shop['over']
            if (over_home['sw'] <= over_home['cw'] + 1 and over_room['sw'] <= over_room['cw'] + 1
                    and over_shop['sw'] <= over_shop['cw'] + 1 and not bads):
                ok('%d×%d 넘침 0 (홈·계절 방·상점)' % (w, h))
            else:
                bad('%d×%d 넘침 %s' % (w, h, bads[:4]))
        page.set_viewport_size({'width': 390, 'height': 844})
        page.wait_for_timeout(180)

        # ── dist 단일 파일
        print('· 9. dist 단일 파일')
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
        d_ok = []
        for key, cid in (('bg_forest', 'rabbit'), ('bg_cafe', 'dog')):
            dpage.evaluate(SEED, {'cid': cid, 'room': THEME_ROOM[key]})
            dpage.wait_for_timeout(240)
            dpage.click('.nav-item[data-tab="character"]')
            dpage.wait_for_timeout(420)
            d = dpage.evaluate("""async () => {
              const svg = document.querySelector('.room-stage svg.room-svg');
              if (!svg) return {ok: false};
              const imgs = Array.from(svg.querySelectorAll('image'));
              const hrefs = imgs.map(i => i.getAttribute('href') || '');
              const loaded = await Promise.all(hrefs.map(h => new Promise(res => { const im = new Image(); im.onload = () => res(im.naturalWidth > 0); im.onerror = () => res(false); im.src = h; })));
              return {ok: true, n: imgs.length, dataUri: hrefs.every(h => h.indexOf('data:image/webp;base64,') === 0),
                      loaded: loaded.every(Boolean), furn: svg.querySelectorAll('.furni-hit__area').length, ver: ND.APP.version,
                      clip: !!svg.querySelector('clipPath[id$="_wpclip"] path[clip-rule="evenodd"]')};
            }""")
            if d.get('ok') and d['n'] == 8 and d['dataUri'] and d['loaded'] and d['furn'] == 6 and d['ver'] == '1.10.0' and d['clip']:
                d_ok.append(key)
            else:
                bad('dist %s 이상: %s err=%s fail=%s' % (key, d, derr[:2], dfail[:2]))
        if len(d_ok) == 2 and not derr and not dfail:
            ok('dist 단일 파일: 계절 배경(bg_forest·bg_cafe)·가구 6종 data URI 로드 · 벽지 창문 클립 · 오류 0')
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
    print('1.8.0 신규 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
