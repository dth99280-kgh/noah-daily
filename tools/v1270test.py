#!/usr/bin/env python3
"""NOAH Daily 1.30.0 신규 검증: 과거 달 하루 기록 타임라인 · 전달 대비 기분 변화 한 줄.

확인 항목
  · 정적: 버전 1.30.0 · sw 캐시 noah-daily-v1.30.0-1 · schemaVersion 2 유지 · 상태 구조·DEFAULT_SETTINGS 그대로(새 저장 필드 0) ·
    logic(moodMonthCompare · moodMonthStats untilDay·dayCount) · app(recordsMonthScope · monthMoodCompareHtml · record-scope ·
    records-recent · 달 범위 타임라인 · 원인별 빈 상태 · 지난달 같은 기간 비교) · css(px font-size 규칙 전부 html[data-font="large"]
    ×1.125 짝 · 1.30.0 규칙 · 주석 장식 정리 후 1.25.0/1.26.0 블록 유지) · docs 2개 · README · dist 1.30.0/data URI 93/2,900KB 미만
  · 로직: moodMonthStats(untilDay 창 · 말일 보정 · 0/음수/잘못된 값 · 기존 호출 그대로) · moodMonthCompare(이번 달=지난달 같은 기간 ·
    지난 달=그 전달 전체 · 같은 기간 뒤 기록 제외 · 가장 많은 기분 같음/다름 · 전달 기록 없음 · 해 넘김 · 상태 불변)
  · 화면(390×844):
    - 이번 달: 전달 대비 두 줄(기록 일수 증감 · 가장 많은 기분 변화/그대로, 실제 데이터와 일치) · 타임라인·기분 칩·결과 줄 그대로(최근 45일)
    - ‹ 지난달: 하루 기록이 그 달 기록만(45일 밖 그 달 옛 기록 포함) · 머리 범위 줄(달 이름·기록 개수·「최근 45일 보기」 44px) ·
      결과 줄에 달 이름 · 기분 칩은 그 달 기준 · 필터(종류·기분) 조합과 원인별 빈 상태 · 기분 필터가 없는 달로 옮겼을 때 칩 유지+원인 안내
    - 기록 없는 달: 「{달}에는 기록이 없어요」 빈 안내 + 「최근 45일 보기」 44px · 「최근 45일 보기」 복귀 · 초점/스크롤 유지
    - 검색어를 넣어도 보던 달이 유지되고, 검색을 지우면 보던 달 타임라인으로 복귀
    - 다크 모드 대비: 기록(이번 달 비교 · 지난달 범위 줄/비교 · 빈 달 · 글자 크게) — 글자·테두리 4.5:1 미만 0
    - 레이아웃(390·320, 글자 크게): 탭 5개 + 기록 이번 달·지난달·빈 달·기분 필터 빈 상태 — 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0
    - 스크린샷: .tmp/v1270test/cmp-390.png · month-timeline-390.png · scope-empty-390.png · mood-missing-390.png ·
      cmp-390-large.png · month-timeline-320.png · scope-empty-320.png · mood-missing-320.png
  · dist 단일 파일(assets 없이): 1.30.0 실행 · 전달 대비 비교 · 과거 달 타임라인 범위 · 「최근 45일 보기」 복귀 · 오류 0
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
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v1270test')
os.makedirs(OUT, exist_ok=True)

_spec = importlib.util.spec_from_file_location('v1230test', os.path.join(ROOT, 'tools', 'v1230test.py'))
VT = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(VT)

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


# ── 시드: 과거 달 하루 기록 타임라인 · 전달 대비 기분 변화 ───────────────────
SEED_UI = r"""(opts) => {
  const L = ND.Logic, T = L.todayKey();
  const cur = T.slice(0, 7);
  const day = L.parseKey(T).getDate();
  const pad = (n) => (n < 10 ? '0' : '') + n;
  const daysIn = (mk) => new Date(Number(mk.slice(0, 4)), Number(mk.slice(5, 7)), 0).getDate();
  const pm = L.shiftMonthKey(cur, -1), pm2 = L.shiftMonthKey(cur, -2), pm3 = L.shiftMonthKey(cur, -3);
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.settings.mode = 'light'; st.settings.accent = 'peach';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  /* 이번 달: 오늘부터 거꾸로 최대 7일(오늘이 달 초여도 이번 달 안에서만) */
  const curDays = [];
  for (let k = day; k >= 1 && curDays.length < 7; k--) curDays.push(cur + '-' + pad(k));
  const vals = [5, 4, 4, 3, 2, 5, 1];
  const notes = ['아침 산책과 커피', '퇴근길 산책', '책 읽기', '산책은 쉬었어요', '비 오는 날', '', ''];
  curDays.forEach((k, i) => {
    L.setMood(st, k, vals[i]);
    if (notes[i]) L.setNote(st, k, notes[i]);
  });
  if (day >= 9) L.setNote(st, cur + '-' + pad(day - 8), '일기만 있는 날');
  /* 이번 달 할 일: 오늘 완료 · 있으면 이번 달 셋째 기록 날 완료 */
  const t1 = L.saveTask(st, {title: '보고서 쓰기', date: T, category: 'work'}).task;
  L.toggleTask(st, L.tasksForDate(st, T).find(x => x.id === t1.id));
  if (curDays.length >= 3) {
    const t2 = L.saveTask(st, {title: '물 마시기', date: curDays[2], category: 'health'}).task;
    L.toggleTask(st, L.tasksForDate(st, curDays[2]).find(x => x.id === t2.id));
  }
  /* 지난달: 같은 기간(1~오늘 날짜) 안 03·12·20 + 같은 기간 뒤 1일(오늘 날짜 다음 날) · 일기만 07 · 할 일 15 */
  const pmLast = daysIn(pm);
  L.setMood(st, pm + '-03', 2); L.setNote(st, pm + '-03', '비 오는 날');
  L.setMood(st, pm + '-12', 2);
  L.setMood(st, pm + '-20', 4); L.setNote(st, pm + '-20', '산책');
  L.setNote(st, pm + '-07', '지난달 일기만');
  const pmCut = Math.min(day, pmLast);
  const pmLate = pmCut + 1;
  const hasLate = pmLate <= pmLast;
  if (hasLate) { L.setMood(st, pm + '-' + pad(pmLate), 5); L.setNote(st, pm + '-' + pad(pmLate), '월말 기록'); }
  const tPrev = L.saveTask(st, {title: '지난달 할 일', date: pm + '-15', category: 'work'}).task;
  L.toggleTask(st, L.tasksForDate(st, pm + '-15').find(x => x.id === tPrev.id));
  /* 두 달 전: 보통 2일 · 세 달 전: 보통 1일(이동 범위의 첫 달) */
  L.setMood(st, pm2 + '-05', 3); L.setNote(st, pm2 + '-05', '보통의 날');
  L.setMood(st, pm2 + '-18', 3); L.setNote(st, pm2 + '-18', '다시 보통');
  L.setMood(st, pm3 + '-15', 3);
  ND.Storage.save(st); ND.App.setState(st);
  window.__seed = {T: T, cur: cur, day: day, pm: pm, pm2: pm2, pm3: pm3, hasLate: hasLate, pmLate: pmLate};
  const r = document.querySelector('.nav-item[data-tab="records"]'); if (r) r.click();
}"""

# 기록 없는 달 검증용: 두 달 전(pm2) 기록을 지운 상태로 이동
SEED_EMPTY_MONTH = r"""(opts) => {
  const st = ND.App.getState(), S = window.__seed;
  Object.keys(st.logs).forEach(k => { if (k.indexOf(S.pm2 + '-') === 0) delete st.logs[k]; });
  st.tasks = (st.tasks || []).filter(t => String(t.date || '').indexOf(S.pm2 + '-') !== 0);
  ND.App.setState(st);
  ND.App.ui.moodMonth = S.pm2;
  document.querySelector('.nav-item[data-tab="records"]').click();
}"""

# 기분 기록이 하나도 없는 상태(이번 달·지난달 모두) — 기존 빈 카드 유지 확인
SEED_NO_MOOD = r"""(opts) => {
  const st = ND.App.getState(), S = window.__seed;
  Object.keys(st.logs).forEach(k => { delete st.logs[k]; });
  ND.App.setState(st);
  ND.App.ui.moodMonth = null; ND.App.ui.moodFilter = 'all'; ND.App.ui.recordsFilter = 'all';
  document.querySelector('.nav-item[data-tab="records"]').click();
}"""

# ── 로직 JS ──────────────────────────────────────────────────────────────────
LOGIC_JS = r"""() => {
  const L = ND.Logic, T = L.todayKey(), cur = T.slice(0, 7);
  const tp = L.parseKey(T), day = tp.getDate();
  const pad = (n) => (n < 10 ? '0' : '') + n;
  const daysIn = (mk) => new Date(Number(mk.slice(0, 4)), Number(mk.slice(5, 7)), 0).getDate();
  const pm = L.shiftMonthKey(cur, -1), pm2 = L.shiftMonthKey(cur, -2);
  const out = {version: ND.APP.version, schema: ND.APP.schemaVersion, day: day, cur: cur, pm: pm, pm2: pm2};
  out.stateKeys = Object.keys(ND.createState()).sort();
  out.settingsKeys = Object.keys(ND.createState().settings).sort();

  /* 1) moodMonthStats untilDay */
  const s = ND.createState(); s.onboarded = true;
  const pmLast = daysIn(pm);
  L.setMood(s, pm + '-03', 2); L.setMood(s, pm + '-12', 2); L.setMood(s, pm + '-20', 4);
  L.setMood(s, pm + '-' + pad(pmLast), 5);
  L.setMood(s, pm + '-05', 9); /* 잘못된 기분 값 */
  const before = JSON.stringify(s);
  const yP = Number(pm.slice(0, 4)), mP = Number(pm.slice(5, 7)) - 1;
  const full = L.moodMonthStats(s, yP, mP);
  const cut15 = L.moodMonthStats(s, yP, mP, 15);
  const cut0 = L.moodMonthStats(s, yP, mP, 0);
  const cutNeg = L.moodMonthStats(s, yP, mP, -3);
  const cutBig = L.moodMonthStats(s, yP, mP, 99);
  const cutStr = L.moodMonthStats(s, yP, mP, 'abc');
  const cutFloat = L.moodMonthStats(s, yP, mP, 12.9);
  const cutNull = L.moodMonthStats(s, yP, mP, null);
  out.statsMutated = JSON.stringify(s) !== before;
  out.stats = {
    fullTotal: full.total, fullDayCount: full.dayCount, fullDays: full.days, fullTop: full.top ? full.top.value : null,
    cut15Total: cut15.total, cut15DayCount: cut15.dayCount, cut15Top: cut15.top ? cut15.top.value : null,
    cut0Total: cut0.total, cut0DayCount: cut0.dayCount, cut0Top: cut0.top,
    cutNegTotal: cutNeg.total, cutBigTotal: cutBig.total, cutBigDayCount: cutBig.dayCount,
    cutStrTotal: cutStr.total, cutStrDayCount: cutStr.dayCount,
    cutFloatTotal: cutFloat.total, cutFloatDayCount: cutFloat.dayCount,
    cutNullTotal: cutNull.total, cutNullDayCount: cutNull.dayCount
  };

  /* 2) moodMonthCompare — 이번 달(지난달 같은 기간) */
  const c = ND.createState(); c.onboarded = true;
  /* 이번 달: 1일~오늘 중 3일 (오늘 포함) */
  L.setMood(c, T, 5);
  if (day >= 2) L.setMood(c, cur + '-' + pad(day - 1), 4);
  if (day >= 3) L.setMood(c, cur + '-' + pad(day - 2), 4);
  /* 지난달: 같은 기간 안 2일(03·12) + 같은 기간 뒤 1일(오늘 날짜+1, 말일 안이면) */
  const pmCut = Math.min(day, pmLast);
  L.setMood(c, pm + '-03', 2); L.setMood(c, pm + '-12', 2);
  const lateDay = pmCut + 1;
  const cmpLate = lateDay <= pmLast;
  if (cmpLate) L.setMood(c, pm + '-' + pad(lateDay), 1);
  const beforeC = JSON.stringify(c);
  const cmpCur = L.moodMonthCompare(c);
  const cmpCurExplicit = L.moodMonthCompare(c, Number(cur.slice(0, 4)), Number(cur.slice(5, 7)) - 1);
  const cmpPrev = L.moodMonthCompare(c, yP, mP);
  const cmpMutated = JSON.stringify(c) !== beforeC;
  out.cmpCur = {
    isThisMonth: cmpCur.isThisMonth, year: cmpCur.year === Number(cur.slice(0, 4)), month: cmpCur.month === Number(cur.slice(5, 7)) - 1,
    curTotal: cmpCur.curTotal, prevTotal: cmpCur.prevTotal, daysDiff: cmpCur.daysDiff,
    prevUptoDay: cmpCur.prevUptoDay, uptoDay: cmpCur.uptoDay, prevLabel: cmpCur.prevLabel,
    prevYear: cmpCur.prevYear, prevMonth: cmpCur.prevMonth,
    prevHasData: cmpCur.prevHasData, hasData: cmpCur.hasData, topSame: cmpCur.topSame,
    prevTop: cmpCur.prevTop ? cmpCur.prevTop.value : null, curTop: cmpCur.curTop ? cmpCur.curTop.value : null,
    explicitSame: JSON.stringify(cmpCur) === JSON.stringify(cmpCurExplicit),
    expectPrevUpto: Math.min(day, pmLast), curExpectTotal: Math.min(3, day),
    prevExpectTotal: [3, 12].filter(d => d <= Math.min(day, pmLast)).length,
    lateDay: lateDay, cmpLate: cmpLate, pmLast: pmLast, day: day
  };
  out.cmpPrev = {
    isThisMonth: cmpPrev.isThisMonth, curTotal: cmpPrev.curTotal, prevTotal: cmpPrev.prevTotal, daysDiff: cmpPrev.daysDiff,
    prevLabel: cmpPrev.prevLabel, prevMonth: cmpPrev.prevMonth === Number(pm2.slice(5, 7)) - 1, prevYear: cmpPrev.prevYear,
    prevUptoDay: cmpPrev.prevUptoDay, prevHasData: cmpPrev.prevHasData,
    expectPrevUpto: daysIn(pm2), expectCurTotal: 2 + (cmpLate ? 1 : 0), expectPrevTotal: 0
  };
  out.cmpMutated = cmpMutated;

  /* 3) 가장 많은 기분 같음/다름 · 전달 기록 없음 · 해 넘김 */
  const t = ND.createState(); t.onboarded = true;
  L.setMood(t, pm + '-03', 4); L.setMood(t, pm + '-04', 4);
  const cmpNone = L.moodMonthCompare(t); /* 이번 달: 기록 0 → hasData false, 지난달 기록 있음 */
  const t2 = ND.createState(); t2.onboarded = true;
  L.setMood(t2, T, 4); L.setMood(t2, pm + '-03', 4); L.setMood(t2, pm + '-04', 4);
  const cmpSame = L.moodMonthCompare(t2); /* 이번 달 최고 4 · 지난달 최고 4 → topSame */
  const t3 = ND.createState(); t3.onboarded = true;
  L.setMood(t3, T, 2);
  const cmpNoPrev = L.moodMonthCompare(t3); /* 지난달 기록 0 → prevHasData false */
  const jan = L.moodMonthCompare(t3, 2027, 0); /* 1월 → 전달은 작년 12월 */
  out.cmpEdge = {
    noneHasData: cmpNone.hasData, nonePrevHasData: cmpNone.prevHasData,
    sameTop: cmpSame.topSame, sameDaysDiff: cmpSame.daysDiff,
    noPrevHasData: cmpNoPrev.hasData, noPrevPrevHasData: cmpNoPrev.prevHasData, noPrevPrevTotal: cmpNoPrev.prevTotal,
    janPrevYear: jan.prevYear, janPrevMonth: jan.prevMonth, janPrevLabel: jan.prevLabel, janIsThisMonth: jan.isThisMonth
  };
  return out;
}"""

# ── 화면 JS: 기록 탭 전달 대비 비교 · 달 범위 타임라인 ──────────────────────
PROBE_JS = r"""() => {
  const q = (s) => document.querySelector(s);
  const txt = (el) => el ? el.textContent.replace(/\s+/g, ' ').trim() : null;
  const itxt = (el) => el ? el.innerText.replace(/\s+/g, ' ').trim() : null;
  const st = ND.App.getState(), L = ND.Logic, T = L.todayKey(), cur = T.slice(0, 7);
  const shown = ND.App.ui.moodMonth || cur;
  const y = Number(shown.slice(0, 4)), m = Number(shown.slice(5, 7)) - 1;
  const isCur = shown === cur;
  const lastDay = new Date(y, m + 1, 0).getDate();
  const md = L.moodMonthStats(st, y, m);
  const cmp = L.moodMonthCompare(st, y, m);
  const label = y + '년 ' + (m + 1) + '월';

  /* 기대: 보고 있는 범위의 기록 날짜(내림차순) */
  const expDates = [];
  if (isCur) {
    for (let i = 0; i < 45; i++) { const k = L.addDays(T, -i); if (L.dayInfo(st, k).hasContent) expDates.push(k); }
  } else {
    for (let d = lastDay; d >= 1; d--) {
      const k = shown + '-' + (d < 10 ? '0' : '') + d;
      if (k <= T && L.dayInfo(st, k).hasContent) expDates.push(k);
    }
  }
  const moodStats = isCur
    ? L.moodRangeStats(st, L.addDays(T, -44), T)
    : L.moodRangeStats(st, shown + '-01', shown + '-' + (lastDay < 10 ? '0' : '') + lastDay);
  const mf = ND.App.ui.moodFilter;
  const mV = (mf === 'all' || mf === null || mf === undefined) ? 'all' : (ND.moodByValue(Number(mf)) ? Number(mf) : 'all');
  const expChips = ['all'].concat(moodStats.rows.filter(r => r.count > 0 || (mV !== 'all' && r.value === mV)).map(r => String(r.value)));

  /* 기대 문구 (앱과 같은 규칙으로 파이썬이 대조) */
  const baseLbl = isCur ? '지난달 같은 기간' : cmp.prevLabel;
  let expDays, expTop, expNone = null;
  if (!cmp.hasData) {
    /* 기록 없는 달: 비교 상자 없음 */
  } else if (!cmp.prevHasData) {
    expNone = (isCur ? '지난달 같은 기간' : cmp.prevLabel) + '에는 기분 기록이 없어 비교할 수 없어요';
  } else {
    if (cmp.daysDiff > 0) expDays = baseLbl + '보다 기록 ' + cmp.daysDiff + '일 늘었어요';
    else if (cmp.daysDiff < 0) expDays = baseLbl + '보다 기록 ' + (-cmp.daysDiff) + '일 줄었어요';
    else expDays = baseLbl + '과 기록 일수가 같아요';
    if (cmp.topSame) expTop = '가장 많은 기분은 ' + cmp.curTop.emoji + ' ' + cmp.curTop.label + ' 그대로예요';
    else expTop = '가장 많은 기분은 ' + cmp.prevTop.emoji + ' ' + cmp.prevTop.label + ' → ' + cmp.curTop.emoji + ' ' + cmp.curTop.label;
  }

  const cmpBox = q('#month-mood-cmp');
  const rowDays = cmpBox ? cmpBox.querySelector('[data-kind="days"]') : null;
  const rowTop = cmpBox ? cmpBox.querySelector('[data-kind="top"]') : null;
  const scope = q('#record-scope');
  const recentBtn = q('#record-scope [data-act="records-recent"]');
  const empty = q('#record-empty');
  const emptyMonth = q('#records-empty');
  return {
    month: txt(q('#month-mood-month')),
    title: txt(q('#month-mood-mini .section-head h2')),
    label: label, isCur: isCur, shown: shown,
    mdTotal: md.total, mdTop: md.top ? md.top.value : null,
    cmp: {
      block: !!cmpBox, none: cmpBox ? cmpBox.classList.contains('is-none') : null,
      noneText: cmpBox ? txt(cmpBox.querySelector('.month-mood__cmp-none')) : null,
      daysText: txt(rowDays), topText: txt(rowTop),
      diffAttr: rowDays ? rowDays.getAttribute('data-diff') : null,
      fromAttr: rowTop ? rowTop.getAttribute('data-from') : null,
      toAttr: rowTop ? rowTop.getAttribute('data-to') : null,
      expDays: expDays || null, expTop: expTop || null, expNone: expNone,
      daysDiff: cmp.daysDiff, prevHasData: cmp.prevHasData, topSame: cmp.topSame,
      prevTop: cmp.prevTop ? cmp.prevTop.value : null, curTop: cmp.curTop ? cmp.curTop.value : null,
      curTotal: cmp.curTotal, prevTotal: cmp.prevTotal, prevLabel: cmp.prevLabel,
      isThisMonth: cmp.isThisMonth, uptoDay: cmp.uptoDay, prevUptoDay: cmp.prevUptoDay, hasData: cmp.hasData,
      pmLast: new Date(cmp.prevYear, cmp.prevMonth + 1, 0).getDate(),
      bColorOk: (() => {
        if (!rowDays) return null;
        const b = rowDays.querySelector('b');
        return b ? getComputedStyle(b).color !== getComputedStyle(rowDays).color : null;
      })(),
      rowDisplay: rowDays ? getComputedStyle(rowDays).display : null,
      keepAll: cmpBox ? getComputedStyle(cmpBox).wordBreak : null
    },
    scope: scope ? {
      text: itxt(scope), month: txt(scope.querySelector('.record-scope__month')), count: txt(scope.querySelector('.record-scope__count')),
      btn: recentBtn ? {t: txt(recentBtn), act: recentBtn.getAttribute('data-act'),
        h: Math.round(recentBtn.getBoundingClientRect().height), w: Math.round(recentBtn.getBoundingClientRect().width)} : null,
      expCount: expDates.length + '개'
    } : null,
    result: itxt(q('#record-result')),
    cards: Array.from(document.querySelectorAll('.timeline .record-card')).map(c => c.getAttribute('data-key')),
    empty: empty ? {
      title: txt(empty.querySelector('.empty__title')), desc: itxt(empty.querySelector('.empty__desc')),
      btnT: txt(empty.querySelector('.btn')), btnAct: empty.querySelector('.btn').getAttribute('data-act'),
      btnH: Math.round(empty.querySelector('.btn').getBoundingClientRect().height)
    } : null,
    emptyMonth: emptyMonth ? {
      title: txt(emptyMonth.querySelector('.empty__title')), desc: itxt(emptyMonth.querySelector('.empty__desc')),
      btnT: txt(emptyMonth.querySelector('.btn')), btnAct: emptyMonth.querySelector('.btn').getAttribute('data-act'),
      btnH: Math.round(emptyMonth.querySelector('.btn').getBoundingClientRect().height)
    } : null,
    chips: Array.from(document.querySelectorAll('#mood-filter-row .mood-chip')).map(c => ({
      v: c.getAttribute('data-mood'), on: c.classList.contains('is-active'), pressed: c.getAttribute('aria-pressed'), t: txt(c),
      h: Math.round(c.getBoundingClientRect().height)
    })),
    expChips: expChips,
    kinds: Array.from(document.querySelectorAll('#records-kind-filter .opt')).map(b => ({
      id: b.getAttribute('data-filter'), on: b.classList.contains('is-active'), pressed: b.getAttribute('aria-pressed')
    })),
    expDates: expDates,
    uiMonth: ND.App.ui.moodMonth, uiMood: ND.App.ui.moodFilter, uiKind: ND.App.ui.recordsFilter,
    activeAct: document.activeElement ? document.activeElement.getAttribute('data-act') : null,
    stateHasUi: JSON.stringify(st).indexOf('moodMonth') >= 0 || JSON.stringify(st).indexOf('moodFilter') >= 0,
    stateKeys: Object.keys(st).sort()
  };
}"""

# 검색 상태 확인
SEARCH_JS = r"""() => {
  const q = (s) => document.querySelector(s);
  const txt = (el) => el ? el.textContent.replace(/\s+/g, ' ').trim() : null;
  return {
    query: ND.App.ui.searchQuery, searching: q('#records-tab').classList.contains('is-searching'),
    restDisplay: q('#records-rest') ? getComputedStyle(q('#records-rest')).display : null,
    summary: txt(q('.search-summary__count')),
    items: document.querySelectorAll('#record-search-results .search-item').length,
    uiMonth: ND.App.ui.moodMonth,
    month: txt(q('#month-mood-month'))
  };
}"""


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

    if "version: '1.30.0'" in data:
        ok('앱 버전 1.30.0')
    else:
        bad('data.js 버전이 1.30.0이 아님')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.30.0-1':
        ok('서비스워커 캐시 noah-daily-v1.30.0-1')
    else:
        bad('서비스워커 캐시 이상: %s' % (m.group(1) if m else '없음'))
    if ('schemaVersion: 2' in data and "storageKey: 'noah-daily.state.v1'" in data
            and "backupKey: 'noah-daily.backup.v1'" in data and "backupMetaKey: 'noah-daily.backup-meta.v1'" in data
            and "fontKey: 'noah-daily.font.v1'" in data):
        ok('data.js: schemaVersion 2·기존 저장 키 그대로 (새 저장 필드 0)')
    else:
        bad('data.js 저장 키/스키마 이상')
    if 'moodMonth' not in data and 'moodFilter' not in data and 'moodMonthCompare' not in data and 'recordsFilter' not in data:
        ok('data.js: 1.30.0에서 기본 상태·설정 필드 추가 없음')
    else:
        bad('data.js 에 1.30.0 저장 필드가 생김')

    lg_need = ['moodMonthCompare: function', 'moodMonthStats: function (state, year, month, untilDay)',
               'isFinite(ud)', 'prevUpto = isThisMonth ? Math.min(tp.getDate(), prevLast) : prevLast',
               'dayCount: upto', 'daysDiff: cur.total - prev.total', 'topSame:', 'moodMonthBounds: function',
               'shiftMonthKey: function', 'focusCatSessions: function', 'function focusCatOf', 'moodRangeStats: function']
    miss = [x for x in lg_need if x not in logic]
    if not miss:
        ok('logic.js: moodMonthCompare(전달 대비) · moodMonthStats untilDay·dayCount · 기존 기분/집중 함수 유지')
    else:
        bad('logic.js 누락: %s' % miss)

    app_need = ['function recordsMonthScope', 'function monthMoodCompareHtml', 'recordsMonthScope()',
                'L.moodMonthCompare(state, d.year, d.month)', 'monthMoodCompareHtml(info, d)',
                'data-act="records-recent"', 'id="record-scope"', 'record-scope__month', 'record-scope__count',
                'record-scope__btn', '최근 45일 보기', '에는 기록이 없어요', '이 달에는 기분·일기·할 일 기록이 없어요',
                '지난달 같은 기간', '보다 기록 <b>', '가장 많은 기분은 ', '에는 기분 기록이 없어 비교할 수 없어요',
                'id="month-mood-cmp"', 'month-mood__cmp-row', 'var moodChips = moodStats.rows.filter',
                "var cond = [scope ? scope.label : '최근 45일'];", "scope ? L.moodRangeStats(state, scope.key + '-01'"]
    miss = [x for x in app_need if x not in app]
    if not miss:
        ok('app.js: 기록 범위 줄(달 이름·개수·최근 45일 보기) · 달 범위 타임라인 · 원인별 빈 상태 · 전달 대비 두 줄')
    else:
        bad('app.js 1.30.0 누락: %s' % miss)

    # CSS: px font-size 규칙 전부 html[data-font="large"] ×1.125 짝
    css_no_large = '\n'.join(ln for ln in css.split('\n') if not ln.strip().startswith('html[data-font="large"]'))
    orig = re.findall(r'(?<![0-9.])font-size:\s*([0-9.]+)px', re.sub(r'/\*.*?\*/', '', css_no_large, flags=re.S))
    large = re.findall(r'font-size:\s*([0-9.]+)px', '\n'.join(
        ln for ln in css.split('\n') if ln.strip().startswith('html[data-font="large"]')))
    expect = sorted('%g' % round(float(v) * 1.125, 4) for v in orig)
    got = sorted('%g' % float(v) for v in large)
    if len(orig) >= 388 and expect == got:
        ok('style.css: px font-size %d개 규칙 전부 html[data-font="large"] ×1.125 짝(값 일치 %d개) — 1.30.0 새 규칙 2쌍 포함' % (len(orig), len(large)))
    else:
        bad('style.css 글자 크게 짝 이상: 원본 %d / 큰 %d / 차이 %s' % (len(orig), len(large), sorted(set(expect) ^ set(got))[:6]))
    css_need = ['1.27.0: 과거 달 하루 기록 타임라인 · 전달 대비 기분 변화 한 줄',
                '.month-mood__cmp { display: grid;', 'html[data-font="large"] .month-mood__cmp { font-size: 12.9375px; }',
                '.month-mood__cmp-row { display: block; text-wrap: balance; }', '.month-mood__cmp.is-none { color: var(--text-mute); }',
                '.record-scope { display: flex; flex-wrap: wrap;', '.record-scope__label { flex: 1 1 auto;',
                'html[data-font="large"] .record-scope__label { font-size: 13.5px; }', '.record-scope__btn { flex: 0 0 auto; min-height: var(--tap);',
                'background: var(--brand-tint); border: 1px solid var(--brand);']
    miss = [x for x in css_need if x not in css]
    if not miss:
        ok('style.css: 1.30.0 규칙(비교 두 줄 상자·달 범위 줄·44px 버튼) + 크게 짝 2쌍')
    else:
        bad('style.css 1.30.0 규칙 누락: %s' % miss)
    if ('1.25.0: 기록 탭 기분 필터' in css and '1.26.0: 기록 탭 월 이동 기분 요약' in css
            and '1.24.0: 글자 크기 선택' in css and '/* ── 1.12.0: 한글 줄바꿈 디테일' in css
            and 'html[data-mode="dark"] .mood-dist__row.is-zero { opacity: 0.88; }' in css):
        ok('style.css: 1.26.0·1.25.0·1.24.0 블록·1.23.0 다크 보정·1.12.0 줄바꿈 블록 그대로 유지(주석 장식만 정리)')
    else:
        bad('style.css 기존 블록 유실')

    doc_path = os.path.join(ROOT, 'docs', 'v1.27.0.md')
    ref_path = os.path.join(ROOT, 'docs', 'v1.27.0-references.md')
    if os.path.exists(doc_path) and os.path.getsize(doc_path) >= 5000:
        dd = open(doc_path, encoding='utf-8').read()
        need_d = ['1.27.0', 'noah-daily-v1.27.0-1', '과거 달', '하루 기록', '최근 45일 보기', '지난달 같은 기간',
                  'moodMonthCompare', 'moodMonthStats', 'untilDay', 'recordsMonthScope', 'schemaVersion 2', 'v1270test', '한계']
        if all(x in dd for x in need_d):
            ok('docs/v1.27.0.md: %.1fKB · 과거 달 타임라인·전달 대비 비교·검증 절차·한계' % (os.path.getsize(doc_path) / 1024))
        else:
            bad('docs/v1.27.0.md 내용 부족: %s' % [x for x in need_d if x not in dd])
    else:
        bad('docs/v1.27.0.md 없음/작음')
    if os.path.exists(ref_path) and os.path.getsize(ref_path) >= 1000:
        dr = open(ref_path, encoding='utf-8').read()
        names = ['NN/g', 'Cloudscape', 'Statecraft', 'Master Design', 'W3C', 'Visa', 'Daylio', 'Wybe']
        links = re.findall(r'https?://[^\s)]+', dr)
        if all(n in dr for n in names) and len(links) >= 5 and '레퍼런스' in dr:
            ok('docs/v1.27.0-references.md: 빈 상태·기간 비교·월 범위 타임라인 사례 %d곳(%s) 링크' % (len(links), ', '.join(names)))
        else:
            bad('docs/v1.27.0-references.md 내용 부족 (links %d)' % len(links))
    else:
        bad('docs/v1.27.0-references.md 없음/작음')

    if ('1.30.0' in readme and 'docs/v1.27.0.md' in readme and 'v1.27.0-references.md' in readme
            and 'v1270test.py' in readme and 'verify_live_v1270.py' in readme
            and 'docs/v1.26.0.md' in readme and '과거 달' in readme and '지난달 같은 기간' in readme):
        ok('README.md: 1.30.0·과거 달 하루 기록·전달 대비 비교·docs 링크·테스트 안내 반영 · 이전 문서 링크 유지')
    else:
        bad('README.md 1.30.0 반영 부족')

    if ("version: '1.30.0'" in dist and 'records-recent' in dist and 'month-mood__cmp' in dist and 'record-scope' in dist
            and 'moodMonthCompare' in dist and 'recordsMonthScope' in dist
            and '1.26.0: 기록 탭 월 이동 기분 요약' in dist and '1.25.0: 기록 탭 기분 필터' in dist
            and '1.24.0: 글자 크기 선택' in dist):
        ok('dist 단일 파일 1.30.0: 전달 대비 비교·과거 달 범위 타임라인 코드·스타일 포함(1.26.0·1.25.0·1.24.0 기능 유지)')
    else:
        bad('dist 에 1.30.0 기능이 없음')
    dkb = os.path.getsize(dist_path) / 1024
    duri = len(re.findall(r'data:image/(?:webp|png|jpeg);base64,', dist))
    if duri == 93 and 2820 < dkb < 2900:
        ok('dist: %.1fKB (1.26.0 2,894.9KB 대비 %+.1fKB) · data URI %d개(새 이미지 0) · 2,900KB 미만' % (dkb, dkb - 2894.9, duri))
    else:
        bad('dist 용량/데이터URI 이상: %.1fKB · %d개' % (dkb, duri))
    if 'import-file' in index and 'js/logic.js' in index and 'js/app.js' in index:
        ok('index.html: 기존 스크립트 구성 그대로')


# ── 2. 로직 검증 ─────────────────────────────────────────────────────────────
def logic_checks(page):
    print('· 2. 로직 (moodMonthStats untilDay · moodMonthCompare)')
    d = page.evaluate(LOGIC_JS)
    if d['version'] == '1.30.0' and d['schema'] == 2:
        ok('실행 중 앱 버전 1.30.0 · schemaVersion 2')
    else:
        bad('버전/스키마 이상: %s %s' % (d['version'], d['schema']))
    want_keys = ['achievements', 'app', 'createdAt', 'focusLog', 'goals', 'habitLog', 'habits', 'inventory', 'ledger', 'logs',
                 'meta', 'occurrences', 'onboarded', 'outfitPresets', 'profile', 'progress', 'roomPresets', 'routinePacks',
                 'schemaVersion', 'settings', 'tasks', 'updatedAt']
    want_settings = ['accent', 'animations', 'mode', 'notifications', 'showCompleted', 'sound', 'weekStart']
    if d['stateKeys'] == want_keys and d['settingsKeys'] == want_settings:
        ok('새 저장 필드 0: createState 최상위 %d개·settings %d개가 1.26.0과 같음' % (len(want_keys), len(want_settings)))
    else:
        bad('상태 구조가 달라짐: %s / %s' % (d['stateKeys'], d['settingsKeys']))

    st = d['stats']
    if (not d['statsMutated'] and st['fullTotal'] == 4 and st['fullTop'] == 2 and st['fullDayCount'] == st['fullDays']
            and st['cut15Total'] == 2 and st['cut15DayCount'] == 15 and st['cut15Top'] == 2
            and st['cut0Total'] == 0 and st['cut0DayCount'] == 0 and st['cut0Top'] is None
            and st['cutNegTotal'] == 0 and st['cutBigTotal'] == 4 and st['cutBigDayCount'] == st['fullDays']
            and st['cutStrTotal'] == 4 and st['cutStrDayCount'] == st['fullDays']
            and st['cutFloatTotal'] == 2 and st['cutFloatDayCount'] == 12
            and st['cutNullTotal'] == 4 and st['cutNullDayCount'] == st['fullDays']):
        ok('moodMonthStats(untilDay): 지난달 전체 4일 · 15일까지 2일(나쁨 2) · 0/+음수 0 · 99는 말일 보정 · 잘못된 값은 전체 · 12.9→12 · null=전체 · 상태 불변')
    else:
        bad('moodMonthStats untilDay 이상: %s' % st)

    c = d['cmpCur']
    if (c['isThisMonth'] and c['year'] and c['month'] and c['explicitSame'] and not d['cmpMutated']
            and c['curTotal'] == c['curExpectTotal'] and c['prevTotal'] == c['prevExpectTotal']
            and c['daysDiff'] == c['curTotal'] - c['prevTotal']
            and c['uptoDay'] == d['day'] and c['prevUptoDay'] == c['expectPrevUpto']
            and c['hasData'] and c['prevLabel'] == str(int(d['pm'].split('-')[1])) + '월'
            and c['prevYear'] == int(d['pm'].split('-')[0]) and c['prevMonth'] == int(d['pm'].split('-')[1]) - 1
            and c['prevTop'] == 2 and c['curTop'] == 4 and c['topSame'] is False):
        ok('moodMonthCompare(이번 달): 오늘까지 %d일 vs 지난달 같은 기간(1~%d일) %d일 → diff %+d · 최고 나쁨(2)→좋음(4) · 같은 기간 뒤(지난달 %d일) 기록 제외 · 생략 인자=명시 인자 · 상태 불변'
           % (c['curTotal'], c['prevUptoDay'], c['prevTotal'], c['daysDiff'], c['lateDay']))
    else:
        bad('moodMonthCompare 이번 달 이상: %s (day %d, pmLast %d)' % (c, d['day'], c['pmLast']))
    p = d['cmpPrev']
    if (not p['isThisMonth'] and p['curTotal'] == p['expectCurTotal'] and p['prevTotal'] == p['expectPrevTotal']
            and p['prevUptoDay'] == p['expectPrevUpto'] and p['prevMonth'] and p['prevLabel'] == str(int(d['pm2'].split('-')[1])) + '월'
            and p['daysDiff'] == p['curTotal'] - p['prevTotal']):
        ok('moodMonthCompare(지난 달): 그 달 전체 %d일 vs 그 전달 전체(말일 %d일까지) · 그 전달 기록 없음 → prevHasData false'
           % (p['curTotal'], p['prevUptoDay']))
    else:
        bad('moodMonthCompare 지난 달 이상: %s' % p)
    e = d['cmpEdge']
    if (e['noneHasData'] is False and e['nonePrevHasData'] is True
            and e['sameTop'] is True and e['sameDaysDiff'] == -1
            and e['noPrevHasData'] is True and e['noPrevPrevHasData'] is False and e['noPrevPrevTotal'] == 0
            and e['janPrevYear'] == 2026 and e['janPrevMonth'] == 11 and e['janPrevLabel'] == '12월' and e['janIsThisMonth'] is False):
        ok('moodMonthCompare 경계: 이번 달 기록 0 → hasData false · 같은 최고 기분 → topSame · 전달 기록 0 → prevHasData false · 1월→작년 12월')
    else:
        bad('moodMonthCompare 경계 이상: %s' % e)


# ── 3. 화면 검증: 이번 달 비교 · 과거 달 타임라인 · 필터 · 빈 상태 ──────────
def records_ui_checks(ctx):
    print('· 3. 화면 — 전달 대비 비교 · 과거 달 하루 기록 타임라인 · 필터 조합 · 빈 상태')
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

    # (1) 이번 달: 전달 대비 비교 + 기존 최근 45일 타임라인 그대로
    r0 = page.evaluate(PROBE_JS)
    c0 = r0['cmp']
    c0_ok = (c0['block'] and c0['isThisMonth'] and c0['hasData']
             and c0['daysDiff'] == c0['curTotal'] - c0['prevTotal']
             and c0['uptoDay'] == sd['day'] and c0['prevUptoDay'] == min(sd['day'], c0['pmLast'])
             and c0['rowDisplay'] == 'block' and c0['keepAll'] == 'keep-all' and c0['bColorOk'] is True)
    if c0['prevHasData']:
        c0_ok = c0_ok and not c0['none'] and c0['daysText'] == c0['expDays'] and c0['topText'] == c0['expTop'] \
            and c0['diffAttr'] == str(c0['daysDiff']) and c0['fromAttr'] == str(c0['prevTop']) and c0['toAttr'] == str(c0['curTop'])
        c0_msg = '「%s」·「%s」 (실제 기록 %d vs %d일 · 최고 %s→%s · data-diff %s)' % (
            c0['daysText'], c0['topText'], c0['curTotal'], c0['prevTotal'], c0['prevTop'], c0['curTop'], c0['diffAttr'])
    else:
        c0_ok = c0_ok and c0['none'] is True and c0['noneText'] == c0['expNone']
        c0_msg = '「%s」 (지난달 같은 기간 기록 없음)' % c0['noneText']
    if r0['isCur'] and r0['title'] == '이번 달 기분 요약' and r0['month'] == r0['label'] and c0_ok:
        ok('이번 달 전달 대비 비교: ' + c0_msg)
    else:
        bad('이번 달 전달 대비 비교 이상: %s' % c0)
    if (r0['scope'] is None and r0['result'] == '결과 %d개 최근 45일' % len(r0['expDates'])
            and r0['cards'] == r0['expDates'] and [x['v'] for x in r0['chips']] == r0['expChips']
            and all(x['h'] >= 38 for x in r0['chips'])):
        ok('이번 달 하루 기록은 기존 그대로: 결과 %d개 · 최근 45일 · 기분 칩 %s · 범위 줄 없음'
           % (len(r0['cards']), ' '.join(r0['expChips'])))
    else:
        bad('이번 달 타임라인 이상: %s / %s / %s' % (r0['result'], r0['cards'], r0['expDates']))
    page.evaluate("() => { const el = document.getElementById('month-mood-mini'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 80); }")
    page.wait_for_timeout(250)
    page.screenshot(path=os.path.join(OUT, 'cmp-390.png'))
    sy0 = page.evaluate('() => window.scrollY')

    # (2) ‹ 지난달: 하루 기록이 그 달만 + 머리 범위 줄 + 결과 줄 달 이름
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(420)
    r1 = page.evaluate(PROBE_JS)
    c1 = r1['cmp']
    sc1 = r1['scope']
    pm_lbl = sd['pm'][:4] + '년 ' + str(int(sd['pm'][5:7])) + '월'
    if (r1['shown'] == sd['pm'] and r1['uiMonth'] == sd['pm'] and r1['month'] == pm_lbl and r1['title'] == '월별 기분 요약'
            and c1['block'] and c1['isThisMonth'] is False and c1['prevLabel'] == str(int(sd['pm2'][5:7])) + '월'):
        ok('‹ 지난달: %s · 제목 「월별 기분 요약」 · 비교 기준은 그 전달(%s)' % (pm_lbl, c1['prevLabel']))
    else:
        bad('이전 달 이동 이상: %s / ui %s' % (r1['month'], r1['uiMonth']))
    exp_days1 = None
    if c1['prevHasData']:
        exp_days1 = c1['expDays']
        cmp_ok = c1['daysText'] == c1['expDays'] and c1['topText'] == c1['expTop'] and c1['diffAttr'] == str(c1['daysDiff'])
    else:
        cmp_ok = c1['none'] is True and c1['noneText'] == c1['expNone'] and not c1['daysText'] and not c1['topText']
    if cmp_ok:
        ok('지난달 비교 한 줄: %s' % (('「%s」·「%s」' % (c1['daysText'], c1['topText'])) if c1['prevHasData'] else ('「%s」' % c1['noneText'])))
    else:
        bad('지난달 비교 이상: %s' % c1)
    if (sc1 and sc1['text'].find(pm_lbl) >= 0 and sc1['month'] == pm_lbl and sc1['count'] == sc1['expCount']
            and sc1['btn'] and sc1['btn']['t'] == '최근 45일 보기' and sc1['btn']['act'] == 'records-recent'
            and sc1['btn']['h'] >= 44 and sc1['btn']['w'] >= 44):
        ok('하루 기록 머리 범위 줄: 「%s」 · %s · 「최근 45일 보기」 %dpx' % (sc1['text'], sc1['count'], sc1['btn']['h']))
    else:
        bad('범위 줄 이상: %s' % sc1)
    if (r1['result'] == '결과 %d개 %s' % (len(r1['expDates']), pm_lbl)
            and r1['cards'] == r1['expDates'] and len(r1['expDates']) >= 5
            and any(k.startswith(sd['pm']) for k in r1['cards'])
            and not any(k.startswith(sd['cur']) for k in r1['cards'])):
        ok('지난달 타임라인: 결과 %d개 · %s · 그 달 기록만(이번 달 카드 0) — %s'
           % (len(r1['cards']), pm_lbl, ', '.join(k[5:] for k in r1['cards'])))
    else:
        bad('지난달 타임라인 이상: %s / %s / %s' % (r1['result'], r1['cards'], r1['expDates']))
    # 45일 밖 그 달 옛 기록 포함 · 기분 칩은 그 달 기준
    if r1['expDates'] and r1['expDates'][0].startswith(sd['pm']) and r1['expDates'][-1] < page.evaluate("() => ND.Logic.addDays(ND.Logic.todayKey(), -44)"):
        ok('지난달 타임라인은 최근 45일 창 밖의 그 달 옛 기록(%s)까지 포함 — 최근 45일 타임라인(%d개)보다 넓게' % (r1['expDates'][-1], len(r0['cards'])))
    else:
        bad('지난달 옛 기록 포함 확인 실패: %s' % r1['expDates'])
    if [x['v'] for x in r1['chips']] == r1['expChips'] and r1['expChips'] != r0['expChips']:
        ok('기분 필터 칩이 보고 있는 달 기준으로 바뀜: %s (이번 달 45일 기준 %s와 다름)' % (' '.join(r1['expChips']), ' '.join(r0['expChips'])))
    else:
        bad('지난달 기분 칩 이상: %s / exp %s' % ([x['v'] for x in r1['chips']], r1['expChips']))
    if r1['activeAct'] == 'mood-month-prev' and abs(page.evaluate('() => window.scrollY') - sy0) <= 4:
        ok('달을 옮긴 뒤 초점은 ‹ 버튼에 유지 · 스크롤 위치 유지 (%d)' % sy0)
    else:
        bad('달 이동 뒤 초점/스크롤 이상: %s / %s vs %s' % (r1['activeAct'], page.evaluate('() => window.scrollY'), sy0))
    page.evaluate("() => { const el = document.getElementById('daily-records'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 80); }")
    page.wait_for_timeout(250)
    page.screenshot(path=os.path.join(OUT, 'month-timeline-390.png'))

    # (3) 종류 필터 · 기분 필터 AND 조합 + 조합 빈 상태
    page.click('#records-kind-filter [data-filter="diary"]')
    page.wait_for_timeout(380)
    rd = page.evaluate(PROBE_JS)
    exp_diary = [k for k in rd['expDates'] if page.evaluate("(k) => { const r = ND.App.getState().logs[k]; return !!(r && r.note); }", k)]
    if rd['result'] == '결과 %d개 %s · 일기' % (len(exp_diary), pm_lbl) and rd['cards'] == exp_diary and len(exp_diary) >= 2:
        ok('달 범위 + 일기 필터: 결과 %d개 · %s · 일기 · 카드 %s' % (len(rd['cards']), pm_lbl, ', '.join(k[5:] for k in rd['cards'])))
    else:
        bad('달 범위 + 일기 이상: %s / %s / exp %s' % (rd['result'], rd['cards'], exp_diary))
    page.click('#records-kind-filter [data-filter="tasks"]')
    page.wait_for_timeout(380)
    rt = page.evaluate(PROBE_JS)
    if rt['result'] == '결과 1개 %s · 할 일' % pm_lbl and rt['cards'] == [sd['pm'] + '-15']:
        ok('달 범위 + 할 일 필터: 결과 1개 · %s · 할 일 · 카드 %s-15' % (pm_lbl, sd['pm']))
    else:
        bad('달 범위 + 할 일 이상: %s / %s' % (rt['result'], rt['cards']))
    # 기분 필터 2(나쁨) + 일기 → 03만 / + 할 일 → 0 조합 빈 상태
    page.click('#records-kind-filter [data-filter="diary"]')
    page.wait_for_timeout(320)
    page.click('#mood-filter-row [data-mood="2"]')
    page.wait_for_timeout(380)
    rc1 = page.evaluate(PROBE_JS)
    if (rc1['result'] == '결과 1개 %s · 일기 · 🙁 나쁨' % pm_lbl and rc1['cards'] == [sd['pm'] + '-03']
            and rc1['uiMood'] == 2 and [x['v'] for x in rc1['chips'] if x['on']] == ['2']):
        ok('달 범위 + 기분 🙁 나쁨 + 일기: 결과 1개 · %s · 일기 · 🙁 나쁨 · 카드 %s-03' % (pm_lbl, sd['pm']))
    else:
        bad('달 범위 + 기분+일기 이상: %s / %s' % (rc1['result'], rc1['cards']))
    page.click('#records-kind-filter [data-filter="tasks"]')
    page.wait_for_timeout(380)
    re_ = page.evaluate(PROBE_JS)
    em = re_['empty']
    if (re_['result'] == '결과 0개 %s · 할 일 · 🙁 나쁨' % pm_lbl and not re_['cards'] and em
            and em['title'] == '조건에 맞는 기록이 없어요'
            and ('%s에 기분 「나쁨」과 할 일 필터를 함께 적용했어요.' % pm_lbl) in (em['desc'] or '')
            and '필터를 지워 보세요.' in (em['desc'] or '')
            and em['btnT'] == '필터 지우기' and em['btnAct'] == 'records-filter-reset' and em['btnH'] >= 44):
        ok('달 범위 조합 빈 상태: 「%s」 · 「%s」 · 「필터 지우기」 %dpx' % (em['title'], em['desc'][:28] + '…', em['btnH']))
    else:
        bad('달 범위 조합 빈 상태 이상: %s / %s' % (re_['result'], em))
    page.click('#record-empty [data-act="records-filter-reset"]')
    page.wait_for_timeout(380)
    rr = page.evaluate(PROBE_JS)
    if rr['result'] == '결과 %d개 %s' % (len(rr['expDates']), pm_lbl) and rr['cards'] == rr['expDates'] and rr['uiMood'] == 'all' and rr['uiKind'] == 'all':
        ok('「필터 지우기」: 종류·기분 필터 해제 → 지난달 기록 %d개 복귀' % len(rr['cards']))
    else:
        bad('필터 지우기 이상: %s / %s' % (rr['result'], rr['cards']))

    # (4) 두 달 전: 종류 필터만으로 빈 상태(할 일 기록 없음) · 그 전달과 비교
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(420)
    r2 = page.evaluate(PROBE_JS)
    pm2_lbl = sd['pm2'][:4] + '년 ' + str(int(sd['pm2'][5:7])) + '월'
    c2 = r2['cmp']
    if (r2['shown'] == sd['pm2'] and r2['result'] == '결과 2개 %s' % pm2_lbl and len(r2['cards']) == 2
            and c2['topSame'] is True and c2['daysText'] == c2['expDays'] and c2['topText'] == c2['expTop']
            and c2['daysDiff'] == 1):
        ok('두 달 전: 결과 2개 · %s · 전달(세 달 전 1일)과 비교 「%s」·「%s」' % (pm2_lbl, c2['daysText'], c2['topText']))
    else:
        bad('두 달 전 이상: %s / %s / %s' % (r2['result'], r2['cards'], c2))
    page.click('#records-kind-filter [data-filter="tasks"]')
    page.wait_for_timeout(380)
    re2 = page.evaluate(PROBE_JS)
    em2 = re2['empty']
    if (re2['result'] == '결과 0개 %s · 할 일' % pm2_lbl and em2
            and em2['title'] == '%s에는 할 일 기록이 없어요' % pm2_lbl
            and em2['desc'] == '다른 종류를 골라 보거나 필터를 지워 보세요.'
            and em2['btnT'] == '필터 지우기' and em2['btnAct'] == 'records-filter-reset' and em2['btnH'] >= 44):
        ok('달 범위 종류 빈 상태: 「%s」 · 안내 · 「필터 지우기」 %dpx' % (em2['title'], em2['btnH']))
    else:
        bad('달 범위 종류 빈 상태 이상: %s / %s' % (re2['result'], em2))
    page.click('#record-empty [data-act="records-filter-reset"]')
    page.wait_for_timeout(340)

    # (5) 이번 달에서 기분 😄 최고 선택 → 지난달(있음) → 두 달 전(없음): 칩 유지 + 원인 안내
    page.click('#month-mood-mini [data-act="mood-month-current"]')
    page.wait_for_timeout(420)
    rc = page.evaluate(PROBE_JS)
    if rc['isCur'] and rc['uiMonth'] is None and rc['scope'] is None and rc['result'] == '결과 %d개 최근 45일' % len(rc['expDates']):
        ok('「이번 달 보기」: 이번 달 복귀 · 범위 줄 사라짐 · 최근 45일 타임라인 %d개' % len(rc['cards']))
    else:
        bad('이번 달 복귀 이상: %s / %s' % (rc['result'], rc['uiMonth']))
    page.click('#mood-filter-row [data-mood="5"]')
    page.wait_for_timeout(360)
    r5 = page.evaluate(PROBE_JS)
    exp5 = [k for k in r5['expDates'] if page.evaluate("(k) => { const r = ND.App.getState().logs[k]; return !!(r && Number(r.mood) === 5); }", k)]
    if r5['result'] == '결과 %d개 최근 45일 · 😄 최고' % len(exp5) and r5['cards'] == exp5 and r5['uiMood'] == 5:
        ok('이번 달 😄 최고 필터: 결과 %d개 · 최근 45일 · 😄 최고 · 카드 %s' % (len(r5['cards']), ', '.join(k[5:] for k in r5['cards'])))
    else:
        bad('이번 달 최고 필터 이상: %s / %s / exp %s' % (r5['result'], r5['cards'], exp5))
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(420)
    r6 = page.evaluate(PROBE_JS)
    exp6 = [k for k in r6['expDates'] if page.evaluate("(k) => { const r = ND.App.getState().logs[k]; return !!(r && Number(r.mood) === 5); }", k)]
    if (r6['shown'] == sd['pm'] and r6['uiMood'] == 5 and r6['result'] == '결과 %d개 %s · 😄 최고' % (len(exp6), pm_lbl)
            and r6['cards'] == exp6 and [x['v'] for x in r6['chips']] == r6['expChips']):
        ok('지난달에서도 기분 필터 유지: 결과 %d개 · %s · 😄 최고 · 카드 %s · 칩에 선택 기분 포함' % (len(exp6), pm_lbl, ', '.join(k[5:] for k in exp6)))
    else:
        bad('지난달 기분 필터 유지 이상: %s / %s / %s' % (r6['result'], r6['cards'], r6['expChips']))
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(420)
    r7 = page.evaluate(PROBE_JS)
    em7 = r7['empty']
    if (r7['shown'] == sd['pm2'] and r7['uiMood'] == 5 and r7['result'] == '결과 0개 %s · 😄 최고' % pm2_lbl
            and not r7['cards'] and em7 and em7['title'] == '%s에는 「매우 좋음」 기분 기록이 없어요' % pm2_lbl
            and em7['desc'] == '다른 기분을 골라 보거나 기분 필터를 지워 보세요.'
            and em7['btnT'] == '기분 필터 지우기' and em7['btnAct'] == 'mood-filter-reset' and em7['btnH'] >= 44
            and [x['v'] for x in r7['chips']] == ['all', '5', '3'] and [x['v'] for x in r7['chips'] if x['on']] == ['5']):
        ok('기분 기록 없는 달(같은 기분이 없는 달): 칩에 선택 유지(전체·5·3) · 「%s에는 「매우 좋음」 기분 기록이 없어요」 · 「기분 필터 지우기」 %dpx' % (pm2_lbl, em7['btnH']))
    else:
        bad('기분 필터 원인 안내 이상: %s / %s / %s' % (r7['result'], r7['cards'], em7))
    page.evaluate("() => { const el = document.getElementById('daily-records'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 80); }")
    page.wait_for_timeout(250)
    page.screenshot(path=os.path.join(OUT, 'mood-missing-390.png'))
    page.click('#record-empty [data-act="mood-filter-reset"]')
    page.wait_for_timeout(380)
    r8 = page.evaluate(PROBE_JS)
    if r8['uiMood'] == 'all' and r8['result'] == '결과 2개 %s' % pm2_lbl and len(r8['cards']) == 2 and not r8['empty']:
        ok('「기분 필터 지우기」: 두 달 전 기록 2개 복귀 · 칩 전체 활성')
    else:
        bad('기분 필터 지우기 이상: %s / %s' % (r8['result'], r8['cards']))

    # (6) 검색: 보던 달 유지 · 검색을 지우면 보던 달 타임라인 복귀 (검색은 기존처럼 전체 기간)
    page.fill('#record-search-input', '산책')
    page.wait_for_timeout(450)
    s1 = page.evaluate(SEARCH_JS)
    if (s1['searching'] and s1['restDisplay'] == 'none' and s1['items'] > 0 and s1['uiMonth'] == sd['pm2']
            and s1['month'] == pm2_lbl and s1['summary']):
        ok('검색 중: 기존처럼 전체 기간 검색(%s) · 보던 달(%s) 유지' % (s1['summary'], pm2_lbl))
    else:
        bad('검색 중 상태 이상: %s' % s1)
    page.fill('#record-search-input', '')
    page.wait_for_timeout(450)
    s2 = page.evaluate(SEARCH_JS)
    r9 = page.evaluate(PROBE_JS)
    if (not s2['searching'] and s2['restDisplay'] != 'none' and s2['uiMonth'] == sd['pm2']
            and r9['shown'] == sd['pm2'] and r9['result'] == '결과 2개 %s' % pm2_lbl and r9['cards'] == r9['expDates']):
        ok('검색을 지우면 보던 달(%s) 타임라인 2개로 복귀' % pm2_lbl)
    else:
        bad('검색 지우기 후 복귀 이상: %s / %s' % (s2, r9['result']))

    # (7) 기록 없는 달: 빈 안내 + 「최근 45일 보기」 44px
    page.evaluate(SEED_EMPTY_MONTH, {})
    page.wait_for_timeout(480)
    r10 = page.evaluate(PROBE_JS)
    em10 = r10['emptyMonth']
    if (r10['shown'] == sd['pm2'] and r10['result'] == '결과 0개 %s' % pm2_lbl
            and r10['scope'] and r10['scope']['count'] == '0개' and r10['scope']['text'].find(pm2_lbl) >= 0
            and em10 and em10['title'] == '%s에는 기록이 없어요' % pm2_lbl
            and '이 달에는 기분·일기·할 일 기록이 없어요.' in em10['desc'] and '최근 45일로 돌아와 보세요.' in em10['desc']
            and em10['btnT'] == '최근 45일 보기' and em10['btnAct'] == 'records-recent' and em10['btnH'] >= 44
            and not r10['empty'] and not r10['cards']):
        ok('기록 없는 달: 「%s에는 기록이 없어요」 · 안내 · 「최근 45일 보기」 %dpx · 범위 줄 기록 0개 · 기분 칩 없음' % (pm2_lbl, em10['btnH']))
    else:
        bad('기록 없는 달 빈 상태 이상: %s / %s / %s' % (r10['result'], r10['scope'], em10))
    page.evaluate("() => { const el = document.getElementById('daily-records'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 80); }")
    page.wait_for_timeout(250)
    page.screenshot(path=os.path.join(OUT, 'scope-empty-390.png'))
    page.click('#records-empty .btn')
    page.wait_for_timeout(420)
    r11 = page.evaluate(PROBE_JS)
    if (r11['isCur'] and r11['uiMonth'] is None and r11['scope'] is None
            and r11['result'] == '결과 %d개 최근 45일' % len(r11['expDates']) and r11['cards'] == r11['expDates']
            and r11['activeAct'] == 'mood-month-prev'):
        ok('빈 달 「최근 45일 보기」: 이번 달·최근 45일 타임라인 %d개 복귀 · 초점은 월 이동 ‹ 버튼' % len(r11['cards']))
    else:
        bad('빈 달 복귀 이상: %s / ui %s / act %s' % (r11['result'], r11['uiMonth'], r11['activeAct']))

    # 범위 줄의 「최근 45일 보기」: 보던 달 → 최근 45일 복귀
    page.evaluate("() => { ND.App.ui.moodMonth = window.__seed.pm; document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
    page.wait_for_timeout(450)
    r12 = page.evaluate(PROBE_JS)
    page.click('#record-scope [data-act="records-recent"]')
    page.wait_for_timeout(420)
    r13 = page.evaluate(PROBE_JS)
    if (r12['shown'] == sd['pm'] and r13['uiMonth'] is None and r13['scope'] is None
            and r13['result'] == '결과 %d개 최근 45일' % len(r13['expDates']) and r13['activeAct'] == 'mood-month-prev'):
        ok('범위 줄 「최근 45일 보기」: 보던 달 → 이번 달·최근 45일 타임라인 복귀 · 초점은 월 이동 ‹ 버튼')
    else:
        bad('범위 줄 최근 45일 복귀 이상: %s / ui %s / act %s' % (r13['result'], r13['uiMonth'], r13['activeAct']))

    if not r0['stateHasUi'] and r0['stateKeys'] == ['achievements', 'app', 'createdAt', 'focusLog', 'goals', 'habitLog', 'habits', 'inventory', 'ledger', 'logs',
                                                    'meta', 'occurrences', 'onboarded', 'outfitPresets', 'profile', 'progress', 'roomPresets', 'routinePacks',
                                                    'schemaVersion', 'settings', 'tasks', 'updatedAt']:
        ok('보고 있는 달·필터는 UI 상태로만 동작 — state 저장 문자열에 moodMonth·moodFilter 없음')
    else:
        bad('UI 값이 state 저장에 들어감')

    # (8) 기분 기록이 하나도 없을 때: 기존 이번 달 빈 카드 + 비교 없음
    page.evaluate(SEED_NO_MOOD, {})
    page.wait_for_timeout(480)
    rn = page.evaluate(PROBE_JS)
    if (rn['isCur'] and rn['mdTotal'] == 0 and rn['title'] == '이번 달 기분 요약' and not rn['cmp']['block']
            and rn['scope'] is None and rn['result'] == '결과 %d개 최근 45일' % len(rn['expDates'])
            and rn['emptyMonth'] is None and rn['empty'] is None
            and not [x for x in rn['chips'] if x['v'] != 'all']):
        ok('기분 기록이 하나도 없을 때: 이번 달 빈 카드 그대로 · 비교 줄 없음 · 최근 45일 타임라인(할 일만 %d개) · 기분 칩 없음' % len(rn['cards']))
    else:
        bad('기분 기록 0 상태 이상: %s / %s' % (rn['title'], rn['cmp']))

    if not errs and not [u for u in failed if 'favicon' not in u]:
        ok('기록 탭 전달 대비 비교·과거 달 타임라인 흐름 콘솔·페이지·요청 오류 0')
    else:
        bad('기록 탭 흐름 오류: %s %s' % (errs[:2], failed[:2]))
    page.close()


# ── 4. 다크 모드 대비 ────────────────────────────────────────────────────────
def dark_contrast_checks(ctx):
    print('· 4. 화면 — 다크 모드 대비 (이번 달 비교 · 지난달 범위 줄·비교 · 빈 달 · 기분 필터 빈 상태 · 보통/크게)')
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

    audit('기록(이번 달 · 전달 대비 두 줄)')
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    audit('기록(지난달 · 범위 줄 · 지난달 비교)')
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    audit('기록(두 달 전 · 범위 줄)')
    page.evaluate("() => { ND.App.ui.moodFilter = 5; document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
    audit('기록(기분 기록 없는 달 · 원인 빈 상태 · 칩 유지)')
    page.evaluate("() => { ND.App.ui.moodFilter = 'all'; ND.App.setState(ND.App.getState()); }")
    page.wait_for_timeout(250)
    page.evaluate(SEED_EMPTY_MONTH, {})
    page.wait_for_timeout(420)
    audit('기록(기록 없는 달 · 빈 달 안내)')

    page.evaluate("() => { ND.App.ui.moodMonth = null; ND.App.setState(ND.App.getState()); }")
    page.wait_for_timeout(300)
    page.evaluate("() => { ND.Storage.setFontPref('large'); ND.App.setState(ND.App.getState()); }")
    page.wait_for_timeout(320)
    page.evaluate("() => document.querySelector('.nav-item[data-tab=\"records\"]').click()")
    audit('기록(다크 · 글자 크게 · 이번 달 비교)')
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    audit('기록(다크 · 글자 크게 · 지난달 범위 줄·비교)')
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

        # 기록 탭 — 이번 달 비교 · 지난달 범위 줄 · 두 달 전 · 기분 없는 달
        click('.nav-item[data-tab="records"]')
        probe('기록 · 이번 달(전달 대비 비교)')
        if w == 390:
            page.screenshot(path=os.path.join(OUT, 'cmp-390-large.png'))
        click('#month-mood-mini [data-act="mood-month-prev"]')
        probe('기록 · 지난달(범위 줄·비교·타임라인)')
        pmv = page.evaluate(PROBE_JS)
        if not (pmv['scope'] and pmv['cards'] == pmv['expDates'] and pmv['result'].find(pmv['label']) >= 0):
            fails.append('기록 · 지난달 상태: %s / %d' % (pmv['result'], len(pmv['cards'])))
        if w == 320:
            page.evaluate("() => { const el = document.getElementById('daily-records'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 80); }")
            page.wait_for_timeout(200)
            page.screenshot(path=os.path.join(OUT, 'month-timeline-320.png'))
        click('#month-mood-mini [data-act="mood-month-prev"]')
        probe('기록 · 두 달 전')
        page.evaluate("() => { ND.App.ui.moodFilter = 5; document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        page.wait_for_timeout(420)
        probe('기록 · 기분 기록 없는 달(원인 빈 상태)')
        if w == 320:
            page.evaluate("() => { const el = document.getElementById('daily-records'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 80); }")
            page.wait_for_timeout(200)
            page.screenshot(path=os.path.join(OUT, 'mood-missing-320.png'))
        page.evaluate("() => { ND.App.ui.moodFilter = 'all'; ND.App.ui.moodMonth = null; ND.App.setState(ND.App.getState()); }")
        page.wait_for_timeout(380)

        # 기록 없는 달
        page.evaluate(SEED_EMPTY_MONTH, {})
        page.wait_for_timeout(460)
        probe('기록 · 기록 없는 달(빈 달 안내)')
        emv = page.evaluate(PROBE_JS)
        if not (emv['emptyMonth'] and emv['emptyMonth']['btnH'] >= 44 and emv['scope'] and emv['scope']['btn']['h'] >= 44):
            fails.append('기록 · 빈 달 상태: %s / %s' % (emv['emptyMonth'], emv['scope']))
        if w == 320:
            page.evaluate("() => { const el = document.getElementById('daily-records'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 80); }")
            page.wait_for_timeout(200)
            page.screenshot(path=os.path.join(OUT, 'scope-empty-320.png'))

        if not fails:
            ok('%d×%d 글자 크게: 탭 5개 + 기록 이번 달 비교·지난달 범위 줄·기분 기록 없는 달·빈 달 — 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0' % (w, h))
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
    r0 = page.evaluate(PROBE_JS)
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(420)
    r1 = page.evaluate(PROBE_JS)
    page.click('#record-scope [data-act="records-recent"]')
    page.wait_for_timeout(420)
    r2 = page.evaluate(PROBE_JS)
    if (ver == '1.30.0' and r0['isCur'] and r0['cmp']['block']
            and r0['cmp']['daysText'] == r0['cmp']['expDays'] and r0['cmp']['topText'] == r0['cmp']['expTop']
            and r1['scope'] and r1['cards'] == r1['expDates'] and r1['result'] == '결과 %d개 %s' % (len(r1['expDates']), r1['label'])
            and r2['isCur'] and r2['scope'] is None and r2['result'] == '결과 %d개 최근 45일' % len(r2['expDates'])
            and not errs and not [u for u in failed if 'favicon' not in u]):
        ok('dist 단일 파일: 버전 1.30.0 · 이번 달 비교 「%s」 · 지난달 범위 타임라인 %d개 · 「최근 45일 보기」 복귀 · 오류 0 (assets 없이)'
           % (r0['cmp']['daysText'], len(r1['cards'])))
    else:
        bad('dist 단일 파일 이상: ver %s / r0 %s / r1 %s %s %d / r2 %s %s / err %s %s'
            % (ver, r0['cmp']['daysText'], r1['result'], r1['scope'], len(r1['cards']), r2['result'], r2['uiMonth'], errs[:2], failed[:2]))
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

        ctx_rec = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                                timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        records_ui_checks(ctx_rec)
        ctx_rec.close()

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
    print('1.30.0 과거 달 타임라인·전달 대비 비교 검증 통과 (%d개)' % len(checks))
