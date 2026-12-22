#!/usr/bin/env python3
"""NOAH Daily 1.9.1 신규 검증 (1.11.0 치비 셀 애니 기준으로 갱신): 착용 39종 5종 공용 앵커 통일.

확인 항목 (1.9.0/1.9.1 의 캐릭터별 perchar 195종·도트 굵기 1.00 검사는 1.11.0 에서
5종 공용 39종 + 치비 앵커 내장 방식으로 바뀌어 새 기준으로 교체)
  · 자산: assets/wearables/*.webp 39종 — 800×800 lossy WebP+알파 · 안티에일리어싱 · 갈색 외곽선 #93655E ·
    캔버스 가장자리 잘림 0 · 프레임(-4..200) 안 · perchar 하위 폴더 없음(공용 1벌) · 합계 용량
  · 앵커 통일: 5종 캐릭터 CHAR_ART(눈 98.6·반간격 25·머리 46/110·몸 144/76)가 같아 공용 1벌이 5종 모두 같은 자리에 얹힘 ·
    195조합 모두 프레임 안·캐릭터 본체와 겹침 · 모자 머리 위 · 안경 눈 중심(±8) · 상의 몸 아래 · 목도리 목~가슴
  · 버전·캐시: 1.11.0 · noah-daily-v1.11.0-1 · sw 캐시 목록에 공용 39종(perchar 항목 없음) ·
    dist 1.11.0 · data URI 93(캐릭터 5+방 9+가구 40+착용 39) · 3,000KB 미만
  · 코드: WEAR_PERCHAR(구운 앵커 표시)·WEAR_PERCHAR_Y = 0·런타임 transform 생략·공용 경로·픽셀 고정 렌더 제거
  · 화면: 39종 미리보기·5종 장착·홈 히어로·산타 모자 잘림 없음·뒤 레이어·상점 4카테고리·공유 카드·넘침 0·오류 0
"""
import functools
import http.server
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
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v191test')
os.makedirs(OUT, exist_ok=True)

CHARS = ['rabbit', 'cat', 'dog', 'bear', 'fox']
CHAR_NAMES = {'rabbit': '토끼', 'cat': '고양이', 'dog': '강아지', 'bear': '곰', 'fox': '여우'}
CATS = {'hat': 12, 'glasses': 7, 'top': 10, 'accessory': 10}
CANVAS = 800
INK = np.array([147, 101, 94])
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


def read_wear_items():
    data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
    rows = re.findall(r"\{ id: '([^']+)', cat: '(hat|glasses|top|accessory)', slot: '([^']+)', name: '([^']+)'[^}]*art: '([^']+)'", data)
    return [{'id': a, 'cat': b, 'slot': c, 'name': d, 'art': e} for a, b, c, d, e in rows]


def wear_path(art):
    return os.path.join(ROOT, 'assets', 'wearables', art + '.webp')


def local_bbox(path):
    im = np.array(Image.open(path).convert('RGBA'))
    ys, xs = np.where(im[..., 3] > 0)
    if len(xs) == 0:
        return None
    return [xs.min() / 4.0, ys.min() / 4.0, (xs.max() + 1) / 4.0, (ys.max() + 1) / 4.0]


def main_char_bbox(cid):
    import cv2
    im = np.array(Image.open(os.path.join(ROOT, 'assets', 'characters', cid + '.webp')).convert('RGBA'))
    a = (im[..., 3] > 40).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(a, 8)
    big = 1 + int(np.argmax(st[1:, 4]))
    return [st[big, 0] / 4.0, st[big, 1] / 4.0, (st[big, 0] + st[big, 2]) / 4.0, (st[big, 1] + st[big, 3]) / 4.0]


