#!/usr/bin/env python3
"""NOAH Daily 1.37.0 신규 검증: 빈 달 CTA 전체 폭 정렬 · 375~385px 달력 칸 경계 정리.

확인 항목
  · 정적: 버전 1.37.0 · sw 캐시 noah-daily-v1.37.0-1 · schemaVersion 2 유지(새 저장 필드 0) ·
    logic 변경 0(1.33.0 moodMonthBounds 그대로) · app.js 변경 0(1.36.0 quicks 그대로 · 새 data-act 0) ·
    css(1.37.0 블록 — `.month-mood__cta { justify-self: stretch; width: 100%; }` · @media (max-width: 385px) 안
    `.mood-cal__dows, .mood-cal__grid { column-gap: clamp(1px, calc((100vw - 370px) / 6), 2.5px); }` ·
    1.36.0 블록·1.35.0 aspect-ratio auto/min-height var(--tap) 규칙 유지 · 1.37.0 블록에 font-size 0 →
    px font-size 392쌍 · large 396줄 유지) · docs/v1.37.0.md · README · 레퍼런스 메모 · dist 1.37.0/data URI 93/2,900KB 미만
  · 로직: 실행 중 버전 1.37.0 · schemaVersion 2 · 상태 키 22개 그대로 · moodMonthBounds 그대로 · 새 필드 0
  · 화면(390×844, 시드: 이번 달 빈 달 · 지난달 메모만 1일 · 두 달 전 빈 달 · 세 달 전 기분 1일):
    - 이번 달 빈 달 카드: CTA 「오늘 기분 남기기」 전체 폭 328×44px · 빠른 버튼(328px)과 left/right 일치 · 라벨 가운데 · 한 줄 ·
      카드 안 · 390 달력 칸 44.56×44.56px 정사각형(385px 규칙 밖: 패딩 2px·간격 2px) · 대비 ≥4.5
    - 빠른 버튼(그제·어제) → 시트 → 저장 → 메모 카드 「메모만 1일」(CTA 전체 폭 328px) → 삭제 → 빈 달 카드 복귀
    - 오늘 CTA 「오늘 기분 남기기」 클릭 → 오늘 날짜 「기분과 한 줄 일기」 시트 → 닫기
    - ‹ 두 달 전 빈 달: 과거 설명 그대로 · 빠른 버튼 1개 말일 · 「이번 달 보기」 CTA 전체 폭 328×44px · 클릭 시 이번 달 복귀
  · 다크 대비: 빈 달 카드 감사 0건 · CTA 9.48:1 · 설명 8.40:1 · 안내 7.62:1 · 빠른 버튼 9.48:1 · 글자 크게(CTA 14.0625px)
  · 레이아웃(390×844·320×568, 일반·글자 크게):
    - 390: CTA 328px 전체 폭 · 빠른 버튼과 좌우 축 일치 · 칸 44.56px 정사각형 · 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0
    - 320: CTA 264px 전체 폭 · 칸 36.84×44.00px(이론 37.71의 97.7%↑) · column-gap 1px · 패딩 0 · 격자 264px · 넘침 0
    - 경계 실측: 320 36.84×44 · 360 42.56×44 · 375 43.84×44(gap 1) · 376 44.00×44(gap 1) · 380 44.00×44(gap 1.67) ·
      385 44.00×44(gap 2.5) · 386 44.00×44(규칙 밖 패딩 2·gap 2) · 390 44.56×44.56 — 경계에서 튀는 값 0 · 겹침 0 · 넘침 0
  · dist 단일 파일(assets 없이): 1.37.0 · 390 CTA 전체 폭 328px · 320 글자 크게 CTA 264px · 376~385 44×44 · 오류 0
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
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), '.tmp', 'v1370test')
os.makedirs(OUT, exist_ok=True)
RESEARCH = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'research', 'noah-daily-cta-boundary-refs.md')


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
V15 = _load('v1350test', 'v1350test.py')
V16 = _load('v1360test', 'v1360test.py')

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

EMPTY_HINT = V14.EMPTY_HINT
HINT_TEXT = V14.HINT_TEXT
EMPTY_PAST_DESC = V14.EMPTY_PAST_DESC
EMPTY_CUR_TITLE = V14.EMPTY_CUR_TITLE
CUR_DESC_NEW = V16.CUR_DESC_NEW
desc_lines_ok = V15.desc_lines_ok
desc_contrast = V15.desc_contrast
square390_ok = V15.square390_ok
quicks_ok = V16.quicks_ok
quicks_info = V16.quicks_info
cell320_new_ok = V16.cell320_new_ok
CELL_JS = V15.CELL_JS

CTA_BLOCK = '1.37.0: 빈 달 CTA 전체 폭 정렬 · 376~385px 달력 칸 44px 정사각형 유지'

# ── CTA 계측 JS: 버튼 상자·카드 내용 폭·빠른 버튼 축·라벨 줄/가운데·색 ──────────
CTA_JS = r"""() => {
  const q = (s) => document.querySelector(s);
  const mini = q('#month-mood-mini');
  if (!mini) return {none: true};
  const card = mini.querySelector('.month-mood');
  const cta = mini.querySelector('.month-mood__cta');
  const quicks = Array.from(mini.querySelectorAll('.month-mood__quicks .month-mood__quick'));
  if (!card || !cta) return {none: true};
  function lines(el) {
    const node = el.firstChild; if (!node) return [];
    const t = el.textContent, range = document.createRange(), out = [];
    for (let i = 0; i < t.length; i++) {
      range.setStart(node, i); range.setEnd(node, i + 1);
      const rects = range.getClientRects();
      if (!rects.length) continue;
      const top = Math.round(rects[0].top + rects[0].height / 2);
      if (out.length && out[out.length - 1].top === top) {
        out[out.length - 1].text += t[i];
        out[out.length - 1].right = Math.max(out[out.length - 1].right, rects[0].right);
        out[out.length - 1].left = Math.min(out[out.length - 1].left, rects[0].left);
      } else out.push({top: top, text: t[i], left: rects[0].left, right: rects[0].right});
    }
    return out.map(l => ({top: l.top, text: l.text, w: l.right - l.left, left: l.left, right: l.right}));
  }
  const cr = cta.getBoundingClientRect(), cc = getComputedStyle(cta);
  const cardR = card.getBoundingClientRect(), cs = getComputedStyle(card);
  const padL = parseFloat(cs.paddingLeft), padR = parseFloat(cs.paddingRight);
  const bL = parseFloat(cs.borderLeftWidth), bR = parseFloat(cs.borderRightWidth);
  const contentL = cardR.left + bL + padL, contentR = cardR.right - bR - padR;
  const ls = lines(cta);
  const qs = quicks.map(x => { const b = x.getBoundingClientRect(); return {left: b.left, right: b.right, w: b.width, h: b.height, top: b.top, bottom: b.bottom}; });
  return {
    txt: cta.textContent.replace(/\s+/g, ' ').trim(), act: cta.getAttribute('data-act'), key: cta.getAttribute('data-key'),
    w: cr.width, h: cr.height, left: cr.left, right: cr.right, top: cr.top, bottom: cr.bottom,
    contentL: contentL, contentR: contentR, contentW: contentR - contentL, cardW: cardR.width, cardId: card.id || '',
    cardCls: card.className, js: cc.justifySelf, widthCS: cc.width, jc: cc.justifyContent, fs: parseFloat(cc.fontSize),
    color: cc.color, bg: cc.backgroundColor, cardBg: cs.backgroundColor,
    lines: ls, nLines: ls.length,
    centerOff: ls.length === 1 ? Math.abs(((ls[0].left + ls[0].right) / 2) - ((cr.left + cr.right) / 2)) : null,
    quicks: qs, quickN: qs.length,
    inside: cr.left >= contentL - 0.6 && cr.right <= contentR + 0.6,
    afterQuicks: quicks.length ? !!(quicks[quicks.length - 1].compareDocumentPosition(cta) & Node.DOCUMENT_POSITION_FOLLOWING) : null,
    sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth
  };
}"""


def cta_contrast(m):
    if not m or m.get('none') or not m.get('color') or not m.get('bg'):
        return None
    return V14._one_quick_contrast({'cardBg': m.get('cardBg')}, {'color': m['color'], 'bg': m['bg']})


def cta_full_ok(m, want_w, fs=12.5):
    """1.37.0 CTA 검증: 전체 폭(카드 내용 폭·빠른 버튼과 일치) · 좌우 축 일치 · 44px↑ · 한 줄 · 라벨 가운데 · 카드 안."""
    if not m or m.get('none'):
        return False, 'CTA 없음'
    conds = {
        'stretch': m.get('js') == 'stretch',
        'width': abs(m['w'] - want_w) <= 0.6 and abs(m['w'] - m['contentW']) <= 0.6,
        'inside': bool(m['inside']),
        'h44': m['h'] >= 44,
        'one_line': m['nLines'] == 1,
        'fs': abs(m['fs'] - (14.0625 if fs > 13 else 12.5)) < 0.01,
        'center': m['jc'] == 'center' and m['centerOff'] is not None and m['centerOff'] <= 1.0,
        'after_quicks': m['afterQuicks'] is not False,
    }
    if m['quickN']:
        q0 = m['quicks'][0]
        conds['axisL'] = abs(m['left'] - q0['left']) <= 0.6
        conds['axisR'] = abs(m['right'] - q0['right']) <= 0.6
        conds['same_w'] = abs(m['w'] - q0['w']) <= 0.6
    return all(conds.values()), {k: v for k, v in conds.items() if not v}


def gap_num(c):
    """CELL_JS gridGap '2px 1px' / '2px' 에서 column-gap px 값."""
    g = (c.get('gridGap') or '').replace('px', '').split()
    return float(g[-1]) if g else -1


# 경계 기대값: (cellW, cellH, column-gap px, calPad, gridW)
BOUNDARY = {
    320: (36.84, 44.0, 1.0, '8px 0px 6px', 264),
    360: (42.56, 44.0, 1.0, '8px 0px 6px', 304),
    375: (43.84, 44.0, 1.0, '8px 0px 6px', 313),
    376: (44.00, 44.0, 1.0, '8px 0px 6px', 314),
    380: (44.00, 44.0, 1.66667, '8px 0px 6px', 318),
    385: (44.00, 44.0, 2.5, '8px 0px 6px', 323),
    386: (44.00, 44.0, 2.0, '8px 2px 6px', 320),
    390: (44.56, 44.56, 2.0, '8px 2px 6px', 324),
}


def boundary_ok(c, w):
    if not c or c.get('none'):
        return False, '달력 없음'
    ew, eh, eg, ep, egrid = BOUNDARY[w]
    conds = {
        'w': abs(c['cellMinW'] - ew) <= 0.06 and abs(c['cellMaxW'] - ew) <= 0.06,
        'h': abs(c['cellMinH'] - eh) <= 0.06 and abs(c['cellMaxH'] - eh) <= 0.06,
        'gap': abs(gap_num(c) - eg) <= 0.03,
        'pad': c['calPad'] == ep,
        'grid': abs(c['gridW'] - egrid) <= 0.6,
        'overlap': c['overlap'] == 0,
        'inside': bool(c['inside']),
        'num': c['numOffMax'] <= 1.0,
        'shape': c['shapeOk'] and max(c['rowH']) <= 44.6,
    }
    if w <= 375:
        conds['tall'] = c['cellMaxW'] <= 44.05 and c['cellMinH'] >= c['cellMaxW'] - 0.05
    else:
        conds['square'] = c['maxSq'] <= 0.1
    return all(conds.values()), {k: v for k, v in conds.items() if not v}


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
            and not any(k in data for k in ('emptyDesc', 'descTone', 'cellTall', 'quicks', 'ctaFull', 'ctaStretch'))):
        ok('data.js: schemaVersion 2·기존 저장 키 그대로 (새 저장 필드 0)')
    else:
        bad('data.js 저장 키/스키마 이상')

    lg_need = ['moodMonthBounds: function',
               'var hasMood = !!(rec.mood && ND.moodByValue(Number(rec.mood)));',
               'var hasMemo = !!(rec.note && String(rec.note).trim());',
               'if (!hasMood && !hasMemo) return;',
               'moodMonthCompare: function', 'moodMonthStats: function (state, year, month, untilDay)',
               'shiftMonthKey: function', 'setMood: function', 'setNote: function', 'clearLog: function',
               'function relativeDay(key)', "if (diff === -2) return '그제';"]
    miss = [x for x in lg_need if x not in logic]
    if not miss and not any(k in logic for k in ('emptyDesc', 'descTone', 'cellTall', 'month-mood__quicks', 'quicks.push', 'month-mood__cta', 'ctaFull')):
        ok('logic.js: 1.37.0 변경 0 — 1.33.0 moodMonthBounds(hasMood·hasMemo)·relativeDay(어제/그제)와 기존 기분·일기 함수 그대로')
    else:
        bad('logic.js 1.37.0 이상: %s' % miss)

    app_need = [
        '1.36.0: 이번 달 빈 카드 빠른 버튼을 최근 지난날 2개(어제·그제)로 넓힘',
        'var tKey = L.todayKey(), tDay = Number(tKey.slice(8, 10));',
        "if (tDay > 1) quicks.push({ key: L.addDays(tKey, -1), rel: '어제' });",
        "if (tDay > 2) quicks.push({ key: L.addDays(tKey, -2), rel: '그제' });",
        "if (!quicks.length) quicks.push({ key: tKey, rel: '' });",
        "quicks.push({ key: info.sel + '-' + L.pad2(d.days), rel: '' });",
        'var emptyExtra = monthMoodCalendarHtml(info, d) +',
        "'<div class=\"month-mood__quicks\">' + quicks.map(function (q) {",
        'class="btn btn--soft btn--sm month-mood__quick" type="button" data-act="diary-open" data-key="\' + q.key + \'">\' +',
        '<span class="month-mood__empty-desc">' + CUR_DESC_NEW + '</span>',
        EMPTY_PAST_DESC,
        '1.35.0: 이번 달 빈 카드 설명도 메모 진입을 함께 안내',
        '1.34.0: 진짜 빈 달 카드에도 미니 달력', 'month-mood__quick',
        '(memoN ? \'메모만 \' + memoN + \'일\' : \'기록 없음\')',
        'var hintTxt = (d.total || memoN) ? \'점(•)은 메모만 있는 날 · 날짜를 눌러 보거나 남겨요\' : \'날짜를 눌러 그날 기록을 남겨요\';',
        'if (!d.total && memoOnly) {', 'id="month-mood-memo"', 'month-mood__memo-only',
        'function monthMemoOnlyCount(y, m, last)', 'function monthMoodCalendarHtml', 'function monthMoodMiniHtml',
        "'is-empty is-memo'", 'mood-cal__memo-dot',
    ]
    miss = [x for x in app_need if x not in app]
    cta_btn_count = app.count('class="btn btn--soft btn--sm month-mood__cta"')
    if (not miss and cta_btn_count == 5 and 'month-mood__cta ' not in app and 'month-mood__cta--' not in app
            and '1.37.0' not in app and app.count('emptyExtra +') >= 2):
        ok('app.js: 1.37.0 변경 0 — 1.36.0 quicks(어제·그제)·.month-mood__quicks 래퍼·기존 CTA 클래스 %d곳 그대로 (CSS만 변경)' % cta_btn_count)
    else:
        bad('app.js 1.37.0 이상: %s / ctaBtn %d / 1.37.0 %s' % (miss, cta_btn_count, '1.37.0' in app))
    if not any(x in app for x in ('data-act="memo-quick"', 'data-act="quick-memo"', 'data-act="empty-memo"',
                                  'data-act="memo-add"', 'data-act="quick-yesterday"', 'data-act="cta-full"')):
        ok('app.js: 새 data-act 0 — 기존 diary-open · mood-month-current 재사용 그대로')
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

    blk = css.split(CTA_BLOCK)[1] if CTA_BLOCK in css else ''
    css_pairs = [
        '.month-mood__cta { justify-self: stretch; width: 100%; }',
        '@media (max-width: 385px) {',
        '.mood-cal__dows, .mood-cal__grid { column-gap: clamp(1px, calc((100vw - 370px) / 6), 2.5px); }',
    ]
    miss = [x for x in css_pairs if x not in blk]
    if not miss and blk.count('{') == 3 and blk.count('}') == 3 and 'font-size' not in blk and css.rstrip().endswith('}'):
        ok('style.css: 1.37.0 블록(파일 끝) — .month-mood__cta justify-self stretch + width 100% (1줄) · @media(max-width:385px) column-gap clamp(1px, calc((100vw - 370px) / 6), 2.5px) (1줄) · font-size 0 · 중괄호 3쌍')
    else:
        bad('style.css 1.37.0 블록 누락/이상: %s / { %d / } %d / font-size %s' % (miss, blk.count('{'), blk.count('}'), 'font-size' in blk))
    css_prev = [
        '1.36.0: 빈 달 빠른 버튼 2개(어제·그제) · 320 달력 칸 폭 최대화',
        '.month-mood__quicks { display: flex; flex-wrap: wrap; gap: 6px; }',
        '.month-mood__quicks .month-mood__quick { flex: 1 1 auto; }',
        '.mood-cal { padding-left: 0; padding-right: 0; }',
        '.mood-cal__dows, .mood-cal__grid { column-gap: 1px; }',
        '1.35.0: 빈 달 설명 글자 대비 보정 · 좁은 화면 기분 달력 칸 높이 44px',
        '.month-mood__empty-desc { color: var(--text-soft); }',
        '.mood-cal__cell { aspect-ratio: auto; min-height: var(--tap); }',
        '1.34.0: 빈 달 카드에서 지난날 메모 남기기 — 미니 달력 · 빠른 버튼',
        '.month-mood__quick { justify-self: start; min-height: var(--tap); }',
        '1.33.0: 빈 달 카드에서 메모만 있는 날 요약 · 기분 미니 달력',
        '1.28.0: 그 달의 기분 미니 달력',
    ]
    miss2 = [x for x in css_prev if x not in css]
    old_pos = css.find('.mood-cal__dows, .mood-cal__grid { column-gap: 1px; }')
    new_pos = css.find('.mood-cal__dows, .mood-cal__grid { column-gap: clamp(1px, calc((100vw - 370px) / 6), 2.5px); }')
    if not miss2 and 0 < old_pos < new_pos:
        ok('style.css: 1.36.0~1.28.0 블록 그대로(덮어쓰지 않고 유지) · 1.37.0 column-gap clamp 는 1.36.0 column-gap 1px 뒤에서 덮어씀')
    else:
        bad('style.css 이전 블록 이상: %s / pos %d→%d' % (miss2, old_pos, new_pos))
    if '.month-mood__quick { justify-self: start;' in css and '.month-mood__cta { justify-self: stretch;' in css:
        ok('style.css: 빠른 버튼(.month-mood__quick) 정렬은 그대로 두고 CTA(.month-mood__cta)만 stretch 로 덮어씀')
    else:
        bad('style.css CTA/quick 선택자 이상')

    doc_path = os.path.join(ROOT, 'docs', 'v1.37.0.md')
    if os.path.exists(doc_path) and os.path.getsize(doc_path) >= 5000:
        dd = open(doc_path, encoding='utf-8').read()
        need_d = ['1.37.0', 'noah-daily-v1.37.0-1', 'month-mood__cta', 'justify-self: stretch', 'width: 100%',
                  'clamp(1px, calc((100vw - 370px) / 6), 2.5px)', 'column-gap', '2.5px',
                  '44.00', '45.28', '44.56', '36.84', '43.84', '42.56', '328', '264', '123.27',
                  'app.js', '변경 0', 'schemaVersion 2', 'v1370test', 'verify_live_v1370', 'noah-daily-cta-boundary-refs.md',
                  'v1320test', 'v1330test', 'v1340test', 'v1350test', 'v1360test', '한계']
        if all(x in dd for x in need_d):
            ok('docs/v1.37.0.md: %.1fKB · CTA 전체 폭 실측·경계 376~385 실측·대비·검증 절차·한계' % (os.path.getsize(doc_path) / 1024))
        else:
            bad('docs/v1.37.0.md 내용 부족: %s' % [x for x in need_d if x not in dd])
    else:
        bad('docs/v1.37.0.md 없음/작음')
    if os.path.exists(RESEARCH) and os.path.getsize(RESEARCH) >= 1500:
        rs = open(RESEARCH, encoding='utf-8').read()
        links = re.findall(r'https?://[^\s)>]+', rs)
        if (all(x in rs for x in ('month-mood__cta', 'justify-self', 'clamp', '44', '376', '385', '2.5px', 'aspect-ratio'))
                and len(links) >= 8):
            ok('research/noah-daily-cta-boundary-refs.md: CTA 전체 폭·clamp 유동 간격·44px 터치 기준 레퍼런스 메모 %.1fKB (%d링크)'
               % (os.path.getsize(RESEARCH) / 1024, len(links)))
        else:
            bad('research 레퍼런스 메모 내용 부족 (links %d)' % len(links))
    else:
        bad('research/noah-daily-cta-boundary-refs.md 없음/작음')

    if ('1.37.0' in readme and 'docs/v1.37.0.md' in readme and 'docs/v1.36.0.md' in readme
            and 'month-mood__cta' in readme and 'justify-self: stretch' in readme
            and 'clamp(1px, calc((100vw - 370px) / 6), 2.5px)' in readme
            and 'v1370test.py' in readme and 'verify_live_v1370.py' in readme
            and 'noah-daily-cta-boundary-refs.md' in readme and 'noah-daily-empty-quick-refs.md' in readme
            and '44.00' in readme and '36.84' in readme):
        ok('README.md: 1.37.0·CTA 전체 폭·경계 376~385 44.00px·docs 링크(1.37.0·1.36.0 유지)·테스트 안내 반영')
    else:
        bad('README.md 1.37.0 반영 부족')

    duri = len(re.findall(r'data:image/(?:webp|png|jpeg);base64,', dist))
    dkb = os.path.getsize(dist_path) / 1024
    if (duri == 93 and 2820 < dkb < 2900 and "version: '1.37.0'" in dist
            and CTA_BLOCK in dist
            and '.month-mood__cta { justify-self: stretch; width: 100%; }' in dist
            and '.mood-cal__dows, .mood-cal__grid { column-gap: clamp(1px, calc((100vw - 370px) / 6), 2.5px); }' in dist
            and '1.36.0: 빈 달 빠른 버튼 2개(어제·그제) · 320 달력 칸 폭 최대화' in dist
            and '.month-mood__quicks { display: flex; flex-wrap: wrap; gap: 6px; }' in dist
            and '.mood-cal__cell { aspect-ratio: auto; min-height: var(--tap); }' in dist
            and 'month-mood__quick' in dist and 'month-mood--memo' in dist and HINT_TEXT in dist and EMPTY_HINT in dist):
        ok('dist: %.2fKB(%dB) · data URI %d개(새 이미지 0) · 2,900KB 미만 · 1.37.0 CTA 전체 폭·clamp 간격·1.36.0/1.35.0 CSS 포함'
           % (dkb, os.path.getsize(dist_path), duri))
    else:
        bad('dist 용량/내용 이상: %.2fKB · dataURI %d' % (dkb, duri))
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
  out.rel = [L.relativeDay(L.addDays(T, -1)), L.relativeDay(L.addDays(T, -2)), L.relativeDay(T)];
  out.ctaInLogic = typeof L.ctaFullWidth;
  return out;
}"""


