#!/usr/bin/env python3
"""NOAH Daily 1.9.0/1.9.1 — 착용 아이템(모자 12·안경 7·상의 10·액세서리 10 = 39종) 픽셀 도트 스프라이트 굽기.

v1.8.0 착용 아이템 벡터 드로잉(tools/wearable_vector_v180.js — js/characters.js 커밋 b3ba6fc에서
의상 드로잉 함수와 앵커만 추출한 스냅샷)을 Chromium에서 800×800(200 로컬 좌표 × 4px)으로 렌더한 뒤,
  1) 1도트 = 11px(= 200 로컬 2.75단위, 1.6.0 픽셀 캐릭터와 같은 도트 굵기) 격자로 면적 평균 샘플링
  2) 코지 레트로 팔레트(캐릭터 23색 + 방/가구 PGRAD 58색 + 아이템 원본 색)로 가중 RGB 양자화
  3) 실루엣 둘레에 1도트 잉크 외곽선 #4A2A1D (캐릭터·가구와 같은 계열)
  4) 800×800 무손실 RGBA WebP 저장 (도트 = 11px 정사각 블록, 오른쪽·아래 끝 8px는 투명 여백)

앵커 방식(--mode):
  perchar (1.9.1 기본): 5종 캐릭터의 anchorTransform(머리·눈·몸)을 렌더 전에 적용해 굽습니다
                  (assets/wearables/<cid>/<art>.webp, 5×39=195종). 런타임 변환 없이 그대로 얹습니다.
                  캐릭터 도트(11px)와 같은 굵기로 5종 모두 1.00배 — 1.9.0 shared 의 0.71(토끼)~1.08(곰) 문제 해소.
  shared         : 39종을 200 로컬 표준 프레임에서 굽습니다 (assets/wearables/<art>.webp) — 1.9.0 방식·폴백.
                  런타임에 캐릭터별 anchorTransform(머리·눈·몸)으로 변환해 얹습니다.

perchar 위쪽 여유(1.9.1): anchorTransform 이 위로 올리는 모자(곰 산타 모자 등)가 800×800 캔버스 위로
12px 솟아 잘리지 않도록, 굽는 동안 내용을 아래로 22px(도트 2개 = 5.5 로컬 = PERCHAR_DY_LOCAL) 옮겨 굽습니다.
런타임은 perchar 이미지를 y=-5.5 로컬에 놓아 정확히 같은 자리로 되돌립니다(문서 §3, js/characters.js WEAR_PERCHAR_Y).

실행(이 환경):
  PLAYWRIGHT_BROWSERS_PATH=/workspace/.pw-browsers \\
  LD_LIBRARY_PATH=/workspace/.libs/usr/lib/x86_64-linux-gnu \\
  python3 tools/make_wearable_art_pixel.py [--mode perchar|shared] [--out assets/wearables] [--only art1,art2]
"""
import argparse
import base64
import io
import json
import os
import re

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = '/workspace/work/v190-art/wear_raw'

UNIT = 4          # 200 로컬 좌표 1단위 = 4px → 800×800
CANVAS = 800
DOT = 11          # 픽셀 캐릭터(1.6.0)와 같은 11px 도트 = 2.75 로컬 단위
NDOTS = CANVAS // DOT          # 72
COVER = NDOTS * DOT            # 792
INK = (74, 42, 29)             # #4A2A1D
ALPHA_THR = 0.34
# 1.9.1 perchar: 위로 솟는 모자(곰 산타 -3.0 로컬 = -12px)가 캔버스 위로 잘리지 않게 +2도트(22px = 5.5 로컬) 아래로 굽는다
PERCHAR_DY_DOTS = 2
PERCHAR_DY_LOCAL = PERCHAR_DY_DOTS * DOT / UNIT   # 5.5

CHARS = ['rabbit', 'cat', 'dog', 'bear', 'fox']
SLOTS = ['hat', 'glasses', 'top', 'accessory']

# 1.6.0 캐릭터 공용 23색 코지 레트로 팔레트 (make_character_art_pixel.py)
CHAR_PALETTE = [
    '#FFFBF2', '#F8F0E0', '#F3E4C8', '#EAD5B2', '#DFC39D', '#D0AE85',
    '#C99868', '#B8814F', '#A66B3F', '#8A5433', '#6B3E28', '#4A2A1D', '#331C12',
    '#F8E0C0', '#F0D0A8', '#E8B890', '#D8A060',
    '#F09A50', '#E88840', '#D06838',
    '#F8C7B4', '#F0A091', '#E0806C',
]


