#!/usr/bin/env python3
"""NOAH Daily 1.11.0 — 치비 셀 애니 캐릭터 5종 매팅·정규화 (800×800 RGBA WebP).

입력:
  · downloads/art/noah-daily-char2-chibi.png — 사용자가 고른 기준 시안(고양이)
  · work/v1110-art/raw/{rabbit,dog,bear,fox}_edit.png — 시안을 `images --edit`으로 종만 바꾼 생성 원본
    (같은 그림체·같은 구도·같은 복숭아 배경 #FFDABF)
후처리:
  1) 평평한 복숭아 배경(#FFDABF)과 아래쪽 분홍 접지 그림자를 테두리 플러드 필로 제거
  2) 경계 안티에일리어싱 픽셀은 알파 합성 역산 + 배경색 제거(decontaminate) → 배경색 할로 0
  3) 짙은 갈색 눈 두 덩어리(detect_eyes)의 반간격이 100px(= 200 로컬 25단위)가 되도록 5종 크기를 통일
     → 눈 중심 x = 100 로컬, 발끝 y = 188 로컬 (모든 종이 같은 얼굴·몸 크기)
  4) 작은 별·반짝임은 본체와 같은 변환으로 함께 이동(캔버스 밖으로 나가면 잘림)
출력: assets/characters/{rabbit,cat,dog,bear,fox}.webp (800×800 RGBA, lossy q92 — 무손실 175~190KB/장 대비 1/5)
      + work/v1110-art/out/characters/meta.json (눈 좌표 등 실측값)
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image

ROOT = '/workspace'
ASSETS = '/workspace/work/noah-daily-v1110/assets/characters'
OUT = '/workspace/work/v1110-art/out/characters'
os.makedirs(OUT, exist_ok=True)

S = 4.0            # 200 로컬 좌표 1단위 = 4px → 800×800
CANVAS = 800
TOP_Y = 36.0       # 머리(귀 끝) 꼭대기 — characters.js 200×200 좌표계
FEET_Y = 188.0     # 발끝
CENTER_X = 100.0

BG = np.array([255.0, 218.0, 191.0])
SHADOW = np.array([243.0, 189.0, 168.0])


def bg_like_mask(rgb):
    """배경(#FFDABF) 또는 그 위의 분홍 접지 그림자(평평한 곱셈톤)에 가까운 픽셀."""
    C = rgb.astype(np.float32)
    v = SHADOW - BG
    w = C - BG
    t = (w * v).sum(axis=2) / (v * v).sum()
    proj = BG + t[..., None] * v
    d = np.sqrt(((C - proj) ** 2).sum(axis=2))
    d_bg = np.sqrt(((C - BG) ** 2).sum(axis=2))
    d_sh = np.sqrt(((C - SHADOW) ** 2).sum(axis=2))
    # 배경·그림자 색깔의 좁은 띠(밝기 변화 포함)만 배경류로 본다. 크림 털(G,B가 배경보다 높음)은 제외.
    ok = (np.minimum(d, np.minimum(d_bg, d_sh)) < 16) & (t > -0.35) & (t < 1.25) & (C[..., 2] < BG[2] + 16) & (C[..., 1] < BG[1] + 16)
    # 살짝 어두운 그림자 가장자리(혼합)도 포함
    ok |= (d_bg < 10)
    return ok


def matte(path):
    im = cv2.imread(path, cv2.IMREAD_COLOR)
    rgb = im[:, :, ::-1].copy()
    h, w, _ = rgb.shape
    bl = bg_like_mask(rgb)
    # 테두리에서 플러드 필(배경류 픽셀만 연결)
    ff = np.zeros((h + 2, w + 2), np.uint8)
    flood = bl.astype(np.uint8) * 255
    mask = np.zeros((h + 2, w + 2), np.uint8)
    # 전체 배경류 마스크 중 테두리에 연결된 성분만 배경으로
    n, lab, stats, _ = cv2.connectedComponentsWithStats(flood, 8)
    bg_ids = set(lab[0, :].tolist()) | set(lab[-1, :].tolist()) | set(lab[:, 0].tolist()) | set(lab[:, -1].tolist())
    bg_ids.discard(0)
    bg_mask = np.isin(lab, list(bg_ids))
    fg = ~bg_mask
    return rgb, fg


def clean_components(fg, min_area=140):
    n, lab, stats, _ = cv2.connectedComponentsWithStats(fg.astype(np.uint8), 8)
    if n <= 1:
        return fg
    areas = [(stats[i, cv2.CC_STAT_AREA], i) for i in range(1, n)]
    areas.sort(reverse=True)
    main_area, main_id = areas[0]
    keep = np.zeros_like(fg)
    kept = []
    for a, i in areas:
        if a < min_area:
            continue
        # 본체에서 너무 멀리 떨어진 잡티(배경 얼룩)는 버린다
        x, y, ww, hh = stats[i, cv2.CC_STAT_LEFT], stats[i, cv2.CC_STAT_TOP], stats[i, cv2.CC_STAT_WIDTH], stats[i, cv2.CC_STAT_HEIGHT]
        if i != main_id and (ww > 120 or hh > 120):
            continue
        keep |= (lab == i)
        kept.append((a, i, x, y, ww, hh))
    return keep, main_id, kept


def soft_alpha(rgb, fg):
    """fg 불리언 마스크 주변 2px 띠에 알파 합성 역산 + 배경색 제거."""
    h, w, _ = rgb.shape
    C = rgb.astype(np.float32)
    fg_u8 = fg.astype(np.uint8)
    # 확실한 내부(침식 2px)와 확실한 외부(배경)
    k3 = np.ones((3, 3), np.uint8)
    core = cv2.erode(fg_u8, k3, iterations=1) > 0
    core2 = cv2.erode(fg_u8, k3, iterations=2) > 0
    band = fg & ~core2  # 경계 띠(fg 안쪽 2px)
    bgm = ~fg
    # 배경색: 전역적으로 균일(평평한 복숭아). 가장자리 혼합도 BG 기준.
    B = BG[None, None, :]
    # 가장 가까운 내부 픽셀의 색을 전경색 추정으로 사용
    dist, labels = cv2.distanceTransformWithLabels((~core).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    # 라벨 → 내부 픽셀 좌표 매핑
    ys, xs = np.where(core)
    lbl_core = labels[core]
    # labels for DIST_LABEL_PIXEL: 0-based labels for zero pixels in (~core==0 → core) order? Build mapping via np.unique
    # 안전하게: 각 라벨 값마다 내부 픽셀 좌표를 평균으로 매핑
    lut_y = np.zeros(int(labels.max()) + 1, np.float32)
    lut_x = np.zeros(int(labels.max()) + 1, np.float32)
    lut_c = np.zeros((int(labels.max()) + 1, 3), np.float32)
    cnt = np.zeros(int(labels.max()) + 1, np.float32)
    np.add.at(lut_y, labels[core], ys)
    np.add.at(lut_x, labels[core], xs)
    np.add.at(lut_c, labels[core], C[core])
    np.add.at(cnt, labels[core], 1)
    valid = cnt > 0
    lut_y[valid] /= cnt[valid]; lut_x[valid] /= cnt[valid]; lut_c[valid] /= cnt[valid][:, None]

    alpha = np.zeros((h, w), np.float32)
    alpha[core] = 1.0
    out = C.copy()

    by, bx = np.where(band)
    for y, x in zip(by, bx):
        lb = labels[y, x]
        if lb == 0 or not valid[lb]:
            alpha[y, x] = 1.0
            continue
        F = lut_c[lb]
        # 전경색이 배경과 거의 같으면(크림 털 vs 복숭아) 알파를 1로 유지
        v = F - B[0, 0]
        denom = float((v * v).sum())
        if denom < 900:   # |F-B| < 30 → 구분이 어려운 털 색: 그대로 불투명
            alpha[y, x] = 1.0
            out[y, x] = C[y, x]
            continue
        c = C[y, x]
        a = float(((c - B[0, 0]) * v).sum() / denom)
        a = max(0.0, min(1.0, a))
        alpha[y, x] = a
        if a > 0.02:
            out[y, x] = np.clip(B[0, 0] + (c - B[0, 0]) / max(a, 0.35), 0, 255)
        else:
            out[y, x] = F
    # 경계 바깥쪽(배경으로 분류됐지만 실제로는 반투명 가장자리) 1px도 살펴서 부드럽게? 
    # → 배경으로 분류된 픽셀은 완전 투명(0) 유지 (할로 없음).
    rgba = np.dstack([np.clip(out, 0, 255), alpha * 255.0]).astype(np.uint8)
    return rgba


def detect_eyes(rgba):
    """큼직한 짙은 갈색 눈 두 덩어리의 무게중심을 찾는다 (1024 raw 좌표)."""
    rgb = rgba[..., :3].astype(np.int16)
    a = rgba[..., 3]
    dark = ((a > 128) & (rgb[..., 0] < 150) & (rgb[..., 1] < 120) & (rgb[..., 2] < 115)).astype(np.uint8)
    n, lab, st, cen = cv2.connectedComponentsWithStats(dark, 8)
    cand = []
    for i in range(1, n):
        area = st[i, cv2.CC_STAT_AREA]
        ww, hh = st[i, cv2.CC_STAT_WIDTH], st[i, cv2.CC_STAT_HEIGHT]
        fill = area / float(ww * hh)
        if 2500 < area < 12000 and 0.75 < ww / float(hh) < 1.35 and fill > 0.35:
            cand.append((area, float(cen[i][0]), float(cen[i][1]), int(ww), int(hh)))
    if len(cand) < 2:
        raise RuntimeError('eyes not found: %s' % (cand,))
    cand.sort(key=lambda t: -t[0])
    # y가 비슷한 상위 두 덩어리
    top2 = sorted(cand[:4], key=lambda t: -t[0])[:2]
    l, r = sorted(top2, key=lambda t: t[1])
    return l, r


def normalize(rgba):
    """눈 간격을 기준(200로컬 25단위 = 100px 반간격)으로 5종 크기를 통일하고,
    눈 중점 x → 100로컬, 발끝 → 188로컬에 맞춘다."""
    l, r = detect_eyes(rgba)
    midx = (l[1] + r[1]) / 2.0
    half = (r[1] - l[1]) / 2.0
    ys, xs = np.where(rgba[..., 3] > 24)
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    s = 100.0 / half
    tx = CENTER_X * S - midx * s
    ty = FEET_Y * S - y1 * s
    M = np.array([[s, 0, tx], [0, s, ty]], np.float32)
    f = rgba.astype(np.float32)
    pre = np.dstack([f[..., :3] * (f[..., 3:4] / 255.0), f[..., 3:4]])
    pre_r = cv2.warpAffine(pre, M, (CANVAS, CANVAS), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    a = pre_r[..., 3:4] / 255.0
    rgb_r = np.where(a > 1e-4, pre_r[..., :3] / np.maximum(a, 1e-4), 0)
    out = np.dstack([np.clip(rgb_r, 0, 255), np.clip(pre_r[..., 3:4], 0, 255)]).astype(np.uint8)
    info = dict(scale=round(float(s), 4), eye_raw=[(round(l[1]), round(l[2])), (round(r[1]), round(r[2]))],
                eye_local=[round((midx * s + tx) / 4.0, 2), round((l[2] * s + ty) / 4.0, 2), round(half * s / 4.0, 2)],
                raw_bbox=(x0, y0, x1, y1), out_bbox=(121, 0, 0, 0))
    ys2, xs2 = np.where(out[..., 3] > 24)
    info['out_bbox'] = [int(xs2.min()), int(ys2.min()), int(xs2.max()), int(ys2.max())]
    return out, info


SRCS = {
    'cat': '/workspace/downloads/art/noah-daily-char2-chibi.png',
    'rabbit': '/workspace/work/v1110-art/raw/rabbit_edit.png',
    'dog': '/workspace/work/v1110-art/raw/dog_edit.png',
    'bear': '/workspace/work/v1110-art/raw/bear_edit.png',
    'fox': '/workspace/work/v1110-art/raw/fox_edit.png',
}

if __name__ == '__main__':
    import json
    metas = {}
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(ASSETS, exist_ok=True)
    for cid, p in SRCS.items():
        rgb, fg = matte(p)
        keep, main_id, kept = clean_components(fg)
        rgba = soft_alpha(rgb, keep)
        out, info = normalize(rgba)
        outp = os.path.join(OUT, cid + '.png')
        Image.fromarray(out, 'RGBA').save(outp)
        webp = os.path.join(ASSETS, cid + '.webp')
        Image.fromarray(out, 'RGBA').save(webp, 'WEBP', quality=92, method=6)
        info['kb'] = round(os.path.getsize(webp) / 1024, 1)
        metas[cid] = info
        print(cid, 'components', len(kept), info)
    json.dump(metas, open(os.path.join(OUT, 'meta.json'), 'w'), indent=1)
