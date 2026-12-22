#!/usr/bin/env python3
"""NOAH Daily 1.29.0 신규 검증: 다크 모드 대비 전수 점검 + 백업 저장 시각·복원 미리보기.

확인 항목
  · 정적: 버전 1.29.0 · sw 캐시 noah-daily-v1.29.0-1 · schemaVersion 2 유지 ·
    data(backupMetaKey 별도 키 — state 구조·schemaVersion 건드리지 않음) · storage(recordBackup·getBackupMeta·parseBackup meta·summary moods/diaries) ·
    app(fmtBackupTime·#backup-last·modalImport 백업 미리보기 · 「덮어쓰기」/「취소」·깨진 파일 차단·data-export 재렌더) ·
    css(1.23.0 다크 대비 블록 — 다크 토큰 · html[data-mode="dark"] 한정 · 라이트 토큰 그대로 · 새 미리보기 스타일) ·
    docs 2개 · README · dist 1.29.0/data URI 93/용량
  · 로직: exportJSON exportedAt·메타 키 기록(state 불변·state에 메타 없음) · getBackupMeta(정상·깨진 값 null) ·
    parseBackup meta.savedAt(exportedAt → updatedAt → null) · 요약 moods/diaries · 깨진/빈/다른 앱/백업 아님 차단
  · 화면(390×844 · 320×568):
    - 다크 모드 대비 전수 점검: 홈·캘린더·캐릭터·기록·통계 + 기록 검색 결과 + 주간 공유·이번 달 리포트·이번 달 공유·습관 상세·습관 공유·
      목표 상세·목표 수정·단계 체크 시트·할 일 편집(내 루틴 팩·루틴 팩 편집)·습관 관리·습관 편집·일기·집중·목표 관리·업적·연말 결산·
      설정·프로필·캐릭터 선택·앱 정보·개인정보·기록 초기화·백업 불러오기(처음/미리보기/오류)·상점·방 자랑 공유 — 글자 <4.5:1 0 · 테두리 <4.5:1 0
      (팔레트 견본 .swatch 테두리 제외) · 다크 컬러 테마 10종 홈 화면도 0
    - 라이트 모드 색감 유지: 라이트 토큰(글자·테두리) 그대로 · 라이트에서만 쓰는 opacity·danger 버튼 색 그대로
    - 설정 「마지막 백업 · YYYY.MM.DD HH:MM」: 백업 전 안내 → 내보내기 직후 즉시 표시 · 새로고침 후 유지 · state 키에는 메타 없음
    - 백업 미리보기 시트: 파일 선택 → 바로 덮어쓰지 않음 · 파일 이름·저장 시각·할 일·습관·일기·목표·레벨/별 요약 · 「취소」는 그대로 ·
      「덮어쓰기」로 복원(이전 데이터 스냅샷 보관 · 상태·화면 반영) · 저장 시각 없는 옛 백업은 updatedAt → 「알 수 없음」 ·
      깨진 JSON·빈 파일·다른 앱·백업 아님은 안내 문구로 차단(덮어쓰기 버튼 없음 · 기존 데이터 그대로)
    - 레이아웃: 390·320 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 하단 버튼 44px 한 줄 · 콘솔·페이지·요청 오류 0
  · dist 단일 파일(assets 없이): 1.29.0 실행 · 다크 홈 대비 0 · 백업 내보내기 메타/설정 표시 · 미리보기 → 덮어쓰기 · 오류 0
"""
import datetime
import functools
import http.server
import json
import os
import re
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v1230test')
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


def kst_text(iso):
    """ISO(UTC) → Asia/Seoul 'YYYY.MM.DD HH:MM'."""
    dt = datetime.datetime.fromisoformat(iso.replace('Z', '+00:00'))
    return dt.astimezone(datetime.timezone(datetime.timedelta(hours=9))).strftime('%Y.%m.%d %H:%M')


# ── 시드: 다크 대비 점검용 풍부한 상태 ────────────────────────────────────────
SEED_DARK = r"""(opts) => {
  const L = ND.Logic, T = L.todayKey();
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.settings.mode = 'dark'; st.settings.accent = 'peach';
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
  L.toggleHabit(st, h3.id, T);
  const g1 = L.saveGoal(st, {title: '2027 건강 목표', category: 'health', reason: '올해는 꾸준히 움직이고 싶어요', dueDate: L.addDays(T, 30), habitIds: [h.id, h2.id], linkCategory: true, progressMode: 'auto'}).goal;
  g1.createdAt = L.addDays(T, -30) + 'T00:00:00.000Z';
  const tOk = L.saveTask(st, {title: '아침 스트레칭 하기', date: L.addDays(T, -1), category: 'health'}).task;
  L.toggleTask(st, L.tasksForDate(st, L.addDays(T, -1)).find(x => x.id === tOk.id));
  const tToday = L.saveTask(st, {title: '건강 검진 예약하기', date: T, time: '09:00', priority: 'important', category: 'health', steps: [{text: '병원 전화하기', done: true}, {text: '신분증 챙기기', done: false}]}).task;
  L.saveTask(st, {title: '주간 보고서 초안 쓰기', date: T, time: '14:00', priority: 'hard', category: 'work', memo: '금요일 회의 전까지', steps: [{text: '자료 정리', done: false}, {text: '초안 작성', done: false}, {text: '검토 요청', done: false}]});
  L.saveTask(st, {title: '장보기', date: L.addDays(T, 2), category: 'etc'});
  L.saveTask(st, {title: '2027 목표 점검', date: L.addDays(T, 5), category: 'self', repeat: {freq: 'weekly', interval: 1, days: [1]}});
  L.toggleTask(st, L.tasksForDate(st, T).find(x => x.id === tToday.id));
  const g2 = L.saveGoal(st, {title: '책 12권 읽기', category: 'self', dueDate: L.addDays(T, -3), habitIds: [], linkCategory: false, progressMode: 'manual', manual: 40}).goal;
  g2.createdAt = L.addDays(T, -20) + 'T00:00:00.000Z';
  const g3 = L.saveGoal(st, {title: '가벼워지기', category: 'health', reason: '몸을 가볍게', dueDate: L.addDays(T, 10), habitIds: [], linkCategory: false, progressMode: 'manual', manual: 100}).goal;
  g3.createdAt = L.addDays(T, -5) + 'T00:00:00.000Z';
  L.toggleGoalDone(st, g3.id);
  const g4 = L.saveGoal(st, {title: '주말만 운동', category: 'work', dueDate: T, habitIds: [h4.id], linkCategory: true, progressMode: 'auto'}).goal;
  g4.createdAt = T + 'T00:00:00.000Z';
  const moods = [4,5,3,4,2,5,4,3,4,4,5,3,4,4];
  for (let i = 0; i < 14; i++) {
    const k = L.addDays(T, -i);
    L.setMood(st, k, moods[i]);
    if (i % 2 === 0) L.setNote(st, k, '오늘은 아침에 일찍 일어나서 산책을 했다. 공기가 좋았다.');
  }
  for (let i = 0; i < 6; i++) {
    const k = L.addDays(T, -i);
    L.addFocusLog(st, {minutes: 25 + i % 3 * 5, date: k, taskTitle: '주간 보고서 초안 쓰기'});
  }
  L.saveRoutinePack(st, {name: '아침 루틴', items: [{title: '세수하기', category: 'self', priority: 'normal', steps: [{text: '찬물로 세수'}, {text: '수분 크림'}]}, {title: '스트레칭', category: 'health', priority: 'important', steps: [{text: '목 풀기'}]}]});
  L.saveRoutinePack(st, {name: '퇴근 후', items: [{title: '책상 정리', category: 'work', priority: 'normal'}, {title: '내일 할 일 적기', category: 'work', priority: 'important'}]});
  L.evaluateAchievements(st);
  st.inventory.owned = st.inventory.owned.concat(['hat_ribbon', 'hat_crown', 'glasses_round', 'bg_night', 'bg_xmas']);
  st.inventory.equipped.hat = 'hat_ribbon';
  st.inventory.room.bg = 'bg_night';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  ND.Storage.save(st); ND.App.setState(st);
  window.__seed = {T: T, hId: h.id, h2Id: h2.id, h3Id: h3.id, h4Id: h4.id, tId: tToday.id,
    g1Id: g1.id, g2Id: g2.id, g3Id: g3.id, g4Id: g4.id};
  const nav = document.querySelector('.nav-item[data-tab="home"]'); if (nav) nav.click();
}"""

