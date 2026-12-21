#!/usr/bin/env python3
"""NOAH Daily 1.12.0 신규 검증: 이번 달 리포트 + 치비 교체 후속 디테일.

확인 항목
  · 정적: 버전 1.12.0 · sw 캐시 noah-daily-v1.12.0-1 · dist 1.12.0/3,000KB 미만/data URI 93 ·
    logic(monthPeriod·monthReport·monthCompare·monthReportLine·categoryRangeStats) ·
    app(monthLinkHtml·modalMonthReport·modalMonthShare·month-report-open·month-share-save) ·
    sharecard(monthStats·buildMonth·monthPng·monthFileName) · css(keep-all·balance·month-cmp·≤360 수정) ·
    docs/v1.12.0.md·docs/v1.12.0-references.md·README · 캐릭터 탭 XP 라벨 'XP' 보완
  · 로직(고정 날짜 픽스처, asOfKey): 이번 달 요약(루틴 평균 달성률·완료·완벽한 날·최고 연속·활발한 요일·
    잘 지킨 카테고리·기분 분포) · 지난달 같은 기간 비교(+ / - / 그대로 / 기록 없음) ·
    말일 보정(11월 30일·2월 28일·윤년 2월 29일) · 1일 경계 · 빈 상태(기록 0) · 지난 달 전체 비교 ·
    한 줄 총평 조건 8종이 모두 다른 문구
  · 화면(390×844·320×568): 통계 탭 이번 달 섹션 위 「이번 달 리포트 보기」 진입(주간 리포트와 구분) →
    리포트 모달(값 일치·지난달 비교·기분·총평) → 공유 카드 미리보기 → PNG 저장(다운로드 1080×1440) ·
    빈 상태 안내 · 390/320 넘침 0 · 고아 줄·단어 중간 줄바꿈 0(모든 탭 + 이번 달 리포트 모달) ·
    캐릭터 탭 XP 라벨 · 공유 카드 픽셀 확인 · 콘솔·페이지·요청 오류 0
  · dist 단일 파일(assets 없이): 1.12.0 실행·이번 달 리포트·공유 카드 PNG
"""
import functools
import http.server
import os
import re
import socketserver
import sys
import threading

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v1120test')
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


# ── 화면용 픽스처: 2026-12-01~21 할 일 2개/일 · 습관 3종 · 기분·일기 21일 ----------
SEED = r"""(opts) => {
  opts = opts || {};
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: opts.cid || 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  ND.SHOP.forEach(it => {
    if (['hat','top','glasses','accessory','furniture','wallpaper','floor','background'].indexOf(it.cat) >= 0 &&
        st.inventory.owned.indexOf(it.id) < 0) st.inventory.owned.push(it.id);
  });
  const eq = opts.eq || {};
  ['hat','glasses','top','accessory'].forEach(k => { st.inventory.equipped[k] = eq[k] || null; });
  if (opts.room) Object.keys(opts.room).forEach(k => { st.inventory.room[k] = opts.room[k]; });
  const y = 2026, m = 11; // 12월
  const pad = n => (n < 10 ? '0' : '') + n;
  const cats = ['work','health','home','self','social','etc'];
  const titles = ['책 10쪽 읽기','물 2L 마시기','책상 정리','영어 단어 20개','가족에게 연락','산책 20분','복습 노트'];
  for (let d = 1; d <= 21; d++) {
    const k = y + '-' + pad(m + 1) + '-' + pad(d);
    for (let i = 0; i < 2; i++) {
      const done = (d % 31 !== 0) && !((d === 4 || d === 11 || d === 18) && i === 1) && d !== 20;
      st.tasks.push({id: 't' + d + i, title: titles[(d + i) % titles.length], date: k, time: i ? '19:00' : null,
        priority: i ? 'important' : 'normal', category: cats[(d + i) % 6],
        memo: '', done: done, doneAt: done ? k + 'T10:00:00.000Z' : null, notify: false,
        createdAt: '2026-11-30T00:00:00.000Z', updatedAt: '2026-11-30T00:00:00.000Z', repeat: null, seriesId: null, isSeries: false});
      if (done) st.ledger['task:t' + d + i] = {xp: 10, points: 5, kind: 'task', reason: '할 일 완료', date: k};
    }
  }
  const today = ND.Logic.todayKey();
  st.tasks.push({id: 'today1', title: '오늘의 집중 공부', date: today, time: '20:00', priority: 'hard', category: 'work',
    memo: '', done: false, doneAt: null, notify: false, createdAt: '2026-12-21T00:00:00.000Z', updatedAt: '2026-12-21T00:00:00.000Z', repeat: null, seriesId: null, isSeries: false});
  st.tasks.push({id: 'today2', title: '저녁 산책', date: today, time: null, priority: 'normal', category: 'health',
    memo: '', done: true, doneAt: '2026-12-21T09:00:00.000Z', notify: false, createdAt: '2026-12-21T00:00:00.000Z', updatedAt: '2026-12-21T00:00:00.000Z', repeat: null, seriesId: null, isSeries: false});
  st.ledger['task:today2'] = {xp: 10, points: 5, kind: 'task', reason: '할 일 완료', date: today};
  st.habits.push({id: 'h1', title: '아침 스트레칭', category: 'health', days: [0,1,2,3,4,5,6], emoji: '🧘', createdAt: '2026-11-08T00:00:00.000Z'});
  st.habits.push({id: 'h2', title: '물 2L 마시기', category: 'health', days: [0,1,2,3,4,5,6], emoji: '💧', createdAt: '2026-11-08T00:00:00.000Z'});
  st.habits.push({id: 'h3', title: '영어 단어 20개', category: 'work', days: [1,2,3,4,5], emoji: '📖', createdAt: '2026-11-08T00:00:00.000Z'});
  for (let d = 1; d <= 21; d++) {
    const k = y + '-' + pad(m + 1) + '-' + pad(d);
    if (d % 7 !== 6) { st.habitLog['h1|' + k] = {done: true, doneAt: k + 'T07:00:00.000Z'}; st.ledger['habit:h1|' + k] = {xp: 10, points: 5, kind: 'habit', reason: '습관 달성', date: k}; }
    if (d % 3 !== 0) { st.habitLog['h2|' + k] = {done: true, doneAt: k + 'T09:00:00.000Z'}; st.ledger['habit:h2|' + k] = {xp: 10, points: 5, kind: 'habit', reason: '습관 달성', date: k}; }
    if (d % 5 !== 0) { st.habitLog['h3|' + k] = {done: true, doneAt: k + 'T10:00:00.000Z'}; st.ledger['habit:h3|' + k] = {xp: 10, points: 5, kind: 'habit', reason: '습관 달성', date: k}; }
  }
  const moods = [4,5,3,4,4,2,3,5,4,4,3,5,4,2,4,5,4,3,4,5,4];
  const notes = ['오늘은 산책하기 좋은 날이었다.', '책을 한 챕터 읽었다.', '조금 피곤했지만 해냈다.', '', '', '비가 와서 집에서 쉬었다.', '단어 외우기 재밌었다.'];
  for (let d = 1; d <= 21; d++) {
    const k = y + '-' + pad(m + 1) + '-' + pad(d);
    st.logs[k] = {mood: moods[d-1], note: notes[d % notes.length] || '', updatedAt: k + 'T21:00:00.000Z'};
  }
  ND.Storage.save(st); ND.App.setState(st); window.__st = st;
  if (opts.tab) { const n = document.querySelector('.nav-item[data-tab="' + opts.tab + '"]'); if (n) n.click(); }
  if (opts.charTab) { const n = document.querySelector('[data-act="char-tab"][data-tab="' + opts.charTab + '"]'); if (n) n.click(); }
}"""

EMPTY_SEED = """() => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-12-20T00:00:00.000Z'; st.progress.xp = 120;
  ND.Storage.save(st); ND.App.setState(st); window.__st = st;
  const n = document.querySelector('.nav-item[data-tab="stats"]'); if (n) n.click();
}"""

EQ = {'hat': 'ht_straw', 'glasses': 'gl_round', 'top': 'tp_knit', 'accessory': 'ac_scarf'}

CLIP_CHECK = """() => {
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
      el.getAttribute('role') === 'button';
    if (r.right > vw + 1 && interactive && !scrollableAncestor(el)) {
      res.over.push(el.tagName + '.' + String(el.className).slice(0, 24));
    }
  });
  return res;
}"""

# 고아 줄(마지막 줄이 한두 글자이거나 최대 줄 폭의 22% 미만) · 단어 중간 줄바꿈 탐지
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
      if (/\s$/.test(rawCur)) continue; /* 띄어쓰기에서 줄이 바뀐 것은 정상 */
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

