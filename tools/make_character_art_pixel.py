#!/usr/bin/env python3
"""NOAH Daily 1.6.0 — 코지 레트로 픽셀 캐릭터 후처리.

생성한 픽셀 아트(순백 배경 PNG)를 받아
  1) 테두리 flood-fill로 배경 제거 (캐릭터 내부 흰 털은 보존)
  2) 캐릭터 영역을 76도트 높이로 다시 샘플링(도트 격자 통일)
  3) 5종 공용 코지 레트로 팔레트(23색)로 양자화 → 어떤 캐릭터든 톤이 같아짐
  4) 200×200 로컬 좌표계(꼭대기 36, 발끝 188, 중심 100)에 8px 배수로 배치
  5) 800×800 무손실 WebP 저장 (도트가 뭉개지지 않게)

사용: python3 tools/make_character_art_pixel.py [--src work/v160-char] [--out assets/characters]
"""
import argparse
import json
import os

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TOP_Y = 36.0      # 머리(또는 귀) 꼭대기 — characters.js 200×200 좌표계
FEET_Y = 188.0    # 발끝
CENTER_X = 100.0
DOTS_H = 56       # 캐릭터 전체 높이(도트)
UNIT = 4          # 200좌표 1단위 = 4px → 캔버스 800×800
dot_px = (FEET_Y - TOP_Y) / DOTS_H * UNIT   # 8.0px

# 코지 레트로 16비트 공용 팔레트 (따뜻한 크림·우드·캐러멜·살구)
PALETTE = [
    '#FFFBF2', '#F8F0E0', '#F3E4C8', '#EAD5B2', '#DFC39D', '#D0AE85',
    '#C99868', '#B8814F', '#A66B3F', '#8A5433', '#6B3E28', '#4A2A1D', '#331C12',
    '#F8E0C0', '#F0D0A8', '#E8B890', '#D8A060',
    '#F09A50', '#E88840', '#D06838',
    '#F8C7B4', '#F0A091', '#E0806C',
]
PAL = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in PALETTE], dtype=np.float32)
PAL_NAMES = PALETTE
INK = (74, 42, 29)   # #4A2A1D — 외곽선 잉크


def flood_background(mn, thr, seed_border=True):
    """테두리에서 시작해 '거의 흰색' 픽셀만 연결해 배경 마스크를 만든다."""
    h, w = mn.shape
    white = mn >= thr
    bg = np.zeros((h, w), dtype=bool)
    stack = [(0, x) for x in range(w) if white[0, x]]
    stack += [(y, 0) for y in range(h) if white[y, 0]]
    stack += [(y, w - 1) for y in range(h) if white[y, w - 1]]
    stack += [(h - 1, x) for x in range(w) if white[h - 1, x]]
    while stack:
        y, x = stack.pop()
        if bg[y, x] or not white[y, x]:
            continue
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
            xx = L
            while xx <= R:
                if white[yy, xx] and not bg[yy, xx]:
                    stack.append((yy, xx))
                    while xx <= R and white[yy, xx]:
                        xx += 1
                else:
                    xx += 1
    return bg


def box_resample(rgb, alpha, nH, nW, y0, y1, x0, x1):
    """(y0:x1) 영역을 nH×nW 도트로 영역평균. 반환: (rgb 도트, alpha 도트)."""
    h, w, _ = rgb.shape
    ys = np.linspace(y0, y1, nH + 1)
    xs = np.linspace(x0, x1, nW + 1)
    pre = rgb.astype(np.float64) * alpha[..., None]
    col = np.zeros((nH, nW, 3))
    alp = np.zeros((nH, nW))
    wsum = np.zeros((nH, nW))
    # 행/열 경계를 픽셀 단위 가중치로 누적 (면적 가중)
    for i in range(nH):
        ya, yb = ys[i], ys[i + 1]
        ry0, ry1 = int(np.floor(ya)), int(np.ceil(yb))
        for j in range(nW):
            xa, xb = xs[j], xs[j + 1]
            rx0, rx1 = int(np.floor(xa)), int(np.ceil(xb))
            ry1c, rx1c = min(ry1, h), min(rx1, w)
            if ry1c <= ry0 or rx1c <= rx0:
                continue
            wy = np.clip(np.arange(ry0, ry1c) + 1, ya, yb) - np.clip(np.arange(ry0, ry1c), ya, yb)
            wx = np.clip(np.arange(rx0, rx1c) + 1, xa, xb) - np.clip(np.arange(rx0, rx1c), xa, xb)
            if not len(wy) or not len(wx):
                continue
            wgt = np.outer(wy, wx)
            wsum[i, j] = wgt.sum()
            col[i, j] = (pre[ry0:ry1c, rx0:rx1c] * wgt[..., None]).sum(axis=(0, 1))
            alp[i, j] = (alpha[ry0:ry1c, rx0:rx1c] * wgt).sum()
    safe = np.maximum(wsum, 1e-9)
    alp = alp / safe
    col = col / safe[..., None]
    # 알파로 나눠 흰 배경 번짐 제거
    prem = col * alp[..., None]
    A = np.clip(alp, 1e-3, 1.0)[..., None]
    col = prem / A
    return np.clip(col, 0, 255), alp