def pgard_palette():
    """js/characters.js PGRAD(방·가구 58색) + 밝은 강조색."""
    chars = open(os.path.join(ROOT, 'js', 'characters.js'), encoding='utf-8').read()
    m = re.search(r'var PGRAD = \{(.+?)\n  \};', chars, re.S)
    hexes = []
    for pair in re.findall(r"\['(#[0-9A-Fa-f]{6})', '(#[0-9A-Fa-f]{6})'\]", m.group(1)):
        hexes += list(pair)
    hexes += ['#FFFFFF', '#FFF6DC', '#FFE9A8', '#4A2A1D', '#5E3A26']
    return hexes


def read_items():
    data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
    rows = re.findall(r"\{ id: '([^']+)', cat: '(hat|glasses|top|accessory)', slot: '([^']+)', name: '([^']+)'[^}]*art: '([^']+)'", data)
    items = []
    for iid, cat, slot, name, art in rows:
        layer = 'back' if art in ('wings', 'backpack', 'halo') else 'front'
        items.append({'id': iid, 'cat': cat, 'slot': slot, 'name': name, 'art': art, 'layer': layer})
    return items


JS_HARNESS = r"""async (opts) => {
  const items = opts.items;
  function wearSvg(it, cid, dyLocal) {
    let inner = ND.WearVector.markup(it.slot, it.id, it.layer);
    if (cid) {
      const info = ND.WearVector.slotInfo(it.slot, ND.itemById(it.id));
      const art = ND.WearVector.CHAR_ART[cid];
      inner = '<g transform="' + ND.WearVector.anchorTransform(info.anchor, art) + '">' + inner + '</g>';
    }
    const shift = dyLocal ? ' translate(0 ' + dyLocal + ')' : '';
    return '<svg xmlns="http://www.w3.org/2000/svg" width="800" height="800" viewBox="0 0 800 800">' +
      '<g transform="scale(4)' + shift + '">' + inner + '</g></svg>';
  }
  if (opts.action === 'colors') {
    const set = new Set();
    items.forEach(it => {
      const str = ND.WearVector.markup(it.slot, it.id, it.layer);
      (str.match(/#[0-9A-Fa-f]{6}/g) || []).forEach(c => set.add(c.toUpperCase()));
    });
    return Array.from(set);
  }
  const svg = wearSvg(opts.item, opts.cid || null, opts.dyLocal || 0);
  const img = new Image();
  img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
  await img.decode();
  const cv = document.createElement('canvas');
  cv.width = 800; cv.height = 800;
  const ctx = cv.getContext('2d');
  ctx.drawImage(img, 0, 0, 800, 800);
  return cv.toDataURL('image/png');
}"""


def browser_session(fn):
    from playwright.sync_api import sync_playwright
    os.makedirs(RAW_DIR, exist_ok=True)
    html = ('<!DOCTYPE html><html><head><meta charset="utf-8"/></head><body><div id="host"></div>'
            '<script src="file://' + os.path.join(ROOT, 'js', 'data.js') + '"></script>'
            '<script src="file://' + os.path.join(ROOT, 'tools', 'wearable_vector_v180.js') + '"></script>'
            '</body></html>')
    harness = os.path.join(RAW_DIR, 'harness.html')
    open(harness, 'w', encoding='utf-8').write(html)
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={'width': 1000, 'height': 900}, device_scale_factor=1)
        page.goto('file://' + harness, wait_until='load')
        try:
            return fn(page)
        finally:
            b.close()


def dot_quantize(raw, pal_arr, weights):
    """800×800 raw RGBA → 72×72 도트(11px 블록) + 잉크 외곽선 → 800×800 RGBA uint8."""
    a = raw[..., 3].astype(np.float32) / 255.0
    rgb = raw[..., :3].astype(np.float32)
    blk = rgb[:COVER, :COVER].reshape(NDOTS, DOT, NDOTS, DOT, 3)
    ab = a[:COVER, :COVER].reshape(NDOTS, DOT, NDOTS, DOT)
    prem = (rgb[:COVER, :COVER] * a[:COVER, :COVER, None]).reshape(NDOTS, DOT, NDOTS, DOT, 3)
    cov = ab.mean(axis=(1, 3))
    colsum = prem.sum(axis=(1, 3))
    rgbm = colsum / np.maximum(cov[..., None] * (DOT * DOT), 1e-6)
    mask = cov >= ALPHA_THR
    p = np.pad(mask, 1)
    n4 = p[:-2, 1:-1].astype(int) + p[2:, 1:-1].astype(int) + p[1:-1, :-2].astype(int) + p[1:-1, 2:].astype(int)
    mask &= n4 > 0
    flat = rgbm.reshape(-1, 3)
    d = ((flat[:, None, :] - pal_arr[None, :, :]) ** 2 * weights).sum(axis=2)
    idx = d.argmin(axis=1).reshape(NDOTS, NDOTS)
    q = pal_arr[idx]
    p = np.pad(mask, 1)
    dil = (p[:-2, :-2] | p[:-2, 1:-1] | p[:-2, 2:] | p[1:-1, :-2] | p[1:-1, 2:] | p[2:, :-2] | p[2:, 1:-1] | p[2:, 2:] | p[1:-1, 1:-1])
    ring = dil & ~mask
    out = np.zeros((CANVAS, CANVAS, 4), dtype=np.uint8)
    for i in range(NDOTS):
        for j in range(NDOTS):
            if mask[i, j]:
                r, g, b = q[i, j].astype(np.uint8)
                out[i * DOT:(i + 1) * DOT, j * DOT:(j + 1) * DOT] = (r, g, b, 255)
            elif ring[i, j]:
                out[i * DOT:(i + 1) * DOT, j * DOT:(j + 1) * DOT] = (INK[0], INK[1], INK[2], 255)
    return out, mask, ring, q, idx