def logic_checks(page):
    print('· 2. 로직 — 1.37.0 변경 0 (moodMonthBounds·relativeDay·setNote 그대로 · 새 state 필드 0)')
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    r = page.evaluate(LOGIC_JS)
    if r['version'] == '1.37.0' and r['schema'] == 2:
        ok('실행 중 앱 버전 1.37.0 · schemaVersion 2')
    else:
        bad('실행 버전/스키마 이상: %s / %s' % (r.get('version'), r.get('schema')))
    if len(r['stateKeys']) == 22 and 'logs' in r['stateKeys'] and r['keysAfter'] == r['keysBefore'] and r['ctaInLogic'] == 'undefined':
        ok('상태 키 %d개 그대로(새 저장 필드 0 · logs 그대로) · logic 에 CTA 표시 계산 없음(CSS만)' % len(r['stateKeys']))
    else:
        bad('상태 키 이상: %d %s' % (len(r['stateKeys']), r['stateKeys']))
    if (r['empty']['earliest'] is None and r['memoBounds']['earliest'] == r['memoBounds']['pm']
            and r['moodBounds']['earliest'] == r['moodBounds']['pm3'] and r['rel'] == ['어제', '그제', '오늘']):
        ok('moodMonthBounds 그대로(기록 0 null · 메모만·기분 달 포함) · relativeDay 어제/그제/오늘 그대로')
    else:
        bad('moodMonthBounds/relativeDay 이상: %s %s %s %s' % (r['empty'], r['memoBounds'], r['moodBounds'], r['rel']))