# ── 로직 검증(고정 날짜 픽스처 + asOfKey) ─────────────────────────────
LOGIC_JS = r"""() => {
  const L = ND.Logic;
  const out = {};
  function base() {
    const s = ND.createState(); s.onboarded = true;
    s.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
    s.createdAt = '2026-10-01T00:00:00.000Z';
    return s;
  }
  function T(s, id, date, cat, done) {
    s.tasks.push({id: id, title: 't' + id, date: date, time: null, priority: 'normal', category: cat, memo: '',
      done: !!done, doneAt: done ? date + 'T10:00:00.000Z' : null, notify: false,
      createdAt: '2026-10-01T00:00:00.000Z', updatedAt: '2026-10-01T00:00:00.000Z', repeat: null, seriesId: null, isSeries: false});
  }
  function H(s, id, title, days) {
    s.habits.push({id: id, title: title, category: 'health', days: days, emoji: '🧘', createdAt: '2026-10-01T00:00:00.000Z'});
  }
  function log(s, key, mood, note) { s.logs[key] = {mood: mood, note: note || '', updatedAt: key + 'T21:00:00.000Z'}; }

  /* A: 12월 1~5일 + 11월 1~5일(지난달 같은 기간) */
  const A = base(); H(A, 'h1', '아침 스트레칭', [0,1,2,3,4,5,6]);
  T(A,'a1','2026-12-01','work',true); T(A,'a2','2026-12-01','work',true);
  T(A,'a3','2026-12-02','work',true); T(A,'a4','2026-12-02','health',true); T(A,'a5','2026-12-02','home',false);
  T(A,'a6','2026-12-03','work',false); T(A,'a7','2026-12-03','self',false);
  T(A,'a8','2026-12-04','self',true); T(A,'a9','2026-12-04','health',true);
  T(A,'a10','2026-12-05','health',true); T(A,'a11','2026-12-05','health',true); T(A,'a12','2026-12-05','self',true);
  A.habitLog['h1|2026-12-01'] = {done:true}; A.habitLog['h1|2026-12-02'] = {done:true}; A.habitLog['h1|2026-12-04'] = {done:true};
  log(A,'2026-12-01',5,'좋은 날'); log(A,'2026-12-02',4,'책 읽음'); log(A,'2026-12-03',4,''); log(A,'2026-12-04',3,''); log(A,'2026-12-05',1,'');
  T(A,'n1','2026-11-01','work',true); T(A,'n2','2026-11-02','work',false); T(A,'n3','2026-11-05','health',true);
  A.habitLog['h1|2026-11-01'] = {done:true}; A.habitLog['h1|2026-11-05'] = {done:true};
  const ra = L.monthReport(A, 2026, 11, '2026-12-05');
  out.A = {
    monthLabel: ra.monthLabel, from: ra.from, to: ra.to, uptoDay: ra.uptoDay, dayCount: ra.dayCount,
    avgPct: Math.round(ra.avgRate * 100), done: ra.done, total: ra.total, tasksDone: ra.tasksDone, tasksTotal: ra.tasksTotal,
    habitsDone: ra.habitsDone, habitsTotal: ra.habitsTotal, activeDays: ra.activeDays, scheduledDays: ra.scheduledDays,
    perfectDays: ra.perfectDays, bestStreak: ra.bestStreak,
    bestWeekday: ra.bestWeekday, topCategory: ra.topCategory,
    moods: {total: ra.moods.total, avg: Math.round(ra.moods.average * 10) / 10, top: ra.moods.top && ra.moods.top.value, topCount: ra.moods.top && ra.moods.top.count},
    diaryDays: ra.diaryDays, hasData: ra.hasData, records: ra.records,
    compare: ra.compare, line: L.monthReportLine(ra),
    level: ra.days.map(d => d.level)
  };

  /* B: 이번 달이 약하고 지난달이 강함 → 음수 비교 */
  const B = base(); H(B, 'h1', '아침 스트레칭', [0,1,2,3,4,5,6]);
  T(B,'b1','2026-12-01','work',true); T(B,'b2','2026-12-01','work',false); T(B,'b3','2026-12-02','work',false); T(B,'b4','2026-12-02','work',false);
  for (let d = 1; d <= 3; d++) { const k = '2026-11-0' + d; B.habitLog['h1|' + k] = {done:true}; T(B, 'bn' + d, k, 'health', true); }
  /* 11월 1~3일: 매일 (할 일 1 + 습관 1) 완료. 12월 1~2일: 12/1 → 1/2 완료 + 습관 X = 1/3; 12/2 → 0/3 */
  const rb = L.monthReport(B, 2026, 11, '2026-12-02');
  out.B = {avgPct: Math.round(rb.avgRate * 100), done: rb.done, compare: {
    hasPrev: rb.compare.hasPrev, rateDiff: rb.compare.rateDiff, doneDiff: rb.compare.doneDiff,
    text: rb.compare.text, short: rb.compare.short, prevLabel: rb.compare.prevLabel, prevDayCount: rb.compare.prevDayCount, prevAvgPct: rb.compare.prevAvgPct, prevDone: rb.compare.prevDone}};

  /* C: 달성률·완료 모두 지난달과 같음 → "그대로" */
  const C = base(); H(C, 'h1', '아침 스트레칭', [0,1,2,3,4,5,6]);
  T(C,'c1','2026-12-01','work',true); T(C,'c2','2026-12-02','work',false);
  C.habitLog['h1|2026-12-01'] = {done:true};
  T(C,'cn1','2026-11-01','work',true); T(C,'cn2','2026-11-02','work',false);
  C.habitLog['h1|2026-11-01'] = {done:true};
  const rc = L.monthReport(C, 2026, 11, '2026-12-02');
  out.C = {avgPct: Math.round(rc.avgRate * 100), done: rc.done, compare: rc.compare};

  /* D: 지난달 기록 없음(습관·할 일·기록 모두 없음) → 비교 불가 + 빈 달 */
  const D = base();
  T(D,'d1','2026-12-01','work',true);
  const rd = L.monthReport(D, 2026, 11, '2026-12-21');
  out.D = {compare: rd.compare, hasData: rd.hasData};

  /* E: 완전히 빈 달 → 빈 안내 문구 */
  const E = base();
  const re = L.monthReport(E, 2026, 11, '2026-12-21');
  out.E = {hasData: re.hasData, records: re.records, avgPct: Math.round(re.avgRate * 100), line: L.monthReportLine(re),
    compareHasPrev: re.compare.hasPrev, compareText: re.compare.text, scheduledDays: re.scheduledDays};

  /* F: 말일 보정 — 12월 31일 기준이면 지난달(11월)은 30일까지 */
  const F = base(); H(F, 'h1', '아침 스트레칭', [0,1,2,3,4,5,6]);
  T(F,'f1','2026-12-31','work',true); F.habitLog['h1|2026-12-31'] = {done:true};
  T(F,'f2','2026-11-30','work',true); F.habitLog['h1|2026-11-30'] = {done:true};
  const rf = L.monthReport(F, 2026, 11, '2026-12-31');
  out.F = {uptoDay: rf.uptoDay, to: rf.to, lastDay: rf.lastDay, prevLabel: rf.compare.prevLabel, prevDayCount: rf.compare.prevDayCount,
    prevDone: rf.compare.prevDone, prevAvgPct: rf.compare.prevAvgPct, text: rf.compare.text};
  /* F2: 3월 31일 기준 → 지난달 2월(평년 28일) · 윤년 2028년 2월 29일 */
  const rf2 = L.monthReport(F, 2026, 2, '2026-03-31');
  const rf3 = L.monthReport(F, 2028, 2, '2028-03-31');
  out.F2 = {prevLabel: rf2.compare.prevLabel, prevDayCount: rf2.compare.prevDayCount,
            leapLabel: rf3.compare.prevLabel, leapDayCount: rf3.compare.prevDayCount};

  /* G: 1일 경계 — 12월 1일에는 1일 하루만 집계, 지난달도 1일 하루만 */
  const G = base(); H(G, 'h1', '아침 스트레칭', [0,1,2,3,4,5,6]);
  T(G,'g1','2026-12-01','work',true); G.habitLog['h1|2026-12-01'] = {done:true};
  T(G,'g2','2026-12-02','work',true); /* 2일은 아직 오지 않음 → 제외 */
  T(G,'gn1','2026-11-01','work',true);
  const rg = L.monthReport(G, null, null, '2026-12-01');
  out.G = {monthLabel: rg.monthLabel, from: rg.from, to: rg.to, uptoDay: rg.uptoDay, dayCount: rg.dayCount,
    total: rg.total, done: rg.done, avgPct: Math.round(rg.avgRate * 100), prevLabel: rg.compare.prevLabel,
    prevDayCount: rg.compare.prevDayCount, prevAvgPct: rg.compare.prevAvgPct, prevDone: rg.compare.prevDone};
  /* G2: 1일이면 표시 문구가 "12월 1일" (1일~1일 아님) — monthLinkHtml 이 쓰는 규칙 재현 */
  out.G2 = {range: rg.monthLabel + ' 1일' + (rg.uptoDay > 1 ? '~' + rg.uptoDay + '일' : ''), cmpPrev: rg.compare.prevLabel};

  /* H: 지난달(다 지난 달) 보고서는 지난달 전체와 비교 */
  const Hh = base(); H(Hh, 'h1', '아침 스트레칭', [0,1,2,3,4,5,6]);
  T(Hh,'h1t','2026-10-31','work',true); T(Hh,'h2t','2026-09-30','work',true); Hh.habitLog['h1|2026-10-31'] = {done:true}; Hh.habitLog['h1|2026-09-30'] = {done:true};
  const r10 = L.monthReport(Hh, 2026, 9, '2026-12-21');
  out.H = {dayCount: r10.dayCount, lastDay: r10.lastDay, to: r10.to, prevLabel: r10.compare.prevLabel, prevDayCount: r10.compare.prevDayCount};

  /* I: 미래 달 → 데이터 없음 */
  const ri = L.monthReport(A, 2027, 0, '2026-12-21');
  out.I = {isFuture: ri.isFuture, dayCount: ri.dayCount, hasData: ri.hasData, compareHasPrev: ri.compare.hasPrev};

  /* J: 한 줄 총평 조건 8종이 모두 다른 문구인지 (합성 report) */
  const mk = (o) => Object.assign({monthLabel: '12월', month: 11, hasData: true, scheduledDays: 10, avgRate: 0.5, bestStreak: 1,
    perfectDays: 0, topCategory: null, moods: {total: 0, average: 0}, done: 1, total: 3}, o);
  const lines = {
    empty: L.monthReportLine(mk({hasData: false})),
    rate: L.monthReportLine(mk({scheduledDays: 5, avgRate: 0.8})),
    streak: L.monthReportLine(mk({scheduledDays: 3, avgRate: 0.9, bestStreak: 7})),
    perfect: L.monthReportLine(mk({bestStreak: 2, perfectDays: 3})),
    category: L.monthReportLine(mk({perfectDays: 1, topCategory: {icon: '🌿', label: '건강', rate: 0.8, done: 3}})),
    mood: L.monthReportLine(mk({moods: {total: 5, average: 4.0}})),
    doneOnly: L.monthReportLine(mk({moods: {total: 2, average: 3.0}, done: 5})),
    started: L.monthReportLine(mk({moods: {total: 1, average: 3.0}, done: 0}))
  };
  out.J = lines;

  out.fileName = ND.ShareCard ? ND.ShareCard.monthFileName(A) : '';
  out.today = L.todayKey();
  return out;
}"""


