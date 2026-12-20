#!/usr/bin/env python3
"""NOAH Daily 1.22.0 신규 검증: 주간 리포트 총평 · 공유 카드.

확인 항목
  · 정적: 버전 1.22.0 · sw 캐시 noah-daily-v1.22.0-1 · data(새 저장 필드 없음) ·
    logic(weekPeriod·weekCompare·weekReportLine 16종 분기 · perfectDays·bestWeekday·topCategory) ·
    app(weeklyReportHtml 한 줄 총평·지난주 비교·진행 중 안내·공유 카드 버튼 · openWeekShare·modalWeekShare·ACTIONS 3종·weekshare) ·
    sharecard(weekStats·buildWeek·weekPng·weekFileName·weekSystemShare · 1080×1440) ·
    css(1.22.0 블록 · wr-line·wr-cmp·wr-progress·wr-share-btn · keep-all · 360 이하) ·
    docs/v1.19.0.md·docs/v1.19.0-references.md·README · dist 1.22.0/data URI 93/용량
  · 로직: 빈 주 · 이번 주 수치(총 완료·평균 달성률·최고 연속·완벽한 날·활발한 요일·잘 지킨 카테고리·할 일/습관 분리) ·
    지난주 비교(증감·그대로·기록 없음) · 총평 조건 분기 16종(각 문장·이모지·숫자) · 같은 데이터=같은 문장 ·
    다른 데이터=다른 문장 · 읽기 전용(상태 불변)
  · 화면(390×844 · 320×568): 통계 탭 주간 리포트 안 총평·지난주 비교·진행 중 안내·공유 카드 버튼(44px) ·
    강한 주/약한 주/빈 주에서 문장이 달라짐 · 공유 카드 미리보기 시트(제목·이미지 1080×1440·칩 5개·안내) ·
    PNG 저장(파일 이름 noah-daily-weekly-YYYYMMDD.png·토스트) · 기기 공유 버튼(지원 시) · 카드 SVG 구성(7일 막대·요약·총평·캐릭터/레벨·날짜 범위·지난주 비교) ·
    390/320 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 콘솔·페이지·요청 오류 0
  · dist 단일 파일(assets 없이): 1.22.0 실행 · 주간 총평·비교·공유 카드 미리보기 · 오류 0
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
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v1190test')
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
# 강한 주: 최근 7일 매일 4개(건강 2·공부 1·정리 1) 중 어제까지는 전부, 오늘은 2개 완료.
# 지난주: 7일 매일 2개(건강) 중 4일만 1개 완료 → 달성률 29%, 완료 4개.
SEED_STRONG = r"""(opts) => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  const L = ND.Logic, T = L.todayKey();
  function add(date, title, cat, done) {
    const t = L.saveTask(st, {title: title, date: date, time: '', priority: 'normal', category: cat, memo: '', steps: []}).task;
    if (done) { t.done = true; t.doneAt = date + 'T10:00:00.000Z'; }
    return t;
  }
  for (let i = 6; i >= 0; i--) {
    const k = L.addDays(T, -i);
    const full = i >= 1;
    add(k, '물 마시기', 'health', full || true);
    add(k, '산책하기', 'health', full || true);
    add(k, '공부하기', 'study', full);
    add(k, '정리하기', 'home', full);
  }
  for (let i = 13; i >= 7; i--) {
    const k = L.addDays(T, -i);
    add(k, '지난주 물 마시기', 'health', i >= 10);
    add(k, '지난주 산책', 'health', false);
  }
  ND.Storage.save(st); ND.App.setState(st);
  const r = L.weekReport(st);
  window.__seed = {T: T, y: L.addDays(T, -1), from: r.from, to: r.to, prevFrom: r.prevFrom, prevTo: r.prevTo,
    fileName: 'noah-daily-weekly-' + T.replace(/-/g, '') + '.png'};
  const nav = document.querySelector('.nav-item[data-tab="stats"]'); if (nav) nav.click();
}"""

SEED_WEAK = r"""(opts) => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  const L = ND.Logic, T = L.todayKey();
  function add(date, title, cat, done) {
    const t = L.saveTask(st, {title: title, date: date, time: '', priority: 'normal', category: cat, memo: '', steps: []}).task;
    if (done) { t.done = true; t.doneAt = date + 'T10:00:00.000Z'; }
    return t;
  }
  add(L.addDays(T, -1), '물 마시기', 'health', true);
  add(L.addDays(T, -1), '정리하기', 'home', false);
  add(L.addDays(T, -3), '공부하기', 'study', true);
  add(L.addDays(T, -3), '정리하기', 'home', false);
  ND.Storage.save(st); ND.App.setState(st);
  const r = L.weekReport(st);
  window.__weak = {line: L.weekReportLine(r)};
  const nav = document.querySelector('.nav-item[data-tab="stats"]'); if (nav) nav.click();
}"""

SEED_EMPTY = r"""(opts) => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  ND.Storage.save(st); ND.App.setState(st);
  const r = ND.Logic.weekReport(st);
  window.__empty = {line: ND.Logic.weekReportLine(r)};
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
    share = open(os.path.join(ROOT, 'js', 'sharecard.js'), encoding='utf-8').read()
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
    if './js/app.js' in sw and './js/logic.js' in sw and './js/sharecard.js' in sw and './css/style.css' in sw:
        ok('sw.js SHELL 유지 (app·logic·sharecard·style 포함)')
    else:
        bad('sw.js SHELL 누락')

    need_logic = ['weekPeriod: function', 'weekCompare: function', 'weekReportLine: function',
                  "key: 'empty'", "key: 'perfect-week'", "key: 'steady-high'", "key: 'full-streak'",
                  "key: 'streak'", "key: 'perfect-days'", "key: 'perfect-day'", "key: 'category'",
                  "key: 'weekday'", "key: 'up-rate'", "key: 'up-done'", "key: 'many-done'",
                  "key: 'down-rate'", "key: 'same-pace'", "key: 'done'", "key: 'start'",
                  'perfectDays: perfectDays', 'bestWeekday: bestWeekday', 'topCategory: topCategory',
                  'categoryRangeStats(state, days[0].key, end)',
                  '지난주에는 기록이 없어 비교할 수 없어요.', 'cur.compare = Logic.weekCompare(cur, prev)',
                  'tasksDone: tasksDone, tasksTotal: tasksTotal', 'habitsDone: habitsDone, habitsTotal: habitsTotal']
    miss = [n for n in need_logic if n not in logic]
    if not miss:
        ok('logic.js: weekPeriod·weekCompare·weekReportLine 16종 분기 · perfectDays·bestWeekday·topCategory · 할 일/습관 분리 · 지난주 비교')
    else:
        bad('logic.js 누락: %s' % ', '.join(miss))

    need_app = ['function weekRangeLabel', 'function weeklyReportHtml', 'id="weekly-line"', '이번 주 한 줄 총평',
                'id="weekly-compare"', "trend = !cmp.hasPrev ? '🕰️'", 'id="weekly-progress"',
                '오늘은 아직 진행 중이에요. 오늘 완료를 더하면 총평이 바뀔 수 있어요.',
                'data-act="week-share-open"', 'id="weekly-share-btn"', '이번 주 리포트 공유 카드',
                'weekShare: null,', 'weekToken: 0,', 'function openWeekShare', 'function modalWeekShare',
                "m.type === 'weekshare'", "'week-share-open':", "'week-share-save':", "'week-share-system':",
                'ND.ShareCard.weekPng(state)', 'ND.ShareCard.weekFileName(state)', 'ND.ShareCard.weekSystemShare(state)',
                "1080×1440 PNG · ", '지난주 기록 없음']
    miss = [n for n in need_app if n not in app]
    if not miss:
        ok('app.js: 주간 리포트 총평·지난주 비교·진행 중 안내·공유 카드 버튼 · openWeekShare·modalWeekShare · ACTIONS 3종')
    else:
        bad('app.js 누락: %s' % ', '.join(miss))

    need_share = ['function weekStats', 'function buildWeek', 'function weekPng', 'function weekFileName',
                  'function weekSystemShare', "return 'noah-daily-weekly-' + String(ND.Logic.todayKey()).replace(/-/g, '') + '.png'",
                  '주간 리포트', '최근 7일 루틴 달성률', '이번 주 한 줄 총평', '지난주 비교', '가장 활발한 요일',
                  '평균 달성률', '총 완료', '최고 연속', 'weekStats: weekStats', 'buildWeek: buildWeek',
                  'weekPng: weekPng', 'weekFileName: weekFileName', 'weekSystemShare: weekSystemShare',
                  'NOAH Daily — 이번 주 리포트']
    miss = [n for n in need_share if n not in share]
    if not miss:
        ok('sharecard.js: weekStats·buildWeek(7일 막대·요약 타일·총평·비교·캐릭터/레벨) · weekPng·weekFileName·weekSystemShare · 내보내기')
    else:
        bad('sharecard.js 누락: %s' % ', '.join(miss))

    need_css = ['1.19.0: 주간 리포트', '.wr-line', '.wr-line__label', '.wr-line__emoji', '.wr-line__text',
                '.wr-cmp', '.wr-cmp__icon', '.wr-cmp__text', '.wr-cmp__sub', '.wr-progress', '.wr-share-btn',
                'min-height: var(--tap)', 'text-wrap: balance']
    miss = [n for n in need_css if n not in css]
    block = css[css.find('1.19.0: 주간 리포트'):]
    if not miss and 'word-break: keep-all;' in block and '@media (max-width: 360px)' in block:
        ok('style.css: 1.22.0 블록(wr-line·wr-cmp·wr-progress·wr-share-btn 44px · keep-all · 360 이하 보정)')
    else:
        bad('style.css 누락: %s' % ', '.join(miss))

    for fn, min_kb, label in (('v1.19.0.md', 5.0, 'docs/v1.19.0.md'), ('v1.19.0-references.md', 1.0, 'docs/v1.19.0-references.md')):
        p = os.path.join(ROOT, 'docs', fn)
        if os.path.exists(p) and os.path.getsize(p) >= min_kb * 1024:
            ok('%s 문서 존재 (%.1fKB)' % (label, os.path.getsize(p) / 1024))
        else:
            bad('%s 없음/너무 짧음' % label)
    ref_path = os.path.join(ROOT, 'docs', 'v1.19.0-references.md')
    ref = open(ref_path, encoding='utf-8').read() if os.path.exists(ref_path) else ''
    names = ['Streaks', 'Todoist', 'Afternoon', 'Aura', 'Feymi', 'MoveTogether']
    miss = [n for n in names if n not in ref]
    if not miss and 'https://' in ref:
        ok('docs/v1.19.0-references.md: 주간 리포트·공유 카드 사례 6곳(%s) 공개 도움말 링크' % ', '.join(names))
    else:
        bad('레퍼런스 누락: %s' % ', '.join(miss))
    if ('1.22.0' in readme and 'docs/v1.19.0.md' in readme and 'v1.19.0-references.md' in readme
            and '한 줄 총평' in readme and '이번 주 리포트 공유 카드' in readme and 'docs/v1.18.0.md' in readme):
        ok('README.md: 1.22.0·주간 리포트 총평·공유 카드·docs 링크(변경 설명·레퍼런스) 반영 · 이전 문서 링크 유지')
    else:
        bad('README.md 1.22.0 반영 부족')
    if ("version: '1.22.0'" in dist and 'weekReportLine' in dist and 'buildWeek' in dist and 'wr-line' in dist
            and 'week-share-open' in dist and 'weekFileName' in dist and 'modalWeekShare' in dist):
        ok('dist 단일 파일 1.19.0: 주간 총평·공유 카드 코드·스타일 포함')
    else:
        bad('dist 에 1.22.0 주간 리포트 기능이 없음')
    dkb = os.path.getsize(dist_path) / 1024
    duri = len(re.findall(r'data:image/(?:webp|png|jpeg);base64,', dist))
    if duri == 93 and 2700 < dkb < 2900:
        ok('dist: %.1fKB (1.18.0 2,709.1KB 대비 %+.1fKB) · data URI %d개(그림 자산 그대로) · 2,900KB 미만' % (dkb, dkb - 2709.1, duri))
    else:
        bad('dist 용량/데이터URI 이상: %.1fKB · %d개' % (dkb, duri))