# ── 3. 화면 — 390 CTA 전체 폭·흐름·경계 ─────────────────────────────────────
def ui_checks(ctx):
    print('· 3. 화면 — 390 빈 달 CTA 전체 폭 · 빠른 버튼 흐름 · 과거 달 CTA · 390 정사각형')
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
    qexp = V14.expect_quicks(sd, cur, True)

    s0 = page.evaluate(V14.EMPTY_JS)
    c0 = page.evaluate(CELL_JS)
    m0 = page.evaluate(CTA_JS)
    qok, qmsg = quicks_ok(s0, cur, True, day)
    cok, cmsg = cta_full_ok(m0, 328)
    cc0 = cta_contrast(m0)
    if (s0['ver'] == '1.37.0' and s0['month'] == cur_lbl and s0['title'] == EMPTY_CUR_TITLE
            and s0['desc'] == CUR_DESC_NEW and V14.empty_card_ok(s0, cur, True, day) and qok and cok
            and cc0 is not None and cc0 >= 4.5):
        ok('이번 달 빈 달 카드(오늘 %d일): 제목·설명 그대로 · 빠른 버튼 %d개 [%s] · CTA 「%s」 %.2f×%.0fpx 전체 폭(카드 내용 %.2fpx·빠른 버튼과 좌우 일치) · 라벨 가운데(오차 %.2fpx) · 한 줄 · 대비 %.2f:1'
           % (day, len(qexp), qmsg, m0['txt'], m0['w'], m0['h'], m0['contentW'], m0['centerOff'], cc0))
    else:
        bad('이번 달 빈 달 카드 이상: title %r / desc %r / quicks %s / cta %s %s' % (s0.get('title'), s0.get('desc'), qmsg, cok, cmsg))
    dl0 = desc_lines_ok(s0['descLines'])
    dc0 = desc_contrast(s0)
    hl0 = V14.hint_lines_ok(s0, 1)
    hc0, qc0 = V14.hint_contrast(s0), V14.quick_contrast(s0)
    if dl0[0] and dc0 is not None and dc0 >= 4.5 and hl0[0] and hc0 >= 4.5 and qc0 is not None and qc0 >= 4.5 and s0['descInside']:
        ok('설명 두 줄 균형 [%s] %.2f:1 · 달력 안내 한 줄 [%s] %.2f:1 · 빠른 버튼 %.2f:1 — 모두 ≥4.5' % (dl0[1], dc0, hl0[1], hc0, qc0))
    else:
        bad('설명/안내/대비 이상: %s / desc %.2f / hint %s %.2f / quick %s' % (dl0[1], dc0 or 0, hl0[1], hc0 or 0, qc0))
    if square390_ok(c0) and abs(c0['cellMinH'] - 44.56) <= 0.6 and c0['calPad'] == '8px 2px 6px' and c0['gridGap'] == '2px':
        ok('390 달력 칸: %.2f×%.2fpx 정사각형(≥44px 유지) · 달력 패딩 %s · 간격 %s 그대로(385px 규칙 밖) · 겹침 %d · 넘침 0 · 숫자 가운데 %.2fpx'
           % (c0['cellMinW'], c0['cellMinH'], c0['calPad'], c0['gridGap'], c0['overlap'], c0['numOffMax']))
    else:
        bad('390 달력 칸 이상: %s' % {k: c0.get(k) for k in ('cellMinW', 'cellMinH', 'maxSq', 'calPad', 'gridGap', 'overlap', 'inside', 'shapeOk')})
    page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
    page.wait_for_timeout(280)
    page.screenshot(path=os.path.join(OUT, 'empty-390.png'))

    # 오늘 CTA 「오늘 기분 남기기」 클릭 → 오늘 날짜 시트 → 닫기
    page.click('#month-mood-mini .month-mood__cta')
    page.wait_for_timeout(440)
    shc = page.evaluate(SHEET_JS)
    keyc = page.evaluate("() => (ND.App.ui.modal && ND.App.ui.modal.data && ND.App.ui.modal.data.key) || null")
    page.click('#modal-root [data-act="modal-close"]')
    page.wait_for_timeout(420)
    if shc['open'] and shc['title'] == '기분과 한 줄 일기' and shc['sub'] == '오늘' and keyc == sd['T'] and not shc['hasDel']:
        ok('오늘 CTA 「오늘 기분 남기기」 클릭 → 「기분과 한 줄 일기」 시트(부제 「오늘」 · 키 %s · 빈 날이라 삭제 없음) → 닫기' % keyc)
    else:
        bad('오늘 CTA 동작 이상: open %s / title %r / sub %r / key %r / hasDel %s' % (shc.get('open'), shc.get('title'), shc.get('sub'), keyc, shc.get('hasDel')))

    # 빠른 버튼 각각 → 시트 → 저장 → 메모 카드 「메모만 1일」 (CTA 전체 폭 328) → 점 열어 삭제 → 복귀
    all_flow = True
    for i, (qkey, qlabel) in enumerate(qexp):
        page.click('#month-mood-mini .month-mood__quicks .month-mood__quick >> nth=%d' % i)
        page.wait_for_timeout(440)
        sh = page.evaluate(SHEET_JS)
        sub = page.evaluate('(k) => ND.Logic.relativeDay(k)', qkey)
        val = page.input_value('#modal-root #d-note')
        if not (sh['open'] and sh['title'] == '기분과 한 줄 일기' and sh['sub'] == sub and not sh['hasDel'] and val == ''):
            bad('빠른 버튼 %d(%s) 시트 이상: open %s / sub %r(기대 %r) / hasDel %s / val %r'
                % (i, qlabel, sh.get('open'), sh.get('sub'), sub, sh.get('hasDel'), val))
            all_flow = False
            page.click('#modal-root [data-act="modal-close"]') if sh.get('open') else None
            page.wait_for_timeout(380)
            continue
        note = 'v1.37 %s 메모' % sub
        page.fill('#modal-root #d-note', note)
        page.click('#modal-root [data-act="diary-save"]')
        page.wait_for_timeout(600)
        m1 = page.evaluate(V13.MEMO_JS)
        no_quick = not page.evaluate("() => !!document.querySelector('#month-mood-mini .month-mood__quick')")
        cm1 = page.evaluate(CTA_JS)
        cmok, cmwhy = cta_full_ok(cm1, 328)
        if V14.memo_after_save_ok(m1, cur, True, 1, day, [qkey]) and no_quick and cmok:
            ok('빠른 버튼 %d 「%s」 → 시트 「%s」 → 저장 → 메모 카드 「메모만 1일」·점 1곳(%s) 즉시 전환 · 빠른 버튼 사라짐 · 메모 카드 CTA %.2f×%.0fpx 전체 폭'
               % (i, qlabel, sub, qkey, cm1['w'], cm1['h']))
        else:
            bad('빠른 버튼 %d 저장 전환 이상: title %r / cells %s / aria %r / noQuick %s / cta %s %s'
                % (i, m1.get('title'), m1.get('memoCells'), m1.get('calAria'), no_quick, cmok, cmwhy))
            all_flow = False
        page.wait_for_timeout(1400)
        page.click('#month-mood-cal button[data-key="%s"]' % qkey)
        page.wait_for_timeout(440)
        sh1 = page.evaluate(SHEET_JS)
        val1 = page.input_value('#modal-root #d-note')
        page.click('#modal-root [data-act="diary-clear"]')
        page.wait_for_timeout(340)
        page.click('#modal-root [data-act="confirm-ok"]')
        page.wait_for_timeout(600)
        s2 = page.evaluate(V14.EMPTY_JS)
        m2 = page.evaluate(CTA_JS)
        qok2, qmsg2 = quicks_ok(s2, cur, True, day)
        cok2, cmsg2 = cta_full_ok(m2, 328)
        if sh1['hasDel'] and val1 == note and V14.empty_card_ok(s2, cur, True, day) and qok2 and cok2:
            ok('점 날짜(%s) 열기 → 메모 채워짐 → 삭제 → 빈 달 카드 복귀 — 빠른 버튼 %d개 [%s] · CTA 다시 %.2fpx 전체 폭' % (qkey, len(quicks_info(s2)), qmsg2, m2['w']))
        else:
            bad('메모 삭제 복귀 이상: hasDel %s / val %r / empty %s / quicks %s / cta %s %s' % (sh1.get('hasDel'), val1, s2.get('hasEmpty'), qmsg2, cok2, cmsg2))
            all_flow = False
        page.wait_for_timeout(1400)

    # ‹ 지난달(메모만 1일) → ‹ 두 달 전 빈 달: 말일 빠른 버튼 1개 · 「이번 달 보기」 CTA 전체 폭 → 클릭 → 이번 달 복귀
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(500)
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(500)
    p2 = page.evaluate(V14.EMPTY_JS)
    cp2 = page.evaluate(CELL_JS)
    mp2 = page.evaluate(CTA_JS)
    qokp, qmsgp = quicks_ok(p2, pm2, False, day)
    cokp, cmsgp = cta_full_ok(mp2, 328)
    if (p2['hasPastId'] and p2['desc'] == EMPTY_PAST_DESC and V14.empty_card_ok(p2, pm2, False, day) and qokp and cokp
            and mp2['txt'] == '이번 달 보기' and mp2['act'] == 'mood-month-current' and square390_ok(cp2)):
        ok('‹ 두 달 전 빈 달: 과거 설명 그대로 · 빠른 버튼 1개 [%s] · 「이번 달 보기」 CTA %.2f×%.0fpx 전체 폭 · 390 칸 %.2f×%.2fpx 정사각형'
           % (qmsgp, mp2['w'], mp2['h'], cp2['cellMinW'], cp2['cellMinH']))
    else:
        bad('두 달 전 빈 달 이상: desc %r / quicks %s / cta %s %s / %.2f×%.0f' % (p2.get('desc'), qmsgp, cokp, cmsgp, mp2.get('w', 0), mp2.get('h', 0)))
    page.click('#month-mood-mini .month-mood__cta')
    page.wait_for_timeout(560)
    back_m = page.evaluate(V14.EMPTY_JS)
    if back_m['month'] == cur_lbl and back_m['hasEmpty'] and back_m['desc'] == CUR_DESC_NEW:
        ok('과거 달 「이번 달 보기」 CTA 클릭 → 이번 달 빈 달 카드로 복귀(%s)' % back_m['month'])
    else:
        bad('과거 달 CTA 복귀 이상: month %r / desc %r' % (back_m.get('month'), back_m.get('desc')))

    if not errs and not [u for u in failed if 'favicon' not in u] and all_flow:
        ok('빈 달 카드·CTA·빠른 버튼 %d개 흐름·과거 달·삭제 복귀 콘솔·페이지·요청 오류 0' % len(qexp))
    else:
        bad('390 흐름 오류: %s %s' % (errs[:2], failed[:2]))
    page.close()


