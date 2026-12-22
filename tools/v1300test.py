#!/usr/bin/env python3
"""NOAH Daily 1.30.0 신규 검증: 빈 날 기록 추가 · 상단 바에 가리지 않는 스크롤 여백.

확인 항목
  · 정적: 버전 1.30.0 · sw 캐시 noah-daily-v1.30.0-1 · schemaVersion 2 유지(새 저장 필드 0) · logic 변경 0 ·
    app(monthMoodCalendarHtml — 기록 있는 날 「… · 기록 보기」 버튼 그대로 · 기록 없는 지난날·오늘은 「… · 기록 추가」 버튼
    (data-act=diary-open · data-mood="" · 오늘 aria-current=date) · 미래 날은 is-future span(aria-hidden, 버튼 아님) ·
    안내 문구 「점(•)은 메모만 있는 날 · 날짜를 눌러 보거나 남겨요」) ·
    css(1.30.0 블록 — .mood-cal__cell.is-future · .topbar 불투명 · #month-mood-mini·달력 버튼 scroll-margin-top 88/94px) ·
    px font-size 전부 html[data-font="large"] ×1.125 짝(392쌍 유지) · 1.29.0~1.24.0 블록 유지 ·
    docs 1.30.0 · README · 레퍼런스 메모 · dist 1.30.0/data URI 93/2,900KB 미만
  · 로직(변경 0 확인): 실행 중 버전 1.30.0 · schemaVersion 2 · 새 저장 필드 없음 ·
    빈 날에 기존 Logic.setMood/setNote로 새 기록이 생기고 moodMonthStats·moodByValue가 그대로 반영 · 잘못된 값(0·6·9) 무시
  · 화면(390×844):
    - 이번 달 칸별 태그·data-act·data-key·aria-label·aria-current·aria-hidden·tabIndex 대조(기록 7일 「기록 보기」 버튼 ·
      기록 없는 지난날 15칸 「기록 추가」 버튼 · 미래 9칸 is-future span) · 390 버튼 최소 44.56px(빈 날 버튼 포함) · 안내 문구
    - 빈 날(12월 5일) 탭 → 「기분과 한 줄 일기」 시트: 기분 선택 없음 · 메모 빈칸 · 5개 기분 버튼 data-key=그 날짜 ·
      기분 「좋음」 고르고 메모 저장 → 그 날짜 로그에 기분 4·메모 · 토스트 · 달력 칸이 채운 버튼(12월 5일 · 좋음 · 기록 보기)·
      색·이모지·data-total 8·요약 aria 갱신 · 다시 열면 기분·메모 유지
    - 일기만 있는 날(12월 14일) 탭 → 메모 「일기만 있는 날」이 채워진 채로 열림(기분 없음) → 기분 없이 메모만 고쳐 저장해도
      칸은 기록 추가 버튼 그대로(data-mood="") · 메모만 있는 빈 날에 메모만 새로 저장(12월 6일) → 로그 note만 생김
    - 기록 있는 날(12월 18일) 수정 유지: 메모 고쳐 저장 → 그 날짜만 바뀌고 새로 만든 12월 5일 기록 유지
    - 오늘 칸에 기분 기록이 없을 때: today 칸이 「기록 추가」 버튼 + aria-current="date" → 탭 → 기분 저장 → 채운 버튼
    - 키보드: ‹ 다음 Tab → 12월 1일 「기록 추가」 버튼(:focus-visible) · Enter로 그 날짜 시트
    - ‹ 지난달: 30칸 모두 버튼(미래 칸 0 · 11월 7일 일기만 있는 날도 「기록 추가」) · 빈 날(11월 10일) 탭 → 저장 → 그 달 채운 버튼 ·
      「이번 달 보기」 복귀 · 잘못된 기분 값(9) 날은 기록 추가 버튼 · 기록 없는 달·기분 0은 달력 없음
    - 다크 대비: 기록(이번 달·지난달·글자 크게) + 빈 날에서 연 시트 — 글자·테두리 4.5:1 미만 0 · 미래 칸은 투명 배경(감사 제외) ·
      달력 최소 대비 유지
  · 상단 여백(390×844·320×568, 일반·글자 크게):
    - #month-mood-mini·달력 버튼 scroll-margin-top 88px(글자 크게 94px) — 상단 바 높이(72.7/78.5px)보다 큼(15~16px 여유) · 상단 바 불투명
    - #month-mood-mini scrollIntoView(block:start) → 섹션 top ≈ scroll-margin-top · 제목(h2)과 상단 바 겹침 0 ·
      상단 바 아래 여백(gap) ≥ 8px · h2가 화면 안 · 넘침 0
    - 아래로 끝까지 스크롤한 뒤 달력 날짜 버튼에 초점(.focus()) → 초점 요소가 상단 바 아래(>= topbar.bottom + 8)에 보임 (WCAG 2.4.11)
    - 320 글자 크게: 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 달력 버튼 35.42px(물리 한계 기록) · 안내 문구 줄바꿈 정상
  · dist 단일 파일(assets 없이): 1.30.0 · 빈 날 버튼 탭 → 시트 → 기분·메모 저장 → 달력 채움 · 기록 있는 날은 보기 · 오류 0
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
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v1300test')
os.makedirs(OUT, exist_ok=True)
RESEARCH = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'research', 'noah-daily-empty-day-add-refs.md')


def _load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, 'tools', fname))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


VT = _load('v1230test', 'v1230test.py')
V7 = _load('v1270test', 'v1270test.py')
V8 = _load('v1280test', 'v1280test.py')
V9 = _load('v1290test', 'v1290test.py')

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


SEED_UI = V7.SEED_UI
SEED_EMPTY_MONTH = V7.SEED_EMPTY_MONTH
SEED_NO_MOOD = V7.SEED_NO_MOOD
SEED_INVALID = V8.SEED_INVALID

HINT_TEXT = '점(•)은 메모만 있는 날 · 날짜를 눌러 보거나 남겨요'
TAP_PROBE_JS = V9.TAP_PROBE_JS
MODAL_JS = V9.MODAL_JS
verify_tap = V9.verify_tap
check_modal = V9.check_modal
hint_contrast = V9.hint_contrast

# ── 화면 JS: 칸별 is-future·배경·그림자·커서 (1.30.0 추가 확인) ────────────────
ADD_JS = r"""() => {
  const cal = document.querySelector('#month-mood-cal');
  if (!cal) return {none: true};
  const T = ND.Logic.todayKey();
  const cells = Array.from(cal.querySelector('.mood-cal__grid').children).filter(c => c.getAttribute('data-day'));
  return {
    T: T,
    cells: cells.map(c => {
      const cs = getComputedStyle(c), r = c.getBoundingClientRect();
      return {
        d: Number(c.getAttribute('data-day')), key: c.getAttribute('data-key'), tag: c.tagName,
        future: c.classList.contains('is-future'), empty: c.classList.contains('is-empty'), filled: c.classList.contains('is-filled'),
        memo: c.classList.contains('is-memo'), dot: !!c.querySelector('.mood-cal__memo-dot'),
        today: c.classList.contains('is-today'), act: c.getAttribute('data-act'), aria: c.getAttribute('aria-label'),
        ariaCurrent: c.getAttribute('aria-current'), hidden: c.getAttribute('aria-hidden'), ti: c.tabIndex,
        bg: cs.backgroundColor, shadow: cs.boxShadow, cursor: cs.cursor, w: r.width, h: r.height
      };
    })
  };
}"""

# ── 화면 JS: 상단 바 · 섹션 제목 · scroll-margin-top ─────────────────────────
TOP_JS = r"""() => {
  const tb = document.querySelector('.topbar');
  const sec = document.getElementById('month-mood-mini');
  const h2 = sec ? sec.querySelector('.section-head h2') : null;
  if (!tb || !sec || !h2) return {none: true};
  const csTb = getComputedStyle(tb);
  const csSec = getComputedStyle(sec);
  const br = tb.getBoundingClientRect(), hr = h2.getBoundingClientRect(), sr = sec.getBoundingClientRect();
  const head = sec.querySelector('.section-head');
  const hdr = head.getBoundingClientRect();
  return {
    scrollMarginTop: parseFloat(csSec.scrollMarginTop) || 0,
    tbBg: csTb.backgroundColor, tbBgImg: csTb.backgroundImage,
    scrollY: window.scrollY, vw: window.innerWidth, vh: window.innerHeight,
    topbar: {top: br.top, bottom: br.bottom, h: br.height},
    sec: {top: sr.top, bottom: sr.bottom},
    head: {top: hdr.top, bottom: hdr.bottom, h: hdr.height},
    h2: {top: hr.top, bottom: hr.bottom, h: hr.height, left: hr.left, right: hr.right, fs: parseFloat(getComputedStyle(h2).fontSize)},
    gapSec: sr.top - br.bottom, gapH2: hr.top - br.bottom,
    overlap: !(hr.left >= br.right || hr.right <= br.left || hr.top >= br.bottom || hr.bottom <= br.top),
    h2InView: hr.top >= 0 && hr.bottom <= window.innerHeight && hr.left >= 0 && hr.right <= window.innerWidth
  };
}"""

FOCUS_JS = r"""() => {
  const el = document.activeElement, tb = document.querySelector('.topbar');
  if (!el || el === document.body || !tb) return null;
  const r = el.getBoundingClientRect(), t = tb.getBoundingClientRect(), cs = getComputedStyle(el);
  return {
    tag: el.tagName, act: el.getAttribute('data-act'), key: el.getAttribute('data-key'), day: el.getAttribute('data-day'),
    top: r.top, bottom: r.bottom, tbTop: t.top, tbBottom: t.bottom,
    obscured: !(r.bottom <= t.top || r.top >= t.bottom), outlineStyle: cs.outlineStyle, outlineWidth: parseFloat(cs.outlineWidth)
  };
}"""


def fmt_fails(r):
    return VT._fmt_fails(r)


def cell_by_key(a, key):
    return next((c for c in a['cells'] if c['key'] == key), None)


def parse_rgb(s):
    return V9.parse_rgb(s)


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

    if "version: '1.35.0'" in data:
        ok('앱 버전 1.35.0')
    else:
        bad('data.js 버전이 1.35.0이 아님')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.35.0-1':
        ok('서비스워커 캐시 noah-daily-v1.35.0-1')
    else:
        bad('서비스워커 캐시 이상: %s' % (m.group(1) if m else '없음'))
    if ('schemaVersion: 2' in data and "storageKey: 'noah-daily.state.v1'" in data
            and "backupKey: 'noah-daily.backup.v1'" in data and "backupMetaKey: 'noah-daily.backup-meta.v1'" in data
            and "fontKey: 'noah-daily.font.v1'" in data):
        ok('data.js: schemaVersion 2·기존 저장 키 그대로 (새 저장 필드 0)')
    else:
        bad('data.js 저장 키/스키마 이상')
    if not any(k in data for k in ('emptyAdd', 'emptyDay', 'addRefs', 'moodCal', 'calendarAdd')):
        ok('data.js: 1.35.0에서 기본 상태·설정 필드 추가 없음 (빈 날 기록은 기존 logs·diary-open 재사용)')
    else:
        bad('data.js 에 1.35.0 저장 필드가 생김')
    if all(x in logic for x in ('moodMonthCompare: function', 'moodMonthStats: function (state, year, month, untilDay)',
                                'moodMonthBounds: function', 'shiftMonthKey: function', 'moodRangeStats: function',
                                'setMood: function', 'setNote: function', 'clearLog: function')) \
            and not any(k in logic for k in ('emptyAdd', 'emptyDay', 'record-add', 'addRefs')):
        ok('logic.js: 1.35.0 로직 변경 0 (빈 날 기록은 기존 setMood·setNote·diary-open·state.logs 그대로)')
    else:
        bad('logic.js 기존 함수 누락/이상')

    app_need = ['function monthMoodCalendarHtml',
                "' · 기록 보기'", 'aria-current="date"', 'role="group"',
                "var addLbl = (m + 1) + '월 ' + day + '일 · ' + (memo ? '메모 있음 · 기록 보기' : '기록 추가');",
                'else if (key <= today) {', 'is-empty is-memo', 'mood-cal__memo-dot', 'var hasRec =', 'hasRec ? ' ,
                "' aria-label=\"' + esc(addLbl) + '\"' + cur + '>' + inner + '</button>'",
                "is-future\" data-day=\"' + day + '\" data-key=\"' + key + '\" data-mood=\"\" aria-hidden=\"true\"",
                '점(•)은 메모만 있는 날 · 날짜를 눌러 보거나 남겨요',
                'mo.label', 'data-act="diary-open"']
    miss = [x for x in app_need if x not in app]
    if not miss:
        ok('app.js: 빈 날(지난날·오늘) 「기록 추가」 버튼(aria-label 「… · 기록 추가」 · data-mood="" · 오늘 aria-current) · '
           '미래 날 is-future span aria-hidden · 새 안내 문구')
    else:
        bad('app.js 1.35.0 누락: %s' % miss)
    if '기록이 있는 날을 누르면 그날 기록이 열려요' not in app:
        ok('app.js: 1.29.0 안내 문구는 새 문구로 교체됨')
    else:
        bad('app.js 에 1.29.0 안내 문구가 남음')

    # CSS: px font-size 규칙 전부 html[data-font="large"] ×1.125 짝 (1.29.0과 같은 392쌍 유지)
    css_no_large = '\n'.join(ln for ln in css.split('\n') if not ln.strip().startswith('html[data-font="large"]'))
    orig = re.findall(r'(?<![0-9.])font-size:\s*([0-9.]+)px', re.sub(r'/\*.*?\*/', '', css_no_large, flags=re.S))
    large = re.findall(r'font-size:\s*([0-9.]+)px', '\n'.join(
        ln for ln in css.split('\n') if ln.strip().startswith('html[data-font="large"]')))
    expect = sorted('%g' % round(float(v) * 1.125, 4) for v in orig)
    got = sorted('%g' % float(v) for v in large)
    if len(orig) == 392 and expect == got:
        ok('style.css: px font-size %d개 규칙 전부 html[data-font="large"] ×1.125 짝(값 일치 %d개) — 1.35.0 새 글자 크기 규칙 0'
           % (len(orig), len(large)))
    else:
        bad('style.css 글자 크게 짝 이상: 원본 %d / 큰 %d / 차이 %s' % (len(orig), len(large), sorted(set(expect) ^ set(got))[:6]))
    css_need = ['1.30.0: 빈 날 기록 추가 · 상단 바에 가리지 않는 스크롤 여백',
                '.mood-cal__cell.is-future { background: transparent; box-shadow: inset 0 0 0 1px var(--line); }',
                '.topbar { background: var(--bg); }',
                '#month-mood-mini, button.mood-cal__cell { scroll-margin-top: 88px; }',
                'html[data-font="large"] #month-mood-mini, html[data-font="large"] button.mood-cal__cell { scroll-margin-top: 94px; }',
                # 1.29.0·1.28.0 규칙 유지
                '1.29.0: 기분 달력 날짜 칸 누르기 — 기록 있는 날 버튼 · 터치 영역 키우기',
                '.mood-cal { gap: 3px; padding: 8px 2px 6px; }',
                'button.mood-cal__cell:focus-visible { outline: 2.5px solid var(--brand-ink); outline-offset: 2px; border-radius: 10px; }',
                '.mood-cal__hint { display: block; text-align: center; font-size: 10.5px;',
                'html[data-font="large"] .mood-cal__hint { font-size: 11.8125px; }',
                '1.28.0: 그 달의 기분 미니 달력']
    miss = [x for x in css_need if x not in css]
    if not miss:
        ok('style.css: 1.30.0 블록(미래 칸 투명+테두리 · 불투명 상단 바 · #month-mood-mini·달력 버튼 scroll-margin-top 88/94px) + 1.29.0·1.28.0 블록 그대로 유지')
    else:
        bad('style.css 1.30.0 규칙 누락: %s' % miss)
    if ('1.27.0: 과거 달 하루 기록 타임라인 · 전달 대비 기분 변화 한 줄' in css
            and '1.26.0: 기록 탭 월 이동 기분 요약' in css and '1.25.0: 기록 탭 기분 필터' in css
            and '1.24.0: 글자 크기 선택' in css):
        ok('style.css: 1.27.0·1.26.0·1.25.0·1.24.0 블록 유지')
    else:
        bad('style.css 기존 블록 유실')

    doc_path = os.path.join(ROOT, 'docs', 'v1.30.0.md')
    if os.path.exists(doc_path) and os.path.getsize(doc_path) >= 5000:
        dd = open(doc_path, encoding='utf-8').read()
        need_d = ['1.30.0', 'noah-daily-v1.30.0-1', '기록 추가', 'aria-label', 'is-future', 'diary-open',
                  'scroll-margin-top', '88px', '94px', '2.4.11', '320', 'monthMoodCalendarHtml',
                  'schemaVersion 2', 'v1300test', '한계']
        if all(x in dd for x in need_d):
            ok('docs/v1.30.0.md: %.1fKB · 빈 날 기록 추가·미래 칸·scroll-margin-top·검증 절차·한계' % (os.path.getsize(doc_path) / 1024))
        else:
            bad('docs/v1.30.0.md 내용 부족: %s' % [x for x in need_d if x not in dd])
    else:
        bad('docs/v1.30.0.md 없음/작음')
    if os.path.exists(RESEARCH) and os.path.getsize(RESEARCH) >= 1500:
        rs = open(RESEARCH, encoding='utf-8').read()
        links = re.findall(r'https?://[^\s)]+', rs)
        if '빈 날' in rs and ('scroll-margin' in rs or 'scroll-padding' in rs) and '기록 추가' in rs and len(links) >= 5:
            ok('research/noah-daily-empty-day-add-refs.md: 빈 날 기록 추가·스크롤 여백 레퍼런스 메모 %.1fKB (%d링크)'
               % (os.path.getsize(RESEARCH) / 1024, len(links)))
        else:
            bad('research 레퍼런스 메모 내용 부족')
    else:
        bad('research/noah-daily-empty-day-add-refs.md 없음/작음')

    if ('1.30.0' in readme and '빈 날' in readme and '기록 추가' in readme
            and 'docs/v1.30.0.md' in readme and 'docs/v1.29.0.md' in readme
            and 'v1300test.py' in readme and 'verify_live_v1300.py' in readme):
        ok('README.md: 1.30.0·빈 날 기록 추가·scroll-margin-top·docs 링크(1.30.0·1.29.0 유지)·테스트 안내 반영')
    else:
        bad('README.md 1.30.0 반영 부족')

    duri = len(re.findall(r'data:image/(?:webp|png|jpeg);base64,', dist))
    dkb = os.path.getsize(dist_path) / 1024
    if (duri == 93 and 2820 < dkb < 2900 and "version: '1.35.0'" in dist
            and '점(•)은 메모만 있는 날 · 날짜를 눌러 보거나 남겨요' in dist and "'메모 있음 · 기록 보기'" in dist
            and 'mood-cal__memo-dot' in dist and 'is-future' in dist and 'scroll-margin-top: 88px' in dist):
        ok('dist: %.2fKB · data URI %d개(새 이미지 0) · 2,900KB 미만 · 1.35.0 빈 날 기록 추가·메모 점·scroll-margin-top 포함' % (dkb, duri))
    else:
        bad('dist 용량/내용 이상: %.2fKB · dataURI %d' % (dkb, duri))
    if 'import-file' in index and 'js/logic.js' in index and 'js/app.js' in index:
        ok('index.html: 기존 스크립트 구성 그대로')
    else:
        bad('index.html 스크립트 구성 이상')


# ── 2. 로직 검증 (변경 0 확인 · 기존 함수로 빈 날 기록) ───────────────────────
LOGIC_JS = r"""() => {
  const L = ND.Logic, T = L.todayKey();
  const st = ND.createState();
  const out = {
    version: ND.APP.version, schema: ND.APP.schemaVersion,
    stateKeys: Object.keys(st).sort(), settingsKeys: Object.keys(st.settings).sort(),
  };
  const cur = T.slice(0, 7);
  const day = L.parseKey(T).getDate();
  let emptyKey = null;
  for (let d = 1; d < day; d++) { const k = cur + '-' + (d < 10 ? '0' : '') + d; if (!st.logs[k]) { emptyKey = k; break; } }
  out.emptyKey = emptyKey;
  const before = L.moodMonthStats(st);
  out.before = {total: before.total, average: before.average};
  /* 빈 날에 기존 setMood·setNote로 새 기록 */
  L.setMood(st, emptyKey, 4);
  out.afterMood = {mood: st.logs[emptyKey].mood, note: st.logs[emptyKey].note};
  L.setNote(st, emptyKey, '빈 날에 남긴 첫 메모');
  const mid = L.moodMonthStats(st);
  out.after = {total: mid.total, average: mid.average, top: mid.top ? mid.top.value : null, note: st.logs[emptyKey].note};
  /* 잘못된 기분 값(9)은 저장은 되지만 라벨이 없어 달력·통계에서 빈 칸(기존 규칙 그대로) */
  L.setMood(st, cur + '-01', 9);
  out.invalidStored = st.logs[cur + '-01'] ? st.logs[cur + '-01'].mood : null;
  out.invalidLabel = ND.moodByValue(9) ? ND.moodByValue(9).label : null;
  out.totalAfterInvalid = L.moodMonthStats(st).total;
  delete st.logs[cur + '-01'];
  /* 기존 기록 삭제(clearLog)는 그대로 */
  L.clearLog(st, emptyKey);
  out.afterClear = {has: !!st.logs[emptyKey], total: L.moodMonthStats(st).total};
  return out;
}"""


def logic_checks(page):
    print('· 2. 로직 — 1.30.0 변경 0 (기존 setMood·setNote로 빈 날 기록 · 새 저장 필드 0)')
    r = page.evaluate(LOGIC_JS)
    if r['version'] == '1.35.0' and r['schema'] == 2:
        ok('실행 중 앱 버전 1.35.0 · schemaVersion 2')
    else:
        bad('버전/스키마 이상: %s / %s' % (r['version'], r['schema']))
    want_keys = ['achievements', 'app', 'createdAt', 'focusLog', 'goals', 'habitLog', 'habits', 'inventory', 'ledger',
                 'logs', 'meta', 'occurrences', 'onboarded', 'outfitPresets', 'profile', 'progress', 'roomPresets',
                 'routinePacks', 'schemaVersion', 'settings', 'tasks', 'updatedAt']
    if sorted(r['stateKeys']) == want_keys and 'moodCal' not in r['stateKeys'] and 'emptyAdd' not in r['stateKeys']:
        ok('상태 키 그대로 %d개 — 새 저장 필드 0 (%s)' % (len(r['stateKeys']), ', '.join(r['stateKeys'])))
    else:
        bad('상태 키 변화: %s' % r['stateKeys'])
    if r['before'] == {'total': 0, 'average': 0} and r['afterMood'] == {'mood': 4, 'note': ''} \
            and r['after']['total'] == 1 and r['after']['average'] == 4.0 and r['after']['note'] == '빈 날에 남긴 첫 메모':
        ok('빈 날(%s)에 기존 Logic.setMood(4)·setNote로 새 기록 → moodMonthStats 1일·평균 4.0·메모 저장 그대로 (logic 변경 0)'
           % r['emptyKey'])
    else:
        bad('빈 날 기록 로직 이상: %s' % {k: r[k] for k in ('before', 'afterMood', 'after')})
    if r['invalidStored'] == 9 and r['invalidLabel'] is None and r['totalAfterInvalid'] == 0 and r['afterClear'] == {'has': False, 'total': 0}:
        ok('잘못된 기분 값(9)은 라벨 없음 → 달력 빈 칸·통계 제외 그대로 · clearLog로 삭제 그대로')
    else:
        bad('잘못된 값/삭제 처리 이상: %s %s %s %s' % (r['invalidStored'], r['invalidLabel'], r['totalAfterInvalid'], r['afterClear']))


# ── 3. 화면 — 빈 날 기록 추가 (390×844) ─────────────────────────────────────
def add_ui_checks(ctx):
    print('· 3. 화면 — 빈 날·일기만 있는 날 기록 추가 · 기록 있는 날 보기 유지 · 달 이동')
    page = ctx.new_page()
    errs, failed = [], []
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('requestfailed', lambda r: failed.append(r.url))
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(SEED_UI, {})
    page.wait_for_timeout(600)
    sd = page.evaluate('() => window.__seed')
    cur, day, pm = sd['cur'], sd['day'], sd['pm']
    pm_lbl = pm[:4] + '년 ' + str(int(pm[5:7])) + '월'
    pad = lambda n: ('0' if n < 10 else '') + str(n)
    last_day = page.evaluate('(m) => new Date(Number(m.slice(0, 4)), Number(m.slice(5, 7)), 0).getDate()', cur)

    # (1) 이번 달: 칸별 태그·속성·크기·안내 문구
    r0 = page.evaluate(V8.PROBE_JS)
    e0 = V8.verify_calendar(r0, sd, 'cur')
    t0 = page.evaluate(TAP_PROBE_JS)
    te0 = verify_tap(t0, 'cur')
    a0 = page.evaluate(ADD_JS)
    if not e0 and not te0:
        ok('이번 달 달력: 7열 %d칸 · 기록 있는 날 %d일 「기록 보기」 버튼 · 기록 없는 지난날 %d칸 「기록 추가」 버튼 · 미래 %d칸 span'
           % (t0['n'], sum(1 for c in a0['cells'] if c['filled']), sum(1 for c in a0['cells'] if c['tag'] == 'BUTTON' and c['empty']),
              sum(1 for c in a0['cells'] if c['tag'] == 'SPAN')))
    else:
        bad('이번 달 달력 마크업 이상: %s %s' % (e0[:3], te0[:4]))
    exp_fill = sum(1 for c in a0['cells'] if c['filled'])
    exp_add = sum(1 for c in a0['cells'] if c['empty'] and c['tag'] == 'BUTTON')
    exp_fut = sum(1 for c in a0['cells'] if c['tag'] == 'SPAN')
    want_add = sum(1 for c in a0['cells'] if c['key'] <= sd['T'] and not c['filled'])
    want_fut = sum(1 for c in a0['cells'] if c['key'] > sd['T'])
    if exp_add == want_add and exp_fut == want_fut and exp_fill == r0['cal']['filledCount'] \
            and t0['btnN'] == exp_fill + exp_add and a0['cells']:
        ok('칸 분류: 채운 버튼 %d + 기록 추가 버튼 %d = 버튼 %d개 · 미래 span %d칸 (오늘 %s, 기분 기록 7일)'
           % (exp_fill, exp_add, t0['btnN'], exp_fut, sd['T'][5:]))
    else:
        bad('칸 분류 이상: fill %d add %d fut %d want %d/%d btn %d' % (exp_fill, exp_add, exp_fut, want_add, want_fut, t0['btnN']))

    # 빈 날 버튼 샘플: 12월 5일 (기록 없음) · 12월 14일 (일기만 있는 날)
    k5, k14 = cur + '-05', cur + '-14'
    c5, c14 = cell_by_key(a0, k5), cell_by_key(a0, k14)
    add_ok = True
    for c, key in ((c5, k5), (c14, k14)):
        want_aria = '%d월 %s일 · %s' % (int(key[5:7]), int(key[8:10]), '메모 있음 · 기록 보기' if key == k14 else '기록 추가')
        if not c or c['tag'] != 'BUTTON' or c['act'] != 'diary-open' or c['filled'] or not c['empty'] or c['future'] \
                or c['aria'] != want_aria or c['ariaCurrent'] is not None \
                or c['hidden'] is not None or c['ti'] != 0 or c['cursor'] != 'pointer' \
                or c['dot'] != (key == k14) or c['memo'] != (key == k14):
            add_ok = False
    if add_ok:
        ok('빈 날 버튼: %s 「%s」 · %s(일기만 있는 날) 「%s」 — button · data-act=diary-open · is-empty · data-mood="" · tabIndex 0 · cursor pointer'
           % (k5, c5['aria'], k14, c14['aria']))
    else:
        bad('빈 날 버튼 속성 이상: %s / %s' % (c5, c14))
    fut_ok = True
    fut_sample = None
    for c in a0['cells']:
        if c['key'] > sd['T']:
            fut_sample = fut_sample or c
            if c['tag'] != 'SPAN' or not c['future'] or not c['empty'] or c['act'] is not None or c['aria'] is not None \
                    or c['hidden'] != 'true' or c['ti'] != -1 or parse_rgb(c['bg'])[3] != 0.0 \
                    or c['shadow'] in (None, 'none'):
                fut_ok = False
                break
    if fut_ok and fut_sample:
        ok('미래 칸(%s 등 %d칸): span · is-future · aria-hidden · tabIndex -1 · data-act 없음 · 투명 배경 + 1px 테두리(%s)'
           % (fut_sample['key'], exp_fut, fut_sample['shadow'][:34]))
    else:
        bad('미래 칸 속성 이상: %s' % fut_sample)
    if t0['minBtnW'] >= 44 and t0['minBtnH'] >= 44 and t0['maxCellWHdiff'] <= 1.5:
        ok('390 터치 영역: 빈 날 기록 추가 버튼 포함 최소 %.2f×%.2fpx (≥44px · 정사각형)' % (t0['minBtnW'], t0['minBtnH']))
    else:
        bad('390 터치 영역 미달: %.2f×%.2f (diff %.2f)' % (t0['minBtnW'], t0['minBtnH'], t0['maxCellWHdiff']))
    if t0['hint'] and t0['hint']['txt'] == HINT_TEXT and t0['hint']['hidden'] == 'true' and t0['hint']['inside']:
        ok('안내 문구 「%s」 — 달력 안 · aria-hidden · %.1fpx · 대비 %.2f' % (t0['hint']['txt'], t0['hint']['fs'], hint_contrast(t0)))
    else:
        bad('안내 문구 이상: %s' % t0.get('hint'))
    page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
    page.wait_for_timeout(250)
    page.screenshot(path=os.path.join(OUT, 'cal-390.png'))
    sy0 = page.evaluate('() => window.scrollY')

    # (2) 빈 날(12월 5일) 탭 → 시트(기분 없음 · 메모 빈칸) → 기분 「좋음」 + 메모 저장 → 달력 채움
    page.click('#month-mood-cal button[data-key="%s"]' % k5)
    page.wait_for_timeout(420)
    m1 = page.evaluate(MODAL_JS)
    rel5 = page.evaluate('(k) => ND.Logic.relativeDay(k)', k5)
    me1 = check_modal(m1, k5, '', '', rel5, 'add-empty')
    if not me1:
        ok('빈 날(%s) 탭 → 「%s」 시트: 날짜 %s · 기분 선택 없음 · 메모 빈칸 · 5개 기분 버튼 모두 data-key=%s'
           % (k5, m1['title'], rel5, k5))
    else:
        bad('빈 날 시트 이상: %s' % me1)
    page.screenshot(path=os.path.join(OUT, 'add-empty-390.png'))
    page.click('#modal-root .mood-btn[data-value="4"]')
    page.wait_for_timeout(320)
    m1b = page.evaluate(MODAL_JS)
    new_note = '빈 날에 처음 남긴 기록'
    page.fill('#modal-root #d-note', new_note)
    page.click('#modal-root [data-act="diary-save"]')
    page.wait_for_timeout(520)
    saved = page.evaluate("""(k) => {
      const st = ND.App.getState(); const log = st.logs[k] || {};
      const toast = document.querySelector('.toast__text');
      const b = document.querySelector('#month-mood-cal button[data-key="' + k + '"]');
      const em = b ? b.querySelector('.mood-cal__emoji') : null;
      const cal = document.querySelector('#month-mood-cal');
      const mo = ND.moodByValue(4);
      return {mood: log.mood, note: log.note, modal: !!document.querySelector('#modal-root .modal'),
        toast: toast ? toast.textContent : null, btn: !!b, tag: b ? b.tagName : null,
        cls: b ? b.className : null, aria: b ? b.getAttribute('aria-label') : null, dm: b ? b.getAttribute('data-mood') : null,
        bg: b ? getComputedStyle(b).backgroundColor : null, expBg: mo.color, emoji: em ? em.textContent : null,
        expEmoji: mo.emoji, total: cal ? cal.getAttribute('data-total') : null, calAria: cal ? cal.getAttribute('aria-label') : null,
        moodAfterPick: null};
    }""", k5)
    if (str(saved['mood']) == '4' and saved['note'] == new_note and not saved['modal'] and saved['toast'] == '기록했어요'
            and saved['tag'] == 'BUTTON' and 'is-filled' in (saved['cls'] or '') and saved['dm'] == '4'
            and saved['aria'] == '12월 5일 · 좋음 · 기록 보기' and saved['emoji'] == saved['expEmoji']
            and parse_rgb(saved['bg']) == parse_rgb('rgb(%d, %d, %d)' % tuple(int(saved['expBg'][i:i + 2], 16) for i in (1, 3, 5)))
            and saved['total'] == '8' and '좋음 ' in saved['calAria'] and '8일 기록' in saved['calAria']):
        ok('빈 날에 기분 「좋음」·메모 저장 → 로그 mood 4·note 「%s」 · 토스트 · 달력 칸이 채운 버튼 「%s」 (색 %s · 이모지 %s) · data-total 8'
           % (new_note, saved['aria'], saved['bg'], saved['emoji']))
    else:
        bad('빈 날 저장 결과 이상: %s / 기분선택 %s' % (saved, m1b.get('activeValue')))
    if str(m1b.get('activeValue')) == '4' and m1b.get('moodPressed') == ['4']:
        ok('시트에서 기분 「좋음」 고름 → 그 날짜 버튼 aria-pressed · is-active 갱신')
    else:
        bad('기분 선택 반영 이상: %s %s' % (m1b.get('activeValue'), m1b.get('moodPressed')))
    # 다시 열면 기분·메모 유지
    page.click('#month-mood-cal button[data-key="%s"]' % k5)
    page.wait_for_timeout(400)
    m2 = page.evaluate(MODAL_JS)
    me2 = check_modal(m2, k5, '4', new_note, rel5, 'reopen')
    if not me2:
        ok('채운 날(%s) 다시 열기 → 「기록 보기」 버튼 · 기분 4 선택 · 메모 유지 (기록 있는 날 보기 동작 그대로)' % k5)
    else:
        bad('재열기 이상: %s' % me2)
    page.click('#modal-root [data-act="modal-close"]')
    page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(OUT, 'add-filled-390.png'))

    # (3) 일기만 있는 날(12월 14일) → 메모 채워진 채 열림 · 기분 없이 메모만 고쳐 저장해도 기록 추가 버튼 그대로
    page.click('#month-mood-cal button[data-key="%s"]' % k14)
    page.wait_for_timeout(400)
    m3 = page.evaluate(MODAL_JS)
    rel14 = page.evaluate('(k) => ND.Logic.relativeDay(k)', k14)
    me3 = check_modal(m3, k14, '', '일기만 있는 날', rel14, 'note-only')
    if not me3:
        ok('일기만 있는 날(%s) 탭 → 시트에 메모 「일기만 있는 날」이 채워지고 기분은 선택 안 됨' % k14)
    else:
        bad('일기만 있는 날 시트 이상: %s' % me3)
    note14 = '일기만 있는 날 고쳐 씀'
    page.fill('#modal-root #d-note', note14)
    page.click('#modal-root [data-act="diary-save"]')
    page.wait_for_timeout(480)
    s14 = page.evaluate("""(k) => {
      const log = ND.App.getState().logs[k] || {}; const b = document.querySelector('#month-mood-cal button[data-key="' + k + '"]');
      const a = document.querySelector('#month-mood-cal');
      return {note: log.note, mood: log.mood, tag: b ? b.tagName : null, cls: b ? b.className : null, aria: b ? b.getAttribute('aria-label') : null,
        dm: b ? b.getAttribute('data-mood') : null, total: a ? a.getAttribute('data-total') : null,
        dot: !!(b && b.querySelector('.mood-cal__memo-dot')), memo: !!(b && b.classList.contains('is-memo'))};
    }""", k14)
    if (s14['note'] == note14 and s14['mood'] is None and s14['tag'] == 'BUTTON' and 'is-empty' in (s14['cls'] or '')
            and s14['aria'] == '12월 14일 · 메모 있음 · 기록 보기' and s14['dm'] == '' and s14['total'] == '8'
            and s14['dot'] and s14['memo']):
        ok('일기만 있는 날 메모 수정 저장 → 기분 없음 유지 · 칸은 「%s」 버튼 + 메모 점 · data-total 8 (기분 기록 수 변화 0)' % s14['aria'])
    else:
        bad('일기만 있는 날 저장 결과 이상: %s' % s14)

    # 빈 날에 메모만(기분 없음) 새로 저장 (12월 6일)
    k6 = cur + '-06'
    page.click('#month-mood-cal button[data-key="%s"]' % k6)
    page.wait_for_timeout(400)
    m4 = page.evaluate(MODAL_JS)
    rel6 = page.evaluate('(k) => ND.Logic.relativeDay(k)', k6)
    me4 = check_modal(m4, k6, '', '', rel6, 'note-empty')
    page.fill('#modal-root #d-note', '기분 없이 일기만 남김')
    page.click('#modal-root [data-act="diary-save"]')
    page.wait_for_timeout(480)
    s6 = page.evaluate("""(k) => {
      const log = ND.App.getState().logs[k] || {}; const b = document.querySelector('#month-mood-cal button[data-key="' + k + '"]');
      return {note: log.note, mood: log.mood, aria: b ? b.getAttribute('aria-label') : null, cls: b ? b.className : null,
        dot: !!(b && b.querySelector('.mood-cal__memo-dot')), memo: !!(b && b.classList.contains('is-memo'))};
    }""", k6)
    if not me4 and s6['note'] == '기분 없이 일기만 남김' and s6['mood'] is None and s6['aria'] == '12월 6일 · 메모 있음 · 기록 보기' \
            and 'is-empty' in (s6['cls'] or '') and s6['dot'] and s6['memo']:
        ok('빈 날(%s)에 기분 없이 메모만 저장 → 로그 note만 생김 · 칸은 「메모 있음 · 기록 보기」 버튼 + 점 (일기만 있는 날과 같은 규칙)' % k6)
    else:
        bad('메모만 저장 이상: %s / %s' % (me4, s6))

    # (4) 기록 있는 날(12월 18일) 수정 유지 — 그 날짜만 바뀌고 새로 만든 기록은 그대로
    k18 = cur + '-18'
    before_state = page.evaluate("() => JSON.parse(JSON.stringify(ND.App.getState().logs))")
    page.click('#month-mood-cal button[data-key="%s"]' % k18)
    page.wait_for_timeout(400)
    m5 = page.evaluate(MODAL_JS)
    rel18 = page.evaluate('(k) => ND.Logic.relativeDay(k)', k18)
    me5 = check_modal(m5, k18, '2', '비 오는 날', rel18, 'edit-existing')
    page.fill('#modal-root #d-note', '비 오는 날 고쳐 씀')
    page.click('#modal-root [data-act="diary-save"]')
    page.wait_for_timeout(480)
    after_state = page.evaluate("() => JSON.parse(JSON.stringify(ND.App.getState().logs))")
    changed = sorted(k for k in set(list(before_state.keys()) + list(after_state.keys())) if before_state.get(k) != after_state.get(k))
    if not me5 and changed == [k18] and after_state[k18]['note'] == '비 오는 날 고쳐 씀' and after_state[k18]['mood'] == 2 \
            and after_state[k5]['mood'] == 4 and after_state[k5]['note'] == new_note:
        ok('기록 있는 날(%s) 수정 저장 → 바뀐 로그는 그 날짜 하나뿐(기분 2 유지 · 새 메모) · 새로 만든 %s 기록 유지' % (k18, k5))
    else:
        bad('기존 기록 수정 이상: %s / changed %s' % (me5, changed))

    # (5) 오늘 칸에 기분 기록이 없을 때 → 「기록 추가」 버튼 + aria-current=date → 탭 → 기분 저장 → 채운 버튼
    page.evaluate("""(k) => { const st = ND.App.getState(); delete st.logs[k]; ND.App.setState(st); document.querySelector('.nav-item[data-tab="records"]').click(); }""", sd['T'])
    page.wait_for_timeout(480)
    a_t = page.evaluate(ADD_JS)
    ct = cell_by_key(a_t, sd['T'])
    t_t = page.evaluate(TAP_PROBE_JS)
    if ct and ct['tag'] == 'BUTTON' and ct['today'] and ct['empty'] and ct['ariaCurrent'] == 'date' \
            and ct['aria'] == '%d월 %d일 · 기록 추가' % (int(sd['T'][5:7]), int(sd['T'][8:10])) and not verify_tap(t_t, 'today-empty'):
        ok('오늘(%s) 기분 기록 없음: 「%s」 버튼 + aria-current="date" · 오늘 테두리 유지' % (sd['T'], ct['aria']))
    else:
        bad('오늘 빈 칸 이상: %s / %s' % (ct, verify_tap(t_t, 'today-empty')[:3]))
    page.click('#month-mood-cal button[data-key="%s"]' % sd['T'])
    page.wait_for_timeout(420)
    m6 = page.evaluate(MODAL_JS)
    relT = page.evaluate('(k) => ND.Logic.relativeDay(k)', sd['T'])
    me6 = check_modal(m6, sd['T'], '', '', relT, 'today-add')
    page.click('#modal-root .mood-btn[data-value="5"]')
    page.wait_for_timeout(300)
    page.fill('#modal-root #d-note', '오늘 기분 남김')
    page.click('#modal-root [data-act="diary-save"]')
    page.wait_for_timeout(500)
    sT = page.evaluate("""(k) => {
      const log = ND.App.getState().logs[k] || {}; const b = document.querySelector('#month-mood-cal button[data-key="' + k + '"]');
      return {mood: log.mood, note: log.note, aria: b ? b.getAttribute('aria-label') : null, ac: b ? b.getAttribute('aria-current') : null,
        cls: b ? b.className : null};
    }""", sd['T'])
    if not me6 and str(sT['mood']) == '5' and sT['note'] == '오늘 기분 남김' and sT['ac'] == 'date' and 'is-filled' in (sT['cls'] or '') \
            and sT['aria'] == '%d월 %d일 · 매우 좋음 · 기록 보기' % (int(sd['T'][5:7]), int(sd['T'][8:10])):
        ok('오늘 빈 칸 탭 → 기분 「매우 좋음」·메모 저장 → 오늘 칸이 채운 버튼 「%s」 (aria-current 유지)' % sT['aria'])
    else:
        bad('오늘 빈 칸 저장 이상: %s / %s' % (me6, sT))

    # (6) 키보드: ‹ 다음 Tab → 12월 1일 「기록 추가」 버튼 · :focus-visible · Enter로 그 날짜 시트
    page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
    page.wait_for_timeout(200)
    page.evaluate("() => { document.querySelector('#month-mood-mini [data-act=\"mood-month-prev\"]').focus(); }")
    page.keyboard.press('Tab')
    page.wait_for_timeout(200)
    f1 = page.evaluate(FOCUS_JS)
    k1 = cur + '-01'
    if f1 and f1['tag'] == 'BUTTON' and f1['act'] == 'diary-open' and f1['key'] == k1 and f1['outlineStyle'] != 'none' \
            and f1['outlineWidth'] >= 2:
        ok('키보드 Tab: ‹ 버튼 다음에 %s 「기록 추가」 버튼 도달 · :focus-visible %s %.1fpx' % (k1, f1['outlineStyle'], f1['outlineWidth']))
    else:
        bad('키보드 Tab 도달 이상: %s' % f1)
    page.keyboard.press('Enter')
    page.wait_for_timeout(420)
    mk = page.evaluate(MODAL_JS)
    relk = page.evaluate('(k) => ND.Logic.relativeDay(k)', k1)
    mek = check_modal(mk, k1, '', '', relk, 'kb-enter')
    if not mek:
        ok('키보드 Enter: %s 빈 날 시트 열림 (기분 없음 · 메모 빈칸)' % k1)
    else:
        bad('키보드 Enter 시트 이상: %s' % mek)
    page.click('#modal-root [data-act="modal-close"]')
    page.wait_for_timeout(300)

    # (7) ‹ 지난달(2026-11): 30칸 모두 버튼(미래 칸 0) · 일기만 있는 날도 기록 추가 · 빈 날에 기록 추가 → 그 달 채움
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(480)
    r1 = page.evaluate(V8.PROBE_JS)
    t1 = page.evaluate(TAP_PROBE_JS)
    a1 = page.evaluate(ADD_JS)
    e1 = V8.verify_calendar(r1, sd, 'prev') + verify_tap(t1, 'prev')
    pm_btn = [c for c in a1['cells'] if c['tag'] == 'BUTTON']
    pm_span = [c for c in a1['cells'] if c['tag'] == 'SPAN']
    pm7 = cell_by_key(a1, pm + '-07')
    pm_filled = [c for c in pm_btn if c['filled']]
    if not e1 and t1['month'] == pm and len(pm_btn) == 30 and len(pm_span) == 0 and all(c['ariaCurrent'] is None for c in a1['cells']) \
            and len(pm_filled) == 4:
        ok('‹ 지난달(%s): 30칸 모두 버튼(채운 날 4 · 기록 추가 25 · 메모 있음 1) · 미래 칸 0 · aria-current 0' % pm_lbl)
    else:
        bad('지난달 달력 이상: %s / btn %d span %d filled %d' % (e1[:3], len(pm_btn), len(pm_span), len(pm_filled)))
    if pm7 and pm7['tag'] == 'BUTTON' and pm7['empty'] and not pm7['future'] \
            and pm7['aria'] == '11월 7일 · 메모 있음 · 기록 보기' and pm7['ariaCurrent'] is None:
        ok('지난달 일기만 있는 날(11월 7일): 「%s」 버튼 + 메모 점 (기분 없음 · 일기만 있는 날)' % pm7['aria'])
    else:
        bad('지난달 일기만 있는 날 이상: %s' % pm7)
    pm_empty_key = pm + '-10'
    page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
    page.wait_for_timeout(220)
    page.screenshot(path=os.path.join(OUT, 'prev-390.png'))
    page.click('#month-mood-cal button[data-key="%s"]' % pm_empty_key)
    page.wait_for_timeout(420)
    mp = page.evaluate(MODAL_JS)
    relp = page.evaluate('(k) => ND.Logic.relativeDay(k)', pm_empty_key)
    mep = check_modal(mp, pm_empty_key, '', '', relp, 'prev-empty')
    page.click('#modal-root .mood-btn[data-value="1"]')
    page.wait_for_timeout(300)
    page.fill('#modal-root #d-note', '지난달 빈 날에 남김')
    page.click('#modal-root [data-act="diary-save"]')
    page.wait_for_timeout(480)
    sp = page.evaluate("""(k) => {
      const log = ND.App.getState().logs[k] || {}; const b = document.querySelector('#month-mood-cal button[data-key="' + k + '"]');
      const a = document.querySelector('#month-mood-cal');
      return {mood: log.mood, note: log.note, aria: b ? b.getAttribute('aria-label') : null, cls: b ? b.className : null,
        total: a ? a.getAttribute('data-total') : null};
    }""", pm_empty_key)
    if not mep and str(sp['mood']) == '1' and sp['note'] == '지난달 빈 날에 남김' and 'is-filled' in (sp['cls'] or '') \
            and sp['aria'] == '11월 10일 · 매우 나쁨 · 기록 보기' and sp['total'] == '5':
        ok('지난달 빈 날(%s) 탭 → 「매우 나쁨」·메모 저장 → 그 달 채운 버튼 「%s」 · data-total 5' % (pm_empty_key, sp['aria']))
    else:
        bad('지난달 빈 날 저장 이상: %s / %s' % (mep, sp))

    # (8) 「이번 달 보기」 복귀 — 새로 만든 기록·수정한 기록 유지
    page.click('#month-mood-mini [data-act="mood-month-current"]')
    page.wait_for_timeout(480)
    r4 = page.evaluate(V8.PROBE_JS)
    t4 = page.evaluate(TAP_PROBE_JS)
    a4 = page.evaluate(ADD_JS)
    c5b, c14b, c18b = cell_by_key(a4, k5), cell_by_key(a4, k14), cell_by_key(a4, k18)
    if not V8.verify_calendar(r4, sd, 'back') and not verify_tap(t4, 'back') and t4['month'] == cur \
            and c5b['filled'] and c5b['aria'] == '12월 5일 · 좋음 · 기록 보기' and c14b['empty'] \
            and c18b['filled'] and c18b['aria'] == '12월 18일 · 나쁨 · 기록 보기':
        ok('「이번 달 보기」: 이번 달 복귀 · 새 기록(%s 좋음 · %s 일기만)과 수정한 기록(%s 나쁨) 유지' % (k5, k14, k18))
    else:
        bad('이번 달 복귀 이상: %s %s' % (V8.verify_calendar(r4, sd, 'back')[:2], verify_tap(t4, 'back')[:2]))

    # (9) 잘못된 기분 값(9)은 기록 추가 버튼 · 기록 없는 달·기분 0은 달력 없음
    inv_key = page.evaluate(SEED_INVALID, {})
    page.wait_for_timeout(440)
    inv = page.evaluate("""(k) => { const c = document.querySelector('#month-mood-cal [data-key="' + k + '"]'); return c ? {tag: c.tagName, empty: c.classList.contains('is-empty'), filled: c.classList.contains('is-filled'), act: c.getAttribute('data-act'), aria: c.getAttribute('aria-label'), dm: c.getAttribute('data-mood')} : null; }""", inv_key) if inv_key else None
    t5 = page.evaluate(TAP_PROBE_JS)
    if inv and inv['tag'] == 'BUTTON' and inv['empty'] and not inv['filled'] and inv['act'] == 'diary-open' \
            and inv['dm'] == '' and inv['aria'].endswith(' · 기록 추가') and not verify_tap(t5, 'invalid'):
        ok('잘못된 기분 값(9) 로그가 있는 날(%s): 기록 추가 버튼(빈 칸) · 버튼 수는 유효 기록 그대로' % inv_key)
    else:
        bad('잘못된 기분 값 이상: %s / %s' % (inv, verify_tap(t5, 'invalid')[:2]))
    page.evaluate(SEED_EMPTY_MONTH, {})
    page.wait_for_timeout(460)
    r6 = page.evaluate(V8.PROBE_JS)
    t6 = page.evaluate(TAP_PROBE_JS)
    if (r6['cal'] and r6['cal']['total'] == '0' and r6['cal']['filledCount'] == 0 and r6['emptyCard'] and r6['shown'] == sd['pm2']
            and not t6.get('none') and t6['aria'].endswith('기분 달력: 기록 없음') and t6['btnN'] > 0
            and t6['hint'] and t6['hint']['txt'] == '날짜를 눌러 그날 기록을 남겨요' and not t6['overflowCells'] and t6['maxCellWHdiff'] <= 1.5):
        ok('기록 없는 달: 1.35.0 빈 달 달력(기록 0 · 기록 추가 버튼 %d개 · 안내) · 빈 카드 그대로' % t6['btnN'])
    else:
        bad('기록 없는 달 이상: cal %s / empty %s / btnN %s' % (r6['cal'] is not None, r6.get('emptyCard'), t6.get('btnN')))
    page.evaluate(SEED_NO_MOOD, {})
    page.wait_for_timeout(460)
    r7 = page.evaluate(V8.PROBE_JS)
    t7 = page.evaluate(TAP_PROBE_JS)
    if (r7['cal'] and r7['cal']['total'] == '0' and r7['cal']['filledCount'] == 0 and r7['isCur']
            and not t7.get('none') and t7['aria'].endswith('기분 달력: 기록 없음 · 오늘 %d일' % sd['day']) and t7['btnN'] > 0):
        ok('기분 기록 0: 1.35.0 이번 달 빈 달 달력(버튼 %d개) · 빈 카드 그대로' % t7['btnN'])
    else:
        bad('기분 기록 0 이상: cal %s / aria %s' % (r7['cal'] is not None, t7.get('aria')))

    if not errs and not [u for u in failed if 'favicon' not in u]:
        ok('빈 날 기록 추가·달 이동 흐름 콘솔·페이지·요청 오류 0')
    else:
        bad('빈 날 기록 추가 흐름 오류: %s %s' % (errs[:2], failed[:2]))
    page.close()


# ── 4. 상단 여백 — 390/320 · 일반/글자 크게 (scroll-margin-top · 겹침 0) ─────
def top_spacing_checks(browser):
    print('· 4. 상단 여백 — 390×844 · 320×568 (일반 · 글자 크게) scrollIntoView · 초점 가림 0')
    for w, h in [(390, 844), (320, 568)]:
        for large in (False, True):
            tag = '%d %s' % (w, '글자 크게' if large else '일반')
            ctx = browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, locale='ko-KR',
                                      timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
            page = ctx.new_page()
            errs, failed = [], []
            page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
            page.on('pageerror', lambda e: errs.append(str(e)))
            page.on('requestfailed', lambda r: failed.append(r.url))
            page.goto(BASE + 'index.html', wait_until='networkidle')
            page.wait_for_timeout(700)
            page.evaluate(SEED_UI, {})
            page.wait_for_timeout(600)
            if large:
                page.evaluate("() => ND.Storage.setFontPref('large')")
                page.reload(wait_until='networkidle')
                page.wait_for_timeout(700)
                page.evaluate(SEED_UI, {})
                page.wait_for_timeout(600)
            page.evaluate("() => document.querySelector('.nav-item[data-tab=\"records\"]').click()")
            page.wait_for_timeout(420)
            want_pad = 94.0 if large else 88.0
            # (a) scrollIntoView로 섹션을 상단에 정렬
            page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
            page.wait_for_timeout(300)
            tp = page.evaluate(TOP_JS)
            msgs = []
            if tp.get('none'):
                msgs.append('요소 없음')
            else:
                if abs(tp['scrollMarginTop'] - want_pad) > 0.01:
                    msgs.append('scroll-margin-top %.1f != %.0f' % (tp['scrollMarginTop'], want_pad))
                if not (tp['topbar']['h'] < tp['scrollMarginTop']):
                    msgs.append('상단 바 높이 %.1f >= scroll-margin %.0f' % (tp['topbar']['h'], tp['scrollMarginTop']))
                if abs(tp['sec']['top'] - tp['scrollMarginTop']) > 2.5:
                    msgs.append('섹션 top %.1f != scroll-margin %.0f' % (tp['sec']['top'], tp['scrollMarginTop']))
                if tp['overlap']:
                    msgs.append('제목이 상단 바와 겹침')
                if tp['gapH2'] < 8 or tp['gapSec'] < 8:
                    msgs.append('상단 바 아래 여백 부족 gapH2 %.1f gapSec %.1f' % (tp['gapH2'], tp['gapSec']))
                if not tp['h2InView']:
                    msgs.append('제목이 화면 밖')
                if parse_rgb(tp['tbBg'])[3] < 1.0 or tp['tbBgImg'] != 'none':
                    msgs.append('상단 바 배경이 불투명 아님: %s %s' % (tp['tbBg'], tp['tbBgImg'][:40]))
            clip = page.evaluate(VT.CLIP_CHECK)
            line = page.evaluate(VT.LINE_ANALYZE, '#screen')
            if clip['sw'] > clip['cw'] + 0 or clip['over']:
                msgs.append('가로 넘침 sw %s>%s over %s' % (clip['sw'], clip['cw'], clip['over'][:2]))
            if line['orphans']:
                msgs.append('고아 줄 %s' % [(o['cls'][:20], o['last']) for o in line['orphans'][:2]])
            if line['mids']:
                msgs.append('단어 중간 줄바꿈 %s' % [(m['cls'][:20], m['text'][:12]) for m in line['mids'][:2]])
            if msgs:
                bad('%s 상단 여백 실패: %s' % (tag, ' | '.join(msgs)))
            else:
                ok('%s: scroll-margin-top %.0fpx > 상단 바 %.1fpx · scrollIntoView → 섹션 top %.1f · 상단 바→제목 여백 %.1fpx · 겹침 0 · 넘침 0 · 상단 바 불투명 %s'
                   % (tag, tp['scrollMarginTop'], tp['topbar']['h'], tp['sec']['top'], tp['gapH2'], tp['tbBg']))
            page.screenshot(path=os.path.join(OUT, 'top-%d-%s.png' % (w, 'large' if large else 'normal')))
            # (b) 달력 날짜 버튼이 상단 바에 걸쳐 있을 때 초점 → scroll-margin-top만큼 내려와 가리지 않음 (WCAG 2.4.11)
            page.evaluate("() => { const b = document.querySelector('#month-mood-cal button.mood-cal__cell'); window.scrollTo(0, b.getBoundingClientRect().top + window.scrollY - 20); }")
            page.wait_for_timeout(220)
            f_before = page.evaluate(FOCUS_JS)
            page.evaluate("() => { if (document.activeElement && document.activeElement.blur) document.activeElement.blur(); }")
            page.wait_for_timeout(120)
            page.evaluate("() => { const b = document.querySelector('#month-mood-cal button.mood-cal__cell'); if (b) b.focus(); }")
            page.wait_for_timeout(280)
            f2 = page.evaluate(FOCUS_JS)
            cell_sm = page.evaluate("() => { const b = document.querySelector('#month-mood-cal button.mood-cal__cell'); return b ? parseFloat(getComputedStyle(b).scrollMarginTop) : 0; }")
            if f2 and not f2['obscured'] and f2['top'] >= f2['tbBottom'] + 8 \
                    and abs(f2['top'] - want_pad) <= 2.5 and abs(cell_sm - want_pad) < 0.01 and f2['outlineStyle'] != 'none':
                ok('%s: 상단 바에 걸친 달력 버튼(top 20px)에 초점 → top %.1f = scroll-margin-top %.0fpx (상단 바 %.1fpx 아래 · 가림 0 · 초점 테두리 표시)'
                   % (tag, f2['top'], cell_sm, f2['tbBottom']))
            else:
                bad('%s 초점 가림: cell %s / sm %.1f / want %.0f' % (tag, f2, cell_sm, want_pad))
            if not errs and not [u for u in failed if 'favicon' not in u]:
                pass
            else:
                bad('%s 오류: %s %s' % (tag, errs[:2], failed[:2]))
            ctx.close()


# ── 5. 다크 모드 대비 ────────────────────────────────────────────────────────
def dark_contrast_checks(ctx):
    print('· 5. 화면 — 다크 모드 대비 (빈 날 버튼 · 미래 칸 · 새 안내 문구 · 빈 날 시트 · 글자 크게)')
    page = ctx.new_page()
    errs = []
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(SEED_UI, {})
    page.wait_for_timeout(600)
    page.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'dark'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
    page.wait_for_timeout(500)

    def audit(label, root='#screen'):
        page.wait_for_timeout(360)
        r = page.evaluate(VT.AUDIT_JS, {'root': root})
        if not r['textItems'] and not r['borderItems']:
            ok('다크 대비 %s — 글자·테두리 4.5:1 미만 0' % label)
        else:
            bad('다크 대비 %s — 글자 %d · 테두리 %d건: %s' % (label, len(r['textItems']), len(r['borderItems']), fmt_fails(r)))

    audit('기록(다크 · 이번 달 빈 날 버튼·미래 칸·안내 문구)')
    t0 = page.evaluate(TAP_PROBE_JS)
    cc0 = V8.calendar_contrast(page.evaluate(V8.PROBE_JS))
    hc0 = hint_contrast(t0)
    if cc0 and cc0['min'] >= 4.5 and hc0 is not None and hc0 >= 4.5:
        ok('다크 달력 글자 대비: 칸 %d개 최소 %.2f(%s) · 안내 문구 %.2f' % (cc0['n'], cc0['min'], cc0['who'], hc0))
    else:
        bad('다크 달력 대비 부족: %s / 안내 %.2f' % (cc0, hc0 if hc0 else 0))
    dkey = page.evaluate("() => { const b = document.querySelector('#month-mood-cal button.mood-cal__cell.is-empty'); return b ? b.getAttribute('data-key') : null; }")
    page.click('#month-mood-cal button[data-key="%s"]' % dkey)
    page.wait_for_timeout(420)
    audit('빈 날에서 연 「기분과 한 줄 일기」 시트(다크)', '#modal-root')
    page.click('#modal-root [data-act="modal-close"]')
    page.wait_for_timeout(300)
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(460)
    audit('기록(다크 · 지난달 빈 날 버튼·안내 문구)')
    t1 = page.evaluate(TAP_PROBE_JS)
    cc1 = V8.calendar_contrast(page.evaluate(V8.PROBE_JS))
    hc1 = hint_contrast(t1)
    if cc1 and cc1['min'] >= 4.5 and hc1 is not None and hc1 >= 4.5:
        ok('다크 지난달 달력 글자 대비: 최소 %.2f · 안내 문구 %.2f' % (cc1['min'], hc1))
    else:
        bad('다크 지난달 대비 부족: %s / 안내 %.2f' % (cc1, hc1 if hc1 else 0))
    page.click('#month-mood-mini [data-act="mood-month-current"]')
    page.wait_for_timeout(420)

    page.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); ND.App.setState(s); }")
    page.wait_for_timeout(380)
    page.evaluate("() => document.querySelector('.nav-item[data-tab=\"records\"]').click()")
    audit('기록(다크 · 글자 크게 · 빈 날 버튼·미래 칸·안내 문구)')
    t2 = page.evaluate(TAP_PROBE_JS)
    cc2 = V8.calendar_contrast(page.evaluate(V8.PROBE_JS))
    hc2 = hint_contrast(t2)
    if cc2 and cc2['min'] >= 4.5 and hc2 is not None and hc2 >= 4.5 and abs(t2['hint']['fs'] - 11.8125) < 0.01:
        ok('다크 글자 크게: 달력 최소 %.2f · 안내 문구 %.2f · 글자 %.2fpx' % (cc2['min'], hc2, t2['hint']['fs']))
    else:
        bad('다크 글자 크게 대비/크기 이상: %s / 안내 %.2f' % (cc2, hc2 if hc2 else 0))
    page.evaluate("() => ND.Storage.setFontPref('normal')")

    if not errs:
        ok('다크 대비 점검 중 콘솔·페이지 오류 0')
    else:
        bad('다크 대비 점검 오류: %s' % errs[:3])
    page.close()


# ── 6. 레이아웃 (390·320 · 글자 크게) ────────────────────────────────────────
def layout_checks(browser):
    print('· 6. 레이아웃 — 390×844 · 320×568 (글자 크게 · 터치 영역 실측 · 빈 날 시트)')
    for w, h in [(390, 844), (320, 568)]:
        ctx = browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, locale='ko-KR',
                                  timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        errs, failed = [], []
        page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: errs.append(str(e)))
        page.on('requestfailed', lambda r: failed.append(r.url))
        page.goto(BASE + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(700)
        page.evaluate(SEED_UI, {})
        page.wait_for_timeout(600)
        sd = page.evaluate('() => window.__seed')
        page.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        page.wait_for_timeout(420)

        fails = []

        def probe(name, root='#screen'):
            page.wait_for_timeout(280)
            clip = page.evaluate(VT.CLIP_CHECK)
            line = page.evaluate(VT.LINE_ANALYZE, root)
            msgs = []
            if clip['sw'] > clip['cw'] + 0:
                msgs.append('scrollW %s>%s' % (clip['sw'], clip['cw']))
            if clip['over']:
                msgs.append('over:%s' % clip['over'][:3])
            if line['orphans']:
                msgs.append('orph:%s' % [(o['cls'][:20], o['last']) for o in line['orphans'][:3]])
            if line['mids']:
                msgs.append('mid:%s' % [(m['cls'][:20], m['text'][:14]) for m in line['mids'][:2]])
            if msgs:
                fails.append('%s: %s' % (name, ' | '.join(msgs)))

        probe('기록 · 이번 달(빈 날 버튼·미래 칸·안내 문구)')
        r0 = page.evaluate(V8.PROBE_JS)
        t0 = page.evaluate(TAP_PROBE_JS)
        e0 = V8.verify_calendar(r0, sd, 'layout-cur') + verify_tap(t0, 'layout-cur', large=True)
        if e0:
            fails.append('기록 · 이번 달 달력: %s' % e0[:3])
        if w == 390:
            if t0['minBtnW'] >= 44 and t0['minBtnH'] >= 44:
                ok('390 글자 크게: 빈 날 버튼 포함 최소 %.2f×%.2fpx (≥44px 유지) · 안내 %.2fpx'
                   % (t0['minBtnW'], t0['minBtnH'], t0['hint']['fs']))
            else:
                fails.append('390 글자 크게 버튼 %.2f×%.2f < 44' % (t0['minBtnW'], t0['minBtnH']))
            page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
            page.wait_for_timeout(240)
            page.screenshot(path=os.path.join(OUT, 'cal-390-large.png'))
        else:
            max_theory = t0['calW'] / 7.0
            if t0['minBtnW'] >= 32 and t0['minBtnH'] >= 32 and max_theory < 44:
                ok('320 글자 크게: 빈 날 버튼 포함 %.2f×%.2fpx — 카드 안 최대 칸 폭(%.1fpx)도 44px 미만이라 물리 한계(1.29.0과 같은 크기)'
                   % (t0['minBtnW'], t0['minBtnH'], max_theory))
            else:
                fails.append('320 버튼 크기 예상 밖: %.2f×%.2f (max_theory %.1f)' % (t0['minBtnW'], t0['minBtnH'], max_theory))
            page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
            page.wait_for_timeout(240)
            page.screenshot(path=os.path.join(OUT, 'cal-320-large.png'))
            page.click('#month-mood-cal button.mood-cal__cell.is-empty')
            page.wait_for_timeout(420)
            probe('빈 날 「기분과 한 줄 일기」 시트(320 글자 크게)', '#modal-root')
            page.screenshot(path=os.path.join(OUT, 'modal-320.png'))
            page.click('#modal-root [data-act="modal-close"]')
            page.wait_for_timeout(320)
        page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        page.wait_for_timeout(220)
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        probe('기록 · 지난달(빈 날 버튼 30칸·안내 문구)')
        r1 = page.evaluate(V8.PROBE_JS)
        t1 = page.evaluate(TAP_PROBE_JS)
        e1 = V8.verify_calendar(r1, sd, 'layout-prev') + verify_tap(t1, 'layout-prev', large=True)
        if e1:
            fails.append('기록 · 지난달 달력: %s' % e1[:3])
        if w == 320:
            page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
            page.wait_for_timeout(220)
            page.screenshot(path=os.path.join(OUT, 'cal-320.png'))
        page.evaluate("() => { ND.App.ui.moodMonth = null; ND.App.setState(ND.App.getState()); }")
        page.wait_for_timeout(360)
        page.evaluate(SEED_EMPTY_MONTH, {})
        page.wait_for_timeout(460)
        probe('기록 · 기록 없는 달(빈 달 달력)')

        if not fails:
            ok('%d×%d 글자 크게: 탭 · 이번 달·지난달(빈 날 버튼 포함)·빈 날 시트·달력 없는 달 — 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 칸 겹침 0'
               % (w, h))
        else:
            bad('%d 레이아웃 실패 %d: %s' % (w, len(fails), fails[:5]))
        if not errs and not [u for u in failed if 'favicon' not in u]:
            ok('%d 레이아웃 점검 오류 0' % w)
        else:
            bad('%d 오류: %s %s' % (w, errs[:2], failed[:2]))
        ctx.close()


# ── 7. dist 단일 파일 ────────────────────────────────────────────────────────
def dist_checks(browser):
    print('· 7. dist 단일 파일 (assets 없이)')
    dhttp = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=os.path.join(ROOT, 'dist')))
    dbase = 'http://127.0.0.1:%d/' % dhttp.server_address[1]
    threading.Thread(target=dhttp.serve_forever, daemon=True).start()
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                              timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
    page = ctx.new_page()
    errs, failed = [], []
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'HTTP response code' not in m.text else None)
    page.on('pageerror', lambda e: errs.append(str(e)) if 'HTTP response code' not in str(e) else None)
    page.on('requestfailed', lambda r: failed.append(r.url))
    page.goto(dbase + 'noah-daily.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(SEED_UI, {})
    page.wait_for_timeout(600)
    ver = page.evaluate('() => ND.APP.version')
    sd = page.evaluate('() => window.__seed')
    r0 = page.evaluate(V8.PROBE_JS)
    t0 = page.evaluate(TAP_PROBE_JS)
    a0 = page.evaluate(ADD_JS)
    e0 = verify_tap(t0, 'dist-cur')
    empty_cell = next((c for c in a0['cells'] if c['tag'] == 'BUTTON' and c['empty']), None)
    k = empty_cell['key']
    page.click('#month-mood-cal button[data-key="%s"]' % k)
    page.wait_for_timeout(420)
    m0 = page.evaluate(MODAL_JS)
    rel0 = page.evaluate('(k) => ND.Logic.relativeDay(k)', k)
    me0 = check_modal(m0, k, '', '', rel0, 'dist-add')
    page.click('#modal-root .mood-btn[data-value="3"]')
    page.wait_for_timeout(280)
    page.fill('#modal-root #d-note', 'dist 빈 날 기록')
    page.click('#modal-root [data-act="diary-save"]')
    page.wait_for_timeout(480)
    added = page.evaluate("""(k) => {
      const log = ND.App.getState().logs[k] || {}; const b = document.querySelector('#month-mood-cal button[data-key="' + k + '"]');
      return {mood: log.mood, note: log.note, filled: b ? b.classList.contains('is-filled') : false, aria: b ? b.getAttribute('aria-label') : null};
    }""", k)
    filled_cell = page.evaluate("""() => { const b = document.querySelector('#month-mood-cal button.mood-cal__cell.is-filled'); return b ? {key: b.getAttribute('data-key'), aria: b.getAttribute('aria-label')} : null; }""")
    page.click('#month-mood-cal button[data-key="%s"]' % filled_cell['key'])
    page.wait_for_timeout(420)
    m1 = page.evaluate(MODAL_JS)
    if (ver == '1.35.0' and not e0 and not me0 and empty_cell and str(added['mood']) == '3' and added['note'] == 'dist 빈 날 기록'
            and added['filled'] and added['aria'] == '%d월 %d일 · 보통 · 기록 보기' % (int(k[5:7]), int(k[8:10]))
            and m1.get('open') and not errs and not [u for u in failed if 'favicon' not in u]):
        ok('dist 단일 파일: 버전 1.35.0 · 빈 날(%s) 「기록 추가」 탭 → 기분 3·메모 저장 → 채운 버튼 「%s」 · 채운 날 다시 열기 OK · 오류 0'
           % (k, added['aria']))
    else:
        bad('dist 단일 파일 이상: ver %s / e0 %s / me0 %s / added %s / m1 %s / err %s %s'
            % (ver, e0[:3], me0, added, m1.get('open'), errs[:2], failed[:2]))
    ctx.close()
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
        page_logic.goto(BASE + 'index.html', wait_until='networkidle')
        page_logic.wait_for_timeout(700)
        logic_checks(page_logic)
        ctx_logic.close()

        ctx_add = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                                timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        add_ui_checks(ctx_add)
        ctx_add.close()

        top_spacing_checks(b)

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
    print('1.30.0(1.35.0 갱신) 빈 날 기록 추가·상단 여백 검증 통과 (%d개)' % len(checks))
