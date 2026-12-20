#!/usr/bin/env python3
"""NOAH Daily 쿼터뷰(아이소메트릭) 픽셀 도트 방 배경 후처리 — 1.7.0 3종 + 1.8.0 계절 6종.

`images` CLI로 만든 방 배경 PNG를 받아
  1) 방 마름모의 기하(꼭짓점·러그 중심)를 맞추는 매핑(1.7.0 3종) 또는 그대로(1.8.0 6종) 320×300 room unit 캔버스를 덮습니다.
  2) 1도트 = 1.25 room unit (256×240 도트) 격자로 면적 평균 샘플링 — 캐릭터 도트(2.714×0.46≈1.25)와 같은 격자.
  3) 코지 레트로 방 팔레트로 양자화합니다.
     - 1.7.0 3종: 기본 55색 팔레트
     - 1.8.0 계절 6종: 기본 55색 + 계절 확장 25색(아쿠아·노을 피치·앰버·브릭/커피·레드·세이지)
  4) 배경(백드롭) 잡티를 단색으로 정리하고, 밤 방은 배경을 깊은 남보라(#2B2942)로 바꿉니다.
  5) 도트당 4px(1024×960) 무손실 WebP로 저장합니다.

원본 생성 이미지(작업 영역, 저장소 밖):
  1.7.0
    work/v170-art/raw/bg_room.png     ← downloads/art/noah-daily-char-pixel.png 를 --edit (고양이·가구 제거한 빈 쿼터뷰 방)
    work/v170-art/raw/bg_blossom.png  ← 창밖 벚꽃 정원 쿼터뷰 방 (신규 생성, 1152×864)
    work/v170-art/raw/bg_night.png    ← 창밖 별빛 밤하늘 쿼터뷰 방 (신규 생성, 1344×756)
  1.8.0 (모두 assets/rooms/bg_room.webp 를 --edit 한 1024×960 PNG → 기본 방과 같은 구도·창문·러그)
    work/v180-art/raw/bg_forest.png   ← 숲속 오두막 (창밖 소나무 숲·세이지 몰딩·잎 그림자)
    work/v180-art/raw/bg_beach.png    ← 바닷가 일몰 (노을 바다·복숭아 벽·모래빛 러그)
    work/v180-art/raw/bg_xmas.png     ← 크리스마스 방 (눈 내리는 밤·홀리 장식·베리 레드 러그)
    work/v180-art/raw/bg_sea.png      ← 여름 바다 (청록 바다·아쿠아 벽·스트라이프 러그)
    work/v180-art/raw/bg_autumn.png   ← 가을 단풍 (단풍나무·앰버 벽·낙엽)
    work/v180-art/raw/bg_cafe.png     ← 아늑한 카페 (브릭 웨인스코팅·짙은 커피 원목·카라멜 러그)

사용: python3 tools/make_room_art_pixel.py [--src-v170 /workspace/work/v170-art/raw] [--src-v180 /workspace/work/v180-art/raw] [--out assets/rooms]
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

# 1.7.0 raw 이미지 → 방 캔버스(320×300) 매핑: x0, y0 (raw px), s = room unit / raw px
CFG = {
    'bg_room':    {'raw': 'bg_room.png',    'x0': 264.0, 'y0': 0.0, 's': 300.0 / 756.0},
    'bg_blossom': {'raw': 'bg_blossom.png', 'x0': 114.0, 'y0': 0.0, 's': 300.0 / 864.0},
    'bg_night':   {'raw': 'bg_night.png',   'x0': 267.0, 'y0': 0.0, 's': 300.0 / 756.0},
}
# 1.8.0 계절 6종: bg_room.webp(1024×960)를 편집한 결과라 1:1 매핑 (4px = 1도트)
SEASON_CFG = {
    'bg_forest': {'raw': 'bg_forest.png'},
    'bg_beach':  {'raw': 'bg_beach.png'},
    'bg_xmas':   {'raw': 'bg_xmas.png'},
    'bg_sea':    {'raw': 'bg_sea.png'},
    'bg_autumn': {'raw': 'bg_autumn.png'},
    'bg_cafe':   {'raw': 'bg_cafe.png'},
}

# 코지 레트로 방 공용 팔레트 (따뜻한 크림·우드·캐러멜 + 벚꽃 분홍·잎 초록·밤 남색·달빛)
PALETTE_170 = [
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
# 1.8.0 계절 확장 25색 (여름 바다 아쿠아 · 노을 피치 · 가을 앰버 · 카페 브릭/커피 · 크리스마스 레드 · 숲 세이지)
PALETTE_180 = PALETTE_170 + [
    '#D2E9E4', '#B5D6CF', '#9AC8C4', '#8FCFD8', '#6FB8CC',
    '#EBBA91', '#F7CDA8', '#F9D9BC', '#FDE6D2', '#E8A37A', '#D98A65',
    '#F0DC9C', '#E8C078', '#D89450', '#C0783C',
    '#D89A63', '#C08050', '#A86C3C', '#8A5630', '#F2D8B8',
    '#B04A52', '#8E3340',
    '#B4B490', '#9C9C78', '#7F9A72',
]
WEIGHTS = np.array([2.0, 4.0, 3.0], dtype=np.float32)
NIGHT_BACKDROP = (43, 41, 66)   # #2B2942


def to_pal(hexes):
    return np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in hexes], dtype=np.float32)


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


def sample_170(a, cfg, recolor=None):
    """1.7.0 raw → 256×240 도트 색 (면적 가중 평균)."""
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


def sample_180(a):
    """1.8.0 raw(1024×960) → 256×240 도트 (정확히 4×4 블록 평균)."""
    H, W = a.shape[:2]
    assert (W, H) == (W_DOTS * PX_PER_DOT, H_DOTS * PX_PER_DOT), (W, H)
    src = a.astype(np.float32).copy()
    m = flood_bg(a, 30)
    if m.mean() > 0.15:
        src[m] = np.median(src[m], axis=0)
    return src.reshape(H_DOTS, PX_PER_DOT, W_DOTS, PX_PER_DOT, 3).mean(axis=(1, 3))


def quantize(col, pal):
    flat = col.reshape(-1, 3)
    d = ((flat[:, None, :] - pal[None, :, :]) ** 2 * WEIGHTS).sum(axis=2)
    idx = d.argmin(axis=1)
    return pal[idx].reshape(col.shape), idx.reshape(col.shape[:2])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src-v170', default='/workspace/work/v170-art/raw')
    ap.add_argument('--src-v180', default='/workspace/work/v180-art/raw')
    ap.add_argument('--out', default=os.path.join(ROOT, 'assets', 'rooms'))
    ap.add_argument('--debug', default='/workspace/work/v180-art/out')
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    os.makedirs(args.debug, exist_ok=True)
    meta = {}
    jobs = []
    for name, cfg in CFG.items():
        jobs.append((name, os.path.join(args.src_v170, cfg['raw']), 170, cfg))
    for name, cfg in SEASON_CFG.items():
        jobs.append((name, os.path.join(args.src_v180, cfg['raw']), 180, cfg))
    for name, raw, ver, cfg in jobs:
        a = np.array(Image.open(raw).convert('RGB'))
        if ver == 170:
            recolor = {'thr': 26, 'rgb': NIGHT_BACKDROP} if name == 'bg_night' else None
            col = sample_170(a, cfg, recolor)
            q, idx = quantize(col, to_pal(PALETTE_170))
        else:
            col = sample_180(a)
            q, idx = quantize(col, to_pal(PALETTE_180))
        big = Image.fromarray(q.astype(np.uint8)).resize((W_DOTS * PX_PER_DOT, H_DOTS * PX_PER_DOT), Image.NEAREST)
        path = os.path.join(args.out, name + '.webp')
        big.save(path, 'WEBP', lossless=True, quality=100, method=6)
        big.save(os.path.join(args.debug, name + '.png'))
        info = {'file': os.path.relpath(path, ROOT), 'dots': [W_DOTS, H_DOTS], 'px': [big.width, big.height],
                'colors': int(len(np.unique(idx))), 'kb': round(os.path.getsize(path) / 1024, 1), 'ver': ver}
        meta[name] = info
        print(name, json.dumps(info, ensure_ascii=False))
    with open(os.path.join(args.debug, 'rooms_meta.json'), 'w') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print('done →', args.out)


if __name__ == '__main__':
    main()
