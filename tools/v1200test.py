#!/usr/bin/env python3
"""NOAH Daily 1.20.0 신규 검증: 습관 상세 — 12주 잔디밭 · 요일별 달성률. (1.30.0에서 버전·캐시·하단 버튼 단언을 새 버전에 맞춰 갱신)

확인 항목
  · 정적: 버전 1.30.0 · sw 캐시 noah-daily-v1.30.0-1 · data(새 저장 필드 없음 · schemaVersion 2) ·
    logic(habitDetail · 12주 84칸 · future/off/done/miss) ·
    app(openHabitDetail · modalHabitDetail · habitdetail 디스패치 · habit-detail 액션 · habit-stat__hit role=button·aria-label·aria-haspopup ·
        habit-more · 머리/요약 3칸/잔디밭/요일별 달성률/최근 기록/빈 상태 문구) ·
    css(1.20.0 블록 · hd-grass 12열×7행 · is-done/is-miss/is-off/is-future/is-today · hd-wd 7칸 · hd-legend · 44px · keep-all · 360 이하 보정) ·
    docs/v1.20.0.md·docs/v1.20.0-references.md(공개 도움말 5곳 이상 링크)·README · dist 1.20.0/data URI 93/용량
  · 로직: 84칸=12열×7행 · 칸 상태(완료/미완료/예정 없음/미래) · 오늘 칸 · 주 시작 요일 설정(월/일) · 연속(현재·최고) ·
    최근 30일 달성률 · 요일별 달성률(월~일, 목표 요일만 모수) · 최근 기록 10개 · 이번 달 N/M회 ·
    빈 상태 · 생성 전 날/최근 생성 습관 · createdAt 없는 기존 습관 호환 · 읽기 전용(상태 불변)
  · 화면(390×844 · 320×568): 통계 탭 「습관별 기록」 행 role=button·44px·aria-label → 습관 상세 시트 ·
    머리(이름·카테고리·반복 요일·오늘 상태) · 요약 3칸 · 잔디밭 84칸(색·점선 구분 · 오늘 강조 · 범례 5종) ·
    요일별 7칸(목표 아님 – · 목표 요일만 비율) · 최근 기록 10개 · 이번 달 N/M회 · 빈 상태 문구 ·
    홈·캘린더 습관 줄의 상세 버튼(44px, 체크 상태 변화 없음) · 「습관 수정」/수정 버튼 → 습관 편집 ·
    주 시작 일요일 설정 반영 · 390/320 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 콘솔·페이지·요청 오류 0 · 상태 변경 없음
  · dist 단일 파일(assets 없이): 1.30.0 실행 · 습관 상세 84칸·요약·요일별 · 오류 0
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
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v1200test')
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
# 아침 스트레칭(평일): 최근 12주 중 최근 6번의 목표일 + 그보다 10·9·8번째 전 3번 = 9일 완료, 7번째 전은 미완료.
#   → 현재 연속 6(오늘이 목표일이고 완료일 때), 최고 연속 6.
# 주말 산책(주말): 4칸마다 1일 완료(주 시작 요일·둘째 행 확인용).
# 물 마시기(매일): 오늘 생성, 기록 없음 → 빈 상태.
SEED_MAIN = r"""(opts) => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  const L = ND.Logic, T = L.todayKey();
  function mk(title, days, cat, created) {
    const h = L.saveHabit(st, {title: title, days: days, category: cat}).habit;
    h.createdAt = created;
    return h;
  }
  const h = mk('아침 스트레칭', [1,2,3,4,5], 'health', L.addDays(T, -90) + 'T00:00:00.000Z');
  const h2 = mk('주말 산책', [0,6], 'health', L.addDays(T, -90) + 'T00:00:00.000Z');
  const h3 = mk('물 마시기', [1,2,3,4,5,6,0], 'health', T + 'T00:00:00.000Z');
  function setLog(habit, k, done) { st.habitLog[L.habitKey(habit.id, k)] = {done: done, doneAt: done ? k + 'T08:00:00.000Z' : null}; }
  const ws = L.startOfWeek(T, 1);
  const first = L.addDays(ws, -77);
  const sched = [];
  for (let i = 0; i < 84; i++) { const k = L.addDays(first, i); if (k <= T && k >= L.addDays(T, -90) && (h.days.indexOf(L.weekdayOf(k)) >= 0)) sched.push(k); }
  const m = sched.length;
  sched.forEach((k, i) => setLog(h, k, (i >= m - 6) || (i >= m - 10 && i <= m - 8)));
  for (let i = 0; i < 84; i++) { const k = L.addDays(first, i); if (k <= T && i % 4 === 0 && h2.days.indexOf(L.weekdayOf(k)) >= 0) setLog(h2, k, true); }

  /* 기대값 — habitDetail을 쓰지 않고 직접 계산 */
  function doneOf(habit, k) { const r = st.habitLog[L.habitKey(habit.id, k)]; return !!(r && r.done); }
  function schedOf(habit, k) { return k >= L.keyOf(new Date(habit.createdAt)) && habit.days.indexOf(L.weekdayOf(k)) >= 0; }
  const ck = L.keyOf(new Date(h.createdAt));
  let cur = 0, g = 0, d = T;
  while (d >= ck && g < 400) { if (schedOf(h, d)) { if (doneOf(h, d)) cur++; else break; } d = L.addDays(d, -1); g++; }
  let best = 0, run = 0; d = ck; g = 0;
  while (d <= T && g < 500) { if (schedOf(h, d)) { if (doneOf(h, d)) { run++; if (run > best) best = run; } else if (d !== T) run = 0; } d = L.addDays(d, 1); g++; }
  let l30s = 0, l30d = 0;
  for (let i = 29; i >= 0; i--) { const k = L.addDays(T, -i); if (schedOf(h, k)) { l30s++; if (doneOf(h, k)) l30d++; } }
  const cnt = {done: 0, miss: 0, off: 0, future: 0};
  const wd = {}; [1,2,3,4,5,6,0].forEach(w => { wd[w] = {s: 0, d: 0}; });
  for (let i = 0; i < 84; i++) {
    const k = L.addDays(first, i); let s;
    if (k > T) s = 'future';
    else if (schedOf(h, k)) { s = doneOf(h, k) ? 'done' : 'miss'; wd[L.weekdayOf(k)].s++; if (s === 'done') wd[L.weekdayOf(k)].d++; }
    else s = 'off';
    cnt[s]++;
  }
  let ms = 0, md = 0; const mFrom = L.startOfMonth(T), mTo = L.endOfMonth(T);
  for (let k = mFrom; k <= mTo; k = L.addDays(k, 1)) { if (schedOf(h, k)) { ms++; if (doneOf(h, k)) md++; } }
  const recent = []; let c = T; g = 0;
  while (recent.length < 10 && g < 400) { if (c < ck) break; if (schedOf(h, c)) recent.push(c); c = L.addDays(c, -1); g++; }
  let bestWd = null;
  [1,2,3,4,5,6,0].forEach(w => {
    if (h.days.indexOf(w) >= 0 && wd[w].s > 0 && wd[w].d > 0) {
      const r = wd[w].d / wd[w].s;
      if (!bestWd || r > bestWd.r || (r === bestWd.r && wd[w].s > bestWd.s)) bestWd = {w: w, r: r, s: wd[w].s};
    }
  });
  ND.Storage.save(st); ND.App.setState(st);
  window.__main = {
    T: T, hId: h.id, h2Id: h2.id, h3Id: h3.id, first: first, last: L.addDays(first, 83), m: m,
    streak: cur, best: best, last30: {s: l30s, d: l30d, pct: l30s ? Math.round(l30d / l30s * 100) : null},
    cnt: cnt, wd: wd, bestWd: bestWd && bestWd.w, month: {s: ms, d: md}, recent: recent, created: ck
  };
  const nav = document.querySelector('.nav-item[data-tab="stats"]'); if (nav) nav.click();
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
    app = open(os.path.join(ROOT, 'js', 'app.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'css', 'style.css'), encoding='utf-8').read()
    storage = open(os.path.join(ROOT, 'js', 'storage.js'), encoding='utf-8').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    dist_path = os.path.join(ROOT, 'dist', 'noah-daily.html')
    dist = open(dist_path, encoding='utf-8').read()

    if "version: '1.30.0'" in data:
        ok('앱 버전 1.30.0')
    else:
        bad('data.js 버전이 1.30.0이 아님')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.30.0-1':
        ok('서비스워커 캐시 noah-daily-v1.30.0-1')
    else:
        bad('서비스워커 캐시 이상: %s' % (m.group(1) if m else '없음'))
    if 'schemaVersion: 2' in data and 'habitDetail' not in storage and '12주 잔디밭' not in storage:
        ok('새 저장 필드 없음 (schemaVersion 2 유지 · storage.js 무변경 · habitDetail은 기존 habitLog·habits·settings.weekStart만 읽음)')
    else:
        bad('저장 구조 변경 감지')
    if ("habitDetail: function" in logic and '12주 잔디밭' in logic and "st = 'future'" in logic
            and 'rowOrder' in logic and 'bestWeekday' in logic and 'recent' in logic and 'hasRecord' in logic):
        ok('logic.js: habitDetail(12주 84칸 · future/off/done/miss · rowOrder · 요일별 · 최근 기록 · 빈 상태)')
    else:
        bad('logic.js habitDetail 누락')

    app_need = ['function openHabitDetail', 'function modalHabitDetail', "'habit-detail': function", "m.type === 'habitdetail'",
                'habit-stat__hit', 'habit-more', 'aria-haspopup="dialog"', '12주 잔디밭', '요일별 달성률', '최근 기록',
                '이번 달 ', '아직 완료 기록이 없어요', '오늘은 쉬는 날', '오늘 완료', '오늘 미완료', '습관 수정',
                'habit-stat__edit', 'aria-pressed', 'aria-label="\' + esc(h.habit.title) + \' 상세 보기"']
    miss_app = [x for x in app_need if x not in app]
    if not miss_app:
        ok('app.js: openHabitDetail·modalHabitDetail·habitdetail 디스패치·habit-detail 액션·habit-stat__hit/habit-more(aria-label·44px)·머리/요약/잔디밭/요일/최근 기록/빈 상태')
    else:
        bad('app.js 누락: %s' % miss_app)

    block = css[css.find('1.20.0: 습관 상세'):]
    css_need = ['1.20.0: 습관 상세', '.habit-item', '.habit-more', '.habit-stat__hit', 'min-height: var(--tap)',
                '.hd-grass', '.hd-grass__grid', 'grid-template-columns: repeat(12, minmax(0, 1fr))', 'grid-template-rows: repeat(7, 1fr)',
                'grid-auto-flow: column', '.hd-cell.is-done', '.hd-cell.is-miss', '.hd-cell.is-off', 'border: 1px dashed',
                '.hd-cell.is-future', 'border: 1px dotted', '.hd-cell.is-today', 'outline: 2px solid var(--brand-ink)',
                '.hd-legend', '.hd-wd', 'grid-template-columns: repeat(7, minmax(0, 1fr))', '.hd-recent', '.hd-empty',
                'word-break: keep-all', '@media (max-width: 360px)', '.habit-stat { grid-template-columns: minmax(0, 1fr) auto; }',
                '.hd-wd__sub { font-size: 7px']
    miss_css = [x for x in css_need if x not in block]
    if not miss_css and css.find('1.20.0: 습관 상세') > css.find('1.19.0: 주간 리포트') > 0:
        ok('style.css: 1.20.0 블록(잔디밭 12열×7행 · 완료/미완료/예정 없음(점선)/미래(점선) · 오늘 아웃라인 · 범례 · 요일 7칸 · 최근 기록 · 44px · keep-all · 360 이하 보정)')
    else:
        bad('style.css 1.20.0 블록 부족: %s' % miss_css)

    doc_path = os.path.join(ROOT, 'docs', 'v1.20.0.md')
    ref_path = os.path.join(ROOT, 'docs', 'v1.20.0-references.md')
    if os.path.exists(doc_path) and os.path.getsize(doc_path) >= 4500:
        dd = open(doc_path, encoding='utf-8').read()
        need_d = ['12주 잔디밭', 'habitDetail', 'weekStart', '요일별 달성률', '한계', 'habitLog', '모달', 'v1200test']
        if all(x in dd for x in need_d):
            ok('docs/v1.20.0.md: %.1fKB · 12주 잔디밭·habitDetail·weekStart·요일별 달성률·한계·검증 절차' % (os.path.getsize(doc_path) / 1024))
        else:
            bad('docs/v1.20.0.md 내용 부족: %s' % [x for x in need_d if x not in dd])
    else:
        bad('docs/v1.20.0.md 없음/작음')
    if os.path.exists(ref_path) and os.path.getsize(ref_path) >= 1000:
        dr = open(ref_path, encoding='utf-8').read()
        names = ['just streak', 'Habitify', 'Eudaemon', 'nevaplan', 'Streaks', 'GitHub']
        links = re.findall(r'https?://[^\s)]+', dr)
        if all(n in dr for n in names) and len(links) >= 6 and '레퍼런스' in dr:
            ok('docs/v1.20.0-references.md: 습관 앱 히트맵·통계 공개 도움말 %d곳(%s) 링크' % (len(links), ', '.join(names)))
        else:
            bad('docs/v1.20.0-references.md 내용 부족 (links %d)' % len(links))
    else:
        bad('docs/v1.20.0-references.md 없음/작음')

    if ('1.20.0' in readme and 'docs/v1.20.0.md' in readme and 'v1.20.0-references.md' in readme
            and 'v1200test.py' in readme and 'verify_live_v1200.py' in readme
            and 'docs/v1.19.0.md' in readme and 'v1.19.0-references.md' in readme and '12주 잔디밭' in readme):
        ok('README.md: 1.20.0·습관 상세(12주 잔디밭)·docs 링크·테스트 안내 반영 · 이전 문서 링크 유지')
    else:
        bad('README.md 1.20.0 반영 부족')

    if ("version: '1.30.0'" in dist and 'habitDetail' in dist and 'modalHabitDetail' in dist and 'hd-grass' in dist
            and 'habit-detail' in dist and 'habit-stat__hit' in dist and 'hd-wd' in dist):
        ok('dist 단일 파일 1.22.0: 습관 상세(habitDetail·모달·잔디밭·요일·행 버튼) 코드·스타일 포함')
    else:
        bad('dist 에 1.30.0 습관 상세가 없음')
    dkb = os.path.getsize(dist_path) / 1024
    duri = len(re.findall(r'data:image/(?:webp|png|jpeg);base64,', dist))
    if duri == 93 and 2700 < dkb < 2950:
        ok('dist: %.1fKB (1.19.0 2,739.0KB 대비 %+.1fKB) · data URI %d개(그림 자산 그대로) · 2,950KB 미만' % (dkb, dkb - 2739.0, duri))
    else:
        bad('dist 용량/데이터URI 이상: %.1fKB · %d개' % (dkb, duri))


# ── 2. 로직 검증 ────────────────────────────────────────────────────────────
LOGIC_JS = r"""() => {
  const out = {};
  const L = ND.Logic;
  const T = L.todayKey();
  function base() { const s = ND.createState(); s.onboarded = true; return s; }
  function mk(s, title, days, createdKey) {
    const h = L.saveHabit(s, {title: title, days: days, category: 'health'}).habit;
    if (createdKey) h.createdAt = createdKey + 'T00:00:00.000Z';
    return h;
  }
  function setLog(s, h, k, v) { s.habitLog[L.habitKey(h.id, k)] = {done: !!v, doneAt: v ? k + 'T08:00:00.000Z' : null}; }

  /* 0) 빈 상태 · 읽기 전용 */
  const e0 = base();
  const h0 = mk(e0, '물 마시기', [1,2,3,4,5,6,0], T);
  const snap0 = JSON.stringify(e0);
  const d0 = L.habitDetail(e0, h0, T);
  out.empty = {today: T, hasRecord: d0.hasRecord, empty: d0.empty, totalDone: d0.totalDone, streak: d0.streak, best: d0.bestStreak,
    last30: d0.last30, recentLen: d0.recent.length, cells: d0.grid.cells.length,
    counts: d0.grid.counts, doneCell: d0.grid.cells.filter(c => c.state === 'done').length,
    todayCell: d0.grid.cells.filter(c => c.today)[0],
    wdTarget: d0.weekday.map(w => w.isTarget), wdHas: d0.weekday.map(w => w.has), wdPct: d0.weekday.map(w => w.pct),
    bestWeekday: d0.bestWeekday, same: JSON.stringify(e0) === snap0,
    futureAllAfterToday: d0.grid.cells.filter(c => c.state === 'future').every(c => c.key > T),
    firstWeekdayOk: d0.grid.cells[0].wd === L.weekdayOf(d0.grid.first), daysLabel: d0.daysLabel,
    scheduledToday: d0.scheduledToday, doneToday: d0.doneToday, restToday: d0.restToday,
    first: d0.grid.first, last: d0.grid.last, expectFirst: L.addDays(L.startOfWeek(T, 1), -77), expectLast: L.addDays(L.startOfWeek(T, 1), 6),
    rowOrder: d0.grid.rowOrder};

  /* 1) 12주 잔디밭 · 연속 · 요일별 (평일 습관, 90일 전 생성) */
  const s = base();
  const h = mk(s, '아침 스트레칭', [1,2,3,4,5], L.addDays(T, -90));
  const ws = L.startOfWeek(T, 1), first = L.addDays(ws, -77);
  const sched = [];
  for (let i = 0; i < 84; i++) { const k = L.addDays(first, i); if (k <= T && h.days.indexOf(L.weekdayOf(k)) >= 0) sched.push(k); }
  const m = sched.length;
  sched.forEach((k, i) => setLog(s, h, k, (i >= m - 6) || (i >= m - 10 && i <= m - 8)));
  const snap1 = JSON.stringify(s);
  /* 기대값 — habitDetail 없이 직접 계산 */
  function doneOf2(k) { const r = s.habitLog[L.habitKey(h.id, k)]; return !!(r && r.done); }
  function schedOf2(k) { return k >= L.keyOf(new Date(h.createdAt)) && h.days.indexOf(L.weekdayOf(k)) >= 0; }
  let e30s = 0, e30d = 0;
  for (let i = 29; i >= 0; i--) { const k = L.addDays(T, -i); if (schedOf2(k)) { e30s++; if (doneOf2(k)) e30d++; } }
  let ems = 0, emd = 0; const mf = L.startOfMonth(T), mt = L.endOfMonth(T);
  for (let k = mf; k <= mt; k = L.addDays(k, 1)) { if (schedOf2(k)) { ems++; if (doneOf2(k)) emd++; } }
  let ecur = 0, eg = 0, ed = T; const eck = L.keyOf(new Date(h.createdAt));
  while (ed >= eck && eg < 400) { if (schedOf2(ed)) { if (doneOf2(ed)) ecur++; else break; } ed = L.addDays(ed, -1); eg++; }
  let ebest = 0, erun = 0; ed = eck; eg = 0;
  while (ed <= T && eg < 500) { if (schedOf2(ed)) { if (doneOf2(ed)) { erun++; if (erun > ebest) ebest = erun; } else if (ed !== T) erun = 0; } ed = L.addDays(ed, 1); eg++; }
  const d = L.habitDetail(s, h, T);
  const cells = d.grid.cells;
  out.main = {
    exp: {streak: ecur, best: ebest, last30: {s: e30s, d: e30d}, month: {s: ems, d: emd}},
    n: cells.length, cols: new Set(cells.map(c => c.col)).size, rows: new Set(cells.map(c => c.row)).size,
    col0: cells.filter(c => c.col === 0).length, col11: cells.filter(c => c.col === 11).length,
    keysContiguous: cells.every((c, i) => c.key === L.addDays(first, i)),
    rowWdMatch: cells.every(c => c.wd === d.grid.rowOrder[c.row]),
    first: d.grid.first, last: d.grid.last, today: d.grid.today,
    counts: d.grid.counts, stateSum: d.grid.counts.done + d.grid.counts.miss + d.grid.counts.off + d.grid.counts.future,
    futureAllAfterToday: cells.filter(c => c.state === 'future').every(c => c.key > T),
    pastNoneFuture: cells.filter(c => c.key <= T).every(c => c.state !== 'future'),
    todayCellState: cells.filter(c => c.today)[0].state,
    todayCellIsLastPast: cells.filter(c => c.today)[0].key === T && cells.filter(c => c.today)[0].col === 11,
    offIsNonTarget: cells.filter(c => c.state === 'off').every(c => h.days.indexOf(c.wd) < 0),
    doneIsTarget: cells.filter(c => c.state === 'done').every(c => h.days.indexOf(c.wd) >= 0),
    streak: d.streak, best: d.bestStreak, last30: d.last30, month: d.month,
    totalDone: d.totalDone, hasRecord: d.hasRecord,
    weekday: d.weekday.map(w => ({wd: w.wd, label: w.label, isTarget: w.isTarget, has: w.has, scheduled: w.scheduled, done: w.done, pct: w.pct, rate: w.rate})),
    bestWeekday: d.bestWeekday && {wd: d.bestWeekday.wd, label: d.bestWeekday.label, pct: d.bestWeekday.pct},
    wdSchedSum: d.weekday.reduce((a, w) => a + w.scheduled, 0), wdDoneSum: d.weekday.reduce((a, w) => a + w.done, 0),
    recent: d.recent.map(r => ({key: r.key, done: r.done, isToday: r.isToday, wd: r.wd})),
    recentLen: d.recent.length, same: JSON.stringify(s) === snap1,
    scheduledToday: d.scheduledToday, doneToday: d.doneToday, restToday: d.restToday,
    daysLabel: d.daysLabel, category: d.category
  };

  /* 2) 주 시작 요일 설정 — 일요일 시작 */
  const s2 = JSON.parse(snap1); s2.settings.weekStart = 0;
  const h2 = s2.habits[0];
  const dW0 = L.habitDetail(s2, h2, T);
  const c0 = dW0.grid.cells;
  out.ws0 = {ws: dW0.grid.weekStart, first: dW0.grid.first, last: dW0.grid.last,
    expectFirst: L.addDays(L.startOfWeek(T, 0), -77), expectLast: L.addDays(L.startOfWeek(T, 0), 6),
    rowOrder: dW0.grid.rowOrder, rowLabels: dW0.grid.rowOrder.map(w => ND.WEEKDAYS[w]),
    c0wd: c0[0].wd, c83wd: c0[83].wd, todayRow: c0.filter(c => c.today)[0].row, todayWd: c0.filter(c => c.today)[0].wd,
    expectTodayRow: (L.weekdayOf(T) - 0 + 7) % 7,
    sameToday: c0.filter(c => c.today)[0].key === T, n: c0.length,
    counts: dW0.grid.counts, future: dW0.grid.cells.filter(c => c.state === 'future').length};
  const dW1 = L.habitDetail(s, h, T);
  out.wsDiff = {firstDiff: dW0.grid.first !== dW1.grid.first, rowDiff: JSON.stringify(dW0.grid.rowOrder) !== JSON.stringify(dW1.grid.rowOrder)};

  /* 3) 최근 생성 습관 — 생성 전 날은 예정 없음(off) · 최근 기록은 생성일까지 */
  const s3 = base();
  const h3 = mk(s3, '새 습관', [1,3,5], L.addDays(T, -9));
  for (let i = 9; i >= 0; i--) { const k = L.addDays(T, -i); if (h3.days.indexOf(L.weekdayOf(k)) >= 0) { if (i >= 4) setLog(s3, h3, k, true); } }
  const d3 = L.habitDetail(s3, h3, T);
  out.recentHabit = {created: d3.createdKey, first: d3.grid.first,
    beforeCreatedOff: d3.grid.cells.filter(c => c.key < d3.createdKey).every(c => c.state === 'off' || c.state === 'future'),
    cellsBefore: d3.grid.cells.filter(c => c.key < d3.createdKey).length,
    offCount: d3.grid.counts.off, done: d3.grid.counts.done, miss: d3.grid.counts.miss,
    recentAllAfterCreated: d3.recent.every(r => r.key >= d3.createdKey), recentLen: d3.recent.length,
    wdNone: d3.weekday.filter(w => w.isTarget && !w.has).length, wdHas: d3.weekday.filter(w => w.has).map(w => w.wd),
    streak: d3.streak, best: d3.bestStreak, hasRecord: d3.hasRecord};

  /* 4) 기존 습관 호환 — createdAt 없는 습관(요일 정보 없음 → Storage가 매일로 채움) */
  const s4 = base();
  s4.habits.push({id: 'old1', title: '예전 습관', category: 'health', days: [0,1,2,3,4,5,6], archived: false});
  setLog(s4, s4.habits[0], T, true);
  setLog(s4, s4.habits[0], L.addDays(T, -1), true);
  const d4 = L.habitDetail(s4, s4.habits[0], T);
  out.legacy = {created: d4.createdKey, cells: d4.grid.cells.length, counts: d4.grid.counts,
    firstState: d4.grid.cells[0].state, today: d4.doneToday, streak: d4.streak, best: d4.bestStreak,
    recent: d4.recent.length, daysLabel: d4.daysLabel, hasRecord: d4.hasRecord,
    allScheduled: d4.grid.cells.filter(c => c.key <= T).every(c => c.state === 'done' || c.state === 'miss')};

  /* 5) 최근 기록 최대 10개 · 오늘 완료 여부 */
  const s5 = base();
  const h5 = mk(s5, '매일 독서', [0,1,2,3,4,5,6], L.addDays(T, -40));
  for (let i = 0; i < 30; i++) setLog(s5, h5, L.addDays(T, -i), i % 2 === 0);
  const d5 = L.habitDetail(s5, h5, T);
  out.recentCap = {len: d5.recent.length, firstToday: d5.recent[0].key === T, firstDone: d5.recent[0].done,
    allDaily: d5.recent.every((r, i) => r.key === L.addDays(T, -i)), doneCount: d5.recent.filter(r => r.done).length,
    onesDone: d5.recent.filter(r => r.done).every((r, i) => (L.diffDays(T, r.key) % 2 === 0))};

  /* 6) 오늘이 목표 요일이 아닌 습관 — 오늘 칸은 off+is-today, 최근 기록 첫 줄은 지난 목표 요일 */
  const s6 = base();
  const h6 = mk(s6, '화목 운동', [2,4], L.addDays(T, -30));
  const d6 = L.habitDetail(s6, h6, T);
  const todayC = d6.grid.cells.filter(c => c.today)[0];
  out.restToday = {scheduledToday: d6.scheduledToday, restToday: d6.restToday, doneToday: d6.doneToday,
    todayState: todayC.state, todayFlag: todayC.today, recentFirstIsToday: d6.recent.length ? d6.recent[0].isToday : null,
    recentFirstWd: d6.recent.length ? d6.recent[0].wd : null, recentFirstKey: d6.recent.length ? d6.recent[0].key : null,
    recentFirstIsTarget: d6.recent.every(r => h6.days.indexOf(r.wd) >= 0), wd0: d6.weekday[6].wd, wd6: d6.weekday[5].wd,
    scheduledTodayExpected: h6.days.indexOf(L.weekdayOf(T)) >= 0};

  /* 7) 요일별 모수 — 목표 요일이 아닌 요일은 scheduled 0/has false/pct null */
  const s7 = base();
  const h7 = mk(s7, '월수금 근력', [1,3,5], L.addDays(T, -80));
  for (let i = 0; i < 80; i++) { const k = L.addDays(T, -i); if (h7.days.indexOf(L.weekdayOf(k)) >= 0) setLog(s7, h7, k, k === T || L.diffDays(T, k) % 3 === 0); }
  const d7 = L.habitDetail(s7, h7, T);
  out.wdTarget = {targets: d7.weekday.map(w => w.isTarget), order: d7.weekday.map(w => w.wd), labels: d7.weekday.map(w => w.label),
    nonTargetZero: d7.weekday.filter(w => !w.isTarget).every(w => w.scheduled === 0 && w.done === 0 && !w.has && w.pct === null),
    targetHas: d7.weekday.filter(w => w.isTarget).every(w => w.has && w.scheduled >= 10 && w.scheduled <= 12),
    sumSched: d7.weekday.reduce((a, w) => a + w.scheduled, 0), gridSched: d7.grid.counts.done + d7.grid.counts.miss,
    sumDone: d7.weekday.reduce((a, w) => a + w.done, 0), gridDone: d7.grid.counts.done,
    pctMatch: d7.weekday.filter(w => w.has).every(w => w.pct === Math.round(w.done / w.scheduled * 100))};

  return out;
}"""


def logic_checks(page):
    print('· 2. 로직 (habitDetail — 12주 잔디밭 · 요일별 · 연속 · 최근 기록)')
    r = page.evaluate(LOGIC_JS)

    e = r['empty']
    if (not e['hasRecord'] and e['empty'] and e['totalDone'] == 0 and e['streak'] == 0 and e['best'] == 0
            and e['last30']['scheduled'] >= 1 and e['last30']['pct'] == 0 and e['recentLen'] == 1 and e['cells'] == 84
            and e['counts']['done'] == 0 and e['counts']['miss'] == e['counts']['done'] + e['counts']['miss']
            and e['todayCell']['state'] == 'miss' and e['todayCell']['today']
            and e['wdTarget'] == [True, True, True, True, True, True, True] and e['bestWeekday'] is None
            and e['same'] and e['futureAllAfterToday'] and e['firstWeekdayOk']
            and e['daysLabel'] == '매일' and e['scheduledToday'] and not e['doneToday'] and not e['restToday']
            and e['first'] == e['expectFirst'] and e['last'] == e['expectLast']
            and e['rowOrder'] == [1, 2, 3, 4, 5, 6, 0]):
        ok('빈 상태(오늘 생성·기록 없음): 84칸 · 완료 0 · 오늘 칸 miss · 현재/최고 0 · 최근 30일 0%% · 최근 기록 1개(오늘) · 월~일 모든 요일 목표 · 상태 불변')
    else:
        bad('빈 상태 계산 이상: %s' % e)

    m = r['main']
    if (m['n'] == 84 and m['cols'] == 12 and m['rows'] == 7 and m['col0'] == 7 and m['col11'] == 7
            and m['keysContiguous'] and m['rowWdMatch'] and m['stateSum'] == 84
            and m['first'] == e['expectFirst'] and m['last'] == e['expectLast'] and m['today'] == e['today']
            and m['futureAllAfterToday'] and m['pastNoneFuture'] and m['todayCellState'] == 'done'
            and m['todayCellIsLastPast'] and m['offIsNonTarget'] and m['doneIsTarget']
            and m['same'] and m['scheduledToday'] and m['doneToday'] and not m['restToday']
            and m['daysLabel'] == '평일' and m['category'] == 'health'):
        ok('12주 잔디밭: 84칸 = 12열×7행(DOM 열 우선) · 키 연속(%s~%s) · 행=주 시작 요일 순서(월~일) · 완료 %d·미완료 %d·예정 없음 %d·미래 %d · 오늘 칸 완료·마지막 과거 칸 · 예정 없음=비목표 요일 · 상태 불변'
           % (m['first'], m['last'], m['counts']['done'], m['counts']['miss'], m['counts']['off'], m['counts']['future']))
    else:
        bad('잔디밭 계산 이상: %s' % {k: m[k] for k in ('n', 'cols', 'rows', 'col0', 'col11', 'keysContiguous', 'rowWdMatch', 'counts', 'first', 'last', 'today', 'todayCellState', 'offIsNonTarget', 'doneIsTarget', 'same')})
    ex = m['exp']
    if m['streak'] == ex['streak'] == 6 and m['best'] == ex['best'] == 6 and m['bestWeekday']:
        ok('연속 계산: 현재 %d일(오늘 포함 최근 6번 목표일 연속) · 최고 %d일(앞선 3일 연속은 더 짧음) — 직접 계산과 일치 · 가장 잘 지킨 요일 %s요일 %d%%'
           % (m['streak'], m['best'], m['bestWeekday']['label'] if m['bestWeekday'] else '-', m['bestWeekday']['pct'] if m['bestWeekday'] else 0))
    else:
        bad('연속 계산 이상: streak %s(exp %s) best %s(exp %s) bestWeekday %s' % (m['streak'], ex['streak'], m['best'], ex['best'], m['bestWeekday']))

    w = m['weekday']
    order_ok = [x['wd'] for x in w] == [1, 2, 3, 4, 5, 6, 0] and [x['label'] for x in w] == ['월', '화', '수', '목', '금', '토', '일']
    target_ok = all(x['isTarget'] for x in w[:5]) and not w[5]['isTarget'] and not w[6]['isTarget']
    non_ok = all(w[i]['scheduled'] == 0 and w[i]['done'] == 0 and not w[i]['has'] and w[i]['pct'] is None for i in (5, 6))
    sum_ok = m['wdSchedSum'] == m['counts']['done'] + m['counts']['miss'] and m['wdDoneSum'] == m['counts']['done']
    pct_ok = all(x['pct'] == round(x['done'] / x['scheduled'] * 100) for x in w if x['has'])
    if order_ok and target_ok and non_ok and sum_ok and pct_ok and w[0]['scheduled'] == 12 and w[1]['scheduled'] == 11:
        ok('요일별 달성률: 월~일 7칸 순서 · 평일만 목표 · 토·일은 모수 0(– · 쉬는 날) · 모수 합=잔디밭 완료+미완료(%d) · 완료 합=잔디밭 완료(%d) · 월 12회/화~금 11회(이번 주 미래 칸 제외) · 비율 반올림 일치'
           % (m['wdSchedSum'], m['wdDoneSum']))
    else:
        bad('요일별 달성률 이상: order=%s target=%s non=%s sum=%s/%s pct=%s w=%s' % (order_ok, target_ok, non_ok, m['wdSchedSum'], m['wdDoneSum'], pct_ok, w))

    if (m['last30']['scheduled'] == ex['last30']['s'] and m['last30']['done'] == ex['last30']['d']
            and m['last30']['pct'] == (round(ex['last30']['d'] / ex['last30']['s'] * 100) if ex['last30']['s'] else None)
            and 20 <= m['last30']['scheduled'] <= 22
            and m['month']['scheduled'] == ex['month']['s'] and m['month']['done'] == ex['month']['d']):
        ok('최근 30일 달성률: %d/%d회 = %d%% (기간 %s~%s) · 이번 달 %d/%d회 · 전체 완료 %d회 — 직접 계산과 일치'
           % (m['last30']['done'], m['last30']['scheduled'], m['last30']['pct'], m['last30']['from'], m['last30']['to'], m['month']['done'], m['month']['scheduled'], m['totalDone']))
    else:
        bad('최근 30일/이번 달 계산 이상: %s / %s / exp %s' % (m['last30'], m['month'], ex))

    if (m['recentLen'] == 10 and m['recent'][0]['isToday'] and m['recent'][0]['done'] and m['recent'][0]['key'] == e['today']
            and all(x['done'] == (i != 6) for i, x in enumerate(m['recent']))
            and all(m['recent'][i]['key'] > m['recent'][i + 1]['key'] for i in range(9))
            and all(x['wd'] in (1, 2, 3, 4, 5) for x in m['recent'])):
        ok('최근 기록: 목표 요일만 최대 10개(최신순) · 오늘 완료 · 최근 6개 완료 → 7번째 미완료 → 이후 완료 3개')
    else:
        bad('최근 기록 이상: %s' % m['recent'])

    w0 = r['ws0']
    if (w0['ws'] == 0 and w0['first'] == w0['expectFirst'] and w0['last'] == w0['expectLast']
            and w0['rowOrder'] == [0, 1, 2, 3, 4, 5, 6] and w0['rowLabels'][0] == '일' and w0['rowLabels'][6] == '토'
            and w0['c0wd'] == 0 and w0['c83wd'] == 6 and w0['todayRow'] == w0['expectTodayRow'] and w0['sameToday']
            and w0['n'] == 84 and w0['future'] == (6 - w0['expectTodayRow'])
            and r['wsDiff']['firstDiff'] and r['wsDiff']['rowDiff']):
        ok('주 시작 요일 설정: 월요일 시작(%s~%s) vs 일요일 시작(%s~%s) · 행 순서 일~토 · 오늘 행 위치 %d · 미래 칸 %d개'
           % (m['first'], m['last'], w0['first'], w0['last'], w0['todayRow'], w0['future']))
    else:
        bad('주 시작 요일 계산 이상: %s / %s' % (w0, r['wsDiff']))

    r3 = r['recentHabit']
    if (r3['created'] and r3['beforeCreatedOff'] and r3['cellsBefore'] >= 60 and r3['done'] == 2 and r3['miss'] == 2
            and r3['recentAllAfterCreated'] and r3['recentLen'] == 4 and r3['wdNone'] >= 0
            and r3['hasRecord'] and r3['streak'] == 0 and r3['best'] == 2 and r3['wdHas'] == [1, 3, 5]):
        ok('최근 생성 습관(9일 전): 생성 전 %d칸 예정 없음 · 최근 기록은 생성일 이후만 · 목표 요일만 비율' % r3['cellsBefore'])
    else:
        bad('최근 생성 습관 계산 이상: %s' % r3)

    r4 = r['legacy']
    if (r4['created'] is None and r4['cells'] == 84 and r4['today'] and r4['streak'] == 1 and r4['best'] == 1
            and r4['daysLabel'] == '매일' and r4['hasRecord'] and r4['allScheduled'] and r4['recent'] == 10
            and r4['counts']['done'] == 2 and r4['counts']['off'] == 0
            and r4['counts']['done'] + r4['counts']['miss'] + r4['counts']['off'] + r4['counts']['future'] == 84):
        ok('기존 습관 호환(createdAt 없음): 84칸 · 과거 칸 모두 완료/미완료(예정 없음 0) · 오늘 완료 · 기존 habitStreak 그대로 연속 1일 · 최근 기록 10개')
    else:
        bad('기존 습관 호환 이상: %s' % r4)

    r5 = r['recentCap']
    if r5['len'] == 10 and r5['firstToday'] and r5['firstDone'] and r5['allDaily'] and r5['doneCount'] == 5 and r5['onesDone']:
        ok('최근 기록 상한: 매일 습관도 10개까지 · 오늘부터 하루씩 · 완료 표시가 기록(done)과 일치')
    else:
        bad('최근 기록 상한 이상: %s' % r5)

    r6 = r['restToday']
    if (r6['scheduledToday'] == r6['scheduledTodayExpected'] and r6['restToday'] == (not r6['scheduledTodayExpected'])
            and r6['todayState'] == ('off' if not r6['scheduledTodayExpected'] else r6['todayState']) and r6['todayFlag']
            and r6['recentFirstIsTarget'] and (r6['scheduledTodayExpected'] or r6['recentFirstIsToday'] is False)
            and r6['wd0'] == 0 and r6['wd6'] == 6):
        ok('오늘 비목표 요일(화목 습관): 오늘 칸 %s+오늘 표시 · 최근 기록은 목표 요일만(오늘 아님) · 요일 순서 월~일'
           % r6['todayState'])
    else:
        bad('오늘 비목표 요일 계산 이상: %s' % r6)

    r7 = r['wdTarget']
    if (r7['targets'] == [True, False, True, False, True, False, False] and r7['order'] == [1, 2, 3, 4, 5, 6, 0]
            and r7['labels'] == ['월', '화', '수', '목', '금', '토', '일'] and r7['nonTargetZero'] and r7['targetHas']
            and r7['sumSched'] == r7['gridSched'] and r7['sumDone'] == r7['gridDone'] and r7['pctMatch']):
        ok('요일별 모수(월수금 습관): 목표 요일만 모수(각 10~12회) · 비목표 요일 0/– · 합계 잔디밭과 일치(%d회)' % r7['sumSched'])
    else:
        bad('요일별 모수 이상: %s' % r7)


# ── 3. 화면 검증 ────────────────────────────────────────────────────────────
DETAIL_JS = r"""() => {
  const st = ND.App.getState();
  const L = ND.Logic, T = L.todayKey();
  const h = L.habitById(st, window.__main.hId);
  const d = L.habitDetail(st, h, T);
  const root = document.getElementById('habit-detail');
  const grid = document.getElementById('habit-grass-grid');
  const cells = Array.from(grid.querySelectorAll('.hd-cell'));
  const cs = sel => { const el = grid.querySelector(sel); if (!el) return null; const c = getComputedStyle(el); const r = el.getBoundingClientRect(); return {bg: c.backgroundColor, border: c.borderStyle, bw: c.borderWidth, bc: c.borderColor, op: c.opacity, w: Math.round(r.width * 10) / 10, h: Math.round(r.height * 10) / 10}; };
  const todayEl = grid.querySelector('.hd-cell.is-today');
  const tc = todayEl ? getComputedStyle(todayEl) : null;
  const wd = Array.from(document.querySelectorAll('.hd-wd__cell')).map(x => ({
    wd: x.getAttribute('data-wd'), target: x.getAttribute('data-target'), rate: x.getAttribute('data-rate'),
    cls: x.className, day: x.querySelector('.hd-wd__day').textContent, pct: x.querySelector('.hd-wd__pct').textContent,
    sub: x.querySelector('.hd-wd__sub').textContent, sw: x.scrollWidth, cw: x.clientWidth }));
  const recent = Array.from(document.querySelectorAll('.hd-recent__item')).map(x => ({key: x.getAttribute('data-key'), done: x.getAttribute('data-done'), cls: x.className, txt: x.textContent.replace(/\s+/g, ' ').trim()}));
  const gs = getComputedStyle(grid);
  return {
    modal: ND.App.ui.modal && ND.App.ui.modal.type, hasRoot: !!root,
    title: (document.querySelector('#modal-title') || {}).textContent,
    sub: (document.querySelector('.modal__sub') || {}).textContent,
    headTitle: (document.querySelector('.hd-head__title') || {}).textContent,
    cat: (document.querySelector('#habit-tag-cat') || {}).textContent,
    days: (document.querySelector('#habit-tag-days') || {}).textContent,
    todayChip: (document.querySelector('#habit-today') || {}).textContent,
    todayCls: (document.querySelector('#habit-today') || {}).className,
    emptyBanner: !!document.getElementById('habit-detail-empty'),
    sum: Array.from(document.querySelectorAll('.hd-sum__item')).map(x => ({label: x.querySelector('.hd-sum__label').textContent, value: x.querySelector('.hd-sum__value').textContent, sub: x.querySelector('.hd-sum__sub').textContent})),
    cells: cells.length, cols: gs.gridTemplateColumns.split(' ').length, rows: gs.gridTemplateRows.split(' ').length,
    colW: grid.querySelectorAll('.hd-cell')[0].getBoundingClientRect().width,
    rowLabels: Array.from(document.querySelectorAll('.hd-grass__wd')).map(x => x.textContent),
    states: ['done', 'miss', 'off', 'future'].map(k => grid.querySelectorAll('.hd-cell.is-' + k).length),
    doneCell: cs('.hd-cell.is-done'), missCell: cs('.hd-cell.is-miss'), offCell: cs('.hd-cell.is-off'), futureCell: cs('.hd-cell.is-future'),
    todayCell: todayEl ? {key: todayEl.getAttribute('data-key'), cls: todayEl.className, outline: tc.outlineStyle + ' ' + tc.outlineWidth, dataToday: todayEl.getAttribute('data-today')} : null,
    legend: Array.from(document.querySelectorAll('.hd-legend__item')).map(x => x.textContent.trim()),
    range: (document.getElementById('habit-grass-range') || {}).textContent,
    expectRange: (L.parseKey(d.grid.first).getMonth() + 1) + '월 ' + L.parseKey(d.grid.first).getDate() + '일 ~ ' + (L.parseKey(d.grid.today).getMonth() + 1) + '월 ' + L.parseKey(d.grid.today).getDate() + '일',
    expectFuture: 6 - ((L.weekdayOf(d.grid.today) - d.grid.weekStart + 7) % 7),
    wdTodayIdx: (L.weekdayOf(d.today) + 6) % 7, todayWd: L.weekdayOf(d.today),
    expectMonthAllDays: L.diffDays(d.today, L.endOfMonth(d.today)) + 1,
    note: (document.querySelector('#habit-grass .hd-note') || {}).textContent,
    wd: wd,
    wdNote: (document.getElementById('habit-weekday-note') || {}).textContent,
    recent: recent,
    monthNote: (document.getElementById('habit-month-count') || {}).textContent,
    recentEmpty: !!document.getElementById('habit-recent-empty'),
    foot: Array.from(document.querySelectorAll('.modal__foot .btn')).map(x => x.textContent.trim()),
    footActs: Array.from(document.querySelectorAll('.modal__foot .btn')).map(x => x.getAttribute('data-act')),
    logic: {counts: d.grid.counts, streak: d.streak, best: d.bestStreak, last30: d.last30,
      wd: d.weekday.map(w => ({wd: w.wd, isTarget: w.isTarget, has: w.has, pct: w.pct, done: w.done, scheduled: w.scheduled})),
      recent: d.recent.map(r => r.key), month: d.month, first: d.grid.first, last: d.grid.last, rowOrder: d.grid.rowOrder,
      bestWeekday: d.bestWeekday && {label: d.bestWeekday.label, pct: d.bestWeekday.pct}}
  };
}"""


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
        page.wait_for_timeout(650)
        logic_checks(page)

        # ── A. 통계 탭 「습관별 기록」 행 → 습관 상세 시트 (390)
        page.evaluate(SEED_MAIN, {})
        page.wait_for_timeout(520)
        row = page.evaluate("""() => { const sec = document.getElementById('habit-stats');
          const rows = Array.from(document.querySelectorAll('#habit-stats .habit-stat'));
          const hit = rows[0].querySelector('.habit-stat__hit'); const hr = hit.getBoundingClientRect();
          const ed = rows[0].querySelector('.habit-stat__edit'); const er = ed.getBoundingClientRect();
          return {section: !!sec, h2: sec.querySelector('.section-head h2').textContent, muted: sec.querySelector('.section-head .muted').textContent,
            rows: rows.length, tag: hit.tagName, role: hit.getAttribute('role'), act: hit.getAttribute('data-act'), id: hit.getAttribute('data-id'),
            aria: hit.getAttribute('aria-label'), popup: hit.getAttribute('aria-haspopup'), hitH: Math.round(hr.height), hitW: Math.round(hr.width),
            editH: Math.round(er.height), editAct: ed.getAttribute('data-act'), editAria: ed.getAttribute('aria-label'),
            title: hit.querySelector('.habit-stat__title').textContent.trim(), nums: hit.querySelector('.habit-stat__nums').textContent,
            seed: window.__main}; }""")
        if (row['section'] and row['h2'] == '습관별 기록' and '눌러서' in row['muted'] and row['rows'] == 3
                and row['tag'] == 'BUTTON' and row['role'] == 'button' and row['act'] == 'habit-detail'
                and row['id'] == row['seed']['hId'] and '아침 스트레칭' in row['aria'] and '상세' in row['aria']
                and row['popup'] == 'dialog' and row['hitH'] >= 44
                and row['editAct'] == 'habit-edit' and '아침 스트레칭' in row['editAria']):
            ok('통계 탭 「습관별 기록」: 행 전체가 role=button 상세 버튼(높이 %dpx · aria-label 「%s」 · aria-haspopup=dialog · data-act=habit-detail) · 수정 버튼 분리' % (row['hitH'], row['aria']))
        else:
            bad('습관별 기록 행 이상: %s' % row)

        page.evaluate("() => document.getElementById('habit-stats').scrollIntoView({block: 'start'})")
        page.wait_for_timeout(220)
        page.screenshot(path=os.path.join(OUT, 'stats-390.png'))

        state_before = page.evaluate("() => JSON.stringify(ND.App.getState())")
        page.click('.habit-stat__hit')
        page.wait_for_timeout(480)
        dt = page.evaluate(DETAIL_JS)
        seed = row['seed']
        if (dt['modal'] == 'habitdetail' and dt['hasRoot'] and dt['title'] == '습관 상세'
                and '최근 12주 잔디밭' in dt['sub'] and '요일별 달성률' in dt['sub']
                and dt['headTitle'] == '아침 스트레칭' and '건강' in dt['cat'] and '평일' in dt['days']
                and dt['todayChip'] == '오늘 완료' and 'is-done' in dt['todayCls']
                and not dt['emptyBanner']
                and [x['label'] for x in dt['sum']] == ['현재 연속', '최고 연속', '최근 30일']
                and dt['sum'][0]['value'] == '%d일' % seed['streak'] and dt['sum'][1]['value'] == '%d일' % seed['best']
                and dt['sum'][2]['value'] == ('%d%%' % seed['last30']['pct'] if seed['last30']['pct'] is not None else '–')
                and dt['foot'] == ['습관 수정', '공유 카드', '닫기'] and dt['footActs'] == ['habit-edit', 'habit-share-open', 'modal-close']):
            ok('상세 시트 머리·요약: 「습관 상세」 · 아침 스트레칭 · 🌿 건강 · 평일 · 오늘 완료 · 요약 3칸(현재 연속 %d일 · 최고 연속 %d일 · 최근 30일 %d%%) · 하단 「습관 수정」·「닫기」'
               % (seed['streak'], seed['best'], seed['last30']['pct']))
        else:
            bad('상세 시트 머리/요약 이상: %s / seed %s' % ({k: dt[k] for k in ('modal', 'title', 'sub', 'headTitle', 'cat', 'days', 'todayChip', 'todayCls', 'emptyBanner', 'sum', 'foot', 'footActs')}, seed))

        if (dt['cells'] == 84 and dt['cols'] == 12 and dt['rows'] == 7 and dt['rowLabels'] == ['월', '화', '수', '목', '금', '토', '일']
                and dt['states'] == [seed['cnt']['done'], seed['cnt']['miss'], seed['cnt']['off'], seed['cnt']['future']]
                and dt['logic']['counts']['done'] == seed['cnt']['done'] and dt['logic']['counts']['miss'] == seed['cnt']['miss']
                and dt['logic']['counts']['off'] == seed['cnt']['off'] and dt['logic']['counts']['future'] == seed['cnt']['future']
                and dt['range'] == dt['expectRange']):
            ok('잔디밭 DOM: 84칸 · 12열×7행(칸 %.1fpx) · 행 라벨 월~일 · 상태 완료 %d·미완료 %d·예정 없음 %d·미래 %d · 범위 「%s」'
               % (dt['colW'], dt['states'][0], dt['states'][1], dt['states'][2], dt['states'][3], dt['range']))
        else:
            bad('잔디밭 DOM 이상: cells %s cols %s rows %s labels %s states %s(기대 %s) range %s' % (dt['cells'], dt['cols'], dt['rows'], dt['rowLabels'], dt['states'], seed['cnt'], dt['range']))

        dc, mc, oc, fc = dt['doneCell'], dt['missCell'], dt['offCell'], dt['futureCell']
        if (dc and mc and oc and fc and dc['bg'] != mc['bg'] and dc['border'] == 'solid' and dc['op'] == '1'
                and mc['border'] == 'solid' and oc['border'] == 'dashed' and oc['bg'] == 'rgba(0, 0, 0, 0)'
                and fc['border'] == 'dotted' and float(fc['op']) < 1 and oc['border'] != fc['border']):
            ok('칸 색 구분: 완료=진한 색(%s) · 미완료=옅은 색(%s) · 예정 없음=점선(dashed, 투명) · 미래=점선(dotted, opacity %s) — 서로 다름'
               % (dc['bg'], mc['bg'], fc['op']))
        else:
            bad('칸 색 구분 이상: done %s / miss %s / off %s / future %s' % (dc, mc, oc, fc))
        if (dt['todayCell'] and dt['todayCell']['dataToday'] == '1' and 'is-today' in dt['todayCell']['cls']
                and dt['todayCell']['outline'].startswith('solid') and '2px' in dt['todayCell']['outline']
                and dt['todayCell']['key'] == seed['T'] and dt['legend'] == ['완료', '미완료', '예정 없음', '미래', '오늘']):
            ok('오늘 강조·범례: 오늘 칸 data-today=1 · is-today · outline %s · 범례 5종(완료·미완료·예정 없음·미래·오늘)' % dt['todayCell']['outline'])
        else:
            bad('오늘 강조/범례 이상: %s / %s' % (dt['todayCell'], dt['legend']))

        wd = dt['wd']
        wd_ok = (len(wd) == 7 and [x['wd'] for x in wd] == ['1', '2', '3', '4', '5', '6', '0']
                 and [x['day'] for x in wd] == ['월', '화', '수', '목', '금', '토', '일']
                 and [x['target'] for x in wd] == ['1', '1', '1', '1', '1', '0', '0']
                 and all(x['sw'] <= x['cw'] + 1 for x in wd))
        logic_wd = dt['logic']['wd']
        rates_ok = all((x['pct'].replace('%', '') == str(lw['pct']) if lw['has'] else x['pct'] == '–') for x, lw in zip(wd, logic_wd))
        if wd_ok and rates_ok and wd[5]['pct'] == '–' and wd[6]['pct'] == '–' and '쉬는 날' in wd[5]['sub'] and '쉬는 날' in wd[6]['sub']:
            ok('요일별 달성률 7칸(월~일): 목표 요일 수치 일치(월 %s · 화 %s · 수 %s · 목 %s · 금 %s) · 토·일 – 「쉬는 날」 · 칸 안 넘침 · 「%s」'
               % (wd[0]['pct'], wd[1]['pct'], wd[2]['pct'], wd[3]['pct'], wd[4]['pct'], dt['wdNote']))
        else:
            bad('요일별 달성률 UI 이상: %s / note %s / logic %s' % (wd, dt['wdNote'], logic_wd))

        if (len(dt['recent']) == 10 and dt['recent'][0]['key'] == seed['T'] and dt['recent'][0]['done'] == '1'
                and '오늘' in dt['recent'][0]['txt'] and '완료' in dt['recent'][0]['txt']
                and [r['key'] for r in dt['recent']] == seed['recent']
                and [r['done'] for r in dt['recent']] == ['0' if i == 6 else '1' for i in range(10)]
                and all('is-done' in r['cls'] if r['done'] == '1' else 'is-miss' in r['cls'] for r in dt['recent'])
                and 'is-today' in dt['recent'][0]['cls'] and '미완료' in dt['recent'][6]['txt']
                and dt['monthNote'] == '이번 달 %d/%d회' % (seed['month']['d'], seed['month']['s'])
                and not dt['recentEmpty']):
            ok('최근 기록: 10개(최신순) · 오늘 완료 강조 · 최근 6개 완료 / 7번째 미완료 / 이후 완료 3개 · 「%s」' % dt['monthNote'])
        else:
            bad('최근 기록 UI 이상: %s / month %s' % (dt['recent'][:3], dt['monthNote']))
        page.screenshot(path=os.path.join(OUT, 'detail-390.png'))
        page.evaluate("() => { const b = document.querySelector('.modal__body'); b.scrollTop = b.scrollHeight; }")
        page.wait_for_timeout(200)
        page.screenshot(path=os.path.join(OUT, 'detail-390-bottom.png'))
        page.evaluate("() => { document.querySelector('.modal__body').scrollTop = 0; }")
        page.wait_for_timeout(120)

        # 닫기 → 상태 변화 없음
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(260)
        state_after = page.evaluate("() => JSON.stringify(ND.App.getState())")
        closed = page.evaluate("() => ({modal: ND.App.ui.modal, root: document.querySelector('#modal-root').innerHTML.length})")
        if closed['modal'] is None and closed['root'] == 0 and state_before == state_after:
            ok('상세 시트 열기·닫기: 모달 닫힘 · 앱 상태(habitLog·XP·별·원장) 완전히 그대로(상태 변경 없음)')
        else:
            bad('상태 변경/닫힘 이상: modal %s root %s same %s' % (closed['modal'], closed['root'], state_before == state_after))

        # ── B. 빈 상태 습관(오늘 생성 · 기록 없음)
        page.evaluate("""() => { const rows = Array.from(document.querySelectorAll('#habit-stats .habit-stat'));
          const r = rows.find(x => x.getAttribute('data-habit-id') === window.__main.h3Id);
          r.querySelector('.habit-stat__hit').click(); }""")
        page.wait_for_timeout(420)
        em = page.evaluate(DETAIL_JS)
        if (em['modal'] == 'habitdetail' and em['headTitle'] == '물 마시기' and em['emptyBanner']
                and em['todayChip'] == '오늘 미완료' and 'is-todo' in em['todayCls']
                and '매일' in em['days']
                and em['sum'][0]['value'] == '0일' and em['sum'][1]['value'] == '0일' and em['sum'][2]['value'] == '0%'
                and em['states'] == [0, 1, 83 - em['expectFuture'], em['expectFuture']] and 'is-miss' in em['todayCell']['cls']
                and em['wd'][em['wdTodayIdx']]['pct'] == '0%' and em['wd'][em['wdTodayIdx']]['sub'] == '0/1'
                and all(w['pct'] == '–' and w['sub'] == '아직 없음' for i, w in enumerate(em['wd']) if i != em['wdTodayIdx'])
                and em['wdNote'] == '아직 완료한 목표 요일이 없어요.'
                and len(em['recent']) == 1 and '미완료' in em['recent'][0]['txt'] and '오늘' in em['recent'][0]['txt']
                and em['monthNote'] == '이번 달 0/%d회' % em['expectMonthAllDays']
                and page.evaluate("() => !!document.getElementById('habit-detail-empty') && document.getElementById('habit-detail-empty').textContent.indexOf('아직 완료 기록이 없어요') >= 0")):
            ok('빈 상태 습관(오늘 생성·기록 없음): 🌱 「아직 완료 기록이 없어요…」 배너 · 오늘 미완료 · 요약 0일/0일/0%% · 잔디밭 84칸(미래 %d · 오늘만 미완료 1 · 예정 없음 %d) · 요일별 월 0%% 0/1·나머지 – 「아직 없음」 · 최근 기록 1개(오늘·미완료) · 「%s」'
               % (em['expectFuture'], 83 - em['expectFuture'], em['monthNote']))
        else:
            bad('빈 상태 습관 UI 이상: %s' % {k: em[k] for k in ('headTitle', 'emptyBanner', 'todayChip', 'todayCls', 'days', 'sum', 'states', 'todayCell', 'wd', 'wdNote', 'recent', 'monthNote')})
        page.screenshot(path=os.path.join(OUT, 'detail-empty-390.png'))
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(240)

        # ── C. 「습관 수정」·수정 버튼 → 습관 편집 모달
        page.click('.habit-stat__hit')
        page.wait_for_timeout(380)
        page.click('.modal__foot [data-act="habit-edit"]')
        page.wait_for_timeout(360)
        edit = page.evaluate("""() => ({type: ND.App.ui.modal && ND.App.ui.modal.type, title: document.querySelector('#modal-title').textContent,
          val: (document.getElementById('h-title') || {}).value, days: Array.from(document.querySelectorAll('.opt--day.is-active')).map(x => x.getAttribute('data-day')).sort()})""")
        if edit['type'] == 'habit' and edit['title'] == '습관 수정' and edit['val'] == '아침 스트레칭' and edit['days'] == ['1', '2', '3', '4', '5']:
            ok('상세 시트 「습관 수정」 → 습관 편집 모달(이름·요일 프리필 유지)')
        else:
            bad('습관 수정 진입 이상: %s' % edit)
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(240)
        page.click('.habit-stat__edit')
        page.wait_for_timeout(320)
        edit2 = page.evaluate("() => ({type: ND.App.ui.modal && ND.App.ui.modal.type, val: (document.getElementById('h-title') || {}).value})")
        if edit2['type'] == 'habit' and edit2['val'] == '아침 스트레칭':
            ok('습관별 기록 행의 수정 버튼(연필)도 습관 편집 모달을 엶(상세 열기와 분리)')
        else:
            bad('수정 버튼 동작 이상: %s' % edit2)
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(240)

        # ── D. 홈·캘린더 습관 줄의 상세 버튼 (체크 상태 변화 없음)
        page.evaluate(SEED_MAIN, {})
        page.wait_for_timeout(480)
        page.evaluate("() => { document.querySelector('.nav-item[data-tab=\"home\"]').click(); }")
        page.wait_for_timeout(420)
        home = page.evaluate("""() => ({chips: document.querySelectorAll('.habit-chip').length, items: document.querySelectorAll('.habit-item').length,
          more: document.querySelectorAll('.habit-more').length, h: Math.round(document.querySelector('.habit-more').getBoundingClientRect().height),
          w: Math.round(document.querySelector('.habit-more').getBoundingClientRect().width), aria: document.querySelector('.habit-more').getAttribute('aria-label'),
          act: document.querySelector('.habit-more').getAttribute('data-act')})""")
        log_before = page.evaluate("() => JSON.stringify(ND.App.getState().habitLog)")
        if home['chips'] == 2 and home['items'] == 2 and home['more'] == 2 and home['h'] >= 44 and home['w'] >= 44 and '상세 보기' in home['aria'] and home['act'] == 'habit-detail':
            page.click('.habit-more')
            page.wait_for_timeout(420)
            hm = page.evaluate("() => ({type: ND.App.ui.modal && ND.App.ui.modal.type, head: (document.querySelector('.hd-head__title') || {}).textContent, today: (document.querySelector('#habit-today') || {}).textContent})")
            log_after = page.evaluate("() => JSON.stringify(ND.App.getState().habitLog)")
            if hm['type'] == 'habitdetail' and hm['head'] == '아침 스트레칭' and hm['today'] == '오늘 완료' and log_before == log_after:
                ok('홈 「오늘의 습관」 줄: 칩 옆 상세 버튼(44×44 · aria-label) → 상세 시트 · 습관 체크 상태(habitLog)는 그대로')
            else:
                bad('홈 상세 버튼 동작 이상: %s / log same %s' % (hm, log_before == log_after))
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(220)
        else:
            bad('홈 상세 버튼 이상: %s' % home)

        page.evaluate("() => { document.querySelector('.nav-item[data-tab=\"calendar\"]').click(); }")
        page.wait_for_timeout(460)
        page.evaluate("() => { const t = document.querySelector('.cal-cell.is-today'); if (t) t.click(); }")
        page.wait_for_timeout(380)
        cal = page.evaluate("""() => ({chips: document.querySelectorAll('.day-panel .habit-chip').length, more: document.querySelectorAll('.day-panel .habit-more').length,
          h: document.querySelector('.day-panel .habit-more') ? Math.round(document.querySelector('.day-panel .habit-more').getBoundingClientRect().height) : 0})""")
        if cal['chips'] == 2 and cal['more'] == 2 and cal['h'] >= 44:
            page.evaluate("() => { document.querySelector('.day-panel .habit-more').scrollIntoView({block: 'center'}); }")
            page.wait_for_timeout(180)
            page.screenshot(path=os.path.join(OUT, 'calendar-390.png'))
            log_before2 = page.evaluate("() => JSON.stringify(ND.App.getState().habitLog)")
            page.click('.day-panel .habit-more')
            page.wait_for_timeout(420)
            cm = page.evaluate("() => ({type: ND.App.ui.modal && ND.App.ui.modal.type, head: (document.querySelector('.hd-head__title') || {}).textContent})")
            log_after2 = page.evaluate("() => JSON.stringify(ND.App.getState().habitLog)")
            if cm['type'] == 'habitdetail' and cm['head'] == '아침 스트레칭' and log_before2 == log_after2:
                ok('캘린더 날짜 상세 「습관」 줄: 상세 버튼(44px) → 상세 시트 · 체크 상태 그대로')
            else:
                bad('캘린더 상세 버튼 동작 이상: %s' % cm)
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(220)
        else:
            bad('캘린더 상세 버튼 이상: %s' % cal)

        # ── E. 주 시작 요일 설정(일요일) 반영 — 실행 중 상태에서 설정 변경
        page.evaluate(SEED_MAIN, {})
        page.wait_for_timeout(420)
        page.evaluate("""() => { const st = ND.App.getState(); st.settings.weekStart = 0; ND.Storage.save(st); ND.App.setState(st);
          const nav = document.querySelector('.nav-item[data-tab="stats"]'); if (nav) nav.click(); }""")
        page.wait_for_timeout(420)
        page.click('.habit-stat__hit')
        page.wait_for_timeout(440)
        w0ui = page.evaluate("""() => { const rows = Array.from(document.querySelectorAll('.hd-grass__wd')).map(x => x.textContent);
          const grid = document.getElementById('habit-grass-grid'); const first = grid.querySelector('.hd-cell');
          const today = grid.querySelector('.hd-cell.is-today');
          const cells = Array.from(grid.querySelectorAll('.hd-cell'));
          const T = ND.Logic.todayKey(); const ws = ND.Logic.startOfWeek(T, 0);
          const expect = ND.Logic.addDays(ws, -77);
          return {rows: rows, firstKey: first.getAttribute('data-key'), expectFirst: expect,
            firstState: first.getAttribute('data-state'), todayKey: today.getAttribute('data-key'),
            todayRow: cells.indexOf(today) % 7,
            expectTodayRow: (ND.Logic.weekdayOf(T) + 7) % 7, n: cells.length,
            todayRowLabel: rows[(ND.Logic.weekdayOf(T) + 7) % 7]}; }""")
        if (w0ui['rows'] == ['일', '월', '화', '수', '목', '금', '토'] and w0ui['firstKey'] == w0ui['expectFirst']
                and w0ui['todayKey'] == seed['T'] and w0ui['todayRow'] == w0ui['expectTodayRow']
                and w0ui['todayRowLabel'] == '월' and w0ui['n'] == 84):
            ok('주 시작 일요일 설정 UI: 행 라벨 일~토 · 첫 칸 %s(일요일 시작 12주 전) · 오늘 칸은 월 행(%d번째 행) · 84칸'
               % (w0ui['firstKey'], w0ui['todayRow']))
        else:
            bad('주 시작 일요일 UI 이상: %s' % w0ui)
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(220)

        # ── F. 390 · 320 레이아웃
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.wait_for_timeout(280)
            page.evaluate(SEED_MAIN, {})
            page.wait_for_timeout(440)
            page.evaluate("() => document.getElementById('habit-stats').scrollIntoView({block: 'start'})")
            page.wait_for_timeout(220)
            c0 = page.evaluate(CLIP_CHECK)
            l0 = page.evaluate(LINE_ANALYZE, '#habit-stats')
            if w == 320:
                page.screenshot(path=os.path.join(OUT, 'stats-320.png'))
            page.click('.habit-stat__hit')
            page.wait_for_timeout(460)
            c1 = page.evaluate(CLIP_CHECK)
            l1 = page.evaluate(LINE_ANALYZE, '#modal-root')
            ov = page.evaluate("""() => Array.from(document.querySelectorAll('.hd-wd__cell, .hd-wd__pct, .hd-recent__item, .hd-sum__item, .hd-legend, .hd-grass')).filter(x => x.scrollWidth > x.clientWidth + 1).map(x => String(x.className).slice(0, 30) + ':' + x.scrollWidth + '>' + x.clientWidth)""")
            if w == 320:
                page.screenshot(path=os.path.join(OUT, 'detail-320.png'))
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(240)
            # 빈 상태 습관 모달
            page.evaluate("""() => { const rows = Array.from(document.querySelectorAll('#habit-stats .habit-stat'));
              rows.find(x => x.getAttribute('data-habit-id') === window.__main.h3Id).querySelector('.habit-stat__hit').click(); }""")
            page.wait_for_timeout(440)
            c2 = page.evaluate(CLIP_CHECK)
            l2 = page.evaluate(LINE_ANALYZE, '#modal-root')
            ov2 = page.evaluate("""() => Array.from(document.querySelectorAll('.hd-wd__cell, .hd-wd__pct, .hd-sum__item, .hd-legend')).filter(x => x.scrollWidth > x.clientWidth + 1).map(x => String(x.className).slice(0, 30) + ':' + x.scrollWidth + '>' + x.clientWidth)""")
            if w == 320:
                page.screenshot(path=os.path.join(OUT, 'detail-empty-320.png'))
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(220)

            if all(c['sw'] <= c['cw'] + 1 and not c['over'] for c in (c0, c1, c2)) and not ov and not ov2:
                ok('%d×%d 넘침 0 (습관별 기록 · 상세 시트 · 빈 상태 시트 · 칸 내부 가로 넘침 0)' % (w, h))
            else:
                bad('%d×%d 넘침: %s %s %s' % (w, h, [c['over'][:2] or c['sw'] for c in (c0, c1, c2)], ov[:3], ov2[:3]))
            mids = l0['mids'] + l1['mids'] + l2['mids']
            orph = l0['orphans'] + l1['orphans'] + l2['orphans']
            if not orph and not mids:
                ok('%d×%d 고아 줄 0 · 단어 중간 줄바꿈 0 (습관별 기록 · 상세 시트 · 빈 상태 시트 · 글줄 %d개)' % (w, h, l0['blocks'] + l1['blocks'] + l2['blocks']))
            else:
                bad('%d×%d 줄바꿈 이상: %s %s' % (w, h, orph[:3], mids[:3]))

        page.set_viewport_size({'width': 390, 'height': 844})
        page.wait_for_timeout(200)

        if not errs:
            ok('콘솔 오류 0')
        else:
            bad('콘솔 오류 %d: %s' % (len(errs), errs[:3]))
        if not perrs:
            ok('페이지 오류 0')
        else:
            bad('페이지 오류: %s' % perrs[:3])
        miss = [u for u in failed if 'favicon' not in u]
        if not miss:
            ok('실패한 요청 0')
        else:
            bad('실패한 요청: %s' % miss[:3])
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
        page.evaluate(SEED_MAIN, {})
        page.wait_for_timeout(520)
        ver = page.evaluate('() => ND.APP.version')
        rows = page.evaluate("() => ({rows: document.querySelectorAll('#habit-stats .habit-stat').length, hitH: Math.round(document.querySelector('.habit-stat__hit').getBoundingClientRect().height)})")
        page.click('.habit-stat__hit')
        page.wait_for_timeout(520)
        info = page.evaluate("""() => { const grid = document.getElementById('habit-grass-grid');
          const d = ND.Logic.habitDetail(ND.App.getState(), ND.Logic.habitById(ND.App.getState(), window.__main.hId));
          return {modal: ND.App.ui.modal && ND.App.ui.modal.type, head: (document.querySelector('.hd-head__title') || {}).textContent,
            cells: grid ? grid.querySelectorAll('.hd-cell').length : 0, states: ['done','miss','off','future'].map(k => grid ? grid.querySelectorAll('.hd-cell.is-' + k).length : 0),
            sum: Array.from(document.querySelectorAll('.hd-sum__item')).map(x => x.querySelector('.hd-sum__value').textContent),
            wd: document.querySelectorAll('.hd-wd__cell').length, recent: document.querySelectorAll('.hd-recent__item').length,
            logic: d.streak + '/' + d.bestStreak + '/' + d.grid.counts.done + '/' + d.grid.counts.future,
            note: (document.getElementById('habit-weekday-note') || {}).textContent}; }""")
        if (ver == '1.30.0' and rows['rows'] == 3 and rows['hitH'] >= 44 and info['modal'] == 'habitdetail'
                and info['head'] == '아침 스트레칭' and info['cells'] == 84 and info['wd'] == 7 and info['recent'] == 10
                and info['sum'] == ['6일', '6일', info['sum'][2]] and info['logic'].startswith('6/6/') and info['note'].startswith('가장 잘 지킨 요일은')
                and not derr and not dfail):
            ok('dist 단일 파일: 버전 1.30.0 · 습관별 기록 행(44px) → 상세 시트(아침 스트레칭 · 84칸 · 요일 7칸 · 최근 10개 · 요약 %s) · 오류 0 (assets 없이)' % ', '.join(info['sum']))
        else:
            bad('dist 단일 파일 이상: %s / %s / %s / err %s %s' % (ver, rows, info, derr[:2], dfail[:2]))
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
    print('1.20.0 습관 상세(12주 잔디밭·요일별 달성률) 검증 통과 (%d개) — 1.30.0 기준' % len(checks))


if __name__ == '__main__':
    main()
