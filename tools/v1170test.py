#!/usr/bin/env python3
"""NOAH Daily 1.18.0 신규 검증: 집중 타이머 기록·주간 통계.

확인 항목
  · 정적: 버전 1.18.0 · sw 캐시 noah-daily-v1.18.0-1 · data(FOCUS_LOG_LIMIT 500 · createState focusLog) ·
    logic(addFocusLog·focusLogToday·focusLogWeek·focusLogTotals·focusLogRecent·resetRecords) ·
    storage(focusLog 정리·요약·내보내기) · app(focusComplete 기록·토스트 · focus-link__today · focusLogHtml ·
    fl-* · focus__today · 초기화 안내) · css(1.18.0 블록) · docs/v1.17.0.md·docs/v1.17.0-references.md·README ·
    dist 1.18.0/data URI 93/용량
  · 로직: addFocusLog 모양·id·오늘 합계·XP/별/원장/업적 변화 0 · 휴식(kind break)·0분·음수·NaN 미기록 ·
    1440분 상한 · 날짜/at 기본값 · 500개 상한(오래된 것부터 정리) · focusLogToday · focusLogWeek(월 시작 ·
    주 경계: 지난주 일요일·다음 주 월요일 제외 · weekStart 0이면 일~토로 이동 · 7칸 · bestDay) · focusLogTotals ·
    focusLogRecent(최신순 · 기본/지정 개수) · Storage.validate(잘못된 항목·날짜·음수·0·문자·break·비배열 → 정리,
    경고 0 · 중복 id 재발급 · 1440 상한 · 500개 상한) · 구세이브(필드 없음) → [] 경고 0 · JSON 왕복 ·
    초기화 범위(기록만 → 비움 · 성장만 → 유지 · 전체 → 빈 배열)
  · 화면(390×844 · 320×568): 기록 없으면 홈 카드 기존 그대로(오늘 줄 없음) · 빈 상태(문구·버튼 44px·누르면 집중 시트) ·
    시드 기록: 홈 「오늘 2회 · 50분」 · 통계 「집중 기록」(이번 주/오늘/누적 요약 · 7칸 막대 · 오늘 강조 ·
    최근 10개 목록: 날짜·할 일 이름·분 · 할 일 없이 집중) · 주 시작 요일 설정(월~일/일~토 · 라벨 순서) ·
    막대 높이 비율 · 타이머 완료: 기록 append · 토스트(기존 축하 + 기록 줄) · 시트 오늘 합계 · 홈 오늘 줄 ·
    두 번째 완료(보너스 없음·이미 받았어요·오늘 2회·50분) · 휴식 미기록 · 중간 초기화 미기록 ·
    선택 해제(할 일 없이 집중) · 새로고침 뒤 유지 · 500개/긴 제목 경계값 · 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 ·
    콘솔·페이지·요청 오류 0
  · dist 단일 파일(assets 없이): 1.18.0 실행 · 집중 완료 → 기록 · 홈 오늘 줄 · 통계 집중 기록 · 오류 0
"""
import functools
import http.server
import os
import re
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v1170test')
os.makedirs(OUT, exist_ok=True)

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


# ── 시드 ────────────────────────────────────────────────────────────────────
SEED_EMPTY = r"""() => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  const L = ND.Logic, T = L.todayKey();
  L.saveTask(st, {title: '보고서 초안 쓰기', date: T, time: '10:00', priority: 'important', category: 'work'});
  L.saveTask(st, {title: '책상 정리하기', date: T, time: '14:00', priority: 'normal', category: 'home'});
  ND.Storage.save(st); ND.App.setState(st);
  const h = document.querySelector('.nav-item[data-tab="home"]'); if (h) h.click();
}"""

SEED_LOGS = r"""() => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  const L = ND.Logic, T = L.todayKey();
  L.saveTask(st, {title: '보고서 초안 쓰기', date: T, time: '10:00', priority: 'important', category: 'work'});
  L.saveTask(st, {title: '책상 정리하기', date: T, time: '14:00', priority: 'normal', category: 'home'});
  const ws = L.startOfWeek(T, 1);
  const prevSun = L.addDays(ws, -1);
  const tId = st.tasks[0].id, tId2 = st.tasks[1].id;
  L.addFocusLog(st, {date: T, at: T + 'T01:10:00.000Z', taskId: tId, taskTitle: '보고서 초안 쓰기', minutes: 25, kind: 'focus'});
  L.addFocusLog(st, {date: T, at: T + 'T02:10:00.000Z', taskId: null, taskTitle: '', minutes: 25, kind: 'focus'});
  L.addFocusLog(st, {date: prevSun, at: prevSun + 'T09:00:00.000Z', taskId: tId2, taskTitle: '책상 정리하기', minutes: 15, kind: 'focus'});
  for (let i = 1; i <= 8; i++) {
    const d = L.addDays(prevSun, -i);
    L.addFocusLog(st, {date: d, at: d + 'T08:00:00.000Z', taskId: null, taskTitle: '', minutes: 25, kind: 'focus'});
  }
  ND.Storage.save(st); ND.App.setState(st);
  window.__seed = {T: T, ws: ws, prevSun: prevSun, tId: tId, tId2: tId2};
  const h = document.querySelector('.nav-item[data-tab="home"]'); if (h) h.click();
}"""

CLIP_CHECK = r"""() => {
  const vw = window.innerWidth;
  const res = {sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, over: []};
  function scrollableAncestor(el) {
    let p = el.parentElement;
    while (p) {
      const cs = getComputedStyle(p);
      if ((cs.overflowX === 'auto' || cs.overflowX === 'scroll') && p.getBoundingClientRect().width <= vw + 1) return p;
      if (p === document.body) break;
      p = p.parentElement;
    }
    return null;
  }
  document.querySelectorAll('#screen *, .modal *').forEach(el => {
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) return;
    const cs = getComputedStyle(el);
    if (cs.position === 'fixed' || cs.visibility === 'hidden' || cs.display === 'none') return;
    const interactive = ['BUTTON', 'A', 'INPUT', 'TEXTAREA', 'SELECT', 'LABEL'].indexOf(el.tagName) >= 0 ||
      el.getAttribute('role') === 'button' || el.getAttribute('role') === 'checkbox';
    if (r.right > vw + 1 && interactive && !scrollableAncestor(el)) {
      res.over.push(el.tagName + '.' + String(el.className).slice(0, 24));
    }
  });
  return res;
}"""

LINE_ANALYZE = r"""(rootSel) => {
  const root = document.querySelector(rootSel);
  if (!root) return {orphans: [], mids: [], blocks: 0};
  const orphans = [], mids = [];
  let blocks = 0;
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = walker.nextNode())) {
    const txt = n.textContent || '';
    if (txt.trim().length < 2) continue;
    const el = n.parentElement;
    if (!el) continue;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || cs.opacity === '0') continue;
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) continue;
    if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') continue;
    if (cs.whiteSpace === 'nowrap' || cs.textOverflow === 'ellipsis') continue;
    if (cs.overflow === 'hidden' && el.scrollHeight <= el.clientHeight + 1) continue;
    const lines = [];
    for (let i = 0; i < txt.length; i++) {
      const range = document.createRange();
      range.setStart(n, i); range.setEnd(n, i + 1);
      const rects = range.getClientRects();
      if (!rects.length) continue;
      const top = Math.round(rects[0].top + rects[0].height / 2);
      const left = rects[0].left, right = rects[0].right;
      if (!lines.length || Math.abs(lines[lines.length - 1].top - top) > 4) {
        lines.push({top: top, left: left, right: right, chars: txt[i]});
      } else {
        const ln = lines[lines.length - 1];
        ln.left = Math.min(ln.left, left); ln.right = Math.max(ln.right, right); ln.chars += txt[i];
      }
    }
    if (lines.length < 2) continue;
    blocks++;
    const isHangul = ch => ch && ch >= '가' && ch <= '힣';
    for (let i = 0; i < lines.length - 1; i++) {
      const rawCur = lines[i].chars, cur = rawCur.replace(/\s+$/, ''), nxt = lines[i + 1].chars.replace(/^\s+/, '');
      if (/\s$/.test(rawCur)) continue;
      if (isHangul(cur[cur.length - 1]) && isHangul(nxt[0])) {
        mids.push({cls: String(el.className).slice(0, 40), text: txt.trim().slice(0, 50), end: cur.slice(-8), next: nxt.slice(0, 8)});
        break;
      }
    }
    const last = lines[lines.length - 1], w = lines.map(l => l.right - l.left);
    const maxW = Math.max(...w), lastW = w[w.length - 1];
    const lastChars = last.chars.trim();
    if ((lastChars.length <= 2 || lastW < maxW * 0.22) && maxW > 60) {
      orphans.push({cls: String(el.className).slice(0, 40), text: txt.trim().slice(0, 50), last: lastChars.slice(0, 10)});
    }
  }
  return {orphans: orphans, mids: mids, blocks: blocks};
}"""


