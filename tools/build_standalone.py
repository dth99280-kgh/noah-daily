#!/usr/bin/env python3
"""단일 파일 빌드: index.html + CSS + JS를 하나의 HTML로 합칩니다.
폰에 파일 하나만 옮겨서 열어도 그대로 동작합니다 (오프라인 사용 가능)."""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, 'dist')
os.makedirs(DIST, exist_ok=True)

html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()

# CSS 인라인
css = open(os.path.join(ROOT, 'css', 'style.css'), encoding='utf-8').read()
html = html.replace('<link rel="stylesheet" href="css/style.css" />',
                    '<style>\n' + css + '\n</style>')

# JS 인라인 (순서 유지)
def inline_script(m):
    src = m.group(1)
    code = open(os.path.join(ROOT, src), encoding='utf-8').read()
    assert '</script' not in code, '스크립트 안에 </script> 문자열이 있습니다: ' + src
    return '<script>\n/* ' + src + ' */\n' + code + '\n</script>'

html, n = re.subn(r'<script src="([^"]+)"></script>', inline_script, html)
print('인라인 스크립트:', n)

# 1.5.0: 파스텔 캐릭터 이미지도 파일 하나에 넣습니다 (data URI)
import base64
CHAR_IDS = ['rabbit', 'cat', 'dog', 'bear', 'fox']
parts = []
for cid in CHAR_IDS:
    path = os.path.join(ROOT, 'assets', 'characters', cid + '.webp')
    with open(path, 'rb') as f:
        b64 = base64.b64encode(f.read()).decode('ascii')
    parts.append("  %s: 'data:image/webp;base64,%s'" % (cid, b64))
char_js = ('<script>\n/* 캐릭터 일러스트 내장 (assets/characters/*.webp) */\n'
           'window.ND = window.ND || {};\n'
           'ND.CHAR_EMBED_ONLY = true;\n'
           'ND.CHAR_IMAGES = {\n' + ',\n'.join(parts) + '\n};\n</script>')
html = html.replace('</body>', char_js + '\n</body>')
print('캐릭터 이미지 내장:', len(CHAR_IDS), '종')


# 1.7.0: 쿼터뷰 방 배경 3종 + 픽셀 가구 스프라이트 40종도 파일 하나에 넣습니다 (data URI)
# 1.8.0: 계절 쿼터뷰 픽셀 방 배경 6종 추가 (총 9종)
ROOM_IDS = ['bg_room', 'bg_blossom', 'bg_night', 'bg_forest', 'bg_beach', 'bg_xmas', 'bg_sea', 'bg_autumn', 'bg_cafe']
room_parts = []
for rid in ROOM_IDS:
    path = os.path.join(ROOT, 'assets', 'rooms', rid + '.webp')
    with open(path, 'rb') as f:
        b64 = base64.b64encode(f.read()).decode('ascii')
    room_parts.append("  %s: 'data:image/webp;base64,%s'" % (rid, b64))
import glob as _glob
furn_arts = sorted(os.path.splitext(os.path.basename(p))[0] for p in _glob.glob(os.path.join(ROOT, 'assets', 'furniture', '*.webp')))
furn_parts = []
for art in furn_arts:
    path = os.path.join(ROOT, 'assets', 'furniture', art + '.webp')
    with open(path, 'rb') as f:
        b64 = base64.b64encode(f.read()).decode('ascii')
    furn_parts.append("  %s: 'data:image/webp;base64,%s'" % (art, b64))
room_js = ('<script>\n/* 쿼터뷰 픽셀 방 배경 내장 (assets/rooms/*.webp) + 가구 스프라이트 내장 (assets/furniture/*.webp) */\n'
           'window.ND = window.ND || {};\n'
           'ND.ROOM_EMBED_ONLY = true;\n'
           'ND.FURN_EMBED_ONLY = true;\n'
           'ND.ROOM_IMAGES = {\n' + ',\n'.join(room_parts) + '\n};\n'
           'ND.FURN_IMAGES = {\n' + ',\n'.join(furn_parts) + '\n};\n</script>')
html = html.replace('</body>', room_js + '\n</body>')
print('방 배경 내장:', len(ROOM_IDS), '종 · 가구 스프라이트 내장:', len(furn_arts), '종')


# 1.9.0/1.9.1: 착용 아이템 픽셀 스프라이트를 파일 하나에 넣습니다 (data URI)
# 1.9.1: 런타임은 5종 캐릭터 모두 캐릭터별 perchar(assets/wearables/<cid>/<art>.webp, 키 '<cid>/<art>')를 쓰므로
# dist 에는 perchar 195종만 내장한다(공용 39종 폴백은 dist 밖 라이브 자산에만 둔다 — 단일 파일 용량 절약).
wear_perchar = sorted(_glob.glob(os.path.join(ROOT, 'assets', 'wearables', '*', '*.webp')))
wear_arts = [os.path.join(os.path.basename(os.path.dirname(p)), os.path.splitext(os.path.basename(p))[0]) for p in wear_perchar]
wear_parts = []
for p in wear_perchar:
    art = os.path.splitext(os.path.basename(p))[0]
    cid = os.path.basename(os.path.dirname(p))
    with open(p, 'rb') as f:
        b64 = base64.b64encode(f.read()).decode('ascii')
    wear_parts.append("  '%s/%s': 'data:image/webp;base64,%s'" % (cid, art, b64))
wear_js = ('<script>\n/* 착용 아이템 픽셀 스프라이트 내장 (1.9.1 캐릭터별 assets/wearables/<cid>/*.webp 5종×39종) */\n'
           'window.ND = window.ND || {};\n'
           'ND.WEAR_EMBED_ONLY = true;\n'
           'ND.WEAR_IMAGES = {\n' + ',\n'.join(wear_parts) + '\n};\n</script>')
html = html.replace('</body>', wear_js + '\n</body>')
print('착용 아이템 스프라이트 내장: 캐릭터별(perchar)', len(wear_perchar), '종')

# 매니페스트/아이콘 링크는 단일 파일에서 의미 없음 → 주석 처리
html = html.replace('<link rel="manifest" href="manifest.json" />', '<!-- 단일 파일 빌드: 매니페스트 없음 -->')
html = re.sub(r'<link rel="icon"[^>]*/>', '', html)
html = re.sub(r'<link rel="apple-touch-icon"[^>]*/>', '', html)

out = os.path.join(DIST, 'noah-daily.html')
open(out, 'w', encoding='utf-8').write(html)
print('생성:', out, '(%.0f KB)' % (os.path.getsize(out) / 1024))