def quantize(col, mask):
    """도트 색을 공용 팔레트로 양자화 (가중 RGB 거리, 사람 눈에 민감한 G 가중)."""
    out = col.copy()
    flat = col.reshape(-1, 3)
    d = ((flat[:, None, :] - PAL[None, :, :]) ** 2 * np.array([2.0, 4.0, 3.0])).sum(axis=2)
    idx = d.argmin(axis=1)
    q = PAL[idx].reshape(col.shape)
    out[mask] = q[mask]
    return out, idx.reshape(mask.shape)


def feet_center_x(mask_dots):
    ys = np.where(mask_dots.any(axis=1))[0]
    if len(ys) == 0:
        return mask_dots.shape[1] / 2.0
    y1 = ys.max()
    band = mask_dots[max(0, y1 - 3):y1 + 1]
    ws = band.sum(axis=0)
    if ws.sum() == 0:
        return mask_dots.shape[1] / 2.0
    return float((ws * np.arange(len(ws))).sum() / ws.sum())


def build(cid, src_path, out_path, boost=1.0):
    rgb = np.array(Image.open(src_path).convert('RGB'))
    mn = rgb.min(axis=2)
    bg = flood_background(mn, 248.0)
    alpha_hi = (~bg).astype(np.float32)
    ys, xs = np.where(alpha_hi > 0.5)
    if len(ys) == 0:
        raise SystemExit('%s: 캐릭터를 찾지 못했습니다' % cid)
    y0, y1 = ys.min(), ys.max() + 1
    x0, x1 = xs.min(), xs.max() + 1
    # 도트 격자를 살짝 넉넉히 (한 도트 여백)
    bh, bw = y1 - y0, x1 - x0
    nH = DOTS_H
    nW = max(1, int(round(nH * bw / bh)))
    col, alp = box_resample(rgb, alpha_hi, nH, nW, y0, y1, x0, x1)
    col, idx = quantize(col, np.ones((nH, nW), dtype=bool))
    # 하드 알파 (16비트 스프라이트 느낌) — 절반 이상 덮인 도트만 남김
    mask = alp >= 0.42
    # 고립 도트 제거 (대각선만 붙은 한 점)
    for _ in range(2):
        n = np.zeros_like(mask, dtype=int)
        p = np.pad(mask, 1)
        n = p[:-2, 1:-1].astype(int) + p[2:, 1:-1].astype(int) + p[1:-1, :-2].astype(int) + p[1:-1, 2:].astype(int)
        lonely = mask & (n == 0)
        if not lonely.any():
            break
        mask[lonely] = False

    # 실루엣 1도트 잉크 외곽선 (5종 공통 — 16비트 스프라이트 느낌)
    p = np.pad(mask, 1)
    dil = (p[1:-1,1:-1] | p[:-2,1:-1] | p[2:,1:-1] | p[1:-1,:-2] | p[1:-1,2:] |
           p[:-2,:-2] | p[:-2,2:] | p[2:,:-2] | p[2:,2:])
    ring = dil & ~mask
    mask = mask | ring

    # 200 좌표 배치
    dot_unit = (FEET_Y - TOP_Y) / nH * boost
    cx_dots = feet_center_x(mask)
    # 좌상단 dot 의 200 좌표
    left_units = CENTER_X - cx_dots * dot_unit
    top_units = FEET_Y - nH * dot_unit

    canvas_dots_h = int(np.ceil(200.0 / dot_unit)) + 2
    canvas_dots_w = int(np.ceil(200.0 / dot_unit)) + 2
    # dot 격자 캔버스에 그대로 올린다 (모든 도트가 같은 크기 — 200좌표 배수)
    img = np.zeros((canvas_dots_h, canvas_dots_w, 4), dtype=np.uint8)
    # 프레임 안의 도트 정렬: left_units/dot_unit 위치가 도트 격자에 맞도록
    off_x = int(round(left_units / dot_unit))
    off_y = int(round(top_units / dot_unit))
    # 도트 한 칸 = dot_unit(200좌표) = dot_unit*UNIT px
    px_per_dot = dot_unit * UNIT
    W = int(round(200.0 * UNIT / (dot_unit))) * 1  # unused
    # 최종 캔버스는 800×800 이지만 도트가 정수 px 이 되도록 px_per_dot 를 반올림
    px_per_dot_i = int(round(px_per_dot))
    out_size = int(round(200.0 * UNIT))
    final = Image.new('RGBA', (out_size, out_size), (0, 0, 0, 0))
    # 발끝을 정확히 FEET_Y 에 맞춘다 (도트 px 반올림 오차 보정)
    base_y = int(round(FEET_Y * UNIT)) - nH * px_per_dot_i
    base_x = int(round(CENTER_X * UNIT)) - int(round(cx_dots * px_per_dot_i))
    for i in range(nH):
        for j in range(nW):
            if not mask[i, j]:
                continue
            gx = off_x + j
            gy = off_y + i
            x = base_x + j * px_per_dot_i
            y = base_y + i * px_per_dot_i
            if ring[i, j]:
                r, g, b = INK
            else:
                r, g, b = col[i, j].astype(int)
            # 미세한 세로 오프셋 오차를 막기 위해 도트는 정수 크기 블록으로
            blk = Image.new('RGBA', (px_per_dot_i, px_per_dot_i), (int(r), int(g), int(b), 255))
            final.alpha_composite(blk, (max(0, x), max(0, y)))
    final.save(out_path, 'WEBP', lossless=True, quality=100, method=6)
    info = {
        'file': os.path.relpath(out_path, ROOT),
        'dots': [nW, nH],
        'dot_px': px_per_dot_i,
        'char_top': round(top_units, 1),
        'char_bottom': round(top_units + nH * dot_unit, 1),
        'char_left': round(left_units, 1),
        'char_right': round(left_units + nW * dot_unit, 1),
        'char_w': round(nW * dot_unit, 1),
        'char_h': round(nH * dot_unit, 1),
        'kb': round(os.path.getsize(out_path) / 1024, 1),
        'colors': len(np.unique(idx[mask])),
        'facing_center': round(cx_dots * dot_unit + left_units, 1),
    }
    return final, info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default='work/v160-char')
    ap.add_argument('--out', default=os.path.join('assets', 'characters'))
    ap.add_argument('--debug', default='work/v160-char/debug')
    ap.add_argument('--scale', default='')
    ap.add_argument('--only', default='')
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

    ids = args.only.split(',') if args.only else ['rabbit', 'cat', 'dog', 'bear', 'fox']
    meta = {}
    for cid in ids:
        final, info = build(cid, os.path.join(src, cid + '.png'), os.path.join(out, cid + '.webp'),
                            boosts.get(cid, 1.0))
        meta[cid] = info
        # 검증용 디버그: 낮 벽 / 밤 배경 위 합성 + 1:1 크롭
        for bgname, color in (('wall', (251, 237, 226, 255)), ('night', (59, 58, 94, 255))):
            db = Image.new('RGBA', final.size, color)
            db.alpha_composite(final)
            db.convert('RGB').save(os.path.join(dbg, '%s-%s.png' % (cid, bgname)))
        print(cid, json.dumps(info, ensure_ascii=False))
    with open(os.path.join(dbg, 'meta.json'), 'w') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print('done →', out)


if __name__ == '__main__':
    main()
