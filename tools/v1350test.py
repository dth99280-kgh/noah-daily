#!/usr/bin/env python3
"""NOAH Daily 1.37.0 신규 검증: 빈 달 카드 문구 다듬기 · 320px 달력 칸 높이 44px.

확인 항목
  · 정적: 버전 1.37.0 · sw 캐시 noah-daily-v1.37.0-1 · schemaVersion 2 유지(새 저장 필드 0) ·
    logic 변경 0(1.33.0 moodMonthBounds 그대로) ·
    app(이번 달 빈 카드 새 설명 「오늘 기분이나 메모를 남기면 이번 달 기록이 여기에 보여요.」 · 옛 문구 없음 ·
    과거 빈 달 설명·1.34.0 빠른 버튼/달력 유지 · 새 data-act 0) ·
    css(1.37.0 블록 — .month-mood__empty-desc color var(--text-soft) · @media (max-width: 385px) .mood-cal__cell { aspect-ratio: auto; min-height: var(--tap); } ·
    새 font-size 규칙 0 → px font-size 392쌍 유지 · large 396줄 · 1.34.0 블록 유지) ·
    docs/v1.37.0.md · README · 레퍼런스 메모 · dist 1.37.0/data URI 93/2,900KB 미만
  · 로직: 실행 중 버전 1.37.0 · schemaVersion 2 · 상태 키 22개 그대로 · moodMonthBounds 그대로 · 새 필드 0
  · 화면(390×844, 시드: 이번 달 빈 달 · 지난달 메모만 1일 · 두 달 전 빈 달 · 세 달 전 기분 1일):
    - 이번 달 빈 달 카드: 새 설명 두 줄 균형(15/17자) · 라이트 대비 6.12:1 · 제목 「이번 달 기분 기록이 아직 없어요」 그대로 ·
      달력 칸 44.56×44.56px 정사각형(≥44px) · aria 「2026년 12월 기분 달력: 기록 없음 · 오늘 23일」 · 안내 한 줄 5.76:1 ·
      빠른 버튼 44px↑ · 「오늘 기분 남기기」 44px↑
    - 빠른 버튼 → 시트 → 메모 저장 → v1.33.0 메모 카드 「메모만 1일」 → 삭제 → 빈 달 카드 복귀(새 설명)
    - ‹ 두 달 전 빈 달: 과거 설명 「이 달 지난날에 기분이나 메모를 남길 수 있어요.」 그대로 · 칸 44.56px 정사각형
  · 다크 대비: 빈 달 카드 감사 0건 · 설명 8.40:1 · 안내 7.62:1 · 빠른 버튼 9.48:1 · 글자 크게(제목 14.0625px · 설명 12.375px)
  · 레이아웃(390×844·320×568, 일반·글자 크게):
    - 390: 칸 ≥44px 정사각형 · 새 설명 두 줄 균형 · 안내·빠른 버튼 한 줄 · 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0
    - 320: 칸 35.42×44.00px(높이 44px 달성 · 폭은 7열 한계 최대 이론 37.71px) · 모든 칸 행 높이 44px · 겹침 0 · 달력 밖 넘침 0 ·
      숫자 세로 가운데 0.00px · 새 설명 두 줄 균형 · 안내·빠른 버튼 한 줄 · 넘침 0 · 고아 줄 0
  · dist 단일 파일(assets 없이): 1.37.0 · 새 설명 · 390 정사각형 · 320 높이 44px · 빠른 버튼 → 메모 저장 → 「메모만 1일」 → 삭제 → 빈 달 카드 · 오류 0
"""
import functools
import http.server
import importlib.util
import os
import re
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), '.tmp', 'v1350test')
os.makedirs(OUT, exist_ok=True)
RESEARCH = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'research', 'noah-daily-empty-polish-refs.md')


def _load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, 'tools', fname))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


VT = _load('v1230test', 'v1230test.py')
V8 = _load('v1280test', 'v1280test.py')
V9 = _load('v1290test', 'v1290test.py')
V11 = _load('v1310test', 'v1310test.py')
V13 = _load('v1330test', 'v1330test.py')
V14 = _load('v1340test', 'v1340test.py')

issues, checks = [], []


def ok(msg):
    checks.append(msg)
    print('  ✓ ' + msg)


def bad(msg):
    issues.append(msg)
    print('  ✗ ' + msg)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


SHEET_JS = V11.SHEET_JS
parse_rgb = V9.parse_rgb
contrast = V8.contrast
fmt_fails = VT._fmt_fails

HINT_TEXT = V14.HINT_TEXT
EMPTY_HINT = V14.EMPTY_HINT
EMPTY_PAST_DESC = V14.EMPTY_PAST_DESC
CUR_DESC_NEW = '오늘 기분이나 메모를 남기면 이번 달 기록이 여기에 보여요.'
CUR_DESC_OLD = '오늘 기분을 남기면 이번 달 분포가 여기에 보여요.'

