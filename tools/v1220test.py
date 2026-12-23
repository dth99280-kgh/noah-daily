#!/usr/bin/env python3
"""NOAH Daily 1.37.0 신규 검증: 목표 상세 — 진행률 · 연결한 습관 · 할 일 · 이유.

확인 항목
  · 정적: 버전 1.37.0 · sw 캐시 noah-daily-v1.37.0-1 · data(새 저장 필드 없음 · schemaVersion 2 · storage.js 무변경) ·
    logic(goalDetail · goalProgress·goalDetailText·habitRangeStats·habitDetail 그대로 · toggleGoalDone·awardOnce 그대로) ·
    app(openGoalDetail · modalGoalDetail · commitGoalDetail · goaldetail 디스패치 · goal-detail 액션 · goal-row--btn·goal-item__hit role=button·aria-label ·
        머리/진행률/달성률 3칸/연결한 습관/할 일/이유/빈 상태 문구 · 하단 목표 수정·완료/되돌리기·닫기 · ui.modal.back 체인) ·
    css(1.37.0 블록 · 44px · :active/:focus-visible · keep-all) · docs 2개 · README · dist 1.37.0/data URI 93/용량
  · 로직(goalDetail): goalProgress 값을 그대로 읽음 · 기간/D-day(D-30 · D+3 · D-DAY · 달성) · 연결 습관별 연속·최근 7일/30일·오늘 완료 여부 ·
    이번 주/이번 달/최근 30일 합산 달성률 · 같은 카테고리 할 일 목록/완료 수 · 이유 · 빈 상태(습관 없음·할 일 연결 꺼짐·기록 없음) · 읽기 전용(상태 불변) ·
    없는 목표 null
  · 화면(390×844 · 320×568): 홈 목표 카드 각 줄 button(role=button · 44px · aria-label) → 목표 상세 시트 ·
    머리(제목·진행 중/달성 완료·기간·D-30·안내) · 진행률 39% 막대·숫자·기존 계산 문구 · 이번 주 14%·이번 달 35%·최근 30일 40% ·
    연결한 습관 2개(연속·최근 7일/30일·오늘 완료/쉬는 날) → 누르면 v1.21.0 습관 상세 시트 → 닫으면 목표 상세로 복귀(공유 카드 체인 유지) ·
    할 일 목록 1/2 완료 · 이유 · 목표 수정 → 취소/저장 후 목표 상세로 복귀 · 완료/되돌리기 토글(시트 즉시 재렌더 · XP·별·원장 불변) ·
    목표 관리 목록(goal-item__hit 버튼 · 수정/완료/삭제 버튼은 분리) · 닫으면 목표 목록 복귀 ·
    빈 상태(습관 없음 · 할 일 연결 꺼짐 · 이유 없음 · 진행 기록 없음 · 달성한 목표 · 없는 목표) ·
    390/320 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 콘솔·페이지·요청 오류 0
  · dist 단일 파일(assets 없이): 1.37.0 실행 · 홈 목표 줄 버튼 → 목표 상세(39%) → 습관 상세 → 복귀 → 완료 토글 · 오류 0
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
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v1220test')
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
# 습관 4개: 아침 스트레칭(평일 · 현재 연속 6 · 최근 7일 5/5=100% · 최근 30일 9/21=43% · 오늘 완료)
#           주말 산책(주말 · 오늘은 월요일이라 쉬는 날 · 최근 7일 1/2=50% · 최근 30일 3/9=33%)
#           물 마시기(매일 · 오늘 생성 · 기록 없음) · 일요일 정리(일요일 · work · 기록 없음)
# 목표 4개(활성 3 + 달성 1):
#   g1 2027 건강 목표 — 자동 · 연결 습관 2 · 같은 카테고리(health) 할 일 2개 중 1개 완료 · 이유 있음 · D-30
#      → 진행률 (12+1)/(31+2) = 13/33 = 39% · 이번 주 1/7=14% · 이번 달 11/31=35% · 최근 30일 12/30=40%
#   g2 책 12권 읽기 — 직접 맞춤 40% · 목표일 3일 지남(D+3) · 습관 없음 · 할 일 연결 꺼짐 · 이유 없음
#   g3 가벼워지기 — 달성한 목표(직접 맞춤 100% → status done · 오늘 달성) · 이유 있음 · 습관 없음
#   g4 주말만 운동 — 오늘이 목표일(D-DAY) · 연결 습관은 오늘이 목표 요일이 아니어 기록 없음(source none) · work 할 일 없음
SEED_INIT = r"""
  const L = ND.Logic, T = L.todayKey();
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  function mk(title, days, cat, created) {
    const h = L.saveHabit(st, {title: title, days: days, category: cat}).habit;
    h.createdAt = created;
    return h;
  }
  const h = mk('아침 스트레칭', [1,2,3,4,5], 'health', L.addDays(T, -90) + 'T00:00:00.000Z');
  const h2 = mk('주말 산책', [0,6], 'health', L.addDays(T, -90) + 'T00:00:00.000Z');
  const h3 = mk('물 마시기', [1,2,3,4,5,6,0], 'health', T + 'T00:00:00.000Z');
  const h4 = mk('일요일 정리', [0], 'work', L.addDays(T, -40) + 'T00:00:00.000Z');
  function setLog(habit, k, done) { st.habitLog[L.habitKey(habit.id, k)] = {done: done, doneAt: done ? k + 'T08:00:00.000Z' : null}; }
  const ws = L.startOfWeek(T, 1);
  const first = L.addDays(ws, -77);
  const sched = [];
  for (let i = 0; i < 84; i++) { const k = L.addDays(first, i); if (k <= T && k >= L.addDays(T, -90) && (h.days.indexOf(L.weekdayOf(k)) >= 0)) sched.push(k); }
  const m = sched.length;
  sched.forEach((k, i) => setLog(h, k, (i >= m - 6) || (i >= m - 10 && i <= m - 8)));
  for (let i = 0; i < 84; i++) { const k = L.addDays(first, i); if (k <= T && i % 4 === 0 && h2.days.indexOf(L.weekdayOf(k)) >= 0) setLog(h2, k, true); }
  const g1 = L.saveGoal(st, {title: '2027 건강 목표', category: 'health', reason: '올해는 꾸준히 움직이고 싶어요', dueDate: L.addDays(T, 30), habitIds: [h.id, h2.id], linkCategory: true, progressMode: 'auto'}).goal;
  g1.createdAt = L.addDays(T, -30) + 'T00:00:00.000Z';
  const tOk = L.saveTask(st, {title: '아침 스트레칭 하기', date: L.addDays(T, -1), category: 'health'}).task;
  L.toggleTask(st, L.tasksForDate(st, L.addDays(T, -1)).find(x => x.id === tOk.id));
  L.saveTask(st, {title: '건강 검진 예약하기', date: T, time: '09:00', category: 'health'});
  const g2 = L.saveGoal(st, {title: '책 12권 읽기', category: 'self', dueDate: L.addDays(T, -3), habitIds: [], linkCategory: false, progressMode: 'manual', manual: 40}).goal;
  g2.createdAt = L.addDays(T, -20) + 'T00:00:00.000Z';
  const g3 = L.saveGoal(st, {title: '가벼워지기', category: 'health', reason: '몸을 가볍게', dueDate: L.addDays(T, 10), habitIds: [], linkCategory: false, progressMode: 'manual', manual: 100}).goal;
  g3.createdAt = L.addDays(T, -5) + 'T00:00:00.000Z';
  L.toggleGoalDone(st, g3.id);
  const g4 = L.saveGoal(st, {title: '주말만 운동', category: 'work', dueDate: T, habitIds: [h4.id], linkCategory: true, progressMode: 'auto'}).goal;
  g4.createdAt = T + 'T00:00:00.000Z';
"""

SEED_MAIN = "(opts) => {" + SEED_INIT + r"""
  /* 업적을 미리 평가한 뒤 XP·별을 초기값으로 되돌려 완료 토글 때 XP·별·원장이 그대로인지 깨끗하게 확인 */
  L.evaluateAchievements(st);
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  ND.Storage.save(st); ND.App.setState(st);
  window.__seed = {T: T, hId: h.id, h2Id: h2.id, h3Id: h3.id, h4Id: h4.id,
    g1Id: g1.id, g2Id: g2.id, g3Id: g3.id, g4Id: g4.id,
    xp0: st.progress.xp, points0: st.progress.points, ledgerN0: Object.keys(st.ledger).length};
  const nav = document.querySelector('.nav-item[data-tab="home"]'); if (nav) nav.click();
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

HOME_JS = r"""() => {
  const rows = Array.from(document.querySelectorAll('.goal-card .goal-row'));
  return {
    goalCard: !!document.querySelector('.goal-card'),
    manage: !!document.querySelector('.goal-card__head [data-act="goals-open"]'),
    rows: rows.map(x => ({tag: x.tagName, role: x.getAttribute('role'), act: x.getAttribute('data-act'), id: x.getAttribute('data-id'),
      aria: x.getAttribute('aria-label'), haspopup: x.getAttribute('aria-haspopup'),
      h: Math.round(x.getBoundingClientRect().height), w: Math.round(x.getBoundingClientRect().width),
      title: (x.querySelector('.goal-row__title') || {}).textContent, pct: (x.querySelector('.goal-row__pct') || {}).textContent,
      meta: (x.querySelector('.goal-row__meta') || {}).textContent}))
  };
}"""