# ── 2. 로직 검증 ────────────────────────────────────────────────────────────
LOGIC_JS = r"""() => {
  const out = {};
  const L = ND.Logic;
  function base() { const s = ND.createState(); s.onboarded = true; return s; }
  function add(s, date, title, cat, done) {
    const t = L.saveTask(s, {title: title, date: date, time: '', priority: 'normal', category: cat, memo: '', steps: []}).task;
    if (done) { t.done = true; t.doneAt = date + 'T10:00:00.000Z'; }
    return t;
  }
  const T = L.todayKey();

  /* 0) 빈 주 */
  const e = base();
  const eSnap = JSON.stringify(e);
  const er = L.weekReport(e);
  const el = L.weekReportLine(er);
  out.empty = {hasData: er.hasData, totalAll: er.totalAll, totalDone: er.totalDone, avgRate: er.avgRate,
    activeDays: er.activeDays, perfectDays: er.perfectDays, bestStreak: er.bestStreak, bestWeekday: er.bestWeekday,
    topCategory: er.topCategory, hasPrev: er.compare.hasPrev, cmpText: er.compare.text, cmpShort: er.compare.short,
    prevFrom: er.prevFrom, prevTo: er.prevTo, expectPrevFrom: L.addDays(er.from, -7), expectPrevTo: L.addDays(er.to, -7),
    lineKey: el.key, lineText: el.text, lineEmoji: el.emoji, same: JSON.stringify(e) === eSnap};

  /* 1) 강한 주 — 최근 7일 4개/일(어제까지 4개, 오늘 2개) / 지난주 2개 중 4일 1개 */
  const s = base();
  for (let i = 6; i >= 0; i--) {
    const k = L.addDays(T, -i); const full = i >= 1;
    add(s, k, '물 마시기', 'health', true);
    add(s, k, '산책하기', 'health', true);
    add(s, k, '공부하기', 'study', full);
    add(s, k, '정리하기', 'home', full);
  }
  for (let i = 13; i >= 7; i--) {
    const k = L.addDays(T, -i);
    add(s, k, '지난주 물 마시기', 'health', i >= 10);
    add(s, k, '지난주 산책', 'health', false);
  }
  const sSnap = JSON.stringify(s);
  const r = L.weekReport(s);
  const line = L.weekReportLine(r);
  out.strong = {
    from: r.from, to: r.to, daysLen: r.days.length, dayKeys: r.days.map(d => d.key),
    totalDone: r.totalDone, totalAll: r.totalAll, tasksDone: r.tasksDone, tasksTotal: r.tasksTotal,
    habitsDone: r.habitsDone, habitsTotal: r.habitsTotal,
    avgRate: r.avgRate, avgPct: Math.round(r.avgRate * 100), activeDays: r.activeDays,
    perfectDays: r.perfectDays, bestStreak: r.bestStreak, currentStreak: r.currentStreak,
    bestWeekday: r.bestWeekday, bestDay: r.bestDay && {key: r.bestDay.key, rate: r.bestDay.rate, done: r.bestDay.done},
    topCategory: r.topCategory,
    hasPrev: r.compare.hasPrev, rateDiff: r.compare.rateDiff, doneDiff: r.compare.doneDiff,
    prevAvgPct: r.compare.prevAvgPct, prevDone: r.compare.prevDone, prevLabel: r.compare.prevLabel,
    prevFrom: r.prevFrom, prevTo: r.prevTo, expectPrevFrom: L.addDays(r.from, -7), expectPrevTo: L.addDays(r.to, -7),
    cmpText: r.compare.text, cmpShort: r.compare.short,
    lineKey: line.key, lineText: line.text, lineEmoji: line.emoji, lineAgain: L.weekReportLine(L.weekReport(s)).text,
    same: JSON.stringify(s) === sSnap, weekdayOfY: ND.WEEKDAYS[L.weekdayOf(L.addDays(T, -1))]
  };

  /* 2) 약한 주 — 이번 주 2개 완료, 지난주 기록 없음 */
  const w = base();
  add(w, L.addDays(T, -1), '물 마시기', 'health', true);
  add(w, L.addDays(T, -1), '정리하기', 'home', false);
  add(w, L.addDays(T, -3), '공부하기', 'study', true);
  add(w, L.addDays(T, -3), '정리하기', 'home', false);
  const wr = L.weekReport(w);
  const wl = L.weekReportLine(wr);
  out.weak = {totalDone: wr.totalDone, totalAll: wr.totalAll, activeDays: wr.activeDays,
    avgPct: Math.round(wr.avgRate * 100), perfectDays: wr.perfectDays, bestStreak: wr.bestStreak,
    bestWeekdayDone: wr.bestWeekday && wr.bestWeekday.done, topCategoryDone: wr.topCategory && wr.topCategory.done,
    hasPrev: wr.compare.hasPrev, cmpText: wr.compare.text, lineKey: wl.key, lineText: wl.text};

  /* 3) 습관 분리 — 습관 포함 합계와 할 일/습관 나눠 세기 */
  const h = base();
  const hb = L.saveHabit(h, {title: '아침 스트레칭', days: [0,1,2,3,4,5,6], category: 'health'}).habit;
  hb.createdAt = '2026-11-01T00:00:00.000Z';
  add(h, T, '할 일 하나', 'work', true);
  h.habitLog[L.habitKey(hb.id, T)] = {done: true, doneAt: T + 'T08:00:00.000Z'};
  h.habitLog[L.habitKey(hb.id, L.addDays(T, -1))] = {done: false, doneAt: null};
  const hr = L.weekReport(h);
  out.habit = {totalDone: hr.totalDone, totalAll: hr.totalAll, tasksDone: hr.tasksDone, tasksTotal: hr.tasksTotal,
    habitsDone: hr.habitsDone, habitsTotal: hr.habitsTotal, activeDays: hr.activeDays, perfectDays: hr.perfectDays};

  /* 4) 지난주 비교 — 그대로 / 완료만 증가 / 달성률 하락 */
  const mk = (avg, done) => ({avgRate: avg, totalDone: done, totalAll: 10, activeDays: 2});
  out.cmp = {
    same: L.weekCompare(mk(0.5, 5), mk(0.5, 5)),
    doneUp: L.weekCompare(mk(0.5, 8), mk(0.5, 5)),
    down: L.weekCompare(mk(0.2, 1), mk(0.8, 6)),
    up: L.weekCompare(mk(0.9, 9), mk(0.5, 4)),
    none: L.weekCompare(mk(0.5, 5), {avgRate: 0, totalDone: 0, totalAll: 0, activeDays: 0, from: '2026-12-08', to: '2026-12-14'}),
    rounding: L.weekCompare(mk(0.714, 5), mk(0.286, 5))
  };

  /* 5) 총평 조건 분기 16종 */
  const cases = [
    ['empty', {totalAll: 0, totalDone: 0, avgRate: 0, activeDays: 0, perfectDays: 0, bestStreak: 0, compare: {hasPrev: false}}],
    ['perfect-week', {totalAll: 20, totalDone: 19, avgRate: 0.95, activeDays: 5, perfectDays: 5, bestStreak: 5, compare: {hasPrev: false}}],
    ['steady-high', {totalAll: 20, totalDone: 16, avgRate: 0.8, activeDays: 5, perfectDays: 0, bestStreak: 4, compare: {hasPrev: false}}],
    ['full-streak', {totalAll: 70, totalDone: 7, avgRate: 0.1, activeDays: 7, perfectDays: 0, bestStreak: 7, compare: {hasPrev: false}}],
    ['streak', {totalAll: 10, totalDone: 5, avgRate: 0.5, activeDays: 5, perfectDays: 0, bestStreak: 5, compare: {hasPrev: false}}],
    ['perfect-days', {totalAll: 14, totalDone: 6, avgRate: 0.43, activeDays: 7, perfectDays: 3, bestStreak: 3, compare: {hasPrev: false}}],
    ['perfect-day', {totalAll: 10, totalDone: 2, avgRate: 0.2, activeDays: 5, perfectDays: 1, bestStreak: 1, compare: {hasPrev: false}}],
    ['category', {totalAll: 6, totalDone: 3, avgRate: 0.5, activeDays: 2, perfectDays: 0, bestStreak: 1,
      bestWeekday: {weekday: '월', done: 2}, topCategory: {icon: '🌿', label: '건강', rate: 1, done: 3}, compare: {hasPrev: false}}],
    ['weekday', {totalAll: 10, totalDone: 4, avgRate: 0.4, activeDays: 3, perfectDays: 0, bestStreak: 2,
      bestWeekday: {weekday: '수', done: 4}, topCategory: {icon: '🎓', label: '공부', rate: 0.5, done: 2}, compare: {hasPrev: false}}],
    ['up-rate', {totalAll: 10, totalDone: 5, avgRate: 0.5, activeDays: 2, perfectDays: 0, bestStreak: 1,
      bestWeekday: {weekday: '월', done: 2}, topCategory: null, compare: {hasPrev: true, rateDiff: 10, doneDiff: 1}}],
    ['up-done', {totalAll: 20, totalDone: 5, avgRate: 0.25, activeDays: 2, perfectDays: 0, bestStreak: 1,
      bestWeekday: {weekday: '월', done: 2}, topCategory: null, compare: {hasPrev: true, rateDiff: 2, doneDiff: 4}}],
    ['many-done', {totalAll: 60, totalDone: 16, avgRate: 0.27, activeDays: 7, perfectDays: 0, bestStreak: 3,
      bestWeekday: {weekday: '월', done: 3}, topCategory: {icon: '🎓', label: '공부', rate: 0.4, done: 2}, compare: {hasPrev: true, rateDiff: 1, doneDiff: 2}}],
    ['down-rate', {totalAll: 10, totalDone: 3, avgRate: 0.3, activeDays: 2, perfectDays: 0, bestStreak: 1,
      bestWeekday: {weekday: '월', done: 2}, topCategory: null, compare: {hasPrev: true, rateDiff: -8, doneDiff: -1}}],
    ['same-pace', {totalAll: 10, totalDone: 5, avgRate: 0.5, activeDays: 2, perfectDays: 0, bestStreak: 1,
      bestWeekday: {weekday: '월', done: 2}, topCategory: null, compare: {hasPrev: true, rateDiff: 0, doneDiff: 0}}],
    ['done', {totalAll: 10, totalDone: 2, avgRate: 0.2, activeDays: 1, perfectDays: 0, bestStreak: 1,
      bestWeekday: {weekday: '월', done: 2}, topCategory: null, compare: {hasPrev: false}}],
    ['start', {totalAll: 5, totalDone: 0, avgRate: 0, activeDays: 2, perfectDays: 0, bestStreak: 0,
      bestWeekday: null, topCategory: null, compare: {hasPrev: false}}]
  ];
  out.branches = cases.map(c => { const l = L.weekReportLine(c[1]); return {expect: c[0], key: l.key, emoji: l.emoji, text: l.text}; });
  /* 같은 데이터 → 같은 문장 / 다른 데이터 → 다른 문장 (같은 분기라도 숫자가 다르면 문장이 달라짐) */
  const p3 = L.weekReportLine({totalAll: 14, totalDone: 6, avgRate: 0.43, activeDays: 7, perfectDays: 3, bestStreak: 3, compare: {hasPrev: false}});
  const p4 = L.weekReportLine({totalAll: 14, totalDone: 8, avgRate: 0.57, activeDays: 7, perfectDays: 4, bestStreak: 4, compare: {hasPrev: false}});
  const st3a = L.weekReportLine(cases[3][1]);
  const st3b = L.weekReportLine(cases[3][1]);
  out.determinism = {sameBranchSameData: st3a.text === st3b.text, diffPerfect: p3.text !== p4.text, p3: p3.text, p4: p4.text};
  return out;
}"""