# ── 화면 JS: 설명·제목 색/줄 — V14.EMPTY_JS 가 descLines·descColor·cardBg 를 이미 돌려줍니다 ──
CELL_JS = r"""() => {
  const q = (s) => document.querySelector(s);
  const cal = q('#month-mood-cal');
  if (!cal) return {none: true};
  const grid = cal.querySelector('.mood-cal__grid');
  const all = Array.from(grid.children);
  const cells = all.filter(c => c.getAttribute('data-day'));
  const btns = cells.filter(c => c.tagName === 'BUTTON');
  const spans = cells.filter(c => c.tagName === 'SPAN');
  const rc = (c) => { const b = c.getBoundingClientRect(); return {w: b.width, h: b.height, top: b.top, left: b.left, right: b.right, bottom: b.bottom}; };
  const rects = cells.map(rc), br = btns.map(rc), sr = spans.map(rc);
  const calR = cal.getBoundingClientRect();
  const rows = {};
  all.forEach(c => { const b = rc(c); const k = Math.round(b.top); (rows[k] = rows[k] || []).push(b); });
  const rowKeys = Object.keys(rows).map(Number).sort((a, b) => a - b);
  const rowH = rowKeys.map(k => Math.max.apply(null, rows[k].map(x => x.h)));
  let overlap = 0;
  Object.keys(rows).forEach(k => {
    const arr = rows[k].slice().sort((a, b) => a.left - b.left);
    for (let i = 1; i < arr.length; i++) if (arr[i].left < arr[i - 1].right - 0.2) overlap++;
  });
  const inside = cells.every(c => { const b = rc(c); return b.left >= calR.left - 0.5 && b.right <= calR.right + 0.5 && b.top >= calR.top - 0.5 && b.bottom <= calR.bottom + 0.5; });
  const numOff = cells.map(c => { const b = rc(c), n = c.querySelector('.mood-cal__num'); const nr = n.getBoundingClientRect(); return Math.abs((nr.top + nr.bottom) / 2 - (b.top + b.bottom) / 2); });
  const sq = rects.map(b => Math.abs(b.w - b.h));
  const shapeOk = rects.every(b => Math.abs(b.w - b.h) <= 1.5 || (Math.abs(b.h - 44) <= 0.6 && b.h > b.w));
  const minOf = (arr, k) => arr.length ? Math.min.apply(null, arr.map(x => x[k])) : null;
  const maxOf = (arr, k) => arr.length ? Math.max.apply(null, arr.map(x => x[k])) : null;
  return {
    none: false, vw: window.innerWidth, calW: calR.width, calH: calR.height, gridW: grid.getBoundingClientRect().width,
    calPad: getComputedStyle(cal).padding, gridGap: getComputedStyle(grid).gap,
    nDay: cells.length, nBtn: btns.length, nSpan: spans.length,
    cellMinW: minOf(rects, 'w'), cellMaxW: maxOf(rects, 'w'), cellMinH: minOf(rects, 'h'), cellMaxH: maxOf(rects, 'h'),
    btnMinW: minOf(br, 'w'), btnMaxW: maxOf(br, 'w'), btnMinH: minOf(br, 'h'), btnMaxH: maxOf(br, 'h'),
    spanMinH: minOf(sr, 'h'), spanMaxH: maxOf(sr, 'h'),
    rowH: rowH, rowN: rowH.length, gaps: rowKeys.slice(1).map((t, i) => t - (rowKeys[i] + rowH[i])),
    overlap: overlap, inside: inside, numOffMax: Math.max.apply(null, numOff),
    maxSq: Math.max.apply(null, sq), shapeOk: shapeOk, maxTheoryW: calR.width / 7,
    aspect: getComputedStyle(cells[0]).aspectRatio, minHeight: getComputedStyle(cells[0]).minHeight,
    sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth
  };
}"""


def desc_lines_ok(lines, want=CUR_DESC_NEW):
    """새 설명: 정확히 2줄 · 문구 일치 · 두 줄 균형(차 ≤3자) · 각 줄 8자↑ · 단어 중간 줄바꿈 0."""
    if not lines:
        return False, '줄 없음'
    if len(lines) != 2:
        return False, '줄 수 %d(기대 2): %s' % (len(lines), [l['text'] for l in lines])
    txt = ''.join(l['text'] for l in lines).strip()
    if txt != want:
        return False, '문구 다름: %r' % txt
    ls = [l['text'].strip() for l in lines]
    if min(len(x) for x in ls) < 8:
        return False, '짧은 줄: %s' % ls
    if abs(len(ls[0]) - len(ls[1])) > 3:
        return False, '균형 아님: %d/%d자 %s' % (len(ls[0]), len(ls[1]), ls)
    for i in range(len(lines) - 1):
        cur = lines[i]['text'].rstrip()
        nxt = lines[i + 1]['text'].lstrip()
        if not lines[i]['text'].endswith(' ') and cur and nxt and ('가' <= cur[-1] <= '힣') and ('가' <= nxt[0] <= '힣'):
            return False, '단어 중간 줄바꿈: %r | %r' % (cur[-4:], nxt[:4])
    return True, ' / '.join(ls) + ' (%d/%d자)' % (len(ls[0]), len(ls[1]))


def desc_contrast(s):
    if not s or not s.get('descColor') or not s.get('cardBg'):
        return None
    fg, bg = parse_rgb(s['descColor']), parse_rgb(s['cardBg'])
    if not fg or not bg:
        return None
    return contrast(fg, bg)


def square390_ok(c):
    return bool(c and not c.get('none') and c['cellMinW'] >= 44 and c['btnMinW'] >= 44 and c['btnMinH'] >= 44
                and c['maxSq'] <= 1.5 and c['shapeOk'] and c['overlap'] == 0 and c['inside'] and c['numOffMax'] <= 1.0)


def tall320_ok(c):
    return bool(c and not c.get('none')
                and abs(c['cellMinH'] - 44) <= 0.6 and abs(c['cellMaxH'] - 44) <= 0.6
                and abs(c['btnMinH'] - 44) <= 0.6 and abs(c['btnMaxH'] - 44) <= 0.6
                and (c['spanMinH'] is None or (abs(c['spanMinH'] - 44) <= 0.6 and abs(c['spanMaxH'] - 44) <= 0.6))
                and 36.5 <= c['cellMinW'] <= 37.8 and c['cellMaxW'] <= 37.8
                and all(abs(h - 44) <= 0.6 for h in c['rowH'])
                and c['overlap'] == 0 and c['inside'] and c['numOffMax'] <= 1.0
                and c['shapeOk'] and c['maxTheoryW'] < 44 and c['cellMaxH'] > c['cellMaxW'])


