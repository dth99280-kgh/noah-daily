#!/usr/bin/env python3
"""NOAH Daily 1.7.0 — 쿼터뷰(아이소메트릭) 픽셀 도트 방 배경 후처리.

`images` CLI로 만든 방 배경 3종(1344×756 또는 1152×864 PNG)을 받아
  1) 방 마름모의 기하(꼭짓점·러그 중심)를 맞추는 매핑으로 320×300 room unit 캔버스를 덮습니다.
  2) 1도트 = 1.25 room unit (256×240 도트) 격자로 면적 평균 샘플링 — 캐릭터 도트(2.714×0.46≈1.25)와 같은 격자.
  3) 코지 레트로 방 팔레트(55색)로 양자화합니다.
  4) 배경(백드롭) 잡티를 단색으로 정리하고, 밤 방은 배경을 깊은 남보라(#2B2942)로 바꿉니다.
  5) 도트당 4px(1024×960) 무손실 WebP로 저장합니다.

원본 생성 이미지(작업 영역, 저장소 밖):
  work/v170-art/raw/bg_room.png     ← downloads/art/noah-daily-char-pixel.png 를 --edit (고양이·가구 제거한 빈 쿼터뷰 방)
  work/v170-art/raw/bg_blossom.png  ← 창밖 벚꽃 정원 쿼터뷰 방 (신규 생성)
  work/v170-art/raw/bg_night.png    ← 창밖 별빛 밤하늘 쿼터뷰 방 (신규 생성)

사용: python3 tools/make_room_art_pixel.py [--src /workspace/work/v170-art/raw] [--out assets/rooms]
"""
import argparse
import json
import os

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DOT_U = 1.25              # room unit per dot
W_DOTS, H_DOTS = 256, 240  # 320×300 room unit
PX_PER_DOT = 4             # 출력 WebP: 1024×960

# raw 이미지 → 방 캔버스(320×300) 매핑: x0, y0 (raw px), s = room unit / raw px
CFG = {
    'bg_room':    {'raw': 'bg_room.png',    'x0': 264.0, 'y0': 0.0, 's': 300.0 / 756.0},
    'bg_blossom': {'raw': 'bg_blossom.png', 'x0': 114.0, 'y0': 0.0, 's': 300.0 / 864.0},
    'bg_night':   {'raw': 'bg_night.png',   'x0': 267.0, 'y0': 0.0, 's': 300.0 / 756.0},
}

# 코지 레트로 방 공용 팔레트 (따뜻한 크림·우드·캐러멜 + 벚꽃 분홍·잎 초록·밤 남색·달빛)
PALETTE = [
    '#331C12', '#4A2A1D', '#5E3A26', '#7A4E36', '#96684A',
    '#B47F55', '#C6935F', '#D3A26C', '#DFB47F', '#EAC592', '#F0D3A6',
    '#F7E3C4', '#F3DAB8', '#EED2AE', '#E9C8A2', '#FBF0DC', '#FFF8EC',
    '#F6C9A9', '#EFA987', '#E58A6F', '#D06B58', '#F6D2D8', '#EEAAB8', '#E3889C',
    '#F9C4D2', '#F7A8BF', '#F28CA8', '#D96B8C',
    '#C4DCA6', '#A3C97E', '#7FB262', '#5D9450', '#437844',
    '#CFE8F5', '#A8D4EE', '#7CB8E0', '#5B9BCB',
    '#141C38', '#1E2B52', '#2B3C6E', '#3C528C', '#5A70AC',
    '#FFF3C6', '#FBE29A', '#F4C85E', '#E3AA44',
    '#6E5B4E', '#8E7A6A', '#B7A594', '#D9CCBC', '#3D3A52', '#2F2B42',
]
PAL = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in PALETTE], dtype=np.float32)
WEIGHTS = np.array([2.0, 4.0, 3.0], dtype=np.float32)
NIGHT_BACKDROP = (43, 41, 66)   # #2B2942


