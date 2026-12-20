#!/usr/bin/env python3
"""NOAH Daily 1.11.0 — 착용 아이템 39종 치비 셀 애니 스타일 스프라이트 굽기 (5종 공용).

tools/wearable_vector_v1110.js(v1.8.0 벡터 드로잉 + v1.11.0 치비 앵커)를 Chromium에서
800×800(200 로컬 × 4px)으로 매끄럽게 렌더한 뒤,
  1) 실루엣 바깥에 부드러운 갈색 외곽선(#93655E, 치비 캐릭터 라인 색)을 1.4 로컬(5~6px) 두께로 덧그리고
  2) 800×800 RGBA WebP 로 저장합니다.

공용 39종은 200 로컬 표준 프레임에 굽고, 런타임 `anchorTransform`(머리·눈·몸)이
캐릭터별 위치·크기로 옮깁니다(js/characters.js). 5종 캐릭터의 머리·눈·몸이 같은 비율로
정규화되어 있어 공용 1벌로 5종 모두 같은 위치에 얹힙니다.

실행(이 환경):
  PLAYWRIGHT_BROWSERS_PATH=/workspace/.pw-browsers \\
  LD_LIBRARY_PATH=/workspace/.libs/usr/lib/x86_64-linux-gnu \\
  python3 tools/make_wearable_art_chibi.py [--out assets/wearables] [--raw /workspace/work/v1110-art/wear_raw] [--q 90]
"""
import argparse
import base64
import json
import os
import re

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CANVAS = 800
INK = np.array([147, 101, 94], np.float32)   # #93655E — 치비 라인과 같은 부드러운 갈색
OUTLINE_PX = 5                               # 외곽선 두께(px, 800 기준) ≈ 1.25 로컬

JS_HARNESS = r"""async (opts) => {
  function wearSvg(it) {
    const inner = '<g transform="' + ND.WearVector.anchorTransform(ND.WearVector.slotInfo(it.slot, ND.itemById(it.id)).anchor, ND.WearVector.CHAR_ART.cat) + '">' +
      ND.WearVector.markup(it.slot, it.id, it.layer) + '</g>';
    return '<svg xmlns="http://www.w3.org/2000/svg" width="800" height="800" viewBox="0 0 800 800">' +
      '<g transform="scale(4)">' + inner + '</g></svg>';
  }
  if (opts.action === 'colors') {
    const set = new Set();
    opts.items.forEach(it => {
      const str = ND.WearVector.markup(it.slot, it.id, it.layer);
      (str.match(/#[0-9A-Fa-f]{6}/g) || []).forEach(c => set.add(c.toUpperCase()));
    });
    return Array.from(set);
  }
  const img = new Image();
  img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(wearSvg(opts.item));
  await img.decode();
  const cv = document.createElement('canvas');
  cv.width = 800; cv.height = 800;
  const ctx = cv.getContext('2d');
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(img, 0, 0, 800, 800);
  return cv.toDataURL('image/png');
}"""


def read_items():
    data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
    rows = re.findall(r"\{ id: '([^']+)', cat: '(hat|glasses|top|accessory)', slot: '([^']+)', name: '([^']+)'[^}]*art: '([^']+)'", data)
    items = []
    for iid, cat, slot, name, art in rows:
        layer = 'back' if art in ('wings', 'backpack', 'halo') else 'front'
        items.append({'id': iid, 'cat': cat, 'slot': slot, 'name': name, 'art': art, 'layer': layer})
    return items


def add_outline(rgba, px=OUTLINE_PX):
    """실루엣 바깥에만 부드러운 갈색 외곽선을 덧그린다(반투명 렌즈 안쪽에는 그리지 않음)."""
    a = rgba[..., 3].astype(np.float32) / 255.0
    solid = (a > 0.5).astype(np.uint8)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (px * 2 + 1, px * 2 + 1))
    dil = cv2.dilate(solid, k)
    # 부드러운 외곽: 거리 변환으로 1px 안티에일리어싱
    dist = cv2.distanceTransform((1 - solid).astype(np.uint8), cv2.DIST_L2, 3)
    oa = np.clip((px + 0.5 - dist) / 1.2, 0.0, 1.0)
    oa[solid > 0] = 0.0
    # 아이템 픽셀은 알파 합성으로 위에 덮는다
    out_a = a + oa * (1 - a)
    out_rgb = (rgba[..., :3].astype(np.float32) * a[..., None] + INK[None, None, :] * (oa * (1 - a))[..., None]) / np.maximum(out_a[..., None], 1e-4)
    res = np.dstack([np.clip(out_rgb, 0, 255), np.clip(out_a * 255.0, 0, 255)]).astype(np.uint8)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(ROOT, 'assets', 'wearables'))
    ap.add_argument('--raw', default='/workspace/work/v1110-art/wear_raw')
    ap.add_argument('--q', type=int, default=90)
    ap.add_argument('--only', default='')
    ap.add_argument('--no-outline', action='store_true')
    args = ap.parse_args()
    args.only = [a.strip() for a in args.only.split(',') if a.strip()]
    os.makedirs(args.out, exist_ok=True)
    os.makedirs(args.raw, exist_ok=True)
    items = read_items()
    html = ('<!DOCTYPE html><html><head><meta charset="utf-8"/></head><body><div id="host"></div>'
            '<script src="file://' + os.path.join(ROOT, 'js', 'data.js') + '"></script>'
            '<script src="file://' + os.path.join(ROOT, 'tools', 'wearable_vector_v1110.js') + '"></script>'
            '</body></html>')
    harness = os.path.join(args.raw, 'harness.html')
    open(harness, 'w', encoding='utf-8').write(html)

    from playwright.sync_api import sync_playwright
    meta = {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={'width': 1000, 'height': 900}, device_scale_factor=1)
        page.goto('file://' + harness, wait_until='load')
        for it in items:
            if args.only and it['art'] not in args.only:
                continue
            png_b64 = page.evaluate(JS_HARNESS, {'action': 'render', 'item': it})
            raw_bytes = base64.b64decode(png_b64.split(',', 1)[1])
            raw_path = os.path.join(args.raw, it['art'] + '.png')
            open(raw_path, 'wb').write(raw_bytes)
            raw = np.array(Image.open(raw_path).convert('RGBA'))
            out = raw if args.no_outline else add_outline(raw)
            path = os.path.join(args.out, it['art'] + '.webp')
            im = Image.fromarray(out, 'RGBA')
            if args.q >= 100:
                im.save(path, 'WEBP', lossless=True, quality=100, method=6)
            else:
                im.save(path, 'WEBP', quality=args.q, method=6)
            meta[it['art']] = {'id': it['id'], 'cat': it['cat'], 'slot': it['slot'], 'name': it['name'],
                               'layer': it['layer'], 'px': [CANVAS, CANVAS],
                               'kb': round(os.path.getsize(path) / 1024, 2)}
        b.close()
    json.dump(meta, open(os.path.join(args.raw, 'meta_shared.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('착용 스프라이트 %d종 → %s (합계 %.1fKB)' % (len(meta), args.out, sum(v['kb'] for v in meta.values())))


if __name__ == '__main__':
    main()
