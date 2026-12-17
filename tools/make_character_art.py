#!/usr/bin/env python3
"""NOAH Daily 1.5.0 — 파스텔 캐릭터 일러스트 후처리.

생성한 일러스트(순백 배경 PNG)를 받아
  1) 외곽 flood-fill로 배경을 지우고 (캐릭터 내부의 흰 털은 보존)
  2) 경계에 알파 페더링 + 흰 배경 색 번짐 제거(unpremultiply)
  3) 캐릭터가 200×200 로컬 좌표(발끝 y=188, 몸 중심 x=100)에 맞도록 정규화
  4) 512×512 RGBA WebP로 저장

사용: python3 tools/make_character_art.py [--src work/v150-char] [--out assets/characters]
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 목표 좌표계 (characters.js 의 200×200 로컬 좌표계와 동일)
TOP_Y = 36.0      # 머리(또는 귀) 꼭대기
FEET_Y = 188.0    # 발끝
CENTER_X = 100.0
OUT_SIZE = 512


def flood_background(mn, x0, y0):
    """테두리에서 시작해 '거의 흰색' 픽셀만 연결해 배경 마스크를 만든다."""
    h, w = mn.shape
    bg = np.zeros((h, w), dtype=bool)
    # BFS를 numpy 스캔라인으로: 각 행에서 흰 구간을 따라 좌우로 확장
    starts = []
    for x in range(w):
        if mn[0, x] >= x0:
            starts.append((0, x))
    for y in range(h):
        if mn[y, 0] >= x0:
            starts.append((y, 0))
        if mn[y, w - 1] >= x0:
            starts.append((y, w - 1))
    stack = starts
    white = mn >= x0
    while stack:
        y, x = stack.pop()
        if bg[y, x] or not white[y, x]:
            continue
        # 행 단위 확장
        L = x
        while L - 1 >= 0 and white[y, L - 1] and not bg[y, L - 1]:
            L -= 1
        R = x
        while R + 1 < w and white[y, R + 1] and not bg[y, R + 1]:
            R += 1
        bg[y, L:R + 1] = True
        for yy in (y - 1, y + 1):
            if yy < 0 or yy >= h:
                continue
            row_white = white[yy]
            row_bg = bg[yy]
            xx = L
            while xx <= R:
                if row_white[xx] and not row_bg[xx]:
                    stack.append((yy, xx))
                    # 연속 구간 건너뛰기
                    while xx <= R and row_white[xx]:
                        xx += 1
                else:
                    xx += 1
    return bg


def dilate(mask, it=1):
    m = mask.copy()
    for _ in range(it):
        p = np.pad(m, 1, constant_values=False)
        m = (p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:] |
             p[:-2, :-2] | p[:-2, 2:] | p[2:, :-2] | p[2:, 2:])
    return m


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def cut_background(rgb, thr=247.0):
    """순백 배경 제거 + 경계 알파 페더링. 반환: (RGBA float, alpha mask)."""
    a = rgb.astype(np.float32)
    mn = a.min(axis=2)
    bg = flood_background(mn, thr, 0)
    solid = ~bg
    band = dilate(bg, 2) & ~bg          # 배경에 닿은 얇은 띠
    alpha = solid.astype(np.float32)
    # 띠 안쪽은 밝기에 따라 부드럽게 (250 이상 → 완전 투명, 242 이하 → 불투명)
    soft = 1.0 - smoothstep(242.0, 250.0, mn[band])
    alpha[band] = np.minimum(alpha[band], soft)
    # 살짝 번지는 느낌으로 1px 페더
    al = Image.fromarray((np.clip(alpha, 0, 1) * 255).astype(np.uint8), 'L').filter(
        ImageFilter.GaussianBlur(1.0))
    alpha = np.array(al).astype(np.float32) / 255.0
    # 흰 배경 번짐 제거 (unpremultiply)
    A = np.clip(alpha, 1e-3, 1.0)[..., None]
    col = (a - (1.0 - A) * 255.0) / A
    col = np.clip(col, 0, 255)
    out = np.dstack([col, np.clip(alpha, 0, 1) * 255.0])
    return out


def body_center_x(alpha):
    """발끝(아래 8% 구간)의 가로 무게중심 → 몸통 중심."""
    ys = np.where(alpha > 20)[0]
    if len(ys) == 0:
        return alpha.shape[1] / 2.0
    y1 = ys.max()
    band = alpha[max(0, y1 - int(alpha.shape[0] * 0.06)):y1 + 1]
    ws = band.sum(axis=0)
    if ws.sum() <= 0:
        return alpha.shape[1] / 2.0
    return float((ws * np.arange(len(ws))).sum() / ws.sum())


def normalize(rgba, scale_boost=1.0):
    """캐릭터를 200×200 로컬 좌표(꼭대기 TOP_Y, 발끝 FEET_Y, 중심 CENTER_X)에 맞춘다."""
    alpha = rgba[..., 3] / 255.0
    ys, xs = np.where(alpha > 0.12)
    if len(ys) == 0:
        raise SystemExit('캐릭터를 찾지 못했습니다')
    top, bot = ys.min(), ys.max()
    h = bot - top + 1
    target_h = (FEET_Y - TOP_Y)
    k = target_h / h * scale_boost          # 원본 px → 200-좌표 단위
    cx = body_center_x(alpha)
    # 200-space 캔버스에 배치: 발끝 FEET_Y, 몸 중심 CENTER_X
    return {
        'k': k,
        'px': CENTER_X - cx * k,
        'py': FEET_Y - bot * k,
        'w': rgba.shape[1] * k,
        'h': rgba.shape[0] * k,
        'top': top * k + (FEET_Y - bot * k),
        'bottom': FEET_Y,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default='work/v150-char')
    ap.add_argument('--out', default=os.path.join('assets', 'characters'))
    ap.add_argument('--debug', default=os.path.join('work', 'v150-char', 'debug'))
    ap.add_argument('--scale', default='')
    args = ap.parse_args()

    src = args.src if os.path.isabs(args.src) else os.path.join('/workspace', args.src)
    out = args.out if os.path.isabs(args.out) else os.path.join(ROOT, args.out)
    dbg = args.debug if os.path.isabs(args.debug) else os.path.join('/workspace', args.debug)
    os.makedirs(out, exist_ok=True)
    os.makedirs(dbg, exist_ok=True)

    boosts = {}
    for pair in args.scale.split(','):
        if '=' in pair:
            k, v = pair.split('=')
            boosts[k.strip()] = float(v)

    meta = {}
    for cid in ['rabbit', 'cat', 'dog', 'bear', 'fox']:
        path = os.path.join(src, cid + '-a.png')
        rgb = np.array(Image.open(path).convert('RGB'))
        rgba = cut_background(rgb)
        box = normalize(rgba, boosts.get(cid, 1.0))
        k2 = OUT_SIZE / 200.0          # 200-좌표 1단위 → 512px
        img = Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), 'RGBA')
        size = (max(1, int(round(box['w'] * k2))), max(1, int(round(box['h'] * k2))))
        resized = img.resize(size, Image.LANCZOS)
        final = Image.new('RGBA', (OUT_SIZE, OUT_SIZE), (0, 0, 0, 0))
        # 200-좌표 (0,0)-(200,200) 이 512×512 캔버스 전체가 되도록 고정 배치
        final.paste(resized, (int(round(box['px'] * k2)), int(round(box['py'] * k2))), resized)
        px, py = 0.0, 0.0
        dst = os.path.join(out, cid + '.webp')
        final.save(dst, 'WEBP', quality=92, method=6)
        meta[cid] = {'file': os.path.relpath(dst, ROOT), 'kb': round(os.path.getsize(dst) / 1024, 1),
                     'char_top': round(float(box['top']), 1), 'char_left': round(float(box['px']), 1),
                     'char_w': round(float(box['w']), 1), 'char_h': round(float(box['h']) - (188.0 - (box['top'] or 0)), 1)}
        # 검증용 디버그: 밝은 벽/어두운 밤 배경 위 합성
        for bgname, color in (('wall', (251, 237, 226, 255)), ('night', (59, 58, 94, 255))):
            db = Image.new('RGBA', final.size, color)
            db.alpha_composite(final)
            db.convert('RGB').save(os.path.join(dbg, '%s-%s.png' % (cid, bgname)))
        print(cid, meta[cid])
    print('done →', out)


if __name__ == '__main__':
    main()
