#!/usr/bin/env python3
"""NOAH Daily 1.37.0 신규 검증: 빈 달(기분 기록 0일) 카드에서 메모만 있는 날 달력·「메모만 N일」.

확인 항목
  · 정적: 버전 1.37.0 · sw 캐시 noah-daily-v1.37.0-1 · schemaVersion 2 유지(새 저장 필드 0) ·
    logic(moodMonthBounds — 기분 또는 trim한 메모가 있는 첫 달까지 이동 범위 · 1.37.0 최소 변경) ·
    app(monthMoodMiniHtml 빈 달 메모 분기 #month-mood-memo · 기분 기록 없이 <span id=month-mood-memo-only>메모만 N일</span> ·
    달력 aria 메모만 N일 · 1.32.0~1.28.0 유지) ·
    css(1.37.0 블록 .month-mood--memo … .month-mood__memo-only nowrap · 새 글자 크기 규칙 0 → px font-size 392쌍 유지) ·
    docs/v1.37.0.md · README · 레퍼런스 메모 · dist 1.37.0/data URI 93/2,900KB 미만
  · 로직: moodMonthBounds(기분 없는 달의 메모만 있는 날도 earliest에 포함 · 공백만 메모 제외 · 잘못된 기분만 제외 ·
    잘못된 기분+메모 포함 · 이번 달만 메모 있으면 earliest=이번 달 · 미래 달 메모 제외 · 상태 불변) ·
    메모만 있는 달 moodMonthStats 0일
  · 화면(390×844, 시드: 이번 달 기분 0일 · 메모만 2일(오늘-2·오늘-5) · 미래 메모 1개 · 지난달 메모만 1일 · 두 달 전 빈 달 · 세 달 전 기분 1일):
    - 이번 달: #month-mood-memo 카드(빈 카드 #month-mood-empty 아님) · 제목 「이번 달은 기분 기록 없이 메모만 2일」 ·
      #month-mood-memo-only 「메모만 2일」 제목 안 · nowrap · span(버튼 아님) · 대비 ≥4.5 · 설명 · 점 2곳(미래 메모 제외) ·
      달력 aria 「… 기분 달력: 메모만 2일 · 오늘 …」 · data-total 0 · verify_tap 일치 · 안내 새 문구 한 줄 · 「오늘 기분 남기기」 44px
    - 빈 날(오늘-3) 메모 저장 → 「메모만 3일」·점 3곳·aria 즉시 갱신 → 삭제 → 「메모만 2일」
    - 메모만 있던 날(오늘-2) 열기 → 메모 미리 채워짐 · 기록 삭제 → 「메모만 1일」·점 1곳 → 같은 날 메모 다시 저장 → 「메모만 2일」
    - 메모만 있던 날에 기분 「좋음」 추가 → 기분 요약 카드로 전환(기분 기록 1일 · 「메모만 1일」 · 점 1곳) →
      기분 다시 끄기 → 메모 카드 복귀 「메모만 2일」·점 2곳
    - 남은 메모 모두 삭제 → 기존 빈 카드(「이번 달 기분 기록이 아직 없어요」·「오늘 기분 남기기」) 복귀 · 달력 없음
    - ‹ 지난달(메모만 1일): #month-mood-memo · 「{달}에는 기분 기록 없이 메모만 1일」·점 1곳(7일)·aria 「메모만 1일」·「이번 달 보기」 44px ·
      메모 날짜 눌러 시트에 메모 「지난달 메모만」 열림
    - ‹ 두 달 전(진짜 빈 달): 기존 빈 카드(#month-mood-empty) 「{달}에는 기분 기록이 없어요」·달력 없음 (회귀)
    - ‹ 세 달 전(기분 1일): 기존 기분 요약 카드·메모 문구 없음·이전 달 비활성
    - 「이번 달 보기」 복귀 · 기분 기록이 하나도 없는 상태에서 지난달 메모만 있는 경우 ‹로 지난달 이동 가능(earliest=지난달)·이전 달 비활성
  · 다크 대비: 기록(메모 카드 제목 「메모만 2일」·설명·안내·달력) · 지난달 · 글자 크게(제목/메모만 14.0625px·안내 11.8125px) — 4.5:1 미만 0
  · 레이아웃(390×844·320×568, 글자 크게·일반): 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 「메모만 2일」 한 줄(nowrap) ·
    320 글자 크게 안내 2줄 균형(점(•)은 메모만 있는 날 · / 날짜를 눌러 보거나 남겨요) · 콘솔 0
  · dist 단일 파일(assets 없이): 1.37.0 · 메모 카드 · 빈 날 메모 저장 → 「메모만 3일」 → 삭제 → 「메모만 2일」 · 오류 0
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
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), '.tmp', 'v1330test')
os.makedirs(OUT, exist_ok=True)
RESEARCH = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'research', 'noah-daily-empty-month-refs.md')


def _load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, 'tools', fname))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


VT = _load('v1230test', 'v1230test.py')
V7 = _load('v1270test', 'v1270test.py')
V8 = _load('v1280test', 'v1280test.py')
V9 = _load('v1290test', 'v1290test.py')
V11 = _load('v1310test', 'v1310test.py')
V12 = _load('v1320test', 'v1320test.py')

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


TAP_PROBE_JS = V9.TAP_PROBE_JS
MODAL_JS = V9.MODAL_JS
CELL_JS = V11.CELL_JS
SHEET_JS = V11.SHEET_JS
cell_by_key = V11.cell_by_key
dot_shape_ok = V11.dot_shape_ok
verify_tap = V9.verify_tap
hint_lines_ok = V12.hint_lines_ok
parse_rgb = V9.parse_rgb
contrast = V8.contrast

HINT_TEXT = V12.HINT_TEXT
OLD_HINT = V12.OLD_HINT
DESC_TEXT = '메모만 있는 날짜를 눌러 그날 메모를 보거나 기분을 더해요.'
EMPTY_CUR_TITLE = '이번 달 기분 기록이 아직 없어요'
EMPTY_PAST_SUFFIX = '에는 기분 기록이 없어요'


def fmt_fails(r):
    return VT._fmt_fails(r)


# ── 시드: 이번 달 기분 0일 · 메모만 2일 · 미래 메모 · 지난달 메모만 1일 · 두 달 전 빈 달 · 세 달 전 기분 1일 ──
SEED_MEMO = r"""() => {
  const L = ND.Logic, T = L.todayKey(), cur = T.slice(0, 7), day = L.parseKey(T).getDate();
  const pad = n => (n < 10 ? '0' : '') + n;
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.settings.mode = 'light'; st.settings.accent = 'peach';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  const pm = L.shiftMonthKey(cur, -1), pm2 = L.shiftMonthKey(cur, -2), pm3 = L.shiftMonthKey(cur, -3);
  const last = new Date(Number(cur.slice(0, 4)), Number(cur.slice(5, 7)), 0).getDate();
  const mA = day - 2, mB = day - 5, eAdd = day - 3;
  const kA = cur + '-' + pad(mA), kB = cur + '-' + pad(mB), kAdd = cur + '-' + pad(eAdd), kFut = cur + '-' + pad(last);
  L.setNote(st, kA, '메모만 있는 날');
  L.setNote(st, kB, '두 번째 메모');
  if (last > day) st.logs[kFut] = {mood: null, note: '미래 메모', updatedAt: new Date().toISOString()};
  L.setNote(st, pm + '-07', '지난달 메모만');
  L.setMood(st, pm3 + '-03', 3);
  ND.Storage.save(st); ND.App.setState(st);
  window.__seed = {T: T, cur: cur, day: day, pm: pm, pm2: pm2, pm3: pm3, mA: mA, mB: mB, eAdd: eAdd, last: last,
    kA: kA, kB: kB, kAdd: kAdd, kFut: kFut, kPrevMemo: pm + '-07'};
  const r = document.querySelector('.nav-item[data-tab="records"]'); if (r) r.click();
}"""

# ── 시드: 기분 기록이 하나도 없고 이번 달·지난달에 메모만 있는 상태(earliest = 지난달) ──
SEED_MEMO_ONLY = r"""() => {
  const L = ND.Logic, T = L.todayKey(), cur = T.slice(0, 7), day = L.parseKey(T).getDate();
  const pad = n => (n < 10 ? '0' : '') + n;
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.settings.mode = 'light'; st.settings.accent = 'peach';
  const pm = L.shiftMonthKey(cur, -1);
  const kCur = cur + '-' + pad(Math.max(1, day - 1));
  L.setNote(st, kCur, '이번 달 메모만');
  L.setNote(st, pm + '-07', '지난달 메모만');
  ND.Storage.save(st); ND.App.setState(st);
  window.__seed = {T: T, cur: cur, pm: pm, kCur: kCur, kPrev: pm + '-07'};
  const r = document.querySelector('.nav-item[data-tab="records"]'); if (r) r.click();
}"""

# ── 화면 JS: 빈 달 메모 카드 / 기존 빈 카드 / 기분 요약 카드 상태 ───────────────
MEMO_JS = r"""() => {
  const q = (s) => document.querySelector(s);
  const txt = (el) => el ? el.textContent.replace(/\s+/g, ' ').trim() : null;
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
      } else {
        out.push({top: top, text: t[i], left: rects[0].left, right: rects[0].right});
      }
    }
    return out.map(l => ({top: l.top, text: l.text, w: l.right - l.left}));
  }
  const mini = q('#month-mood-mini');
  const moodCard = mini ? mini.querySelector('.month-mood') : null;
  const card = q('#month-mood-memo'), empty = q('#month-mood-mini .month-mood.is-empty');
  const title = card ? card.querySelector('.month-mood__empty-title') : null;
  const desc = card ? card.querySelector('.month-mood__empty-desc') : null;
  const span = q('#month-mood-memo-only');
  const cal = q('#month-mood-cal'), hint = q('.mood-cal__hint');
  const cta = mini ? mini.querySelector('.month-mood__cta') : null;
  const cardBg = card ? getComputedStyle(card).backgroundColor : (empty ? getComputedStyle(empty).backgroundColor : null);
  const spanCS = span ? getComputedStyle(span) : null;
  const cs = card ? getComputedStyle(card) : null;
  const statMemo = mini ? mini.querySelector('.month-mood__stat .month-mood__memo-only') : null;
  const total = q('#month-mood-total');
  const hr = hint ? hint.getBoundingClientRect() : null, cr = cal ? cal.getBoundingClientRect() : null;
  const tr = title ? title.getBoundingClientRect() : null, dr = desc ? desc.getBoundingClientRect() : null;
  const mr = card ? card.getBoundingClientRect() : null;
  const titleCS = title ? getComputedStyle(title) : null, descCS = desc ? getComputedStyle(desc) : null;
  return {
    ver: ND.APP.version, month: txt(q('#month-mood-month')), heading: mini ? txt(mini.querySelector('.section-head h2')) : null,
    hasMemoCard: !!card, cardId: card ? card.id : null, cardCls: card ? card.className : null,
    hasEmpty: !!empty, emptyTitle: empty ? txt(empty.querySelector('.month-mood__empty-title')) : null,
    emptyDesc: empty ? txt(empty.querySelector('.month-mood__empty-desc')) : null,
    emptyCta: empty && empty.querySelector('.month-mood__cta') ? txt(empty.querySelector('.month-mood__cta')) : null,
    emptyCtaAct: empty && empty.querySelector('.month-mood__cta') ? empty.querySelector('.month-mood__cta').getAttribute('data-act') : null,
    cardText: moodCard ? txt(moodCard) : null,
    title: title ? txt(title) : null, titleFs: titleCS ? parseFloat(titleCS.fontSize) : null,
    titleColor: titleCS ? titleCS.color : null, titleW: tr ? tr.width : 0,
    desc: desc ? txt(desc) : null, descColor: descCS ? descCS.color : null,
    descLines: desc ? lines(desc) : [], descInside: !!(mr && dr && dr.left >= mr.left - 0.5 && dr.right <= mr.right + 0.5),
    hasSpan: !!span, memo: span ? {
      txt: txt(span), raw: span.textContent, id: span.id, cls: span.className, tag: span.tagName,
      fs: parseFloat(spanCS.fontSize), fw: spanCS.fontWeight, color: spanCS.color, ws: spanCS.whiteSpace,
      inTitle: !!(title && title.contains(span)), inStat: !!(statMemo && statMemo === span),
      bg: cardBg, tabindex: span.getAttribute('tabindex'), role: span.getAttribute('role'),
      ariaHidden: span.getAttribute('aria-hidden'), lines: lines(span),
      inside: !!(mr && span.getBoundingClientRect().right <= mr.right + 0.5 && span.getBoundingClientRect().left >= mr.left - 0.5)
    } : null,
    total: txt(total), totalN: total ? parseInt(total.textContent, 10) : null,
    statMemo: statMemo ? txt(statMemo) : null,
    stack: !!q('#month-mood-stack'), top: txt(q('#month-mood-top')), cmp: !!q('#month-mood-cmp'),
    cal: !!cal, calMonth: cal ? cal.getAttribute('data-month') : null, calTotal: cal ? cal.getAttribute('data-total') : null,
    calAria: cal ? cal.getAttribute('aria-label') : null,
    dots: document.querySelectorAll('#month-mood-cal .mood-cal__memo-dot').length,
    memoCells: Array.from(document.querySelectorAll('#month-mood-cal .mood-cal__cell.is-memo')).map(c => c.getAttribute('data-key')),
    hint: hint ? {
      txt: txt(hint), fs: parseFloat(getComputedStyle(hint).fontSize), color: getComputedStyle(hint).color,
      bg: getComputedStyle(cal).backgroundColor, hidden: hint.getAttribute('aria-hidden'), inCal: cal.contains(hint),
      inside: !!(hr && cr && hr.left >= cr.left - 0.5 && hr.right <= cr.right + 0.5 && hr.top >= cr.top - 0.5 && hr.bottom <= cr.bottom + 0.5),
      lines: lines(hint), w: hr ? hr.width : 0, h: hr ? hr.height : 0
    } : null,
    cta: cta ? {txt: txt(cta), act: cta.getAttribute('data-act'), key: cta.getAttribute('data-key'), h: cta.getBoundingClientRect().height} : null,
    prevDis: q('#month-mood-mini [data-act="mood-month-prev"]') ? q('#month-mood-mini [data-act="mood-month-prev"]').disabled : null,
    nextDis: q('#month-mood-mini [data-act="mood-month-next"]') ? q('#month-mood-mini [data-act="mood-month-next"]').disabled : null,
    sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth
  };
}"""


def memo_contrast(s):
    m = s.get('memo')
    if not m or not m.get('bg'):
        return None
    fg, bg = parse_rgb(m['color']), parse_rgb(m['bg'])
    if not fg or not bg:
        return None
    return contrast(fg, bg)


def desc_contrast(s):
    if not s.get('descColor') or not s.get('memo'):
        return None
    fg, bg = parse_rgb(s['descColor']), parse_rgb(s['memo']['bg'])
    if not fg or not bg:
        return None
    return contrast(fg, bg)


def hint_c(s):
    h = s.get('hint')
    if not h:
        return None
    fg, bg = parse_rgb(h['color']), parse_rgb(h['bg'])
    if not fg or not bg:
        return None
    return contrast(fg, bg)


def memo_shape_ok(s, n, fs=12.5):
    m = s.get('memo')
    return bool(m and m['txt'] == '메모만 %d일' % n and m['raw'] == '메모만 %d일' % n and m['id'] == 'month-mood-memo-only'
                and m['tag'] == 'SPAN' and m['inTitle'] and not m['inStat'] and m['inside']
                and m['ws'] == 'nowrap' and abs(m['fs'] - fs) < 0.01
                and m['tabindex'] is None and m['role'] is None and m['ariaHidden'] is None
                and 'month-mood__memo-only' in m['cls'] and len(m['lines']) == 1)


def card_ok(s, month_lbl, n, is_cur, fs=12.5):
    title = ('이번 달은 기분 기록 없이 메모만 %d일' % n) if is_cur else ('%s에는 기분 기록 없이 메모만 %d일' % (month_lbl, n))
    cta_t = '오늘 기분 남기기' if is_cur else '이번 달 보기'
    cta_a = 'diary-open' if is_cur else 'mood-month-current'
    return bool(s['hasMemoCard'] and not s['hasEmpty'] and s['cardId'] == 'month-mood-memo'
                and 'month-mood--memo' in (s['cardCls'] or '') and 'month-mood' in (s['cardCls'] or '')
                and s['title'] == title and s['desc'] == DESC_TEXT and memo_shape_ok(s, n, fs)
                and s['cta'] and s['cta']['txt'] == cta_t and s['cta']['act'] == cta_a and s['cta']['h'] >= 44
                and s['cal'] and s['dots'] == n and s['calTotal'] == '0'
                and s['hint'] and s['hint']['txt'] == HINT_TEXT and s['hint']['hidden'] == 'true' and s['hint']['inCal']
                and not s['stack'] and not s['top'] and not s['cmp'] and s['total'] is None)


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
            and not any(k in data for k in ('memoCard', 'memoMonth', 'monthMemo', 'memoOnly', 'emptyMonth'))):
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
    if not miss and not any(k in logic for k in ('monthMemoOnlyCount', 'memoOnly', 'memo-only', 'moodSummary')):
        ok('logic.js: 1.37.0 최소 변경 — moodMonthBounds가 기분 또는 trim한 메모가 있는 달까지 포함(hasMood·hasMemo) · '
           '기존 기분·일기 함수 그대로 · 달력 계산은 app.js')
    else:
        bad('logic.js 1.37.0 누락/이상: %s' % miss)

    app_need = ['if (!d.total && memoOnly) {',
                'id="month-mood-memo"',
                "기분 기록 없이 <span class=\"month-mood__memo-only\" id=\"month-mood-memo-only\">메모만 ' + memoOnly + '일</span>",
                '메모만 있는 날짜를 눌러 그날 메모를 보거나 기분을 더해요.',
                'var cells = [], b, memoN = 0;', 'if (memo) memoN++;',
                "(memoN ? '메모만 ' + memoN + '일' : '기록 없음')",
                # 1.32.0~1.28.0 유지
                'function monthMemoOnlyCount(y, m, last)', 'var memoOnly = monthMemoOnlyCount(d.year, d.month, d.days);',
                "id=\"month-mood-memo-only\">메모만 ' + memoOnly + '일</span>'",
                "점(•)은 메모만 있는 날 · 날짜를 눌러 보거나 남겨요",
                'var memo = !mo && key <= today && rec && rec.note && String(rec.note).trim();',
                "'is-empty is-memo'", 'mood-cal__memo-dot', 'function monthMoodCalendarHtml', 'function monthMoodMiniHtml']
    miss = [x for x in app_need if x not in app]
    if not miss:
        ok('app.js: 빈 달 메모 분기(#month-mood-memo · 「기분 기록 없이 메모만 N일」·설명·달력·CTA) · 달력 aria 메모만 N일 · '
           '1.32.0~1.28.0 규칙(monthMemoOnlyCount·메모 점·새 안내 문구) 유지')
    else:
        bad('app.js 1.37.0 누락: %s' % miss)
    if OLD_HINT not in app and '이번 달 기분 기록이 아직 없어요' in app and '에는 기분 기록이 없어요' in app:
        ok('app.js: 기존 빈 카드 두 분기 유지 · 1.31.0 옛 안내 문구 없음')
    else:
        bad('app.js 빈 카드/옛 안내 문구 이상')

    css_no_large = '\n'.join(ln for ln in css.split('\n') if not ln.strip().startswith('html[data-font="large"]'))
    orig = re.findall(r'(?<![0-9.])font-size:\s*([0-9.]+)px', re.sub(r'/\*.*?\*/', '', css_no_large, flags=re.S))
    large = re.findall(r'font-size:\s*([0-9.]+)px', '\n'.join(
        ln for ln in css.split('\n') if ln.strip().startswith('html[data-font="large"]')))
    expect = sorted('%g' % round(float(v) * 1.125, 4) for v in orig)
    got = sorted('%g' % float(v) for v in large)
    if len(orig) == 392 and expect == got:
        ok('style.css: px font-size %d개 규칙 전부 html[data-font="large"] ×1.125 짝(값 일치 %d개) — 1.37.0 새 글자 크기 규칙 0(제목·설명 글자 크기 재사용)'
           % (len(orig), len(large)))
    else:
        bad('style.css 글자 크게 짝 이상: 원본 %d / 큰 %d / 차이 %s' % (len(orig), len(large), sorted(set(expect) ^ set(got))[:6]))
    css_need = ['1.33.0: 빈 달 카드에서 메모만 있는 날 요약 · 기분 미니 달력',
                '.month-mood--memo .month-mood__empty-title .month-mood__memo-only { white-space: nowrap; }',
                '1.32.0: 월 요약 메모만 N일 · 달력 안내에 점 뜻 연결',
                '.month-mood__memo-only { color: var(--text-soft); }',
                '1.31.0: 메모만 있는 날 작은 점 · 빈 날 시트 삭제 버튼 숨김',
                '.mood-cal__memo-dot { width: 5px; height: 5px; border-radius: 50%; background: var(--text-soft); }',
                '1.30.0: 빈 날 기록 추가 · 상단 바에 가리지 않는 스크롤 여백',
                '1.29.0: 기분 달력 날짜 칸 누르기 — 기록 있는 날 버튼 · 터치 영역 키우기',
                '.mood-cal__hint { display: block; text-align: center; font-size: 10.5px;',
                '1.28.0: 그 달의 기분 미니 달력']
    miss = [x for x in css_need if x not in css]
    if not miss:
        ok('style.css: 1.37.0 블록(제목 안 「메모만 N일」 nowrap 1줄) + 1.32.0~1.28.0 블록 그대로 유지')
    else:
        bad('style.css 1.37.0 규칙 누락: %s' % miss)

    doc_path = os.path.join(ROOT, 'docs', 'v1.37.0.md')
    if os.path.exists(doc_path) and os.path.getsize(doc_path) >= 5000:
        dd = open(doc_path, encoding='utf-8').read()
        need_d = ['1.37.0', 'noah-daily-v1.37.0-1', 'month-mood--memo', 'month-mood-memo', 'month-mood__memo-only',
                  'monthMemoOnlyCount', '메모만 1일', '메모만 2일', '점(•)은 메모만 있는 날',
                  'moodMonthBounds', 'hasMemo', '5.76', '7.62', '5.30', '6.87', 'schemaVersion 2', 'v1330test', '한계']
        if all(x in dd for x in need_d):
            ok('docs/v1.37.0.md: %.1fKB · 빈 달 메모 카드·이동 범위·대비·검증 절차·한계' % (os.path.getsize(doc_path) / 1024))
        else:
            bad('docs/v1.37.0.md 내용 부족: %s' % [x for x in need_d if x not in dd])
    else:
        bad('docs/v1.37.0.md 없음/작음')
    if os.path.exists(RESEARCH) and os.path.getsize(RESEARCH) >= 1500:
        rs = open(RESEARCH, encoding='utf-8').read()
        links = re.findall(r'https?://[^\s)]+', rs)
        if ('빈 달' in rs and 'month-mood--memo' in rs and 'moodMonthBounds' in rs and len(links) >= 8):
            ok('research/noah-daily-empty-month-refs.md: 빈 상태·월 이동·메모 달력 레퍼런스 메모 %.1fKB (%d링크)'
               % (os.path.getsize(RESEARCH) / 1024, len(links)))
        else:
            bad('research 레퍼런스 메모 내용 부족')
    else:
        bad('research/noah-daily-empty-month-refs.md 없음/작음')

    if ('1.37.0' in readme and '메모만 1일' in readme and 'month-mood--memo' in readme
            and 'month-mood-memo' in readme and 'moodMonthBounds' in readme
            and 'docs/v1.37.0.md' in readme and 'docs/v1.32.0.md' in readme
            and 'v1330test.py' in readme and 'verify_live_v1330.py' in readme):
        ok('README.md: 1.37.0·빈 달 메모 카드·이동 범위·docs 링크(1.37.0·1.32.0 유지)·테스트 안내 반영')
    else:
        bad('README.md 1.37.0 반영 부족')

    duri = len(re.findall(r'data:image/(?:webp|png|jpeg);base64,', dist))
    dkb = os.path.getsize(dist_path) / 1024
    if (duri == 93 and 2820 < dkb < 2900 and "version: '1.37.0'" in dist
            and 'month-mood--memo' in dist and 'id="month-mood-memo"' in dist
            and '기분 기록 없이 <span class="month-mood__memo-only" id="month-mood-memo-only">메모만 ' in dist
            and 'if (memo) memoN++;' in dist and "버튼이 없는" not in dist
            and 'monthMemoOnlyCount' in dist and 'month-mood__memo-only' in dist and HINT_TEXT in dist and OLD_HINT not in dist
            and 'mood-cal__memo-dot' in dist and 'var hasRec =' in dist and 'is-future' in dist):
        ok('dist: %.2fKB · data URI %d개(새 이미지 0) · 2,900KB 미만 · 1.37.0 빈 달 메모 카드·이동 범위 포함' % (dkb, duri))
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
  const pm = L.shiftMonthKey(cur, -1), pm2 = L.shiftMonthKey(cur, -2), pm4 = L.shiftMonthKey(cur, -4);
  const nx = L.shiftMonthKey(cur, 1);
  const out = {version: ND.APP.version, schema: ND.APP.schemaVersion, stateKeys: Object.keys(ND.createState()).sort()};
  function mk() { const s = ND.createState(); s.onboarded = true; return s; }
  /* 기분만 있는 달(두 달 전) */
  const s1 = mk(); L.setMood(s1, pm2 + '-03', 4); L.setNote(s1, pm2 + '-04', '같은 달 메모');
  /* 메모만 있는 달(네 달 전) — 기분 기록 0 */
  const s2 = mk(); L.setNote(s2, pm4 + '-10', '  메모만 있는 날  ');
  const before = JSON.stringify(s2);
  const st2 = L.moodMonthStats(s2, Number(pm4.slice(0, 4)), Number(pm4.slice(5, 7)) - 1);
  /* 공백만 메모 */
  const s3 = mk(); s3.logs[pm4 + '-11'] = {mood: null, note: '   ', updatedAt: new Date().toISOString()};
  /* 잘못된 기분만 */
  const s4 = mk(); s4.logs[pm4 + '-07'] = {mood: 9, updatedAt: new Date().toISOString()};
  /* 잘못된 기분 + 메모 */
  const s5 = mk(); s5.logs[pm4 + '-07'] = {mood: 9, note: '메모 있음', updatedAt: new Date().toISOString()};
  /* 이번 달 메모만 */
  const s6 = mk(); L.setNote(s6, cur + '-01', '이번 달 메모만');
  /* 미래 달 메모만 (범위 밖) */
  const s7 = mk(); L.setNote(s7, nx + '-05', '미래 달 메모');
  const b1 = L.moodMonthBounds(s1), b2 = L.moodMonthBounds(s2), b3 = L.moodMonthBounds(s3), b4 = L.moodMonthBounds(s4),
    b5 = L.moodMonthBounds(s5), b6 = L.moodMonthBounds(s6), b7 = L.moodMonthBounds(s7);
  out.bounds = {
    moodMonth: b1.earliest, memoMonth: b2.earliest, pm2: pm2, pm4: pm4, cur: cur,
    wsOnly: b3.earliest, invalidOnly: b4.earliest, invalidMemo: b5.earliest,
    curMemo: b6.earliest, futureMemo: b7.earliest, empty: L.moodMonthBounds(mk()).earliest
  };
  out.memoMonthStats = {total: st2.total, top: st2.top, avg: st2.average};
  out.mutated = JSON.stringify(s2) !== before;
  /* 메모만 있는 날: logs에 note만 · 기분 통계 0일 · 같은 날 기분 추가 시 1일 */
  const s8 = mk(); L.setNote(s8, pm4 + '-12', '메모만');
  const m0 = L.moodMonthStats(s8, Number(pm4.slice(0, 4)), Number(pm4.slice(5, 7)) - 1);
  L.setMood(s8, pm4 + '-12', 4);
  const m1 = L.moodMonthStats(s8, Number(pm4.slice(0, 4)), Number(pm4.slice(5, 7)) - 1);
  out.memoOnly = {log: s8.logs[pm4 + '-12'] ? {mood: s8.logs[pm4 + '-12'].mood, note: s8.logs[pm4 + '-12'].note} : null,
    total0: m0.total, total1: m1.total, avg1: m1.average};
  return out;
}"""