# ── 시드: 백업 흐름용 A(현재) / B(백업 파일) ─────────────────────────────────
BACKUP_SEED = r"""(opts) => {
  const L = ND.Logic, T = L.todayKey();
  localStorage.removeItem('noah-daily.backup-meta.v1');
  localStorage.removeItem('noah-daily.backup.v1');
  localStorage.removeItem('noah-daily.backup.v1.manual');
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.settings.mode = 'light'; st.settings.accent = 'peach';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  const h = L.saveHabit(st, {title: '아침 스트레칭', days: [1,2,3,4,5], category: 'health'}).habit;
  L.toggleHabit(st, h.id, T);
  L.saveTask(st, {title: '현재 할 일 1', date: T, category: 'health'});
  L.setMood(st, T, 4); L.setNote(st, T, '현재 상태의 일기');
  L.saveGoal(st, {title: '현재 목표', category: 'health', dueDate: L.addDays(T, 30), habitIds: [h.id], linkCategory: true, progressMode: 'auto'});
  ND.Storage.save(st); ND.App.setState(st);
  window.__stateA = {tasks: st.tasks.map(x => x.title), profile: {characterId: st.profile.characterId, characterName: st.profile.characterName},
    xp: st.progress.xp, points: st.progress.points};
  /* B — 백업 파일 (다른 사람/다른 기록처럼) */
  const sb = ND.createState(); sb.onboarded = true;
  sb.profile = {nickname: '기헌', characterId: 'dog', characterName: '보리'};
  sb.settings.mode = 'light'; sb.settings.accent = 'mint';
  sb.progress.xp = 400; sb.progress.points = 120; sb.progress.lifetimePoints = 300; sb.progress.bestLevel = 3;
  const hb = L.saveHabit(sb, {title: '물 마시기', days: [0,1,2,3,4,5,6], category: 'health'}).habit;
  for (let i = 0; i < 3; i++) L.toggleHabit(sb, hb.id, L.addDays(T, -i));
  L.saveTask(sb, {title: '백업 할 일 1', date: T, category: 'work'});
  L.saveTask(sb, {title: '백업 할 일 2', date: L.addDays(T, 1), category: 'work'});
  L.saveTask(sb, {title: '백업 할 일 3', date: L.addDays(T, -1), category: 'work'});
  const doneSb = L.tasksForDate(sb, L.addDays(T, -1)).find(x => x.title === '백업 할 일 3');
  L.toggleTask(sb, doneSb);
  L.setMood(sb, T, 5); L.setNote(sb, T, '백업 일기 1');
  L.setMood(sb, L.addDays(T, -1), 3);
  L.saveGoal(sb, {title: '백업 목표', category: 'self', dueDate: L.addDays(T, 20), habitIds: [], linkCategory: false, progressMode: 'manual', manual: 55});
  L.addFocusLog(sb, {minutes: 25, date: T, taskTitle: '백업 할 일 1'});
  const out = ND.Storage.exportJSON(sb);
  window.__backupB = {text: out.text, exportedAt: out.exportedAt,
    tasks: sb.tasks.map(x => x.title), habitTitles: sb.habits.map(x => x.title), goalTitles: sb.goals.map(x => x.title),
    points: sb.progress.points, xp: sb.progress.xp, level: ND.levelInfo(sb.progress.xp).level,
    diaries: Object.keys(sb.logs).filter(k => sb.logs[k] && sb.logs[k].note).length,
    moods: Object.keys(sb.logs).filter(k => sb.logs[k] && sb.logs[k].mood).length,
    focusLog: sb.focusLog.length, owned: sb.inventory.owned.length,
    note: sb.logs[T].note, mood: sb.logs[T].mood};
  /* B 내보내기는 메타 키를 B 시각으로 바꿈 — 현재 상태 A 는 그대로 저장돼 있음
     (기록된 사실을 window.__metaAfterB 에 담아 두고, 「백업 전」 화면 시험을 위해 메타 키는 비웁니다) */
  window.__metaAfterB = localStorage.getItem('noah-daily.backup-meta.v1');
  localStorage.removeItem(ND.APP.backupMetaKey);
}"""

