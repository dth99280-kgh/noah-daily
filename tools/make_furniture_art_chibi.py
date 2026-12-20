#!/usr/bin/env python3
"""NOAH Daily 1.11.0 — 가구 40종 치비 셀 애니 스타일 스프라이트 굽기.

v1.6.0 가구 벡터 드로잉(tools/furniture_vector_v1110.js — v160 스냅샷의 외곽선 색을
치비 라인 색 #93655E 로 맞춘 것)을 Chromium에서 슬롯별 아이소(쿼터뷰) 행렬로 비스듬히 눕혀
10px/도트(1도트 = 1.25 room unit)로 매끄럽게 렌더한 뒤, 스프라이트 판 크기(4px/도트,
240×312 등)로 프리멀티플라이 란초스 다운샘플해 WebP로 저장합니다.

  · 슬롯 위치·크기·히트 박스(FURN_SPRITE·HIT_BOX)는 v1.7.0 픽셀 스프라이트와 동일
  · 픽셀 양자화·도트 격자·잉크 링 없음 — 벡터 외곽선(#93655E)·파스텔 그라데이션을 그대로 유지

실행(이 환경):
  PLAYWRIGHT_BROWSERS_PATH=/workspace/.pw-browsers \\
  LD_LIBRARY_PATH=/workspace/.libs/usr/lib/x86_64-linux-gnu \\
  python3 tools/make_furniture_art_chibi.py [--out assets/furniture] [--raw /workspace/work/v1110-art/furni_raw] [--q 90]
"""
import argparse
import base64
import json
import os
import re

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOT_U = 1.25   # room unit per dot
S = 8.0        # raster px per room unit → 10 px per dot
PX_PER_DOT = 4  # 최종 스프라이트 1도트 = 4px (v1.7.0 픽셀 스프라이트와 같은 해상도)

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
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(img, 0, 0, pxW, pxH);
  return {w: pxW, h: pxH, png: cv.toDataURL('image/png')};
}"""


def bake_raw(items, raw_dir, vector_file):
    from playwright.sync_api import sync_playwright
    os.makedirs(raw_dir, exist_ok=True)
    html = ('<!DOCTYPE html><html><head><meta charset="utf-8"/></head><body><div id="host"></div>'
            '<script src="file://' + os.path.join(ROOT, 'js', 'data.js') + '"></script>'
            '<script src="file://' + os.path.join(ROOT, 'tools', vector_file) + '"></script>'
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


def downsample(art, raw_dir, out_dir, q):
    raw = Image.open(os.path.join(raw_dir, art + '.png')).convert('RGBA')
    a = np.array(raw).astype(np.float32)
    al = a[..., 3:4] / 255.0
    pre = a[..., :3] * al
    chans = []
    for i in range(3):
        ch = Image.fromarray(np.clip(pre[..., i], 0, 255).astype(np.uint8)).resize(
            (raw.width * PX_PER_DOT // 10, raw.height * PX_PER_DOT // 10), Image.LANCZOS)
        chans.append(np.array(ch).astype(np.float32))
    alph = Image.fromarray(a[..., 3].astype(np.uint8)).resize(
        (raw.width * PX_PER_DOT // 10, raw.height * PX_PER_DOT // 10), Image.LANCZOS)
    al2 = np.array(alph).astype(np.float32) / 255.0
    rgb = np.stack(chans, axis=-1) / np.maximum(al2[..., None], 1e-4)
    out = np.dstack([np.clip(rgb, 0, 255), np.clip(al2 * 255.0, 0, 255)]).astype(np.uint8)
    im = Image.fromarray(out, 'RGBA')
    path = os.path.join(out_dir, art + '.webp')
    if q >= 100:
        im.save(path, 'WEBP', lossless=True, quality=100, method=6)
    else:
        im.save(path, 'WEBP', quality=q, method=6)
    return {'dots': [im.width // PX_PER_DOT, im.height // PX_PER_DOT], 'px': [im.width, im.height],
            'kb': round(os.path.getsize(path) / 1024, 2)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(ROOT, 'assets', 'furniture'))
    ap.add_argument('--raw', default='/workspace/work/v1110-art/furni_raw')
    ap.add_argument('--skip-raw', action='store_true')
    ap.add_argument('--q', type=int, default=90)
    ap.add_argument('--vector', default='furniture_vector_v1110.js')
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
    items = re.findall(r"\{ id: '([^']+)', cat: 'furniture', slot: '([^']+)', name: '([^']+)'[^}]*art: '([^']+)'", data)
    items = [{'id': a, 'slot': b, 'name': c, 'art': d} for a, b, c, d in items]
    meta_path = os.path.join(args.raw, 'meta.json')
    if args.skip_raw and os.path.exists(meta_path):
        meta = json.load(open(meta_path, encoding='utf-8'))
    else:
        meta = bake_raw(items, args.raw, args.vector)
        json.dump(meta, open(meta_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    out_meta = {}
    for art in meta:
        out_meta[art] = downsample(art, args.raw, args.out, args.q)
    json.dump(out_meta, open(os.path.join(args.raw, 'sprites_meta.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('가구 스프라이트 %d종 → %s (합계 %.1fKB)' % (len(out_meta), args.out, sum(v['kb'] for v in out_meta.values())))


if __name__ == '__main__':
    main()