# ── 1. 정적 검증 ─────────────────────────────────────────────────────────────
def static_checks():
    print('· 1. 정적 검증')
    data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
    logic = open(os.path.join(ROOT, 'js', 'logic.js'), encoding='utf-8').read()
    app = open(os.path.join(ROOT, 'js', 'app.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'css', 'style.css'), encoding='utf-8').read()
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    dist_path = os.path.join(ROOT, 'dist', 'noah-daily.html')
    dist = open(dist_path, encoding='utf-8').read()
    index = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()

    if "version: '1.37.0'" in data:
        ok('앱 버전 1.37.0')
    else:
        bad('data.js 버전이 1.37.0이 아님')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.37.0-1':
        ok('서비스워커 캐시 noah-daily-v1.37.0-1')
    else:
        bad('서비스워커 캐시 이상: %s' % (m.group(1) if m else '없음'))
    if ('schemaVersion: 2' in data and "storageKey: 'noah-daily.state.v1'" in data
            and "fontKey: 'noah-daily.font.v1'" in data
            and not any(k in data for k in ('emptyDesc', 'descTone', 'cellTall', 'calTall'))):
        ok('data.js: schemaVersion 2·기존 저장 키 그대로 (새 저장 필드 0)')
    else:
        bad('data.js 저장 키/스키마 이상')

    lg_need = ['moodMonthBounds: function',
               'var hasMood = !!(rec.mood && ND.moodByValue(Number(rec.mood)));',
               'var hasMemo = !!(rec.note && String(rec.note).trim());',
               'if (!hasMood && !hasMemo) return;',
               'moodMonthCompare: function', 'moodMonthStats: function (state, year, month, untilDay)',
               'shiftMonthKey: function', 'setMood: function', 'setNote: function', 'clearLog: function']
    miss = [x for x in lg_need if x not in logic]
    if not miss and not any(k in logic for k in ('emptyDesc', 'descTone', 'cellTall', 'month-mood__empty-desc')):
        ok('logic.js: 1.37.0 변경 0 — 1.33.0 moodMonthBounds(hasMood·hasMemo)와 기존 기분·일기 함수 그대로')
    else:
        bad('logic.js 1.37.0 이상: %s' % miss)

    app_need = [
        '1.35.0: 이번 달 빈 카드 설명도 메모 진입을 함께 안내',
        '<span class="month-mood__empty-desc">' + CUR_DESC_NEW + '</span>',
        EMPTY_PAST_DESC,
        # 1.34.0 유지
        '1.34.0: 진짜 빈 달 카드에도 미니 달력', 'var emptyExtra = monthMoodCalendarHtml(info, d) +',
        'month-mood__quick', "'에 메모 남기기</button>';", '(memoN ? \'메모만 \' + memoN + \'일\' : \'기록 없음\')',
        'var hintTxt = (d.total || memoN) ? \'점(•)은 메모만 있는 날 · 날짜를 눌러 보거나 남겨요\' : \'날짜를 눌러 그날 기록을 남겨요\';',
        # 1.33.0~1.28.0 유지
        'if (!d.total && memoOnly) {', 'id="month-mood-memo"', 'month-mood__memo-only',
        'function monthMemoOnlyCount(y, m, last)', 'function monthMoodCalendarHtml', 'function monthMoodMiniHtml',
        "'is-empty is-memo'", 'mood-cal__memo-dot']
    miss = [x for x in app_need if x not in app]
    if not miss and CUR_DESC_OLD not in app and app.count('emptyExtra +') >= 2:
        ok('app.js: 이번 달 빈 카드 새 설명 「%s」 · 옛 문구 없음 · 과거 빈 달 설명·1.34.0 빠른 버튼/달력·1.33.0~1.28.0 유지' % CUR_DESC_NEW)
    else:
        bad('app.js 1.37.0 누락/이상: %s / old %s / emptyExtra %d' % (miss, CUR_DESC_OLD in app, app.count('emptyExtra +')))
    if not any(x in app for x in ('data-act="memo-quick"', 'data-act="quick-memo"', 'data-act="empty-memo"', 'data-act="memo-add"')):
        ok('app.js: 새 data-act 0 — 1.34.0 diary-open 재사용 그대로')
    else:
        bad('app.js 에 새 data-act 가 생김')

    css_no_large = '\n'.join(ln for ln in css.split('\n') if not ln.strip().startswith('html[data-font="large"]'))
    orig = re.findall(r'(?<![0-9.])font-size:\s*([0-9.]+)px', re.sub(r'/\*.*?\*/', '', css_no_large, flags=re.S))
    large = re.findall(r'font-size:\s*([0-9.]+)px', '\n'.join(
        ln for ln in css.split('\n') if ln.strip().startswith('html[data-font="large"]')))
    large_n = sum(1 for ln in css.split('\n') if ln.strip().startswith('html[data-font="large"]'))
    expect = sorted('%g' % round(float(v) * 1.125, 4) for v in orig)
    got = sorted('%g' % float(v) for v in large)
    if len(orig) == 392 and expect == got and large_n == 396:
        ok('style.css: px font-size %d개 규칙 전부 html[data-font="large"] ×1.125 짝(값 일치 %d개) · large %d줄 — 1.37.0 새 글자 크기 규칙 0'
           % (len(orig), len(got), large_n))
    else:
        bad('style.css 글자 크게 짝 이상: 원본 %d / 큰 %d / large줄 %d / 차이 %s' % (len(orig), len(large), large_n, sorted(set(expect) ^ set(got))[:6]))
    css_need = ['1.35.0: 빈 달 설명 글자 대비 보정 · 좁은 화면 기분 달력 칸 높이 44px',
                '.month-mood__empty-desc { color: var(--text-soft); }',
                '@media (max-width: 385px) {',
                '.mood-cal__cell { aspect-ratio: auto; min-height: var(--tap); }',
                # 1.34.0~1.28.0 유지
                '1.34.0: 빈 달 카드에서 지난날 메모 남기기 — 미니 달력 · 빠른 버튼',
                '.month-mood__quick { justify-self: start; min-height: var(--tap); }',
                '1.33.0: 빈 달 카드에서 메모만 있는 날 요약 · 기분 미니 달력',
                '.month-mood--memo .month-mood__empty-desc { color: var(--text-soft); }',
                '1.32.0: 월 요약 메모만 N일 · 달력 안내에 점 뜻 연결',
                '.month-mood__memo-only { color: var(--text-soft); }',
                '1.31.0: 메모만 있는 날 작은 점 · 빈 날 시트 삭제 버튼 숨김',
                '.mood-cal__memo-dot { width: 5px; height: 5px; border-radius: 50%; background: var(--text-soft); }',
                '1.30.0: 빈 날 기록 추가 · 상단 바에 가리지 않는 스크롤 여백',
                '.mood-cal__hint { display: block; text-align: center; font-size: 10.5px;',
                '1.28.0: 그 달의 기분 미니 달력']
    miss = [x for x in css_need if x not in css]
    blk = css.split('1.35.0: 빈 달 설명 글자 대비 보정')[1].split('1.36.0:')[0] if '1.35.0: 빈 달 설명 글자 대비 보정' in css else ''
    if not miss and 'font-size' not in blk and blk.count('{') == 3:
        ok('style.css: 1.37.0 블록 — 설명 --text-soft 1줄 + @media(max-width:385px) 달력 칸 높이 44px · 새 font-size 0 · 1.34.0~1.28.0 블록 그대로')
    else:
        bad('style.css 1.37.0 규칙 누락/이상: %s / blk{ %d' % (miss, blk.count('{')))

    doc_path = os.path.join(ROOT, 'docs', 'v1.37.0.md')
    if os.path.exists(doc_path) and os.path.getsize(doc_path) >= 5000:
        dd = open(doc_path, encoding='utf-8').read()
        need_d = ['1.37.0', 'noah-daily-v1.37.0-1', 'month-mood__quick', '빈 달', '기록 없음',
                  '날짜를 눌러 그날 기록을 남겨요', '이 달 지난날에 기분이나 메모를 남길 수 있어요.',
                  CUR_DESC_NEW, 'aspect-ratio: auto', 'min-height: var(--tap)', 'max-width: 385px', '35.42',
                  'month-mood--memo', 'month-mood-memo', 'month-mood__memo-only', 'monthMemoOnlyCount',
                  '메모만 1일', '메모만 2일', '점(•)은 메모만 있는 날', 'moodMonthBounds', 'hasMemo',
                  '5.76', '7.62', '5.30', '6.87', '6.12', '8.40', 'schemaVersion 2', 'v1320test', 'v1330test', 'v1340test', 'v1350test', '한계']
        if all(x in dd for x in need_d):
            ok('docs/v1.37.0.md: %.1fKB · 새 설명·대비 보정·320 높이 44px 실측·1.34.0~1.28.0 값·검증 절차·한계' % (os.path.getsize(doc_path) / 1024))
        else:
            bad('docs/v1.37.0.md 내용 부족: %s' % [x for x in need_d if x not in dd])
    else:
        bad('docs/v1.37.0.md 없음/작음')
    if os.path.exists(RESEARCH) and os.path.getsize(RESEARCH) >= 1500:
        rs = open(RESEARCH, encoding='utf-8').read()
        links = re.findall(r'https?://[^\s)]+', rs)
        if ('빈 달' in rs and 'aspect-ratio' in rs and 'min-height' in rs and '44px' in rs and '385px' in rs
                and '320' in rs and len(links) >= 8):
            ok('research/noah-daily-empty-polish-refs.md: 빈 상태 문구·대비·터치 높이 레퍼런스 메모 %.1fKB (%d링크)'
               % (os.path.getsize(RESEARCH) / 1024, len(links)))
        else:
            bad('research 레퍼런스 메모 내용 부족 (links %d)' % len(links))
    else:
        bad('research/noah-daily-empty-polish-refs.md 없음/작음')

    if ('1.37.0' in readme and CUR_DESC_NEW in readme and 'docs/v1.37.0.md' in readme and 'docs/v1.34.0.md' in readme
            and 'v1350test.py' in readme and 'verify_live_v1350.py' in readme and 'v1340test.py' in readme
            and 'aspect-ratio: auto' in readme and 'noah-daily-empty-polish-refs.md' in readme):
        ok('README.md: 1.37.0·새 설명·320 높이 44px·docs 링크(1.37.0·1.34.0 유지)·테스트 안내 반영')
    else:
        bad('README.md 1.37.0 반영 부족')

    duri = len(re.findall(r'data:image/(?:webp|png|jpeg);base64,', dist))
    dkb = os.path.getsize(dist_path) / 1024
    if (duri == 93 and 2820 < dkb < 2900 and "version: '1.37.0'" in dist
            and CUR_DESC_NEW in dist and CUR_DESC_OLD not in dist
            and '1.35.0: 빈 달 설명 글자 대비 보정' in dist and '@media (max-width: 385px)' in dist
            and '.mood-cal__cell { aspect-ratio: auto; min-height: var(--tap); }' in dist
            and 'month-mood__quick' in dist and 'month-mood--memo' in dist and HINT_TEXT in dist and EMPTY_HINT in dist):
        ok('dist: %.2fKB(%dB) · data URI %d개(새 이미지 0) · 2,900KB 미만 · 1.37.0 새 설명·385px 높이 44px 포함 · 옛 문구 없음'
           % (dkb, os.path.getsize(dist_path), duri))
    else:
        bad('dist 용량/내용 이상: %.2fKB · dataURI %d · old=%s' % (dkb, duri, CUR_DESC_OLD in dist))
    if ('<meta name="description" content="오늘의 작은 실천이 나와 캐릭터를 함께 성장시킨다.' in index
            and 'import-file' in index and 'js/logic.js' in index and 'js/app.js' in index
            and '<title>NOAH Daily' in index and 'viewport-fit=cover' in index):
        ok('index.html: 메타(제목·설명·뷰포트·color-scheme)와 스크립트 구성 그대로')
    else:
        bad('index.html 메타/스크립트 구성 이상')


# ── 2. 로직 검증 ─────────────────────────────────────────────────────────────
LOGIC_JS = r"""() => {
  const L = ND.Logic, T = L.todayKey(), cur = T.slice(0, 7);
  const pm = L.shiftMonthKey(cur, -1), pm3 = L.shiftMonthKey(cur, -3);
  const out = {version: ND.APP.version, schema: ND.APP.schemaVersion, stateKeys: Object.keys(ND.createState()).sort()};
  const s = ND.createState(); s.onboarded = true;
  const before = Object.keys(s).length;
  out.empty = L.moodMonthBounds(s);
  L.setNote(s, pm + '-07', '메모만');
  const b1 = L.moodMonthBounds(s);
  out.memoBounds = {earliest: b1.earliest, pm: pm};
  L.setMood(s, pm3 + '-02', 4);
  const b2 = L.moodMonthBounds(s);
  out.moodBounds = {earliest: b2.earliest, pm3: pm3};
  out.keysAfter = Object.keys(s).length; out.keysBefore = before;
  return out;
}"""


def logic_checks(page):
    print('· 2. 로직 — 1.37.0 변경 0 (moodMonthBounds·setNote 그대로 · 새 state 필드 0)')
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    r = page.evaluate(LOGIC_JS)
    if r['version'] == '1.37.0' and r['schema'] == 2:
        ok('실행 중 앱 버전 1.37.0 · schemaVersion 2')
    else:
        bad('실행 버전/스키마 이상: %s / %s' % (r.get('version'), r.get('schema')))
    if len(r['stateKeys']) == 22 and 'logs' in r['stateKeys'] and r['keysAfter'] == r['keysBefore']:
        ok('상태 키 %d개 그대로(새 저장 필드 0 · logs 그대로)' % len(r['stateKeys']))
    else:
        bad('상태 키 이상: %d %s' % (len(r['stateKeys']), r['stateKeys']))
    if (r['empty']['earliest'] is None and r['memoBounds']['earliest'] == r['memoBounds']['pm']
            and r['moodBounds']['earliest'] == r['moodBounds']['pm3']):
        ok('moodMonthBounds 그대로: 기록 0이면 earliest null · 메모만 있는 달 포함 · 기분 있는 달 포함')
    else:
        bad('moodMonthBounds 이상: %s %s %s' % (r['empty'], r['memoBounds'], r['moodBounds']))


# ── 3. 화면 — 390 새 설명·정사각 칸·흐름 ────────────────────────────────────
def ui_checks(ctx):
    print('· 3. 화면 — 새 설명 두 줄 균형·라이트 대비·390 정사각형 유지·빠른 버튼 흐름 (390×844)')
    page = ctx.new_page()
    errs, failed = [], []
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'AudioContext' not in m.text else None)
    page.on('pageerror', lambda e: errs.append(str(e)) if 'AudioContext' not in str(e) else None)
    page.on('requestfailed', lambda r: failed.append(r.url))
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(V14.SEED_EMPTY, {})
    page.wait_for_timeout(600)
    sd = page.evaluate('() => window.__seed')
    cur, day, pm2 = sd['cur'], sd['day'], sd['pm2']
    cur_lbl = cur[:4] + '년 ' + str(int(cur[5:7])) + '월'
    qkey, qlabel = V14.expect_quick(sd, cur, True)

    s0 = page.evaluate(V14.EMPTY_JS)
    c0 = page.evaluate(CELL_JS)
    if (s0['ver'] == '1.37.0' and s0['month'] == cur_lbl and s0['title'] == '이번 달 기분 기록이 아직 없어요'
            and s0['desc'] == CUR_DESC_NEW and V14.empty_card_ok(s0, cur, True, day)):
        ok('이번 달 빈 달 카드: 제목 그대로 · 새 설명 「%s」 · 달력(버튼 %d · 미래 %d · aria 「%s」) · 빠른 버튼 「%s」 44px · CTA 44px'
           % (CUR_DESC_NEW, s0['nBtn'], s0['nFut'], s0['calAria'], qlabel))
    else:
        bad('이번 달 빈 달 카드 이상: title %r / desc %r / aria %r / quick %s' % (s0.get('title'), s0.get('desc'), s0.get('calAria'), s0.get('quick')))
    dl0 = desc_lines_ok(s0['descLines'])
    dc0 = desc_contrast(s0)
    if dl0[0] and dc0 is not None and dc0 >= 4.5 and s0['descInside']:
        ok('새 설명 두 줄 균형 [%s] · 라이트 대비 %.2f:1 (%s on %s) — ≥4.5' % (dl0[1], dc0, s0['descColor'], s0['cardBg']))
    else:
        bad('새 설명 줄/대비 이상: %s / 대비 %s / inside %s' % (dl0[1], dc0, s0.get('descInside')))
    if square390_ok(c0) and abs(c0['cellMinH'] - 44.56) <= 0.6:
        ok('390 달력 칸: %.2f×%.2fpx 정사각형(≥44px 유지) · 행 %d개 높이 %.2f · 겹침 %d · 달력 밖 넘침 0 · 숫자 가운데 %.2fpx'
           % (c0['cellMinW'], c0['cellMinH'], c0['rowN'], c0['rowH'][0], c0['overlap'], c0['numOffMax']))
    else:
        bad('390 달력 칸 이상: %s' % {k: c0.get(k) for k in ('cellMinW', 'cellMinH', 'maxSq', 'overlap', 'inside', 'shapeOk')})
    hl0 = V14.hint_lines_ok(s0, 1)
    hc0, qc0 = V14.hint_contrast(s0), V14.quick_contrast(s0)
    if hl0[0] and hc0 is not None and hc0 >= 4.5 and qc0 is not None and qc0 >= 4.5:
        ok('빈 달 달력 안내 한 줄 [%s] %.2f:1 · 빠른 버튼 %.2f:1 (1.34.0 그대로 ≥4.5)' % (hl0[1], hc0, qc0))
    else:
        bad('안내/대비 이상: %s / %s / %s' % (hl0[1], hc0, qc0))
    page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
    page.wait_for_timeout(280)
    page.screenshot(path=os.path.join(OUT, 'empty-390.png'))

    # 빠른 버튼 → 시트 → 메모 저장 → 메모 카드 → 삭제 → 빈 달 카드(새 설명)
    page.click('#month-mood-mini .month-mood__quick')
    page.wait_for_timeout(440)
    sh0 = page.evaluate(SHEET_JS)
    page.fill('#modal-root #d-note', 'v1.35 새 설명 확인 메모')
    page.click('#modal-root [data-act="diary-save"]')
    page.wait_for_timeout(600)
    m1 = page.evaluate(V13.MEMO_JS)
    if sh0['open'] and sh0['title'] == '기분과 한 줄 일기' and V14.memo_after_save_ok(m1, cur, True, 1, day, [qkey]):
        ok('빠른 버튼 → 시트 → 메모 저장 → v1.33.0 메모 카드 「이번 달은 기분 기록 없이 메모만 1일」·점 1곳(%s) 즉시 전환' % qkey)
    else:
        bad('빠른 버튼 저장 이상: open %s / title %r / aria %r' % (sh0.get('open'), m1.get('title'), m1.get('calAria')))
    page.wait_for_timeout(1400)
    page.click('#month-mood-cal button[data-key="%s"]' % qkey)
    page.wait_for_timeout(440)
    page.click('#modal-root [data-act="diary-clear"]')
    page.wait_for_timeout(340)
    page.click('#modal-root [data-act="confirm-ok"]')
    page.wait_for_timeout(600)
    s2 = page.evaluate(V14.EMPTY_JS)
    if V14.empty_card_ok(s2, cur, True, day) and s2['desc'] == CUR_DESC_NEW and desc_lines_ok(s2['descLines'])[0]:
        ok('메모 삭제 → 빈 달 카드 복귀 — 새 설명·두 줄 균형·빠른 버튼·달력 「기록 없음」 aria 즉시 복귀')
    else:
        bad('빈 달 복귀 이상: desc %r / lines %s' % (s2.get('desc'), s2.get('descLines')))
    page.wait_for_timeout(1400)

    # 과거 빈 달: 설명 그대로 · 390 정사각형
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(500)
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(500)
    p2 = page.evaluate(V14.EMPTY_JS)
    cp2 = page.evaluate(CELL_JS)
    if (p2['month'] == pm2[:4] + '년 ' + str(int(pm2[5:7])) + '월' and p2['hasPastId'] and p2['desc'] == EMPTY_PAST_DESC
            and V14.empty_card_ok(p2, pm2, False, day) and square390_ok(cp2)):
        ok('‹ 두 달 전 빈 달: 과거 설명 「%s」 그대로 · 390 칸 %.2f×%.2fpx 정사각형 · aria 「기록 없음」'
           % (EMPTY_PAST_DESC, cp2['cellMinW'], cp2['cellMinH']))
    else:
        bad('두 달 전 빈 달 이상: month %r / desc %r / cells %s' % (p2.get('month'), p2.get('desc'), cp2.get('cellMinH')))
    page.click('#month-mood-mini [data-act="mood-month-next"]')
    page.wait_for_timeout(440)
    page.click('#month-mood-mini [data-act="mood-month-next"]')
    page.wait_for_timeout(440)

    if not errs and not [u for u in failed if 'favicon' not in u]:
        ok('이번 달 빈 달 카드·빠른 버튼·삭제 복귀·‹ 두 달 전 흐름 콘솔·페이지·요청 오류 0')
    else:
        bad('390 흐름 오류: %s %s' % (errs[:2], failed[:2]))
    page.close()


# ── 4. 다크 모드 대비 ────────────────────────────────────────────────────────
def dark_contrast_checks(ctx):
    print('· 4. 화면 — 다크 모드 대비 (빈 달 설명 8.40:1 · 안내 · 빠른 버튼 · 글자 크게)')
    page = ctx.new_page()
    errs = []
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'AudioContext' not in m.text else None)
    page.on('pageerror', lambda e: errs.append(str(e)) if 'AudioContext' not in str(e) else None)
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(V14.SEED_EMPTY, {})
    page.wait_for_timeout(600)
    page.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'dark'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
    page.wait_for_timeout(500)

    r = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
    if not r['textItems'] and not r['borderItems']:
        ok('다크 대비 빈 달 카드 — 글자·테두리 4.5:1 미만 0')
    else:
        bad('다크 대비 빈 달 카드 — 글자 %d · 테두리 %d건: %s' % (len(r['textItems']), len(r['borderItems']), fmt_fails(r)))
    s0 = page.evaluate(V14.EMPTY_JS)
    dc = desc_contrast(s0)
    dhc, dqc = V14.hint_contrast(s0), V14.quick_contrast(s0)
    if s0['hasEmpty'] and dc is not None and dc >= 4.5 and dhc is not None and dhc >= 4.5 and dqc is not None and dqc >= 4.5:
        ok('다크 빈 달 핵심 대비: 설명 %.2f:1 (%s on %s · 기존 6.07:1에서 보정) · 안내 %.2f:1 · 빠른 버튼 %.2f:1'
           % (dc, s0['descColor'], s0['cardBg'], dhc, dqc))
    else:
        bad('다크 빈 달 대비 부족: 설명 %s / 안내 %s / 빠른 버튼 %s' % (dc, dhc, dqc))
    page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
    page.wait_for_timeout(240)
    page.screenshot(path=os.path.join(OUT, 'dark-empty-390.png'))

    page.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
    page.wait_for_timeout(460)
    r2 = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
    s2 = page.evaluate(V14.EMPTY_JS)
    dl2 = desc_lines_ok(s2['descLines'])
    if (not r2['textItems'] and not r2['borderItems'] and abs(s2['titleFs'] - 14.0625) < 0.01
            and abs(s2['hint']['fs'] - 11.8125) < 0.01 and abs(s2['quick']['fs'] - 14.0625) < 0.01
            and desc_contrast(s2) >= 4.5 and dl2[0]):
        ok('다크 글자 크게: 제목 %.4gpx · 안내 %.4gpx · 빠른 버튼 %.4gpx · 설명 대비 %.2f:1 · 두 줄 균형 [%s]'
           % (s2['titleFs'], s2['hint']['fs'], s2['quick']['fs'], desc_contrast(s2), dl2[1]))
    else:
        bad('다크 글자 크게 이상: titleFs %s / desc %s / lines %s' % (s2.get('titleFs'), desc_contrast(s2), dl2[1]))
    page.evaluate("() => ND.Storage.setFontPref('normal')")
    if not errs:
        ok('다크 대비 점검 중 콘솔·페이지 오류 0')
    else:
        bad('다크 대비 점검 오류: %s' % errs[:3])
    page.close()


