#!/usr/bin/env python3
"""NOAH Daily 1.7.0 — 가구 픽셀 도트 스프라이트 굽기 (40종).

v1.6.0 가구 벡터 드로잉(tools/furniture_vector_v160.js — js/characters.js v1.6.0 커밋 55ce01e에서
가구 드로잉 함수만 추출한 스냅샷)을 브라우저에서 렌더링해 슬롯별 아이소(쿼터뷰) 행렬로 비스듬히 누이고,
1도트 = 1.25 room unit 격자(방 배경 도트와 동일)로 양자화해 무손실 WebP로 저장합니다.

  · 슬롯마다 고정 스프라이트 판(도트 단위 위치 at=[x,y], size=[w,h]) — 방에서 같은 자리에 놓입니다.
    bed: 왼쪽 벽을 따라(오른쪽으로 갈수록 위, -0.5) + 좌우 반전
    desk/chair: 오른쪽 벽 방향(+0.5)
    light/decorA: 정면(천장 조명·오른쪽 벽 장식)
    decorB: 왼쪽 앞바닥 소품
  · 팔레트: v1.6.0 PGRAD 색 계열(58색)로 양자화 + 실루엣 1도트 잉크 외곽선(#4A2A1D)

실행(이 환경):
  PLAYWRIGHT_BROWSERS_PATH=/workspace/.pw-browsers \
  LD_LIBRARY_PATH=/workspace/.libs/usr/lib/x86_64-linux-gnu \
  python3 tools/make_furniture_art_pixel.py

사용: python3 tools/make_furniture_art_pixel.py [--out assets/furniture] [--raw /workspace/work/v170-art/furni_raw]
"""
import argparse
import base64
import glob
import json
import os
import re
import tempfile

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOT_U = 1.25   # room unit per dot
S = 8.0        # raster px per room unit → 10 px per dot
PX_PER_DOT = 4
INK = (74, 42, 29)  # #4A2A1D

# 슬롯별: 옛 가구 좌표계 box [bx,by,bw,bh], 방 안 스프라이트 판 [x_dot, y_dot, w_dot, h_dot],
# SVG matrix(a,b,c,d,e,f) — 옛 (u,v) → 방 좌표 (x,y) (js/characters.js FURN_SPRITE 와 같은 판)
SLOTS = {
    'bed':    {'old': [0, 187.5, 120, 85],       'canvas': [16, 124, 60, 78],  'matrix': [-0.62, -0.31, 0, 0.70, 94.4, 61.75]},
    'desk':   {'old': [228.75, 186.25, 90, 85],  'canvas': [176, 116, 48, 68], 'matrix': [0.66, 0.33, 0, 0.70, 69.025, -59.8625]},
    'chair':  {'old': [232.5, 201.25, 65, 72.5], 'canvas': [160, 144, 40, 56], 'matrix': [0.62, 0.31, 0, 0.68, 55.85, -28.925]},
    'light':  {'old': [120, 0, 90, 95],          'canvas': [103, 8, 58, 62],   'matrix': [0.80, 0, 0, 0.80, 33.0, 10.0]},
    'decorA': {'old': [22.5, 35, 67.5, 70],      'canvas': [165, 48, 48, 50],  'matrix': [0.86, 0, 0, 0.86, 187.65, 29.9]},
    'decorB': {'old': [2.5, 218.75, 87.5, 77.5], 'canvas': [22, 164, 58, 50],  'matrix': [0.80, 0, 0, 0.74, 28.0, 44.125]},
}

JS_RENDER = """async (opts) => {
  const [bx, by, bw, bh] = opts.old;
  const [px0, py0, wd, hd] = opts.canvas;
  const U = opts.U, S = opts.S;
  const pxW = Math.round(wd * U * S), pxH = Math.round(hd * U * S);
  const m = opts.matrix;
  const svg = '<svg xmlns="http://www.w3.org/2000/svg" width="' + pxW + '" height="' + pxH + '">' +
    '<g transform="translate(' + (-px0 * U * S) + ' ' + (-py0 * U * S) + ')">' +
    '<g transform="matrix(' + m.map(v => v * S).join(' ') + ')">' +
    ND.FurniVector.defs('fu_') + ND.FurniVector.markup(opts.slot, opts.id, 'fu_') + '</g></g></svg>';
  const img = new Image();
  img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
  await img.decode();
  const cv = document.createElement('canvas');
  cv.width = pxW; cv.height = pxH;
  const ctx = cv.getContext('2d');
  ctx.drawImage(img, 0, 0, pxW, pxH);
  return {w: pxW, h: pxH, png: cv.toDataURL('image/png')};
}"""


def palette():
    chars = open(os.path.join(ROOT, 'js', 'characters.js'), encoding='utf-8').read()
    m = re.search(r'var PGRAD = \{(.+?)\n  \};', chars, re.S)
    hexes = []
    for pair in re.findall(r"\['(#[0-9A-Fa-f]{6})', '(#[0-9A-Fa-f]{6})'\]", m.group(1)):
        hexes += list(pair)
    hexes += ['#FFFFFF', '#FFF6DC', '#FFE9A8', '#4A2A1D', '#5E3A26']
    out = []
    for h in hexes:
        h = h.upper()
        if h not in out:
            out.append(h)
    return out