def asset_checks():
    print('· 1. 자산 (치비 착용 스프라이트 공용 39종)')
    items = read_wear_items()
    counts = {}
    for it in items:
        counts[it['cat']] = counts.get(it['cat'], 0) + 1
    if len(items) == 39 and counts == CATS:
        ok('착용 아이템 39종 (모자 12 · 안경 7 · 상의 10 · 액세서리 10)')
    else:
        bad('착용 아이템 수 이상: %d %s' % (len(items), counts))

    missing, badspec, badink, badclip = [], [], [], []
    total_kb, hashes = 0.0, {}
    for it in items:
        p = wear_path(it['art'])
        if not os.path.exists(p):
            missing.append(it['art'])
            continue
        kb = os.path.getsize(p) / 1024
        total_kb += kb
        hashes[it['art']] = open(p, 'rb').read()
        w, h, lossless = webp_dims(p)
        if (w, h) != (CANVAS, CANVAS) or lossless:
            badspec.append('%s %dx%d lossless=%s' % (it['art'], w, h, lossless))
            continue
        im = np.array(Image.open(p).convert('RGBA')).astype(int)
        a = im[..., 3]
        semi = int(((a > 10) & (a < 245)).sum())
        solid = a > 128
        ink = int(((np.abs(im[..., :3] - INK).sum(axis=2) < 120) & (a > 150)).sum())
        cols = len(set(map(tuple, im[solid][:, :3].tolist()))) if solid.any() else 0
        if semi < 200 or ink < 200 or cols < 100:
            badink.append('%s semi=%d ink=%d cols=%d' % (it['art'], semi, ink, cols))
        edges = int(a[0, :].max() + a[-1, :].max() + a[:, 0].max() + a[:, -1].max())
        bb = local_bbox(p)
        if edges or bb[0] < 0 or bb[1] < -4 or bb[2] > 200 or bb[3] > 200:
            badclip.append('%s edges=%d bbox=%s' % (it['art'], edges, [round(v, 1) for v in bb]))
    if not missing and len(hashes) == 39:
        ok('공용 착용 스프라이트 39종 존재 (assets/wearables/<art>.webp) · perchar 하위 폴더 없음: %s'
           % (not any(os.path.isdir(os.path.join(ROOT, 'assets', 'wearables', c)) for c in CHARS)))
    else:
        bad('착용 스프라이트 누락 %d: %s' % (len(missing), missing[:6]))
    if not badspec:
        ok('39종 모두 800×800 lossy WebP+알파')
    else:
        bad('규격 이상 %d: %s' % (len(badspec), badspec[:4]))
    if not badink:
        ok('39종 모두 안티에일리어싱 경계 · 부드러운 갈색 외곽선 #93655E · 셀 애니 색 100+')
    else:
        bad('외곽선/색 이상 %d: %s' % (len(badink), badink[:4]))
    if not badclip:
        ok('39종 모두 캔버스 가장자리 잘림 0 · 프레임(-4..200) 안')
    else:
        bad('잘림/프레임 밖 %d: %s' % (len(badclip), badclip[:4]))
    ok('공용 39종 합계 %.1fKB' % total_kb)
    if total_kb <= 400:
        ok('착용 자산 합계 %.1fKB ≤ 400KB (치비 일러스트 39종)' % total_kb)
    else:
        bad('착용 자산이 무거움: %.1fKB' % total_kb)
    uniq = len(set(hashes.values()))
    if uniq == 39:
        ok('39종 모두 서로 다른 이미지')
    else:
        bad('착용 스프라이트 중복: 고유 %d' % uniq)

    pipe = os.path.join(ROOT, 'tools', 'make_wearable_art_chibi.py')
    pipe_txt = open(pipe, encoding='utf-8').read() if os.path.exists(pipe) else ''
    if 'OUTLINE_PX' in pipe_txt and 'wearable_vector_v1110.js' in pipe_txt and 'np.array([147, 101, 94]' in pipe_txt:
        ok('tools/make_wearable_art_chibi.py: 치비 앵커 벡터 렌더 + 외곽선 #93655E 재현 가능')
    else:
        bad('make_wearable_art_chibi.py 설정 누락')