# ── 4. 다크 모드 대비 ────────────────────────────────────────────────────────
def dark_contrast_checks(ctx):
    print('· 4. 화면 — 다크 모드 대비 (CTA·빠른 버튼 9.48:1 · 안내 7.62:1 · 설명 8.40:1 · 글자 크게)')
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
    m0 = page.evaluate(CTA_JS)
    dc = desc_contrast(s0)
    dhc, dqc = V14.hint_contrast(s0), V14.quick_contrast(s0)
    dcc = cta_contrast(m0)
    cok0, cmsg0 = cta_full_ok(m0, 328)
    if s0['hasEmpty'] and dc is not None and dc >= 4.5 and dhc is not None and dhc >= 4.5 and dqc is not None and dqc >= 4.5 and dcc is not None and dcc >= 4.5 and cok0:
        ok('다크 빈 달 핵심 대비: 설명 %.2f:1 · 안내 %.2f:1 · 빠른 버튼(최저) %.2f:1 · CTA %.2f:1 (전체 폭 %.2fpx)' % (dc, dhc, dqc, dcc, m0['w']))
    else:
        bad('다크 빈 달 대비 부족: 설명 %s / 안내 %s / 빠른 버튼 %s / CTA %s / %s' % (dc, dhc, dqc, dcc, cmsg0))
    page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
    page.wait_for_timeout(240)
    page.screenshot(path=os.path.join(OUT, 'dark-empty-390.png'))

    page.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
    page.wait_for_timeout(460)
    r2 = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
    s2 = page.evaluate(V14.EMPTY_JS)
    m2 = page.evaluate(CTA_JS)
    dl2 = desc_lines_ok(s2['descLines'])
    qs2 = quicks_info(s2)
    qfonts = all(abs(q['fs'] - 14.0625) < 0.01 for q in qs2)
    qlines = all(len(q['lines']) == 1 for q in qs2)
    cok2, cmsg2 = cta_full_ok(m2, 328, 14.0625)
    if (not r2['textItems'] and not r2['borderItems'] and abs(s2['titleFs'] - 14.0625) < 0.01
            and abs(s2['hint']['fs'] - 11.8125) < 0.01 and qfonts and qlines and cok2
            and desc_contrast(s2) >= 4.5 and dl2[0] and cta_contrast(m2) >= 4.5):
        ok('다크 글자 크게: 제목 %.4gpx · 안내 %.4gpx · 빠른 버튼 %.4gpx ×%d(한 줄) · CTA %.4gpx 전체 폭 %.2f×%.0fpx 한 줄 · 대비 %.2f:1 · 두 줄 균형 [%s]'
           % (s2['titleFs'], s2['hint']['fs'], qs2[0]['fs'] if qs2 else 0, len(qs2), m2['fs'], m2['w'], m2['h'], desc_contrast(s2), dl2[1]))
    else:
        bad('다크 글자 크게 이상: titleFs %s / desc %s / lines %s / qfonts %s / qlines %s / cta %s %s'
            % (s2.get('titleFs'), desc_contrast(s2), dl2[1], qfonts, qlines, cok2, cmsg2))
    page.evaluate("() => ND.Storage.setFontPref('normal')")
    if not errs:
        ok('다크 대비 점검 중 콘솔·페이지 오류 0')
    else:
        bad('다크 대비 점검 오류: %s' % errs[:3])
    page.close()