# ── 다크 모드 대비 감사 JS ────────────────────────────────────────────────────
AUDIT_JS = r"""(opts) => {
  const rootSel = opts.root || '#screen';
  const root = document.querySelector(rootSel) || document.body;
  function parseColor(s) {
    if (!s) return null;
    s = String(s).trim();
    if (s === 'transparent') return [0,0,0,0];
    let m = s.match(/^rgba?\(([^)]+)\)$/);
    if (m) {
      const p = m[1].split(',').map(x => parseFloat(x));
      return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1];
    }
    m = s.match(/^#([0-9a-f]{3,8})$/i);
    if (m) {
      let h = m[1];
      if (h.length === 3) h = h[0]+h[0]+h[1]+h[1]+h[2]+h[2];
      if (h.length === 6) return [parseInt(h.slice(0,2),16), parseInt(h.slice(2,4),16), parseInt(h.slice(4,6),16), 1];
      if (h.length === 8) return [parseInt(h.slice(0,2),16), parseInt(h.slice(2,4),16), parseInt(h.slice(4,6),16), parseInt(h.slice(6,8),16)/255];
    }
    return null;
  }
  function over(fg, bg) {
    const a = fg[3];
    return [fg[0]*a + bg[0]*(1-a), fg[1]*a + bg[1]*(1-a), fg[2]*a + bg[2]*(1-a), 1];
  }
  function lin(c) { c = c/255; return c <= 0.04045 ? c/12.92 : Math.pow((c+0.055)/1.055, 2.4); }
  function lum(rgb) { return 0.2126*lin(rgb[0]) + 0.7152*lin(rgb[1]) + 0.0722*lin(rgb[2]); }
  function contrast(a, b) { const la = lum(a), lb = lum(b); const hi = Math.max(la, lb), lo = Math.min(la, lb); return (hi + 0.05) / (lo + 0.05); }
  function hex(rgb) { return '#' + rgb.slice(0,3).map(x => Math.round(x).toString(16).padStart(2,'0')).join(''); }
  function effBg(el) {
    const chain = [];
    let p = el;
    while (p && p.nodeType === 1) { chain.push(p); p = p.parentElement; }
    const bodyBg = parseColor(getComputedStyle(document.body).backgroundColor) || [29,26,27,1];
    let bg = [bodyBg[0], bodyBg[1], bodyBg[2], 1];
    for (let i = chain.length - 1; i >= 0; i--) {
      const cs = getComputedStyle(chain[i]);
      const bc = parseColor(cs.backgroundColor);
      if (bc && bc[3] > 0) bg = over(bc, bg);
    }
    return bg;
  }
  function visible(el) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') return false;
    let o = 1;
    let p = el;
    while (p && p.nodeType === 1) {
      const c = getComputedStyle(p);
      if (c.display === 'none' || c.visibility === 'hidden') return false;
      o *= parseFloat(c.opacity || '1');
      p = p.parentElement;
    }
    if (o < 0.05) return false;
    const r = el.getBoundingClientRect();
    return r.width >= 1 && r.height >= 1;
  }
  function cls(el) { return el.tagName.toLowerCase() + (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\s+/).slice(0,3).join('.') : ''); }
  function opacityOf(el) { let o = 1; let p = el; while (p && p.nodeType === 1) { o *= parseFloat(getComputedStyle(p).opacity || '1'); p = p.parentElement; } return o; }

  const textItems = [];
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = walker.nextNode())) {
    const txt = (n.textContent || '').trim();
    if (!txt) continue;
    const el = n.parentElement;
    if (!el) continue;
    if (['SCRIPT','STYLE','NOSCRIPT'].indexOf(el.tagName) >= 0) continue;
    if (el.closest('[aria-hidden="true"]')) continue;
    if (/\p{Extended_Pictographic}/u.test(txt) && !/[\p{L}\p{N}]/u.test(txt)) continue;
    if (!visible(el)) continue;
    const cs = getComputedStyle(el);
    const fg0 = parseColor(cs.color);
    if (!fg0) continue;
    const bg = effBg(el);
    const op = opacityOf(el);
    const fg = [fg0[0], fg0[1], fg0[2], fg0[3] * op];
    const comp = over(fg, bg);
    const ratio = contrast(comp, bg);
    const fs = parseFloat(cs.fontSize), fw = parseInt(cs.fontWeight, 10) || 400;
    const large = fs >= 24 || (fs >= 18.66 && fw >= 700);
    const thr = large ? 3.0 : 4.5;
    if (ratio < thr) {
      textItems.push({sel: cls(el), text: txt.slice(0, 28), color: hex(comp), bg: hex(bg), ratio: Math.round(ratio*100)/100, fs: fs, fw: fw});
    }
  }

  const borderItems = [];
  /* 팔레트 견본(.swatch)은 라이트 색 견본이라 제외 — 글자 대비는 위 텍스트 감사에 포함 */
  const all = root.querySelectorAll('button:not(.swatch), [role="button"], .pill, .tag, .chip, [class*="chip"], [class*="badge"], [class*="pill"], [class*="tag"], input, select, textarea, .seg__btn, .opt');
  const seen = new Set();
  all.forEach(el => {
    if (!visible(el)) return;
    const cs = getComputedStyle(el);
    const sides = [['Top', cs.borderTopWidth, cs.borderTopColor, cs.borderTopStyle], ['Right', cs.borderRightWidth, cs.borderRightColor, cs.borderRightStyle], ['Bottom', cs.borderBottomWidth, cs.borderBottomColor, cs.borderBottomStyle], ['Left', cs.borderLeftWidth, cs.borderLeftColor, cs.borderLeftStyle]];
    const widths = sides.map(s => parseFloat(s[1]) || 0);
    if (!widths.some(w => w > 0)) return;
    let bc = null;
    for (const s of sides) { if ((parseFloat(s[1]) || 0) > 0 && s[3] !== 'none') { bc = parseColor(s[2]); if (bc && bc[3] > 0) break; } }
    if (!bc || bc[3] === 0) return;
    const own = effBg(el);
    const outside = effBg(el.parentElement || document.body);
    const op = opacityOf(el);
    const cIn = over([bc[0], bc[1], bc[2], bc[3]*op], own);
    const cOut = over([bc[0], bc[1], bc[2], bc[3]*op], outside);
    const diff = Math.abs(cIn[0]-own[0]) + Math.abs(cIn[1]-own[1]) + Math.abs(cIn[2]-own[2]);
    const ratio = (diff < 12) ? contrast(own, outside) : Math.min(contrast(cIn, own), contrast(cOut, outside));
    if (ratio < 4.5) {
      const key = cls(el) + '|' + hex(cIn) + '|' + hex(own);
      if (!seen.has(key)) {
        seen.add(key);
        borderItems.push({sel: cls(el), text: (el.textContent || el.getAttribute('aria-label') || '').trim().slice(0, 24), border: hex(cIn), own: hex(own), out: hex(outside), ratio: Math.round(ratio*100)/100});
      }
    }
  });
  return {textItems, borderItems};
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


# ── 1. 정적 검증 ─────────────────────────────────────────────────────────────
def static_checks():
    print('· 1. 정적 검증')
    data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
    storage = open(os.path.join(ROOT, 'js', 'storage.js'), encoding='utf-8').read()
    app = open(os.path.join(ROOT, 'js', 'app.js'), encoding='utf-8').read()
    logic = open(os.path.join(ROOT, 'js', 'logic.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'css', 'style.css'), encoding='utf-8').read()
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    dist_path = os.path.join(ROOT, 'dist', 'noah-daily.html')
    dist = open(dist_path, encoding='utf-8').read()
    index = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()

    if "version: '1.29.0'" in data:
        ok('앱 버전 1.29.0')
    else:
        bad('data.js 버전이 1.29.0이 아님')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.29.0-1':
        ok('서비스워커 캐시 noah-daily-v1.29.0-1')
    else:
        bad('서비스워커 캐시 이상: %s' % (m.group(1) if m else '없음'))

    if ('schemaVersion: 2' in data and "backupMetaKey: 'noah-daily.backup-meta.v1'" in data
            and 'storageKey' in data and "storageKey: 'noah-daily.state.v1'" in data):
        ok('data.js: schemaVersion 2 유지 · 별도 메타 키 noah-daily.backup-meta.v1 추가 (state 키·구조 그대로)')
    else:
        bad('data.js 저장 키/스키마 이상')

    st_need = ['recordBackup: function', 'getBackupMeta: function', 'Storage.recordBackup(exportedAt)',
               'lastBackupAt', 'ND.APP.backupMetaKey', 'out.meta = {', 'savedAt: exportedAt || updatedAt || null',
               'moods: logKeys.filter', 'diaries: logKeys.filter', 'rawRemove(ND.APP.backupMetaKey)']
    miss = [x for x in st_need if x not in storage]
    if not miss:
        ok('storage.js: recordBackup·getBackupMeta(별도 키) · exportJSON exportedAt·메타 기록 · parseBackup meta(savedAt) · summary moods/diaries')
    else:
        bad('storage.js 누락: %s' % miss)
    if 'function (state) {\n      var exportedAt' in storage or 'var exportedAt = new Date().toISOString();' in storage:
        if 'state.backupMeta' not in storage and 'state.lastBackupAt' not in storage:
            ok('storage.js: 메타를 state에 넣지 않음 (schemaVersion 2·기존 저장 구조 무변경)')
        else:
            bad('storage.js 가 state에 메타를 넣음')

    app_need = ['function fmtBackupTime', "id=\"backup-last\"", '마지막 백업 · ', '아직 백업한 적 없어요',
                "title = '백업 미리보기'", "sub = '덮어쓰기 전에 내용을 확인해 주세요'",
                'id="import-preview"', 'id="import-saved-at"', 'id="import-apply-btn"', '>덮어쓰기</button>',
                '>취소</button>', '이 파일은 복원할 수 없어요.', '기존 데이터는 그대로 두었어요.',
                "['일기',", "'저장 시각'", 'renderModalKeepScroll(\'[data-act="data-export"]\')',
                'res.fileName = file.name', "m.type === 'import'"]
    miss_app = [x for x in app_need if x not in app]
    if not miss_app:
        ok('app.js: fmtBackupTime · 설정 #backup-last 「마지막 백업 · YYYY.MM.DD HH:MM」 · 내보내기 후 즉시 갱신 · '
           '백업 미리보기 시트(저장 시각·요약·파일명) · 「취소」/「덮어쓰기」 · 깨진 파일 안내 차단')
    else:
        bad('app.js 누락: %s' % miss_app)
    if 'function modalImport' in app and "title = '백업 미리보기'" in app and "res.ok" in app:
        # 미리보기 전에는 적용 버튼이 없고 res.ok 일 때만 「덮어쓰기」 버튼
        tail = app[app.find('function modalImport'):app.find('function modalReset')]
        if tail.count('data-act="import-apply"') == 1 and 'res.ok' in tail and "foot = '<button class=\"btn btn--ghost\" type=\"button\" data-act=\"modal-close\">취소</button>'" in tail:
            ok('app.js modalImport: ok 일 때만 취소+덮어쓰기 버튼 · 오류/처음에는 덮어쓰기 없음')
        else:
            bad('modalImport 버튼 조건 이상')

    # 기존 XP·보상·밸런스·logic 무변경
    if 'awardOnce' in logic and 'toggleHabit: function' in logic and 'goalDetail: function' in logic:
        ok('logic.js: 기존 보상·XP·밸런스 규칙 무변경 (1.29.0 logic 수정 없음)')
    else:
        bad('logic.js 이상')

    # CSS — 라이트 토큰 그대로
    root_block = css[css.find(':root {'):css.find('html[data-mode="dark"] {')]
    light_need = ['--bg: #FFFBF7;', '--surface: #FFFFFF;', '--line: #F1E4D9;', '--line-strong: #E3D2C4;',
                  '--text: #3D322C;', '--text-soft: #6E5F55;', '--text-mute: #9E8D82;', '--danger: #D97676;']
    miss_light = [x for x in light_need if x not in root_block]
    if not miss_light:
        ok('style.css: 라이트(:root) 토큰 색감 그대로 (text-mute·line·line-strong·text·surface 등 8개)')
    else:
        bad('라이트 토큰 변경 감지: %s' % miss_light)

    # CSS — 다크 토큰
    dark_block = css[css.find('html[data-mode="dark"] {'):css.find('/* 기본 테마 명시')]
    dark_need = ['--line: #9C948D;', '--line-strong: #A39B94;', '--text-soft: #CFBDB2;', '--text-mute: #B2A097;']
    miss_dark = [x for x in dark_need if x not in dark_block]
    if not miss_dark:
        ok('style.css: 다크 토큰 보정 (--text-mute #B2A097 · --line #9C948D · --line-strong #A39B94 → 표면 3단계 모두 4.5:1 이상)')
    else:
        bad('다크 토큰 누락: %s' % miss_dark)

    blk = css[css.find('1.23.0 — 다크 모드 대비 보정'):]
    css_need = ['1.23.0 — 다크 모드 대비 보정',
                'html[data-mode="dark"] .cal-cell.is-out { opacity: 1; }',
                'html[data-mode="dark"] .cal-cell.is-out .cal-cell__day { color: var(--text-mute); }',
                'html[data-mode="dark"] .btn[disabled]', 'html[data-mode="dark"] .task-step-move:disabled',
                'html[data-mode="dark"] .ach.is-locked { opacity: 1; filter: none; }',
                'html[data-mode="dark"] .ach-row.is-locked { opacity: 1; }',
                'html[data-mode="dark"] .item-card.is-locked { opacity: 1; }',
                'html[data-mode="dark"] .shop-item.is-locked { opacity: 1; }',
                'html[data-mode="dark"] .mood-dist__row.is-zero { opacity: 0.88; }',
                'html[data-mode="dark"] .wr-badge { opacity: 1; }',
                'html[data-mode="dark"] .hd-wd__cell.is-off { opacity: 1; }',
                'html[data-mode="dark"] .task-row.is-done .task-steps-chip { opacity: 1; }',
                'html[data-mode="dark"] .task-steps-chip:not(.is-all)',
                'html[data-mode="dark"] .day-chip.is-mood',
                'html[data-mode="dark"] .day-chip--rate:not([data-heat="0"])',
                'html[data-mode="dark"] .gd-tag--dday:not(.is-done):not(.is-over):not(.is-today)',
                'html[data-mode="dark"] .search-chip--habit',
                'html[data-mode="dark"] .month-link', 'html[data-mode="dark"] .wr-line',
                'html[data-mode="dark"] .gd-status.is-active',
                'html[data-mode="dark"] .tpl-chip.is-on .tpl-chip__desc { color: var(--good); }',
                'html[data-mode="dark"] .btn--danger { color: #2A1414; }',
                'html[data-mode="dark"] .habit-chip.is-done .habit-chip__check { color: #173A2E; }',
                'html[data-mode="dark"] .habit-chip.is-done .habit-chip__days { border-color: var(--good); }',
                '.backup-last {', '.import-preview__file {', '.import-preview__error-title {',
                '.import-preview__errors {', '.import-preview__safe {', 'word-break: keep-all;']
    miss_css = [x for x in css_need if x not in blk]
    if not miss_css:
        ok('style.css: 1.23.0 블록 — 다크 대비 보정(달력 밖 날짜·비활성 버튼·잠금 업적/상품·빈 기분·배지·칩 테두리·danger 버튼·체크 아이콘) '
           '+ 백업 미리보기/마지막 백업 스타일 모두 html[data-mode="dark"] 한정')
    else:
        bad('style.css 1.23.0 블록 누락: %s' % miss_css)
    # 1.23.0 블록의 색 보정은 모두 다크 한정인지 (라이트에 새는 규칙 0)
    dark_count = blk.count('html[data-mode="dark"]')
    if dark_count >= 30 and ':root {' not in blk and 'html[data-mode="dark"] {' not in blk:
        ok('style.css: 1.23.0 색 보정 %d개 규칙 전부 html[data-mode="dark"] 한정 · :root/다크 토큰 블록 외 라이트 변경 없음' % dark_count)
    else:
        bad('1.23.0 블록의 다크 한정 규칙 부족/라이트 누출: dark_count=%d' % dark_count)

    doc_path = os.path.join(ROOT, 'docs', 'v1.23.0.md')
    ref_path = os.path.join(ROOT, 'docs', 'v1.23.0-references.md')
    if os.path.exists(doc_path) and os.path.getsize(doc_path) >= 5000:
        dd = open(doc_path, encoding='utf-8').read()
        need_d = ['다크 모드', '대비', '4.5:1', 'text-mute', 'line-strong', '백업', '마지막 백업', '미리보기', '덮어쓰기',
                  '취소', 'backup-meta', 'schemaVersion 2', 'v1230test', '한계']
        if all(x in dd for x in need_d):
            ok('docs/v1.23.0.md: %.1fKB · 다크 대비 보정·백업 미리보기·검증 절차·한계' % (os.path.getsize(doc_path) / 1024))
        else:
            bad('docs/v1.23.0.md 내용 부족: %s' % [x for x in need_d if x not in dd])
    else:
        bad('docs/v1.23.0.md 없음/작음')
    if os.path.exists(ref_path) and os.path.getsize(ref_path) >= 1000:
        dr = open(ref_path, encoding='utf-8').read()
        names = ['WCAG', 'WebAIM', 'Material Design', 'Apple', 'Android']
        links = re.findall(r'https?://[^\s)]+', dr)
        if all(n in dr for n in names) and len(links) >= 5 and '레퍼런스' in dr:
            ok('docs/v1.23.0-references.md: 다크 대비·백업/복원 사례 %d곳(%s) 링크' % (len(links), ', '.join(names)))
        else:
            bad('docs/v1.23.0-references.md 내용 부족 (links %d)' % len(links))
    else:
        bad('docs/v1.23.0-references.md 없음/작음')

    if ('1.29.0' in readme and 'docs/v1.23.0.md' in readme and 'v1.23.0-references.md' in readme
            and 'v1230test.py' in readme and 'verify_live_v1230.py' in readme
            and 'docs/v1.22.0.md' in readme and '다크 모드 대비' in readme and '백업 미리보기' in readme):
        ok('README.md: 1.29.0·다크 모드 대비·백업 미리보기·docs 링크·테스트 안내 반영 · 이전 문서 링크 유지')
    else:
        bad('README.md 1.29.0 반영 부족')

    if ("version: '1.29.0'" in dist and 'backupMetaKey' in dist and 'lastBackupAt' in dist and 'import-preview' in dist
            and '덮어쓰기' in dist and '1.23.0 — 다크 모드 대비 보정' in dist and '--text-mute: #B2A097' in dist):
        ok('dist 단일 파일 1.29.0: 다크 대비 보정·백업 메타·미리보기 시트 코드·스타일 포함')
    else:
        bad('dist 에 1.29.0 기능이 없음')
    dkb = os.path.getsize(dist_path) / 1024
    duri = len(re.findall(r'data:image/(?:webp|png|jpeg);base64,', dist))
    if duri == 93 and 2818 < dkb < 3100:
        ok('dist: %.1fKB (1.22.0 2,818.5KB 대비 %+.1fKB) · data URI %d개(그림 자산 그대로) · 3,100KB 미만' % (dkb, dkb - 2818.5, duri))
    else:
        bad('dist 용량/데이터URI 이상: %.1fKB · %d개' % (dkb, duri))
    if 'import-file' in index and 'id="import-file"' in index:
        ok('index.html: 숨은 파일 입력 #import-file 그대로')
    else:
        bad('index.html #import-file 없음')


# ── 2. 로직 검증 ─────────────────────────────────────────────────────────────
LOGIC_JS = r"""() => {
  const S = ND.Storage;
  const out = {};
  const st = ND.createState(); st.onboarded = true;
  const L = ND.Logic, T = L.todayKey();
  L.saveTask(st, {title: '로직 할 일', date: T, category: 'work'});
  L.saveTask(st, {title: '로직 할 일 2', date: T, category: 'work'});
  const h = L.saveHabit(st, {title: '로직 습관', days: [1,2,3,4,5], category: 'health'}).habit;
  L.setMood(st, T, 4); L.setNote(st, T, '로직 일기');
  L.saveGoal(st, {title: '로직 목표', category: 'self', dueDate: L.addDays(T, 30), habitIds: [], linkCategory: false, progressMode: 'manual', manual: 30});
  localStorage.removeItem(ND.APP.backupMetaKey);
  out.meta0 = S.getBackupMeta();
  const stateTextBefore = JSON.stringify(st);
  const keysBefore = Object.keys(st).sort();
  const exp = S.exportJSON(st);
  const payload = JSON.parse(exp.text);
  out.exp = {exportedAt: exp.exportedAt, payloadExportedAt: payload.exportedAt, schema: payload.schemaVersion,
    app: payload.app, appVersion: payload.appVersion, hasMetaKey: Object.prototype.hasOwnProperty.call(payload.data, 'backupMeta'),
    sameState: JSON.stringify(st) === stateTextBefore, keysSame: JSON.stringify(Object.keys(st).sort()) === JSON.stringify(keysBefore)};
  out.meta1 = S.getBackupMeta();
  out.meta1raw = localStorage.getItem(ND.APP.backupMetaKey);
  out.stateHasMeta = (localStorage.getItem(ND.APP.storageKey) || '').includes('lastBackupAt');
  localStorage.setItem(ND.APP.backupMetaKey, 'not-json');
  out.metaBad = S.getBackupMeta();
  localStorage.setItem(ND.APP.backupMetaKey, JSON.stringify({lastBackupAt: 'nope'}));
  out.metaBadDate = S.getBackupMeta();
  localStorage.removeItem(ND.APP.backupMetaKey);

  const p1 = S.parseBackup(exp.text);
  out.p1 = {ok: p1.ok, meta: p1.meta, summary: {tasks: p1.summary.tasks, habits: p1.summary.habits, goals: p1.summary.goals,
    diaries: p1.summary.diaries, moods: p1.summary.moods, logs: p1.summary.logs, focusLog: p1.summary.focusLog, level: p1.summary.level, points: p1.summary.points}};
  /* exportedAt가 없는 옛 백업 → updatedAt 폴백 */
  const oldPayload = JSON.parse(exp.text);
  delete oldPayload.exportedAt;
  oldPayload.data.updatedAt = '2026-12-01T00:00:00.000Z';
  const p2 = S.parseBackup(JSON.stringify(oldPayload));
  out.p2 = {ok: p2.ok, savedAt: p2.meta && p2.meta.savedAt, exportedAt: p2.meta && p2.meta.exportedAt};
  delete oldPayload.data.updatedAt;
  const p3 = S.parseBackup(JSON.stringify(oldPayload));
  out.p3 = {ok: p3.ok, savedAt: p3.meta && p3.meta.savedAt};
  /* raw state (data 래퍼 없음) 호환 */
  const rawState = ND.createState(); rawState.onboarded = true; rawState.updatedAt = '2026-11-30T01:00:00.000Z';
  const p4 = S.parseBackup(JSON.stringify(rawState));
  out.p4 = {ok: p4.ok, savedAt: p4.meta && p4.meta.savedAt, appVersion: p4.meta && p4.meta.appVersion};

  /* 잘못된 파일들 */
  const cases = [['', 'empty'], ['   ', 'blank'], ['{not json', 'broken'], ['[]', 'array'], ['123', 'number'],
    ['{"hello":1}', 'hello'], ['{"app":"다른앱","data":{"tasks":[]}}', 'otherApp'],
    ['{"app":"NOAH Daily","data":{"goals":[{"title":""}]}}', 'noCore'], ['{"app":"NOAH Daily","data":[]}', 'dataArray']];
  out.bad = cases.map(([text, name]) => { const r = S.parseBackup(text); return {name: name, ok: r.ok, err: (r.errors || [])[0] || '', hasState: !!r.state}; });
  /* 1.23.0: 새 저장 필드 0 — state에 메타 없음 (schemaVersion 2) */
  out.schema = ND.APP.schemaVersion;
  out.stateKeysContain = keysBefore.filter(k => /backup/i.test(k));
  return out;
}"""


def logic_checks(page):
    print('· 2. 로직 (백업 메타·미리보기 메타·잘못된 파일)')
    d = page.evaluate(LOGIC_JS)
    if d['meta0'] is None:
        ok('시작: 백업 메타 없음 (getBackupMeta null)')
    else:
        bad('시작 메타가 있음: %s' % d['meta0'])
    e = d['exp']
    if (e['app'] == 'NOAH Daily' and e['schema'] == 2 and e['appVersion'] == '1.29.0'
            and e['exportedAt'] and e['exportedAt'] == e['payloadExportedAt'] and not e['hasMetaKey']
            and e['sameState'] and e['keysSame']):
        ok('exportJSON: exportedAt·schemaVersion 2·앱 1.29.0 · payload.data에 메타 없음 · state 객체 불변')
    else:
        bad('exportJSON 이상: %s' % e)
    m1 = d['meta1']
    raw = json.loads(d['meta1raw']) if d['meta1raw'] else {}
    if (m1 and m1['lastBackupAt'] == e['exportedAt'] and raw.get('lastBackupAt') == e['exportedAt']
            and not d['stateHasMeta']):
        ok('백업 메타: 별도 키 %s 에 {"lastBackupAt": exportedAt} 기록 · state 저장에 없음' % 'noah-daily.backup-meta.v1')
    else:
        bad('백업 메타 기록 이상: %s / %s' % (d['meta1'], d['meta1raw']))
    if d['metaBad'] is None and d['metaBadDate'] is None:
        ok('getBackupMeta: 깨진 JSON·잘못된 날짜면 null (안전)')
    else:
        bad('getBackupMeta 방어 실패: %s %s' % (d['metaBad'], d['metaBadDate']))

    p1 = d['p1']
    if (p1['ok'] and p1['meta']['savedAt'] == e['exportedAt'] and p1['meta']['exportedAt'] == e['exportedAt']
            and p1['meta']['appVersion'] == '1.29.0' and p1['meta']['schemaVersion'] == 2):
        ok('parseBackup meta: savedAt = exportedAt · appVersion 1.29.0 · schemaVersion 2')
    else:
        bad('parseBackup meta 이상: %s' % p1)
    sm = p1['summary']
    if sm['tasks'] == 2 and sm['habits'] == 1 and sm['goals'] == 1 and sm['diaries'] == 1 and sm['moods'] == 1 and sm['logs'] == 1:
        ok('summary: 할 일 2 · 습관 1 · 목표 1 · 일기 1편 · 기분 1일 (moods/diaries 추가, 기존 logs 유지)')
    else:
        bad('summary 이상: %s' % sm)
    if d['p2']['ok'] and d['p2']['savedAt'] == '2026-12-01T00:00:00.000Z' and d['p2']['exportedAt'] is None:
        ok('옛 백업(exportedAt 없음): 저장 시각이 data.updatedAt으로 폴백')
    else:
        bad('updatedAt 폴백 이상: %s' % d['p2'])
    if d['p3']['ok'] and d['p3']['savedAt'] is None:
        ok('exportedAt·updatedAt 모두 없는 백업: savedAt null (미리보기에서 「알 수 없음」)')
    else:
        bad('savedAt null 처리 이상: %s' % d['p3'])
    if d['p4']['ok'] and d['p4']['savedAt'] == '2026-11-30T01:00:00.000Z' and d['p4']['appVersion'] is None:
        ok('data 래퍼 없는 예전 raw state 백업도 호환 (updatedAt 폴백 · appVersion null)')
    else:
        bad('raw state 백업 이상: %s' % d['p4'])
    if all(not b['ok'] and b['err'] and not b['hasState'] for b in d['bad']):
        ok('잘못된 파일 차단 9종(빈 파일·공백·깨진 JSON·배열·숫자·남의 객체·다른 앱·핵심 없음·data 배열) — 모두 ok=false + 안내 문구')
    else:
        bad('잘못된 파일 허용: %s' % [b for b in d['bad'] if b['ok'] or not b['err']])
    if d['schema'] == 2 and not d['stateKeysContain']:
        ok('schemaVersion 2 유지 · state 최상위 키에 backup 관련 필드 0')
    else:
        bad('state 구조 변경: schema %s keys %s' % (d['schema'], d['stateKeysContain']))


# ── 3. 화면 검증: 다크 대비 ───────────────────────────────────────────────────
def _audit(page, root='#screen'):
    return page.evaluate(AUDIT_JS, {'root': root})


def _fmt_fails(r, limit=4):
    out = []
    for it in r['textItems'][:limit]:
        out.append('T %.2f %s fg=%s bg=%s "%s"' % (it['ratio'], it['sel'][:36], it['color'], it['bg'], it['text']))
    for it in r['borderItems'][:limit]:
        out.append('B %.2f %s border=%s own=%s "%s"' % (it['ratio'], it['sel'][:36], it['border'], it['own'], it['text']))
    return ' | '.join(out)


def _assert_audit(page, label, root='#screen'):
    page.wait_for_timeout(460)
    r = _audit(page, root)
    if not r['textItems'] and not r['borderItems']:
        ok('다크 대비 %s — 글자·테두리 4.5:1 미만 0' % label)
    else:
        bad('다크 대비 %s — 글자 %d · 테두리 %d건: %s' % (label, len(r['textItems']), len(r['borderItems']), _fmt_fails(r)))


def dark_contrast_checks(ctx):
    print('· 3. 화면 — 다크 모드 대비 전수 점검')
    page = ctx.new_page()
    errs = []
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(SEED_DARK, {})
    page.wait_for_timeout(600)
    mode = page.evaluate("() => [document.documentElement.getAttribute('data-mode'), document.documentElement.getAttribute('data-accent')]")
    if mode == ['dark', 'peach']:
        ok('시드: 다크 모드(peach) 적용')
    else:
        bad('다크 모드 적용 실패: %s' % mode)

    def tab(t):
        page.evaluate("(t) => { const n = document.querySelector('.nav-item[data-tab=\"' + t + '\"]'); if (n) n.click(); }", t)
        page.wait_for_timeout(320)

    def click(sel):
        page.evaluate("(s) => { const el = document.querySelector(s); if (el) el.click(); }", sel)
        page.wait_for_timeout(420)

    def close():
        page.evaluate("() => { const el = document.querySelector('#modal-root [data-act=\"modal-close\"]'); if (el) el.click(); }")
        page.wait_for_timeout(300)

    for t, name in [('home', '홈'), ('calendar', '캘린더'), ('character', '캐릭터'), ('records', '기록'), ('stats', '통계')]:
        tab(t)
        _assert_audit(page, name)

    tab('records')
    page.evaluate("() => { const i = document.getElementById('record-search-input'); if (i) { i.value = '산책'; i.dispatchEvent(new Event('input', {bubbles: true})); } }")
    _assert_audit(page, '기록 검색 결과')

    tab('stats')
    click('[data-act="week-share-open"]')
    page.wait_for_timeout(800)
    _assert_audit(page, '주간 공유 모달', '#modal-root')
    close()
    click('[data-act="month-open"]')
    _assert_audit(page, '이번 달 리포트', '#modal-root')
    click('#modal-root [data-act="month-share-open"]')
    page.wait_for_timeout(700)
    _assert_audit(page, '이번 달 공유 모달', '#modal-root')
    close(); close()

    tab('home')
    click('[data-act="habit-detail"]')
    _assert_audit(page, '습관 상세', '#modal-root')
    click('#modal-root [data-act="habit-share-open"]')
    page.wait_for_timeout(800)
    _assert_audit(page, '습관 공유 모달', '#modal-root')
    close(); close()

    click('[data-act="goal-detail"]')
    _assert_audit(page, '목표 상세', '#modal-root')
    click('#modal-root [data-act="goal-edit"]')
    _assert_audit(page, '목표 수정', '#modal-root')
    close(); close()

    click('[data-act="task-steps-open"]')
    _assert_audit(page, '하위 체크리스트 시트', '#modal-root')
    close()

    click('.task-main[data-act="task-edit"]')
    _assert_audit(page, '할 일 편집(단계)', '#modal-root')
    click('#modal-root [data-act="my-pack-mode"]')
    _assert_audit(page, '할 일 편집 — 내 루틴 팩', '#modal-root')
    click('#modal-root [data-act="my-pack-edit"]')
    _assert_audit(page, '루틴 팩 편집', '#modal-root')
    close(); close()

    click('[data-act="habit-manage"]')
    _assert_audit(page, '습관 관리', '#modal-root')
    click('#modal-root [data-act="habit-edit"]')
    _assert_audit(page, '습관 편집', '#modal-root')
    close(); close()

    click('[data-act="diary-open"]')
    _assert_audit(page, '기분·일기', '#modal-root')
    close()
    click('[data-act="focus-open"]')
    _assert_audit(page, '집중 타이머', '#modal-root')
    close()
    click('[data-act="goals-open"]')
    _assert_audit(page, '목표 관리(새 목표 비활성 포함)', '#modal-root')
    close()
    click('[data-act="achievements-open"]')
    _assert_audit(page, '업적(잠금 항목 포함)', '#modal-root')
    close()
    click('[data-act="review-open"]')
    _assert_audit(page, '연말 결산', '#modal-root')
    close()

    click('[data-act="settings-open"]')
    _assert_audit(page, '설정', '#modal-root')
    click('#modal-root [data-act="profile-open"]')
    _assert_audit(page, '프로필', '#modal-root')
    close()
    click('#modal-root [data-act="char-pick-open"]')
    _assert_audit(page, '캐릭터 선택', '#modal-root')
    close()
    click('#modal-root [data-act="info-open"]')
    _assert_audit(page, '앱 정보', '#modal-root')
    close()
    click('#modal-root [data-act="privacy-open"]')
    _assert_audit(page, '개인정보 안내', '#modal-root')
    close()
    click('#modal-root [data-act="data-reset"]')
    _assert_audit(page, '기록 초기화', '#modal-root')
    close()
    click('#modal-root [data-act="data-import"]')
    _assert_audit(page, '백업 불러오기(처음)', '#modal-root')
    page.evaluate("""() => {
      const out = ND.Storage.exportJSON(ND.App.getState());
      const res = ND.Storage.parseBackup(out.text);
      res.fileName = 'noah-daily-backup-20261221-0844.json';
      ND.App.ui.pendingImport = res;
      ND.App.render();
    }""")
    _assert_audit(page, '백업 미리보기 시트', '#modal-root')
    page.evaluate("""() => {
      ND.App.ui.pendingImport = {ok: false, errors: ['JSON 형식이 아니에요. 깨졌거나 NOAH Daily 백업 파일이 아닐 수 있어요.'], fileName: 'broken.json'};
      ND.App.render();
    }""")
    _assert_audit(page, '백업 오류 시트', '#modal-root')
    page.evaluate("() => { ND.App.ui.pendingImport = null; ND.App.actions['modal-close'](); }")
    page.wait_for_timeout(300)
    click('[data-act="settings-open"]')
    _assert_audit(page, '설정(마지막 백업 표시 후)', '#modal-root')
    close()

    tab('character')
    click('[data-act="shop-open"]')
    _assert_audit(page, '상점(잠금·비활성 포함)', '#modal-root')
    close()
    click('[data-act="room-share-open"]')
    page.wait_for_timeout(700)
    _assert_audit(page, '방 자랑 공유 모달', '#modal-root')
    close()

    # 컬러 테마 10종 (다크) — 홈 화면
    accents = page.evaluate("() => Object.keys(ND.PALETTES)")
    page.evaluate("() => { const s = ND.App.getState(); s.inventory.owned = ND.SHOP.map(x => x.id); s.settings.mode = 'dark'; ND.App.setState(s); const n = document.querySelector('.nav-item[data-tab=\"home\"]'); if (n) n.click(); }")
    page.wait_for_timeout(300)
    accent_fail = []
    for ac in accents:
        page.evaluate("(ac) => { const s = ND.App.getState(); s.settings.accent = ac; ND.App.setState(s); }", ac)
        page.wait_for_timeout(280)
        r = _audit(page, '#screen')
        if r['textItems'] or r['borderItems']:
            accent_fail.append('%s:%s' % (ac, _fmt_fails(r, 2)))
    if not accent_fail:
        ok('다크 컬러 테마 %d종(peach·mint·lavender·sky·rose·christmas·winter·blossom·sea·starnight) 홈 화면 — 대비 미달 0' % len(accents))
    else:
        bad('다크 컬러 테마 대비 미달: %s' % accent_fail[:3])

    # 라이트 모드 색감 유지
    page.evaluate("() => { const s = ND.App.getState(); s.settings.accent = 'peach'; s.settings.mode = 'light'; ND.App.setState(s); }")
    page.wait_for_timeout(350)
    light = page.evaluate("""() => {
      const cs = getComputedStyle(document.documentElement);
      const tok = n => cs.getPropertyValue(n).trim().toLowerCase();
      const out = {mode: document.documentElement.getAttribute('data-mode'), textMute: tok('--text-mute'), line: tok('--line'), lineStrong: tok('--line-strong'), textSoft: tok('--text-soft'), danger: tok('--danger')};
      return out;
    }""")
    if (light['mode'] == 'light' and light['textMute'] == '#9e8d82' and light['line'] == '#f1e4d9'
            and light['lineStrong'] == '#e3d2c4' and light['textSoft'] == '#6e5f55' and light['danger'] == '#d97676'):
        ok('라이트 모드 토큰 색감 그대로 (text-mute #9E8D82 · line #F1E4D9 · line-strong #E3D2C4 · text-soft #6E5F55 · danger #D97676)')
    else:
        bad('라이트 토큰 달라짐: %s' % light)
    # 라이트에서만 쓰는 opacity·색도 그대로
    page.evaluate("() => document.querySelector('.nav-item[data-tab=\"calendar\"]').click()")
    page.wait_for_timeout(340)
    op_out = page.evaluate("() => { const el = document.querySelector('.cal-cell.is-out'); return el ? getComputedStyle(el).opacity : null; }")
    page.evaluate("() => document.querySelector('.nav-item[data-tab=\"stats\"]').click()")
    page.wait_for_timeout(340)
    op_ach = page.evaluate("() => { const el = document.querySelector('.ach.is-locked'); return el ? getComputedStyle(el).opacity : null; }")
    page.evaluate("() => ND.App.actions['settings-open']()")
    page.wait_for_timeout(320)
    page.evaluate("() => ND.App.actions['data-reset']()")
    page.wait_for_timeout(320)
    danger_col = page.evaluate("() => { const el = document.querySelector('#modal-root .btn--danger'); return el ? getComputedStyle(el).color : null; }")
    page.evaluate("() => ND.App.actions['modal-close']()")
    page.evaluate("() => ND.App.actions['modal-close']()")
    page.wait_for_timeout(300)
    if op_out == '0.32' and op_ach == '0.45' and danger_col == 'rgb(255, 255, 255)':
        ok('라이트 모드 기존 표현 유지 (달력 밖 날짜 opacity 0.32 · 잠금 업적 opacity 0.45 · 위험 버튼 흰 글자)')
    else:
        bad('라이트 모드 표현 달라짐: out %s / ach %s / danger %s' % (op_out, op_ach, danger_col))

    # 다시 다크로 돌려 두고 라이트 미달 아님은 범위 밖(기존 그대로) 확인
    page.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'dark'; ND.App.setState(s); }")
    page.wait_for_timeout(300)
    if not errs:
        ok('다크 대비 점검 중 콘솔·페이지 오류 0')
    else:
        bad('다크 대비 점검 오류: %s' % errs[:3])
    page.close()


# ── 4. 화면 검증: 백업 메타·미리보기·복원 ────────────────────────────────────
FILE_INPUT_JS = "document.getElementById('import-file')"


def backup_checks(ctx):
    print('· 4. 화면 — 마지막 백업 표시 · 미리보기 · 덮어쓰기/취소 · 차단')
    page = ctx.new_page()
    errs = []
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(BACKUP_SEED, {})
    page.wait_for_timeout(600)
    seedB = page.evaluate("() => window.__backupB")
    seedA = page.evaluate("() => window.__stateA")
    metaB = page.evaluate("() => window.__metaAfterB")
    b_counter = {}

    def open_settings():
        page.evaluate("() => ND.App.actions['settings-open']()")
        page.wait_for_timeout(380)

    def modal_title():
        return page.evaluate("() => (document.getElementById('modal-title') || {}).textContent || null")

    open_settings()
    first_text = page.evaluate("() => (document.getElementById('backup-last') || {}).textContent")
    if first_text == '아직 백업한 적 없어요':
        ok('설정 데이터 칸: 백업 전 「아직 백업한 적 없어요」')
    else:
        bad('백업 전 문구 이상: %r' % first_text)

    # 내보내기 — 파일 내용·메타 기록·설정 즉시 갱신
    state_before = page.evaluate("() => ({text: localStorage.getItem('noah-daily.state.v1'), keys: Object.keys(ND.App.getState()).sort()})")
    with page.expect_download(timeout=8000) as dl_info:
        page.click('[data-act="data-export"]')
    d = dl_info.value
    exported = json.load(open(d.path(), encoding='utf-8'))
    page.wait_for_timeout(350)
    exp_at = exported.get('exportedAt')
    if (exported.get('app') == 'NOAH Daily' and exported.get('schemaVersion') == 2
            and exported.get('appVersion') == '1.29.0' and exp_at and exported['data']['tasks'][0]['title'] == '현재 할 일 1'
            and 'backupMeta' not in exported['data'] and 'lastBackupAt' not in json.dumps(exported['data'])):
        ok('백업 내보내기 파일: NOAH Daily · schemaVersion 2 · 앱 1.29.0 · exportedAt %s · state에 메타 없음' % exp_at)
    else:
        bad('백업 파일 내용 이상: %s' % {k: exported.get(k) for k in ('app', 'schemaVersion', 'appVersion', 'exportedAt')})
    meta_after = page.evaluate("() => JSON.parse(localStorage.getItem('noah-daily.backup-meta.v1') || 'null')")
    state_after = page.evaluate("() => ({text: localStorage.getItem('noah-daily.state.v1'), keys: Object.keys(ND.App.getState()).sort()})")
    if meta_after and meta_after.get('lastBackupAt') == exp_at and state_after['text'] == state_before['text'] and state_after['keys'] == state_before['keys']:
        ok('내보내기 직후: 별도 메타 키 {"lastBackupAt": exportedAt} 기록 · state 저장 문자열·키 완전 동일 (백업 기록이 state를 건드리지 않음)')
    else:
        bad('메타/state 변형: meta=%s / stateSame=%s keysSame=%s' % (meta_after, state_after['text'] == state_before['text'], state_after['keys'] == state_before['keys']))
    exp_text = '마지막 백업 · ' + kst_text(exp_at)
    after_text = page.evaluate("() => (document.getElementById('backup-last') || {}).textContent")
    still_settings = page.evaluate("() => ND.App.ui.modal && ND.App.ui.modal.type")
    if after_text == exp_text and still_settings == 'settings':
        ok('내보내기 직후 설정 화면에 「%s」 바로 표시 (설정 시트 유지)' % exp_text)
    else:
        bad('내보내기 후 표시 이상: %r (기대 %r) modal=%s' % (after_text, exp_text, still_settings))

    # 새로고침 후에도 유지
    page.reload(wait_until='networkidle')
    page.wait_for_timeout(800)
    open_settings()
    reload_text = page.evaluate("() => (document.getElementById('backup-last') || {}).textContent")
    reload_meta = page.evaluate("() => JSON.parse(localStorage.getItem('noah-daily.backup-meta.v1') || 'null')")
    if reload_text == exp_text and reload_meta and reload_meta.get('lastBackupAt') == exp_at:
        ok('새로고침 후에도 설정에 「마지막 백업 · YYYY.MM.DD HH:MM」 유지 (메타 키 별도 보관)')
    else:
        bad('새로고침 후 표시 이상: %r' % reload_text)
    page.evaluate("() => ND.App.actions['modal-close']()")
    page.wait_for_timeout(300)

    # B 백업 파일 준비 (exportJSON 호출로 메타가 B 시각으로 바뀐 상태 — 해당 사실도 확인)
    if metaB and json.loads(metaB).get('lastBackupAt') == seedB['exportedAt']:
        ok('두 번째 내보내기(B): 메타 키가 최신 exportedAt으로 갱신')
    else:
        bad('B 메타 갱신 이상: %s vs %s' % (metaB, seedB['exportedAt']))
    kstB = kst_text(seedB['exportedAt'])

    # 불러오기 — 처음 화면
    open_settings()
    page.click('[data-act="data-import"]')
    page.wait_for_timeout(420)
    initial = page.evaluate("""() => ({
      title: (document.getElementById('modal-title') || {}).textContent,
      text: document.querySelector('#modal-root .modal__body').textContent.replace(/\\s+/g, ' ').trim(),
      foot: Array.from(document.querySelectorAll('.modal__foot .btn')).map(b => b.textContent.trim()),
      apply: !!document.getElementById('import-apply-btn')
    })""")
    if (initial['title'] == '백업 불러오기' and 'NOAH Daily에서 내보낸 JSON 파일을 선택해 주세요.' in initial['text']
            and '바로 덮어쓰지 않고' in initial['text'] and initial['foot'] == ['닫기'] and not initial['apply']):
        ok('백업 불러오기 처음 화면: 파일 선택 안내 · 「파일 선택」 · 「닫기」 (덮어쓰기 버튼 없음)')
    else:
        bad('불러오기 처음 화면 이상: %s' % initial)

    state_text_before_bad = page.evaluate("() => localStorage.getItem('noah-daily.state.v1')")
    bad_cases = [
        ('broken.json', b'{not json', 'JSON 형식이 아니에요'),
        ('empty.json', b'', '파일이 비어 있어요'),
        ('other.json', json.dumps({'app': '다른앱', 'data': {'tasks': []}}).encode(), '다른 앱의 백업 파일이에요'),
        ('hello.json', json.dumps({'hello': 1}).encode(), 'NOAH Daily 백업 파일로 보이지 않아요'),
        ('array.json', b'[]', '올바른 JSON 객체가 아니에요'),
    ]
    blocked_all = True
    details = []
    for fname, buf, expect in bad_cases:
        page.set_input_files('#import-file', {'name': fname, 'mimeType': 'application/json', 'buffer': buf})
        page.wait_for_timeout(520)
        s = page.evaluate("""() => ({
          title: (document.getElementById('modal-title') || {}).textContent,
          hasError: !!document.getElementById('import-error'),
          text: (document.querySelector('#modal-root .modal__body') || {}).textContent.replace(/\\s+/g, ' ').trim(),
          apply: !!document.getElementById('import-apply-btn'),
          foot: Array.from(document.querySelectorAll('.modal__foot .btn')).map(b => b.textContent.trim()),
          file: (document.querySelector('.import-preview__file') || {}).textContent || '',
          state: localStorage.getItem('noah-daily.state.v1')
        })""")
        good = (s['hasError'] and '이 파일은 복원할 수 없어요.' in s['text'] and expect in s['text']
                and '기존 데이터는 그대로 두었어요.' in s['text'] and fname in s['file']
                and not s['apply'] and s['foot'] == ['닫기'] and s['state'] == state_text_before_bad
                and '다른 파일 선택' in s['text'])
        if not good:
            blocked_all = False
            details.append((fname, s))
    if blocked_all:
        ok('깨진/잘못된 파일 5종(깨진 JSON·빈 파일·다른 앱·백업 아님·배열) — 안내 문구로 차단 · 덮어쓰기 버튼 없음 · 기존 데이터 그대로 · 「다른 파일 선택」')
    else:
        bad('잘못된 파일 차단 이상: %s' % details[:2])

    # 정상 백업 B → 미리보기
    preview_expect = [
        ('저장 시각', kstB),
        ('할 일', '%d개' % len(seedB['tasks'])),
        ('습관', '%d개' % len(seedB['habitTitles'])),
        ('일기', '%d편 · 기분 %d일' % (seedB['diaries'], seedB['moods'])),
        ('목표', '%d개' % len(seedB['goalTitles'])),
        ('레벨 / 별', 'Lv.%d · %s개' % (seedB['level'], format(seedB['points'], ','))),
        ('집중 기록', '%d개' % seedB['focusLog']),
        ('아이템', '%d개' % seedB['owned']),
    ]

    def upload_b():
        page.set_input_files('#import-file', {'name': 'noah-daily-backup-20261221-0834.json', 'mimeType': 'application/json', 'buffer': seedB['text'].encode('utf-8')})
        page.wait_for_timeout(620)

    upload_b()
    pv = page.evaluate("""() => ({
      title: (document.getElementById('modal-title') || {}).textContent,
      sub: (document.querySelector('.modal__sub') || {}).textContent,
      file: (document.querySelector('.import-preview__file') || {}).textContent.replace(/\\s+/g, ' ').trim(),
      rows: Array.from(document.querySelectorAll('#import-preview .row')).map(r => r.textContent.replace(/\\s+/g, ' ').trim()),
      savedAt: (document.getElementById('import-saved-at') || {}).textContent,
      foot: Array.from(document.querySelectorAll('.modal__foot .btn')).map(b => b.textContent.trim()),
      applyId: !!document.getElementById('import-apply-btn'),
      state: localStorage.getItem('noah-daily.state.v1'),
      tasks: ND.App.getState().tasks.map(x => x.title),
      meta: JSON.parse(localStorage.getItem('noah-daily.backup-meta.v1') || 'null')
    })""")
    rows_ok = all(any(r.startswith(lbl) and val in r for r in pv['rows']) for lbl, val in preview_expect)
    if (pv['title'] == '백업 미리보기' and pv['sub'] == '덮어쓰기 전에 내용을 확인해 주세요'
            and 'noah-daily-backup-20261221-0834.json' in pv['file'] and pv['savedAt'] == kstB
            and 'v1.29.0' in pv['rows'][0] and rows_ok and pv['foot'] == ['취소', '덮어쓰기'] and pv['applyId']):
        ok('백업 미리보기 시트: 「백업 미리보기」 · 파일명 · 저장 시각 %s v1.29.0 · 할 일 %d · 습관 %d · 일기 %d편/기분 %d일 · 목표 %d · Lv.%d·%s별 · 집중 %d · 아이템 %d · 하단 「취소」/「덮어쓰기」'
           % (kstB, len(seedB['tasks']), len(seedB['habitTitles']), seedB['diaries'], seedB['moods'], len(seedB['goalTitles']), seedB['level'], format(seedB['points'], ','), seedB['focusLog'], seedB['owned']))
    else:
        bad('미리보기 시트 이상: %s / rows_ok %s' % ({k: pv[k] for k in ('title', 'sub', 'file', 'savedAt', 'rows', 'foot')}, rows_ok))
    if pv['state'] == state_text_before_bad and pv['tasks'] == seedA['tasks'] and pv['meta'] and pv['meta'].get('lastBackupAt') == exp_at:
        ok('미리보기 단계에서는 덮어쓰지 않음 (state 저장그대로 · 현재 할 일 %s · 백업 메타는 내보내기 시각 유지)' % seedA['tasks'])
    else:
        bad('미리보기에서 상태 변경됨: %s / %s' % (pv['tasks'], pv['state'] == state_text_before_bad))

    # 옛 백업: exportedAt 없음 → updatedAt 폴백 표시
    payload_b = json.loads(seedB['text'])
    old_text = json.loads(seedB['text'])
    del old_text['exportedAt']
    old_text['data']['updatedAt'] = '2026-12-01T00:00:00.000Z'
    page.set_input_files('#import-file', {'name': 'old-backup.json', 'mimeType': 'application/json', 'buffer': json.dumps(old_text).encode('utf-8')})
    page.wait_for_timeout(560)
    old_saved = page.evaluate("() => (document.getElementById('import-saved-at') || {}).textContent")
    page.set_input_files('#import-file', {'name': 'old-backup2.json', 'mimeType': 'application/json', 'buffer': json.dumps(payload_b).encode('utf-8')})
    page.wait_for_timeout(500)
    page.evaluate("""(btxt) => {
      /* exportedAt·updatedAt 모두 없는 파일을 미리보기로 (exportJSON 을 다시 부르지 않아 백업 메타는 그대로) */
      const obj = JSON.parse(btxt); delete obj.exportedAt; delete obj.data.updatedAt;
      const res = ND.Storage.parseBackup(JSON.stringify(obj)); res.fileName = 'no-time.json';
      ND.App.ui.pendingImport = res; ND.App.render();
    }""", seedB['text'])
    page.wait_for_timeout(420)
    no_saved = page.evaluate("() => (document.getElementById('import-saved-at') || {}).textContent")
    if old_saved == '2026.12.01 09:00' and no_saved == '알 수 없음':
        ok('옛 백업 미리보기: exportedAt 없으면 data.updatedAt(2026.12.01 09:00 KST) · 둘 다 없으면 「알 수 없음」')
    else:
        bad('옛 백업 저장 시각 표시 이상: %r / %r' % (old_saved, no_saved))

    # 「취소」 → 덮어쓰지 않음
    page.click('.modal__foot [data-act="modal-close"]')
    page.wait_for_timeout(420)
    after_cancel = page.evaluate("() => ({modal: ND.App.ui.modal, text: localStorage.getItem('noah-daily.state.v1'), tasks: ND.App.getState().tasks.map(x => x.title)})")
    if after_cancel['modal'] is None and after_cancel['text'] == state_text_before_bad and after_cancel['tasks'] == seedA['tasks']:
        ok('미리보기에서 「취소」: 시트 닫힘 · 데이터 변경 없음 (현재 할 일 %s 그대로)' % seedA['tasks'])
    else:
        bad('취소 후 상태 이상: modal=%s tasks=%s' % (after_cancel['modal'], after_cancel['tasks']))

    # 다시 열어 「덮어쓰기」
    open_settings()
    page.click('[data-act="data-import"]')
    page.wait_for_timeout(360)
    upload_b()
    page.click('#import-apply-btn')
    page.wait_for_timeout(850)
    restored = page.evaluate("""() => {
      const st = ND.App.getState();
      const snap = ND.Storage.restoreSnapshot();
      return {
        modal: ND.App.ui.modal,
        tasks: st.tasks.map(x => x.title), profile: st.profile, xp: st.progress.xp, points: st.progress.points,
        level: ND.levelInfo(st.progress.xp).level,
        habitTitles: st.habits.map(x => x.title), goalTitles: st.goals.map(x => x.title),
        diaries: Object.keys(st.logs).filter(k => st.logs[k] && st.logs[k].note).map(k => st.logs[k].note),
        moods: Object.keys(st.logs).filter(k => st.logs[k] && st.logs[k].mood).length,
        focusLog: st.focusLog.length, owned: st.inventory.owned.length,
        stored: (localStorage.getItem('noah-daily.state.v1') || '').includes('백업 할 일 1'),
        snapshotTasks: snap ? snap.tasks.map(x => x.title) : null,
        meta: JSON.parse(localStorage.getItem('noah-daily.backup-meta.v1') || 'null'),
        toasts: Array.from(document.querySelectorAll('.toast__text')).map(x => x.textContent),
        schemaVersion: st.schemaVersion
      };
    }""")
    if (restored['modal'] is None and restored['tasks'] == seedB['tasks'] and restored['profile']['characterName'] == '보리'
            and restored['profile']['characterId'] == 'dog' and restored['xp'] == seedB['xp'] and restored['points'] == seedB['points']
            and restored['level'] == seedB['level'] and restored['habitTitles'] == seedB['habitTitles']
            and restored['goalTitles'] == seedB['goalTitles'] and restored['diaries'] == [seedB['note']]
            and restored['moods'] == seedB['moods'] and restored['focusLog'] == seedB['focusLog']
            and restored['owned'] == seedB['owned'] and restored['stored']):
        ok('「덮어쓰기」 복원: 프로필 보리(dog) · 할 일 %d · 습관 %s · 목표 %s · 일기 %s · 기분 %d일 · Lv.%d·%s별 · 집중 %d · 아이템 %d (파일 값 그대로)'
           % (len(seedB['tasks']), seedB['habitTitles'], seedB['goalTitles'], seedB['note'], seedB['moods'], seedB['level'], seedB['points'], seedB['focusLog'], seedB['owned']))
    else:
        bad('복원 결과 이상: %s' % restored)
    if restored['snapshotTasks'] == seedA['tasks'] and restored['meta'] and restored['meta'].get('lastBackupAt') == exp_at:
        ok('복원 직전 데이터는 되돌림 스냅샷에 보관(%s) · 복원은 백업 메타를 바꾸지 않음' % seedA['tasks'])
    else:
        bad('스냅샷/메타 이상: snap=%s meta=%s' % (restored['snapshotTasks'], restored['meta']))
    if '백업을 복원했어요' in restored['toasts']:
        ok('복원 완료 토스트 「백업을 복원했어요」')
    else:
        bad('복원 토스트 없음: %s' % restored['toasts'])

    # 화면 반영 (홈)
    page.evaluate("() => document.querySelector('.nav-item[data-tab=\"home\"]').click()")
    page.wait_for_timeout(400)
    home = page.evaluate("() => ({tasks: Array.from(document.querySelectorAll('#screen .task-title')).map(x => x.textContent), hero: (document.querySelector('.hero__name') || {}).textContent})")
    if any('백업 할 일 1' in t for t in home['tasks']) and home['hero'] and '보리' in home['hero']:
        ok('복원 후 홈 화면에 반영 (할 일 %s · 캐릭터 보리)' % home['tasks'])
    else:
        bad('복원 후 홈 반영 이상: %s' % home)

    # 빈 백업 미리보기 (0건) — 문구·레이아웃 안전
    page.evaluate("""() => {
      const empty = ND.createState(); empty.onboarded = true;
      const out = ND.Storage.exportJSON(empty);
      const res = ND.Storage.parseBackup(out.text); res.fileName = 'empty-backup.json';
      ND.App.ui.pendingImport = res; ND.App.ui.modal = {type: 'import', data: {}};
      ND.App.render(); document.body.style.overflow = 'hidden';
    }""")
    page.wait_for_timeout(420)
    empty_pv = page.evaluate("() => ({rows: Array.from(document.querySelectorAll('#import-preview .row')).map(r => r.textContent.replace(/\\s+/g, ' ').trim()), foot: Array.from(document.querySelectorAll('.modal__foot .btn')).map(b => b.textContent.trim())})")
    if ('할 일0개' in empty_pv['rows'] and '일기0편 · 기분 0일' in empty_pv['rows'] and empty_pv['foot'] == ['취소', '덮어쓰기']):
        ok('빈 백업(0건) 미리보기: 할 일 0개 · 일기 0편 · 기분 0일 등 0 표시 · 하단 버튼 유지')
    else:
        bad('빈 백업 미리보기 이상: %s' % empty_pv)
    page.evaluate("() => { ND.App.ui.pendingImport = null; ND.App.actions['modal-close'](); }")
    page.wait_for_timeout(300)

    if not errs:
        ok('백업 흐름 중 콘솔·페이지 오류 0')
    else:
        bad('백업 흐름 오류: %s' % errs[:3])
    page.close()


# ── 5. 레이아웃 (390 · 320) ──────────────────────────────────────────────────
def layout_checks(browser):
    print('· 5. 레이아웃 — 백업 미리보기·오류·설정 (390×844 · 320×568)')
    for w, h in [(390, 844), (320, 568)]:
        ctx = browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, locale='ko-KR',
                                  timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        errs, failed = [], []
        page.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'HTTP response code' not in m.text else None)
        page.on('pageerror', lambda e: errs.append(str(e)) if 'HTTP response code' not in str(e) else None)
        page.on('requestfailed', lambda r: failed.append(r.url))
        page.goto(BASE + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(700)
        page.evaluate(SEED_DARK, {})
        page.wait_for_timeout(600)

        # 설정(마지막 백업 문구 포함)
        page.evaluate("""() => {
          const st = ND.App.getState(); st.settings.mode = 'light'; ND.App.setState(st);
          ND.Storage.exportJSON(st);
          ND.App.actions['settings-open']();
        }""")
        page.wait_for_timeout(420)
        page.evaluate("() => { const b = document.querySelector('#modal-root .modal__body'); if (b) b.scrollTop = 9999; }")
        page.wait_for_timeout(220)
        s_geo = page.evaluate("""() => {
          const el = document.getElementById('backup-last');
          const row = el ? el.closest('.setting-row') : null;
          const r = el ? el.getBoundingClientRect() : null, rr = row ? row.getBoundingClientRect() : null;
          return {text: el ? el.textContent : null, h: Math.round(r.height), right: Math.round(r.right), rowRight: Math.round(rr.right),
            fs: el ? parseFloat(getComputedStyle(el).fontSize) : null};
        }""")
        clip = page.evaluate(CLIP_CHECK)
        if (s_geo['text'] and s_geo['text'].startswith('마지막 백업 · ') and s_geo['right'] <= s_geo['rowRight'] + 1 and clip['sw'] <= clip['cw'] and not clip['over']):
            ok('%d 설정: 「%s」 한 줄 안에 표시 · 넘침 0' % (w, s_geo['text']))
        else:
            bad('%d 설정 표시/넘침 이상: %s %s' % (w, s_geo, clip))

        # 미리보기
        page.evaluate("""() => {
          const out = ND.Storage.exportJSON(ND.App.getState());
          const res = ND.Storage.parseBackup(out.text); res.fileName = 'noah-daily-backup-20261221-0834.json';
          ND.App.ui.pendingImport = res; ND.App.ui.modal = {type: 'import', data: {}};
          ND.App.render(); document.body.style.overflow = 'hidden';
        }""")
        page.wait_for_timeout(460)
        clip = page.evaluate(CLIP_CHECK)
        line = page.evaluate(LINE_ANALYZE, '#modal-root')
        foot = page.evaluate("""() => Array.from(document.querySelectorAll('.modal__foot .btn')).map(b => {
          const r = b.getBoundingClientRect(); return {t: b.textContent.trim(), h: Math.round(r.height), top: Math.round(r.top), right: Math.round(r.right)}; })""")
        card = page.evaluate("() => { const r = document.getElementById('import-preview').getBoundingClientRect(); return {l: Math.round(r.left), r: Math.round(r.right), w: Math.round(r.width)}; }")
        if (clip['sw'] <= clip['cw'] and not clip['over'] and not line['orphans'] and not line['mids']
                and len(foot) == 2 and foot[0]['h'] >= 44 and foot[1]['h'] >= 44 and foot[0]['top'] == foot[1]['top']
                and foot[1]['right'] <= w and card['r'] <= w):
            ok('%d 백업 미리보기: 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 하단 「취소」「덮어쓰기」 44px 한 줄' % w)
        else:
            bad('%d 미리보기 레이아웃 이상: clip=%s line=%s foot=%s card=%s' % (w, clip, line, foot, card))

        # 오류 시트
        page.evaluate("""() => {
          ND.App.ui.pendingImport = {ok: false, fileName: 'broken-backup-file-from-somewhere.json',
            errors: ['JSON 형식이 아니에요. 깨졌거나 NOAH Daily 백업 파일이 아닐 수 있어요.']};
          ND.App.render();
        }""")
        page.wait_for_timeout(420)
        clip = page.evaluate(CLIP_CHECK)
        line = page.evaluate(LINE_ANALYZE, '#modal-root')
        if clip['sw'] <= clip['cw'] and not clip['over'] and not line['orphans'] and not line['mids']:
            ok('%d 백업 오류 시트: 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0' % w)
        else:
            bad('%d 오류 시트 레이아웃 이상: clip=%s line=%s' % (w, clip, line))
        page.evaluate("() => { ND.App.ui.pendingImport = null; ND.App.actions['modal-close'](); }")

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
                              timezone_id='Asia/Seoul', is_mobile=True, has_touch=True, accept_downloads=True)
    page = ctx.new_page()
    errs, failed = [], []
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'HTTP response code' not in m.text else None)
    page.on('pageerror', lambda e: errs.append(str(e)) if 'HTTP response code' not in str(e) else None)
    page.on('requestfailed', lambda r: failed.append(r.url))
    page.goto(dbase + 'noah-daily.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(SEED_DARK, {})
    page.wait_for_timeout(600)
    ver = page.evaluate('() => ND.APP.version')
    n_tasks = page.evaluate('() => ND.App.getState().tasks.length')
    r_home = _audit(page, '#screen')
    page.evaluate("""() => {
      const st = ND.App.getState(); st.settings.mode = 'light'; ND.App.setState(st);
      ND.App.actions['settings-open']();
    }""")
    page.wait_for_timeout(420)
    pre = page.evaluate("() => (document.getElementById('backup-last') || {}).textContent")
    with page.expect_download(timeout=8000) as dl_info:
        page.click('[data-act="data-export"]')
    payload = json.load(open(dl_info.value.path(), encoding='utf-8'))
    page.wait_for_timeout(340)
    post = page.evaluate("() => (document.getElementById('backup-last') || {}).textContent")
    meta = page.evaluate("() => JSON.parse(localStorage.getItem('noah-daily.backup-meta.v1') || 'null')")
    exp_ok = bool(payload.get('exportedAt') and meta and meta.get('lastBackupAt') == payload['exportedAt'])
    page.click('[data-act="data-import"]')
    page.wait_for_timeout(360)
    # 현재 상태 백업 파일을 미리보기 → 덮어쓰기
    btxt = page.evaluate("() => { const out = ND.Storage.exportJSON(ND.App.getState()); return out.text; }")
    page.set_input_files('#import-file', {'name': 'dist-backup.json', 'mimeType': 'application/json', 'buffer': btxt.encode('utf-8')})
    page.wait_for_timeout(560)
    pv = page.evaluate("() => ({title: (document.getElementById('modal-title') || {}).textContent, saved: (document.getElementById('import-saved-at') || {}).textContent, foot: Array.from(document.querySelectorAll('.modal__foot .btn')).map(b => b.textContent.trim())})")
    page.click('#import-apply-btn')
    page.wait_for_timeout(800)
    applied = page.evaluate("() => ({modal: ND.App.ui.modal, tasks: ND.App.getState().tasks.length, toasts: Array.from(document.querySelectorAll('.toast__text')).map(x => x.textContent)})")
    if (ver == '1.29.0' and not r_home['textItems'] and not r_home['borderItems'] and pre == '아직 백업한 적 없어요'
            and post.startswith('마지막 백업 · ') and exp_ok and pv['title'] == '백업 미리보기' and pv['saved']
            and pv['foot'] == ['취소', '덮어쓰기'] and applied['modal'] is None and applied['tasks'] == n_tasks
            and '백업을 복원했어요' in applied['toasts'] and not errs and not failed):
        ok('dist 단일 파일: 버전 1.29.0 · 다크 홈 대비 미달 0 · 내보내기 메타/설정 「%s」 · 미리보기 → 덮어쓰기 · 오류 0 (assets 없이)' % post)
    else:
        bad('dist 단일 파일 이상: ver %s / audit %s / pre %r / post %r / exp %s / pv %s / applied %s / err %s %s'
            % (ver, _fmt_fails(r_home, 2), pre, post, exp_ok, pv, applied, errs[:2], failed[:2]))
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

        ctx_dark = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                                 timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        dark_contrast_checks(ctx_dark)
        ctx_dark.close()

        ctx_bk = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                               timezone_id='Asia/Seoul', is_mobile=True, has_touch=True, accept_downloads=True)
        backup_checks(ctx_bk)
        ctx_bk.close()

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
    print('1.29.0 다크 대비·백업 미리보기 검증 통과 (%d개)' % len(checks))