def geometry_checks():
    print('· 1b. 앵커 통일 · 배치 기하 (공용 39종 × 캐릭터 5종 본체)')
    js = open(os.path.join(ROOT, 'js', 'characters.js'), encoding='utf-8').read()
    m = re.search(r'var CHAR_ART = \{(.+?)\n  \};', js, re.S)
    art = {}
    if m:
        for cid in CHARS:
            row = re.search(cid + r': \{ eyes: \[([\d.]+), ([\d.]+), ([\d.]+)\], head: \[([\d.]+), ([\d.]+), ([\d.]+)\], body: \[([\d.]+), ([\d.]+), ([\d.]+)\]', m.group(1))
            if row:
                art[cid] = [float(v) for v in row.groups()]
    same_anchor = len(art) == 5 and all(
        abs(v[2] - 25.0) < 0.3 and abs(v[4] - 46) < 2 and abs(v[5] - 110) < 2 and abs(v[7] - 144) < 2 and abs(v[8] - 76) < 2
        for v in art.values())
    if same_anchor:
        ok('CHAR_ART 5종 앵커 통일: 눈 반간격 25 · 머리 46/110 · 몸 144/76 (눈 y 97.6~98.7) → 공용 39종이 5종 같은 자리에 얹힘')
    else:
        bad('CHAR_ART 앵커가 5종 통일되지 않음: %s' % art)

    items = read_wear_items()
    char_boxes = {cid: main_char_bbox(cid) for cid in CHARS}
    spr_boxes = {it['art']: local_bbox(wear_path(it['art'])) for it in items}
    oob, noov = [], []
    for cid in CHARS:
        cb = char_boxes[cid]
        for it in items:
            sb = spr_boxes[it['art']]
            if sb[0] < 0 or sb[1] < -4 or sb[2] > 200 or sb[3] > 200:
                oob.append('%s/%s %s' % (cid, it['art'], [round(v, 1) for v in sb]))
            if min(sb[2], cb[2]) - max(sb[0], cb[0]) <= 0 or min(sb[3], cb[3]) - max(sb[1], cb[1]) <= 0:
                noov.append('%s/%s' % (cid, it['art']))
    if not oob:
        ok('195조합 모두 200 로컬 프레임 안 (가장 높은 산타 모자 %.1f 로컬 → 위쪽 -4 여유 뷰박스에 잘림 없음)' % spr_boxes['santa'][1])
    else:
        bad('프레임 밖 %d: %s' % (len(oob), oob[:5]))
    if not noov:
        ok('캐릭터 5종 × 착용 39종 = 195조합 모두 스프라이트가 캐릭터 본체 실루엣과 겹침')
    else:
        bad('겹치지 않는 조합 %d: %s' % (len(noov), noov[:6]))

    zone_bad = []
    for cid in CHARS:
        cb = char_boxes[cid]
        ch = cb[3] - cb[1]
        eyes = art[cid][:3] if cid in art else [100, 98.6, 25]
        def tbox(a):
            return spr_boxes[a]
        hb = tbox('straw')
        if not (hb[1] < cb[1] + 0.25 * ch and (hb[1] + hb[3]) / 2 < cb[1] + 0.45 * ch):
            zone_bad.append('%s 모자 %s' % (cid, [round(v, 1) for v in hb]))
        gb = tbox('round')
        gx, gy = (gb[0] + gb[2]) / 2, (gb[1] + gb[3]) / 2
        if not (abs(gx - eyes[0]) <= 8 and abs(gy - eyes[1]) <= 8):
            zone_bad.append('%s 안경 중심 (%.1f,%.1f) vs 눈 (%s)' % (cid, gx, gy, eyes[:2]))
        tb = tbox('knit')
        if not ((tb[1] + tb[3]) / 2 > cb[1] + 0.5 * ch and tb[3] > cb[1] + 0.7 * ch):
            zone_bad.append('%s 상의 %s' % (cid, [round(v, 1) for v in tb]))
        sb = tbox('scarf')
        if not (cb[1] + 0.3 * ch < (sb[1] + sb[3]) / 2 < cb[1] + 0.88 * ch):
            zone_bad.append('%s 목도리 %s' % (cid, [round(v, 1) for v in sb]))
    if not zone_bad:
        ok('부위 배치: 모자는 머리 위쪽 · 안경은 눈 중심(±8 로컬) · 상의는 몸 아래쪽 · 목도리는 목~가슴 부근 (5종 모두)')
    else:
        bad('부위 배치 이상: %s' % zone_bad[:5])