# ──────────────────────────────────────────────────────────────
def static_checks():
    print('· 1. 정적 (버전·캐시·코드·CSS·문서·dist)')
    data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    logic = open(os.path.join(ROOT, 'js', 'logic.js'), encoding='utf-8').read()
    app = open(os.path.join(ROOT, 'js', 'app.js'), encoding='utf-8').read()
    card = open(os.path.join(ROOT, 'js', 'sharecard.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'css', 'style.css'), encoding='utf-8').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    dist_path = os.path.join(ROOT, 'dist', 'noah-daily.html')
    dist = open(dist_path, encoding='utf-8').read()

    if "version: '1.27.0'" in data:
        ok('앱 버전 1.27.0')
    else:
        bad('data.js 버전이 1.27.0이 아님')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.27.0-1':
        ok('서비스워커 캐시 noah-daily-v1.27.0-1')
    else:
        bad('서비스워커 캐시 이상: %s' % (m.group(1) if m else '없음'))
    if './assets/wearables/straw.webp' in sw and '/assets/wearables/cat/' not in sw:
        ok('sw.js SHELL 유지: 공용 착용 39종 · perchar 없음')
    else:
        bad('sw.js SHELL 이상')

    need_logic = ['monthPeriod:', 'monthReport:', 'monthCompare:', 'monthReportLine:', 'categoryRangeStats:', 'categoryMonthStats:']
    miss = [x for x in need_logic if x not in logic]
    if not miss:
        ok('logic.js: 이번 달 리포트 계산 6종 (monthPeriod·monthReport·monthCompare·monthReportLine·categoryRangeStats·categoryMonthStats)')
    else:
        bad('logic.js 누락: %s' % miss)
    if 'hasData = cur.total > 0 || moodTotal > 0 || diaryDays > 0' in logic.replace('cur.hasData', 'hasData') or 'cur.hasData = cur.total > 0 || moodTotal > 0 || diaryDays > 0' in logic:
        ok('logic.js: 빈 상태 기준(루틴·기분·일기 모두 0이면 hasData false)')
    else:
        bad('logic.js 빈 상태 기준 없음')
    if "prevDay = cur.dayCount >= cur.lastDay ? prevLast : Math.min(cur.dayCount, prevLast)" in logic:
        ok('logic.js: 지난달 같은 기간 말일 보정 (curr.dayCount → prevLast 로 clamp)')
    else:
        bad('logic.js 말일 보정 식이 다름')
    # 새 저장 필드가 없는지: createState 키 목록에 month 관련 필드가 들어가지 않았는지
    if 'monthReport' not in data and 'monthReports' not in data:
        ok('새 저장 필드 없음 (data.js createState 변경 없음)')
    else:
        bad('data.js 에 새 저장 필드가 생김')

    need_app = ['function monthLinkHtml()', 'function modalMonthReport()', 'function modalMonthShare()', 'function openMonthShare()',
                "'month-report-open'", "'month-share-open'", "'month-share-save'", "m.type === 'month'", "m.type === 'monthshare'",
                '이번 달 리포트 보기', 'id="month-compare"', '지난달 같은 기간 ', 'monthMoodBlock(r)']
    miss = [x for x in need_app if x not in app]
    if not miss:
        ok('app.js: 리포트 입구·모달·공유 카드 미리보기·PNG 저장 액션')
    else:
        bad('app.js 누락: %s' % miss)
    if app.count("'다음 레벨까지 ' + num(lv.remain) + ' XP'") >= 3 and "'다음 레벨까지 ' + num(lv.remain))" not in app:
        ok("app.js: 캐릭터 탭 XP 라벨에도 ' XP' 붙음 (홈·캐릭터·통계 3곳 동일)")
    else:
        bad('캐릭터 탭 XP 라벨 보완 미흡')
    if '이미지 저장을 골라 주세요' in app and '“이미지 저장”을 골라' not in app:
        ok('공유 카드 안내 문구: 닫는 따옴표 뒤에서 줄이 끊기지 않게 정리')
    else:
        bad('공유 카드 안내 문구 정리 미흡')
    # 통계 탭: 이번 달 리포트 입구가 이번 달 기분 분포(이번 달 섹션) 바로 위
    i_wr = app.find('html += weeklyReportHtml();')
    i_month = app.find('html += monthLinkHtml();')
    i_mood = app.find('html += moodDistHtml();')
    i_cat = app.find('html += categoryRateHtml();')
    if 0 < i_wr < i_month < i_mood < i_cat and app.find('function monthLinkHtml()') > 0:
        ok('app.js: 통계 탭 순서 — 주간 리포트 → 이번 달 리포트 입구 → 이번 달 기분 분포 → 카테고리별 달성률')
    else:
        bad('통계 탭 이번 달 리포트 입구 위치 이상: %s' % [i_wr, i_month, i_mood, i_cat])

    need_card = ['function monthStats(state)', 'function buildMonth(state)', 'function monthPng(state, cb)', 'function monthFileName(state)',
                 'monthStats: monthStats', 'buildMonth: buildMonth', 'monthPng: monthPng', 'monthFileName: monthFileName',
                 '이번 달 한 줄 총평', "label: '루틴 달성률'", "label: '완료'", "label: '완벽한 날'", '지난달 비교']
    miss = [x for x in need_card if x not in card]
    if not miss:
        ok('sharecard.js: 월간 카드(monthStats·buildMonth·monthPng·monthFileName) — 달 이름·달성률·완료·완벽한 날·기분·총평·지난달 비교·캐릭터')
    else:
        bad('sharecard.js 누락: %s' % miss)
    if "function monthFileName(state)" in card and "'noah-daily-month-'" in card:
        ok('sharecard.js: 파일 이름 noah-daily-month-YYYY-MM.png')
    else:
        bad('sharecard.js 파일 이름 규칙 없음')

    # CSS: 한글 줄바꿈 디테일 + 월간 리포트 + ≤360 보완
    css_need = ['word-break: keep-all', 'text-wrap: balance', 'text-wrap: pretty', '.month-cmp', '.month-mood-top', '.month-link',
                '.habit-stat { grid-template-columns: 1fr; }', '.set-card__actions .btn .ic { display: none; }',
                'word-break: keep-all;\n  overflow-wrap: anywhere;\n}']
    miss = [x for x in css_need if x not in css]
    if not miss:
        ok('style.css: keep-all·balance·pretty + 월간 리포트 스타일 + 320 보완(습관별 기록 1열·세트 카드 버튼 한 줄)')
    else:
        bad('style.css 누락: %s' % miss)
    # topbar__title·season-card__desc 가 keep-all/balance 목록에 있는지
    blk = css[css.find('/* ── 1.12.0: 한글 줄바꿈 디테일'):]
    head_keep = blk[:blk.find('word-break: keep-all;')]
    head_bal = blk[blk.find('text-wrap: balance;') - 1200:blk.find('text-wrap: balance;')]
    if '.topbar__title' in head_keep and '.season-card__desc' in head_keep and '.topbar__title' in head_bal and '.season-card__desc' in head_bal:
        ok('style.css: 홈 인사말(.topbar__title)·시즌 카드 설명(.season-card__desc) keep-all + balance 대상')
    else:
        bad('topbar__title·season-card__desc keep-all/balance 누락')
    if '#screen,\n.modal,\n.toast {\n  word-break: keep-all;' in css:
        ok('style.css: 화면·모달·토스트 전체 한글 낱말 단위 줄바꿈')
    else:
        bad('화면·모달 전체 keep-all 블록 없음')

    for fn, min_kb, label in (('v1.12.0.md', 6.0, 'docs/v1.12.0.md'), ('v1.12.0-references.md', 1.5, 'docs/v1.12.0-references.md')):
        p = os.path.join(ROOT, 'docs', fn)
        if os.path.exists(p) and os.path.getsize(p) >= min_kb * 1024:
            ok('%s 문서 존재 (%.1fKB)' % (label, os.path.getsize(p) / 1024))
        else:
            bad('%s 없음/너무 짧음' % label)
    if '1.12.0' in readme and 'docs/v1.12.0.md' in readme and '이번 달 리포트' in readme and 'v1.12.0-references.md' in readme:
        ok('README.md: 1.12.0·이번 달 리포트·docs 링크(변경 설명·레퍼런스) 반영')
    else:
        bad('README.md 1.12.0 반영 부족')
    if "version: '1.27.0'" in dist and 'monthReport' in dist and 'buildMonth' in dist and 'month-cmp' in dist:
        ok('dist 단일 파일 1.19.0: 이번 달 리포트 로직·월간 카드·스타일 포함')
    else:
        bad('dist 에 1.27.0 이번 달 리포트가 없음')
    dkb = os.path.getsize(dist_path) / 1024
    duri = len(re.findall(r'data:image/(?:webp|png|jpeg);base64,', dist))
    if duri == 93 and dkb < 3000:
        ok('dist: %.1fKB (1.11.0 2,538.9KB 대비 +%.1fKB) · data URI %d개(그림 자산 그대로) · 3,000KB 미만' % (dkb, dkb - 2538.9, duri))
    else:
        bad('dist 용량/데이터URI 이상: %.1fKB · %d개' % (dkb, duri))


def logic_checks(page):
    print('· 2. 로직 (고정 날짜 픽스처 · asOfKey)')
    r = page.evaluate(LOGIC_JS)
    A = r['A']
    if (A['monthLabel'] == '12월' and A['from'] == '2026-12-01' and A['to'] == '2026-12-05' and A['uptoDay'] == 5
            and A['avgPct'] == 70 and A['done'] == 12 and A['total'] == 17
            and A['tasksDone'] == 9 and A['tasksTotal'] == 12 and A['habitsDone'] == 3 and A['habitsTotal'] == 5
            and A['activeDays'] == 4 and A['scheduledDays'] == 5 and A['perfectDays'] == 2 and A['bestStreak'] == 2):
        ok('이번 달 요약: 루틴 평균 달성률 70%(루틴 있던 5일) · 완료 12개(할 일 9/12 + 습관 3/5) · 완벽한 날 2일 · 최고 연속 2일 · 실천 4일')
    else:
        bad('이번 달 요약 값 이상: %s' % {k: A[k] for k in ('avgPct', 'done', 'total', 'tasksDone', 'tasksTotal', 'habitsDone', 'habitsTotal', 'activeDays', 'scheduledDays', 'perfectDays', 'bestStreak')})
    if A['level'] == [4, 3, 0, 4, 3]:
        ok('하루별 히트맵 단계 [4,3,0,4,3] — 완벽한 날 = 4단계(달성률 87.5% 이상) 기준 (달력 히트맵과 동일)')
    else:
        bad('하루별 단계 이상: %s' % A['level'])
    wd = A['bestWeekday']
    if wd and wd['wd'] == 2 and wd['label'] == '화' and wd['done'] == 3:
        ok('가장 활발한 요일: 화요일(완료 3개) — 동률이면 일→토 순서로 먼저인 요일')
    else:
        bad('가장 활발한 요일 이상: %s' % wd)
    tc = A['topCategory']
    if tc and tc['id'] == 'health' and tc['label'] == '건강' and tc['icon'] == '🌿' and tc['done'] == 4 and tc['total'] == 4 and abs(tc['rate'] - 1.0) < 1e-9:
        ok('가장 잘 지킨 카테고리: 🌿 건강 4/4 (100%) — 달성률→건수→이름 순 정렬')
    else:
        bad('가장 잘 지킨 카테고리 이상: %s' % tc)
    mo = A['moods']
    if mo['total'] == 5 and mo['avg'] == 3.4 and mo['top'] == 4 and mo['topCount'] == 2 and A['diaryDays'] == 2:
        ok('기분 분포 요약: 5일 기록 · 평균 3.4 · 가장 많은 기분 좋음(4) 2회 · 한 줄 일기 2일')
    else:
        bad('기분 분포 요약 이상: %s diary=%s' % (mo, A['diaryDays']))
    if A['hasData'] and A['records'] == 19:
        ok('기록 수 19 = 완료 12 + 기분 5 + 일기 2 · hasData true')
    else:
        bad('records 이상: %s %s' % (A['records'], A['hasData']))
    cmpA = A['compare']
    if (cmpA['hasPrev'] and cmpA['rateDiff'] == 30 and cmpA['doneDiff'] == 8
            and cmpA['text'] == '지난달보다 달성률 +30%p · 완료 +8개' and cmpA['short'] == '달성률 +30%p · 완료 +8개'
            and cmpA['prevLabel'] == '11월 1일~5일' and cmpA['prevAvgPct'] == 40 and cmpA['prevDone'] == 4 and cmpA['prevDayCount'] == 5):
        ok('지난달 같은 기간 비교: 「지난달보다 달성률 +30%p · 완료 +8개」 (11월 1일~5일 · 달성률 40% · 완료 4개)')
    else:
        bad('지난달 비교(+) 이상: %s' % cmpA)
    line = A['line']
    if line['emoji'] == '💪' and line['text'] == '가장 잘 지킨 건 🌿 건강. 100% 달성했어요.':
        ok('한 줄 총평 조건(카테고리 80%+ · 3개+) → 「💪 가장 잘 지킨 건 🌿 건강. 100% 달성했어요.」')
    else:
        bad('한 줄 총평(카테고리) 이상: %s' % line)
    B = r['B']
    if B['avgPct'] == 17 and B['done'] == 1 and B['compare']['hasPrev'] and B['compare']['rateDiff'] == -83 and B['compare']['doneDiff'] == -3 and B['compare']['text'] == '지난달보다 달성률 -83%p · 완료 -3개':
        ok('지난달 비교(하락): 「지난달보다 달성률 -83%p · 완료 -3개」 (이번 달 17% · 1개 ↔ 지난달 100% · 4개)')
    else:
        bad('지난달 비교(-) 이상: %s' % B)
    C = r['C']
    if C['compare']['hasPrev'] and C['compare']['rateDiff'] == 0 and C['compare']['doneDiff'] == 0 and C['compare']['text'] == '지난달보다 달성률 그대로 · 완료 그대로' and C['compare']['short'] == '달성률 그대로 · 완료 그대로':
        ok('지난달 비교(동일): 「지난달보다 달성률 그대로 · 완료 그대로」')
    else:
        bad('지난달 비교(0) 이상: %s' % C)
    D = r['D']
    if (not D['compare']['hasPrev']) and D['compare']['text'] == '지난달 같은 기간에는 기록이 없어 비교할 수 없어요.' and D['compare']['short'] == '지난달 기록 없음' and D['compare']['rateDiff'] == 0 and D['compare']['doneDiff'] == 0 and D['hasData']:
        ok('지난달 기록 없음: 「지난달 같은 기간에는 기록이 없어 비교할 수 없어요.」 · 이번 달 기록(할 일 완료)은 표시')
    else:
        bad('지난달 기록 없음 이상: %s' % D)
    E = r['E']
    if ((not E['hasData']) and E['records'] == 0 and E['avgPct'] == 0 and E['scheduledDays'] == 0 and (not E['compareHasPrev'])
            and E['line']['emoji'] == '🌱' and E['line']['text'] == '12월은 아직 기록이 없어요. 작은 실천 하나로 시작해 볼까요?'):
        ok('빈 상태(기록 0): hasData false · 「12월은 아직 기록이 없어요. 작은 실천 하나로 시작해 볼까요?」')
    else:
        bad('빈 상태 이상: %s' % E)
    F = r['F']
    if F['uptoDay'] == 31 and F['to'] == '2026-12-31' and F['prevLabel'] == '11월 1일~30일' and F['prevDayCount'] == 30 and F['prevDone'] == 2 and F['prevAvgPct'] == 3 and F['text'] == '지난달보다 달성률 그대로 · 완료 그대로':
        ok('말일 보정(12월 31일 기준 → 지난달 11월은 30일까지): 11월 1일~30일 · 완료 2개(11월 매일 예정 습관 포함 평균 3%) · 「그대로 · 그대로」')
    else:
        bad('12월 말일 보정 이상: %s' % F)
    F2 = r['F2']
    if F2['prevLabel'] == '2월 1일~28일' and F2['prevDayCount'] == 28 and F2['leapLabel'] == '2월 1일~29일' and F2['leapDayCount'] == 29:
        ok('말일 보정: 3월 31일 → 2월 1일~28일(평년) / 2028년 윤년 → 2월 1일~29일')
    else:
        bad('2월 말일 보정 이상: %s' % F2)
    G = r['G']
    if (G['monthLabel'] == '12월' and G['from'] == '2026-12-01' and G['to'] == '2026-12-01' and G['dayCount'] == 1 and G['uptoDay'] == 1
            and G['total'] == 2 and G['done'] == 2 and G['avgPct'] == 100
            and G['prevLabel'] == '11월 1일' and G['prevDayCount'] == 1 and G['prevAvgPct'] == 50 and G['prevDone'] == 1):
        ok('1일 경계: 12월 1일엔 1일 하루만 집계(2일 제외) · 지난달 비교도 11월 1일 하루만(50% · 1개)')
    else:
        bad('1일 경계 이상: %s' % G)
    G2 = r['G2']
    if G2['range'] == '12월 1일' and G2['cmpPrev'] == '11월 1일':
        ok('1일 표시 문구: 「12월 1일」·「11월 1일」 (1일~1일 아님)')
    else:
        bad('1일 표시 문구 이상: %s' % G2)
    H = r['H']
    if H['dayCount'] == 31 and H['lastDay'] == 31 and H['to'] == '2026-10-31' and H['prevLabel'] == '9월 1일~30일' and H['prevDayCount'] == 30:
        ok('다 지난 달(10월) 보고서: 그 달 전체(31일) · 지난달(9월) 전체(30일)와 비교')
    else:
        bad('지난 달 전체 비교 이상: %s' % H)
    I = r['I']
    if I['isFuture'] and I['dayCount'] == 0 and (not I['hasData']) and (not I['compareHasPrev']):
        ok('미래 달: 집계 0일 · 데이터 없음 · 비교 불가')
    else:
        bad('미래 달 처리 이상: %s' % I)
    J = r['J']
    texts = {k: v['text'] for k, v in J.items()}
    emojis = {k: v['emoji'] for k, v in J.items()}
    if len(set(texts.values())) == 8 and emojis == {'empty': '🌱', 'rate': '🏆', 'streak': '🔥', 'perfect': '✨', 'category': '💪', 'mood': '🫧', 'doneOnly': '🌿', 'started': '🌱'}:
        ok('한 줄 총평 조건 8종 — 빈 달·달성률 80%+·7일 연속·완벽한 날 3일+·카테고리·기분·완료·시작 전, 문구 8종 모두 다름')
    else:
        bad('한 줄 총평 8종 이상: %s' % texts)
    if J['rate']['text'] == '이번 달 루틴 달성률 80%! 스스로와의 약속을 정말 잘 지켰어요.' and J['streak']['text'] == '최고 7일 연속 달성! 꾸준함이 한 달을 만들었어요.' and J['perfect']['text'] == '완벽한 날이 3일! 루틴을 다 해낸 날이 많았어요.':
        ok('한 줄 총평 대표 문구 확인 (🏆 달성률 80% · 🔥 7일 연속 · ✨ 완벽한 날 3일)')
    else:
        bad('한 줄 총평 대표 문구 이상: %s' % [J['rate'], J['streak'], J['perfect']])
    if r['fileName'] == 'noah-daily-month-2026-12.png':
        ok('공유 카드 파일 이름: noah-daily-month-2026-12.png')
    else:
        bad('파일 이름 이상: %s' % r['fileName'])
    if r['today'] == '2026-12-21':
        ok('기준 날짜 2026-12-21 (시스템 시간)')
    else:
        print('  · 참고: 시스템 오늘 날짜 %s' % r['today'])


def pixel_checks(png_path):
    im = Image.open(png_path).convert('RGB')
    a = np.asarray(im).astype(np.float32)
    h, w, _ = a.shape
    good = True
    if (w, h) == (1080, 1440):
        ok('공유 카드 PNG 1080×1440 · %.0fKB' % (os.path.getsize(png_path) / 1024))
    else:
        bad('공유 카드 크기 이상: %dx%d' % (w, h)); good = False
    gray = a.mean(axis=2)
    if gray.std() > 20 and len(np.unique((a // 8).astype(np.int32).reshape(-1, 3), axis=0)) > 60:
        ok('공유 카드 픽셀: 빈 이미지 아님 (밝기 표준편차 %.0f · 색 %d종+)' % (gray.std(), len(np.unique((a // 8).astype(np.int32).reshape(-1, 3), axis=0))))
    else:
        bad('공유 카드가 비어 보임 std=%.1f' % gray.std()); good = False
    # 상단 브랜드 알약 (x 72..324, y 72..128) — 브랜드 코랄(#E8927C)
    pill = a[72:128, 72:324]
    coral = ((pill[..., 0] > 200) & (pill[..., 1] > 110) & (pill[..., 1] < 180) & (pill[..., 2] < 170)).mean()
    if coral > 0.5:
        ok('공유 카드 상단 브랜드 알약: 브랜드색 %.0f%% (NOAH Daily)' % (coral * 100))
    else:
        bad('브랜드 알약 픽셀 이상: %.2f' % coral); good = False
    # 배경 밝은 크림 (모서리)
    corner = a[0:20, 0:20].mean(axis=(0, 1))
    if corner.min() > 240:
        ok('공유 카드 배경: 밝은 크림 (모서리 RGB %s)' % [int(v) for v in corner])
    else:
        bad('배경색 이상: %s' % corner); good = False
    # 캐릭터 패널 (x 120..430, y 360..700) — 치비 캐릭터(비배경 채도 픽셀)
    panel = a[360:700, 120:430]
    mx = panel.max(axis=2); mn = panel.min(axis=2)
    sat = (mx - mn) / np.maximum(mx, 1)
    character = int(((sat > 0.18) & (mx < 250)).sum())
    if character > 4000:
        ok('공유 카드 캐릭터 패널: 치비 캐릭터 픽셀 %d개 (그림 포함)' % character)
    else:
        bad('캐릭터 패널 픽셀 부족: %d' % character); good = False
    # 수치 타일 3개 (y 748..890) — 각 타일에 글자 잉크(#3B2F29 계열) 픽셀
    tile_w = (936 - 40) // 3
    inks = []
    for i in range(3):
        x0 = 72 + i * (tile_w + 20)
        reg = a[748:890, x0:x0 + tile_w]
        ink = ((reg.max(axis=2) < 120)).sum()
        inks.append(int(ink))
    if min(inks) > 250:
        ok('공유 카드 수치 타일 3개: 루틴 달성률·완료·완벽한 날 숫자/라벨 잉크 확인 (%s 픽셀)' % inks)
    else:
        bad('타일 잉크 부족: %s' % inks); good = False
    # 한 줄 총평 박스 (y 918..1096)
    box = a[918:1096, 72:1008]
    box_ink = (box.max(axis=2) < 120).sum()
    box_fill = box[5:20, 500:900].mean(axis=(0, 1))
    if box_ink > 1500 and (box_fill.max() - box_fill.min()) > 6:
        ok('공유 카드 한 줄 총평 박스: 소프트 배경 + 문장 잉크 %d픽셀' % box_ink)
    else:
        bad('총평 박스 이상: ink=%d fill=%s' % (box_ink, box_fill)); good = False
    # 요약 카드 3행 (y 1116..1306)
    card = a[1116:1306, 72:1008]
    card_ink = (card.max(axis=2) < 140).sum()
    if card_ink > 1200:
        ok('공유 카드 요약 3행(카테고리·요일·지난달 비교): 글자 잉크 %d픽셀' % card_ink)
    else:
        bad('요약 카드 잉크 부족: %d' % card_ink); good = False
    # 푸터 (y 1342..1395)
    foot = a[1346:1395, 72:1008]
    foot_ink = (foot.max(axis=2) < 150).sum()
    if foot_ink > 400:
        ok('공유 카드 푸터(구분선 아래 브랜드 문구): 잉크 %d픽셀' % foot_ink)
    else:
        bad('푸터 잉크 부족: %d' % foot_ink); good = False
    return good


def browser_checks():
    print('· 3. 화면 (390×844)')
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-dev-shm-usage', '--mute-audio'])
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True, accept_downloads=True)
        page = ctx.new_page()
        errs, perrs, failed = [], [], []
        page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: perrs.append(str(e)))
        page.on('requestfailed', lambda r: failed.append(r.url))
        page.goto(base + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(600)
        logic_checks(page)

        # ── 1. 통계 탭 입구
        page.evaluate(SEED, {'tab': 'stats', 'eq': EQ})
        page.wait_for_timeout(520)
        rep = page.evaluate("""() => {
          const r = ND.Logic.monthReport(ND.App.getState());
          const l = ND.Logic.monthReportLine(r);
          const c = r.compare;
          return {monthLabel: r.monthLabel, uptoDay: r.uptoDay, dayCount: r.dayCount, hasData: r.hasData,
            avgPct: Math.round(r.avgRate * 100), done: r.done, perfectDays: r.perfectDays, bestStreak: r.bestStreak,
            scheduledDays: r.scheduledDays, tasksDone: r.tasksDone, habitsDone: r.habitsDone,
            bestWeekday: r.bestWeekday, topCategory: r.topCategory, moods: {total: r.moods.total, avg: r.moods.average, top: r.moods.top},
            cmpText: c.text, cmpShort: c.short, cmpHasPrev: c.hasPrev, cmpPrevLabel: c.prevLabel,
            line: l, today: ND.Logic.todayKey()};
        }""")
        print('    리포트 값:', {k: rep[k] for k in ('monthLabel', 'avgPct', 'done', 'perfectDays', 'bestStreak', 'scheduledDays')})
        link = page.evaluate("""() => {
          const sec = document.querySelector('#month-report-link');
          const btn = sec ? sec.querySelector('button.month-link[data-act="month-report-open"]') : null;
          const md = document.querySelector('#mood-dist');
          const wr = document.querySelector('#weekly-report');
          if (!sec || !btn) return {ok: false};
          const before = !!(md && (sec.compareDocumentPosition(md) & Node.DOCUMENT_POSITION_FOLLOWING));
          return {ok: true, text: btn.innerText.replace(/\\s+/g, ' ').trim(), type: btn.getAttribute('type'),
            beforeMood: before, afterWeekly: !!(wr && (wr.compareDocumentPosition(sec) & Node.DOCUMENT_POSITION_FOLLOWING)),
            secHead: (sec.querySelector('.section-head') || {}).innerText || '',
            weeklyHead: wr ? (wr.querySelector('.section-head') || {}).innerText.replace(/\\s+/g, ' ') : ''};
        }""")
        n = rep['today'].split('-')
        if link.get('ok') and link['type'] == 'button' and '이번 달 리포트 보기' in link['text'] and link['beforeMood'] and link['afterWeekly']:
            ok('통계 탭: 이번 달 섹션(이번 달 기분 분포) 바로 위에 「이번 달 리포트 보기」 카드 (주간 리포트 아래)')
        else:
            bad('이번 달 리포트 입구 이상: %s' % link)
        if link.get('secHead', '').find('%s월 1일' % int(n[1] if False else n[1])) >= 0 or ('%d월' % int(n[1])) in link.get('secHead', ''):
            ok('입구 제목 옆 기간 표시: 「%s」' % link.get('secHead', '').replace('\n', ' '))
        else:
            bad('입구 기간 표시 이상: %s' % link.get('secHead'))
        want_sub = '루틴 달성률 %d%% · 완료 %d개 · 완벽한 날 %d일' % (rep['avgPct'], rep['done'], rep['perfectDays'])
        if want_sub in link['text']:
            ok('입구 요약 줄: 「%s」' % want_sub)
        else:
            bad('입구 요약 줄이 계산값과 다름: %s / 기대 %s' % (link['text'], want_sub))
        if '이번 주 리포트' in link.get('weeklyHead', '') and '최근 7일' in link.get('weeklyHead', '') and '이번 달 리포트' in link['secHead']:
            ok('주간 리포트(최근 7일 · 이번 주)와 이번 달 리포트(1일~오늘 · 이번 달) 이름·기간 구분')
        else:
            bad('주간/월간 리포트 구분 이상: %s / %s' % (link.get('weeklyHead'), link.get('secHead')))
        clip = page.evaluate(CLIP_CHECK)
        if clip['sw'] <= clip['cw'] + 1 and not clip['over']:
            ok('390 통계 탭 넘침 0')
        else:
            bad('390 통계 탭 넘침: %s' % clip)
        page.evaluate("() => { const el = document.querySelector('#month-report-link'); if (el) el.scrollIntoView({block: 'center'}); }")
        page.wait_for_timeout(200)
        page.screenshot(path=os.path.join(OUT, 'stats-month-link.png'))

        # ── 2. 이번 달 리포트 모달
        page.click('#month-report-link .month-link')
        page.wait_for_timeout(520)
        md = page.evaluate("""() => {
          const m = document.querySelector('.modal');
          if (!m) return {ok: false};
          const txt = m.innerText.replace(/\\s+/g, ' ');
          const stats = Array.from(m.querySelectorAll('.review-stat')).map(x => x.innerText.replace(/\\s+/g, ' ').trim());
          const cmp = document.querySelector('#month-compare');
          return {ok: true, title: (m.querySelector('#modal-title') || {}).innerText, sub: (m.querySelector('.modal__sub') || {}).innerText,
            heroLine: (m.querySelector('.review-hero__line') || {}).innerText.replace(/\\s+/g, ' ').trim(),
            quote: (m.querySelector('.review-hero__quote') || {}).innerText,
            cmp: cmp ? cmp.innerText.replace(/\\s+/g, ' ').trim() : '',
            stats: stats, moodRows: m.querySelectorAll('.review-mood').length,
            moodTop: (m.querySelector('.month-mood-top') || {}).innerText || '',
            foot: Array.from(m.querySelectorAll('.modal__foot .btn')).map(x => x.innerText.trim()),
            note: (m.querySelector('.review-foot-note') || {}).innerText.replace(/\\s+/g, ' ').trim(),
            txt: txt.slice(0, 400)};
        }""")
        emoji_line = rep['line']['emoji'] + ' ' + rep['line']['text']
        if md.get('ok') and md['title'] == '%s년 %s 리포트' % (n[0], rep['monthLabel']) and md['heroLine'] == emoji_line:
            ok('리포트 모달: 제목 「%s」 · 총평 「%s」' % (md['title'], md['heroLine']))
        else:
            bad('모달 제목/총평 이상: %s / 기대 %s' % (md.get('title'), emoji_line))
        if md.get('sub', '').startswith('%s 1일~%d일' % (rep['monthLabel'], rep['uptoDay'])) and '이번 달 누적' in md['sub']:
            ok('모달 부제: 「%s」' % md['sub'])
        else:
            bad('모달 부제 이상: %s' % md.get('sub'))
        if rep['cmpHasPrev'] and rep['cmpText'] in md['cmp'] and rep['cmpShort'] in md['cmp'] and rep['cmpPrevLabel'] in md['cmp']:
            ok('지난달 같은 기간 비교 한 줄: 「%s」 · 「지난달 같은 기간 %s」' % (rep['cmpText'], rep['cmpPrevLabel']))
        else:
            bad('비교 한 줄 이상: %s / 기대 %s' % (md.get('cmp'), rep['cmpText']))
        st_txt = ' | '.join(md['stats'])
        want_stats = ['루틴 달성률 %d%%' % rep['avgPct'], '완료 수 %d개' % rep['done'], '완벽한 날 %d일' % rep['perfectDays'],
                      '최고 연속 %d일' % rep['bestStreak']]
        if len(md['stats']) == 6 and all(x in st_txt for x in want_stats) and '가장 활발한 요일' in st_txt and '가장 잘 지킨 카테고리' in st_txt:
            ok('요약 6칸: 달성률 %d%% · 완료 %d개(할 일 %d · 습관 %d) · 완벽한 날 %d일 · 최고 연속 %d일 · 활발한 요일 · 잘 지킨 카테고리' % (
                rep['avgPct'], rep['done'], rep['tasksDone'], rep['habitsDone'], rep['perfectDays'], rep['bestStreak']))
        else:
            bad('요약 6칸 이상: %s' % st_txt)
        tw = rep['bestWeekday']
        if tw and ('%s요일' % tw['label']) in st_txt and ('완료 %d개' % tw['done']) in st_txt and rep['topCategory'] and rep['topCategory']['label'] in st_txt:
            ok('가장 활발한 요일 %s요일(%d개) · 가장 잘 지킨 카테고리 %s %s (%d/%d)' % (
                tw['label'], tw['done'], rep['topCategory']['icon'], rep['topCategory']['label'], rep['topCategory']['done'], rep['topCategory']['total']))
        else:
            bad('요일/카테고리 칸 이상: %s' % st_txt)
        mt = rep['moods']['top']
        if md['moodRows'] == 5 and mt and ('가장 많았던 기분은 %s %s' % (mt['emoji'], mt['label'])) in md['moodTop'] and ('%d일 기록 · 평균 %.1f' % (rep['moods']['total'], rep['moods']['avg'])) in md['txt']:
            ok('이번 달 기분 요약: 5단계 막대 · %d일 기록 · 평균 %.1f · 가장 많았던 기분 %s %s' % (rep['moods']['total'], rep['moods']['avg'], mt['emoji'], mt['label']))
        else:
            bad('기분 요약 이상: rows=%s top=%s' % (md['moodRows'], md['moodTop']))
        if '닫기' in md['foot'] and '공유 카드' in md['foot'] and '달력 히트맵 4단계' in md['note']:
            ok('모달 하단: 닫기 · 공유 카드 버튼 / 안내: 완벽한 날 기준(히트맵 4단계 · 달성률 87.5% 이상) 명시')
        else:
            bad('모달 하단/안내 이상: %s / %s' % (md['foot'], md.get('note')))
        clip = page.evaluate(CLIP_CHECK)
        if clip['sw'] <= clip['cw'] + 1 and not clip['over']:
            ok('390 리포트 모달 넘침 0')
        else:
            bad('390 리포트 모달 넘침: %s' % clip)
        page.screenshot(path=os.path.join(OUT, 'month-modal.png'))
        page.evaluate("() => { const b = document.querySelector('.modal__body'); if (b) b.scrollTop = 9999; }")
        page.wait_for_timeout(200)
        page.screenshot(path=os.path.join(OUT, 'month-modal-bottom.png'))

        # ── 3. 공유 카드 미리보기 → PNG 저장
        page.click('[data-act="month-share-open"]')
        ready = False
        for _ in range(60):
            page.wait_for_timeout(150)
            if page.evaluate("() => !!document.querySelector('.modal .share-preview img')"):
                ready = True
                break
        if ready:
            sh = page.evaluate("""() => {
              const img = document.querySelector('.modal .share-preview img');
              const m = document.querySelector('.modal');
              return {prefix: img.src.slice(0, 22), len: img.src.length, w: img.getAttribute('width'), h: img.getAttribute('height'),
                chips: Array.from(m.querySelectorAll('.share-chip')).map(x => x.innerText.trim()),
                txt: m.innerText.replace(/\\s+/g, ' '),
                foot: Array.from(m.querySelectorAll('.modal__foot .btn')).map(x => x.innerText.trim())};
            }""")
            if sh['prefix'] == 'data:image/png;base64,' and sh['len'] > 150000 and sh['w'] == '1080' and sh['h'] == '1440':
                ok('이번 달 리포트 공유 카드 미리보기: data:image/png (data URL %dK자) · 1080×1440 · 시트 제목 「%s 리포트 공유 카드」' % (sh['len'] // 1024, rep['monthLabel']))
            else:
                bad('공유 카드 미리보기 이상: %s' % {k: sh[k] for k in ('prefix', 'len', 'w', 'h')})
            if len(sh['chips']) == 5 and ('루틴 달성률 %d%%' % rep['avgPct']) in ' '.join(sh['chips']) and ('완료 %d개' % rep['done']) in ' '.join(sh['chips']) and ('완벽한 날 %d일' % rep['perfectDays']) in ' '.join(sh['chips']):
                ok('미리보기 요약 칩 5개: 달성률·완료·완벽한 날·기분·캐릭터')
            else:
                bad('미리보기 칩 이상: %s' % sh['chips'])
            if 'PNG 저장' in sh['foot'] and '닫기' in sh['foot'] and '1080×1440 PNG' in sh['txt'] and ('%s 1일~%d일 기록으로 만든 카드' % (rep['monthLabel'], rep['uptoDay'])) in sh['txt']:
                ok('미리보기 시트 하단: 닫기 · 「PNG 저장」 (1080×1440 PNG 안내)')
            else:
                bad('미리보기 시트 하단/안내 이상: %s' % sh['foot'])
            clip = page.evaluate(CLIP_CHECK)
            if clip['sw'] <= clip['cw'] + 1 and not clip['over']:
                ok('390 공유 카드 시트 넘침 0')
            else:
                bad('390 공유 카드 시트 넘침: %s' % clip)
            page.screenshot(path=os.path.join(OUT, 'month-share.png'))
            # PNG 저장 → 다운로드
            try:
                with page.expect_download(timeout=12000) as dl:
                    page.click('[data-act="month-share-save"]')
                d = dl.value
                fname = d.suggested_filename
                png_path = os.path.join(OUT, 'month-card.png')
                d.save_as(png_path)
                if fname == 'noah-daily-month-%s-%s.png' % (n[0], n[1]):
                    ok('「PNG 저장」 다운로드 파일 이름: %s' % fname)
                else:
                    bad('다운로드 파일 이름 이상: %s' % fname)
                pixel_checks(png_path)
            except Exception as e:
                bad('PNG 저장 다운로드 실패: %s' % str(e)[:120])
                # 대체: dataUrl 로 직접 꺼내 픽셀 확인
                try:
                    b64 = page.evaluate("() => (document.querySelector('.modal .share-preview img') || {}).src || ''")
                    import base64
                    data = base64.b64decode(b64.split(',', 1)[1])
                    png_path = os.path.join(OUT, 'month-card.png')
                    open(png_path, 'wb').write(data)
                    pixel_checks(png_path)
                except Exception as e2:
                    bad('dataUrl 대체 픽셀 확인도 실패: %s' % str(e2)[:80])
            # 닫기 → 리포트 모달로 복귀
            page.evaluate("() => { const fs = Array.from(document.querySelectorAll('.modal .modal__foot .btn')); const b = fs.find(x => x.innerText.trim() === '닫기'); if (b) b.click(); }")
            page.wait_for_timeout(320)
            back = page.evaluate("() => { const t = document.querySelector('.modal #modal-title'); return t ? t.innerText : ''; }")
            if back == '%s년 %s 리포트' % (n[0], rep['monthLabel']):
                ok('공유 카드 시트에서 닫기 → 이번 달 리포트 모달로 복귀')
            else:
                bad('공유 카드 닫기 후 복귀 이상: %s' % back)
        else:
            bad('공유 카드 미리보기가 만들어지지 않음')
        # 리포트 모달 닫기
        page.click('.modal [data-act="modal-close"]')
        page.wait_for_timeout(280)

        # ── 4. 빈 상태
        page.evaluate(EMPTY_SEED)
        page.wait_for_timeout(480)
        page.evaluate("() => { const el = document.querySelector('#month-report-link'); if (el) el.scrollIntoView({block: 'center'}); }")
        page.wait_for_timeout(180)
        empty_link = page.evaluate("() => document.querySelector('#month-report-link .month-link').innerText.replace(/\\s+/g, ' ')")
        if '이번 달 리포트 보기' in empty_link and '아직 기록이 없어요' in empty_link:
            ok('빈 상태 입구: 「%s」' % empty_link)
        else:
            bad('빈 상태 입구 이상: %s' % empty_link)
        page.screenshot(path=os.path.join(OUT, 'empty-link.png'))
        page.click('#month-report-link .month-link')
        page.wait_for_timeout(500)
        em = page.evaluate("""() => {
          const m = document.querySelector('.modal');
          if (!m) return {ok: false};
          return {ok: true, title: (m.querySelector('#modal-title') || {}).innerText,
            line: (m.querySelector('.review-hero__line') || {}).innerText.replace(/\\s+/g, ' ').trim(),
            hasCmp: !!m.querySelector('#month-compare'), hasShare: !!m.querySelector('[data-act="month-share-open"]'),
            hasAdd: !!m.querySelector('[data-act="task-new"]'), txt: m.innerText.replace(/\\s+/g, ' ').slice(0, 300),
            sub: (m.querySelector('.modal__sub') || {}).innerText};
        }""")
        if em.get('ok') and em['line'] == '🌱 %s은 아직 기록이 없어요. 작은 실천 하나로 시작해 볼까요?' % rep['monthLabel'] and ('이번 달 첫 실천을 기다리고 있어요' in em['txt']) and em['hasAdd'] and (not em['hasCmp']) and (not em['hasShare']):
            ok('빈 상태 모달: 「%s」 · 기록 0 안내 카드 + 할 일/습관 추가 버튼 · 비교·공유 카드 없음' % em['line'])
        else:
            bad('빈 상태 모달 이상: %s' % em)
        page.screenshot(path=os.path.join(OUT, 'empty-modal.png'))
        page.click('.modal [data-act="modal-close"]')
        page.wait_for_timeout(260)

        # ── 5. 캐릭터 탭 XP 라벨 + 고아 줄/중간 줄바꿈 검사 (390 · 320)
        print('· 4. 디테일 (고아 줄·단어 중간 줄바꿈 0 · 320 넘침 0)')
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.wait_for_timeout(260)
            total_orph, total_mid = [], []
            blocks = 0
            for tab, charTab in (('home', None), ('calendar', None), ('character', 'room'), ('character', 'wear'), ('records', None), ('stats', None)):
                opts = {'tab': tab, 'eq': EQ}
                if charTab: opts['charTab'] = charTab
                page.evaluate(SEED, opts)
                page.wait_for_timeout(420)
                res = page.evaluate(LINE_ANALYZE, '#screen')
                blocks += res.get('blocks', 0)
                if tab == 'home':
                    cs = page.evaluate("""() => { const t = document.querySelector('.topbar__title'); const d = document.querySelector('.season-card__desc'); return {title: t ? t.innerText : '', t: t ? getComputedStyle(t).wordBreak : '', d: d ? getComputedStyle(d).wordBreak : '', tw: t ? getComputedStyle(t).textWrap || getComputedStyle(t).textWrapStyle : ''}; }""")
                    if cs['t'] == 'keep-all' and cs['d'] == 'keep-all' and cs['tw'] == 'balance' and cs['title']:
                        ok('%d 홈 인사말(「%s」)·시즌 카드 설명: word-break keep-all + text-wrap balance' % (w, cs['title'].replace('\n', ' / ')))
                    else:
                        bad('%d 홈 인사말 keep-all/balance 미적용: %s' % (w, cs))
                if tab == 'character' and charTab == 'room':
                    xp = page.evaluate("() => Array.from(document.querySelectorAll('.xp__labels span')).map(x => x.innerText)")
                    if len(xp) == 2 and xp[0].endswith('XP') and re.search(r'다음 레벨까지 [\d,]+ XP$', xp[1]):
                        ok('캐릭터 탭 XP 라벨: 「%s」 · 「%s」 (홈·통계와 같은 XP 단위)' % (xp[0], xp[1]))
                    else:
                        bad('캐릭터 탭 XP 라벨 이상: %s' % xp)
                for o in res['orphans']:
                    total_orph.append('%s: %s [%s]' % (tab, o['cls'], o['text']))
                for m in res['mids']:
                    total_mid.append('%s: %s [%s → %s]' % (tab, m['cls'], m['end'], m['next']))
                clip = page.evaluate(CLIP_CHECK)
                if clip['sw'] > clip['cw'] + 1 or clip['over']:
                    bad('%d×%d %s 넘침: %s' % (w, h, tab, clip['over'][:3] or clip['sw']))
                if tab == 'stats':
                    page.screenshot(path=os.path.join(OUT, 'stats-%d.png' % w))
                if tab == 'home':
                    page.screenshot(path=os.path.join(OUT, 'home-%d.png' % w))
            # 리포트 모달 + 공유 시트도 검사
            page.evaluate(SEED, {'tab': 'stats', 'eq': EQ})
            page.wait_for_timeout(420)
            page.click('#month-report-link .month-link')
            page.wait_for_timeout(520)
            res = page.evaluate(LINE_ANALYZE, '.modal')
            blocks += res.get('blocks', 0)
            total_orph += ['%d 모달: %s [%s]' % (w, o['cls'], o['text']) for o in res['orphans']]
            total_mid += ['%d 모달: %s [%s → %s]' % (w, m['cls'], m['end'], m['next']) for m in res['mids']]
            clip = page.evaluate(CLIP_CHECK)
            if clip['sw'] > clip['cw'] + 1 or clip['over']:
                bad('%d 리포트 모달 넘침: %s' % (w, clip['over'][:3] or clip['sw']))
            page.screenshot(path=os.path.join(OUT, 'month-modal-%d.png' % w))
            page.click('[data-act="month-share-open"]')
            for _ in range(50):
                page.wait_for_timeout(150)
                if page.evaluate("() => !!document.querySelector('.modal .share-preview img')"):
                    break
            res = page.evaluate(LINE_ANALYZE, '.modal')
            total_orph += ['%d 공유시트: %s [%s]' % (w, o['cls'], o['text']) for o in res['orphans']]
            total_mid += ['%d 공유시트: %s [%s → %s]' % (w, m['cls'], m['end'], m['next']) for m in res['mids']]
            clip = page.evaluate(CLIP_CHECK)
            if clip['sw'] > clip['cw'] + 1 or clip['over']:
                bad('%d 공유 시트 넘침: %s' % (w, clip['over'][:3] or clip['sw']))
            page.screenshot(path=os.path.join(OUT, 'month-share-%d.png' % w))
            page.evaluate("() => { const fs = Array.from(document.querySelectorAll('.modal .modal__foot .btn')); const b = fs.find(x => x.innerText.trim() === '닫기'); if (b) b.click(); }")
            page.wait_for_timeout(260)
            page.click('.modal [data-act="modal-close"]')
            page.wait_for_timeout(240)
            if not total_orph and not total_mid:
                ok('%d×%d 고아 줄 0 · 단어 중간 줄바꿈 0 (6개 탭 + 이번 달 리포트 모달 + 공유 시트 · 여러 줄 문단 %d곳 검사)' % (w, h, blocks))
            else:
                bad('%d×%d 줄바꿈 이상 — 고아 %s / 중간 %s' % (w, h, total_orph[:4], total_mid[:4]))
            if all(True for _ in []):
                pass
        # 390/320 넘침 종합 메시지(탭별 bad 는 위에서 기록)
        if not any('넘침' in x for x in issues):
            ok('390×844 · 320×568 모든 탭·이번 달 리포트 모달·공유 시트 넘침 0')

        # ── 6. dist 단일 파일
        print('· 5. dist 단일 파일 (assets 없이)')
        dhttp = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=os.path.join(ROOT, 'dist')))
        dbase = 'http://127.0.0.1:%d/' % dhttp.server_address[1]
        threading.Thread(target=dhttp.serve_forever, daemon=True).start()
        derr, dfail = [], []
        dpage = ctx.new_page()
        dpage.on('pageerror', lambda e: derr.append(str(e)))
        dpage.on('console', lambda m: derr.append(m.text) if (m.type == 'error' and 'HTTP response code' not in m.text) else None)
        dpage.on('requestfailed', lambda r: dfail.append(r.url))
        dpage.set_viewport_size({'width': 390, 'height': 844})
        dpage.goto(dbase + 'noah-daily.html', wait_until='networkidle')
        dpage.wait_for_timeout(500)
        dpage.evaluate(SEED, {'tab': 'stats', 'eq': EQ})
        dpage.wait_for_timeout(520)
        d = dpage.evaluate("""() => {
          const ver = ND.APP.version;
          const link = document.querySelector('#month-report-link .month-link');
          if (link) link.click();
          return {ver: ver, link: !!link};
        }""")
        dpage.wait_for_timeout(520)
        d2 = dpage.evaluate("""() => {
          const m = document.querySelector('.modal');
          const title = m ? (m.querySelector('#modal-title') || {}).innerText : '';
          const share = m ? m.querySelector('[data-act="month-share-open"]') : null;
          if (share) share.click();
          return {title: title, hasShare: !!share};
        }""")
        ready = False
        for _ in range(60):
            dpage.wait_for_timeout(150)
            if dpage.evaluate("() => !!document.querySelector('.modal .share-preview img')"):
                ready = True
                break
        if d['ver'] == '1.27.0' and d['link'] and d2['hasShare'] and '리포트' in d2['title'] and ready and not derr and not dfail:
            ok('dist 단일 파일: 버전 1.27.0 · 이번 달 리포트 입구 → 모달 → 공유 카드 PNG 준비 (assets 없이) · 오류 0')
        else:
            bad('dist 이상: %s %s ready=%s err=%s fail=%s' % (d, d2, ready, derr[:2], dfail[:2]))
        dpage.close()
        dhttp.shutdown()

        if not errs:
            ok('콘솔 오류 0')
        else:
            bad('콘솔 오류 %d: %s' % (len(errs), errs[:3]))
        if not perrs:
            ok('페이지 오류 0')
        else:
            bad('페이지 오류: %s' % perrs[:3])
        missing_req = [u for u in failed if 'favicon' not in u]
        if not missing_req:
            ok('실패한 요청 0')
        else:
            bad('실패한 요청: %s' % missing_req[:3])
        b.close()
    httpd.shutdown()


def main():
    static_checks()
    browser_checks()
    print('=' * 62)
    print('스크린샷·공유 카드 PNG: %s' % OUT)
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗ ' + i)
        sys.exit(1)
    print('1.12.0 이번 달 리포트·디테일 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