def build(page, items, args, colors, out_root):
    hexes = []
    for h in CHAR_PALETTE + pgard_palette() + colors:
        h = h.upper()
        if h not in hexes:
            hexes.append(h)
    pal_arr = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in hexes], dtype=np.float32)
    weights = np.array([2.0, 4.0, 3.0], dtype=np.float32)

    cids = CHARS if args.mode == 'perchar' else [None]
    meta = {}
    for it in items:
        if args.only and it['art'] not in args.only:
            continue
        for cid in cids:
            png_b64 = page.evaluate(JS_HARNESS, {'action': 'render', 'item': it, 'cid': cid,
                                                 'dyLocal': PERCHAR_DY_LOCAL if cid else 0})
            png_bytes = base64.b64decode(png_b64.split(',', 1)[1])
            raw_dir = os.path.join(RAW_DIR, args.mode)
            os.makedirs(raw_dir, exist_ok=True)
            open(os.path.join(raw_dir, (cid + '_' if cid else '') + it['art'] + '.png'), 'wb').write(png_bytes)
            raw = np.array(Image.open(io.BytesIO(png_bytes)).convert('RGBA'))
            out, mask, ring, q, idx = dot_quantize(raw, pal_arr, weights)
            if cid:
                out_dir = os.path.join(out_root, cid)
                key = cid + '/' + it['art']
            else:
                out_dir = out_root
                key = it['art']
            os.makedirs(out_dir, exist_ok=True)
            path = os.path.join(out_dir, it['art'] + '.webp')
            Image.fromarray(out, 'RGBA').save(path, 'WEBP', lossless=True, quality=100, method=6)
            dot_rgb = out[:COVER:DOT, :COVER:DOT][:, :, :3]
            ncol = len(set(map(tuple, dot_rgb[mask].tolist())))
            meta[key] = {
                'id': it['id'], 'slot': it['slot'], 'cat': it['cat'], 'name': it['name'], 'layer': it['layer'],
                'dots': int(mask.sum()), 'ink': int(ring.sum()), 'colors': int(ncol),
                'kb': round(os.path.getsize(path) / 1024, 1),
                'px': [CANVAS, CANVAS],
            }
    return meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', choices=['shared', 'perchar'], default='perchar')
    ap.add_argument('--out', default='')
    ap.add_argument('--only', default='')
    args = ap.parse_args()
    args.only = [a.strip() for a in args.only.split(',') if a.strip()]
    out_root = args.out or os.path.join(ROOT, 'assets', 'wearables')
    if not os.path.isabs(out_root):
        out_root = os.path.join(ROOT, out_root)
    items = read_items()

    def run(page):
        colors = page.evaluate(JS_HARNESS, {'action': 'colors', 'items': items})
        return build(page, items, args, colors, out_root), colors

    meta, colors = browser_session(run)
    os.makedirs(RAW_DIR, exist_ok=True)
    tag = args.mode + ('_' + '_'.join(args.only) if args.only else '')
    json.dump(meta, open(os.path.join(RAW_DIR, 'meta_%s.json' % tag), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    total_kb = sum(v['kb'] for v in meta.values())
    pal = []
    for h in CHAR_PALETTE + pgard_palette() + colors:
        h = h.upper()
        if h not in pal:
            pal.append(h)
    print('%s 모드 · 스프라이트 %d종 → %s (팔레트 %d색 = 캐릭터 23 + PGRAD 59 + 아이템 원본 %d, 합계 %.1fKB)' % (
        args.mode, len(meta), out_root, len(pal), len(set(c.upper() for c in colors)), total_kb))
    if args.mode == 'perchar':
        print('perchar 위쪽 여유: +%d도트(%dpx = %.1f 로컬) 아래로 굽음 → 런타임 y=-%.1f 로컬' % (
            PERCHAR_DY_DOTS, PERCHAR_DY_DOTS * DOT, PERCHAR_DY_LOCAL, PERCHAR_DY_LOCAL))
    for k, v in list(meta.items())[:8]:
        print(' ', k, v)


if __name__ == '__main__':
    main()