def bake_raw(items, raw_dir):
    from playwright.sync_api import sync_playwright
    os.makedirs(raw_dir, exist_ok=True)
    html = ('<!DOCTYPE html><html><head><meta charset="utf-8"/></head><body><div id="host"></div>'
            '<script src="file://' + os.path.join(ROOT, 'js', 'data.js') + '"></script>'
            '<script src="file://' + os.path.join(ROOT, 'tools', 'furniture_vector_v160.js') + '"></script>'
            '</body></html>')
    harness = os.path.join(raw_dir, 'harness.html')
    open(harness, 'w', encoding='utf-8').write(html)
    meta = {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={'width': 1200, 'height': 900}, device_scale_factor=1)
        page.goto('file://' + harness, wait_until='load')
        for it in items:
            cfg = SLOTS[it['slot']]
            info = page.evaluate(JS_RENDER, {'old': cfg['old'], 'canvas': cfg['canvas'], 'matrix': cfg['matrix'],
                                             'slot': it['slot'], 'id': it['id'], 'U': DOT_U, 'S': S})
            path = os.path.join(raw_dir, it['art'] + '.png')
            with open(path, 'wb') as f:
                f.write(base64.b64decode(info['png'].split(',', 1)[1]))
            xd, yd, wd, hd = cfg['canvas']
            meta[it['art']] = {'id': it['id'], 'slot': it['slot'], 'name': it['name'], 'dots': [wd, hd], 'at': [xd, yd]}
        b.close()
    return meta


def dot_quantize(art, raw_dir, out_dir, pal_arr, weights):
    raw = np.array(Image.open(os.path.join(raw_dir, art + '.png')).convert('RGBA')).astype(np.float32)
    H, W = raw.shape[:2]
    cell = int(round(DOT_U * S))  # 10 px per dot
    dh, dw = H // cell, W // cell
    a = raw[..., 3:4] / 255.0
    prem = raw[..., :3] * a
    blk = prem.reshape(dh, cell, dw, cell, 3).sum(axis=(1, 3))
    ab = a.reshape(dh, cell, dw, cell).sum(axis=(1, 3))
    alp = ab / (cell * cell)
    rgb = blk / np.maximum(ab[..., None], 1e-6)
    mask = alp >= 0.34
    p = np.pad(mask, 1)
    n = p[:-2, 1:-1].astype(int) + p[2:, 1:-1].astype(int) + p[1:-1, :-2].astype(int) + p[1:-1, 2:].astype(int)
    mask &= n > 0
    flat = rgb.reshape(-1, 3)
    d = ((flat[:, None, :] - pal_arr[None, :, :]) ** 2 * weights).sum(axis=2)
    idx = d.argmin(axis=1).reshape(dh, dw)
    q = pal_arr[idx]
    p = np.pad(mask, 1)
    dil = (p[:-2, :-2] | p[:-2, 1:-1] | p[:-2, 2:] | p[1:-1, :-2] | p[1:-1, 2:] | p[2:, :-2] | p[2:, 1:-1] | p[2:, 2:])
    ring = dil & ~mask
    out = np.zeros((dh, dw, 4), dtype=np.uint8)
    out[mask, :3] = q[mask].astype(np.uint8)
    out[mask, 3] = 255
    out[ring, :3] = INK
    out[ring, 3] = 255
    im = Image.fromarray(out).resize((dw * PX_PER_DOT, dh * PX_PER_DOT), Image.NEAREST)
    path = os.path.join(out_dir, art + '.webp')
    im.save(path, 'WEBP', lossless=True, quality=100, method=6)
    return {'dots': [dw, dh], 'px': [im.width, im.height], 'kb': round(os.path.getsize(path) / 1024, 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(ROOT, 'assets', 'furniture'))
    ap.add_argument('--raw', default='/workspace/work/v170-art/furni_raw')
    ap.add_argument('--skip-raw', action='store_true', help='이미 구운 raw PNG 재사용')
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
    items = re.findall(r"\{ id: '([^']+)', cat: 'furniture', slot: '([^']+)', name: '([^']+)'[^}]*art: '([^']+)'", data)
    items = [{'id': a, 'slot': b, 'name': c, 'art': d} for a, b, c, d in items]
    if args.skip_raw and os.path.exists(os.path.join(args.raw, 'meta.json')):
        meta = json.load(open(os.path.join(args.raw, 'meta.json'), encoding='utf-8'))
    else:
        meta = bake_raw(items, args.raw)
        json.dump(meta, open(os.path.join(args.raw, 'meta.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    hexes = palette()
    pal_arr = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in hexes], dtype=np.float32)
    weights = np.array([2.0, 4.0, 3.0], dtype=np.float32)
    out_meta = {}
    for art in meta:
        out_meta[art] = dot_quantize(art, args.raw, args.out, pal_arr, weights)
    json.dump(out_meta, open(os.path.join(args.raw, 'sprites_meta.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('가구 스프라이트 %d종 → %s (팔레트 %d색, 합계 %.1fKB)' % (
        len(out_meta), args.out, len(hexes), sum(v['kb'] for v in out_meta.values())))


if __name__ == '__main__':
    main()
