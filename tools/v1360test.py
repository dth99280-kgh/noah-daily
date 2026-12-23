#!/usr/bin/env python3
"""NOAH Daily 1.37.0 신규 검증: 빈 달 빠른 버튼 2개(어제·그제) · 320px 달력 칸 폭 최대화.

확인 항목
  · 정적: 버전 1.37.0 · sw 캐시 noah-daily-v1.37.0-1 · schemaVersion 2 유지(새 저장 필드 0) ·
    logic 변경 0(1.33.0 moodMonthBounds 그대로) ·
    app(이번 달 빈 카드 quicks — 어제·그제(달 안의 지난날만) · 2일이면 어제 하나 · 1일이면 오늘 하나 · 과거 달은 말일 하나 ·
    .month-mood__quicks 래퍼 · 기존 diary-open 재사용 · 새 data-act 0 · 1.35.0 설명·1.34.0 달력/aria 유지) ·
    css(1.37.0 블록 — .month-mood__quicks flex-wrap · .month-mood__quicks .month-mood__quick flex 1 1 auto ·
    @media (max-width: 385px) .mood-cal 좌우 패딩 0 · .mood-cal__dows/.mood-cal__grid column-gap 1px ·
    1.35.0 aspect-ratio auto/min-height var(--tap) 규칙 유지 · 1.37.0 블록에 font-size 0 → px font-size 392쌍 · large 396줄 유지) ·
    docs/v1.37.0.md · README · 레퍼런스 메모 · dist 1.37.0/data URI 93/2,900KB 미만
  · 로직: 실행 중 버전 1.37.0 · schemaVersion 2 · 상태 키 22개 그대로 · moodMonthBounds 그대로 · 새 필드 0
  · 화면(390×844, 시드: 이번 달 빈 달 · 지난달 메모만 1일 · 두 달 전 빈 달 · 세 달 전 기분 1일):
    - 이번 달 빈 달 카드: 빠른 버튼 개수·순서·키·라벨(오늘 3일 이후 어제(12월 22일)·그제(12월 21일) / 2일이면 어제 하나 / 1일이면 오늘 하나) ·
      각 44px↑·한 줄·같은 폭·카드 안·달력 아래 CTA 앞 · 대비 ≥4.5 · 390 달력 칸 44.56×44.56px 정사각형(385px 규칙 밖: 패딩 2px·간격 2px)
    - 빠른 버튼(그제·어제) 각각 → 시트(그날 부제) → 메모 저장 → v1.33.0 메모 카드 「메모만 1일」 → 점 열어 삭제 → 빈 달 카드 복귀(빠른 버튼 복귀)
    - ‹ 두 달 전 빈 달: 과거 설명 그대로 · 빠른 버튼 1개 말일(「10월 31일에 메모 남기기」) → 시트 → 저장 → 「메모만 1일」 → 삭제 → 복귀
  · 다크 대비: 빈 달 카드 감사 0건 · 설명 8.40:1 · 안내 7.62:1 · 빠른 버튼 9.48:1 · 글자 크게(제목 14.0625px · 설명 12.375px · 빠른 버튼 14.0625px)
  · 레이아웃(390×844·320×568, 일반·글자 크게):
    - 390: 칸 44.56px 정사각형 · 빠른 버튼 두 줄 같은 폭·각 44px·글자 한 줄 · 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0
    - 320: 칸 36.84×44.00px(폭 ≥36.5 · 이론치 264÷7=37.71px의 97.7%↑) · column-gap 1px · 달력 좌우 패딩 0 · 격자 264px ·
      행 높이 44 · 겹침 0 · 넘침 0 · 숫자 가운데 0.00px · 빠른 버튼 각 44px·한 줄·같은 폭
    - 경계: 385(44.00×44.00 · 385px 규칙 적용 · gap 2.5px 유동) · 386(44×44 · 규칙 밖 패딩 2px·간격 2px) · 390(44.56×44.56 · 규칙 밖)
  · 날짜 고정: NOAH_FAKE_TODAY=2027-03-01(1일 → 오늘 하나) · 2027-03-02(2일 → 어제 하나) · 2027-03-03(3일 → 둘) 모두 같은 스크립트로 통과
  · dist 단일 파일(assets 없이): 1.37.0 · 390 빠른 버튼 → 메모 저장 → 「메모만 1일」 → 삭제 → 빈 달 카드 · 320 글자 크게 칸 36.84×44 · 오류 0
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
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), '.tmp', 'v1360test')
os.makedirs(OUT, exist_ok=True)
RESEARCH = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'research', 'noah-daily-empty-quick-refs.md')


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
EMPTY_CUR_TITLE = V14.EMPTY_CUR_TITLE
CUR_DESC_NEW = '오늘 기분이나 메모를 남기면 이번 달 기록이 여기에 보여요.'
CUR_DESC_OLD = '오늘 기분을 남기면 이번 달 분포가 여기에 보여요.'
desc_lines_ok = V15.desc_lines_ok
desc_contrast = V15.desc_contrast
square390_ok = V15.square390_ok
CELL_JS = V15.CELL_JS


def cell_num(c, k):
    return c.get(k) if c else None


def quicks_info(s):
    return s.get('quicks') or []


def quicks_ok(s, ym, is_cur, day, fs=12.5):
    """1.37.0 빠른 버튼 목록 검증: 개수·순서·키·라벨·44px↑·한 줄 글자·카드 안·같은 폭·미래 없음."""
    qexp = V14.expect_quicks({'day': day}, ym, is_cur)
    qs = quicks_info(s)
    got = [(q['key'], q['txt']) for q in qs]
    if got != qexp:
        return False, '목록 %s != 기대 %s' % (got, qexp)
    today_key = ym + '-%02d' % day if is_cur else None
    for q in qs:
        if not (q['tag'] == 'BUTTON' and q['type'] == 'button' and q['act'] == 'diary-open'):
            return False, '버튼 태그/act 이상: %s' % q
        if q['h'] < 44 or not q['inside'] or len(q['lines']) != 1:
            return False, '크기/줄 이상: %s' % {k: q[k] for k in ('h', 'inside', 'lines')}
        if abs(q['fs'] - (14.0625 if fs > 13 else 12.5)) > 0.01:
            return False, '글자 크기 %s' % q['fs']
        if not q['key'].startswith(ym + '-') or len(q['key']) != 10:
            return False, '이번 달 날짜 아님: %s' % q['key']
        if is_cur and q['key'] > today_key:
            return False, '미래 날짜: %s > %s' % (q['key'], today_key)
    if len(qs) > 1:
        if len(set(q['key'] for q in qs)) != len(qs):
            return False, '같은 날짜 중복'
        if abs(qs[0]['w'] - qs[1]['w']) > 0.6:
            return False, '두 버튼 폭 다름 %.2f/%.2f' % (qs[0]['w'], qs[1]['w'])
    return True, ' / '.join('%s→%s (%.0f×%.0fpx, %.0fpx)' % (q['txt'], q['key'], q['w'], q['h'], q['fs']) for q in qs)


def cell320_new_ok(c):
    """320 새 규칙: 폭 36.5~37.0(36.84) · 높이 44 · column-gap 1px · 달력 좌우 패딩 0 · 격자 264 · 이론 37.71의 97.7%↑."""
    if not c or c.get('none'):
        return False, '달력 없음'
    w = c['cellMinW']
    theory = c['maxTheoryW']
    conds = {
        'width': 36.7 <= w <= 37.0 and abs(c['cellMaxW'] - w) <= 0.05,
        'height44': abs(c['cellMinH'] - 44) <= 0.6 and abs(c['cellMaxH'] - 44) <= 0.6,
        'btn44': abs(c['btnMinH'] - 44) <= 0.6 and abs(c['btnMaxH'] - 44) <= 0.6,
        'rows44': all(abs(h - 44) <= 0.6 for h in c['rowH']),
        'gap1': c['gridGap'].replace('px', '').split()[-1] == '1',
        'pad0': c['calPad'] == '8px 0px 6px',
        'grid264': abs(c['gridW'] - 264) <= 0.6,
        'theory': abs(theory - 37.71) <= 0.05 and w / theory >= 0.97,
        'overlap0': c['overlap'] == 0,
        'inside': bool(c['inside']),
        'num': c['numOffMax'] <= 1.0,
        'shape': c['shapeOk'] and c['cellMaxH'] > c['cellMaxW'] and theory < 44,
    }
    return all(conds.values()), {k: v for k, v in conds.items() if not v}


def fmt_quicks(s):
    return [(q['key'], q['txt']) for q in quicks_info(s)]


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
            and not any(k in data for k in ('emptyDesc', 'descTone', 'cellTall', 'quicks'))):
        ok('data.js: schemaVersion 2·기존 저장 키 그대로 (새 저장 필드 0)')
    else:
        bad('data.js 저장 키/스키마 이상')

    lg_need = ['moodMonthBounds: function',
               'var hasMood = !!(rec.mood && ND.moodByValue(Number(rec.mood)));',
               'var hasMemo = !!(rec.note && String(rec.note).trim());',
               'if (!hasMood && !hasMemo) return;',
               'moodMonthCompare: function', 'moodMonthStats: function (state, year, month, untilDay)',
               'shiftMonthKey: function', 'setMood: function', 'setNote: function', 'clearLog: function',
               'function relativeDay(key)', 'if (diff === -2) return \'그제\';']
    miss = [x for x in lg_need if x not in logic]
    if not miss and not any(k in logic for k in ('emptyDesc', 'descTone', 'cellTall', 'month-mood__quicks', 'quicks.push')):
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
        "var qDay = Number(q.key.slice(8, 10));",
        'class="btn btn--soft btn--sm month-mood__quick" type="button" data-act="diary-open" data-key="\' + q.key + \'">\' +',
        "(q.rel ? q.rel + '(' + (d.month + 1) + '월 ' + qDay + '일)' : (d.month + 1) + '월 ' + qDay + '일') + '에 메모 남기기</button>';",
        "} ).join('') + '</div>';".replace('} )', '})'),
        # 1.35.0 유지
        '1.35.0: 이번 달 빈 카드 설명도 메모 진입을 함께 안내',
        '<span class="month-mood__empty-desc">' + CUR_DESC_NEW + '</span>',
        EMPTY_PAST_DESC,
        # 1.34.0 유지
        '1.34.0: 진짜 빈 달 카드에도 미니 달력', 'month-mood__quick',
        '(memoN ? \'메모만 \' + memoN + \'일\' : \'기록 없음\')',
        'var hintTxt = (d.total || memoN) ? \'점(•)은 메모만 있는 날 · 날짜를 눌러 보거나 남겨요\' : \'날짜를 눌러 그날 기록을 남겨요\';',
        # 1.33.0~1.28.0 유지
        'if (!d.total && memoOnly) {', 'id="month-mood-memo"', 'month-mood__memo-only',
        'function monthMemoOnlyCount(y, m, last)', 'function monthMoodCalendarHtml', 'function monthMoodMiniHtml',
        "'is-empty is-memo'", 'mood-cal__memo-dot']
    miss = [x for x in app_need if x not in app]
    old_q = 'var qKey = isCur ? (tDay > 1 ? L.addDays(tKey, -1) : tKey) : info.sel'
    if not miss and CUR_DESC_OLD not in app and old_q not in app and app.count('emptyExtra +') >= 2:
        ok('app.js: quicks 목록(어제·그제 · 1일이면 오늘 · 과거 달 말일) + .month-mood__quicks 래퍼 + 기존 diary-open · 옛 qKey 없음 · 1.35.0 설명·1.34.0 달력 유지')
    else:
        bad('app.js 1.37.0 누락/이상: %s / old qKey %s / emptyExtra %d' % (miss, old_q in app, app.count('emptyExtra +')))
    if not any(x in app for x in ('data-act="memo-quick"', 'data-act="quick-memo"', 'data-act="empty-memo"', 'data-act="memo-add"', 'data-act="quick-yesterday"')):
        ok('app.js: 새 data-act 0 — 빠른 버튼·달력 칸 모두 기존 diary-open 재사용')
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
    css_need = ['1.36.0: 빈 달 빠른 버튼 2개(어제·그제) · 320 달력 칸 폭 최대화',
                '.month-mood__quicks { display: flex; flex-wrap: wrap; gap: 6px; }',
                '.month-mood__quicks .month-mood__quick { flex: 1 1 auto; }',
                '.mood-cal { padding-left: 0; padding-right: 0; }',
                '.mood-cal__dows, .mood-cal__grid { column-gap: 1px; }',
                # 1.35.0 유지
                '1.35.0: 빈 달 설명 글자 대비 보정 · 좁은 화면 기분 달력 칸 높이 44px',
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
                '1.28.0: 그 달의 기분 미니 달력']
    miss = [x for x in css_need if x not in css]
    blk = css.split('1.36.0: 빈 달 빠른 버튼 2개(어제·그제) · 320 달력 칸 폭 최대화')[1].split('1.37.0:')[0] if '1.36.0: 빈 달 빠른 버튼 2개(어제·그제) · 320 달력 칸 폭 최대화' in css else ''
    if (not miss and 'font-size' not in blk and blk.count('{') == 5 and blk.count('}') >= 5
            and css.rstrip().endswith('}')):
        ok('style.css: 1.37.0 블록 — .month-mood__quicks 2줄 + @media(max-width:385px) `.mood-cal` 좌우 패딩 0 · column-gap 1px 2줄 (font-size 0 · 파일 끝) · 1.35.0~1.28.0 블록 그대로')
    else:
        bad('style.css 1.37.0 규칙 누락/이상: %s / blk{ %d / font-size %s' % (miss, blk.count('{'), 'font-size' in blk))
    if blk and blk.index('.month-mood__quicks {') < blk.index('@media (max-width: 385px)') and 'column-gap: 1px' in blk:
        ok('style.css: 1.37.0 규칙 순서 — 빠른 버튼 flex 먼저, 385px 달력 칸 조정은 @media 안')
    else:
        bad('style.css 1.37.0 블록 구조 이상')

    doc_path = os.path.join(ROOT, 'docs', 'v1.37.0.md')
    if os.path.exists(doc_path) and os.path.getsize(doc_path) >= 5000:
        dd = open(doc_path, encoding='utf-8').read()
        need_d = ['1.37.0', 'noah-daily-v1.37.0-1', 'month-mood__quicks', 'month-mood__quick', '어제(12월 22일)에 메모 남기기',
                  '그제(12월 21일)에 메모 남기기', '3월 1일에 메모 남기기', '빈 달', '기록 없음',
                  '날짜를 눌러 그날 기록을 남겨요', '이 달 지난날에 기분이나 메모를 남길 수 있어요.', CUR_DESC_NEW,
                  'aspect-ratio: auto', 'min-height: var(--tap)', 'max-width: 385px', 'column-gap', '35.42', '36.84', '37.71',
                  '45.28', '44.56', 'month-mood--memo', 'month-mood-memo', 'month-mood__memo-only', 'monthMemoOnlyCount',
                  '메모만 1일', '메모만 2일', '점(•)은 메모만 있는 날', 'moodMonthBounds', 'hasMemo',
                  '5.76', '7.62', '5.30', '6.87', '6.12', '8.40', 'schemaVersion 2',
                  'v1320test', 'v1330test', 'v1340test', 'v1350test', 'v1360test', '한계']
        if all(x in dd for x in need_d):
            ok('docs/v1.37.0.md: %.1fKB · 빠른 버튼 2개·320 폭 실측·경계·대비·검증 절차·한계' % (os.path.getsize(doc_path) / 1024))
        else:
            bad('docs/v1.37.0.md 내용 부족: %s' % [x for x in need_d if x not in dd])
    else:
        bad('docs/v1.37.0.md 없음/작음')
    if os.path.exists(RESEARCH) and os.path.getsize(RESEARCH) >= 1500:
        rs = open(RESEARCH, encoding='utf-8').read()
        links = re.findall(r'https?://[^\s)]+', rs)
        if (all(x in rs for x in ('어제', '그제', 'column-gap', '385px', '37.71', '36.84', '320')) and len(links) >= 8):
            ok('research/noah-daily-empty-quick-refs.md: 최근 날 바로가기·좁은 달력 여백 레퍼런스 메모 %.1fKB (%d링크)'
               % (os.path.getsize(RESEARCH) / 1024, len(links)))
        else:
            bad('research 레퍼런스 메모 내용 부족 (links %d)' % len(links))
    else:
        bad('research/noah-daily-empty-quick-refs.md 없음/작음')

    if ('1.37.0' in readme and 'docs/v1.37.0.md' in readme and 'docs/v1.35.0.md' in readme
            and 'docs/v1.34.0.md' in readme and CUR_DESC_NEW in readme and 'month-mood__quicks' in readme
            and '어제(12월 22일)에 메모 남기기' in readme and '36.84' in readme
            and 'v1360test.py' in readme and 'verify_live_v1360.py' in readme
            and 'v1350test.py' in readme and 'noah-daily-empty-quick-refs.md' in readme
            and 'noah-daily-empty-polish-refs.md' in readme):
        ok('README.md: 1.37.0·빠른 버튼 2개(어제·그제)·320 36.84px·docs 링크(1.37.0·1.35.0·1.34.0 유지)·테스트 안내 반영')
    else:
        bad('README.md 1.37.0 반영 부족')

    duri = len(re.findall(r'data:image/(?:webp|png|jpeg);base64,', dist))
    dkb = os.path.getsize(dist_path) / 1024
    if (duri == 93 and 2820 < dkb < 2900 and "version: '1.37.0'" in dist
            and '1.36.0: 빈 달 빠른 버튼 2개(어제·그제) · 320 달력 칸 폭 최대화' in dist
            and '.month-mood__quicks { display: flex; flex-wrap: wrap; gap: 6px; }' in dist
            and '.mood-cal__dows, .mood-cal__grid { column-gap: 1px; }' in dist
            and '.mood-cal__cell { aspect-ratio: auto; min-height: var(--tap); }' in dist
            and "'<div class=\"month-mood__quicks\">'" in dist and "rel: '그제'" in dist
            and 'month-mood__quick' in dist and 'month-mood--memo' in dist and HINT_TEXT in dist and EMPTY_HINT in dist):
        ok('dist: %.2fKB(%dB) · data URI %d개(새 이미지 0) · 2,900KB 미만 · 1.37.0 빠른 버튼 2개·320 달력 CSS 포함'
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
  out.quicksInLogic = typeof L.monthQuickKeys;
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
    if len(r['stateKeys']) == 22 and 'logs' in r['stateKeys'] and r['keysAfter'] == r['keysBefore'] and r['quicksInLogic'] == 'undefined':
        ok('상태 키 %d개 그대로(새 저장 필드 0 · logs 그대로) · logic 에 빠른 버튼 목록 없음(화면 계산)' % len(r['stateKeys']))
    else:
        bad('상태 키 이상: %d %s' % (len(r['stateKeys']), r['stateKeys']))
    if (r['empty']['earliest'] is None and r['memoBounds']['earliest'] == r['memoBounds']['pm']
            and r['moodBounds']['earliest'] == r['moodBounds']['pm3'] and r['rel'] == ['어제', '그제', '오늘']):
        ok('moodMonthBounds 그대로(기록 0 null · 메모만·기분 달 포함) · relativeDay 어제/그제/오늘 그대로')
    else:
        bad('moodMonthBounds/relativeDay 이상: %s %s %s %s' % (r['empty'], r['memoBounds'], r['moodBounds'], r['rel']))


# ── 3. 화면 — 390 빠른 버튼 2개·흐름·경계 ────────────────────────────────────
def ui_checks(ctx):
    print('· 3. 화면 — 390 빠른 버튼(어제·그제) · 시트→저장→메모 카드→삭제 복귀 · 과거 달 말일')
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
    qok, qmsg = quicks_ok(s0, cur, True, day)
    if (s0['ver'] == '1.37.0' and s0['month'] == cur_lbl and s0['title'] == EMPTY_CUR_TITLE
            and s0['desc'] == CUR_DESC_NEW and V14.empty_card_ok(s0, cur, True, day) and qok):
        ok('이번 달 빈 달 카드(오늘 %d일): 제목·설명 그대로 · 빠른 버튼 %d개 [%s] · 44px↑·한 줄·같은 폭·카드 안 · CTA 앞 · 달력(버튼 %d · 미래 %d · aria 「%s」)'
           % (day, len(qexp), qmsg, s0['nBtn'], s0['nFut'], s0['calAria']))
    else:
        bad('이번 달 빈 달 카드 이상: title %r / desc %r / quicks %s / ok %s' % (s0.get('title'), s0.get('desc'), fmt_quicks(s0), qmsg))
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

    # 빠른 버튼 각각 → 시트(그날 부제) → 메모 저장 → 메모 카드 「메모만 1일」 → 점 날짜 열기 → 삭제 → 빈 달 카드 복귀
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
        note = 'v1.36 %s 메모' % sub
        page.fill('#modal-root #d-note', note)
        page.click('#modal-root [data-act="diary-save"]')
        page.wait_for_timeout(600)
        m1 = page.evaluate(V13.MEMO_JS)
        no_quick = not page.evaluate("() => !!document.querySelector('#month-mood-mini .month-mood__quick')")
        if V14.memo_after_save_ok(m1, cur, True, 1, day, [qkey]) and no_quick:
            ok('빠른 버튼 %d 「%s」 → 시트 「%s」 → 저장 → 메모 카드 「메모만 1일」·점 1곳(%s) 즉시 전환 · 빠른 버튼 사라짐' % (i, qlabel, sub, qkey))
        else:
            bad('빠른 버튼 %d 저장 전환 이상: title %r / cells %s / aria %r / noQuick %s' % (i, m1.get('title'), m1.get('memoCells'), m1.get('calAria'), no_quick))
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
        qok2, qmsg2 = quicks_ok(s2, cur, True, day)
        if sh1['hasDel'] and val1 == note and V14.empty_card_ok(s2, cur, True, day) and qok2:
            ok('점 날짜(%s) 열기 → 메모 채워짐 → 삭제 → 빈 달 카드 복귀 — 빠른 버튼 %d개 [%s] · 달력 「기록 없음」 aria 복귀' % (qkey, len(quicks_info(s2)), qmsg2))
        else:
            bad('메모 삭제 복귀 이상: hasDel %s / val %r / empty %s / quicks %s' % (sh1.get('hasDel'), val1, s2.get('hasEmpty'), qmsg2))
            all_flow = False
        page.wait_for_timeout(1400)

    # 오늘 칸(aria-current) → 「오늘」 시트 · 빠른 버튼 날짜는 모두 오늘 이전(오늘이 1일이면 오늘 하나)
    page.click('#month-mood-cal button[aria-current="date"]')
    page.wait_for_timeout(440)
    sh3 = page.evaluate(SHEET_JS)
    key3 = page.evaluate("() => (ND.App.ui.modal && ND.App.ui.modal.data && ND.App.ui.modal.data.key) || null")
    page.click('#modal-root [data-act=\"modal-close\"]')
    page.wait_for_timeout(420)
    if sh3['open'] and sh3['sub'] == '오늘' and not sh3['hasDel'] and key3 == sd['T']:
        ok('달력 오늘 칸(aria-current) → 「오늘」 시트(%s) · 빠른 버튼은 미래 없음 — 오늘 키 %s 는 빠른 버튼에 %s' % (key3, sd['T'], '있음(1일)' if sd['day'] == 1 else '없음'))
    else:
        bad('오늘 칸 이상: sub %r / key %r / hasDel %s' % (sh3.get('sub'), key3, sh3.get('hasDel')))

    # ‹ 지난달(메모만 1일) → ‹ 두 달 전 빈 달: 말일 빠른 버튼 1개 → 시트 → 저장 → 메모 카드 → 삭제 복귀
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(500)
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(500)
    p2 = page.evaluate(V14.EMPTY_JS)
    cp2 = page.evaluate(CELL_JS)
    qokp, qmsgp = quicks_ok(p2, pm2, False, day)
    if p2['hasPastId'] and p2['desc'] == EMPTY_PAST_DESC and V14.empty_card_ok(p2, pm2, False, day) and qokp and square390_ok(cp2):
        ok('‹ 두 달 전 빈 달: 과거 설명 그대로 · 빠른 버튼 1개 [%s] · 390 칸 %.2f×%.2fpx 정사각형 · aria 「기록 없음」'
           % (qmsgp, cp2['cellMinW'], cp2['cellMinH']))
    else:
        bad('두 달 전 빈 달 이상: desc %r / quicks %s / cells %s' % (p2.get('desc'), qmsgp, cp2.get('cellMinH')))
    pq_key, _ = V14.expect_quick(sd, pm2, False)
    page.click('#month-mood-mini .month-mood__quick')
    page.wait_for_timeout(440)
    shp = page.evaluate(SHEET_JS)
    keyp = page.evaluate("() => (ND.App.ui.modal && ND.App.ui.modal.data && ND.App.ui.modal.data.key) || null")
    page.fill('#modal-root #d-note', '빈 달 말일에 남긴 메모')
    page.click('#modal-root [data-act="diary-save"]')
    page.wait_for_timeout(600)
    m6 = page.evaluate(V13.MEMO_JS)
    if shp['open'] and keyp == pq_key and not shp['hasDel'] and V14.memo_after_save_ok(m6, pm2, False, 1, day, [pq_key]):
        ok('‹ 두 달 전 빈 달 빠른 버튼 → 시트(%s) → 저장 → 「메모만 1일」·점 1곳 → 즉시 전환' % pq_key)
    else:
        bad('과거 달 빠른 버튼 저장 이상: key %r(기대 %s) / title %r / cells %s' % (keyp, pq_key, m6.get('title'), m6.get('memoCells')))
    page.wait_for_timeout(1400)
    page.click('#month-mood-cal button[data-key="%s"]' % pq_key)
    page.wait_for_timeout(440)
    page.click('#modal-root [data-act="diary-clear"]')
    page.wait_for_timeout(340)
    page.click('#modal-root [data-act="confirm-ok"]')
    page.wait_for_timeout(600)
    p3 = page.evaluate(V14.EMPTY_JS)
    if V14.empty_card_ok(p3, pm2, False, day) and quicks_ok(p3, pm2, False, day)[0]:
        ok('과거 달 말일 메모 삭제 → 빈 달 카드 복귀(빠른 버튼 말일 하나 · 달력 「기록 없음」)')
    else:
        bad('과거 달 복귀 이상: empty %s / quicks %s' % (p3.get('hasEmpty'), fmt_quicks(p3)))
    page.click('#month-mood-mini [data-act="mood-month-next"]')
    page.wait_for_timeout(460)
    page.click('#month-mood-mini [data-act="mood-month-next"]')
    page.wait_for_timeout(460)

    if not errs and not [u for u in failed if 'favicon' not in u] and all_flow:
        ok('빈 달 카드·빠른 버튼 %d개 흐름·과거 달·삭제 복귀 콘솔·페이지·요청 오류 0' % len(qexp))
    else:
        bad('390 흐름 오류: %s %s' % (errs[:2], failed[:2]))
    page.close()


# ── 4. 다크 모드 대비 ────────────────────────────────────────────────────────
def dark_contrast_checks(ctx):
    print('· 4. 화면 — 다크 모드 대비 (빠른 버튼 9.48:1 · 안내 7.62:1 · 설명 8.40:1 · 글자 크게)')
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
        ok('다크 빈 달 핵심 대비: 설명 %.2f:1 · 안내 %.2f:1 · 빠른 버튼(최저) %.2f:1' % (dc, dhc, dqc))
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
    qs2 = quicks_info(s2)
    qfonts = all(abs(q['fs'] - 14.0625) < 0.01 for q in qs2)
    qlines = all(len(q['lines']) == 1 for q in qs2)
    if (not r2['textItems'] and not r2['borderItems'] and abs(s2['titleFs'] - 14.0625) < 0.01
            and abs(s2['hint']['fs'] - 11.8125) < 0.01 and qfonts and qlines
            and desc_contrast(s2) >= 4.5 and dl2[0]):
        ok('다크 글자 크게: 제목 %.4gpx · 안내 %.4gpx · 빠른 버튼 %s%.4gpx ×%d(한 줄) · 설명 대비 %.2f:1 · 두 줄 균형 [%s]'
           % (s2['titleFs'], s2['hint']['fs'], '', qs2[0]['fs'] if qs2 else 0, len(qs2), desc_contrast(s2), dl2[1]))
    else:
        bad('다크 글자 크게 이상: titleFs %s / desc %s / lines %s / qfonts %s / qlines %s' % (s2.get('titleFs'), desc_contrast(s2), dl2[1], qfonts, qlines))
    page.evaluate("() => ND.Storage.setFontPref('normal')")
    if not errs:
        ok('다크 대비 점검 중 콘솔·페이지 오류 0')
    else:
        bad('다크 대비 점검 오류: %s' % errs[:3])
    page.close()


# ── 5. 레이아웃 (390·320 · 글자 크게·일반) + 경계 385/386 ────────────────────
def layout_checks(browser):
    print('· 5. 레이아웃 — 390 정사각형·빠른 버튼 두 줄 / 320 36.84×44 · 385·386 경계 · 글자 크게·일반')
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
        nq = len(V14.expect_quicks(sd, cur, True))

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
            qok, qmsg = quicks_ok(s, cur, True, day, fs)
            qs = quicks_info(s)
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
                fails.append('카드 모양: title %r / desc %r / aria %r / quicks %s' % (s.get('title'), s.get('desc'), s.get('calAria'), fmt_quicks(s)))
            if not qok:
                fails.append('빠른 버튼: %s' % qmsg)
            if not dl[0]:
                fails.append('설명 줄: %s' % dl[1])
            if not hl[0]:
                fails.append('안내 줄: %s' % hl[1])
            if dc is None or dc < 4.5:
                fails.append('설명 대비 %s' % dc)
            # 빠른 버튼 줄 배치: 2개면 390·320에서 두 줄(같은 폭) · 간격 6px
            if len(qs) == 2:
                gap = qs[1]['top'] - (qs[0]['top'] + qs[0]['h'])
                if s.get('quicksRowN') != 2:
                    fails.append('빠른 버튼 줄 수 %s' % s.get('quicksRowN'))
                if abs(gap - 6) > 1.0:
                    fails.append('빠른 버튼 간격 %.2f' % gap)
                if abs(qs[0]['w'] - qs[1]['w']) > 0.6:
                    fails.append('빠른 버튼 폭 %.2f/%.2f' % (qs[0]['w'], qs[1]['w']))
                if w == 390 and abs(qs[0]['w'] - 328) > 1.0:
                    fails.append('390 빠른 버튼 폭 %.2f(기대 328)' % qs[0]['w'])
                if w == 320 and abs(qs[0]['w'] - 264) > 1.0:
                    fails.append('320 빠른 버튼 폭 %.2f(기대 264)' % qs[0]['w'])
            elif s.get('quicksRowN') != 1:
                fails.append('빠른 버튼 1개인데 줄 수 %s' % s.get('quicksRowN'))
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
                    ok('390 %s(이번 달 빈 달): 빠른 버튼 %d개 %s %.0fpx·각 %.0fpx·%s · 칸 %.2f×%.2fpx 정사각형 · 설명 두 줄 [%s] %.2f:1 · 안내 한 줄 · 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0'
                       % (tag, len(qs), ('두 줄 같은 폭' if len(qs) == 2 else '한 줄'), qs[0]['w'] if qs else 0, qs[0]['h'] if qs else 0, ('%.4gpx' % qs[0]['fs']) if qs else '-', c['cellMinW'], c['cellMinH'], dl[1], dc))
                else:
                    ok('320 %s(이번 달 빈 달): 칸 %.2f×%.2fpx (폭 +%.2f · 이론치 %.2fpx의 %.1f%%) · column-gap 1px · 달력 패딩 %s · 격자 %.0fpx · 행 높이 44 · 겹침 0 · 넘침 0 · 숫자 중심 %.2fpx · 빠른 버튼 %d개 각 %.0fpx·한 줄·%s · 고아 줄 0'
                       % (tag, c['cellMinW'], c['cellMinH'], c['cellMinW'] - 35.42, c['maxTheoryW'], c['cellMinW'] / c['maxTheoryW'] * 100,
                          c['calPad'], c['gridW'], c['numOffMax'], len(qs), qs[0]['h'] if qs else 0,
                          ('같은 폭 %.0fpx' % qs[0]['w']) if len(qs) == 2 else '혼자 전체 폭'))
            else:
                bad('%d %s 이번 달 빈 달 레이아웃 실패: %s' % (w, tag, fails[:5]))
            page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
            page.wait_for_timeout(220)
            page.screenshot(path=os.path.join(OUT, 'empty-%d-%s.png' % (w, 'large' if large else 'normal')))

        # 글자 크게로 두 달 전 빈 달 — 과거 설명 그대로 · 빠른 버튼 1개 말일 · 칸 규칙 동일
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
        qokp, qmsgp = quicks_ok(sp, sd['pm2'], False, day, 14.0625)
        shape = square390_ok(cp) if w == 390 else cell320_new_ok(cp)[0]
        if V14.empty_card_ok(sp, sd['pm2'], False, day, 14.0625) and sp['desc'] == EMPTY_PAST_DESC and qokp and shape and lc['sw'] <= lc['cw'] and not le['orphans'] and not le['mids']:
            ok('%d 글자 크게 두 달 전 빈 달: 과거 설명 그대로 · 빠른 버튼 1개 말일 · 칸 %.2f×%.2fpx · 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0'
               % (w, cp['cellMinW'], cp['cellMinH']))
        else:
            bad('%d 글자 크게 빈 달 이상: desc %r / quicks %s / cp %s / clip %s / orph %s'
                % (w, sp.get('desc'), qmsgp, {k: cp.get(k) for k in ('cellMinW', 'cellMinH', 'inside', 'overlap')}, lc, [(o['cls'], o['last']) for o in le['orphans'][:2]]))
        page.evaluate("() => ND.Storage.setFontPref('normal')")

        if not errs and not [u for u in failed if 'favicon' not in u]:
            ok('%d 레이아웃 점검 오류 0' % w)
        else:
            bad('%d 오류: %s %s' % (w, errs[:2], failed[:2]))
        ctx.close()

    # 경계 실측: 360 · 375 · 385(385px 규칙 적용) · 386(규칙 밖) · 390(규칙 밖)
    bounds = {}
    for w in (360, 375, 385, 386, 390):
        ctx = browser.new_context(viewport={'width': w, 'height': 700}, device_scale_factor=2, locale='ko-KR',
                                  timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        page.goto(BASE + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(700)
        page.evaluate(V14.SEED_EMPTY, {})
        page.wait_for_timeout(600)
        bounds[w] = page.evaluate(CELL_JS)
        ctx.close()
    b360, b375, b385, b386, b390 = (bounds[k] for k in (360, 375, 385, 386, 390))
    in_rule = lambda c: c['calPad'] == '8px 0px 6px'
    out_rule = lambda c: c['calPad'] == '8px 2px 6px' and c['gridGap'] == '2px'
    if (in_rule(b360) and in_rule(b375) and in_rule(b385) and out_rule(b386) and out_rule(b390)
            and b360['gridGap'] == '2px 1px' and b375['gridGap'] == '2px 1px' and b385['gridGap'] == '2px 2.5px'
            and abs(b360['cellMinW'] - 42.56) <= 0.1 and abs(b375['cellMinW'] - 43.84) <= 0.1
            and abs(b385['cellMinW'] - 44.0) <= 0.05 and abs(b385['cellMinH'] - 44.0) <= 0.05
            and abs(b386['cellMinW'] - 44) <= 0.05 and abs(b386['cellMinH'] - 44) <= 0.05
            and abs(b390['cellMinW'] - 44.56) <= 0.05 and abs(b390['cellMinH'] - 44.56) <= 0.05
            and all(c['overlap'] == 0 and c['inside'] for c in bounds.values())):
        ok('경계 실측: 360 %.2f×%.2f · 375 %.2f×%.2f · 385 %.2f×%.2f(385px 규칙 적용: 패딩 0 · gap 2.5px) · 386 %.2f×%.2f · 390 %.2f×%.2f(규칙 밖: 패딩 2 · gap 2) · 높이 44 유지 · 겹침 0 · 넘침 0'
           % (b360['cellMinW'], b360['cellMinH'], b375['cellMinW'], b375['cellMinH'], b385['cellMinW'], b385['cellMinH'],
              b386['cellMinW'], b386['cellMinH'], b390['cellMinW'], b390['cellMinH']))
    else:
        bad('경계 실측 이상: %s' % {k: (round(c['cellMinW'], 2), round(c['cellMinH'], 2), c['calPad'], c['gridGap'], c['overlap'], c['inside']) for k, c in bounds.items()})


# ── 6. dist 단일 파일 (assets 없이) ──────────────────────────────────────────
def dist_checks(browser):
    print('· 6. dist 단일 파일 (assets 없이) — 390 빠른 버튼 2개 · 320 글자 크게 36.84×44')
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
    qok, qmsg = quicks_ok(s0, cur, True, day, 12.5)
    page.click('#month-mood-mini .month-mood__quicks .month-mood__quick >> nth=%d' % last_i)
    page.wait_for_timeout(440)
    page.fill('#modal-root #d-note', 'dist v1.36 빈 달 메모')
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
            and V14.empty_card_ok(s0, cur, True, day) and qok and square390_ok(c0) and abs(c0['cellMinH'] - 44.56) <= 0.6
            and V14.memo_after_save_ok(m1, cur, True, 1, day, [qkey]) and V14.empty_card_ok(s2, cur, True, day)
            and not errs and not [u for u in failed if 'favicon' not in u]):
        ok('dist 단일 파일(390): 1.37.0 · 빠른 버튼 %d개 [%s] · 마지막 버튼 → 저장 → 「메모만 1일」·점 1곳 → 삭제 복귀 · 칸 %.2f×%.2fpx 정사각형 · 오류 0'
           % (len(qexp), qmsg, c0['cellMinW'], c0['cellMinH']))
    else:
        bad('dist 390 이상: ver %s / desc %r / quicks %s / cells %s / m1 %r / err %s' % (s0.get('ver'), s0.get('desc'), qmsg, c0.get('cellMinH'), m1.get('title'), errs[:2]))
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
    qok320, qmsg320 = quicks_ok(s320, sd2['cur'], True, sd2['day'], 14.0625)
    ok320, why320 = cell320_new_ok(c320)
    if (V14.empty_card_ok(s320, sd2['cur'], True, sd2['day'], 14.0625) and ok320 and qok320
            and desc_lines_ok(s320['descLines'])[0] and not e2):
        ok('dist 단일 파일(320 글자 크게): 칸 %.2f×%.2fpx(높이 44 · gap 1px · 패딩 0) · 빠른 버튼 %d개 각 한 줄·같은 폭 [%s] · 설명 두 줄 균형 · 오류 0'
           % (c320['cellMinW'], c320['cellMinH'], len(quicks_info(s320)), qmsg320))
    else:
        bad('dist 320 이상: cells %s / why %s / desc %r / q %s / err %s' % ({k: c320.get(k) for k in ('cellMinW', 'cellMinH', 'inside', 'rowH')}, why320, s320.get('desc'), qmsg320, e2[:2]))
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
    print('1.37.0 빈 달 빠른 버튼 2개·320 달력 칸 폭 최대화 검증 통과 (%d개)' % len(checks))