def logic_checks(page):
    print('· 2. 로직 — moodMonthBounds 메모만 있는 달 포함 · 메모만 있는 날 기분 통계 0일')
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    r = page.evaluate(LOGIC_JS)
    if r['version'] == '1.37.0' and r['schema'] == 2:
        ok('실행 중 앱 버전 1.37.0 · schemaVersion 2')
    else:
        bad('실행 버전/스키마 이상: %s / %s' % (r.get('version'), r.get('schema')))
    if len(r['stateKeys']) == 22 and 'logs' in r['stateKeys'] and 'memoCard' not in r['stateKeys']:
        ok('상태 키 %d개 그대로(새 저장 필드 0 · logs 그대로)' % len(r['stateKeys']))
    else:
        bad('상태 키 이상: %d %s' % (len(r['stateKeys']), r['stateKeys']))
    b = r['bounds']
    if (b['moodMonth'] == b['pm2'] and b['memoMonth'] == b['pm4'] and b['wsOnly'] is None and b['invalidOnly'] is None
            and b['invalidMemo'] == b['pm4'] and b['curMemo'] == b['cur'] and b['futureMemo'] is None and b['empty'] is None):
        ok('moodMonthBounds: 기분 있는 달·메모만 있는 달(네 달 전) 포함 · 공백만 메모/잘못된 기분만은 제외 · 잘못된 기분+메모 포함 · '
           '이번 달 메모만이면 earliest=이번 달 · 미래 달 메모 제외 · 기록 0이면 null')
    else:
        bad('moodMonthBounds 이상: %s' % b)
    ms = r['memoMonthStats']
    if ms['total'] == 0 and ms['top'] is None and abs(ms['avg']) < 0.001 and not r['mutated']:
        ok('메모만 있는 달: moodMonthStats 0일 · top null · 평균 0 · 상태 불변')
    else:
        bad('메모만 있는 달 통계 이상: %s / mutated %s' % (ms, r['mutated']))
    mo = r['memoOnly']
    if mo['log'] and mo['log']['note'] == '메모만' and mo['total0'] == 0 and mo['total1'] == 1 and abs(mo['avg1'] - 4.0) < 0.001:
        ok('메모만 있는 날: 기분 통계 0일 → 같은 날 기분 4 추가 → 1일·평균 4.0 (기존 setNote·setMood 그대로)')
    else:
        bad('메모만 있는 날 로직 이상: %s' % mo)


