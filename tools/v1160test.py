#!/usr/bin/env python3
"""NOAH Daily 1.16.0 신규 검증: 하위 체크리스트 2차 (단계 순서 바꾸기·시트에서 추가/빼기·루틴 팩에 단계 담기).

확인 항목
  · 정적: 버전 1.36.0 · sw 캐시 noah-daily-v1.36.0-1 · data · logic(moveTaskStep·freshSteps·writeTaskSteps·
    addStepToTask·removeStepFromTask·팩 steps) · storage(팩 항목 steps 정리) · app(task-step-up/down·step-add·
    step-remove·sheetStepDraft·renderModalKeepScroll·reorderTaskStep·pack-item__steps) · css(1.16.0 블록) ·
    docs/v1.16.0.md·docs/v1.16.0-references.md·README · dist 1.18.0/data URI 93/용량
  · 로직: moveTaskStep(위/아래·순수·완료 따라감·edge/missing/dir) · freshSteps(글자만·새 id·체크 해제·60자) ·
    addStepToTask/removeStepFromTask(일반·회차·빈 글자·최대 10개·없는 id·XP/별/원장/업적 변화 0) ·
    저장·반복(scope one/series)·미루기·회차 날짜 변경에 순서 유지 · Storage.validate 순서 유지 · JSON 왕복 ·
    루틴 팩 steps 저장(새 id·체크 해제)·추가 시 단계 들어감·추천 팩 불변·단계 없는 기존 팩 경고 0·잘못된 steps 정리 ·
    구세이브 마이그레이션(경고 0)
  · 화면(390×844 · 320×568): 완료한 할 일 진행 칩 표시(기존) · 수정 모달 ↑/↓ 버튼(44px·처음/마지막 비활성·
    aria-label·입력 아래 줄·겹침 0) · 순서 바꾸기(입력 글자 유지·완료 표시 따라감·같은 버튼 포커스·저장·localStorage) ·
    1단계면 순서 버튼 없음 · 시트 행별 휴지통(44px·aria)·입력줄+추가(Enter·빈 글자·10개 한도 토스트·60자·즉시 저장·
    칩 반영·수정 모달 반영) · 반복 회차(회차만 추가/빼기·회차만 순서·전체 반복 순서) · 팩(오늘 할 일에서 담기·
    단계 유무 표시·단계 합계·단계까지 추가·기존 팩 호환) · 구세이브 화면 마이그레이션 · 경계값 10단계/긴 글자
    390·320 넘침 0·고아 줄 0·단어 중간 줄바꿈 0·44px 터치·겹침 0 · 콘솔/페이지/요청 오류 0
  · dist 단일 파일(assets 없이): 1.18.0 실행 · 순서 바꾸기 → 시트 추가/빼기 → 팩에 단계 담아 추가 (오류 0)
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
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v1160test')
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


# ── 시드: 오늘 할 일 4개(단계 3개·반복 2단계·완료한 할 일 2단계·단계 없음 1개) ──
TASK_SEED = r"""(opts) => {
  opts = opts || {};
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  const t = ND.Logic.todayKey();
  ND.Logic.saveTask(st, {title: '물 1L 마시기', date: t, time: '08:00', priority: 'important', category: 'health'});
  ND.Logic.saveTask(st, {title: '책상 정리하기', date: t, time: '14:00', priority: 'normal', category: 'home', steps: [
    {id: 'sa', text: '책 쌓기', done: false}, {id: 'sb', text: '먼지 닦기', done: true}, {id: 'sc', text: '펜 꽂기', done: false}
  ]});
  ND.Logic.saveTask(st, {title: '주말 대청소 준비하기', date: t, priority: 'hard', category: 'home', repeat: {freq: 'daily', interval: 1}, steps: [
    {id: 's1', text: '창문 닦을 걸레와 세제 준비하기', done: true}, {id: 's2', text: '방마다 버릴 물건 모으기', done: true}
  ]});
  ND.Logic.saveTask(st, {title: '끝난 일 살펴보기', date: t, priority: 'normal', category: 'home', steps: [
    {id: 'd1', text: '끝난 단계 하나', done: true}, {id: 'd2', text: '끝난 단계 둘', done: false}
  ]});
  const doneT = st.tasks.find(x => x.title === '끝난 일 살펴보기'); doneT.done = true; doneT.doneAt = new Date().toISOString();
  ND.Storage.save(st); ND.App.setState(st); window.__st = st;
  const h = document.querySelector('.nav-item[data-tab="home"]'); if (h) h.click();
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
    storage = open(os.path.join(ROOT, 'js', 'storage.js'), encoding='utf-8').read()
    app = open(os.path.join(ROOT, 'js', 'app.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'css', 'style.css'), encoding='utf-8').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    dist_path = os.path.join(ROOT, 'dist', 'noah-daily.html')
    dist = open(dist_path, encoding='utf-8').read()

    if "version: '1.36.0'" in data:
        ok('앱 버전 1.36.0')
    else:
        bad('data.js 버전이 1.36.0이 아님')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.36.0-1':
        ok('서비스워커 캐시 noah-daily-v1.36.0-1')
    else:
        bad('서비스워커 캐시 이상: %s' % (m.group(1) if m else '없음'))
    if './js/app.js' in sw and './js/logic.js' in sw and './js/storage.js' in sw and './css/style.css' in sw:
        ok('sw.js SHELL 유지 (app·logic·storage·style 포함)')
    else:
        bad('sw.js SHELL 누락')

    need_logic = ['moveTaskStep: function', 'freshSteps: function', 'writeTaskSteps: function',
                  'addStepToTask: function', 'removeStepFromTask: function',
                  "steps: Logic.freshSteps(it.steps)", "steps: Logic.freshSteps(it.steps || [])"]
    miss = [n for n in need_logic if n not in logic]
    if not miss and logic.count("steps: Logic.freshSteps(it.steps || [])") >= 2:
        ok('logic.js: moveTaskStep·freshSteps·writeTaskSteps·addStepToTask·removeStepFromTask · 팩 항목/추가에 freshSteps(2곳)')
    else:
        bad('logic.js 누락: %s' % (', '.join(miss) or 'freshSteps(팩 추가) 2곳 미만'))
    if "if (to < 0) return { ok: false, code: 'edge', error: '이미 첫 번째 단계예요.' };" in logic \
            and "if (to >= list.length) return { ok: false, code: 'edge', error: '이미 마지막 단계예요.' };" in logic:
        ok('moveTaskStep: 처음/마지막 안내 문구')
    else:
        bad('moveTaskStep edge 문구 누락')

    need_storage = ['sanitizeSteps(it.steps)', 'done: false }', 'steps: itSteps']
    miss = [n for n in need_storage if n not in storage]
    if not miss:
        ok('storage.js: 루틴 팩 항목 steps 정리(sanitizeSteps · 체크 해제)')
    else:
        bad('storage.js 누락: %s' % ', '.join(miss))

    need_app = ['renderModalKeepScroll', 'function reorderTaskStep', "'task-step-up': function", "'task-step-down': function",
                "'step-add': function", "'step-remove': function", 'data-act="task-step-up"', 'data-act="task-step-down"',
                'data-act="step-remove"', 'data-act="step-add"', 'data-field="sheetStepDraft"', "ef === 'sheetStepDraft'",
                'task-step-row__order', 'task-step-move', 'pack-item__steps', 'step-line', 'step-remove',
                'steps: L.freshSteps(view.steps)', 'steps: L.copySteps(it.steps)', 'steps: it.steps || []']
    miss = [n for n in need_app if n not in app]
    if not miss:
        ok('app.js: 순서 버튼·시트 추가/빼기·renderModalKeepScroll·reorderTaskStep·팩 steps 저장/표시·Enter 가드')
    else:
        bad('app.js 누락: %s' % ', '.join(miss))

    need_css = ['1.16.0: 하위 체크리스트 2차', '.task-step-row__order', '.task-step-move', '.ic.is-up', '.step-line',
                '.step-remove', '.steps-sheet__add', '.pack-item__steps']
    miss = [n for n in need_css if n not in css]
    if not miss:
        ok('style.css: 1.18.0 블록(순서 버튼 줄·시트 빼기·입력줄·팩 단계 표시·360 이하 보정)')
    else:
        bad('style.css 누락: %s' % ', '.join(miss))
    if 'grid-template-columns: auto minmax(0, 1fr) auto;' in css and 'min-height: var(--tap);' in css:
        ok('style.css: 단계 행 그리드(입력·휴지통 한 줄, 순서 버튼 둘째 줄) · 44px 터치 토큰')
    else:
        bad('style.css 단계 행 그리드/터치 토큰 누락')

    for fn, min_kb, label in (('v1.16.0.md', 5.0, 'docs/v1.16.0.md'), ('v1.16.0-references.md', 1.0, 'docs/v1.16.0-references.md')):
        p = os.path.join(ROOT, 'docs', fn)
        if os.path.exists(p) and os.path.getsize(p) >= min_kb * 1024:
            ok('%s 문서 존재 (%.1fKB)' % (label, os.path.getsize(p) / 1024))
        else:
            bad('%s 없음/너무 짧음' % label)
    if ('1.18.0' in readme and 'docs/v1.16.0.md' in readme and 'v1.16.0-references.md' in readme
            and '순서 바꾸기' in readme and '단계 없음' in readme):
        ok('README.md: 1.18.0·하위 체크리스트 2차·docs 링크(변경 설명·레퍼런스) 반영')
    else:
        bad('README.md 1.18.0 반영 부족')
    if ("version: '1.36.0'" in dist and 'moveTaskStep' in dist and 'addStepToTask' in dist and 'removeStepFromTask' in dist
            and 'task-step-move' in dist and 'step-remove' in dist and 'pack-item__steps' in dist
            and 'sheetStepDraft' in dist and 'freshSteps' in dist):
        ok('dist 단일 파일 1.19.0: 순서 바꾸기·시트 추가/빼기·팩 단계 코드·스타일 포함')
    else:
        bad('dist 에 1.36.0 기능이 없음')
    dkb = os.path.getsize(dist_path) / 1024
    duri = len(re.findall(r'data:image/(?:webp|png|jpeg);base64,', dist))
    if duri == 93 and 2651.5 < dkb < 3000:
        ok('dist: %.1fKB (1.15.0 2,651.5KB 대비 %+.1fKB) · data URI %d개(그림 자산 그대로) · 3,000KB 미만' % (dkb, dkb - 2651.5, duri))
    else:
        bad('dist 용량/데이터URI 이상: %.1fKB · %d개' % (dkb, duri))


# ── 2. 로직 검증 ────────────────────────────────────────────────────────────
LOGIC_JS = r"""() => {
  const out = {};
  const L = ND.Logic;
  function base() { const s = ND.createState(); s.onboarded = true; return s; }
  const T = L.todayKey();
  const D2 = L.addDays(T, 1), D3 = L.addDays(T, 2), D4 = L.addDays(T, 3);

  /* 1) moveTaskStep */
  const st1 = [{id: 'a', text: '하나', done: false}, {id: 'b', text: '둘', done: true}, {id: 'c', text: '셋', done: false}];
  const clone1 = JSON.stringify(st1);
  const up3 = L.moveTaskStep(st1, 'c', 'up');
  const up1 = L.moveTaskStep(st1, 'a', 'up');
  const dn3 = L.moveTaskStep(st1, 'c', 'down');
  const dn1 = L.moveTaskStep(st1, 'a', 'down');
  const upB = L.moveTaskStep(up3.steps, 'c', 'up');
  const dir = L.moveTaskStep(st1, 'a', 'left');
  const miss = L.moveTaskStep(st1, 'zz', 'up');
  out.move = {
    orig: JSON.stringify(st1) === clone1,
    up3: up3.ok ? up3.steps.map(x => x.id + ':' + x.done).join(',') : null, fromTo: [up3.from, up3.to],
    up1: [up1.ok, up1.code, up1.error], dn3: [dn3.ok, dn3.code, dn3.error],
    dn1: dn1.ok ? dn1.steps.map(x => x.id).join(',') : null,
    upB: [upB.ok, upB.code, upB.steps ? upB.steps.map(x => x.id).join(',') : null],
    dir: [dir.ok, dir.code], miss: [miss.ok, miss.code, miss.error]
  };

  /* 2) freshSteps */
  const fr = L.freshSteps([{id: 'x', text: '  물컵  꺼내기 ', done: true}, {id: 'y', text: '   ', done: false}, {id: 'z', text: '가'.repeat(80), done: true}]);
  out.fresh = {n: fr.length, texts: fr.map(x => x.text), idsOk: fr.every(x => /^st_/.test(x.id) && x.id !== 'x' && x.id !== 'z'),
    doneAllFalse: fr.every(x => x.done === false), empty: L.freshSteps(undefined), distinct: fr[0].id !== fr[1].id};

  /* 3) addStepToTask / removeStepFromTask (일반 할 일 · XP/원장/업적 변화 0) */
  const sa = base();
  L.saveTask(sa, {title: '일반 할 일', date: T, priority: 'normal', category: 'etc', steps: [
    {id: 's1', text: '첫', done: true}, {id: 's2', text: '둘', done: false}]});
  const t1 = sa.tasks[0];
  const before = {xp: sa.progress.xp, pt: sa.progress.points, lt: sa.progress.lifetimePoints,
    ledger: Object.keys(sa.ledger).length, ach: Object.keys(sa.achievements).length};
  const view1 = {id: t1.id, isOccurrence: false};
  const add1 = L.addStepToTask(sa, view1, '  셋째   추가 ');
  const addEmpty = L.addStepToTask(sa, view1, '   ');
  for (let i = 0; i < 7; i++) L.addStepToTask(sa, view1, '채우기 ' + i);
  const addMax = L.addStepToTask(sa, view1, '열한째');
  const tenN = t1.steps.length;
  const rm1 = L.removeStepFromTask(sa, view1, add1.step.id);
  const rmMiss = L.removeStepFromTask(sa, view1, 'nope');
  const after = {xp: sa.progress.xp, pt: sa.progress.points, lt: sa.progress.lifetimePoints,
    ledger: Object.keys(sa.ledger).length, ach: Object.keys(sa.achievements).length};
  out.stateOps = {addOk: add1.ok, addText: add1.step && add1.step.text, addId: add1.step && /^st_/.test(add1.step.id),
    addDone: add1.step && add1.step.done, addStats: add1.stats, empty: [addEmpty.ok, addEmpty.code], max: [addMax.ok, addMax.code],
    ten: tenN, rm1: [rm1.ok, rm1.removed, rm1.stats], rmMiss: [rmMiss.ok, rmMiss.code],
    before, after, orderAfter: t1.steps.map(x => x.text).slice(0, 3), noView: L.addStepToTask(sa, null, 'x').ok,
    noTask: L.addStepToTask(sa, {id: 't_nope', isOccurrence: false}, 'x').ok};

  /* 4) 반복 회차: 회차만 추가·빼기 (원본·다른 날 그대로) */
  const so = base();
  L.saveTask(so, {title: '반복 일', date: T, priority: 'normal', category: 'etc', repeat: {freq: 'daily', interval: 1}, steps: [
    {id: 'r1', text: '원본 하나', done: false}, {id: 'r2', text: '원본 둘', done: true}]});
  const v0 = L.tasksForDate(so, T).find(t => t.isOccurrence);
  const addOcc = L.addStepToTask(so, v0, '회차만 추가');
  const seriesSteps = so.tasks[0].steps.map(x => x.text);
  const recSteps = so.occurrences[v0.id].steps.map(x => x.text + ':' + x.done);
  const v0b = L.tasksForDate(so, T).find(t => t.isOccurrence);
  const rmOcc = L.removeStepFromTask(so, v0b, 'r1');
  const recSteps2 = so.occurrences[v0.id].steps.map(x => x.text);
  const other = L.tasksForDate(so, D2).find(t => t.isOccurrence).steps.map(x => x.text);
  const v0c = L.tasksForDate(so, T).find(t => t.isOccurrence);
  out.occ = {added: addOcc.ok, seriesSteps, recSteps, rm: rmOcc.ok, recSteps2, other, origStill: so.tasks[0].steps.map(x => x.text),
    viewSteps: v0c.steps.map(x => x.text), xp: so.progress.xp, ledger: Object.keys(so.ledger).length};

  /* 5) 순서 유지: 저장 · 편집(안 넘김) · 반복 one/series · 미루기 · 회차 날짜 변경 */
  const sp = base();
  L.saveTask(sp, {title: '순서 할 일', date: T, priority: 'normal', category: 'etc', steps: [
    {id: 'o1', text: '1', done: false}, {id: 'o2', text: '2', done: true}, {id: 'o3', text: '3', done: false}]});
  const t = sp.tasks[0];
  const mv = L.moveTaskStep(t.steps, 'o3', 'up');
  L.saveTask(sp, {id: t.id, title: '순서 할 일', date: T, priority: 'normal', category: 'etc', steps: mv.steps});
  const afterSave = t.steps.map(x => x.id + ':' + x.done).join(',');
  L.saveTask(sp, {id: t.id, title: '순서 할 일 바뀜', date: T, priority: 'normal', category: 'etc'});
  const afterSave2 = t.steps.map(x => x.id).join(',');

  const sr = base();
  L.saveTask(sr, {title: '반복 순서', date: T, priority: 'normal', category: 'etc', repeat: {freq: 'daily', interval: 1}, steps: [
    {id: 'q1', text: '하나', done: false}, {id: 'q2', text: '둘', done: false}, {id: 'q3', text: '셋', done: false}]});
  const series = sr.tasks[0];
  const occT = L.tasksForDate(sr, T).find(x => x.isOccurrence);
  const ovSteps = L.moveTaskStep(occT.steps, 'q3', 'up').steps;
  L.saveTask(sr, {id: occT.id, scope: 'one', title: '반복 순서', date: T, priority: 'normal', category: 'etc', steps: ovSteps});
  const oneSeries = series.steps.map(x => x.id).join(',');
  const oneRec = sr.occurrences[occT.id].steps.map(x => x.id).join(',');
  const nextView = L.tasksForDate(sr, D2).find(x => x.isOccurrence);
  const svSteps = L.moveTaskStep(nextView.steps, 'q1', 'down').steps;
  L.saveTask(sr, {id: occT.id, scope: 'series', title: '반복 순서', date: T, priority: 'normal', category: 'etc', steps: svSteps});
  const afterSeries = series.steps.map(x => x.id).join(',');
  const afterRec = sr.occurrences[occT.id].steps.map(x => x.id).join(',');
  const afterNext = L.tasksForDate(sr, D2).find(x => x.isOccurrence).steps.map(x => x.id).join(',');
  const post = L.postponeTask(sr, L.tasksForDate(sr, T).find(x => x.isOccurrence), D3);
  const movedPost = sr.tasks.find(x => x.id === post.id);
  const postSteps = movedPost ? movedPost.steps.map(x => x.id).join(',') : null;
  /* 미루기: 매일 반복은 내일에 같은 회차가 있어 merge되므로 주간 반복으로 확인 */
  const sw2 = base();
  L.saveTask(sw2, {title: '주간 순서', date: T, priority: 'normal', category: 'etc', repeat: {freq: 'weekly', days: [L.weekdayOf(T)]}, steps: [
    {id: 'w1', text: '하나', done: false}, {id: 'w2', text: '둘', done: true}, {id: 'w3', text: '셋', done: false}]});
  const wv = L.tasksForDate(sw2, T).find(x => x.isOccurrence);
  L.saveTask(sw2, {id: wv.id, scope: 'one', title: '주간 순서', date: T, priority: 'normal', category: 'etc', steps: L.moveTaskStep(wv.steps, 'w3', 'up').steps});
  const wv2 = L.tasksForDate(sw2, T).find(x => x.isOccurrence);
  const post2 = L.postponeTask(sw2, wv2, D2);
  const movedPost2 = sw2.tasks.find(x => x.id === post2.id);
  const post2Steps = movedPost2 ? movedPost2.steps.map(x => x.id).join(',') : null;
  const dateRes = L.saveTask(sr, {id: nextView.id, scope: 'one', title: '반복 순서', date: D4, priority: 'normal', category: 'etc'});
  const movedDate = sr.tasks.find(x => x.id === dateRes.id);
  const dateSteps = movedDate ? movedDate.steps.map(x => x.id).join(',') : null;
  out.order = {afterSave, afterSave2, oneSeries, oneRec, afterSeries, afterRec, afterNext, postMode: post.mode, postSteps,
    post2Mode: post2.mode, post2Steps, post2Series: sw2.tasks[0].steps.map(x => x.id).join(','),
    dateMode: dateRes.mode, dateSteps};

  /* 6) 루틴 팩: steps 저장·추가·추천 불변·기존 팩 호환·잘못된 steps 정리 */
  const sk = base();
  L.saveTask(sk, {title: '오늘 단계 할 일', date: T, priority: 'important', category: 'health', steps: [
    {id: 'k1', text: '단계 하나', done: true}, {id: 'k2', text: '단계 둘', done: false}]});
  L.saveTask(sk, {title: '오늘 빈 할 일', date: T, priority: 'normal', category: 'etc'});
  const pRes = L.saveRoutinePack(sk, {name: '아침 루틴', items: [
    {title: '오늘 단계 할 일', category: 'health', priority: 'important', steps: [{id: 'k1', text: '단계 하나', done: true}, {id: 'k2', text: '단계 둘', done: false}]},
    {title: '오늘 빈 할 일', category: 'etc', priority: 'normal'}]});
  const p = pRes.pack;
  const pckItems = p.items.map(it => it.steps.map(s => s.text + ':' + s.done).join(',') + '#' + it.steps.map(s => /^st_/.test(s.id) && s.id !== 'k1' && s.id !== 'k2').join(','));
  const addP = L.addMyRoutinePack(sk, p.id, D3);
  const addedD3 = L.tasksForDate(sk, D3).map(t => t.title + '=' + t.steps.map(s => s.text + ':' + s.done).join(',')).sort();
  const addP2 = L.addMyRoutinePack(sk, p.id, D4);
  const idsA = L.tasksForDate(sk, D3).find(t => t.title === '오늘 단계 할 일').steps.map(s => s.id);
  const idsB = L.tasksForDate(sk, D4).find(t => t.title === '오늘 단계 할 일').steps.map(s => s.id);
  const disjoint = idsA.every(id => idsB.indexOf(id) < 0);
  const recPack = ND.ROUTINE_PACKS[0];
  const recAdd = L.addRoutinePack(sk, recPack.id, L.addDays(T, 5));
  const recTaskSteps = L.tasksForDate(sk, L.addDays(T, 5)).map(t => t.steps.length);
  const recItemsUntouched = recPack.items.every(it => !Object.prototype.hasOwnProperty.call(it, 'steps'));

  const rawLeg = JSON.parse(JSON.stringify(base()));
  rawLeg.app = ND.APP.name; rawLeg.schemaVersion = 2;
  rawLeg.routinePacks = [{id: 'rpk_old', name: '옛 팩', items: [{title: '항목 하나', category: 'etc', priority: 'normal'}, {title: '항목 둘', category: 'health', priority: 'important'}]}];
  const legRes = ND.Storage.validate(rawLeg);
  const legAdd = L.addMyRoutinePack(legRes.state, 'rpk_old', D3);
  const legTasks = L.tasksForDate(legRes.state, D3).filter(x => x.title === '항목 하나' || x.title === '항목 둘').map(x => x.steps.length);

  const rawBad = JSON.parse(JSON.stringify(base()));
  rawBad.app = ND.APP.name; rawBad.schemaVersion = 2;
  rawBad.routinePacks = [{id: 'rpk_bad', name: '정리 팩', items: [
    {title: '항목 하나', category: 'etc', priority: 'normal', steps: [{id: 'dup', text: '하나', done: true}, {id: 'dup', text: '둘', done: true}, null, {id: 'blank', text: '  ', done: false}, {id: 'long', text: '가'.repeat(70), done: true}]},
    {title: '항목 둘', category: 'etc', priority: 'normal', steps: 'nope'}]}];
  const badRes = ND.Storage.validate(rawBad);
  const bp = badRes.state.routinePacks[0];
  out.packs = {saveOk: pRes.ok, pckItems, addOk: addP.ok, addedD3, add2: addP2.added.length, disjoint, recAdd: recAdd.added.length,
    recSteps: recTaskSteps, recItemsUntouched,
    legacyWarns: legRes.warnings, legacySteps: legRes.state.routinePacks[0].items.map(it => Array.isArray(it.steps) && it.steps.length === 0),
    legacyAdd: [legAdd.ok, legTasks],
    badTexts: bp.items[0].steps.map(s => s.text.slice(0, 3) + ':' + s.done),
    badSecond: bp.items[1].steps, badIdsUnique: new Set(bp.items[0].steps.map(s => s.id)).size === bp.items[0].steps.length,
    badDoneAllFalse: bp.items[0].steps.every(s => s.done === false),
    badWarns: badRes.warnings.filter(w => w.indexOf('단계') >= 0)};

  /* 7) 백업 왕복 + 구세이브 마이그레이션 */
  const sb = base();
  L.saveTask(sb, {title: '백업 할 일', date: T, priority: 'normal', category: 'etc', steps: [
    {id: 'b1', text: '하나', done: false}, {id: 'b2', text: '둘', done: true}, {id: 'b3', text: '셋', done: false}]});
  const bt = sb.tasks[0];
  bt.steps = L.moveTaskStep(bt.steps, 'b3', 'up').steps;   // b1, b3, b2
  L.saveRoutinePack(sb, {name: '순서 팩', items: [
    {title: '팩 할 일 A', category: 'etc', priority: 'normal', steps: [{id: 'p1', text: '피', done: false}, {id: 'p2', text: '큐', done: false}]},
    {title: '팩 할 일 B', category: 'etc', priority: 'normal'}]});
  const exp = ND.Storage.exportJSON(sb);
  const parsed = ND.Storage.parseBackup(exp.text);
  out.backup = {ok: parsed.ok, taskSteps: parsed.state.tasks[0].steps.map(x => x.text + ':' + x.done).join(','),
    packSteps: parsed.state.routinePacks[0].items.map(it => it.steps.map(s => s.text + ':' + s.done).join('>')).join('|'),
    packIdOk: parsed.state.routinePacks[0].items[0].steps.every(s => /^st_/.test(s.id))};

  const legacyRaw = JSON.parse(JSON.stringify(base()));
  legacyRaw.tasks.push({id: 't_old', title: '옛 할 일', date: T, time: null, priority: 'normal', category: 'etc', memo: '', done: false,
    doneAt: null, notify: false, createdAt: '2026-12-01T00:00:00.000Z', updatedAt: '2026-12-01T00:00:00.000Z', repeat: null, seriesId: null, isSeries: false});
  legacyRaw.routinePacks = [{id: 'rpk_a', name: '옛 팩', items: [{title: '옛 항목', category: 'etc', priority: 'normal'}, {title: '옛 항목 2', category: 'etc', priority: 'normal'}]}];
  const lg = ND.Storage.validate(legacyRaw);
  out.legacy = {ok: lg.ok, steps: lg.state.tasks[0].steps, warns: lg.warnings, packSteps: lg.state.routinePacks[0].items[0].steps};

  return out;
}"""


def logic_checks(page):
    print('· 2. 로직 (페이지 안 evaluate)')
    r = page.evaluate(LOGIC_JS)

    mv = r['move']
    if (mv['orig'] and mv['up3'] == 'a:false,c:false,b:true' and mv['fromTo'] == [2, 1]
            and mv['up1'][0] is False and mv['up1'][1] == 'edge' and '이미 첫 번째' in mv['up1'][2]
            and mv['dn3'][0] is False and mv['dn3'][1] == 'edge' and '이미 마지막' in mv['dn3'][2]
            and mv['dn1'] == 'b,a,c' and mv['upB'][0] is True and mv['upB'][1] is None and mv['upB'][2] == 'c,a,b'
            and mv['dir'] == [False, 'dir'] and mv['miss'] == [False, 'missing', '단계를 찾지 못했어요.']):
        ok('moveTaskStep: 위/아래 맞바꿈 · 완료 표시 따라감 · 원래 배열 그대로 · 처음/마지막 edge · 없는 id missing · 잘못된 방향 dir')
    else:
        bad('moveTaskStep 이상: %s' % mv)

    fr = r['fresh']
    if (fr['n'] == 2 and fr['texts'] == ['물컵 꺼내기', '가' * 60] and fr['idsOk'] and fr['doneAllFalse'] and fr['empty'] == [] and fr['distinct']):
        ok('freshSteps: 글자만(공백 정리·60자·빈 글자 버림) · 새 st_ id 2개(서로 다름) · 체크 모두 해제 · 빈 입력 []')
    else:
        bad('freshSteps 이상: %s' % fr)

    so = r['stateOps']
    if (so['addOk'] and so['addText'] == '셋째 추가' and so['addId'] and so['addDone'] is False
            and so['addStats'] == {'total': 3, 'done': 1, 'all': False}
            and so['empty'] == [False, 'empty'] and so['max'] == [False, 'max'] and so['ten'] == 10
            and so['rm1'][0] is True and so['rm1'][1] == 1 and so['rm1'][2] == {'total': 9, 'done': 1, 'all': False}
            and so['rmMiss'] == [False, 'missing'] and so['before'] == so['after']
            and so['orderAfter'] == ['첫', '둘', '채우기 0'] and so['noView'] is False and so['noTask'] is False):
        ok('addStepToTask/removeStepFromTask: 공백 정리·새 id·done false · 빈 글자 empty · 10개 가득 max · 빼기 1개 · 없는 id missing · XP/별/원장/업적 변화 0')
    else:
        bad('상태 반영 단계 함수 이상: %s' % so)

    oc = r['occ']
    if (oc['added'] and oc['seriesSteps'] == ['원본 하나', '원본 둘'] and oc['recSteps'] == ['원본 하나:false', '원본 둘:true', '회차만 추가:false']
            and oc['rm'] and oc['recSteps2'] == ['원본 둘', '회차만 추가'] and oc['other'] == ['원본 하나', '원본 둘']
            and oc['origStill'] == ['원본 하나', '원본 둘'] and oc['viewSteps'] == ['원본 둘', '회차만 추가'] and oc['xp'] == 0 and oc['ledger'] == 0):
        ok('반복 회차: 시트 추가/빼기는 occurrences[회차].steps만 덮어쓰기 · 원본·다른 날 회차 그대로 · XP/원장 0')
    else:
        bad('회차 단계 반영 이상: %s' % oc)

    od = r['order']
    if (od['afterSave'] == 'o1:false,o3:false,o2:true' and od['afterSave2'] == 'o1,o3,o2'
            and od['oneSeries'] == 'q1,q2,q3' and od['oneRec'] == 'q1,q3,q2'
            and od['afterSeries'] == 'q2,q1,q3' and od['afterRec'] == 'q1,q3,q2' and od['afterNext'] == 'q2,q1,q3'
            and od['postMode'] == 'occurrence-merge' and od['post2Mode'] == 'occurrence' and od['post2Steps'] == 'w1,w3,w2' and od['post2Series'] == 'w1,w2,w3'
            and od['dateMode'] == 'moved' and od['dateSteps'] == 'q2,q1,q3'):
        ok('순서 유지: 저장·편집(안 넘김) · 반복 one(회차만)/series(원본만) · 회차 미루기 · 회차 날짜 변경에도 순서 그대로')
    else:
        bad('순서 유지 이상: %s' % od)

    pk = r['packs']
    if (pk['saveOk'] and pk['pckItems'] == ['단계 하나:false,단계 둘:false#true,true', '#']
            and pk['addOk'] and pk['addedD3'] == ['오늘 단계 할 일=단계 하나:false,단계 둘:false', '오늘 빈 할 일=']
            and pk['add2'] == 2 and pk['disjoint'] and pk['recAdd'] == 3 and all(n == 0 for n in pk['recSteps']) and pk['recItemsUntouched']):
        ok('루틴 팩: steps 저장(체크 해제·새 id) · 팩 추가 시 단계까지 들어감 · 다시 추가하면 새 id · 추천 팩 불변·빈 단계')
    else:
        bad('루틴 팩 단계 이상: %s' % pk)
    if (pk['legacyWarns'] == [] and pk['legacySteps'] == [True, True] and pk['legacyAdd'] == [True, [0, 0]]):
        ok('단계 없는 기존 팩: validate 경고 0 · 항목 steps [] · 추가하면 빈 단계 할 일')
    else:
        bad('기존 팩 호환 이상: %s' % pk)
    if (pk['badTexts'] == ['하나:false', '둘:false', '가가가:false'] and pk['badSecond'] == [] and pk['badIdsUnique']
            and pk['badDoneAllFalse'] and len(pk['badWarns']) >= 2 and any('빈 단계' in w for w in pk['badWarns'])
            and any('빠지거나 겹친 단계 id' in w for w in pk['badWarns'])):
        ok('Storage.validate 팩 항목 steps 정리: 빈 단계 버림 · 겹친 id 재발급 · 60자 자르기 · 체크 해제 · 잘못된 steps 비움 + 경고 %d개' % len(pk['badWarns']))
    else:
        bad('팩 steps 정리 이상: %s' % pk)

    bk = r['backup']
    if bk['ok'] and bk['taskSteps'] == '하나:false,셋:false,둘:true' and bk['packSteps'] == '피:false>큐:false|' and bk['packIdOk']:
        ok('JSON 백업 왕복: 할 일 단계 순서·완료 그대로 · 팩 항목 단계 순서·새 id 그대로')
    else:
        bad('백업 왕복 이상: %s' % bk)
    lg = r['legacy']
    if lg['ok'] and lg['steps'] == [] and lg['warns'] == [] and lg['packSteps'] == []:
        ok('구세이브 마이그레이션: steps·팩 steps 없는 세이브 → 빈 배열 · 경고 0')
    else:
        bad('구세이브 마이그레이션 이상: %s' % lg)


# ── 3. 화면 검증 ────────────────────────────────────────────────────────────
def browser_checks():
    print('· 3. 화면 (390×844 · 320×568)')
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

        def last_toast():
            return page.evaluate("() => { const t = Array.from(document.querySelectorAll('.toast')); return t.length ? t[t.length - 1].innerText.replace(/\\n/g, ' ').trim() : ''; }")

        def open_edit(title):
            page.evaluate("""(t) => { const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(x => x.querySelector('.task-title').innerText === t); r.querySelector('.task-main').click(); }""", title)
            page.wait_for_timeout(360)

        def open_sheet(title):
            page.evaluate("""(t) => { const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(x => x.querySelector('.task-title').innerText === t); r.querySelector('.task-steps-chip').click(); }""", title)
            page.wait_for_timeout(360)

        def close_modal():
            page.click('.modal__head [data-act="modal-close"]')
            page.wait_for_timeout(280)

        def step_vals():
            return page.evaluate("() => Array.from(document.querySelectorAll('.task-step-row')).map(r => r.querySelector('input').value)")

        def step_id(text):
            return page.evaluate("""(t) => { const l = Array.from(document.querySelectorAll('.step-line')).find(x => x.querySelector('.step-row__text').innerText === t); return l ? l.getAttribute('data-step-id') : null; }""", text)

        page.evaluate(TASK_SEED, {})
        page.wait_for_timeout(500)

        # ── A. 완료한 할 일의 진행 칩 (기존 표시 확인 — 1.16.0 변경 없음)
        rows = page.evaluate("""() => Array.from(document.querySelectorAll('.task-list .task-row')).map(r => ({
            title: r.querySelector('.task-title').innerText, done: r.classList.contains('is-done'),
            chip: r.querySelector('.task-steps-chip') ? r.querySelector('.task-steps-chip').innerText.replace(/\\s+/g, '') : null,
            op: r.querySelector('.task-steps-chip') ? getComputedStyle(r.querySelector('.task-steps-chip')).opacity : null,
            act: r.querySelector('.task-steps-chip') ? r.querySelector('.task-steps-chip').getAttribute('data-act') : null }))""")
        by = {x['title']: x for x in rows}
        if (by['물 1L 마시기']['chip'] is None and by['책상 정리하기']['chip'] == '1/3' and by['책상 정리하기']['done'] is False
                and by['끝난 일 살펴보기']['done'] is True and by['끝난 일 살펴보기']['chip'] == '1/2'
                and by['끝난 일 살펴보기']['op'] == '0.8' and by['끝난 일 살펴보기']['act'] == 'task-steps-open'):
            ok('완료한 할 일(끝난 일 살펴보기)에도 진행 칩 ☑ 1/2 그대로 표시(opacity 0.8) · 누르면 시트 · 새 변경 없음')
        else:
            bad('완료한 할 일 칩 이상: %s' % rows)
        open_sheet('끝난 일 살펴보기')
        done_sheet = page.evaluate("""() => ({title: document.querySelector('#modal-title').innerText,
            done: document.querySelector('.steps-sheet__done') ? document.querySelector('.steps-sheet__done').innerText.replace(/\\s+/g, ' ').trim() : null,
            count: document.querySelector('.steps-sheet__count').innerText.replace(/\\s+/g, ''),
            note: document.querySelector('.steps-sheet__note').innerText.trim(),
            rows: document.querySelectorAll('.step-row').length, rem: document.querySelectorAll('.step-remove').length})""")
        if (done_sheet['title'] == '단계 체크' and done_sheet['done'] == '완료함' and done_sheet['count'] == '1/2'
                and done_sheet['rows'] == 2 and done_sheet['rem'] == 2 and '할 일을 완료했어요' in done_sheet['note']):
            ok('완료한 할 일의 단계 체크 시트: 「완료함」 · 1/2 · 2행 · 행별 빼기 2개 · 완료 안내')
        else:
            bad('완료한 할 일 시트 이상: %s' % done_sheet)
        close_modal()

        # ── B. 수정 모달: ↑/↓ 버튼 구성·비활성·44px·위치
        open_edit('책상 정리하기')
        mg = page.evaluate("""() => { const m = document.querySelector('.modal');
          const rows = Array.from(m.querySelectorAll('.task-step-row'));
          const R = e => { const b = e.getBoundingClientRect(); return {l: Math.round(b.left), r: Math.round(b.right), t: Math.round(b.top), b: Math.round(b.bottom), w: Math.round(b.width), h: Math.round(b.height)}; };
          return {title: m.querySelector('#modal-title').innerText, n: rows.length,
            rows: rows.map(r => {
              const ups = Array.from(r.querySelectorAll('.task-step-move')).filter(x => x.getAttribute('data-act') === 'task-step-up');
              const dns = Array.from(r.querySelectorAll('.task-step-move')).filter(x => x.getAttribute('data-act') === 'task-step-down');
              const up = ups[0], dn = dns[0], inp = r.querySelector('.task-step-row__text'), del = r.querySelector('.task-step-row__del');
              const ord = r.querySelector('.task-step-row__order');
              return {text: inp.value, up: up ? {dis: up.disabled, w: R(up).w, h: R(up).h, label: up.getAttribute('aria-label'), upIcon: !!up.querySelector('.ic.is-up')} : null,
                dn: dn ? {dis: dn.disabled, w: R(dn).w, h: R(dn).h, label: dn.getAttribute('aria-label'), upIcon: !!dn.querySelector('.ic.is-up')} : null,
                inp: R(inp), del: R(del), ord: ord ? R(ord) : null, row: R(r),
                overlap: (function(){ if (!ord) return 0; const o = R(ord); const i = R(inp); const d = R(del); let n = 0; if (o.t < i.b - 1) n++; if (o.t < d.b - 1 && o.r > d.l + 1) n++; if (o.r > R(r).r + 1 || o.l < R(r).l - 1) n++; return n; })()};
            })};
        }""")
        rr = mg['rows']
        if (mg['title'] == '할 일 수정' and mg['n'] == 3
                and rr[0]['up']['dis'] is True and rr[0]['up']['label'] == '단계 1 위로 옮기기' and rr[0]['up']['upIcon']
                and rr[0]['dn']['dis'] is False and rr[0]['dn']['label'] == '단계 1 아래로 옮기기' and rr[0]['dn']['upIcon'] is False
                and rr[1]['up']['dis'] is False and rr[1]['dn']['dis'] is False
                and rr[2]['up']['dis'] is False and rr[2]['dn']['dis'] is True
                and all(x['up']['w'] >= 44 and x['up']['h'] >= 44 and x['dn']['w'] >= 44 and x['dn']['h'] >= 44 for x in rr)
                and all(x['ord'] and x['ord']['t'] >= x['inp']['b'] - 1 and x['overlap'] == 0 for x in rr)
                and all(x['inp']['h'] >= 44 and x['del']['h'] >= 44 for x in rr)):
            ok('수정 모달: 단계 행마다 ↑ 위로/↓ 아래로(44px 이상 · aria-label · 위로는 화살표 회전) · 첫 행 위로·마지막 행 아래로 비활성 · 입력칸 아래 줄 · 겹침 0')
        else:
            bad('순서 버튼 구성 이상: %s' % mg)
        clip = page.evaluate(CLIP_CHECK)
        if clip['sw'] <= clip['cw'] + 1 and not clip['over']:
            ok('390 할 일 수정 모달(순서 버튼) 넘침 0')
        else:
            bad('390 수정 모달 넘침: %s' % clip)
        page.screenshot(path=os.path.join(OUT, '390-modal-order.png'))

        # ── C. 순서 바꾸기: 입력 글자 유지 · 완료 표시 따라감 · 같은 버튼 포커스 · 저장
        page.fill('.task-step-row input[data-index="1"]', '먼지 닦기 고침')
        page.click('[data-act="task-step-up"][data-index="2"]')
        page.wait_for_timeout(260)
        m1 = page.evaluate("""() => ({vals: Array.from(document.querySelectorAll('.task-step-row input')).map(x => x.value),
            done: Array.from(document.querySelectorAll('.task-step-row')).map(r => r.querySelector('.task-step-row__num').classList.contains('is-done')),
            strik: Array.from(document.querySelectorAll('.task-step-row input')).map(x => x.classList.contains('is-done')),
            focus: document.activeElement ? (document.activeElement.getAttribute('data-act') + ':' + document.activeElement.getAttribute('data-index')) : null})""")
        if (m1['vals'] == ['책 쌓기', '펜 꽂기', '먼지 닦기 고침'] and m1['done'] == [False, False, True] and m1['strik'] == [False, False, True]
                and m1['focus'] == 'task-step-up:1'):
            ok('↑ 위로(3번째): [책 쌓기, 펜 꽂기, 먼지 닦기 고침] · 입력하던 글자 유지 · 완료 표시(✓·줄긋기) 따라감 · 같은 버튼(새 2번째 행 위로)에 포커스')
        else:
            bad('위로 이동 결과 이상: %s' % m1)
        page.click('[data-act="task-step-down"][data-index="0"]')
        page.wait_for_timeout(260)
        m2 = page.evaluate("""() => ({vals: Array.from(document.querySelectorAll('.task-step-row input')).map(x => x.value),
            done: Array.from(document.querySelectorAll('.task-step-row')).map(r => r.querySelector('.task-step-row__num').classList.contains('is-done')),
            focus: document.activeElement ? (document.activeElement.getAttribute('data-act') + ':' + document.activeElement.getAttribute('data-index')) : null})""")
        if m2['vals'] == ['펜 꽂기', '책 쌓기', '먼지 닦기 고침'] and m2['done'] == [False, False, True] and m2['focus'] == 'task-step-down:1':
            ok('↓ 아래로(1번째): [펜 꽂기, 책 쌓기, 먼지 닦기 고침] · 입력 글자 유지 · 같은 버튼(새 2번째 행 아래로)에 포커스')
        else:
            bad('아래로 이동 결과 이상: %s' % m2)
        page.screenshot(path=os.path.join(OUT, '390-modal-reordered.png'))
        page.click('[data-act="task-save"]')
        page.wait_for_timeout(400)
        saved = page.evaluate("""() => { const s = ND.App.getState(); const t = s.tasks.find(x => x.title === '책상 정리하기');
          const ls = JSON.parse(localStorage.getItem(ND.APP.storageKey));
          const lt = ls.tasks.find(x => x.title === '책상 정리하기');
          const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(x => x.querySelector('.task-title').innerText === '책상 정리하기');
          return {modal: !!document.querySelector('.modal'), steps: t.steps.map(x => x.text + ':' + x.done), ls: lt.steps.map(x => x.text + ':' + x.done),
            chip: r.querySelector('.task-steps-chip').innerText.replace(/\\s+/g, '')}; }""")
        if (not saved['modal'] and saved['steps'] == ['펜 꽂기:false', '책 쌓기:false', '먼지 닦기 고침:true']
                and saved['ls'] == saved['steps'] and saved['chip'] == '1/3'):
            ok('저장: 순서·고친 글자·완료 표시 그대로 localStorage 저장 · 모달 닫힘 · 목록 칩 1/3 유지')
        else:
            bad('순서 저장 결과 이상: %s' % saved)
        open_edit('책상 정리하기')
        if step_vals() == ['펜 꽂기', '책 쌓기', '먼지 닦기 고침']:
            ok('수정 모달 다시 열기: 바뀐 순서 그대로 [펜 꽂기, 책 쌓기, 먼지 닦기 고침]')
        else:
            bad('재열기 순서 이상: %s' % step_vals())
        close_modal()

        # ── 2단계(task occurrence)·1단계면 순서 버튼 유무
        open_edit('주말 대청소 준비하기')
        two = page.evaluate("""() => Array.from(document.querySelectorAll('.task-step-row')).map(r => Array.from(r.querySelectorAll('.task-step-move')).map(b => b.getAttribute('data-act') + ':' + b.disabled))""")
        if two == [['task-step-up:true', 'task-step-down:false'], ['task-step-up:false', 'task-step-down:true']]:
            ok('2단계(반복 회차) 수정 모달: 두 행 모두 순서 버튼 · 첫 행 위로/마지막 행 아래로 비활성')
        else:
            bad('2단계 순서 버튼 이상: %s' % two)
        close_modal()

        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"calendar\"]').click()")
        page.wait_for_timeout(320)
        page.evaluate("() => document.querySelector('[data-act=\"task-new\"]').click()")
        page.wait_for_timeout(360)
        page.fill('[data-field="stepDraft"]', '하나뿐인 단계')
        page.click('[data-act="task-step-add"]')
        page.wait_for_timeout(260)
        one = page.evaluate("() => ({rows: document.querySelectorAll('.task-step-row').length, moves: document.querySelectorAll('.task-step-move').length, ord: document.querySelectorAll('.task-step-row__order').length})")
        page.fill('[data-field="stepDraft"]', '두 번째 단계')
        page.press('[data-field="stepDraft"]', 'Enter')
        page.wait_for_timeout(260)
        two2 = page.evaluate("() => ({rows: document.querySelectorAll('.task-step-row').length, moves: document.querySelectorAll('.task-step-move').length})")
        if one == {'rows': 1, 'moves': 0, 'ord': 0} and two2 == {'rows': 2, 'moves': 4}:
            ok('단계 1개면 순서 버튼 줄 숨김(0개) · 2개가 되면 ↑/↓ 버튼 4개 표시')
        else:
            bad('단계 수별 순서 버튼 이상: %s / %s' % (one, two2))
        page.click('.modal__head [data-act="modal-close"]')
        page.wait_for_timeout(300)
        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"home\"]').click()")
        page.wait_for_timeout(320)

        # ── D. 단계 체크 시트: 행별 빼기 · 입력줄+추가(Enter·빈 글자·즉시 저장·칩 반영)
        open_sheet('책상 정리하기')
        sh = page.evaluate("""() => { const m = document.querySelector('.modal');
          const lines = Array.from(m.querySelectorAll('.step-line'));
          const R = e => { const b = e.getBoundingClientRect(); return {l: Math.round(b.left), r: Math.round(b.right), t: Math.round(b.top), b: Math.round(b.bottom), w: Math.round(b.width), h: Math.round(b.height)}; };
          const rems = lines.map(l => l.querySelector('.step-remove'));
          const add = m.querySelector('.steps-sheet__add'), inp = m.querySelector('[data-field="sheetStepDraft"]'), btn = m.querySelector('[data-act="step-add"]');
          const note = m.querySelector('.steps-sheet__note');
          const lastLine = R(lines[lines.length - 1]), addR = R(add), noteR = R(note);
          return {count: m.querySelector('.steps-sheet__count').innerText.replace(/\\s+/g, ''), lines: lines.length,
            remOk: rems.every(b => b && b.getBoundingClientRect().width >= 44 && b.getBoundingClientRect().height >= 44 && / 단계 빼기$/.test(b.getAttribute('aria-label'))),
            remLabels: rems.map(b => b.getAttribute('aria-label')),
            remOverlap: lines.some(l => { const r = R(l.querySelector('.step-row')), x = R(l.querySelector('.step-remove')); return r.r > x.l + 1; }),
            addAfterList: addR.t >= lastLine.b - 1, addBeforeNote: addR.b <= noteR.t + 1,
            inpMax: inp.getAttribute('maxlength'), inpPh: inp.getAttribute('placeholder'), inpAria: inp.getAttribute('aria-label'),
            inpH: Math.round(inp.getBoundingClientRect().height), btnH: Math.round(btn.getBoundingClientRect().height), btnTxt: btn.innerText.trim(),
            editBtn: !!m.querySelector('[data-act="task-steps-edit"]'), closeBtn: !!m.querySelector('.modal__foot [data-act="modal-close"]'),
            focus: document.activeElement ? document.activeElement.tagName : null};
        }""")
        if (sh['count'] == '1/3' and sh['lines'] == 3 and sh['remOk'] and sh['remLabels'] == ['펜 꽂기 단계 빼기', '책 쌓기 단계 빼기', '먼지 닦기 고침 단계 빼기']
                and not sh['remOverlap'] and sh['addAfterList'] and sh['addBeforeNote'] and sh['inpMax'] == '60'
                and sh['inpPh'] == '예: 물컵 꺼내기' and sh['inpAria'] == '새 단계' and sh['inpH'] >= 44 and sh['btnH'] >= 44
                and '추가' in sh['btnTxt'] and sh['editBtn'] and sh['closeBtn']):
            ok('시트: 행마다 44px 휴지통(aria-label 「… 단계 빼기」 · 체크 버튼과 겹침 0) · 단계 목록 아래 입력줄+「추가」(60자·새 단계·44px) · 안내 위 · 「할 일 수정」/「닫기」 유지')
        else:
            bad('시트 구성 이상: %s' % sh)
        page.screenshot(path=os.path.join(OUT, '390-sheet-controls.png'))
        page.fill('[data-field="sheetStepDraft"]', '창문 열기')
        page.press('[data-field="sheetStepDraft"]', 'Enter')
        page.wait_for_timeout(420)
        sa1 = page.evaluate("""() => { const s = ND.App.getState(); const t = s.tasks.find(x => x.title === '책상 정리하기');
          const ls = JSON.parse(localStorage.getItem(ND.APP.storageKey)).tasks.find(x => x.title === '책상 정리하기');
          const r = Array.from(document.querySelectorAll('#screen .task-list .task-row')).find(x => x.querySelector('.task-title').innerText === '책상 정리하기');
          return {count: document.querySelector('.steps-sheet__count').innerText.replace(/\\s+/g, ''),
            texts: Array.from(document.querySelectorAll('.step-row__text')).map(x => x.innerText),
            val: document.querySelector('[data-field="sheetStepDraft"]').value,
            focus: document.activeElement ? document.activeElement.getAttribute('data-field') : null,
            st: t.steps.map(x => x.text + ':' + x.done), ls: ls.steps.map(x => x.text + ':' + x.done),
            chip: r.querySelector('.task-steps-chip').innerText.replace(/\\s+/g, ''), bar: document.querySelector('.steps-sheet .bar i').style.width}; }""")
        if (sa1['count'] == '1/4' and sa1['texts'] == ['펜 꽂기', '책 쌓기', '먼지 닦기 고침', '창문 열기'] and sa1['val'] == ''
                and sa1['focus'] == 'sheetStepDraft' and sa1['st'] == sa1['ls']
                and sa1['st'] == ['펜 꽂기:false', '책 쌓기:false', '먼지 닦기 고침:true', '창문 열기:false'] and sa1['chip'] == '1/4'):
            ok('시트에서 Enter로 단계 추가: 1/4 · 맨 아래 「창문 열기」 · 입력칸 비움·포커스 유지 · 즉시 localStorage 저장 · 뒤 목록 칩 1/4')
        else:
            bad('시트 추가 결과 이상: %s' % sa1)
        page.fill('[data-field="sheetStepDraft"]', '   ')
        page.click('[data-act="step-add"]')
        page.wait_for_timeout(320)
        sa2 = page.evaluate("() => ({toast: (function(){ const t = Array.from(document.querySelectorAll('.toast')); return t.length ? t[t.length - 1].innerText.trim() : ''; })(), count: document.querySelector('.steps-sheet__count').innerText.replace(/\\s+/g, ''), val: document.querySelector('[data-field=\\\"sheetStepDraft\\\"]').value})")
        if '단계 내용을 적어 주세요.' in sa2['toast'] and sa2['count'] == '1/4':
            ok('시트 빈 입력 추가 → 토스트 「단계 내용을 적어 주세요.」 · 개수 그대로 1/4')
        else:
            bad('빈 입력 토스트 이상: %s' % sa2)
        sid = step_id('책 쌓기')
        page.click('.step-remove[data-step="%s"]' % sid)
        page.wait_for_timeout(420)
        sa3 = page.evaluate("""() => { const t = ND.App.getState().tasks.find(x => x.title === '책상 정리하기');
          const r = Array.from(document.querySelectorAll('#screen .task-list .task-row')).find(x => x.querySelector('.task-title').innerText === '책상 정리하기');
          const toasts = Array.from(document.querySelectorAll('.toast')).map(x => x.innerText.trim());
          return {count: document.querySelector('.steps-sheet__count').innerText.replace(/\\s+/g, ''),
            texts: Array.from(document.querySelectorAll('.step-row__text')).map(x => x.innerText),
            st: t.steps.map(x => x.text), chip: r.querySelector('.task-steps-chip').innerText.replace(/\\s+/g, ''),
            toast: toasts.some(x => x.indexOf('단계를 뺐어요') >= 0) }; }""")
        if (sa3['count'] == '1/3' and sa3['texts'] == ['펜 꽂기', '먼지 닦기 고침', '창문 열기'] and sa3['st'] == ['펜 꽂기', '먼지 닦기 고침', '창문 열기']
                and sa3['chip'] == '1/3' and sa3['toast']):
            ok('시트에서 빼기: 「책 쌓기」 삭제 · 토스트 「단계를 뺐어요」 · 1/3 · 즉시 저장 · 뒤 칩 1/3')
        else:
            bad('시트 빼기 결과 이상: %s' % sa3)
        page.click('.modal__foot [data-act="task-steps-edit"]')
        page.wait_for_timeout(360)
        sa4 = page.evaluate("() => ({title: document.querySelector('#modal-title').innerText, vals: Array.from(document.querySelectorAll('.task-step-row input')).map(x => x.value)})")
        if sa4['title'] == '할 일 수정' and sa4['vals'] == ['펜 꽂기', '먼지 닦기 고침', '창문 열기']:
            ok('시트 「할 일 수정」 → 수정 모달에 시트에서 바꾼 단계 [펜 꽂기, 먼지 닦기 고침, 창문 열기] 그대로 반영')
        else:
            bad('시트→수정 모달 반영 이상: %s' % sa4)
        page.click('.modal__head [data-act="modal-close"]')
        page.wait_for_timeout(300)

        # ── E. 시트 10개 한도 · 60자 · 빈 단계 안내
        open_sheet('책상 정리하기')
        for i in range(7):
            page.fill('[data-field="sheetStepDraft"]', '채우기 %d' % (i + 1))
            page.press('[data-field="sheetStepDraft"]', 'Enter')
            page.wait_for_timeout(160)
        e1 = page.evaluate("""() => { const btn = document.querySelector('[data-act="step-add"]');
          return {count: document.querySelector('.steps-sheet__count').innerText.replace(/\\s+/g, ''), off: btn.classList.contains('is-off'),
            rows: document.querySelectorAll('.step-line').length}; }""")
        page.fill('[data-field="sheetStepDraft"]', '열한째')
        page.click('[data-act="step-add"]')
        page.wait_for_timeout(320)
        e2 = page.evaluate("""() => { const t = Array.from(document.querySelectorAll('.toast')); const s = ND.App.getState().tasks.find(x => x.title === '책상 정리하기');
          return {toast: t.length ? t[t.length - 1].innerText.trim() : '', val: document.querySelector('[data-field=\\\"sheetStepDraft\\\"]').value,
            count: document.querySelector('.steps-sheet__count').innerText.replace(/\\s+/g, ''), n: s.steps.length}; }""")
        if e1 == {'count': '1/10', 'off': True, 'rows': 10} and '단계는 최대 10개까지 나눌 수 있어요.' in e2['toast'] and e2['val'] == '열한째' and e2['count'] == '1/10' and e2['n'] == 10:
            ok('시트 10개 가득: 1/10 · 추가 버튼 흐림 · 11번째 추가 → 한도 토스트 · 입력값 유지 · 10개 그대로')
        else:
            bad('시트 한도 이상: %s / %s' % (e1, e2))
        # 하나 빼고 70자 입력 → 60자로 저장
        sid10 = page.evaluate("() => document.querySelectorAll('.step-line')[9].getAttribute('data-step-id')")
        page.click('.step-remove[data-step="%s"]' % sid10)
        page.wait_for_timeout(360)
        page.evaluate("() => { const i = document.querySelector('[data-field=\\\"sheetStepDraft\\\"]'); i.value = '나'.repeat(70); }")
        page.click('[data-act="step-add"]')
        page.wait_for_timeout(360)
        e3 = page.evaluate("""() => { const s = ND.App.getState().tasks.find(x => x.title === '책상 정리하기'); const last = s.steps[s.steps.length - 1];
          return {len: last.text.length, head: last.text.slice(0, 3), n: s.steps.length, count: document.querySelector('.steps-sheet__count').innerText.replace(/\\s+/g, '')}; }""")
        if e3['len'] == 60 and e3['head'] == '나나나' and e3['n'] == 10 and e3['count'] == '1/10':
            ok('시트 긴 글자 추가: 70자 입력 → 60자로 잘려 저장(10개·1/10)')
        else:
            bad('시트 60자 이상: %s' % e3)
        # 모두 빼기(빈 단계 안내) — 새 할 일로는 하고 여기서는 상태만 확인하지 않고 10개를 다 빼기엔 오래 걸리니 10개를 한 번에 빼기
        for _ in range(10):
            page.evaluate("() => { const b = document.querySelector('.step-line .step-remove'); if (b) b.click(); }")
            page.wait_for_timeout(140)
        e4 = page.evaluate("""() => { const m = document.querySelector('.modal'); const s = ND.App.getState().tasks.find(x => x.title === '책상 정리하기');
          const r = Array.from(document.querySelectorAll('#screen .task-list .task-row')).find(x => x.querySelector('.task-title').innerText === '책상 정리하기');
          return {lines: m.querySelectorAll('.step-line').length, empty: m.querySelector('.steps-sheet__list ~ .task-steps__empty, .steps-sheet > .task-steps__empty') ? m.querySelector('.task-steps__empty').innerText.replace(/\\s+/g, ' ').trim() : '',
            count: m.querySelector('.steps-sheet__count').innerText.replace(/\\s+/g, ''), n: s.steps.length, hasAdd: !!m.querySelector('.steps-sheet__add'),
            chip: r.querySelector('.task-steps-chip') ? r.querySelector('.task-steps-chip').innerText.replace(/\\s+/g, '') : null}; }""")
        if e4['lines'] == 0 and '아직 단계가 없어요' in e4['empty'] and '아래에서 첫 단계를 적어 보세요' in e4['empty'] and e4['count'] == '0/0' and e4['n'] == 0 and e4['hasAdd'] and e4['chip'] is None:
            ok('시트에서 모든 단계를 빼면: 빈 안내 「아직 단계가 없어요. 아래에서 첫 단계를 적어 보세요.」 · 입력줄 유지 · 0/0 · 목록 칩 사라짐')
        else:
            bad('빈 단계 시트 이상: %s' % e4)
        page.screenshot(path=os.path.join(OUT, '390-sheet-empty.png'))
        close_modal()

        # ── F. 반복 회차: 회차만 추가/빼기 · 회차만 순서 · 전체 반복 순서
        page.evaluate(TASK_SEED, {})
        page.wait_for_timeout(500)
        open_sheet('주말 대청소 준비하기')
        f0 = page.evaluate("""() => ({count: document.querySelector('.steps-sheet__count').innerText.replace(/\\s+/g, ''), texts: Array.from(document.querySelectorAll('.step-row__text')).map(x => x.innerText),
            edit: !!document.querySelector('[data-act="task-steps-edit"]')})""")
        page.fill('[data-field="sheetStepDraft"]', '회차만 추가하기')
        page.press('[data-field="sheetStepDraft"]', 'Enter')
        page.wait_for_timeout(400)
        f1 = page.evaluate("""() => { const s = ND.App.getState(); const series = s.tasks.find(x => x.title === '주말 대청소 준비하기');
          const occKey = Object.keys(s.occurrences).find(k => k.indexOf(series.id) === 0);
          const occ = s.occurrences[occKey]; const t = ND.Logic.todayKey();
          const d2 = ND.Logic.addDays(t, 1);
          return {count: document.querySelector('.steps-sheet__count').innerText.replace(/\\s+/g, ''),
            series: series.steps.map(x => x.text), rec: occ && occ.steps ? occ.steps.map(x => x.text) : null,
            tomorrow: ND.Logic.tasksForDate(s, d2).find(x => x.isOccurrence).steps.map(x => x.text)}; }""")
        if (f0['count'] == '2/2' and f0['texts'] == ['창문 닦을 걸레와 세제 준비하기', '방마다 버릴 물건 모으기'] and f0['edit']
                and f1['count'] == '2/3' and f1['series'] == ['창문 닦을 걸레와 세제 준비하기', '방마다 버릴 물건 모으기']
                and f1['rec'] == ['창문 닦을 걸레와 세제 준비하기', '방마다 버릴 물건 모으기', '회차만 추가하기']
                and f1['tomorrow'] == ['창문 닦을 걸레와 세제 준비하기', '방마다 버릴 물건 모으기']):
            ok('반복 회차 시트에서 추가: 오늘 회차만 2/3 · occurrences[회차].steps에만 3개 · 원본·내일 회차 2개 그대로')
        else:
            bad('회차 시트 추가 이상: %s / %s' % (f0, f1))
        sid_s1 = step_id('창문 닦을 걸레와 세제 준비하기')
        page.click('.step-remove[data-step="%s"]' % sid_s1)
        page.wait_for_timeout(400)
        f2 = page.evaluate("""() => { const s = ND.App.getState(); const series = s.tasks.find(x => x.title === '주말 대청소 준비하기');
          const occ = s.occurrences[Object.keys(s.occurrences).find(k => k.indexOf(series.id) === 0)];
          return {count: document.querySelector('.steps-sheet__count').innerText.replace(/\\s+/g, ''), texts: Array.from(document.querySelectorAll('.step-row__text')).map(x => x.innerText),
            series: series.steps.map(x => x.text), rec: occ.steps.map(x => x.text + ':' + x.done)}; }""")
        if (f2['count'] == '1/2' and f2['texts'] == ['방마다 버릴 물건 모으기', '회차만 추가하기'] and len(f2['series']) == 2
                and f2['rec'] == ['방마다 버릴 물건 모으기:true', '회차만 추가하기:false']):
            ok('반복 회차 시트에서 빼기: 오늘 회차만 1/2 · 회차 기록 [방마다…:true, 회차만 추가하기:false] · 원본 2개 그대로')
        else:
            bad('회차 시트 빼기 이상: %s' % f2)
        page.click('.modal__foot [data-act="task-steps-edit"]')
        page.wait_for_timeout(360)
        f3 = page.evaluate("() => ({scope: !!document.querySelector('[data-act=\\\"task-scope\\\"][data-scope=\\\"one\\\"]'), vals: Array.from(document.querySelectorAll('.task-step-row input')).map(x => x.value)})")
        page.click('[data-act="task-step-up"][data-index="1"]')
        page.wait_for_timeout(240)
        f4 = step_vals()
        page.click('[data-act="task-save"]')
        page.wait_for_timeout(400)
        f5 = page.evaluate("""() => { const s = ND.App.getState(); const series = s.tasks.find(x => x.title === '주말 대청소 준비하기');
          const occ = s.occurrences[Object.keys(s.occurrences).find(k => k.indexOf(series.id) === 0)];
          return {modal: !!document.querySelector('.modal'), series: series.steps.map(x => x.text), rec: occ.steps.map(x => x.text + ':' + x.done)}; }""")
        if (f3['scope'] and f3['vals'] == ['방마다 버릴 물건 모으기', '회차만 추가하기'] and f4 == ['회차만 추가하기', '방마다 버릴 물건 모으기']
                and not f5['modal'] and f5['series'] == ['창문 닦을 걸레와 세제 준비하기', '방마다 버릴 물건 모으기']
                and f5['rec'] == ['회차만 추가하기:false', '방마다 버릴 물건 모으기:true']):
            ok('회차 수정 모달(이 일정만): ↑ 위로로 [회차만 추가하기, 방마다…] 저장 · 회차 기록만 바뀌고 원본 2개 그대로')
        else:
            bad('회차만 순서 이상: %s / %s / %s' % (f3, f4, f5))
        open_edit('주말 대청소 준비하기')
        page.click('[data-act="task-scope"][data-scope="series"]')
        page.wait_for_timeout(260)
        page.click('[data-act="task-step-down"][data-index="0"]')
        page.wait_for_timeout(240)
        f6 = step_vals()
        page.click('[data-act="task-save"]')
        page.wait_for_timeout(400)
        f7 = page.evaluate("""() => { const s = ND.App.getState(); const series = s.tasks.find(x => x.title === '주말 대청소 준비하기');
          const occ = s.occurrences[Object.keys(s.occurrences).find(k => k.indexOf(series.id) === 0)];
          const d2 = ND.Logic.addDays(ND.Logic.todayKey(), 1);
          return {series: series.steps.map(x => x.text), rec: occ.steps.map(x => x.text), tomorrow: ND.Logic.tasksForDate(s, d2).find(x => x.isOccurrence).steps.map(x => x.text)}; }""")
        if (f6 == ['방마다 버릴 물건 모으기', '회차만 추가하기'] and f7['series'] == ['방마다 버릴 물건 모으기', '회차만 추가하기']
                and f7['rec'] == ['회차만 추가하기', '방마다 버릴 물건 모으기'] and f7['tomorrow'] == ['방마다 버릴 물건 모으기', '회차만 추가하기']):
            ok('전체 반복 수정: 원본 [방마다…, 회차만 추가하기]로 바뀜 · 오늘 회차 전용 덮어쓰기 유지 · 내일 회차는 새 원본 순서 물려받음')
        else:
            bad('전체 반복 순서 이상: %s / %s' % (f6, f7))

        # ── G. 루틴 팩: 오늘 할 일에서 담기(단계) · 편집 표시 · 카드 합계 · 추가 시 단계 · 기존 팩 호환
        page.evaluate(TASK_SEED, {})
        page.wait_for_timeout(500)
        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"calendar\"]').click()")
        page.wait_for_timeout(320)
        page.evaluate("() => document.querySelector('[data-act=\"task-new\"]').click()")
        page.wait_for_timeout(360)
        page.click('[data-act="my-pack-new"]')
        page.wait_for_timeout(360)
        page.click('[data-act="my-pack-mode"][data-mode="today"]')
        page.wait_for_timeout(360)
        picks = page.evaluate("() => Array.from(document.querySelectorAll('.pack-pick')).map(b => ({title: b.querySelector('.pack-pick__title').innerText.trim(), meta: b.querySelector('.pack-pick__meta').innerText.trim(), id: b.getAttribute('data-id')}))")
        psteps = [x for x in picks if '책상 정리하기' in x['title']]
        pnone = [x for x in picks if '물 1L 마시기' in x['title']]
        if len(picks) >= 2 and psteps and '단계 3개' in psteps[0]['meta'] and pnone and '단계' not in pnone[0]['meta']:
            ok('팩 편집 「오늘 할 일에서 담기」: 단계 있는 할 일 메타에 「· 단계 3개」 · 단계 없는 할 일은 표시 없음')
        else:
            bad('픽커 메타 이상: %s' % picks)
        page.screenshot(path=os.path.join(OUT, '390-pack-today.png'))
        page.click('.pack-pick[data-id="%s"]' % psteps[0]['id'])
        page.wait_for_timeout(260)
        page.click('.pack-pick[data-id="%s"]' % pnone[0]['id'])
        page.wait_for_timeout(260)
        page.click('[data-act="my-pack-mode"][data-mode="manual"]')
        page.wait_for_timeout(360)
        items = page.evaluate("""() => Array.from(document.querySelectorAll('.pack-item')).map(r => {
            const s = r.querySelector('.pack-item__steps');
            return {txt: s ? s.querySelector('.pack-item__steps-txt').innerText : null, none: s ? s.classList.contains('is-none') : null,
              title: r.querySelector('[data-field="packItemTitle"]').value}; })""")
        if (len(items) == 2 and items[0]['title'] == '책상 정리하기' and items[0]['txt'] == '단계 3개 · 책 쌓기 · 먼지 닦기 · 펜 꽂기' and items[0]['none'] is False
                and items[1]['title'] == '물 1L 마시기' and items[1]['txt'] == '단계 없음' and items[1]['none'] is True):
            ok('팩 편집 화면 항목마다 단계 유무: 「단계 3개 · 책 쌓기 · 먼지 닦기 · 펜 꽂기」 / 「단계 없음」')
        else:
            bad('팩 편집 단계 표시 이상: %s' % items)
        page.fill('#pack-name', '아침 준비')
        page.screenshot(path=os.path.join(OUT, '390-pack-edit.png'))
        page.click('[data-act="my-pack-save"]')
        page.wait_for_timeout(420)
        g1 = page.evaluate("""() => { const s = ND.App.getState(); const p = s.routinePacks[0];
          const sec = document.querySelector('.pack-mine-field'); const card = document.querySelector('.my-pack');
          return {modal: document.querySelector('#modal-title') ? document.querySelector('#modal-title').innerText : '', n: s.routinePacks.length,
            items: p ? p.items.map(it => it.title + '=' + it.steps.map(x => x.text + ':' + x.done).join(',')) : [],
            meta: card ? card.querySelector('.pack-btn__meta').innerText.trim() : '', secTxt: sec ? sec.innerText.replace(/\\s+/g, ' ').slice(0, 80) : ''}; }""")
        if (g1['n'] == 1 and g1['items'] == ['책상 정리하기=책 쌓기:false,먼지 닦기:false,펜 꽂기:false', '물 1L 마시기=']
                and g1['meta'] == '모두 추가됨' and g1['modal'] == '새 할 일'):
            ok('팩 저장: 항목 steps 저장(체크 해제·글자 그대로) · 오늘은 둘 다 이미 있어 카드 「모두 추가됨」 · 원래 새 할 일 모달로 복귀')
        else:
            bad('팩 저장 결과 이상: %s' % g1)
        page.screenshot(path=os.path.join(OUT, '390-pack-mine.png'))
        # 내일 날짜로 바꾸면 카드 메타에 항목 수·단계 합계가 보인다
        d2 = page.evaluate("() => ND.Logic.addDays(ND.Logic.todayKey(), 1)")
        page.fill('#t-date', d2)
        page.wait_for_timeout(160)
        page.evaluate("(d) => { ND.App.ui.form.date = d; ND.App.render(); }", d2)
        page.wait_for_timeout(260)
        gmeta = page.evaluate("() => { const c = document.querySelector('.my-pack .pack-btn__meta'); return c ? c.innerText.trim() : ''; }")
        if gmeta == '2종 · 단계 3개 · 책상 정리하기 · 물 1L 마시기':
            ok('팩 카드 메타(아직 추가 안 한 날짜): 「2종 · 단계 3개 · 책상 정리하기 · 물 1L 마시기」')
        else:
            bad('팩 카드 단계 합계 이상: %s' % gmeta)
        page.click('.my-pack__hit')
        page.wait_for_timeout(440)
        g2 = page.evaluate("""(d2) => { const s = ND.App.getState();
          const list = ND.Logic.tasksForDate(s, d2).filter(t => !t.isOccurrence);
          const todayT = s.tasks.find(x => x.title === '책상 정리하기');
          const t2 = list.find(x => x.title === '책상 정리하기');
          const toasts = Array.from(document.querySelectorAll('.toast')).map(x => x.innerText.replace(/\\n/g, ' ').trim());
          return {n: list.length, items: list.map(t => t.title + '=' + t.steps.map(x => x.text + ':' + x.done).join(',')).sort(),
            freshIds: t2 ? t2.steps.every(x => todayT.steps.every(y => y.id !== x.id)) : null,
            toast: toasts.some(x => x.indexOf('「아침 준비」 2개를 추가했어요') >= 0)}; }""", d2)
        if (g2['n'] == 2 and g2['items'] == ['물 1L 마시기=', '책상 정리하기=책 쌓기:false,먼지 닦기:false,펜 꽂기:false'] and g2['freshIds'] and g2['toast']):
            ok('내일 날짜로 팩 원탭 추가: 「책상 정리하기」에 단계 3개(모두 미체크·오늘 할 일과 다른 새 id) · 단계 없는 항목은 빈 단계 · 토스트 「2개를 추가했어요」')
        else:
            bad('팩 추가 결과 이상: %s' % g2)
        # 편집 다시 열기 → 단계 표시 유지
        page.click('.my-pack:nth-child(1) [data-act="my-pack-edit"]')
        page.wait_for_timeout(360)
        g3 = page.evaluate("() => Array.from(document.querySelectorAll('.pack-item__steps-txt')).map(x => x.innerText)")
        if g3 == ['단계 3개 · 책 쌓기 · 먼지 닦기 · 펜 꽂기', '단계 없음']:
            ok('팩 편집 다시 열기: 단계 표시 그대로 유지')
        else:
            bad('팩 재편집 표시 이상: %s' % g3)
        close_modal()
        close_modal()

        # 기존 단계 없는 팩 호환 (Storage.validate 경유로 추가)
        leg = page.evaluate("""() => { const s = ND.App.getState(); const raw = JSON.parse(JSON.stringify(s));
          raw.routinePacks.push({id: 'rpk_legacy', name: '옛 팩', items: [{title: '옛 항목 하나', category: 'etc', priority: 'normal'}, {title: '옛 항목 둘', category: 'health', priority: 'important'}]});
          const v = ND.Storage.validate(raw); ND.Storage.save(v.state); ND.App.setState(v.state);
          const p = v.state.routinePacks.find(x => x.id === 'rpk_legacy');
          return {warns: v.warnings, steps: p ? p.items.map(it => it.steps.length) : null, n: v.state.routinePacks.length}; }""")
        page.wait_for_timeout(260)
        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"calendar\"]').click()")
        page.wait_for_timeout(320)
        page.evaluate("() => document.querySelector('[data-act=\"task-new\"]').click()")
        page.wait_for_timeout(360)
        page.click('.my-pack:nth-child(2) [data-act="my-pack-edit"]')
        page.wait_for_timeout(360)
        g4 = page.evaluate("() => Array.from(document.querySelectorAll('.pack-item__steps')).map(x => ({txt: x.querySelector('.pack-item__steps-txt').innerText, none: x.classList.contains('is-none')}))")
        if leg['warns'] == [] and leg['steps'] == [0, 0] and g4 == [{'txt': '단계 없음', 'none': True}, {'txt': '단계 없음', 'none': True}]:
            ok('단계 없는 기존 팩 호환: validate 경고 0 · 항목 steps [] · 편집 화면 「단계 없음」 2개')
        else:
            bad('기존 팩 편집 표시 이상: %s / %s' % (leg, g4))
        close_modal()
        d3 = page.evaluate("() => ND.Logic.addDays(ND.Logic.todayKey(), 2)")
        page.fill('#t-date', d3)
        page.wait_for_timeout(160)
        page.click('.my-pack:nth-child(2) .my-pack__hit')
        page.wait_for_timeout(440)
        g5 = page.evaluate("""(d3) => { const s = ND.App.getState(); const list = ND.Logic.tasksForDate(s, d3).filter(t => !t.isOccurrence);
          return {n: list.length, steps: list.map(t => t.title + '=' + t.steps.length).sort()}; }""", d3)
        if g5 == {'n': 2, 'steps': ['옛 항목 둘=0', '옛 항목 하나=0']}:
            ok('단계 없는 기존 팩 추가: 빈 단계 할 일 2개 정상 생성')
        else:
            bad('기존 팩 추가 이상: %s' % g5)
        close_modal()

        # ── H. 구세이브(steps·팩 steps 없음) 새로고침 마이그레이션 화면
        page.evaluate("""() => { const s = ND.createState(); s.onboarded = true; s.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
          const t = ND.Logic.todayKey();
          s.tasks.push({id: 't_old1', title: '옛날 할 일', date: t, time: null, priority: 'normal', category: 'etc', memo: '', done: false,
            doneAt: null, notify: false, createdAt: '2026-12-01T00:00:00.000Z', updatedAt: '2026-12-01T00:00:00.000Z', repeat: null, seriesId: null, isSeries: false});
          s.routinePacks.push({id: 'rpk_old1', name: '옛 팩', items: [{title: '옛 항목 A', category: 'etc', priority: 'normal'}, {title: '옛 항목 B', category: 'etc', priority: 'normal'}]});
          localStorage.setItem(ND.APP.storageKey, JSON.stringify(s));
        }""")
        page.reload(wait_until='networkidle')
        page.wait_for_timeout(600)
        hm = page.evaluate("""() => { const s = ND.App.getState(); const t = s.tasks.find(x => x.title === '옛날 할 일'); const p = s.routinePacks.find(x => x.id === 'rpk_old1');
          const toasts = Array.from(document.querySelectorAll('.toast')).map(x => x.innerText.trim());
          const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(x => x.querySelector('.task-title').innerText === '옛날 할 일');
          return {steps: t.steps, packSteps: p.items.map(it => it.steps), ver: ND.APP.version, chip: !!(r && r.querySelector('.task-steps-chip')),
            warns: toasts.filter(x => x.indexOf('정리') >= 0 || x.indexOf('복구') >= 0)}; }""")
        if hm['steps'] == [] and hm['packSteps'] == [[], []] and hm['ver'] == '1.36.0' and hm['chip'] is False and hm['warns'] == []:
            ok('구세이브(할 일·팩 steps 없음) 새로고침: 할 일 steps [] · 팩 항목 steps [] · 칩 없음 · 경고 토스트 0')
        else:
            bad('구세이브 화면 마이그레이션 이상: %s' % hm)
        open_edit('옛날 할 일')
        hm2 = page.evaluate("() => ({count: document.querySelector('.task-steps__count').innerText.trim(), empty: document.querySelector('.task-steps__empty').innerText.replace(/\\s+/g, ' ').trim(), moves: document.querySelectorAll('.task-step-move').length})")
        if hm2 == {'count': '0/10', 'empty': '아직 단계가 없어요. 필요할 때만 나눠도 괜찮아요.', 'moves': 0}:
            ok('구세이브 할 일 수정 모달: 0/10 · 빈 안내 · 순서 버튼 0개')
        else:
            bad('구세이브 수정 모달 이상: %s' % hm2)
        close_modal()

        # ── I. 경계값(10단계·긴 글자·팩 단계) + 390·320 넘침 0·고아 줄 0·44px
        print('· 4. 디테일 (390×320 경계값 · 넘침 0 · 고아 줄 0 · 44px)')
        page.evaluate("""() => {
          const st = ND.createState(); st.onboarded = true;
          st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
          st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
          const t = ND.Logic.todayKey();
          const steps = [
            {id: 'g1', text: '아주 긴 단계 제목을 여러 낱말로 이어서 두 줄 이상으로 자연스럽게 줄바꿈되는지 확인하는 단계', done: true},
            {id: 'g2', text: '둘째 단계', done: false}, {id: 'g3', text: '셋째 단계', done: true}, {id: 'g4', text: '넷째 단계', done: false},
            {id: 'g5', text: '다섯째 단계', done: false}, {id: 'g6', text: '여섯째 단계', done: true}, {id: 'g7', text: '일곱째 단계', done: false},
            {id: 'g8', text: '여덟째 단계', done: false}, {id: 'g9', text: '아홉째 단계', done: true}, {id: 'g10', text: '열째 단계까지 꽉 채운 경우', done: false}
          ];
          ND.Logic.saveTask(st, {title: '열 단계 긴 준비 목록 확인하기', date: t, time: '09:30', priority: 'hard', category: 'home', steps: steps});
          ND.Logic.saveTask(st, {title: '단계 없는 할 일도 함께 보기', date: t, priority: 'important', category: 'health', steps: [
            {id: 'p1', text: '팩 단계 하나', done: false}, {id: 'p2', text: '팩 단계 둘', done: false}, {id: 'p3', text: '팩 단계 셋', done: false}]});
          ND.Logic.saveRoutinePack(st, {name: '단계 담은 팩', items: [
            {title: '열 단계 긴 준비 목록 확인하기', category: 'home', priority: 'hard', steps: steps},
            {title: '단계 없는 할 일도 함께 보기', category: 'health', priority: 'important', steps: [{id: 'p1', text: '팩 단계 하나', done: false}, {id: 'p2', text: '팩 단계 둘', done: false}]}
          ]});
          ND.Storage.save(st); ND.App.setState(st);
          const h = document.querySelector('.nav-item[data-tab="home"]'); if (h) h.click();
        }""")
        page.wait_for_timeout(500)
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.wait_for_timeout(340)
            page.evaluate("() => { const s = document.querySelector('.section-head'); if (s) s.scrollIntoView(); }")
            page.wait_for_timeout(180)
            c0 = page.evaluate(CLIP_CHECK)
            la0 = page.evaluate(LINE_ANALYZE, '#screen')
            if c0['sw'] <= c0['cw'] + 1 and not c0['over'] and not la0['orphans'] and not la0['mids']:
                ok('%d×%d 홈(10단계·긴 제목) 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0' % (w, h))
            else:
                bad('%d×%d 홈 레이아웃 이상: %s %s %s' % (w, h, c0, la0['orphans'][:2], la0['mids'][:2]))
            # 수정 모달(10단계 · 순서 버튼)
            page.evaluate("""() => { const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(x => x.querySelector('.task-title').innerText === '열 단계 긴 준비 목록 확인하기'); r.querySelector('.task-main').click(); }""")
            page.wait_for_timeout(380)
            m1 = page.evaluate(CLIP_CHECK)
            la1 = page.evaluate(LINE_ANALYZE, '.modal')
            mg = page.evaluate("""() => { const m = document.querySelector('.modal');
              const rows = Array.from(m.querySelectorAll('.task-step-row'));
              const R = e => { const b = e.getBoundingClientRect(); return {l: Math.round(b.left), r: Math.round(b.right), t: Math.round(b.top), b: Math.round(b.bottom), w: Math.round(b.width), h: Math.round(b.height)}; };
              const moves = Array.from(m.querySelectorAll('.task-step-move')).map(b => R(b));
              const rowR = rows.map(R);
              const inside = Array.from(m.querySelectorAll('.task-step-move')).every(b => { const r = R(b), row = R(b.closest('.task-step-row')); return r.l >= row.l - 1 && r.r <= row.r + 1 && r.t >= row.t - 1 && r.b <= row.b + 1; });
              const inp = R(rows[0].querySelector('input'));
              const overlap = rows.some(r => { const i = R(r.querySelector('input')), d = R(r.querySelector('.task-step-row__del')); return i.r > d.l + 1; });
              return {rows: rows.length, moves: moves.length, minW: Math.min(...moves.map(x => x.w)), minH: Math.min(...moves.map(x => x.h)),
                inside, overlap, inpW: inp.w, rowH: rowR[0].h,
                firstUpDis: m.querySelector('[data-act="task-step-up"][data-index="0"]').disabled,
                lastDnDis: m.querySelector('[data-act="task-step-down"][data-index="9"]').disabled,
                count: m.querySelector('.task-steps__count').innerText.trim()}; }""")
            if m1['sw'] <= m1['cw'] + 1 and not m1['over'] and not la1['orphans'] and not la1['mids']:
                ok('%d×%d 수정 모달(10단계 · 순서 버튼) 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 (텍스트 블록 %d)' % (w, h, la1['blocks']))
            else:
                bad('%d×%d 수정 모달 레이아웃 이상: %s %s %s' % (w, h, m1, la1['orphans'][:2], la1['mids'][:2]))
            if (mg['rows'] == 10 and mg['moves'] == 20 and mg['minW'] >= 44 and mg['minH'] >= 44 and mg['inside'] and mg['overlap'] == 0
                    and mg['inpW'] >= 100 and mg['firstUpDis'] and mg['lastDnDis'] and mg['count'] == '10/10'):
                ok('%d×%d 수정 모달: 10행 · 순서 버튼 20개(처음 위로·마지막 아래로 비활성) %d×%d 이상 · 행 안에 들어옴 · 입력 폭 %dpx·겹침 0 · 10/10' % (w, h, mg['minW'], mg['minH'], mg['inpW']))
            else:
                bad('%d×%d 수정 모달 순서 버튼 배치 이상: %s' % (w, h, mg))
            page.screenshot(path=os.path.join(OUT, '%d-modal-10steps.png' % w))
            page.click('.modal__head [data-act="modal-close"]')
            page.wait_for_timeout(280)
            # 시트(10단계 · 휴지통 · 입력줄)
            page.evaluate("""() => { const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(x => x.querySelector('.task-title').innerText === '열 단계 긴 준비 목록 확인하기'); r.querySelector('.task-steps-chip').click(); }""")
            page.wait_for_timeout(380)
            s1 = page.evaluate(CLIP_CHECK)
            la2 = page.evaluate(LINE_ANALYZE, '.modal')
            sg = page.evaluate("""() => { const m = document.querySelector('.modal');
              const lines = Array.from(m.querySelectorAll('.step-line'));
              const R = e => { const b = e.getBoundingClientRect(); return {l: Math.round(b.left), r: Math.round(b.right), t: Math.round(b.top), b: Math.round(b.bottom), w: Math.round(b.width), h: Math.round(b.height)}; };
              const rows = lines.map(l => l.querySelector('.step-row'));
              const rems = lines.map(l => l.querySelector('.step-remove'));
              const addInp = m.querySelector('[data-field="sheetStepDraft"]'), addBtn = m.querySelector('[data-act="step-add"]');
              const inside = lines.every(l => { const s = R(l.querySelector('.step-row')), x = R(l.querySelector('.step-remove')); return s.r <= x.l + 1 && x.r <= R(m).r && x.w >= 44 && x.h >= 44; });
              return {count: m.querySelector('.steps-sheet__count').innerText.replace(/\\s+/g, ''), lines: lines.length, inside,
                rowMinH: Math.min(...rows.map(r => Math.round(r.getBoundingClientRect().height))),
                addInpH: Math.round(addInp.getBoundingClientRect().height), addBtnH: Math.round(addBtn.getBoundingClientRect().height),
                scrollable: (() => { const b = m.querySelector('.modal__body'); return b.scrollHeight > b.clientHeight; })()}; }""")
            if s1['sw'] <= s1['cw'] + 1 and not s1['over'] and not la2['orphans'] and not la2['mids']:
                ok('%d×%d 체크 시트(10단계 · 휴지통 · 입력줄) 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0' % (w, h))
            else:
                bad('%d×%d 시트 레이아웃 이상: %s %s %s' % (w, h, s1, la2['orphans'][:2], la2['mids'][:2]))
            if sg['count'] == '4/10' and sg['lines'] == 10 and sg['inside'] and sg['rowMinH'] >= 44 and sg['addInpH'] >= 44 and sg['addBtnH'] >= 44:
                ok('%d×%d 체크 시트: 4/10 · 10줄 · 휴지통 44px 이상이 행 오른쪽 밖 · 체크 줄 높이 %dpx 이상 · 입력줄 %dpx/%dpx' % (w, h, sg['rowMinH'], sg['addInpH'], sg['addBtnH']))
            else:
                bad('%d×%d 시트 배치 이상: %s' % (w, h, sg))
            page.screenshot(path=os.path.join(OUT, '%d-sheet-10steps.png' % w))
            page.click('.modal__head [data-act="modal-close"]')
            page.wait_for_timeout(260)
            # 팩 편집(단계 표시)
            page.evaluate("() => document.querySelector('.nav-item[data-tab=\"calendar\"]').click()")
            page.wait_for_timeout(320)
            page.evaluate("() => document.querySelector('[data-act=\"task-new\"]').click()")
            page.wait_for_timeout(360)
            page.click('.my-pack:nth-child(1) [data-act="my-pack-edit"]')
            page.wait_for_timeout(380)
            p1 = page.evaluate(CLIP_CHECK)
            la3 = page.evaluate(LINE_ANALYZE, '.modal')
            pg = page.evaluate("""() => { const m = document.querySelector('.modal');
              const R = e => { const b = e.getBoundingClientRect(); return {l: Math.round(b.left), r: Math.round(b.right), w: Math.round(b.width), h: Math.round(b.height)}; };
              const rows = Array.from(m.querySelectorAll('.pack-item'));
              return {rows: rows.length, stepsTxt: rows.map(r => r.querySelector('.pack-item__steps-txt').innerText),
                inside: rows.every(r => { const a = R(r), s = R(r.querySelector('.pack-item__steps')); return s.l >= a.l - 1 && s.r <= a.r + 1; }),
                ell: rows.map(r => { const t = r.querySelector('.pack-item__steps-txt'); return t.scrollWidth > t.clientWidth + 1; }) }; }""")
            if p1['sw'] <= p1['cw'] + 1 and not p1['over'] and not la3['orphans'] and not la3['mids']:
                ok('%d×%d 루틴 팩 편집(단계 표시) 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0' % (w, h))
            else:
                bad('%d×%d 팩 편집 레이아웃 이상: %s %s %s' % (w, h, p1, la3['orphans'][:2], la3['mids'][:2]))
            if pg['rows'] == 2 and pg['inside'] and pg['stepsTxt'][0].startswith('단계 10개 · ') and pg['stepsTxt'][1] == '단계 2개 · 팩 단계 하나 · 팩 단계 둘':
                ok('%d×%d 팩 편집: 「%s…」 · 「%s」 한 줄 안(긴 글은 말줄임) · 항목 밖으로 안 나감' % (w, h, pg['stepsTxt'][0][:16], pg['stepsTxt'][1]))
            else:
                bad('%d×%d 팩 편집 단계 표시 이상: %s' % (w, h, pg))
            page.screenshot(path=os.path.join(OUT, '%d-pack-edit.png' % w))
            close_modal()
            close_modal()

        page.set_viewport_size({'width': 390, 'height': 844})

        if not errs and not perrs and not failed:
            ok('콘솔 오류 0 · 페이지 오류 0 · 실패한 요청 0')
        else:
            bad('오류 발생: 콘솔 %s · 페이지 %s · 요청 %s' % (errs[:3], perrs[:3], failed[:3]))
        ctx.close()
        b.close()
    httpd.shutdown()


