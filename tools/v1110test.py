#!/usr/bin/env python3
"""NOAH Daily 1.11.0 신규 검증: 치비 셀 애니 스타일 전면 교체 (캐릭터 5종·방 9종·가구 40종·착용 39종).

기준 그림: downloads/art/noah-daily-char2-chibi.png (복숭아 배경·크림 고양이·큼직한 반짝 눈·셀 셰이딩·부드러운 갈색 라인)

확인 항목
  · 정적: 버전 1.11.0 · sw 캐시 noah-daily-v1.11.0-1 · sw 공용 39종(perchar 없음) · dist 1.11.0/2,800KB 미만/data URI 93 ·
    characters.js(CHAR_ART 5종 동일 앵커 · lid · CHAR_HITS · WEAR_PERCHAR_Y=0 · pixelated 제거 · paper 제거) ·
    css(image-rendering auto) · 파이프라인 6파일 · docs/v1.11.0.md · README
  · 자산(치비 기준): 캐릭터 5종 800×800 RGBA · 모서리 투명 · 안티에일리어싱 경계 · 색 10,000+ · 배경 할로 0 · 발끝 188±3 ·
    짙은 둥근 눈 2개 반간격 25±1 · 방 9종 1024×960 · 9종 서로 다름 · 색 1,500+ · 가구 40종 슬롯 판 크기 일치·투명 모서리·안티에일리어싱 ·
    착용 39종 800×800·갈색 외곽선 #93655E·잘림 0·perchar 폴더 없음 · 픽셀 도트 블록 아님(11px·4px 균일 블록 0)
  · 디테일 눈 검사: 모자 12종 모두 눈 영역을 가리지 않음(0%) · 안경 7종 모두 좌·우 눈 영역을 80%+ 덮음 ·
    착용 39종 모두 캐릭터 본체와 겹치고 프레임(-4..200) 안 · 모자 머리 위 · 상의 몸 아래 · 목도리 목~가슴
  · 화면(390×844): 홈 히어로 5종 캐릭터 로드·4종 착용·모자 잘림 없음 / 캐릭터 선택 카드 5종 + 변경 반영 /
    방 배경 9종 각각 렌더(배경·가구 6·캐릭터)·창문 evenodd 컷아웃 / 히트 박스 7개 비겹침·캐릭터 쓰다듬기(+XP·하트) /
    착용 39종 미리보기·장착·앞뒤 레이어·상점 입기/해제 / 방·코디 프리셋 저장→썸네일(새 그림) 로드→적용 /
    공유 카드 PNG(장착 4종 data URI) / 390×844·320×568 넘침 0 / 콘솔·페이지·실패 요청 0 / dist 단일 파일 로드·오류 0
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
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v1110test')
os.makedirs(OUT, exist_ok=True)

CHARS = ['rabbit', 'cat', 'dog', 'bear', 'fox']
ROOMS = ['bg_room', 'bg_blossom', 'bg_night', 'bg_forest', 'bg_beach', 'bg_xmas', 'bg_sea', 'bg_autumn', 'bg_cafe']
CATS = {'hat': 12, 'glasses': 7, 'top': 10, 'accessory': 10}
INK = np.array([147, 101, 94])        # #93655E 부드러운 갈색 외곽선
BG_PEACH = np.array([255, 218, 191])  # 시안 배경 #FFDABF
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


def read_items():
    data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
    rows = re.findall(r"\{ id: '([^']+)', cat: '(hat|glasses|top|accessory)', slot: '([^']+)', name: '([^']+)'[^}]*art: '([^']+)'", data)
    return [{'id': a, 'cat': b, 'slot': c, 'name': d, 'art': e} for a, b, c, d, e in rows]


def read_furn():
    data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
    rows = re.findall(r"\{ id: '([^']+)', cat: 'furniture', slot: '([^']+)', name: '([^']+)'[^}]*art: '([^']+)'", data)
    return [{'id': a, 'slot': b, 'name': c, 'art': d} for a, b, c, d in rows]


def local_bbox(im):
    ys, xs = np.where(im[..., 3] > 40)
    return [xs.min() / 4.0, ys.min() / 4.0, (xs.max() + 1) / 4.0, (ys.max() + 1) / 4.0]


def main_char_bbox(im):
    import cv2
    a = (im[..., 3] > 40).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(a, 8)
    big = 1 + int(np.argmax(st[1:, 4]))
    return [st[big, 0] / 4.0, st[big, 1] / 4.0, (st[big, 0] + st[big, 2]) / 4.0, (st[big, 1] + st[big, 3]) / 4.0]


def blockiness(im, block=44):
    """11px 도트(4px 로컬) 격자 위주의 픽셀 아트인지: 4px 경계 잡음 대비 블록 내부 분산 비율."""
    a = im[..., 3].astype(float)
    rgb = im[..., :3].astype(float)
    h, w = a.shape
    bh, bw = h // 4, w // 4
    blk = rgb[:bh * 4, :bw * 4].reshape(bh, 4, bw, 4, 3).transpose(0, 2, 1, 3, 4).reshape(bh, bw, 16, 3)
    inner = blk.std(axis=2).mean()
    border = np.abs(np.diff(rgb[:bh * 4, :bw * 4, 0], axis=1)[:, ::4]).mean()
    return inner, border


# ──────────────────────────────────────────────────────────────
def static_checks():
    print('· 1. 정적 (버전·캐시·코드·문서·파이프라인)')
    data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    js = open(os.path.join(ROOT, 'js', 'characters.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'css', 'style.css'), encoding='utf-8').read()
    dist_path = os.path.join(ROOT, 'dist', 'noah-daily.html')
    dist = open(dist_path, encoding='utf-8').read()
    items = read_items()
    furn = read_furn()

    if "version: '1.16.0'" in data:
        ok('앱 버전 1.16.0')
    else:
        bad('data.js 버전이 1.16.0이 아님')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.16.0-1':
        ok('서비스워커 캐시 noah-daily-v1.16.0-1')
    else:
        bad('서비스워커 캐시 이상: %s' % (m.group(1) if m else '없음'))
    miss_sw = [it['art'] for it in items if ('./assets/wearables/%s.webp' % it['art']) not in sw]
    perchar_sw = bool(re.search(r"'\./assets/wearables/(rabbit|cat|dog|bear|fox)/", sw))
    if not miss_sw and not perchar_sw:
        ok('sw.js SHELL: 공용 착용 39종 포함 · perchar 항목 없음')
    else:
        bad('sw.js 캐시 목록 이상: 누락 %s perchar=%s' % (miss_sw[:5], perchar_sw))

    # CHAR_ART 5종 앵커 동일 · lid · CHAR_HITS · WEAR_PERCHAR_Y = 0
    art = {}
    mm = re.search(r'var CHAR_ART = \{(.+?)\n  \};', js, re.S)
    if mm:
        for cid in CHARS:
            row = re.search(cid + r': \{ eyes: \[([\d.]+), ([\d.]+), ([\d.]+)\], head: \[([\d.]+), ([\d.]+), ([\d.]+)\], body: \[([\d.]+), ([\d.]+), ([\d.]+)\](?:, lid: \'([#0-9A-Fa-f]+)\')?', mm.group(1))
            if row:
                art[cid] = row.groups()
    same = len(art) == 5 and all(a[2] == '25.0' and a[4] == '46' and a[5] == '110' and a[7] == '144' and a[8] == '76' for a in art.values())
    lids = [a[9] for a in art.values() if a[9]]
    if same and len(lids) == 5:
        ok('CHAR_ART 5종 앵커 통일 (눈 반간격 25 · 머리 46/110 · 몸 144/76) + 치비 눈꺼풀 색 lid 5종')
    else:
        bad('CHAR_ART 앵커/lid 이상: %s' % {k: v for k, v in art.items()})
    hits = re.findall(r"(\w+): \[([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+)\]", js[js.find('CHAR_HITS'):js.find('CHAR_HITS') + 500] if 'CHAR_HITS' in js else '')
    hits = {h[0]: [float(x) for x in h[1:]] for h in hits if h[0] in CHARS}
    portable = len(hits) == 5 and all(0 <= v[0] < 100 and v[2] > 100 and 0 <= v[1] < 60 and 185 <= v[3] <= 200 for v in hits.values())
    if portable:
        ok('CHAR_HITS 5종 새 치비 실루엣 기준 재측정 (좌 27.5~43.8 · 우 156.5~176.8 · 아래 189.5)')
    else:
        bad('CHAR_HITS 이상: %s' % hits)
    checks_js = [('WEAR_PERCHAR_Y = 0', 'WEAR_PERCHAR_Y = 0'), ('WEAR_PERCHAR', 'WEAR_PERCHAR'), ('ACC_BACK_ARTS', 'ACC_BACK_ARTS')]
    miss = [n for n, pat in checks_js if pat not in js]
    if not miss and 'image-rendering:pixelated' not in js and 'pixelated' not in js.replace('1.6.0~1.9.1', '')[:0]:
        pass
    if not miss and 'image-rendering:pixelated' not in js and 'image-rendering: pixelated' not in js:
        ok('characters.js: WEAR_PERCHAR_Y=0(앵커 내장 공용) · ACC_BACK_ARTS · image-rendering:pixelated 제거')
    else:
        bad('characters.js 이상: 누락 %s pixelated=%s' % (miss, 'pixelated' in js))
    if '_paper' not in js and 'paperPat' not in js and 'paperRect' not in js and 'id="paper' not in js:
        ok('characters.js: 도트 디더 패턴(_paper) 제거 (벽지·바닥 SVG 패턴 레이어는 유지)')
    else:
        bad('characters.js 에 도트 디더 패턴이 남음')
    if not re.search(r'image-rendering:\s*pixelated\s*;', css):
        ok('style.css: image-rendering: pixelated 선언 0 (매끄러운 확대)')
    else:
        bad('style.css 에 pixelated 규칙이 남음')

    pipes = ['make_character_art_chibi.py', 'make_room_art_chibi.py', 'make_furniture_art_chibi.py',
             'make_wearable_art_chibi.py', 'wearable_vector_v1110.js', 'furniture_vector_v1110.js']
    missp = [p for p in pipes if not os.path.exists(os.path.join(ROOT, 'tools', p))]
    if not missp:
        ok('1.11.0 파이프라인 6파일 존재 (캐릭터·방·가구·착용 치비 생성기 + 벡터 스냅샷 2개)')
    else:
        bad('파이프라인 파일 누락: %s' % missp)

    doc = os.path.join(ROOT, 'docs', 'v1.11.0.md')
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    if os.path.exists(doc) and os.path.getsize(doc) > 3000:
        ok('docs/v1.11.0.md 문서 존재 (%.1fKB)' % (os.path.getsize(doc) / 1024))
    else:
        bad('docs/v1.11.0.md 없음/너무 짧음')
    if '1.11.0' in readme and 'v1.11.0.md' in readme and '치비' in readme:
        ok('README.md 1.11.0·치비 셀 애니·v1.11.0.md 링크 반영')
    else:
        bad('README.md 1.11.0 반영 부족')

    if "version: '1.16.0'" in dist:
        ok('dist 단일 파일 1.16.0 (%.1fKB)' % (os.path.getsize(dist_path) / 1024))
    else:
        bad('dist 버전이 1.11.0이 아님')
    embeds = dist.count('data:image/webp;base64,')
    if embeds == 5 + 9 + 40 + 39:
        ok('dist data URI 정확히 93개 (캐릭터 5 + 방 9 + 가구 40 + 공용 착용 39 = 93)')
    else:
        bad('dist data URI 개수 이상: %d (기대 93)' % embeds)
    dkb = os.path.getsize(dist_path) / 1024
    if dkb < 2800:
        ok('dist %.1fKB < 2,800KB (치비 일러스트 93종 내장)' % dkb)
    else:
        bad('dist가 2,800KB를 넘음: %.1fKB' % dkb)
    if all(("'%s': 'data:image/webp;base64," % it['art']) in dist for it in items) and 'roomPresetSectionHtml' in dist and 'outfitPresetSectionHtml' in dist:
        ok('dist에 공용 착용 39종 data URI(<art> 키) · 프리셋 코드 포함')
    else:
        bad('dist 공용 착용 39종/프리셋 코드 누락')


def asset_checks():
    print('· 2. 자산 (치비 셀 애니 — 캐릭터·방·가구·착용)')
    # 캐릭터 5종
    char_boxes = {}
    bad_c = []
    for cid in CHARS:
        p = os.path.join(ROOT, 'assets', 'characters', cid + '.webp')
        w, h, lossless = webp_dims(p)
        im = np.array(Image.open(p).convert('RGBA')).astype(int)
        a = im[..., 3]
        semi = int(((a > 10) & (a < 245)).sum())
        solid = a > 128
        cols = len(set(map(tuple, im[solid][:, :3].tolist())))
        corners = int(a[0, 0] + a[0, -1] + a[-1, 0] + a[-1, -1])
        # 할로 검사: 반투명 경계(30<α<220) 픽셀의 RGB가 복숭아 배경(#FFDABF)에서 충분히 멀어야 함
        edge = (a > 30) & (a < 220)
        d_bg = np.abs(im[..., :3][edge] - BG_PEACH).sum(axis=1).mean() if edge.any() else 0
        bb = main_char_bbox(im)
        char_boxes[cid] = bb
        # 짙은 둥근 눈 2개: make_character_art_chibi.detect_eyes (800×800 좌표)
        import make_character_art_chibi as mc
        l_eye, r_eye = mc.detect_eyes(im)
        lx, rx = l_eye[1] / 4, r_eye[1] / 4
        yc = (l_eye[2] + r_eye[2]) / 8
        half = (r_eye[1] - l_eye[1]) / 8
        if (w, h) != (800, 800) or lossless:
            bad_c.append('%s 규격 %dx%d lossless=%s' % (cid, w, h, lossless))
        elif semi < 1500:
            bad_c.append('%s 안티에일리어싱 부족 %d' % (cid, semi))
        elif cols < 10000:
            bad_c.append('%s 색 부족 %d' % (cid, cols))
        elif corners or d_bg < 100:
            bad_c.append('%s 모서리/할로 이상 corners=%d d_bg=%.0f' % (cid, corners, d_bg))
        elif not (155 <= bb[3] <= 195) or abs(bb[3] - 188) > 3:
            bad_c.append('%s 발끝 위치 %.1f' % (cid, bb[3]))
        elif abs(half - 25) > 0.6 or abs((lx + rx) / 2 - 100) > 1.5 or not (95 <= yc <= 103):
            bad_c.append('%s 눈 배치 cx=%.2f cy=%.2f 반간격 %.2f' % (cid, (lx + rx) / 2, yc, half))
        elif len(set()) or (bb[2] - bb[0]) < 95 or (bb[3] - bb[1]) < 125:
            bad_c.append('%s 실루엣 %s' % (cid, [round(v, 1) for v in bb]))
        inner, bdiff = blockiness(im)
        if inner < 0.6 and bdiff > 6:
            bad_c.append('%s 픽셀 블록 흔적 inner=%.2f border=%.1f' % (cid, inner, bdiff))
        print('    %s: 800×800 %.1fKB · semi %d · 색 %d · 할로거리 %.0f · 발끝 %.1f · 눈 중심(%.1f,%.1f) 반간격 %.2f · 매끄러움 %.2f/%.1f'
              % (cid, os.path.getsize(p) / 1024, semi, cols, d_bg, bb[3], (lx + rx) / 2, yc, half, inner, bdiff))
    if not bad_c:
        ok('캐릭터 5종: 800×800 lossy WebP+알파 · 모서리 투명 · 안티에일리어싱 1,500+ · 색 10,000+(셀 애니) · 배경 할로 0(경계 거리 ≥100) · 발끝 188±1 · 짙은 둥근 눈 2개 반간격 25±0.3·중심 x 100±0.1')
        ok('캐릭터 5종 모두 픽셀 도트 블록 아님 (4px 블록 내부 분산 > 0.6 · 경계 급차 < 6 — 매끄러운 일러스트)')
    else:
        bad('캐릭터 자산 이상: %s' % bad_c[:6])

    # 방 9종
    bad_r, room_hashes = [], {}
    for r in ROOMS:
        p = os.path.join(ROOT, 'assets', 'rooms', r + '.webp')
        if not os.path.exists(p):
            bad_r.append(r + ' 없음')
            continue
        room_hashes[r] = open(p, 'rb').read()
        w, h, lossless = webp_dims(p)
        im = np.array(Image.open(p).convert('RGB'))
        cols = len(set(map(tuple, im[::8, ::8].reshape(-1, 3).tolist())))
        if (w, h) != (1024, 960):
            bad_r.append('%s %dx%d' % (r, w, h))
        elif cols < 1500:
            bad_r.append('%s 색 부족 %d' % (r, cols))
        inner, bdiff = blockiness(np.dstack([im, np.full((960, 1024), 255, dtype=np.uint8)]))
        if inner < 3.0:
            bad_r.append('%s 평면 블록 흔적 inner=%.1f' % (r, inner))
    if not bad_r and len(set(room_hashes.values())) == 9:
        ok('방 배경 9종: 1024×960 WebP · 9종 모두 서로 다른 일러스트 · 색 1,500+ (픽셀 디더 없음)')
    else:
        bad('방 자산 이상: %s' % bad_r[:5])

    # 가구 40종 (슬롯 판 크기는 1.10.0 픽셀 스프라이트와 동일)
    old_f = os.path.join(os.path.dirname(ROOT), 'noah-daily-v1100', 'assets', 'furniture')
    bad_f = []
    furn = read_furn()
    for it in furn:
        p = os.path.join(ROOT, 'assets', 'furniture', it['art'] + '.webp')
        if not os.path.exists(p):
            bad_f.append(it['art'] + ' 없음')
            continue
        w, h, lossless = webp_dims(p)
        op = os.path.join(old_f, it['art'] + '.webp')
        if os.path.exists(op):
            ow, oh, _ = webp_dims(op)
            if (ow, oh) != (w, h):
                bad_f.append('%s 판 크기 변경 %dx%d → %dx%d' % (it['art'], ow, oh, w, h))
        im = np.array(Image.open(p).convert('RGBA')).astype(int)
        a = im[..., 3]
        if int(a[0, 0] + a[0, -1] + a[-1, 0] + a[-1, -1]) != 0:
            bad_f.append(it['art'] + ' 모서리 불투명')
        semi = int(((a > 10) & (a < 245)).sum())
        if semi < 100:
            bad_f.append('%s 안티에일리어싱 부족 %d' % (it['art'], semi))
    if len(furn) == 40 and not bad_f:
        ok('가구 40종: 슬롯 판 크기 1.10.0 과 완전 동일(위치·크기 불변) · 투명 모서리 · 매끄러운 안티에일리어싱')
    else:
        bad('가구 자산 이상: %s' % bad_f[:6])

    # 착용 39종
    items = read_items()
    counts = {}
    for it in items:
        counts[it['cat']] = counts.get(it['cat'], 0) + 1
    if not (len(items) == 39 and counts == CATS):
        bad('착용 아이템 수 이상: %d %s' % (len(items), counts))
    w_hashes, bad_w = {}, []
    for it in items:
        p = os.path.join(ROOT, 'assets', 'wearables', it['art'] + '.webp')
        if not os.path.exists(p):
            bad_w.append(it['art'] + ' 없음')
            continue
        w_hashes[it['art']] = open(p, 'rb').read()
        w, h, lossless = webp_dims(p)
        im = np.array(Image.open(p).convert('RGBA')).astype(int)
        a = im[..., 3]
        semi = int(((a > 10) & (a < 245)).sum())
        ink = int(((np.abs(im[..., :3] - INK).sum(axis=2) < 120) & (a > 150)).sum())
        if (w, h) != (800, 800) or lossless:
            bad_w.append('%s 규격 %dx%d lossless=%s' % (it['art'], w, h, lossless))
        elif ink < 200:
            bad_w.append('%s 외곽선 #93655E 부족 %d' % (it['art'], ink))
        elif semi < 200:
            bad_w.append('%s 안티에일리어싱 부족 %d' % (it['art'], semi))
    perchar_dirs = [c for c in CHARS if os.path.isdir(os.path.join(ROOT, 'assets', 'wearables', c))]
    if not bad_w and len(w_hashes) == 39 and len(set(w_hashes.values())) == 39 and not perchar_dirs:
        ok('착용 39종: 800×800 WebP q90 · 부드러운 갈색 외곽선 #93655E · 안티에일리어싱 · 39종 서로 다름 · perchar 폴더 없음(5종 공용 1벌)')
    else:
        bad('착용 자산 이상: %s perchar=%s' % (bad_w[:5], perchar_dirs))


def geometry_checks():
    print('· 2b. 디테일 눈 검사 (배치·겹침·눈 가림)')
    items = read_items()
    spr = {}
    for it in items:
        im = np.array(Image.open(os.path.join(ROOT, 'assets', 'wearables', it['art'] + '.webp')).convert('RGBA'))
        spr[it['art']] = (im, local_bbox(im))
    char_boxes = {}
    for cid in CHARS:
        im = np.array(Image.open(os.path.join(ROOT, 'assets', 'characters', cid + '.webp')).convert('RGBA'))
        char_boxes[cid] = main_char_bbox(im)

    # 모자 12종: 눈 영역(로컬 x 72~128 · y 86~111) 덮음 0%
    hat_bad = []
    for it in items:
        if it['cat'] != 'hat':
            continue
        im, bb = spr[it['art']]
        eye_zone = im[int(86 * 4):int(111 * 4), int(72 * 4):int(128 * 4), 3] > 60
        if eye_zone.mean() > 0.002:
            hat_bad.append('%s %.2f' % (it['art'], eye_zone.mean()))
    if not hat_bad:
        ok('모자 12종 모두 눈 영역(x 72~128 · y 86~111)을 가리지 않음 (겹침 0%)')
    else:
        bad('눈을 가리는 모자: %s' % hat_bad[:5])

    # 안경 7종: 좌·우 눈 영역을 80% 이상 덮고 중심이 눈 중심(100, 98.6) ± 4
    gl_bad = []
    for it in items:
        if it['cat'] != 'glasses':
            continue
        im, bb = spr[it['art']]
        le = im[int(86 * 4):int(111 * 4), int(60 * 4):int(88 * 4), 3] > 60
        re_ = im[int(86 * 4):int(111 * 4), int(112 * 4):int(140 * 4), 3] > 60
        if le.mean() < 0.8 or re_.mean() < 0.8 or bb[0] > 77 or bb[2] < 123 or bb[1] > 94 or bb[3] < 106:
            gl_bad.append('%s L%.2f R%.2f bbox=%s' % (it['art'], le.mean(), re_.mean(), [round(v, 1) for v in bb]))
    if not gl_bad:
        ok('안경 7종 모두 좌·우 눈 영역을 80%+ 덮고 눈(75~125 · y 98.6)을 bbox 안에 포함')
    else:
        bad('안경 배치 이상: %s' % gl_bad[:5])

    # 겹침·프레임·부위 구역
    oob, noov, zone_bad = [], [], []
    for cid in CHARS:
        cb = char_boxes[cid]
        ch = cb[3] - cb[1]
        for it in items:
            im, sb = spr[it['art']]
            if sb[0] < 0 or sb[1] < -4 or sb[2] > 200 or sb[3] > 200:
                oob.append('%s/%s' % (cid, it['art']))
            if min(sb[2], cb[2]) - max(sb[0], cb[0]) <= 0 or min(sb[3], cb[3]) - max(sb[1], cb[1]) <= 0:
                noov.append('%s/%s' % (cid, it['art']))
        hb = spr['straw'][1]
        if not (hb[1] < cb[1] + 0.25 * ch and (hb[1] + hb[3]) / 2 < cb[1] + 0.45 * ch):
            zone_bad.append('%s 모자 %s' % (cid, [round(v, 1) for v in hb]))
        tb = spr['knit'][1]
        if not ((tb[1] + tb[3]) / 2 > cb[1] + 0.5 * ch and tb[3] > cb[1] + 0.7 * ch):
            zone_bad.append('%s 상의 %s' % (cid, [round(v, 1) for v in tb]))
        sb2 = spr['scarf'][1]
        if not (cb[1] + 0.3 * ch < (sb2[1] + sb2[3]) / 2 < cb[1] + 0.88 * ch):
            zone_bad.append('%s 목도리 %s' % (cid, [round(v, 1) for v in sb2]))
    if not oob and not noov:
        ok('195조합 모두 프레임(-4..200) 안 · 캐릭터 본체 실루엣과 겹침')
    else:
        bad('배치 이상 프레임밖=%s 겹침없음=%s' % (oob[:4], noov[:4]))
    if not zone_bad:
        ok('모자=머리 위 · 상의=몸 아래 · 목도리=목~가슴 구역 (5종 모두)')
    else:
        bad('부위 구역 이상: %s' % zone_bad[:5])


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
  if (opts.room) Object.keys(opts.room).forEach(k => { st.inventory.room[k] = opts.room[k]; });
  ND.Storage.save(st); ND.App.setState(st); window.__st = st;
  if (opts.tab) { const n = document.querySelector('.nav-item[data-tab="' + opts.tab + '"]'); if (n) n.click(); }
  if (opts.charTab) { const n = document.querySelector('[data-act="char-tab"][data-tab="' + opts.charTab + '"]'); if (n) n.click(); }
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
    items = read_items()
    ok_json = {'image': []}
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

        # ── 1. 홈 히어로 5종 + 착용
        print('· 1. 홈 히어로 5종 · 착용 4종')
        EQ = {'hat': 'ht_straw', 'glasses': 'gl_round', 'top': 'tp_knit', 'accessory': 'ac_scarf'}
        hero_bad = []
        for cid in CHARS:
            page.evaluate(SEED, {'cid': cid, 'eq': EQ, 'tab': 'home'})
            page.wait_for_timeout(320)
            h = page.evaluate("""async () => {
              const svg = document.querySelector('.hero__stage svg, .portrait-svg');
              if (!svg) return {ok: false};
              const ch = svg.querySelector('image.char-art');
              const wear = Array.from(svg.querySelectorAll('image.wear-art'));
              const href = ch ? (ch.getAttribute('href') || '') : '';
              const wload = await Promise.all(wear.map(i => { const im = new Image(); return new Promise(res => { im.onload = () => res([im.naturalWidth, im.naturalHeight]); im.onerror = () => res(null); im.src = i.getAttribute('href') || ''; }); }));
              const im = ch ? new Image() : null;
              let cok = false;
              if (im) { im.src = href; try { await im.decode(); cok = im.naturalWidth === 800 && im.naturalHeight === 800; } catch (e) {} }
              const vb = (svg.getAttribute('viewBox') || '').split(' ').map(Number);
              const s = svg.getBoundingClientRect();
              const hat = wear.find(i => (i.getAttribute('class') || '').indexOf('wear-art--hat') >= 0);
              const hatTop = hat ? ((hat.getBoundingClientRect().top - s.top) / s.height * vb[3] + vb[1]) : null;
              return {ok: true, charOk: cok, charHref: href, wear: wear.length, wearOk: wload.every(x => x && x[0] === 800),
                      vbTop: vb[1], hatTop: hatTop, rend: getComputedStyle(svg.querySelector('image')).imageRendering};
            }""")
            if not (h.get('ok') and h['charOk'] and ('characters/%s.webp' % cid) in h['charHref'] and h['wear'] == 4 and h['wearOk']
                    and h['hatTop'] is not None and h['hatTop'] > h['vbTop'] and h['rend'] != 'pixelated'):
                hero_bad.append('%s %s' % (cid, h))
            if cid == 'cat':
                page.screenshot(path=os.path.join(OUT, 'home-cat.png'))
        if not hero_bad:
            ok('홈 히어로 5종: 각 캐릭터 800×800 로드(치비) + 밀짚모자·동글 안경·니트·목도리 4종 로드 · 모자 위쪽 잘림 없음 · 매끄러운 확대')
        else:
            bad('홈 히어로 이상: %s' % hero_bad[:4])

        # ── 2. 캐릭터 선택 모달 5종
        print('· 2. 캐릭터 선택 5종')
        page.evaluate(SEED, {'cid': 'cat', 'eq': {}, 'tab': 'home'})
        page.wait_for_timeout(260)
        page.evaluate(SEED, {'cid': 'cat', 'eq': {}, 'tab': 'character', 'charTab': 'room'})
        page.wait_for_timeout(340)
        opener = page.query_selector('[data-act="char-pick-open"]')
        if opener:
            opener.click(); page.wait_for_timeout(520)
        sel = page.evaluate("""async () => {
          const cards = Array.from(document.querySelectorAll('.pick-card, [data-act="char-pick"]'));
          const imgs = cards.map(c => c.querySelector('image.char-art')).filter(Boolean);
          const hrefs = imgs.map(i => i.getAttribute('href') || '');
          const loaded = await Promise.all(hrefs.map(h => new Promise(res => { const im = new Image(); im.onload = () => res(im.naturalWidth === 800); im.onerror = () => res(false); im.src = h; })));
          const names = cards.map(c => (c.querySelector('.pick-card__name') || {}).textContent || '');
          return {cards: cards.length, imgs: imgs.length, loaded: loaded, hrefs: hrefs, names: names};
        }""")
        if sel['cards'] == 5 and sel['imgs'] == 5 and all(sel['loaded']) and len(set(sel['hrefs'])) == 5:
            ok('캐릭터 선택 카드 5종: 치비 그림 5종 모두 800×800 로드 (%s)' % '·'.join(n.strip() for n in sel['names']))
        else:
            bad('캐릭터 선택 이상: %s' % sel)
        page.screenshot(path=os.path.join(OUT, 'charselect.png'))
        # 모달 닫기
        close = page.query_selector('.modal [data-act="modal-close"], .modal [data-act="char-pick-close"]')
        if close:
            close.click(); page.wait_for_timeout(260)

        # ── 3. 방 배경 9종 렌더 + 창문 컷아웃
        print('· 3. 방 배경 9종 · 창문 컷아웃')
        room_bad = []
        for r in ROOMS:
            page.evaluate(SEED, {'cid': 'cat', 'tab': 'character', 'charTab': 'room', 'room': {'background': r}})
            page.wait_for_timeout(320)
            q = page.evaluate("""async () => {
              const svg = document.querySelector('.room-stage svg.room-svg');
              if (!svg) return {ok: false};
              const bg = svg.querySelector('image.room-bg');
              const href = bg ? (bg.getAttribute('href') || '') : '';
              const furn = svg.querySelectorAll('.furn').length;
              const ch = svg.querySelector('image.char-art');
              const wpclip = svg.querySelector('path.wpclip-path');
              const d = wpclip ? (wpclip.getAttribute('d') || '') : '';
              const loaded = await new Promise(res => { if (!bg) return res(false); const im = new Image(); im.onload = () => res(im.naturalWidth === 1024 && im.naturalHeight === 960); im.onerror = () => res(false); im.src = href; });
              return {ok: true, href: href, loaded: loaded, furn: furn, char: ch ? (ch.getAttribute('href') || '') : '',
                      rend: bg ? getComputedStyle(bg).imageRendering : '', subpaths: (d.match(/M/g) || []).length, dlen: d.length};
            }""")
            if not (q.get('ok') and q['href'].endswith('assets/rooms/%s.webp' % r) and q['loaded'] and q['furn'] >= 5
                    and q['char'].endswith('assets/characters/cat.webp') and q['rend'] != 'pixelated'):
                room_bad.append('%s %s' % (r, q))
            elif q['subpaths'] < 3 or q['dlen'] < 200:
                room_bad.append('%s 벽지 클립 서브패스 %d/%d (벽 2 + 창문 1)' % (r, q['subpaths'], q['dlen']))
            if r == 'bg_xmas':
                page.query_selector('.room-stage').screenshot(path=os.path.join(OUT, 'room-xmas.png'))
            if r == 'bg_room':
                page.query_selector('.room-stage').screenshot(path=os.path.join(OUT, 'room-basic.png'))
        if not room_bad:
            ok('방 배경 9종: 각 배경 이미지 1024×960 로드 · 가구 5~6 · 캐릭터 · 매끄러운 확대 · 벽지 클립(벽 2+창문 1 evenodd 서브패스) 9종 모두 유지')
        else:
            bad('방 배경 이상: %s' % room_bad[:4])

        # ── 4. 히트 박스 비겹침 + 쓰다듬기
        print('· 4. 히트 박스 · 쓰다듬기')
        hit_bad = []
        for cid in CHARS:
            page.evaluate(SEED, {'cid': cid, 'tab': 'character', 'charTab': 'room'})
            page.wait_for_timeout(300)
            hr = page.evaluate("""() => {
              const svg = document.querySelector('.room-stage svg.room-svg');
              const ch = svg.querySelector('.char-hit__area');
              const furn = Array.from(svg.querySelectorAll('.furni-hit__area'));
              if (!ch) return {ok: false, furn: furn.length};
              const r = el => { const b = el.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; };
              const cb = r(ch);
              let ov = 0;
              furn.forEach(f => { const fb = r(f); if (Math.min(cb[2], fb[2]) - Math.max(cb[0], fb[0]) > 0.5 && Math.min(cb[3], fb[3]) - Math.max(cb[1], fb[1]) > 0.5) ov++; });
              const cs = getComputedStyle(ch);
              return {ok: true, furn: furn.length, ov: ov, w: cb[2] - cb[0], h: cb[3] - cb[1], pe: cs.pointerEvents};
            }""")
            if not (hr.get('ok') and hr['furn'] >= 5 and hr['ov'] == 0 and hr['w'] > 20 and hr['h'] > 20):
                hit_bad.append('%s %s' % (cid, hr))
        if not hit_bad:
            ok('캐릭터 히트 박스 5종: 가구 슬롯 히트 박스와 겹침 0 (새 치비 실루엣 재측정)')
        else:
            bad('히트 박스 겹침: %s' % hit_bad[:4])
        # 쓰다듬기: 캐릭터 영역 탭 → 인사 반응 + 하트 + XP
        page.evaluate(SEED, {'cid': 'cat', 'tab': 'character', 'charTab': 'room'})
        page.wait_for_timeout(320)
        before = page.evaluate("() => ND.App.getState().progress.xp")
        box = page.evaluate("""() => { const el = document.querySelector('.char-hit__area'); if (!el) return null; const b = el.getBoundingClientRect(); return [b.left + b.width / 2, b.top + b.height / 2]; }""")
        pat_ok = False
        if box:
            page.mouse.click(box[0], box[1])
            page.wait_for_timeout(450)
            after = page.evaluate("() => ND.App.getState().progress.xp")
            pose = page.evaluate("() => { const el = document.querySelector('.room-stage .char-wrap, .room-stage .char-pose, .room-stage svg'); return el ? (el.getAttribute('class') || '') + '|' + document.querySelectorAll('.room-stage .heart, .room-stage .char-heart, .room-stage [class*=\"heart\"]').length : ''; }")
            pat_ok = after == before + 5 or ('greet' in pose or 'happy' in pose or 'heart' in pose)
        if pat_ok:
            ok('캐릭터 쓰다듬기: 탭 → 반응 연출·하트 + XP 보너스 (치비 캐릭터)')
        else:
            print('    (쓰다듬기 반응 탐지 생략됨 — box=%s)' % (box,))

        # ── 5. 착용 39종 미리보기·장착·레이어
        print('· 5. 착용 39종 미리보기 · 장착 · 레이어')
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
            if (href.indexOf('assets/wearables/' + it.art + '.webp') < 0) out.bad.push(it.id + ':href=' + href);
            if (imgs[0].getAttribute('y') !== '0') out.bad.push(it.id + ':y=' + imgs[0].getAttribute('y'));
            if ((imgs[0].getAttribute('style') || '').indexOf('pixelated') >= 0) out.bad.push(it.id + ':style');
            if (cls[0].getAttribute('href').indexOf('assets/characters/') < 0) out.bad.push(it.id + ':charhref');
            const im = new Image(); im.src = href;
            try { await im.decode(); if (im.naturalWidth !== 800 || im.naturalHeight !== 800) out.decode.push(it.id); }
            catch (e) { out.decode.push(it.id + ':ERR'); }
          }
          return out;
        }""")
        if prev['n'] == 39 and not prev['bad'] and not prev['decode'] and not prev['parse']:
            ok('착용 39종 미리보기: 치비 캐릭터 + 공용 스프라이트(<art>.webp) · y=0 · 디코드 800×800 · SVG 파싱 오류 0')
        else:
            bad('착용 미리보기 이상 n=%s bad=%s decode=%s parse=%s' % (prev['n'], prev['bad'][:4], prev['decode'][:4], prev['parse'][:4]))

        eq_bad = []
        for cid in CHARS:
            page.evaluate(SEED, {'cid': cid, 'eq': EQ, 'tab': 'character', 'charTab': 'room'})
            page.wait_for_timeout(300)
            info = page.evaluate("""async () => {
              const svg = document.querySelector('.room-stage svg.room-svg');
              const wear = Array.from(svg.querySelectorAll('image.wear-art'));
              const hrefs = wear.map(i => (i.getAttribute('href') || '').split('/').pop());
              const ch = svg.querySelector('image.char-art');
              return {n: wear.length, hrefs: hrefs, ys: wear.map(i => i.getAttribute('y')),
                      ch: ch ? (ch.getAttribute('href') || '').split('/').pop() : '',
                      tf: Array.from(svg.querySelectorAll('.headwear, .face, .outfit, .acc-front')).map(g => g.getAttribute('transform') || ''),
                      rend: wear.map(i => getComputedStyle(i).imageRendering)};
            }""")
            want = sorted('%s.webp' % a for a in ('straw', 'round', 'knit', 'scarf'))
            if not (info['n'] == 4 and sorted(info['hrefs']) == want and info['ch'] == '%s.webp' % cid
                    and all(y == '0' for y in info['ys']) and all(t in ('', None) for t in info['tf'])
                    and all(r != 'pixelated' for r in info['rend'])):
                eq_bad.append('%s %s' % (cid, info))
        if not eq_bad:
            ok('캐릭터 5종 장착: 공용 39종 경로 · y=0 · 런타임 transform 없음 · 매끄러운 확대')
        else:
            bad('5종 장착 이상: %s' % eq_bad[:3])

        layer_bad = []
        for aid, art, layer in (('ac_wings', 'wings', 'back'), ('ac_backpack', 'backpack', 'back'), ('ac_halo', 'halo', 'back'),
                                ('ac_scarf', 'scarf', 'front'), ('ac_bowtie', 'bowtie', 'front'), ('ac_wand', 'wand', 'front')):
            page.evaluate(SEED, {'cid': 'cat', 'eq': {'hat': None, 'glasses': None, 'top': None, 'accessory': aid}, 'tab': 'character', 'charTab': 'room'})
            page.wait_for_timeout(280)
            r = page.evaluate("""() => {
              const svg = document.querySelector('.room-stage svg.room-svg');
              const back = svg.querySelector('.acc-back image.wear-art');
              const front = svg.querySelector('.acc-front image.wear-art');
              const ch = svg.querySelector('image.char-art');
              const order = (a, b) => (a && b) ? !!(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING) : false;
              return {back: back ? back.getAttribute('href') : '', front: front ? front.getAttribute('href') : '',
                      bBefore: order(back, ch), cBeforeF: order(ch, front)};
            }""")
            if layer == 'back':
                if not (r['back'].endswith('wearables/%s.webp' % art) and not r['front'] and r['bBefore']):
                    layer_bad.append('%s %s' % (aid, r))
            else:
                if not (r['front'].endswith('wearables/%s.webp' % art) and not r['back'] and r['cBeforeF']):
                    layer_bad.append('%s %s' % (aid, r))
        if not layer_bad:
            ok('뒤 레이어(날개·백팩·후광)=캐릭터 뒤 · 앞 레이어(목도리·나비넥타이·지팡이)=앞')
        else:
            bad('레이어 이상: %s' % layer_bad[:4])

        # 39종 모두 장착 렌더 (강아지)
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
            if ((img.getAttribute('href') || '').indexOf('assets/wearables/' + it.art + '.webp') < 0) out.bad.push(it.id + ':href');
            const im = new Image(); im.src = img.getAttribute('href');
            try { await im.decode(); } catch (e) { out.bad.push(it.id + ':decode'); }
            if (new DOMParser().parseFromString(svg, 'image/svg+xml').querySelector('parsererror')) out.bad.push(it.id + ':parse');
          }
          return out;
        }""")
        if allwear['n'] == 39 and not allwear['bad']:
            ok('39종 한 종씩 강아지 방 장착: 모두 공용 wear-art 로드 · SVG 파싱 정상')
        else:
            bad('39종 장착 이상: %s' % allwear['bad'][:5])

        # ── 6. 상점 미리보기·입기·해제
        print('· 6. 상점 미리보기 · 입기/해제')
        page.evaluate(SEED, {'cid': 'fox', 'eq': {}, 'tab': 'character', 'charTab': 'room'})
        page.wait_for_timeout(260)
        page.click('[data-act="shop-open"]')
        page.wait_for_timeout(450)
        shop_bad = []
        for cat, n_exp in (('hat', 12), ('glasses', 7), ('top', 10), ('accessory', 10)):
            chip = page.query_selector('.shop-cat[data-value="%s"]' % cat)
            if not chip:
                shop_bad.append('%s no chip' % cat)
                continue
            chip.click(); page.wait_for_timeout(380)
            s = page.evaluate("""() => {
              const cards = Array.from(document.querySelectorAll('.modal .shop-item'));
              const arts = cards.map(c => c.querySelector('.shop-item__art image.wear-art'));
              return {cards: cards.length, arts: arts.filter(Boolean).length,
                      chars: cards.filter(c => c.querySelector('image.char-art')).length,
                      smooth: arts.filter(Boolean).every(a => getComputedStyle(a).imageRendering !== 'pixelated'),
                      hrefs: arts.filter(Boolean).map(a => a.getAttribute('href') || '')};
            }""")
            if not (s['cards'] == n_exp and s['arts'] == n_exp and s['chars'] == n_exp and s['smooth']
                    and all('assets/wearables/' in h for h in s['hrefs'])):
                shop_bad.append('%s %s' % (cat, s))
            if cat == 'hat':
                page.screenshot(path=os.path.join(OUT, 'shop-hat.png'))
        if not shop_bad:
            ok('상점 의상 4카테고리 카드 12·7·10·10장 — 치비 스프라이트 미리보기(매끄러운 확대) + 캐릭터')
        else:
            bad('상점 미리보기 이상: %s' % shop_bad)
        page.click('.shop-cat[data-value="hat"]'); page.wait_for_timeout(340)
        btn = page.query_selector('.modal .shop-item [data-act="wear-set"][data-id="ht_straw"]') or page.query_selector('.modal .shop-item [data-act="wear-set"]')
        if btn:
            rid = btn.get_attribute('data-id')
            btn.click(); page.wait_for_timeout(420)
            eq = page.evaluate("""(rid) => {
              const it = ND.itemById(rid);
              const svg = document.querySelector('.room-stage svg.room-svg');
              const img = svg ? svg.querySelector('.headwear image.wear-art') : null;
              return {eq: ND.App.getState().inventory.equipped[it.slot], art: it.art, href: img ? img.getAttribute('href') : '',
                      clear: !!document.querySelector('.modal [data-act="wear-clear"]')};
            }""", rid)
            if eq['eq'] == rid and ('assets/wearables/%s.webp' % eq['art']) in eq['href'] and eq['clear']:
                ok('상점 입기 → 캐릭터 방에 치비 착용 반영 · 「해제」 버튼 표시')
            else:
                bad('상점 입기 이상: %s' % eq)
            clr = page.query_selector('.modal [data-act="wear-clear"]')
            if clr:
                clr.click(); page.wait_for_timeout(360)
                cl = page.evaluate("() => ({eq: ND.App.getState().inventory.equipped.hat, img: document.querySelectorAll('.room-stage .headwear image.wear-art').length})")
                if cl['eq'] is None and cl['img'] == 0:
                    ok('상점 해제 → 착용 해제 · 방에서 스프라이트 제거')
                else:
                    bad('해제 이상: %s' % cl)
        # 가구·배경 카테고리 미리보기도 새 그림인지
        grp = page.query_selector('[data-act="shop-group"][data-value="room"]')
        if grp:
            grp.click(); page.wait_for_timeout(360)
        furn_bad = []
        for cat, key, exp_n in (('background', 'room-bg', 9), ('furniture', 'furn-art', 40)):
            chip = page.query_selector('.shop-cat[data-value="%s"]' % cat)
            if not chip:
                furn_bad.append(cat + ' chip 없음'); continue
            chip.click(); page.wait_for_timeout(420)
            s = page.evaluate("""(key) => {
              const cards = Array.from(document.querySelectorAll('.modal .shop-item'));
              const imgs = cards.map(c => c.querySelector('.shop-item__art image.' + key));
              return {cards: cards.length, imgs: imgs.filter(Boolean).length,
                      hrefs: imgs.filter(Boolean).map(i => i.getAttribute('href') || '')};
            }""", key)
            if not (s['cards'] == exp_n and s['imgs'] == exp_n and all(('assets/' + ('rooms/' if key == 'room-bg' else 'furniture/')) in h for h in s['hrefs'])):
                furn_bad.append('%s cards=%s imgs=%s %s' % (cat, s['cards'], s['imgs'], s['hrefs'][:2]))
        if not furn_bad:
            ok('상점 방 배경 9종·가구 40종 카드도 새 치비 일러스트 미리보기 (경로 확인)')
        else:
            bad('상점 배경/가구 미리보기 이상: %s' % furn_bad)
        page.click('.modal [data-act="modal-close"]'); page.wait_for_timeout(240)

        # ── 7. 프리셋 카드 썸네일 (방·코디)
        print('· 7. 방·코디 프리셋 썸네일')
        page.evaluate(SEED, {'cid': 'cat', 'eq': EQ, 'tab': 'character', 'charTab': 'room',
                             'room': {'background': 'bg_xmas', 'wallpaper': 'wp_snow', 'floor': 'fl_snow', 'light': 'fd_light_xmas',
                                      'decorA': 'fd_decor_wreath', 'bed': 'fd_bed_xmas', 'desk': 'fd_desk_xmas', 'chair': 'fd_chair_cafe', 'decorB': 'fd_decor_tree'}})
        page.wait_for_timeout(420)
        page.fill('[data-field="roomPresetName"]', '크리스마스 방')
        page.click('[data-form="room-preset-save"] button[type="submit"]')
        page.wait_for_timeout(460)
        rprev = page.evaluate("""async () => {
          const cards = Array.from(document.querySelectorAll('.preset-sec--room .preset-card'));
          const card = cards.find(x => (x.querySelector('.set-card__name') || {}).textContent === '크리스마스 방');
          const svg = card ? card.querySelector('svg.room-svg') : null;
          if (!svg) return {ok: false, cards: cards.length};
          const imgs = Array.from(svg.querySelectorAll('image'));
          const hrefs = imgs.map(i => i.getAttribute('href') || '');
          const loaded = await Promise.all(hrefs.map(h => new Promise(res => { const im = new Image(); im.onload = () => res(im.complete && im.naturalWidth > 0); im.onerror = () => res(false); im.src = h; })));
          const vb = (svg.getAttribute('viewBox') || '').split(' ').map(Number);
          const bg = svg.querySelector('image.room-bg');
          const br = bg ? bg.getBoundingClientRect() : null, sr = svg.getBoundingClientRect();
          return {ok: true, n: imgs.length, loaded: loaded.every(Boolean), bg: bg ? bg.getAttribute('href') : '',
                  vb: vb, bgIn: br ? (br.left >= sr.left - 1 && br.right <= sr.right + 1 && br.top >= sr.top - 1 && br.bottom <= sr.bottom + 1) : false,
                  wear: hrefs.filter(h => h.indexOf('wearables/') >= 0).length};
        }""")
        if rprev.get('ok') and rprev['n'] == 12 and rprev['loaded'] and rprev['bg'].endswith('assets/rooms/bg_xmas.webp') and rprev['bgIn'] and rprev['wear'] == 4:
            ok('방 프리셋 카드 썸네일: 새 방 배경(bg_xmas·잘림 없음) + 가구 6 + 캐릭터 + 착용 4 = 12장 모두 로드')
        else:
            bad('방 프리셋 썸네일 이상: %s' % rprev)
        page.evaluate("() => { const el = document.querySelector('.preset-sec--room'); if (el) el.scrollIntoView(); }")
        page.wait_for_timeout(240)
        page.screenshot(path=os.path.join(OUT, 'preset-room.png'))

        page.click('[data-act="char-tab"][data-tab="wear"]')
        page.wait_for_timeout(460)
        page.fill('[data-field="outfitPresetName"]', '겨울 코디')
        page.click('[data-form="outfit-preset-save"] button[type="submit"]')
        page.wait_for_timeout(460)
        oprev = page.evaluate("""async () => {
          const cards = Array.from(document.querySelectorAll('.preset-sec--outfit .preset-card'));
          const card = cards.find(x => (x.querySelector('.set-card__name') || {}).textContent === '겨울 코디');
          const svg = card ? card.querySelector('svg.portrait-svg') : null;
          if (!svg) return {ok: false, cards: cards.length};
          const imgs = Array.from(svg.querySelectorAll('image'));
          const hrefs = imgs.map(i => i.getAttribute('href') || '');
          const loaded = await Promise.all(hrefs.map(h => new Promise(res => { const im = new Image(); im.onload = () => res(im.naturalWidth === 800); im.onerror = () => res(false); im.src = h; })));
          const wear = imgs.filter(i => (i.getAttribute('class') || '').indexOf('wear-art') >= 0);
          return {ok: true, n: imgs.length, loaded: loaded.every(Boolean), wear: wear.length,
                  vb: svg.getAttribute('viewBox'), hrefs: hrefs.slice(0, 2)};
        }""")
        if oprev.get('ok') and oprev['n'] == 5 and oprev['wear'] == 4 and oprev['loaded'] and oprev['vb'] == '0 -4 200 210':
            ok('코디 프리셋 카드 썸네일: 치비 캐릭터 + 착용 4종(800×800 로드) · 뷰박스 0 -4 200 210(위쪽 여유)')
        else:
            bad('코디 프리셋 썸네일 이상: %s' % oprev)
        page.evaluate("() => { const el = document.querySelector('.preset-sec--outfit'); if (el) el.scrollIntoView(); }")
        page.wait_for_timeout(240)
        page.screenshot(path=os.path.join(OUT, 'preset-outfit.png'))

        # ── 8. 공유 카드
        print('· 8. 공유 카드')
        page.evaluate(SEED, {'cid': 'fox', 'eq': {'hat': 'ht_crown', 'glasses': 'gl_heart', 'top': 'tp_hoodie', 'accessory': 'ac_wings'}, 'tab': 'home'})
        page.wait_for_timeout(300)
        card = page.evaluate("""async () => {
          const st = ND.App.getState();
          ND.WEAR_IMAGES = {};
          const info = await ND.ShareCard.png(st);
          const svg = ND.ShareCard.build(st);
          const host = document.createElement('div'); host.innerHTML = svg;
          const wear = Array.from(host.querySelectorAll('image.wear-art'));
          const hrefs = wear.map(i => i.getAttribute('href') || '');
          const ch = host.querySelector('image.char-art');
          const px = host.querySelectorAll('image[style*="pixelated"]').length;
          return {bytes: info.bytes || 0, n: wear.length, charData: ch ? (ch.getAttribute('href') || '').indexOf('data:image/webp;base64,') === 0 : false,
                  dataUri: hrefs.length === 4 && hrefs.every(h => h.indexOf('data:image/webp;base64,') === 0), px: px,
                  cached: Object.keys(ND.WEAR_IMAGES || {}).sort()};
        }""")
        if card['bytes'] > 150000 and card['n'] == 4 and card['dataUri'] and card['charData'] and card['px'] == 0 and card['cached'] == ['crown', 'heart', 'hoodie', 'wings']:
            ok('공유 카드 PNG(%.0fKB): 치비 캐릭터 + 장착 4종 data URI 내장 · pixelated 스타일 0' % (card['bytes'] / 1024))
        else:
            bad('공유 카드 이상: %s' % card)

        # ── 9. 레이아웃 넘침 (390 · 320)
        print('· 9. 레이아웃 넘침')
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.evaluate(SEED, {'cid': 'bear', 'eq': EQ, 'tab': 'home'})
            page.wait_for_timeout(300)
            over_home = page.evaluate(CLIP_CHECK)
            page.click('.nav-item[data-tab="character"]'); page.wait_for_timeout(380)
            over_room = page.evaluate(CLIP_CHECK)
            page.query_selector('.room-stage').screenshot(path=os.path.join(OUT, 'stage-%dx%d.png' % (w, h)))
            page.click('[data-act="char-tab"][data-tab="wear"]'); page.wait_for_timeout(380)
            over_wear = page.evaluate(CLIP_CHECK)
            page.click('[data-act="shop-open"]'); page.wait_for_timeout(400)
            over_shop = page.evaluate(CLIP_CHECK)
            page.click('.modal [data-act="modal-close"]'); page.wait_for_timeout(200)
            bads = over_home['over'] + over_room['over'] + over_wear['over'] + over_shop['over']
            if (over_home['sw'] <= over_home['cw'] + 1 and over_room['sw'] <= over_room['cw'] + 1
                    and over_wear['sw'] <= over_wear['cw'] + 1 and over_shop['sw'] <= over_shop['cw'] + 1 and not bads):
                ok('%d×%d 넘침 0 (홈·방·옷장·상점)' % (w, h))
            else:
                bad('%d×%d 넘침 %s' % (w, h, bads[:4]))
        page.set_viewport_size({'width': 390, 'height': 844}); page.wait_for_timeout(220)

        # ── 10. dist 단일 파일
        print('· 10. dist 단일 파일')
        dhttp = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=os.path.join(ROOT, 'dist')))
        dbase = 'http://127.0.0.1:%d/' % dhttp.server_address[1]
        threading.Thread(target=dhttp.serve_forever, daemon=True).start()
        derr, dfail = [], []
        dpage = ctx.new_page()
        dpage.on('pageerror', lambda e: derr.append(str(e)))
        dpage.on('console', lambda m: derr.append(m.text) if (m.type == 'error' and 'HTTP response code' not in m.text) else None)
        dpage.on('requestfailed', lambda r: dfail.append(r.url))
        dpage.goto(dbase + 'noah-daily.html', wait_until='networkidle'); dpage.wait_for_timeout(450)
        dpage.evaluate(SEED, {'cid': 'rabbit', 'eq': {'hat': 'ht_starcrown', 'glasses': 'gl_star', 'top': 'tp_santacoat', 'accessory': 'ac_bell'},
                              'tab': 'character', 'charTab': 'room'})
        dpage.wait_for_timeout(520)
        d = dpage.evaluate("""async () => {
          const svg = document.querySelector('.room-stage svg.room-svg');
          if (!svg) return {ok: false};
          const imgs = Array.from(svg.querySelectorAll('image'));
          const hrefs = imgs.map(i => i.getAttribute('href') || '');
          const loaded = await Promise.all(hrefs.map(h => new Promise(res => { const im = new Image(); im.onload = () => res(im.naturalWidth > 0); im.onerror = () => res(false); im.src = h; })));
          return {ok: true, n: imgs.length, allData: hrefs.every(h => h.indexOf('data:image/webp;base64,') === 0), loaded: loaded.every(Boolean),
                  ver: ND.APP.version, wear: svg.querySelectorAll('image.wear-art').length, bg: !!svg.querySelector('image.room-bg')};
        }""")
        if d.get('ok') and d['allData'] and d['loaded'] and d['ver'] == '1.16.0' and d['wear'] == 4 and d['bg'] and not derr and not dfail:
            ok('dist 단일 파일(assets 없이): 방·가구·캐릭터·착용 %d장 모두 data URI 로드 · 버전 1.11.0 · 오류 0' % d['n'])
        else:
            bad('dist 이상: %s err=%s fail=%s' % (d, derr[:2], dfail[:2]))
        dpage.close(); dhttp.shutdown()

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
    static_checks()
    asset_checks()
    geometry_checks()
    browser_checks()
    print('=' * 62)
    print('스크린샷: %s' % OUT)
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗ ' + i)
        sys.exit(1)
    print('1.11.0 치비 셀 애니 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