# ── 3. 화면 — 이번 달 빈 달 메모 카드·추가/삭제·기분 전환 후 빈 카드 복귀 ─────────
def ui_checks(ctx):
    print('· 3. 화면 — 빈 달 메모 카드 「메모만 N일」·미니 달력(점만) · 즉시 갱신 (390×844)')
    page = ctx.new_page()
    errs, failed = [], []
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'AudioContext' not in m.text else None)
    page.on('pageerror', lambda e: errs.append(str(e)) if 'AudioContext' not in str(e) else None)
    page.on('requestfailed', lambda r: failed.append(r.url))
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(SEED_MEMO, {})
    page.wait_for_timeout(600)
    sd = page.evaluate('() => window.__seed')
    cur, pm, pm2, pm3 = sd['cur'], sd['pm'], sd['pm2'], sd['pm3']
    kA, kB, kAdd, kFut, kPrev = sd['kA'], sd['kB'], sd['kAdd'], sd['kFut'], sd['kPrevMemo']
    day = sd['day']
    cur_lbl = cur[:4] + '년 ' + str(int(cur[5:7])) + '월'
    pm_lbl = pm[:4] + '년 ' + str(int(pm[5:7])) + '월'
    pm2_lbl = pm2[:4] + '년 ' + str(int(pm2[5:7])) + '월'
    pm3_lbl = pm3[:4] + '년 ' + str(int(pm3[5:7])) + '월'

    # (1) 이번 달: 빈 달 메모 카드 · 「메모만 2일」 · 점 2곳 · 미래 메모 제외 · aria · 안내 · CTA
    s0 = page.evaluate(MEMO_JS)
    t0 = page.evaluate(TAP_PROBE_JS)
    a0 = page.evaluate(CELL_JS)
    want_aria0 = '%s 기분 달력: 메모만 2일 · 오늘 %d일' % (cur_lbl, day)
    if (s0['ver'] == '1.37.0' and s0['month'] == cur_lbl and s0['heading'] == '이번 달 기분 요약'
            and card_ok(s0, cur_lbl, 2, True)):
        ok('이번 달(기분 기록 0일 · 메모만 2일): #month-mood-memo 카드 · 제목 「이번 달은 기분 기록 없이 메모만 2일」 · '
           '#month-mood-memo-only(제목 안 span·nowrap·한 줄) · 설명 · 「오늘 기분 남기기」 44px · 기분 분포/비교 없음')
    else:
        bad('이번 달 메모 카드 이상: hasMemoCard %s / hasEmpty %s / title %r / desc %r / memo %s / cta %s / dots %s'
            % (s0.get('hasMemoCard'), s0.get('hasEmpty'), s0.get('title'), s0.get('desc'), s0.get('memo'), s0.get('cta'), s0.get('dots')))
    mc0 = memo_contrast(s0)
    dc0 = desc_contrast(s0)
    if mc0 is not None and mc0 >= 4.5 and dc0 is not None and dc0 >= 4.5:
        ok('메모 카드 라이트 대비: 「메모만 2일」 %.2f:1 (%s on %s) · 설명 %.2f:1 — ≥4.5' % (mc0, s0['memo']['color'], s0['memo']['bg'], dc0))
    else:
        bad('메모 카드 라이트 대비 부족: memo %s / desc %s' % (mc0, dc0))
    if s0['calAria'] == want_aria0 and s0['calMonth'] == cur and s0['calTotal'] == '0' \
            and sorted(s0['memoCells']) == sorted([kA, kB]) and not verify_tap(t0, 'cur'):
        ok('달력: aria 「%s」 · data-total 0 · 점 2곳(%s·%s) · 미래 메모(%s) 제외 · verify_tap 일치'
           % (s0['calAria'], kA, kB, kFut))
    else:
        bad('달력 이상: aria %r (기대 %r) / cells %s / tap %s' % (s0['calAria'], want_aria0, s0['memoCells'], verify_tap(t0, 'cur')[:3]))
    hl0 = hint_lines_ok(s0, 1)
    hc0 = hint_c(s0)
    if hl0[0] and hc0 is not None and hc0 >= 4.5:
        ok('달력 안내 새 문구 한 줄 · 대비 %.2f:1 · 달력 안: %s' % (hc0, hl0[1]))
    else:
        bad('달력 안내 이상: %s / 대비 %s' % (hl0[1], hc0))
    cA = cell_by_key(a0, kA)
    cAdd = cell_by_key(a0, kAdd)
    cFut = cell_by_key(a0, kFut)
    if (cA and dot_shape_ok(cA) and cA['aria'] == '%d월 %d일 · 메모 있음 · 기록 보기' % (int(cur[5:7]), sd['mA'])
            and cAdd and not cAdd['dot'] and cAdd['aria'] == '%d월 %d일 · 기록 추가' % (int(cur[5:7]), sd['eAdd'])
            and cFut and cFut['future'] and cFut['tag'] == 'SPAN' and not cFut['dot']):
        ok('달력 칸: 메모 날(%s) 점 5×5px 원형·「메모 있음 · 기록 보기」 · 빈 날(%s) 「기록 추가」·점 없음 · 미래 날(%s) is-future span'
           % (kA, kAdd, kFut))
    else:
        bad('달력 칸 이상: cA %s / cAdd %s / cFut %s' % (cA and {k: cA[k] for k in ('dot', 'aria', 'memo', 'filled')}, cAdd and cAdd.get('aria'), cFut and {k: cFut.get(k) for k in ('future', 'tag', 'dot')}))
    page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
    page.wait_for_timeout(280)
    page.screenshot(path=os.path.join(OUT, 'memo-390.png'))

    # (2) 빈 날(오늘-3)에 메모 저장 → 「메모만 3일」 즉시 갱신 → 삭제 → 「메모만 2일」
    page.click('#month-mood-cal button[data-key="%s"]' % kAdd)
    page.wait_for_timeout(420)
    sh0 = page.evaluate(SHEET_JS)
    page.fill('#modal-root #d-note', '메모만 추가한 날')
    page.click('#modal-root [data-act="diary-save"]')
    page.wait_for_timeout(560)
    s1 = page.evaluate(MEMO_JS)
    a1 = page.evaluate(CELL_JS)
    cAdd1 = cell_by_key(a1, kAdd)
    if (not sh0['hasDel'] and card_ok(s1, cur_lbl, 3, True) and s1['calAria'] == '%s 기분 달력: 메모만 3일 · 오늘 %d일' % (cur_lbl, day)
            and sorted(s1['memoCells']) == sorted([kA, kB, kAdd]) and cAdd1 and dot_shape_ok(cAdd1)
            and cAdd1['aria'] == '%d월 %d일 · 메모 있음 · 기록 보기' % (int(cur[5:7]), sd['eAdd'])):
        ok('빈 날(%s)에 메모만 저장(빈 날 시트에 삭제 버튼 없음) → 제목·「메모만 3일」·점 3곳·aria 즉시 갱신 · 칸 「메모 있음 · 기록 보기」' % kAdd)
    else:
        bad('메모 추가 갱신 이상: sh0 %s / title %r / memo %s / dots %s / cells %s / cAdd %s'
            % (sh0.get('hasDel'), s1.get('title'), s1.get('memo'), s1.get('dots'), s1.get('memoCells'), cAdd1 and cAdd1.get('aria')))
    page.wait_for_timeout(1500)
    page.click('#month-mood-cal button[data-key="%s"]' % kAdd)
    page.wait_for_timeout(420)
    sh1 = page.evaluate(SHEET_JS)
    page.click('#modal-root [data-act="diary-clear"]')
    page.wait_for_timeout(340)
    page.click('#modal-root [data-act="confirm-ok"]')
    page.wait_for_timeout(560)
    s2 = page.evaluate(MEMO_JS)
    a2 = page.evaluate(CELL_JS)
    cAdd2 = cell_by_key(a2, kAdd)
    if (sh1['hasDel'] and card_ok(s2, cur_lbl, 2, True) and sorted(s2['memoCells']) == sorted([kA, kB])
            and cAdd2 and not cAdd2['dot'] and cAdd2['aria'] == '%d월 %d일 · 기록 추가' % (int(cur[5:7]), sd['eAdd'])):
        ok('추가한 메모 삭제 → 「메모만 2일」·점 2곳 즉시 복귀 · 빈 날 「기록 추가」')
    else:
        bad('메모 삭제 갱신 이상: sh1 %s / memo %s / dots %s / cells %s' % (sh1.get('hasDel'), s2.get('memo'), s2.get('dots'), s2.get('memoCells')))
    page.wait_for_timeout(2100)

    # (3) 메모만 있던 날(kA) 열기: 메모 미리 채워짐 · 삭제 → 「메모만 1일」 · 같은 날 다시 저장 → 「메모만 2일」
    page.click('#month-mood-cal button[data-key="%s"]' % kA)
    page.wait_for_timeout(440)
    sh2 = page.evaluate(SHEET_JS)
    val0 = page.input_value('#modal-root #d-note')
    page.click('#modal-root [data-act="diary-clear"]')
    page.wait_for_timeout(340)
    page.click('#modal-root [data-act="confirm-ok"]')
    page.wait_for_timeout(560)
    s3 = page.evaluate(MEMO_JS)
    if sh2['hasDel'] and val0 == '메모만 있는 날' and card_ok(s3, cur_lbl, 1, True) and s3['memoCells'] == [kB] \
            and s3['calAria'] == '%s 기분 달력: 메모만 1일 · 오늘 %d일' % (cur_lbl, day):
        ok('메모만 있던 날(%s) 열기 → 시트에 메모 「메모만 있는 날」 · 삭제 → 「메모만 1일」·점 1곳(%s)·aria 갱신' % (kA, kB))
    else:
        bad('메모 날 삭제 흐름 이상: sh2 %s / val %r / title %r / memo %s / cells %s' % (sh2.get('hasDel'), val0, s3.get('title'), s3.get('memo'), s3.get('memoCells')))
    page.wait_for_timeout(2100)
    page.click('#month-mood-cal button[data-key="%s"]' % kA)
    page.wait_for_timeout(440)
    page.fill('#modal-root #d-note', '다시 남긴 메모')
    page.click('#modal-root [data-act="diary-save"]')
    page.wait_for_timeout(560)
    s4 = page.evaluate(MEMO_JS)
    if card_ok(s4, cur_lbl, 2, True) and sorted(s4['memoCells']) == sorted([kA, kB]):
        ok('지웠던 날(%s)에 메모만 다시 저장 → 「메모만 2일」·점 2곳 복귀' % kA)
    else:
        bad('메모 재저장 이상: title %r / memo %s / dots %s' % (s4.get('title'), s4.get('memo'), s4.get('dots')))
    page.wait_for_timeout(2100)

    # (4) 메모만 있던 날(kA)에 기분 「좋음」 추가 → 기분 요약 카드로 전환 → 기분 끄기 → 메모 카드 복귀
    page.click('#month-mood-cal button[data-key="%s"]' % kA)
    page.wait_for_timeout(440)
    page.click('#modal-root .mood-btn[data-value="4"]')
    page.wait_for_timeout(440)
    page.click('#modal-root [data-act="modal-close"]')
    page.wait_for_timeout(500)
    s5 = page.evaluate(MEMO_JS)
    a5 = page.evaluate(CELL_JS)
    cA5 = cell_by_key(a5, kA)
    if (not s5['hasMemoCard'] and not s5['hasEmpty'] and s5['total'] == '1일' and s5['statMemo'] == '메모만 1일'
            and s5['hasSpan'] and s5['memo']['inStat'] and s5['memo']['txt'] == '메모만 1일'
            and s5['stack'] and s5['top'] and '좋음' in s5['top'] and s5['dots'] == 1 and s5['memoCells'] == [kB]
            and s5['calAria'] == '%s 기분 달력: 1일 기록 (좋음 1일) · 오늘 %d일' % (cur_lbl, day)
            and cA5 and cA5['filled'] and cA5['aria'] == '%d월 %d일 · 좋음 · 기록 보기' % (int(cur[5:7]), sd['mA'])):
        ok('메모만 있던 날(%s)에 기분 「좋음」 추가 → 기존 기분 요약 카드로 전환(기분 기록 1일 · 「메모만 1일」 칸 안 · 분포·최고 기분) · '
           '점 1곳(%s)·aria 「1일 기록 (좋음 1일)」' % (kA, kB))
    else:
        bad('기분 추가 전환 이상: hasMemoCard %s / total %s / statMemo %s / memo %s / dots %s / aria %r'
            % (s5.get('hasMemoCard'), s5.get('total'), s5.get('statMemo'), s5.get('memo'), s5.get('dots'), s5.get('calAria')))
    page.click('#month-mood-cal button[data-key="%s"]' % kA)
    page.wait_for_timeout(440)
    page.click('#modal-root .mood-btn[data-value="4"]')
    page.wait_for_timeout(440)
    page.click('#modal-root [data-act="modal-close"]')
    page.wait_for_timeout(500)
    s6 = page.evaluate(MEMO_JS)
    if card_ok(s6, cur_lbl, 2, True) and sorted(s6['memoCells']) == sorted([kA, kB]) \
            and s6['calAria'] == '%s 기분 달력: 메모만 2일 · 오늘 %d일' % (cur_lbl, day):
        ok('기분 「좋음」 다시 끄기 → 빈 달 메모 카드 복귀 「메모만 2일」·점 2곳(%s·%s)·aria 복귀' % (kA, kB))
    else:
        bad('기분 끄기 복귀 이상: hasMemoCard %s / title %r / memo %s / dots %s / aria %r'
            % (s6.get('hasMemoCard'), s6.get('title'), s6.get('memo'), s6.get('dots'), s6.get('calAria')))
    page.wait_for_timeout(2100)

    # (5) 남은 메모 모두 삭제 → 기존 빈 카드 복귀 (회귀)
    for k in (kB, kA):
        page.click('#month-mood-cal button[data-key="%s"]' % k)
        page.wait_for_timeout(420)
        page.click('#modal-root [data-act="diary-clear"]')
        page.wait_for_timeout(340)
        page.click('#modal-root [data-act="confirm-ok"]')
        page.wait_for_timeout(560)
        page.wait_for_timeout(1500)
    s7 = page.evaluate(MEMO_JS)
    if (not s7['hasMemoCard'] and s7['hasEmpty'] and s7['emptyTitle'] == EMPTY_CUR_TITLE
            and s7['emptyDesc'] == '오늘 기분이나 메모를 남기면 이번 달 기록이 여기에 보여요.'
            and s7['emptyCta'] == '오늘 기분 남기기' and s7['emptyCtaAct'] == 'diary-open'
            and s7['cal'] and s7['calTotal'] == '0' and s7['dots'] == 0 and not s7['hasSpan']
            and s7['calAria'] == '%s 기분 달력: 기록 없음 · 오늘 %d일' % (cur_lbl, day)
            and s7['hint'] and s7['hint']['txt'] == '날짜를 눌러 그날 기록을 남겨요'):
        ok('메모를 모두 지우면(기분·메모 0일) 1.37.0 빈 카드 복귀 — 「%s」·「오늘 기분 남기기」 · 빈 달 달력(점 0 · 안내·aria 기록 없음) · 메모 문구 없음' % EMPTY_CUR_TITLE)
    else:
        bad('빈 카드 복귀 이상: hasEmpty %s / title %r / desc %r / cta %r / cal %s / aria %r / hint %r'
            % (s7.get('hasEmpty'), s7.get('emptyTitle'), s7.get('emptyDesc'), s7.get('emptyCta'), s7.get('cal'), s7.get('calAria'), (s7.get('hint') or {}).get('txt')))

    if not errs and not [u for u in failed if 'favicon' not in u]:
        ok('이번 달 메모 카드·추가/삭제·기분 전환·빈 카드 복귀 흐름 콘솔·페이지·요청 오류 0')
    else:
        bad('이번 달 흐름 오류: %s %s' % (errs[:2], failed[:2]))
    page.close()

    # (6) 월 이동: 지난달(메모만 1일) → 두 달 전(진짜 빈 달) → 세 달 전(기분 1일) → 「이번 달 보기」
    page = ctx.new_page()
    errs2, failed2 = [], []
    page.on('console', lambda m: errs2.append(m.text) if m.type == 'error' and 'AudioContext' not in m.text else None)
    page.on('pageerror', lambda e: errs2.append(str(e)) if 'AudioContext' not in str(e) else None)
    page.on('requestfailed', lambda r: failed2.append(r.url))
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(SEED_MEMO, {})
    page.wait_for_timeout(600)
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(520)
    p1 = page.evaluate(MEMO_JS)
    t1 = page.evaluate(TAP_PROBE_JS)
    want_aria_p = '%s 기분 달력: 메모만 1일' % pm_lbl
    if (p1['month'] == pm_lbl and p1['heading'] == '월별 기분 요약' and card_ok(p1, pm_lbl, 1, False)
            and p1['memoCells'] == [kPrev] and p1['calAria'] == want_aria_p and not verify_tap(t1, 'prev')
            and p1['prevDis'] is False and p1['nextDis'] is False):
        ok('‹ 지난달(%s · 메모만 1일): 제목 「%s에는 기분 기록 없이 메모만 1일」 · 점 1곳(7일) · aria 「%s」 · 「이번 달 보기」 44px · 달력 일치'
           % (pm_lbl, pm_lbl, want_aria_p))
    else:
        bad('지난달 메모 카드 이상: month %r / title %r / memo %s / cells %s / aria %r / tap %s / prevDis %s'
            % (p1.get('month'), p1.get('title'), p1.get('memo'), p1.get('memoCells'), p1.get('calAria'), verify_tap(t1, 'prev')[:3], p1.get('prevDis')))
    page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
    page.wait_for_timeout(260)
    page.screenshot(path=os.path.join(OUT, 'prev-memo-390.png'))
    # 지난달 메모 날짜를 눌러 그날 기록 열기
    page.click('#month-mood-cal button[data-key="%s"]' % kPrev)
    page.wait_for_timeout(440)
    shp = page.evaluate(SHEET_JS)
    valp = page.input_value('#modal-root #d-note')
    page.click('#modal-root [data-act="modal-close"]')
    page.wait_for_timeout(420)
    p1b = page.evaluate(MEMO_JS)
    if shp['open'] and shp['hasDel'] and valp == '지난달 메모만' and p1b['hasMemoCard'] and p1b['memo']['txt'] == '메모만 1일':
        ok('지난달 메모 날짜(7일)를 누르면 그날 기록 시트가 열리고 메모 「지난달 메모만」이 채워짐 · 닫아도 카드 유지')
    else:
        bad('지난달 메모 날짜 열기 이상: sh %s / val %r / card %s' % (shp.get('open'), valp, p1b.get('memo')))

    # 두 달 전: 진짜 빈 달 (기분·메모 0) → 기존 빈 카드
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(500)
    p2 = page.evaluate(MEMO_JS)
    if (p2['month'] == pm2_lbl and not p2['hasMemoCard'] and p2['hasEmpty'] and p2['emptyTitle'] == pm2_lbl + EMPTY_PAST_SUFFIX
            and p2['emptyDesc'] == '이 달 지난날에 기분이나 메모를 남길 수 있어요.' and p2['emptyCta'] == '이번 달 보기'
            and p2['emptyCtaAct'] == 'mood-month-current' and p2['cal'] and p2['calTotal'] == '0' and p2['dots'] == 0 and not p2['hasSpan']
            and p2['calAria'] == '%s 기분 달력: 기록 없음' % pm2_lbl
            and p2['hint'] and p2['hint']['txt'] == '날짜를 눌러 그날 기록을 남겨요'):
        ok('‹ 두 달 전(%s · 기분·메모 0일): 1.37.0 빈 카드(#month-mood-empty) 「%s에는 기분 기록이 없어요」·「이번 달 보기」 · 빈 달 달력(점 0 · aria 기록 없음) (회귀)'
           % (pm2_lbl, pm2_lbl))
    else:
        bad('두 달 전 빈 달 이상: hasMemoCard %s / hasEmpty %s / title %r / desc %r / cta %r / cal %s / aria %r'
            % (p2.get('hasMemoCard'), p2.get('hasEmpty'), p2.get('emptyTitle'), p2.get('emptyDesc'), p2.get('emptyCta'), p2.get('cal'), p2.get('calAria')))

    # 세 달 전: 기분 1일 → 기존 기분 요약 카드 · 이전 달 비활성
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(500)
    p3 = page.evaluate(MEMO_JS)
    if (p3['month'] == pm3_lbl and not p3['hasMemoCard'] and not p3['hasEmpty'] and p3['total'] == '1일'
            and not p3['hasSpan'] and p3['dots'] == 0 and p3['prevDis'] is True and p3['nextDis'] is False):
        ok('‹ 세 달 전(%s · 기분 1일): 기존 기분 요약 카드(기분 기록 1일·메모 문구 없음) · 가장 이른 달이라 이전 달 비활성' % pm3_lbl)
    else:
        bad('세 달 전 이상: month %r / total %s / span %s / dots %s / prevDis %s' % (p3.get('month'), p3.get('total'), p3.get('hasSpan'), p3.get('dots'), p3.get('prevDis')))

    page.click('#month-mood-mini [data-act="mood-month-current"]')
    page.wait_for_timeout(500)
    p4 = page.evaluate(MEMO_JS)
    if p4['month'] == cur_lbl and card_ok(p4, cur_lbl, 2, True) and p4['prevDis'] is False and p4['nextDis'] is True:
        ok('「이번 달 보기」 복귀 → 이번 달 메모 카드 「메모만 2일」·점 2곳 · 다음 달 비활성')
    else:
        bad('이번 달 복귀 이상: month %r / title %r / memo %s / prevDis %s' % (p4.get('month'), p4.get('title'), p4.get('memo'), p4.get('prevDis')))
    if not errs2 and not [u for u in failed2 if 'favicon' not in u]:
        ok('월 이동(지난달 메모 → 빈 달 → 기분 달 → 이번 달) 콘솔·페이지·요청 오류 0')
    else:
        bad('월 이동 오류: %s %s' % (errs2[:2], failed2[:2]))
    page.close()

    # (7) 기분 기록이 하나도 없는 사용자: 이번 달·지난달 메모만 → ‹로 지난달 이동 가능(earliest=지난달)
    page = ctx.new_page()
    errs3 = []
    page.on('console', lambda m: errs3.append(m.text) if m.type == 'error' and 'AudioContext' not in m.text else None)
    page.on('pageerror', lambda e: errs3.append(str(e)) if 'AudioContext' not in str(e) else None)
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(SEED_MEMO_ONLY, {})
    page.wait_for_timeout(600)
    q0 = page.evaluate(MEMO_JS)
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(500)
    q1 = page.evaluate(MEMO_JS)
    page.click('#month-mood-mini [data-act="mood-month-next"]')
    page.wait_for_timeout(500)
    q2 = page.evaluate(MEMO_JS)
    if (q0['hasMemoCard'] and q0['memo']['txt'] == '메모만 1일' and q0['prevDis'] is False and q0['nextDis'] is True
            and q1['month'] == pm_lbl and card_ok(q1, pm_lbl, 1, False) and q1['prevDis'] is True and q1['nextDis'] is False
            and q2['month'] == cur_lbl and card_ok(q2, cur_lbl, 1, True) and q2['prevDis'] is False):
        ok('기분 기록 0인 사용자(이번 달·지난달 메모만): 이번 달 메모 카드 · ‹로 지난달 메모 카드 이동 가능(earliest=지난달) · '
           '지난달에서 이전 달 비활성 · ›로 이번 달 복귀')
    else:
        bad('기분 0 사용자 이동 이상: q0 %s/%s / q1 %s %s/%s/%s / q2 %s %s'
            % (q0.get('memo') and q0['memo']['txt'], q0.get('prevDis'), q1.get('month'), q1.get('memo') and q1['memo']['txt'], q1.get('prevDis'), q1.get('nextDis'), q2.get('month'), q2.get('memo') and q2['memo']['txt']))
    if not errs3:
        ok('기분 0 사용자 이동 흐름 콘솔·페이지 오류 0')
    else:
        bad('기분 0 사용자 흐름 오류: %s' % errs3[:2])
    page.close()