# ── 5. dist 단일 파일 ──────────────────────────────────────────────────────
def dist_checks():
    print('· 5. dist 단일 파일 (assets 없이)')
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
        info = page.evaluate("""() => {
          const st = ND.createState(); st.onboarded = true; st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
          const t = ND.Logic.todayKey();
          ND.Logic.saveTask(st, {title: '단일 파일 단계 할 일', date: t, priority: 'normal', category: 'home', steps: [
            {id: 'd1', text: '단일 단계 하나', done: false}, {id: 'd2', text: '단일 단계 둘', done: true}
          ]});
          ND.Logic.saveTask(st, {title: '단일 파일 빈 할 일', date: t, priority: 'normal', category: 'health'});
          ND.Storage.save(st); ND.App.setState(st);
          const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(x => x.querySelector('.task-title').innerText === '단일 파일 단계 할 일');
          return {ver: ND.APP.version, chip: r ? r.querySelector('.task-steps-chip').innerText.replace(/\\s+/g, '') : null,
            xp: st.progress.xp, imgN: document.querySelectorAll('img').length};
        }""")
        # 순서 바꾸기 (수정 모달)
        page.evaluate("""() => { const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(x => x.querySelector('.task-title').innerText === '단일 파일 단계 할 일'); r.querySelector('.task-main').click(); }""")
        page.wait_for_timeout(360)
        page.click('[data-act="task-step-up"][data-index="1"]')
        page.wait_for_timeout(240)
        reordered = page.evaluate("() => Array.from(document.querySelectorAll('.task-step-row input')).map(x => x.value)")
        page.click('[data-act="task-save"]')
        page.wait_for_timeout(400)
        saved = page.evaluate("() => ND.App.getState().tasks.find(x => x.title === '단일 파일 단계 할 일').steps.map(x => x.text + ':' + x.done)")
        # 시트 추가·빼기
        page.evaluate("""() => { const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(x => x.querySelector('.task-title').innerText === '단일 파일 단계 할 일'); r.querySelector('.task-steps-chip').click(); }""")
        page.wait_for_timeout(360)
        page.fill('[data-field="sheetStepDraft"]', '시트에서 추가')
        page.press('[data-field="sheetStepDraft"]', 'Enter')
        page.wait_for_timeout(400)
        added = page.evaluate("() => ({count: document.querySelector('.steps-sheet__count').innerText.replace(/\\s+/g, ''), n: ND.App.getState().tasks.find(x => x.title === '단일 파일 단계 할 일').steps.length})")
        page.click('.step-remove >> nth=0')
        page.wait_for_timeout(400)
        removed = page.evaluate("() => ({count: document.querySelector('.steps-sheet__count').innerText.replace(/\\s+/g, ''), texts: ND.App.getState().tasks.find(x => x.title === '단일 파일 단계 할 일').steps.map(x => x.text)})")
        page.click('.modal__head [data-act="modal-close"]')
        page.wait_for_timeout(260)
        # 팩: 오늘 할 일에서 담기 → 저장 → 내일 추가
        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"calendar\"]').click()")
        page.wait_for_timeout(320)
        page.evaluate("() => document.querySelector('[data-act=\"task-new\"]').click()")
        page.wait_for_timeout(360)
        page.click('[data-act="my-pack-new"]')
        page.wait_for_timeout(320)
        page.click('[data-act="my-pack-mode"][data-mode="today"]')
        page.wait_for_timeout(360)
        picks = page.evaluate("() => Array.from(document.querySelectorAll('.pack-pick')).map(b => ({id: b.getAttribute('data-id'), title: b.querySelector('.pack-pick__title').innerText.trim(), meta: b.querySelector('.pack-pick__meta').innerText.trim()}))")
        for pk in picks:
            if '단일 파일 단계 할 일' in pk['title'] or '단일 파일 빈 할 일' in pk['title']:
                page.click('.pack-pick[data-id="%s"]' % pk['id'])
                page.wait_for_timeout(220)
        page.click('[data-act="my-pack-mode"][data-mode="manual"]')
        page.wait_for_timeout(320)
        pedit = page.evaluate("() => Array.from(document.querySelectorAll('.pack-item__steps-txt')).map(x => x.innerText)")
        page.fill('#pack-name', '단일 파일 팩')
        page.click('[data-act="my-pack-save"]')
        page.wait_for_timeout(420)
        d2 = page.evaluate("() => ND.Logic.addDays(ND.Logic.todayKey(), 1)")
        page.fill('#t-date', d2)
        page.wait_for_timeout(160)
        page.click('.my-pack__hit')
        page.wait_for_timeout(460)
        packres = page.evaluate("""(d2) => { const s = ND.App.getState(); const list = ND.Logic.tasksForDate(s, d2);
          const p = s.routinePacks[0];
          return {packSteps: p.items.map(it => it.title + '=' + it.steps.map(x => x.text + ':' + x.done).join(',')),
            tasks: list.map(t => t.title + '=' + t.steps.map(x => x.text + ':' + x.done).join(',')).sort()}; }""", d2)
        if (info['ver'] == '1.36.0' and info['chip'] == '1/2' and reordered == ['단일 단계 둘', '단일 단계 하나']
                and saved == ['단일 단계 둘:true', '단일 단계 하나:false']
                and added == {'count': '1/3', 'n': 3} and removed == {'count': '0/2', 'texts': ['단일 단계 하나', '시트에서 추가']}
                and any('단계 2개' in x for x in pedit) and any('단계 없음' in x for x in pedit)
                and packres['packSteps'] == ['단일 파일 단계 할 일=단일 단계 하나:false,시트에서 추가:false', '단일 파일 빈 할 일=']
                and packres['tasks'] == ['단일 파일 단계 할 일=단일 단계 하나:false,시트에서 추가:false', '단일 파일 빈 할 일=']
                and not derr and not dfail):
            ok('dist 단일 파일: 버전 1.36.0 · 순서 바꾸기 저장 · 시트 추가(1/3)/빼기(0/2) · 팩에 단계 담기(편집 표시) → 내일 추가 시 단계 2개 들어감 · 오류 0 (assets 없이)')
        else:
            bad('dist 단일 파일 이상: %s / %s / %s / %s / %s / %s / err %s %s' % (info, reordered, saved, added, removed, (pedit, packres), derr[:2], dfail[:2]))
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
    print('1.16.0 하위 체크리스트 2차 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
