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

# 매니페스트/아이콘 링크는 단일 파일에서 의미 없음 → 주석 처리
html = html.replace('<link rel="manifest" href="manifest.json" />', '<!-- 단일 파일 빌드: 매니페스트 없음 -->')
html = re.sub(r'<link rel="icon"[^>]*/>', '', html)
html = re.sub(r'<link rel="apple-touch-icon"[^>]*/>', '', html)

out = os.path.join(DIST, 'noah-daily.html')
open(out, 'w', encoding='utf-8').write(html)
print('생성:', out, '(%.0f KB)' % (os.path.getsize(out) / 1024))