GOAL_JS = r"""() => {
  const st = ND.App.getState();
  const L = ND.Logic, T = L.todayKey();
  const gid = (ND.App.ui.modal && ND.App.ui.modal.data && ND.App.ui.modal.data.id) || null;
  const g = gid ? L.goalById(st, gid) : null;
  const d = g ? L.goalDetail(st, g, T) : null;
  const txt = sel => { const el = document.querySelector(sel); return el ? el.textContent.replace(/\s+/g, ' ').trim() : null; };
  const q = sel => document.querySelector(sel);
  const bar = q('#goal-progress .goal-bar');
  const barFill = q('#goal-progress .goal-bar > i');
  const habits = Array.from(document.querySelectorAll('#goal-habits .gd-habit')).map(x => ({
    id: x.getAttribute('data-id'), tag: x.tagName, role: x.getAttribute('role'), act: x.getAttribute('data-act'),
    aria: x.getAttribute('aria-label'), haspopup: x.getAttribute('aria-haspopup'), h: Math.round(x.getBoundingClientRect().height),
    w: Math.round(x.getBoundingClientRect().width),
    title: (x.querySelector('.gd-habit__title') || {}).textContent,
    today: (x.querySelector('.gd-habit__today') || {}).textContent,
    todayCls: (x.querySelector('.gd-habit__today') || {}).className,
    stats: Array.from(x.querySelectorAll('.gd-habit__stat')).map(s => s.textContent.trim())
  }));
  const tasks = Array.from(document.querySelectorAll('#goal-tasks .gd-task')).map(x => ({
    title: (x.querySelector('.gd-task__title') || {}).textContent,
    date: (x.querySelector('.gd-task__date') || {}).textContent,
    done: x.getAttribute('data-done'), cls: x.className
  }));
  const rates = ['week', 'month', '30'].map(k => {
    const el = document.getElementById('goal-rate-' + k);
    return el ? {id: el.id, label: (el.querySelector('.gd-sum__label') || {}).textContent,
      value: (el.querySelector('.gd-sum__value') || {}).textContent,
      sub: (el.querySelector('.gd-sum__sub') || {}).textContent} : null;
  });
  const foot = Array.from(document.querySelectorAll('.modal__foot .btn')).map(x => ({t: x.textContent.trim(), act: x.getAttribute('data-act'),
    id: x.id, h: Math.round(x.getBoundingClientRect().height), w: Math.round(x.getBoundingClientRect().width),
    top: Math.round(x.getBoundingClientRect().top)}));
  return {
    modal: ND.App.ui.modal && ND.App.ui.modal.type,
    back: ND.App.ui.modal && ND.App.ui.modal.back && ND.App.ui.modal.back.type,
    returnTo: ND.App.ui.returnTo && ND.App.ui.returnTo.type,
    modalTitle: txt('#modal-title'), modalSub: txt('.modal__sub'),
    head: {
      title: txt('#goal-detail-title'), status: txt('#goal-detail-status'),
      statusCls: q('#goal-detail-status') ? q('#goal-detail-status').className : null,
      cat: txt('#goal-detail-cat'), period: txt('#goal-detail-period'), dday: txt('#goal-detail-dday'),
      ddayCls: q('#goal-detail-dday') ? q('#goal-detail-dday').className : null,
      hint: txt('#goal-detail-hint')
    },
    pct: txt('#goal-progress-pct'), barW: barFill ? barFill.style.width : null,
    barLab: bar ? bar.getAttribute('aria-label') : null,
    detailText: txt('#goal-progress-detail'),
    progEmpty: !!q('#goal-progress-empty'), progEmptyText: txt('#goal-progress-empty .gd-empty__text'),
    rates: rates, ratesNote: txt('#goal-rates-note'),
    habitCount: habits.length, habits: habits,
    habitsNote: txt('#goal-habits .gd-block__note'), habitsEmpty: txt('#goal-habits-empty .gd-empty__text'),
    tasks: tasks, tasksNote: txt('#goal-tasks-note'), tasksEmpty: txt('#goal-tasks-empty .gd-empty__text'),
    reason: txt('#goal-reason-text'), reasonEmpty: txt('#goal-reason-empty .gd-empty__text'),
    foot: foot,
    logic: d ? {done: d.done, status: d.status, ddayLabel: d.ddayLabel, ddayState: d.ddayState, ddayHint: d.ddayHint,
      periodLabel: d.periodLabel, daysLeft: d.daysLeft, percent: d.progress.percent, source: d.progress.source,
      progressText: d.progressText, habitCount: d.habitCount, week: d.week, month: d.month, last30: d.last30,
      taskTotal: d.taskTotal, taskDone: d.taskDone, tasks: d.tasks, reason: d.reason, linkCategory: d.linkCategory,
      habit0: d.habits[0] || null, habit1: d.habits[1] || null} : null,
    state: {goals: st.goals.map(x => ({id: x.id, title: x.title, status: x.status, manual: x.manual, reason: x.reason, doneAt: !!x.doneAt})),
      xp: st.progress.xp, points: st.progress.points, ledgerN: Object.keys(st.ledger).length, json: JSON.stringify(st)},
    scroll: (q('#modal-root .modal__body') || {}).scrollTop || 0,
    maxScroll: (function () { const b = q('#modal-root .modal__body'); return b ? Math.max(0, b.scrollHeight - b.clientHeight) : 0; })(),
    toasts: Array.from(document.querySelectorAll('.toast__text')).map(x => x.textContent)
  };
}"""

GOALS_MODAL_JS = r"""() => {
  const items = Array.from(document.querySelectorAll('#modal-root .goal-item'));
  return {
    modal: ND.App.ui.modal && ND.App.ui.modal.type,
    title: (document.getElementById('modal-title') || {}).textContent,
    count: items.length,
    items: items.map(it => {
      const hit = it.querySelector('.goal-item__hit');
      const acts = Array.from(it.querySelectorAll('.goal-item__actions .btn')).map(b => ({t: b.textContent.trim(),
        act: b.getAttribute('data-act'), h: Math.round(b.getBoundingClientRect().height),
        inActions: !!(b.closest('.goal-item__actions')), inHit: hit ? hit.contains(b) : null}));
      return {hit: hit ? {tag: hit.tagName, role: hit.getAttribute('role'), act: hit.getAttribute('data-act'),
          id: hit.getAttribute('data-id'), aria: hit.getAttribute('aria-label'), haspopup: hit.getAttribute('aria-haspopup'),
          h: Math.round(hit.getBoundingClientRect().height), w: Math.round(hit.getBoundingClientRect().width),
          title: (hit.querySelector('.goal-item__title') || {}).textContent} : null,
        title: (it.querySelector('.goal-item__title') || {}).textContent, acts: acts};
    })
  };
}"""