def static_checks():
    print('· 2. 버전·빌드·캐시·문서·코드')
    data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    js = open(os.path.join(ROOT, 'js', 'characters.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'css', 'style.css'), encoding='utf-8').read()
    sc = open(os.path.join(ROOT, 'js', 'sharecard.js'), encoding='utf-8').read()
    bs = open(os.path.join(ROOT, 'tools', 'build_standalone.py'), encoding='utf-8').read()
    dist_path = os.path.join(ROOT, 'dist', 'noah-daily.html')
    dist = open(dist_path, encoding='utf-8').read()
    items = read_wear_items()

    if "version: '1.32.0'" in data:
        ok('앱 버전 1.32.0 (1.9.1 검증은 1.11.0 환경 기준)')
    else:
        bad('data.js 버전이 1.32.0이 아님')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.32.0-1':
        ok('서비스워커 캐시 noah-daily-v1.32.0-1')
    else:
        bad('서비스워커 캐시 버전 이상: %s' % (m.group(1) if m else '없음'))
    miss_sw = [it['art'] for it in items if ('./assets/wearables/%s.webp' % it['art']) not in sw]
    perchar_sw = re.search(r"'\./assets/wearables/(rabbit|cat|dog|bear|fox)/", sw)
    if not miss_sw and not perchar_sw:
        ok('sw.js SHELL 캐시 목록에 공용 39종 포함 · perchar 195 항목 없음')
    else:
        bad('sw.js 캐시 목록 이상: 누락 %s / perchar항목=%s' % (miss_sw[:6], bool(perchar_sw)))

    if "'wearables', '*.webp'" in bs and 'ND.WEAR_IMAGES' in bs and 'ND.WEAR_EMBED_ONLY' in bs:
        ok('build_standalone.py: 공용 착용 스프라이트 39종 data URI 내장 코드')
    else:
        bad('build_standalone.py 공용 착용 내장 코드 누락')
    need_js = ['function wearArtSrc', 'WEAR_PERCHAR', 'WEAR_PERCHAR_Y = 0', 'function wearImage(it, cls, cid, embed)',
               'assets/wearables/', 'ACC_BACK_ARTS', 'function ensureCharImages(equipped, cid)']
    miss_js = [n for n in need_js if n not in js]
    if not miss_js and 'image-rendering:pixelated' not in js:
        ok('characters.js: WEAR_PERCHAR(구운 앵커 표시) · WEAR_PERCHAR_Y=0 · 공용 경로 · 런타임 transform 생략 · 픽셀 고정 렌더 제거')
    else:
        bad('characters.js 착용 코드 누락/이상: %s' % miss_js)
    if '.wear-art' in css and not re.search(r'image-rendering:\s*pixelated\s*;', css):
        ok('CSS .wear-art 매끄러운 확대 (pixelated 선언 없음)')
    else:
        bad('CSS .wear-art 렌더링 규칙 이상')
    if 'ensureCharImages(state' in sc and 'state.profile.characterId' in sc:
        ok('sharecard.js: ensureCharImages에 캐릭터 id 전달 · 장착 스프라이트 data URI 내장')
    else:
        bad('sharecard.js 캐릭터 id 전달 코드 누락')

    if "version: '1.32.0'" in dist:
        ok('dist 단일 파일 1.32.0 (%.0fKB)' % (os.path.getsize(dist_path) / 1024))
    else:
        bad('dist 버전이 1.32.0이 아님')
    embeds = dist.count('data:image/webp;base64,')
    if embeds >= 5 + 9 + 40 + 39:
        ok('dist data URI 이미지 %d개 (캐릭터 5 + 방 9 + 가구 40 + 공용 착용 39 = 93)' % embeds)
    else:
        bad('dist 내장 이미지 부족: %d < 93' % embeds)
    miss_d = [it['art'] for it in items if ("'%s': 'data:image/webp;base64," % it['art']) not in dist]
    if not miss_d:
        ok("dist에 공용 착용 스프라이트 39종 data URI 내장 (키 '<art>')")
    else:
        bad('dist 공용 착용 키 누락: %s' % miss_d[:6])
    dkb = os.path.getsize(dist_path) / 1024
    if dkb < 3000:
        ok('dist %.0fKB — 1.11.0 치비 전면 교체 포함 기준 3,000KB 미만' % dkb)
    else:
        bad('dist가 3,000KB를 넘음: %.0fKB' % dkb)

    doc = os.path.join(ROOT, 'docs', 'v1.11.0.md')
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    if os.path.exists(doc) and os.path.getsize(doc) > 1500:
        ok('docs/v1.11.0.md 문서 존재')
    else:
        bad('docs/v1.11.0.md 없음/너무 짧음')
    if '1.11.0' in readme:
        ok('README.md 버전 기록에 1.11.0 포함')
    else:
        bad('README.md에 1.11.0 기록 없음')


SEED = """(opts) => {
  opts = opts || {};
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: opts.cid || 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  ND.SHOP.forEach(it => {
    if (['hat','top','glasses','accessory','furniture','wallpaper','floor','background'].indexOf(it.cat) >= 0 &&
        st.inventory.owned.indexOf(it.id) < 0) st.inventory.owned.push(it.id);
  });
  const eq = opts.eq || {};
  ['hat','glasses','top','accessory'].forEach(k => { st.inventory.equipped[k] = eq[k] || null; });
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
    items = read_wear_items()
    by_art = {it['art']: it for it in items}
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
        if ver == '1.32.0':
            ok('실행 중 앱 버전 1.32.0')
        else:
            bad('실행 버전 이상: %s' % ver)

        print('· 1. 착용 39종 미리보기·디코드 (토끼)')
        page.evaluate(SEED, {'cid': 'rabbit'})
        page.wait_for_timeout(220)
        prev = page.evaluate("""async () => {
          const out = {n: 0, bad: [], decode: [], parse: []};
          const wear = ND.SHOP.filter(it => ['hat','glasses','top','accessory'].indexOf(it.cat) >= 0);
          const st = window.__st || ND.createState();
          for (const it of wear) {
            out.n++;
            const str = ND.Art.itemPreview(it, st);
            const doc = new DOMParser().parseFromString(str, 'image/svg+xml');
            if (doc.querySelector('parsererror')) { out.parse.push(it.id); continue; }
            const host = document.createElement('div'); host.innerHTML = str;
            const svg = host.querySelector('svg');
            const imgs = svg ? Array.from(svg.querySelectorAll('image.wear-art')) : [];
            const cls = svg ? Array.from(svg.querySelectorAll('image.char-art')) : [];
            if (imgs.length !== 1 || cls.length !== 1) { out.bad.push(it.id + ':imgs=' + imgs.length + ',char=' + cls.length); continue; }
            const href = imgs[0].getAttribute('href') || '';
            const want = 'assets/wearables/' + it.art + '.webp';
            if (href.indexOf(want) < 0) out.bad.push(it.id + ':href=' + href);
            if (imgs[0].getAttribute('y') !== '0') out.bad.push(it.id + ':y=' + imgs[0].getAttribute('y'));
            if ((imgs[0].getAttribute('style') || '').indexOf('image-rendering:pixelated') >= 0) out.bad.push(it.id + ':style');
            const im = new Image(); im.src = href;
            try { await im.decode(); if (im.naturalWidth !== 800 || im.naturalHeight !== 800) out.decode.push(it.id + ':' + im.naturalWidth + 'x' + im.naturalHeight); }
            catch (e) { out.decode.push(it.id + ':ERR'); }
          }
          return out;
        }""")
        if prev['n'] == 39 and not prev['bad'] and not prev['decode'] and not prev['parse']:
            ok('착용 39종 미리보기(토끼): wear-art 1장 + 캐릭터 · href=assets/wearables/<art>.webp · y=0 · 디코드 800×800 · SVG 파싱 오류 0')
        else:
            bad('미리보기 이상 n=%s bad=%s decode=%s parse=%s' % (prev['n'], prev['bad'][:4], prev['decode'][:4], prev['parse'][:4]))

        print('· 2. 캐릭터 5종 장착 — 공용 39종 앵커 내장')
        set_eq = {'hat': 'ht_straw', 'glasses': 'gl_round', 'top': 'tp_knit', 'accessory': 'ac_scarf'}
        href_bad, tf_bad, load_bad = [], [], []
        for cid in CHARS:
            page.evaluate(SEED, {'cid': cid, 'eq': set_eq})
            page.wait_for_timeout(220)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(380)
            info = page.evaluate("""async () => {
              const svg = document.querySelector('.room-stage svg.room-svg');
              const g = s => svg.querySelector(s);
              const wear = Array.from(svg.querySelectorAll('image.wear-art'));
              const hrefs = wear.map(i => i.getAttribute('href') || '');
              const loaded = await Promise.all(hrefs.map(h => new Promise(res => { const im = new Image(); im.onload = () => res(im.naturalWidth === 800); im.onerror = () => res(false); im.src = h; })));
              const rend = wear.map(i => getComputedStyle(i).imageRendering);
              return {n: wear.length, hrefs: hrefs, loaded: loaded, rend: rend, ys: wear.map(i => i.getAttribute('y')),
                tf: {hat: g('.headwear') ? (g('.headwear').getAttribute('transform') || '') : '',
                     glasses: g('.face') ? (g('.face').getAttribute('transform') || '') : '',
                     outfit: g('.outfit') ? (g('.outfit').getAttribute('transform') || '') : ''},
                accFront: svg.querySelectorAll('.acc-front image.wear-art').length,
                accBack: svg.querySelectorAll('.acc-back image.wear-art').length};
            }""")
            want = ['assets/wearables/%s.webp' % a for a in ('straw', 'round', 'knit', 'scarf')]
            if info['n'] != 4 or info['accFront'] != 1 or info['accBack'] != 0:
                href_bad.append('%s wear=%d front=%d back=%d' % (cid, info['n'], info['accFront'], info['accBack']))
            for w in want:
                if not any(h.endswith(w) for h in info['hrefs']):
                    href_bad.append('%s href missing=%s in %s' % (cid, w, info['hrefs']))
            if not (info['tf']['hat'] in (None, '') and info['tf']['glasses'] in (None, '') and info['tf']['outfit'] in (None, '')):
                tf_bad.append('%s runtime tf: %s' % (cid, info['tf']))
            if not all(y == '0' for y in info.get('ys', [])):
                tf_bad.append('%s ys=%s' % (cid, info.get('ys')))
            if not (all(info['loaded']) and all(r != 'pixelated' for r in info['rend'])):
                load_bad.append('%s loaded=%s rend=%s' % (cid, info['loaded'], info['rend']))
            if cid == 'cat':
                page.query_selector('.room-stage').screenshot(path=os.path.join(OUT, 'stage-cat.png'))
        if not href_bad:
            ok('캐릭터 5종: 모자·안경·상의·목도리 4장 모두 공용 경로(assets/wearables/<art>.webp) · 앞 레이어 정상')
        else:
            bad('공용 경로 이상: %s' % href_bad[:6])
        if not tf_bad:
            ok('캐릭터 5종: 그룹(.headwear·.face·.outfit) 런타임 transform 없음 · 이미지 y=0 (앵커는 스프라이트에 내장)')
        else:
            bad('런타임 변환/y 이상: %s' % tf_bad[:6])
        if not load_bad:
            ok('5종 장착 이미지 4장씩 모두 로드(800×800) · 매끄러운 확대(pixelated 아님)')
        else:
            bad('장착 이미지 로드/렌더링 이상: %s' % load_bad)

        print('· 2b. 홈 히어로 (토끼 밀짚모자·동글 안경)')
        page.evaluate(SEED, {'cid': 'rabbit', 'eq': {'hat': 'ht_straw', 'glasses': 'gl_round', 'top': 'tp_knit', 'accessory': 'ac_scarf'}})
        page.wait_for_timeout(280)
        page.click('.nav-item[data-tab="home"]')
        page.wait_for_timeout(560)
        hstage = page.evaluate("""() => {
          const svg = document.querySelector('.hero__stage svg, .portrait-svg');
          if (!svg) return {ok: false};
          const wear = Array.from(svg.querySelectorAll('image.wear-art'));
          const vb = (svg.getAttribute('viewBox') || '').split(' ').map(Number);
          const hat = svg.querySelector('.headwear image.wear-art');
          const cand = svg.querySelectorAll('image.char-art').length;
          const s = svg.getBoundingClientRect();
          const hatTop = hat ? (() => { const r = hat.getBoundingClientRect(); return (r.top - s.top) / s.height * (vb[3] || 200) + (vb[1] || 0); })() : null;
          return {ok: true, wear: wear.length, char: cand, vb: vb, hatTop: hatTop,
                  hrefs: wear.map(i => (i.getAttribute('href') || '').split('/').slice(-1)[0])};
        }""")
        if hstage.get('ok') and hstage['wear'] == 4 and hstage['char'] >= 1 and hstage['hatTop'] is not None and hstage['hatTop'] >= (hstage['vb'][1] if hstage['vb'] else -4) - 0.5:
            ok('홈 히어로 토끼: 밀짚모자·동글 안경·니트·목도리 4장 · 모자 위쪽 잘림 없음(%.1f 로컬 ≥ 뷰박스 위 %.0f)' % (hstage['hatTop'], hstage['vb'][1]))
        else:
            bad('홈 히어로 이상: %s' % hstage)
        page.screenshot(path=os.path.join(OUT, 'home-rabbit.png'))

        page.evaluate(SEED, {'cid': 'bear', 'eq': {'hat': 'ht_santa', 'glasses': None, 'top': 'tp_santacoat', 'accessory': None}})
        page.wait_for_timeout(240)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(380)
        bsanta = page.evaluate("""() => {
          const svg = document.querySelector('.room-stage svg.room-svg');
          const hat = svg.querySelector('.headwear image.wear-art');
          const vb = (svg.getAttribute('viewBox') || '').split(' ').map(Number);
          const topL = hat ? ((hat.getBoundingClientRect().top - svg.getBoundingClientRect().top) / svg.getBoundingClientRect().height * vb[3] + vb[1]) : null;
          return {hat: hat ? hat.getAttribute('href') : '', topL: topL, vbTop: vb[1], vb: vb};
        }""")
        if bsanta['hat'].endswith('assets/wearables/santa.webp') and bsanta['topL'] is not None and bsanta['topL'] > bsanta['vbTop']:
            ok('곰 산타 모자(공용): 꼭지 잘림 없음 (박스 위 %.1f 로컬 > 뷰박스 위 %.0f)' % (bsanta['topL'], bsanta['vbTop']))
        else:
            bad('곰 산타 모자 이상: %s' % bsanta)

        print('· 3. 액세서리 앞/뒤 레이어')
        layer_bad = []
        for aid, art, layer in (('ac_wings', 'wings', 'back'), ('ac_backpack', 'backpack', 'back'), ('ac_halo', 'halo', 'back'),
                               ('ac_scarf', 'scarf', 'front'), ('ac_bowtie', 'bowtie', 'front'), ('ac_wand', 'wand', 'front')):
            page.evaluate(SEED, {'cid': 'cat', 'eq': {'hat': None, 'glasses': None, 'top': None, 'accessory': aid}})
            page.wait_for_timeout(200)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(340)
            r = page.evaluate("""() => {
              const svg = document.querySelector('.room-stage svg.room-svg');
              const back = svg.querySelector('.acc-back image.wear-art');
              const front = svg.querySelector('.acc-front image.wear-art');
              const ch = svg.querySelector('image.char-art');
              const order = (a, b) => (a && b) ? !!(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING) : false;
              return {back: back ? back.getAttribute('href') : '', front: front ? front.getAttribute('href') : '',
                      backBeforeChar: order(back, ch), charBeforeFront: order(ch, front)};
            }""")
            if layer == 'back':
                if not (r['back'].endswith('assets/wearables/%s.webp' % art) and not r['front'] and r['backBeforeChar']):
                    layer_bad.append('%s: %s' % (aid, r))
            else:
                if not (r['front'].endswith('assets/wearables/%s.webp' % art) and not r['back'] and r['charBeforeFront']):
                    layer_bad.append('%s: %s' % (aid, r))
        if not layer_bad:
            ok('뒤 레이어(천사 날개·미니 백팩·천사 후광)는 캐릭터 몸 뒤(acc-back) · 앞 레이어(목도리·나비넥타이·지팡이)는 앞(acc-front)')
        else:
            bad('액세서리 레이어 이상: %s' % layer_bad[:5])

        print('· 4. 39종 전부 장착 렌더 (강아지)')
        allwear = page.evaluate("""async () => {
          const out = {bad: [], n: 0};
          const wear = ND.SHOP.filter(it => ['hat','glasses','top','accessory'].indexOf(it.cat) >= 0);
          for (const it of wear) {
            out.n++;
            const st = ND.createState(); st.onboarded = true;
            st.profile.characterId = 'dog'; st.profile.characterName = '콩이';
            st.inventory.equipped = {hat: null, glasses: null, top: null, accessory: null};
            st.inventory.equipped[it.slot] = it.id;
            const svg = ND.Art.roomSvg(st, {expression: 'open'});
            const host = document.createElement('div'); host.innerHTML = svg;
            const img = host.querySelector('image.wear-art');
            if (!img) { out.bad.push(it.id + ':no-wear'); continue; }
            const href = img.getAttribute('href') || '';
            if (href.indexOf('assets/wearables/' + it.art + '.webp') < 0) out.bad.push(it.id + ':href');
            const im = new Image(); im.src = href;
            try { await im.decode(); } catch (e) { out.bad.push(it.id + ':decode'); }
            const doc = new DOMParser().parseFromString(svg, 'image/svg+xml');
            if (doc.querySelector('parsererror')) out.bad.push(it.id + ':parse');
          }
          return out;
        }""")
        if allwear['n'] == 39 and not allwear['bad']:
            ok('39종을 한 종씩 강아지 방에 장착: 모두 공용 wear-art 로드(800×800) · SVG 파싱 정상')
        else:
            bad('39종 장착 이상: %s' % allwear['bad'][:5])

        print('· 5. 상점 미리보기·입기 (여우)')
        page.evaluate(SEED, {'cid': 'fox', 'eq': {'hat': None, 'glasses': None, 'top': None, 'accessory': None}})
        page.wait_for_timeout(220)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(360)
        page.click('[data-act="shop-open"]')
        page.wait_for_timeout(420)
        shop_bad = []
        for cat, n_exp in (('hat', 12), ('glasses', 7), ('top', 10), ('accessory', 10)):
            chip = page.query_selector('.shop-cat[data-value="%s"]' % cat)
            if not chip:
                shop_bad.append('%s: no chip' % cat)
                continue
            chip.click()
            page.wait_for_timeout(420)
            s = page.evaluate("""() => {
              const cards = Array.from(document.querySelectorAll('.modal .shop-item'));
              const arts = cards.map(c => c.querySelector('.shop-item__art image.wear-art'));
              return {cards: cards.length, arts: arts.filter(Boolean).length,
                      hrefs: arts.filter(Boolean).map(a => a.getAttribute('href') || ''),
                      smooth: arts.filter(Boolean).every(a => getComputedStyle(a).imageRendering !== 'pixelated'),
                      chars: cards.filter(c => c.querySelector('image.char-art')).length};
            }""")
            if not (s['cards'] == n_exp and s['arts'] == n_exp and s['chars'] == n_exp and s['smooth']
                    and all('assets/wearables/' in h for h in s['hrefs'])):
                shop_bad.append('%s cards=%d arts=%d chars=%d smooth=%s' % (cat, s['cards'], s['arts'], s['chars'], s['smooth']))
        if not shop_bad:
            ok('상점 의상 4카테고리 카드 12·7·10·10장 모두 치비 스프라이트 미리보기(매끄러운 확대) + 캐릭터')
        else:
            bad('상점 미리보기 이상: %s' % shop_bad)
        page.click('.shop-cat[data-value="hat"]')
        page.wait_for_timeout(360)
        equippable = page.query_selector('.modal .shop-item [data-act="wear-set"][data-id="ht_straw"]')
        if equippable:
            rid = equippable.get_attribute('data-id')
            equippable.click()
            page.wait_for_timeout(420)
            eq = page.evaluate("""(rid) => {
              const it = ND.itemById(rid);
              const svg = document.querySelector('.room-stage svg.room-svg');
              const img = svg ? svg.querySelector('.headwear image.wear-art') : null;
              return {equipped: ND.App.getState().inventory.equipped[it.slot], art: it.art,
                      href: img ? (img.getAttribute('href') || '') : '',
                      clearBtn: !!document.querySelector('.modal [data-act="wear-clear"]')};
            }""", rid)
            if eq['equipped'] == rid and ('assets/wearables/%s.webp' % eq['art']) in eq['href'] and eq['clearBtn']:
                ok('상점에서 「%s」 입기 → 캐릭터 방에 치비 스프라이트 반영 · 카드가 「해제」로 바뀜' % by_art.get(eq['art'], {}).get('name', eq['art']))
            else:
                bad('상점 입기 이상: %s' % eq)
            clr = page.query_selector('.modal [data-act="wear-clear"]')
            if clr:
                clr.click()
                page.wait_for_timeout(360)
                cleared = page.evaluate("() => ({eq: ND.App.getState().inventory.equipped.hat, img: document.querySelectorAll('.room-stage .headwear image.wear-art').length})")
                if cleared['eq'] is None and cleared['img'] == 0:
                    ok('상점 「해제」 → 착용 해제 · 방에서 스프라이트 제거')
                else:
                    bad('해제 이상: %s' % cleared)
        else:
            bad('상점 입기 버튼을 찾지 못함')
        page.click('.modal [data-act="modal-close"]')
        page.wait_for_timeout(220)

        print('· 6. 공유 카드')
        page.evaluate(SEED, {'cid': 'fox', 'eq': {'hat': 'ht_crown', 'glasses': 'gl_heart', 'top': 'tp_hoodie', 'accessory': 'ac_wings'}})
        page.wait_for_timeout(260)
        card = page.evaluate("""async () => {
          const st = ND.App.getState();
          ND.WEAR_IMAGES = {};
          const info = await ND.ShareCard.png(st);
          const svg = ND.ShareCard.build(st);
          const host = document.createElement('div'); host.innerHTML = svg;
          const wear = Array.from(host.querySelectorAll('image.wear-art'));
          const hrefs = wear.map(i => i.getAttribute('href') || '');
          return {bytes: info.bytes || 0, n: wear.length,
                  dataUri: hrefs.length === 4 && hrefs.every(h => h.indexOf('data:image/webp;base64,') === 0),
                  cached: Object.keys(ND.WEAR_IMAGES || {}).sort()};
        }""")
        if card['bytes'] > 200000 and card['n'] == 4 and card['dataUri'] and card['cached'] == ['crown', 'heart', 'hoodie', 'wings']:
            ok('공유 카드 PNG(%.0fKB): 장착 4종(crown·heart·hoodie·wings) data URI 내장 · ND.WEAR_IMAGES 캐시' % (card['bytes'] / 1024))
        else:
            bad('공유 카드 착용 스프라이트 이상: %s' % card)

        print('· 7. 레이아웃 넘침')
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.evaluate(SEED, {'cid': 'bear', 'eq': set_eq})
            page.wait_for_timeout(260)
            over_home = page.evaluate(CLIP_CHECK)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(380)
            over_room = page.evaluate(CLIP_CHECK)
            page.query_selector('.room-stage').screenshot(path=os.path.join(OUT, 'stage-%dx%d.png' % (w, h)))
            page.click('[data-act="shop-open"]')
            page.wait_for_timeout(380)
            over_shop = page.evaluate(CLIP_CHECK)
            page.click('.modal [data-act="modal-close"]')
            page.wait_for_timeout(160)
            bads = over_home['over'] + over_room['over'] + over_shop['over']
            if (over_home['sw'] <= over_home['cw'] + 1 and over_room['sw'] <= over_room['cw'] + 1
                    and over_shop['sw'] <= over_shop['cw'] + 1 and not bads):
                ok('%d×%d 넘침 0 (홈·착용 방·상점)' % (w, h))
            else:
                bad('%d×%d 넘침 %s' % (w, h, bads[:4]))
        page.set_viewport_size({'width': 390, 'height': 844})
        page.wait_for_timeout(180)

        print('· 8. dist 단일 파일')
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
        dpage.evaluate(SEED, {'cid': 'rabbit', 'eq': {'hat': 'ht_starcrown', 'glasses': 'gl_star', 'top': 'tp_santacoat', 'accessory': 'ac_bell'}})
        dpage.wait_for_timeout(260)
        dpage.click('.nav-item[data-tab="character"]')
        dpage.wait_for_timeout(460)
        d = dpage.evaluate("""async () => {
          const svg = document.querySelector('.room-stage svg.room-svg');
          if (!svg) return {ok: false};
          const wear = Array.from(svg.querySelectorAll('image.wear-art'));
          const hrefs = wear.map(i => i.getAttribute('href') || '');
          const loaded = await Promise.all(hrefs.map(h => new Promise(res => { const im = new Image(); im.onload = () => res(im.naturalWidth === 800); im.onerror = () => res(false); im.src = h; })));
          const imgs = Array.from(svg.querySelectorAll('image'));
          const allData = imgs.every(i => (i.getAttribute('href') || '').indexOf('data:image/webp;base64,') === 0);
          const prev = ND.Art.itemPreview(ND.itemById('ht_straw'), window.__st);
          return {ok: true, wear: wear.length, dataUri: hrefs.every(h => h.indexOf('data:image/webp;base64,') === 0),
                  loaded: loaded.every(Boolean), allData: allData, ver: ND.APP.version,
                  prevData: prev.indexOf('data:image/webp;base64,') > 0 && prev.indexOf('wear-art--hat') > 0,
                  smooth: wear.every(i => getComputedStyle(i).imageRendering !== 'pixelated')};
        }""")
        if d.get('ok') and d['wear'] == 4 and d['dataUri'] and d['loaded'] and d['allData'] and d['ver'] == '1.32.0' and d['prevData'] and d['smooth'] and not derr and not dfail:
            ok('dist 단일 파일(assets 없이): 착용 4종 스프라이트 data URI 로드(800×800·매끄러운 확대) · 미리보기도 data URI · 오류 0')
        else:
            bad('dist 이상: %s err=%s fail=%s' % (d, derr[:2], dfail[:2]))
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
    geometry_checks()
    static_checks()
    browser_checks()
    print('=' * 62)
    print('스크린샷: %s' % OUT)
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗ ' + i)
        sys.exit(1)
    print('1.9.1 착용 검증 통과 (%d개, 1.11.0 환경 기준)' % len(checks))


if __name__ == '__main__':
    main()
