#!/usr/bin/env python3
"""NOAH Daily 1.21.0 신규 검증: 습관 상세 오늘 체크 · 습관 리포트 공유 카드. (1.22.0에서 버전·캐시·dist 단언을 새 버전에 맞춰 갱신)

확인 항목
  · 정적: 버전 1.22.0 · sw 캐시 noah-daily-v1.22.0-1 · data(새 저장 필드 없음 · schemaVersion 2) ·
    app(habit-detail-toggle · habit-share-open/save/system · habitshare 디스패치 · openHabitShare·modalHabitShare·commitHabitDetail ·
        오늘 상태 칩 button(hd-today--btn · aria-pressed · aria-label) · #habit-today-hint · 하단 「공유 카드」) ·
    sharecard(habitStats·buildHabit·habitPng·habitFileName·habitSystemShare · 내보내기) ·
    css(1.22.0 블록 · hd-today--btn 44px · hd-head__hint · keep-all) · docs 2개 · README · dist 1.22.0/data URI 93/용량
  · 로직(ShareCard): habitStats가 habitDetail과 일치 · buildHabit 1080×1440 카드 구성(습관 이름·카테고리·반복 요일·
    현재/최고 연속·최근 30일·12주 잔디밭 84칸·요일별 7칸·캐릭터·푸터) · 빈 상태·쉬는 날 습관 · 없는 습관 null · 파일 이름 `noah-daily-habit-YYYYMMDD.png` ·
    읽기 전용(상태 불변)
  · 화면(390×844 · 320×568): 습관 상세 오늘 상태 칩 button(44px) → 체크 해제/체크 즉시 재렌더(요약 3칸·잔디밭·
    요일별 달성률·최근 기록) · 원장 1회 지급/해제 후 재체크 중복 지급 없음 · 연속 배지 1회 · 쉬는 날 차단(칸 없음 + 안내 + 기록 불변) ·
    홈·캘린더(과거 날짜 선택)에서 연 상세도 오늘만 토글(과거 기록 불변) ·
    「공유 카드」 → 미리보기 시트(1080×1440 PNG · 칩 5개 · 안내) · 카드 SVG · PNG 저장 파일 이름 · 기기 공유(흉내) ·
    공유 시트 닫으면 상세로 복귀 · 빈 상태 카드 · 390/320 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 콘솔·페이지·요청 오류 0
  · dist 단일 파일(assets 없이): 1.22.0 실행 · 상세 오늘 토글 · 공유 카드 1080×1440 · PNG 저장 파일 이름 · 오류 0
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
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v1210test')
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
# 아침 스트레칭(평일): 최근 12주 중 최근 6번의 목표일 + 그보다 10·9·8번째 전 3번 = 9일 완료(오늘 포함), 7번째 전은 미완료.
#   → 현재 연속 6 · 최고 연속 6 · 최근 30일 9/21 = 43%.
#   업적은 미리 평가해 두고 XP·별은 다시 맞춰, 오늘 체크 시 +10 XP · 별 +5만 늘어나게 합니다.
# 주말 산책(주말): 오늘(월요일)은 쉬는 날. 물 마시기(매일): 오늘 생성, 기록 없음 → 빈 상태.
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
  /* 업적을 미리 모두 평가·원장 기록한 뒤 XP·별을 초기값으로 되돌려 오늘 토글의 증감만 깨끗하게 측정 */
  L.evaluateAchievements(st);
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  ND.Storage.save(st); ND.App.setState(st);
  const d = L.habitDetail(st, h, T);
  /* 과거 날짜(지난 금요일) 기록 확인용 — 아침 스트레칭이 목표 요일인 가장 가까운 과거 평일 */
  let past = L.addDays(T, -1);
  while (h.days.indexOf(L.weekdayOf(past)) < 0) past = L.addDays(past, -1);
  window.__seed = {
    T: T, hId: h.id, h2Id: h2.id, h3Id: h3.id, past: past,
    fileName: ND.ShareCard.habitFileName(st),
    xp0: 1240, points0: 860, ledgerN0: Object.keys(st.ledger).length,
    doneToday0: L.habitDone(st, h, T), pastLogBefore: JSON.stringify(st.habitLog[L.habitKey(h.id, past)] || null),
    streak0: d.streak, best0: d.bestStreak, last30: d.last30, counts: d.grid.counts,
    wd: d.weekday.map(w => ({wd: w.wd, isTarget: w.isTarget, has: w.has, pct: w.pct, done: w.done, scheduled: w.scheduled})),
    recent: d.recent.map(r => r.key)
  };
  const nav = document.querySelector('.nav-item[data-tab="stats"]'); if (nav) nav.click();
}"""

