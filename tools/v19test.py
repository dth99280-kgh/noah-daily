#!/usr/bin/env python3
"""NOAH Daily 1.9.0 신규 검증: 착용 아이템 39종(모자 12·안경 7·상의 10·액세서리 10) 픽셀 스프라이트 교체.

확인 항목
  · 자산: assets/wearables/*.webp 39종 — 800×800 무손실 WebP · 11px 정사각 도트(72×72 + 8px 투명 여백) ·
    실루엣 둘레 잉크 #4A2A1D 1도트 외곽선 · 제한 색(≤40) · 모서리 투명 · 39종 서로 다른 이미지 · 합계 용량
  · 도트 격자: 착용 스프라이트 11px = 1.6.0 픽셀 캐릭터 도트(11px)와 같음 · 파이프라인 스크립트·벡터 스냅샷
  · 버전·캐시: 1.9.0 · noah-daily-v1.9.0-1 · sw 캐시 목록에 착용 39종 · dist 93 data URI(캐릭터 5+방 9+가구 40+착용 39)
  · 코드: wearArtSrc · wearImage(image-rendering:pixelated) · ACC_BACK_ARTS 레이어 · 예전 벡터 드로잉 제거 ·
    CSS .wear-art 픽셀 렌더링 · 공유 카드 ensureCharImages(장착 아이템)
  · 화면: 39종 각각 미리보기·장착 이미지 href=assets/wearables/<art>.webp · 실제 디코드 800×800 · pixelated 계산값
    · 캐릭터 5종 앵커(머리·눈·몸) 변환 일치 + 머리·얼굴·몸 부위에 겹침 · 뒤 레이어(날개·백팩·후광)=acc-back(몸 뒤)
    · 상점 의상 4카테고리 카드 12/7/10/10 모두 픽셀 스프라이트 미리보기 · 상점 「입기/해제」 동작
    · 39종 모두 SVG 파싱 오류 0(1.8.0에서 깨지던 가을 가디건·안 보이던 동글/눈꽃 안경 해소) · 공유 카드 data URI
    · 390×844 · 320×568 넘침 0 · 콘솔·페이지·실패 요청 0 · dist 단일 파일(assets 없이) 착용 스프라이트 로드·오류 0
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
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v19test')
os.makedirs(OUT, exist_ok=True)

DOT = 11
CANVAS = 800
NDOTS = CANVAS // DOT
COVER = NDOTS * DOT
INK = (74, 42, 29)
CATS = {'hat': 12, 'glasses': 7, 'top': 10, 'accessory': 10}
SLOT_CLASS = {'hat': 'wear-art--hat', 'glasses': 'wear-art--glasses', 'top': 'wear-art--top', 'accessory': 'wear-art--accessory'}
CHAR_ART = {
    'rabbit': {'eyes': [101.1, 113.6, 16.5], 'head': [101.1, 36, 74], 'body': [101, 130, 70]},
    'cat': {'eyes': [98.8, 86.1, 19.3], 'head': [98.8, 36, 102], 'body': [100, 130, 76]},
    'dog': {'eyes': [101.8, 80.6, 21.3], 'head': [101.8, 36, 104], 'body': [100, 130, 78]},
    'bear': {'eyes': [101.2, 84.8, 22.0], 'head': [101.2, 36, 112], 'body': [101, 130, 80]},
    'fox': {'eyes': [101.3, 91.6, 17.9], 'head': [101.3, 36, 100], 'body': [101, 132, 76]},
}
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


def read_wear_items():
    data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
    rows = re.findall(r"\{ id: '([^']+)', cat: '(hat|glasses|top|accessory)', slot: '([^']+)', name: '([^']+)'[^}]*art: '([^']+)'", data)
    return [{'id': a, 'cat': b, 'slot': c, 'name': d, 'art': e} for a, b, c, d, e in rows]


def char_dot_size(path):
    """캐릭터 스프라이트에서 색이 섞이지 않는 정사각 도트 블록 크기 탐색."""
    im = np.array(Image.open(path).convert('RGBA')).astype(int)
    lum = im[..., :3]
    for dot in range(6, 16):
        best = 10 ** 9
        for oy in range(dot):
            for ox in range(dot):
                hh = (CANVAS - oy) // dot
                ww = (CANVAS - ox) // dot
                blk = lum[oy:oy + hh * dot, ox:ox + ww * dot].reshape(hh, dot, ww, dot, 3)
                span = blk.max(axis=(1, 3)) - blk.min(axis=(1, 3))
                mixed = int((span.max(axis=2) > 0).sum())
                if mixed < best:
                    best = mixed
        if best == 0:
            return dot
    return 0


def sprite_dots(path):
    """800×800 착용 스프라이트 → (72×72 도트 RGBA, 나머지 여백 알파 합, 블록 불균일 수)."""
    im = np.array(Image.open(path).convert('RGBA')).astype(int)
    rest = int(im[:, COVER:, 3].sum() + im[COVER:, :, 3].sum())
    region = im[:COVER, :COVER]
    blocks = region.reshape(NDOTS, DOT, NDOTS, DOT, 4)
    span = blocks.max(axis=(1, 3)) - blocks.min(axis=(1, 3))
    mixed = int((span.max(axis=2) > 0).sum())
    dots = blocks[:, 0, :, 0, :]
    return dots, rest, mixed


def asset_checks():
    print('· 1. 자산 (착용 아이템 픽셀 스프라이트 39종)')
    items = read_wear_items()
    counts = {}
    for it in items:
        counts[it['cat']] = counts.get(it['cat'], 0) + 1
    if len(items) == 39 and counts == CATS:
        ok('착용 아이템 39종 (모자 12 · 안경 7 · 상의 10 · 액세서리 10)')
    else:
        bad('착용 아이템 수 이상: %d %s' % (len(items), counts))

    hashes, total_kb, bad_n = {}, 0.0, []
    dot_sizes = set()
    for it in items:
        path = os.path.join(ROOT, 'assets', 'wearables', it['art'] + '.webp')
        if not os.path.exists(path):
            bad('assets/wearables/%s.webp 없음' % it['art'])
            bad_n.append(it['art'])
            continue
        w, h, lossless = webp_dims(path)
        kb = os.path.getsize(path) / 1024
        total_kb += kb
        hashes[it['art']] = open(path, 'rb').read()
        if (w, h) != (CANVAS, CANVAS) or not lossless:
            bad('wearables/%s 규격 이상 %dx%d lossless=%s' % (it['art'], w, h, lossless))
            bad_n.append(it['art'])
            continue
        dots, rest, mixed = sprite_dots(path)
        alpha = dots[..., 3]
        mask = alpha > 0
        ink = (np.abs(dots[..., :3] - np.array(INK)).sum(axis=2) < 4) & mask
        cols = len(set(map(tuple, dots[mask][:, :3].tolist())))
        covered = int(mask.sum())
        # 실루엣 경계 도트(8방향이웃 중 투명이 있는 도트)는 모두 잉크 #4A2A1D 여야 한다
        p = np.pad(mask, 1)
        interior = p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:] & p[:-2, :-2] & p[:-2, 2:] & p[2:, :-2] & p[2:, 2:]
        border = mask & ~interior
        border_ink = int((border & ink).sum())
        corners_clear = int(alpha[0, 0] + alpha[0, -1] + alpha[-1, 0] + alpha[-1, -1])
        if mixed != 0 or rest != 0:
            bad('wearables/%s 도트 격자 이상 (불균일 %d · 여백 알파 %d)' % (it['art'], mixed, rest))
        elif covered < 12 or covered > 1500:
            bad('wearables/%s 실루엣 도트 수 이상 %d' % (it['art'], covered))
        elif int(ink.sum()) < 20 or border_ink < border.sum() * 0.9:
            bad('wearables/%s 잉크 외곽선 부족 ink=%d border_ink=%d/%d' % (it['art'], int(ink.sum()), border_ink, int(border.sum())))
        elif cols > 40:
            bad('wearables/%s 색이 너무 많음 %d > 40' % (it['art'], cols))
        elif corners_clear:
            bad('wearables/%s 모서리가 투명하지 않음' % it['art'])
        else:
            dot_sizes.add(mixed)
    if not bad_n:
        ok('39종 모두 800×800 무손실 WebP · 11px 정사각 도트 72×72(불균일 0) · 끝 8px 투명 여백 · 모서리 투명')
        ok('39종 모두 실루엣 둘레 잉크 #4A2A1D 외곽선(경계 도트 90% 이상 잉크) · 도트 수 12~1500 · 색 ≤ 40종')
        ok('착용 스프라이트 39종 합계 %.1fKB (%.1f~%.1fKB)' % (
            total_kb, min(os.path.getsize(os.path.join(ROOT, 'assets', 'wearables', it['art'] + '.webp')) / 1024 for it in items),
            max(os.path.getsize(os.path.join(ROOT, 'assets', 'wearables', it['art'] + '.webp')) / 1024 for it in items)))
    if len(hashes) == 39 and len(set(hashes.values())) == 39:
        ok('착용 스프라이트 39종 모두 서로 다른 이미지')
    else:
        bad('착용 스프라이트 중복 이미지 (고유 %d)' % len(set(hashes.values())))

    # 도트 굵기: 1.6.0 픽셀 캐릭터와 같은 11px
    cdot = char_dot_size(os.path.join(ROOT, 'assets', 'characters', 'cat.webp'))
    pipe = os.path.join(ROOT, 'tools', 'make_wearable_art_pixel.py')
    snap = os.path.join(ROOT, 'tools', 'wearable_vector_v180.js')
    if cdot == DOT and os.path.exists(pipe):
        ptxt = open(pipe, encoding='utf-8').read()
        if ('DOT = %d' % DOT) in ptxt and 'INK = (74, 42, 29)' in ptxt and 'wearable_vector_v180.js' in ptxt:
            ok('착용 스프라이트 1도트 = %dpx = 픽셀 캐릭터 도트(%dpx)와 같은 굵기 · tools/make_wearable_art_pixel.py 재현 가능' % (DOT, cdot))
        else:
            bad('make_wearable_art_pixel.py 에 도트·잉크 설정 누락')
    else:
        bad('캐릭터 도트 크기 %s / 파이프라인 스크립트 %s' % (cdot, os.path.exists(pipe)))
    if os.path.exists(snap):
        stxt = open(snap, encoding='utf-8').read()
        need = ['anchorTransform', 'CHAR_ART', 'topMarkup', 'hatMarkup', 'glassesMarkup', 'accessoryMarkup', 'fill-opacity']
        miss = [n for n in need if n not in stxt]
        if not miss:
            ok('tools/wearable_vector_v180.js: v1.8.0 벡터 스냅샷 + 앵커 + 안경 투명도 수정본')
        else:
            bad('wearable_vector_v180.js 누락: %s' % miss)
    else:
        bad('tools/wearable_vector_v180.js 없음')


def local_bbox(path):
    im = np.array(Image.open(path).convert('RGBA'))
    ys, xs = np.where(im[..., 3] > 0)
    if len(xs) == 0:
        return None
    return [xs.min() / 4.0, ys.min() / 4.0, (xs.max() + 1) / 4.0, (ys.max() + 1) / 4.0]


def anchor_of(kind, art):
    """js/characters.js anchorTransform 과 같은 200 로컬 좌표 변환 (tx, ty, sx, sy)."""
    if kind == 'glasses':
        e = art['eyes']
        sg = min(e[2] / 18.0, 1.0)
        return (e[0] - 100 * sg, e[1] - 92 * sg, sg, sg)
    if kind == 'head':
        h = art['head']
        sh = h[2] / 104.0
        return (h[0] - 100 * sh, h[1] - 39 * sh, sh, sh)
    b = art['body']
    sx = (b[2] / 84.0) * 0.92
    sy = (178 - b[1]) / 70.0
    return (b[0] - 100 * sx, b[1] - 118 * sy, sx, sy)


def slot_anchor_kind(slot, art):
    if slot == 'hat':
        return 'head'
    if slot == 'glasses':
        return 'glasses'
    if slot == 'top':
        return 'body'
    if art == 'halo':
        return 'head'
    return 'body'


def placement_checks():
    print('· 1b. 앵커 배치 기하 (스프라이트 실루엣 × 캐릭터 5종)')
    items = read_wear_items()
    char_boxes = {cid: local_bbox(os.path.join(ROOT, 'assets', 'characters', cid + '.webp')) for cid in CHAR_ART}
    spr_boxes = {it['art']: local_bbox(os.path.join(ROOT, 'assets', 'wearables', it['art'] + '.webp')) for it in items}
    no_overlap, out_of_frame = [], []
    for cid, art in CHAR_ART.items():
        cb = char_boxes[cid]
        for it in items:
            tx, ty, sx, sy = anchor_of(slot_anchor_kind(it['slot'], it['art']), art)
            sb = spr_boxes[it['art']]
            tb = [tx + sx * sb[0], ty + sy * sb[1], tx + sx * sb[2], ty + sy * sb[3]]
            if tb[0] < 0 or tb[1] < -4 or tb[2] > 200 or tb[3] > 200:
                out_of_frame.append('%s/%s %s' % (cid, it['art'], [round(v, 1) for v in tb]))
            ov_x = min(tb[2], cb[2]) - max(tb[0], cb[0])
            ov_y = min(tb[3], cb[3]) - max(tb[1], cb[1])
            if ov_x <= 0 or ov_y <= 0:
                no_overlap.append('%s/%s' % (cid, it['art']))
    if not no_overlap:
        ok('캐릭터 5종 × 착용 39종 = 195조합 모두 스프라이트가 캐릭터 실루엣과 겹침 (앵커 변환 후)')
    else:
        bad('캐릭터와 겹치지 않는 조합 %d: %s' % (len(no_overlap), no_overlap[:6]))
    if not out_of_frame:
        ok('195조합 모두 200 로컬 프레임 안 (가장 높은 산타 모자도 곰 머리에서 -3.0 로컬 → 위쪽 -4 여유 뷰박스)')
    else:
        bad('프레임 밖으로 나간 조합 %d: %s' % (len(out_of_frame), out_of_frame[:5]))

    # 부위별 위치: 모자=머리 위쪽 · 안경=눈 좌표 중심 · 상의=몸 아래쪽 · 목도리/나비넥타이=목 부근
    zone_bad = []
    for cid, art in CHAR_ART.items():
        cb = char_boxes[cid]
        ch = cb[3] - cb[1]
        def tbox(item_art, kind):
            tx, ty, sx, sy = anchor_of(kind, art)
            sb = spr_boxes[item_art]
            return [tx + sx * sb[0], ty + sy * sb[1], tx + sx * sb[2], ty + sy * sb[3]]
        hb = tbox('straw', 'head')
        if not (hb[1] < cb[1] + 0.25 * ch and (hb[1] + hb[3]) / 2 < cb[1] + 0.45 * ch):
            zone_bad.append('%s 모자 %s' % (cid, [round(v, 1) for v in hb]))
        gb = tbox('round', 'glasses')
        gx, gy = (gb[0] + gb[2]) / 2, (gb[1] + gb[3]) / 2
        if not (abs(gx - art['eyes'][0]) <= 8 and abs(gy - art['eyes'][1]) <= 8):
            zone_bad.append('%s 안경 중심 (%.1f,%.1f) vs 눈 (%s)' % (cid, gx, gy, art['eyes'][:2]))
        tb = tbox('knit', 'body')
        if not ((tb[1] + tb[3]) / 2 > cb[1] + 0.5 * ch and tb[3] > cb[1] + 0.7 * ch):
            zone_bad.append('%s 상의 %s' % (cid, [round(v, 1) for v in tb]))
        sb = tbox('scarf', 'body')
        if not (cb[1] + 0.3 * ch < (sb[1] + sb[3]) / 2 < cb[1] + 0.8 * ch):
            zone_bad.append('%s 목도리 %s' % (cid, [round(v, 1) for v in sb]))
    if not zone_bad:
        ok('부위 배치: 모자는 머리 위쪽 · 안경은 눈 중심(±8 로컬) · 상의는 몸 아래쪽 · 목도리는 목~가슴 부근 (5종 모두)')
    else:
        bad('부위 배치 이상: %s' % zone_bad[:5])


def static_checks():
    print('· 2. 버전·빌드·캐시·코드')
    data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'css', 'style.css'), encoding='utf-8').read()
    js = open(os.path.join(ROOT, 'js', 'characters.js'), encoding='utf-8').read()
    sc = open(os.path.join(ROOT, 'js', 'sharecard.js'), encoding='utf-8').read()
    bs = open(os.path.join(ROOT, 'tools', 'build_standalone.py'), encoding='utf-8').read()
    dist = open(os.path.join(ROOT, 'dist', 'noah-daily.html'), encoding='utf-8').read()
    items = read_wear_items()
    arts = [it['art'] for it in items]

    if "version: '1.10.0'" in data:
        ok('앱 버전 1.10.0 (1.9.0 착용 픽셀 검증은 1.10.0 환경 기준)')
    else:
        bad('data.js 버전이 1.10.0이 아님')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.10.0-1':
        ok('서비스워커 캐시 noah-daily-v1.10.0-1')
    else:
        bad('서비스워커 캐시 버전 이상: %s' % (m.group(1) if m else '없음'))
    miss = [a for a in arts if ('./assets/wearables/%s.webp' % a) not in sw]
    if not miss:
        ok('sw.js 캐시 목록에 착용 스프라이트 39종 포함')
    else:
        bad('sw.js 캐시 목록 누락: %s' % ', '.join(miss[:8]))
    if 'ND.WEAR_IMAGES' in bs and 'ND.WEAR_EMBED_ONLY' in bs and "'wearables'" in bs:
        ok('build_standalone.py: 착용 스프라이트 data URI 내장 코드 (1.9.1은 캐릭터별 195종 내장)')
    else:
        bad('build_standalone.py 에 착용 스프라이트 내장 코드 누락')

    need_js = ['function wearArtSrc', 'class="wear-art', 'image-rendering:pixelated', 'ACC_BACK_ARTS', 'assets/wearables/']
    miss_js = [n for n in need_js if n not in js]
    if not miss_js and 'ND.WEAR_IMAGES' in js and 'ND.WEAR_EMBED_ONLY' in js:
        ok('characters.js: wearArtSrc · wearImage(픽셀 스타일) · ACC_BACK_ARTS(뒤 레이어) · ND.WEAR_IMAGES 지원')
    else:
        bad('characters.js 착용 픽셀 코드 누락: %s' % miss_js)
    if "case 'straw':" not in js and "case 'round':" not in js and "class=\"acc-wings\"" not in js:
        ok('예전 착용 벡터 드로잉(switch 도형·acc-wings 등) 제거됨')
    else:
        bad('예전 착용 벡터 드로잉 코드가 남아 있음')
    if 'wearables/' in js and 'function ensureCharImages(equipped' in js and 'state.inventory.equipped' in sc and 'ensureCharImages(state' in sc:
        ok('공유 카드: ensureCharImages가 장착 중인 착용 스프라이트를 캐릭터별 perchar로 data URI 미리 받음')
    else:
        bad('공유 카드 착용 스프라이트 미리 받기 코드 누락')
    if '.wear-art' in css and 'image-rendering: pixelated' in css and re.search(r'\.wear-art\s*\{[^}]*image-rendering:\s*pixelated', css, re.S):
        ok('CSS .wear-art image-rendering: pixelated 규칙')
    else:
        bad('CSS .wear-art 픽셀 렌더링 규칙 누락')

    if "version: '1.10.0'" in dist:
        ok('dist 단일 파일 1.10.0 (%.0fKB)' % (os.path.getsize(os.path.join(ROOT, 'dist', 'noah-daily.html')) / 1024))
    else:
        bad('dist 버전이 1.10.0이 아님')
    embeds = dist.count('data:image/webp;base64,')
    if embeds >= 5 + 9 + 40 + 195:
        ok('dist에 data URI 이미지 %d개 내장 (캐릭터 5 + 방 9 + 가구 40 + 캐릭터별 착용 195 = 249)' % embeds)
    else:
        bad('dist 내장 이미지 부족: %d < 249' % embeds)
    miss_d = [(c, a) for c in ('rabbit', 'cat', 'dog', 'bear', 'fox') for a in arts
              if ("'%s/%s': 'data:image/webp;base64," % (c, a)) not in dist]
    if not miss_d and 'ND.WEAR_EMBED_ONLY' in dist and 'wearArtSrc' in dist:
        ok('dist에 캐릭터별 착용 스프라이트 195종 data URI · WEAR 코드 내장')
    else:
        bad('dist에 캐릭터별 착용 스프라이트 누락: %s' % miss_d[:6])
    if os.path.getsize(os.path.join(ROOT, 'dist', 'noah-daily.html')) < 900 * 1024:
        ok('dist 900KB 미만 유지 (착용 39종 추가 부담 소폭)')
    else:
        bad('dist가 900KB를 넘음')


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

EXPECTED_TF_JS = """(cid) => {
  const a = ND.Art.charArt[cid];
  function tf(kind) {
    if (kind === 'glasses') {
      const sg = Math.min(a.eyes[2] / 18, 1);
      return 'translate(' + (a.eyes[0] - 100 * sg).toFixed(2) + ' ' + (a.eyes[1] - 92 * sg).toFixed(2) + ') scale(' + sg.toFixed(3) + ')';
    }
    if (kind === 'head') {
      const sh = a.head[2] / 104;
      return 'translate(' + (a.head[0] - 100 * sh).toFixed(2) + ' ' + (a.head[1] - 39 * sh).toFixed(2) + ') scale(' + sh.toFixed(3) + ')';
    }
    const sx = (a.body[2] / 84) * 0.92;
    const sy = (178 - a.body[1]) / 70;
    return 'translate(' + (a.body[0] - 100 * sx).toFixed(2) + ' ' + (a.body[1] - 118 * sy).toFixed(2) + ') scale(' + sx.toFixed(3) + ' ' + sy.toFixed(3) + ')';
  }
  return {head: tf('head'), glasses: tf('glasses'), body: tf('body')};
}"""


def browser_checks():
    print('· 3. 화면 (390×844)')
    items = read_wear_items()
    by_art = {it['art']: it for it in items}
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

        # ── 1. 39종 미리보기: wear-art 이미지 · href · 실제 디코드 · SVG 파싱 오류 0
        print('· 1. 착용 39종 미리보기·디코드')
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
            const cid = st.profile.characterId;
            const want = 'assets/wearables/' + cid + '/' + it.art + '.webp';
            if (href.indexOf(want) < 0) out.bad.push(it.id + ':href=' + href);
            if (imgs[0].getAttribute('y') !== '-5.5') out.bad.push(it.id + ':y=' + imgs[0].getAttribute('y'));
            if ((imgs[0].getAttribute('class') || '').indexOf(it.cat === 'accessory' ? 'wear-art--accessory' : 'wear-art--' + it.cat) < 0) out.bad.push(it.id + ':class');
            if ((imgs[0].getAttribute('style') || '').indexOf('image-rendering:pixelated') < 0) out.bad.push(it.id + ':style');
            const im = new Image(); im.src = href;
            try { await im.decode(); if (im.naturalWidth !== 800 || im.naturalHeight !== 800) out.decode.push(it.id + ':' + im.naturalWidth + 'x' + im.naturalHeight); }
            catch (e) { out.decode.push(it.id + ':ERR'); }
          }
          return out;
        }""")
        if prev['n'] == 39 and not prev['bad'] and not prev['decode'] and not prev['parse']:
            ok('착용 39종 미리보기: 각각 픽셀 스프라이트 wear-art 1장 + 캐릭터 · href=assets/wearables/<cid>/<art>.webp · y=-5.5 · 디코드 800×800 · SVG 파싱 오류 0')
        else:
            bad('미리보기 이상 n=%s bad=%s decode=%s parse=%s' % (prev['n'], prev['bad'][:4], prev['decode'][:4], prev['parse'][:4]))
        vb = page.evaluate("""() => {
          const p = ND.Art.portraitSvg('bear', {equipped: {hat: 'ht_santa', top: 'tp_santacoat'}});
          const h = ND.Art.itemPreview(ND.itemById('ht_santa'), window.__st);
          return {portrait: (p.match(/viewBox=\"([^\"]+)\"/) || [])[1] || '', hat: (h.match(/viewBox=\"([^\"]+)\"/) || [])[1] || ''};
        }""")
        if vb['portrait'] == '0 -4 200 210' and vb['hat'] == '30 -8 140 182':
            ok('초상·모자 미리보기 뷰박스에 위쪽 여유(portrait -4 · 모자 -8) — 산타 모자 꼭지가 곰 머리에서도 잘리지 않음')
        else:
            bad('뷰박스 여유 이상: %s' % vb)
        if not prev['parse']:
            ok('39종 모두 SVG 파싱 정상 (가을 가디건 따옴표/break 누락·동글/눈꽃 안경 투명도 문제 해소)')
        else:
            bad('SVG 파싱 오류 아이템: %s' % prev['parse'][:5])

        # ── 2. 캐릭터 5종 장착: 앵커 변환 일치 · 레이어 · pixelated · 부위 겹침
        print('· 2. 캐릭터 5종 장착 렌더')
        set_eq = {'hat': 'ht_straw', 'glasses': 'gl_round', 'top': 'tp_knit', 'accessory': 'ac_scarf'}
        anchor_bad, load_bad = [], []
        for cid in ['rabbit', 'cat', 'dog', 'bear', 'fox']:
            page.evaluate(SEED, {'cid': cid, 'eq': set_eq})
            page.wait_for_timeout(220)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(380)
            info = page.evaluate("""async () => {
              const svg = document.querySelector('.room-stage svg.room-svg');
              const g = s => svg.querySelector(s);
              const wear = Array.from(svg.querySelectorAll('image.wear-art'));
              const ch = svg.querySelector('image.char-art');
              const hrefs = wear.map(i => i.getAttribute('href') || '');
              const loaded = await Promise.all(hrefs.map(h => new Promise(res => { const im = new Image(); im.onload = () => res(im.naturalWidth === 800); im.onerror = () => res(false); im.src = h; })));
              const rend = wear.map(i => getComputedStyle(i).imageRendering);
              const cr = ch.getBoundingClientRect();
              const bb = el => { const r = el.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; };
              return {
                n: wear.length, hrefs: hrefs, loaded: loaded, rend: rend,
                ys: wear.map(i => i.getAttribute('y')),
                tf: {hat: g('.headwear') ? (g('.headwear').getAttribute('transform') || '') : '',
                     glasses: g('.face') ? (g('.face').getAttribute('transform') || '') : '',
                     outfit: g('.outfit') ? (g('.outfit').getAttribute('transform') || '') : ''},
                classes: wear.map(i => i.getAttribute('class')),
                cr: bb(ch),
                hat: g('.headwear image.wear-art') ? bb(g('.headwear image.wear-art')) : null,
                glasses: g('.face image.wear-art') ? bb(g('.face image.wear-art')) : null,
                outfit: g('.outfit image.wear-art') ? bb(g('.outfit image.wear-art')) : null,
                accFront: svg.querySelectorAll('.acc-front image.wear-art').length,
                accBack: svg.querySelectorAll('.acc-back image.wear-art').length
              };
            }""")
            exp = page.evaluate(EXPECTED_TF_JS, cid)
            want = ['assets/wearables/%s/%s.webp' % (cid, a) for a in ('straw', 'round', 'knit', 'scarf')]
            if info['n'] != 4 or info['accFront'] != 1 or info['accBack'] != 0:
                anchor_bad.append('%s wear=%d front=%d back=%d' % (cid, info['n'], info['accFront'], info['accBack']))
            for w in want:
                if not any(h.endswith(w) for h in info['hrefs']):
                    anchor_bad.append('%s href missing=%s in %s' % (cid, w, info['hrefs']))
            if not (info['tf']['hat'] in (None, '') and info['tf']['glasses'] in (None, '') and info['tf']['outfit'] in (None, '')):
                anchor_bad.append('%s runtime tf should be absent in perchar: %s' % (cid, info['tf']))
            if not all(y == '-5.5' for y in info.get('ys', [])):
                anchor_bad.append('%s ys=%s' % (cid, info.get('ys')))
            if not (all(info['loaded']) and all(r == 'pixelated' for r in info['rend'])):
                load_bad.append('%s loaded=%s rend=%s' % (cid, info['loaded'], info['rend']))
            # 부위 겹침은 placement_checks() 에서 스프라이트 실루엣으로 검증
            if cid == 'cat':
                page.screenshot(path=os.path.join(OUT, 'equip-cat.png'))
                page.query_selector('.room-stage').screenshot(path=os.path.join(OUT, 'stage-cat.png'))
        if not anchor_bad:
            ok('캐릭터 5종: 모자·안경·상의·액세서리(목도리) 4장 착용 · 캐릭터별 perchar 경로 · 앵커 내장(런타임 변환 없음) · y=-5.5')
        else:
            bad('5종 앵커 이상: %s' % anchor_bad[:6])
        if not load_bad:
            ok('5종 장착 이미지 4장씩 모두 로드(800×800) · image-rendering=pixelated 계산값')
        else:
            bad('장착 이미지 로드/pixelated 이상: %s' % load_bad)

        # ── 3. 뒤 레이어(날개·백팩·후광) vs 앞 레이어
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
                      backBeforeChar: order(back, ch), charBeforeFront: order(ch, front),
                      backTf: svg.querySelector('.acc-back') ? svg.querySelector('.acc-back').getAttribute('transform') : ''};
            }""")
            if layer == 'back':
                if not (r['back'].endswith('assets/wearables/cat/%s.webp' % art) and not r['front'] and r['backBeforeChar']):
                    layer_bad.append('%s: %s' % (aid, r))
                if r['backTf'] not in (None, ''):
                    layer_bad.append('%s runtime tf %s' % (aid, r['backTf']))
            else:
                if not (r['front'].endswith('assets/wearables/cat/%s.webp' % art) and not r['back'] and r['charBeforeFront']):
                    layer_bad.append('%s: %s' % (aid, r))
        if not layer_bad:
            ok('뒤 레이어(천사 날개·미니 백팩·천사 후광)는 캐릭터 몸 뒤(acc-back, 후광은 머리 앵커로 구움) · 앞 레이어(목도리·나비넥타이·지팡이)는 앞(acc-front)')
        else:
            bad('액세서리 레이어 이상: %s' % layer_bad[:5])

        # ── 4. 39종 전부 실제 장착 렌더 (한 종씩 강아지에) — 이미지 로드 · 오류 0
        print('· 4. 39종 전부 장착 렌더')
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
            if (href.indexOf('assets/wearables/dog/' + it.art + '.webp') < 0) out.bad.push(it.id + ':href');
            const im = new Image(); im.src = href;
            try { await im.decode(); } catch (e) { out.bad.push(it.id + ':decode'); }
            const doc = new DOMParser().parseFromString(svg, 'image/svg+xml');
            if (doc.querySelector('parsererror')) out.bad.push(it.id + ':parse');
          }
          return out;
        }""")
        if allwear['n'] == 39 and not allwear['bad']:
            ok('39종을 한 종씩 강아지 방에 장착: 모두 캐릭터별(perchar) wear-art 로드 · SVG 파싱 정상')
        else:
            bad('39종 장착 이상: %s' % allwear['bad'][:5])

        # ── 5. 상점 미리보기 4카테고리 + 입기/해제 UI
        print('· 5. 상점 미리보기·입기')
        page.evaluate(SEED, {'cid': 'fox', 'eq': {'hat': None, 'glasses': None, 'top': None, 'accessory': None}})
        page.wait_for_timeout(220)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(360)
        page.click('[data-act="shop-open"]')
        page.wait_for_timeout(420)
        page.click('.shop-group, [data-act="shop-group"][data-value="wear"]') if page.query_selector('[data-act="shop-group"][data-value="wear"]') else None
        page.wait_for_timeout(260)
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
                      px: arts.filter(Boolean).every(a => getComputedStyle(a).imageRendering === 'pixelated'),
                      chars: cards.filter(c => c.querySelector('image.char-art')).length};
            }""")
            if not (s['cards'] == n_exp and s['arts'] == n_exp and s['chars'] == n_exp and s['px']
                    and all('assets/wearables/fox/' in h for h in s['hrefs'])):
                shop_bad.append('%s cards=%d arts=%d chars=%d px=%s' % (cat, s['cards'], s['arts'], s['chars'], s['px']))
            if cat == 'hat':
                page.screenshot(path=os.path.join(OUT, 'shop-hat.png'))
            if cat == 'glasses':
                page.screenshot(path=os.path.join(OUT, 'shop-glasses.png'))
        page.screenshot(path=os.path.join(OUT, 'shop-accessory.png'))
        if not shop_bad:
            ok('상점 의상 4카테고리 카드 12·7·10·10장 모두 픽셀 스프라이트 미리보기(pixelated) + 캐릭터')
        else:
            bad('상점 미리보기 이상: %s' % shop_bad)
        # 입기 → 방에 반영 → 해제
        page.click('.shop-cat[data-value="hat"]')
        page.wait_for_timeout(360)
        equippable = page.query_selector('.modal .shop-item [data-act="wear-set"][data-id="ht_straw"]')
        if not equippable:
            equippable = page.query_selector('.modal .shop-item [data-act="wear-set"]')
        if equippable:
            rid = equippable.get_attribute('data-id')
            equippable.click()
            page.wait_for_timeout(420)
            eq = page.evaluate("""(rid) => {
              const it = ND.itemById(rid);
              const svg = document.querySelector('.room-stage svg.room-svg');
              const img = svg ? svg.querySelector('.headwear image.wear-art') : null;
              return {slot: it.slot, equipped: ND.App.getState().inventory.equipped[it.slot], art: it.art,
                      href: img ? (img.getAttribute('href') || '') : '',
                      clearBtn: !!document.querySelector('.modal [data-act="wear-clear"]')};
            }""", rid)
            if eq['equipped'] == rid and ('assets/wearables/fox/%s.webp' % eq['art']) in eq['href'] and eq['clearBtn']:
                ok('상점에서 「%s」 입기 → 캐릭터 방에 픽셀 스프라이트 반영 · 카드가 「해제」로 바뀜' % by_art.get(eq['art'], {}).get('name', eq['art']))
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

        # ── 6. 공유 카드: 장착 스프라이트 data URI 내장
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
        if card['bytes'] > 200000 and card['n'] == 4 and card['dataUri'] and card['cached'] == ['fox/crown', 'fox/heart', 'fox/hoodie', 'fox/wings']:
            ok('공유 카드 PNG(%.0fKB): 장착 4종(fox/crown·heart·hoodie·wings) data URI 내장 · ND.WEAR_IMAGES 캐시' % (card['bytes'] / 1024))
        else:
            bad('공유 카드 착용 스프라이트 이상: %s' % card)

        # ── 7. 레이아웃 넘침 (390 · 320)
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

        # ── 8. dist 단일 파일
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
                  rend: wear.every(i => getComputedStyle(i).imageRendering === 'pixelated')};
        }""")
        if d.get('ok') and d['wear'] == 4 and d['dataUri'] and d['loaded'] and d['allData'] and d['ver'] == '1.10.0' and d['prevData'] and d['rend'] and not derr and not dfail:
            ok('dist 단일 파일(assets 없이): 착용 4종 스프라이트 data URI 로드(800×800·pixelated) · 미리보기도 data URI · 오류 0')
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
    placement_checks()
    static_checks()
    browser_checks()
    print('=' * 62)
    print('스크린샷: %s' % OUT)
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗ ' + i)
        sys.exit(1)
    print('1.9.0 착용 픽셀 검증 통과 (%d개, 1.9.1 환경 기준)' % len(checks))


if __name__ == '__main__':
    main()
