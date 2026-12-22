#!/usr/bin/env python3
"""NOAH Daily 1.35.0 신규 검증: 그 달의 기분 미니 달력 · 평균 기분 변화 한 줄.

확인 항목
  · 정적: 버전 1.35.0 · sw 캐시 noah-daily-v1.35.0-1 · schemaVersion 2 유지 · 상태 구조·DEFAULT_SETTINGS 그대로(새 저장 필드 0) ·
    logic(moodMonthCompare avgDiff) · app(monthMoodCalendarHtml · monthMoodAvgRowHtml · mood-cal 격자 · role=img aria-label ·
    is-filled/is-empty/is-today · data-kind=avg · 5점 만점 · 조금/많이/비슷해요) · css(px font-size 규칙 전부 html[data-font="large"]
    ×1.125 짝 · 1.35.0 규칙 3쌍 · 1.27.0/1.26.0/1.25.0/1.24.0 블록 유지) · docs 2개 · README · dist 1.35.0/data URI 93/2,900KB 미만
  · 로직: moodMonthCompare.avgDiff(단순 평균 차이 · 지난달 같은 기간 절단 · 전달/이번 달 기록 없음 → null · 해 넘김 · 상태 불변)
  · 화면(390×844):
    - 이번 달: 7열 격자(일~토 머리 · 빈칸 정렬 · 줄 수가 7의 배수) · 기분 기록일은 그 기분 색+이모지 · 기록 없는 날은 빈 칸 ·
      오늘은 is-today 테두리(정확히 1칸) · 칸마다 정사각형·글자 겹침 0·칸 안 넘침 · role=img + aria-label 요약(월·기록 일수·
      기분별 일수·오늘 날짜) · 평균 기분 줄(5점 만점 · 지난달 같은 기간 평균 · 조금/많이/비슷해요 · 표시값 반올림 차이로 판정)
      · 기존 전달 대비 두 줄(days·top) 그대로
    - ‹ 지난달: 달력이 그 달로(data-month · 칸 색·날짜 · 오늘 표시 없음) · 10월 평균 비교 · 기록 없는 달은 달력 없이 기존 빈 카드
    - 두 달 전(평균 같음) · 세 달 전(전달 기록 없음 → is-none, 평균 줄 없음) · 「이번 달 보기」 복귀 · 기분 없는 달(달력 없음)
    - 평균 경계: 평균 기분이 낮아진 달(낮아졌어요) · +0.5 경계 많이 / +0.4 경계 조금 / 차이 0 비슷해요 (날짜 여유 있을 때)
    - 잘못된 기분 값(9) 로그는 빈 칸 · 새 저장 필드 없음(state에 moodCal 없음)
    - 다크 모드 대비: 이번 달·지난달·기분 기록 없는 달·빈 달·글자 크게 — 글자·테두리 4.5:1 미만 0 · 달력 칸 글자 대비 ≥4.5
    - 레이아웃(390·320, 글자 크게): 탭 5개 + 기록 이번 달·지난달·빈 달 — 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 칸 겹침 0
    - 스크린샷: .tmp/v1280test/cal-390.png · cal-prev-390.png · cal-390-large.png · cal-320.png · cal-prev-320.png · cal-empty-320.png
  · dist 단일 파일(assets 없이): 1.35.0 실행 · 달력 표시 · ‹ 지난달 달력 · 평균 기분 줄 · 오류 0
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
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v1280test')
os.makedirs(OUT, exist_ok=True)


def _load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, 'tools', fname))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


VT = _load('v1230test', 'v1230test.py')
V7 = _load('v1270test', 'v1270test.py')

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

# 평균 경계용 시드: 모든 로그를 지우고 이번 달은 오늘부터 거꾸로 opts.cur, 지난달은 1일부터 opts.prev 값으로 채웁니다.
SEED_AVG = r"""(opts) => {
  const L = ND.Logic, T = L.todayKey(), cur = T.slice(0, 7), day = L.parseKey(T).getDate();
  const pm = L.shiftMonthKey(cur, -1);
  const pad = (n) => (n < 10 ? '0' : '') + n;
  const st = ND.App.getState();
  Object.keys(st.logs).forEach(k => { delete st.logs[k]; });
  const curKeys = [], prevKeys = [];
  for (let i = 0; i < opts.cur.length; i++) {
    const d = day - i; if (d < 1) break;
    const k = cur + '-' + pad(d); L.setMood(st, k, opts.cur[i]); curKeys.push(k);
  }
  const pmLast = new Date(Number(pm.slice(0, 4)), Number(pm.slice(5, 7)), 0).getDate();
  const upto = Math.min(day, pmLast);
  for (let i = 0; i < opts.prev.length; i++) {
    const d = i + 1; if (d > upto) break;
    const k = pm + '-' + pad(d); L.setMood(st, k, opts.prev[i]); prevKeys.push(k);
  }
  ND.App.setState(st);
  ND.App.ui.moodMonth = null; ND.App.ui.moodFilter = 'all'; ND.App.ui.recordsFilter = 'all'; ND.App.ui.searchQuery = '';
  document.querySelector('.nav-item[data-tab="records"]').click();
  window.__avg = {curKeys: curKeys, prevKeys: prevKeys, day: day, upto: upto};
  return window.__avg;
}"""

# 잘못된 기분 값(9)을 빈 날에 넣어도 달력은 빈 칸이어야 합니다.
SEED_INVALID = r"""(opts) => {
  const L = ND.Logic, T = L.todayKey(), cur = T.slice(0, 7), day = L.parseKey(T).getDate();
  const pad = (n) => (n < 10 ? '0' : '') + n;
  const st = ND.App.getState();
  let key = null;
  for (let d = 1; d < day; d++) {
    const k = cur + '-' + pad(d), r = st.logs[k];
    if (!r || !r.mood) { key = k; break; }
  }
  if (key) { st.logs[key] = st.logs[key] || {}; st.logs[key].mood = 9; }
  ND.App.setState(st);
  document.querySelector('.nav-item[data-tab="records"]').click();
  window.__invalidKey = key;
  return key;
}"""

# ── 로직 JS ──────────────────────────────────────────────────────────────────
LOGIC_JS = r"""() => {
  const L = ND.Logic, T = L.todayKey(), cur = T.slice(0, 7), tp = L.parseKey(T), day = tp.getDate();
  const y = tp.getFullYear(), m = tp.getMonth();
  const pad = (n) => (n < 10 ? '0' : '') + n;
  const pm = L.shiftMonthKey(cur, -1), pm2 = L.shiftMonthKey(cur, -2);
  const pmY = Number(pm.slice(0, 4)), pmM = Number(pm.slice(5, 7)) - 1;
  const pmLast = new Date(pmY, pmM + 1, 0).getDate();
  const out = {version: ND.APP.version, schema: ND.APP.schemaVersion, day: day, cur: cur, pm: pm, pm2: pm2,
    pmLast: pmLast, upto: Math.min(day, pmLast)};
  out.stateKeys = Object.keys(ND.createState()).sort();
  out.settingsKeys = Object.keys(ND.createState().settings).sort();

  /* 1) avgDiff = 단순 평균의 차이 · 지난달 같은 기간 절단 · 상태 불변 */
  const s = ND.createState(); s.onboarded = true;
  L.setMood(s, T, 5);
  if (day >= 2) L.setMood(s, cur + '-' + pad(day - 1), 4);
  L.setMood(s, pm + '-01', 3);
  if (pmLast >= 2) L.setMood(s, pm + '-02', 2);
  const lateDay = Math.min(day, pmLast) + 1;
  const hasLate = lateDay <= pmLast;
  if (hasLate) L.setMood(s, pm + '-' + pad(lateDay), 1);
  const before = JSON.stringify(s);
  const c = L.moodMonthCompare(s, y, m);
  const cs = L.moodMonthStats(s, y, m);
  const psCut = L.moodMonthStats(s, pmY, pmM, Math.min(day, pmLast));
  const psFull = L.moodMonthStats(s, pmY, pmM);
  out.basic = {
    hasKey: Object.prototype.hasOwnProperty.call(c, 'avgDiff'),
    avgDiff: c.avgDiff, curAverage: c.curAverage, prevAverage: c.prevAverage,
    curTotal: c.curTotal, prevTotal: c.prevTotal,
    curFromStats: cs.average, prevFromStats: psCut.average,
    expected: cs.average - psCut.average,
    fullPrevAverage: psFull.average, lateIncluded: hasLate ? psFull.total > psCut.total : null,
    hasLate: hasLate, lateDay: lateDay, mutated: JSON.stringify(s) !== before,
    curSumCheck: (day >= 2 ? 9 : 5) / (day >= 2 ? 2 : 1),
    prevSumCheck: (day >= 2 && pmLast >= 2 ? 5 : 3) / (day >= 2 && pmLast >= 2 ? 2 : 1)
  };

  /* 2) 전달 기록 없음 · 이번 달 기록 없음 → avgDiff null */
  const t1 = ND.createState(); t1.onboarded = true; L.setMood(t1, T, 4);
  const c1 = L.moodMonthCompare(t1);
  const t2 = ND.createState(); t2.onboarded = true; L.setMood(t2, pm + '-01', 4);
  const c2 = L.moodMonthCompare(t2, y, m);
  out.nulls = {noPrev: c1.avgDiff, noPrevFlag: c1.prevHasData, noCur: c2.avgDiff, noCurFlag: c2.hasData,
    noCurPrevHas: c2.prevHasData};

  /* 3) 평균이 정확한 값 · 해 넘김(1월 → 작년 12월) */
  const t3 = ND.createState(); t3.onboarded = true;
  L.setMood(t3, T, 4);
  const c3 = L.moodMonthCompare(t3);
  const jan = L.moodMonthCompare(t3, 2026, 0);
  const janNext = L.moodMonthCompare(t3, 2027, 0);
  out.misc = {singleAvg: c3.curAverage, singleDiff: c3.avgDiff, janAvgDiff: jan.avgDiff, janPrevHas: jan.prevHasData,
    janPrevYear: jan.prevYear, janPrevMonth: jan.prevMonth, janNextPrevYear: janNext.prevYear,
    janNextPrevMonth: janNext.prevMonth, janNextPrevHas: janNext.prevHasData, janNextAvgDiff: janNext.avgDiff};
  return out;
}"""

# ── 화면 JS: 달력 칸·색·빈 칸·오늘 표시·aria-label·평균 기분 줄 ──────────────
PROBE_JS = r"""() => {
  const q = (s) => document.querySelector(s);
  const txt = (el) => el ? el.textContent.replace(/\s+/g, ' ').trim() : null;
  const st = ND.App.getState(), L = ND.Logic, T = L.todayKey(), cur = T.slice(0, 7);
  const shown = ND.App.ui.moodMonth || cur;
  const y = Number(shown.slice(0, 4)), m = Number(shown.slice(5, 7)) - 1;
  const isCur = shown === cur;
  const lastDay = new Date(y, m + 1, 0).getDate();
  const pad2 = (n) => (n < 10 ? '0' : '') + n;
  const label = y + '년 ' + (m + 1) + '월';
  /* 기대: 로그에서 직접 읽은 칸 (앱 렌더 함수와 별개로 계산) */
  const firstDow = new Date(y, m, 1).getDay();
  const expCells = [];
  for (let d = 1; d <= lastDay; d++) {
    const k = shown + '-' + pad2(d);
    const rec = st.logs[k];
    const mo = (k <= T && rec && rec.mood) ? ND.moodByValue(Number(rec.mood)) : null;
    expCells.push({d: d, key: k, mood: mo ? mo.value : null, color: mo ? mo.color : null,
      emoji: mo ? mo.emoji : null, short: mo ? mo.short : null, today: k === T});
  }
  const counts = {}; let total = 0;
  expCells.forEach(c => { if (c.mood) { counts[c.mood] = (counts[c.mood] || 0) + 1; total++; } });
  const present = ND.MOODS.filter(mo => counts[mo.value] > 0);
  const expAria = label + ' 기분 달력: ' + total + '일 기록' +
    (present.length ? ' (' + present.map(mo => mo.short + ' ' + counts[mo.value] + '일').join(', ') + ')' : '') +
    (isCur ? ' · 오늘 ' + Number(T.slice(8, 10)) + '일' : '');

  const cal = q('#month-mood-cal');
  const calBox = cal ? cal.getBoundingClientRect() : null;
  const calStyle = cal ? getComputedStyle(cal) : null;
  const dowsBox = cal ? cal.querySelector('.mood-cal__dows') : null;
  const grid = cal ? cal.querySelector('.mood-cal__grid') : null;
  const dows = dowsBox ? Array.from(dowsBox.querySelectorAll('.mood-cal__dow')).map(e => ({
    t: txt(e), cls: e.className, color: getComputedStyle(e).color, fs: parseFloat(getComputedStyle(e).fontSize)
  })) : [];
  const cells = grid ? Array.from(grid.children) : [];
  const dayCells = cells.filter(c => c.getAttribute('data-day'));
  const cellInfo = dayCells.map(c => {
    const num = c.querySelector('.mood-cal__num'), em = c.querySelector('.mood-cal__emoji');
    const nr = num ? num.getBoundingClientRect() : null, er = em ? em.getBoundingClientRect() : null;
    const cr = c.getBoundingClientRect();
    const cs = getComputedStyle(c);
    return {
      d: Number(c.getAttribute('data-day')), key: c.getAttribute('data-key'), mood: c.getAttribute('data-mood'),
      filled: c.classList.contains('is-filled'), empty: c.classList.contains('is-empty'),
      today: c.classList.contains('is-today'),
      bg: cs.backgroundColor, num: txt(num), numColor: num ? getComputedStyle(num).color : null,
      numFs: num ? parseFloat(getComputedStyle(num).fontSize) : null,
      emoji: em ? txt(em) : null, emojiFs: em ? parseFloat(getComputedStyle(em).fontSize) : null,
      w: cr.width, h: cr.height, left: cr.left, right: cr.right, top: cr.top, bottom: cr.bottom,
      numOverlap: !!(nr && er && !(nr.bottom <= er.top + 0.5 || er.bottom <= nr.top + 0.5 ||
        nr.right <= er.left + 0.5 || er.right <= nr.left + 0.5)),
      emojiOutside: !!(er && (er.left < cr.left - 0.5 || er.right > cr.right + 0.5 ||
        er.top < cr.top - 0.5 || er.bottom > cr.bottom + 0.5)),
      numOutside: !!(nr && (nr.left < cr.left - 0.5 || nr.right > cr.right + 0.5 ||
        nr.top < cr.top - 0.5 || nr.bottom > cr.bottom + 0.5)),
      shadow: cs.boxShadow
    };
  });
  const gridCS = grid ? getComputedStyle(grid) : null;
  const dowsCS = dowsBox ? getComputedStyle(dowsBox) : null;

  /* 기대 평균 줄: 로그에서 직접 센 단순 평균 (반올림·문구 규칙은 앱과 같은 규칙으로 대조) */
  const cmp = L.moodMonthCompare(st, y, m);
  function rawAvg(yy, mm, upto) {
    let sum = 0, n = 0;
    for (let d = 1; d <= upto; d++) {
      const k = yy + '-' + pad2(mm + 1) + '-' + pad2(d);
      if (k > T) break;
      const r = st.logs[k];
      if (r && r.mood && ND.moodByValue(Number(r.mood))) { sum += Number(r.mood); n++; }
    }
    return {avg: n ? sum / n : 0, n: n, sum: sum};
  }
  const curRaw = rawAvg(y, m, lastDay);
  const py = m === 0 ? y - 1 : y, pmM = m === 0 ? 11 : m - 1;
  const prevLast = new Date(py, pmM + 1, 0).getDate();
  const prevUpto = isCur ? Math.min(Number(T.slice(8, 10)), prevLast) : prevLast;
  const prevRaw = rawAvg(py, pmM, prevUpto);
  let expAvg = null;
  if (curRaw.n > 0 && prevRaw.n > 0) {
    const curR = Math.round(curRaw.avg * 10) / 10, prevR = Math.round(prevRaw.avg * 10) / 10;
    const dR = Math.round((curR - prevR) * 10) / 10;
    const trend = dR > 0 ? 'up' : (dR < 0 ? 'down' : 'same');
    const base = (isCur ? '지난달 같은 기간' : (pmM + 1) + '월') + ' 평균 ';
    const tail = dR === 0 ? '과 비슷해요'
      : '보다 ' + (Math.abs(dR) >= 0.5 ? '많이' : '조금') + (dR > 0 ? ' 나아졌어요' : ' 낮아졌어요');
    expAvg = {
      cur: curR.toFixed(1), prev: prevR.toFixed(1), diff: dR.toFixed(1), trend: trend,
      curAvgRaw: curRaw.avg, prevAvgRaw: prevRaw.avg, curN: curRaw.n, prevN: prevRaw.n,
      lines: ['평균 기분(5점 만점) ' + curR.toFixed(1) + '점', base + prevR.toFixed(1) + '점' + tail],
      full: '평균 기분(5점 만점) ' + curR.toFixed(1) + '점 ' + base + prevR.toFixed(1) + '점' + tail
    };
  }
  const cmpBox = q('#month-mood-cmp');
  const avgRow = cmpBox ? cmpBox.querySelector('[data-kind="avg"]') : null;
  const avgLines = avgRow ? Array.from(avgRow.querySelectorAll('.month-mood__cmp-avg-line')).map(e => txt(e)) : [];
  const rows = cmpBox ? Array.from(cmpBox.querySelectorAll('.month-mood__cmp-row')).map(e => e.getAttribute('data-kind')) : [];
  const avgLineEl = avgRow ? avgRow.querySelector('.month-mood__cmp-avg-line') : null;
  const avgRowRect = avgRow ? avgRow.getBoundingClientRect() : null;
  const boxRect = cmpBox ? cmpBox.getBoundingClientRect() : null;

  return {
    month: txt(q('#month-mood-month')), label: label, isCur: isCur, shown: shown,
    title: txt(q('#month-mood-mini .section-head h2')),
    emptyCard: !!q('#month-mood-empty'),
    cal: cal ? {
      month: cal.getAttribute('data-month'), total: cal.getAttribute('data-total'),
      aria: cal.getAttribute('aria-label'), role: cal.getAttribute('role'),
      dows: dows, dowsHidden: dowsBox ? dowsBox.getAttribute('aria-hidden') : null,
      gridHidden: grid ? grid.getAttribute('aria-hidden') : null,
      gridCols: gridCS ? gridCS.gridTemplateColumns.split(' ').length : null,
      dowsCols: dowsCS ? dowsCS.gridTemplateColumns.split(' ').length : null,
      calBg: calStyle.backgroundColor, calW: calBox.width, calH: calBox.height,
      calLeft: calBox.left, calRight: calBox.right, calTop: calBox.top, calBottom: calBox.bottom,
      n: cells.length, dayN: dayCells.length, blanks: cells.length - dayCells.length,
      firstBlank: (() => { let k = 0; while (k < cells.length && !cells[k].getAttribute('data-day')) k++; return k; })(),
      lastBlank: (() => { let k = 0; while (k < cells.length && !cells[cells.length - 1 - k].getAttribute('data-day')) k++; return k; })(),
      cellInfo: cellInfo,
      todayCount: cellInfo.filter(c => c.today).length,
      filledCount: cellInfo.filter(c => c.filled).length,
      emptyCount: cellInfo.filter(c => c.empty).length,
      overflowCells: cellInfo.filter(c => c.left < calBox.left - 0.5 || c.right > calBox.right + 0.5 ||
        c.top < calBox.top - 0.5 || c.bottom > calBox.bottom + 0.5).map(c => c.d),
      overlapCells: cellInfo.filter(c => c.numOverlap).map(c => c.d),
      outsideCells: cellInfo.filter(c => c.emojiOutside || c.numOutside).map(c => c.d),
      minW: cellInfo.length ? Math.min.apply(null, cellInfo.map(c => c.w)) : 0,
      maxWHdiff: cellInfo.length ? Math.max.apply(null, cellInfo.map(c => Math.abs(c.w - c.h))) : 0,
      todayShadow: (cellInfo.find(c => c.today) || {}).shadow || null,
      nonTodayShadow: (cellInfo.find(c => !c.today) || {}).shadow || null,
      filledFs: (cellInfo.find(c => c.filled) || {}).numFs || null,
      filledEmojiFs: (cellInfo.find(c => c.filled) || {}).emojiFs || null,
      calHasHeadingRole: !!cal.querySelector('[role="heading"]')
    } : null,
    exp: {aria: expAria, total: total, counts: counts, cells: expCells, firstDow: firstDow, avg: expAvg,
      curRaw: curRaw, prevRaw: prevRaw, prevUpto: prevUpto},
    cmp: cmpBox ? {
      block: true, none: cmpBox.classList.contains('is-none'), rows: rows,
      avgRow: avgRow ? {
        cur: avgRow.getAttribute('data-cur'), prev: avgRow.getAttribute('data-prev'),
        diff: avgRow.getAttribute('data-diff'), trend: avgRow.getAttribute('data-trend'),
        lines: avgLines, full: txt(avgRow), lineDisplay: avgLineEl ? getComputedStyle(avgLineEl).display : null,
        inside: avgRowRect.right <= boxRect.right + 0.5 && avgRowRect.left >= boxRect.left - 0.5
      } : null
    } : { block: false },
    stateHasCal: JSON.stringify(st).indexOf('moodCal') >= 0 || JSON.stringify(st).indexOf('month-mood-cal') >= 0,
    activeAct: document.activeElement ? document.activeElement.getAttribute('data-act') : null,
    uiMonth: ND.App.ui.moodMonth
  };
}"""


def parse_rgb(s):
    mm = re.match(r'rgba?\(([^)]+)\)', s or '')
    if not mm:
        return None
    parts = [float(x.strip()) for x in mm.group(1).split(',')]
    return (parts[0], parts[1], parts[2], parts[3] if len(parts) > 3 else 1.0)


def _lin(v):
    v = v / 255.0
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def _lum(c):
    return 0.2126 * _lin(c[0]) + 0.7152 * _lin(c[1]) + 0.0722 * _lin(c[2])


def contrast(a, b):
    la, lb = _lum(a), _lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def calendar_contrast(r):
    """달력 칸·요일 머리 글자 대비 최솟값 (칸 배경 대비)."""
    cal = r['cal']
    if not cal:
        return None
    items = []
    for d in cal['dows']:
        items.append(('dow:' + d['t'], contrast(parse_rgb(d['color']), parse_rgb(cal['calBg']))))
    for c in cal['cellInfo']:
        bg = parse_rgb(c['bg'])
        if bg is None or (bg[3] == 0 and not c['filled']):
            continue
        if c['numColor']:
            items.append(('cell%d' % c['d'], contrast(parse_rgb(c['numColor']), bg)))
    worst = min(items, key=lambda x: x[1]) if items else None
    return {'n': len(items), 'min': worst[1] if worst else 0, 'who': worst[0] if worst else None}


def verify_calendar(r, sd, tag):
    """달력 칸·색·빈 칸·오늘·aria를 로그에서 계산한 기대와 대조. 문제 목록 반환."""
    cal, exp = r['cal'], r['exp']
    errs = []
    if not cal:
        return ['달력 없음']
    if cal['month'] != r['shown']:
        errs.append('data-month %s != %s' % (cal['month'], r['shown']))
    if cal['role'] != 'group':
        errs.append('role %s' % cal['role'])
    if cal['aria'] != exp['aria']:
        errs.append('aria 다름: %r != %r' % (cal['aria'], exp['aria']))
    if cal['total'] != str(exp['total']):
        errs.append('data-total %s != %d' % (cal['total'], exp['total']))
    if [d['t'] for d in cal['dows']] != ['일', '월', '화', '수', '목', '금', '토']:
        errs.append('요일 머리 %s' % [d['t'] for d in cal['dows']])
    if not cal['dows'][0]['cls'].find('is-sun') >= 0 or not cal['dows'][6]['cls'].find('is-sat') >= 0:
        errs.append('일/토 클래스 없음')
    if cal['dowsHidden'] != 'true' or cal['gridHidden'] is not None:
        errs.append('aria-hidden 아님 (%s / %s)' % (cal['dowsHidden'], cal['gridHidden']))
    if cal['gridCols'] != 7 or cal['dowsCols'] != 7:
        errs.append('7열 아님 (%s / %s)' % (cal['gridCols'], cal['dowsCols']))
    if cal['dayN'] != len(exp['cells']):
        errs.append('날짜 칸 %d != %d' % (cal['dayN'], len(exp['cells'])))
    if cal['n'] % 7 != 0:
        errs.append('칸 수 %d가 7의 배수 아님' % cal['n'])
    if cal['firstBlank'] != exp['firstDow']:
        errs.append('1일 앞 빈칸 %d != %d' % (cal['firstBlank'], exp['firstDow']))
    exp_tail = (7 - (exp['firstDow'] + len(exp['cells'])) % 7) % 7
    if cal['lastBlank'] != exp_tail:
        errs.append('끝 빈칸 %d != %d' % (cal['lastBlank'], exp_tail))
    for got, want in zip(cal['cellInfo'], exp['cells']):
        if got['d'] != want['d'] or got['key'] != want['key']:
            errs.append('칸 %s/%s != %s/%s' % (got['d'], got['key'], want['d'], want['key']))
            break
        if str(got['mood']) != str(want['mood'] if want['mood'] is not None else ''):
            errs.append('%d일 mood 속성 %r != %r' % (want['d'], got['mood'], want['mood']))
            break
        if want['mood']:
            if not got['filled'] or got['empty']:
                errs.append('%d일 채워짐 클래스 아님' % want['d'])
                break
            if parse_rgb(got['bg']) != parse_rgb('rgb(%d, %d, %d)' % tuple(int(want['color'][i:i + 2], 16) for i in (1, 3, 5))):
                errs.append('%d일 색 %s != %s' % (want['d'], got['bg'], want['color']))
                break
            if got['emoji'] != want['emoji']:
                errs.append('%d일 이모지 %r != %r' % (want['d'], got['emoji'], want['emoji']))
                break
        else:
            if got['filled'] or not got['empty']:
                errs.append('%d일 빈 칸 클래스 아님' % want['d'])
                break
            if got['emoji']:
                errs.append('%d일 빈 칸에 이모지 %r' % (want['d'], got['emoji']))
                break
        if got['today'] != want['today']:
            errs.append('%d일 오늘 표시 %s != %s' % (want['d'], got['today'], want['today']))
            break
        if got['num'] != str(want['d']):
            errs.append('%d일 숫자 %r' % (want['d'], got['num']))
            break
    if cal['overflowCells']:
        errs.append('달력 밖으로 넘친 칸 %s' % cal['overflowCells'][:4])
    if cal['overlapCells']:
        errs.append('칸 안 글자 겹침 %s' % cal['overlapCells'][:4])
    if cal['outsideCells']:
        errs.append('칸 밖 글자 %s' % cal['outsideCells'][:4])
    # 1.35.0: 좁은 화면(≤385px)은 7열 폭(≈35px)이 44px 미만이라 높이만 44px로 올린 세로 칸 — 정사각형(390+) 또는 높이 44px 세로 칸 허용
    if not all(abs(c['w'] - c['h']) <= 1.5 or (abs(c['h'] - 44) <= 0.6 and c['h'] > c['w']) for c in cal['cellInfo']):
        errs.append('칸 모양 이상 (최대 차 %.1f)' % cal['maxWHdiff'])
    if cal['minW'] < 28:
        errs.append('칸 너비 %.1f < 28' % cal['minW'])
    if cal['todayCount'] != (1 if r['isCur'] else 0):
        errs.append('오늘 칸 %d개' % cal['todayCount'])
    exp_filled = exp['total']
    if cal['filledCount'] != exp_filled or cal['emptyCount'] != len(exp['cells']) - exp_filled:
        errs.append('채움 %d/%d 빈칸 %d/%d' % (cal['filledCount'], exp_filled, cal['emptyCount'],
                                             len(exp['cells']) - exp_filled))
    if r['isCur'] and (not cal['todayShadow'] or cal['todayShadow'] == 'none'):
        errs.append('오늘 칸 테두리(box-shadow) 없음: %s' % cal['todayShadow'])
    if not r['isCur'] and cal['todayShadow'] and cal['todayShadow'] != 'none':
        errs.append('과거 달에 오늘 테두리')
    return errs


def verify_avg(r, tag):
    """평균 기분 줄을 로그에서 직접 계산한 기대와 대조. (오류 목록, 요약 문자열) 반환."""
    errs = []
    cmp_box, exp = r['cmp'], r['exp']['avg']
    if not cmp_box.get('block'):
        return ['비교 상자 없음'], ''
    avg = cmp_box.get('avgRow')
    if exp is None:
        if avg is not None:
            errs.append('전달 기록 없음인데 평균 줄 있음: %s' % avg['full'])
        return errs, '평균 줄 없음(전달 기록 없음)'
    if avg is None:
        return ['평균 줄 없음 (기대: %s)' % exp['full']], ''
    if avg['lines'] != exp['lines']:
        errs.append('평균 줄 문구 %r != %r' % (avg['lines'], exp['lines']))
    if avg['full'] != exp['full']:
        errs.append('평균 줄 전체 %r != %r' % (avg['full'], exp['full']))
    if avg['cur'] != exp['cur'] or avg['prev'] != exp['prev']:
        errs.append('data-cur/prev %s/%s != %s/%s' % (avg['cur'], avg['prev'], exp['cur'], exp['prev']))
    if avg['diff'] != exp['diff'] or avg['trend'] != exp['trend']:
        errs.append('data-diff/trend %s/%s != %s/%s' % (avg['diff'], avg['trend'], exp['diff'], exp['trend']))
    if avg['lineDisplay'] != 'block':
        errs.append('평균 줄 하위 줄 display %s != block' % avg['lineDisplay'])
    if not avg['inside']:
        errs.append('평균 줄이 비교 상자 밖으로 넘침')
    return errs, '%s / %s' % (exp['lines'][0], exp['lines'][1])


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
    if ('moodCal' not in data and 'moodCalendar' not in data and 'avgDiff' not in data and 'monthMoodCal' not in data):
        ok('data.js: 1.35.0에서 기본 상태·설정 필드 추가 없음 (달력은 기존 logs 읽기 전용)')
    else:
        bad('data.js 에 1.35.0 저장 필드가 생김')

    lg_need = ['moodMonthCompare: function', 'curAverage: cur.average, prevAverage: prev.average',
               'avgDiff: (cur.total > 0 && prev.total > 0) ? (cur.average - prev.average) : null',
               'moodMonthStats: function (state, year, month, untilDay)', 'moodMonthBounds: function',
               'shiftMonthKey: function', 'moodRangeStats: function']
    miss = [x for x in lg_need if x not in logic]
    if not miss:
        ok('logic.js: moodMonthCompare avgDiff(단순 평균 차이) 추가 · 기존 기분 함수 유지 · 저장 필드 0')
    else:
        bad('logic.js 누락: %s' % miss)

    app_need = ['function monthMoodCalendarHtml', 'function monthMoodAvgRowHtml',
                'monthMoodCalendarHtml(info, d)', 'monthMoodAvgRowHtml(c, isCur)',
                'id="month-mood-cal"', 'class="mood-cal"', 'mood-cal__dows', 'mood-cal__grid', 'mood-cal__cell',
                'is-filled', 'is-empty', 'is-today', 'mood-cal__num', 'mood-cal__emoji',
                'role="img"', "data-month=", 'data-total=', '기분 달력: ', '오늘 ',
                'data-kind="avg"', 'data-trend=', 'data-cur=', 'data-prev=', 'data-diff=',
                'month-mood__cmp-avg-line', '평균 기분(5점 만점)', '점</b>', ' 평균 ',
                "'과 비슷해요'", "'보다 '", "'많이'", "'조금'", "' 나아졌어요'", "' 낮아졌어요'",
                'ND.WEEKDAYS.map', 'getDay()', 'Math.round(c.curAverage * 10) / 10',
                'Math.round(c.prevAverage * 10) / 10', 'Math.abs(dR) >= 0.5']
    miss = [x for x in app_need if x not in app]
    if not miss:
        ok('app.js: 기분 미니 달력(7열 일~토 · 색+이모지 · 빈 칸 · 오늘 테두리 · role=img aria-label) · 평균 기분 줄(5점 만점 · 조금/많이/비슷해요)')
    else:
        bad('app.js 1.35.0 누락: %s' % miss)

    # CSS: px font-size 규칙 전부 html[data-font="large"] ×1.125 짝
    css_no_large = '\n'.join(ln for ln in css.split('\n') if not ln.strip().startswith('html[data-font="large"]'))
    orig = re.findall(r'(?<![0-9.])font-size:\s*([0-9.]+)px', re.sub(r'/\*.*?\*/', '', css_no_large, flags=re.S))
    large = re.findall(r'font-size:\s*([0-9.]+)px', '\n'.join(
        ln for ln in css.split('\n') if ln.strip().startswith('html[data-font="large"]')))
    expect = sorted('%g' % round(float(v) * 1.125, 4) for v in orig)
    got = sorted('%g' % float(v) for v in large)
    if len(orig) >= 391 and expect == got:
        ok('style.css: px font-size %d개 규칙 전부 html[data-font="large"] ×1.125 짝(값 일치 %d개) — 1.35.0 새 규칙 3쌍 포함'
           % (len(orig), len(large)))
    else:
        bad('style.css 글자 크게 짝 이상: 원본 %d / 큰 %d / 차이 %s' % (len(orig), len(large), sorted(set(expect) ^ set(got))[:6]))
    css_need = ['1.28.0: 그 달의 기분 미니 달력 · 평균 기분 변화 한 줄',
                '.mood-cal { display: grid; gap: 4px;', 'background: var(--surface-2); }',
                '.mood-cal__dows, .mood-cal__grid { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 4px; }',
                '.mood-cal__dow { text-align: center; font-size: 10px;', 'html[data-font="large"] .mood-cal__dow { font-size: 11.25px; }',
                '.mood-cal__dow.is-sun { color: #A85058; }', '.mood-cal__dow.is-sat { color: #3F6688; }',
                'html[data-mode="dark"] .mood-cal__dow.is-sun { color: #E5A3A3; }',
                'html[data-mode="dark"] .mood-cal__dow.is-sat { color: #9CC0E0; }',
                'aspect-ratio: 1 / 1;', '.mood-cal__num { font-size: 11px;', '.mood-cal__emoji { font-size: 12px;',
                'html[data-font="large"] .mood-cal__num { font-size: 12.375px; }',
                'html[data-font="large"] .mood-cal__emoji { font-size: 13.5px; }',
                '.mood-cal__cell.is-empty { background: var(--surface-3); }',
                '.mood-cal__cell.is-filled .mood-cal__num { color: #2B2320; font-weight: 850; }',
                '.mood-cal__cell.is-today { box-shadow: 0 0 0 2px var(--brand-ink); }',
                '.month-mood__cmp-avg-line { display: block; text-wrap: balance; }']
    miss = [x for x in css_need if x not in css]
    if not miss:
        ok('style.css: 1.35.0 규칙(7열 달력 상자 · 요일 머리 일/토 라이트·다크 · 정사각 칸 · 기분 색+이모지 · 빈 칸 --surface-3 · 오늘 테두리 · 평균 줄) + 크게 짝 3쌍')
    else:
        bad('style.css 1.35.0 규칙 누락: %s' % miss)
    if ('1.27.0: 과거 달 하루 기록 타임라인 · 전달 대비 기분 변화 한 줄' in css
            and '1.26.0: 기록 탭 월 이동 기분 요약' in css and '1.25.0: 기록 탭 기분 필터' in css
            and '1.24.0: 글자 크기 선택' in css and '/* ── 1.12.0: 한글 줄바꿈 디테일' in css
            and 'html[data-mode="dark"] .mood-dist__row.is-zero { opacity: 0.88; }' in css):
        ok('style.css: 1.27.0·1.26.0·1.25.0·1.24.0 블록·1.23.0 다크 보정·1.12.0 줄바꿈 블록 그대로 유지')
    else:
        bad('style.css 기존 블록 유실')

    doc_path = os.path.join(ROOT, 'docs', 'v1.28.0.md')
    ref_path = os.path.join(ROOT, 'docs', 'v1.28.0-references.md')
    if os.path.exists(doc_path) and os.path.getsize(doc_path) >= 5000:
        dd = open(doc_path, encoding='utf-8').read()
        need_d = ['1.28.0', 'noah-daily-v1.28.0-1', '미니 달력', '기분 달력', '평균 기분', '5점 만점', '일~토',
                  'monthMoodCalendarHtml', 'monthMoodAvgRowHtml', 'avgDiff', 'schemaVersion 2', 'v1280test', '한계']
        if all(x in dd for x in need_d):
            ok('docs/v1.28.0.md: %.1fKB · 미니 달력·평균 기분 한 줄·검증 절차·한계' % (os.path.getsize(doc_path) / 1024))
        else:
            bad('docs/v1.28.0.md 내용 부족: %s' % [x for x in need_d if x not in dd])
    else:
        bad('docs/v1.28.0.md 없음/작음')
    if os.path.exists(ref_path) and os.path.getsize(ref_path) >= 1000:
        dr = open(ref_path, encoding='utf-8').read()
        names = ['Year in Pixels', 'DearMood', 'Moon', 'Pixa', 'W3C', 'Section508', 'AbsoluteUI', 'Solace', 'TeamMood']
        links = re.findall(r'https?://[^\s)]+', dr)
        if all(n in dr for n in names) and len(links) >= 5 and '레퍼런스' in dr:
            ok('docs/v1.28.0-references.md: 무드 달력·색만으로 전하지 않기·평균 비교 사례 %d곳(%s) 링크' % (len(links), ', '.join(names)))
        else:
            bad('docs/v1.28.0-references.md 내용 부족 (links %d, names %s)' % (len(links), [n for n in names if n not in dr]))
    else:
        bad('docs/v1.28.0-references.md 없음/작음')

    if ('1.35.0' in readme and 'docs/v1.28.0.md' in readme and 'v1.28.0-references.md' in readme
            and 'v1280test.py' in readme and 'verify_live_v1280.py' in readme
            and 'docs/v1.27.0.md' in readme and '미니 달력' in readme and '평균 기분' in readme):
        ok('README.md: 1.35.0·기분 미니 달력·평균 기분 한 줄·docs 링크·테스트 안내 반영 · 이전 문서 링크 유지')
    else:
        bad('README.md 1.35.0 반영 부족')

    if ("version: '1.35.0'" in dist and 'month-mood-cal' in dist and 'mood-cal__cell' in dist
            and 'monthMoodCalendarHtml' in dist and 'monthMoodAvgRowHtml' in dist and 'month-mood__cmp-avg-line' in dist
            and 'avgDiff' in dist and '1.27.0: 과거 달 하루 기록 타임라인' in dist
            and '1.26.0: 기록 탭 월 이동 기분 요약' in dist and '1.25.0: 기록 탭 기분 필터' in dist
            and '1.24.0: 글자 크기 선택' in dist):
        ok('dist 단일 파일 1.35.0: 미니 달력·평균 기분 줄 코드·스타일 포함(1.27.0·1.26.0·1.25.0·1.24.0 기능 유지)')
    else:
        bad('dist 에 1.35.0 기능이 없음')
    dkb = os.path.getsize(dist_path) / 1024
    duri = len(re.findall(r'data:image/(?:webp|png|jpeg);base64,', dist))
    if duri == 93 and 2820 < dkb < 2900:
        ok('dist: %.2fKB (1.27.0 2,894.7KB 대비 %+.1fKB — 주석 장식 다듬어 2,900KB 미만 유지) · data URI %d개(새 이미지 0)'
           % (dkb, dkb - 2894.7, duri))
    else:
        bad('dist 용량/데이터URI 이상: %.2fKB · %d개' % (dkb, duri))
    if 'import-file' in index and 'js/logic.js' in index and 'js/app.js' in index:
        ok('index.html: 기존 스크립트 구성 그대로')


# ── 2. 로직 검증 ─────────────────────────────────────────────────────────────
def logic_checks(page):
    print('· 2. 로직 (moodMonthCompare avgDiff — 단순 평균 차이)')
    d = page.evaluate(LOGIC_JS)
    if d['version'] == '1.35.0' and d['schema'] == 2:
        ok('실행 중 앱 버전 1.35.0 · schemaVersion 2')
    else:
        bad('버전/스키마 이상: %s %s' % (d['version'], d['schema']))
    want_keys = ['achievements', 'app', 'createdAt', 'focusLog', 'goals', 'habitLog', 'habits', 'inventory', 'ledger', 'logs',
                 'meta', 'occurrences', 'onboarded', 'outfitPresets', 'profile', 'progress', 'roomPresets', 'routinePacks',
                 'schemaVersion', 'settings', 'tasks', 'updatedAt']
    want_settings = ['accent', 'animations', 'mode', 'notifications', 'showCompleted', 'sound', 'weekStart']
    if d['stateKeys'] == want_keys and d['settingsKeys'] == want_settings:
        ok('새 저장 필드 0: createState 최상위 %d개·settings %d개가 1.27.0과 같음' % (len(want_keys), len(want_settings)))
    else:
        bad('상태 구조가 달라짐: %s / %s' % (d['stateKeys'], d['settingsKeys']))

    b = d['basic']
    if (b['hasKey'] and not b['mutated'] and abs(b['avgDiff'] - b['expected']) < 1e-9
            and abs(b['curAverage'] - b['curSumCheck']) < 1e-9 and abs(b['prevAverage'] - b['prevSumCheck']) < 1e-9
            and abs(b['avgDiff'] - (b['curAverage'] - b['prevAverage'])) < 1e-9
            and b['curTotal'] == (2 if d['day'] >= 2 else 1)
            and b['prevTotal'] == ([1, 2].count(1) and b['prevTotal']) and b['prevTotal'] >= 1
            and (not b['hasLate'] or (b['lateIncluded'] and abs(b['avgDiff'] - (b['curAverage'] - b['prevAverage'])) < 1e-9))
            and abs(b['prevAverage'] - b['prevFromStats']) < 1e-9):
        ok('avgDiff: 기분 값 단순 평균 차이 %.2f (이번 달 %.3f − 지난달 같은 기간 %.3f) · 같은 기간 뒤(%s) 기록은 평균에서 제외 · 상태 불변'
           % (b['avgDiff'], b['curAverage'], b['prevAverage'],
              ('지난달 %d일' % b['lateDay']) if b['hasLate'] else '없음'))
    else:
        bad('avgDiff 기본 이상: %s (day %d)' % (b, d['day']))

    n = d['nulls']
    if n['noPrev'] is None and n['noPrevFlag'] is False and n['noCur'] is None and n['noCurFlag'] is False and n['noCurPrevHas'] is True:
        ok('avgDiff: 지난달 기록 없음 → null · 이번 달 기록 없음 → null (prevHasData/hasData와 짝)')
    else:
        bad('avgDiff null 경계 이상: %s' % n)
    mm = d['misc']
    if (abs(mm['singleAvg'] - 4) < 1e-9 and mm['singleDiff'] is None and mm['janAvgDiff'] is None
            and mm['janPrevHas'] is False and mm['janPrevYear'] == 2025 and mm['janPrevMonth'] == 11
            and mm['janNextPrevYear'] == 2026 and mm['janNextPrevMonth'] == 11 and mm['janNextPrevHas'] is True
            and mm['janNextAvgDiff'] is None):
        ok('avgDiff: 기록 1일 평균 4.0 · 전달 없음 → null · 1월은 작년 12월과 비교(2026-01 → 2025-12 기록 없음 null · 2027-01 → 2026-12 있음, 이번 달 기록 없어 null)')
    else:
        bad('avgDiff 기타 경계 이상: %s' % mm)


# ── 3. 화면 검증: 이번 달 달력 · 달 이동 · 평균 기분 줄 ─────────────────────
def calendar_ui_checks(ctx):
    print('· 3. 화면 — 그 달의 기분 미니 달력 · 달 이동 동기화 · 평균 기분 한 줄')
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
    pm2_lbl = sd['pm2'][:4] + '년 ' + str(int(sd['pm2'][5:7])) + '월'
    pm3_lbl = sd['pm3'][:4] + '년 ' + str(int(sd['pm3'][5:7])) + '월'

    # (1) 이번 달: 달력 칸·색·빈 칸·오늘·aria + 평균 기분 줄
    r0 = page.evaluate(PROBE_JS)
    e0 = verify_calendar(r0, sd, 'cur')
    if not e0:
        ok('이번 달 미니 달력: 7열(일~토) · %d칸(빈칸 %d) · 1일 앞 빈칸 %d(요일 정렬) · 기분 기록 %d일 색+이모지 · 빈 칸 %d · 오늘(%d일) 테두리 1칸 · 칸 정사각형'
           % (r0['cal']['n'], r0['cal']['blanks'], r0['cal']['firstBlank'], r0['cal']['filledCount'],
              r0['cal']['emptyCount'], int(sd['T'][8:10])))
    else:
        bad('이번 달 달력 이상: %s' % e0[:4])
    if r0['cal'] and r0['cal']['aria'] == r0['exp']['aria'] and r0['cal']['role'] == 'group' and r0['cal']['month'] == sd['cur']:
        ok('달력 aria-label 요약: 「%s」 (role=group · 요일 머리 aria-hidden · 1.35.0에서 기록 있는 날 버튼)' % r0['cal']['aria'])
    else:
        bad('달력 aria 이상: %r != %r' % (r0['cal']['aria'] if r0['cal'] else None, r0['exp']['aria']))
    a0, s0 = verify_avg(r0, 'cur')
    if not a0:
        ok('이번 달 평균 기분 줄: 「%s」 · data-cur %s · data-prev %s · data-diff %s · trend %s (실제 기록 %d일 vs %d일)'
           % (s0, r0['cmp']['avgRow']['cur'], r0['cmp']['avgRow']['prev'], r0['cmp']['avgRow']['diff'],
              r0['cmp']['avgRow']['trend'], r0['exp']['curRaw']['n'], r0['exp']['prevRaw']['n']))
    else:
        bad('이번 달 평균 기분 줄 이상: %s' % a0)
    if r0['cmp']['rows'] == ['days', 'top', 'avg'] and not r0['cmp']['none']:
        ok('비교 상자 줄 순서: 기록 일수(days) · 가장 많은 기분(top) · 평균 기분(avg) — 기존 1.27.0 두 줄 유지')
    else:
        bad('비교 상자 줄 이상: %s' % r0['cmp']['rows'])
    cc = calendar_contrast(r0)
    if cc and cc['min'] >= 4.5:
        ok('달력 글자 대비(라이트): 요일 머리·채워진 칸 숫자·빈 칸 숫자 %d개 전부 ≥ 4.5 (최소 %.2f · %s)' % (cc['n'], cc['min'], cc['who']))
    else:
        bad('달력 글자 대비(라이트) 부족: %s' % cc)
    if r0['cal'] and r0['cal']['filledFs'] == 11 and r0['cal']['filledEmojiFs'] == 12 and r0['cal']['todayShadow'] != 'none':
        ok('달력 칸 글자 %.0fpx · 이모지 %.0fpx · 오늘 테두리 %s' % (r0['cal']['filledFs'], r0['cal']['filledEmojiFs'], r0['cal']['todayShadow'][:34]))
    else:
        bad('달력 글자 크기/오늘 테두리 이상: %s' % ({k: r0['cal'][k] for k in ('filledFs', 'filledEmojiFs', 'todayShadow')} if r0['cal'] else None))

    page.evaluate("() => { const el = document.getElementById('month-mood-mini'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 80); }")
    page.wait_for_timeout(250)
    page.screenshot(path=os.path.join(OUT, 'cal-390.png'))
    sy0 = page.evaluate('() => window.scrollY')

    # (2) ‹ 지난달: 달력이 그 달로 · 오늘 표시 없음 · 10월 평균 비교
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(420)
    r1 = page.evaluate(PROBE_JS)
    e1 = verify_calendar(r1, sd, 'prev')
    if not e1 and r1['cal']['month'] == sd['pm'] and r1['cal']['todayCount'] == 0 and r1['cal']['filledCount'] >= 3:
        ok('‹ 지난달: 달력이 %s로(data-month %s) · 채워진 칸 %d · 오늘 표시 0 · aria 「%s」'
           % (pm_lbl, r1['cal']['month'], r1['cal']['filledCount'], r1['cal']['aria']))
    else:
        bad('지난달 달력 이상: %s' % (e1[:4] if e1 else {'month': r1['cal']['month'], 'today': r1['cal']['todayCount']}))
    a1, s1 = verify_avg(r1, 'prev')
    if not a1 and r1['cal'] and r1['cal']['aria'] == r1['exp']['aria']:
        ok('지난달 평균 기분 줄: 「%s」 (기준: %s 평균 · trend %s)' % (s1, str(int(sd['pm2'][5:7])) + '월', r1['cmp']['avgRow']['trend']))
    else:
        bad('지난달 평균 기분 줄 이상: %s' % a1)
    if r1['activeAct'] == 'mood-month-prev' and abs(page.evaluate('() => window.scrollY') - sy0) <= 4:
        ok('달을 옮긴 뒤 초점은 ‹ 버튼 유지 · 스크롤 위치 유지 (%d)' % sy0)
    else:
        bad('달 이동 뒤 초점/스크롤 이상: %s / %s vs %s' % (r1['activeAct'], page.evaluate('() => window.scrollY'), sy0))
    page.evaluate("() => { const el = document.getElementById('month-mood-mini'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 80); }")
    page.wait_for_timeout(250)
    page.screenshot(path=os.path.join(OUT, 'cal-prev-390.png'))

    # (3) 두 달 전: 평균 같음 → 비슷해요 / 세 달 전: 전달 기록 없음 → is-none, 평균 줄 없음
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(420)
    r2 = page.evaluate(PROBE_JS)
    e2 = verify_calendar(r2, sd, 'pm2')
    a2, s2 = verify_avg(r2, 'pm2')
    if not e2 and not a2 and r2['cal']['month'] == sd['pm2'] and r2['exp']['avg']['trend'] == 'same' \
            and '비슷해요' in s2:
        ok('두 달 전(%s): 달력 그 달로 · 평균 기분 「%s」 (같은 평균 → 비슷해요)' % (pm2_lbl, s2))
    else:
        bad('두 달 전 이상: cal %s / avg %s / %s' % (e2[:3], a2, s2))
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(420)
    r3 = page.evaluate(PROBE_JS)
    e3 = verify_calendar(r3, sd, 'pm3')
    a3, s3 = verify_avg(r3, 'pm3')
    if not e3 and not a3 and r3['cal']['month'] == sd['pm3'] and r3['cmp']['none'] and r3['cmp']['avgRow'] is None:
        ok('세 달 전(%s · 전달 기록 없음): 달력 그 달로(채움 %d · 오늘 0) · 「기록이 없어 비교할 수 없어요」 상자 · 평균 줄 없음'
           % (pm3_lbl, r3['cal']['filledCount']))
    else:
        bad('세 달 전 이상: cal %s / avg %s / none %s' % (e3[:3], a3, r3['cmp']['none']))

    # (4) 「이번 달 보기」 복귀 → 달력도 이번 달·오늘 표시 돌아옴
    page.click('#month-mood-mini [data-act="mood-month-current"]')
    page.wait_for_timeout(420)
    r4 = page.evaluate(PROBE_JS)
    e4 = verify_calendar(r4, sd, 'back')
    if not e4 and r4['isCur'] and r4['cal']['month'] == sd['cur'] and r4['cal']['todayCount'] == 1 and r4['uiMonth'] is None:
        ok('「이번 달 보기」: 달력이 이번 달로 복귀 · 오늘 칸 테두리 1칸 · data-month %s' % r4['cal']['month'])
    else:
        bad('이번 달 복귀 이상: %s' % e4[:4])

    # (5) 잘못된 기분 값(9)이 있는 날: 달력은 빈 칸 · 통계에도 안 들어감
    inv_key = page.evaluate(SEED_INVALID, {})
    page.wait_for_timeout(420)
    r5 = page.evaluate(PROBE_JS)
    e5 = verify_calendar(r5, sd, 'invalid')
    if not e5 and inv_key and r5['cal']['month'] == sd['cur']:
        ok('잘못된 기분 값(9) 로그가 있는 날(%s): 달력은 빈 칸 · aria·기록 일수 그대로' % inv_key)
    else:
        bad('잘못된 기분 값 이상: %s (key %s)' % (e5[:4], inv_key))

    # (6) 기록 없는 달: 달력 없이 기존 빈 카드
    page.evaluate(SEED_EMPTY_MONTH, {})
    page.wait_for_timeout(480)
    r6 = page.evaluate(PROBE_JS)
    if (r6['cal'] and r6['cal']['total'] == '0' and r6['cal']['filledCount'] == 0 and r6['shown'] == sd['pm2']
            and r6['emptyCard'] and not r6['cmp'].get('block') and r6['cal']['dayN'] == r6['cal']['emptyCount']):
        ok('기록 없는 달: 1.35.0 빈 달 달력(기록 0 · 빈 칸만 %d) · 빈 카드(#month-mood-empty) 그대로 · 평균 줄 없음' % r6['cal']['dayN'])
    else:
        bad('기록 없는 달 이상: cal %s / cmp %s / empty %s' % (r6['cal'] is not None, r6['cmp'], r6.get('emptyCard')))

    # (7) 기분 기록이 하나도 없을 때: 이번 달 빈 달 달력 · 이번 달 빈 카드
    page.evaluate(SEED_NO_MOOD, {})
    page.wait_for_timeout(480)
    r7 = page.evaluate(PROBE_JS)
    if r7['cal'] and r7['cal']['total'] == '0' and r7['cal']['filledCount'] == 0 and r7['isCur'] and r7['cmp'].get('block') is not True:
        ok('기분 기록 0: 1.35.0 이번 달 빈 달 달력(기록 0 · 빈 칸) · 빈 카드 그대로')
    else:
        bad('기분 기록 0 이상: cal %s / cmp %s' % (r7['cal'] is not None, r7['cmp']))

    if not r0['stateHasCal'] and not r1['stateHasCal']:
        ok('달력은 UI·읽기 전용 — state 저장 문자열에 moodCal·month-mood-cal 없음')
    else:
        bad('달력 값이 state 저장에 들어감')

    if not errs and not [u for u in failed if 'favicon' not in u]:
        ok('달력·평균 기분 흐름 콘솔·페이지·요청 오류 0')
    else:
        bad('달력 흐름 오류: %s %s' % (errs[:2], failed[:2]))
    page.close()


# ── 3b. 평균 기분 경계(낮아짐·많이/조금/비슷) + 달력 낮은 평균 ───────────────
def avg_boundary_checks(ctx):
    print('· 3b. 화면 — 평균 기분 경계 (낮아졌어요 · 많이/조금/비슷 경계)')
    page = ctx.new_page()
    errs = []
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(SEED_UI, {})
    page.wait_for_timeout(500)
    day = page.evaluate('() => ND.Logic.parseKey(ND.Logic.todayKey()).getDate()')

    # (1) 낮아진 달: 이번 달 5일 모두 2 · 지난달 같은 기간 1·2일 3 → 평균 2.0 vs 3.0 → 많이 낮아졌어요
    if day >= 5:
        page.evaluate(SEED_AVG, {'cur': [2, 2, 2, 2, 2], 'prev': [3, 3]})
        page.wait_for_timeout(460)
        r = page.evaluate(PROBE_JS)
        errs_, _s = verify_avg(r, 'down')
        if not errs_ and r['cmp']['avgRow']['trend'] == 'down' and '많이 낮아졌어요' in r['cmp']['avgRow']['full'] \
                and r['cmp']['avgRow']['diff'] == '-1.0':
            ok('평균이 낮아진 달: 「%s」 (2.0 vs 3.0 · data-diff %s)' % (r['cmp']['avgRow']['full'], r['cmp']['avgRow']['diff']))
        else:
            bad('낮아진 달 이상: %s / %s' % (errs_, r['cmp'].get('avgRow')))

        # (2) +0.5 경계 → 많이: 이번 달 3.5 (4,3) vs 지난달 3.0 (3,3)
        if day >= 2:
            page.evaluate(SEED_AVG, {'cur': [4, 3], 'prev': [3, 3]})
            page.wait_for_timeout(420)
            r = page.evaluate(PROBE_JS)
            errs_, _s = verify_avg(r, 'edge+0.5')
            if not errs_ and r['cmp']['avgRow']['diff'] == '0.5' and '많이 나아졌어요' in r['cmp']['avgRow']['full']:
                ok('경계 +0.5(3.5 vs 3.0): 「%s」 → 많이' % r['cmp']['avgRow']['full'])
            else:
                bad('경계 +0.5 이상: %s / %s' % (errs_, r['cmp'].get('avgRow')))

            # (3) +0.4 경계 → 조금: 이번 달 3.4 (4,4,3,3,3) vs 지난달 3.0 (3,3)
            if day >= 5:
                page.evaluate(SEED_AVG, {'cur': [4, 4, 3, 3, 3], 'prev': [3, 3]})
                page.wait_for_timeout(420)
                r = page.evaluate(PROBE_JS)
                errs_, _s = verify_avg(r, 'edge+0.4')
                if not errs_ and r['cmp']['avgRow']['diff'] == '0.4' and '조금 나아졌어요' in r['cmp']['avgRow']['full']:
                    ok('경계 +0.4(3.4 vs 3.0): 「%s」 → 조금' % r['cmp']['avgRow']['full'])
                else:
                    bad('경계 +0.4 이상: %s / %s' % (errs_, r['cmp'].get('avgRow')))

                # (4) 차이 0 → 비슷해요: 이번 달 3.0 (3,3) vs 지난달 3.0 (3,3)
                page.evaluate(SEED_AVG, {'cur': [3, 3], 'prev': [3, 3]})
                page.wait_for_timeout(420)
                r = page.evaluate(PROBE_JS)
                errs_, _s = verify_avg(r, 'same')
                if not errs_ and r['cmp']['avgRow']['diff'] == '0.0' and r['cmp']['avgRow']['trend'] == 'same' \
                        and '과 비슷해요' in r['cmp']['avgRow']['full']:
                    ok('경계 차이 0(3.0 vs 3.0): 「%s」 → 비슷해요' % r['cmp']['avgRow']['full'])
                else:
                    bad('경계 0 이상: %s / %s' % (errs_, r['cmp'].get('avgRow')))

                # (5) -0.4 경계 → 조금 낮아졌어요: 이번 달 2.6 (3,3,2,2,3 → 13/5=2.6) vs 지난달 3.0 (3,3)
                page.evaluate(SEED_AVG, {'cur': [3, 3, 2, 2, 3], 'prev': [3, 3]})
                page.wait_for_timeout(420)
                r = page.evaluate(PROBE_JS)
                errs_, _s = verify_avg(r, 'edge-0.4')
                if not errs_ and r['cmp']['avgRow']['diff'] == '-0.4' and '조금 낮아졌어요' in r['cmp']['avgRow']['full']:
                    ok('경계 -0.4(2.6 vs 3.0): 「%s」 → 조금 낮아졌어요' % r['cmp']['avgRow']['full'])
                else:
                    bad('경계 -0.4 이상: %s / %s' % (errs_, r['cmp'].get('avgRow')))
    else:
        ok('평균 경계 시드는 달 초여서 생략 (오늘 %d일)' % day)

    if not errs:
        ok('평균 경계 점검 콘솔·페이지 오류 0')
    else:
        bad('평균 경계 오류: %s' % errs[:3])
    page.close()


# ── 4. 다크 모드 대비 ────────────────────────────────────────────────────────
def dark_contrast_checks(ctx):
    print('· 4. 화면 — 다크 모드 대비 (달력 · 평균 기분 줄 · 빈 달 · 글자 크게)')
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

    audit('기록(다크 · 이번 달 달력·평균 기분 줄)')
    pr0 = page.evaluate(PROBE_JS)
    cc0 = calendar_contrast(pr0)
    if cc0 and cc0['min'] >= 4.5:
        ok('다크 달력 글자 대비: %d개 전부 ≥ 4.5 (최소 %.2f · %s)' % (cc0['n'], cc0['min'], cc0['who']))
    else:
        bad('다크 달력 글자 대비 부족: %s' % cc0)
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    audit('기록(다크 · 지난달 달력·평균 기분 줄)')
    pr1 = page.evaluate(PROBE_JS)
    cc1 = calendar_contrast(pr1)
    if cc1 and cc1['min'] >= 4.5:
        ok('다크 지난달 달력 글자 대비: 최소 %.2f (%s)' % (cc1['min'], cc1['who']))
    else:
        bad('다크 지난달 달력 글자 대비 부족: %s' % cc1)
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    audit('기록(다크 · 두 달 전 달력·비슷해요)')
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    audit('기록(다크 · 세 달 전 · 비교 없음 상자)')
    page.evaluate(SEED_EMPTY_MONTH, {})
    page.wait_for_timeout(420)
    audit('기록(다크 · 기록 없는 달 · 빈 달 달력)')

    page.evaluate("() => { ND.App.ui.moodMonth = null; ND.App.setState(ND.App.getState()); }")
    page.wait_for_timeout(300)
    page.evaluate("() => { ND.Storage.setFontPref('large'); ND.App.setState(ND.App.getState()); }")
    page.wait_for_timeout(320)
    page.evaluate("() => document.querySelector('.nav-item[data-tab=\"records\"]').click()")
    audit('기록(다크 · 글자 크게 · 이번 달 달력·평균 기분 줄)')
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    audit('기록(다크 · 글자 크게 · 지난달 달력·평균 기분 줄)')
    page.evaluate("() => ND.Storage.setFontPref('normal')")

    if not errs:
        ok('다크 대비 점검 중 콘솔·페이지 오류 0')
    else:
        bad('다크 대비 점검 오류: %s' % errs[:3])
    page.close()


# ── 5. 레이아웃 (390·320 · 글자 크게) ────────────────────────────────────────
def layout_checks(browser):
    print('· 5. 레이아웃 — 390×844 · 320×568 (글자 크게)')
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

        # 기록 탭 — 이번 달 달력·평균 기분 줄
        click('.nav-item[data-tab="records"]')
        probe('기록 · 이번 달(달력·평균 기분 줄)')
        r0 = page.evaluate(PROBE_JS)
        e0 = verify_calendar(r0, sd, 'layout-cur')
        if e0:
            fails.append('기록 · 이번 달 달력: %s' % e0[:3])
        if r0['cal'] and not all(abs(c['w'] - c['h']) <= 1.5 or (abs(c['h'] - 44) <= 0.6 and c['h'] > c['w']) for c in r0['cal']['cellInfo']):
            fails.append('기록 · 달력 칸 모양 이상 %.1f' % r0['cal']['maxWHdiff'])
        if w == 390:
            page.evaluate("() => { const el = document.getElementById('month-mood-mini'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 80); }")
            page.wait_for_timeout(220)
            page.screenshot(path=os.path.join(OUT, 'cal-390-large.png'))
        elif w == 320:
            page.evaluate("() => { const el = document.getElementById('month-mood-mini'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 70); }")
            page.wait_for_timeout(220)
            page.screenshot(path=os.path.join(OUT, 'cal-320.png'))
        click('#month-mood-mini [data-act="mood-month-prev"]')
        probe('기록 · 지난달(달력·평균 기분 줄)')
        r1 = page.evaluate(PROBE_JS)
        e1 = verify_calendar(r1, sd, 'layout-prev')
        if e1:
            fails.append('기록 · 지난달 달력: %s' % e1[:3])
        if w == 320:
            page.evaluate("() => { const el = document.getElementById('month-mood-mini'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 70); }")
            page.wait_for_timeout(200)
            page.screenshot(path=os.path.join(OUT, 'cal-prev-320.png'))
        click('#month-mood-mini [data-act="mood-month-prev"]')
        probe('기록 · 두 달 전(비슷해요)')
        click('#month-mood-mini [data-act="mood-month-prev"]')
        probe('기록 · 세 달 전(비교 없음)')
        page.evaluate("() => { ND.App.ui.moodMonth = null; ND.App.setState(ND.App.getState()); }")
        page.wait_for_timeout(380)

        # 기록 없는 달
        page.evaluate(SEED_EMPTY_MONTH, {})
        page.wait_for_timeout(460)
        probe('기록 · 기록 없는 달(빈 달 달력)')
        if w == 320:
            page.evaluate("() => { const el = document.getElementById('month-mood-mini'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 70); }")
            page.wait_for_timeout(200)
            page.screenshot(path=os.path.join(OUT, 'cal-empty-320.png'))

        if not fails:
            ok('%d×%d 글자 크게: 탭 5개 + 기록 이번 달·지난달·두 달 전·세 달 전·빈 달 — 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 달력 칸 겹침 0'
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
    sd = page.evaluate('() => window.__seed')
    ver = page.evaluate('() => ND.APP.version')
    r0 = page.evaluate(PROBE_JS)
    e0 = verify_calendar(r0, sd, 'dist-cur') + verify_avg(r0, 'dist-cur')[0]
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(420)
    r1 = page.evaluate(PROBE_JS)
    e1 = verify_calendar(r1, sd, 'dist-prev') + verify_avg(r1, 'dist-prev')[0]
    if (ver == '1.35.0' and not e0 and not e1 and r0['cal']['month'] == sd['cur'] and r1['cal']['month'] == sd['pm']
            and r0['cmp']['avgRow'] and r1['cmp']['avgRow'] and r1['cal']['todayCount'] == 0
            and not errs and not [u for u in failed if 'favicon' not in u]):
        ok('dist 단일 파일: 버전 1.35.0 · 이번 달 달력 %d칸(채움 %d) · ‹ 지난달 달력 %d칸 · 평균 기분 줄 「%s」 · 오류 0 (assets 없이)'
           % (r0['cal']['n'], r0['cal']['filledCount'], r1['cal']['n'], r1['cmp']['avgRow']['lines'][1]))
    else:
        bad('dist 단일 파일 이상: ver %s / e0 %s / e1 %s / cal %s→%s / err %s %s'
            % (ver, e0[:3], e1[:3], r0['cal']['month'] if r0['cal'] else None, r1['cal']['month'] if r1['cal'] else None, errs[:2], failed[:2]))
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

        ctx_cal = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                                timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        calendar_ui_checks(ctx_cal)
        ctx_cal.close()

        ctx_avg = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                                timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        avg_boundary_checks(ctx_avg)
        ctx_avg.close()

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
    print('1.35.0 기분 미니 달력·평균 기분 변화 한 줄 검증 통과 (%d개)' % len(checks))