def flood_bg(a, thr):
    """테두리에서 연결된 '배경과 비슷한' 픽셀 마스크."""
    h, w, _ = a.shape
    c = a[2, 2].astype(np.float32)
    near = np.abs(a.astype(np.float32) - c).sum(axis=2) < thr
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
    return out


def sample(a, cfg, recolor=None):
    """raw → 256×240 도트 색 (면적 가중 평균)."""
    H, W = a.shape[:2]
    src = a.astype(np.float32).copy()
    if recolor is not None:
        m = flood_bg(a, recolor['thr'])
        src[m] = recolor['rgb']
    else:
        m = flood_bg(a, 30)
        if m.mean() > 0.15:      # 생성 이미지 배경의 잡티 제거 → 단색
            src[m] = np.median(src[m], axis=0)
    s = cfg['s']
    x0, y0 = cfg['x0'], cfg['y0']
    out = np.zeros((H_DOTS, W_DOTS, 3), dtype=np.float32)
    inv = 1.0 / s
    for j in range(H_DOTS):
        ry0, ry1 = y0 + j * DOT_U * inv, y0 + (j + 1) * DOT_U * inv
        iy0, iy1 = int(np.floor(ry0)), int(np.ceil(ry1))
        wy = np.clip(np.arange(iy0, iy1) + 1, ry0, ry1) - np.clip(np.arange(iy0, iy1), ry0, ry1)
        for i in range(W_DOTS):
            rx0, rx1 = x0 + i * DOT_U * inv, x0 + (i + 1) * DOT_U * inv
            ix0, ix1 = int(np.floor(rx0)), int(np.ceil(rx1))
            wx = np.clip(np.arange(ix0, ix1) + 1, rx0, rx1) - np.clip(np.arange(ix0, ix1), rx0, rx1)
            sub = np.zeros((max(1, iy1 - iy0), max(1, ix1 - ix0), 3), dtype=np.float32)
            sub[:] = src[2, 2]
            ya, yb, xa, xb = max(0, iy0), min(H, iy1), max(0, ix0), min(W, ix1)
            if yb > ya and xb > xa:
                sub[ya - iy0:yb - iy0, xa - ix0:xb - ix0] = src[ya:yb, xa:xb]
            wgt = np.outer(wy, wx)
            out[j, i] = (sub * wgt[..., None]).sum(axis=(0, 1)) / max(wgt.sum(), 1e-9)
    return out


def quantize(col):
    flat = col.reshape(-1, 3)
    d = ((flat[:, None, :] - PAL[None, :, :]) ** 2 * WEIGHTS).sum(axis=2)
    idx = d.argmin(axis=1)
    return PAL[idx].reshape(col.shape), idx.reshape(col.shape[:2])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default='/workspace/work/v170-art/raw')
    ap.add_argument('--out', default=os.path.join(ROOT, 'assets', 'rooms'))
    ap.add_argument('--debug', default='/workspace/work/v170-art/out')
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    os.makedirs(args.debug, exist_ok=True)
    meta = {}
    for name, cfg in CFG.items():
        a = np.array(Image.open(os.path.join(args.src, cfg['raw'])).convert('RGB'))
        recolor = {'thr': 26, 'rgb': NIGHT_BACKDROP} if name == 'bg_night' else None
        col = sample(a, cfg, recolor)
        q, idx = quantize(col)
        big = Image.fromarray(q.astype(np.uint8)).resize((W_DOTS * PX_PER_DOT, H_DOTS * PX_PER_DOT), Image.NEAREST)
        path = os.path.join(args.out, name + '.webp')
        big.save(path, 'WEBP', lossless=True, quality=100, method=6)
        big.save(os.path.join(args.debug, name + '.png'))
        info = {'file': os.path.relpath(path, ROOT), 'dots': [W_DOTS, H_DOTS], 'px': [big.width, big.height],
                'colors': int(len(np.unique(idx))), 'kb': round(os.path.getsize(path) / 1024, 1)}
        meta[name] = info
        print(name, json.dumps(info, ensure_ascii=False))
    with open(os.path.join(args.debug, 'rooms_meta.json'), 'w') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print('done →', args.out)


if __name__ == '__main__':
    main()
