#!/usr/bin/env python3
"""NOAH Daily 1.29.0 신규 검증(1.35.0에서 버전·빈 날 span 단언 갱신): 기분 달력 날짜 눌러 그날 기록 열기.

확인 항목
  · 정적: 버전 1.29.0 · sw 캐시 noah-daily-v1.29.0-1 · schemaVersion 2 유지(새 저장 필드 0) ·
    app(monthMoodCalendarHtml — 기록 있는 날 <button type=button data-act=diary-open> + aria-label 「12월 17일 · 좋음 · 기록 보기」 +
    오늘 aria-current=date · 기록 없는 날 span aria-hidden(버튼 아님) · role=group · 안내 문구 .mood-cal__hint) ·
    css(1.29.0 블록 — 여백·간격 조정으로 390에서 44px 이상 · button 리셋·:active·:focus-visible · hint 글자 크게 짝) ·
    px font-size 전부 html[data-font="large"] ×1.125 짝 · 1.28.0/1.27.0/1.26.0/1.25.0/1.24.0 블록 유지 ·
    docs 2개 · README · 레퍼런스 메모 · dist 1.29.0/data URI 93/2,900KB 미만
  · 로직: 변경 0 — 버전·스키마·상태 키 그대로 · 기분 값→라벨(매우 좋음~매우 나쁨)·moodMonthStats 그대로
  · 화면(390×844):
    - 이번 달: 칸별 태그·data-act·data-key·aria-label·aria-current(오늘 1개)·aria-hidden(빈 날) 대조 · role=group ·
      요일 머리만 aria-hidden · 달력 칸 최소 너비·높이 ≥ 44px(정사각형·겹침 0) · 안내 문구
    - 탭: 기록 있는 날(일기 있는 날) 탭 → 「기분과 한 줄 일기」 시트 · 날짜(relativeDay)·기분 선택·메모 일치 · 닫기 후 기록 탭·달력 유지
      → 일기 없는 날 탭 → 메모 칸 비어 있음 · 메모 고쳐 저장 → 그 날짜 로그만 바뀜(기분 유지)·달력 그대로
    - 키보드: ‹ 다음 Tab으로 달력 버튼 도달 · :focus-visible 테두리 · Enter/Space로 시트 열림 · 기록 없는 날은 버튼 아님(탭해도 무반응)
    - ‹ 지난달: 그 달 날짜로 aria-label·data-key · 오늘 표시 0 · 탭 → 지난달 그 날짜 시트(기분·메모 일치) · 두 달 전도 동작 ·
      「이번 달 보기」 복귀 · 잘못된 기분 값(9)은 빈 칸(버튼 아님) · 기록 없는 달·기분 0은 달력 없음
    - 다크 대비: 기록 탭(이번 달·지난달·글자 크게) + 연 시트 — 글자·테두리 4.5:1 미만 0 · 달력·안내 문구 대비 ≥ 4.5
    - 레이아웃(390·320, 글자 크게): 탭 5개 + 기록 달 이동 — 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 칸 겹침 0 ·
      390은 칸 ≥ 44px, 320은 물리 한계로 44px 미만임을 수치와 함께 기록(기준을 낮추지 않고 44 > 카드 안 최대 칸 폭 확인)
    - 스크린샷: .tmp/v1290test/cal-390.png · modal-390.png · prev-390.png · modal-prev-390.png · cal-390-large.png ·
      cal-320.png · cal-320-large.png · modal-320.png
  · dist 단일 파일(assets 없이): 1.29.0 실행 · 달력 버튼 탭 → 시트 · ‹ 지난달 버튼 탭 → 그 달 시트 · 오류 0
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
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v1290test')
os.makedirs(OUT, exist_ok=True)
RESEARCH = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'research', 'noah-daily-mood-calendar-tap-refs.md')


def _load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, 'tools', fname))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


VT = _load('v1230test', 'v1230test.py')
V7 = _load('v1270test', 'v1270test.py')
V8 = _load('v1280test', 'v1280test.py')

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

# ── 화면 JS: 달력 칸의 태그·버튼 속성·aria-label·안내 문구 ─────────────────────
TAP_PROBE_JS = r"""() => {
  const q = (s) => document.querySelector(s);
  const cal = q('#month-mood-cal');
  if (!cal) return {none: true};
  const st = ND.App.getState(), L = ND.Logic, T = L.todayKey();
  const grid = cal.querySelector('.mood-cal__grid');
  const dows = cal.querySelector('.mood-cal__dows');
  const shown = cal.getAttribute('data-month');
  const y = Number(shown.slice(0, 4)), m0 = Number(shown.slice(5, 7)) - 1;
  const pad2 = (n) => (n < 10 ? '0' : '') + n;
  const cells = grid ? Array.from(grid.children) : [];
  const dayCells = cells.filter(c => c.getAttribute('data-day'));
  const info = dayCells.map(c => {
    const d = Number(c.getAttribute('data-day'));
    const key = shown + '-' + pad2(d);
    const rec = st.logs[key];
    const mo = (key <= T && rec && rec.mood) ? ND.moodByValue(Number(rec.mood)) : null;
    const num = c.querySelector('.mood-cal__num'), em = c.querySelector('.mood-cal__emoji');
    const cs = getComputedStyle(c);
    const r = c.getBoundingClientRect();
    return {
      d: d, key: key, tag: c.tagName, type: c.getAttribute('type'), act: c.getAttribute('data-act'),
      aria: c.getAttribute('aria-label'), ariaHidden: c.getAttribute('aria-hidden'),
      ariaCurrent: c.getAttribute('aria-current'), tabIndex: c.tabIndex, role: c.getAttribute('role'),
      filled: c.classList.contains('is-filled'), empty: c.classList.contains('is-empty'),
      today: c.classList.contains('is-today'), mood: c.getAttribute('data-mood'),
      w: r.width, h: r.height, left: r.left, right: r.right, top: r.top, bottom: r.bottom,
      cursor: cs.cursor, bg: cs.backgroundColor, numTxt: num ? num.textContent : null,
      numColor: num ? getComputedStyle(num).color : null, emoji: em ? em.textContent : null,
      exp: mo ? {
        tag: 'BUTTON', act: 'diary-open', label: mo.label, mood: mo.value,
        aria: (m0 + 1) + '월 ' + d + '일 · ' + mo.label + ' · 기록 보기',
        ariaCurrent: (key === T) ? 'date' : null, note: (rec && rec.note) || ''
      } : (key <= T ? {
        /* 1.35.0: 기분 없이 메모만 있는 날은 「메모 있음 · 기록 보기」 · 완전 빈 날은 「기록 추가」 버튼 */
        tag: 'BUTTON', act: 'diary-open', label: null, mood: '',
        aria: (m0 + 1) + '월 ' + d + '일 · ' + ((rec && rec.note && String(rec.note).trim()) ? '메모 있음 · 기록 보기' : '기록 추가'),
        ariaCurrent: (key === T) ? 'date' : null, note: (rec && rec.note) || ''
      } : { tag: 'SPAN', act: null, aria: null, ariaCurrent: null, note: (rec && rec.note) || '' })
    };
  });
  const hint = cal.querySelector('.mood-cal__hint');
  const hr = hint ? hint.getBoundingClientRect() : null;
  const cr = cal.getBoundingClientRect();
  const csCal = getComputedStyle(cal);
  const btns = info.filter(x => x.tag === 'BUTTON');
  return {
    none: false, month: shown, role: cal.getAttribute('role'), aria: cal.getAttribute('aria-label'),
    tag: cal.getAttribute('data-total'), dowsHidden: dows ? dows.getAttribute('aria-hidden') : null,
    gridHidden: grid ? grid.getAttribute('aria-hidden') : null,
    n: cells.length, dayN: dayCells.length, blanks: cells.length - dayCells.length,
    gridCols: grid ? getComputedStyle(grid).gridTemplateColumns.split(' ').length : null,
    calW: cr.width, calH: cr.height, calLeft: cr.left, calRight: cr.right, calTop: cr.top, calBottom: cr.bottom,
    calBg: csCal.backgroundColor,
    info: info,
    buttons: btns.map(x => x.d), spans: info.filter(x => x.tag !== 'BUTTON').map(x => x.d),
    btnN: btns.length,
    minBtnW: btns.length ? Math.min.apply(null, btns.map(x => x.w)) : 0,
    minBtnH: btns.length ? Math.min.apply(null, btns.map(x => x.h)) : 0,
    maxBtnWHdiff: btns.length ? Math.max.apply(null, btns.map(x => Math.abs(x.w - x.h))) : 0,
    maxCellWHdiff: info.length ? Math.max.apply(null, info.map(x => Math.abs(x.w - x.h))) : 0,
    overflowCells: info.filter(x => x.left < cr.left - 0.5 || x.right > cr.right + 0.5 ||
      x.top < cr.top - 0.5 || x.bottom > cr.bottom + 0.5).map(x => x.d),
    hint: hint ? {
      txt: hint.textContent.replace(/\s+/g, ' ').trim(), hidden: hint.getAttribute('aria-hidden'),
      fs: parseFloat(getComputedStyle(hint).fontSize), color: getComputedStyle(hint).color,
      w: hr.width, h: hr.height, inside: hr.left >= cr.left - 0.5 && hr.right <= cr.right + 0.5 &&
        hr.bottom <= cr.bottom + 0.5
    } : null,
    active: document.activeElement ? {
      tag: document.activeElement.tagName, act: document.activeElement.getAttribute('data-act'),
      key: document.activeElement.getAttribute('data-key'), day: document.activeElement.getAttribute('data-day'),
      outlineStyle: getComputedStyle(document.activeElement).outlineStyle,
      outlineWidth: parseFloat(getComputedStyle(document.activeElement).outlineWidth)
    } : null
  };
}"""

MODAL_JS = r"""() => {
  const root = document.querySelector('#modal-root');
  const modal = root ? root.querySelector('.modal') : null;
  if (!modal) return {open: false, bodyOverflow: document.body.style.overflow};
  const title = root.querySelector('#modal-title'), sub = root.querySelector('.modal__sub');
  const active = root.querySelector('.mood-btn.is-active');
  const moods = Array.from(root.querySelectorAll('.mood-btn'));
  const ta = root.querySelector('#d-note');
  return {
    open: true, role: modal.getAttribute('role'), labelBy: modal.getAttribute('aria-labelledby'),
    title: title ? title.textContent : null, sub: sub ? sub.textContent : null,
    activeValue: active ? active.getAttribute('data-value') : null,
    activeKey: active ? active.getAttribute('data-key') : null,
    moodN: moods.length, moodKeys: moods.map(b => b.getAttribute('data-key')),
    moodPressed: moods.filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.getAttribute('data-value')),
    note: ta ? ta.value : null, noteMax: ta ? ta.getAttribute('maxlength') : null,
    bodyOverflow: document.body.style.overflow
  };
}"""


def parse_rgb(s):
    mm = re.match(r'rgba?\(([^)]+)\)', s or '')
    if not mm:
        return None
    parts = [float(x.strip()) for x in mm.group(1).split(',')]
    return (parts[0], parts[1], parts[2], parts[3] if len(parts) > 3 else 1.0)


def contrast(a, b):
    la, lb = V8._lum(a), V8._lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def hint_contrast(t):
    h = t.get('hint')
    if not h:
        return None
    fg, bg = parse_rgb(h['color']), parse_rgb(t['calBg'])
    if not fg or not bg:
        return None
    return contrast(fg, bg)


def verify_tap(t, tag, large=False):
    """달력 칸 태그·버튼 속성·aria·안내 문구를 로그에서 계산한 기대와 대조. 문제 목록 반환."""
    errs = []
    if t.get('none'):
        return ['달력 없음']
    if t['role'] != 'group':
        errs.append('role %s != group' % t['role'])
    if t['dowsHidden'] != 'true':
        errs.append('요일 머리 aria-hidden %s' % t['dowsHidden'])
    if t['gridHidden'] is not None:
        errs.append('격자 aria-hidden %s (버튼이 들어가므로 없어야 함)' % t['gridHidden'])
    if t['gridCols'] != 7:
        errs.append('7열 아님 %s' % t['gridCols'])
    for c in t['info']:
        exp = c['exp']
        if c['tag'] != exp['tag']:
            errs.append('%d일 태그 %s != %s' % (c['d'], c['tag'], exp['tag']))
            break
        if exp['tag'] == 'BUTTON':
            if c['type'] != 'button':
                errs.append('%d일 type %s' % (c['d'], c['type']))
                break
            if c['act'] != 'diary-open':
                errs.append('%d일 data-act %s != diary-open' % (c['d'], c['act']))
                break
            if c['aria'] != exp['aria']:
                errs.append('%d일 aria-label %r != %r' % (c['d'], c['aria'], exp['aria']))
                break
            if exp['label'] is None and (c['filled'] or not c['empty']):
                errs.append('%d일 기록 추가 버튼이 빈 칸 클래스가 아님' % c['d'])
                break
            if str(c['mood']) != str(exp['mood']):
                errs.append('%d일 data-mood %r != %r' % (c['d'], c['mood'], exp['mood']))
                break
            if c['ariaCurrent'] != exp['ariaCurrent']:
                errs.append('%d일 aria-current %r != %r' % (c['d'], c['ariaCurrent'], exp['ariaCurrent']))
                break
            if c['ariaHidden'] is not None:
                errs.append('%d일 버튼에 aria-hidden %r' % (c['d'], c['ariaHidden']))
                break
            if c['tabIndex'] != 0:
                errs.append('%d일 탭 순서 %s != 0' % (c['d'], c['tabIndex']))
                break
            if exp['label'] is not None and (not c['filled'] or c['empty']):
                errs.append('%d일 채움 클래스 아님' % c['d'])
                break
            if c['cursor'] != 'pointer':
                errs.append('%d일 cursor %s' % (c['d'], c['cursor']))
                break
        else:
            if c['act'] is not None:
                errs.append('%d일 빈 칸에 data-act %r' % (c['d'], c['act']))
                break
            if c['aria'] is not None:
                errs.append('%d일 빈 칸에 aria-label %r' % (c['d'], c['aria']))
                break
            if c['ariaHidden'] != 'true':
                errs.append('%d일 빈 칸 aria-hidden %r' % (c['d'], c['ariaHidden']))
                break
            if c['tabIndex'] != -1:
                errs.append('%d일 빈 칸 tabIndex %s' % (c['d'], c['tabIndex']))
                break
            if c['filled'] or not c['empty']:
                errs.append('%d일 빈 칸 클래스 아님' % c['d'])
                break
    exp_btn = sum(1 for c in t['info'] if c['exp']['tag'] == 'BUTTON')
    if t['btnN'] != exp_btn or len(t['buttons']) != exp_btn:
        errs.append('버튼 수 %d != %d' % (t['btnN'], exp_btn))
    if t['btnN'] == 0:
        errs.append('버튼 0')
    # 1.35.0: 좁은 화면(≤385px)은 7열 폭이 44px 미만이라 높이만 44px로 올린 세로 칸 — 정사각형(390+) 또는 높이 44px 세로 칸 허용
    if not all(abs(x['w'] - x['h']) <= 1.5 or (abs(x['h'] - 44) <= 0.6 and x['h'] > x['w']) for x in t['info']):
        errs.append('칸 모양 이상 (최대 차 %.1f)' % t['maxCellWHdiff'])
    if t['overflowCells']:
        errs.append('달력 밖으로 넘친 칸 %s' % t['overflowCells'][:4])
    h = t.get('hint')
    if not h:
        errs.append('안내 문구 없음')
    else:
        if h['txt'] != HINT_TEXT:
            errs.append('안내 문구 %r' % h['txt'])
        if h['hidden'] != 'true':
            errs.append('안내 문구 aria-hidden %r' % h['hidden'])
        if not h['inside']:
            errs.append('안내 문구가 달력 밖')
        want_fs = 11.8125 if large else 10.5
        if abs(h['fs'] - want_fs) > 0.01:
            errs.append('안내 문구 글자 %.3fpx != %.4f' % (h['fs'], want_fs))
    return errs


def check_modal(m, key, mood_val, note, rel, tag):
    errs = []
    if not m.get('open'):
        return ['시트가 열리지 않음']
    if m['title'] != '기분과 한 줄 일기':
        errs.append('시트 제목 %r' % m['title'])
    if m['sub'] != rel:
        errs.append('시트 날짜 %r != %r' % (m['sub'], rel))
    empty_mood = mood_val in (None, '', 'None')
    if empty_mood:
        if m['activeValue'] is not None or m['moodPressed']:
            errs.append('기분 없음인데 선택됨 %r %s' % (m['activeValue'], m['moodPressed']))
        if m['activeKey'] is not None:
            errs.append('기분 없음인데 활성 버튼 data-key %r' % m['activeKey'])
    else:
        if str(m['activeValue']) != str(mood_val):
            errs.append('선택된 기분 %r != %r' % (m['activeValue'], mood_val))
        if m['activeKey'] != key:
            errs.append('기분 버튼 data-key %r != %r' % (m['activeKey'], key))
        if m['moodPressed'] != [str(mood_val)]:
            errs.append('aria-pressed %s' % m['moodPressed'])
    if m['moodN'] != 5 or any(k != key for k in m['moodKeys']):
        errs.append('기분 버튼 5개 data-key %s' % m['moodKeys'])
    if (m['note'] or '') != (note or ''):
        errs.append('메모 %r != %r' % (m['note'], note))
    if m['bodyOverflow'] != 'hidden':
        errs.append('body overflow %r' % m['bodyOverflow'])
    if m['role'] != 'dialog' or m['labelBy'] != 'modal-title':
        errs.append('시트 role/labelledby %s/%s' % (m['role'], m['labelBy']))
    return errs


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
    if ('moodCal' not in data and 'moodCalendar' not in data and 'calendarTap' not in data and 'tapRefs' not in data):
        ok('data.js: 1.29.0에서 기본 상태·설정 필드 추가 없음 (달력은 기존 logs만 읽음)')
    else:
        bad('data.js 에 1.29.0 저장 필드가 생김')
    if all(x in logic for x in ('moodMonthCompare: function', 'moodMonthStats: function (state, year, month, untilDay)',
                                'moodMonthBounds: function', 'shiftMonthKey: function', 'moodRangeStats: function')) \
            and 'moodCal' not in logic:
        ok('logic.js: 1.29.0 로직 변경 0 (달력 버튼은 기존 diary-open·기분 시트·state.logs 재사용)')
    else:
        bad('logic.js 기존 기분 함수 누락/이상')

    app_need = ['function monthMoodCalendarHtml',
                "<button type=\"button\" class=\"' + cls + '\" data-act=\"diary-open\" data-key=\"' + key + '\" data-day=\"' + day + '\" data-mood=\"' + mo.value + '\"'",
                "' · 기록 보기'", 'aria-current="date"', 'role="group"',
                '<div class="mood-cal__grid">', 'aria-hidden="true"', 'mood-cal__hint',
                '점(•)은 메모만 있는 날 · 날짜를 눌러 보거나 남겨요', 'mo.label']
    miss = [x for x in app_need if x not in app]
    if not miss:
        ok('app.js: 기록 있는 날 버튼(data-act=diary-open · data-key·data-mood · aria-label 「… · 기록 보기」 · 오늘 aria-current=date) · '
           '기록 없는 날 span aria-hidden · role=group · 안내 문구')
    else:
        bad('app.js 1.29.0 누락: %s' % miss)
    # 1.28.0의 읽기 전용 달력 마크업(격자 aria-hidden)은 없어야 함
    if '<div class="mood-cal__grid" aria-hidden="true">' not in app and 'id="month-mood-cal" role="img"' not in app:
        ok('app.js: 1.28.0 읽기 전용 달력 마크업(role=img · 격자 aria-hidden) 제거됨')
    else:
        bad('app.js 에 1.28.0 읽기 전용 달력 마크업이 남음')

    # CSS: px font-size 규칙 전부 html[data-font="large"] ×1.125 짝
    css_no_large = '\n'.join(ln for ln in css.split('\n') if not ln.strip().startswith('html[data-font="large"]'))
    orig = re.findall(r'(?<![0-9.])font-size:\s*([0-9.]+)px', re.sub(r'/\*.*?\*/', '', css_no_large, flags=re.S))
    large = re.findall(r'font-size:\s*([0-9.]+)px', '\n'.join(
        ln for ln in css.split('\n') if ln.strip().startswith('html[data-font="large"]')))
    expect = sorted('%g' % round(float(v) * 1.125, 4) for v in orig)
    got = sorted('%g' % float(v) for v in large)
    if len(orig) >= 392 and expect == got:
        ok('style.css: px font-size %d개 규칙 전부 html[data-font="large"] ×1.125 짝(값 일치 %d개) — 1.29.0 안내 문구 1쌍 포함'
           % (len(orig), len(large)))
    else:
        bad('style.css 글자 크게 짝 이상: 원본 %d / 큰 %d / 차이 %s' % (len(orig), len(large), sorted(set(expect) ^ set(got))[:6]))
    css_need = ['1.29.0: 기분 달력 날짜 칸 누르기 — 기록 있는 날 버튼 · 터치 영역 키우기',
                '.mood-cal { gap: 3px; padding: 8px 2px 6px; }',
                '.mood-cal__dows, .mood-cal__grid { gap: 2px; }',
                'button.mood-cal__cell { appearance: none; -webkit-appearance: none; margin: 0; padding: 0; border: 0; font: inherit; color: inherit; cursor: pointer;',
                'button.mood-cal__cell:active { transform: scale(0.93);',
                'button.mood-cal__cell:focus-visible { outline: 2.5px solid var(--brand-ink); outline-offset: 2px; border-radius: 10px; }',
                '.mood-cal__hint { display: block; text-align: center; font-size: 10.5px;',
                'html[data-font="large"] .mood-cal__hint { font-size: 11.8125px; }',
                # 1.28.0 원래 규칙은 그대로 두고 뒤에서 덮어씁니다
                '.mood-cal { display: grid; gap: 4px; padding: 10px 8px 8px; border-radius: 12px; background: var(--surface-2); }',
                '.mood-cal__dows, .mood-cal__grid { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 4px; }',
                '.mood-cal__cell.is-today { box-shadow: 0 0 0 2px var(--brand-ink); }']
    miss = [x for x in css_need if x not in css]
    if not miss:
        ok('style.css: 1.29.0 블록(여백·간격 조정 · 버튼 리셋 · :active · :focus-visible · 안내 문구 글자 크게 짝) + 1.28.0 규칙 유지(뒤에서 덮어쓰기)')
    else:
        bad('style.css 1.29.0 규칙 누락: %s' % miss)
    if ('1.28.0: 그 달의 기분 미니 달력 · 평균 기분 변화 한 줄' in css
            and '1.27.0: 과거 달 하루 기록 타임라인 · 전달 대비 기분 변화 한 줄' in css
            and '1.26.0: 기록 탭 월 이동 기분 요약' in css and '1.25.0: 기록 탭 기분 필터' in css
            and '1.24.0: 글자 크기 선택' in css):
        ok('style.css: 1.28.0·1.27.0·1.26.0·1.25.0·1.24.0 블록 그대로 유지')
    else:
        bad('style.css 기존 블록 유실')

    doc_path = os.path.join(ROOT, 'docs', 'v1.29.0.md')
    ref_path = os.path.join(ROOT, 'docs', 'v1.29.0-references.md')
    if os.path.exists(doc_path) and os.path.getsize(doc_path) >= 5000:
        dd = open(doc_path, encoding='utf-8').read()
        need_d = ['1.29.0', 'noah-daily-v1.29.0-1', '기분 달력', '기록 보기', 'aria-label', 'role="group"',
                  'aria-current', 'diary-open', '44px', '320', 'monthMoodCalendarHtml', 'schemaVersion 2',
                  'v1290test', '한계']
        if all(x in dd for x in need_d):
            ok('docs/v1.29.0.md: %.1fKB · 날짜 칸 버튼·aria-label·44px/320 한계·검증 절차·한계' % (os.path.getsize(doc_path) / 1024))
        else:
            bad('docs/v1.29.0.md 내용 부족: %s' % [x for x in need_d if x not in dd])
    else:
        bad('docs/v1.29.0.md 없음/작음')
    if os.path.exists(ref_path) and os.path.getsize(ref_path) >= 1000:
        dr = open(ref_path, encoding='utf-8').read()
        names = ['Moodistory', 'MoodPixel', 'Daylio', 'W3C', 'Apple', 'Android', 'eBay', '24 Accessibility']
        links = re.findall(r'https?://[^\s)]+', dr)
        if all(n in dr for n in names) and len(links) >= 5 and '레퍼런스' in dr:
            ok('docs/v1.29.0-references.md: 무드 달력 탭 사례·터치 영역 기준·달력 버튼 접근성 %d곳 링크' % len(links))
        else:
            bad('docs/v1.29.0-references.md 내용 부족 (links %d, names %s)' % (len(links), [n for n in names if n not in dr]))
    else:
        bad('docs/v1.29.0-references.md 없음/작음')
    if os.path.exists(RESEARCH) and os.path.getsize(RESEARCH) >= 1500:
        rs = open(RESEARCH, encoding='utf-8').read()
        if '기분 달력' in rs and '44' in rs and len(re.findall(r'https?://[^\s)]+', rs)) >= 5:
            ok('research/noah-daily-mood-calendar-tap-refs.md: 레퍼런스 메모 %.1fKB' % (os.path.getsize(RESEARCH) / 1024))
        else:
            bad('research 레퍼런스 메모 내용 부족')
    else:
        bad('research/noah-daily-mood-calendar-tap-refs.md 없음/작음')

    if ('1.29.0' in readme and '기분 달력' in readme and '기록 보기' in readme
            and 'docs/v1.29.0.md' in readme and 'v1.29.0-references.md' in readme
            and 'docs/v1.28.0.md' in readme and 'v1.28.0-references.md' in readme
            and 'v1290test.py' in readme and 'verify_live_v1290.py' in readme):
        ok('README.md: 1.29.0·기분 달력 날짜 탭·docs 링크(1.29.0·1.28.0 유지)·테스트 안내 반영')
    else:
        bad('README.md 1.29.0 반영 부족')

    duri = len(re.findall(r'data:image/(?:webp|png|jpeg);base64,', dist))
    dkb = os.path.getsize(dist_path) / 1024
    if (duri == 93 and 2820 < dkb < 2900 and "version: '1.35.0'" in dist
            and "data-act=\"diary-open\" data-key=\"' + key + '\" data-day=" in dist
            and 'mood-cal__hint' in dist and 'role="group"' in dist and 'button.mood-cal__cell' in dist):
        ok('dist: %.2fKB · data URI %d개(새 이미지 0) · 2,900KB 미만 · 1.29.0 달력 버튼·안내 문구 포함' % (dkb, duri))
    else:
        bad('dist 용량/내용 이상: %.2fKB · dataURI %d' % (dkb, duri))
    if 'import-file' in index and 'js/logic.js' in index and 'js/app.js' in index:
        ok('index.html: 기존 스크립트 구성 그대로')
    else:
        bad('index.html 스크립트 구성 이상')


# ── 2. 로직 검증 (변경 0 확인) ───────────────────────────────────────────────
LOGIC_JS = r"""() => {
  const L = ND.Logic, T = L.todayKey();
  const st = ND.createState();
  const out = {
    version: ND.APP.version, schema: ND.APP.schemaVersion,
    stateKeys: Object.keys(st).sort(), settingsKeys: Object.keys(st.settings).sort(),
    moods: ND.MOODS.map(m => ({v: m.value, label: m.label, short: m.short, emoji: m.emoji, color: m.color})),
    hasMoodCal: Object.keys(st).indexOf('moodCal') >= 0 || Object.keys(st.settings).indexOf('moodCal') >= 0
  };
  /* 버튼 aria-label에 쓰는 라벨: 기분 값 1~5 → 매우 나쁨·나쁨·보통·좋음·매우 좋음 */
  out.labelsByValue = {};
  for (let v = 1; v <= 5; v++) { const mo = ND.moodByValue(v); out.labelsByValue[v] = mo ? mo.label : null; }
  /* 잘못된 값(0·6·9)은 null (달력 빈 칸과 같은 규칙) */
  out.invalid = [0, 6, 9, null, undefined].map(v => { const mo = ND.moodByValue(v); return mo ? mo.label : null; });
  /* 기존 월 통계 함수는 그대로: 기록 1일·5점 */
  st.onboarded = true; L.setMood(st, T, 5);
  const ms = L.moodMonthStats(st);
  out.stats = {total: ms.total, average: ms.average, top: ms.top.value};
  return out;
}"""


def logic_checks(page):
    print('· 2. 로직 — 1.29.0 변경 0 (버전·스키마·상태 키·기분 라벨)')
    r = page.evaluate(LOGIC_JS)
    if r['version'] == '1.35.0' and r['schema'] == 2 and not r['hasMoodCal']:
        ok('실행 중 앱 버전 1.35.0 · schemaVersion 2 · 상태에 moodCal 없음(새 저장 필드 0)')
    else:
        bad('버전/스키마 이상: %s / %s / %s' % (r['version'], r['schema'], r['hasMoodCal']))
    want_labels = {'1': '매우 나쁨', '2': '나쁨', '3': '보통', '4': '좋음', '5': '매우 좋음'}
    if r['labelsByValue'] == want_labels:
        ok('기분 값→라벨 그대로: 1 매우 나쁨 · 2 나쁨 · 3 보통 · 4 좋음 · 5 매우 좋음 (버튼 aria-label에 사용)')
    else:
        bad('기분 라벨 이상: %s' % r['labelsByValue'])
    if r['invalid'] == [None, None, None, None, None]:
        ok('잘못된 기분 값(0·6·9·null)은 라벨 없음 → 달력 빈 칸(버튼 아님)')
    else:
        bad('잘못된 기분 값 처리 이상: %s' % r['invalid'])
    if r['stats'] == {'total': 1, 'average': 5.0, 'top': 5}:
        ok('기존 월 기분 통계(moodMonthStats) 그대로: 1일 기록 · 평균 5.0 · 최고 5')
    else:
        bad('moodMonthStats 이상: %s' % r['stats'])


# ── 3. 화면 검증: 달력 칸 버튼 · 탭 → 그날 시트 · 키보드 · 달 이동 ──────────────
def tap_ui_checks(ctx):
    print('· 3. 화면 — 기분 달력 날짜 칸 누르기 · 키보드 · 달 이동')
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
    pm_lbl = sd['pm'][:4] + '년 ' + str(int(sd['pm'][5:7])) + '월'

    # (1) 이번 달: 칸 태그·속성·aria-label·터치 영역·안내 문구
    r0 = page.evaluate(V8.PROBE_JS)
    e0 = V8.verify_calendar(r0, sd, 'cur')
    t0 = page.evaluate(TAP_PROBE_JS)
    te0 = verify_tap(t0, 'cur')
    if not e0 and not te0:
        ok('이번 달 달력: 7열 %d칸 · 기분 기록 %d일은 <button type=button data-act=diary-open> · 나머지 %d칸은 span(aria-hidden, 버튼 아님) · role=group'
           % (t0['n'], t0['btnN'], t0['dayN'] - t0['btnN']))
    else:
        bad('이번 달 달력 버튼 마크업 이상: %s %s' % (e0[:3], te0[:4]))
    today_btn = [c for c in t0['info'] if c['ariaCurrent'] == 'date']
    if len(today_btn) == 1 and today_btn[0]['key'] == sd['T'] and today_btn[0]['tag'] == 'BUTTON':
        ok('오늘(%s) 칸: 버튼 + aria-current="date" · aria-label 「%s」 (오늘은 기분 기록이 있어 버튼)'
           % (sd['T'], today_btn[0]['aria']))
    else:
        bad('오늘 aria-current 이상: %s' % [(c['d'], c['ariaCurrent'], c['tag']) for c in today_btn])
    sample = [c for c in t0['info'] if c['tag'] == 'BUTTON'][:2]
    ok('버튼 aria-label 예: 「%s」 · 「%s」' % (sample[0]['aria'], sample[1]['aria']))
    if t0['minBtnW'] >= 44 and t0['minBtnH'] >= 44 and t0['maxBtnWHdiff'] <= 1.5:
        ok('390 터치 영역: 기록 있는 날 버튼 최소 %.2f×%.2fpx (≥44px · 정사각형 · 1.28.0의 41.14px에서 키움)'
           % (t0['minBtnW'], t0['minBtnH']))
    else:
        bad('390 터치 영역 미달: %.2f×%.2f (diff %.2f)' % (t0['minBtnW'], t0['minBtnH'], t0['maxBtnWHdiff']))
    if t0['hint'] and t0['hint']['txt'] == HINT_TEXT and t0['hint']['hidden'] == 'true' and t0['hint']['inside']:
        hc = hint_contrast(t0)
        ok('안내 문구 「%s」 — 달력 안 · aria-hidden(버튼 aria-label이 같은 안내) · %.1fpx · 대비 %.2f' % (t0['hint']['txt'], t0['hint']['fs'], hc))
    else:
        bad('안내 문구 이상: %s' % t0.get('hint'))
    page.evaluate("() => { const el = document.getElementById('month-mood-mini'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 70); }")
    page.wait_for_timeout(250)
    page.screenshot(path=os.path.join(OUT, 'cal-390.png'))
    sy0 = page.evaluate('() => window.scrollY')

    # (2) 기록 있는 날(일기 있는 날) 탭 → 그날 기분·일기 시트
    cells = page.evaluate("""() => Array.from(document.querySelectorAll('#month-mood-cal button.mood-cal__cell')).map(b => ({
      key: b.getAttribute('data-key'), day: Number(b.getAttribute('data-day')), mood: b.getAttribute('data-mood'),
      note: ((ND.App.getState().logs[b.getAttribute('data-key')] || {}).note) || '',
      aria: b.getAttribute('aria-label') }))""")
    note_cell = next(c for c in cells if c['note'] and c['mood'])
    page.click('#month-mood-cal button[data-key="%s"]' % note_cell['key'])
    page.wait_for_timeout(420)
    m1 = page.evaluate(MODAL_JS)
    rel1 = page.evaluate('(k) => ND.Logic.relativeDay(k)', note_cell['key'])
    me1 = check_modal(m1, note_cell['key'], note_cell['mood'], note_cell['note'], rel1, 'note')
    if not me1:
        ok('탭 → 「기분과 한 줄 일기」 시트: 「%s」 · 날짜 %s · 기분 %s · 메모 「%s」 (5개 기분 버튼 모두 data-key=%s)'
           % (m1['title'], note_cell['key'], m1['activeValue'], m1['note'], note_cell['key']))
    else:
        bad('시트 내용 이상(%s): %s' % (note_cell['key'], me1))
    page.screenshot(path=os.path.join(OUT, 'modal-390.png'))
    page.click('#modal-root [data-act="modal-close"]')
    page.wait_for_timeout(300)
    closed = page.evaluate("() => ({modal: !!document.querySelector('#modal-root .modal'), overflow: document.body.style.overflow, "
                           "tab: ND.App.ui.tab, cal: !!document.querySelector('#month-mood-cal'), sy: window.scrollY})")
    if (not closed['modal']) and closed['overflow'] == '' and closed['tab'] == 'records' and closed['cal'] \
            and abs(closed['sy'] - sy0) <= 6:
        ok('시트 닫기 → 기록 탭·달력 그대로 · 시트 잠금 해제 · 스크롤 위치 유지 (%d)' % closed['sy'])
    else:
        bad('시트 닫기 후 상태 이상: %s (sy0 %d)' % (closed, sy0))

    # (3) 일기 없는 날 탭 → 메모 빈칸 · 고쳐 저장 → 그 날짜 로그만 바뀜
    nonote_cell = next((c for c in cells if c['mood'] and not c['note'] and c['key'] != note_cell['key']), None)
    if nonote_cell:
        page.click('#month-mood-cal button[data-key="%s"]' % nonote_cell['key'])
        page.wait_for_timeout(420)
        m2 = page.evaluate(MODAL_JS)
        rel2 = page.evaluate('(k) => ND.Logic.relativeDay(k)', nonote_cell['key'])
        me2 = check_modal(m2, nonote_cell['key'], nonote_cell['mood'], '', rel2, 'nonote')
        if not me2:
            ok('일기 없는 날(%s) 탭 → 시트: 기분 %s · 메모 빈칸' % (nonote_cell['key'], m2['activeValue']))
        else:
            bad('일기 없는 날 시트 이상: %s' % me2)
        new_note = '달력에서 고쳐 쓴 메모'
        page.fill('#modal-root #d-note', new_note)
        page.click('#modal-root [data-act="diary-save"]')
        page.wait_for_timeout(500)
        saved = page.evaluate("""(k) => {
          const s = ND.App.getState(); const log = s.logs[k] || {};
          const toast = document.querySelector('.toast__text');
          const b = document.querySelector('#month-mood-cal button[data-key="' + k + '"]');
          return {note: log.note, mood: log.mood, modal: !!document.querySelector('#modal-root .modal'),
            toast: toast ? toast.textContent : null, btn: !!b, btnMood: b ? b.getAttribute('data-mood') : null};
        }""", nonote_cell['key'])
        if (saved['note'] == new_note and str(saved['mood']) == str(nonote_cell['mood']) and not saved['modal']
                and saved['toast'] == '기록했어요' and saved['btn'] and str(saved['btnMood']) == str(nonote_cell['mood'])):
            ok('시트에서 메모 수정 → 저장: 그 날짜(%s) 로그만 메모 「%s」 저장 · 기분 %s 유지 · 토스트 「기록했어요」 · 달력 버튼 그대로'
               % (nonote_cell['key'], new_note, saved['mood']))
        else:
            bad('시트 저장 결과 이상: %s' % saved)
        # 저장 후 다시 열면 메모 유지
        page.click('#month-mood-cal button[data-key="%s"]' % nonote_cell['key'])
        page.wait_for_timeout(380)
        m3 = page.evaluate(MODAL_JS)
        me3 = check_modal(m3, nonote_cell['key'], nonote_cell['mood'], new_note, rel2, 'saved')
        if not me3:
            ok('저장 뒤 다시 열면 수정한 메모 유지 (달력 → 시트 왕복)')
        else:
            bad('저장 뒤 재열기 이상: %s' % me3)
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(300)
        r0b = page.evaluate(V8.PROBE_JS)
        t0b = page.evaluate(TAP_PROBE_JS)
        if not V8.verify_calendar(r0b, sd, 'after-save') and not verify_tap(t0b, 'after-save'):
            ok('메모 수정 뒤 달력 칸·기분·aria-label 변동 없음')
        else:
            bad('메모 수정 뒤 달력 이상')

    # (4) 키보드: Tab으로 달력 버튼 도달 · :focus-visible · Enter/Space로 시트 열림
    page.evaluate("() => { const b = document.querySelector('#month-mood-mini [data-act=\"mood-month-prev\"]'); b.focus(); }")
    page.keyboard.press('Tab')
    page.keyboard.press('Tab')
    page.wait_for_timeout(200)
    act1 = page.evaluate(TAP_PROBE_JS)['active']
    if act1 and act1['tag'] == 'BUTTON' and act1['act'] == 'diary-open' and act1['outlineStyle'] != 'none' and act1['outlineWidth'] >= 2:
        ok('키보드 Tab: ‹ 버튼 다음에 달력 버튼 도달 (data-day %s, 이번 달은 › 비활성) · :focus-visible 테두리 %s %.1fpx'
           % (act1['day'], act1['outlineStyle'], act1['outlineWidth']))
    else:
        bad('키보드 Tab 도달/포커스 테두리 이상: %s' % act1)
    kb_key = act1['key'] if act1 else None
    page.keyboard.press('Enter')
    page.wait_for_timeout(420)
    mk = page.evaluate(MODAL_JS)
    kb_cell = next((c for c in cells if c['key'] == kb_key), None)
    if kb_cell:
        relk = page.evaluate('(k) => ND.Logic.relativeDay(k)', kb_key)
        mek = check_modal(mk, kb_key, kb_cell['mood'], kb_cell['note'], relk, 'kb-enter')
        if not mek:
            ok('키보드 Enter: 포커스한 달력 버튼(%s)의 시트 열림 · 날짜·기분·메모 일치' % kb_key)
        else:
            bad('키보드 Enter 시트 이상: %s' % mek)
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(300)
    # Space: 다시 ‹ › 다음 두 번째 버튼으로 포커스
    page.evaluate("() => { const b = document.querySelector('#month-mood-mini [data-act=\"mood-month-prev\"]'); b.focus(); }")
    page.keyboard.press('Tab'); page.keyboard.press('Tab'); page.keyboard.press('Tab')
    page.wait_for_timeout(200)
    act2 = page.evaluate(TAP_PROBE_JS)['active']
    if act2 and act2['tag'] == 'BUTTON' and act2['act'] == 'diary-open' and act2['key'] != kb_key:
        page.keyboard.press('Space')
        page.wait_for_timeout(420)
        ms = page.evaluate(MODAL_JS)
        kb2 = next(c for c in cells if c['key'] == act2['key'])
        rels = page.evaluate('(k) => ND.Logic.relativeDay(k)', act2['key'])
        mes = check_modal(ms, act2['key'], kb2['mood'], kb2['note'], rels, 'kb-space')
        if not mes:
            ok('키보드 Space: 다음 달력 버튼(%s)의 시트 열림' % act2['key'])
        else:
            bad('키보드 Space 시트 이상: %s' % mes)
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(300)
    else:
        bad('키보드 Tab 두 번째 버튼 도달 이상: %s' % act2)

    # (5) 1.35.0: 기록 없는 지난날은 「기록 추가」 버튼 · 미래 날은 장식 span(눌러도 무반응)
    empty_key = page.evaluate("""() => { const c = document.querySelector('#month-mood-cal span.mood-cal__cell.is-empty.is-future'); return c ? {key: c.getAttribute('data-key'), tag: c.tagName, hidden: c.getAttribute('aria-hidden'), act: c.getAttribute('data-act'), ti: c.tabIndex} : null; }""")
    if empty_key:
        page.evaluate("(k) => { const c = document.querySelector('#month-mood-cal [data-key=\"' + k + '\"]'); if (c) c.click(); }", empty_key['key'])
        page.wait_for_timeout(320)
        no_modal = page.evaluate("() => !document.querySelector('#modal-root .modal')")
        bad_cls = page.evaluate("() => document.querySelectorAll('#month-mood-cal span.is-filled, #month-mood-cal span.is-empty:not(.is-future)').length")
        if (no_modal and empty_key['tag'] == 'SPAN' and empty_key['hidden'] == 'true' and empty_key['act'] is None
                and empty_key['ti'] == -1 and bad_cls == 0):
            ok('미래 날(%s): span · aria-hidden · tabIndex -1 · data-act 없음 · 눌러도 시트 안 열림 (1.35.0: 지난 빈 날은 기록 추가 버튼)'
               % empty_key['key'])
        else:
            bad('미래 날 이상: %s / no_modal %s / mixed %d' % (empty_key, no_modal, bad_cls))
    else:
        ok('이번 달에 미래 날 없음 — 아래 빈 달에서 확인')

    # (6) ‹ 지난달: 그 달 날짜로 aria-label·data-key · 탭 → 지난달 그 날짜 시트
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(460)
    r1 = page.evaluate(V8.PROBE_JS)
    t1 = page.evaluate(TAP_PROBE_JS)
    e1 = V8.verify_calendar(r1, sd, 'prev') + verify_tap(t1, 'prev')
    pm_cells = page.evaluate("""() => Array.from(document.querySelectorAll('#month-mood-cal button.mood-cal__cell')).map(b => ({
      key: b.getAttribute('data-key'), day: Number(b.getAttribute('data-day')), mood: b.getAttribute('data-mood'),
      note: ((ND.App.getState().logs[b.getAttribute('data-key')] || {}).note) || '', aria: b.getAttribute('aria-label') }))""")
    if not e1 and t1['month'] == sd['pm'] and pm_cells and all(c['key'].startswith(sd['pm'] + '-') for c in pm_cells) \
            and all(c['aria'].startswith(str(int(sd['pm'][5:7])) + '월 ') for c in pm_cells) \
            and all(c['ariaCurrent'] is None for c in t1['info']):
        ok('‹ 지난달(%s): 달력 그 달로 · 버튼 %d개 모두 %s 날짜(data-key·aria-label 「%s」) · aria-current 0'
           % (pm_lbl, len(pm_cells), pm_lbl, pm_cells[0]['aria']))
    else:
        bad('지난달 달력 버튼 이상: %s / month %s / cells %s' % (e1[:3], t1.get('month'), pm_cells[:1]))
    pm_note = next((c for c in pm_cells if c['note'] and c['mood']), pm_cells[0])
    page.evaluate("() => { const el = document.getElementById('month-mood-mini'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 70); }")
    page.wait_for_timeout(220)
    page.screenshot(path=os.path.join(OUT, 'prev-390.png'))
    page.click('#month-mood-cal button[data-key="%s"]' % pm_note['key'])
    page.wait_for_timeout(420)
    mp = page.evaluate(MODAL_JS)
    relp = page.evaluate('(k) => ND.Logic.relativeDay(k)', pm_note['key'])
    mep = check_modal(mp, pm_note['key'], pm_note['mood'], pm_note['note'], relp, 'prev')
    if not mep:
        ok('지난달 칸 탭 → 그 달 날짜 시트: %s · %s · 기분 %s · 메모 「%s」' % (mp['sub'], pm_note['key'], mp['activeValue'], mp['note']))
    else:
        bad('지난달 시트 이상: %s' % mep)
    page.screenshot(path=os.path.join(OUT, 'modal-prev-390.png'))
    page.click('#modal-root [data-act="modal-close"]')
    page.wait_for_timeout(300)

    # (7) 두 달 전도 동작 · 「이번 달 보기」 복귀
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(460)
    pm2_cells = page.evaluate("""() => Array.from(document.querySelectorAll('#month-mood-cal button.mood-cal__cell')).map(b => ({
      key: b.getAttribute('data-key'), mood: b.getAttribute('data-mood'),
      note: ((ND.App.getState().logs[b.getAttribute('data-key')] || {}).note) || '', aria: b.getAttribute('aria-label') }))""")
    t2 = page.evaluate(TAP_PROBE_JS)
    pm2_filled = next((c for c in (pm2_cells or []) if c['mood']), None)
    if pm2_cells and pm2_cells[0]['key'].startswith(sd['pm2'] + '-') and pm2_filled and not verify_tap(t2, 'pm2'):
        page.click('#month-mood-cal button[data-key="%s"]' % pm2_filled['key'])
        page.wait_for_timeout(400)
        mq = page.evaluate(MODAL_JS)
        relq = page.evaluate('(k) => ND.Logic.relativeDay(k)', pm2_filled['key'])
        meq = check_modal(mq, pm2_filled['key'], pm2_filled['mood'], pm2_filled['note'], relq, 'pm2')
        if not meq:
            ok('두 달 전(%s) 칸 탭 → 시트: %s · 기분 %s · 메모 「%s」'
               % (pm2_filled['key'][:7], pm2_filled['key'], mq['activeValue'], mq['note']))
        else:
            bad('두 달 전 시트 이상: %s' % meq)
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(280)
    else:
        bad('두 달 전 달력 버튼 이상: %s / %s' % (t2.get('month'), pm2_cells[:1]))
    page.click('#month-mood-mini [data-act="mood-month-current"]')
    page.wait_for_timeout(460)
    r4 = page.evaluate(V8.PROBE_JS)
    t4 = page.evaluate(TAP_PROBE_JS)
    if not V8.verify_calendar(r4, sd, 'back') and not verify_tap(t4, 'back') and t4['month'] == sd['cur']:
        ok('「이번 달 보기」: 이번 달 버튼 달력으로 복귀 · 오늘 aria-current 1개')
    else:
        bad('이번 달 복귀 이상: %s %s' % (V8.verify_calendar(r4, sd, 'back')[:2], verify_tap(t4, 'back')[:2]))

    # (8) 잘못된 기분 값(9)은 빈 칸(버튼 아님) · 기록 없는 달·기분 0은 달력 없음
    inv_key = page.evaluate(SEED_INVALID, {})
    page.wait_for_timeout(420)
    inv = page.evaluate("""(k) => { const c = document.querySelector('#month-mood-cal [data-key="' + k + '"]'); return c ? {tag: c.tagName, empty: c.classList.contains('is-empty'), hidden: c.getAttribute('aria-hidden'), act: c.getAttribute('data-act'), aria: c.getAttribute('aria-label')} : null; }""", inv_key) if inv_key else None
    t5 = page.evaluate(TAP_PROBE_JS)
    if inv and inv['tag'] == 'BUTTON' and inv['empty'] and (inv['aria'] or '').endswith(' · 기록 추가') and inv['act'] == 'diary-open' and not verify_tap(t5, 'invalid'):
        ok('잘못된 기분 값(9) 로그가 있는 날(%s): 빈 칸(1.35.0 기록 추가 버튼) · 버튼 수는 유효 기록 그대로' % inv_key)
    else:
        bad('잘못된 기분 값 이상: %s / %s' % (inv, verify_tap(t5, 'invalid')[:2]))
    page.evaluate(SEED_EMPTY_MONTH, {})
    page.wait_for_timeout(460)
    r6 = page.evaluate(V8.PROBE_JS)
    t6 = page.evaluate(TAP_PROBE_JS)
    if (r6['cal'] and r6['cal']['total'] == '0' and r6['cal']['filledCount'] == 0 and r6['emptyCard'] and r6['shown'] == sd['pm2']
            and not t6.get('none') and t6['aria'].endswith('기분 달력: 기록 없음') and t6['btnN'] > 0
            and t6['hint'] and t6['hint']['txt'] == '날짜를 눌러 그날 기록을 남겨요' and not t6['overflowCells'] and t6['maxCellWHdiff'] <= 1.5):
        ok('기록 없는 달: 1.35.0 빈 달 달력(기록 0 · 기록 추가 버튼 %d개 · 안내 「날짜를 눌러 그날 기록을 남겨요」) · 빈 카드 그대로' % t6['btnN'])
    else:
        bad('기록 없는 달 이상: cal %s / empty %s / btnN %s / hint %s' % (r6['cal'] is not None, r6.get('emptyCard'), t6.get('btnN'), (t6.get('hint') or {}).get('txt')))
    page.evaluate(SEED_NO_MOOD, {})
    page.wait_for_timeout(460)
    r7 = page.evaluate(V8.PROBE_JS)
    t7 = page.evaluate(TAP_PROBE_JS)
    if (r7['cal'] and r7['cal']['total'] == '0' and r7['cal']['filledCount'] == 0 and r7['isCur']
            and not t7.get('none') and t7['aria'].endswith('기분 달력: 기록 없음 · 오늘 %d일' % sd['day']) and t7['btnN'] > 0):
        ok('기분 기록 0: 1.35.0 이번 달 빈 달 달력(버튼 %d개 · 미래 칸 막힘) · 빈 카드 그대로' % t7['btnN'])
    else:
        bad('기분 기록 0 이상: cal %s / aria %s' % (r7['cal'] is not None, t7.get('aria')))

    if not errs and not [u for u in failed if 'favicon' not in u]:
        ok('달력 탭·키보드·달 이동 흐름 콘솔·페이지·요청 오류 0')
    else:
        bad('달력 흐름 오류: %s %s' % (errs[:2], failed[:2]))
    page.close()


# ── 4. 다크 모드 대비 ────────────────────────────────────────────────────────
def dark_contrast_checks(ctx):
    print('· 4. 화면 — 다크 모드 대비 (달력 버튼 · 안내 문구 · 연 시트 · 글자 크게)')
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
        page.wait_for_timeout(380)
        r = page.evaluate(VT.AUDIT_JS, {'root': root})
        if not r['textItems'] and not r['borderItems']:
            ok('다크 대비 %s — 글자·테두리 4.5:1 미만 0' % label)
        else:
            bad('다크 대비 %s — 글자 %d · 테두리 %d건: %s' % (label, len(r['textItems']), len(r['borderItems']), VT._fmt_fails(r)))

    audit('기록(다크 · 이번 달 달력 버튼·안내 문구)')
    t0 = page.evaluate(TAP_PROBE_JS)
    cc0 = V8.calendar_contrast(page.evaluate(V8.PROBE_JS))
    hc0 = hint_contrast(t0)
    if cc0 and cc0['min'] >= 4.5 and hc0 is not None and hc0 >= 4.5:
        ok('다크 달력 글자 대비: 칸 %d개 최소 %.2f(%s) · 안내 문구 %.2f' % (cc0['n'], cc0['min'], cc0['who'], hc0))
    else:
        bad('다크 달력 대비 부족: %s / 안내 %.2f' % (cc0, hc0 if hc0 else 0))
    # 연 시트(다이어리)도 다크 대비 점검
    key0 = page.evaluate("() => { const b = document.querySelector('#month-mood-cal button.mood-cal__cell'); return b ? b.getAttribute('data-key') : null; }")
    page.click('#month-mood-cal button[data-key="%s"]' % key0)
    page.wait_for_timeout(420)
    audit('기분과 한 줄 일기 시트(다크 · 달력에서 열기)', '#modal-root')
    page.click('#modal-root [data-act="modal-close"]')
    page.wait_for_timeout(300)
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(460)
    audit('기록(다크 · 지난달 달력 버튼·안내 문구)')
    t1 = page.evaluate(TAP_PROBE_JS)
    cc1 = V8.calendar_contrast(page.evaluate(V8.PROBE_JS))
    hc1 = hint_contrast(t1)
    if cc1 and cc1['min'] >= 4.5 and hc1 is not None and hc1 >= 4.5:
        ok('다크 지난달 달력 글자 대비: 최소 %.2f · 안내 문구 %.2f' % (cc1['min'], hc1))
    else:
        bad('다크 지난달 대비 부족: %s / 안내 %.2f' % (cc1, hc1 if hc1 else 0))
    audit('기록(다크 · 두 달 전 달력 버튼)')
    page.click('#month-mood-mini [data-act="mood-month-current"]')
    page.wait_for_timeout(420)

    page.evaluate("() => { ND.Storage.setFontPref('large'); ND.App.setState(ND.App.getState()); }")
    page.wait_for_timeout(380)
    page.evaluate("() => document.querySelector('.nav-item[data-tab=\"records\"]').click()")
    audit('기록(다크 · 글자 크게 · 달력 버튼·안내 문구)')
    t2 = page.evaluate(TAP_PROBE_JS)
    cc2 = V8.calendar_contrast(page.evaluate(V8.PROBE_JS))
    hc2 = hint_contrast(t2)
    if cc2 and cc2['min'] >= 4.5 and hc2 is not None and hc2 >= 4.5 and abs(t2['hint']['fs'] - 11.8125) < 0.01:
        ok('다크 글자 크게: 달력 최소 %.2f · 안내 문구 %.2f (%s) · 글자 %.2fpx' % (cc2['min'], hc2, '한 줄', t2['hint']['fs']))
    else:
        bad('다크 글자 크게 대비/크기 이상: %s / 안내 %.2f' % (cc2, hc2 if hc2 else 0))
    page.evaluate("() => ND.Storage.setFontPref('normal')")

    if not errs:
        ok('다크 대비 점검 중 콘솔·페이지 오류 0')
    else:
        bad('다크 대비 점검 오류: %s' % errs[:3])
    page.close()


# ── 5. 레이아웃 (390·320 · 글자 크게) ────────────────────────────────────────
def layout_checks(browser):
    print('· 5. 레이아웃 — 390×844 · 320×568 (글자 크게 · 터치 영역 실측)')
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
        page.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); }")
        page.wait_for_timeout(380)

        fails = []

        def probe(name, root='#screen'):
            page.wait_for_timeout(300)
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

        def click(sel):
            page.evaluate("(s) => { const el = document.querySelector(s); if (el) el.click(); }", sel)
            page.wait_for_timeout(340)

        for t, nm in [('home', '홈'), ('calendar', '캘린더'), ('character', '캐릭터'), ('records', '기록'), ('stats', '통계')]:
            click('.nav-item[data-tab="%s"]' % t)
            probe(nm)

        click('.nav-item[data-tab="records"]')
        probe('기록 · 이번 달(달력 버튼·안내 문구)')
        r0 = page.evaluate(V8.PROBE_JS)
        t0 = page.evaluate(TAP_PROBE_JS)
        e0 = V8.verify_calendar(r0, sd, 'layout-cur') + verify_tap(t0, 'layout-cur', large=True)
        if e0:
            fails.append('기록 · 이번 달 달력: %s' % e0[:3])
        if w == 390:
            if t0['minBtnW'] >= 44 and t0['minBtnH'] >= 44:
                ok('390 글자 크게: 달력 버튼 최소 %.2f×%.2fpx (≥44px 유지) · 안내 %.2fpx' % (t0['minBtnW'], t0['minBtnH'], t0['hint']['fs']))
            else:
                fails.append('390 글자 크게 버튼 %.2f×%.2f < 44' % (t0['minBtnW'], t0['minBtnH']))
            page.evaluate("() => { const el = document.getElementById('month-mood-mini'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 70); }")
            page.wait_for_timeout(220)
            page.screenshot(path=os.path.join(OUT, 'cal-390-large.png'))
        else:
            max_theory = t0['calW'] / 7.0
            if t0['minBtnW'] >= 32 and t0['minBtnH'] >= 32 and max_theory < 44:
                ok('320 글자 크게: 달력 버튼 %.2f×%.2fpx — 카드 안 최대 칸 폭(%.1fpx, 7열·간격 0 가정)도 44px 미만이라 물리 한계로 44px 못 채움(1.28.0 32px대에서 %.1fpx로 키움)'
                   % (t0['minBtnW'], t0['minBtnH'], max_theory, t0['minBtnW']))
            else:
                fails.append('320 버튼 크기 예상 밖: %.2f×%.2f (max_theory %.1f)' % (t0['minBtnW'], t0['minBtnH'], max_theory))
            page.evaluate("() => { const el = document.getElementById('month-mood-mini'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 70); }")
            page.wait_for_timeout(220)
            page.screenshot(path=os.path.join(OUT, 'cal-320-large.png'))
            page.click('#month-mood-cal button.mood-cal__cell')
            page.wait_for_timeout(400)
            page.screenshot(path=os.path.join(OUT, 'modal-320.png'))
            page.click('#modal-root [data-act="modal-close"]')
            page.wait_for_timeout(320)
        click('#month-mood-mini [data-act="mood-month-prev"]')
        probe('기록 · 지난달(달력 버튼·안내 문구)')
        r1 = page.evaluate(V8.PROBE_JS)
        t1 = page.evaluate(TAP_PROBE_JS)
        e1 = V8.verify_calendar(r1, sd, 'layout-prev') + verify_tap(t1, 'layout-prev', large=True)
        if e1:
            fails.append('기록 · 지난달 달력: %s' % e1[:3])
        if w == 320:
            page.evaluate("() => { const el = document.getElementById('month-mood-mini'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 70); }")
            page.wait_for_timeout(200)
            page.screenshot(path=os.path.join(OUT, 'cal-320.png'))
        click('#month-mood-mini [data-act="mood-month-prev"]')
        probe('기록 · 두 달 전(달력 버튼)')
        page.evaluate("() => { ND.App.ui.moodMonth = null; ND.App.setState(ND.App.getState()); }")
        page.wait_for_timeout(380)
        page.evaluate(SEED_EMPTY_MONTH, {})
        page.wait_for_timeout(460)
        probe('기록 · 기록 없는 달(달력 없음)')

        if not fails:
            ok('%d×%d 글자 크게: 탭 5개 + 기록 이번 달·지난달·두 달 전·달력 없는 달 — 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 칸 겹침 0'
               % (w, h))
        else:
            bad('%d 레이아웃 실패 %d: %s' % (w, len(fails), fails[:5]))
        if not errs and not [u for u in failed if 'favicon' not in u]:
            ok('%d 레이아웃 점검 오류 0' % w)
        else:
            bad('%d 오류: %s %s' % (w, errs[:2], failed[:2]))
        ctx.close()


# ── 6. dist 단일 파일 ────────────────────────────────────────────────────────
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
    r0 = page.evaluate(V8.PROBE_JS)
    t0 = page.evaluate(TAP_PROBE_JS)
    e0 = verify_tap(t0, 'dist-cur')
    cell = page.evaluate("""() => { const b = document.querySelector('#month-mood-cal button.mood-cal__cell.is-filled'); return b ? {key: b.getAttribute('data-key'), mood: b.getAttribute('data-mood'), note: ((ND.App.getState().logs[b.getAttribute('data-key')]||{}).note)||''} : null; }""")
    page.click('#month-mood-cal button[data-key="%s"]' % cell['key'])
    page.wait_for_timeout(420)
    m0 = page.evaluate(MODAL_JS)
    rel0 = page.evaluate('(k) => ND.Logic.relativeDay(k)', cell['key']) if cell else None
    me0 = check_modal(m0, cell['key'], cell['mood'], cell['note'], rel0, 'dist') if cell else ['버튼 없음']
    page.click('#modal-root [data-act="modal-close"]')
    page.wait_for_timeout(300)
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(460)
    t1 = page.evaluate(TAP_PROBE_JS)
    e1 = verify_tap(t1, 'dist-prev')
    pm_btn = page.evaluate("""() => { const b = document.querySelector('#month-mood-cal button.mood-cal__cell.is-filled'); return b ? {key: b.getAttribute('data-key'), mood: b.getAttribute('data-mood'), note: ((ND.App.getState().logs[b.getAttribute('data-key')]||{}).note)||''} : null; }""")
    page.click('#month-mood-cal button[data-key="%s"]' % pm_btn['key'])
    page.wait_for_timeout(420)
    m1 = page.evaluate(MODAL_JS)
    rel1 = page.evaluate('(k) => ND.Logic.relativeDay(k)', pm_btn['key']) if pm_btn else None
    me1 = check_modal(m1, pm_btn['key'], pm_btn['mood'], pm_btn['note'], rel1, 'dist-prev') if pm_btn else ['버튼 없음']
    if (ver == '1.35.0' and not e0 and not e1 and not me0 and not me1 and t0['btnN'] >= 3
            and pm_btn and pm_btn['key'].startswith(sd['pm'] + '-') and t1['month'] == sd['pm'] and not errs
            and not [u for u in failed if 'favicon' not in u]):
        ok('dist 단일 파일: 버전 1.35.0 · 이번 달 버튼 %d개 탭 → 시트(%s) · ‹ 지난달 버튼 탭 → 시트(%s) · 오류 0 (assets 없이)'
           % (t0['btnN'], cell['key'], pm_btn['key']))
    else:
        bad('dist 단일 파일 이상: ver %s / e0 %s / e1 %s / me0 %s / me1 %s / err %s %s'
            % (ver, e0[:3], e1[:3], me0, me1, errs[:2], failed[:2]))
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

        ctx_tap = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                                timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        tap_ui_checks(ctx_tap)
        ctx_tap.close()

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
    print('1.29.0(1.35.0 갱신) 기분 달력 날짜 눌러 그날 기록 열기 검증 통과 (%d개)' % len(checks))
