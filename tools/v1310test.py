#!/usr/bin/env python3
"""NOAH Daily 1.31.0 신규 검증: 빈 날 시트 「기록 삭제」 숨김 · 메모만 있는 날 작은 점 표시.

확인 항목
  · 정적: 버전 1.31.0 · sw 캐시 noah-daily-v1.31.0-1 · schemaVersion 2 유지(새 저장 필드 0) · logic 변경 0 ·
    app(monthMoodCalendarHtml — 메모만 있는 날 memo 분기·is-empty is-memo·.mood-cal__memo-dot aria-hidden·
    「… · 메모 있음 · 기록 보기」 / 완전 빈 날 「… · 기록 추가」 유지 · modalDiary hasRec로 「기록 삭제」 조건 표시) ·
    css(1.31.0 블록 .mood-cal__memo-dot 5×5px · --text-soft · 1.30.0~1.24.0 블록 유지) ·
    px font-size 전부 html[data-font="large"] ×1.125 짝(392쌍 유지 · 새 글자 크기 규칙 0) ·
    docs/v1.31.0.md · README · 레퍼런스 메모 · dist 1.31.0/data URI 93/2,900KB 미만
  · 로직(변경 0 확인): 실행 중 버전 1.31.0 · schemaVersion 2 · 상태 키 그대로 ·
    setMood/setNote/clearLog/moodMonthStats 그대로(메모-only 로그는 기분 통계에 안 잡힘)
  · 화면(390×844, 시드: 오늘 12/22 · 기분 7일 16~22 · 메모만 있는 날 12/14 · 12/5·6 빈 날 · 지난달 11/7 메모만):
    - 이번 달: 12/14 메모 점(.mood-cal__memo-dot) — 5×5px 정사각·칸 안·숫자 아래·숫자와 겹침 0·aria-hidden·원형·
      is-empty is-memo·aria-label 「12월 14일 · 메모 있음 · 기록 보기」·data-mood=""·버튼·이모지 없음 ·
      12/5·12/1 완전 빈 날은 점 없음·「기록 추가」 · 기분 있는 12/18·기분만 있는 12/16 점 없음 · 미래 날 점 없음 ·
      점 대비 라이트 5.30:1(≥4.5) · 메모 날 버튼 44.56px(≥44) · 탭 순서 유지
    - 빈 날(12/5) 시트: 「기록 삭제」 없음(버튼은 닫기·저장 2개 · 시트 안에 '기록 삭제' 글자 0 · footer 넘침 0) ·
      기분 「좋음」 고르면 그 자리에서 「기록 삭제」 나타남(기분 기록이 생김) → 닫으면 달력 채운 버튼 ·
      다시 열면 「기록 삭제」 있음 → 삭제 확인 → 삭제 → 달력 「12월 5일 · 기록 추가」·점 없음 → 다시 열면 삭제 없음
    - 빈 날(12/6)에 메모만 저장: 저장 전 시트 삭제 없음 → 메모 저장 → 달력 점 생김·「12월 6일 · 메모 있음 · 기록 보기」·
      is-memo·로그 note만·data-total 7 유지(기분 기록 수 변화 0) → 다시 열면 「기록 삭제」 있음(메모-only 기록) →
      삭제 확인 → 기록 지움 → 달력 「기록 추가」·점 사라짐 → 다시 열면 삭제 없음
    - 메모만 있는 날(12/14) 시트: 메모 「일기만 있는 날」·기분 선택 없음 · 「기록 삭제」 있음 · 닫기(기록 유지)
    - 기분만 있는 날(12/16) 시트: 기분 1 선택 · 메모 빈칸 · 「기록 삭제」 있음
    - 공백만 있는 메모('   ') 로그: 점 없음 · 「기록 추가」 · 시트 「기록 삭제」 없음(trim 기준 진짜 빈 날)
    - 키보드: ‹ 버튼부터 Tab으로 12/14 메모 날 버튼 도달(:focus-visible) → Enter로 그 날짜 시트
    - ‹ 지난달: 11/7 메모 점·「11월 7일 · 메모 있음 · 기록 보기」·11/3 채운 날 점 없음·11/10 빈 날 점 없음·「기록 추가」·
      버튼 30개 · 「이번 달 보기」 복귀
    - 다크 대비: 기록·빈 날 시트·메모 날 시트·지난달·글자 크게 — 글자·테두리 4.5:1 미만 0 · 점 대비 6.87:1 ·
      달력 글자 최소 ≥4.5 · 안내 ≥4.5
  · 레이아웃(390×844·320×568, 글자 크게·일반): 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 칸 겹침 0 ·
    점이 칸 안·숫자와 겹침 0 · 390 버튼 ≥44px(44.56) · 320 35.42px(물리 한계 기록) · 빈 날/메모 날 시트 footer 넘침 0
  · dist 단일 파일(assets 없이): 1.31.0 · 12/14 메모 점·aria · 빈 날 시트 삭제 없음 · 메모만 저장 → 점 생김 ·
    다시 열면 삭제 있음 · 오류 0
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
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v1310test')
os.makedirs(OUT, exist_ok=True)
RESEARCH = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'research', 'noah-daily-memo-dot-refs.md')
RESEARCH_OLD = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'research', 'noah-daily-empty-day-add-refs.md')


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
TAP_PROBE_JS = V9.TAP_PROBE_JS
MODAL_JS = V9.MODAL_JS
verify_tap = V9.verify_tap
check_modal = V9.check_modal
hint_contrast = V9.hint_contrast
parse_rgb = V9.parse_rgb
contrast = V8.contrast

HINT_TEXT = '점(•)은 메모만 있는 날 · 날짜를 눌러 보거나 남겨요'

# ── 화면 JS: 달력 칸별 점·클래스·aria·기하 ───────────────────────────────────
CELL_JS = r"""() => {
  const cal = document.querySelector('#month-mood-cal');
  if (!cal) return {none: true};
  const T = ND.Logic.todayKey();
  const grid = cal.querySelector('.mood-cal__grid');
  const cells = Array.from(grid.children).filter(c => c.getAttribute('data-day'));
  const cr = cal.getBoundingClientRect();
  return {
    T: T, month: cal.getAttribute('data-month'), total: cal.getAttribute('data-total'), aria: cal.getAttribute('aria-label'),
    gridN: grid.children.length,
    cal: {left: cr.left, right: cr.right, top: cr.top, bottom: cr.bottom, w: cr.width, h: cr.height},
    cells: cells.map(c => {
      const r = c.getBoundingClientRect(), cs = getComputedStyle(c);
      const num = c.querySelector('.mood-cal__num'), em = c.querySelector('.mood-cal__emoji'), dot = c.querySelector('.mood-cal__memo-dot');
      const nr = num ? num.getBoundingClientRect() : null, dr = dot ? dot.getBoundingClientRect() : null;
      const dcs = dot ? getComputedStyle(dot) : null;
      return {
        d: Number(c.getAttribute('data-day')), key: c.getAttribute('data-key'), tag: c.tagName, cls: c.className,
        act: c.getAttribute('data-act'), aria: c.getAttribute('aria-label'), ariaCurrent: c.getAttribute('aria-current'),
        ariaHidden: c.getAttribute('aria-hidden'), ti: c.tabIndex, dm: c.getAttribute('data-mood'),
        filled: c.classList.contains('is-filled'), empty: c.classList.contains('is-empty'), memo: c.classList.contains('is-memo'),
        future: c.classList.contains('is-future'), today: c.classList.contains('is-today'),
        emoji: em ? em.textContent : null, num: num ? num.textContent : null, numColor: num ? getComputedStyle(num).color : null,
        dot: !!dot, dotHidden: dot ? dot.getAttribute('aria-hidden') : null,
        dotW: dr ? dr.width : 0, dotH: dr ? dr.height : 0, dotBg: dcs ? dcs.backgroundColor : null, cellBg: cs.backgroundColor,
        dotRadius: dcs ? dcs.borderRadius : null,
        dotInCell: dr ? (dr.left >= r.left - 0.5 && dr.right <= r.right + 0.5 && dr.top >= r.top - 0.5 && dr.bottom <= r.bottom + 0.5) : null,
        dotBelowNum: dr ? (dr.top >= nr.bottom - 0.5) : null,
        dotOverlapNum: dr ? !(dr.bottom <= nr.top + 0.5 || nr.bottom <= dr.top + 0.5 || dr.right <= nr.left + 0.5 || nr.right <= dr.left + 0.5) : null,
        w: r.width, h: r.height, left: r.left, right: r.right, cursor: cs.cursor
      };
    })
  };
}"""

# ── 화면 JS: 시트 footer 「기록 삭제」 유무 · 버튼 구성 ────────────────────
SHEET_JS = r"""() => {
  const root = document.querySelector('#modal-root');
  const modal = root ? root.querySelector('.modal') : null;
  if (!modal) return {open: false};
  const foot = root.querySelector('.modal__foot');
  const btns = foot ? Array.from(foot.querySelectorAll('button')).map(b => ({act: b.getAttribute('data-act'), txt: b.textContent.trim(), hidden: b.offsetParent === null})) : [];
  const del = root.querySelector('[data-act="diary-clear"]');
  const title = root.querySelector('#modal-title'), sub = root.querySelector('.modal__sub');
  const fr = foot ? foot.getBoundingClientRect() : null, mr = modal.getBoundingClientRect();
  return {
    open: true, title: title ? title.textContent : null, sub: sub ? sub.textContent : null,
    hasDel: !!del, delTxt: del ? del.textContent.trim() : null,
    btns: btns, acts: btns.map(b => b.act),
    footText: foot ? foot.textContent.replace(/\s+/g, ' ').trim() : '',
    modalHasDelText: (modal.textContent || '').indexOf('기록 삭제') >= 0,
    footOverflow: foot ? (foot.scrollWidth > foot.clientWidth + 1 || (fr && (fr.right > window.innerWidth + 0.5 || fr.left < -0.5))) : null,
    modalOverflow: (mr.right > window.innerWidth + 0.5 || mr.left < -0.5),
    confirm: {open: !!root.querySelector('[data-act="confirm-ok"]'), title: title ? title.textContent : null}
  };
}"""


def fmt_fails(r):
    return VT._fmt_fails(r)


def cell_by_key(a, key):
    return next((c for c in a['cells'] if c['key'] == key), None)


def dot_contrast(c):
    fg, bg = parse_rgb(c['dotBg']), parse_rgb(c['cellBg'])
    if not fg or not bg:
        return None
    return contrast(fg, bg)


def dot_shape_ok(c):
    """메모 점: 5px 정사각 원형 · aria-hidden · 칸 안 · 숫자 아래 · 겹침 0 · is-empty is-memo 클래스."""
    return (c['dot'] and c['dotHidden'] == 'true' and c['dotRadius'] == '50%'
            and 4 <= c['dotW'] <= 8 and abs(c['dotW'] - c['dotH']) <= 0.5
            and c['dotInCell'] and c['dotBelowNum'] and not c['dotOverlapNum']
            and c['memo'] and c['empty'] and not c['filled'] and c['tag'] == 'BUTTON'
            and c['numColor'] is not None and parse_rgb(c['numColor']) == parse_rgb(c['dotBg']))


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
            and "backupKey: 'noah-daily.backup.v1'" in data and "backupMetaKey: 'noah-daily.backup-meta.v1'" in data
            and "fontKey: 'noah-daily.font.v1'" in data):
        ok('data.js: schemaVersion 2·기존 저장 키 그대로 (새 저장 필드 0)')
    else:
        bad('data.js 저장 키/스키마 이상')
    if not any(k in data for k in ('memoDot', 'memoOnly', 'memo-dot', 'hideClear', 'hasRec', 'emptySheet', 'moodCal')):
        ok('data.js: 1.37.0에서 기본 상태·설정 필드 추가 없음 (메모 점·삭제 숨김은 기존 logs 읽기만)')
    else:
        bad('data.js 에 1.37.0 저장 필드가 생김')
    if all(x in logic for x in ('moodMonthCompare: function', 'moodMonthStats: function (state, year, month, untilDay)',
                                'moodMonthBounds: function', 'shiftMonthKey: function', 'moodRangeStats: function',
                                'setMood: function', 'setNote: function', 'clearLog: function')) \
            and not any(k in logic for k in ('memoDot', 'memo-dot', 'emptySheet', 'hideDiaryClear')):
        ok('logic.js: 1.37.0 로직 변경 0 (메모 점·삭제 숨김은 기존 logs·setMood·setNote·clearLog 그대로)')
    else:
        bad('logic.js 기존 함수 누락/이상')

    app_need = ['function monthMoodCalendarHtml',
                'var memo = !mo && key <= today && rec && rec.note && String(rec.note).trim();',
                "'is-empty is-memo'",
                '<span class="mood-cal__memo-dot" aria-hidden="true"></span>',
                "var addLbl = (m + 1) + '월 ' + day + '일 · ' + (memo ? '메모 있음 · 기록 보기' : '기록 추가');",
                "' aria-label=\"' + esc(addLbl) + '\"' + cur + '>' + inner + '</button>'",
                'else if (key <= today) {',
                "is-future\" data-day=\"' + day + '\" data-key=\"' + key + '\" data-mood=\"\" aria-hidden=\"true\"",
                '점(•)은 메모만 있는 날 · 날짜를 눌러 보거나 남겨요',
                'function modalDiary()',
                'var hasRec = !!(log && ((log.mood && ND.moodByValue(Number(log.mood))) || (log.note && String(log.note).trim())));',
                "(hasRec ? '<button class=\"btn btn--danger-ghost\" type=\"button\" data-act=\"diary-clear\">기록 삭제</button>' : '') +",
                "data-act=\"diary-clear\"", 'data-act="diary-save"', 'data-act="modal-close"']
    miss = [x for x in app_need if x not in app]
    if not miss:
        ok('app.js: 메모만 있는 날 memo 분기·점 표시·aria-label 「메모 있음 · 기록 보기」 · 빈 날은 「기록 추가」 유지 · '
           'modalDiary hasRec로 「기록 삭제」 조건 표시')
    else:
        bad('app.js 1.37.0 누락: %s' % miss)
    if '기록이 있는 날을 누르면 그날 기록이 열려요' not in app:
        ok('app.js: 1.29.0 안내 문구는 새 문구로 교체된 상태 유지')
    else:
        bad('app.js 에 1.29.0 안내 문구가 남음')

    # CSS: px font-size 규칙 전부 html[data-font="large"] ×1.125 짝 (1.30.0과 같은 392쌍 유지)
    css_no_large = '\n'.join(ln for ln in css.split('\n') if not ln.strip().startswith('html[data-font="large"]'))
    orig = re.findall(r'(?<![0-9.])font-size:\s*([0-9.]+)px', re.sub(r'/\*.*?\*/', '', css_no_large, flags=re.S))
    large = re.findall(r'font-size:\s*([0-9.]+)px', '\n'.join(
        ln for ln in css.split('\n') if ln.strip().startswith('html[data-font="large"]')))
    expect = sorted('%g' % round(float(v) * 1.125, 4) for v in orig)
    got = sorted('%g' % float(v) for v in large)
    if len(orig) == 392 and expect == got:
        ok('style.css: px font-size %d개 규칙 전부 html[data-font="large"] ×1.125 짝(값 일치 %d개) — 1.37.0 새 글자 크기 규칙 0' % (len(orig), len(large)))
    else:
        bad('style.css 글자 크게 짝 이상: 원본 %d / 큰 %d / 차이 %s' % (len(orig), len(large), sorted(set(expect) ^ set(got))[:6]))
    css_need = ['1.31.0: 메모만 있는 날 작은 점 · 빈 날 시트 삭제 버튼 숨김',
                '.mood-cal__memo-dot { width: 5px; height: 5px; border-radius: 50%; background: var(--text-soft); }',
                # 1.30.0 규칙 유지
                '1.30.0: 빈 날 기록 추가 · 상단 바에 가리지 않는 스크롤 여백',
                '.mood-cal__cell.is-future { background: transparent; box-shadow: inset 0 0 0 1px var(--line); }',
                '.topbar { background: var(--bg); }',
                '#month-mood-mini, button.mood-cal__cell { scroll-margin-top: 88px; }',
                'html[data-font="large"] #month-mood-mini, html[data-font="large"] button.mood-cal__cell { scroll-margin-top: 94px; }',
                # 1.29.0·1.28.0 규칙 유지
                '1.29.0: 기분 달력 날짜 칸 누르기 — 기록 있는 날 버튼 · 터치 영역 키우기',
                'button.mood-cal__cell:focus-visible { outline: 2.5px solid var(--brand-ink); outline-offset: 2px; border-radius: 10px; }',
                '.mood-cal__hint { display: block; text-align: center; font-size: 10.5px;',
                'html[data-font="large"] .mood-cal__hint { font-size: 11.8125px; }',
                '1.28.0: 그 달의 기분 미니 달력']
    miss = [x for x in css_need if x not in css]
    if not miss:
        ok('style.css: 1.31.0 블록(.mood-cal__memo-dot 5×5px 원형 · --text-soft) + 1.30.0~1.24.0 블록 그대로 유지')
    else:
        bad('style.css 1.37.0 규칙 누락: %s' % miss)
    if ('1.27.0: 과거 달 하루 기록 타임라인 · 전달 대비 기분 변화 한 줄' in css
            and '1.26.0: 기록 탭 월 이동 기분 요약' in css and '1.25.0: 기록 탭 기분 필터' in css
            and '1.24.0: 글자 크기 선택' in css):
        ok('style.css: 1.27.0·1.26.0·1.25.0·1.24.0 블록 유지')
    else:
        bad('style.css 기존 블록 유실')

    doc_path = os.path.join(ROOT, 'docs', 'v1.31.0.md')
    if os.path.exists(doc_path) and os.path.getsize(doc_path) >= 5000:
        dd = open(doc_path, encoding='utf-8').read()
        need_d = ['1.31.0', 'noah-daily-v1.31.0-1', 'mood-cal__memo-dot', '메모 있음 · 기록 보기', 'diary-clear',
                  'hasRec', 'is-memo', '5.30', '6.87', 'schemaVersion 2', 'v1310test', '한계']
        if all(x in dd for x in need_d):
            ok('docs/v1.31.0.md: %.1fKB · 메모 점·삭제 숨김·대비·검증 절차·한계' % (os.path.getsize(doc_path) / 1024))
        else:
            bad('docs/v1.31.0.md 내용 부족: %s' % [x for x in need_d if x not in dd])
    else:
        bad('docs/v1.31.0.md 없음/작음')
    if os.path.exists(RESEARCH) and os.path.getsize(RESEARCH) >= 1500:
        rs = open(RESEARCH, encoding='utf-8').read()
        links = re.findall(r'https?://[^\s)]+', rs)
        if ('mood-cal__memo-dot' in rs or '메모 점' in rs or '메모만' in rs) and 'aria-label' in rs and '1.4.11' in rs and len(links) >= 8:
            ok('research/noah-daily-memo-dot-refs.md: 메모 점·삭제 숨김 레퍼런스 메모 %.1fKB (%d링크)'
               % (os.path.getsize(RESEARCH) / 1024, len(links)))
        else:
            bad('research 레퍼런스 메모 내용 부족')
    else:
        bad('research/noah-daily-memo-dot-refs.md 없음/작음')
    if os.path.exists(RESEARCH_OLD) and os.path.getsize(RESEARCH_OLD) >= 1500:
        ok('research/noah-daily-empty-day-add-refs.md (1.30.0 레퍼런스 메모) 유지')
    else:
        bad('1.30.0 레퍼런스 메모 유실')

    if ('1.37.0' in readme and '메모 있음 · 기록 보기' in readme and 'mood-cal__memo-dot' in readme
            and 'docs/v1.31.0.md' in readme and 'docs/v1.30.0.md' in readme
            and 'v1310test.py' in readme and 'verify_live_v1310.py' in readme):
        ok('README.md: 1.37.0·메모 점·삭제 숨김·docs 링크(1.31.0·1.30.0 유지)·테스트 안내 반영')
    else:
        bad('README.md 1.37.0 반영 부족')

    duri = len(re.findall(r'data:image/(?:webp|png|jpeg);base64,', dist))
    dkb = os.path.getsize(dist_path) / 1024
    if (duri == 93 and 2820 < dkb < 2900 and "version: '1.37.0'" in dist
            and 'mood-cal__memo-dot' in dist and "'메모 있음 · 기록 보기'" in dist
            and "is-empty is-memo" in dist and 'var hasRec =' in dist and 'is-future' in dist):
        ok('dist: %.2fKB · data URI %d개(새 이미지 0) · 2,900KB 미만 · 1.37.0 메모 점·삭제 숨김 포함' % (dkb, duri))
    else:
        bad('dist 용량/내용 이상: %.2fKB · dataURI %d' % (dkb, duri))
    if 'import-file' in index and 'js/logic.js' in index and 'js/app.js' in index:
        ok('index.html: 기존 스크립트 구성 그대로')
    else:
        bad('index.html 스크립트 구성 이상')


# ── 2. 로직 검증 (변경 0 확인) ───────────────────────────────────────────────
LOGIC_JS = r"""() => {
  const L = ND.Logic, T = L.todayKey(), cur = T.slice(0, 7), day = L.parseKey(T).getDate();
  const pad = (n) => (n < 10 ? '0' : '') + n;
  const out = {version: ND.APP.version, schema: ND.APP.schemaVersion, stateKeys: Object.keys(ND.createState()).sort()};
  const emptyKey = cur + '-01';
  const s = ND.createState(); s.onboarded = true;
  /* 메모만 있는 날: mood 통계에 안 잡히고 logs에 note만 */
  L.setNote(s, emptyKey, '메모만 있는 날');
  out.memoOnly = {log: s.logs[emptyKey] ? {mood: s.logs[emptyKey].mood, note: s.logs[emptyKey].note} : null,
    total: L.moodMonthStats(s, Number(cur.slice(0, 4)), Number(cur.slice(5, 7)) - 1).total};
  /* 그 날에 기분을 더하면 기분 통계 1일 · 메모 유지 */
  L.setMood(s, emptyKey, 4);
  const st1 = L.moodMonthStats(s, Number(cur.slice(0, 4)), Number(cur.slice(5, 7)) - 1);
  out.afterMood = {mood: s.logs[emptyKey].mood, note: s.logs[emptyKey].note, total: st1.total, avg: st1.average};
  /* clearLog는 그 날짜 로그만 삭제 */
  L.clearLog(s, emptyKey);
  out.cleared = !s.logs[emptyKey] && L.moodMonthStats(s, Number(cur.slice(0, 4)), Number(cur.slice(5, 7)) - 1).total === 0;
  /* 공백만 메모: setNote는 문자열 그대로 저장(로직 변경 0) · 기분 없음 */
  L.setNote(s, cur + '-02', '   ');
  out.wsNote = s.logs[cur + '-02'] ? {mood: s.logs[cur + '-02'].mood, note: s.logs[cur + '-02'].note, len: s.logs[cur + '-02'].note.length} : null;
  /* 잘못된 기분 값은 moodByValue null · 통계 제외 */
  L.setMood(s, cur + '-03', 9);
  out.invalid = {mood: s.logs[cur + '-03'].mood, byVal: ND.moodByValue(9) === null,
    total: L.moodMonthStats(s, Number(cur.slice(0, 4)), Number(cur.slice(5, 7)) - 1).total};
  return out;
}"""


def logic_checks(page):
    print('· 2. 로직 — 1.37.0 변경 0 (기존 setMood·setNote·clearLog·moodMonthStats 그대로)')
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    r = page.evaluate(LOGIC_JS)
    if r['version'] == '1.37.0' and r['schema'] == 2:
        ok('실행 중 앱 버전 1.37.0 · schemaVersion 2')
    else:
        bad('실행 버전/스키마 이상: %s / %s' % (r.get('version'), r.get('schema')))
    if len(r['stateKeys']) == 22 and 'logs' in r['stateKeys'] and 'moodCal' not in r['stateKeys']:
        ok('상태 키 %d개 그대로(새 저장 필드 0 · logs 그대로)' % len(r['stateKeys']))
    else:
        bad('상태 키 이상: %d %s' % (len(r['stateKeys']), r['stateKeys']))
    mo = r['memoOnly']
    if mo['log'] and mo['log']['mood'] is None and mo['log']['note'] == '메모만 있는 날' and mo['total'] == 0:
        ok('메모만 있는 날: logs에 note만 저장 · 기분 통계 0일(메모는 기분 기록이 아님)')
    else:
        bad('메모만 있는 날 로직 이상: %s' % mo)
    am = r['afterMood']
    if str(am['mood']) == '4' and am['note'] == '메모만 있는 날' and am['total'] == 1 and abs(am['avg'] - 4.0) < 0.001:
        ok('메모만 있는 날에 기분 4 추가 → 기분 통계 1일·평균 4.0 · 메모 유지')
    else:
        bad('기분 추가 로직 이상: %s' % am)
    ws = r['wsNote']
    if r['cleared'] and ws and ws['mood'] is None and ws['note'] == '   ' and ws['len'] == 3:
        ok('clearLog는 그 날짜 로그만 삭제 · 공백만 메모(3칸)는 setNote가 그대로 저장(logic 변경 0)')
    else:
        bad('clearLog/공백 메모 로직 이상: %s / %s' % (r['cleared'], ws))
    inv = r['invalid']
    if str(inv['mood']) == '9' and inv['byVal'] and inv['total'] == 0:
        ok('잘못된 기분 값(9): moodByValue null · 기분 통계 제외 그대로')
    else:
        bad('잘못된 기분 값 로직 이상: %s' % inv)


# ── 3. 화면 — 메모 점 · 빈 날 삭제 숨김 (390×844) ────────────────────────────
def ui_checks(ctx):
    print('· 3. 화면 — 메모만 있는 날 점 · 빈 날 시트 「기록 삭제」 숨김 · 저장 후 갱신 (390×844)')
    page = ctx.new_page()
    errs, failed = [], []
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'AudioContext' not in m.text else None)
    page.on('pageerror', lambda e: errs.append(str(e)) if 'AudioContext' not in str(e) else None)
    page.on('requestfailed', lambda r: failed.append(r.url))
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(SEED_UI, {})
    page.wait_for_timeout(600)
    sd = page.evaluate('() => window.__seed')
    cur = sd['cur']
    k1, k5, k6, k14, k16, k18, k25 = [cur + '-' + x for x in ('01', '05', '06', '14', '16', '18', '25')]
    pm = sd['pm']

    # (1) 이번 달 달력 — 점·aria·클래스·기하
    a0 = page.evaluate(CELL_JS)
    c14, c5, c6, c16, c18, c25 = [cell_by_key(a0, k) for k in (k14, k5, k6, k16, k18, k25)]
    if c14 and dot_shape_ok(c14) and c14['aria'] == '12월 14일 · 메모 있음 · 기록 보기' and c14['dm'] == '' \
            and c14['act'] == 'diary-open' and c14['emoji'] is None and c14['ti'] == 0 and c14['cursor'] == 'pointer' \
            and c14['ariaHidden'] is None and c14['ariaCurrent'] is None and c14['today'] is False:
        ok('메모만 있는 날(%s): 점 %.0f×%.0fpx %s 원형 · aria-hidden · 칸 안·숫자 아래(겹침 0) · is-empty is-memo · '
           'aria-label 「%s」 · data-mood="" · 버튼 · 이모지 없음' % (k14, c14['dotW'], c14['dotH'], c14['dotRadius'], c14['aria']))
    else:
        bad('메모만 있는 날 점 이상: %s' % c14)
    dc = dot_contrast(c14) if c14 and c14['dot'] else None
    if dc is not None and dc >= 4.5:
        ok('메모 점 라이트 대비: %.2f:1 (%s on %s, ≥4.5 · 1.4.11 3:1 초과)' % (dc, c14['dotBg'], c14['cellBg']))
    else:
        bad('메모 점 라이트 대비 부족: %s' % dc)
    if c5 and not c5['dot'] and not c5['memo'] and c5['empty'] and c5['aria'] == '12월 5일 · 기록 추가' \
            and c6 and not c6['dot'] and c6['aria'] == '12월 6일 · 기록 추가' \
            and c16 and not c16['dot'] and c16['filled'] and c16['aria'] == '12월 16일 · 매우 나쁨 · 기록 보기' \
            and c18 and not c18['dot'] and c18['filled'] \
            and c25 and not c25['dot'] and c25['tag'] == 'SPAN' and c25['future']:
        ok('완전 빈 날(%s·%s)은 점 없음·「기록 추가」 · 기분만 있는 날(%s)·기분+메모(%s) 점 없음 · 미래 날(%s) 점 없음'
           % (k5, k6, k16, k18, k25))
    else:
        bad('점 분류 이상: %s / %s / %s / %s / %s' % (c5, c6, c16, c18, c25))
    a1 = page.evaluate(CELL_JS)
    memo_days = [c for c in a1['cells'] if c['dot']]
    if len(memo_days) == 1 and memo_days[0]['key'] == k14:
        ok('이번 달 점은 메모만 있는 날 1곳(%s)뿐 (기분 기록 7일·빈 날 15칸과 구분)' % k14)
    else:
        bad('이번 달 점 개수 이상: %s' % [c['key'] for c in memo_days])
    if all(c['w'] >= 44 and c['h'] >= 44 for c in a1['cells'] if c['tag'] == 'BUTTON'):
        ok('390 터치 영역: 메모 점 버튼 포함 최소 %.2f×%.2fpx (≥44px · 정사각형)' % (min(c['w'] for c in a1['cells'] if c['tag'] == 'BUTTON'), min(c['h'] for c in a1['cells'] if c['tag'] == 'BUTTON')))
    else:
        bad('390 터치 영역 미달: %s' % [(c['key'], c['w'], c['h']) for c in a1['cells'] if c['tag'] == 'BUTTON' and (c['w'] < 44 or c['h'] < 44)][:3])
    t0 = page.evaluate(TAP_PROBE_JS)
    te0 = verify_tap(t0, 'cur')
    if not te0:
        ok('달력 태그·data-act·aria·aria-current·안내 문구(「%s」): 1.37.0 기대와 일치' % HINT_TEXT)
    else:
        bad('달력 마크업 이상: %s' % te0[:4])
    page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
    page.wait_for_timeout(250)
    page.screenshot(path=os.path.join(OUT, 'cal-390.png'))

    # (2) 빈 날(12/5) 시트: 삭제 숨김 → 기분 고르면 나타남 → 닫기 → 다시 열기 → 삭제 → 빈 날 복귀
    page.click('#month-mood-cal button[data-key="%s"]' % k5)
    page.wait_for_timeout(420)
    m1 = page.evaluate(MODAL_JS)
    rel5 = page.evaluate('(k) => ND.Logic.relativeDay(k)', k5)
    me1 = check_modal(m1, k5, '', '', rel5, 'empty')
    sh1 = page.evaluate(SHEET_JS)
    if not me1 and sh1['open'] and not sh1['hasDel'] and sh1['acts'] == ['modal-close', 'diary-save'] \
            and '기록 삭제' not in sh1['footText'] and '닫기' in sh1['footText'] and '저장' in sh1['footText'] \
            and not sh1['modalHasDelText'] and not sh1['footOverflow'] and not sh1['modalOverflow']:
        ok('빈 날(%s) 시트: 「기록 삭제」 없음 · footer 버튼은 [닫기, 저장] 2개 · 시트 글자에 \'기록 삭제\' 없음 · 넘침 0'
           % k5)
    else:
        bad('빈 날 시트 이상: %s / %s / %s' % (me1, sh1, page.evaluate("() => document.querySelector('#modal-root .modal__foot') && document.querySelector('#modal-root .modal__foot').innerHTML.slice(0,400)")))
    page.screenshot(path=os.path.join(OUT, 'empty-sheet-390.png'))
    page.click('#modal-root .mood-btn[data-value="4"]')
    page.wait_for_timeout(340)
    sh2 = page.evaluate(SHEET_JS)
    m2 = page.evaluate(MODAL_JS)
    st_after_pick = page.evaluate("(k) => { const r = ND.App.getState().logs[k] || {}; return {mood: r.mood, note: r.note}; }", k5)
    if sh2['hasDel'] and sh2['delTxt'] == '기록 삭제' and sh2['acts'] == ['diary-clear', 'modal-close', 'diary-save'] \
            and str(m2.get('activeValue')) == '4' and str(st_after_pick['mood']) == '4':
        ok('빈 날 시트에서 기분 「좋음」 고름 → 그 날짜 기분 기록 생기고 그 자리에서 「기록 삭제」 나타남 (버튼 3개)')
    else:
        bad('기분 선택 뒤 삭제 버튼 이상: %s / %s / %s' % (sh2, m2.get('activeValue'), st_after_pick))
    page.click('#modal-root [data-act="modal-close"]')
    page.wait_for_timeout(360)
    a2 = page.evaluate(CELL_JS)
    c5b = cell_by_key(a2, k5)
    if c5b and c5b['filled'] and not c5b['dot'] and c5b['aria'] == '12월 5일 · 좋음 · 기록 보기':
        ok('시트 닫기 → 달력 %s 칸이 채운 버튼 「%s」(점 없음) · data-total %s' % (k5, c5b['aria'], a2['total']))
    else:
        bad('기분 저장 뒤 달력 이상: %s' % c5b)
    page.click('#month-mood-cal button[data-key="%s"]' % k5)
    page.wait_for_timeout(400)
    sh3 = page.evaluate(SHEET_JS)
    m3 = page.evaluate(MODAL_JS)
    if sh3['hasDel'] and str(m3.get('activeValue')) == '4':
        ok('기분만 있는 날(%s) 다시 열기 → 기분 4 선택 · 「기록 삭제」 있음' % k5)
    else:
        bad('기분만 있는 날 재열기 이상: %s / %s' % (sh3, m3.get('activeValue')))
    page.click('#modal-root [data-act="diary-clear"]')
    page.wait_for_timeout(340)
    sc = page.evaluate(SHEET_JS)
    if sc['confirm']['open'] and sc['confirm']['title'] == '이 날의 기록을 지울까요?':
        ok('「기록 삭제」 누름 → 기존 확인 시트(「이 날의 기록을 지울까요?」) 그대로')
    else:
        bad('삭제 확인 시트 이상: %s' % sc)
    page.click('#modal-root [data-act="confirm-ok"]')
    page.wait_for_timeout(520)
    after_del = page.evaluate("""(k) => { const r = ND.App.getState().logs[k] || null; const cal = document.querySelector('#month-mood-cal');
      const b = cal ? cal.querySelector('button[data-key="' + k + '"]') : null;
      const ts = document.querySelectorAll('.toast__text'); const t = ts[ts.length - 1];
      return {log: r, modal: !!document.querySelector('#modal-root .modal'), toast: t ? t.textContent : null,
        aria: b ? b.getAttribute('aria-label') : null, cls: b ? b.className : null, dot: !!(b && b.querySelector('.mood-cal__memo-dot'))}; }""", k5)
    if after_del['log'] is None and not after_del['modal'] and after_del['toast'] == '기록을 지웠어요' \
            and after_del['aria'] == '12월 5일 · 기록 추가' and not after_del['dot'] and 'is-empty' in (after_del['cls'] or '') \
            and 'is-memo' not in (after_del['cls'] or ''):
        ok('기록 삭제 확인 → 기분 기록 지워짐 · 토스트 「기록을 지웠어요」 · 달력 %s 칸 「기록 추가」 · 점 없음' % k5)
    else:
        bad('기록 삭제 결과 이상: %s' % after_del)
    page.click('#month-mood-cal button[data-key="%s"]' % k5)
    page.wait_for_timeout(400)
    sh4 = page.evaluate(SHEET_JS)
    if not sh4['hasDel'] and sh4['acts'] == ['modal-close', 'diary-save']:
        ok('지운 뒤 빈 날(%s) 다시 열기 → 「기록 삭제」 다시 숨김' % k5)
    else:
        bad('삭제 뒤 빈 날 시트 이상: %s' % sh4)
    page.click('#modal-root [data-act="modal-close"]')
    page.wait_for_timeout(320)

    # (3) 빈 날(12/6)에 메모만 저장 → 점 생김 · 삭제 있음 → 삭제 → 점 사라짐
    page.click('#month-mood-cal button[data-key="%s"]' % k6)
    page.wait_for_timeout(400)
    sh5 = page.evaluate(SHEET_JS)
    page.fill('#modal-root #d-note', '기분 없이 남긴 메모')
    page.click('#modal-root [data-act="diary-save"]')
    page.wait_for_timeout(520)
    s6 = page.evaluate("""(k) => { const log = ND.App.getState().logs[k] || {}; const b = document.querySelector('#month-mood-cal button[data-key="' + k + '"]');
      const a = document.querySelector('#month-mood-cal'); const ts = document.querySelectorAll('.toast__text'); const t = ts[ts.length - 1];
      return {note: log.note, mood: log.mood, aria: b ? b.getAttribute('aria-label') : null, cls: b ? b.className : null,
        dot: !!(b && b.querySelector('.mood-cal__memo-dot')), total: a ? a.getAttribute('data-total') : null,
        toast: t ? t.textContent : null}; }""", k6)
    if not sh5['hasDel'] and s6['note'] == '기분 없이 남긴 메모' and s6['mood'] is None and s6['dot'] \
            and 'is-memo' in (s6['cls'] or '') and 'is-empty' in (s6['cls'] or '') \
            and s6['aria'] == '12월 6일 · 메모 있음 · 기록 보기' and s6['total'] == '7' and s6['toast'] == '기록했어요':
        ok('빈 날(%s) 시트(삭제 없음)에서 메모만 저장 → 달력에 점 생김 · 「%s」 · is-memo · 기분 통계 7일 유지 · 토스트 「기록했어요」'
           % (k6, s6['aria']))
    else:
        bad('메모만 저장 결과 이상: %s / %s' % (sh5, s6))
    page.screenshot(path=os.path.join(OUT, 'memo-only-cal-390.png'))
    page.wait_for_timeout(2400)
    page.click('#month-mood-cal button[data-key="%s"]' % k6)
    page.wait_for_timeout(420)
    sh6 = page.evaluate(SHEET_JS)
    me6 = check_modal(page.evaluate(MODAL_JS), k6, '', '기분 없이 남긴 메모', page.evaluate('(k) => ND.Logic.relativeDay(k)', k6), 'memo-only')
    if not me6 and sh6['hasDel'] and sh6['acts'] == ['diary-clear', 'modal-close', 'diary-save']:
        ok('메모만 있는 날(%s) 다시 열기 → 메모 「기분 없이 남긴 메모」 · 기분 선택 없음 · 「기록 삭제」 있음(메모도 지울 기록)' % k6)
    else:
        bad('메모만 있는 날 재열기 이상: %s / %s' % (me6, sh6))
    page.screenshot(path=os.path.join(OUT, 'memo-sheet-390.png'))
    page.click('#modal-root [data-act="diary-clear"]')
    page.wait_for_timeout(340)
    page.click('#modal-root [data-act="confirm-ok"]')
    page.wait_for_timeout(520)
    d6 = page.evaluate("""(k) => { const log = ND.App.getState().logs[k] || null; const b = document.querySelector('#month-mood-cal button[data-key="' + k + '"]');
      return {log: log, aria: b ? b.getAttribute('aria-label') : null, cls: b ? b.className : null, dot: !!(b && b.querySelector('.mood-cal__memo-dot'))}; }""", k6)
    if d6['log'] is None and d6['aria'] == '12월 6일 · 기록 추가' and not d6['dot'] and 'is-memo' not in (d6['cls'] or ''):
        ok('메모만 있는 날 「기록 삭제」 → 기록·점 모두 사라짐 · 달력 「%s」' % d6['aria'])
    else:
        bad('메모만 있는 날 삭제 결과 이상: %s' % d6)
    page.click('#month-mood-cal button[data-key="%s"]' % k6)
    page.wait_for_timeout(400)
    sh7 = page.evaluate(SHEET_JS)
    if not sh7['hasDel']:
        ok('메모 삭제 뒤(%s) 다시 열기 → 「기록 삭제」 숨김' % k6)
    else:
        bad('메모 삭제 뒤 시트 이상: %s' % sh7)
    page.click('#modal-root [data-act="modal-close"]')
    page.wait_for_timeout(2400)

    # (4) 메모만 있는 기존 날(12/14) · 기분만 있는 날(12/16) — 수정 모드 삭제 표시
    page.click('#month-mood-cal button[data-key="%s"]' % k14)
    page.wait_for_timeout(420)
    m14 = page.evaluate(MODAL_JS)
    sh14 = page.evaluate(SHEET_JS)
    me14 = check_modal(m14, k14, '', '일기만 있는 날', page.evaluate('(k) => ND.Logic.relativeDay(k)', k14), 'seed-memo')
    if not me14 and sh14['hasDel'] and sh14['delTxt'] == '기록 삭제':
        ok('메모만 있는 날(%s) 시트: 메모 「일기만 있는 날」 · 기분 선택 없음 · 「기록 삭제」 표시(1.30.0과 같은 수정 모드)' % k14)
    else:
        bad('메모만 있는 날(%s) 시트 이상: %s / %s' % (k14, me14, sh14))
    page.screenshot(path=os.path.join(OUT, 'edit-sheet-390.png'))
    page.click('#modal-root [data-act="modal-close"]')
    page.wait_for_timeout(320)
    page.click('#month-mood-cal button[data-key="%s"]' % k16)
    page.wait_for_timeout(420)
    m16 = page.evaluate(MODAL_JS)
    sh16 = page.evaluate(SHEET_JS)
    if sh16['hasDel'] and str(m16.get('activeValue')) == '1' and (m16.get('note') or '') == '':
        ok('기분만 있는 날(%s): 기분 1 선택 · 메모 빈칸 · 「기록 삭제」 표시' % k16)
    else:
        bad('기분만 있는 날(%s) 이상: %s / %s' % (k16, m16, sh16))
    page.click('#modal-root [data-act="modal-close"]')
    page.wait_for_timeout(300)

    # (5) 공백만 메모('   ') 로그 — 진짜 빈 날(trim 기준)
    k15 = cur + '-15'
    page.evaluate("""(k) => { const s = ND.App.getState(); s.logs[k] = {mood: null, note: '   ', updatedAt: new Date().toISOString()};
      ND.App.setState(s); document.querySelector('.nav-item[data-tab="records"]').click(); }""", k15)
    page.wait_for_timeout(480)
    a5 = page.evaluate(CELL_JS)
    c15 = cell_by_key(a5, k15)
    page.click('#month-mood-cal button[data-key="%s"]' % k15)
    page.wait_for_timeout(400)
    sh15 = page.evaluate(SHEET_JS)
    if c15 and not c15['dot'] and not c15['memo'] and c15['aria'] == '12월 15일 · 기록 추가' and not sh15['hasDel']:
        ok('공백만 메모(\'   \') 로그가 있는 날(%s): 점 없음 · 「기록 추가」 · 시트 「기록 삭제」 숨김 (trim 기준 진짜 빈 날)' % k15)
    else:
        bad('공백 메모 처리 이상: %s / %s' % (c15, sh15))
    page.click('#modal-root [data-act="modal-close"]')
    page.wait_for_timeout(280)
    page.evaluate("""(k) => { const s = ND.App.getState(); delete s.logs[k]; ND.App.setState(s); document.querySelector('.nav-item[data-tab="records"]').click(); }""", k15)
    page.wait_for_timeout(400)

    # (6) 키보드: ‹ 버튼부터 Tab으로 12/14 메모 날 버튼 도달 · :focus-visible · Enter로 시트
    page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
    page.wait_for_timeout(220)
    page.evaluate("() => { document.querySelector('#month-mood-mini [data-act=\"mood-month-prev\"]').focus(); }")
    found = None
    for _ in range(30):
        page.keyboard.press('Tab')
        page.wait_for_timeout(40)
        act = page.evaluate("""() => { const el = document.activeElement; if (!el) return null;
          const cs = getComputedStyle(el); return {tag: el.tagName, act: el.getAttribute('data-act'), key: el.getAttribute('data-key'),
            outline: cs.outlineStyle, ow: parseFloat(cs.outlineWidth)}; }""")
        if act and act['key'] == k14:
            found = act
            break
    if found and found['tag'] == 'BUTTON' and found['act'] == 'diary-open' and found['outline'] != 'none' and found['ow'] >= 2:
        ok('키보드 Tab: 12/14 메모 날 버튼이 탭 순서에 있고 도달 · :focus-visible %s %.1fpx' % (found['outline'], found['ow']))
    else:
        bad('키보드 도달 이상: %s' % found)
    page.keyboard.press('Enter')
    page.wait_for_timeout(420)
    shk = page.evaluate(SHEET_JS)
    mk = page.evaluate(MODAL_JS)
    if shk['open'] and mk.get('sub') == page.evaluate('(k) => ND.Logic.relativeDay(k)', k14) and shk['hasDel']:
        ok('메모 날 버튼 Enter → 그 날짜 시트 열림(%s) · 「기록 삭제」 표시' % mk.get('sub'))
    else:
        bad('키보드 Enter 시트 이상: %s / %s' % (shk, mk.get('sub')))
    page.click('#modal-root [data-act="modal-close"]')
    page.wait_for_timeout(300)

    # (7) ‹ 지난달: 11/7 메모 점 · 11/3 채운 날 · 11/10 빈 날
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(480)
    a7 = page.evaluate(CELL_JS)
    pm7, pm3, pm10 = cell_by_key(a7, pm + '-07'), cell_by_key(a7, pm + '-03'), cell_by_key(a7, pm + '-10')
    t7 = page.evaluate(TAP_PROBE_JS)
    te7 = verify_tap(t7, 'prev')
    if pm7 and dot_shape_ok(pm7) and pm7['aria'] == '11월 7일 · 메모 있음 · 기록 보기' \
            and pm3 and pm3['filled'] and not pm3['dot'] and pm10 and not pm10['dot'] and pm10['aria'] == '11월 10일 · 기록 추가' \
            and not te7 and a7['month'] == pm:
        ok('‹ 지난달(%s): 11월 7일 메모 점 + 「%s」 · 11월 3일 채운 날 점 없음 · 11월 10일 빈 날 점 없음·「기록 추가」 · 칸 %d개'
           % (pm, pm7['aria'], len(a7['cells'])))
    else:
        bad('지난달 달력 이상: %s / %s / %s / %s' % (pm7, pm3, pm10, te7[:3]))
    if pm7 and dot_shape_ok(pm7) and dot_contrast(pm7) >= 4.5:
        ok('지난달 메모 점 라이트 대비 %.2f:1 · 칸 크기 %.2fpx' % (dot_contrast(pm7), pm7['w']))
    else:
        bad('지난달 메모 점 이상: %s' % pm7)
    page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
    page.wait_for_timeout(220)
    page.screenshot(path=os.path.join(OUT, 'prev-390.png'))
    page.click('#month-mood-mini [data-act="mood-month-current"]')
    page.wait_for_timeout(460)
    a8 = page.evaluate(CELL_JS)
    if a8['month'] == cur and cell_by_key(a8, k14)['dot'] and cell_by_key(a8, k14)['aria'] == '12월 14일 · 메모 있음 · 기록 보기':
        ok('「이번 달 보기」 복귀: 12/14 메모 점·aria 유지')
    else:
        bad('이번 달 복귀 이상: %s' % cell_by_key(a8, k14))

    if not errs and not [u for u in failed if 'favicon' not in u]:
        ok('메모 점·삭제 숨김 흐름 콘솔·페이지·요청 오류 0')
    else:
        bad('메모 점·삭제 숨김 흐름 오류: %s %s' % (errs[:2], failed[:2]))
    page.close()


# ── 4. 다크 모드 대비 ────────────────────────────────────────────────────────
def dark_contrast_checks(ctx):
    print('· 4. 화면 — 다크 모드 대비 (메모 점 6.87:1 · 빈 날/메모 날 시트 · 지난달 · 글자 크게)')
    page = ctx.new_page()
    errs = []
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'AudioContext' not in m.text else None)
    page.on('pageerror', lambda e: errs.append(str(e)) if 'AudioContext' not in str(e) else None)
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(SEED_UI, {})
    page.wait_for_timeout(600)
    sd = page.evaluate('() => window.__seed')
    cur, pm = sd['cur'], sd['pm']
    k14, k5 = cur + '-14', cur + '-05'
    page.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'dark'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
    page.wait_for_timeout(500)

    def audit(label, root='#screen'):
        page.wait_for_timeout(360)
        r = page.evaluate(VT.AUDIT_JS, {'root': root})
        if not r['textItems'] and not r['borderItems']:
            ok('다크 대비 %s — 글자·테두리 4.5:1 미만 0' % label)
        else:
            bad('다크 대비 %s — 글자 %d · 테두리 %d건: %s' % (label, len(r['textItems']), len(r['borderItems']), fmt_fails(r)))

    audit('기록(다크 · 메모 점·달력·안내 문구)')
    a0 = page.evaluate(CELL_JS)
    c14 = cell_by_key(a0, k14)
    dc0 = dot_contrast(c14) if c14 and c14['dot'] else None
    if c14 and dot_shape_ok(c14) and dc0 is not None and dc0 >= 4.5:
        ok('다크 메모 점: %.2f:1 (%s on %s ≥4.5) · 5×5px · 칸 안·숫자 아래' % (dc0, c14['dotBg'], c14['cellBg']))
    else:
        bad('다크 메모 점 이상: %s / %s' % (dc0, c14))
    cc0 = V8.calendar_contrast(page.evaluate(V8.PROBE_JS))
    hc0 = hint_contrast(page.evaluate(TAP_PROBE_JS))
    if cc0 and cc0['min'] >= 4.5 and hc0 is not None and hc0 >= 4.5:
        ok('다크 달력 글자 대비: 칸 %d개 최소 %.2f(%s) · 안내 문구 %.2f' % (cc0['n'], cc0['min'], cc0['who'], hc0))
    else:
        bad('다크 달력 대비 부족: %s / 안내 %.2f' % (cc0, hc0 if hc0 else 0))

    # 빈 날 시트(삭제 숨김) 다크 대비
    page.click('#month-mood-cal button[data-key="%s"]' % k5)
    page.wait_for_timeout(420)
    shd0 = page.evaluate(SHEET_JS)
    audit('빈 날에서 연 「기분과 한 줄 일기」 시트(다크 · 삭제 숨김)', '#modal-root')
    if not shd0['hasDel']:
        ok('다크 빈 날 시트: 「기록 삭제」 없음 · footer 2버튼')
    else:
        bad('다크 빈 날 시트에 삭제 버튼 있음: %s' % shd0)
    page.screenshot(path=os.path.join(OUT, 'dark-empty-sheet-390.png'))
    page.click('#modal-root [data-act="modal-close"]')
    page.wait_for_timeout(300)

    # 메모만 있는 날 시트(삭제 표시) 다크 대비
    page.click('#month-mood-cal button[data-key="%s"]' % k14)
    page.wait_for_timeout(420)
    shd1 = page.evaluate(SHEET_JS)
    audit('메모만 있는 날 「기분과 한 줄 일기」 시트(다크 · 삭제 표시)', '#modal-root')
    if shd1['hasDel']:
        ok('다크 메모만 있는 날 시트: 「기록 삭제」 표시')
    else:
        bad('다크 메모만 있는 날 시트에 삭제 버튼 없음: %s' % shd1)
    page.screenshot(path=os.path.join(OUT, 'dark-memo-sheet-390.png'))
    page.click('#modal-root [data-act="modal-close"]')
    page.wait_for_timeout(300)

    # 지난달 다크
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(460)
    audit('기록(다크 · 지난달 메모 점·빈 날·안내 문구)')
    a1 = page.evaluate(CELL_JS)
    p7 = cell_by_key(a1, pm + '-07')
    if p7 and dot_shape_ok(p7) and dot_contrast(p7) >= 4.5:
        ok('다크 지난달 메모 점(11월 7일): %.2f:1' % dot_contrast(p7))
    else:
        bad('다크 지난달 메모 점 이상: %s' % p7)
    cc1 = V8.calendar_contrast(page.evaluate(V8.PROBE_JS))
    if cc1 and cc1['min'] >= 4.5:
        ok('다크 지난달 달력 글자 대비 최소 %.2f' % cc1['min'])
    else:
        bad('다크 지난달 대비 부족: %s' % cc1)
    page.click('#month-mood-mini [data-act="mood-month-current"]')
    page.wait_for_timeout(420)

    # 글자 크게 다크
    page.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
    page.wait_for_timeout(420)
    audit('기록(다크 · 글자 크게 · 메모 점·달력·안내 문구)')
    a2 = page.evaluate(CELL_JS)
    c14b = cell_by_key(a2, k14)
    if c14b and dot_shape_ok(c14b) and dot_contrast(c14b) >= 4.5 and c14b['dotW'] == 5:
        ok('다크 글자 크게: 메모 점 5×5px · %.2f:1 · 칸 안·겹침 0' % dot_contrast(c14b))
    else:
        bad('다크 글자 크게 메모 점 이상: %s' % c14b)
    cc2 = V8.calendar_contrast(page.evaluate(V8.PROBE_JS))
    hc2 = hint_contrast(page.evaluate(TAP_PROBE_JS))
    if cc2 and cc2['min'] >= 4.5 and hc2 is not None and hc2 >= 4.5:
        ok('다크 글자 크게: 달력 글자 최소 %.2f · 안내 %.2f' % (cc2['min'], hc2))
    else:
        bad('다크 글자 크게 대비 이상: %s / %s' % (cc2, hc2))
    page.evaluate("() => ND.Storage.setFontPref('normal')")

    if not errs:
        ok('다크 대비 점검 중 콘솔·페이지 오류 0')
    else:
        bad('다크 대비 점검 오류: %s' % errs[:3])
    page.close()


# ── 5. 레이아웃 (390·320 · 글자 크게) ────────────────────────────────────────
def layout_checks(browser):
    print('· 5. 레이아웃 — 390×844 · 320×568 (글자 크게 · 메모 점 · 빈 날/메모 날 시트 footer)')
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
        page.evaluate(SEED_UI, {})
        page.wait_for_timeout(600)
        sd = page.evaluate('() => window.__seed')
        cur, pm = sd['cur'], sd['pm']
        k14, k5 = cur + '-14', cur + '-05'
        page.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        page.wait_for_timeout(480)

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

        probe('기록 · 이번 달(메모 점·빈 날 버튼·미래 칸)')
        a0 = page.evaluate(CELL_JS)
        r0 = page.evaluate(V8.PROBE_JS)
        t0 = page.evaluate(TAP_PROBE_JS)
        e0 = V8.verify_calendar(r0, sd, 'layout-cur') + verify_tap(t0, 'layout-cur', large=True)
        c14 = cell_by_key(a0, k14)
        if e0:
            fails.append('기록 · 이번 달 달력: %s' % e0[:3])
        if not (c14 and dot_shape_ok(c14)):
            fails.append('메모 점 기하 이상: %s' % c14)
        if w == 390:
            if t0['minBtnW'] >= 44 and t0['minBtnH'] >= 44:
                ok('390 글자 크게: 메모 점 버튼 포함 최소 %.2f×%.2fpx (≥44px 유지) · 점 %.0fpx 칸 안' % (t0['minBtnW'], t0['minBtnH'], c14['dotW']))
            else:
                fails.append('390 글자 크게 버튼 %.2f×%.2f < 44' % (t0['minBtnW'], t0['minBtnH']))
        else:
            max_theory = t0['calW'] / 7.0
            if t0['minBtnW'] >= 32 and t0['minBtnH'] >= 32 and max_theory < 44:
                ok('320 글자 크게: %.2f×%.2fpx — 카드 안 최대 칸 폭(%.1fpx)도 44px 미만이라 물리 한계(1.29.0~1.30.0과 같은 크기) · 점 %.0fpx 칸 안·겹침 0'
                   % (t0['minBtnW'], t0['minBtnH'], max_theory, c14['dotW']))
            else:
                fails.append('320 버튼 크기 예상 밖: %.2f×%.2f (max_theory %.1f)' % (t0['minBtnW'], t0['minBtnH'], max_theory))
        page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        page.wait_for_timeout(240)
        page.screenshot(path=os.path.join(OUT, 'cal-%d-large.png' % w))

        # 빈 날 시트(삭제 숨김 · 2버튼)
        page.click('#month-mood-cal button[data-key="%s"]' % k5)
        page.wait_for_timeout(420)
        sh0 = page.evaluate(SHEET_JS)
        probe('빈 날 「기분과 한 줄 일기」 시트 (삭제 숨김)', '#modal-root')
        if sh0['hasDel'] or sh0['acts'] != ['modal-close', 'diary-save'] or sh0['footOverflow'] or sh0['modalOverflow']:
            fails.append('빈 날 시트 footer 이상: %s' % sh0)
        if w == 320:
            page.screenshot(path=os.path.join(OUT, 'empty-sheet-320-large.png'))
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(320)

        # 메모 날 시트(삭제 표시 · 3버튼)
        page.click('#month-mood-cal button[data-key="%s"]' % k14)
        page.wait_for_timeout(420)
        sh1 = page.evaluate(SHEET_JS)
        probe('메모만 있는 날 「기분과 한 줄 일기」 시트 (삭제 표시)', '#modal-root')
        if not sh1['hasDel'] or sh1['acts'] != ['diary-clear', 'modal-close', 'diary-save'] or sh1['footOverflow'] or sh1['modalOverflow']:
            fails.append('메모 날 시트 footer 이상: %s' % sh1)
        if w == 320:
            page.screenshot(path=os.path.join(OUT, 'memo-sheet-320-large.png'))
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(320)

        # 지난달
        page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        page.wait_for_timeout(220)
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        probe('기록 · 지난달(메모 점·빈 날 버튼 30칸·안내 문구)')
        a1 = page.evaluate(CELL_JS)
        t1 = page.evaluate(TAP_PROBE_JS)
        e1 = V8.verify_calendar(page.evaluate(V8.PROBE_JS), sd, 'layout-prev') + verify_tap(t1, 'layout-prev', large=True)
        p7 = cell_by_key(a1, pm + '-07')
        if e1:
            fails.append('기록 · 지난달 달력: %s' % e1[:3])
        if not (p7 and dot_shape_ok(p7)):
            fails.append('지난달 메모 점 기하 이상: %s' % p7)
        page.click('#month-mood-mini [data-act="mood-month-current"]')
        page.wait_for_timeout(360)

        # 일반 글자 크기에서도 점·칸 유지
        page.evaluate("() => { ND.Storage.setFontPref('normal'); const s = ND.App.getState(); ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        page.wait_for_timeout(420)
        a2 = page.evaluate(CELL_JS)
        c14n = cell_by_key(a2, k14)
        if not (c14n and dot_shape_ok(c14n) and c14n['dotW'] == 5):
            fails.append('일반 글자 크기 메모 점 이상: %s' % c14n)

        if not fails:
            ok('%d×%d 글자 크게: 탭 · 이번 달·지난달(메모 점 포함)·빈 날/메모 날 시트 — 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 칸 겹침 0 · footer 넘침 0'
               % (w, h))
        else:
            bad('%d 레이아웃 실패 %d: %s' % (w, len(fails), fails[:5]))
        if not errs and not [u for u in failed if 'favicon' not in u]:
            ok('%d 레이아웃 점검 오류 0' % w)
        else:
            bad('%d 오류: %s %s' % (w, errs[:2], failed[:2]))
        ctx.close()


# ── 6. dist 단일 파일 (assets 없이) ──────────────────────────────────────────
def dist_checks(browser):
    print('· 6. dist 단일 파일 (assets 없이)')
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
    cur = sd['cur']
    k14, k5 = cur + '-14', cur + '-05'
    a0 = page.evaluate(CELL_JS)
    c14, c5 = cell_by_key(a0, k14), cell_by_key(a0, k5)
    page.click('#month-mood-cal button[data-key="%s"]' % k5)
    page.wait_for_timeout(420)
    sh0 = page.evaluate(SHEET_JS)
    me0 = check_modal(page.evaluate(MODAL_JS), k5, '', '', page.evaluate('(k) => ND.Logic.relativeDay(k)', k5), 'dist-empty')
    page.click('#modal-root [data-act="modal-close"]')
    page.wait_for_timeout(300)
    page.click('#month-mood-cal button[data-key="%s"]' % k14)
    page.wait_for_timeout(420)
    sh1 = page.evaluate(SHEET_JS)
    page.click('#modal-root [data-act="modal-close"]')
    page.wait_for_timeout(300)
    # 빈 날(12/5)에 메모만 저장 → 점 · 다시 열면 삭제 있음
    page.click('#month-mood-cal button[data-key="%s"]' % k5)
    page.wait_for_timeout(420)
    page.fill('#modal-root #d-note', 'dist 메모만 남김')
    page.click('#modal-root [data-act="diary-save"]')
    page.wait_for_timeout(520)
    a1 = page.evaluate(CELL_JS)
    c5b = cell_by_key(a1, k5)
    page.click('#month-mood-cal button[data-key="%s"]' % k5)
    page.wait_for_timeout(420)
    sh2 = page.evaluate(SHEET_JS)
    if (ver == '1.37.0' and c14 and dot_shape_ok(c14) and c14['aria'] == '12월 14일 · 메모 있음 · 기록 보기'
            and c5 and not c5['dot'] and c5['aria'] == '12월 5일 · 기록 추가'
            and not me0 and not sh0['hasDel'] and sh0['acts'] == ['modal-close', 'diary-save']
            and sh1['hasDel'] and c5b and dot_shape_ok(c5b) and c5b['aria'] == '12월 5일 · 메모 있음 · 기록 보기'
            and sh2['hasDel'] and not errs and not [u for u in failed if 'favicon' not in u]):
        ok('dist 단일 파일: 버전 1.37.0 · 12/14 메모 점·aria · 빈 날 시트 삭제 없음 · 메모만 저장 → 점 생김 · 다시 열면 삭제 있음 · 오류 0')
    else:
        bad('dist 단일 파일 이상: ver %s / c14 %s / c5 %s / sh0 %s / sh1 %s / c5b %s / sh2 %s / err %s %s'
            % (ver, c14, c5, sh0.get('acts'), sh1.get('acts'), c5b, sh2.get('acts'), errs[:2], failed[:2]))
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
    print('1.31.0(1.37.0 갱신) 메모 점·빈 날 삭제 숨김 검증 통과 (%d개)' % len(checks))
