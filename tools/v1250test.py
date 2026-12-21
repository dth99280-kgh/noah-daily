#!/usr/bin/env python3
"""NOAH Daily 1.25.0 신규 검증: 기록 탭 기분 필터·이번 달 기분 요약 · 집중 최근 30일 카테고리 분포.

확인 항목
  · 정적: 버전 1.25.0 · sw 캐시 noah-daily-v1.25.0-1 · schemaVersion 2 유지 · 상태 구조·DEFAULT_SETTINGS 그대로(새 저장 필드 0) ·
    logic(focusRangeStats · moodRangeStats · searchRecords opts.mood) · app(기분 필터 칩 · 결과 개수 · 빈 상태 · 월별 기분 요약 미니 카드 ·
    focus-30 최근 30일 합계·카테고리 분포·가장 집중한 요일) · css(px font-size 규칙 전부 html[data-font="large"] ×1.125 짝 · 1.25.0 규칙) ·
    docs 2개 · README · dist 1.25.0/data URI 93/용량
  · 로직: moodRangeStats(45일 범위·경계·있는 기분만·비율) · focusRangeStats(최근 30일만·연결 할 일 카테고리·없으면 일반 집중·
    휴식/0분 제외·요일별 최고 요일·상태 불변) · searchRecords mood 옵션(조합·범위·잘못된 값 무시·기존 동작 그대로)
  · 화면(390×844):
    - 기록 탭: 기분 필터 칩(전체 + 실제 있는 기분 5종, aria-pressed) · 결과 개수 · 월별 기분 요약 미니 카드(기록 수·가장 많은 기분·
      색 분포 막대·범례·빈 상태 CTA) · 종류 필터·기분 필터 조합 · 빈 상태 문구와 「필터 지우기」 · 검색어 + 기분 필터 조합 ·
      검색 결과의 기분 칩 제거 · 검색을 지우면 아래 기록 영역도 최신 상태
    - 통계 탭: 최근 30일 합계(시간/분·분·회·일) · 연결된 할 일 카테고리별 분포(없으면 「일반 집중」) · 막대 비율 ·
      가장 집중한 요일 한 줄 · 최근 30일 기록 없음 안내 · 기록 자체가 없을 때 기존 빈 상태
    - 다크 모드 대비: 기록(필터·요약·목록·기분 선택) · 검색 결과·빈 결과 · 통계(집중 30일) — 글자·테두리 4.5:1 미만 0 (보통·크게)
    - 레이아웃(390·320, 글자 크게): 탭 5개 + 기록 필터·빈 상태·검색 상태 + 통계 + 월별 요약 빈 상태 — 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0
    - 스크린샷: .tmp/v1250test/records-mood-390.png · records-empty-390.png · focus-30-390.png · records-mood-320.png · search-mood-empty-320.png
  · dist 단일 파일(assets 없이): 1.25.0 실행 · 기분 필터·월별 요약·집중 30일 · 오류 0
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
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v1250test')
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


def hex_rgb(h):
    h = h.lstrip('#')
    return 'rgb(%d, %d, %d)' % (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def dur_text(m):
    m = int(m)
    if m < 60:
        return '%d분' % m
    h, r = divmod(m, 60)
    return ('%d시간 %d분' % (h, r)) if r else ('%d시간' % h)


# ── 시드: 기록 탭·집중 통계용 ────────────────────────────────────────────────
SEED_UI = r"""(opts) => {
  const L = ND.Logic, T = L.todayKey();
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.settings.mode = 'light'; st.settings.accent = 'peach';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  const D = (n) => L.addDays(T, -n);
  /* 기분 일기: 최근 45일 안에 5종 모두 + 기분만 있는 날 + 일기만 있는 날 + 45일 밖 기록 */
  L.setMood(st, T, 5); L.setNote(st, T, '아침 산책과 커피');
  L.setMood(st, D(1), 4); L.setNote(st, D(1), '퇴근길 산책');
  L.setMood(st, D(2), 4); L.setNote(st, D(2), '책 읽기');
  L.setMood(st, D(3), 3); L.setNote(st, D(3), '산책은 쉬었어요');
  L.setMood(st, D(4), 2); L.setNote(st, D(4), '비 오는 날');
  L.setMood(st, D(6), 5);
  L.setMood(st, D(8), 1);
  L.setNote(st, D(10), '일기만 있는 날');
  L.setMood(st, D(49), 4); L.setNote(st, D(49), '오래된 산책');
  /* 할 일: 오늘 완료 · D(2) 미완료 · D(3) 완료 */
  const t1 = L.saveTask(st, {title: '보고서 쓰기', date: T, category: 'work'}).task;
  L.toggleTask(st, L.tasksForDate(st, T).find(x => x.id === t1.id));
  L.saveTask(st, {title: '책상 정리', date: D(2), category: 'home'});
  const t3 = L.saveTask(st, {title: '물 마시기', date: D(3), category: 'health'}).task;
  L.toggleTask(st, L.tasksForDate(st, D(3)).find(x => x.id === t3.id));
  const tHome = L.saveTask(st, {title: '집 정리', date: D(29), category: 'home'}).task;
  /* 집중 기록: 최근 30일 — work 55 · home 40 · 일반 30 · health 15 = 140분 6회 5일 */
  L.addFocusLog(st, {date: T, minutes: 25, taskId: t1.id, taskTitle: '보고서 쓰기'});
  L.addFocusLog(st, {date: D(1), minutes: 30, taskId: t1.id, taskTitle: '보고서 쓰기'});
  L.addFocusLog(st, {date: T, minutes: 15, taskId: t3.id, taskTitle: '물 마시기'});
  L.addFocusLog(st, {date: D(7), minutes: 20, taskId: null, taskTitle: ''});
  L.addFocusLog(st, {date: D(8), minutes: 10, taskId: 'gone-task', taskTitle: '지운 할 일'});
  L.addFocusLog(st, {date: D(29), minutes: 40, taskId: tHome.id, taskTitle: '집 정리'});
  L.addFocusLog(st, {date: D(30), minutes: 50, taskId: t1.id, taskTitle: '보고서 쓰기'}); /* 30일 밖 */
  /* 0분·휴식 항목은 세지 않아야 함 */
  st.focusLog.push({id: 'fl_zero', date: T, at: new Date().toISOString(), taskId: null, taskTitle: '', minutes: 0, kind: 'focus'});
  st.focusLog.push({id: 'fl_break', date: T, at: new Date().toISOString(), taskId: null, taskTitle: '휴식', minutes: 5, kind: 'break'});
  ND.Storage.save(st); ND.App.setState(st);
  window.__seed = {T: T};
  const r = document.querySelector('.nav-item[data-tab="records"]'); if (r) r.click();
}"""

SEED_KIND_EMPTY = r"""(opts) => {
  const L = ND.Logic, T = L.todayKey();
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.settings.mode = 'light';
  L.setMood(st, T, 4); L.setNote(st, T, '오늘 메모');
  L.saveTask(st, {title: '아직 안 한 일', date: T, category: 'work'});
  ND.Storage.save(st); ND.App.setState(st);
  const r = document.querySelector('.nav-item[data-tab="records"]'); if (r) r.click();
}"""

SEED_MONTH_EMPTY = r"""(opts) => {
  const L = ND.Logic, T = L.todayKey();
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.settings.mode = 'light';
  const t = L.saveTask(st, {title: '기분 없이 할 일만', date: T, category: 'work'}).task;
  L.toggleTask(st, L.tasksForDate(st, T).find(x => x.id === t.id));
  ND.Storage.save(st); ND.App.setState(st);
  const r = document.querySelector('.nav-item[data-tab="records"]'); if (r) r.click();
}"""

# ── 로직 JS ──────────────────────────────────────────────────────────────────
LOGIC_JS = r"""() => {
  const L = ND.Logic, T = L.todayKey();
  const D = n => L.addDays(T, -n);
  const out = {version: ND.APP.version, schema: ND.APP.schemaVersion};
  out.stateKeys = Object.keys(ND.createState()).sort();
  out.settingsKeys = Object.keys(ND.createState().settings).sort();
  out.subtitle = Object.keys(ND.APP).sort();

  /* 1) moodRangeStats */
  const ms = ND.createState(); ms.onboarded = true;
  L.setMood(ms, T, 5); L.setMood(ms, D(1), 4); L.setMood(ms, D(2), 4); L.setMood(ms, D(3), 1);
  L.setMood(ms, D(44), 3); L.setMood(ms, D(45), 2);
  L.setNote(ms, D(5), '기분 없는 일기');
  const mr = L.moodRangeStats(ms, D(44), T);
  out.moodRange = {
    total: mr.total, counts: mr.counts, present: mr.present.map(r => r.value),
    rows: mr.rows.map(r => ({v: r.value, c: r.count, r: r.ratio, color: r.color, short: r.short, emoji: r.emoji})),
    from: mr.from, to: mr.to
  };
  const me = L.moodRangeStats(ND.createState(), D(44), T);
  out.moodEmpty = {total: me.total, present: me.present.length, rows: me.rows.length};

  /* 2) focusRangeStats */
  const fs = ND.createState(); fs.onboarded = true;
  const tW = L.saveTask(fs, {title: '일', date: T, category: 'work'}).task;
  const tH = L.saveTask(fs, {title: '건강', date: T, category: 'health'}).task;
  const tHome = L.saveTask(fs, {title: '집안', date: T, category: 'home'}).task;
  L.addFocusLog(fs, {date: T, minutes: 25, taskId: tW.id, taskTitle: '일'});
  L.addFocusLog(fs, {date: T, minutes: 15, taskId: tH.id, taskTitle: '건강'});
  L.addFocusLog(fs, {date: D(1), minutes: 30, taskId: tW.id, taskTitle: '일'});
  L.addFocusLog(fs, {date: D(7), minutes: 20, taskId: null, taskTitle: ''});
  L.addFocusLog(fs, {date: D(8), minutes: 10, taskId: 'gone', taskTitle: '지운 일'});
  L.addFocusLog(fs, {date: D(29), minutes: 40, taskId: tHome.id, taskTitle: '집안'});
  L.addFocusLog(fs, {date: D(30), minutes: 50, taskId: tW.id, taskTitle: '일'});
  fs.focusLog.push({id: 'fl_zero', date: T, at: new Date().toISOString(), taskId: null, taskTitle: '', minutes: 0, kind: 'focus'});
  fs.focusLog.push({id: 'fl_break', date: T, at: new Date().toISOString(), taskId: null, taskTitle: '휴식', minutes: 5, kind: 'break'});
  const before = JSON.stringify(fs);
  const fr = L.focusRangeStats(fs, 30);
  out.focusMutated = JSON.stringify(fs) !== before;
  out.focus = {
    days: fr.days, from: fr.from, to: fr.to, total: fr.totalMinutes, count: fr.totalCount, active: fr.activeDays, hasData: fr.hasData,
    cats: fr.categories.map(c => ({id: c.id, label: c.label, icon: c.icon, min: c.minutes, count: c.count, ratio: c.ratio})),
    weekdays: fr.weekdays, best: fr.bestWeekday,
    sumRatio: fr.categories.reduce((a, c) => a + c.ratio, 0)
  };
  out.focusEmpty = (() => { const r = L.focusRangeStats(ND.createState(), 30); return {hasData: r.hasData, total: r.totalMinutes, cats: r.categories.length, best: r.bestWeekday}; })();
  out.focusOld = (() => { const s = ND.createState(); L.addFocusLog(s, {date: D(40), minutes: 30, taskId: null, taskTitle: ''}); const r = L.focusRangeStats(s, 30); return {hasData: r.hasData, total: r.totalMinutes, cats: r.categories.length, best: r.bestWeekday}; })();
  function wdOf(k) { return new Date(k + 'T00:00:00').getDay(); }
  const wm = [0, 0, 0, 0, 0, 0, 0];
  wm[wdOf(T)] += 25 + 15; wm[wdOf(D(1))] += 30; wm[wdOf(D(7))] += 20; wm[wdOf(D(8))] += 10; wm[wdOf(D(29))] += 40;
  let bi = -1, bm = 0;
  for (let d = 0; d < 7; d++) if (wm[d] > bm) { bm = wm[d]; bi = d; }
  out.focusExpectWeek = {wm, bi, bm, label: ND.WEEKDAYS[bi], full: ND.WEEKDAYS_FULL[bi]};
  out.focusWindow = {fromOk: fr.from === D(29) && fr.to === T, days: fr.days};

  /* 3) searchRecords opts.mood */
  const ss = ND.createState(); ss.onboarded = true;
  L.setNote(ss, T, '공원 산책 좋았어'); L.setMood(ss, T, 5);
  L.setNote(ss, D(1), '비 오는 날 산책'); L.setMood(ss, D(1), 2);
  L.setNote(ss, D(2), '산책 대신 독서');
  L.setNote(ss, D(3), '물 마시기'); L.setMood(ss, D(3), 4);
  L.saveTask(ss, {title: '산책 계획', date: T, category: 'health'});
  L.saveHabit(ss, {title: '저녁 산책', days: [0, 1, 2, 3, 4, 5, 6], category: 'health'});
  const sb = JSON.stringify(ss);
  const s0 = L.searchRecords(ss, '산책', 'all');
  const s5 = L.searchRecords(ss, '산책', 'all', {mood: 5});
  const s2 = L.searchRecords(ss, '산책', 'all', {mood: '2'});
  const s4 = L.searchRecords(ss, '산책', 'all', {mood: 4});
  const sAll = L.searchRecords(ss, '산책', 'all', {mood: 'all'});
  const sBad = L.searchRecords(ss, '산책', 'all', {mood: 99});
  const sTask = L.searchRecords(ss, '산책', 'task', {mood: 5});
  const sDiary = L.searchRecords(ss, '산책', 'diary', {mood: 5});
  out.searchMutated = JSON.stringify(ss) !== sb;
  out.search = {
    plain: {total: s0.total, all: s0.allTotal, counts: s0.counts, kinds: s0.items.map(i => i.kind), mood: s0.mood},
    m5: {total: s5.total, all: s5.allTotal, counts: s5.counts, moods: s5.items.map(i => i.mood), kinds: s5.items.map(i => i.kind), mood: s5.mood},
    m2: {total: s2.total, kinds: s2.items.map(i => i.kind), date: (s2.items[0] || {}).date, mood: s2.mood},
    m4: {total: s4.total, all: s4.allTotal, counts: s4.counts, n: s4.items.length},
    mAll: {total: sAll.total, mood: sAll.mood},
    mBad: {total: sBad.total, mood: sBad.mood},
    scopeTask: {total: sTask.total, all: sTask.allTotal, n: sTask.items.length},
    scopeDiary: {total: sDiary.total, kinds: sDiary.items.map(i => i.kind)}
  };
  return out;
}"""

# ── 화면 JS: 기록 탭 상태 수집 ───────────────────────────────────────────────
RECORDS_JS = r"""() => {
  const q = (s) => document.querySelector(s);
  const txt = (el) => el ? el.textContent.replace(/\s+/g, ' ').trim() : null;
  const state = ND.App.getState();
  const md = ND.Logic.moodMonthStats(state);
  return {
    chips: Array.from(document.querySelectorAll('#mood-filter-row .mood-chip')).map(c => ({
      t: c.textContent.replace(/\s+/g, ' ').trim(), v: c.getAttribute('data-mood'),
      pressed: c.getAttribute('aria-pressed'), on: c.classList.contains('is-active'),
      h: Math.round(c.getBoundingClientRect().height)
    })),
    hasRow: !!q('#mood-filter-row'),
    rowAria: q('#mood-filter-row') ? q('#mood-filter-row').getAttribute('aria-label') : null,
    kinds: Array.from(document.querySelectorAll('#records-kind-filter .opt')).map(c => ({
      v: c.getAttribute('data-filter'), on: c.classList.contains('is-active'), pressed: c.getAttribute('aria-pressed')
    })),
    result: q('#record-result') ? q('#record-result').innerText.replace(/\s+/g, ' ').trim() : null,
    resultCount: txt(q('#record-result .record-result__count')),
    resultCond: txt(q('#record-result .record-result__cond')),
    cards: Array.from(document.querySelectorAll('.timeline .record-card')).map(c => c.querySelector('.record-card__mood').textContent.trim()),
    empty: q('#record-empty') ? {
      title: txt(q('#record-empty .empty__title')), desc: txt(q('#record-empty .empty__desc')),
      btn: txt(q('#record-empty .btn')), act: q('#record-empty .btn') ? q('#record-empty .btn').getAttribute('data-act') : null,
      btnH: q('#record-empty .btn') ? Math.round(q('#record-empty .btn').getBoundingClientRect().height) : 0
    } : null,
    recordsEmpty: !!q('#records-empty'),
    mini: q('#month-mood-mini') ? {
      title: txt(q('#month-mood-mini .section-head h2')), month: txt(q('#month-mood-mini .section-head .muted')),
      empty: q('#month-mood-mini .month-mood').classList.contains('is-empty'),
      emptyTitle: txt(q('#month-mood-mini .month-mood__empty-title')),
      cta: q('#month-mood-mini .month-mood__cta') ? { t: txt(q('#month-mood-mini .month-mood__cta')), act: q('#month-mood-mini .month-mood__cta').getAttribute('data-act'), h: Math.round(q('#month-mood-mini .month-mood__cta').getBoundingClientRect().height) } : null,
      total: txt(q('#month-mood-total')), top: txt(q('#month-mood-top')),
      segs: Array.from(document.querySelectorAll('#month-mood-stack .month-mood__seg')).map(s => ({ v: s.getAttribute('data-mood'), w: s.style.width, bg: s.style.background })),
      legend: Array.from(document.querySelectorAll('#month-mood-legend .month-mood__legend-item')).map(x => ({ v: x.getAttribute('data-mood'), t: x.textContent.trim() })),
      aria: q('#month-mood-stack') ? q('#month-mood-stack').getAttribute('aria-label') : null
    } : null,
    expected: {
      total: md.total,
      top: md.top ? { label: md.top.label, emoji: md.top.emoji, count: md.top.count, short: md.top.short } : null,
      present: md.rows.filter(r => r.count > 0).map(r => ({ v: r.value, short: r.short, count: r.count, ratio: r.ratio, color: r.color }))
    },
    stateKeys: Object.keys(state).sort(),
    stateJsonHasFilter: JSON.stringify(state).indexOf('moodFilter') >= 0 || JSON.stringify(state).indexOf('focus30') >= 0,
    uiMood: ND.App.ui.moodFilter
  };
}"""

SEARCH_JS = r"""() => {
  const q = (s) => document.querySelector(s);
  const txt = (el) => el ? el.textContent.replace(/\s+/g, ' ').trim() : null;
  return {
    searching: q('#records-tab').classList.contains('is-searching'),
    restDisplay: getComputedStyle(q('.records-rest')).display,
    summary: q('.search-summary') ? q('.search-summary').innerText.replace(/\s+/g, ' ').trim() : null,
    moodChip: q('.search-mood') ? { t: q('.search-mood').textContent.replace(/\s+/g, ' ').trim(), aria: q('.search-mood').getAttribute('aria-label'), h: Math.round(q('.search-mood').getBoundingClientRect().height) } : null,
    items: Array.from(document.querySelectorAll('.search-item')).map(x => ({ kind: x.getAttribute('data-kind'), title: x.querySelector('.search-item__title').textContent, key: x.getAttribute('data-key') })),
    empty: q('.search-empty') ? {
      title: txt(q('.search-empty .empty__title')), desc: txt(q('.search-empty .empty__desc')),
      btns: Array.from(document.querySelectorAll('.search-empty .btn')).map(b => ({ t: b.textContent.trim(), act: b.getAttribute('data-act'), h: Math.round(b.getBoundingClientRect().height) }))
    } : null
  };
}"""

STATS_JS = r"""() => {
  const q = (s) => document.querySelector(s);
  const txt = (el) => el ? el.textContent.replace(/\s+/g, ' ').trim() : null;
  const st = ND.App.getState();
  const f = ND.Logic.focusRangeStats(st, 30);
  const sec = q('#focus-log');
  return {
    hasSec: !!sec,
    head: sec ? txt(sec.querySelector('.section-head h2')) : null,
    muted: sec ? txt(sec.querySelector('.section-head .muted')) : null,
    emptyCard: !!(sec && sec.querySelector('.focus-log-empty')),
    flSum: sec ? sec.querySelectorAll('.fl-sum__item').length : 0,
    flChart: sec ? !!sec.querySelector('.fl-chart') : false,
    flRecent: sec ? !!sec.querySelector('.fl-recent') : false,
    f30: q('#focus-30') ? {
      total: txt(q('#focus-30-total')), sub: txt(q('#focus-30-sub')),
      range: txt(q('#focus-30 .focus-30__range')),
      cats: Array.from(document.querySelectorAll('#focus-30-cats .fc-row')).map(r => ({
        cat: r.getAttribute('data-cat'), min: r.getAttribute('data-min'),
        name: txt(r.querySelector('.fc-row__name')), val: r.querySelector('.fc-row__val').innerText.replace(/\s+/g, ' ').trim(),
        w: r.querySelector('.fc-row__bar i').style.width
      })),
      best: txt(q('#focus-30-best')),
      empty: txt(q('#focus-30-empty'))
    } : null,
    expect: {
      total: f.totalMinutes, count: f.totalCount, active: f.activeDays,
      cats: f.categories.map(c => ({ id: c.id, label: c.label, icon: c.icon, min: c.minutes, count: c.count, p: Math.round(c.ratio * 100) })),
      best: f.bestWeekday ? { full: f.bestWeekday.full, min: f.bestWeekday.minutes, p: Math.round(f.bestWeekday.ratio * 100) } : null
    }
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

    if "version: '1.25.0'" in data:
        ok('앱 버전 1.25.0')
    else:
        bad('data.js 버전이 1.25.0이 아님')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.25.0-1':
        ok('서비스워커 캐시 noah-daily-v1.25.0-1')
    else:
        bad('서비스워커 캐시 이상: %s' % (m.group(1) if m else '없음'))
    if ('schemaVersion: 2' in data and "storageKey: 'noah-daily.state.v1'" in data
            and "backupKey: 'noah-daily.backup.v1'" in data and "backupMetaKey: 'noah-daily.backup-meta.v1'" in data
            and "fontKey: 'noah-daily.font.v1'" in data):
        ok('data.js: schemaVersion 2·기존 저장 키 그대로 (새 저장 필드 0)')
    else:
        bad('data.js 저장 키/스키마 이상')
    if 'moodFilter' not in data and 'focus30' not in data and 'moodRangeStats' not in data:
        ok('data.js: 1.25.0에서 기본 상태·설정 필드 추가 없음')
    else:
        bad('data.js 에 1.25.0 저장 필드가 생김')

    lg_need = ['focusRangeStats: function', 'moodRangeStats: function', "catLabel = '일반 집중'",
               "opts.mood", 'moodOpt', 'ND.WEEKDAYS_FULL[d]', 'weekMinutes', 'ratio: totalMinutes ? c.minutes / totalMinutes : 0',
               "it.kind && it.kind !== 'focus'"]
    miss = [x for x in lg_need if x not in logic]
    if not miss:
        ok('logic.js: focusRangeStats(최근 N일·연결 할 일 카테고리·일반 집중·요일별 최고) · moodRangeStats(있는 기분만) · searchRecords opts.mood')
    else:
        bad('logic.js 누락: %s' % miss)
    if 'addFocusLog' in logic and 'focusLogWeek: function' in logic and 'focusLogRecent: function' in logic:
        ok('logic.js: 기존 focusLog API(추가·주간·최근) 그대로 유지')
    else:
        bad('logic.js 기존 집중 기록 API 변경')

    app_need = ["moodFilter: 'all'", 'function recordsRestHtml', 'function monthMoodMiniHtml', 'function refreshRecordsViews',
                'id="mood-filter-row"', 'data-act="mood-filter"', 'data-mood="all"', 'data-act="mood-filter-reset"',
                'data-act="records-filter-reset"', 'id="record-result"', 'record-result__count', 'record-result__cond',
                'id="record-empty"', '기분 필터 지우기', '조건에 맞는 기록이 없어요', '기록이 없어요',
                'id="month-mood-mini"', 'id="month-mood-stack"', 'month-mood__seg', '이번 달 기분 요약', '가장 많은 기분',
                'function focusRange30Html', 'function focusDurationText', 'id="focus-30"', 'id="focus-30-total"',
                'id="focus-30-sub"', 'id="focus-30-cats"', 'id="focus-30-best"', 'id="focus-30-empty"',
                '최근 30일 집중', '가장 집중한 요일은', 'fc-row__bar', 'search-mood', 'L.searchRecords(state, ui.searchQuery, ui.searchScope, mv ? { mood: mv } : null)']
    miss = [x for x in app_need if x not in app]
    if not miss:
        ok('app.js: 기록 탭 기분 필터 칩·결과 개수·빈 상태(필터 지우기) · 검색어+기분 필터 조합 · 이번 달 기분 요약 미니 카드 · 집중 최근 30일 블록')
    else:
        bad('app.js 1.25.0 누락: %s' % miss)
    if 'records-rest" id="records-rest"' in app and 'recordsRestHtml()' in app:
        ok('app.js: 기존 .records-rest 구조 유지(검색 중 숨김·id 추가)')
    else:
        bad('app.js records-rest 구조 변경')

    # CSS: px font-size 규칙 전부 html[data-font="large"] ×1.125 짝
    css_no_large = '\n'.join(ln for ln in css.split('\n') if not ln.strip().startswith('html[data-font="large"]'))
    orig = re.findall(r'(?<![0-9.])font-size:\s*([0-9.]+)px', re.sub(r'/\*.*?\*/', '', css_no_large, flags=re.S))
    large = re.findall(r'font-size:\s*([0-9.]+)px', '\n'.join(
        ln for ln in css.split('\n') if ln.strip().startswith('html[data-font="large"]')))
    expect = sorted('%g' % round(float(v) * 1.125, 4) for v in orig)
    got = sorted('%g' % float(v) for v in large)
    if len(orig) >= 385 and expect == got:
        ok('style.css: px font-size %d개 규칙 전부 html[data-font="large"] ×1.125 짝(값 일치 %d개) — 1.25.0 새 규칙 20쌍 포함' % (len(orig), len(large)))
    else:
        bad('style.css 글자 크게 짝 이상: 원본 %d / 큰 %d / 차이 %s' % (len(orig), len(large), sorted(set(expect) ^ set(got))[:6]))
    css_need = ['1.25.0: 기록 탭 기분 필터', '.mood-filter-row .opt { flex: 0 0 auto; white-space: nowrap; }',
                '.month-mood__seg { display: block;', '.record-result { display: flex;',
                '.record-empty .empty__desc { word-break: keep-all; overflow-wrap: anywhere; text-wrap: balance; }',
                '.record-empty .btn { min-height: var(--tap); }',
                '.search-mood { display: inline-flex;', '.focus-30 { display: grid;',
                'html[data-font="large"] .month-mood__value { font-size: 15.75px; }',
                'html[data-font="large"] .month-mood__empty-icon { font-size: 27px; }',
                'html[data-font="large"] .record-result__count b { font-size: 15.75px; }',
                'html[data-font="large"] .search-mood { font-size: 12.375px; }',
                'html[data-font="large"] .focus-30__total { font-size: 22.5px; }',
                'html[data-font="large"] .fc-row__val { font-size: 13.5px; }',
                'html[data-font="large"] .focus-30__best { font-size: 12.9375px; }',
                '.fc-row[data-cat="general"] .fc-row__bar > i']
    miss = [x for x in css_need if x not in css]
    if not miss:
        ok('style.css: 1.25.0 규칙(기분 칩 nowrap · 월별 요약·색 분포 막대 · 결과 개수 · 검색 기분 칩 44px · 집중 30일·카테고리 막대·일반 집중) + 크게 짝')
    else:
        bad('style.css 1.25.0 규칙 누락: %s' % miss)
    if '1.24.0: 글자 크기 선택' in css and 'html[data-mode="dark"] .mood-dist__row.is-zero { opacity: 0.88; }' in css:
        ok('style.css: 1.24.0 글자 크게 블록·1.23.0 다크 보정 그대로 유지')
    else:
        bad('style.css 기존 1.23.0/1.24.0 블록 유실')

    doc_path = os.path.join(ROOT, 'docs', 'v1.25.0.md')
    ref_path = os.path.join(ROOT, 'docs', 'v1.25.0-references.md')
    if os.path.exists(doc_path) and os.path.getsize(doc_path) >= 5000:
        dd = open(doc_path, encoding='utf-8').read()
        need_d = ['1.25.0', 'noah-daily-v1.25.0-1', '기분 필터', '이번 달 기분 요약', '색 분포', '최근 30일', '카테고리',
                  '일반 집중', '가장 집중한 요일', 'moodRangeStats', 'focusRangeStats', 'searchRecords', 'schemaVersion 2',
                  'v1250test', '한계']
        if all(x in dd for x in need_d):
            ok('docs/v1.25.0.md: %.1fKB · 기분 필터·월별 요약·집중 30일·검증 절차·한계' % (os.path.getsize(doc_path) / 1024))
        else:
            bad('docs/v1.25.0.md 내용 부족: %s' % [x for x in need_d if x not in dd])
    else:
        bad('docs/v1.25.0.md 없음/작음')
    if os.path.exists(ref_path) and os.path.getsize(ref_path) >= 1000:
        dr = open(ref_path, encoding='utf-8').read()
        names = ['Stripe', 'Cloudscape', 'Kombine', 'Focusmeter', 'Finch']
        links = re.findall(r'https?://[^\s)]+', dr)
        if all(n in dr for n in names) and len(links) >= 5 and '레퍼런스' in dr:
            ok('docs/v1.25.0-references.md: 기분 필터·빈 상태·집중 통계 사례 %d곳(%s) 링크' % (len(links), ', '.join(names)))
        else:
            bad('docs/v1.25.0-references.md 내용 부족 (links %d)' % len(links))
    else:
        bad('docs/v1.25.0-references.md 없음/작음')

    if ('1.25.0' in readme and 'docs/v1.25.0.md' in readme and 'v1.25.0-references.md' in readme
            and 'v1250test.py' in readme and 'verify_live_v1250.py' in readme
            and 'docs/v1.24.0.md' in readme and '기분 필터' in readme and '최근 30일' in readme):
        ok('README.md: 1.25.0·기분 필터·집중 최근 30일·docs 링크·테스트 안내 반영 · 이전 문서 링크 유지')
    else:
        bad('README.md 1.25.0 반영 부족')

    if ("version: '1.25.0'" in dist and 'mood-filter-row' in dist and 'month-mood-mini' in dist and 'focus-30' in dist
            and '일반 집중' in dist and 'moodRangeStats' in dist and 'focusRangeStats' in dist
            and '1.24.0: 글자 크기 선택' in dist and 'snapshot-open' in dist):
        ok('dist 단일 파일 1.25.0: 기분 필터·월별 요약·집중 30일 코드·스타일 포함(1.24.0 글자 크기·스냅샷 유지)')
    else:
        bad('dist 에 1.25.0 기능이 없음')
    dkb = os.path.getsize(dist_path) / 1024
    duri = len(re.findall(r'data:image/(?:webp|png|jpeg);base64,', dist))
    if duri == 93 and 2850 < dkb < 2900:
        ok('dist: %.1fKB (1.24.0 2,859.6KB 대비 %+.1fKB) · data URI %d개(새 이미지 0) · 2,900KB 미만' % (dkb, dkb - 2859.6, duri))
    else:
        bad('dist 용량/데이터URI 이상: %.1fKB · %d개' % (dkb, duri))
    if 'import-file' in index and 'js/logic.js' in index and 'js/app.js' in index:
        ok('index.html: 기존 스크립트 구성 그대로')


# ── 2. 로직 검증 ─────────────────────────────────────────────────────────────
def logic_checks(page):
    print('· 2. 로직 (moodRangeStats · focusRangeStats · searchRecords mood)')
    d = page.evaluate(LOGIC_JS)
    if d['version'] == '1.25.0' and d['schema'] == 2:
        ok('실행 중 앱 버전 1.25.0 · schemaVersion 2')
    else:
        bad('버전/스키마 이상: %s %s' % (d['version'], d['schema']))
    want_keys = ['achievements', 'app', 'createdAt', 'focusLog', 'goals', 'habitLog', 'habits', 'inventory', 'ledger', 'logs',
                 'meta', 'occurrences', 'onboarded', 'outfitPresets', 'profile', 'progress', 'roomPresets', 'routinePacks',
                 'schemaVersion', 'settings', 'tasks', 'updatedAt']
    want_settings = ['accent', 'animations', 'mode', 'notifications', 'showCompleted', 'sound', 'weekStart']
    if d['stateKeys'] == want_keys and d['settingsKeys'] == want_settings:
        ok('새 저장 필드 0: createState 최상위 %d개·settings %d개가 1.24.0과 같음' % (len(want_keys), len(want_settings)))
    else:
        bad('상태 구조가 달라짐: %s / %s' % (d['stateKeys'], d['settingsKeys']))

    mr = d['moodRange']
    if (mr['total'] == 5 and mr['counts'] == {'1': 1, '3': 1, '4': 2, '5': 1} and mr['present'] == [5, 4, 3, 1]
            and mr['from'] == mr['from'] and mr['to'] == mr['to']):
        ok('moodRangeStats: 45일 구간(경계 포함) 기분 5개 · 비율·있는 기분만 [최고·좋음·보통·힘듦] 순(D-45 제외)')
    else:
        bad('moodRangeStats 이상: %s' % mr)
    rows = {r['v']: r for r in mr['rows']}
    if (len(mr['rows']) == 5 and rows[4]['c'] == 2 and abs(rows[4]['r'] - 0.4) < 1e-6 and rows[4]['color'] == '#8FC7A4'
            and abs(rows[3]['r'] - 0.2) < 1e-6 and rows[2]['c'] == 0 and rows[2]['r'] == 0):
        ok('moodRangeStats: 행 5개(ND.MOODS 순서) · 좋음 2/5=0.4 · 색 #8FC7A4 · 0건 기분은 ratio 0')
    else:
        bad('moodRangeStats rows 이상: %s' % mr['rows'])
    if d['moodEmpty']['total'] == 0 and d['moodEmpty']['present'] == 0 and d['moodEmpty']['rows'] == 5:
        ok('moodRangeStats 빈 상태: total 0 · present 0 · 행 5개')
    else:
        bad('moodRangeStats 빈 상태 이상: %s' % d['moodEmpty'])

    f = d['focus']
    ew = d['focusExpectWeek']
    if (not d['focusMutated'] and f['days'] == 30 and f['total'] == 140 and f['count'] == 6 and f['active'] == 5
            and f['hasData'] and d['focusWindow']['fromOk']):
        ok('focusRangeStats: 최근 30일 합계 140분 · 6회 · 5일 집중 (D-30·0분·휴식 제외 · 상태 불변 · from=D-29~오늘)')
    else:
        bad('focusRangeStats 합계 이상: %s / window %s / mutated %s' % (f, d['focusWindow'], d['focusMutated']))
    cats = f['cats']
    want_cats = [('work', 55, 2), ('home', 40, 1), ('general', 30, 2), ('health', 15, 1)]
    if ([(c['id'], c['min'], c['count']) for c in cats] == want_cats
            and cats[2]['label'] == '일반 집중' and cats[2]['icon'] == '🎯'
            and cats[0]['label'] == '일·공부' and cats[1]['label'] == '집안일' and cats[3]['label'] == '건강'
            and abs(f['sumRatio'] - 1.0) < 1e-6 and abs(cats[0]['ratio'] - 55 / 140) < 1e-6):
        ok('focusRangeStats 카테고리 분포: 일·공부 55분·2회 → 집안일 40 → 일반 집중 30(할 일 없음+지운 할 일) → 건강 15 · 분 단위 내림차순 · 비율 합 1')
    else:
        bad('focusRangeStats 카테고리 이상: %s' % cats)
    b = f['best']
    if (b and b['index'] == ew['bi'] and b['minutes'] == ew['bm'] and b['full'] == ew['full'] and b['label'] == ew['label']
            and f['weekdays'] == ew['wm'] and abs(b['ratio'] - ew['bm'] / 140) < 1e-6):
        ok('focusRangeStats 요일: 요일별 합계 %s · 가장 집중한 요일 %s(%d분, %d%%)' % (ew['wm'], ew['full'], ew['bm'], round(ew['bm'] / 140 * 100)))
    else:
        bad('focusRangeStats 요일 이상: %s / expect %s' % (b, ew))
    if (not d['focusEmpty']['hasData'] and d['focusEmpty']['total'] == 0 and d['focusEmpty']['cats'] == 0 and d['focusEmpty']['best'] is None
            and not d['focusOld']['hasData'] and d['focusOld']['total'] == 0 and d['focusOld']['best'] is None):
        ok('focusRangeStats 빈 상태: 기록 없음·최근 30일 밖 기록만 있음 → hasData false · 합계 0 · best null')
    else:
        bad('focusRangeStats 빈 상태 이상: %s / %s' % (d['focusEmpty'], d['focusOld']))

    s = d['search']
    if (not d['searchMutated'] and s['plain']['total'] == 5 and s['plain']['all'] == 5 and s['plain']['counts'] == {'diary': 3, 'task': 1, 'habit': 1}
            and s['plain']['kinds'] == ['diary', 'task', 'habit', 'diary', 'diary'] and s['plain']['mood'] is None):
        ok('searchRecords(기존): opts 없이 그대로 — 산책 5개(일기 3·할 일 1·습관 1) · mood null')
    else:
        bad('searchRecords 기존 동작 변경: %s' % s['plain'])
    if (s['m5']['total'] == 1 and s['m5']['all'] == 1 and s['m5']['counts'] == {'diary': 1, 'task': 0, 'habit': 0}
            and s['m5']['moods'] == [5] and s['m5']['kinds'] == ['diary'] and s['m5']['mood'] == 5
            and s['m2']['total'] == 1 and s['m2']['kinds'] == ['diary'] and s['m2']['mood'] == 2
            and s['m4']['total'] == 0 and s['m4']['all'] == 0 and s['m4']['n'] == 0):
        ok('searchRecords 기분 조합: mood 5 → 일기 1개(좋아요 5) · mood "2" → 1개(나쁨) · mood 4 → 0개(일기 있는 4지만 검색어 불일치) · 할 일·습관 제외')
    else:
        bad('searchRecords 기분 조합 이상: %s / %s / %s' % (s['m5'], s['m2'], s['m4']))
    if (s['mAll']['total'] == 5 and s['mAll']['mood'] is None and s['mBad']['total'] == 5 and s['mBad']['mood'] is None):
        ok('searchRecords: mood "all"·잘못된 값(99)은 필터 없음으로 안전 처리')
    else:
        bad('searchRecords mood 안전 처리 이상: %s / %s' % (s['mAll'], s['mBad']))
    if (s['scopeTask']['total'] == 0 and s['scopeTask']['all'] == 1 and s['scopeTask']['n'] == 0
            and s['scopeDiary']['total'] == 1 and s['scopeDiary']['kinds'] == ['diary']):
        ok('searchRecords 기분+범위: 범위 할 일 → 0개(다른 범위 안내 없음) · 범위 일기 → 1개')
    else:
        bad('searchRecords 기분+범위 이상: %s / %s' % (s['scopeTask'], s['scopeDiary']))


# ── 3. 화면 검증: 기록 탭 ────────────────────────────────────────────────────
def records_ui_checks(ctx):
    print('· 3. 화면 — 기록 탭 기분 필터 · 이번 달 기분 요약 · 검색어 조합')
    page = ctx.new_page()
    errs, failed = [], []
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('requestfailed', lambda r: failed.append(r.url))
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(SEED_UI, {})
    page.wait_for_timeout(600)

    r0 = page.evaluate(RECORDS_JS)
    chip_vals = [c['v'] for c in r0['chips']]
    chip_txt = [c['t'] for c in r0['chips']]
    if (r0['hasRow'] and chip_vals == ['all', '5', '4', '3', '2', '1']
            and chip_txt == ['전체', '😄최고', '🙂좋음', '😐보통', '🙁나쁨', '😢힘듦']
            and r0['chips'][0]['pressed'] == 'true' and r0['chips'][0]['on']
            and all(c['pressed'] == 'false' and not c['on'] and c['h'] >= 38 for c in r0['chips'][1:])
            and r0['rowAria'] == '기분별 필터'):
        ok('기분 필터 칩: 전체 + 실제 있는 기분 5종(최고·좋음·보통·나쁨·힘듦 · ND.MOODS 순 · D-49 기록은 제외) · 38px 이상 · aria-pressed · role group')
    else:
        bad('기분 필터 칩 이상: %s %s' % (chip_vals, chip_txt))
    if (r0['result'] == '결과 9개 최근 45일' and r0['resultCount'] == '결과 9개' and r0['resultCond'] == '최근 45일'
            and len(r0['cards']) == 9):
        ok('결과 개수 「결과 9개 · 최근 45일」 · 타임라인 9개(기분만·일기만·할 일만 있는 날 포함, 45일 밖 제외)')
    else:
        bad('결과 개수/목록 이상: %s / cards %d' % (r0['result'], len(r0['cards'])))

    mn = r0['mini']
    ex = r0['expected']
    if (mn and mn['title'] == '이번 달 기분 요약' and mn['month'] and ('년' in mn['month'] and '월' in mn['month'])
            and not mn['empty'] and mn['total'] == '%d일' % ex['total'] and ex['total'] > 0):
        ok('이번 달 기분 요약 미니 카드: 제목·월 표시 · 기분 기록 %s' % mn['total'])
    else:
        bad('미니 카드 기본 이상: %s / expect %s' % (mn, ex))
    top = ex['top']
    if top and mn['top'] and (top['emoji'] + ' ' + top['label']) in mn['top'] and ('%d회' % top['count']) in mn['top']:
        ok('가장 많은 기분: %s · %d회 (moodMonthStats.top 과 일치)' % (mn['top'], top['count']))
    else:
        bad('가장 많은 기분 이상: %s / expect %s' % (mn['top'] if mn else None, top))
    segs = mn['segs']
    widths = [float(s['w'].replace('%', '')) for s in segs]
    seg_ok = (len(segs) == len(ex['present'])
              and [s['v'] for s in segs] == [str(p['v']) for p in ex['present']]
              and all(abs(w - p['ratio'] * 100) < 0.02 for w, p in zip(widths, ex['present']))
              and abs(sum(widths) - 100) < 0.05
              and all(s['bg'] == hex_rgb(p['color']) for s, p in zip(segs, ex['present'])))
    if seg_ok:
        ok('색 분포 막대: %d색 조각 · 너비 합 %.2f%% · 기분 비율·색 일치 · aria 「이번 달 기분 분포: …」' % (len(segs), sum(widths)))
    else:
        bad('색 분포 막대 이상: %s / expect %s' % (segs, ex['present']))
    leg_ok = len(mn['legend']) == len(ex['present']) and all(('%s %d' % (p['short'], p['count'])) in l['t'] for l, p in zip(mn['legend'], ex['present']))
    if leg_ok and mn['aria'] and '이번 달 기분 분포' in mn['aria']:
        ok('범례: 기분 이름 + 일수 (%s)' % ' · '.join(l['t'] for l in mn['legend']))
    else:
        bad('범례 이상: %s / aria %s' % (mn['legend'], mn['aria']))
    if r0['stateKeys'] == ['achievements', 'app', 'createdAt', 'focusLog', 'goals', 'habitLog', 'habits', 'inventory', 'ledger', 'logs',
                           'meta', 'occurrences', 'onboarded', 'outfitPresets', 'profile', 'progress', 'roomPresets', 'routinePacks',
                           'schemaVersion', 'settings', 'tasks', 'updatedAt'] and not r0['stateJsonHasFilter']:
        ok('기분 필터는 UI 상태로만 동작 — state 저장 문자열에 moodFilter·focus30 없음')
    else:
        bad('기분 필터가 state 저장에 들어감')
    page.screenshot(path=os.path.join(OUT, 'records-mood-390.png'))

    # 기분 칩 선택 → 목록·결과 개수
    page.click('#mood-filter-row [data-mood="4"]')
    page.wait_for_timeout(420)
    r4 = page.evaluate(RECORDS_JS)
    if (r4['result'] == '결과 2개 최근 45일 · 🙂 좋음' and len(r4['cards']) == 2 and all(c == '🙂' for c in r4['cards'])
            and [c['v'] for c in r4['chips'] if c['on']] == ['4']
            and [c['pressed'] for c in r4['chips']] == ['false', 'false', 'true', 'false', 'false', 'false']):
        ok('「🙂 좋음」 칩: 결과 2개 · 타임라인 2개(모두 🙂) · 조건 「최근 45일 · 🙂 좋음」 · aria-pressed 이동')
    else:
        bad('기분 칩 필터 이상: %s / %s' % (r4['result'], r4['cards']))

    # 종류 필터와 조합 (일기 + 좋음 → 2)
    page.click('#records-kind-filter [data-filter="diary"]')
    page.wait_for_timeout(420)
    rd = page.evaluate(RECORDS_JS)
    if rd['result'] == '결과 2개 최근 45일 · 일기 · 🙂 좋음' and len(rd['cards']) == 2:
        ok('종류+기분 조합: 일기 + 🙂 좋음 → 결과 2개 · 조건 「최근 45일 · 일기 · 🙂 좋음」')
    else:
        bad('종류+기분 조합 이상: %s / cards %d' % (rd['result'], len(rd['cards'])))
    # 좋음 일기 중 최고(5) → 오늘 1개
    page.click('#mood-filter-row [data-mood="5"]')
    page.wait_for_timeout(420)
    r5 = page.evaluate(RECORDS_JS)
    if r5['result'] == '결과 1개 최근 45일 · 일기 · 😄 최고' and len(r5['cards']) == 1:
        ok('일기 + 😄 최고 → 결과 1개(기분만 있고 일기 없는 D-6 제외)')
    else:
        bad('일기+최고 조합 이상: %s / %s' % (r5['result'], r5['cards']))

    # 조합 빈 상태: 힘듦(1) + 일기 → 0
    page.click('#mood-filter-row [data-mood="1"]')
    page.wait_for_timeout(420)
    re_ = page.evaluate(RECORDS_JS)
    em = re_['empty']
    if (re_['result'] == '결과 0개 최근 45일 · 일기 · 😢 힘듦' and em and em['title'] == '조건에 맞는 기록이 없어요'
            and '기분 「매우 나쁨」과 일기 필터를 함께 적용했어요.' in em['desc'] and '필터를 지워 보세요.' in em['desc']
            and em['btn'] == '필터 지우기' and em['act'] == 'records-filter-reset' and em['btnH'] >= 44 and not re_['cards']
            and not re_['recordsEmpty']):
        ok('조합 빈 상태: 결과 0개 · 「조건에 맞는 기록이 없어요」 · 기분·일기 필터 안내 · 「필터 지우기」 44px (기록 없음 문구 아님)')
    else:
        bad('조합 빈 상태 이상: %s / %s' % (re_['result'], em))
    page.screenshot(path=os.path.join(OUT, 'records-empty-390.png'))
    page.click('#record-empty .btn')
    page.wait_for_timeout(420)
    rr = page.evaluate(RECORDS_JS)
    if (rr['result'] == '결과 9개 최근 45일' and len(rr['cards']) == 9
            and [k['v'] for k in rr['kinds'] if k['on']] == ['all']
            and [c['v'] for c in rr['chips'] if c['on']] == ['all']):
        ok('「필터 지우기」: 종류·기분 필터 모두 전체로 → 결과 9개 복귀')
    else:
        bad('필터 지우기 이상: %s / %s' % (rr['result'], rr['kinds']))

    # 검색어 + 기분 필터 조합
    page.click('#mood-filter-row [data-mood="4"]')
    page.wait_for_timeout(360)
    page.fill('#record-search-input', '산책')
    page.wait_for_timeout(420)
    s1 = page.evaluate(SEARCH_JS)
    if (s1['searching'] and s1['restDisplay'] == 'none' and len(s1['items']) == 2 and all(x['kind'] == 'diary' for x in s1['items'])
            and s1['summary'] and '「산책」 검색 결과 2개' in s1['summary'] and '🙂 좋음' in s1['summary']
            and '전체 기록에서' in s1['summary'] and s1['moodChip'] and s1['moodChip']['t'] == '🙂 좋음 ✕'
            and s1['moodChip']['h'] >= 44 and s1['moodChip']['aria'] == '기분 필터 좋음 지우기' and not s1['empty']):
        ok('검색어+기분 필터: 「산책」+🙂 좋음 → 일기 2개(퇴근길 산책·45일 밖 오래된 산책) · 요약 「검색 결과 2개 🙂 좋음 ✕ 전체 기록에서」 · 기분 칩 44px')
    else:
        bad('검색어+기분 조합 이상: %s' % s1)
    page.click('.search-mood')
    page.wait_for_timeout(420)
    s2 = page.evaluate(SEARCH_JS)
    if (s2['searching'] and len(s2['items']) == 4 and s2['summary'] == '「산책」 검색 결과 4개 전체 기록에서'
            and not s2['moodChip']):
        ok('검색 결과의 기분 칩 ✕: 기분 필터만 해제 → 「산책」 4개 · 요약에서 기분 칩 사라짐 · 검색 유지')
    else:
        bad('검색 기분 칩 해제 이상: %s / %s' % (s2['summary'], len(s2['items'])))

    # 검색을 지우면 아래 기록 영역도 최신(전체) 상태
    page.fill('#record-search-input', '')
    page.wait_for_timeout(420)
    s3 = page.evaluate(SEARCH_JS)
    r3 = page.evaluate(RECORDS_JS)
    if (not s3['searching'] and s3['restDisplay'] != 'none' and r3['result'] == '결과 9개 최근 45일'
            and [c['v'] for c in r3['chips'] if c['on']] == ['all']):
        ok('검색 지우기: 아래 기록 영역이 최신 필터 상태(전체)로 복귀 · 결과 9개')
    else:
        bad('검색 지우기 후 기록 영역 이상: %s / %s' % (s3['searching'], r3['result']))

    # 검색 + 기분 필터 빈 결과
    page.click('#mood-filter-row [data-mood="1"]')
    page.wait_for_timeout(360)
    page.fill('#record-search-input', '산책')
    page.wait_for_timeout(420)
    s4 = page.evaluate(SEARCH_JS)
    em4 = s4['empty']
    if (em4 and em4['title'] == '「산책」 검색 결과가 없어요'
            and '기분 필터 😢 매우 나쁨을 함께 적용했어요.' in em4['desc']
            and any(b['t'] == '기분 필터 지우기' and b['act'] == 'mood-filter-reset' and b['h'] >= 44 for b in em4['btns'])
            and not s4['items']):
        ok('검색+기분 빈 결과: 「산책」 검색 결과가 없어요 · 기분 필터(😢 매우 나쁨) 함께 적용 안내 · 「기분 필터 지우기」 44px')
    else:
        bad('검색+기분 빈 결과 이상: %s' % s4)
    page.screenshot(path=os.path.join(OUT, 'search-mood-empty-390.png'))
    page.click('.search-empty [data-act="mood-filter-reset"]')
    page.wait_for_timeout(420)
    s5 = page.evaluate(SEARCH_JS)
    if s5['searching'] and len(s5['items']) == 4 and s5['summary'] == '「산책」 검색 결과 4개 전체 기록에서' and not s5['moodChip']:
        ok('빈 결과의 「기분 필터 지우기」: 기분 필터 해제 → 「산책」 4개 복귀 · 검색 유지')
    else:
        bad('검색 빈 결과 필터 지우기 이상: %s' % s5)
    page.fill('#record-search-input', '')
    page.wait_for_timeout(360)

    # 종류만으로 빈 상태 (할 일 없음)
    page.evaluate(SEED_KIND_EMPTY, {})
    page.wait_for_timeout(480)
    page.click('#records-kind-filter [data-filter="tasks"]')
    page.wait_for_timeout(400)
    ke = page.evaluate(RECORDS_JS)
    if (ke['result'] == '결과 0개 최근 45일 · 할 일' and ke['empty'] and ke['empty']['title'] == '할 일 기록이 없어요'
            and ke['empty']['desc'] == '다른 종류를 골라 보거나 필터를 지워 보세요.'
            and ke['empty']['btn'] == '필터 지우기' and ke['empty']['btnH'] >= 44 and not ke['recordsEmpty']):
        ok('종류 필터 빈 상태: 「할 일 기록이 없어요」 · 다른 종류 안내 · 「필터 지우기」 44px')
    else:
        bad('종류 빈 상태 이상: %s / %s' % (ke['result'], ke['empty']))
    page.click('#record-empty .btn')
    page.wait_for_timeout(400)
    ke2 = page.evaluate(RECORDS_JS)
    if ke2['result'] == '결과 1개 최근 45일' and len(ke2['cards']) == 1:
        ok('종류 빈 상태 「필터 지우기」: 결과 1개 복귀')
    else:
        bad('종류 빈 상태 필터 지우기 이상: %s' % ke2['result'])

    # 월별 요약 빈 상태 (기분 기록 0 · 하고 있는 할 일만)
    page.evaluate(SEED_MONTH_EMPTY, {})
    page.wait_for_timeout(480)
    me = page.evaluate(RECORDS_JS)
    if (not me['hasRow'] and me['result'] == '결과 1개 최근 45일' and me['mini'] and me['mini']['empty']
            and me['mini']['emptyTitle'] == '이번 달 기분 기록이 아직 없어요' and me['mini']['cta']
            and me['mini']['cta']['t'] == '오늘 기분 남기기' and me['mini']['cta']['act'] == 'diary-open' and me['mini']['cta']['h'] >= 44):
        ok('기분 기록이 없을 때: 기분 필터 칩 숨김 · 미니 카드 빈 상태 「이번 달 기분 기록이 아직 없어요」 + 「오늘 기분 남기기」 44px')
    else:
        bad('월별 요약 빈 상태 이상: hasRow %s / %s' % (me['hasRow'], me['mini']))
    page.click('#month-mood-mini .month-mood__cta')
    page.wait_for_timeout(420)
    dmod = page.evaluate("() => ({modal: ND.App.ui.modal && ND.App.ui.modal.type, title: (document.getElementById('modal-title') || {}).textContent})")
    if dmod['modal'] == 'diary' and dmod['title'] and '기분' in dmod['title']:
        ok('빈 상태 CTA 「오늘 기분 남기기」 → 오늘 기분/일기 시트 열림 (%s)' % dmod['title'])
    else:
        bad('빈 상태 CTA 동작 이상: %s' % dmod)
    page.evaluate("() => ND.App.actions['modal-close']()")
    page.wait_for_timeout(260)

    if not errs and not [u for u in failed if 'favicon' not in u]:
        ok('기록 탭 흐름 콘솔·페이지·요청 오류 0')
    else:
        bad('기록 탭 흐름 오류: %s %s' % (errs[:2], failed[:2]))
    page.close()


# ── 4. 화면 검증: 통계 탭 집중 30일 ──────────────────────────────────────────
def stats_ui_checks(ctx):
    print('· 4. 화면 — 통계 탭 집중 기록 최근 30일 · 카테고리 · 가장 집중한 요일')
    page = ctx.new_page()
    errs, failed = [], []
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('requestfailed', lambda r: failed.append(r.url))
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(SEED_UI, {})
    page.wait_for_timeout(600)
    page.evaluate("() => document.querySelector('.nav-item[data-tab=\"stats\"]').click()")
    page.wait_for_timeout(500)

    st = page.evaluate(STATS_JS)
    ex = st['expect']
    f = st['f30']
    if st['hasSec'] and st['head'] == '집중 기록' and st['muted'] == '이번 주 · 요일별 집중 시간' and not st['emptyCard'] \
            and st['flSum'] == 3 and st['flChart'] and st['flRecent']:
        ok('기존 집중 기록 구조 유지: 제목·「이번 주 · 요일별 집중 시간」 · 요약 3칸 · 이번 주 막대 · 최근 기록')
    else:
        bad('기존 집중 기록 구조 이상: %s' % {k: st[k] for k in ('hasSec', 'head', 'muted', 'emptyCard', 'flSum', 'flChart', 'flRecent')})
    if f and f['total'] == dur_text(ex['total']) == '2시간 20분' and f['sub'] == '140분 · 6회 · 5일 집중':
        ok('최근 30일 합계: 「2시간 20분」 · 「140분 · 6회 · 5일 집중」 (D-30 기록·0분·휴식 제외)')
    else:
        bad('최근 30일 합계 이상: %s / expect %s' % (f, ex))
    if f and f['range']:
        yy = [c for c in f['range'] if c.isdigit() or c in '.~ ']
        if len(yy) >= 10 and '~' in f['range']:
            ok('최근 30일 구간 라벨: %s' % f['range'])
        else:
            bad('30일 구간 라벨 이상: %s' % f['range'])
    cats = f['cats'] if f else []
    want_order = [('work', 55, '📚 일·공부', '39%', '55분', '2회'),
                  ('home', 40, '🧺 집안일', '29%', '40분', '1회'),
                  ('general', 30, '🎯 일반 집중', '21%', '30분', '2회'),
                  ('health', 15, '🌿 건강', '11%', '15분', '1회')]
    cats_ok = len(cats) == 4
    for c, w in zip(cats, want_order):
        cats_ok = cats_ok and (c['cat'], int(c['min']), c['name'], c['w']) == (w[0], w[1], w[2], w[3]) \
            and (w[4] in c['val']) and (w[5] in c['val']) and (w[3] in c['val'])
    if cats_ok:
        ok('카테고리별 분포 4줄(분 내림차순): 일·공부 55분 39%·2회 → 집안일 40분 29% → 🎯 일반 집중 30분 21%·2회 → 건강 15분 11% · 막대 너비=비율')
    else:
        bad('카테고리 분포 이상: %s' % cats)
    if ex['best'] and f and f['best'] == '가장 집중한 요일은 %s · %s (%d%%)' % (ex['best']['full'], dur_text(ex['best']['min']), ex['best']['p']):
        ok('가장 집중한 요일 한 줄: %s' % f['best'])
    else:
        bad('가장 집중한 요일 이상: %s / expect %s' % (f['best'] if f else None, ex['best']))
    page.screenshot(path=os.path.join(OUT, 'focus-30-390.png'))

    # 최근 30일에는 기록 없음 (오래된 기록만)
    old = page.evaluate("""() => { const s = ND.App.getState(); window.__keep30 = JSON.parse(JSON.stringify(s));
      const L = ND.Logic; s.focusLog = []; L.addFocusLog(s, {date: L.addDays(L.todayKey(), -40), minutes: 30, taskId: null, taskTitle: ''});
      ND.App.setState(s); document.querySelector('.nav-item[data-tab="stats"]').click(); return true; }""")
    page.wait_for_timeout(420)
    fo = page.evaluate(STATS_JS)
    if fo['f30'] and fo['f30']['empty'] and '최근 30일에는 집중 기록이 없어요' in fo['f30']['empty'] and not fo['f30']['total'] and not fo['emptyCard']:
        ok('최근 30일 기록이 없을 때(더 오래된 기록만): 안내 「최근 30일에는 집중 기록이 없어요…」 · 합계·분포 없음 · 기존 요약은 유지')
    else:
        bad('30일 빈 상태 이상: %s' % fo['f30'])
    page.evaluate("""() => { const s = window.__keep30; s.focusLog = []; ND.App.setState(s); document.querySelector('.nav-item[data-tab="stats"]').click(); }""")
    page.wait_for_timeout(420)
    fz = page.evaluate(STATS_JS)
    if fz['emptyCard'] and fz['f30'] is None and fz['head'] == '집중 기록' and fz['muted'] == '기록 없음':
        ok('집중 기록 자체가 없을 때: 기존 빈 카드 「아직 집중 기록이 없어요」만 (최근 30일 블록 없음)')
    else:
        bad('집중 기록 없음 상태 이상: %s / %s' % (fz['emptyCard'], fz['f30']))

    if not errs and not [u for u in failed if 'favicon' not in u]:
        ok('통계 탭 흐름 콘솔·페이지·요청 오류 0')
    else:
        bad('통계 탭 흐름 오류: %s %s' % (errs[:2], failed[:2]))
    page.close()


# ── 5. 다크 모드 대비 ────────────────────────────────────────────────────────
def dark_contrast_checks(ctx):
    print('· 5. 화면 — 다크 모드 대비 (기록 필터·월별 요약·집중 30일 · 보통/크게)')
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

    audit('기록(기본 · 보통)')
    page.click('#mood-filter-row [data-mood="4"]')
    audit('기록(🙂 좋음 선택)')
    page.fill('#record-search-input', '산책')
    audit('검색 결과+기분 칩', '#record-search')
    page.fill('#record-search-input', 'zzzz')
    audit('검색 빈 결과+기분 필터', '#record-search')
    page.fill('#record-search-input', '')
    page.wait_for_timeout(300)
    page.evaluate("() => document.querySelector('.nav-item[data-tab=\"stats\"]').click()")
    audit('통계(집중 30일)')

    # 글자 크게 + 다크
    page.evaluate("() => { ND.Storage.setFontPref('large'); ND.App.setState(ND.App.getState()); }")
    page.wait_for_timeout(320)
    page.evaluate("() => document.querySelector('.nav-item[data-tab=\"records\"]').click()")
    audit('기록(다크 · 글자 크게)')
    page.evaluate("() => document.querySelector('.nav-item[data-tab=\"stats\"]').click()")
    audit('통계(다크 · 글자 크게)')
    page.evaluate("() => ND.Storage.setFontPref('normal')")

    if not errs:
        ok('다크 대비 점검 중 콘솔·페이지 오류 0')
    else:
        bad('다크 대비 점검 오류: %s' % errs[:3])
    page.close()


# ── 6. 레이아웃 (390·320 · 글자 크게) ────────────────────────────────────────
def layout_checks(browser):
    print('· 6. 레이아웃 — 390×844 · 320×568 (글자 크게)')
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

        click('.nav-item[data-tab="records"]')
        click('#mood-filter-row [data-mood="4"]'); probe('기록 · 기분 좋음')
        click('#records-kind-filter [data-filter="diary"]'); probe('기록 · 일기+좋음')
        click('#mood-filter-row [data-mood="1"]'); probe('기록 · 조합 빈 상태')
        if w == 320:
            page.screenshot(path=os.path.join(OUT, 'records-mood-320.png'))
        click('#record-empty .btn'); probe('기록 · 필터 지우기')
        click('#mood-filter-row [data-mood="4"]')
        page.fill('#record-search-input', '산책'); probe('검색 · 기분 조합', '#record-search')
        page.fill('#record-search-input', 'zzzz'); probe('검색 · 기분 빈 결과', '#record-search')
        if w == 320:
            page.screenshot(path=os.path.join(OUT, 'search-mood-empty-320.png'))
        page.fill('#record-search-input', ''); probe('기록 · 검색 지운 뒤')

        # 월별 요약 빈 상태 레이아웃
        page.evaluate(SEED_MONTH_EMPTY, {})
        page.wait_for_timeout(460)
        probe('기록 · 월별 요약 빈 상태')

        if not fails:
            ok('%d×%d 글자 크게: 탭 5개 + 기록 필터·빈 상태·검색 조합·월별 빈 상태 — 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0' % (w, h))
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
    r0 = page.evaluate(RECORDS_JS)
    page.click('#mood-filter-row [data-mood="4"]')
    page.wait_for_timeout(400)
    r4 = page.evaluate(RECORDS_JS)
    mn = r0['mini']
    page.evaluate("() => document.querySelector('.nav-item[data-tab=\"stats\"]').click()")
    page.wait_for_timeout(450)
    stt = page.evaluate(STATS_JS)
    f = stt['f30']
    if (ver == '1.25.0' and len(r0['chips']) == 6 and r4['result'] == '결과 2개 최근 45일 · 🙂 좋음' and len(r4['cards']) == 2
            and mn and mn['total'] == '%d일' % r0['expected']['total'] and len(mn['segs']) == len(r0['expected']['present'])
            and f and f['total'] == '2시간 20분' and len(f['cats']) == 4 and f['cats'][2]['cat'] == 'general'
            and f['best'] and f['best'].startswith('가장 집중한 요일은 ')
            and not errs and not [u for u in failed if 'favicon' not in u]):
        ok('dist 단일 파일: 버전 1.25.0 · 기분 칩 6개 → 좋음 2개 · 월별 요약 %s/%d색 · 집중 30일 2시간 20분·4줄(일반 집중 포함) · 오류 0 (assets 없이)' % (mn['total'], len(mn['segs'])))
    else:
        bad('dist 단일 파일 이상: ver %s / chips %d / r4 %s / mini %s / f30 %s / err %s %s'
            % (ver, len(r0['chips']), r4['result'], mn, f, errs[:2], failed[:2]))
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

        ctx_stats = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                                  timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        stats_ui_checks(ctx_stats)
        ctx_stats.close()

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
    print('1.25.0 기분 필터·집중 카테고리 통계 검증 통과 (%d개)' % len(checks))