# ── 1. 정적 검증 ───────────────────────────────────────────────────────────
def static_checks():
    print('· 1. 정적 (버전·코드·문서·dist)')
    data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    logic = open(os.path.join(ROOT, 'js', 'logic.js'), encoding='utf-8').read()
    storage = open(os.path.join(ROOT, 'js', 'storage.js'), encoding='utf-8').read()
    app = open(os.path.join(ROOT, 'js', 'app.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'css', 'style.css'), encoding='utf-8').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    dist_path = os.path.join(ROOT, 'dist', 'noah-daily.html')
    dist = open(dist_path, encoding='utf-8').read()

    if "version: '1.18.0'" in data:
        ok('앱 버전 1.18.0')
    else:
        bad('data.js 버전이 1.18.0이 아님')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.18.0-1':
        ok('서비스워커 캐시 noah-daily-v1.18.0-1')
    else:
        bad('서비스워커 캐시 이상: %s' % (m.group(1) if m else '없음'))
    if './js/app.js' in sw and './js/logic.js' in sw and './js/storage.js' in sw and './css/style.css' in sw:
        ok('sw.js SHELL 유지 (app·logic·storage·style 포함)')
    else:
        bad('sw.js SHELL 누락')

    need_data = ['ND.FOCUS_LOG_LIMIT = 500', 'ND.FOCUS_LOG_MINUTES_MAX = 1440', 'focusLog: []']
    miss = [n for n in need_data if n not in data]
    if not miss:
        ok('data.js: 집중 기록 상수(FOCUS_LOG_LIMIT 500 · MINUTES_MAX 1440) · createState focusLog []')
    else:
        bad('data.js 누락: %s' % ', '.join(miss))

    need_logic = ['addFocusLog: function', 'focusLogToday: function', 'focusLogWeek: function',
                  'focusLogTotals: function', 'focusLogRecent: function',
                  "if (opts.kind && opts.kind !== 'focus') return null;",
                  'ND.FOCUS_LOG_LIMIT || 500', 'startOfWeek(refKey || todayKey()', 'state.focusLog = [];']
    miss = [n for n in need_logic if n not in logic]
    if not miss:
        ok('logic.js: addFocusLog·focusLogToday·Week·Totals·Recent · 휴식 가드 · 500 상한 · 주 시작 요일 · resetRecords focusLog 비움')
    else:
        bad('logic.js 누락: %s' % ', '.join(miss))

    need_storage = ['Array.isArray(raw.focusLog)', 'focusIds', 'focusOut', "it.kind !== 'focus'", 'fmins <= 0',
                    'ND.FOCUS_LOG_LIMIT || 500', 'focusLog: state.focusLog.length',
                    'focusLog: (state.focusLog || []).length']
    miss = [n for n in need_storage if n not in storage]
    if not miss:
        ok('storage.js: focusLog 정리(잘못된 항목·날짜·음수·break 제외 · 500 상한) · summary/export 개수')
    else:
        bad('storage.js 누락: %s' % ', '.join(miss))

    need_app = ['L.addFocusLog(state, {', "집중 ' + logRes.entry.minutes + '분을 기록했어요 · 오늘 ' + logRes.todayCount + '회'",
                " · 오늘 ' + logRes.todayCount + '회 · ' + logRes.todayMinutes + '분'",
                'focus-link__today', 'focus__today', 'function focusLogHtml', 'function focusLogItemHtml',
                'function focusLogDateLabel', 'id="focus-log"', 'fl-sum__value', 'fl-chart', 'fl-col__fill',
                'fl-item__min', 'html += focusLogHtml();', '집중 기록을 지우고', '할 일 없이 집중',
                '이번 주 최고 ', '끝까지 마친 집중만 기록해요']
    miss = [n for n in need_app if n not in app]
    if not miss:
        ok('app.js: focusComplete 기록·토스트 · focus-link__today · focusLogHtml(요약·7칸 막대·최근 10개) · focus__today · 초기화 안내')
    else:
        bad('app.js 누락: %s' % ', '.join(miss))

    need_css = ['1.17.0: 집중 기록', '.focus-link__today', '.focus__today', '.focus-log', '.fl-sum__value',
                '.fl-chart', '.fl-col__fill', '.fl-note', '.fl-item__min', '.fl-item__task.is-free']
    miss = [n for n in need_css if n not in css]
    if not miss and css.count('@media (max-width: 360px)') >= 2:
        ok('style.css: 1.18.0 블록(오늘 줄·시트 오늘 합계·집중 기록 카드·7칸 막대·최근 목록·360 이하 보정)')
    else:
        bad('style.css 누락: %s' % ', '.join(miss))
    if 'word-break: keep-all;' in css[css.find('1.17.0: 집중 기록'):]:
        ok('style.css: 1.18.0 새 텍스트 줄바꿈 보정(keep-all · overflow-wrap)')
    else:
        bad('style.css 1.18.0 줄바꿈 보정 누락')

    for fn, min_kb, label in (('v1.17.0.md', 5.0, 'docs/v1.17.0.md'), ('v1.17.0-references.md', 1.0, 'docs/v1.17.0-references.md')):
        p = os.path.join(ROOT, 'docs', fn)
        if os.path.exists(p) and os.path.getsize(p) >= min_kb * 1024:
            ok('%s 문서 존재 (%.1fKB)' % (label, os.path.getsize(p) / 1024))
        else:
            bad('%s 없음/너무 짧음' % label)
    if ('1.18.0' in readme and 'docs/v1.17.0.md' in readme and 'v1.17.0-references.md' in readme
            and '집중 기록' in readme and '집중 타이머' in readme):
        ok('README.md: 1.18.0·집중 타이머 기록·통계·docs 링크(변경 설명·레퍼런스) 반영')
    else:
        bad('README.md 1.18.0 반영 부족')
    if ("version: '1.18.0'" in dist and 'addFocusLog' in dist and 'focusLogHtml' in dist
            and 'focus-link__today' in dist and 'fl-col__fill' in dist and 'focus__today' in dist):
        ok('dist 단일 파일 1.17.0: 집중 기록·주간 통계·오늘 줄 코드·스타일 포함')
    else:
        bad('dist 에 1.18.0 기능이 없음')
    dkb = os.path.getsize(dist_path) / 1024
    duri = len(re.findall(r'data:image/(?:webp|png|jpeg);base64,', dist))
    if duri == 93 and 2650 < dkb < 2800:
        ok('dist: %.1fKB (1.16.0 2,664.1KB 대비 %+.1fKB) · data URI %d개(그림 자산 그대로) · 2,800KB 미만' % (dkb, dkb - 2664.1, duri))
    else:
        bad('dist 용량/데이터URI 이상: %.1fKB · %d개' % (dkb, duri))


# ── 2. 로직 검증 ────────────────────────────────────────────────────────────
LOGIC_JS = r"""() => {
  const out = {};
  const L = ND.Logic, S = ND.Storage;
  function base() { const s = ND.createState(); s.onboarded = true; return s; }
  const T = L.todayKey();
  const prev = L.addDays(T, -1);
  const ws = L.startOfWeek(T, 1);
  const prevSun = L.addDays(ws, -1);
  const D_A = ws, D_B = L.addDays(ws, 2), D_C = L.addDays(ws, 5), nextMon = L.addDays(ws, 7);

  /* 0) 기본 모양 */
  const b0 = base();
  out.shape = {has: Array.isArray(b0.focusLog), empty: b0.focusLog.length, limit: ND.FOCUS_LOG_LIMIT, cap: ND.FOCUS_LOG_MINUTES_MAX};

  /* 1) addFocusLog — 모양·오늘 합계·보상 불변 */
  const s1 = base();
  const b1 = {xp: s1.progress.xp, pt: s1.progress.points, lt: s1.progress.lifetimePoints,
    led: Object.keys(s1.ledger).length, ach: Object.keys(s1.achievements).length};
  const a1 = L.addFocusLog(s1, {date: T, at: T + 'T01:00:00.000Z', taskId: 't_1', taskTitle: '  보고서   초안  ', minutes: 25, kind: 'focus'});
  const a2 = L.addFocusLog(s1, {date: T, at: T + 'T02:00:00.000Z', taskId: null, taskTitle: '', minutes: 15});
  const a1b = {xp: s1.progress.xp, pt: s1.progress.points, lt: s1.progress.lifetimePoints,
    led: Object.keys(s1.ledger).length, ach: Object.keys(s1.achievements).length};
  out.add = {
    ok: !!(a1 && a1.ok && a2 && a2.ok), len: s1.focusLog.length, e1: a1.entry, e2: a2.entry,
    idOk: /^fl_/.test(a1.entry.id) && a1.entry.id !== a2.entry.id,
    titleTrim: a1.entry.taskTitle, taskIdNull: a2.entry.taskId, kind: a1.entry.kind,
    dateOk: a1.entry.date === T, atIso: a1.entry.at === T + 'T01:00:00.000Z',
    today1: [a1.todayCount, a1.todayMinutes], today2: [a2.todayCount, a2.todayMinutes],
    noReward: JSON.stringify(b1) === JSON.stringify(a1b), before: b1, after: a1b,
    shapeOk: Object.keys(a1.entry).sort().join(',') === 'at,date,id,kind,minutes,taskId,taskTitle'
  };
  const edgeS = base();
  const brk = L.addFocusLog(edgeS, {date: T, minutes: 5, kind: 'break'});
  const zero = L.addFocusLog(edgeS, {date: T, minutes: 0});
  const neg = L.addFocusLog(edgeS, {date: T, minutes: -25});
  const nan = L.addFocusLog(edgeS, {date: T, minutes: 'abc'});
  const big = L.addFocusLog(edgeS, {date: T, minutes: 99999});
  const blank = L.addFocusLog(edgeS, {date: 'bad-date', at: 'nope', minutes: 25.9, taskTitle: 'x'.repeat(200)});
  out.edge = {
    brk: brk, zero: zero, neg: neg, nan: nan, bigMin: big.entry.minutes, bigCap: ND.FOCUS_LOG_MINUTES_MAX,
    len: edgeS.focusLog.length, blankDate: blank.entry.date === T, blankAtValid: !isNaN(Date.parse(blank.entry.at)),
    blankMin: blank.entry.minutes, blankTitleLen: blank.entry.taskTitle.length
  };

  /* 2) 500개 상한 — 오래된 것부터 정리 */
  const s2 = base();
  let lastRes = null;
  for (let i = 0; i < 505; i++) lastRes = L.addFocusLog(s2, {date: T, minutes: 25, taskTitle: '기록 ' + i});
  out.limit = {len: s2.focusLog.length, first: s2.focusLog[0].taskTitle, last: s2.focusLog[s2.focusLog.length - 1].taskTitle,
    trimmed: lastRes.trimmed, totalRes: lastRes.total, uniq: new Set(s2.focusLog.map(x => x.id)).size === 500,
    allMin: s2.focusLog.every(x => x.minutes === 25), todayCount: L.focusLogToday(s2).count,
    todayMinutes: L.focusLogToday(s2).minutes};

  /* 3) focusLogToday */
  const s3 = base();
  L.addFocusLog(s3, {date: prev, at: prev + 'T10:00:00.000Z', minutes: 25, taskTitle: '어제'});
  L.addFocusLog(s3, {date: T, at: T + 'T01:00:00.000Z', minutes: 25, taskTitle: '오늘 첫'});
  L.addFocusLog(s3, {date: T, at: T + 'T02:00:00.000Z', minutes: 15, taskTitle: '오늘 둘'});
  const t3 = L.focusLogToday(s3);
  const tE = L.focusLogToday(base());
  out.today = {count: t3.count, minutes: t3.minutes, key: t3.key === T, empty: [tE.count, tE.minutes]};

  /* 4) 주 경계 — 월 시작(기본) vs 일 시작 */
  const s4 = base();
  L.addFocusLog(s4, {date: D_A, at: D_A + 'T01:00:00.000Z', minutes: 25, taskTitle: '월 25'});
  L.addFocusLog(s4, {date: D_A, at: D_A + 'T02:00:00.000Z', minutes: 15, taskTitle: '월 15'});
  L.addFocusLog(s4, {date: D_B, at: D_B + 'T03:00:00.000Z', minutes: 30, taskTitle: '수 30'});
  L.addFocusLog(s4, {date: prevSun, at: prevSun + 'T09:00:00.000Z', minutes: 25, taskTitle: '지난주 일'});
  L.addFocusLog(s4, {date: nextMon, at: nextMon + 'T09:00:00.000Z', minutes: 40, taskTitle: '다음주 월'});
  const wMon = L.focusLogWeek(s4);
  const s4s = JSON.parse(JSON.stringify(s4)); s4s.settings.weekStart = 0;
  const wSun = L.focusLogWeek(s4s);
  out.week = {
    len: wMon.days.length, startOk: wMon.start === ws, endOk: wMon.end === L.addDays(ws, 6),
    totalCount: wMon.totalCount, totalMinutes: wMon.totalMinutes, maxMinutes: wMon.maxMinutes,
    day0: [wMon.days[0].weekday, wMon.days[0].key === D_A, wMon.days[0].minutes, wMon.days[0].count],
    day2: [wMon.days[2].weekday, wMon.days[2].key === D_B, wMon.days[2].minutes, wMon.days[2].count],
    day5Min: wMon.days[5].minutes, day6KeyOk: wMon.days[6].key === L.addDays(ws, 6),
    best: [wMon.bestDay.key === D_A, wMon.bestDay.weekday, wMon.bestDay.minutes],
    todayInWeek: (function () { const td = wMon.days.find(d => d.isToday); return td ? td.key === T : null; })(),
    todayField: wMon.today.key === T,
    labels: wMon.days.map(d => d.weekday).join(','),
    sunLen: wSun.days.length, sunStartOk: wSun.start === prevSun, sunEndOk: wSun.end === D_C,
    sunDay0: [wSun.days[0].weekday, wSun.days[0].minutes, wSun.days[0].count],
    sunDay6KeyOk: wSun.days[6].key === D_C,
    sunTotal: [wSun.totalCount, wSun.totalMinutes], sunLabels: wSun.days.map(d => d.weekday).join(','),
    nextExcludedMon: wMon.days.every(d => d.key !== nextMon), nextExcludedSun: wSun.days.every(d => d.key !== nextMon),
    prevSunExcludedMon: wMon.days.every(d => d.key !== prevSun)
  };

  /* 5) 누적 + 최근(정렬·개수) */
  const s5 = base();
  const order = [5, 0, 11, 3, 9, 1, 7, 2, 10, 4, 8, 6];
  order.forEach(function (i) {
    L.addFocusLog(s5, {date: T, at: new Date(Date.UTC(2026, 0, 1 + i, 12, 0, 0)).toISOString(), minutes: 15, taskTitle: 'r' + i});
  });
  const rec10 = L.focusLogRecent(s5, 10);
  const rec3 = L.focusLogRecent(s5, 3);
  const recDef = L.focusLogRecent(s5);
  const tot5 = L.focusLogTotals(s5);
  out.recent = {n10: rec10.length, n3: rec3.length, nDef: recDef.length,
    titles10: rec10.map(x => x.taskTitle).join(','), first3: rec3.map(x => x.taskTitle).join(','),
    sortedDesc: rec10.every((x, i) => i === 0 || rec10[i - 1].at >= x.at), tot: [tot5.count, tot5.minutes]};

  /* 6) Storage.validate — 잘못된 항목 정리(경고 0) */
  const raw = JSON.parse(JSON.stringify(base()));
  raw.app = ND.APP.name; raw.schemaVersion = 2;
  raw.focusLog = [
    {id: 'fl_a', date: T, at: T + 'T05:00:00.000Z', taskId: 't_x', taskTitle: '  할  일  ', minutes: 25, kind: 'focus'},
    {id: 'fl_a', date: T, at: '', taskId: '', taskTitle: '', minutes: 15},
    {id: 'fl_bad_date', date: 'not-a-date', minutes: 25},
    {id: 'fl_neg', date: T, minutes: -5},
    {id: 'fl_zero', date: T, minutes: 0},
    {id: 'fl_str', date: T, minutes: 'abc'},
    {id: 'fl_break', date: T, minutes: 5, kind: 'break'},
    null, 'x', 42,
    {date: T, minutes: 25.9, taskTitle: '제목'},
    {id: 'fl_big', date: T, minutes: 99999}
  ];
  const val = S.validate(raw);
  out.validate = {ok: val.ok, n: val.state.focusLog.length, warns: val.warnings.length,
    titles: val.state.focusLog.map(x => x.taskTitle), mins: val.state.focusLog.map(x => x.minutes),
    kinds: val.state.focusLog.every(x => x.kind === 'focus'),
    idsUnique: new Set(val.state.focusLog.map(x => x.id)).size === val.state.focusLog.length,
    idPrefix: val.state.focusLog.every(x => /^fl_/.test(x.id)),
    atOk: val.state.focusLog.every(x => !isNaN(Date.parse(x.at))),
    taskIdEmpty: val.state.focusLog[1].taskId, summaryN: val.summary.focusLog};

  const rawStr = JSON.parse(JSON.stringify(base())); rawStr.app = ND.APP.name; rawStr.focusLog = 'nope';
  const vStr = S.validate(rawStr);
  const rawObj = JSON.parse(JSON.stringify(base())); rawObj.app = ND.APP.name; rawObj.focusLog = {a: 1};
  const vObj = S.validate(rawObj);
  const rawMany = JSON.parse(JSON.stringify(base())); rawMany.app = ND.APP.name;
  rawMany.focusLog = [];
  for (let i = 0; i < 510; i++) rawMany.focusLog.push({id: 'fl_m' + i, date: T, minutes: 25, taskTitle: 'x' + i});
  const vMany = S.validate(rawMany);
  out.validate2 = {strN: vStr.state.focusLog.length, strW: vStr.warnings.length, strOk: vStr.ok,
    objN: vObj.state.focusLog.length, objW: vObj.warnings.length,
    manyN: vMany.state.focusLog.length, manyFirst: vMany.state.focusLog[0].taskTitle,
    manyLast: vMany.state.focusLog[499].taskTitle};

  /* 7) 구세이브 마이그레이션 + JSON 왕복 */
  const oldRaw = JSON.parse(JSON.stringify(base())); oldRaw.app = ND.APP.name; delete oldRaw.focusLog;
  const vOld = S.validate(oldRaw);
  const sb = base();
  L.saveTask(sb, {title: '백업 할 일', date: T, priority: 'normal', category: 'etc'});
  const taskIdB = sb.tasks[0].id;
  L.addFocusLog(sb, {date: T, at: T + 'T01:00:00.000Z', taskId: taskIdB, taskTitle: '백업 할 일', minutes: 25});
  L.addFocusLog(sb, {date: prev, at: prev + 'T02:00:00.000Z', taskId: null, taskTitle: '', minutes: 15});
  const exp = S.exportJSON(sb);
  const payload = JSON.parse(exp.text);
  const parsed = S.parseBackup(exp.text);
  out.backup = {oldOk: vOld.ok, oldN: vOld.state.focusLog.length, oldWarns: vOld.warnings.length,
    payloadN: payload.data.focusLog.length, summaryN: payload.summary.focusLog,
    parseOk: parsed.ok, parsedN: parsed.state.focusLog.length, warns: parsed.warnings.length,
    same: JSON.stringify(parsed.state.focusLog) === JSON.stringify(sb.focusLog),
    firstId: parsed.state.focusLog[0].id === sb.focusLog[0].id};

  /* 8) 초기화 범위 */
  const s8 = base();
  L.saveTask(s8, {title: '리셋 할 일', date: T, priority: 'normal', category: 'etc'});
  L.addFocusLog(s8, {date: T, minutes: 25, taskTitle: '리셋 전'});
  s8.progress.xp = 100; s8.progress.points = 50; s8.bestLevel = 1;
  s8.ledger['focus:' + T] = {xp: 5, points: 0, kind: 'focus', reason: '첫 집중 완료 보너스', date: T, at: T + 'T01:00:00.000Z'};
  s8.achievements['first_task'] = {at: T + 'T00:00:00.000Z', seen: true};
  L.resetProgress(s8);
  const afterProgress = {log: s8.focusLog.length, xp: s8.progress.xp, ach: Object.keys(s8.achievements).length, led: Object.keys(s8.ledger).length};
  L.resetRecords(s8);
  const afterRecords = {log: s8.focusLog.length, tasks: s8.tasks.length, led: !!s8.ledger['focus:' + T]};
  const s8all = base(); L.addFocusLog(s8all, {date: T, minutes: 25});
  const fresh = L.resetAll(s8all);
  out.reset = {afterProgress, afterRecords, freshLog: fresh.focusLog.length};

  /* 9) focusLog 없는 상태에서도 계산 안전 */
  const noLog = base(); delete noLog.focusLog;
  out.safe = {today: [L.focusLogToday(noLog).count, L.focusLogToday(noLog).minutes],
    totals: L.focusLogTotals(noLog).count, weekLen: L.focusLogWeek(noLog).days.length,
    weekTotal: L.focusLogWeek(noLog).totalCount, recent: L.focusLogRecent(noLog).length};

  return out;
}"""


def logic_checks(page):
    print('· 2. 로직 (기록 생성·상한·마이그레이션·백업·통계·주 경계·초기화)')
    r = page.evaluate(LOGIC_JS)

    sh = r['shape']
    if sh['has'] and sh['empty'] == 0 and sh['limit'] == 500 and sh['cap'] == 1440:
        ok('createState focusLog [] · FOCUS_LOG_LIMIT 500 · FOCUS_LOG_MINUTES_MAX 1440')
    else:
        bad('기본 모양 이상: %s' % sh)

    a = r['add']
    e1 = a['e1']
    if (a['ok'] and a['len'] == 2 and a['shapeOk'] and a['idOk'] and a['dateOk'] and a['atIso']
            and a['titleTrim'] == '보고서 초안' and a['taskIdNull'] is None and a['kind'] == 'focus'
            and e1['minutes'] == 25 and e1['taskId'] == 't_1'):
        ok('addFocusLog: {id fl_·date·at·taskId·taskTitle·minutes·kind focus} · 공백 정리 · 새 id')
    else:
        bad('addFocusLog 모양 이상: %s' % a)
    if a['today1'] == [1, 25] and a['today2'] == [2, 40]:
        ok('addFocusLog 반환: 오늘 합계 (1회·25분 → 2회·40분)')
    else:
        bad('오늘 합계 반환 이상: %s / %s' % (a['today1'], a['today2']))
    if a['noReward'] and a['before'] == a['after']:
        ok('기록 추가는 XP·별·누적 별·원장·업적을 건드리지 않음 (변화 0)')
    else:
        bad('보상 변화 발생: %s → %s' % (a['before'], a['after']))

    e = r['edge']
    if e['brk'] is None and e['zero'] is None and e['neg'] is None and e['nan'] is None:
        ok('휴식(kind break)·0분·음수·숫자 아님 → 기록하지 않음')
    else:
        bad('미기록 가드 이상: %s' % e)
    if (e['bigMin'] == e['bigCap'] == 1440 and e['len'] == 2 and e['blankDate'] and e['blankAtValid']
            and e['blankMin'] == 25 and e['blankTitleLen'] == 120):
        ok('1440분 상한 · 잘못된 날짜/at 기본값(오늘/현재) · 소수점 내림 · 제목 120자 자르기')
    else:
        bad('경계값 처리 이상: %s' % e)

    lm = r['limit']
    if (lm['len'] == 500 and lm['first'] == '기록 5' and lm['last'] == '기록 504' and lm['trimmed'] == 1
            and lm['totalRes'] == 500 and lm['uniq'] and lm['allMin'] and lm['todayCount'] == 500
            and lm['todayMinutes'] == 12500):
        ok('500개 상한: 505개 추가 → 최근 500개(기록 5~504)만 유지 · 오래된 것부터 1개씩 정리 · 오늘 합계 500회·12,500분')
    else:
        bad('500개 상한 이상: %s' % lm)

    td = r['today']
    if td['count'] == 2 and td['minutes'] == 40 and td['key'] and td['empty'] == [0, 0]:
        ok('focusLogToday: 오늘 2회·40분(어제 기록 제외) · 기록 없으면 0회·0분')
    else:
        bad('focusLogToday 이상: %s' % td)

    wk = r['week']
    if (wk['len'] == 7 and wk['startOk'] and wk['endOk'] and wk['totalCount'] == 3 and wk['totalMinutes'] == 70
            and wk['maxMinutes'] == 40 and wk['day0'] == ['월', True, 40, 2] and wk['day2'] == ['수', True, 30, 1]
            and wk['day5Min'] == 0 and wk['day6KeyOk'] and wk['best'] == [True, '월', 40]
            and wk['todayInWeek'] is True and wk['todayField'] and wk['labels'] == '월,화,수,목,금,토,일'
            and wk['nextExcludedMon'] and wk['prevSunExcludedMon']):
        ok('focusLogWeek(월 시작): 7칸 · 이번 주 합계 3회·70분 · 월 40분/수 30분 · 최고 월요일 40분 · 지난주 일요일·다음 주 월요일 제외')
    else:
        bad('focusLogWeek(월 시작) 이상: %s' % wk)
    if (wk['sunLen'] == 7 and wk['sunStartOk'] and wk['sunEndOk'] and wk['sunDay0'] == ['일', 25, 1]
            and wk['sunDay6KeyOk'] and wk['sunTotal'] == [4, 95] and wk['sunLabels'] == '일,월,화,수,목,금,토'
            and wk['nextExcludedSun']):
        ok('weekStart 0(일 시작): 주 경계가 일~토로 이동 · 지난주 일요일 25분이 이번 주에 포함(4회·95분) · 라벨 순서 일~토')
    else:
        bad('focusLogWeek(일 시작) 이상: %s' % wk)

    rc = r['recent']
    if (rc['n10'] == 10 and rc['n3'] == 3 and rc['nDef'] == 10 and rc['sortedDesc']
            and rc['titles10'] == 'r11,r10,r9,r8,r7,r6,r5,r4,r3,r2' and rc['first3'] == 'r11,r10,r9'):
        ok('focusLogRecent: 완료 시각 내림차순(뒤죽박죽 추가에도 최신순) · 기본 10개 · 지정 개수 3개')
    else:
        bad('focusLogRecent 이상: %s' % rc)
    if rc['tot'] == [12, 180]:
        ok('focusLogTotals: 12회 · 180분')
    else:
        bad('focusLogTotals 이상: %s' % rc['tot'])

    v = r['validate']
    if (v['ok'] and v['n'] == 4 and v['warns'] == 0 and v['titles'] == ['할 일', '', '제목', '']
            and v['mins'] == [25, 15, 25, 1440] and v['kinds'] and v['idsUnique'] and v['idPrefix']
            and v['atOk'] and v['taskIdEmpty'] is None and v['summaryN'] == 4):
        ok('Storage.validate: 잘못된 항목·날짜·음수·0분·문자·break·null 정리 → 4개만 유지 · 경고 0 · 중복/빠진 id 재발급 · 1440 상한 · summary 4')
    else:
        bad('focusLog validate 이상: %s' % v)
    v2 = r['validate2']
    if (v2['strOk'] and v2['strN'] == 0 and v2['strW'] == 0 and v2['objN'] == 0 and v2['objW'] == 0
            and v2['manyN'] == 500 and v2['manyFirst'] == 'x10' and v2['manyLast'] == 'x509'):
        ok('비배열 focusLog → [] 경고 0 · 백업에 510개 → 최근 500개(x10~x509)만 유지')
    else:
        bad('focusLog 비배열/상한 이상: %s' % v2)

    bk = r['backup']
    if (bk['oldOk'] and bk['oldN'] == 0 and bk['oldWarns'] == 0 and bk['payloadN'] == 2 and bk['summaryN'] == 2
            and bk['parseOk'] and bk['parsedN'] == 2 and bk['warns'] == 0 and bk['same'] and bk['firstId']):
        ok('구세이브(필드 없음) → [] 경고 0 · JSON 내보내기/가져오기 왕복: 2건 그대로(id 유지 · 경고 0 · summary 2)')
    else:
        bad('마이그레이션/백업 왕복 이상: %s' % bk)

    rs = r['reset']
    if (rs['afterProgress'] == {'log': 1, 'xp': 0, 'ach': 0, 'led': 1}
            and rs['afterRecords'] == {'log': 0, 'tasks': 0, 'led': True} and rs['freshLog'] == 0):
        ok('초기화 범위: 성장만 초기화 → 집중 기록 유지 · 기록만 초기화 → focusLog만 비움(원장 유지) · 전체 → 빈 배열')
    else:
        bad('초기화 범위 이상: %s' % rs)

    sf = r['safe']
    if sf['today'] == [0, 0] and sf['totals'] == 0 and sf['weekLen'] == 7 and sf['weekTotal'] == 0 and sf['recent'] == 0:
        ok('focusLog 없는 상태에서도 focusLogToday·Week·Totals·Recent 안전(0·7칸)')
    else:
        bad('focusLog 없는 상태 계산 이상: %s' % sf)


# ── 3. 화면 검증 ────────────────────────────────────────────────────────────
def browser_checks():
    print('· 3. 화면 (390×844 · 320×568)')
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-dev-shm-usage', '--mute-audio'])
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        errs, perrs, failed = [], [], []
        page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: perrs.append(str(e)))
        page.on('requestfailed', lambda r: failed.append(r.url))
        page.goto(base + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(600)
        logic_checks(page)

        def close_modal():
            page.click('#modal-root [data-act="modal-close"]')
            page.wait_for_timeout(280)

        def toast_texts():
            return page.evaluate("() => Array.from(document.querySelectorAll('.toast__text')).map(x => x.textContent)")

        # ── A. 기록 없음: 홈 카드 기존 그대로 · 통계 빈 상태
        page.evaluate(SEED_EMPTY, {})
        page.wait_for_timeout(450)
        page.click('.nav-item[data-tab="home"]')
        page.wait_for_timeout(350)
        home_empty = page.evaluate("""() => { const l = document.querySelector('#focus-link');
          return {today: document.querySelectorAll('.focus-link__today').length, hasLink: !!l,
            title: l ? document.querySelector('#focus-link-title').textContent : '',
            sub: l ? document.querySelector('#focus-link-sub').textContent : '',
            time: l ? document.querySelector('#focus-link-time').textContent : '', h: Math.round(l.getBoundingClientRect().height)}; }""")
        if (home_empty['hasLink'] and home_empty['today'] == 0 and home_empty['title'] == '오늘의 집중'
                and home_empty['sub'] == '25분 집중 · 오늘 첫 집중 +5 XP' and home_empty['time'] == '25:00'):
            ok('기록 없으면 홈 「오늘의 집중」 카드 기존 그대로(오늘 줄 없음 · 25:00 · %s)' % home_empty['sub'])
        else:
            bad('기록 없는 홈 카드 이상: %s' % home_empty)

        page.click('.nav-item[data-tab="stats"]')
        page.wait_for_timeout(450)
        empty_st = page.evaluate("""() => { const sec = document.querySelector('#focus-log');
          if (!sec) return null;
          const btn = sec.querySelector('[data-act="focus-open"]');
          const r = btn ? btn.getBoundingClientRect() : null;
          return {head: sec.querySelector('.section-head h2').textContent,
            muted: sec.querySelector('.section-head .muted').textContent,
            icon: (sec.querySelector('.empty__icon') || {}).textContent || '',
            title: (sec.querySelector('.empty__title') || {}).textContent || '',
            desc: (sec.querySelector('.empty__desc') || {}).innerText || '',
            btn: btn ? btn.textContent.trim() : null, h: r ? Math.round(r.height) : 0,
            sum: sec.querySelectorAll('.fl-sum').length, chart: sec.querySelectorAll('.fl-chart').length,
            items: sec.querySelectorAll('.fl-item').length}; }""")
        if (empty_st and empty_st['head'] == '집중 기록' and empty_st['muted'] == '기록 없음'
                and empty_st['title'] == '아직 집중 기록이 없어요' and '이번 주 기록이 여기에 쌓여요' in empty_st['desc']
                and empty_st['btn'] == '집중 시작하기' and empty_st['h'] >= 44
                and empty_st['sum'] == 0 and empty_st['chart'] == 0 and empty_st['items'] == 0):
            ok('통계 빈 상태: 「집중 기록 · 기록 없음」 · 안내 문구 · 「집중 시작하기」 버튼 %dpx(≥44) · 요약/막대/목록 없음' % empty_st['h'])
        else:
            bad('빈 상태 이상: %s' % empty_st)
        page.click('#focus-log [data-act="focus-open"]')
        page.wait_for_timeout(380)
        opened_empty = page.evaluate("() => ({modal: !!document.querySelector('#modal-root .focus'), today: !!document.querySelector('.focus__today')})")
        if opened_empty['modal'] and not opened_empty['today']:
            ok('빈 상태 「집중 시작하기」 → 집중 시트 열림 · 기록 없으면 시트 오늘 합계 줄 없음')
        else:
            bad('빈 상태 버튼 동작 이상: %s' % opened_empty)
        close_modal()

        # ── B. 시드 기록: 홈 오늘 줄 · 통계 집중 기록 (390)
        page.evaluate(SEED_LOGS, {})
        page.wait_for_timeout(500)
        page.click('.nav-item[data-tab="home"]')
        page.wait_for_timeout(350)
        home = page.evaluate("""() => { const l = document.querySelector('#focus-link');
          const t = document.querySelector('.focus-link__today');
          return {title: document.querySelector('#focus-link-title').textContent,
            sub: document.querySelector('#focus-link-sub').textContent, time: document.querySelector('#focus-link-time').textContent,
            today: t ? t.textContent : null, todayColor: t ? getComputedStyle(t).color : '',
            brandInk: getComputedStyle(document.documentElement).getPropertyValue('--brand-ink').trim(),
            seed: window.__seed}; }""")
        if (home['title'] == '오늘의 집중' and home['today'] == '오늘 2회 · 50분' and home['time'] == '25:00'
                and home['sub'] == '25분 집중 · 오늘 첫 집중 +5 XP'):
            ok('홈 「오늘의 집중」 카드에 오늘 기록 요약 줄 「오늘 2회 · 50분」 (기존 제목·부제·남은 시간 유지)')
        else:
            bad('홈 오늘 줄 이상: %s' % home)

        page.click('.nav-item[data-tab="stats"]')
        page.wait_for_timeout(500)
        st = page.evaluate("""() => { const sec = document.querySelector('#focus-log');
          if (!sec) return null;
          const seed = window.__seed;
          const cols = Array.from(sec.querySelectorAll('.fl-col')).map(c => ({
            key: c.getAttribute('data-date'), min: c.querySelector('.fl-col__min').textContent,
            day: c.querySelector('.fl-col__day').textContent, date: c.querySelector('.fl-col__date').textContent,
            h: c.querySelector('.fl-col__fill').style.height, cls: c.className,
            fillDisplay: getComputedStyle(c.querySelector('.fl-col__fill')).display
          }));
          const sums = Array.from(sec.querySelectorAll('.fl-sum__item')).map(x => x.innerText.replace(/\\s+/g, ' ').trim());
          const items = Array.from(sec.querySelectorAll('.fl-item')).map(x => ({
            task: x.querySelector('.fl-item__task').textContent, date: x.querySelector('.fl-item__date').textContent,
            min: x.querySelector('.fl-item__min').innerText.replace(/\\s+/g, ''), free: x.querySelector('.fl-item__task').classList.contains('is-free')
          }));
          const btn = sec.querySelector('[data-act="focus-open"]');
          return {head: sec.querySelector('.section-head h2').textContent,
            muted: sec.querySelector('.section-head .muted').textContent,
            sums: sums, cols: cols, note: sec.querySelector('.fl-note').textContent,
            recentHead: sec.querySelector('.fl-recent__head').innerText.replace(/\\s+/g, ' ').trim(),
            items: items, itemN: items.length, emptyCard: !!sec.querySelector('.empty'),
            chartAria: sec.querySelector('.fl-chart').getAttribute('aria-label'),
            colsOrder: cols.map(c => c.day).join(','), colsCount: cols.length,
            weekMin: sec.querySelectorAll('.fl-col__min').length,
            expectedLabels: ND.Logic.focusLogWeek(ND.App.getState()).days.map(d => d.weekday).join(','),
            expectedDate: ND.Logic.humanDate(seed.T), expectedPrev: ND.Logic.humanDate(seed.prevSun),
            secBefore: (function(){ const all = Array.from(document.querySelectorAll('#screen section')); return all.indexOf(sec); })()}; }""")
        if st is None:
            bad('통계 탭에 #focus-log 없음')
        else:
            if (st['head'] == '집중 기록' and st['muted'] == '이번 주 · 요일별 집중 시간' and not st['emptyCard']
                    and '이번 주 2회 · 50분' in st['sums'][0] and '월~일' in st['sums'][0]
                    and '오늘 2회 · 50분' in st['sums'][1] and '완료한 집중' in st['sums'][1]
                    and '누적 11회 · 265분' in st['sums'][2] and '지금까지' in st['sums'][2]):
                ok('요약 3칸: 이번 주 2회·50분(월~일) · 오늘 2회·50분(완료한 집중) · 누적 11회·265분(지금까지)')
            else:
                ok_msg = '요약 3칸 이상: %s' % st['sums']
                bad(ok_msg)
            if (st['colsCount'] == 7 and st['colsOrder'] == '월,화,수,목,금,토,일' and st['colsOrder'] == st['expectedLabels']
                    and all(re.match(r'^\d+/\d+$', c['date']) for c in st['cols'])):
                ok('이번 주 요일별 막대 7칸 (월~일 순서 · 날짜 라벨 · 기존 주간 리포트와 같은 주 시작 요일 기준)')
            else:
                bad('막대 7칸 이상: %s' % [(c['day'], c['date']) for c in st['cols']])
            today_cols = [c for c in st['cols'] if 'is-today' in c['cls']]
            other_cols = [c for c in st['cols'] if 'is-today' not in c['cls']]
            if (len(today_cols) == 1 and today_cols[0]['min'] == '50분' and today_cols[0]['h'] == '100%'
                    and all(('is-empty' in c['cls'] and c['min'] == '–' and c['h'] == '0%' and c['fillDisplay'] == 'none') for c in other_cols)):
                ok('오늘 막대 강조(is-today · 50분 · 100%) · 기록 없는 6칸은 빈 점선(– · 0% · 채움 없음)')
            else:
                bad('오늘/빈 막대 이상: today=%s / other=%s' % (today_cols, other_cols[:1]))
            if '끝까지 마친 집중만 기록해요' in st['note'] and '휴식·초기화는 세지 않아요' in st['note'] and '이번 주 최고' in st['note']:
                ok('막대 아래 안내: 「끝까지 마친 집중만 기록해요 · 휴식·초기화는 세지 않아요 · 이번 주 최고 …」')
            else:
                bad('안내 문구 이상: %s' % st['note'])
            if (st['chartAria'] and '이번 주 요일별 집중 시간' in st['chartAria'] and '2회 50분' in st['chartAria']):
                ok('막대 그래프 role=img aria-label (이번 주 요일별 집중 시간 · 합계 2회 50분)')
            else:
                bad('막대 aria 이상: %s' % st['chartAria'])
            it = st['items']
            if (st['recentHead'] == '최근 기록 최근 10개' and st['itemN'] == 10
                    and it[0]['task'] == '할 일 없이 집중' and it[0]['free'] and it[0]['min'] == '25분'
                    and it[0]['date'].startswith('오늘') and st['expectedDate'] in it[0]['date']
                    and it[1]['task'] == '보고서 초안 쓰기' and not it[1]['free'] and it[1]['min'] == '25분'
                    and it[2]['task'] == '책상 정리하기' and it[2]['min'] == '15분'
                    and st['expectedPrev'] in it[2]['date'] and it[2]['date'].find('(') >= 0):
                ok('최근 기록 최대 10개(전체 11개 중 최신 10) · 최신순 · 날짜·할 일 이름·분 · 「할 일 없이 집중」 · 「오늘 · 12월 21일 (월)」')
            else:
                bad('최근 기록 목록 이상: %s / %s' % (st['recentHead'], it[:3]))
            if st['secBefore'] > 0 and st['weekMin'] == 7:
                ok('통계 탭 안(주간 리포트 뒤)에 「집중 기록」 섹션 배치 · 요일별 분 라벨 7개')
            else:
                bad('섹션 위치/라벨 수 이상: %s / %s' % (st['secBefore'], st['weekMin']))

        # 주 시작 요일 설정(일요일 시작) → 라벨·간격 이동
        sun = page.evaluate("""() => { const s = ND.App.getState(); const old = s.settings.weekStart; s.settings.weekStart = 0; ND.App.render();
          const sec = document.querySelector('#focus-log');
          return {old: old, order: Array.from(sec.querySelectorAll('.fl-col__day')).map(x => x.textContent).join(','),
            sub: sec.querySelector('.fl-sum__sub').textContent,
            total: sec.querySelector('.fl-sum__value').textContent, restored: (function(){ s.settings.weekStart = old; ND.App.render(); return true; })()}; }""")
        if sun['order'] == '일,월,화,수,목,금,토' and sun['sub'] == '일~토' and '3회 · 65분' in sun['total']:
            ok('주 시작 요일 설정을 일요일로 바꾸면 막대 순서 일~토 · 범위 「일~토」 · 지난주 일요일(15분) 포함 3회·65분')
        else:
            bad('일요일 시작 설정 반영 이상: %s' % sun)

        # 막대 높이 비율 (7일 합성 데이터)
        scale = page.evaluate("""() => { const s = ND.App.getState(); const L = ND.Logic;
          const keep = s.focusLog.slice(); const ws = L.startOfWeek(L.todayKey(), 1);
          const mins = [25, 0, 15, 50, 25, 15, 30]; const now = new Date().toISOString();
          s.focusLog = []; mins.forEach(function(m, i){ if(m) L.addFocusLog(s, {date: L.addDays(ws, i), at: now, minutes: m}); });
          ND.App.render();
          const sec = document.querySelector('#focus-log');
          const res = {mins: Array.from(sec.querySelectorAll('.fl-col__min')).map(x => x.textContent),
            hs: Array.from(sec.querySelectorAll('.fl-col__fill')).map(x => x.style.height),
            best: sec.querySelector('.fl-note').textContent.indexOf('목요일 50분') >= 0,
            total: sec.querySelector('.fl-sum__value').textContent};
          s.focusLog = keep; ND.App.render(); return res; }""")
        if (scale['mins'] == ['25분', '–', '15분', '50분', '25분', '15분', '30분']
                and scale['hs'] == ['50%', '0%', '30%', '100%', '50%', '30%', '60%']
                and scale['best'] and '6회 · 160분' in scale['total']):
            ok('막대 높이: 최고 50분 기준 [50, –, 30, 100, 50, 30, 60]%% · 이번 주 최고 목요일 50분 · 합계 6회·160분')
        else:
            bad('막대 높이 이상: %s' % scale)

        # ── C. 타이머 완료 → 기록·토스트·오늘 합계·유지 (기록 없는 상태에서)
        page.evaluate(SEED_EMPTY, {})
        page.wait_for_timeout(450)
        page.click('.nav-item[data-tab="home"]')
        page.wait_for_timeout(300)
        page.evaluate("""() => { window.__snd = []; const orig = ND.Sound.play;
          ND.Sound.play = function (n) { window.__snd.push(n); return orig.apply(this, arguments); };
          const s = ND.App.getState();
          window.__base = {xp: s.progress.xp, pt: s.progress.points, lt: s.progress.lifetimePoints,
            ach: Object.keys(s.achievements).length, led: Object.keys(s.ledger).length,
            todo: ND.Logic.tasksForDate(s, ND.Logic.todayKey()).find(t => t.title === '보고서 초안 쓰기').id}; }""")
        basev = page.evaluate("() => window.__base")
        page.click('#focus-link')
        page.wait_for_timeout(380)
        sheet0 = page.evaluate("""() => ({modal: !!document.querySelector('#modal-root .focus'),
          today: !!document.querySelector('.focus__today'), presets: document.querySelectorAll('[data-act="focus-preset"]').length})""")
        if sheet0['modal'] and not sheet0['today'] and sheet0['presets'] == 3:
            ok('집중 시트 열림(프리셋 3종) · 기록 없을 때는 오늘 합계 줄 없음')
        else:
            bad('집중 시트 초기 상태 이상: %s' % sheet0)
        page.select_option('#focus-task', value=basev['todo'])
        page.wait_for_timeout(200)
        picked = page.evaluate("() => document.querySelector('#focus-taskname').textContent")
        if picked == '보고서 초안 쓰기':
            ok('할 일 선택 → 시트에 「보고서 초안 쓰기」 표시')
        else:
            bad('할 일 선택 표시 이상: %s' % picked)
        page.click('#focus-toggle')
        page.wait_for_timeout(420)
        page.evaluate("() => ND.App.focus.setRemaining(1)")
        page.wait_for_timeout(1700)
        d1 = page.evaluate("""() => { const s = ND.App.getState(); const T = ND.Logic.todayKey();
          const saved = JSON.parse(localStorage.getItem('noah-daily.state.v1') || '{}');
          return {log: s.focusLog.slice(), savedN: (saved.focusLog || []).length,
            xp: s.progress.xp, pt: s.progress.points, lt: s.progress.lifetimePoints,
            ach: Object.keys(s.achievements).length, led: Object.keys(s.ledger).length,
            rec: s.ledger['focus:' + T] || null,
            toasts: Array.from(document.querySelectorAll('.toast__text')).map(x => x.textContent),
            sheetToday: (function(){ const e = document.querySelector('.focus__today'); return e ? e.innerText.replace(/\\s+/g, ' ').trim() : null; })(),
            doneEl: !!document.querySelector('.focus__done'), snd: window.__snd.slice(), T: T, baseId: window.__base.todo}; }""")
        lg = d1['log']
        if (len(lg) == 1 and lg[0]['kind'] == 'focus' and lg[0]['minutes'] == 25 and lg[0]['date'] == d1['T']
                and lg[0]['taskId'] == d1['baseId'] and lg[0]['taskTitle'] == '보고서 초안 쓰기'
                and re.match(r'^fl_', lg[0]['id']) and lg[0]['at'] and not lg[0]['at'].startswith('bad')):
            ok('집중 25분 완료 → state.focusLog에 1건 기록 {id fl_·오늘 날짜·taskId·「보고서 초안 쓰기」·25분·kind focus}')
        else:
            bad('첫 집중 기록 이상: %s' % lg)
        if d1['savedN'] == 1:
            ok('완료 즉시 localStorage에 focusLog 저장(새로고침에도 유지)')
        else:
            bad('localStorage 저장 이상: %s건' % d1['savedN'])
        if (d1['xp'] == basev['xp'] + 5 and d1['pt'] == basev['pt'] and d1['lt'] == basev['lt'] and d1['ach'] == basev['ach']
                and d1['rec'] and d1['rec']['xp'] == 5 and d1['led'] == basev['led'] + 1):
            ok('기존 보상 그대로: 첫 집중 +5 XP 한 번(원장 focus:날짜) · 별·누적 별·업적 변화 없음 (기록 추가 보상 0)')
        else:
            bad('보상 변화 이상: base=%s / d1=%s' % (basev, {k: d1[k] for k in ('xp', 'pt', 'lt', 'ach', 'led', 'rec')}))
        joined = ' | '.join(d1['toasts'])
        if '첫 집중 완료' in joined and '집중 25분을 기록했어요 · 오늘 1회' in joined:
            ok('완료 토스트: 기존 첫 집중 축하 + 「집중 25분을 기록했어요 · 오늘 1회」 한 줄')
        else:
            bad('첫 완료 토스트 이상: %s' % d1['toasts'])
        if d1['doneEl'] and 'focusend' in d1['snd']:
            ok('기존 완료 연출·차임 유지 (완료 안내 · focusend 효과음)')
        else:
            bad('완료 연출 이상: done=%s snd=%s' % (d1['doneEl'], d1['snd']))
        if d1['sheetToday'] == '오늘 기록 1회 · 25분':
            ok('집중 시트에 오늘 합계 한 줄 「오늘 기록 1회 · 25분」')
        else:
            bad('시트 오늘 합계 이상: %s' % d1['sheetToday'])
        close_modal()
        home1 = page.evaluate("""() => { const t = document.querySelector('.focus-link__today'); const l = document.querySelector('#focus-link');
          return {today: t ? t.textContent : null, sub: document.querySelector('#focus-link-sub').textContent,
            title: document.querySelector('#focus-link-title').textContent, h: Math.round(l.getBoundingClientRect().height)}; }""")
        if home1['today'] == '오늘 1회 · 25분' and home1['title'] == '오늘의 집중' and home1['h'] >= 44:
            ok('완료 뒤 홈 카드 「오늘 1회 · 25분」 · 카드 높이 %dpx(≥44)' % home1['h'])
        else:
            bad('완료 뒤 홈 카드 이상: %s' % home1)

        # 두 번째 완료: 할 일 선택 해제 → 「할 일 없이 집중」 · 보너스 없음
        page.click('#focus-link')
        page.wait_for_timeout(360)
        page.select_option('#focus-task', value='')
        page.wait_for_timeout(200)
        page.click('#focus-toggle')   # 완료 상태 → 다시 시작
        page.wait_for_timeout(420)
        page.evaluate("() => ND.App.focus.setRemaining(1)")
        page.wait_for_timeout(1700)
        d2 = page.evaluate("""() => { const s = ND.App.getState();
          return {log: s.focusLog.slice(), xp: s.progress.xp, pt: s.progress.points,
            rec: s.ledger['focus:' + ND.Logic.todayKey()] || null,
            toasts: Array.from(document.querySelectorAll('.toast__text')).map(x => x.textContent),
            sheetToday: (function(){ const e = document.querySelector('.focus__today'); return e ? e.innerText.replace(/\\s+/g, ' ').trim() : null; })()}; }""")
        if (len(d2['log']) == 2 and d2['log'][1]['taskId'] is None and d2['log'][1]['taskTitle'] == ''
                and d2['log'][1]['minutes'] == 25 and d2['log'][1]['id'] != d2['log'][0]['id']):
            ok('두 번째 집중(할 일 선택 해제) → 2번째 기록: taskId null · taskTitle 빈 문자열 · 새 id')
        else:
            bad('두 번째 기록 이상: %s' % d2['log'][1:])
        if d2['xp'] == d1['xp'] and d2['pt'] == basev['pt'] and d2['rec'] and d2['rec']['xp'] == 5:
            ok('두 번째 완료는 보너스 없음 (XP·별 그대로 · 원장 1건)')
        else:
            bad('두 번째 보상 이상: xp %s→%s' % (d1['xp'], d2['xp']))
        j2 = ' | '.join(d2['toasts'])
        if '이미 받았어요' in j2 and '오늘 2회 · 50분' in j2:
            ok('두 번째 완료 토스트: 기존 「이미 받았어요」 + 「오늘 2회 · 50분」')
        else:
            bad('두 번째 완료 토스트 이상: %s' % d2['toasts'])
        if d2['sheetToday'] == '오늘 기록 2회 · 50분':
            ok('시트 오늘 합계 「오늘 기록 2회 · 50분」 갱신')
        else:
            bad('시트 오늘 합계 갱신 이상: %s' % d2['sheetToday'])

        # ── D. 휴식 완료 · 중간 초기화는 기록하지 않음
        page.click('[data-act="focus-preset"][data-preset="break5"]')
        page.wait_for_timeout(300)
        page.click('#focus-toggle')
        page.wait_for_timeout(420)
        page.evaluate("() => ND.App.focus.setRemaining(1)")
        page.wait_for_timeout(1700)
        brk = page.evaluate("""() => { const s = ND.App.getState();
          const ts = Array.from(document.querySelectorAll('.toast__text')).map(x => x.textContent);
          return {n: s.focusLog.length, last: ts.length ? ts[ts.length - 1] : '', snapshot: (function(){ const t = document.querySelector('.focus__today'); return t ? t.innerText.replace(/\\s+/g, ' ').trim() : null; })(),
            done: (function(){ const e = document.querySelector('.focus__done'); return e ? e.textContent.replace(/\\s+/g, ' ') : ''; })()}; }""")
        if brk['n'] == 2 and '휴식 완료' in brk['last'] and '기록' not in brk['last'] and '휴식' in brk['done']:
            ok('5분 휴식 완료 → focusLog 그대로 2건 · 휴식 토스트(기록 문구 없음) · 시트 오늘 합계 그대로')
        else:
            bad('휴식 미기록 이상: %s' % brk)
        page.click('[data-act="focus-preset"][data-preset="focus15"]')
        page.wait_for_timeout(300)
        page.click('#focus-toggle')
        page.wait_for_timeout(800)
        page.click('[data-act="focus-reset"]')
        page.wait_for_timeout(320)
        rst = page.evaluate("""() => { const s = ND.App.getState();
          return {n: s.focusLog.length, running: ND.App.focus.snapshot().running, status: ND.App.focus.snapshot().status,
            time: document.querySelector('#focus-time').textContent}; }""")
        if rst['n'] == 2 and not rst['running'] and rst['status'] == 'idle' and rst['time'] == '15:00':
            ok('집중 중간 초기화(15분 타이머 진행 중 초기화) → focusLog 그대로 2건 · 15:00 준비 상태')
        else:
            bad('초기화 미기록 이상: %s' % rst)
        close_modal()
        page.wait_for_timeout(200)
        home2 = page.evaluate("() => { const t = document.querySelector('.focus-link__today'); return t ? t.textContent : null; }")
        if home2 == '오늘 2회 · 50분':
            ok('휴식·초기화 뒤 홈 카드 「오늘 2회 · 50분」 그대로')
        else:
            bad('휴식·초기화 뒤 홈 카드 이상: %s' % home2)

        # ── E. 새로고침 유지 + 통계 화면 반영
        page.reload(wait_until='networkidle')
        page.wait_for_timeout(700)
        page.click('.nav-item[data-tab="stats"]')
        page.wait_for_timeout(500)
        after_reload = page.evaluate("""() => { const s = ND.App.getState(); const sec = document.querySelector('#focus-log');
          return {logN: s.focusLog.length, sums: sec ? Array.from(sec.querySelectorAll('.fl-sum__value')).map(x => x.textContent) : [],
            items: sec ? Array.from(sec.querySelectorAll('.fl-item')).map(x => x.querySelector('.fl-item__task').textContent + '=' + x.querySelector('.fl-item__min').innerText.replace(/\\s+/g, '')) : [],
            colsToday: sec ? Array.from(sec.querySelectorAll('.fl-col.is-today .fl-col__min')).map(x => x.textContent) : [],
            recentHead: sec ? sec.querySelector('.fl-recent__head').innerText.replace(/\\s+/g, ' ').trim() : ''}; }""")
        if (after_reload['logN'] == 2 and after_reload['sums'] == ['2회 · 50분', '2회 · 50분', '2회 · 50분']
                and after_reload['items'] == ['할 일 없이 집중=25분', '보고서 초안 쓰기=25분']
                and after_reload['colsToday'] == ['50분'] and after_reload['recentHead'] == '최근 기록 최근 2개'):
            ok('새로고침 뒤 유지: focusLog 2건 · 요약 3칸 모두 2회·50분 · 최근 기록 [할 일 없이 집중 25분, 보고서 초안 쓰기 25분] · 오늘 막대 50분')
        else:
            bad('새로고침 뒤 이상: %s' % after_reload)
        page.click('.nav-item[data-tab="home"]')
        page.wait_for_timeout(320)
        home3 = page.evaluate("() => { const t = document.querySelector('.focus-link__today'); return t ? t.textContent : null; }")
        if home3 == '오늘 2회 · 50분':
            ok('새로고침 뒤 홈 카드 오늘 줄 유지 「오늘 2회 · 50분」')
        else:
            bad('새로고침 뒤 홈 카드 이상: %s' % home3)

        # ── F. 레이아웃: 390 · 320 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0
        page.evaluate(SEED_LOGS, {})
        page.wait_for_timeout(450)
        page.click('.nav-item[data-tab="home"]')
        page.wait_for_timeout(320)
        for vw, vh in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': vw, 'height': vh})
            page.wait_for_timeout(350)
            hc = page.evaluate(CLIP_CHECK)
            ha = page.evaluate(LINE_ANALYZE, '.focus-link')
            if hc['sw'] <= hc['cw'] and not hc['over'] and not ha['orphans'] and not ha['mids']:
                ok('%d×%d 홈(오늘 줄 포함): 넘침 0 (sw %d/%d) · 카드 고아 줄 0 · 단어 중간 줄바꿈 0 (줄 %d개 분석)' % (vw, vh, hc['sw'], hc['cw'], ha['blocks']))
            else:
                bad('%d×%d 홈 레이아웃 이상: %s / %s' % (vw, vh, hc, ha))
            page.click('.nav-item[data-tab="stats"]')
            page.wait_for_timeout(420)
            sc = page.evaluate(CLIP_CHECK)
            sa = page.evaluate(LINE_ANALYZE, '#focus-log')
            if sc['sw'] <= sc['cw'] and not sc['over'] and not sa['orphans'] and not sa['mids'] and sa['blocks'] >= 1:
                ok('%d×%d 통계 집중 기록: 넘침 0 (sw %d/%d) · 고아 줄 0 · 단어 중간 줄바꿈 0 (줄 %d개 분석)' % (vw, vh, sc['sw'], sc['cw'], sa['blocks']))
            else:
                bad('%d×%d 통계 레이아웃 이상: %s / %s' % (vw, vh, sc, sa))
            if vw == 390:
                page.screenshot(path=os.path.join(OUT, 'stats-390.png'), full_page=False)
            else:
                page.screenshot(path=os.path.join(OUT, 'stats-320.png'), full_page=False)
            page.evaluate("() => ND.App.focus.open()")
            page.wait_for_timeout(380)
            mc = page.evaluate(CLIP_CHECK)
            ma = page.evaluate(LINE_ANALYZE, '#modal-root')
            mt = page.evaluate(LINE_ANALYZE, '.focus__today')
            frow = page.evaluate("() => { const e = document.querySelector('.focus__today'); return e ? e.innerText.replace(/\\s+/g, ' ').trim() : null; }")
            btns = page.evaluate("""() => Array.from(document.querySelectorAll('#modal-root .focus__btns .btn')).map(b => Math.round(b.getBoundingClientRect().height))""")
            if (mc['sw'] <= mc['cw'] and not mc['over'] and not ma['mids'] and not mt['orphans'] and not mt['mids'] and frow == '오늘 기록 2회 · 50분'
                    and all(h >= 44 for h in btns)):
                ok('%d×%d 집중 시트(오늘 합계 줄): 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 버튼 높이 ≥44px (%s)' % (vw, vh, btns))
            else:
                bad('%d×%d 집중 시트 레이아웃 이상: %s / %s / row=%s / btns=%s' % (vw, vh, mc, ma, frow, btns))
            if vw == 390:
                page.screenshot(path=os.path.join(OUT, 'sheet-390.png'), full_page=False)
            close_modal()
            page.click('.nav-item[data-tab="home"]')
            page.wait_for_timeout(250)
            if vw == 390:
                el = page.query_selector('#focus-link')
                el.scroll_into_view_if_needed()
                page.wait_for_timeout(150)
                page.screenshot(path=os.path.join(OUT, 'home-focuscard-390.png'), full_page=False)
        page.set_viewport_size({'width': 390, 'height': 844})
        page.wait_for_timeout(250)

        # ── G. 경계값: 500개 · 긴 제목(120자) · 320 레이아웃
        page.click('.nav-item[data-tab="stats"]')
        page.wait_for_timeout(420)
        edge = page.evaluate("""() => { const s = ND.App.getState(); const L = ND.Logic; const T = L.todayKey();
          const ws = L.startOfWeek(T, 1); const now = new Date().toISOString();
          const longTitle = '아주 긴 이름의 할 일 제목을 끝까지 적어 둔 경우를 확인하기 위한 긴 문장입니다 정말 길어요 계속 이어서 쓰는 중입니다 지금도 계속 길어지고 있어요 마지막 글자까지 채웠어요';
          s.focusLog = [];
          for (let i = 0; i < 500; i++) {
            L.addFocusLog(s, {date: i < 499 ? T : L.addDays(ws, 1), at: new Date(Date.UTC(2026, 0, 1, 0, 0, i)).toISOString(),
              taskId: i === 499 ? 't_long' : null, taskTitle: i === 499 ? longTitle : '', minutes: 25});
          }
          ND.App.render();
          const sec = document.querySelector('#focus-log');
          const task = sec.querySelector('.fl-item__task');
          const firstItem = sec.querySelector('.fl-item');
          return {logN: s.focusLog.length, longTitle: longTitle.length,
            items: sec.querySelectorAll('.fl-item').length,
            recentHead: sec.querySelector('.fl-recent__head').innerText.replace(/\\s+/g, ' ').trim(),
            sums: Array.from(sec.querySelectorAll('.fl-sum__value')).map(x => x.textContent),
            taskText: task ? task.textContent.slice(-20) : '', taskOverflow: task ? getComputedStyle(task).textOverflow : '',
            taskEllipsis: task ? (task.scrollWidth > task.clientWidth + 1) : false,
            rowW: firstItem ? Math.round(firstItem.getBoundingClientRect().width) : 0,
            rowOverflow: firstItem ? firstItem.scrollWidth - firstItem.clientWidth : 0}; }""")
        if (edge['logN'] == 500 and edge['items'] == 10 and edge['recentHead'] == '최근 기록 최근 10개'
                and '500회 · 12,500분' in edge['sums'][2] and '500회 · 12,500분' in edge['sums'][0] and '499회 · 12,475분' in edge['sums'][1]
                and edge['taskOverflow'] == 'ellipsis' and edge['taskEllipsis'] and edge['rowOverflow'] <= 0):
            ok('경계값: 500개 기록 → 최근 10개 · 누적 「500회 · 12,500분」 · 120자 제목 말줄임(overflow ellipsis) · 행 넘침 0')
        else:
            bad('경계값 이상: %s' % edge)
        for vw, vh in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': vw, 'height': vh})
            page.wait_for_timeout(320)
            page.click('.nav-item[data-tab="stats"]')
            page.wait_for_timeout(400)
            ec = page.evaluate(CLIP_CHECK)
            ea = page.evaluate(LINE_ANALYZE, '#focus-log')
            sumw = page.evaluate("""() => Array.from(document.querySelectorAll('#focus-log .fl-sum__item')).map(x => {
              const v = x.querySelector('.fl-sum__value'); return {h: Math.round(v.getBoundingClientRect().height), over: x.scrollWidth - x.clientWidth}; })""")
            if ec['sw'] <= ec['cw'] and not ec['over'] and not ea['orphans'] and not ea['mids'] and all(s['over'] <= 1 for s in sumw):
                ok('%d×%d 경계값(500개·긴 제목): 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 요약 칸 넘침 0' % (vw, vh))
            else:
                bad('%d×%d 경계값 레이아웃 이상: %s / %s / %s' % (vw, vh, ec, ea, sumw))
        page.set_viewport_size({'width': 390, 'height': 844})
        page.wait_for_timeout(250)

        # 빈 상태 320에서도 확인
        page.evaluate(SEED_EMPTY, {})
        page.wait_for_timeout(400)
        page.set_viewport_size({'width': 320, 'height': 568})
        page.wait_for_timeout(320)
        page.click('.nav-item[data-tab="stats"]')
        page.wait_for_timeout(400)
        e320 = page.evaluate(CLIP_CHECK)
        e320a = page.evaluate(LINE_ANALYZE, '#focus-log')
        e320btn = page.evaluate("""() => { const b = document.querySelector('#focus-log [data-act="focus-open"]'); const r = b.getBoundingClientRect();
          return {h: Math.round(r.height), right: Math.round(r.right), vw: window.innerWidth}; }""")
        if e320['sw'] <= e320['cw'] and not e320['over'] and not e320a['orphans'] and not e320a['mids'] and e320btn['h'] >= 44 and e320btn['right'] <= e320btn['vw']:
            ok('320×568 빈 상태: 넘침 0 · 고아 줄 0 · 「집중 시작하기」 버튼 %dpx(≥44)' % e320btn['h'])
        else:
            bad('320 빈 상태 이상: %s / %s / %s' % (e320, e320a, e320btn))
        page.set_viewport_size({'width': 390, 'height': 844})
        page.wait_for_timeout(250)

        # ── H. 오류 0
        if not errs and not perrs and not failed:
            ok('콘솔 오류 0 · 페이지 오류 0 · 실패한 요청 0')
        else:
            bad('오류 발생: 콘솔 %s · 페이지 %s · 요청 %s' % (errs[:3], perrs[:3], failed[:3]))
        ctx.close()
        b.close()
    httpd.shutdown()


# ── 4. dist 단일 파일 ──────────────────────────────────────────────────────
def dist_checks():
    print('· 4. dist 단일 파일 (assets 없이)')
    dhttp = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=os.path.join(ROOT, 'dist')))
    dbase = 'http://127.0.0.1:%d/' % dhttp.server_address[1]
    threading.Thread(target=dhttp.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-dev-shm-usage', '--mute-audio'])
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        derr, dfail = [], []
        page.on('console', lambda m: derr.append(m.text) if m.type == 'error' and 'HTTP response code' not in m.text else None)
        page.on('pageerror', lambda e: derr.append(str(e)) if 'HTTP response code' not in str(e) else None)
        page.on('requestfailed', lambda r: dfail.append(r.url))
        page.goto(dbase + 'noah-daily.html', wait_until='networkidle')
        page.wait_for_timeout(700)
        info = page.evaluate("""() => {
          const st = ND.createState(); st.onboarded = true;
          st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
          const t = ND.Logic.todayKey();
          ND.Logic.saveTask(st, {title: '단일 파일 집중 할 일', date: t, time: '09:00', priority: 'important', category: 'work'});
          ND.Storage.save(st); ND.App.setState(st);
          const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(x => x.querySelector('.task-title').innerText === '단일 파일 집중 할 일');
          return {ver: ND.APP.version, hasBtn: !!(r && r.querySelector('.task-focus')), imgN: document.querySelectorAll('img').length,
            todayLine: document.querySelectorAll('.focus-link__today').length};
        }""")
        # 할 일 줄의 집중 버튼 → 25분 완료
        page.evaluate("""() => { const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(x => x.querySelector('.task-title').innerText === '단일 파일 집중 할 일'); r.querySelector('.task-focus').click(); }""")
        page.wait_for_timeout(400)
        page.click('#focus-toggle')
        page.wait_for_timeout(420)
        page.evaluate("() => ND.App.focus.setRemaining(1)")
        page.wait_for_timeout(1700)
        done = page.evaluate("""() => { const s = ND.App.getState();
          const e = document.querySelector('.focus__today');
          return {n: s.focusLog.length, entry: s.focusLog[0] || null, sheet: e ? e.innerText.replace(/\\s+/g, ' ').trim() : null,
            toasts: Array.from(document.querySelectorAll('.toast__text')).map(x => x.textContent)}; }""")
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(300)
        home = page.evaluate("() => { const t = document.querySelector('.focus-link__today'); return t ? t.textContent : null; }")
        page.click('.nav-item[data-tab="stats"]')
        page.wait_for_timeout(450)
        stats = page.evaluate("""() => { const sec = document.querySelector('#focus-log');
          return {head: sec ? sec.querySelector('.section-head h2').textContent : null,
            sums: sec ? Array.from(sec.querySelectorAll('.fl-sum__value')).map(x => x.textContent) : [],
            items: sec ? Array.from(sec.querySelectorAll('.fl-item')).map(x => x.querySelector('.fl-item__task').textContent + '=' + x.querySelector('.fl-item__min').innerText.replace(/\\s+/g, '')) : [],
            cols: sec ? sec.querySelectorAll('.fl-col').length : 0}; }""")
        if (info['ver'] == '1.18.0' and info['hasBtn'] and info['todayLine'] == 0
                and done['n'] == 1 and done['entry'] and done['entry']['minutes'] == 25 and done['entry']['taskTitle'] == '단일 파일 집중 할 일'
                and done['sheet'] == '오늘 기록 1회 · 25분' and any('집중 25분을 기록했어요 · 오늘 1회' in t for t in done['toasts'])
                and home == '오늘 1회 · 25분' and stats['head'] == '집중 기록' and stats['cols'] == 7
                and stats['sums'] == ['1회 · 25분', '1회 · 25분', '1회 · 25분']
                and stats['items'] == ['단일 파일 집중 할 일=25분'] and not derr and not dfail):
            ok('dist 단일 파일: 버전 1.18.0 · 할 일 줄 집중 버튼 → 25분 완료 → focusLog 1건·시트 오늘 합계·토스트 → 홈 「오늘 1회 · 25분」 → 통계 「집중 기록」(1회·25분·7칸·최근 1개) · 오류 0 (assets 없이)')
        else:
            bad('dist 단일 파일 이상: %s / %s / %s / %s / %s / err %s %s' % (info, done, home, stats, derr[:2], dfail[:2]))
        ctx.close()
        b.close()
    dhttp.shutdown()


def main():
    static_checks()
    browser_checks()
    dist_checks()
    print('=' * 62)
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗ ' + i)
        sys.exit(1)
    print('1.18.0 집중 타이머 기록·통계 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