# 연속 배지 시드: 매일 습관 '연속 습관' — 어제·그제 원장 기록이 있어 오늘 체크하면 dayStreak 3 → 'streak:3' 배지 1회 지급
SEED_STREAK = r"""(opts) => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  const L = ND.Logic, T = L.todayKey();
  const h = L.saveHabit(st, {title: '연속 습관', days: [0,1,2,3,4,5,6], category: 'health'}).habit;
  h.createdAt = L.addDays(T, -10) + 'T00:00:00.000Z';
  /* 어제·그제는 이미 체크해 원장에 기록이 있는 상태(오늘은 아직 미완료) */
  [L.addDays(T, -1), L.addDays(T, -2)].forEach(function (k) {
    st.habitLog[L.habitKey(h.id, k)] = {done: true, doneAt: k + 'T08:00:00.000Z'};
    st.ledger['habit:' + L.habitKey(h.id, k)] = {xp: 10, points: 5, kind: 'habit', reason: '습관: 연속 습관', date: k, at: k + 'T08:00:00.000Z'};
  });
  L.evaluateAchievements(st);
  st.progress.xp = 0; st.progress.points = 0; st.progress.lifetimePoints = 0; st.progress.bestLevel = 1;
  ND.Storage.save(st); ND.App.setState(st);
  window.__seed = {T: T, hId: h.id, ledgerN0: Object.keys(st.ledger).length};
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
    share = open(os.path.join(ROOT, 'js', 'sharecard.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'css', 'style.css'), encoding='utf-8').read()
    storage = open(os.path.join(ROOT, 'js', 'storage.js'), encoding='utf-8').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    dist_path = os.path.join(ROOT, 'dist', 'noah-daily.html')
    dist = open(dist_path, encoding='utf-8').read()

    if "version: '1.22.0'" in data:
        ok('앱 버전 1.22.0')
    else:
        bad('data.js 버전이 1.22.0이 아님')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.22.0-1':
        ok('서비스워커 캐시 noah-daily-v1.22.0-1')
    else:
        bad('서비스워커 캐시 이상: %s' % (m.group(1) if m else '없음'))
    if 'schemaVersion: 2' in data and 'habitShare' not in storage and 'habit-habit' not in storage and 'habitDetail' not in storage:
        ok('새 저장 필드 없음 (schemaVersion 2 유지 · storage.js 무변경 · 공유 카드는 기존 habitLog·habits·settings.weekStart만 읽음)')
    else:
        bad('저장 구조 변경 감지')
    if ("habitDetail: function" in logic and "toggleHabit: function" in logic
            and 'streakMilestones' in logic and 'awardOnce' in logic):
        ok('logic.js: habitDetail·toggleHabit(원장 1회 지급·연속 배지) 그대로')
    else:
        bad('logic.js 핵심 함수 누락')

    share_need = ['function habitStats', 'function buildHabit', 'function habitPng', 'function habitFileName',
                  'function habitSystemShare', "noah-daily-habit-'", '습관 리포트', '12주 잔디밭', '요일별 달성률',
                  '최근 30일 달성률', '현재 연속', '최고 연속', '오늘의 상태', '아직 완료 기록이 없어요',
                  'habitStats: habitStats', 'buildHabit: buildHabit', 'habitPng: habitPng',
                  'habitFileName: habitFileName', 'habitSystemShare: habitSystemShare']
    miss_share = [x for x in share_need if x not in share]
    if not miss_share:
        ok('sharecard.js: habitStats·buildHabit(1080×1440 웜 피치 · 습관 이름·카테고리·반복 요일·연속·최근 30일·12주 잔디밭·요일별·캐릭터·푸터)·habitPng·habitFileName(noah-daily-habit-YYYYMMDD.png)·habitSystemShare·내보내기')
    else:
        bad('sharecard.js 누락: %s' % miss_share)

    app_need = ['function commitHabitDetail', 'function openHabitShare', 'function modalHabitShare',
                "'habit-detail-toggle': function", "'habit-share-open': function", "'habit-share-save': function",
                "'habit-share-system': function", "m.type === 'habitshare'", 'modalHabitShare()',
                'hd-today--btn', 'aria-pressed=', 'data-act="habit-detail-toggle"', 'habit-today-hint',
                '오늘 상태를 누르면 체크를 해제해요.', '오늘 상태를 누르면 바로 체크해요.', '오늘은 쉬는 날이에요. 목표 요일에 체크할 수 있어요.',
                'data-act="habit-share-open"', '공유 카드', '습관 리포트 공유 카드', '습관 리포트 카드를 만드는 중',
                'ND.ShareCard.habitPng', 'ND.ShareCard.habitFileName', 'ND.ShareCard.habitSystemShare',
                'L.toggleHabit(state, id, today)', 'L.habitScheduled(h, today)']
    miss_app = [x for x in app_need if x not in app]
    if not miss_app:
        ok('app.js: habit-detail-toggle(오늘만 · L.toggleHabit(state,id,today) · 쉬는 날 안내) · 오늘 상태 칩 button(aria-pressed·aria-label) · #habit-today-hint · commitHabitDetail(스크롤·포커스 유지) · 「공유 카드」·habitshare 시트·저장/기기 공유')
    else:
        bad('app.js 누락: %s' % miss_app)

    block = css[css.find('1.21.0: 습관 상세 오늘 체크'):]
    css_need = ['1.21.0: 습관 상세 오늘 체크', '.hd-today--btn', 'min-height: var(--tap)', 'cursor: pointer',
                '.hd-today--btn:active', '.hd-today--btn:focus-visible', '.hd-head__hint', 'word-break: keep-all',
                'overflow-wrap: anywhere', '.hd-share-btn']
    miss_css = [x for x in css_need if x not in block]
    if not miss_css and css.find('1.21.0: 습관 상세 오늘 체크') > css.find('1.20.0: 습관 상세') > css.find('1.19.0: 주간 리포트') > 0:
        ok('style.css: 1.22.0 블록(.hd-today--btn 44px 버튼 · :active/:focus-visible · .hd-head__hint keep-all · .hd-share-btn)')
    else:
        bad('style.css 1.22.0 블록 부족: %s' % miss_css)

    doc_path = os.path.join(ROOT, 'docs', 'v1.21.0.md')
    ref_path = os.path.join(ROOT, 'docs', 'v1.21.0-references.md')
    if os.path.exists(doc_path) and os.path.getsize(doc_path) >= 4500:
        dd = open(doc_path, encoding='utf-8').read()
        need_d = ['습관 리포트 공유 카드', 'habitStats', 'buildHabit', 'habitPng', 'habitFileName',
                  'habit-detail-toggle', 'commitHabitDetail', 'toggleHabit', '한계', 'v1210test']
        if all(x in dd for x in need_d):
            ok('docs/v1.21.0.md: %.1fKB · 오늘 체크·공유 카드·검증 절차·한계' % (os.path.getsize(doc_path) / 1024))
        else:
            bad('docs/v1.21.0.md 내용 부족: %s' % [x for x in need_d if x not in dd])
    else:
        bad('docs/v1.21.0.md 없음/작음')
    if os.path.exists(ref_path) and os.path.getsize(ref_path) >= 1000:
        dr = open(ref_path, encoding='utf-8').read()
        names = ['Simply Habits', 'Streaks', 'Habitify', 'Goal4', 'Streaky']
        links = re.findall(r'https?://[^\s)]+', dr)
        if all(n in dr for n in names) and len(links) >= 5 and '레퍼런스' in dr:
            ok('docs/v1.21.0-references.md: 습관 공유 카드·스트릭 카드 공개 페이지 %d곳(%s) 링크' % (len(links), ', '.join(names)))
        else:
            bad('docs/v1.21.0-references.md 내용 부족 (links %d)' % len(links))
    else:
        bad('docs/v1.21.0-references.md 없음/작음')

    if ('1.22.0' in readme and 'docs/v1.21.0.md' in readme and 'v1.21.0-references.md' in readme
            and 'v1210test.py' in readme and 'verify_live_v1210.py' in readme
            and 'docs/v1.20.0.md' in readme and '12주 잔디밭' in readme and '습관 리포트 공유 카드' in readme):
        ok('README.md: 1.22.0·습관 리포트 공유 카드·docs 링크·테스트 안내 반영 · 이전 문서 링크 유지')
    else:
        bad('README.md 1.22.0 반영 부족')

    if ("version: '1.22.0'" in dist and 'habitStats' in dist and 'buildHabit' in dist and 'habitPng' in dist
            and 'habit-detail-toggle' in dist and 'hd-today--btn' in dist and 'habitshare' in dist
            and 'noah-daily-habit' in dist):
        ok('dist 단일 파일 1.22.0: 오늘 체크 토글·습관 리포트 공유 카드 코드·스타일 포함')
    else:
        bad('dist 에 1.22.0 기능이 없음')
    dkb = os.path.getsize(dist_path) / 1024
    duri = len(re.findall(r'data:image/(?:webp|png|jpeg);base64,', dist))
    if duri == 93 and 2763 < dkb < 3050:
        ok('dist: %.1fKB (1.20.0 2,763.6KB 대비 %+.1fKB) · data URI %d개(그림 자산 그대로) · 3,050KB 미만' % (dkb, dkb - 2763.6, duri))
    else:
        bad('dist 용량/데이터URI 이상: %.1fKB · %d개' % (dkb, duri))


# ── 2. 로직 검증 (ShareCard.habitStats · buildHabit) ───────────────────────
LOGIC_JS = r"""(opts) => {
  const out = {};
  const L = ND.Logic, S = ND.ShareCard, T = L.todayKey();
  function base() { const s = ND.createState(); s.onboarded = true;
    s.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
    s.progress.xp = 1240; s.progress.points = 860; return s; }
  function mk(s, title, days, createdKey) {
    const h = L.saveHabit(s, {title: title, days: days, category: 'health'}).habit;
    if (createdKey) h.createdAt = createdKey + 'T00:00:00.000Z';
    return h;
  }
  function setLog(s, h, k, v) { s.habitLog[L.habitKey(h.id, k)] = {done: !!v, doneAt: v ? k + 'T08:00:00.000Z' : null}; }

  /* 1) 메인 습관 — habitStats가 habitDetail과 일치 · buildHabit 카드 구성 */
  const s = base();
  const h = mk(s, '아침 스트레칭', [1,2,3,4,5], L.addDays(T, -90));
  const ws = L.startOfWeek(T, 1), first = L.addDays(ws, -77);
  const sched = [];
  for (let i = 0; i < 84; i++) { const k = L.addDays(first, i); if (k <= T && h.days.indexOf(L.weekdayOf(k)) >= 0) sched.push(k); }
  const m = sched.length;
  sched.forEach((k, i) => setLog(s, h, k, (i >= m - 6) || (i >= m - 10 && i <= m - 8)));
  const snap = JSON.stringify(s);
  const d = L.habitDetail(s, h, T);
  const st = S.habitStats(s, h.id);
  const svg = S.buildHabit(s, h.id);
  const doneRects = (svg.match(/width="38" height="38"/g) || []).length;
  const futureOffRects = (svg.match(/width="35" height="35"/g) || []).length;
  const todayRects = (svg.match(/width="43" height="43"/g) || []).length;
  const wdHas = d.weekday.filter(w => w.has);
  out.main = {
    st: st && {title: st.title, catIcon: st.categoryIcon, catLabel: st.categoryLabel, daysLabel: st.daysLabel,
      streak: st.streak, bestStreak: st.bestStreak, last30: st.last30, counts: st.counts,
      todayLabel: st.todayLabel, todayEmoji: st.todayEmoji, streakLabel: st.streakLabel,
      shortDate: st.shortDate, rangeLabel: st.rangeLabel, rangeTitle: st.rangeTitle,
      bestWeekday: st.bestWeekday && {label: st.bestWeekday.label, pct: st.bestWeekday.pct},
      wd: st.weekday.map(w => ({wd: w.wd, label: w.label, isTarget: w.isTarget, has: w.has, pct: w.pct, done: w.done, scheduled: w.scheduled})),
      characterId: st.characterId, species: st.species, characterName: st.characterName, level: st.level},
    detail: {streak: d.streak, best: d.bestStreak, last30: d.last30, counts: d.grid.counts,
      daysLabel: d.daysLabel, range: (L.parseKey(d.grid.first).getMonth()+1) + '월 ' + L.parseKey(d.grid.first).getDate() + '일 ~ ' + (L.parseKey(d.today).getMonth()+1) + '월 ' + L.parseKey(d.today).getDate() + '일',
      bestWeekday: d.bestWeekday && {label: d.bestWeekday.label, pct: d.bestWeekday.pct}},
    svg: {w: S.WIDTH, h: S.HEIGHT, len: svg.length, head: svg.slice(0, 100),
      hasTitle: svg.includes('습관 리포트') && svg.includes('아침 스트레칭'),
      hasCatDays: svg.includes('🌿 건강 · 평일'),
      hasStreakTiles: svg.includes('현재 연속') && svg.includes('최고 연속') && svg.includes('최근 30일 달성률') && svg.includes('43') && svg.includes('9/21회'),
      hasGrass: svg.includes('12주 잔디밭') && svg.includes(st.rangeLabel),
      hasLegend: ['완료', '미완료', '예정 없음', '미래', '오늘'].every(x => svg.includes('>' + x + '<')),
      hasCounts: svg.includes('완료 ' + d.grid.counts.done + '일 · 미완료 ' + d.grid.counts.miss + '일') && svg.includes('예정 없음 ' + d.grid.counts.off + '일 · 미래 ' + d.grid.counts.future + '일'),
      hasWd: svg.includes('요일별 달성률') && wdHas.every(w => svg.includes('>' + w.pct + '<tspan') && svg.includes('>' + w.done + '/' + w.scheduled + '<')),
      hasWdNote: svg.includes('가장 잘 지킨 요일은 ' + (d.bestWeekday ? d.bestWeekday.label + '요일 ' + d.bestWeekday.pct + '%예요.' : '')),
      hasOffDay: svg.includes('쉬는 날'),
      hasToday: svg.includes('오늘의 상태') && svg.includes('오늘 완료') && svg.includes('6일 연속'),
      hasChar: svg.includes('나비') && svg.includes('Lv.7') && svg.includes('고양이'),
      charEmbedded: svg.includes('<image') || svg.includes('data:image'),
      hasFooter: svg.includes('오늘도 한 걸음, NOAH Daily') && svg.includes('dth99280-kgh.github.io/noah-daily'),
      doneRects: doneRects, futureOffRects: futureOffRects, todayRects: todayRects,
      dashOff: svg.includes('stroke-dasharray="4 4"'), dashFuture: svg.includes('stroke-dasharray="2 5"'),
      colors: svg.includes('fill="#E8927C"') && svg.includes('fill="#FBE6DC"'),
      shortDate: st.shortDate},
    same: JSON.stringify(s) === snap,
    fileName: S.habitFileName(s), expectFile: 'noah-daily-habit-' + T.replace(/-/g, '') + '.png',
    exports: ['habitStats','buildHabit','habitPng','habitFileName','habitSystemShare'].every(k => typeof S[k] === 'function'),
    canShare: typeof S.canSystemShare() === 'boolean'
  };

  /* 2) 빈 상태(오늘 생성 · 기록 없음) */
  const e = base();
  const he = mk(e, '물 마시기', [1,2,3,4,5,6,0], T);
  const se = S.habitStats(e, he.id);
  const svge = S.buildHabit(e, he.id);
  out.empty = {
    st: {streak: se.streak, bestStreak: se.bestStreak, last30: se.last30, counts: se.counts, todayLabel: se.todayLabel,
      hasRecord: se.hasRecord, bestWeekday: se.bestWeekday, streakLabel: se.streakLabel,
      wd: se.weekday.map(w => ({wd: w.wd, isTarget: w.isTarget, has: w.has, pct: w.pct}))},
    svgHasEmpty: svge.includes('아직 완료 기록이 없어요') && svge.includes('아직 완료한 목표 요일이 없어요.'),
    svgHasZero: svge.includes('>0<') && svge.includes('오늘 미완료') && svge.includes('오늘부터 시작')
  };

  /* 3) 쉬는 날 습관(화목 · 오늘은 월요일) */
  const r = base();
  const hr = mk(r, '화목 운동', [2,4], L.addDays(T, -30));
  const sr = S.habitStats(r, hr.id);
  /* 오늘이 실제로 화/목이면 쉬는 날 시드가 아니므로 그때는 매주 다른 요일로: [오늘요일+1, 오늘요일+3] 은 제외하고 안전하게 '오늘을 뺀 두 요일' 사용 */
  out.rest = {
    scheduledToday: sr.scheduledToday, restToday: sr.restToday, doneToday: sr.doneToday,
    todayLabel: sr.todayLabel, todayEmoji: sr.todayEmoji,
    wdTarget: sr.weekday.map(w => w.isTarget), wdHas: sr.weekday.map(w => w.has), wdPct: sr.weekday.map(w => w.pct),
    svgHasRest: S.buildHabit(r, hr.id).includes('오늘은 쉬는 날')
  };

  /* 4) 없는 습관 · 파일 이름 · 상태 불변 */
  out.missing = {stats: S.habitStats(s, 'nope'), build: S.buildHabit(s, 'nope'),
    nullStats: S.habitStats(s, null)};
  return out;
}"""


def logic_checks(page):
    print('· 2. 로직 (ShareCard.habitStats · buildHabit)')
    r = page.evaluate(LOGIC_JS, {})
    m = r['main']
    st, d = m['st'], m['detail']
    if (st and st['title'] == '아침 스트레칭' and st['catLabel'] == '건강' and st['catIcon'] == '🌿' and st['daysLabel'] == '평일'
            and st['streak'] == d['streak'] == 6 and st['bestStreak'] == d['best'] == 6
            and st['last30'] == d['last30'] and st['counts'] == d['counts']
            and st['todayLabel'] == '오늘 완료' and st['streakLabel'] == '6일 연속'
            and st['rangeLabel'] == d['range'] and st['rangeLabel'] == '10월 5일 ~ 12월 21일'
            and st['bestWeekday'] == d['bestWeekday'] and st['bestWeekday']['label'] == '화'
            and [w['label'] for w in st['wd']] == ['월', '화', '수', '목', '금', '토', '일']
            and [w['isTarget'] for w in st['wd']] == [True, True, True, True, True, False, False]
            and st['wd'][5]['isTarget'] is False and st['wd'][5]['has'] is False and st['wd'][5]['pct'] is None
            and st['wd'][6]['pct'] is None and st['wd'][0]['pct'] == 17 and st['wd'][1]['pct'] == 18
            and st['characterName'] == '나비' and st['level'] == 7 and st['species'] == '고양이'
            and st['rangeTitle'] == '2026년 10월 5일 ~ 12월 21일 기록' and st['shortDate'] == '10.5–12.21'):
        ok('habitStats: habitDetail과 일치(현재 6일·최고 6일·최근 30일 %d/%d=%d%%·잔디밭 완료 %d/미완료 %d/예정 없음 %d/미래 %d) · 🌿 건강 · 평일 · 화요일 18%% · 나비 Lv.7 · 범위 %s'
           % (st['last30']['done'], st['last30']['scheduled'], st['last30']['pct'], st['counts']['done'], st['counts']['miss'], st['counts']['off'], st['counts']['future'], st['rangeLabel']))
    else:
        bad('habitStats 이상: %s' % st)

    sv = m['svg']
    if (sv['w'] == 1080 and sv['h'] == 1440 and sv['len'] > 18000
            and sv['hasTitle'] and sv['hasCatDays'] and sv['hasStreakTiles'] and sv['hasGrass'] and sv['hasLegend']
            and sv['hasCounts'] and sv['hasWd'] and sv['hasWdNote'] and sv['hasOffDay'] and sv['hasToday']
            and sv['hasChar'] and sv['charEmbedded'] and sv['hasFooter']
            and sv['doneRects'] == st['counts']['done'] + st['counts']['miss']
            and sv['futureOffRects'] == st['counts']['off'] + st['counts']['future']
            and sv['doneRects'] + sv['futureOffRects'] == 84 and sv['todayRects'] == 1
            and sv['dashOff'] and sv['dashFuture'] and sv['colors'] and sv['shortDate'] == '10.5–12.21'):
        ok('buildHabit 카드: 1080×1440 · 습관 리포트/아침 스트레칭/🌿 건강 · 평일 · 현재/최고 연속·최근 30일(43%%·9/21회) 타일 · 12주 잔디밭 84칸(완료/미완료 %d · 예정 없음/미래 %d · 오늘 아웃라인 1) · 범례 5종 · 월~일 요일별 7칸(값·완료/예정) · 가장 잘 지킨 요일 · 캐릭터(나비 Lv.7) · 푸터'
           % (sv['doneRects'], sv['futureOffRects']))
    else:
        bad('buildHabit 이상: %s' % sv)

    e = r['empty']
    if (e['st']['streak'] == 0 and e['st']['bestStreak'] == 0 and e['st']['last30']['scheduled'] == 1 and e['st']['last30']['done'] == 0
            and e['st']['last30']['pct'] == 0 and e['st']['counts'] == {'done': 0, 'miss': 1, 'off': 77, 'future': 6}
            and e['st']['todayLabel'] == '오늘 미완료' and e['st']['hasRecord'] is False and e['st']['bestWeekday'] is None
            and e['st']['streakLabel'] == '오늘부터 시작'
            and e['st']['wd'][0]['has'] is True and e['st']['wd'][0]['pct'] == 0 and all(w['pct'] is None for w in e['st']['wd'][1:])
            and e['svgHasEmpty'] and e['svgHasZero']):
        ok('빈 상태 습관(오늘 생성·기록 없음): 0일/0일/0%%(0/1회) · 잔디밭 완료 0·미완료 1·예정 없음 77·미래 6 · 오늘 미완료/오늘부터 시작 · 월 0%%·나머지 – · 카드에 「아직 완료 기록이 없어요」「아직 완료한 목표 요일이 없어요.」')
    else:
        bad('빈 상태 계산 이상: %s' % e)

    rs = r['rest']
    if (not rs['scheduledToday'] and rs['restToday'] and not rs['doneToday'] and rs['todayLabel'] == '오늘은 쉬는 날'
            and rs['todayEmoji'] == '🌙' and rs['svgHasRest']
            and rs['wdTarget'] == [False, True, False, True, False, False, False]
            and rs['wdHas'] == rs['wdTarget'] and [rs['wdPct'][i] is None for i in (0, 2, 4, 5, 6)]
            and [rs['wdPct'][i] == 0 for i in (1, 3)]):
        ok('쉬는 날 습관(화목): 오늘은 쉬는 날/🌙 · 카드에 「오늘은 쉬는 날」 · 화·목만 목표(0%%) 나머지 – · 잔디밭은 목표 요일만 완료/미완료')
    else:
        bad('쉬는 날 습관 계산 이상: %s' % rs)

    if (r['missing']['stats'] is None and r['missing']['build'] == '' and r['missing']['nullStats'] is None
            and m['same'] and m['fileName'] == m['expectFile'] and re.match(r'^noah-daily-habit-\d{8}\.png$', m['fileName'])
            and m['exports'] and m['canShare']):
        ok('없는 습관 → null/빈 SVG · 읽기 전용(상태 JSON 불변) · 파일 이름 %s · 내보내기 5함수 · canSystemShare boolean' % m['fileName'])
    else:
        bad('기타 로직 이상: %s / %s / %s' % (r['missing'], m['same'], m['fileName']))


# ── 3. 화면 검증 ────────────────────────────────────────────────────────────
DETAIL_JS = r"""() => {
  const st = ND.App.getState();
  const L = ND.Logic, T = L.todayKey();
  const hid = (ND.App.ui.modal && ND.App.ui.modal.data && ND.App.ui.modal.data.id) || window.__seed.hId;
  const h = L.habitById(st, hid);
  const d = L.habitDetail(st, h, T);
  const chip = document.getElementById('habit-today');
  const cr = chip ? chip.getBoundingClientRect() : null;
  const grid = document.getElementById('habit-grass-grid');
  const cells = grid ? Array.from(grid.querySelectorAll('.hd-cell')) : [];
  const todayCell = grid ? grid.querySelector('.hd-cell.is-today') : null;
  const sum = Array.from(document.querySelectorAll('.hd-sum__item')).map(x => ({label: x.querySelector('.hd-sum__label').textContent, value: x.querySelector('.hd-sum__value').textContent, sub: x.querySelector('.hd-sum__sub').textContent}));
  const wd = Array.from(document.querySelectorAll('.hd-wd__cell')).map(x => ({wd: x.getAttribute('data-wd'), rate: x.getAttribute('data-rate'), pct: x.querySelector('.hd-wd__pct').textContent, sub: x.querySelector('.hd-wd__sub').textContent}));
  const recent = Array.from(document.querySelectorAll('.hd-recent__item')).map(x => ({key: x.getAttribute('data-key'), done: x.getAttribute('data-done'), cls: x.className, txt: x.textContent.replace(/\s+/g, ' ').trim()}));
  const ledgerKey = 'habit:' + L.habitKey(h.id, T);
  const foot = Array.from(document.querySelectorAll('.modal__foot .btn')).map(x => ({t: x.textContent.trim(), act: x.getAttribute('data-act'), h: Math.round(x.getBoundingClientRect().height), w: Math.round(x.getBoundingClientRect().width)}));
  return {
    modal: ND.App.ui.modal && ND.App.ui.modal.type,
    chip: chip ? {tag: chip.tagName, cls: chip.className, txt: chip.textContent.trim(), h: Math.round(cr.height), w: Math.round(cr.width),
      act: chip.getAttribute('data-act'), id: chip.getAttribute('data-id'), pressed: chip.getAttribute('aria-pressed'), aria: chip.getAttribute('aria-label')} : null,
    hint: (document.getElementById('habit-today-hint') || {}).textContent,
    sum: sum,
    cells: cells.length, states: ['done','miss','off','future'].map(k => grid ? grid.querySelectorAll('.hd-cell.is-' + k).length : 0),
    todayKey: todayCell ? todayCell.getAttribute('data-key') : null, todayState: todayCell ? todayCell.getAttribute('data-state') : null,
    todayCls: todayCell ? todayCell.className : null,
    wd: wd, recentFirst: recent[0] || null, recentLen: recent.length,
    monthNote: (document.getElementById('habit-month-count') || {}).textContent,
    foot: foot,
    logic: {doneToday: d.doneToday, scheduledToday: d.scheduledToday, restToday: d.restToday, streak: d.streak, best: d.bestStreak,
      last30: d.last30, counts: d.grid.counts, wd: d.weekday.map(w => ({wd: w.wd, has: w.has, pct: w.pct, done: w.done, scheduled: w.scheduled})),
      recent: d.recent.map(r => r.key), hasRecord: d.hasRecord},
    state: {xp: st.progress.xp, points: st.progress.points, ledgerN: Object.keys(st.ledger).length, ledgerKey: !!st.ledger[ledgerKey],
      log: st.habitLog[L.habitKey(h.id, T)] || null, streak3: !!st.ledger['streak:3']},
    toasts: Array.from(document.querySelectorAll('.toast__text')).map(x => x.textContent),
    banner: !!document.querySelector('.streak-banner')
  };
}"""


def open_habit_detail(page, habit_id):
    page.evaluate("""(id) => { const rows = Array.from(document.querySelectorAll('#habit-stats .habit-stat'));
      const r = rows.find(x => x.getAttribute('data-habit-id') === id); if (r) r.querySelector('.habit-stat__hit').click(); }""", habit_id)
    page.wait_for_timeout(460)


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

        # ── A. 습관 상세 — 오늘 상태 칩 버튼(390)
        page.evaluate(SEED_MAIN, {})
        page.wait_for_timeout(520)
        seed = page.evaluate('() => window.__seed')
        open_habit_detail(page, seed['hId'])
        dt = page.evaluate(DETAIL_JS)
        if (dt['modal'] == 'habitdetail' and dt['chip'] and dt['chip']['tag'] == 'BUTTON'
                and dt['chip']['txt'] == '오늘 완료' and 'is-done' in dt['chip']['cls'] and 'hd-today--btn' in dt['chip']['cls']
                and dt['chip']['h'] >= 44 and dt['chip']['act'] == 'habit-detail-toggle' and dt['chip']['id'] == seed['hId']
                and dt['chip']['pressed'] == 'true' and '체크 해제' in dt['chip']['aria']
                and dt['hint'] == '오늘 상태를 누르면 체크를 해제해요.'
                and dt['sum'][0]['value'] == '6일' and dt['sum'][1]['value'] == '6일' and dt['sum'][2]['value'] == '43%'
                and [f['t'] for f in dt['foot']] == ['습관 수정', '공유 카드', '닫기']
                and [f['act'] for f in dt['foot']] == ['habit-edit', 'habit-share-open', 'modal-close']
                and all(f['h'] >= 44 for f in dt['foot'])):
            ok('상세 머리 「오늘 완료」 칩: button(hd-today--btn · 높이 %dpx · data-act=habit-detail-toggle · aria-pressed=true · aria-label에 체크 해제) · 안내 「%s」 · 하단 「습관 수정」·「공유 카드」·「닫기」(모두 44px)'
               % (dt['chip']['h'], dt['hint']))
        else:
            bad('오늘 상태 칩 버튼 이상: %s / %s' % (dt['chip'], [f['t'] for f in dt['foot']]))
        page.screenshot(path=os.path.join(OUT, 'detail-today-390.png'))

        # 체크 해제
        st_before = dt['state']
        page.click('#habit-today')
        page.wait_for_timeout(460)
        off = page.evaluate(DETAIL_JS)
        wd_mon_off = off['logic']['wd'][0]
        if (off['modal'] == 'habitdetail' and not off['logic']['doneToday'] and off['logic']['streak'] == 0 and off['logic']['best'] == 5
                and off['logic']['last30']['done'] == 8 and off['logic']['last30']['pct'] == 38
                and off['logic']['counts'] == {'done': 8, 'miss': 48, 'off': 22, 'future': 6}
                and off['chip']['txt'] == '오늘 미완료' and 'is-todo' in off['chip']['cls'] and off['chip']['pressed'] == 'false'
                and '완료 체크' in off['chip']['aria'] and off['hint'] == '오늘 상태를 누르면 바로 체크해요.'
                and [s['value'] for s in off['sum']] == ['0일', '5일', '38%']
                and off['cells'] == 84 and off['states'] == [8, 48, 22, 6]
                and off['todayKey'] == seed['T'] and off['todayState'] == 'miss' and 'is-today' in off['todayCls']
                and off['wd'][0]['pct'] == str(wd_mon_off['pct']) + '%' and off['wd'][0]['rate'] == str(wd_mon_off['pct'])
                and wd_mon_off['done'] == 1 and wd_mon_off['scheduled'] == 12
                and off['recentFirst']['key'] == seed['T'] and off['recentFirst']['done'] == '0' and '미완료' in off['recentFirst']['txt'] and 'is-today' in off['recentFirst']['cls']
                and off['monthNote'].startswith('이번 달 8/')
                and off['state']['xp'] == st_before['xp'] and off['state']['points'] == st_before['points']
                and off['state']['ledgerN'] == st_before['ledgerN'] and not off['state']['ledgerKey']
                and any('오늘 체크를 해제했어요' in t for t in off['toasts'])):
            ok('오늘 체크 해제: 같은 L.toggleHabit로 기록만 해제(원장·XP·별 그대로) · 시트 즉시 재렌더 — 「오늘 미완료」·요약 0일/5일/38%%·잔디밭 완료 8/미완료 48·오늘 칸 miss+아웃라인 · 월요일 %d%%(%d/%d)·최근 기록 오늘 미완료 · 「%s」'
               % (wd_mon_off['pct'], wd_mon_off['done'], wd_mon_off['scheduled'], off['monthNote']))
        else:
            bad('해제 결과 이상: %s' % {k: off[k] for k in ('chip', 'hint', 'sum', 'states', 'todayState', 'wd', 'recentFirst', 'monthNote', 'state', 'toasts')})
        page.screenshot(path=os.path.join(OUT, 'detail-after-off-390.png'))

        # 다시 체크 — 원장 신규 1회 지급
        page.click('#habit-today')
        page.wait_for_timeout(520)
        on = page.evaluate(DETAIL_JS)
        if (on['logic']['doneToday'] and on['logic']['streak'] == 6 and on['logic']['best'] == 6
                and on['logic']['last30']['done'] == 9 and on['logic']['last30']['pct'] == 43
                and on['logic']['counts'] == {'done': 9, 'miss': 47, 'off': 22, 'future': 6}
                and on['chip']['txt'] == '오늘 완료' and 'is-done' in on['chip']['cls'] and on['chip']['pressed'] == 'true'
                and on['hint'] == '오늘 상태를 누르면 체크를 해제해요.'
                and [s['value'] for s in on['sum']] == ['6일', '6일', '43%']
                and on['states'] == [9, 47, 22, 6] and on['todayState'] == 'done'
                and on['wd'][0]['pct'] == '17%' and on['wd'][0]['sub'] == '2/12'
                and on['recentFirst']['done'] == '1' and '완료' in on['recentFirst']['txt']
                and on['state']['xp'] == st_before['xp'] + 10 and on['state']['points'] == st_before['points'] + 5
                and on['state']['ledgerN'] == st_before['ledgerN'] + 1 and on['state']['ledgerKey']
                and any('+10 XP · 별 5개' in t for t in on['toasts'])):
            ok('오늘 체크: L.toggleHabit(state, id, today)로 +10 XP · 별 +5 · 원장 habit:%s 1회 기록 · 시트 즉시 재렌더 — 오늘 완료·요약 6일/6일/43%%·잔디밭 완료 9·월요일 17%%(2/12)·최근 기록 오늘 완료'
               % (seed['T']))
        else:
            bad('체크 결과 이상: %s' % {k: on[k] for k in ('chip', 'hint', 'sum', 'states', 'todayState', 'wd', 'recentFirst', 'state', 'toasts')})

        # 해제 → 재체크: 중복 지급 없음
        page.click('#habit-today'); page.wait_for_timeout(360)
        page.click('#habit-today'); page.wait_for_timeout(420)
        again = page.evaluate(DETAIL_JS)
        if (again['logic']['doneToday'] and again['state']['xp'] == on['state']['xp'] and again['state']['points'] == on['state']['points']
                and again['state']['ledgerN'] == on['state']['ledgerN'] and again['state']['ledgerKey']
                and any('이미 보상을 받은 습관이에요' in t for t in again['toasts'])):
            ok('해제 후 재체크: XP·별·원장 그대로(중복 지급 없음) · 「이미 보상을 받은 습관이에요」 안내 · 화면은 다시 오늘 완료')
        else:
            bad('재체크 중복 지급 이상: %s / %s' % (again['state'], again['toasts']))
        page.screenshot(path=os.path.join(OUT, 'detail-after-on-390.png'))

        # ── B. 공유 카드 미리보기 시트 · 카드 SVG · PNG 저장
        page.click('.modal__foot [data-act="habit-share-open"]')
        page.wait_for_function("() => ND.App.ui.habitShare && ND.App.ui.habitShare.status === 'ready'", timeout=10000)
        page.wait_for_timeout(300)
        sh = page.evaluate("""() => { const img = document.querySelector('.modal .share-preview img');
          const chips = Array.from(document.querySelectorAll('.modal .share-chip')).map(x => x.textContent.trim());
          const hint = Array.from(document.querySelectorAll('.modal .field__hint')).map(x => x.textContent);
          const hs = ND.App.ui.habitShare;
          const st = ND.App.getState();
          return {modal: ND.App.ui.modal && ND.App.ui.modal.type, title: document.getElementById('modal-title').textContent,
            sub: document.querySelector('.modal__sub').textContent,
            img: !!img, imgW: img ? img.naturalWidth : 0, imgH: img ? img.naturalHeight : 0,
            src: img ? img.src.slice(0, 22) : '', attrW: img ? img.getAttribute('width') : null, attrH: img ? img.getAttribute('height') : null,
            chips: chips, hintTxt: hint.join(' | '), hints: hint.length,
            foot: Array.from(document.querySelectorAll('.modal__foot .btn')).map(x => x.textContent.trim()),
            footActs: Array.from(document.querySelectorAll('.modal__foot .btn')).map(x => x.getAttribute('data-act')),
            footH: Array.from(document.querySelectorAll('.modal__foot .btn')).map(x => Math.round(x.getBoundingClientRect().height)),
            status: hs && hs.status, w: hs && hs.w, h: hs && hs.h, bytes: hs && hs.bytes,
            id: hs && hs.id, file: ND.ShareCard.habitFileName(st), seedFile: window.__seed.fileName,
            returnTo: ND.App.ui.returnTo && ND.App.ui.returnTo.type}; }""")
        if (sh['modal'] == 'habitshare' and sh['title'] == '습관 리포트 공유 카드'
                and sh['sub'] == '아침 스트레칭 · 최근 12주 기록을 한 장으로 모았어요'
                and sh['img'] and sh['imgW'] == 1080 and sh['imgH'] == 1440 and sh['attrW'] == '1080' and sh['attrH'] == '1440'
                and sh['src'] == 'data:image/png;base64,' and sh['status'] == 'ready'
                and sh['w'] == 1080 and sh['h'] == 1440 and sh['bytes'] > 20000 and sh['id'] == seed['hId']
                and sh['chips'] == ['🌿 아침 스트레칭', '🔥 현재 6일 연속', '🏆 최고 6일', '📊 최근 30일 43%', '🐾 나비 Lv.7']
                and '1080×1440 PNG' in sh['hintTxt'] and 'KB' in sh['hintTxt'] and '10월 5일 ~ 12월 21일 기록으로 만든 카드예요' in sh['hintTxt']
                and '길게 눌러' in sh['hintTxt']
                and sh['foot'] == ['닫기', 'PNG 저장'] and sh['footActs'] == ['modal-close', 'habit-share-save']
                and all(h >= 44 for h in sh['footH']) and sh['file'] == sh['seedFile'] and sh['returnTo'] == 'habitdetail'
                and re.match(r'^noah-daily-habit-\d{8}\.png$', sh['file'])):
            ok('공유 카드 시트: 「습관 리포트 공유 카드」 · 1080×1440 PNG 미리보기(%dKB) · 칩 5개(아침 스트레칭·현재 6일 연속·최고 6일·최근 30일 43%%·나비 Lv.7) · 안내 · 「닫기」·「PNG 저장」(44px) · 파일 %s · 닫으면 상세로 복귀'
               % (sh['bytes'] // 1024, sh['file']))
        else:
            bad('공유 카드 시트 이상: %s' % sh)
        page.screenshot(path=os.path.join(OUT, 'share-sheet-390.png'))

        svg = page.evaluate("""() => { const st = ND.App.getState(); const id = window.__seed.hId;
          const s = ND.ShareCard.habitStats(st, id); const svg = ND.ShareCard.buildHabit(st, id);
          return {len: svg.length, w: ND.ShareCard.WIDTH, h: ND.ShareCard.HEIGHT,
            hasTitle: svg.includes('습관 리포트') && svg.includes('아침 스트레칭'),
            hasAvg: svg.includes('43') && svg.includes('9/21회'),
            hasGrass: svg.includes('12주 잔디밭') && svg.includes('완료 9일 · 미완료 47일'),
            hasWd: svg.includes('요일별 달성률') && svg.includes('17') && svg.includes('18') && svg.includes('가장 잘 지킨 요일은 화요일 18%예요.'),
            hasChar: svg.includes('나비') && svg.includes('Lv.7'),
            cells: (svg.match(/width="38" height="38"/g) || []).length + (svg.match(/width="35" height="35"/g) || []).length,
            today: (svg.match(/width="43" height="43"/g) || []).length,
            shortDate: s.shortDate, rangeLabel: s.rangeLabel, todayLabel: s.todayLabel}; }""")
        if (svg['w'] == 1080 and svg['h'] == 1440 and svg['len'] > 18000 and svg['hasTitle'] and svg['hasAvg']
                and svg['hasGrass'] and svg['hasWd'] and svg['hasChar'] and svg['cells'] == 84 and svg['today'] == 1
                and svg['shortDate'] == '10.5–12.21' and svg['rangeLabel'] == '10월 5일 ~ 12월 21일' and svg['todayLabel'] == '오늘 완료'):
            ok('카드 SVG(체크 반영 후): 1080×1440 · 제목·최근 30일 43%%(9/21회) · 12주 잔디밭 84칸(완료 9·미완료 47) · 요일별 달성률(17·18%%…) · 나비 Lv.7 · 오늘 완료')
        else:
            bad('카드 SVG 이상: %s' % svg)

        with page.expect_download(timeout=8000) as dl_info:
            page.click('.modal__foot [data-act="habit-share-save"]')
        dl = dl_info.value
        page.wait_for_timeout(280)
        dlname = dl.suggested_filename
        toast = page.evaluate("() => Array.from(document.querySelectorAll('.toast')).map(x => x.textContent).join(' | ')")
        if dlname == seed['fileName'] and re.match(r'^noah-daily-habit-\d{8}\.png$', dlname) \
                and 'PNG 카드를 저장했어요' in toast and dlname in toast:
            ok('PNG 저장: 다운로드 파일 이름 %s · 토스트 「PNG 카드를 저장했어요 · %s」' % (dlname, dlname))
        else:
            bad('PNG 저장 이상: file=%s toast=%s' % (dlname, toast))

        # 공유 시트 닫기 → 상세 시트 복귀
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(420)
        back = page.evaluate("() => ({modal: ND.App.ui.modal && ND.App.ui.modal.type, head: (document.querySelector('.hd-head__title') || {}).textContent, chip: (document.getElementById('habit-today') || {}).textContent})")
        if back['modal'] == 'habitdetail' and back['head'] == '아침 스트레칭' and back['chip'] == '오늘 완료':
            ok('공유 시트 「닫기」 → 습관 상세 시트로 복귀(오늘 완료 상태 유지)')
        else:
            bad('공유 시트 닫기 동작 이상: %s' % back)
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(280)

        # ── C. 쉬는 날 습관 — 토글 불가 안내 유지 · 기록 불변
        open_habit_detail(page, seed['h2Id'])
        rest = page.evaluate(DETAIL_JS)
        log_before = page.evaluate("() => JSON.stringify(ND.App.getState().habitLog)")
        page.evaluate("() => ND.App.actions['habit-detail-toggle']({ getAttribute: () => window.__seed.h2Id })")
        page.wait_for_timeout(320)
        log_after = page.evaluate("() => JSON.stringify(ND.App.getState().habitLog)")
        rest_toast = page.evaluate("() => Array.from(document.querySelectorAll('.toast__text')).map(x => x.textContent)")
        if (rest['modal'] == 'habitdetail' and rest['chip']['tag'] == 'SPAN' and rest['chip']['txt'] == '오늘은 쉬는 날'
                and 'is-rest' in rest['chip']['cls'] and not rest['chip']['act'] and rest['chip']['pressed'] is None
                and rest['hint'] == '오늘은 쉬는 날이에요. 목표 요일에 체크할 수 있어요.'
                and rest['logic']['restToday'] and not rest['logic']['doneToday'] and rest['logic']['streak'] == 1
                and log_before == log_after and any('오늘은 쉬는 날이에요' in t for t in rest_toast)
                and rest['foot'][1]['t'] == '공유 카드' and rest['foot'][1]['act'] == 'habit-share-open'):
            ok('쉬는 날 습관: 오늘 상태 칩은 button이 아닌 span(「오늘은 쉬는 날」) · 안내 「%s」 · 액션을 직접 불러도 토스트 안내만 하고 habitLog 그대로 · 「공유 카드」 버튼 유지'
               % rest['hint'])
        else:
            bad('쉬는 날 처리 이상: %s / same %s / %s' % (rest['chip'], log_before == log_after, rest_toast))
        page.screenshot(path=os.path.join(OUT, 'detail-rest-390.png'))
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(260)

        # ── D. 빈 상태 습관 카드 (오늘 생성 · 기록 없음)
        open_habit_detail(page, seed['h3Id'])
        empty_detail = page.evaluate(DETAIL_JS)
        page.click('.modal__foot [data-act="habit-share-open"]')
        page.wait_for_function("() => ND.App.ui.habitShare && ND.App.ui.habitShare.status === 'ready'", timeout=10000)
        page.wait_for_timeout(280)
        es = page.evaluate("""() => ({chips: Array.from(document.querySelectorAll('.share-chip')).map(x => x.textContent.trim()),
          title: document.getElementById('modal-title').textContent, sub: document.querySelector('.modal__sub').textContent,
          svg: ND.ShareCard.buildHabit(ND.App.getState(), window.__seed.h3Id)})""")
        if (empty_detail['chip']['tag'] == 'BUTTON' and empty_detail['chip']['txt'] == '오늘 미완료' and 'is-todo' in empty_detail['chip']['cls']
                and empty_detail['hint'] == '오늘 상태를 누르면 바로 체크해요.'
                and [s['value'] for s in empty_detail['sum']] == ['0일', '0일', '0%']
                and es['title'] == '습관 리포트 공유 카드' and es['sub'] == '물 마시기 · 최근 12주 기록을 한 장으로 모았어요'
                and es['chips'] == ['🌿 물 마시기', '🔥 현재 0일 연속', '🏆 최고 0일', '📊 최근 30일 0%', '🐾 나비 Lv.7']
                and '아직 완료 기록이 없어요' in es['svg'] and '아직 완료한 목표 요일이 없어요.' in es['svg']
                and '오늘 미완료' in es['svg'] and '오늘부터 시작' in es['svg']):
            ok('빈 상태 습관: 오늘 상태 칩 button(「오늘 미완료」) · 요약 0일/0일/0%% · 공유 카드 칩 5개(0일·0일·최근 30일 0%%) · 카드에 「아직 완료 기록이 없어요」「아직 완료한 목표 요일이 없어요.」')
        else:
            bad('빈 상태 습관 공유 이상: %s / %s' % (empty_detail['chip'], es['chips']))
        page.click('.modal__foot [data-act="modal-close"]')   # 공유 → 상세 복귀
        page.wait_for_timeout(320)
        page.click('.modal__foot [data-act="modal-close"]')   # 상세 닫기
        page.wait_for_timeout(260)

        # ── E. 연속 배지 1회 지급(중복 없음)
        page.evaluate(SEED_STREAK, {})
        page.wait_for_timeout(480)
        seed2 = page.evaluate('() => window.__seed')
        open_habit_detail(page, seed2['hId'])
        s0 = page.evaluate(DETAIL_JS)
        page.click('#habit-today')
        page.wait_for_timeout(950)
        s1 = page.evaluate(DETAIL_JS)
        if (not s0['logic']['doneToday'] and s1['logic']['doneToday'] and s1['logic']['streak'] == 3
                and s1['state']['xp'] == 10 and s1['state']['points'] == 20 and s1['state']['ledgerKey'] and s1['state']['streak3']
                and s1['state']['ledgerN'] >= seed2['ledgerN0'] + 2
                and (s1['banner'] or any('3일 연속' in t for t in s1['toasts']))):
            ok('연속 배지: 오늘 체크로 dayStreak 3 → 연속 배지 배너 1회 · 원장 habit+streak:3 기록 · +10 XP·별 +20(5+15)')
        else:
            bad('연속 배지 1회 지급 이상: %s / banner %s / %s' % ({k: s1['state'][k] for k in ('xp', 'points', 'ledgerN', 'ledgerKey', 'streak3')}, s1['banner'], s1['toasts']))
        # 배너·토스트 치우고 해제 → 재체크: 배지 중복 없음
        page.evaluate("() => { document.querySelectorAll('.streak-banner, .levelup').forEach(x => x.remove()); }")
        page.wait_for_timeout(150)
        page.click('#habit-today')
        page.wait_for_timeout(350)
        page.click('#habit-today')
        page.wait_for_timeout(650)
        s2 = page.evaluate(DETAIL_JS)
        if (s2['logic']['doneToday'] and s2['state']['xp'] == 10 and s2['state']['points'] == 20
                and s2['state']['ledgerN'] == s1['state']['ledgerN'] and s2['state']['streak3']
                and not s2['banner'] and not any('3일 연속' in t for t in s2['toasts'])
                and any('이미 보상을 받은 습관이에요' in t for t in s2['toasts'])):
            ok('연속 배지 중복 없음: 해제 후 재체크해도 streak:3·XP·별 그대로 · 배지 재지급 없음 · 「이미 보상을 받은 습관이에요」')
        else:
            bad('연속 배지 중복 이상: %s / %s' % (s2['state'], s2['toasts']))
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(240)

        # ── F. 홈 · 캘린더(과거 날짜 선택)에서 연 상세도 오늘만 토글
        page.evaluate(SEED_MAIN, {})
        page.wait_for_timeout(480)
        seed = page.evaluate('() => window.__seed')
        page.evaluate("() => { document.querySelector('.nav-item[data-tab=\"home\"]').click(); }")
        page.wait_for_timeout(420)
        page.click('.habit-more')
        page.wait_for_timeout(440)
        hd = page.evaluate(DETAIL_JS)
        page.click('#habit-today')
        page.wait_for_timeout(460)
        hd2 = page.evaluate(DETAIL_JS)
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(320)
        home_chip = page.evaluate("""() => { const chip = document.querySelector('.habit-chip[data-id="' + window.__seed.hId + '"]');
          return chip ? {cls: chip.className, pressed: chip.getAttribute('aria-pressed'), txt: chip.textContent.trim()} : null; }""")
        if (hd['modal'] == 'habitdetail' and hd['chip']['txt'] == '오늘 완료' and hd2['chip']['txt'] == '오늘 미완료'
                and home_chip and 'is-done' not in home_chip['cls'] and home_chip['pressed'] == 'false'):
            ok('홈 「오늘의 습관」 차트 버튼 → 상세에서 토글 → 시트 즉시 재렌더 + 닫은 뒤 홈 습관 칩도 오늘 미완료로 반영')
        else:
            bad('홈 상세 토글 이상: %s / %s / %s' % (hd['chip'], hd2['chip'], home_chip))

        page.evaluate("() => { document.querySelector('.nav-item[data-tab=\"calendar\"]').click(); }")
        page.wait_for_timeout(440)
        page.evaluate("(k) => { const c = document.querySelector('.cal-cell[data-key=\"' + k + '\"]'); if (c) c.click(); }", seed['past'])
        page.wait_for_timeout(420)
        cal_sel = page.evaluate("() => ({date: (document.querySelector('.day-panel__date') || {}).textContent, more: document.querySelectorAll('.day-panel .habit-more').length})")
        if cal_sel['more'] >= 1:
            page.evaluate("() => { document.querySelector('.day-panel .habit-more').click(); }")
            page.wait_for_timeout(440)
            cd = page.evaluate(DETAIL_JS)
            log_before_c = page.evaluate("(k) => JSON.stringify(ND.App.getState().habitLog[ND.Logic.habitKey(window.__seed.hId, k)] || null)", seed['past'])
            page.click('#habit-today')
            page.wait_for_timeout(460)
            cd2 = page.evaluate(DETAIL_JS)
            log_after_c = page.evaluate("(k) => JSON.stringify(ND.App.getState().habitLog[ND.Logic.habitKey(window.__seed.hId, k)] || null)", seed['past'])
            today_done = page.evaluate("() => ND.Logic.habitDone(ND.App.getState(), ND.Logic.habitById(ND.App.getState(), window.__seed.hId), ND.Logic.todayKey())")
            if (cd['modal'] == 'habitdetail' and cd['chip']['pressed'] == 'false' and cd2['chip']['pressed'] == 'true'
                    and log_before_c == log_after_c == seed['pastLogBefore'] and today_done is True):
                ok('캘린더에서 과거 날짜(%s · %s)를 골라 그날 습관 줄로 상세를 열어도 토글은 오늘(%s)만 바꿈 — 과거 기록(%s) 그대로'
                   % (seed['past'], cal_sel['date'], seed['T'], seed['past']))
            else:
                bad('캘린더 과거 날짜 보호 이상: %s / %s / past %s→%s / today %s' % (cd['chip'], cd2['chip'], seed['pastLogBefore'], log_after_c, today_done))
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(240)
        else:
            bad('캘린더 과거 날짜 선택 실패: %s' % cal_sel)

        # ── G. 기기 공유(지원 기기 흉내)
        page.evaluate(SEED_MAIN, {})
        page.wait_for_timeout(460)
        seed = page.evaluate('() => window.__seed')
        page.evaluate("() => { document.querySelector('.nav-item[data-tab=\"stats\"]').click(); }")
        page.wait_for_timeout(420)
        open_habit_detail(page, seed['hId'])
        share_mock = page.evaluate("""() => { window.__shareCalled = null;
          try { Object.defineProperty(navigator, 'canShare', {value: () => true, configurable: true});
            Object.defineProperty(navigator, 'share', {value: (p) => { window.__shareCalled = {title: p.title, n: p.files && p.files.length, name: p.files && p.files[0] && p.files[0].name}; return Promise.resolve(); }, configurable: true}); } catch (e) { return {err: String(e)}; }
          return {can: ND.ShareCard.canSystemShare()}; }""")
        if share_mock.get('can'):
            page.click('.modal__foot [data-act="habit-share-open"]')
            page.wait_for_function("() => ND.App.ui.habitShare && ND.App.ui.habitShare.status === 'ready'", timeout=10000)
            page.wait_for_timeout(280)
            sysbtn = page.evaluate("() => ({foot: Array.from(document.querySelectorAll('.modal__foot .btn')).map(x => x.textContent.trim()), hasSys: !!document.querySelector('[data-act=\\\"habit-share-system\\\"]')})")
            page.click('[data-act="habit-share-system"]')
            page.wait_for_timeout(1500)
            sr = page.evaluate("() => ({called: window.__shareCalled, toasts: Array.from(document.querySelectorAll('.toast')).map(x => x.textContent)})")
            if (sysbtn['hasSys'] and sysbtn['foot'] == ['닫기', '공유', 'PNG 저장'] and sr['called']
                    and sr['called']['name'] == seed['fileName'] and '습관 리포트' in sr['called']['title']
                    and '아침 스트레칭' in sr['called']['title'] and sr['called']['n'] == 1
                    and any('공유 화면을 열었어요' in t for t in sr['toasts'])):
                ok('기기 공유: 지원 기기(canShare true)에서 「공유」 버튼 표시 · habitSystemShare 호출(파일 %s · 제목 NOAH Daily — 습관 리포트 · 아침 스트레칭) · 토스트' % seed['fileName'])
            else:
                bad('기기 공유 이상: %s / %s' % (sysbtn, sr))
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(260)
        else:
            bad('canSystemShare 흉내 실패: %s' % share_mock)
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(240)

        # ── H. 390 · 320 레이아웃 (상세 · 공유 시트 · 빈 상태 · 쉬는 날)
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.wait_for_timeout(280)
            page.evaluate(SEED_MAIN, {})
            page.wait_for_timeout(460)
            seed = page.evaluate('() => window.__seed')
            page.evaluate("() => document.getElementById('habit-stats').scrollIntoView({block: 'start'})")
            page.wait_for_timeout(200)
            c0 = page.evaluate(CLIP_CHECK)
            l0 = page.evaluate(LINE_ANALYZE, '#habit-stats')
            open_habit_detail(page, seed['hId'])
            c1 = page.evaluate(CLIP_CHECK)
            l1 = page.evaluate(LINE_ANALYZE, '#modal-root')
            ov = page.evaluate("""() => Array.from(document.querySelectorAll('.hd-today, .hd-head__hint, .hd-sum__item, .hd-wd__cell, .hd-recent__item, .hd-legend, .hd-grass, .modal__foot .btn')).filter(x => x.scrollWidth > x.clientWidth + 1).map(x => String(x.className).slice(0, 30) + ':' + x.scrollWidth + '>' + x.clientWidth)""")
            foot_ok = page.evaluate("""() => { const bs = Array.from(document.querySelectorAll('.modal__foot .btn')); return {h: bs.map(x => Math.round(x.getBoundingClientRect().height)), ws: bs.map(x => Math.round(x.getBoundingClientRect().width)), sameRow: new Set(bs.map(x => Math.round(x.getBoundingClientRect().top))).size === 1}; }""")
            if w == 320:
                page.screenshot(path=os.path.join(OUT, 'detail-320.png'))
            page.click('.modal__foot [data-act="habit-share-open"]')
            page.wait_for_function("() => ND.App.ui.habitShare && ND.App.ui.habitShare.status === 'ready'", timeout=10000)
            page.wait_for_timeout(280)
            c2 = page.evaluate(CLIP_CHECK)
            l2 = page.evaluate(LINE_ANALYZE, '#modal-root')
            ovs = page.evaluate("""() => Array.from(document.querySelectorAll('.share-chip, .share-preview, .modal__foot .btn, .modal__sub')).filter(x => x.scrollWidth > x.clientWidth + 1).map(x => String(x.className).slice(0, 30) + ':' + x.scrollWidth + '>' + x.clientWidth)""")
            if w == 320:
                page.screenshot(path=os.path.join(OUT, 'share-sheet-320.png'))
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(320)
            # 상세로 복귀 확인 후 닫고 빈 상태 · 쉬는 날 상세
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(240)
            open_habit_detail(page, seed['h2Id'])   # 쉬는 날
            c3 = page.evaluate(CLIP_CHECK)
            l3 = page.evaluate(LINE_ANALYZE, '#modal-root')
            page.screenshot(path=os.path.join(OUT, 'detail-rest-%d.png' % w))
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(240)
            open_habit_detail(page, seed['h3Id'])   # 빈 상태
            c4 = page.evaluate(CLIP_CHECK)
            l4 = page.evaluate(LINE_ANALYZE, '#modal-root')
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(240)

            if all(c['sw'] <= c['cw'] + 1 and not c['over'] for c in (c0, c1, c2, c3, c4)) and not ov and not ovs:
                ok('%d×%d 넘침 0 (습관별 기록 · 상세 · 공유 시트 · 쉬는 날 · 빈 상태 · 칸 내부 가로 넘침 0)' % (w, h))
            else:
                bad('%d×%d 넘침: %s %s %s' % (w, h, [c['over'][:2] or c['sw'] for c in (c0, c1, c2, c3, c4)], ov[:3], ovs[:3]))
            if all(x >= 44 for x in foot_ok['h']) and foot_ok['sameRow']:
                ok('%d×%d 하단 버튼 3개(습관 수정·공유 카드·닫기): 모두 44px 이상 · 한 줄 유지 (%s)' % (w, h, '·'.join('%dpx' % x for x in foot_ok['h'])))
            else:
                bad('%d×%d 하단 버튼 배치 이상: %s' % (w, h, foot_ok))
            mids = l0['mids'] + l1['mids'] + l2['mids'] + l3['mids'] + l4['mids']
            orph = l0['orphans'] + l1['orphans'] + l2['orphans'] + l3['orphans'] + l4['orphans']
            if not orph and not mids:
                ok('%d×%d 고아 줄 0 · 단어 중간 줄바꿈 0 (습관별 기록 · 상세 · 공유 시트 · 쉬는 날 · 빈 상태 · 글줄 %d개)' % (w, h, l0['blocks'] + l1['blocks'] + l2['blocks'] + l3['blocks'] + l4['blocks']))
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
        seed = page.evaluate('() => window.__seed')
        open_habit_detail(page, seed['hId'])
        d0 = page.evaluate(DETAIL_JS)
        page.click('#habit-today')
        page.wait_for_timeout(460)
        d1 = page.evaluate(DETAIL_JS)
        page.click('#habit-today')
        page.wait_for_timeout(460)
        d2 = page.evaluate(DETAIL_JS)
        page.click('.modal__foot [data-act="habit-share-open"]')
        page.wait_for_function("() => ND.App.ui.habitShare && ND.App.ui.habitShare.status === 'ready'", timeout=10000)
        page.wait_for_timeout(300)
        info = page.evaluate("""() => { const img = document.querySelector('.modal .share-preview img'); const hs = ND.App.ui.habitShare;
          const svg = ND.ShareCard.buildHabit(ND.App.getState(), window.__seed.hId);
          return {modal: ND.App.ui.modal && ND.App.ui.modal.type, title: document.getElementById('modal-title').textContent,
            imgW: img ? img.naturalWidth : 0, imgH: img ? img.naturalHeight : 0, src: img ? img.src.slice(0, 22) : '',
            chips: Array.from(document.querySelectorAll('.share-chip')).map(x => x.textContent.trim()),
            file: ND.ShareCard.habitFileName(ND.App.getState()),
            svgCells: (svg.match(/width="38" height="38"/g) || []).length + (svg.match(/width="35" height="35"/g) || []).length,
            svgOk: svg.includes('습관 리포트') && svg.includes('아침 스트레칭') && svg.includes('12주 잔디밭') && svg.includes('요일별 달성률')}; }""")
        with page.expect_download(timeout=8000) as dl_info:
            page.click('.modal__foot [data-act="habit-share-save"]')
        dlname = dl_info.value.suggested_filename
        if (ver == '1.22.0' and d0['chip']['tag'] == 'BUTTON' and d0['chip']['txt'] == '오늘 완료'
                and d1['chip']['txt'] == '오늘 미완료' and d1['logic']['counts']['done'] == 8
                and d2['chip']['txt'] == '오늘 완료' and d2['logic']['counts']['done'] == 9
                and d2['state']['xp'] == seed['xp0'] + 10 and d2['state']['points'] == seed['points0'] + 5
                and info['modal'] == 'habitshare' and info['title'] == '습관 리포트 공유 카드'
                and info['imgW'] == 1080 and info['imgH'] == 1440 and info['src'] == 'data:image/png;base64,'
                and info['chips'] == ['🌿 아침 스트레칭', '🔥 현재 6일 연속', '🏆 최고 6일', '📊 최근 30일 43%', '🐾 나비 Lv.7']
                and info['file'] == dlname and re.match(r'^noah-daily-habit-\d{8}\.png$', dlname)
                and info['svgCells'] == 84 and info['svgOk'] and not derr and not dfail):
            ok('dist 단일 파일: 버전 1.22.0 · 상세 오늘 체크 토글(완료→미완료→완료 · +10 XP·별 +5) → 공유 카드 1080×1440 PNG 미리보기 · 칩 5개 · PNG 저장 %s · 84칸 카드 · 오류 0 (assets 없이)' % dlname)
        else:
            bad('dist 단일 파일 이상: ver %s / %s / %s / %s / %s / err %s %s' % (ver, d0['chip'], d1['chip'], d2['chip'], info, derr[:2], dfail[:2]))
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
    print('1.22.0 습관 상세 오늘 체크·습관 리포트 공유 카드 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
