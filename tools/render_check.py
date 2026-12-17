#!/usr/bin/env python3
"""로컬 렌더 확인용: JS 모듈을 V8로 실행해 SVG를 만들고 PNG로 저장합니다.
(브라우저 없이 캐릭터/방 그림을 눈으로 검사하기 위한 개발 도구)"""
import os
import sys
import json
from py_mini_racer import MiniRacer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'render')
os.makedirs(OUT, exist_ok=True)

FILES = ['js/data.js', 'js/storage.js', 'js/logic.js', 'js/characters.js']

ctx = MiniRacer()
ctx.eval('var window = { localStorage: null }; var document = { createElement: function(){ return {}; } };')
for f in FILES:
    with open(os.path.join(ROOT, f), encoding='utf-8') as fh:
        ctx.eval(fh.read())

def call(expr):
    return ctx.eval(expr)

def svg_to_png(svg, path, width=750, background='white'):
    import resvg_py
    data = resvg_py.svg_to_bytes(svg_string=svg, width=width, background=background)
    with open(path, 'wb') as f:
        f.write(bytes(data))

which = sys.argv[1] if len(sys.argv) > 1 else 'portraits'

if which == 'portraits':
    for cid in ['rabbit', 'cat', 'dog', 'bear', 'fox']:
        for expr in ['open', 'happy', 'sleep', 'comfort', 'levelup']:
            svg = call("window.ND.Art.portraitSvg(%s, {expression:%s})" % (json.dumps(cid), json.dumps(expr)))
            svg_to_png(svg, os.path.join(OUT, 'p_%s_%s.png' % (cid, expr)), width=400)
    print('portraits ->', OUT)

elif which == 'room':
    for bg in ['bg_room', 'bg_blossom', 'bg_night', 'bg_forest', 'bg_beach']:
        state = call("window.ND.createState()")
        js = "var st = window.ND.createState(); st.inventory.room.background=%s; window.ND.Art.roomSvg(st,{pose:'idle'})" % json.dumps(bg)
        svg = call(js)
        svg_to_png(svg, os.path.join(OUT, 'room_%s.png' % bg), width=750)
    print('rooms ->', OUT)