# ── 4. 다크 모드 대비 ────────────────────────────────────────────────────────
def dark_contrast_checks(ctx):
    print('· 4. 화면 — 다크 모드 대비 (메모 카드 제목 「메모만 2일」·설명·안내·달력 · 지난달 · 글자 크게)')
    page = ctx.new_page()
    errs = []
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'AudioContext' not in m.text else None)
    page.on('pageerror', lambda e: errs.append(str(e)) if 'AudioContext' not in str(e) else None)
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(SEED_MEMO, {})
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

    audit('기록(다크 · 메모 카드)')
    sd0 = page.evaluate(MEMO_JS)
    dmc, ddc, dhc = memo_contrast(sd0), desc_contrast(sd0), hint_c(sd0)
    cc0 = V8.calendar_contrast(page.evaluate(V8.PROBE_JS))
    if (sd0['hasMemoCard'] and dmc is not None and dmc >= 4.5 and ddc is not None and ddc >= 4.5
            and dhc is not None and dhc >= 4.5 and cc0['min'] >= 4.5):
        ok('다크 핵심 대비: 「메모만 2일」 %.2f:1 (%s on %s) · 설명 %.2f:1 · 안내 %.2f:1 · 달력 글자 최소 %.2f'
           % (dmc, sd0['memo']['color'], sd0['memo']['bg'], ddc, dhc, cc0['min']))
    else:
        bad('다크 핵심 대비 부족: memo %s / desc %s / 안내 %s / 달력 %s' % (dmc, ddc, dhc, cc0))
    page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
    page.wait_for_timeout(240)
    page.screenshot(path=os.path.join(OUT, 'dark-memo-390.png'))

    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(480)
    audit('기록(다크 · 지난달 메모 카드)')
    sd1 = page.evaluate(MEMO_JS)
    if sd1['hasMemoCard'] and sd1['memo']['txt'] == '메모만 1일' and memo_contrast(sd1) >= 4.5 and desc_contrast(sd1) >= 4.5:
        ok('다크 지난달: 「메모만 1일」 · 대비 %.2f:1 / 설명 %.2f:1' % (memo_contrast(sd1), desc_contrast(sd1)))
    else:
        bad('다크 지난달 이상: %s / %s' % (sd1.get('memo'), sd1.get('month')))
    page.click('#month-mood-mini [data-act="mood-month-current"]')
    page.wait_for_timeout(440)

    page.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
    page.wait_for_timeout(460)
    audit('기록(다크 · 글자 크게 · 메모 카드)')
    sd2 = page.evaluate(MEMO_JS)
    if (sd2['hasMemoCard'] and abs(sd2['memo']['fs'] - 14.0625) < 0.01 and abs(sd2['hint']['fs'] - 11.8125) < 0.01
            and memo_contrast(sd2) >= 4.5 and hint_c(sd2) >= 4.5):
        ok('다크 글자 크게: 「메모만 2일」 %.4gpx · 안내 %.4gpx · 대비 %.2f / %.2f'
           % (sd2['memo']['fs'], sd2['hint']['fs'], memo_contrast(sd2), hint_c(sd2)))
    else:
        bad('다크 글자 크게 이상: %s / %s' % (sd2.get('memo'), sd2.get('hint')))
    page.evaluate("() => ND.Storage.setFontPref('normal')")

    if not errs:
        ok('다크 대비 점검 중 콘솔·페이지 오류 0')
    else:
        bad('다크 대비 점검 오류: %s' % errs[:3])
    page.close()