# ── 5. 레이아웃 (390·320 · 글자 크게·일반) ──────────────────────────────────
def layout_checks(browser):
    print('· 5. 레이아웃 — 390×844(정사각 ≥44) · 320×568(높이 44 달성 · 폭 35.42 한계 기록) · 글자 크게·일반')
    for w, h in [(390, 844), (320, 568)]:
        ctx = browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, locale='ko-KR',
                                  timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        errs, failed = [], []
        page.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'AudioContext' not in m.text else None)
        page.on('pageerror', lambda e: errs.append(str(e)) if 'AudioContext' not in str(e) else None)
        page.on('requestfailed', lambda r: failed.append(r.url))
        page.goto(BASE + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(700)
        page.evaluate(V14.SEED_EMPTY, {})
        page.wait_for_timeout(600)
        sd = page.evaluate('() => window.__seed')
        cur, day, pm2 = sd['cur'], sd['day'], sd['pm2']

        for large in (False, True):
            tag = '글자 크게' if large else '일반'
            page.evaluate("(lg) => { ND.Storage.setFontPref(lg ? 'large' : 'normal'); const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }", large)
            page.wait_for_timeout(480)
            clip = page.evaluate(VT.CLIP_CHECK)
            line = page.evaluate(VT.LINE_ANALYZE, '#screen')
            s = page.evaluate(V14.EMPTY_JS)
            c = page.evaluate(CELL_JS)
            fs = 14.0625 if large else 12.5
            dl = desc_lines_ok(s['descLines'])
            hl = V14.hint_lines_ok(s, 1)
            dc = desc_contrast(s)
            fails = []
            if clip['sw'] > clip['cw']:
                fails.append('scrollW %s>%s' % (clip['sw'], clip['cw']))
            if clip['over']:
                fails.append('over:%s' % clip['over'][:3])
            if line['orphans']:
                fails.append('orph:%s' % [(o['cls'][:20], o['last']) for o in line['orphans'][:3]])
            if line['mids']:
                fails.append('mid:%s' % [(m['cls'][:20], m['text'][:14]) for m in line['mids'][:2]])
            if not V14.empty_card_ok(s, cur, True, day, fs):
                fails.append('카드 모양: title %r / desc %r / aria %r / quick %s' % (s.get('title'), s.get('desc'), s.get('calAria'), s.get('quick')))
            if not dl[0]:
                fails.append('설명 줄: %s' % dl[1])
            if not hl[0]:
                fails.append('안내 줄: %s' % hl[1])
            if s['quick'] and len(s['quick']['lines']) != 1:
                fails.append('빠른 버튼 줄: %s' % s['quick']['lines'])
            if dc is None or dc < 4.5:
                fails.append('설명 대비 %s' % dc)
            if w == 390:
                if not square390_ok(c):
                    fails.append('390 칸: %s' % {k: c.get(k) for k in ('cellMinW', 'cellMinH', 'maxSq', 'overlap', 'inside', 'shapeOk', 'numOffMax')})
            else:
                if not tall320_ok(c):
                    fails.append('320 칸: %s' % {k: c.get(k) for k in ('cellMinW', 'cellMaxW', 'cellMinH', 'cellMaxH', 'btnMinW', 'btnMinH', 'spanMinH', 'rowH', 'gaps', 'overlap', 'inside', 'numOffMax', 'shapeOk', 'maxTheoryW')})
            if not fails:
                if w == 390:
                    ok('390 %s(이번 달 빈 달): 새 설명 두 줄 균형 [%s] · 대비 %.2f:1 · 칸 %.2f×%.2fpx 정사각형 · 안내 %.4gpx 한 줄 · 빠른 버튼 %.4gpx 한 줄 · 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0'
                       % (tag, dl[1], dc, c['cellMinW'], c['cellMinH'], s['hint']['fs'], s['quick']['fs']))
                else:
                    ok('320 %s(이번 달 빈 달): 새 설명 두 줄 균형 [%s] · 칸 %.2f×%.2fpx(높이 +%.2fpx · 최대 이론 폭 %.2fpx<44) · 행 높이 44 · 겹침 0 · 넘침 0 · 숫자 중심 %.2fpx · 고아 줄 0'
                       % (tag, dl[1], c['cellMinW'], c['cellMinH'], c['cellMinH'] - c['cellMinW'], c['maxTheoryW'], c['numOffMax']))
            else:
                bad('%d %s 이번 달 빈 달 레이아웃 실패: %s' % (w, tag, fails[:5]))
            page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
            page.wait_for_timeout(220)
            page.screenshot(path=os.path.join(OUT, 'empty-%d-%s.png' % (w, 'large' if large else 'normal')))

        # 글자 크게로 두 달 전 빈 달 — 과거 설명 그대로 · 칸 높이 규칙 동일
        page.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        page.wait_for_timeout(420)
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(460)
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(460)
        sp = page.evaluate(V14.EMPTY_JS)
        cp = page.evaluate(CELL_JS)
        le = page.evaluate(VT.LINE_ANALYZE, '#screen')
        lc = page.evaluate(VT.CLIP_CHECK)
        shape = square390_ok(cp) if w == 390 else tall320_ok(cp)
        if V14.empty_card_ok(sp, pm2, False, day, 14.0625) and sp['desc'] == EMPTY_PAST_DESC and shape and lc['sw'] <= lc['cw'] and not le['orphans'] and not le['mids']:
            ok('%d 글자 크게 두 달 전 빈 달: 과거 설명 그대로 · 칸 %.2f×%.2fpx · 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0'
               % (w, cp['cellMinW'], cp['cellMinH']))
        else:
            bad('%d 글자 크게 빈 달 이상: desc %r / cp %s / clip %s / orph %s'
                % (w, sp.get('desc'), {k: cp.get(k) for k in ('cellMinW', 'cellMinH', 'inside', 'overlap')}, lc, [(o['cls'], o['last']) for o in le['orphans'][:2]]))
        page.evaluate("() => ND.Storage.setFontPref('normal')")

        if not errs and not [u for u in failed if 'favicon' not in u]:
            ok('%d 레이아웃 점검 오류 0' % w)
        else:
            bad('%d 오류: %s %s' % (w, errs[:2], failed[:2]))
        ctx.close()


# ── 6. dist 단일 파일 (assets 없이) ──────────────────────────────────────────
def dist_checks(browser):
    print('· 6. dist 단일 파일 (assets 없이) — 390 정사각형 · 320 높이 44')
    dhttp = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=os.path.join(ROOT, 'dist')))
    dbase = 'http://127.0.0.1:%d/' % dhttp.server_address[1]
    threading.Thread(target=dhttp.serve_forever, daemon=True).start()
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                              timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
    page = ctx.new_page()
    errs, failed = [], []
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'HTTP response code' not in m.text and 'AudioContext' not in m.text else None)
    page.on('pageerror', lambda e: errs.append(str(e)) if 'HTTP response code' not in str(e) and 'AudioContext' not in str(e) else None)
    page.on('requestfailed', lambda r: failed.append(r.url))
    page.goto(dbase + 'noah-daily.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(V14.SEED_EMPTY, {})
    page.wait_for_timeout(600)
    sd = page.evaluate('() => window.__seed')
    cur, day = sd['cur'], sd['day']
    qkey, _ = V14.expect_quick(sd, cur, True)
    s0 = page.evaluate(V14.EMPTY_JS)
    c0 = page.evaluate(CELL_JS)
    page.click('#month-mood-mini .month-mood__quick')
    page.wait_for_timeout(440)
    page.fill('#modal-root #d-note', 'dist v1.35 빈 달 메모')
    page.click('#modal-root [data-act="diary-save"]')
    page.wait_for_timeout(600)
    m1 = page.evaluate(V13.MEMO_JS)
    page.click('#month-mood-cal button[data-key="%s"]' % qkey)
    page.wait_for_timeout(440)
    page.click('#modal-root [data-act="diary-clear"]')
    page.wait_for_timeout(340)
    page.click('#modal-root [data-act="confirm-ok"]')
    page.wait_for_timeout(600)
    s2 = page.evaluate(V14.EMPTY_JS)
    dl = desc_lines_ok(s0['descLines'])
    if (s0['ver'] == '1.37.0' and s0['desc'] == CUR_DESC_NEW and dl[0] and desc_contrast(s0) >= 4.5
            and V14.empty_card_ok(s0, cur, True, day) and square390_ok(c0) and abs(c0['cellMinH'] - 44.56) <= 0.6
            and V14.memo_after_save_ok(m1, cur, True, 1, day, [qkey]) and V14.empty_card_ok(s2, cur, True, day)
            and not errs and not [u for u in failed if 'favicon' not in u]):
        ok('dist 단일 파일(390): 1.37.0 · 새 설명 두 줄 [%s] · 대비 %.2f:1 · 칸 %.2f×%.2fpx 정사각형 · 저장→「메모만 1일」→삭제 복귀 · 오류 0'
           % (dl[1], desc_contrast(s0), c0['cellMinW'], c0['cellMinH']))
    else:
        bad('dist 390 이상: ver %s / desc %r / cells %s / m1 %r / err %s' % (s0.get('ver'), s0.get('desc'), c0.get('cellMinH'), m1.get('title'), errs[:2]))
    ctx.close()
    ctx2 = browser.new_context(viewport={'width': 320, 'height': 568}, device_scale_factor=2, locale='ko-KR',
                               timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
    p2 = ctx2.new_page()
    e2 = []
    p2.on('console', lambda m: e2.append(m.text) if m.type == 'error' and 'HTTP response code' not in m.text and 'AudioContext' not in m.text else None)
    p2.on('pageerror', lambda e: e2.append(str(e)) if 'HTTP response code' not in str(e) and 'AudioContext' not in str(e) else None)
    p2.goto(dbase + 'noah-daily.html', wait_until='networkidle')
    p2.wait_for_timeout(700)
    p2.evaluate(V14.SEED_EMPTY, {})
    p2.wait_for_timeout(600)
    sd2 = p2.evaluate('() => window.__seed')
    p2.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
    p2.wait_for_timeout(460)
    s320 = p2.evaluate(V14.EMPTY_JS)
    c320 = p2.evaluate(CELL_JS)
    if (V14.empty_card_ok(s320, sd2['cur'], True, sd2['day'], 14.0625) and tall320_ok(c320)
            and desc_lines_ok(s320['descLines'])[0] and not e2):
        ok('dist 단일 파일(320 글자 크게): 칸 %.2f×%.2fpx(높이 44) · 새 설명 두 줄 균형 · 고아 줄 0 · 오류 0'
           % (c320['cellMinW'], c320['cellMinH']))
    else:
        bad('dist 320 이상: cells %s / desc %r / err %s' % ({k: c320.get(k) for k in ('cellMinW', 'cellMinH', 'inside', 'rowH')}, s320.get('desc'), e2[:2]))
    ctx2.close()
    dhttp.shutdown()


# ── 실행 ─────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    static_checks()

    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    BASE = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-dev-shm-usage', '--no-sandbox', '--disable-gpu', '--renderer-process-limit=1', '--mute-audio'])
        ctx_logic = b.new_context(viewport={'width': 390, 'height': 844}, locale='ko-KR', timezone_id='Asia/Seoul')
        page_logic = ctx_logic.new_page()
        logic_checks(page_logic)
        ctx_logic.close()

        ctx_ui = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                               timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        ui_checks(ctx_ui)
        ctx_ui.close()

        ctx_dark = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                                 timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        dark_contrast_checks(ctx_dark)
        ctx_dark.close()

        layout_checks(b)
        dist_checks(b)
        b.close()
    httpd.shutdown()

    print('=' * 62)
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗ ' + i)
        sys.exit(1)
    print('1.37.0 빈 달 카드 문구·320 달력 칸 높이 44px 검증 통과 (%d개)' % len(checks))