# ── 5. 레이아웃 (390·320 · 글자 크게·일반) + 경계 320~390 ───────────────────
def layout_checks(browser):
    print('· 5. 레이아웃 — 390 CTA 328px · 320 CTA 264px · 칸 44.56 / 36.84×44 · 경계 375~386')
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
        cur, day = sd['cur'], sd['day']
        want_cta = 328 if w == 390 else 264

        for large in (False, True):
            tag = '글자 크게' if large else '일반'
            page.evaluate("(lg) => { ND.Storage.setFontPref(lg ? 'large' : 'normal'); const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }", large)
            page.wait_for_timeout(480)
            clip = page.evaluate(VT.CLIP_CHECK)
            line = page.evaluate(VT.LINE_ANALYZE, '#screen')
            s = page.evaluate(V14.EMPTY_JS)
            c = page.evaluate(CELL_JS)
            m = page.evaluate(CTA_JS)
            fs = 14.0625 if large else 12.5
            dl = desc_lines_ok(s['descLines'])
            hl = V14.hint_lines_ok(s, 1)
            dc = desc_contrast(s)
            qok, qmsg = quicks_ok(s, cur, True, day, fs)
            cok, cmsg = cta_full_ok(m, want_cta, fs)
            qs = quicks_info(s)
            fails = []
            if clip['sw'] > clip['cw']:
                fails.append('scrollW %s>%s' % (clip['sw'], clip['cw']))
            if clip['over']:
                fails.append('over:%s' % clip['over'][:3])
            if line['orphans']:
                fails.append('orph:%s' % [(o['cls'][:20], o['last']) for o in line['orphans'][:3]])
            if line['mids']:
                fails.append('mid:%s' % [(mm['cls'][:20], mm['text'][:14]) for mm in line['mids'][:2]])
            if not V14.empty_card_ok(s, cur, True, day, fs):
                fails.append('카드 모양: title %r / desc %r / aria %r / quicks %s' % (s.get('title'), s.get('desc'), s.get('calAria'), V16.fmt_quicks(s)))
            if not qok:
                fails.append('빠른 버튼: %s' % qmsg)
            if not cok:
                fails.append('CTA: %s (w %.2f / want %d / h %.0f / lines %d / center %s)' % (cmsg, m.get('w', 0), want_cta, m.get('h', 0), m.get('nLines', 0), m.get('centerOff')))
            if not dl[0]:
                fails.append('설명 줄: %s' % dl[1])
            if not hl[0]:
                fails.append('안내 줄: %s' % hl[1])
            if dc is None or dc < 4.5:
                fails.append('설명 대비 %s' % dc)
            if w == 390:
                if not square390_ok(c) or abs(c['cellMinH'] - 44.56) > 0.6:
                    fails.append('390 칸: %s' % {k: c.get(k) for k in ('cellMinW', 'cellMinH', 'maxSq', 'overlap', 'inside', 'shapeOk', 'numOffMax')})
                if not c['calPad'] == '8px 2px 6px' or c['gridGap'] != '2px':
                    fails.append('390 달력 패딩/간격 %s %s' % (c['calPad'], c['gridGap']))
            else:
                ok320, why = cell320_new_ok(c)
                if not ok320:
                    fails.append('320 칸: %s %s' % (why, {k: c.get(k) for k in ('cellMinW', 'cellMinH', 'calPad', 'gridGap', 'gridW', 'maxTheoryW', 'rowH', 'overlap', 'inside', 'numOffMax', 'shapeOk')}))
            if not fails:
                if w == 390:
                    ok('390 %s(이번 달 빈 달): CTA %.2f×%.0fpx 전체 폭(빠른 버튼과 left/right 일치 · 라벨 가운데 %.2fpx) · 빠른 버튼 %d개 %.0fpx 두 줄 · 칸 %.2f×%.2fpx 정사각형 · 설명 두 줄 [%s] %.2f:1 · 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0'
                       % (tag, m['w'], m['h'], m['centerOff'], len(qs), qs[0]['w'] if qs else 0, c['cellMinW'], c['cellMinH'], dl[1], dc))
                else:
                    ok('320 %s(이번 달 빈 달): CTA %.2f×%.0fpx 전체 폭(빠른 버튼 %.0fpx 와 일치) · 칸 %.2f×%.2fpx(이론치 %.2fpx의 %.1f%% · gap 1px · 패딩 %s · 격자 %.0fpx) · 행 높이 44 · 겹침 0 · 넘침 0 · 고아 줄 0'
                       % (tag, m['w'], m['h'], qs[0]['w'] if qs else 0, c['cellMinW'], c['cellMinH'], c['maxTheoryW'], c['cellMinW'] / c['maxTheoryW'] * 100, c['calPad'], c['gridW']))
            else:
                bad('%d %s 이번 달 빈 달 레이아웃 실패: %s' % (w, tag, fails[:5]))
            page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
            page.wait_for_timeout(220)
            page.screenshot(path=os.path.join(OUT, 'empty-%d-%s.png' % (w, 'large' if large else 'normal')))

        # 글자 크게로 두 달 전 빈 달 — 과거 설명 · 말일 빠른 버튼 1개 · CTA 전체 폭
        page.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        page.wait_for_timeout(420)
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(460)
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(460)
        sp = page.evaluate(V14.EMPTY_JS)
        cp = page.evaluate(CELL_JS)
        mp = page.evaluate(CTA_JS)
        le = page.evaluate(VT.LINE_ANALYZE, '#screen')
        lc = page.evaluate(VT.CLIP_CHECK)
        qokp, qmsgp = quicks_ok(sp, sd['pm2'], False, day, 14.0625)
        cokp, cmsgp = cta_full_ok(mp, want_cta, 14.0625)
        shape = square390_ok(cp) if w == 390 else cell320_new_ok(cp)[0]
        if (V14.empty_card_ok(sp, sd['pm2'], False, day, 14.0625) and sp['desc'] == EMPTY_PAST_DESC and qokp and cokp
                and shape and lc['sw'] <= lc['cw'] and not le['orphans'] and not le['mids']):
            ok('%d 글자 크게 두 달 전 빈 달: 과거 설명 그대로 · 빠른 버튼 1개 말일 · 「이번 달 보기」 CTA %.2f×%.0fpx 전체 폭 · 칸 %.2f×%.2fpx · 넘침 0 · 고아 줄 0'
               % (w, mp['w'], mp['h'], cp['cellMinW'], cp['cellMinH']))
        else:
            bad('%d 글자 크게 빈 달 이상: desc %r / quicks %s / cta %s %s (%.2f) / clip %s / orph %s'
                % (w, sp.get('desc'), qmsgp, cokp, cmsgp, mp.get('w', 0), lc, [(o['cls'], o['last']) for o in le['orphans'][:2]]))
        page.evaluate("() => ND.Storage.setFontPref('normal')")

        if not errs and not [u for u in failed if 'favicon' not in u]:
            ok('%d 레이아웃 점검 오류 0' % w)
        else:
            bad('%d 오류: %s %s' % (w, errs[:2], failed[:2]))
        ctx.close()

    # 경계 실측: 320 · 360 · 375 · 376 · 380 · 385(규칙 안) · 386 · 390(규칙 밖)
    bounds = {}
    for w in (320, 360, 375, 376, 380, 385, 386, 390):
        ctx = browser.new_context(viewport={'width': w, 'height': 700}, device_scale_factor=2, locale='ko-KR',
                                  timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        page.goto(BASE + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(700)
        page.evaluate(V14.SEED_EMPTY, {})
        page.wait_for_timeout(600)
        bounds[w] = page.evaluate(CELL_JS)
        ctx.close()
    wfail = {}
    for w, c in bounds.items():
        bok, why = boundary_ok(c, w)
        if not bok:
            wfail[w] = (why, round(c.get('cellMinW', 0), 2), round(c.get('cellMinH', 0), 2), c.get('gridGap'), c.get('calPad'))
    d375_376 = abs(bounds[376]['cellMinW'] - bounds[375]['cellMinW'])
    d385_386 = abs(bounds[386]['cellMinW'] - bounds[385]['cellMinW'])
    if not wfail and d375_376 <= 0.25 and d385_386 <= 0.05 and bounds[385]['cellMinW'] <= 44.06:
        ok('경계 실측(연속): 320 %.2f×%.2f · 360 %.2f×%.2f · 375 %.2f×%.2f(gap %.0fpx) → 376 %.2f×%.2f(gap %.0fpx · 폭차 %.2f) → 380 %.2f×%.2f(gap %.2fpx) → 385 %.2f×%.2f(gap %.2fpx) → 386 %.2f×%.2f(규칙 밖 패딩 2px·gap 2px · 폭차 %.2f) → 390 %.2f×%.2f 정사각형 · 겹침 0 · 넘침 0 · 높이 44 이하'
           % (bounds[320]['cellMinW'], bounds[320]['cellMinH'], bounds[360]['cellMinW'], bounds[360]['cellMinH'],
              bounds[375]['cellMinW'], bounds[375]['cellMinH'], gap_num(bounds[375]),
              bounds[376]['cellMinW'], bounds[376]['cellMinH'], gap_num(bounds[376]), d375_376,
              bounds[380]['cellMinW'], bounds[380]['cellMinH'], gap_num(bounds[380]),
              bounds[385]['cellMinW'], bounds[385]['cellMinH'], gap_num(bounds[385]),
              bounds[386]['cellMinW'], bounds[386]['cellMinH'], d385_386,
              bounds[390]['cellMinW'], bounds[390]['cellMinH']))
    else:
        bad('경계 실측 이상: %s / d375_376 %.3f / d385_386 %.3f' % (wfail, d375_376, d385_386))


# ── 6. dist 단일 파일 (assets 없이) ──────────────────────────────────────────
def dist_checks(browser):
    print('· 6. dist 단일 파일 (assets 없이) — 390 CTA 328px · 320 글자 크게 CTA 264px · 385 44×44')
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
    qexp = V14.expect_quicks(sd, cur, True)
    last_i = len(qexp) - 1
    qkey, _ = qexp[last_i]
    s0 = page.evaluate(V14.EMPTY_JS)
    c0 = page.evaluate(CELL_JS)
    m0 = page.evaluate(CTA_JS)
    qok, qmsg = quicks_ok(s0, cur, True, day, 12.5)
    cok, cmsg = cta_full_ok(m0, 328, 12.5)
    page.click('#month-mood-mini .month-mood__quicks .month-mood__quick >> nth=%d' % last_i)
    page.wait_for_timeout(440)
    page.fill('#modal-root #d-note', 'dist v1.37 빈 달 메모')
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
    m2 = page.evaluate(CTA_JS)
    dl = desc_lines_ok(s0['descLines'])
    cok2, cmsg2 = cta_full_ok(m2, 328, 12.5)
    if (s0['ver'] == '1.37.0' and s0['desc'] == CUR_DESC_NEW and dl[0] and desc_contrast(s0) >= 4.5
            and V14.empty_card_ok(s0, cur, True, day) and qok and cok and square390_ok(c0) and abs(c0['cellMinH'] - 44.56) <= 0.6
            and V14.memo_after_save_ok(m1, cur, True, 1, day, [qkey]) and V14.empty_card_ok(s2, cur, True, day) and cok2
            and not errs and not [u for u in failed if 'favicon' not in u]):
        ok('dist 단일 파일(390): 1.37.0 · CTA %.2f×%.0fpx 전체 폭 · 빠른 버튼 %d개 [%s] · 마지막 버튼 → 저장 → 「메모만 1일」·점 1곳 → 삭제 복귀 · 칸 %.2f×%.2fpx 정사각형 · 오류 0'
           % (m0['w'], m0['h'], len(qexp), qmsg, c0['cellMinW'], c0['cellMinH']))
    else:
        bad('dist 390 이상: ver %s / desc %r / quicks %s / cta %s %s (%.2f) / cells %s / m1 %r / err %s'
            % (s0.get('ver'), s0.get('desc'), qmsg, cok, cmsg, m0.get('w', 0), c0.get('cellMinH'), m1.get('title'), errs[:2]))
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
    m320 = p2.evaluate(CTA_JS)
    qok320, qmsg320 = quicks_ok(s320, sd2['cur'], True, sd2['day'], 14.0625)
    ok320c, why320 = cell320_new_ok(c320)
    cok320, cmsg320 = cta_full_ok(m320, 264, 14.0625)
    if (V14.empty_card_ok(s320, sd2['cur'], True, sd2['day'], 14.0625) and ok320c and qok320 and cok320
            and desc_lines_ok(s320['descLines'])[0] and not e2):
        ok('dist 단일 파일(320 글자 크게): CTA %.2f×%.0fpx 전체 폭(빠른 버튼과 일치) · 칸 %.2f×%.2fpx(높이 44 · gap 1px · 패딩 0) · 빠른 버튼 %d개 각 한 줄·같은 폭 [%s] · 오류 0'
           % (m320['w'], m320['h'], c320['cellMinW'], c320['cellMinH'], len(quicks_info(s320)), qmsg320))
    else:
        bad('dist 320 이상: cta %s %s (%.2f) / cells %s / why %s / q %s / err %s'
            % (cok320, cmsg320, m320.get('w', 0), {k: c320.get(k) for k in ('cellMinW', 'cellMinH', 'inside', 'rowH')}, why320, qmsg320, e2[:2]))
    ctx2.close()

    # dist 경계 385(규칙 안 · gap 2.5px · 44×44) · 376(44×44)
    for w in (376, 385, 386):
        ctx3 = browser.new_context(viewport={'width': w, 'height': 700}, device_scale_factor=2, locale='ko-KR',
                                   timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        p3 = ctx3.new_page()
        p3.goto(dbase + 'noah-daily.html', wait_until='networkidle')
        p3.wait_for_timeout(700)
        p3.evaluate(V14.SEED_EMPTY, {})
        p3.wait_for_timeout(600)
        c3 = p3.evaluate(CELL_JS)
        bok3, why3 = boundary_ok(c3, w)
        if bok3:
            ok('dist 경계 %d: 칸 %.2f×%.2fpx 정사각형 · gap %.2fpx · 패딩 %s' % (w, c3['cellMinW'], c3['cellMinH'], gap_num(c3), c3['calPad']))
        else:
            bad('dist 경계 %d 이상: %s / %.2f×%.2f / gap %.2f' % (w, why3, c3.get('cellMinW', 0), c3.get('cellMinH', 0), gap_num(c3)))
        ctx3.close()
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
    print('1.37.0 빈 달 CTA 전체 폭·375~385px 달력 칸 경계 검증 통과 (%d개)' % len(checks))