# ── 5. 레이아웃 (390·320 · 글자 크게·일반) ──────────────────────────────────
def layout_checks(browser):
    print('· 5. 레이아웃 — 390×844 · 320×568 (글자 크게·일반 · 빈 달 메모 카드)')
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
        page.evaluate(SEED_MEMO, {})
        page.wait_for_timeout(600)
        sd = page.evaluate('() => window.__seed')
        cur = sd['cur']
        cur_lbl = cur[:4] + '년 ' + str(int(cur[5:7])) + '월'
        pm = sd['pm']
        pm_lbl = pm[:4] + '년 ' + str(int(pm[5:7])) + '월'
        pm2 = sd['pm2']
        pm2_lbl = pm2[:4] + '년 ' + str(int(pm2[5:7])) + '월'

        for large in (False, True):
            tag = '글자 크게' if large else '일반'
            page.evaluate("(lg) => { ND.Storage.setFontPref(lg ? 'large' : 'normal'); const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }", large)
            page.wait_for_timeout(480)
            page.wait_for_timeout(260)
            clip = page.evaluate(VT.CLIP_CHECK)
            line = page.evaluate(VT.LINE_ANALYZE, '#screen')
            s = page.evaluate(MEMO_JS)
            fails = []
            if clip['sw'] > clip['cw']:
                fails.append('scrollW %s>%s' % (clip['sw'], clip['cw']))
            if clip['over']:
                fails.append('over:%s' % clip['over'][:3])
            if line['orphans']:
                fails.append('orph:%s' % [(o['cls'][:20], o['last']) for o in line['orphans'][:3]])
            if line['mids']:
                fails.append('mid:%s' % [(m['cls'][:20], m['text'][:14]) for m in line['mids'][:2]])
            want_fs = 14.0625 if large else 12.5
            if not card_ok(s, cur_lbl, 2, True, want_fs):
                fails.append('카드 모양: title %r / memo %s / cta %s' % (s.get('title'), s.get('memo'), s.get('cta')))
            if abs(s['hint']['fs'] - (11.8125 if large else 10.5)) > 0.01:
                fails.append('안내 글자 %s' % s['hint']['fs'])
            want_lines = 2 if (w == 320 and large) else 1
            hl = hint_lines_ok(s, want_lines)
            if not hl[0]:
                fails.append('안내 줄: %s' % hl[1])
            if s['memo']['ws'] != 'nowrap' or len(s['memo']['lines']) != 1:
                fails.append('「메모만 2일」 줄: %s' % s['memo']['lines'])
            if not s['descInside']:
                fails.append('설명 카드 밖')
            if not fails:
                ok('%d %s: 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 제목/「메모만 2일」 %.4gpx 한 줄 · 안내 %.4gpx %d줄 [%s]'
                   % (w, tag, s['memo']['fs'], s['hint']['fs'], len(s['hint']['lines']), hl[1]))
            else:
                bad('%d %s 레이아웃 실패: %s' % (w, tag, fails[:5]))
            page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
            page.wait_for_timeout(220)
            page.screenshot(path=os.path.join(OUT, 'memo-%d-%s.png' % (w, 'large' if large else 'normal')))

        # 글자 크게로 지난달(메모) · 두 달 전(빈 달) 확인
        page.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        page.wait_for_timeout(420)
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(460)
        sp = page.evaluate(MEMO_JS)
        hl = hint_lines_ok(sp, 2 if w == 320 else 1)
        lp = page.evaluate(VT.CLIP_CHECK)
        linep = page.evaluate(VT.LINE_ANALYZE, '#screen')
        if card_ok(sp, pm_lbl, 1, False, 14.0625) and hl[0] and lp['sw'] <= lp['cw'] and not linep['orphans'] and not linep['mids']:
            ok('%d 글자 크게 지난달(메모만 1일): 넘침 0 · 고아 줄 0 · 안내 %d줄 [%s]' % (w, len(sp['hint']['lines']), hl[1]))
        else:
            bad('%d 글자 크게 지난달 이상: %s / %s / %s / %s'
                % (w, sp.get('title'), hl[1], lp, [(o['cls'], o['last']) for o in linep['orphans'][:2]]))
        page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        page.wait_for_timeout(220)
        page.screenshot(path=os.path.join(OUT, 'prev-memo-%d-large.png' % w))
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(460)
        ep = page.evaluate(MEMO_JS)
        le = page.evaluate(VT.LINE_ANALYZE, '#screen')
        lc = page.evaluate(VT.CLIP_CHECK)
        if ep['hasEmpty'] and ep['emptyTitle'] == pm2_lbl + EMPTY_PAST_SUFFIX and ep['cal'] and not le['orphans'] and not le['mids'] and lc['sw'] <= lc['cw']:
            ok('%d 글자 크게 두 달 전(빈 달): 1.37.0 빈 카드 + 빈 달 달력 유지 · 넘침 0 · 고아 줄 0' % w)
        else:
            bad('%d 글자 크게 빈 달 이상: %s / %s / %s' % (w, ep.get('emptyTitle'), [(o['cls'], o['last']) for o in le['orphans'][:2]], lc))
        page.evaluate("() => ND.Storage.setFontPref('normal')")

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
    page.evaluate(SEED_MEMO, {})
    page.wait_for_timeout(600)
    sd = page.evaluate('() => window.__seed')
    cur = sd['cur']
    cur_lbl = cur[:4] + '년 ' + str(int(cur[5:7])) + '월'
    kAdd = sd['kAdd']
    s0 = page.evaluate(MEMO_JS)
    page.click('#month-mood-cal button[data-key="%s"]' % kAdd)
    page.wait_for_timeout(420)
    page.fill('#modal-root #d-note', 'dist 메모만 남김')
    page.click('#modal-root [data-act="diary-save"]')
    page.wait_for_timeout(560)
    s1 = page.evaluate(MEMO_JS)
    page.click('#month-mood-cal button[data-key="%s"]' % kAdd)
    page.wait_for_timeout(420)
    page.click('#modal-root [data-act="diary-clear"]')
    page.wait_for_timeout(340)
    page.click('#modal-root [data-act="confirm-ok"]')
    page.wait_for_timeout(560)
    s2 = page.evaluate(MEMO_JS)
    if (s0['ver'] == '1.37.0' and card_ok(s0, cur_lbl, 2, True) and s1['hasMemoCard'] and s1['memo']['txt'] == '메모만 3일'
            and s2['hasMemoCard'] and s2['memo']['txt'] == '메모만 2일' and s2['dots'] == 2
            and not errs and not [u for u in failed if 'favicon' not in u]):
        ok('dist 단일 파일: 버전 1.37.0 · 빈 달 메모 카드 「메모만 2일」·점 2곳 · 빈 날 메모 저장 → 「메모만 3일」 → 삭제 → 「메모만 2일」 · 오류 0')
    else:
        bad('dist 단일 파일 이상: ver %s / s0 %s / s1 %s / s2 %s / err %s %s'
            % (s0.get('ver'), s0.get('memo'), s1.get('memo'), s2.get('memo'), errs[:2], failed[:2]))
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
    print('1.37.0 빈 달 메모 카드·이동 범위 검증 통과 (%d개)' % len(checks))
