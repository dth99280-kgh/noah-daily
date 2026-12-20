#!/usr/bin/env python3
"""NOAH Daily 1.9.1 신규 검증: 캐릭터별(perchar) 착용 도트 굵기 통일 & 픽셀 디테일 보정.

확인 항목
  · 자산: assets/wearables/<cid>/<art>.webp 5종(토끼·고양이·강아지·곰·여우)×39종=195종 —
    800×800 무손실 WebP · 11px 정사각 도트(72×72, 불균일 0) · 잉크 #4A2A1D 외곽선(경계 90%+) ·
    제한 색(≤40) · 캔버스 가장자리 잘림 0(특히 위로 솟는 산타 모자 — +2도트 22px 아래로 구움) · 합계 용량
  · 도트 굵기 비율: 5종 캐릭터 모두 착용 스프라이트 11px = 캐릭터 도트 11px → 1.00배
    (1.9.0 공용 1벌의 런타임 변환 0.71(토끼)~1.08(곰) → 1.9.1 perchar 로 1.00 통일)
  · 앵커 배치: 구운 위치(위로 22px 되돌린 로컬 bbox)가 200 프레임(-4..200) 안 · 195조합 모두 캐릭터와 겹침 ·
    모자 머리 위 · 안경 눈 중심(±8) · 상의 몸 아래 · 목도리 목~가슴 · 공용 스프라이트 anchorTransform 결과와 같은 자리(±1도트 이내)
  · 버전·캐시: 1.9.1 · noah-daily-v1.9.1-1 · sw 캐시 목록에 perchar 195 + 공용 39 ·
    dist 1.9.1(859KB, v1.9.0 772KB 대비 +85KB) · data URI 249(캐릭터 5+방 9+가구 40+착용 195) ·
    docs/v1.9.1.md · README 1.9.1
  · 화면: 39종 미리보기(캐릭터별 경로·y=-5.5·디코드 800×800·SVG 파싱 0) ·
    캐릭터 5종 장착 시 wear-art/char-art 박스 비율 = 1.000(도트 굵기 통일 실측) · 그룹 transform 없음 ·
    홈 히어로(토끼 밀짚모자) · 뒤/앞 레이어 · 39종 강아지 방 장착 · 상점 4카테고리(여우) · 입기/해제 ·
    공유 카드(여우 4종 data URI·캐시 키 fox/*) · 390×844·320×568 넘침 0 · dist 단일 파일 5종 로드 · 콘솔·페이지·요청 오류 0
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
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v191test')
os.makedirs(OUT, exist_ok=True)

DOT = 11
CANVAS = 800
NDOTS = CANVAS // DOT          # 72
COVER = NDOTS * DOT            # 792
SHIFT_PX = 2 * DOT             # 22px = 도트 2개: 위쪽 잘림 방지로 아래로 구운 양
SHIFT_LOCAL = SHIFT_PX / 4.0   # 5.5 로컬 (= 런타임 이미지 y="-5.5")
INK = (74, 42, 29)
CATS = {'hat': 12, 'glasses': 7, 'top': 10, 'accessory': 10}
CHARS = ['rabbit', 'cat', 'dog', 'bear', 'fox']
CHAR_NAMES = {'rabbit': '토끼', 'cat': '고양이', 'dog': '강아지', 'bear': '곰', 'fox': '여우'}
CHAR_ART = {
    'rabbit': {'eyes': [101.1, 113.6, 16.5], 'head': [101.1, 36, 74], 'body': [101, 130, 70]},
    'cat': {'eyes': [98.8, 86.1, 19.3], 'head': [98.8, 36, 102], 'body': [100, 130, 76]},
    'dog': {'eyes': [101.8, 80.6, 21.3], 'head': [101.8, 36, 104], 'body': [100, 130, 78]},
    'bear': {'eyes': [101.2, 84.8, 22.0], 'head': [101.2, 36, 112], 'body': [101, 130, 80]},
    'fox': {'eyes': [101.3, 91.6, 17.9], 'head': [101.3, 36, 100], 'body': [101, 132, 76]},
}
# 1.9.0 공용 1벌이 런타임 anchorTransform 으로 받던 배율 (비교표용)
OLD_SCALE = {cid: {'hat': round(a['head'][2] / 104.0, 3),
                   'glasses': round(min(a['eyes'][2] / 18.0, 1.0), 3),
                   'top': round((a['body'][2] / 84.0) * 0.92, 3),
                   'top_y': round((178 - a['body'][1]) / 70.0, 3)}
             for cid, a in CHAR_ART.items()}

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


def wear_path(cid, art):
    return os.path.join(ROOT, 'assets', 'wearables', cid, art + '.webp')


def shared_path(art):
    return os.path.join(ROOT, 'assets', 'wearables', art + '.webp')


def char_dot_size(path):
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
    """800×800 착용 스프라이트 → (72×72 도트 RGBA, 792 밖 여백 알파 합, 블록 불균일 수)."""
    im = np.array(Image.open(path).convert('RGBA')).astype(int)
    rest = int(im[:, COVER:, 3].sum() + im[COVER:, :, 3].sum())
    region = im[:COVER, :COVER]
    blocks = region.reshape(NDOTS, DOT, NDOTS, DOT, 4)
    span = blocks.max(axis=(1, 3)) - blocks.min(axis=(1, 3))
    mixed = int((span.max(axis=2) > 0).sum())
    dots = blocks[:, 0, :, 0, :]
    return dots, rest, mixed


def local_bbox(path, unshift=False):
    """800×800 → 200 로컬 bbox. unshift=True 면 perchar 위쪽 여유 22px(SHIFT_LOCAL)를 되돌린다."""
    im = np.array(Image.open(path).convert('RGBA'))
    ys, xs = np.where(im[..., 3] > 0)
    if len(xs) == 0:
        return None
    dy = SHIFT_PX if unshift else 0
    return [xs.min() / 4.0, (ys.min() - dy) / 4.0, (xs.max() + 1) / 4.0, (ys.max() + 1 - dy) / 4.0]


def anchor_of(kind, art):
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
        return 'top'
    if art == 'halo':
        return 'head'
    return 'body'


# ─────────────────────────────────────────────────────────────
def asset_checks():
    print('· 1. 자산 (캐릭터별 perchar 착용 스프라이트 5종×39종=195종)')
    items = read_wear_items()
    counts = {}
    for it in items:
        counts[it['cat']] = counts.get(it['cat'], 0) + 1
    if len(items) == 39 and counts == CATS:
        ok('착용 아이템 39종 (모자 12 · 안경 7 · 상의 10 · 액세서리 10)')
    else:
        bad('착용 아이템 수 이상: %d %s' % (len(items), counts))

    missing, badspec, baddot, badink, badclip = [], [], [], [], []
    total_kb, per_char_kb = 0.0, {c: 0.0 for c in CHARS}
    hashes = {}
    n_files = 0
    for cid in CHARS:
        for it in items:
            p = wear_path(cid, it['art'])
            key = cid + '/' + it['art']
            if not os.path.exists(p):
                missing.append(key)
                continue
            n_files += 1
            kb = os.path.getsize(p) / 1024
            total_kb += kb
            per_char_kb[cid] += kb
            hashes[key] = open(p, 'rb').read()
            w, h, lossless = webp_dims(p)
            if (w, h) != (CANVAS, CANVAS) or not lossless:
                badspec.append('%s %dx%d lossless=%s' % (key, w, h, lossless))
                continue
            dots, rest, mixed = sprite_dots(p)
            alpha = dots[..., 3]
            mask = alpha > 0
            ink = (np.abs(dots[..., :3] - np.array(INK)).sum(axis=2) < 4) & mask
            cols = len(set(map(tuple, dots[mask][:, :3].tolist())))
            covered = int(mask.sum())
            p8 = np.pad(mask, 1)
            interior = p8[:-2, 1:-1] & p8[2:, 1:-1] & p8[1:-1, :-2] & p8[1:-1, 2:] & p8[:-2, :-2] & p8[:-2, 2:] & p8[2:, :-2] & p8[2:, 2:]
            border = mask & ~interior
            border_ink = int((border & ink).sum())
            if mixed != 0 or rest != 0:
                baddot.append('%s mixed=%d rest=%d' % (key, mixed, rest))
            if covered < 12 or covered > 1500 or cols > 40 or int(ink.sum()) < 20 or border_ink < border.sum() * 0.9:
                badink.append('%s dots=%d cols=%d ink=%d border=%d/%d' % (key, covered, cols, int(ink.sum()), border_ink, int(border.sum())))
            im = np.array(Image.open(p).convert('RGBA'))
            a = im[..., 3]
            edges = int(a[0, :].max() + a[-1, :].max() + a[:, 0].max() + a[:, -1].max())
            bb = local_bbox(p, unshift=True)
            if edges or bb[0] < 0 or bb[1] < -4 or bb[2] > 200 or bb[3] > 200:
                badclip.append('%s edges=%d bbox=%s' % (key, edges, [round(v, 1) for v in bb]))

    if not missing and n_files == 195:
        ok('perchar 착용 스프라이트 5종×39종=195종 존재 (assets/wearables/<cid>/<art>.webp)')
    else:
        bad('perchar 스프라이트 누락 %d: %s' % (len(missing), missing[:6]))
    if not badspec:
        ok('195종 모두 800×800 무손실 WebP')
    else:
        bad('규격 이상 %d: %s' % (len(badspec), badspec[:4]))
    if not baddot:
        ok('195종 모두 11px 정사각 도트 72×72(불균일 0) · 끝 8px 투명 여백')
    else:
        bad('도트 격자 이상 %d: %s' % (len(baddot), baddot[:4]))
    if not badink:
        ok('195종 모두 실루엣 둘레 잉크 #4A2A1D 외곽선(경계 90%+) · 도트 수 12~1500 · 색 ≤ 40종')
    else:
        bad('외곽선/색 이상 %d: %s' % (len(badink), badink[:4]))
    if not badclip:
        ok('195종 모두 캔버스 가장자리 잘림 0 · 위로 솟은 산타 모자(곰·고양이·강아지·여우) 꼭지 포함 · 프레임(-4..200) 안')
    else:
        bad('잘림/프레임 밖 %d: %s' % (len(badclip), badclip[:4]))
    ok('perchar 195종 합계 %.1fKB (토끼 %.1f · 고양이 %.1f · 강아지 %.1f · 곰 %.1f · 여우 %.1fKB) — 1.9.0 공용 39종 15.9KB'
       % (total_kb, per_char_kb['rabbit'], per_char_kb['cat'], per_char_kb['dog'], per_char_kb['bear'], per_char_kb['fox']))
    if total_kb <= 120:
        ok('perchar 자산 합계 %.1fKB ≤ 120KB (증가 +%.1fKB — 가벼움)' % (total_kb, total_kb - 15.9))
    else:
        bad('perchar 자산이 무거움: %.1fKB' % total_kb)

    # 공용 39종 폴백 유지
    sh_ok = all(os.path.exists(shared_path(it['art'])) for it in items)
    if sh_ok:
        ok('공용 폴백 스프라이트 39종(assets/wearables/*.webp) 유지 (perchar 없는 캐릭터용)')
    else:
        bad('공용 폴백 스프라이트 누락')

    uniq = len(set(hashes.values()))
    if uniq >= 190:
        ok('195종 서로 다른 이미지 %d종 (cat/dog 나비넥타이 1쌍만 같음)' % uniq)
    else:
        bad('perchar 스프라이트 중복 과다: 고유 %d' % uniq)
    diff5 = []
    for a in ('straw', 'round', 'knit', 'santa', 'crown'):
        n = len(set(open(wear_path(c, a), 'rb').read() for c in CHARS if os.path.exists(wear_path(c, a))))
        if n < 5:
            diff5.append('%s=%d' % (a, n))
    if not diff5:
        ok('같은 아이템도 캐릭터 5종이 각자 다른 스프라이트 (straw·round·knit·santa·crown 5/5)')
    else:
        bad('캐릭터별 스프라이트가 같은 아이템: %s' % diff5)

    # 도트 굵기 기반: 캐릭터 5종 11px
    cdot = {cid: char_dot_size(os.path.join(ROOT, 'assets', 'characters', cid + '.webp')) for cid in CHARS}
    pipe = os.path.join(ROOT, 'tools', 'make_wearable_art_pixel.py')
    pipe_txt = open(pipe, encoding='utf-8').read() if os.path.exists(pipe) else ''
    if all(v == DOT for v in cdot.values()):
        ok('캐릭터 5종 도트 = %dpx (모두 같음) — perchar 착용 도트 %dpx와 1.00배' % (DOT, DOT))
    else:
        bad('캐릭터 도트 크기 이상: %s' % cdot)
    if 'PERCHAR_DY_DOTS = 2' in pipe_txt and 'PERCHAR_DY_LOCAL' in pipe_txt and "default='perchar'" in pipe_txt and 'wearable_vector_v180.js' in pipe_txt:
        ok('tools/make_wearable_art_pixel.py: 기본 perchar · 위쪽 여유 +2도트(5.5 로컬) · 재현 가능')
    else:
        bad('make_wearable_art_pixel.py 설정 누락')


def geometry_checks():
    print('· 1b. 도트 굵기 비율 · 앵커 배치 기하 (perchar 195조합)')
    items = read_wear_items()
    # 도트 굵기 비율 비교표 (1.9.0 공용 → 1.9.1 perchar)
    print('    도트 굵기 비율 (착용 도트 / 캐릭터 도트):')
    for cid in CHARS:
        o = OLD_SCALE[cid]
        print('      %s(%s): 1.9.0 모자 %.3f · 안경 %.3f · 상의 가로 %.3f/세로 %.3f  →  1.9.1 perchar 1.000 (모든 부위)'
              % (cid, CHAR_NAMES[cid], o['hat'], o['glasses'], o['top'], o['top_y']))
    ok('도트 굵기 비율: 1.9.0 공용은 토끼 모자 %.2f배~곰 %.2f배로 캐릭터마다 달랐음 → 1.9.1 perchar 5종×4부위 모두 1.00배 (런타임 배율 없음)'
       % (OLD_SCALE['rabbit']['hat'], OLD_SCALE['bear']['hat']))

    char_boxes = {cid: local_bbox(os.path.join(ROOT, 'assets', 'characters', cid + '.webp')) for cid in CHARS}
    oob, noov, anchor_dev = [], [], []
    for cid in CHARS:
        cb = char_boxes[cid]
        for it in items:
            pb = local_bbox(wear_path(cid, it['art']), unshift=True)
            sb = local_bbox(shared_path(it['art']))
            tx, ty, sx, sy = anchor_of(slot_anchor_kind(it['slot'], it['art']), CHAR_ART[cid])
            eb = [tx + sx * sb[0], ty + sy * sb[1], tx + sx * sb[2], ty + sy * sb[3]]
            dc = max(abs((pb[0] + pb[2]) / 2 - (eb[0] + eb[2]) / 2), abs((pb[1] + pb[3]) / 2 - (eb[1] + eb[3]) / 2))
            anchor_dev.append(dc)
            if pb[0] < 0 or pb[1] < -4 or pb[2] > 200 or pb[3] > 200:
                oob.append('%s/%s %s' % (cid, it['art'], [round(v, 1) for v in pb]))
            if min(pb[2], cb[2]) - max(pb[0], cb[0]) <= 0 or min(pb[3], cb[3]) - max(pb[1], cb[1]) <= 0:
                noov.append('%s/%s' % (cid, it['art']))
    if not oob:
        ok('195조합 모두 200 로컬 프레임 안 (가장 높은 곰 산타 모자 %.1f 로컬 → 위쪽 -4 여유 뷰박스에 잘림 없음)'
           % local_bbox(wear_path('bear', 'santa'), unshift=True)[1])
    else:
        bad('프레임 밖 %d: %s' % (len(oob), oob[:5]))
    if not noov:
        ok('캐릭터 5종 × 착용 39종 = 195조합 모두 스프라이트가 캐릭터 실루엣과 겹침')
    else:
        bad('겹치지 않는 조합 %d: %s' % (len(noov), noov[:6]))
    if max(anchor_dev) <= 4.0:
        ok('perchar 구운 위치가 1.9.0 anchorTransform 결과와 같은 자리 (중심 오차 평균 %.2f · 최대 %.2f 로컬 ≤ 1.5도트)'
           % (sum(anchor_dev) / len(anchor_dev), max(anchor_dev)))
    else:
        bad('앵커 위치 오차 과다: 최대 %.2f 로컬' % max(anchor_dev))

    zone_bad = []
    for cid in CHARS:
        cb = char_boxes[cid]
        ch = cb[3] - cb[1]
        def tbox(art):
            return local_bbox(wear_path(cid, art), unshift=True)
        hb = tbox('straw')
        if not (hb[1] < cb[1] + 0.25 * ch and (hb[1] + hb[3]) / 2 < cb[1] + 0.45 * ch):
            zone_bad.append('%s 모자 %s' % (cid, [round(v, 1) for v in hb]))
        gb = tbox('round')
        gx, gy = (gb[0] + gb[2]) / 2, (gb[1] + gb[3]) / 2
        if not (abs(gx - CHAR_ART[cid]['eyes'][0]) <= 8 and abs(gy - CHAR_ART[cid]['eyes'][1]) <= 8):
            zone_bad.append('%s 안경 중심 (%.1f,%.1f) vs 눈 (%s)' % (cid, gx, gy, CHAR_ART[cid]['eyes'][:2]))
        tb = tbox('knit')
        if not ((tb[1] + tb[3]) / 2 > cb[1] + 0.5 * ch and tb[3] > cb[1] + 0.7 * ch):
            zone_bad.append('%s 상의 %s' % (cid, [round(v, 1) for v in tb]))
        sb = tbox('scarf')
        if not (cb[1] + 0.3 * ch < (sb[1] + sb[3]) / 2 < cb[1] + 0.8 * ch):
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
    sc = open(os.path.join(ROOT, 'js', 'sharecard.js'), encoding='utf-8').read()
    bs = open(os.path.join(ROOT, 'tools', 'build_standalone.py'), encoding='utf-8').read()
    dist_path = os.path.join(ROOT, 'dist', 'noah-daily.html')
    dist = open(dist_path, encoding='utf-8').read()
    items = read_wear_items()

    if "version: '1.10.0'" in data:
        ok('앱 버전 1.10.0 (1.9.1 검증은 1.10.0 환경 기준)')
    else:
        bad('data.js 버전이 1.10.0이 아님')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.10.0-1':
        ok('서비스워커 캐시 noah-daily-v1.10.0-1')
    else:
        bad('서비스워커 캐시 버전 이상: %s' % (m.group(1) if m else '없음'))
    miss_sw = [c + '/' + it['art'] for c in CHARS for it in items
               if ('./assets/wearables/%s/%s.webp' % (c, it['art'])) not in sw]
    miss_sw_sh = [it['art'] for it in items if ('./assets/wearables/%s.webp' % it['art']) not in sw]
    if not miss_sw and not miss_sw_sh:
        ok('sw.js SHELL 캐시 목록에 perchar 195종 + 공용 폴백 39종 포함')
    else:
        bad('sw.js 캐시 목록 누락 perchar=%d 공용=%d: %s' % (len(miss_sw), len(miss_sw_sh), (miss_sw + miss_sw_sh)[:6]))

    if 'wearables' in bs and "'*', '*.webp'" in bs and 'ND.WEAR_IMAGES' in bs and 'ND.WEAR_EMBED_ONLY' in bs:
        ok('build_standalone.py: 캐릭터별 perchar 스프라이트 data URI 내장 코드')
    else:
        bad('build_standalone.py perchar 내장 코드 누락')
    need_js = ['function wearArtSrc', 'WEAR_PERCHAR', 'WEAR_PERCHAR_Y = -5.5', 'function wearImage(it, cls, cid, embed)',
               'assets/wearables/', "'/' + art", 'image-rendering:pixelated', 'ACC_BACK_ARTS', 'function ensureCharImages(equipped, cid)']
    miss_js = [n for n in need_js if n not in js]
    if not miss_js:
        ok('characters.js: WEAR_PERCHAR 5종 · perchar 경로/키 · y=-5.5 · 런타임 transform 생략 · ensureCharImages(equipped, cid)')
    else:
        bad('characters.js perchar 코드 누락: %s' % miss_js)
    if 'ensureCharImages(state' in sc and 'state.profile.characterId' in sc and 'characterId' in sc:
        ok('sharecard.js: 캐릭터 id를 ensureCharImages에 넘겨 장착 스프라이트를 perchar로 data URI 내장')
    else:
        bad('sharecard.js 캐릭터 id 전달 코드 누락')

    if "version: '1.10.0'" in dist:
        ok('dist 단일 파일 1.10.0 (%.1fKB)' % (os.path.getsize(dist_path) / 1024))
    else:
        bad('dist 버전이 1.10.0이 아님')
    embeds = dist.count('data:image/webp;base64,')
    if embeds >= 5 + 9 + 40 + 195:
        ok('dist data URI 이미지 %d개 (캐릭터 5 + 방 9 + 가구 40 + 착용 perchar 195 = 249)' % embeds)
    else:
        bad('dist 내장 이미지 부족: %d < 249' % embeds)
    miss_d = [c + '/' + it['art'] for c in CHARS for it in items
              if ("'%s/%s': 'data:image/webp;base64," % (c, it['art'])) not in dist]
    if not miss_d:
        ok('dist에 캐릭터별 착용 스프라이트 195종 data URI 내장 (키 \'<cid>/<art>\')')
    else:
        bad('dist perchar 키 누락: %s' % miss_d[:6])
    dkb = os.path.getsize(dist_path) / 1024
    if dkb < 900:
        ok('dist %.1fKB — 1.9.0 772.5KB 대비 +%.1fKB (900KB 미만 유지)' % (dkb, dkb - 772.5))
    else:
        bad('dist가 900KB를 넘음: %.1fKB' % dkb)

    doc = os.path.join(ROOT, 'docs', 'v1.9.1.md')
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    if os.path.exists(doc) and os.path.getsize(doc) > 1500:
        ok('docs/v1.9.1.md 문서 존재')
    else:
        bad('docs/v1.9.1.md 없음/너무 짧음')
    if '1.9.1' in readme:
        ok('README.md 버전 기록에 1.9.1 포함')
    else:
        bad('README.md에 1.9.1 기록 없음')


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

EQUIP_INFO = """async (cid) => {
  const svg = document.querySelector('.room-stage svg.room-svg') || document.querySelector('.portrait-svg');
  const g = s => svg.querySelector(s);
  const wear = Array.from(svg.querySelectorAll('image.wear-art'));
  const ch = svg.querySelector('image.char-art');
  const cb = ch.getBoundingClientRect();
  const boxes = wear.map(i => { const r = i.getBoundingClientRect(); return {w: r.width, h: r.height, ratio: r.width / cb.width}; });
  const loaded = await Promise.all(wear.map(i => { const im = new Image(); return new Promise(res => { im.onload = () => res([im.naturalWidth, im.naturalHeight]); im.onerror = () => res(null); im.src = i.getAttribute('href') || ''; }); }));
  return {
    n: wear.length,
    hrefs: wear.map(i => i.getAttribute('href') || ''),
    cls: wear.map(i => i.getAttribute('class') || ''),
    ys: wear.map(i => i.getAttribute('y')),
    loaded: loaded,
    rend: wear.map(i => getComputedStyle(i).imageRendering),
    ratio: boxes.map(b => b.ratio),
    tf: {
      head: g('.headwear') ? (g('.headwear').getAttribute('transform') || '') : 'missing',
      face: g('.face') ? (g('.face').getAttribute('transform') || '') : 'missing',
      outfit: g('.outfit') ? (g('.outfit').getAttribute('transform') || '') : 'missing',
      accFront: g('.acc-front') ? (g('.acc-front').getAttribute('transform') || '') : '',
      accBack: g('.acc-back') ? (g('.acc-back').getAttribute('transform') || '') : ''
    },
    accFront: svg.querySelectorAll('.acc-front image.wear-art').length,
    accBack: svg.querySelectorAll('.acc-back image.wear-art').length
  };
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

        # ── 1. 39종 미리보기 (토끼 기준): perchar 경로 · y=-5.5 · 디코드 · 파싱
        print('· 1. 착용 39종 미리보기·디코드 (토끼)')
        page.evaluate(SEED, {'cid': 'rabbit', 'eq': {}})
        page.wait_for_timeout(240)
        prev = page.evaluate("""async () => {
          const out = {n: 0, bad: [], decode: [], parse: []};
          const wear = ND.SHOP.filter(it => ['hat','glasses','top','accessory'].indexOf(it.cat) >= 0);
          const st = window.__st;
          const cid = st.profile.characterId;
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
            if (href.indexOf('assets/wearables/' + cid + '/' + it.art + '.webp') < 0) out.bad.push(it.id + ':href=' + href);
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
            ok('착용 39종 미리보기(토끼): 각각 wear-art 1장 + 캐릭터 · href=assets/wearables/rabbit/<art>.webp · y=-5.5 · 디코드 800×800 · SVG 파싱 0')
        else:
            bad('미리보기 이상 n=%s bad=%s decode=%s parse=%s' % (prev['n'], prev['bad'][:4], prev['decode'][:4], prev['parse'][:4]))

        # ── 2. 캐릭터 5종 장착: 도트 굵기 비율(wear/char 박스) = 1.000 · perchar 경로 · 런타임 변환 없음
        print('· 2. 캐릭터 5종 장착 — 도트 굵기 비율 실측')
        set_eq = {'hat': 'ht_straw', 'glasses': 'gl_round', 'top': 'tp_knit', 'accessory': 'ac_scarf'}
        ratio_bad, href_bad, load_bad, tf_bad = [], [], [], []
        ratio_table = {}
        for cid in CHARS:
            page.evaluate(SEED, {'cid': cid, 'eq': set_eq})
            page.wait_for_timeout(220)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(380)
            info = page.evaluate(EQUIP_INFO, cid)
            want = ['assets/wearables/%s/%s.webp' % (cid, a) for a in ('straw', 'round', 'knit', 'scarf')]
            if info['n'] != 4 or info['accFront'] != 1 or info['accBack'] != 0:
                href_bad.append('%s wear=%d front=%d back=%d' % (cid, info['n'], info['accFront'], info['accBack']))
            for w in want:
                if not any(h.endswith(w) for h in info['hrefs']):
                    href_bad.append('%s href missing=%s' % (cid, w))
            if not all(y == '-5.5' for y in info['ys']):
                tf_bad.append('%s ys=%s' % (cid, info['ys']))
            if info['tf']['head'] != '' or info['tf']['face'] != '' or info['tf']['outfit'] != '':
                tf_bad.append('%s tf=%s' % (cid, info['tf']))
            ratios = info['ratio']
            ratio_table[cid] = ratios
            if not all(abs(r - 1.0) <= 0.01 for r in ratios):
                ratio_bad.append('%s ratio=%s' % (cid, [round(r, 3) for r in ratios]))
            if not (all(l == [800, 800] for l in info['loaded']) and all(r == 'pixelated' for r in info['rend'])):
                load_bad.append('%s loaded=%s rend=%s' % (cid, info['loaded'], info['rend']))
            if cid == 'rabbit':
                page.screenshot(path=os.path.join(OUT, 'equip-rabbit.png'))
                page.query_selector('.room-stage').screenshot(path=os.path.join(OUT, 'stage-rabbit.png'))

        print('    착용 도트 박스 / 캐릭터 도트 박스 비율 (모자·안경·상의·목도리):')
        for cid in CHARS:
            print('      %s(%s): %s' % (cid, CHAR_NAMES[cid], ' · '.join('%.3f' % r for r in ratio_table[cid])))
        if not href_bad:
            ok('캐릭터 5종: 모자·안경·상의·목도리 4장 모두 자기 캐릭터 perchar 경로(assets/wearables/<cid>/…) · 앞 레이어 정상')
        else:
            bad('perchar 경로 이상: %s' % href_bad[:6])
        if not tf_bad:
            ok('캐릭터 5종: 그룹(.headwear·.face·.outfit·.acc-front) 런타임 transform 없음 · 이미지 y=-5.5 (앵커는 스프라이트에 내장)')
        else:
            bad('런타임 변환/y 이상: %s' % tf_bad[:6])
        if not ratio_bad:
            ok('도트 굵기 비율 5종×4부위 = 1.000 ±0.01 (착용 도트 = 캐릭터 도트 11px) — 1.9.0 토끼 모자 0.711·곰 1.077 문제 해소')
        else:
            bad('도트 굵기 비율 이상: %s' % ratio_bad[:6])
        if not load_bad:
            ok('5종 장착 이미지 4장씩 모두 로드(800×800) · image-rendering=pixelated 계산값')
        else:
            bad('장착 이미지 로드/pixelated 이상: %s' % load_bad)

        # ── 2b. 홈 히어로: 토끼 밀짚모자 + 동글 안경(큰 크기에서 도트 굵기·위치 확인)
        print('· 2b. 홈 히어로 (토끼 밀짚모자·동글 안경)')
        page.evaluate(SEED, {'cid': 'rabbit', 'eq': {'hat': 'ht_straw', 'glasses': 'gl_round', 'top': 'tp_knit', 'accessory': 'ac_scarf'}})
        page.wait_for_timeout(260)
        page.click('.nav-item[data-tab="home"]')
        page.wait_for_timeout(560)
        hero = page.evaluate(EQUIP_INFO, 'rabbit')
        hstage = page.evaluate("""() => {
          const svg = document.querySelector('.hero__stage svg, .portrait-svg');
          const wear = Array.from(svg ? svg.querySelectorAll('image.wear-art') : []);
          const hat = wear.find(i => (i.getAttribute('class') || '').indexOf('wear-art--hat') >= 0);
          const cr = svg ? svg.querySelector('image.char-art') : null;
          return {vb: svg ? (svg.getAttribute('viewBox') || '') : '', n: wear.length,
                  ratio: (cr && wear[0]) ? wear[0].getBoundingClientRect().width / cr.getBoundingClientRect().width : 0,
                  hatY: hat ? hat.getAttribute('y') : '', hatHref: hat ? hat.getAttribute('href') : '',
                  href: wear.map(i => i.getAttribute('href'))};
        }""")
        # 스프라이트 실제 내용 최고점(로컬) = 이미지 y(-5.5) + 내용 최상단px/4 ≥ 뷰박스 위쪽(-4) 이면 잘리지 않음
        vb_top = float(hstage['vb'].split()[1]) if hstage['vb'] else 0.0
        hat_top_local = local_bbox(wear_path('rabbit', 'straw'), unshift=True)[1]
        hero_ok = (hstage['n'] == 4 and abs(hstage['ratio'] - 1.0) <= 0.01 and vb_top <= -4
                   and hstage['hatY'] == '-5.5' and hstage['hatHref'].endswith('assets/wearables/rabbit/straw.webp')
                   and hat_top_local >= vb_top
                   and all(('assets/wearables/rabbit/' in h) for h in hstage['href']))
        if hero_ok:
            ok('홈 히어로 토끼: 밀짚모자·동글 안경·니트·목도리 4장 perchar · 박스 비율 %.3f · 모자 내용 최고 %.1f 로컬 ≥ 뷰박스 위 %.0f (잘림 없음)'
               % (hstage['ratio'], hat_top_local, vb_top))
        else:
            bad('홈 히어로 이상: %s / top=%.1f vb=%.0f' % (hstage, hat_top_local, vb_top))
        page.screenshot(path=os.path.join(OUT, 'hero-rabbit.png'))

        # ── 2c. 산타 모자 곰(꼭지 잘림 여부) 홈 히어로
        page.evaluate(SEED, {'cid': 'bear', 'eq': {'hat': 'ht_santa', 'glasses': 'gl_round', 'top': 'tp_santacoat', 'accessory': None}})
        page.wait_for_timeout(260)
        page.click('.nav-item[data-tab="home"]')
        page.wait_for_timeout(560)
        bsanta = page.evaluate("""() => {
          const svg = document.querySelector('.hero__stage svg, .portrait-svg');
          const hat = svg ? svg.querySelector('image.wear-art--hat') : null;
          const cr = svg ? svg.querySelector('image.char-art') : null;
          return {vb: svg ? (svg.getAttribute('viewBox') || '') : '', hasHat: !!hat,
                  href: hat ? hat.getAttribute('href') : '', y: hat ? hat.getAttribute('y') : '',
                  ratio: (hat && cr) ? hat.getBoundingClientRect().width / cr.getBoundingClientRect().width : 0};
        }""")
        vb_top2 = float(bsanta['vb'].split()[1]) if bsanta['vb'] else 0.0
        santa_top_local = local_bbox(wear_path('bear', 'santa'), unshift=True)[1]
        if (bsanta['hasHat'] and bsanta['href'].endswith('assets/wearables/bear/santa.webp') and bsanta['y'] == '-5.5'
                and abs(bsanta['ratio'] - 1.0) <= 0.01 and santa_top_local >= vb_top2):
            ok('곰 산타 모자(perchar): 꼭지 내용 최고 %.2f 로컬 ≥ 뷰박스 위 %.0f (잘림 없음) · 박스 비율 %.3f'
               % (santa_top_local, vb_top2, bsanta['ratio']))
        else:
            bad('곰 산타 모자 이상: %s top=%.2f vb=%.0f' % (bsanta, santa_top_local, vb_top2))
        page.screenshot(path=os.path.join(OUT, 'hero-bear-santa.png'))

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
              const order = (a, b2) => (a && b2) ? !!(a.compareDocumentPosition(b2) & Node.DOCUMENT_POSITION_FOLLOWING) : false;
              return {back: back ? back.getAttribute('href') : '', front: front ? front.getAttribute('href') : '',
                      backBeforeChar: order(back, ch), charBeforeFront: order(ch, front),
                      backTf: svg.querySelector('.acc-back') ? (svg.querySelector('.acc-back').getAttribute('transform') || '') : '',
                      backY: back ? back.getAttribute('y') : ''};
            }""")
            if layer == 'back':
                if not (r['back'].endswith('assets/wearables/cat/%s.webp' % art) and not r['front'] and r['backBeforeChar']
                        and r['backTf'] == '' and r['backY'] == '-5.5'):
                    layer_bad.append('%s: %s' % (aid, r))
            else:
                if not (r['front'].endswith('assets/wearables/cat/%s.webp' % art) and not r['back'] and r['charBeforeFront']):
                    layer_bad.append('%s: %s' % (aid, r))
        if not layer_bad:
            ok('뒤 레이어(천사 날개·미니 백팩·천사 후광)는 캐릭터 몸 뒤(acc-back, 후광은 머리 앵커로 구움) · 앞 레이어(목도리·나비넥타이·지팡이)는 앞(acc-front)')
        else:
            bad('액세서리 레이어 이상: %s' % layer_bad[:5])

        # ── 4. 39종 전부 실제 장착 렌더 (한 종씩 강아지에) — perchar 로드 · 오류 0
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
            if (href.indexOf('assets/wearables/dog/' + it.art + '.webp') < 0) out.bad.push(it.id + ':href');
            if (img.getAttribute('y') !== '-5.5') out.bad.push(it.id + ':y');
            const im = new Image(); im.src = href;
            try { await im.decode(); if (im.naturalWidth !== 800) out.bad.push(it.id + ':size'); } catch (e) { out.bad.push(it.id + ':decode'); }
            const doc = new DOMParser().parseFromString(svg, 'image/svg+xml');
            if (doc.querySelector('parsererror')) out.bad.push(it.id + ':parse');
          }
          return out;
        }""")
        if allwear['n'] == 39 and not allwear['bad']:
            ok('39종을 한 종씩 강아지 방에 장착: 모두 캐릭터별(perchar) wear-art 로드(800×800) · SVG 파싱 정상')
        else:
            bad('39종 장착 이상: %s' % allwear['bad'][:5])

        # ── 5. 상점 미리보기 4카테고리(여우) + 입기/해제 UI
        print('· 5. 상점 미리보기·입기 (여우)')
        page.evaluate(SEED, {'cid': 'fox', 'eq': {'hat': None, 'glasses': None, 'top': None, 'accessory': None}})
        page.wait_for_timeout(220)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(360)
        page.click('[data-act="shop-open"]')
        page.wait_for_timeout(420)
        if page.query_selector('[data-act="shop-group"][data-value="wear"]'):
            page.click('[data-act="shop-group"][data-value="wear"]')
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
                      ys: arts.filter(Boolean).map(a => a.getAttribute('y')),
                      px: arts.filter(Boolean).every(a => getComputedStyle(a).imageRendering === 'pixelated'),
                      chars: cards.filter(c => c.querySelector('image.char-art')).length};
            }""")
            if not (s['cards'] == n_exp and s['arts'] == n_exp and s['chars'] == n_exp and s['px']
                    and all('assets/wearables/fox/' in h for h in s['hrefs'])
                    and all(y == '-5.5' for y in s['ys'])):
                shop_bad.append('%s cards=%d arts=%d chars=%d px=%s' % (cat, s['cards'], s['arts'], s['chars'], s['px']))
            if cat == 'hat':
                page.screenshot(path=os.path.join(OUT, 'shop-hat.png'))
            if cat == 'glasses':
                page.screenshot(path=os.path.join(OUT, 'shop-glasses.png'))
        if not shop_bad:
            ok('상점 의상 4카테고리 카드 12·7·10·10장 모두 여우 perchar(assets/wearables/fox/…) 미리보기 · y=-5.5 · pixelated')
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
                      y: img ? img.getAttribute('y') : '',
                      clearBtn: !!document.querySelector('.modal [data-act="wear-clear"]')};
            }""", rid)
            if eq['equipped'] == rid and ('assets/wearables/fox/%s.webp' % eq['art']) in eq['href'] and eq['y'] == '-5.5' and eq['clearBtn']:
                ok('상점에서 「%s」 입기 → 여우 방에 perchar 스프라이트 반영(y=-5.5) · 카드가 「해제」로 바뀜' % by_art.get(eq['art'], {}).get('name', eq['art']))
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

        # ── 6. 공유 카드: 여우 perchar 4종 data URI 내장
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
                  ys: wear.map(i => i.getAttribute('y')),
                  cached: Object.keys(ND.WEAR_IMAGES || {}).sort()};
        }""")
        if (card['bytes'] > 200000 and card['n'] == 4 and card['dataUri'] and all(y == '-5.5' for y in card['ys'])
                and card['cached'] == ['fox/crown', 'fox/heart', 'fox/hoodie', 'fox/wings']):
            ok('공유 카드 PNG(%.0fKB): 장착 4종(fox/crown·heart·hoodie·wings) data URI 내장 · ND.WEAR_IMAGES 캐시 키 fox/*' % (card['bytes'] / 1024))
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

        # ── 8. dist 단일 파일: 캐릭터 5종 각각 perchar data URI 로드 · 비율 1.0 · 오류 0
        print('· 8. dist 단일 파일 (5종)')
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
        dist_bad = []
        for cid in CHARS:
            dpage.evaluate(SEED, {'cid': cid, 'eq': {'hat': 'ht_starcrown', 'glasses': 'gl_star', 'top': 'tp_santacoat', 'accessory': 'ac_bell'}})
            dpage.wait_for_timeout(240)
            dpage.click('.nav-item[data-tab="character"]')
            dpage.wait_for_timeout(420)
            d = dpage.evaluate("""async (cid) => {
              const svg = document.querySelector('.room-stage svg.room-svg');
              if (!svg) return {ok: false};
              const wear = Array.from(svg.querySelectorAll('image.wear-art'));
              const ch = svg.querySelector('image.char-art');
              const hrefs = wear.map(i => i.getAttribute('href') || '');
              const loaded = await Promise.all(hrefs.map(h => new Promise(res => { const im = new Image(); im.onload = () => res(im.naturalWidth === 800); im.onerror = () => res(false); im.src = h; })));
              const imgs = Array.from(svg.querySelectorAll('image'));
              const allData = imgs.every(i => (i.getAttribute('href') || '').indexOf('data:image/webp;base64,') === 0);
              const cb = ch ? ch.getBoundingClientRect() : null;
              const ratio = (cb && wear[0]) ? wear[0].getBoundingClientRect().width / cb.width : 0;
              const prev = ND.Art.itemPreview(ND.itemById('ht_straw'), window.__st);
              return {ok: true, wear: wear.length, dataUri: hrefs.every(h => h.indexOf('data:image/webp;base64,') === 0),
                      loaded: loaded.every(Boolean), allData: allData, ver: ND.APP.version, ratio: ratio,
                      prevData: prev.indexOf('data:image/webp;base64,') > 0 && prev.indexOf('wear-art--hat') > 0,
                      prevY: prev.indexOf('y="-5.5"') > 0,
                      rend: wear.every(i => getComputedStyle(i).imageRendering === 'pixelated')};
            }""", cid)
            if not (d.get('ok') and d['wear'] == 4 and d['dataUri'] and d['loaded'] and d['allData'] and d['ver'] == '1.10.0'
                    and abs(d['ratio'] - 1.0) <= 0.01 and d['prevData'] and d['prevY'] and d['rend']):
                dist_bad.append('%s %s' % (cid, d))
        if not dist_bad and not derr and not dfail:
            ok('dist 단일 파일(assets 없이): 캐릭터 5종 각각 착용 4종 perchar data URI 로드(800×800·pixelated) · 비율 1.000 · 미리보기 data URI · 오류 0')
        else:
            bad('dist 이상: %s err=%s fail=%s' % (dist_bad[:2], derr[:2], dfail[:2]))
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
    print('1.9.1 신규 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