def logic_checks(page):
    print('· 2. 로직 (weekPeriod·weekCompare·weekReportLine)')
    r = page.evaluate(LOGIC_JS)

    e = r['empty']
    if (not e['hasData'] and e['totalAll'] == 0 and e['totalDone'] == 0 and e['avgRate'] == 0 and e['activeDays'] == 0
            and e['perfectDays'] == 0 and e['bestStreak'] == 0 and e['bestWeekday'] is None and e['topCategory'] is None
            and not e['hasPrev'] and e['cmpText'] == '지난주에는 기록이 없어 비교할 수 없어요.' and e['cmpShort'] == '지난주 기록 없음'
            and e['prevFrom'] == e['expectPrevFrom'] and e['prevTo'] == e['expectPrevTo']
            and e['lineKey'] == 'empty' and '아직 기록이 없어요' in e['lineText'] and e['lineEmoji'] == '🌱' and e['same']):
        ok('빈 주: totalAll 0·hasData false·지난주 비교 「기록 없음」·이전 7일 구간 · 총평 empty 「이번 주는 아직 기록이 없어요…」 · 상태 불변')
    else:
        bad('빈 주 이상: %s' % e)

    s = r['strong']
    tc = s['topCategory'] or {}
    bw = s['bestWeekday'] or {}
    if (s['daysLen'] == 7 and s['totalDone'] == 26 and s['totalAll'] == 28 and s['tasksDone'] == 26 and s['tasksTotal'] == 28
            and s['habitsDone'] == 0 and s['habitsTotal'] == 0
            and s['avgPct'] == 93 and s['activeDays'] == 7 and s['perfectDays'] == 6 and s['bestStreak'] == 7
            and bw.get('done') == 4 and bw.get('weekday') == s['weekdayOfY']
            and (s['bestDay'] or {}).get('rate') == 1 and (s['bestDay'] or {}).get('done') == 4
            and tc.get('id') == 'health' and tc.get('done') == 14 and tc.get('total') == 14
            and s['same'] and s['lineAgain'] == s['lineText']
            and s['lineKey'] == 'perfect-week' and s['lineEmoji'] == '🏆'
            and s['lineText'] == '이번 주 평균 달성률 93%! 완벽에 가까운 한 주였어요.'):
        ok('강한 주: 7일·26/28 완료 · 평균 93%% · 완벽한 날 6일 · 최고 연속 7일 · 가장 활발한 요일(어제 요일 %s · 완료 4개) · 잘 지킨 카테고리 건강 14/14 · 총평 「평균 달성률 93%%!…」 · 상태 불변' % s['weekdayOfY'])
    else:
        bad('강한 주 계산 이상: %s' % s)
    if (s['hasPrev'] and s['prevAvgPct'] == 29 and s['prevDone'] == 4 and s['rateDiff'] == 64 and s['doneDiff'] == 22
            and s['cmpText'] == '지난주보다 달성률 +64%p · 완료 +22개'
            and s['cmpShort'] == '달성률 +64%p · 완료 +22개'
            and s['prevFrom'] == s['expectPrevFrom'] and s['prevTo'] == s['expectPrevTo']
            and '12월' in s['prevLabel'] and '~' in s['prevLabel']):
        ok('지난주 비교(강한 주): 이전 7일 구간 %s~%s · 달성률 29%% → 93%% (+64%%p) · 완료 4 → 26개 (+22개) · 「%s」' % (s['prevFrom'], s['prevTo'], s['cmpText']))
    else:
        bad('지난주 비교 이상: %s' % s)

    w = r['weak']
    if (w['totalDone'] == 2 and w['totalAll'] == 4 and w['activeDays'] == 2 and w['avgPct'] == 50 and w['perfectDays'] == 0
            and w['bestStreak'] == 1 and w['bestWeekdayDone'] == 1 and w['topCategoryDone'] == 1
            and not w['hasPrev'] and w['cmpText'] == '지난주에는 기록이 없어 비교할 수 없어요.'
            and w['lineKey'] == 'done' and w['lineText'] == '완료 2개. 작은 실천이 이번 주를 채웠어요.'):
        ok('약한 주: 완료 2/4 · 평균 50% · 완벽한 날 0 · 활발한 요일 1개·카테고리 1개(분기 미충족) · 지난주 기록 없음 · 총평 done 「완료 2개…」')
    else:
        bad('약한 주 계산 이상: %s' % w)

    h = r['habit']
    if (h['totalDone'] == 2 and h['totalAll'] == 8 and h['tasksDone'] == 1 and h['tasksTotal'] == 1
            and h['habitsDone'] == 1 and h['habitsTotal'] == 7 and h['activeDays'] == 7 and h['perfectDays'] == 1):
        ok('할 일/습관 분리: 할 일 1/1 · 습관 1/7 · 합계 2/8 · 루틴 있던 7일(습관 매일) · 완벽한 날 1일')
    else:
        bad('습관 분리 이상: %s' % h)

    c = r['cmp']
    if (c['same']['rateDiff'] == 0 and c['same']['doneDiff'] == 0 and c['same']['text'] == '지난주보다 달성률 그대로 · 완료 그대로'
            and c['doneUp']['text'] == '지난주보다 달성률 그대로 · 완료 +3개'
            and c['up']['text'] == '지난주보다 달성률 +40%p · 완료 +5개'
            and c['down']['text'] == '지난주보다 달성률 -60%p · 완료 -5개'
            and not c['none']['hasPrev'] and c['none']['short'] == '지난주 기록 없음'
            and c['rounding']['text'] == '지난주보다 달성률 +43%p · 완료 그대로'):
        ok('weekCompare: 그대로 · 완료만 증가(+3개) · 상승(+40%p/+5개) · 하락(-60%p/-5개) · 기록 없음 · 반올림(+43%p)')
    else:
        bad('weekCompare 이상: %s' % c)

    br = r['branches']
    keys = [b['key'] for b in br]
    exp = [b['expect'] for b in br]
    texts = [b['text'] for b in br]
    emojis = [b['emoji'] for b in br]
    if keys == exp and len(set(keys)) == 16 and len(set(texts)) == 16 and len(set(emojis)) == 16:
        ok('총평 조건 분기 16종 모두 도달 · 문장 16개·이모지 16개 모두 다름 (%s)' % ', '.join(keys))
    else:
        bad('총평 분기 이상: keys=%s / unique texts=%d emojis=%d' % (keys, len(set(texts)), len(set(emojis))))
    need_parts = {
        'perfect-week': ['93%' if False else '95%', '완벽에 가까운'],
        'steady-high': ['80%', '꾸준함이 빛난'],
        'full-streak': ['7일 연속', '완료 7개'],
        'streak': ['5일 연속'],
        'perfect-days': ['3일', '100%'],
        'perfect-day': ['1일', '100%'],
        'category': ['🌿 건강', '100%'],
        'weekday': ['수요일', '4개'],
        'up-rate': ['+10%p', '올랐어요'],
        'up-done': ['+4개', '늘었어요'],
        'many-done': ['16개'],
        'down-rate': ['-8%p', '다시 이어 가요'],
        'same-pace': ['50%', '꾸준함도 실력'],
        'done': ['완료 2개'],
        'start': ['5개', '시작 단계']
    }
    by = {b['key']: b['text'] for b in br}
    miss = [k for k, parts in need_parts.items() if any(p not in by.get(k, '') for p in parts)]
    if not miss:
        ok('총평 문장에 그 주의 숫자·표현이 들어감 (95%·80%·7일/5일 연속·3일/1일 100%·🌿 건강 100%·수요일 4개·+10%p·+4개·16개·-8%p·50%·2개·5개)')
    else:
        bad('총평 문장 내용 누락: %s → %s' % (miss, [by.get(k) for k in miss]))

    d = r['determinism']
    if d['sameBranchSameData'] and d['diffPerfect'] and '3일' in d['p3'] and '4일' in d['p4']:
        ok('같은 데이터 = 같은 문장(두 번 호출 동일) · 다른 데이터 = 다른 문장(완벽한 날 3일 「%s」 vs 4일 「%s」)' % (d['p3'], d['p4']))
    else:
        bad('결정성 이상: %s' % d)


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
        page.wait_for_timeout(650)
        logic_checks(page)

        # ── A. 강한 주 — 통계 탭 주간 리포트 (390)
        page.evaluate(SEED_STRONG, {})
        page.wait_for_timeout(520)
        a = page.evaluate("""() => { const el = document.querySelector('#weekly-report'); const ln = document.querySelector('#weekly-line');
          const cmp = document.querySelector('#weekly-compare'); const prog = document.querySelector('#weekly-progress');
          const btn = document.querySelector('#weekly-share-btn'); const br = btn ? btn.getBoundingClientRect() : null;
          const card = el.querySelector('.weekly-report');
          const kids = Array.from(card.children).map(x => x.id || x.className.split(' ')[0]);
          return {has: !!el, lineLabel: (ln && ln.querySelector('.wr-line__label') || {}).textContent,
            lineText: (ln && ln.querySelector('.wr-line__text') || {}).textContent,
            lineEmoji: (ln && ln.querySelector('.wr-line__emoji') || {}).textContent,
            cmpText: (cmp && cmp.querySelector('.wr-cmp__text') || {}).textContent,
            cmpSub: (cmp && cmp.querySelector('.wr-cmp__sub') || {}).textContent,
            cmpIcon: (cmp && cmp.querySelector('.wr-cmp__icon') || {}).textContent,
            cmpNone: cmp ? cmp.classList.contains('is-none') : null,
            prog: prog ? prog.textContent : null,
            btnText: btn ? btn.textContent : null, btnH: br ? Math.round(br.height) : 0,
            kids: kids, cols: card.querySelectorAll('.wr-col').length,
            chips: card.querySelectorAll('.wr-sum__item').length,
            lineTextColor: ln ? getComputedStyle(ln.querySelector('.wr-line__text')).color : '',
            lineBg: ln ? getComputedStyle(ln).backgroundColor : '',
            seed: window.__seed, ver: ND.APP.version,
            state: (() => { const r = ND.Logic.weekReport(ND.App.getState()); const l = ND.Logic.weekReportLine(r);
              return {line: l.text, emoji: l.emoji, cmp: r.compare.text, prevLabel: r.compare.prevLabel, prevPct: r.compare.prevAvgPct, prevDone: r.compare.prevDone}; })()}; }""")
        if (a['has'] and a['lineLabel'] == '이번 주 한 줄 총평'
                and a['lineText'] == a['state']['line'] and a['lineEmoji'] == a['state']['emoji']
                and a['lineText'] == '이번 주 평균 달성률 93%! 완벽에 가까운 한 주였어요.' and a['lineEmoji'] == '🏆'
                and a['cmpText'] == a['state']['cmp'] and a['cmpText'] == '지난주보다 달성률 +64%p · 완료 +22개'
                and a['cmpIcon'] == '📈' and not a['cmpNone']
                and a['state']['prevLabel'] in a['cmpSub'] and ('달성률 %d%%' % a['state']['prevPct']) in a['cmpSub']
                and ('완료 %d개' % a['state']['prevDone']) in a['cmpSub']
                and a['prog'] == '⏳ 오늘은 아직 진행 중이에요. 오늘 완료를 더하면 총평이 바뀔 수 있어요.'
                and a['btnText'] and '이번 주 리포트 공유 카드' in a['btnText'] and a['btnH'] >= 44
                and a['cols'] == 7 and a['chips'] == 3):
            ok('강한 주 통계 탭: 한 줄 총평 「🏆 이번 주 평균 달성률 93%!…」 · 지난주 비교 「📈 지난주보다 달성률 +64%p · 완료 +22개」+이전 7일 수치 · 진행 중 안내 · 「이번 주 리포트 공유 카드」 버튼 44px')
        else:
            bad('강한 주 주간 리포트 UI 이상: %s' % a)
        if a['kids'][-4:] == ['weekly-line', 'weekly-compare', 'weekly-progress', 'weekly-share-btn']:
            ok('주간 리포트 카드 구성 순서: 요약 3칸 → 7일 차트 → 안내 줄 → 한 줄 총평 → 지난주 비교 → 진행 중 안내 → 공유 카드 버튼')
        else:
            bad('카드 구성 순서 이상: %s' % a['kids'])
        if a['ver'] == '1.22.0':
            ok('실행 버전 1.22.0')
        else:
            bad('실행 버전 이상: %s' % a['ver'])

        # 스크린샷용 스크롤
        page.evaluate("() => document.getElementById('weekly-report').scrollIntoView({block: 'start'})")
        page.wait_for_timeout(260)
        page.screenshot(path=os.path.join(OUT, 'stats-strong-390.png'))

        # ── B. 약한 주·빈 주에서 문장이 달라지는지 (DOM)
        page.evaluate(SEED_WEAK, {})
        page.wait_for_timeout(420)
        wk = page.evaluate("""() => ({line: document.querySelector('#weekly-line .wr-line__text').textContent,
          emoji: document.querySelector('#weekly-line .wr-line__emoji').textContent,
          cmp: document.querySelector('#weekly-compare .wr-cmp__text').textContent,
          cmpNone: document.querySelector('#weekly-compare').classList.contains('is-none'),
          icon: document.querySelector('#weekly-compare .wr-cmp__icon').textContent,
          expect: window.__weak.line})""")
        if (wk['line'] == '완료 2개. 작은 실천이 이번 주를 채웠어요.' and wk['emoji'] == '🌿'
                and wk['cmp'] == '지난주에는 기록이 없어 비교할 수 없어요.' and wk['cmpNone'] and wk['icon'] == '🕰️'
                and wk['line'] == wk['expect']['text']):
            ok('약한 주: 총평 「🌿 완료 2개…」 · 지난주 비교 「🕰️ 지난주에는 기록이 없어…」 · is-none·기록 없음 아이콘')
        else:
            bad('약한 주 UI 이상: %s' % wk)

        page.evaluate(SEED_EMPTY, {})
        page.wait_for_timeout(420)
        em = page.evaluate("""() => ({line: document.querySelector('#weekly-line .wr-line__text').textContent,
          emoji: document.querySelector('#weekly-line .wr-line__emoji').textContent,
          cmp: document.querySelector('#weekly-compare .wr-cmp__text').textContent,
          prog: (document.getElementById('weekly-progress') || {}).textContent,
          btn: !!document.getElementById('weekly-share-btn'), expect: window.__empty.line})""")
        if (em['line'] == '이번 주는 아직 기록이 없어요. 작은 실천 하나로 시작해 볼까요?' and em['emoji'] == '🌱'
                and em['cmp'] == '지난주에는 기록이 없어 비교할 수 없어요.' and em['prog'] and em['btn']
                and em['line'] == em['expect']['text']):
            ok('빈 주: 총평 「🌱 이번 주는 아직 기록이 없어요…」 · 지난주 비교 기록 없음 · 진행 중 안내·공유 버튼 유지')
        else:
            bad('빈 주 UI 이상: %s' % em)
        page.evaluate("() => document.getElementById('weekly-report').scrollIntoView({block: 'start'})")
        page.wait_for_timeout(200)
        page.screenshot(path=os.path.join(OUT, 'stats-empty-390.png'))
        if len({a['lineText'], wk['line'], em['line']}) == 3:
            ok('같은 화면에서도 데이터가 다르면 다른 문장(강한 주/약한 주/빈 주 3종 모두 다름)')
        else:
            bad('데이터별 문장이 구분되지 않음')

        # ── C. 공유 카드 미리보기 시트 · PNG 저장 (390)
        page.evaluate(SEED_STRONG, {})
        page.wait_for_timeout(420)
        page.evaluate("() => document.getElementById('weekly-report').scrollIntoView({block: 'start'})")
        page.wait_for_timeout(200)
        page.click('#weekly-share-btn')
        page.wait_for_timeout(1400)
        sh = page.evaluate("""() => { const img = document.querySelector('.modal .share-preview img');
          const chips = Array.from(document.querySelectorAll('.modal .share-chip')).map(x => x.textContent.trim());
          const btn = document.getElementById('weekly-share-btn'); const br = btn ? btn.getBoundingClientRect() : null;
          const hint = Array.from(document.querySelectorAll('.modal .field__hint')).map(x => x.textContent);
          return {modal: ND.App.ui.modal && ND.App.ui.modal.type, title: document.querySelector('#modal-title') ? document.querySelector('#modal-title').textContent : null,
            sub: document.querySelector('.modal__sub') ? document.querySelector('.modal__sub').textContent : null,
            img: !!img, imgW: img ? img.naturalWidth : 0, imgH: img ? img.naturalHeight : 0,
            src: img ? img.src.slice(0, 22) : '', attrW: img ? img.getAttribute('width') : null, attrH: img ? img.getAttribute('height') : null,
            chips: chips, hint: hint, foot: Array.from(document.querySelectorAll('.modal__foot .btn')).map(x => x.textContent.trim()),
            file: ND.ShareCard.weekFileName(ND.App.getState()), seedFile: window.__seed.fileName,
            shareState: ND.App.ui.weekShare && {status: ND.App.ui.weekShare.status, w: ND.App.ui.weekShare.w, h: ND.App.ui.weekShare.h, bytes: ND.App.ui.weekShare.bytes,
              dataUrl: String(ND.App.ui.weekShare.dataUrl).slice(0, 22)},
            hintTxt: hint.join(' | ')}; }""")
        if (sh['modal'] == 'weekshare' and sh['title'] == '이번 주 리포트 공유 카드'
                and sh['sub'] and '기록을 한 장으로 모았어요' in sh['sub']
                and sh['img'] and sh['imgW'] == 1080 and sh['imgH'] == 1440 and sh['attrW'] == '1080' and sh['attrH'] == '1440'
                and sh['src'] == 'data:image/png;base64,' and sh['shareState']['status'] == 'ready'
                and sh['shareState']['w'] == 1080 and sh['shareState']['h'] == 1440 and sh['shareState']['bytes'] > 20000
                and len(sh['chips']) == 5 and sh['chips'][0] == '📊 평균 달성률 93%' and sh['chips'][1] == '완료 26개'
                and sh['chips'][2] == '🔥 최고 연속 7일' and '달성률 +64%p · 완료 +22개' in sh['chips'][3] and '나비 Lv.7' in sh['chips'][4]
                and '1080×1440 PNG' in sh['hintTxt'] and 'KB' in sh['hintTxt'] and '기록으로 만든 카드예요' in sh['hintTxt']
                and sh['foot'] == ['닫기', 'PNG 저장'] and sh['file'] == sh['seedFile']
                and re.match(r'^noah-daily-weekly-\d{8}\.png$', sh['file'])):
            ok('공유 카드 시트: 제목 「이번 주 리포트 공유 카드」 · 1080×1440 PNG 미리보기(%dKB) · 칩 5개(평균 93%%·완료 26개·최고 연속 7일·달성률 +64%%p·나비 Lv.7) · 안내 · 파일 이름 %s' % (sh['shareState']['bytes'] // 1024, sh['file']))
        else:
            bad('공유 카드 시트 이상: %s' % sh)
        page.screenshot(path=os.path.join(OUT, 'share-sheet-390.png'))

        # 카드 SVG 구성 (buildWeek)
        svg = page.evaluate("""() => { const s = ND.ShareCard.weekStats(ND.App.getState()); const svg = ND.ShareCard.buildWeek(ND.App.getState());
          return {w: ND.ShareCard.WIDTH, h: ND.ShareCard.HEIGHT, len: svg.length, head: svg.slice(0, 110),
            hasTitle: svg.includes('주간 리포트'), hasRange: svg.includes(s.rangeTitle), hasAvg: svg.includes('평균 달성률') && svg.includes('>93<'),
            hasDone: svg.includes('총 완료') && svg.includes('>26<'), hasStreak: svg.includes('최고 연속') && svg.includes('>7<'),
            hasLine: svg.includes('이번 주 한 줄 총평') && svg.includes('이번 주 평균 달성률 93%!') && svg.includes('완벽에 가까운 한 주였어요.'),
            hasCmp: svg.includes('지난주 비교') && svg.includes('달성률 +64%p · 완료 +22개'),
            hasChar: svg.includes('나비') && svg.includes('Lv.7') && svg.includes('고양이'),
            hasBestDay: svg.includes('가장 활발한 요일') && svg.includes('최고 7일 연속'),
            barRects: (svg.match(/rx="26"/g) || []).length, days: s.days.map(d => d.weekday + ' ' + d.label).join(','),
            pcts: s.days.map(d => Math.round(d.rate * 100)).join(','), shortRange: s.shortRange, rangeTitle: s.rangeTitle,
            lineKey: s.lineKey, exports: ['weekStats','buildWeek','weekPng','weekFileName','weekSystemShare'].every(k => typeof ND.ShareCard[k] === 'function'),
            canShare: typeof ND.ShareCard.canSystemShare() === 'boolean'}; }""")
        if (svg['w'] == 1080 and svg['h'] == 1440 and svg['len'] > 20000 and svg['hasTitle'] and svg['hasRange']
                and svg['hasAvg'] and svg['hasDone'] and svg['hasStreak'] and svg['hasLine'] and svg['hasCmp']
                and svg['hasChar'] and svg['hasBestDay'] and svg['barRects'] >= 14 and svg['pcts'] == '100,100,100,100,100,100,50'
                and len(svg['days'].split(',')) == 7 and svg['days'].endswith(' 12/21')
                and svg['shortRange'] == '12.15–12.21' and svg['exports'] and svg['canShare']):
            ok('카드 SVG: 1080×1440 · 「주간 리포트」/%s · 7일 막대 7개(100×6·50%%) · 타일 3개 · 한 줄 총평 · 지난주 비교 · 캐릭터 나비 Lv.7 · 가장 활발한 요일·최고 7일 연속' % svg['rangeTitle'])
        else:
            bad('카드 SVG 이상: %s' % svg)

        # PNG 저장 — 다운로드 파일 이름 · 토스트
        with page.expect_download(timeout=8000) as dl_info:
            page.click('.modal__foot [data-act="week-share-save"]')
        dl = dl_info.value
        page.wait_for_timeout(280)
        dlname = dl.suggested_filename
        toast = page.evaluate("() => document.querySelector('.toast') ? document.querySelector('.toast').textContent : ''")
        if dlname == sh['seedFile'] and re.match(r'^noah-daily-weekly-\d{8}\.png$', dlname) \
                and ('PNG 카드를 저장했어요' in toast) and (dlname in toast):
            ok('PNG 저장: 다운로드 파일 이름 %s · 토스트 「PNG 카드를 저장했어요 · %s」' % (dlname, dlname))
        else:
            bad('PNG 저장 이상: file=%s toast=%s' % (dlname, toast))

        # 닫기 → 모달 닫힘
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(280)
        closed = page.evaluate("() => ({modal: ND.App.ui.modal, root: document.querySelector('#modal-root').innerHTML.length})")
        if closed['modal'] is None and closed['root'] == 0:
            ok('공유 시트 「닫기」 → 모달 닫힘(주간 리포트 화면 유지)')
        else:
            bad('모달 닫힘 이상: %s' % closed)

        # 기기 공유(지원 기기 흉내): navigator.canShare/share 를 임시로 넣어 버튼·토스트 확인
        share_mock = page.evaluate("""() => { window.__shareCalled = null;
          try { Object.defineProperty(navigator, 'canShare', {value: () => true, configurable: true});
            Object.defineProperty(navigator, 'share', {value: (p) => { window.__shareCalled = {title: p.title, n: p.files && p.files.length, name: p.files && p.files[0] && p.files[0].name}; return Promise.resolve(); }, configurable: true}); } catch (e) { return {err: String(e)}; }
          return {can: ND.ShareCard.canSystemShare()}; }""")
        if share_mock.get('can'):
            page.click('#weekly-share-btn')
            page.wait_for_timeout(1400)
            sysbtn = page.evaluate("() => ({foot: Array.from(document.querySelectorAll('.modal__foot .btn')).map(x => x.textContent.trim()), hasSys: !!document.querySelector('[data-act=\\\"week-share-system\\\"]')})")
            page.click('[data-act="week-share-system"]')
            page.wait_for_timeout(1600)
            sr = page.evaluate("() => ({called: window.__shareCalled, toasts: Array.from(document.querySelectorAll('.toast')).map(x => x.textContent)})")
            if (sysbtn['hasSys'] and sysbtn['foot'] == ['닫기', '공유', 'PNG 저장'] and sr['called']
                    and sr['called']['name'] == sh['seedFile'] and '이번 주 리포트' in sr['called']['title']
                    and sr['called']['n'] == 1 and any('공유 화면을 열었어요' in t for t in sr['toasts'])):
                ok('기기 공유: 지원 기기(canShare true)에서 「공유」 버튼 표시 · weekSystemShare 호출(파일 %s · 제목 NOAH Daily — 이번 주 리포트) · 토스트' % sh['seedFile'])
            else:
                bad('기기 공유 이상: %s / %s' % (sysbtn, sr))
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(260)
        else:
            bad('canSystemShare 흉내 실패: %s' % share_mock)

        # ── D. 390 · 320 레이아웃 (강한 주 · 빈 주 · 공유 시트)
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.wait_for_timeout(300)
            page.evaluate(SEED_STRONG, {})
            page.wait_for_timeout(420)
            page.evaluate("() => document.getElementById('weekly-report').scrollIntoView({block: 'start'})")
            page.wait_for_timeout(220)
            c1 = page.evaluate(CLIP_CHECK)
            l1 = page.evaluate(LINE_ANALYZE, '#weekly-report')
            if w == 320:
                page.screenshot(path=os.path.join(OUT, 'stats-strong-320.png'))
            page.evaluate(SEED_EMPTY, {})
            page.wait_for_timeout(400)
            page.evaluate("() => document.getElementById('weekly-report').scrollIntoView({block: 'start'})")
            page.wait_for_timeout(200)
            c2 = page.evaluate(CLIP_CHECK)
            l2 = page.evaluate(LINE_ANALYZE, '#weekly-report')
            if w == 320:
                page.screenshot(path=os.path.join(OUT, 'stats-empty-320.png'))
            page.evaluate(SEED_STRONG, {})
            page.wait_for_timeout(420)
            page.evaluate("() => document.getElementById('weekly-report').scrollIntoView({block: 'start'})")
            page.wait_for_timeout(160)
            page.click('#weekly-share-btn')
            page.wait_for_timeout(1400)
            c3 = page.evaluate(CLIP_CHECK)
            l3 = page.evaluate(LINE_ANALYZE, '#modal-root')
            if w == 320:
                page.screenshot(path=os.path.join(OUT, 'share-sheet-320.png'))
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(240)
            if all(c['sw'] <= c['cw'] + 1 and not c['over'] for c in (c1, c2, c3)):
                ok('%d×%d 넘침 0 (강한 주 주간 리포트 · 빈 주 · 공유 카드 시트)' % (w, h))
            else:
                bad('%d×%d 넘침: %s' % (w, h, [c['over'][:2] or c['sw'] for c in (c1, c2, c3)]))
            mids = l1['mids'] + l2['mids'] + l3['mids']
            orph = l1['orphans'] + l2['orphans']
            if not orph and not mids:
                ok('%d×%d 고아 줄 0 · 단어 중간 줄바꿈 0 (주간 리포트 강한 주·빈 주 · 글줄 %d개 · 시트 중간 줄바꿈 0)' % (w, h, l1['blocks'] + l2['blocks']))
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
        page.evaluate(SEED_STRONG, {})
        page.wait_for_timeout(520)
        ver = page.evaluate('() => ND.APP.version')
        info = page.evaluate("""() => ({line: (document.querySelector('#weekly-line .wr-line__text') || {}).textContent,
          cmp: (document.querySelector('#weekly-compare .wr-cmp__text') || {}).textContent,
          prog: !!(document.getElementById('weekly-progress')), btn: !!document.getElementById('weekly-share-btn'),
          file: ND.ShareCard.weekFileName(ND.App.getState())})""")
        page.click('#weekly-share-btn')
        page.wait_for_timeout(1600)
        ready = page.evaluate("""() => ({img: !!document.querySelector('.modal .share-preview img'), title: (document.querySelector('#modal-title') || {}).textContent,
          w: (document.querySelector('.modal .share-preview img') || {}).naturalWidth, h: (document.querySelector('.modal .share-preview img') || {}).naturalHeight,
          chips: Array.from(document.querySelectorAll('.modal .share-chip')).map(x => x.textContent.trim())})""")
        if (ver == '1.22.0' and info['line'] == '이번 주 평균 달성률 93%! 완벽에 가까운 한 주였어요.'
                and info['cmp'] == '지난주보다 달성률 +64%p · 완료 +22개' and info['prog'] and info['btn']
                and re.match(r'^noah-daily-weekly-\d{8}\.png$', info['file'])
                and ready['img'] and ready['title'] == '이번 주 리포트 공유 카드'
                and ready['w'] == 1080 and ready['h'] == 1440 and len(ready['chips']) == 5
                and not derr and not dfail):
            ok('dist 단일 파일: 버전 1.22.0 · 주간 총평 「평균 달성률 93%%!…」 · 지난주 비교(+64%%p/+22개) · 진행 중 안내 · 공유 카드 미리보기 1080×1440 · 파일 %s · 오류 0 (assets 없이)' % info['file'])
        else:
            bad('dist 단일 파일 이상: %s / %s / %s / err %s %s' % (ver, info, ready, derr[:2], dfail[:2]))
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
    print('1.22.0 주간 리포트 총평·공유 카드 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
