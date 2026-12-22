#!/usr/bin/env python3
"""NOAH Daily 1.34.0 신규 검증: 기록 탭 월 이동(지난달 기분 요약) · 집중 30일 카테고리 필터.

확인 항목
  · 정적: 버전 1.34.0 · sw 캐시 noah-daily-v1.34.0-1 · schemaVersion 2 유지 · 상태 구조·DEFAULT_SETTINGS 그대로(새 저장 필드 0) ·
    logic(focusCatSessions · moodMonthBounds · shiftMonthKey · focusCatOf · moodMonthStats 월 인자) ·
    app(월 이동 ‹ › 44px · 월 이름 · 지난달 요약 · 빈 달 안내 · 이번 달 보기 · 카테고리 필터 fc-row 버튼 44px · 선택 칩 ✕ ·
    결과 안내 · 전체 복귀 · 빈 상태) · css(px font-size 규칙 전부 html[data-font="large"] ×1.125 짝 · 1.34.0 규칙) ·
    docs 2개 · README · dist 1.34.0/data URI 93/2,900KB 미만
  · 로직: moodMonthStats(연·월 지정 · 생략=이번 달 · 빈 달 · 상태 불변) · moodMonthBounds(가장 이른 달·빈 상태) ·
    shiftMonthKey(연 넘김·잘못된 값 null) · focusCatSessions(focusRangeStats와 같은 카테고리 판정·30일 창·최신순·일반 집중·
    빈 카테고리·기간 지정·상태 불변) · focusRangeStats 기존 수치 그대로
  · 화면(390×844):
    - 기록 탭: 이번 달 제목·월 이름·이전/다음 화살표 44px·aria-label·다음 달 비활성 · 이전 달(지난달) 요약(기록 일수·
      가장 많은 기분·색 분포 막대·범례·aria) · 기록 없는 달 빈 안내 + 「이번 달 보기」 · 가장 이른 달에서 이전 달 비활성 ·
      다음 달 이동·「이번 달 보기」 복귀 · 이번 달에서 다음 달 이동 무시 · 기록 0에서 두 화살표 비활성 · 아래 타임라인·기존 카드 불변
    - 통계 탭: 카테고리 분포 줄이 44px 버튼(aria-pressed) · 누르면 최근 기록이 그 카테고리 30일 세션만 · 선택 칩 ✕ 44px·
      결과 안내(개수·시간) · 「전체」 복귀 · 다시 누르면 해제 · 일반 집중(할 일 없음+지운 할 일) · 30일 밖 세션 제외 ·
      기록 없는 카테고리 빈 상태 + 「전체 기록 보기」 · 최근 30일 기록이 없으면 필터 미적용
    - 다크 모드 대비: 기록(현재 달·지난달·빈 달·글자 크게) · 통계(기본·카테고리 선택·빈 필터·글자 크게) — 글자·테두리 4.5:1 미만 0
    - 레이아웃(390·320, 글자 크게): 탭 5개 + 기록 월 이동·지난달·빈 달 + 통계 카테고리 필터·빈 필터 — 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0
    - 스크린샷: .tmp/v1260test/month-nav-390.png · month-prev-390.png · month-empty-390.png · focus-cat-filter-390.png ·
      focus-cat-empty-390.png · month-nav-390-large.png · month-empty-320.png · month-nav-current-320.png ·
      focus-cat-work-320.png · focus-cat-empty-320.png
  · dist 단일 파일(assets 없이): 1.34.0 실행 · 월 이동 지난달 요약 · 카테고리 필터 · 오류 0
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
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v1260test')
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


# ── 시드: 기록 탭 월 이동 · 집중 카테고리 필터 ───────────────────────────────
SEED_UI = r"""(opts) => {
  const L = ND.Logic, T = L.todayKey();
  const cur = T.slice(0, 7);
  const pm = L.shiftMonthKey(cur, -1), pm2 = L.shiftMonthKey(cur, -2), pm3 = L.shiftMonthKey(cur, -3);
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.settings.mode = 'light'; st.settings.accent = 'peach';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  const D = (n) => L.addDays(T, -n);
  /* 이번 달 기분: 5종 모두 (7일) */
  L.setMood(st, T, 5); L.setNote(st, T, '아침 산책과 커피');
  L.setMood(st, D(1), 4); L.setNote(st, D(1), '퇴근길 산책');
  L.setMood(st, D(2), 4); L.setNote(st, D(2), '책 읽기');
  L.setMood(st, D(3), 3); L.setNote(st, D(3), '산책은 쉬었어요');
  L.setMood(st, D(4), 2); L.setNote(st, D(4), '비 오는 날');
  L.setMood(st, D(6), 5);
  L.setMood(st, D(8), 1);
  L.setNote(st, D(10), '일기만 있는 날');
  /* 지난달 기분 3일: 나쁨 2 · 좋음 1 */
  L.setMood(st, pm + '-03', 2); L.setNote(st, pm + '-03', '비 오는 날');
  L.setMood(st, pm + '-12', 2);
  L.setMood(st, pm + '-20', 4); L.setNote(st, pm + '-20', '산책');
  /* 두 달 전은 비어 있고, 세 달 전에 보통 1일 → 이동 범위의 첫 달 */
  L.setMood(st, pm3 + '-15', 3);
  /* 할 일: 오늘 완료 · D(2) 미완료 · D(3) 완료 */
  const t1 = L.saveTask(st, {title: '보고서 쓰기', date: T, category: 'work'}).task;
  L.toggleTask(st, L.tasksForDate(st, T).find(x => x.id === t1.id));
  L.saveTask(st, {title: '책상 정리', date: D(2), category: 'home'});
  const t3 = L.saveTask(st, {title: '물 마시기', date: D(3), category: 'health'}).task;
  L.toggleTask(st, L.tasksForDate(st, D(3)).find(x => x.id === t3.id));
  const tHome = L.saveTask(st, {title: '집 정리', date: D(29), category: 'home'}).task;
  /* 집중 기록: 최근 30일 — work 55(2회) · home 40(1회) · 일반 30(2회) · health 15(1회) = 140분 6회 5일 · D-30 work 50은 30일 밖 */
  L.addFocusLog(st, {date: T, minutes: 25, taskId: t1.id, taskTitle: '보고서 쓰기', at: T + 'T09:00:00+09:00'});
  L.addFocusLog(st, {date: D(1), minutes: 30, taskId: t1.id, taskTitle: '보고서 쓰기', at: D(1) + 'T09:00:00+09:00'});
  L.addFocusLog(st, {date: T, minutes: 15, taskId: t3.id, taskTitle: '물 마시기', at: T + 'T11:00:00+09:00'});
  L.addFocusLog(st, {date: D(7), minutes: 20, taskId: null, taskTitle: '', at: D(7) + 'T09:00:00+09:00'});
  L.addFocusLog(st, {date: D(8), minutes: 10, taskId: 'gone-task', taskTitle: '지운 할 일', at: D(8) + 'T09:00:00+09:00'});
  L.addFocusLog(st, {date: D(29), minutes: 40, taskId: tHome.id, taskTitle: '집 정리', at: D(29) + 'T09:00:00+09:00'});
  L.addFocusLog(st, {date: D(30), minutes: 50, taskId: t1.id, taskTitle: '보고서 쓰기', at: D(30) + 'T09:00:00+09:00'});
  ND.Storage.save(st); ND.App.setState(st);
  window.__seed = {T: T, cur: cur, pm: pm, pm2: pm2, pm3: pm3};
  const r = document.querySelector('.nav-item[data-tab="records"]'); if (r) r.click();
}"""

SEED_NO_MOOD = r"""(opts) => {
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
  const L = ND.Logic, T = L.todayKey(), cur = T.slice(0, 7);
  const D = n => L.addDays(T, -n);
  const pm = L.shiftMonthKey(cur, -1), pm2 = L.shiftMonthKey(cur, -2), pm3 = L.shiftMonthKey(cur, -3), pm4 = L.shiftMonthKey(cur, -4);
  const out = {version: ND.APP.version, schema: ND.APP.schemaVersion};
  out.stateKeys = Object.keys(ND.createState()).sort();
  out.settingsKeys = Object.keys(ND.createState().settings).sort();

  /* 1) moodMonthStats — 연·월 지정 / 생략=이번 달 / 빈 달 / 상태 불변 */
  const ms = ND.createState(); ms.onboarded = true;
  L.setMood(ms, T, 5); L.setMood(ms, D(1), 4);
  L.setMood(ms, pm + '-03', 2); L.setMood(ms, pm + '-12', 2); L.setMood(ms, pm + '-20', 4);
  L.setMood(ms, pm + '-25', 9); /* 잘못된 기분 값 */
  L.setMood(ms, pm3 + '-15', 3);
  L.setMood(ms, pm4 + '-05', 1);
  const beforeMs = JSON.stringify(ms);
  const yP = Number(pm.slice(0, 4)), mP = Number(pm.slice(5, 7)) - 1;
  const mp = L.moodMonthStats(ms, yP, mP);
  const mc = L.moodMonthStats(ms);
  const y2 = Number(pm2.slice(0, 4)), m2 = Number(pm2.slice(5, 7)) - 1;
  const me = L.moodMonthStats(ms, y2, m2);
  out.moodMutated = JSON.stringify(ms) !== beforeMs;
  out.prevMonth = {
    year: mp.year, month: mp.month, total: mp.total, avg: mp.average,
    top: mp.top ? {v: mp.top.value, label: mp.top.label, emoji: mp.top.emoji, short: mp.top.short, count: mp.top.count} : null,
    rows: mp.rows.map(r => ({v: r.value, c: r.count, r: r.ratio, color: r.color, short: r.short})),
    days: mp.days
  };
  out.curMonth = {year: mc.year, month: mc.month, total: mc.total, top: mc.top ? mc.top.value : null};
  out.emptyMonth = {total: me.total, top: me.top, rows: me.rows.length, ratio0: me.rows.every(r => r.ratio === 0)};

  /* 2) moodMonthBounds */
  const b1 = L.moodMonthBounds(ms);
  const b0 = L.moodMonthBounds(ND.createState());
  const bBad = (() => { const s = ND.createState(); s.logs[pm4 + '-07'] = {mood: 9}; return L.moodMonthBounds(s); })();
  const bBadMemo = (() => { const s = ND.createState(); s.logs[pm4 + '-07'] = {mood: 9}; s.logs[pm4 + '-08'] = {note: '기분 없음'}; return L.moodMonthBounds(s); })();
  const bWs = (() => { const s = ND.createState(); s.logs[pm4 + '-08'] = {note: '   '}; return L.moodMonthBounds(s); })();
  out.bounds = {cur: b1.current === cur, earliest: b1.earliest === pm4, earliestExpect: pm4};
  out.boundsEmpty = {cur: b0.current === cur, earliest: b0.earliest};
  out.boundsBad = {earliest: bBad.earliest};
  out.boundsBadMemo = {earliest: bBadMemo.earliest, pm4: pm4};
  out.boundsWs = {earliest: bWs.earliest};

  /* 3) shiftMonthKey */
  out.shift = {
    backJan: L.shiftMonthKey('2026-01', -1), fwdDec: L.shiftMonthKey('2026-12', 1),
    back3: L.shiftMonthKey('2026-11', -3), same: L.shiftMonthKey('2026-07', 0),
    zeroPad: L.shiftMonthKey('2026-10', 3), bad1: L.shiftMonthKey('2026-1', -1),
    bad2: L.shiftMonthKey('nope', 1), bad3: L.shiftMonthKey(null, 1)
  };

  /* 4) focusCatSessions — focusRangeStats와 같은 기준 */
  const fs = ND.createState(); fs.onboarded = true;
  const tW = L.saveTask(fs, {title: '일', date: T, category: 'work'}).task;
  const tH = L.saveTask(fs, {title: '건강', date: T, category: 'health'}).task;
  const tHome = L.saveTask(fs, {title: '집안', date: T, category: 'home'}).task;
  const tS = L.saveTask(fs, {title: '약속', date: T, category: 'social'}).task;
  L.addFocusLog(fs, {date: T, minutes: 25, taskId: tW.id, taskTitle: '일 A', at: T + 'T10:00:00+09:00'});
  L.addFocusLog(fs, {date: T, minutes: 15, taskId: tH.id, taskTitle: '건강 A', at: T + 'T11:00:00+09:00'});
  L.addFocusLog(fs, {date: D(1), minutes: 30, taskId: tW.id, taskTitle: '일 B', at: D(1) + 'T10:00:00+09:00'});
  L.addFocusLog(fs, {date: D(7), minutes: 20, taskId: null, taskTitle: '', at: D(7) + 'T10:00:00+09:00'});
  L.addFocusLog(fs, {date: D(8), minutes: 10, taskId: 'gone', taskTitle: '지운 일', at: D(8) + 'T10:00:00+09:00'});
  L.addFocusLog(fs, {date: D(29), minutes: 40, taskId: tHome.id, taskTitle: '집안', at: D(29) + 'T10:00:00+09:00'});
  L.addFocusLog(fs, {date: D(30), minutes: 50, taskId: tW.id, taskTitle: '일 옛날', at: D(30) + 'T10:00:00+09:00'});
  fs.focusLog.push({id: 'fl_zero', date: T, at: T + 'T12:00:00+09:00', taskId: null, taskTitle: '', minutes: 0, kind: 'focus'});
  fs.focusLog.push({id: 'fl_break', date: T, at: T + 'T12:30:00+09:00', taskId: null, taskTitle: '휴식', minutes: 5, kind: 'break'});
  const beforeFs = JSON.stringify(fs);
  const fr = L.focusRangeStats(fs, 30);
  const sess = {};
  for (const c of fr.categories) {
    const s = L.focusCatSessions(fs, c.id, 30);
    sess[c.id] = {catId: s.catId, label: s.label, icon: s.icon, total: s.totalCount, min: s.totalMinutes, has: s.hasData,
      titles: s.items.map(i => i.taskTitle), mins: s.items.map(i => i.minutes), dates: s.items.map(i => i.date)};
  }
  const h7 = L.focusCatSessions(fs, 'home', 7);
  const h1 = L.focusCatSessions(fs, 'work', 1);
  const soc = L.focusCatSessions(fs, 'social', 30);
  const gen = L.focusCatSessions(fs, 'general', 30);
  out.fsMutated = JSON.stringify(fs) !== beforeFs;
  out.focusCats = fr.categories.map(c => ({id: c.id, min: c.minutes, count: c.count}));
  out.sess = sess;
  out.sessHome7 = {total: h7.totalCount, min: h7.totalMinutes, has: h7.hasData};
  out.sessWork1 = {total: h1.totalCount, min: h1.totalMinutes, titles: h1.items.map(i => i.taskTitle)};
  out.sessSocial = {total: soc.totalCount, has: soc.hasData, label: soc.label, icon: soc.icon};
  out.sessGen = {total: gen.totalCount, min: gen.totalMinutes, label: gen.label, icon: gen.icon,
    titles: gen.items.map(i => i.taskTitle), dates: gen.items.map(i => i.date)};
  out.sessWindow = (() => { const s = L.focusCatSessions(fs, 'work', 30); return {from: s.from, to: s.to, days: s.days}; })();
  return out;
}"""

# ── 화면 JS: 기록 탭 월별 기분 요약 ─────────────────────────────────────────
MINI_JS = r"""() => {
  const q = (s) => document.querySelector(s);
  const txt = (el) => el ? el.textContent.replace(/\s+/g, ' ').trim() : null;
  const st = ND.App.getState();
  const cur = ND.Logic.todayKey().slice(0, 7);
  const shown = ND.App.ui.moodMonth || cur;
  const y = Number(shown.slice(0, 4)), m = Number(shown.slice(5, 7)) - 1;
  const md = ND.Logic.moodMonthStats(st, y, m);
  const b = ND.Logic.moodMonthBounds(st);
  const prev = q('#month-mood-mini [data-act="mood-month-prev"]');
  const next = q('#month-mood-mini [data-act="mood-month-next"]');
  const cta = q('#month-mood-mini .month-mood__cta');
  const nav = q('#month-mood-mini .month-mood__nav');
  const box = (el) => el ? {h: Math.round(el.getBoundingClientRect().height), w: Math.round(el.getBoundingClientRect().width),
    aria: el.getAttribute('aria-label'), dis: !!el.disabled} : null;
  return {
    title: txt(q('#month-mood-mini .section-head h2')),
    month: txt(q('#month-mood-month')),
    navAria: nav ? nav.getAttribute('aria-label') : null,
    navRole: nav ? nav.getAttribute('role') : null,
    monthLive: q('#month-mood-month') ? q('#month-mood-month').getAttribute('aria-live') : null,
    monthNowrap: q('#month-mood-month') ? getComputedStyle(q('#month-mood-month')).whiteSpace : null,
    prev: box(prev), next: box(next),
    empty: q('#month-mood-mini .month-mood') ? q('#month-mood-mini .month-mood').classList.contains('is-empty') : null,
    emptyCard: !!q('#month-mood-empty'),
    emptyTitle: txt(q('#month-mood-mini .month-mood__empty-title')),
    emptyDesc: txt(q('#month-mood-mini .month-mood__empty-desc')),
    cta: cta ? {t: txt(cta), act: cta.getAttribute('data-act'), h: Math.round(cta.getBoundingClientRect().height), key: cta.getAttribute('data-key')} : null,
    total: txt(q('#month-mood-total')), top: txt(q('#month-mood-top')),
    segs: Array.from(document.querySelectorAll('#month-mood-stack .month-mood__seg')).map(s => ({v: s.getAttribute('data-mood'), w: s.style.width, bg: s.style.background})),
    legend: Array.from(document.querySelectorAll('#month-mood-legend .month-mood__legend-item')).map(x => ({v: x.getAttribute('data-mood'), t: x.textContent.trim()})),
    aria: q('#month-mood-stack') ? q('#month-mood-stack').getAttribute('aria-label') : null,
    expected: {
      y: md.year, m: md.month, total: md.total, label: md.year + '년 ' + (md.month + 1) + '월',
      top: md.top ? {label: md.top.label, emoji: md.top.emoji, count: md.top.count, short: md.top.short, value: md.top.value} : null,
      present: md.rows.filter(r => r.count > 0).map(r => ({v: r.value, short: r.short, count: r.count, ratio: r.ratio, color: r.color}))
    },
    bounds: {cur: b.current, earliest: b.earliest},
    uiMonth: ND.App.ui.moodMonth,
    activeAct: document.activeElement ? document.activeElement.getAttribute('data-act') : null,
    result: q('#record-result') ? q('#record-result').innerText.replace(/\s+/g, ' ').trim() : null,
    cards: document.querySelectorAll('.timeline .record-card').length,
    expDates: (() => { let n = 0; for (let i = 0; i < 45; i++) if (ND.Logic.dayInfo(st, ND.Logic.addDays(ND.Logic.todayKey(), -i)).hasContent) n++; return n; })(),
    stateHasUi: JSON.stringify(st).indexOf('moodMonth') >= 0 || JSON.stringify(st).indexOf('focusCat') >= 0,
    stateKeys: Object.keys(st).sort()
  };
}"""

# ── 화면 JS: 통계 탭 카테고리 필터 ──────────────────────────────────────────
CAT_JS = r"""() => {
  const q = (s) => document.querySelector(s);
  const txt = (el) => el ? el.textContent.replace(/\s+/g, ' ').trim() : null;
  const st = ND.App.getState();
  const s30 = ND.Logic.focusRangeStats(st, 30);
  const rows = Array.from(document.querySelectorAll('#focus-30-cats .fc-row'));
  const bar = q('#focus-cat-bar');
  const chip = q('.focus-cat-chip.is-active');
  const allBtn = q('#focus-cat-bar [data-act="focus-cat-reset"]');
  const clearBtn = q('#focus-cat-bar [data-act="focus-cat-clear"]');
  const empty = q('#focus-cat-empty');
  return {
    f30: !!q('#focus-30'),
    cats: rows.map(r => ({
      tag: r.tagName, cat: r.getAttribute('data-cat'), min: r.getAttribute('data-min'),
      act: r.getAttribute('data-act'), pressed: r.getAttribute('aria-pressed'), on: r.classList.contains('is-active'),
      aria: r.getAttribute('aria-label'), h: Math.round(r.getBoundingClientRect().height),
      name: txt(r.querySelector('.fc-row__name')), val: r.querySelector('.fc-row__val').innerText.replace(/\s+/g, ' ').trim(),
      w: r.querySelector('.fc-row__bar i').style.width
    })),
    expect: s30.categories.map(c => ({id: c.id, label: c.label, icon: c.icon, min: c.minutes, count: c.count, p: Math.round(c.ratio * 100)})),
    has30: s30.hasData,
    bar: bar ? txt(bar) : null,
    barAria: bar ? bar.getAttribute('aria-label') : null,
    result: txt(q('#focus-cat-result')),
    chip: chip ? {t: txt(chip), h: Math.round(chip.getBoundingClientRect().height), aria: chip.getAttribute('aria-label')} : null,
    clearH: clearBtn ? Math.round(clearBtn.getBoundingClientRect().height) : 0,
    clearAria: clearBtn ? clearBtn.getAttribute('aria-label') : null,
    allT: allBtn ? txt(allBtn) : null,
    allH: allBtn ? Math.round(allBtn.getBoundingClientRect().height) : 0,
    recentHead: txt(q('.fl-recent__head')),
    items: Array.from(document.querySelectorAll('.fl-list .fl-item')).map(x => ({
      t: x.innerText.replace(/\s+/g, ' ').trim(), cat: x.getAttribute('data-cat'),
      task: x.querySelector('.fl-item__task').textContent.trim(), min: x.querySelector('.fl-item__min').textContent.replace(/\s+/g, ' ').trim()
    })),
    empty: empty ? {
      title: txt(empty.querySelector('.empty__title')), desc: txt(empty.querySelector('.empty__desc')),
      btnT: txt(empty.querySelector('.btn')), btnAct: empty.querySelector('.btn').getAttribute('data-act'),
      btnH: Math.round(empty.querySelector('.btn').getBoundingClientRect().height)
    } : null,
    f30Empty: txt(q('#focus-30-empty')),
    logEmptyCard: !!q('.focus-log-empty'),
    uiCat: ND.App.ui.focusCat,
    activeAct: document.activeElement ? document.activeElement.getAttribute('data-act') : null,
    stateHasUi: JSON.stringify(st).indexOf('focusCat') >= 0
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

    if "version: '1.34.0'" in data:
        ok('앱 버전 1.34.0')
    else:
        bad('data.js 버전이 1.34.0이 아님')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.34.0-1':
        ok('서비스워커 캐시 noah-daily-v1.34.0-1')
    else:
        bad('서비스워커 캐시 이상: %s' % (m.group(1) if m else '없음'))
    if ('schemaVersion: 2' in data and "storageKey: 'noah-daily.state.v1'" in data
            and "backupKey: 'noah-daily.backup.v1'" in data and "backupMetaKey: 'noah-daily.backup-meta.v1'" in data
            and "fontKey: 'noah-daily.font.v1'" in data):
        ok('data.js: schemaVersion 2·기존 저장 키 그대로 (새 저장 필드 0)')
    else:
        bad('data.js 저장 키/스키마 이상')
    if 'moodMonth' not in data and 'focusCat' not in data and 'moodMonthBounds' not in data:
        ok('data.js: 1.34.0에서 기본 상태·설정 필드 추가 없음')
    else:
        bad('data.js 에 1.34.0 저장 필드가 생김')

    lg_need = ['focusCatSessions: function', 'moodMonthBounds: function', 'shiftMonthKey: function',
               'function focusCatOf', "catLabel = '일반 집중'", 'moodMonthStats: function', 'focusRangeStats: function',
               'it.kind && it.kind !== \'focus\'', 'moodOpt']
    miss = [x for x in lg_need if x not in logic]
    if not miss:
        ok('logic.js: focusCatSessions(카테고리별 최근 N일 세션) · moodMonthBounds · shiftMonthKey · focusCatOf · moodMonthStats 월 인자')
    else:
        bad('logic.js 누락: %s' % miss)
    if 'focusLogRecent: function' in logic and 'focusLogWeek: function' in logic and 'addFocusLog: function' in logic:
        ok('logic.js: 기존 focusLog API(추가·주간·최근) 그대로 유지')
    else:
        bad('logic.js 기존 집중 기록 API 변경')

    app_need = ["moodMonth: null", "focusCat: null", 'function moodMonthInfo', 'function monthMoodMiniHtml',
                'function focusCatFilter', 'function focusCatBarHtml', 'function focusCatEmptyHtml', 'function refocusAfter',
                'data-act="mood-month-prev"', 'data-act="mood-month-next"', 'data-act="mood-month-current"',
                'aria-label="이전 달"', 'aria-label="다음 달"', 'id="month-mood-month"', '월별 기분 요약', '이번 달 기분 요약',
                '에는 기분 기록이 없어요', '이번 달 보기', 'month-mood__nav', 'month-mood__arrow', 'month-mood__month',
                'fc-row fc-row--btn', 'data-act="focus-cat"', 'data-act="focus-cat-clear"', 'data-act="focus-cat-reset"',
                'id="focus-cat-bar"', 'id="focus-cat-result"', 'id="focus-cat-empty"', '전체 기록 보기', '기록 없음',
                'L.focusCatSessions(state, fcat.id, 30)', 'L.moodMonthStats(state, Number(info.sel.slice(0, 4))']
    miss = [x for x in app_need if x not in app]
    if not miss:
        ok('app.js: 월 이동(‹ › · 월 이름 · 지난달 요약 · 빈 달 · 이번 달 보기) · 집중 카테고리 필터(버튼 44px·선택 칩 ✕·결과·전체·빈 상태)')
    else:
        bad('app.js 1.34.0 누락: %s' % miss)

    # CSS: px font-size 규칙 전부 html[data-font="large"] ×1.125 짝
    css_no_large = '\n'.join(ln for ln in css.split('\n') if not ln.strip().startswith('html[data-font="large"]'))
    orig = re.findall(r'(?<![0-9.])font-size:\s*([0-9.]+)px', re.sub(r'/\*.*?\*/', '', css_no_large, flags=re.S))
    large = re.findall(r'font-size:\s*([0-9.]+)px', '\n'.join(
        ln for ln in css.split('\n') if ln.strip().startswith('html[data-font="large"]')))
    expect = sorted('%g' % round(float(v) * 1.125, 4) for v in orig)
    got = sorted('%g' % float(v) for v in large)
    if len(orig) >= 386 and expect == got:
        ok('style.css: px font-size %d개 규칙 전부 html[data-font="large"] ×1.125 짝(값 일치 %d개) — 1.34.0 새 규칙 1쌍 포함' % (len(orig), len(large)))
    else:
        bad('style.css 글자 크게 짝 이상: 원본 %d / 큰 %d / 차이 %s' % (len(orig), len(large), sorted(set(expect) ^ set(got))[:6]))
    css_need = ['1.26.0: 기록 탭 월 이동 기분 요약', '.month-mood__head { flex-wrap: wrap; row-gap: 6px; }',
                '.month-mood__nav { display: flex;', '.month-mood__arrow[disabled] {', '.month-mood__month { white-space: nowrap;',
                '.fc-row--btn { width: calc(100% + 12px);', '.fc-row--btn.is-active {', '.fc-row--btn.is-active .fc-row__name {',
                '.focus-cat-bar { display: flex;', '.focus-cat-chip { flex: 0 0 auto;', '.focus-cat-result { flex: 1 1 100%;',
                'html[data-font="large"] .focus-cat-result { font-size: 12.9375px; }', '.focus-cat-empty .empty__title { text-wrap: balance; }']
    miss = [x for x in css_need if x not in css]
    if not miss:
        ok('style.css: 1.34.0 규칙(월 이동 헤드 wrap·화살표 44px·비활성 · 카테고리 줄 버튼 44px·선택 강조 · 필터 칩 44px·결과 안내 · 빈 상태) + 크게 짝')
    else:
        bad('style.css 1.34.0 규칙 누락: %s' % miss)
    if ('1.25.0: 기록 탭 기분 필터' in css and '1.24.0: 글자 크기 선택' in css
            and 'html[data-mode="dark"] .mood-dist__row.is-zero { opacity: 0.88; }' in css):
        ok('style.css: 1.25.0 블록·1.24.0 글자 크게·1.23.0 다크 보정 그대로 유지')
    else:
        bad('style.css 기존 1.23.0/1.24.0/1.25.0 블록 유실')

    doc_path = os.path.join(ROOT, 'docs', 'v1.26.0.md')
    ref_path = os.path.join(ROOT, 'docs', 'v1.26.0-references.md')
    if os.path.exists(doc_path) and os.path.getsize(doc_path) >= 5000:
        dd = open(doc_path, encoding='utf-8').read()
        need_d = ['1.26.0', 'noah-daily-v1.26.0-1', '월 이동', '지난달', '빈 달', '카테고리 필터', 'focusCatSessions',
                  'moodMonthBounds', 'shiftMonthKey', 'moodMonthStats', 'schemaVersion 2', 'v1260test', '한계']
        if all(x in dd for x in need_d):
            ok('docs/v1.26.0.md: %.1fKB · 월 이동·지난달 요약·카테고리 필터·검증 절차·한계' % (os.path.getsize(doc_path) / 1024))
        else:
            bad('docs/v1.26.0.md 내용 부족: %s' % [x for x in need_d if x not in dd])
    else:
        bad('docs/v1.26.0.md 없음/작음')
    if os.path.exists(ref_path) and os.path.getsize(ref_path) >= 1000:
        dr = open(ref_path, encoding='utf-8').read()
        names = ['WAI', 'eBay', 'PatternFly', 'Material', 'Ipedis', 'FullSession']
        links = re.findall(r'https?://[^\s)]+', dr)
        if all(n in dr for n in names) and len(links) >= 5 and '레퍼런스' in dr:
            ok('docs/v1.26.0-references.md: 월 이동·필터 칩·드릴다운 사례 %d곳(%s) 링크' % (len(links), ', '.join(names)))
        else:
            bad('docs/v1.26.0-references.md 내용 부족 (links %d)' % len(links))
    else:
        bad('docs/v1.26.0-references.md 없음/작음')

    if ('1.34.0' in readme and 'docs/v1.26.0.md' in readme and 'v1.26.0-references.md' in readme
            and 'v1260test.py' in readme and 'verify_live_v1260.py' in readme
            and 'docs/v1.25.0.md' in readme and '월별 기분 요약' in readme and '카테고리 필터' in readme):
        ok('README.md: 1.34.0·월별 기분 요약·카테고리 필터·docs 링크·테스트 안내 반영 · 이전 문서 링크 유지')
    else:
        bad('README.md 1.34.0 반영 부족')

    if ("version: '1.34.0'" in dist and 'mood-month-prev' in dist and 'focus-cat-bar' in dist and 'focusCatSessions' in dist
            and 'moodMonthBounds' in dist and '1.25.0: 기록 탭 기분 필터' in dist and '1.24.0: 글자 크기 선택' in dist):
        ok('dist 단일 파일 1.34.0: 월 이동·카테고리 필터 코드·스타일 포함(1.25.0·1.24.0 기능 유지)')
    else:
        bad('dist 에 1.34.0 기능이 없음')
    dkb = os.path.getsize(dist_path) / 1024
    duri = len(re.findall(r'data:image/(?:webp|png|jpeg);base64,', dist))
    if duri == 93 and 2850 < dkb < 2900:
        ok('dist: %.1fKB (1.25.0 2,881.8KB 대비 %+.1fKB) · data URI %d개(새 이미지 0) · 2,900KB 미만' % (dkb, dkb - 2881.8, duri))
    else:
        bad('dist 용량/데이터URI 이상: %.1fKB · %d개' % (dkb, duri))
    if 'import-file' in index and 'js/logic.js' in index and 'js/app.js' in index:
        ok('index.html: 기존 스크립트 구성 그대로')


# ── 2. 로직 검증 ─────────────────────────────────────────────────────────────
def logic_checks(page):
    print('· 2. 로직 (moodMonthStats 월 인자 · moodMonthBounds · shiftMonthKey · focusCatSessions)')
    d = page.evaluate(LOGIC_JS)
    if d['version'] == '1.34.0' and d['schema'] == 2:
        ok('실행 중 앱 버전 1.34.0 · schemaVersion 2')
    else:
        bad('버전/스키마 이상: %s %s' % (d['version'], d['schema']))
    want_keys = ['achievements', 'app', 'createdAt', 'focusLog', 'goals', 'habitLog', 'habits', 'inventory', 'ledger', 'logs',
                 'meta', 'occurrences', 'onboarded', 'outfitPresets', 'profile', 'progress', 'roomPresets', 'routinePacks',
                 'schemaVersion', 'settings', 'tasks', 'updatedAt']
    want_settings = ['accent', 'animations', 'mode', 'notifications', 'showCompleted', 'sound', 'weekStart']
    if d['stateKeys'] == want_keys and d['settingsKeys'] == want_settings:
        ok('새 저장 필드 0: createState 최상위 %d개·settings %d개가 1.25.0과 같음' % (len(want_keys), len(want_settings)))
    else:
        bad('상태 구조가 달라짐: %s / %s' % (d['stateKeys'], d['settingsKeys']))

    pm = d['prevMonth']
    rows = {r['v']: r for r in pm['rows']}
    if (not d['moodMutated'] and pm['total'] == 3 and pm['top'] and pm['top']['v'] == 2 and pm['top']['label'] == '나쁨'
            and pm['top']['count'] == 2 and pm['top']['emoji'] == '🙁' and pm['top']['short'] == '나쁨'
            and rows[2]['c'] == 2 and abs(rows[2]['r'] - 2 / 3) < 1e-6 and rows[4]['c'] == 1 and abs(rows[4]['r'] - 1 / 3) < 1e-6
            and rows[5]['c'] == 0 and rows[5]['r'] == 0 and len(pm['rows']) == 5 and abs(pm['avg'] - 8 / 3) < 1e-6
            and pm['days'] in (28, 29, 30, 31) and pm['rows'][3]['color'] == '#B7A7C9' and pm['rows'][1]['color'] == '#8FC7A4'):
        ok('moodMonthStats(지난달): 기분 기록 3일 · 가장 많은 기분 🙁 나쁨 2회 · 나쁨 2/3·좋음 1/3 · 잘못된 값(9) 제외 · 평균 %.2f · 상태 불변' % pm['avg'])
    else:
        bad('moodMonthStats 지난달 이상: %s / mut %s' % (pm, d['moodMutated']))
    if d['curMonth']['total'] == 2 and d['curMonth']['top'] == 5:
        ok('moodMonthStats(생략=이번 달): 지난달 인자와 무관하게 이번 달 기분 2일 · 최고(5) — 기존 호출 그대로')
    else:
        bad('moodMonthStats 이번 달 기본값 이상: %s' % d['curMonth'])
    if d['emptyMonth']['total'] == 0 and d['emptyMonth']['top'] is None and d['emptyMonth']['rows'] == 5 and d['emptyMonth']['ratio0']:
        ok('moodMonthStats(기록 없는 달): total 0 · top null · 행 5개 · 비율 0')
    else:
        bad('moodMonthStats 빈 달 이상: %s' % d['emptyMonth'])
    if (d['bounds']['cur'] and d['bounds']['earliest'] and d['boundsEmpty']['cur'] and d['boundsEmpty']['earliest'] is None
            and d['boundsBad']['earliest'] is None and d['boundsBadMemo']['earliest'] == d['boundsBadMemo']['pm4']
            and d['boundsWs']['earliest'] is None):
        ok('moodMonthBounds: 이번 달 · 기분 기록이 있는 가장 이른 달(네 달 전) · 기록 0이면 earliest null · 잘못된 기분만 있으면 null · '
           '1.34.0: 잘못된 기분이라도 trim한 메모가 있으면 그 달 · 공백만 메모는 제외')
    else:
        bad('moodMonthBounds 이상: %s / %s / %s' % (d['bounds'], d['boundsEmpty'], d['boundsBad']))
    sh = d['shift']
    if (sh['backJan'] == '2025-12' and sh['fwdDec'] == '2027-01' and sh['back3'] == '2026-08' and sh['same'] == '2026-07'
            and sh['zeroPad'] == '2027-01' and sh['bad1'] is None and sh['bad2'] is None and sh['bad3'] is None):
        ok('shiftMonthKey: 해 넘김(2026-01→2025-12 · 2026-12→2027-01) · ±개월 · 0개월 · 잘못된 키 null')
    else:
        bad('shiftMonthKey 이상: %s' % sh)

    if (not d['fsMutated'] and d['focusCats'] == [
            {'id': 'work', 'min': 55, 'count': 2}, {'id': 'home', 'min': 40, 'count': 1},
            {'id': 'general', 'min': 30, 'count': 2}, {'id': 'health', 'min': 15, 'count': 1}]):
        ok('focusRangeStats(리팩터 후): 카테고리 분포 그대로 — 일·공부 55분·2회 → 집안일 40 → 일반 집중 30·2회 → 건강 15')
    else:
        bad('focusRangeStats 수치 변경: %s / mut %s' % (d['focusCats'], d['fsMutated']))
    s = d['sess']
    w = s.get('work', {})
    if (w.get('total') == 2 and w.get('min') == 55 and w.get('has') and w.get('titles') == ['일 A', '일 B']
            and w.get('mins') == [25, 30] and w.get('label') == '일·공부' and w.get('icon') == '📚'):
        ok('focusCatSessions(일·공부): 최근 30일 2개 세션 · 55분 · 최신순(오늘 25 → 어제 30) · D-30 세션 제외')
    else:
        bad('focusCatSessions work 이상: %s' % w)
    g = s.get('general', {})
    if (g.get('total') == 2 and g.get('min') == 30 and g.get('label') == '일반 집중' and g.get('icon') == '🎯'
            and g.get('titles') == ['', '지운 일'] and g.get('dates') and g['dates'][0] > g['dates'][1]):
        ok('focusCatSessions(일반 집중): 할 일 없음 20분 + 지운 할 일 10분 = 2개 30분 · 최신순 · 🎯 일반 집중')
    else:
        bad('focusCatSessions general 이상: %s' % g)
    h = s.get('home', {}); he = s.get('health', {})
    if (h.get('total') == 1 and h.get('min') == 40 and h.get('titles') == ['집안'] and h.get('label') == '집안일'
            and he.get('total') == 1 and he.get('min') == 15 and he.get('titles') == ['건강 A'] and he.get('label') == '건강'):
        ok('focusCatSessions(집안일·건강): 각 1개 세션 40분·15분 · focusRangeStats 카테고리 숫자와 일치')
    else:
        bad('focusCatSessions home/health 이상: %s / %s' % (h, he))
    if d['sessHome7'] == {'total': 0, 'min': 0, 'has': False} and d['sessWork1'] == {'total': 1, 'min': 25, 'titles': ['일 A']}:
        ok('focusCatSessions 기간 지정: 최근 7일 집안일 0개(40분은 D-29) · 최근 1일 일·공부 1개 25분')
    else:
        bad('focusCatSessions 기간 이상: %s / %s' % (d['sessHome7'], d['sessWork1']))
    if (d['sessSocial']['total'] == 0 and not d['sessSocial']['has'] and d['sessSocial']['label'] == '약속'
            and d['sessSocial']['icon'] == '💌' and d['sessGen']['total'] == 2):
        ok('focusCatSessions(기록 없는 카테고리): 약속 0개 · hasData false · 라벨/아이콘 유지(빈 상태용)')
    else:
        bad('focusCatSessions 빈 카테고리 이상: %s / %s' % (d['sessSocial'], d['sessGen']))
    if d['sessWindow']['days'] == 30 and d['sessWindow']['from'] and d['sessWindow']['to']:
        ok('focusCatSessions 창: 최근 30일 %s ~ %s' % (d['sessWindow']['from'], d['sessWindow']['to']))
    else:
        bad('focusCatSessions 창 이상: %s' % d['sessWindow'])


# ── 3. 화면 검증: 기록 탭 월 이동 ────────────────────────────────────────────
def records_ui_checks(ctx):
    print('· 3. 화면 — 기록 탭 월 이동 · 지난달 기분 요약 · 빈 달')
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

    r0 = page.evaluate(MINI_JS)
    ex0 = r0['expected']
    if (r0['title'] == '이번 달 기분 요약' and r0['month'] == ex0['label'] and r0['navRole'] == 'group'
            and r0['navAria'] == '월 이동' and r0['monthLive'] == 'polite' and r0['monthNowrap'] == 'nowrap'
            and r0['prev'] and r0['next'] and r0['prev']['h'] >= 44 and r0['prev']['w'] >= 44
            and r0['next']['h'] >= 44 and r0['next']['w'] >= 44
            and r0['prev']['aria'] == '이전 달' and r0['next']['aria'] == '다음 달'
            and not r0['prev']['dis'] and r0['next']['dis'] and r0['uiMonth'] is None):
        ok('기록 탭 월 이동 헤더: 「이번 달 기분 요약」 · %s · ‹ › 44px · aria-label(이전 달/다음 달) · 다음 달 비활성 · 월 이름 nowrap' % r0['month'])
    else:
        bad('월 이동 헤더 이상: %s' % {k: r0[k] for k in ('title', 'month', 'prev', 'next', 'navAria', 'monthNowrap', 'uiMonth')})
    if (r0['total'] == '%d일' % ex0['total'] and ex0['total'] == 7 and r0['top'] and (ex0['top']['emoji'] + ' ' + ex0['top']['label']) in r0['top']
            and ex0['top']['count'] == 2 and len(r0['segs']) == 5 and r0['aria'].startswith('이번 달 기분 분포: ')):
        ok('이번 달 요약 그대로: 기분 기록 7일 · 가장 많은 기분 %s · 색 분포 막대 5색 · aria 「이번 달 기분 분포: …」' % r0['top'])
    else:
        bad('이번 달 요약 이상: %s / %s' % (r0['total'], ex0))
    if r0['cards'] == r0['expDates'] and r0['result'] == '결과 %d개 최근 45일' % r0['expDates']:
        ok('기록 탭 아래 타임라인·결과 줄 그대로: 결과 %d개 · 최근 45일 (이번 달 기준)' % r0['cards'])
    else:
        bad('타임라인 이상: cards %d / expect %d / result %s' % (r0['cards'], r0['expDates'], r0['result']))
    page.evaluate("() => { const el = document.getElementById('month-mood-mini'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 90); }")
    page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(OUT, 'month-nav-390.png'))
    sy0 = page.evaluate('() => window.scrollY')

    # 이전 달로 이동
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(420)
    r1 = page.evaluate(MINI_JS)
    ex1 = r1['expected']
    w1 = [float(s['w'].replace('%', '')) for s in r1['segs']]
    if (r1['month'] == ex1['label'] and ex1['total'] == 3 and r1['title'] == '월별 기분 요약' and r1['uiMonth'] == sd['pm']
            and not r1['prev']['dis'] and not r1['next']['dis']):
        ok('‹ 이전 달: %s · 제목 「월별 기분 요약」 · 이전/다음 달 모두 가능' % r1['month'])
    else:
        bad('이전 달 이동 이상: %s / %s / ui %s' % (r1['title'], r1['month'], r1['uiMonth']))
    if (r1['total'] == '3일' and r1['top'] and '🙁 나쁨' in r1['top'] and '2회' in r1['top']
            and ex1['top']['label'] == '나쁨' and ex1['top']['count'] == 2):
        ok('지난달 요약: 기분 기록 3일 · 가장 많은 기분 🙁 나쁨 2회')
    else:
        bad('지난달 요약 수치 이상: %s / %s' % (r1['total'], r1['top']))
    seg_ok = (len(r1['segs']) == len(ex1['present']) == 2
              and [s['v'] for s in r1['segs']] == [str(p['v']) for p in ex1['present']]
              and all(abs(w - p['ratio'] * 100) < 0.02 for w, p in zip(w1, ex1['present']))
              and abs(sum(w1) - 100) < 0.05
              and all(s['bg'] == hex_rgb(p['color']) for s, p in zip(r1['segs'], ex1['present']))
              and len(r1['legend']) == 2
              and all(('%s %d' % (p['short'], p['count'])) in l['t'] for l, p in zip(r1['legend'], ex1['present']))
              and r1['aria'] == '%s 기분 분포: 좋음 1일, 나쁨 2일' % r1['month']
              and r1['cta'] and r1['cta']['t'] == '이번 달 보기' and r1['cta']['act'] == 'mood-month-current' and r1['cta']['h'] >= 44)
    if seg_ok:
        ok('지난달 색 분포 막대·범례·aria: 좋음 1(33.33%%)·나쁨 2(66.67%%) · 너비 합 %.2f%% · 「%s」 · 「이번 달 보기」 44px' % (sum(w1), r1['aria']))
    else:
        bad('지난달 분포 이상: %s / %s / cta %s' % (r1['segs'], r1['legend'], r1['cta']))
    # 1.34.0: 과거 달을 보는 동안에는 하루 기록도 그 달만 (지난달 기분 3일 + D-29 할 일 1일 = 카드 4개)
    if r1['cards'] == 4 and r1['result'] == '결과 4개 %s' % r1['month']:
        ok('1.34.0: 월을 바꾸면 아래 하루 기록도 그 달만 — %s (이번 달은 최근 45일 그대로)' % r1['result'])
    else:
        bad('월 이동 뒤 타임라인 이상: cards %d / %s (지난달 4개 · 「결과 4개 %s」 기대)' % (r1['cards'], r1['result'], r1['month']))
    if r1['activeAct'] == 'mood-month-prev' and abs(page.evaluate('() => window.scrollY') - sy0) <= 4:
        ok('월 이동 뒤 초점은 ‹ 버튼에 유지 · 스크롤 위치 유지 (%d)' % sy0)
    else:
        bad('월 이동 뒤 초점/스크롤 이상: act %s / scroll %s vs %s' % (r1['activeAct'], page.evaluate('() => window.scrollY'), sy0))
    page.screenshot(path=os.path.join(OUT, 'month-prev-390.png'))

    # 두 달 전: 기록 없는 달
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(420)
    r2 = page.evaluate(MINI_JS)
    ex2 = r2['expected']
    if (r2['month'] == ex2['label'] and r2['uiMonth'] == sd['pm2'] and r2['empty'] and r2['emptyCard'] and ex2['total'] == 0
            and r2['emptyTitle'] == '%s에는 기분 기록이 없어요' % r2['month'] and '이 달 지난날에 기분이나 메모를 남길 수 있어요.' in (r2['emptyDesc'] or '')
            and r2['cta'] and r2['cta']['t'] == '이번 달 보기' and r2['cta']['act'] == 'mood-month-current' and r2['cta']['h'] >= 44
            and not r2['total'] and not r2['segs']
            and not r2['prev']['dis'] and not r2['next']['dis']):
        ok('기록 없는 달(두 달 전): 「%s에는 기분 기록이 없어요」 · 안내 · 「이번 달 보기」 44px · 이전/다음 달 이동 가능' % r2['month'])
    else:
        bad('빈 달 이상: %s / %s' % ({k: r2[k] for k in ('month', 'empty', 'emptyCard', 'emptyTitle', 'emptyDesc', 'cta', 'total')}, ex2))
    page.screenshot(path=os.path.join(OUT, 'month-empty-390.png'))

    # 세 달 전: 가장 이른 달 → 이전 달 비활성
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(420)
    r3 = page.evaluate(MINI_JS)
    ex3 = r3['expected']
    if (r3['month'] == ex3['label'] and r3['uiMonth'] == sd['pm3'] and ex3['total'] == 1 and r3['total'] == '1일'
            and r3['top'] and '😐 보통' in r3['top'] and r3['prev']['dis'] and not r3['next']['dis']
            and r3['cta'] and r3['cta']['act'] == 'mood-month-current'):
        ok('가장 이른 달(세 달 전): 기분 기록 1일 · 😐 보통 1회 · 이전 달 버튼 비활성(더 이전 기록 없음) · 「이번 달 보기」')
    else:
        bad('가장 이른 달 이상: %s / prev %s / next %s / total %s / top %s' % (r3['month'], r3['prev'], r3['next'], r3['total'], r3['top']))

    # 「이번 달 보기」 → 이번 달 복귀
    page.click('#month-mood-mini [data-act="mood-month-current"]')
    page.wait_for_timeout(420)
    r4 = page.evaluate(MINI_JS)
    if (r4['month'] == r0['month'] and r4['title'] == '이번 달 기분 요약' and r4['uiMonth'] is None
            and r4['next']['dis'] and not r4['prev']['dis'] and r4['total'] == r0['total']):
        ok('「이번 달 보기」: 이번 달로 복귀 · 제목 「이번 달 기분 요약」 · 다음 달 비활성 · 기록 %s' % r4['total'])
    else:
        bad('이번 달 복귀 이상: %s / %s / ui %s' % (r4['title'], r4['month'], r4['uiMonth']))

    # 다음 달 이동: 지난달 → 이번 달 / 이번 달에서 다음 달 이동 무시
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(380)
    page.click('#month-mood-mini [data-act="mood-month-next"]')
    page.wait_for_timeout(420)
    r5 = page.evaluate(MINI_JS)
    if r5['month'] == r0['month'] and r5['uiMonth'] is None and r5['next']['dis']:
        ok('› 다음 달: 지난달 → 이번 달 복귀 · 다음 달 버튼 다시 비활성')
    else:
        bad('다음 달 이동 이상: %s / ui %s' % (r5['month'], r5['uiMonth']))
    page.evaluate("() => ND.App.actions['mood-month-next']()")
    page.wait_for_timeout(300)
    r6 = page.evaluate(MINI_JS)
    if r6['month'] == r0['month'] and r6['uiMonth'] is None:
        ok('이번 달에서 다음 달 이동은 일어나지 않음(이번 달을 넘지 않음)')
    else:
        bad('이번 달을 넘어감: %s / ui %s' % (r6['month'], r6['uiMonth']))

    if (not r0['stateHasUi'] and r0['stateKeys'] == ['achievements', 'app', 'createdAt', 'focusLog', 'goals', 'habitLog', 'habits', 'inventory', 'ledger', 'logs',
                                                      'meta', 'occurrences', 'onboarded', 'outfitPresets', 'profile', 'progress', 'roomPresets', 'routinePacks',
                                                      'schemaVersion', 'settings', 'tasks', 'updatedAt']):
        ok('보고 있는 달은 UI 상태로만 동작 — state 저장 문자열에 moodMonth 없음')
    else:
        bad('moodMonth 가 state 저장에 들어감')

    # 기분 기록 0 (이번 달·과거 모두) → 화살표 둘 다 비활성 · 기존 빈 안내/CTA 유지
    page.evaluate(SEED_NO_MOOD, {})
    page.wait_for_timeout(480)
    rn = page.evaluate(MINI_JS)
    if (rn['month'] == rn['expected']['label'] and rn['title'] == '이번 달 기분 요약' and rn['empty']
            and rn['emptyTitle'] == '이번 달 기분 기록이 아직 없어요' and rn['prev']['dis'] and rn['next']['dis']
            and rn['cta'] and rn['cta']['t'] == '오늘 기분 남기기' and rn['cta']['act'] == 'diary-open' and rn['cta']['h'] >= 44):
        ok('기분 기록이 하나도 없을 때: 이번 달 빈 안내·「오늘 기분 남기기」 44px 유지 · ‹ › 둘 다 비활성')
    else:
        bad('기분 기록 0 상태 이상: %s' % {k: rn[k] for k in ('title', 'month', 'empty', 'emptyTitle', 'cta', 'prev', 'next')})

    if not errs and not [u for u in failed if 'favicon' not in u]:
        ok('기록 탭 월 이동 흐름 콘솔·페이지·요청 오류 0')
    else:
        bad('기록 탭 월 이동 흐름 오류: %s %s' % (errs[:2], failed[:2]))
    page.close()


# ── 4. 화면 검증: 통계 탭 집중 카테고리 필터 ────────────────────────────────
def stats_ui_checks(ctx):
    print('· 4. 화면 — 통계 탭 집중 30일 카테고리 필터 · 선택 칩 · 빈 상태')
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

    c0 = page.evaluate(CAT_JS)
    ex = {c['id']: c for c in c0['expect']}
    if (c0['f30'] and len(c0['cats']) == 4 and all(c['tag'] == 'BUTTON' and c['act'] == 'focus-cat' and c['h'] >= 44
                                                and c['pressed'] == 'false' and not c['on'] for c in c0['cats'])
            and [c['cat'] for c in c0['cats']] == ['work', 'home', 'general', 'health']
            and all(c['aria'] and '기록 거르기' in c['aria'] for c in c0['cats'])
            and not c0['bar'] and c0['recentHead'].endswith('최근 7개') and len(c0['items']) == 7):
        ok('카테고리 분포 4줄이 44px 버튼: 일·공부·집안일·일반 집중·건강 · aria-pressed false · aria-label 「…, 기록 거르기」 · 최근 기록 7개')
    else:
        bad('카테고리 버튼 이상: %s / %s' % (c0['cats'], c0['recentHead']))
    if (c0['cats'][0]['aria'] == '일·공부 55분 · 2회, 기록 거르기' and c0['cats'][2]['aria'] == '일반 집중 30분 · 2회, 기록 거르기'
            and c0['cats'][0]['name'] == '📚 일·공부' and c0['cats'][2]['name'] == '🎯 일반 집중' and c0['cats'][0]['w'] == '39%'):
        ok('카테고리 줄 내용 유지: 📚 일·공부 55분 39%·2회 … 🎯 일반 집중 30분 21%·2회 · 일반 집중 aria 중복 없음')
    else:
        bad('카테고리 줄 내용 이상: %s / %s' % (c0['cats'][0], c0['cats'][2]))

    page.evaluate("() => { const el = document.getElementById('focus-30'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 90); }")
    page.wait_for_timeout(250)
    sy0 = page.evaluate('() => window.scrollY')

    # 일·공부 선택
    page.click('#focus-30-cats [data-cat="work"]')
    page.wait_for_timeout(420)
    c1 = page.evaluate(CAT_JS)
    if (c1['uiCat'] == 'work' and c1['cats'][0]['pressed'] == 'true' and c1['cats'][0]['on']
            and [c['pressed'] for c in c1['cats']] == ['true', 'false', 'false', 'false']
            and c1['chip'] and '📚 일·공부' in c1['chip']['t'] and '✕' in c1['chip']['t'] and c1['chip']['h'] >= 44
            and c1['chip']['aria'] == '카테고리 필터 일·공부 해제' and c1['allT'] == '전체' and c1['allH'] >= 44
            and c1['result'] == '최근 30일 · 일·공부 2개 세션 · 55분'
            and c1['recentHead'].endswith('일·공부 2개')):
        ok('📚 일·공부 선택: 선택 칩 「📚 일·공부 ✕」 44px(aria 해제) · 「전체」 44px · 결과 「최근 30일 · 일·공부 2개 세션 · 55분」')
    else:
        bad('일·공부 선택 이상: %s' % {k: c1[k] for k in ('uiCat', 'chip', 'allT', 'result', 'recentHead')})
    its = c1['items']
    if (len(its) == 2 and all(i['cat'] == 'work' and i['task'] == '보고서 쓰기' for i in its)
            and [i['min'] for i in its] == ['25분', '30분'] and '오늘' in its[0]['t'] and '어제' in its[1]['t']
            and not any('50분' in i['t'] for i in its)
            and ex['work']['count'] == len(its) and ex['work']['min'] == 55):
        ok('최근 기록이 일·공부 세션만: 보고서 쓰기 오늘 25분 → 어제 30분 (2개 · 55분 · D-30 50분 제외 · 분포 숫자와 일치)')
    else:
        bad('일·공부 목록 이상: %s' % its)
    if c1['activeAct'] == 'focus-cat' and abs(page.evaluate('() => window.scrollY') - sy0) <= 4:
        ok('선택 뒤 초점은 같은 카테고리 줄에 유지 · 스크롤 위치 유지 (%d)' % sy0)
    else:
        bad('선택 뒤 초점/스크롤 이상: %s / %s vs %s' % (c1['activeAct'], page.evaluate('() => window.scrollY'), sy0))
    page.screenshot(path=os.path.join(OUT, 'focus-cat-filter-390.png'))

    # 일반 집중
    page.click('#focus-30-cats [data-cat="general"]')
    page.wait_for_timeout(420)
    c2 = page.evaluate(CAT_JS)
    its2 = c2['items']
    if (c2['result'] == '최근 30일 · 일반 집중 2개 세션 · 30분' and len(its2) == 2
            and all(i['cat'] == 'general' for i in its2)
            and [i['task'] for i in its2] == ['할 일 없이 집중', '지운 할 일']
            and [i['min'] for i in its2] == ['20분', '10분']
            and c2['cats'][2]['pressed'] == 'true' and c2['cats'][0]['pressed'] == 'false'
            and '🎯 일반 집중' in c2['chip']['t']):
        ok('🎯 일반 집중: 할 일 없음 20분 → 지운 할 일 10분 = 2개 30분 · focusRangeStats 기준과 일치')
    else:
        bad('일반 집중 필터 이상: %s / %s' % (c2['result'], its2))

    # 집안일 · 건강
    page.click('#focus-30-cats [data-cat="home"]')
    page.wait_for_timeout(400)
    c3 = page.evaluate(CAT_JS)
    if (c3['result'] == '최근 30일 · 집안일 1개 세션 · 40분' and len(c3['items']) == 1
            and c3['items'][0]['task'] == '집 정리' and c3['items'][0]['min'] == '40분'):
        ok('🧺 집안일: 집 정리 40분 1개 세션')
    else:
        bad('집안일 필터 이상: %s / %s' % (c3['result'], c3['items']))
    page.click('#focus-30-cats [data-cat="health"]')
    page.wait_for_timeout(400)
    c4 = page.evaluate(CAT_JS)
    if (c4['result'] == '최근 30일 · 건강 1개 세션 · 15분' and len(c4['items']) == 1
            and c4['items'][0]['task'] == '물 마시기' and c4['items'][0]['min'] == '15분'):
        ok('🌿 건강: 물 마시기 15분 1개 세션')
    else:
        bad('건강 필터 이상: %s / %s' % (c4['result'], c4['items']))

    # 선택한 카테고리 줄을 다시 누르면 해제(토글)
    page.click('#focus-30-cats [data-cat="health"]')
    page.wait_for_timeout(420)
    c5 = page.evaluate(CAT_JS)
    if (c5['uiCat'] is None and not c5['bar'] and len(c5['items']) == 7 and c5['recentHead'].endswith('최근 7개')
            and all(c['pressed'] == 'false' for c in c5['cats'])):
        ok('선택한 줄을 다시 누르면 해제: 필터 칩 사라짐 · 최근 기록 7개 복귀 · aria-pressed 모두 false')
    else:
        bad('토글 해제 이상: ui %s / bar %s / items %d' % (c5['uiCat'], c5['bar'], len(c5['items'])))

    # 선택 칩 ✕ 로 해제
    page.click('#focus-30-cats [data-cat="home"]')
    page.wait_for_timeout(380)
    page.click('#focus-cat-bar [data-act="focus-cat-clear"]')
    page.wait_for_timeout(420)
    c6 = page.evaluate(CAT_JS)
    if c6['uiCat'] is None and not c6['bar'] and len(c6['items']) == 7 and c6['activeAct'] == 'focus-cat':
        ok('선택 칩 「🧺 집안일 ✕」: 카테고리만 해제 → 최근 기록 7개 복귀 · 초점은 집안일 줄로')
    else:
        bad('선택 칩 해제 이상: %s / %s / act %s' % (c6['uiCat'], c6['bar'], c6['activeAct']))

    # 「전체」 복귀
    page.click('#focus-30-cats [data-cat="work"]')
    page.wait_for_timeout(380)
    page.click('#focus-cat-bar [data-act="focus-cat-reset"]')
    page.wait_for_timeout(420)
    c7 = page.evaluate(CAT_JS)
    if c7['uiCat'] is None and not c7['bar'] and len(c7['items']) == 7 and c7['recentHead'].endswith('최근 7개'):
        ok('「전체」: 필터 해제 → 최근 기록 7개·기존 「최근 7개」 표시로 복귀')
    else:
        bad('전체 복귀 이상: %s / %s' % (c7['bar'], c7['recentHead']))

    # 기록 없는 카테고리(자기계발) 선택 → 빈 상태
    page.evaluate("() => { ND.App.ui.focusCat = 'self'; document.querySelector('.nav-item[data-tab=\"stats\"]').click(); }")
    page.wait_for_timeout(480)
    ce = page.evaluate(CAT_JS)
    em = ce['empty']
    if (ce['uiCat'] == 'self' and ce['chip'] and '✨ 자기계발' in ce['chip']['t'] and ce['result'] == '최근 30일 · 자기계발 기록 없음'
            and em and em['title'] == '최근 30일 자기계발 집중 기록이 없어요' and '다른 카테고리를 골라' in em['desc']
            and em['btnT'] == '전체 기록 보기' and em['btnAct'] == 'focus-cat-reset' and em['btnH'] >= 44
            and not ce['items'] and ce['logEmptyCard'] is False and ce['f30']):
        ok('기록 없는 카테고리 빈 상태: 결과 「최근 30일 · 자기계발 기록 없음」 · 「최근 30일 자기계발 집중 기록이 없어요」 · 「전체 기록 보기」 44px')
    else:
        bad('빈 필터 상태 이상: %s / %s' % (ce['result'], em))
    page.evaluate("() => { const el = document.getElementById('focus-30'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 90); }")
    page.wait_for_timeout(250)
    page.screenshot(path=os.path.join(OUT, 'focus-cat-empty-390.png'))
    page.click('#focus-cat-empty .btn')
    page.wait_for_timeout(420)
    cf = page.evaluate(CAT_JS)
    if cf['uiCat'] is None and not cf['bar'] and not cf['empty'] and len(cf['items']) == 7:
        ok('빈 상태 「전체 기록 보기」: 필터 해제 → 최근 기록 7개 복귀')
    else:
        bad('빈 상태 복귀 이상: %s / %s / %d' % (cf['uiCat'], cf['bar'], len(cf['items'])))

    if not ce['stateHasUi']:
        ok('집중 카테고리 필터도 UI 상태로만 동작 — state 저장 문자열에 focusCat 없음')
    else:
        bad('focusCat 이 state 저장에 들어감')

    # 최근 30일 집중 기록이 없으면(오래된 기록만) 필터를 적용하지 않음
    page.evaluate("""() => { const s = ND.App.getState(); window.__keep = JSON.parse(JSON.stringify(s));
      const L = ND.Logic; s.focusLog = []; L.addFocusLog(s, {date: L.addDays(L.todayKey(), -40), minutes: 30, taskId: null, taskTitle: '','at':'2026-01-01T00:00:00Z'});
      ND.App.setState(s); ND.App.ui.focusCat = 'work'; document.querySelector('.nav-item[data-tab="stats"]').click(); }""")
    page.wait_for_timeout(450)
    co = page.evaluate(CAT_JS)
    if (co['f30Empty'] and '최근 30일에는 집중 기록이 없어요' in co['f30Empty'] and not co['bar'] and not co['chip']
            and len(co['items']) == 1 and not co['logEmptyCard']):
        ok('최근 30일 기록이 없을 때(더 오래된 기록만): 30일 안내만 · 카테고리 필터 칩/필터 미적용 · 최근 기록 1개 유지')
    else:
        bad('30일 기록 없음 상태의 필터 이상: bar %s / chip %s / items %d / f30Empty %s' % (co['bar'], co['chip'], len(co['items']), co['f30Empty']))
    page.evaluate("() => { const s = window.__keep; ND.App.setState(s); ND.App.ui.focusCat = null; document.querySelector('.nav-item[data-tab=\"stats\"]').click(); }")
    page.wait_for_timeout(400)

    if not errs and not [u for u in failed if 'favicon' not in u]:
        ok('통계 탭 카테고리 필터 흐름 콘솔·페이지·요청 오류 0')
    else:
        bad('통계 탭 카테고리 필터 오류: %s %s' % (errs[:2], failed[:2]))
    page.close()


# ── 5. 다크 모드 대비 ────────────────────────────────────────────────────────
def dark_contrast_checks(ctx):
    print('· 5. 화면 — 다크 모드 대비 (월 이동·지난달·빈 달 · 카테고리 필터·빈 필터 · 보통/크게)')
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

    audit('기록(이번 달 · 월 이동)')
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    audit('기록(지난달 요약 · 이번 달 보기)')
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    audit('기록(기록 없는 달)')
    page.click('#month-mood-mini [data-act="mood-month-current"]')
    page.wait_for_timeout(300)
    page.evaluate("() => document.querySelector('.nav-item[data-tab=\"stats\"]').click()")
    audit('통계(카테고리 줄 버튼)')
    page.click('#focus-30-cats [data-cat="work"]')
    audit('통계(일·공부 선택 · 필터 칩·결과)')
    page.evaluate("() => { ND.App.ui.focusCat = 'self'; document.querySelector('.nav-item[data-tab=\"stats\"]').click(); }")
    audit('통계(기록 없는 카테고리 빈 상태)')
    page.evaluate("() => { ND.App.ui.focusCat = null; document.querySelector('.nav-item[data-tab=\"stats\"]').click(); }")
    page.wait_for_timeout(250)

    page.evaluate("() => { ND.Storage.setFontPref('large'); ND.App.setState(ND.App.getState()); }")
    page.wait_for_timeout(320)
    page.evaluate("() => document.querySelector('.nav-item[data-tab=\"records\"]').click()")
    audit('기록(다크 · 글자 크게 · 이번 달)')
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    audit('기록(다크 · 글자 크게 · 지난달)')
    page.evaluate("() => document.querySelector('.nav-item[data-tab=\"stats\"]').click()")
    audit('통계(다크 · 글자 크게)')
    page.click('#focus-30-cats [data-cat="work"]')
    audit('통계(다크 · 글자 크게 · 선택)')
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

        # 기록 탭 — 월 이동·지난달·빈 달
        click('.nav-item[data-tab="records"]')
        probe('기록 · 이번 달(월 이동)')
        if w == 390:
            page.screenshot(path=os.path.join(OUT, 'month-nav-390-large.png'))
        click('#month-mood-mini [data-act="mood-month-prev"]'); probe('기록 · 지난달 요약')
        mm = page.evaluate(MINI_JS)
        if not (mm['title'] == '월별 기분 요약' and mm['total'] == '3일' and mm['cta']):
            fails.append('기록 · 지난달 상태: %s / %s' % (mm['title'], mm['total']))
        click('#month-mood-mini [data-act="mood-month-prev"]'); probe('기록 · 기록 없는 달')
        if w == 320:
            page.evaluate("() => { const el = document.getElementById('month-mood-mini'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 90); }")
            page.wait_for_timeout(200)
            page.screenshot(path=os.path.join(OUT, 'month-empty-320.png'))
        click('#month-mood-mini [data-act="mood-month-prev"]'); probe('기록 · 가장 이른 달')
        click('#month-mood-mini [data-act="mood-month-current"]'); probe('기록 · 이번 달 복귀')
        page.evaluate("() => { const el = document.getElementById('month-mood-mini'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 90); }")
        page.wait_for_timeout(200)
        page.screenshot(path=os.path.join(OUT, 'month-nav-current-%d.png' % w))

        # 기분이 없는 상태 — 화살표 둘 다 비활성
        page.evaluate(SEED_NO_MOOD, {})
        page.wait_for_timeout(460)
        probe('기록 · 기분 기록 0(월 이동 비활성)')

        # 통계 탭 — 카테고리 필터
        page.evaluate(SEED_UI, {})
        page.wait_for_timeout(520)
        click('.nav-item[data-tab="stats"]')
        probe('통계 · 카테고리 줄 버튼')
        click('#focus-30-cats [data-cat="work"]'); probe('통계 · 일·공부 필터')
        cw = page.evaluate(CAT_JS)
        if not (cw['uiCat'] == 'work' and cw['result'] == '최근 30일 · 일·공부 2개 세션 · 55분' and len(cw['items']) == 2
                and cw['chip'] and cw['chip']['h'] >= 44 and cw['allH'] >= 44):
            fails.append('통계 · 일·공부 필터 상태: %s / %s / %d' % (cw['uiCat'], cw['result'], len(cw['items'])))
        if w == 320:
            page.evaluate("() => { const el = document.getElementById('focus-30'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 90); }")
            page.wait_for_timeout(200)
            page.screenshot(path=os.path.join(OUT, 'focus-cat-work-320.png'))
        page.evaluate("() => { ND.App.ui.focusCat = 'self'; document.querySelector('.nav-item[data-tab=\"stats\"]').click(); }")
        page.wait_for_timeout(400)
        probe('통계 · 자기계발 빈 필터')
        if w == 320:
            page.evaluate("() => { const el = document.getElementById('focus-30'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 90); }")
            page.wait_for_timeout(200)
            page.screenshot(path=os.path.join(OUT, 'focus-cat-empty-320.png'))
        click('#focus-cat-empty .btn'); probe('통계 · 전체 복귀')
        page.evaluate("() => { const el = document.getElementById('focus-30'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 90); }")
        page.wait_for_timeout(200)
        page.screenshot(path=os.path.join(OUT, 'focus-cat-all-%d.png' % w))

        if not fails:
            ok('%d×%d 글자 크게: 탭 5개 + 기록 월 이동·지난달·빈 달·기록 0 + 통계 카테고리 필터·빈 필터 — 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0' % (w, h))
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
    r0 = page.evaluate(MINI_JS)
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(420)
    r1 = page.evaluate(MINI_JS)
    ex1 = r1['expected']
    page.evaluate("() => document.querySelector('.nav-item[data-tab=\"stats\"]').click()")
    page.wait_for_timeout(480)
    c0 = page.evaluate(CAT_JS)
    page.click('#focus-30-cats [data-cat="work"]')
    page.wait_for_timeout(420)
    c1 = page.evaluate(CAT_JS)
    if (ver == '1.34.0' and r0['title'] == '이번 달 기분 요약' and r0['next']['dis']
            and r1['title'] == '월별 기분 요약' and r1['month'] == ex1['label'] and r1['total'] == '3일'
            and c0['f30'] and len(c0['cats']) == 4 and all(c['tag'] == 'BUTTON' for c in c0['cats'])
            and c1['result'] == '최근 30일 · 일·공부 2개 세션 · 55분' and len(c1['items']) == 2
            and all(i['cat'] == 'work' for i in c1['items'])
            and not errs and not [u for u in failed if 'favicon' not in u]):
        ok('dist 단일 파일: 버전 1.34.0 · 월 이동(지난달 %s 3일) · 카테고리 버튼 4줄 → 일·공부 2개 세션 55분 · 오류 0 (assets 없이)' % r1['month'])
    else:
        bad('dist 단일 파일 이상: ver %s / r0 %s / r1 %s %s %s / c0 %s / c1 %s %d / err %s %s'
            % (ver, r0['title'], r1['title'], r1['month'], r1['total'], len(c0['cats']), c1['result'], len(c1['items']), errs[:2], failed[:2]))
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
    print('1.34.0 월 이동·집중 카테고리 필터 검증 통과 (%d개)' % len(checks))