LOGIC_JS = "(opts) => {" + SEED_INIT + r"""
  const out = {};
  const snap = JSON.stringify(st);
  const d1 = L.goalDetail(st, g1, T);
  const d2 = L.goalDetail(st, g2, T);
  const d3 = L.goalDetail(st, g3, T);
  const d4 = L.goalDetail(st, g4, T);
  out.same = JSON.stringify(st) === snap;
  out.null1 = L.goalDetail(st, null, T);
  out.null2 = L.goalDetail(st, undefined, T);

  function agg(list, from, to) {
    let dd = 0, sd = 0;
    list.forEach(x => { const s = L.habitRangeStats(st, x, from, to); dd += s.done; sd += s.scheduled; });
    return {scheduled: sd, done: dd, rate: sd ? dd / sd : 0, pct: sd ? Math.round(dd / sd * 100) : null};
  }
  const wkStart = L.startOfWeek(T, 1);
  const expWeek = agg([h, h2], wkStart, L.addDays(wkStart, 6));
  const expMonth = agg([h, h2], L.startOfMonth(T), L.endOfMonth(T));
  const exp30 = agg([h, h2], L.addDays(T, -29), T);
  const hd1 = L.habitDetail(st, h, T), hd2 = L.habitDetail(st, h2, T);
  const l7a = L.habitRangeStats(st, h, L.addDays(T, -6), T);
  const l7b = L.habitRangeStats(st, h2, L.addDays(T, -6), T);
  out.exp = {
    week: expWeek, month: expMonth, last30: exp30,
    h1: {streak: hd1.streak, last7: l7a, last30: hd1.last30, doneToday: hd1.doneToday},
    h2: {streak: hd2.streak, last7: l7b, last30: hd2.last30, restToday: hd2.restToday},
    gp1: L.goalProgress(st, g1, T), gp2: L.goalProgress(st, g2, T), gp3: L.goalProgress(st, g3, T), gp4: L.goalProgress(st, g4, T),
    text1: L.goalDetailText(L.goalProgress(st, g1, T))
  };
  out.d1 = d1; out.d2 = d2; out.d3 = d3; out.d4 = d4;
  return out;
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

    if "version: '1.37.0'" in data:
        ok('앱 버전 1.37.0')
    else:
        bad('data.js 버전이 1.37.0이 아님')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.37.0-1':
        ok('서비스워커 캐시 noah-daily-v1.37.0-1')
    else:
        bad('서비스워커 캐시 이상: %s' % (m.group(1) if m else '없음'))
    if ('schemaVersion: 2' in data and 'goalDetail' not in storage and 'goal-detail' not in storage
            and 'goal-detail' not in data and 'modalGoalDetail' not in storage):
        ok('새 저장 필드 없음 (schemaVersion 2 유지 · storage.js 무변경 · 기존 goals·habits·habitLog·tasks만 읽음)')
    else:
        bad('저장 구조 변경 감지')
    logic_need = ['goalDetail: function (state, goal, today)', 'goalProgress: function', 'goalDetailText: function',
                  'habitRangeStats: function', 'habitDetail: function', 'toggleGoalDone: function', 'awardOnce: function',
                  'goalDetailText(p)', "'D-DAY'", "'목표일까지 '", "'목표일에서 '", "'D+'", "'D-'"]
    miss_logic = [x for x in logic_need if x not in logic]
    if not miss_logic:
        ok('logic.js: goalDetail(읽기 전용) · 기존 goalProgress·goalDetailText·habitRangeStats·habitDetail·toggleGoalDone·awardOnce 그대로')
    else:
        bad('logic.js 누락: %s' % miss_logic)

    app_need = ['function openGoalDetail', 'function modalGoalDetail', 'function commitGoalDetail', 'modalGoalDetail()',
                "m.type === 'goaldetail'", "'goal-detail': function", 'data-act="goal-detail"', 'role="button"',
                'aria-haspopup="dialog"', 'aria-label="', 'goal-item__hit', 'goal-row--btn',
                'goal-detail-status', 'goal-progress-pct', 'goal-progress-detail', 'goal-habit-rates', 'goal-rate-week',
                'goal-rate-month', 'goal-rate-30', 'goal-habits-empty', 'goal-tasks-empty', 'goal-reason-text',
                'goal-reason-empty', 'goal-done-btn', 'goal-detail-period', 'goal-detail-dday', 'goal-detail-title',
                'gd-habit', '최근 7일 ', '최근 30일 ', '오늘 완료', '오늘은 쉬는 날', '목표 수정', '진행 중', '달성 완료',
                '연결한 습관이 없어요.', '할 일 연결 꺼짐', '적어 둔 이유가 없어요.',
                '아직 진행 기록이 없어요.', 'ui.modal.back', 'L.habitDetail(state, h', 'L.toggleGoalDone',
                'commitGoalDetail()', 'ui.modal.type === \'goaldetail\'']
    miss_app = [x for x in app_need if x not in app]
    if not miss_app:
        ok('app.js: openGoalDetail·modalGoalDetail·commitGoalDetail·goaldetail 디스패치·goal-detail 액션 · '
           '홈 줄/목록 항목 button(role=button·aria-label·aria-haspopup) · 머리·진행률·달성률 3칸·연결 습관·할 일·이유·빈 상태 · '
           '하단 목표 수정·완료/되돌리기·닫기 · ui.modal.back 체인')
    else:
        bad('app.js 누락: %s' % miss_app)

    block = css[css.find('1.22.0: 목표 상세'):]
    css_need = ['1.22.0: 목표 상세', '.goal-row--btn', '.goal-item__hit', 'min-height: var(--tap)', 'cursor: pointer',
                '.goal-row--btn:active', '.goal-row--btn:focus-visible', '.goal-item__hit:active', '.goal-item__hit:focus-visible',
                '.gd-habit', '.gd-habit:active', '.gd-habit:focus-visible', '.gd-sum', '.gd-empty__text', '.gd-reason',
                'word-break: keep-all', 'overflow-wrap: anywhere', '@media (max-width: 360px)']
    miss_css = [x for x in css_need if x not in block]
    if not miss_css and css.find('1.22.0: 목표 상세') > css.find('1.21.0: 습관 상세 오늘 체크') > css.find('1.20.0: 습관 상세') > 0:
        ok('style.css: 1.37.0 블록(.goal-row--btn·.goal-item__hit·.gd-habit 44px 버튼 · :active/:focus-visible · .gd-* · keep-all · 360 이하)')
    else:
        bad('style.css 1.37.0 블록 부족: %s' % miss_css)

    doc_path = os.path.join(ROOT, 'docs', 'v1.22.0.md')
    ref_path = os.path.join(ROOT, 'docs', 'v1.22.0-references.md')
    if os.path.exists(doc_path) and os.path.getsize(doc_path) >= 5000:
        dd = open(doc_path, encoding='utf-8').read()
        need_d = ['목표 상세', 'goalDetail', 'goal-detail', 'modalGoalDetail', '진행률', '이번 주', '최근 30일',
                  '연결한 습관', '한계', 'v1220test']
        if all(x in dd for x in need_d):
            ok('docs/v1.22.0.md: %.1fKB · 목표 상세·진행률·검증 절차·한계' % (os.path.getsize(doc_path) / 1024))
        else:
            bad('docs/v1.22.0.md 내용 부족: %s' % [x for x in need_d if x not in dd])
    else:
        bad('docs/v1.22.0.md 없음/작음')
    if os.path.exists(ref_path) and os.path.getsize(ref_path) >= 1000:
        dr = open(ref_path, encoding='utf-8').read()
        names = ['Habitify', 'Streaks', 'ClickUp', 'Asana', 'Todoist']
        links = re.findall(r'https?://[^\s)]+', dr)
        if all(n in dr for n in names) and len(links) >= 5 and '레퍼런스' in dr:
            ok('docs/v1.22.0-references.md: 목표-습관 연결·진행률 도움말 %d곳(%s) 링크' % (len(links), ', '.join(names)))
        else:
            bad('docs/v1.22.0-references.md 내용 부족 (links %d)' % len(links))
    else:
        bad('docs/v1.22.0-references.md 없음/작음')

    if ('1.37.0' in readme and 'docs/v1.22.0.md' in readme and 'v1.22.0-references.md' in readme
            and 'v1220test.py' in readme and 'verify_live_v1220.py' in readme
            and 'docs/v1.21.0.md' in readme and '목표 상세' in readme):
        ok('README.md: 1.37.0·목표 상세·docs 링크·테스트 안내 반영 · 이전 문서 링크 유지')
    else:
        bad('README.md 1.37.0 반영 부족')

    if ("version: '1.37.0'" in dist and 'goalDetail' in dist and 'modalGoalDetail' in dist and 'goal-detail' in dist
            and 'gd-habit' in dist and 'goal-item__hit' in dist and 'goal-row--btn' in dist and 'gd-sum' in dist):
        ok('dist 단일 파일 1.22.0: 목표 상세(goalDetail·모달·진행률·연결 습관·할 일) 코드·스타일 포함')
    else:
        bad('dist 에 1.37.0 기능이 없음')
    dkb = os.path.getsize(dist_path) / 1024
    duri = len(re.findall(r'data:image/(?:webp|png|jpeg);base64,', dist))
    if duri == 93 and 2792 < dkb < 3100:
        ok('dist: %.1fKB (1.21.0 2,792.5KB 대비 %+.1fKB) · data URI %d개(그림 자산 그대로) · 3,100KB 미만' % (dkb, dkb - 2792.5, duri))
    else:
        bad('dist 용량/데이터URI 이상: %.1fKB · %d개' % (dkb, duri))


# ── 2. 로직 검증 (Logic.goalDetail) ────────────────────────────────────────
def logic_checks(page):
    print('· 2. 로직 (Logic.goalDetail — 진행률·연결 습관·할 일·이유)')
    r = page.evaluate(LOGIC_JS, {})
    d1, d2, d3, d4, exp = r['d1'], r['d2'], r['d3'], r['d4'], r['exp']
    p1 = d1['progress']

    if (r['same'] and r['null1'] is None and r['null2'] is None):
        ok('goalDetail은 읽기 전용(state JSON 불변) · 없는 목표(null·undefined)는 null')
    else:
        bad('goalDetail 읽기 전용/없는 목표 이상: same %s null %s %s' % (r['same'], r['null1'], r['null2']))

    h1, h2 = d1['habits'][0], d1['habits'][1]
    if (d1['title'] == '2027 건강 목표' and d1['categoryIcon'] == '🌿' and d1['categoryLabel'] == '건강'
            and d1['reason'] == '올해는 꾸준히 움직이고 싶어요' and d1['done'] is False and d1['status'] == 'active'
            and d1['periodLabel'] == '2026.11.21 ~ 2027.01.20' and d1['daysLeft'] == 30
            and d1['ddayLabel'] == 'D-30' and d1['ddayState'] == 'active' and d1['ddayHint'] == '목표일까지 30일 남았어요.'
            and d1['progressMode'] == 'auto' and d1['linkCategory'] is True
            and p1 == exp['gp1'] and p1['percent'] == 39 and p1['source'] == 'auto'
            and p1['habitDone'] == 12 and p1['habitScheduled'] == 31 and p1['taskDone'] == 1 and p1['taskTotal'] == 2
            and p1['autoTotal'] == 33 and p1['autoDone'] == 13
            and d1['progressText'] == '습관 12/31 · 할 일 1/2 자동 계산' and d1['progressText'] == exp['text1']):
        ok('g1(자동): 진행률이 기존 goalProgress와 일치(13/33=39% · 습관 12/31 · 할 일 1/2 자동 계산) · '
           '기간 2026.11.21 ~ 2027.01.20 · D-30 · 「목표일까지 30일 남았어요.」 · 이유')
    else:
        bad('g1 진행률/머리 이상: %s' % ({k: d1[k] for k in ('title', 'periodLabel', 'daysLeft', 'ddayLabel', 'ddayState', 'ddayHint', 'progressMode', 'linkCategory', 'progressText')} | {'p': p1}))

    if (d1['habitCount'] == 2
            and h1['title'] == '아침 스트레칭' and h1['streak'] == exp['h1']['streak'] == 6
            and h1['last7']['pct'] == 100 and h1['last7']['done'] == 5 and h1['last7']['scheduled'] == 5
            and h1['last30']['pct'] == exp['h1']['last30']['pct'] == 43 and h1['last30']['done'] == 9 and h1['last30']['scheduled'] == 21
            and h1['doneToday'] is True and h1['todayState'] == 'done' and h1['todayLabel'] == '오늘 완료'
            and h2['title'] == '주말 산책' and h2['streak'] == exp['h2']['streak'] == 1
            and h2['last7']['pct'] == 50 and h2['last7']['done'] == 1 and h2['last7']['scheduled'] == 2
            and h2['last30']['pct'] == exp['h2']['last30']['pct'] == 33 and h2['last30']['done'] == 3 and h2['last30']['scheduled'] == 9
            and h2['restToday'] is True and h2['doneToday'] is False and h2['todayState'] == 'rest' and h2['todayLabel'] == '오늘은 쉬는 날'):
        ok('g1 연결 습관 2개: 아침 스트레칭(6일 연속 · 최근 7일 5/5=100%% · 최근 30일 9/21=43%% · 오늘 완료) · '
           '주말 산책(1일 연속 · 최근 7일 1/2=50%% · 최근 30일 3/9=33%% · 오늘은 쉬는 날) — habitDetail/habitRangeStats와 일치')
    else:
        bad('g1 습관 목록 이상: %s / %s' % (h1, h2))

    if (d1['week'] == exp['week'] and d1['week']['pct'] == 14 and d1['week']['done'] == 1 and d1['week']['scheduled'] == 7
            and d1['month'] == exp['month'] and d1['month']['pct'] == 35 and d1['month']['done'] == 11 and d1['month']['scheduled'] == 31
            and d1['last30'] == exp['last30'] and d1['last30']['pct'] == 40 and d1['last30']['done'] == 12 and d1['last30']['scheduled'] == 30):
        ok('g1 합산 달성률: 이번 주 1/7=14%% · 이번 달 11/31=35%% · 최근 30일 12/30=40%% (연결 습관 합산 · habitRangeStats와 일치)')
    else:
        bad('g1 합산 달성률 이상: week %s month %s last30 %s' % (d1['week'], d1['month'], d1['last30']))

    if (d1['taskTotal'] == 2 and d1['taskDone'] == 1 and len(d1['tasks']) == 2
            and d1['tasks'][0] == {'id': d1['tasks'][0]['id'], 'title': '건강 검진 예약하기', 'date': '2026-12-21', 'done': False}
            and d1['tasks'][1] == {'id': d1['tasks'][1]['id'], 'title': '아침 스트레칭 하기', 'date': '2026-12-20', 'done': True}):
        ok('g1 할 일: 기간 내 같은 카테고리(health) 할 일 2개 중 1개 완료 · 미완료 먼저 → 최신순(건강 검진 예약하기 12/21 미완료 · 아침 스트레칭 하기 12/20 완료)')
    else:
        bad('g1 할 일 목록 이상: %s / %s' % (d1['taskTotal'], d1['tasks']))

    if (d2['done'] is False and d2['progressMode'] == 'manual' and d2['progress']['percent'] == 40 and d2['progress']['source'] == 'manual'
            and d2['progressText'] == '직접 맞춘 진행률' and d2['daysLeft'] == -3 and d2['ddayLabel'] == 'D+3' and d2['ddayState'] == 'over'
            and d2['ddayHint'] == '목표일에서 3일 지났어요. 조금만 더 이어가요.'
            and d2['periodLabel'] == '2026.12.01 ~ 2026.12.18' and d2['reason'] == ''
            and d2['habitCount'] == 0 and d2['week']['pct'] is None and d2['month']['pct'] is None and d2['last30']['pct'] is None
            and d2['linkCategory'] is False and d2['tasks'] == [] and d2['taskTotal'] == 0):
        ok('g2(빈 상태): 직접 맞춤 40%% · D+3(지남) · 습관 0·달성률 – · 할 일 연결 꺼짐 · 이유 없음')
    else:
        bad('g2 이상: %s' % {k: d2[k] for k in ('progressMode', 'periodLabel', 'daysLeft', 'ddayLabel', 'ddayState', 'ddayHint', 'reason', 'habitCount', 'linkCategory', 'taskTotal')})

    if (d3['done'] is True and d3['status'] == 'done' and d3['progress']['percent'] == 100 and d3['progress']['source'] == 'done'
            and d3['progressText'] == '완료한 목표예요' and d3['ddayState'] == 'done' and d3['ddayLabel'] == '12월 21일 달성'
            and '되돌리기' in d3['ddayHint'] and d3['reason'] == '몸을 가볍게'):
        ok('g3(달성): 달성 완료 · 100%% · 「완료한 목표예요」 · 12월 21일 달성 · 되돌리기 안내')
    else:
        bad('g3 이상: %s' % {k: d3[k] for k in ('done', 'status', 'ddayLabel', 'ddayState', 'ddayHint', 'progressText')})

    if (d4['progress']['source'] == 'none' and d4['progress']['percent'] == 0 and d4['progressText'] == '연결된 습관·할 일 기록이 아직 없어요'
            and d4['daysLeft'] == 0 and d4['ddayLabel'] == 'D-DAY' and d4['ddayState'] == 'today'
            and d4['ddayHint'] == '오늘이 목표일이에요. 여기까지의 기록을 돌아봐요.'
            and d4['periodLabel'] == '2026.12.21 ~ 2026.12.21' and d4['habitCount'] == 1
            and d4['habits'][0]['title'] == '일요일 정리' and d4['habits'][0]['todayState'] == 'rest' and d4['habits'][0]['streak'] == 0
            and d4['habits'][0]['last7']['pct'] == 0 and d4['habits'][0]['last30']['pct'] == 0
            and d4['taskTotal'] == 0 and d4['week']['pct'] == 0 and d4['month']['pct'] == 0 and d4['last30']['pct'] == 0):
        ok('g4(진행 기록 없음): D-DAY · source none 0%% · 「연결된 습관·할 일 기록이 아직 없어요」 · 습관 1개(오늘은 쉬는 날 · 연속 0일 · 최근 7일/30일 0%%) · 할 일 0')
    else:
        bad('g4 이상: %s' % {k: d4[k] for k in ('daysLeft', 'ddayLabel', 'ddayState', 'ddayHint', 'periodLabel', 'habitCount', 'taskTotal', 'week', 'month', 'last30')})

    # 저장 필드 목록이 그대로인지(새 필드 0) — goals 객체 키가 기존 13개와 같은지
    gkeys = sorted(r['d1'].keys())
    exp_keys = sorted(['goalId', 'title', 'category', 'categoryIcon', 'categoryLabel', 'reason', 'done', 'status',
                       'createdAtKey', 'dueDate', 'periodLabel', 'daysLeft', 'ddayLabel', 'ddayState', 'ddayHint',
                       'progressMode', 'linkCategory', 'progress', 'progressText', 'habits', 'habitCount', 'week', 'month',
                       'last30', 'tasks', 'taskTotal', 'taskDone'])
    if gkeys == exp_keys:
        ok('goalDetail 반환 필드 %d개 — 계산값만 있고 저장 구조 변경 없음' % len(gkeys))
    else:
        bad('goalDetail 반환 필드 이상: %s' % gkeys)


# ── 3. 화면 검증 ────────────────────────────────────────────────────────────
def open_goal_from_home(page, title):
    page.evaluate("""(title) => {
      const rows = Array.from(document.querySelectorAll('.goal-card .goal-row--btn'));
      const r = rows.find(x => (x.querySelector('.goal-row__title') || {}).textContent === title);
      if (r) r.click();
    }""", title)
    page.wait_for_timeout(480)


def open_goal_from_list(page, title):
    page.evaluate("""(title) => {
      const hits = Array.from(document.querySelectorAll('#modal-root .goal-item__hit'));
      const h = hits.find(x => (x.querySelector('.goal-item__title') || {}).textContent === title);
      if (h) h.click();
    }""", title)
    page.wait_for_timeout(480)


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

        # ── A. 홈 목표 카드 → 목표 상세 시트 (390)
        page.evaluate(SEED_MAIN, {})
        page.wait_for_timeout(520)
        seed = page.evaluate('() => window.__seed')
        home = page.evaluate(HOME_JS)
        if (home['goalCard'] and home['manage'] and len(home['rows']) == 4
                and all(x['tag'] == 'BUTTON' and x['role'] == 'button' and x['act'] == 'goal-detail' and x['haspopup'] == 'dialog'
                        and x['h'] >= 44 and x['w'] > 200 and '목표 상세 보기' in x['aria'] for x in home['rows'])
                and [x['title'] for x in home['rows']] == ['2027 건강 목표', '책 12권 읽기', '주말만 운동', '가벼워지기']
                and home['rows'][0]['pct'] == '39%' and '진행률 39%' in home['rows'][0]['aria']
                and home['rows'][3]['pct'] == '완료' and '달성 완료' in home['rows'][3]['aria']
                and home['rows'][0]['meta'] == '🌿 건강 · 습관 12/31 · 할 일 1/2 자동 계산'):
            ok('홈 목표 카드: 각 목표 줄이 button(role=button · 높이 %dpx · data-act=goal-detail · aria-haspopup=dialog · aria-label에 제목·진행률) · 「관리」 버튼 분리 유지 · 4줄(활성 3 → 달성 1)' % home['rows'][0]['h'])
        else:
            bad('홈 목표 카드 이상: %s' % home)
        page.screenshot(path=os.path.join(OUT, 'home-390.png'))
        json0 = page.evaluate('() => JSON.stringify(ND.App.getState())')
        page.click('.goal-card .goal-row--btn >> nth=0')
        page.wait_for_timeout(480)
        g = page.evaluate(GOAL_JS)
        json1 = page.evaluate('() => JSON.stringify(ND.App.getState())')
        if (g['modal'] == 'goaldetail' and g['modalTitle'] == '목표 상세' and g['modalSub'] == '진행률 · 연결한 습관 · 할 일'
                and g['back'] is None and g['returnTo'] is None and json0 == json1):
            ok('목표 줄 누름 → 목표 상세 시트(「목표 상세」 · 「진행률 · 연결한 습관 · 할 일」) · 여는 것만으로 상태(저장 데이터) 불변')
        else:
            bad('목표 상세 열기 이상: modal %s title %s sub %s same %s' % (g['modal'], g['modalTitle'], g['modalSub'], json0 == json1))
        hd = g['head']
        if (hd['title'] == '2027 건강 목표' and hd['status'] == '진행 중' and 'is-active' in (hd['statusCls'] or '')
                and hd['cat'] == '🌿 건강' and hd['period'] == '2026.11.21 ~ 2027.01.20'
                and hd['dday'] == 'D-30' and 'is-active' in (hd['ddayCls'] or '')
                and hd['hint'] == '목표일까지 30일 남았어요.'):
            ok('상세 머리: 「2027 건강 목표」 · 진행 중 · 🌿 건강 · 기간 2026.11.21 ~ 2027.01.20 · D-30 · 「목표일까지 30일 남았어요.」')
        else:
            bad('상세 머리 이상: %s' % hd)
        if (g['pct'] == '39%' and g['barW'] == '39%' and g['barLab'] == '목표 진행률 39%'
                and g['detailText'] == '습관 12/31 · 할 일 1/2 자동 계산' and not g['progEmpty']
                and g['rates'] == [
                    {'id': 'goal-rate-week', 'label': '이번 주', 'value': '14%', 'sub': '1/7회'},
                    {'id': 'goal-rate-month', 'label': '이번 달', 'value': '35%', 'sub': '11/31회'},
                    {'id': 'goal-rate-30', 'label': '최근 30일', 'value': '40%', 'sub': '12/30회'}]
                and g['ratesNote'] == '연결한 습관 2개의 달성률을 합쳐 계산했어요.'):
            ok('진행률 요약: 39%% 막대+숫자(기존 goalProgress 재사용) · 「습관 12/31 · 할 일 1/2 자동 계산」 · '
               '이번 주 14%%(1/7회) · 이번 달 35%%(11/31회) · 최근 30일 40%%(12/30회) · 합산 안내')
        else:
            bad('진행률 요약 이상: %s / %s / %s' % (g['pct'], g['barW'], g['rates']))
        hb = g['habits']
        if (g['habitCount'] == 2 and all(x['tag'] == 'BUTTON' and x['role'] == 'button' and x['act'] == 'habit-detail'
                                          and x['haspopup'] == 'dialog' and x['h'] >= 44 and x['w'] > 200
                                          and '상세 보기' in x['aria'] for x in hb)
                and hb[0]['title'] == '🌿 아침 스트레칭' and hb[0]['today'] == '오늘 완료' and 'is-done' in hb[0]['todayCls']
                and hb[0]['stats'] == ['🔥 6일 연속', '최근 7일 100%', '최근 30일 43%']
                and '6일 연속' in hb[0]['aria'] and '최근 30일 43%' in hb[0]['aria']
                and hb[1]['title'] == '🌿 주말 산책' and hb[1]['today'] == '오늘은 쉬는 날' and 'is-rest' in hb[1]['todayCls']
                and hb[1]['stats'] == ['🔥 1일 연속', '최근 7일 50%', '최근 30일 33%']
                and g['habitsNote'] == '2개 · 눌러서 자세히' and g['habitsEmpty'] is None):
            ok('연결한 습관 2개: 각 줄 button(44px · data-act=habit-detail · aria-label) · 아침 스트레칭(오늘 완료 · 🔥 6일 연속 · 최근 7일 100%% · 최근 30일 43%%) · '
               '주말 산책(오늘은 쉬는 날 · 🔥 1일 연속 · 최근 7일 50%% · 최근 30일 33%%)')
        else:
            bad('연결한 습관 UI 이상: %s' % hb)
        if (g['tasksNote'] == '1/2 완료' and len(g['tasks']) == 2
                and g['tasks'][0]['title'] == '건강 검진 예약하기' and g['tasks'][0]['date'] == '12월 21일'
                and g['tasks'][0]['done'] == '0' and 'is-done' not in g['tasks'][0]['cls']
                and g['tasks'][1]['title'] == '아침 스트레칭 하기' and g['tasks'][1]['date'] == '12월 20일'
                and g['tasks'][1]['done'] == '1' and 'is-done' in g['tasks'][1]['cls'] and g['tasksEmpty'] is None
                and g['reason'] == '올해는 꾸준히 움직이고 싶어요' and g['reasonEmpty'] is None):
            ok('연결한 할 일(1/2 완료 · 미완료 먼저 2줄) · 목표 이유(올해는 꾸준히 움직이고 싶어요) 표시')
        else:
            bad('할 일/이유 UI 이상: %s / %s / %s' % (g['tasksNote'], g['tasks'], g['reason']))
        ft = g['foot']
        if ([x['t'] for x in ft] == ['목표 수정', '완료', '닫기'] and [x['act'] for x in ft] == ['goal-edit', 'goal-done', 'modal-close']
                and all(x['h'] >= 44 for x in ft) and len(set(x['top'] for x in ft)) == 1):
            ok('하단 버튼 3개: 「목표 수정」·「완료」·「닫기」 모두 44px 이상 · 한 줄 (%s)' % '·'.join('%dpx' % x['h'] for x in ft))
        else:
            bad('하단 버튼 이상: %s' % ft)
        page.screenshot(path=os.path.join(OUT, 'goal-detail-390.png'))
        page.evaluate("() => { const b = document.querySelector('.modal__body'); b.scrollTop = b.scrollHeight; }")
        page.wait_for_timeout(220)
        page.screenshot(path=os.path.join(OUT, 'goal-detail-bottom-390.png'))
        page.evaluate("() => { document.querySelector('.modal__body').scrollTop = 0; }")
        page.wait_for_timeout(140)

        # ── B. 연결한 습관 → v1.21.0 습관 상세 → 닫으면 목표 상세로 복귀 (+ 공유 카드 체인)
        page.click('#goal-habits .gd-habit >> nth=0')
        page.wait_for_timeout(500)
        hd1 = page.evaluate("""() => ({modal: ND.App.ui.modal && ND.App.ui.modal.type, back: ND.App.ui.modal && ND.App.ui.modal.back && ND.App.ui.modal.back.type,
          title: (document.getElementById('modal-title') || {}).textContent, head: (document.querySelector('.hd-head__title') || {}).textContent,
          chip: (document.getElementById('habit-today') || {}).textContent, chipTag: (document.getElementById('habit-today') || {}).tagName,
          grid: document.querySelectorAll('#habit-grass-grid .hd-cell').length, sum: Array.from(document.querySelectorAll('.hd-sum__value')).map(x => x.textContent),
          foot: Array.from(document.querySelectorAll('.modal__foot .btn')).map(x => x.textContent.trim())})""")
        if (hd1['modal'] == 'habitdetail' and hd1['back'] == 'goaldetail' and hd1['title'] == '습관 상세'
                and hd1['head'] == '아침 스트레칭' and hd1['chip'] == '오늘 완료' and hd1['chipTag'] == 'BUTTON'
                and hd1['grid'] == 84 and hd1['sum'] == ['6일', '6일', '43%']
                and hd1['foot'] == ['습관 수정', '공유 카드', '닫기']):
            ok('연결한 습관 누름 → v1.21.0 습관 상세 시트(아침 스트레칭 · 오늘 완료 버튼 · 84칸 · 요약 6일/6일/43%% · 하단 3버튼) · back=goaldetail')
        else:
            bad('습관 상세 이동 이상: %s' % hd1)
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(420)
        back1 = page.evaluate("() => ({modal: ND.App.ui.modal && ND.App.ui.modal.type, title: (document.getElementById('goal-detail-title') || {}).textContent, back: ND.App.ui.modal && ND.App.ui.modal.back && ND.App.ui.modal.back.type, habits: document.querySelectorAll('#goal-habits .gd-habit').length})")
        if back1['modal'] == 'goaldetail' and back1['title'] == '2027 건강 목표' and back1['back'] is None and back1['habits'] == 2:
            ok('습관 상세 「닫기」 → 목표 상세 시트로 복귀(같은 목표 · 연결 습관 2개 유지)')
        else:
            bad('목표 상세 복귀 이상: %s' % back1)

        # 두 번째 습관(쉬는 날) → 공유 카드 → 닫기 → 습관 상세 → 닫기 → 목표 상세 (체인 유지)
        page.click('#goal-habits .gd-habit >> nth=1')
        page.wait_for_timeout(480)
        hd2 = page.evaluate("""() => ({modal: ND.App.ui.modal && ND.App.ui.modal.type, head: (document.querySelector('.hd-head__title') || {}).textContent,
          chip: (document.getElementById('habit-today') || {}).textContent, chipTag: (document.getElementById('habit-today') || {}).tagName})""")
        page.click('.modal__foot [data-act="habit-share-open"]')
        page.wait_for_function("() => ND.App.ui.habitShare && ND.App.ui.habitShare.status === 'ready'", timeout=10000)
        page.wait_for_timeout(260)
        share = page.evaluate("() => ({modal: ND.App.ui.modal && ND.App.ui.modal.type, returnTo: ND.App.ui.returnTo && ND.App.ui.returnTo.type, title: (document.getElementById('modal-title') || {}).textContent})")
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(400)
        c1 = page.evaluate("() => ({modal: ND.App.ui.modal && ND.App.ui.modal.type, head: (document.querySelector('.hd-head__title') || {}).textContent})")
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(420)
        c2 = page.evaluate("() => ({modal: ND.App.ui.modal && ND.App.ui.modal.type, title: (document.getElementById('goal-detail-title') || {}).textContent})")
        if (hd2['modal'] == 'habitdetail' and hd2['head'] == '주말 산책' and hd2['chip'] == '오늘은 쉬는 날' and hd2['chipTag'] == 'SPAN'
                and share['modal'] == 'habitshare' and share['returnTo'] == 'habitdetail' and share['title'] == '습관 리포트 공유 카드'
                and c1['modal'] == 'habitdetail' and c1['head'] == '주말 산책'
                and c2['modal'] == 'goaldetail' and c2['title'] == '2027 건강 목표'):
            ok('쉬는 날 습관(주말 산책 · span 「오늘은 쉬는 날」) → 공유 카드 시트 → 닫기 → 습관 상세 → 닫기 → 목표 상세: 겹친 시트 체인 유지')
        else:
            bad('시트 체인 이상: %s / %s / %s / %s' % (hd2, share, c1, c2))

        # ── C. 목표 수정 → 취소/저장 후 목표 상세 복귀
        page.click('.modal__foot [data-act="goal-edit"]')
        page.wait_for_timeout(440)
        ed = page.evaluate("""() => ({modal: ND.App.ui.modal && ND.App.ui.modal.type, back: ND.App.ui.modal && ND.App.ui.modal.back && ND.App.ui.modal.back.type,
          title: (document.getElementById('modal-title') || {}).textContent, gtitle: (document.getElementById('g-title') || {}).value,
          reason: (document.getElementById('g-reason') || {}).value,
          foot: Array.from(document.querySelectorAll('.modal__foot .btn')).map(x => x.textContent.trim())})""")
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(420)
        ed_back = page.evaluate(GOAL_JS)
        page.click('.modal__foot [data-act="goal-edit"]')
        page.wait_for_timeout(420)
        page.fill('#g-reason', '매일 조금씩 움직이기')
        page.click('[data-act="goal-save"]')
        page.wait_for_timeout(560)
        ed_saved = page.evaluate(GOAL_JS)
        if (ed['modal'] == 'goal' and ed['back'] == 'goaldetail' and ed['title'] == '목표 수정'
                and ed['gtitle'] == '2027 건강 목표' and ed['reason'] == '올해는 꾸준히 움직이고 싶어요'
                and ed['foot'] == ['삭제', '취소', '저장']
                and ed_back['modal'] == 'goaldetail' and ed_back['reason'] == '올해는 꾸준히 움직이고 싶어요'
                and ed_saved['modal'] == 'goaldetail' and ed_saved['reason'] == '매일 조금씩 움직이기'
                and ed_saved['logic']['reason'] == '매일 조금씩 움직이기'
                and any(x['id'] == seed['g1Id'] and x['reason'] == '매일 조금씩 움직이기' for x in ed_saved['state']['goals'])
                and any('목표를 저장했어요' in t for t in ed_saved['toasts'])):
            ok('「목표 수정」 → 편집 시트(제목·이유 채워짐 · back=goaldetail) → 「취소」 목표 상세 복귀(변경 없음) · 이유 고쳐 「저장」 → 목표 상세 복귀 + 새 이유 즉시 반영')
        else:
            bad('목표 수정 왕복 이상: %s / %s / %s' % (ed, ed_back.get('reason'), ed_saved.get('reason')))

        # ── D. 완료/되돌리기 토글 — 시트 즉시 재렌더 · 스크롤 유지 · XP·별·원장 불변
        before = page.evaluate(GOAL_JS)
        max_sc = before['maxScroll']
        target_sc = min(300, max_sc)
        page.evaluate("(sc) => { const b = document.querySelector('.modal__body'); b.scrollTop = sc; }", target_sc)
        page.wait_for_timeout(160)
        sc_before = page.evaluate("() => document.querySelector('.modal__body').scrollTop")
        page.click('#goal-done-btn')
        page.wait_for_timeout(560)
        done1 = page.evaluate(GOAL_JS)
        if (done1['modal'] == 'goaldetail' and done1['head']['status'] == '달성 완료' and 'is-done' in (done1['head']['statusCls'] or '')
                and done1['pct'] == '100%' and done1['barW'] == '100%' and done1['detailText'] == '완료한 목표예요'
                and done1['head']['dday'] == '12월 21일 달성' and 'is-done' in (done1['head']['ddayCls'] or '')
                and done1['head']['hint'] == '목표를 이뤘어요. 되돌리기를 누르면 다시 진행 중으로 바뀌어요.'
                and done1['foot'][1]['t'] == '되돌리기' and done1['foot'][1]['act'] == 'goal-done'
                and any(x['id'] == seed['g1Id'] and x['status'] == 'done' and x['doneAt'] for x in done1['state']['goals'])
                and done1['state']['xp'] == seed['xp0'] and done1['state']['points'] == seed['points0']
                and done1['state']['ledgerN'] == seed['ledgerN0']
                and abs(done1['scroll'] - min(sc_before, done1['maxScroll'])) <= 2 and sc_before > 0
                and any('목표를 이뤘어요! 정말 멋져요' in t for t in done1['toasts'])):
            ok('「완료」: 목표 달성 완료 토글(기존 L.toggleGoalDone) · 시트 즉시 재렌더(달성 완료 · 100%% · 완료한 목표예요 · 12월 21일 달성 · 「되돌리기」) · '
               '스크롤 %dpx 유지 · XP·별·원장 그대로(보상 규칙 변경 없음)' % sc_before)
        else:
            bad('완료 토글 이상: %s' % ({k: done1[k] for k in ('head', 'pct', 'barW', 'detailText', 'foot', 'scroll', 'toasts')} | {'xp': done1['state']['xp'], 'points': done1['state']['points'], 'ledgerN': done1['state']['ledgerN'], 'sc_before': sc_before, 'max_sc': max_sc, 'goals': done1['state']['goals']}))
        page.screenshot(path=os.path.join(OUT, 'goal-detail-done-390.png'))
        page.evaluate("() => { document.querySelector('.modal__body').scrollTop = 0; }")
        page.wait_for_timeout(130)
        page.click('#goal-done-btn')
        page.wait_for_timeout(560)
        undone = page.evaluate(GOAL_JS)
        if (undone['modal'] == 'goaldetail' and undone['head']['status'] == '진행 중' and undone['pct'] == '39%'
                and undone['detailText'] == '습관 12/31 · 할 일 1/2 자동 계산'
                and undone['head']['dday'] == 'D-30' and undone['foot'][1]['t'] == '완료'
                and any(x['id'] == seed['g1Id'] and x['status'] == 'active' and not x['doneAt'] for x in undone['state']['goals'])
                and undone['state']['xp'] == seed['xp0'] and undone['state']['points'] == seed['points0']
                and undone['state']['ledgerN'] == seed['ledgerN0']
                and any('목표를 다시 진행 중으로 되돌렸어요' in t for t in undone['toasts'])):
            ok('「되돌리기」: 다시 진행 중(39%% · 습관 12/31 · 할 일 1/2 자동 계산 · D-30 · 「완료」) · XP·별·원장 그대로')
        else:
            bad('되돌리기 이상: %s / %s' % ({k: undone[k] for k in ('head', 'pct', 'detailText', 'foot')}, undone['toasts']))
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(360)
        if page.evaluate("() => ND.App.ui.modal") is None:
            ok('목표 상세 「닫기」 → 시트 닫힘(홈 목표 카드 39%%로 복귀)')
        else:
            bad('목표 상세 닫기 이상')

        # ── E. 목표 관리 목록: 각 항목 상세 버튼 + 수정/완료/삭제 버튼 분리 · 닫으면 목록 복귀
        page.click('.goal-card__head [data-act="goals-open"]')
        page.wait_for_timeout(520)
        gm = page.evaluate(GOALS_MODAL_JS)
        exp_titles = ['2027 건강 목표', '책 12권 읽기', '주말만 운동', '가벼워지기']
        acts0 = gm['items'][0]['acts'] if gm['items'] else []
        if (gm['modal'] == 'goals' and gm['title'] == '2027 목표' and gm['count'] == 4
                and [x['title'] for x in gm['items']] == exp_titles
                and all(x['hit'] and x['hit']['tag'] == 'BUTTON' and x['hit']['role'] == 'button' and x['hit']['act'] == 'goal-detail'
                        and x['hit']['haspopup'] == 'dialog' and x['hit']['h'] >= 44 and x['hit']['w'] > 200
                        and '목표 상세 보기' in x['hit']['aria'] and (('진행률' in x['hit']['aria']) or ('달성 완료' in x['hit']['aria']))
                        for x in gm['items'])
                and all([b['act'] for b in x['acts']] == ['goal-edit', 'goal-done', 'goal-delete']
                        and not any(b['inHit'] for b in x['acts']) and all(b['inActions'] for b in x['acts']) for x in gm['items'])
                and [b['t'] for b in acts0] == ['수정', '완료', '삭제']
                and [b['t'] for b in gm['items'][3]['acts']] == ['수정', '되돌리기', '삭제']):
            ok('목표 관리 목록: 카드 본문이 button(role=button · 44px · data-act=goal-detail · aria-label) · 수정·완료/되돌리기·삭제 버튼은 본문 밖 별도 유지 · 4개(활성 3 → 달성 1)')
        else:
            bad('목표 관리 목록 이상: %s' % gm)
        page.screenshot(path=os.path.join(OUT, 'goals-modal-390.png'))

        page.click('#modal-root .goal-item__hit >> nth=0')
        page.wait_for_timeout(500)
        from_list = page.evaluate(GOAL_JS)
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(420)
        back_list = page.evaluate("() => ({modal: ND.App.ui.modal && ND.App.ui.modal.type, back: ND.App.ui.modal && ND.App.ui.modal.back && ND.App.ui.modal.back.type, items: document.querySelectorAll('#modal-root .goal-item').length})")
        if (from_list['modal'] == 'goaldetail' and from_list['back'] == 'goals' and from_list['head']['title'] == '2027 건강 목표'
                and back_list['modal'] == 'goals' and back_list['items'] == 4):
            ok('목록 항목 누름 → 목표 상세(back=goals) → 「닫기」 → 목표 관리 목록으로 복귀(4개 유지)')
        else:
            bad('목록→상세→목록 이상: %s / %s' % (from_list['back'], back_list))
        page.click('#modal-root [data-act="goal-edit"] >> nth=0')
        page.wait_for_timeout(440)
        ed2 = page.evaluate("() => ({modal: ND.App.ui.modal && ND.App.ui.modal.type, title: (document.getElementById('modal-title') || {}).textContent, ret: ND.App.ui.returnTo && ND.App.ui.returnTo.type})")
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(440)
        ed2_back = page.evaluate("() => ({modal: ND.App.ui.modal && ND.App.ui.modal.type, title: (document.getElementById('modal-title') || {}).textContent})")
        if (ed2['modal'] == 'goal' and ed2['title'] == '목표 수정' and ed2['ret'] == 'goals'
                and ed2_back['modal'] == 'goals' and ed2_back['title'] == '2027 목표'):
            ok('목록의 「수정」 버튼(본문 버튼과 분리) → 목표 편집 → 「취소」 → 목표 목록 복귀(기존 동작 유지)')
        else:
            bad('목록 수정 버튼 이상: %s / %s' % (ed2, ed2_back))
        page.click('.modal__head [data-act="modal-close"]')
        page.wait_for_timeout(360)

        # ── F. 빈 상태 목표들 (직접 맞춤·지남 · 진행 기록 없음 · 달성)
        open_goal_from_home(page, '책 12권 읽기')
        e2 = page.evaluate(GOAL_JS)
        if (e2['modal'] == 'goaldetail' and e2['head']['title'] == '책 12권 읽기' and e2['head']['status'] == '진행 중'
                and e2['head']['cat'] == '✨ 자기계발' and e2['head']['period'] == '2026.12.01 ~ 2026.12.18'
                and e2['head']['dday'] == 'D+3' and 'is-over' in (e2['head']['ddayCls'] or '')
                and e2['head']['hint'] == '목표일에서 3일 지났어요. 조금만 더 이어가요.'
                and e2['pct'] == '40%' and e2['barW'] == '40%' and e2['detailText'] == '직접 맞춘 진행률' and not e2['progEmpty']
                and all(x['value'] == '–' and x['sub'] == '예정일 없음' for x in e2['rates'])
                and e2['ratesNote'] == '연결한 습관이 없어 습관 달성률은 아직 없어요.'
                and e2['habitCount'] == 0 and e2['habitsNote'] == '연결 없음'
                and e2['habitsEmpty'] == '연결한 습관이 없어요. 목표를 수정해서 함께할 습관을 골라보세요.'
                and e2['tasksNote'] == '할 일 연결 꺼짐'
                and e2['tasksEmpty'] == '같은 카테고리 할 일 포함이 꺼져 있어요. 목표를 수정해서 켜면 할 일 완료율도 진행률에 들어가요.'
                and e2['reason'] is None
                and e2['reasonEmpty'] == '적어 둔 이유가 없어요. 목표를 수정해서 한 줄 남겨보세요.'
                and [x['t'] for x in e2['foot']] == ['목표 수정', '완료', '닫기']):
            ok('빈 상태 g2: D+3(지남) · 직접 맞춤 40%% · 달성률 3칸 – · 습관 없음 안내 · 할 일 연결 꺼짐 안내 · 이유 없음 안내')
        else:
            bad('빈 상태 g2 이상: %s' % {k: e2[k] for k in ('head', 'pct', 'detailText', 'rates', 'ratesNote', 'habitsNote', 'habitsEmpty', 'tasksNote', 'tasksEmpty', 'reasonEmpty')})
        page.screenshot(path=os.path.join(OUT, 'goal-detail-empty-390.png'))
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(360)

        open_goal_from_home(page, '주말만 운동')
        e4 = page.evaluate(GOAL_JS)
        if (e4['modal'] == 'goaldetail' and e4['head']['title'] == '주말만 운동' and e4['head']['cat'] == '📚 일·공부'
                and e4['head']['dday'] == 'D-DAY' and 'is-today' in (e4['head']['ddayCls'] or '')
                and e4['head']['hint'] == '오늘이 목표일이에요. 여기까지의 기록을 돌아봐요.'
                and e4['head']['period'] == '2026.12.21 ~ 2026.12.21'
                and e4['pct'] == '0%' and e4['detailText'] == '연결된 습관·할 일 기록이 아직 없어요'
                and e4['progEmpty'] and e4['progEmptyText'] == '아직 진행 기록이 없어요. 연결한 습관을 체크하거나 같은 카테고리 할 일을 마치면 진행률이 채워져요.'
                and [x['value'] for x in e4['rates']] == ['0%', '0%', '0%']
                and [x['sub'] for x in e4['rates']] == ['0/1회', '0/4회', '0/5회']
                and e4['ratesNote'] == '연결한 습관 1개의 달성률을 합쳐 계산했어요.'
                and e4['habitCount'] == 1 and e4['habits'][0]['title'] == '📚 일요일 정리'
                and e4['habits'][0]['today'] == '오늘은 쉬는 날' and 'is-rest' in e4['habits'][0]['todayCls']
                and e4['habits'][0]['stats'] == ['연속 0일', '최근 7일 0%', '최근 30일 0%']
                and e4['tasksNote'] == '기간 내 할 일 없음'
                and e4['tasksEmpty'] == '이 기간에 \u201c일·공부\u201d 할 일이 없어요. 할 일을 마치면 완료율이 진행률에 함께 들어가요.'
                and e4['reasonEmpty'] == '적어 둔 이유가 없어요. 목표를 수정해서 한 줄 남겨보세요.'):
            ok('빈 상태 g4: D-DAY · 진행 기록 없음 0%%(안내 배너) · 달성률 3칸 0%%(1/1·4/4·5/5회) · 습관 1개(쉬는 날 · 연속 0일) · 일·공부 할 일 없음 안내')
        else:
            bad('빈 상태 g4 이상: %s' % {k: e4[k] for k in ('head', 'pct', 'detailText', 'progEmpty', 'progEmptyText', 'rates', 'ratesNote', 'habits', 'tasksNote', 'tasksEmpty', 'reasonEmpty')})
        page.screenshot(path=os.path.join(OUT, 'goal-detail-noday-390.png'))
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(360)

        open_goal_from_home(page, '가벼워지기')
        e3 = page.evaluate(GOAL_JS)
        if (e3['modal'] == 'goaldetail' and e3['head']['title'] == '가벼워지기' and e3['head']['status'] == '달성 완료'
                and 'is-done' in (e3['head']['statusCls'] or '') and e3['pct'] == '100%' and e3['barW'] == '100%'
                and e3['detailText'] == '완료한 목표예요' and e3['head']['dday'] == '12월 21일 달성'
                and 'is-done' in (e3['head']['ddayCls'] or '')
                and e3['head']['hint'] == '목표를 이뤘어요. 되돌리기를 누르면 다시 진행 중으로 바뀌어요.'
                and e3['reason'] == '몸을 가볍게' and e3['habitCount'] == 0 and e3['habitsEmpty'] is not None
                and e3['tasksNote'] == '할 일 연결 꺼짐'
                and [x['t'] for x in e3['foot']] == ['목표 수정', '되돌리기', '닫기']):
            ok('달성한 목표 g3: 「달성 완료」 · 100%% · 「완료한 목표예요」 · 12월 21일 달성 · 하단 「되돌리기」 · 이유 표시')
        else:
            bad('달성한 목표 g3 이상: %s' % {k: e3[k] for k in ('head', 'pct', 'barW', 'detailText', 'reason', 'foot')})
        page.screenshot(path=os.path.join(OUT, 'goal-detail-donegoal-390.png'))
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(360)

        # 없는 목표
        page.evaluate("() => ND.App.actions['goal-detail']({ getAttribute: () => 'goal_nope' })")
        page.wait_for_timeout(320)
        miss = page.evaluate("() => ({modal: ND.App.ui.modal && ND.App.ui.modal.type, toasts: Array.from(document.querySelectorAll('.toast__text')).map(x => x.textContent)})")
        if miss['modal'] is None and any('목표를 찾지 못했어요' in t for t in miss['toasts']):
            ok('없는 목표 id → 상세 시트 열지 않고 토스트 「목표를 찾지 못했어요.」')
        else:
            bad('없는 목표 처리 이상: %s' % miss)

        # ── G. 390 · 320 레이아웃 (홈 목표 카드 · 상세 · 빈 상태 · 목표 목록)
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.wait_for_timeout(300)
            page.evaluate(SEED_MAIN, {})
            page.wait_for_timeout(480)
            page.evaluate("() => { const c = document.querySelector('.goal-card'); if (c) c.scrollIntoView({block: 'start'}); }")
            page.wait_for_timeout(200)
            c0 = page.evaluate(CLIP_CHECK)
            l0 = page.evaluate(LINE_ANALYZE, '.goal-card')
            over_rows = page.evaluate("""() => Array.from(document.querySelectorAll('.goal-card .goal-row--btn')).filter(x => x.scrollWidth > x.clientWidth + 1).map(x => String(x.className).slice(0, 30))""")
            page.evaluate("() => { const r = document.querySelector('.goal-card .goal-row--btn'); if (r) r.click(); }")
            page.wait_for_timeout(480)
            c1 = page.evaluate(CLIP_CHECK)
            l1 = page.evaluate(LINE_ANALYZE, '#modal-root')
            ov = page.evaluate("""() => Array.from(document.querySelectorAll('.gd-tag, .gd-sum__item, .gd-sum__value, .gd-habit, .gd-habit__top, .gd-task, .gd-empty, .gd-prog__pct, .gd-prog__detail, .gd-head__hint, .modal__foot .btn')).filter(x => x.scrollWidth > x.clientWidth + 1).map(x => String(x.className).slice(0, 30) + ':' + x.scrollWidth + '>' + x.clientWidth)""")
            foot_ok = page.evaluate("""() => { const bs = Array.from(document.querySelectorAll('.modal__foot .btn')); return {h: bs.map(x => Math.round(x.getBoundingClientRect().height)), ws: bs.map(x => Math.round(x.getBoundingClientRect().width)), sameRow: new Set(bs.map(x => Math.round(x.getBoundingClientRect().top))).size === 1}; }""")
            if w == 320:
                page.screenshot(path=os.path.join(OUT, 'goal-detail-320.png'))
                page.evaluate("() => { const b = document.querySelector('.modal__body'); b.scrollTop = b.scrollHeight; }")
                page.wait_for_timeout(200)
                page.screenshot(path=os.path.join(OUT, 'goal-detail-bottom-320.png'))
                page.evaluate("() => { document.querySelector('.modal__body').scrollTop = 0; }")
                page.wait_for_timeout(120)
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(300)
            open_goal_from_home(page, '책 12권 읽기')
            c2 = page.evaluate(CLIP_CHECK)
            l2 = page.evaluate(LINE_ANALYZE, '#modal-root')
            ov2 = page.evaluate("""() => Array.from(document.querySelectorAll('.gd-empty, .gd-tag, .modal__foot .btn')).filter(x => x.scrollWidth > x.clientWidth + 1).map(x => String(x.className).slice(0, 30))""")
            if w == 320:
                page.screenshot(path=os.path.join(OUT, 'goal-detail-empty-320.png'))
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(300)
            open_goal_from_home(page, '주말만 운동')
            c3 = page.evaluate(CLIP_CHECK)
            l3 = page.evaluate(LINE_ANALYZE, '#modal-root')
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(300)
            page.click('.goal-card__head [data-act="goals-open"]')
            page.wait_for_timeout(500)
            c4 = page.evaluate(CLIP_CHECK)
            l4 = page.evaluate(LINE_ANALYZE, '#modal-root')
            ov4 = page.evaluate("""() => Array.from(document.querySelectorAll('.goal-item__hit, .goal-item__actions .btn, .goal-item__title')).filter(x => x.scrollWidth > x.clientWidth + 1).map(x => String(x.className).slice(0, 30))""")
            if w == 320:
                page.screenshot(path=os.path.join(OUT, 'goals-modal-320.png'))
            page.click('.modal__head [data-act="modal-close"]')
            page.wait_for_timeout(260)

            if all(c['sw'] <= c['cw'] + 1 and not c['over'] for c in (c0, c1, c2, c3, c4)) and not ov and not ov2 and not ov4 and not over_rows:
                ok('%d×%d 넘침 0 (홈 목표 카드 · 상세 · 빈 상태 g2/g4 · 목표 목록 · 칸 내부 가로 넘침 0)' % (w, h))
            else:
                bad('%d×%d 넘침: %s %s %s %s %s' % (w, h, [c['over'][:2] or c['sw'] for c in (c0, c1, c2, c3, c4)], ov[:3], ov2[:3], ov4[:3], over_rows[:3]))
            if all(x >= 44 for x in foot_ok['h']) and foot_ok['sameRow']:
                ok('%d×%d 하단 버튼 3개(목표 수정·완료·닫기): 모두 44px 이상 · 한 줄 유지 (%s)' % (w, h, '·'.join('%dpx' % x for x in foot_ok['h'])))
            else:
                bad('%d×%d 하단 버튼 배치 이상: %s' % (w, h, foot_ok))
            mids = l0['mids'] + l1['mids'] + l2['mids'] + l3['mids'] + l4['mids']
            orph = l0['orphans'] + l1['orphans'] + l2['orphans'] + l3['orphans'] + l4['orphans']
            if not orph and not mids:
                ok('%d×%d 고아 줄 0 · 단어 중간 줄바꿈 0 (홈 목표 카드 · 상세 · 빈 상태 · 목표 목록 · 글줄 %d개)' % (w, h, l0['blocks'] + l1['blocks'] + l2['blocks'] + l3['blocks'] + l4['blocks']))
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
        missreq = [u for u in failed if 'favicon' not in u]
        if not missreq:
            ok('실패한 요청 0')
        else:
            bad('실패한 요청: %s' % missreq[:3])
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
        home = page.evaluate(HOME_JS)
        page.evaluate("() => { const r = document.querySelector('.goal-card .goal-row--btn'); if (r) r.click(); }")
        page.wait_for_timeout(500)
        g = page.evaluate(GOAL_JS)
        page.click('#goal-habits .gd-habit >> nth=0')
        page.wait_for_timeout(480)
        hd = page.evaluate("() => ({modal: ND.App.ui.modal && ND.App.ui.modal.type, back: ND.App.ui.modal && ND.App.ui.modal.back && ND.App.ui.modal.back.type, head: (document.querySelector('.hd-head__title') || {}).textContent, cells: document.querySelectorAll('#habit-grass-grid .hd-cell').length})")
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(420)
        back = page.evaluate("() => ({modal: ND.App.ui.modal && ND.App.ui.modal.type, title: (document.getElementById('goal-detail-title') || {}).textContent})")
        page.click('#goal-done-btn')
        page.wait_for_timeout(560)
        dd = page.evaluate(GOAL_JS)
        if (ver == '1.37.0' and len(home['rows']) == 4 and home['rows'][0]['tag'] == 'BUTTON'
                and g['modal'] == 'goaldetail' and g['head']['title'] == '2027 건강 목표' and g['pct'] == '39%'
                and g['detailText'] == '습관 12/31 · 할 일 1/2 자동 계산' and g['habitCount'] == 2
                and g['habits'][0]['stats'] == ['🔥 6일 연속', '최근 7일 100%', '최근 30일 43%']
                and g['tasksNote'] == '1/2 완료' and g['reason'] == '올해는 꾸준히 움직이고 싶어요'
                and hd['modal'] == 'habitdetail' and hd['back'] == 'goaldetail' and hd['head'] == '아침 스트레칭' and hd['cells'] == 84
                and back['modal'] == 'goaldetail' and back['title'] == '2027 건강 목표'
                and dd['head']['status'] == '달성 완료' and dd['pct'] == '100%' and dd['foot'][1]['t'] == '되돌리기'
                and dd['state']['xp'] == seed['xp0'] and dd['state']['points'] == seed['points0']
                and dd['state']['ledgerN'] == seed['ledgerN0'] and not derr and not dfail):
            ok('dist 단일 파일: 버전 1.37.0 · 홈 목표 줄 버튼 → 목표 상세(39%% · 습관 2 · 1/2 완료 · 이유) → 습관 상세(84칸) → 닫기 복귀 → 완료 토글(100%% · 되돌리기 · XP·별·원장 불변) · 오류 0 (assets 없이)')
        else:
            bad('dist 단일 파일 이상: ver %s / rows %s / %s / %s / %s / %s / err %s %s' % (ver, len(home['rows']), g['pct'], g['habitCount'], hd, back, dd['head']['status'], derr[:2], dfail[:2]))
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
    print('1.37.0 목표 상세(진행률·연결한 습관·할 일) 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
