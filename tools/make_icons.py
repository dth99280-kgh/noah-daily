#!/usr/bin/env python3
"""NOAH Daily 앱 아이콘 생성 (PIL). 외부 에셋 없이 코드로 그립니다."""
import os
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'icons')
os.makedirs(OUT, exist_ok=True)

S = 4  # supersampling


def draw_icon(size, maskable=False):
    W = size * S
    img = Image.new('RGBA', (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, 'RGBA')

    def sc(v):
        return v * W / 512.0

    # 배경 (maskable은 안전 영역 확보를 위해 여백을 다르게)
    if maskable:
        d.rectangle([0, 0, W, W], fill=(251, 230, 220, 255))
    else:
        d.rounded_rectangle([0, 0, W, W], radius=sc(112), fill=(251, 230, 220, 255))

    # 배경 원
    d.ellipse([sc(56), sc(56), sc(456), sc(456)], fill=(255, 246, 238, 255))

    # 별 장식
    def star(cx, cy, r, fill):
        import math
        pts = []
        for i in range(10):
            rad = r if i % 2 == 0 else r * 0.44
            a = -math.pi / 2 + i * math.pi / 5
            pts.append((cx + math.cos(a) * rad, cy + math.sin(a) * rad))
        d.polygon(pts, fill=fill)

    star(sc(392), sc(150), sc(30), (247, 215, 116, 255))
    star(sc(126), sc(178), sc(18), (247, 215, 116, 210))

    # 토끼 귀
    for ex, rot in ((222, 0), (290, 0)):
        d.ellipse([sc(ex - 30), sc(104), sc(ex + 30), sc(252)], fill=(255, 246, 238, 255))
        d.ellipse([sc(ex - 15), sc(120), sc(ex + 15), sc(236)], fill=(248, 196, 201, 255))

    # 얼굴
    d.ellipse([sc(136), sc(188), sc(376), sc(414)], fill=(255, 246, 238, 255))

    # 볼
    d.ellipse([sc(172), sc(318), sc(216), sc(344)], fill=(247, 179, 184, 190))
    d.ellipse([sc(296), sc(318), sc(340), sc(344)], fill=(247, 179, 184, 190))

    # 눈
    d.ellipse([sc(212), sc(282), sc(244), sc(324)], fill=(122, 90, 76, 255))
    d.ellipse([sc(268), sc(282), sc(300), sc(324)], fill=(122, 90, 76, 255))
    d.ellipse([sc(222), sc(290), sc(234), sc(302)], fill=(255, 255, 255, 255))
    d.ellipse([sc(278), sc(290), sc(290), sc(302)], fill=(255, 255, 255, 255))

    # 코
    d.polygon([(sc(248), sc(338)), (sc(264), sc(338)), (sc(256), sc(348))], fill=(232, 142, 156, 255))
    # 입
    d.arc([sc(236), sc(340), sc(276), sc(370)], start=20, end=160, fill=(122, 90, 76, 255), width=int(sc(6)))

    return img.resize((size, size), Image.LANCZOS)


for size, name in ((512, 'icon-512.png'), (192, 'icon-192.png'), (180, 'icon-180.png')):
    draw_icon(size).save(os.path.join(OUT, name))
draw_icon(512, maskable=True).save(os.path.join(OUT, 'icon-maskable-512.png'))
print('icons written to', OUT)
