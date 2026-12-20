#!/usr/bin/env python3
"""NOAH Daily 1.15.0 신규 검증: 할 일 하위 체크리스트 (단계 나눠 체크).
  1.18.0에 맞춰 버전·캐시·팩 단계 처리·Enter 가드 단언을 갱신했습니다(기능 내용은 1.15.0 그대로).

확인 항목
  · 정적: 버전 1.22.0 · sw 캐시 noah-daily-v1.22.0-1 · data(단계 상수 2개) ·
    logic(stepText·copySteps·cleanSteps·stepStats·addTaskStep·updateTaskStep·removeTaskStep·taskSteps·toggleTaskStep) ·
    storage(sanitizeSteps·steps 정리·회차 steps) · app(taskStepsFieldHtml·modalSteps·task-steps-chip·task-steps-open·task-step-add·task-step-remove·step-toggle·task-steps-edit) ·
    css(1.15.0 블록) · docs/v1.15.0.md·docs/v1.15.0-references.md·README · dist 1.18.0/data URI 93/용량
  · 로직: 저장·정리(공백·60자·빈 글자·id 재발급·최대 10개) · 편집(넘기면 교체·안 넘기면 유지) ·
    단계 CRUD(addTaskStep/updateTaskStep/removeTaskStep) · stepStats(0/부분/전부) ·
    toggleTaskStep(토글 저장·XP/별/누적 별/원장/업적 변화 0·다 10개 체크해도 할 일 완료 아님) ·
    할 일 완료 시 보상은 그대로(+10 XP 등)·단계 유지·완료 후 단계 토글도 XP 변화 0 ·
    반복 회차(원본 물려받기·회차만 덮어쓰기·원본 유지·회차 수정 scope one/series·회차 완료·미루기·날짜 변경에 단계 유지) ·
    루틴 팩(팩 항목에 steps 없음·추천/내 팩 추가 시 빈 배열) ·
    구세이브 마이그레이션(경고 0) · Storage.validate 정리(과다 개수·빈 글자·중복/빠진 id·비배열·회차 steps) · JSON 왕복
  · 화면(390×844 · 320×568): 목록 행 진행 칩(☑ 1/3 · 2/2 강조 · 메타 줄 안 · aria) · 새 할 일 모달 「단계 나누기(선택)」 0/10 ·
    입력줄+추가·Enter 추가 · 최대 10개 안내 · 빼기(입력값 유지) · 글자 고치기/빈 글자 정리/긴 글자 60자 ·
    저장 → 목록 칩 0/8 · 칩 → 단계 체크 시트(진행 막대·rows·aria-checked·안내) · 토글 즉시 저장 · XP/별/원장 변화 0 ·
    모두 체크 → 3/3 강조·토스트·자동 완료 아님 · 완료 → 정상 보상·단계 유지 · 완료 후 토글 · 수정 모달(단계 값·완료 표시·수정·빼기·추가) ·
    시트 「할 일 수정」 · 반복 회차 물려받기/회차만 덮어쓰기/전체 반복 수정 · 캘린더 상세(단계 칩·행 칩) · 기록 카드(단계 N/M) ·
    완료 숨기기·정렬·빠른 추가 유지 · 구세이브(routinePacks·steps 없음) 마이그레이션 화면 · 14px/320 넘침 0·고아 줄 0·단어 중간 줄바꿈 0 ·
    터치 영역 44px·겹침 0 · 콘솔/페이지/요청 오류 0
  · dist 단일 파일(assets 없이): 1.18.0 실행 · 칩 → 시트 토글 → 새 할 일에 단계 추가 저장 (오류 0)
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
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v1150test')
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


# ── 시드: 오늘 할 일 3개(단계 있는 할 일 2개 · 반복 1개) ─────────────────────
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
  ND.Storage.save(st); ND.App.setState(st); window.__st = st;
  const h = document.querySelector('.nav-item[data-tab="home"]'); if (h) h.click();
}"""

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
      el.getAttribute('role') === 'button' || el.getAttribute('role') === 'checkbox';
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
    /* 입력칸과 한 줄 말줄임(ellipsis)은 여러 줄 검사에서 제외 */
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
    print('· 1. 정적 (버전·상수·코드·문서·dist)')
    data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    logic = open(os.path.join(ROOT, 'js', 'logic.js'), encoding='utf-8').read()
    storage = open(os.path.join(ROOT, 'js', 'storage.js'), encoding='utf-8').read()
    app = open(os.path.join(ROOT, 'js', 'app.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'css', 'style.css'), encoding='utf-8').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    dist_path = os.path.join(ROOT, 'dist', 'noah-daily.html')
    dist = open(dist_path, encoding='utf-8').read()

    if "version: '1.22.0'" in data:
        ok('앱 버전 1.22.0')
    else:
        bad('data.js 버전이 1.22.0이 아님')
    if 'ND.TASK_STEPS_MAX = 10;' in data and 'ND.TASK_STEP_TEXT_MAX = 60;' in data:
        ok('data.js 단계 상수: ND.TASK_STEPS_MAX = 10 · ND.TASK_STEP_TEXT_MAX = 60')
    else:
        bad('data.js 단계 상수 누락')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.22.0-1':
        ok('서비스워커 캐시 noah-daily-v1.22.0-1')
    else:
        bad('서비스워커 캐시 이상: %s' % (m.group(1) if m else '없음'))
    if './js/app.js' in sw and './js/sharecard.js' in sw and './css/style.css' in sw:
        ok('sw.js SHELL 유지 (app·sharecard·style 포함)')
    else:
        bad('sw.js SHELL 누락')

    need_logic = ['stepText: function', 'copySteps: function', 'cleanSteps: function', 'stepStats: function',
                  'addTaskStep: function', 'updateTaskStep: function', 'removeTaskStep: function',
                  'taskSteps: function', 'toggleTaskStep: function', 'steps: Logic.cleanSteps(t.steps)',
                  'steps: Logic.cleanSteps((rec && Array.isArray(rec.steps)) ? rec.steps : s.steps)',
                  'stepTotal: stepTotal', 'stepDone: stepDone']
    miss = [n for n in need_logic if n not in logic]
    if not miss:
        ok('logic.js: 단계 함수 9종 · tasksForDate steps · dayInfo stepTotal/stepDone')
    else:
        bad('logic.js 누락: %s' % ', '.join(miss))
    if ("'단계는 최대 ' + ND.TASK_STEPS_MAX + '개까지 나눌 수 있어요.'" in logic
            and "'단계 내용을 적어 주세요.'" in logic):
        ok('logic.js 단계 한도/빈 글자 안내 문구')
    else:
        bad('logic.js 안내 문구 누락')

    need_storage = ['function sanitizeSteps', 'steps: sanitizeSteps(t.steps)', 'Array.isArray(o.steps) ? sanitizeSteps(o.steps) : null',
                    '단계가 많은 할 일 1건은', '빈 단계 ', '빠지거나 겹친 단계 id ']
    miss = [n for n in need_storage if n not in storage]
    if not miss:
        ok('storage.js: sanitizeSteps · 할 일/회차 steps 정리 · 경고')
    else:
        bad('storage.js 누락: %s' % ', '.join(miss))

    need_app = ['taskStepsFieldHtml', 'function modalSteps', "m.type === 'steps'", 'task-steps-chip', "data-act=\"task-steps-open\"",
                "'task-steps-open': function", "'task-steps-edit': function", "'task-step-add': function",
                "'task-step-remove': function", "'step-toggle': function", "if (k === 'stepText')", "if (k === 'stepDraft')",
                'data-act="step-toggle"', "data-act=\"task-step-add\"", "단계 나누기<span class=\"task-steps__opt\">(선택)</span>",
                '단계 나누기', 'f.steps', "ef === 'stepDraft'", "ef === 'sheetStepDraft'",
                "closest('button, a, input, select, textarea')"]
    miss = [n for n in need_app if n not in app]
    if not miss:
        ok('app.js: 단계 입력 영역·체크 시트·액션 5종·Enter 추가·role=button 가드')
    else:
        bad('app.js 누락: %s' % ', '.join(miss))
    if "steps: f.steps," in app:
        ok('app.js: 저장 시 폼의 steps 전달')
    else:
        bad('app.js: task-save 에 steps 전달 없음')

    need_css = ['1.15.0: 할 일 하위 체크리스트', '.task-steps-chip', '.task-steps__head', '.task-step-row', '.task-step-add',
                '.steps-sheet', '.step-row', '.steps-sheet__note', '.task-main:focus-visible']
    miss = [n for n in need_css if n not in css]
    if not miss:
        ok('style.css: 1.15.0 블록(진행 칩·단계 행·입력줄·체크 시트·320 보정)')
    else:
        bad('style.css 누락: %s' % ', '.join(miss))

    for fn, min_kb, label in (('v1.15.0.md', 5.0, 'docs/v1.15.0.md'), ('v1.15.0-references.md', 1.0, 'docs/v1.15.0-references.md')):
        p = os.path.join(ROOT, 'docs', fn)
        if os.path.exists(p) and os.path.getsize(p) >= min_kb * 1024:
            ok('%s 문서 존재 (%.1fKB)' % (label, os.path.getsize(p) / 1024))
        else:
            bad('%s 없음/너무 짧음' % label)
    if ('1.18.0' in readme and 'docs/v1.15.0.md' in readme and '단계 나누기' in readme and 'v1.15.0-references.md' in readme):
        ok('README.md: 1.18.0·하위 체크리스트·docs 링크(변경 설명·레퍼런스) 반영')
    else:
        bad('README.md 1.18.0 반영 부족')
    if ("version: '1.22.0'" in dist and 'toggleTaskStep' in dist and 'modalSteps' in dist and 'task-steps-chip' in dist
            and 'step-toggle' in dist and 'task-steps' in dist and 'sanitizeSteps' in dist):
        ok('dist 단일 파일 1.19.0: 하위 체크리스트 코드·스타일 포함')
    else:
        bad('dist 에 1.22.0 하위 체크리스트가 없음')
    dkb = os.path.getsize(dist_path) / 1024
    duri = len(re.findall(r'data:image/(?:webp|png|jpeg);base64,', dist))
    if duri == 93 and 2596.0 < dkb < 3000:
        ok('dist: %.1fKB (1.14.0 2,625.9KB 대비 %+.1fKB) · data URI %d개(그림 자산 그대로) · 3,000KB 미만' % (dkb, dkb - 2625.9, duri))
    else:
        bad('dist 용량/데이터URI 이상: %.1fKB · %d개' % (dkb, duri))


# ── 2. 로직 검증 ────────────────────────────────────────────────────────────
LOGIC_JS = r"""() => {
  const out = {};
  const L = ND.Logic;
  function base() { const s = ND.createState(); s.onboarded = true; return s; }
  const T = L.todayKey();
  const D2 = L.addDays(T, 1);

  out.limits = [ND.TASK_STEPS_MAX, ND.TASK_STEP_TEXT_MAX];
  const fresh = base();
  L.saveTask(fresh, { title: '기본', date: T, priority: 'normal', category: 'etc' });
  out.freshSteps = fresh.tasks[0].steps;

  /* 저장: 정리(공백·60자·빈 글자·비객체·id 재발급) */
  const s = base();
  const r1 = L.saveTask(s, { title: '단계 정리', date: T, priority: 'important', category: 'home', steps: [
    { text: '  첫  단계  ', done: false },
    { text: '둘째 단계', done: true, id: 'st_x' },
    { text: '   ', done: false },
    null,
    { text: '가'.repeat(80) },
    { text: '다섯째', done: true, id: 'st_x' }
  ] });
  out.r1 = { ok: r1.ok, n: r1.task.steps.length, texts: r1.task.steps.map(x => x.text.slice(0, 8)), lens: r1.task.steps.map(x => x.text.length),
    dones: r1.task.steps.map(x => x.done), ids: r1.task.steps.map(x => x.id),
    allPrefix: r1.task.steps.every(x => x.id.indexOf('st_') === 0),
    uniq: new Set(r1.task.steps.map(x => x.id)).size === r1.task.steps.length };

  /* 최대 10개: 12개 넘기면 10개만 */
  const many = (n) => Array.from({length: n}, (_, i) => ({ id: 's' + i, text: '단계 ' + (i + 1), done: false }));
  const r12 = L.saveTask(s, { title: '열둘', date: T, priority: 'normal', category: 'etc', steps: many(12) });
  out.max = { n: r12.task.steps.length, last: r12.task.steps[9].text };

  /* 편집: steps 넘기면 교체 · 안 넘기면 유지 */
  const tid = r1.task.id;
  L.saveTask(s, { id: tid, title: '단계 정리', date: T, priority: 'important', category: 'home', steps: [
    { id: 'st_1', text: '새 글', done: false }, { id: 'st_2', text: '둘', done: true }
  ] });
  const afterReplace = L.findTask(s, tid).steps.map(x => x.text + ':' + x.done);
  L.saveTask(s, { id: tid, title: '단계 정리 수정', date: T, priority: 'important', category: 'home' });
  const afterNoSteps = L.findTask(s, tid).steps.map(x => x.text + ':' + x.done);
  out.edit = { replace: afterReplace, kept: afterNoSteps, title: L.findTask(s, tid).title };

  /* 단계 CRUD */
  const st0 = [{ id: 'a', text: '하나', done: false }];
  const addOk = L.addTaskStep(st0, '  둘   째 ');
  const addEmpty = L.addTaskStep(st0, '   ');
  const addLong = L.addTaskStep(st0, '나'.repeat(90));
  const addMax = L.addTaskStep(many(10), '열한째');
  const updOk = L.updateTaskStep(addOk.steps, addOk.step.id, '고친 둘째');
  const updMiss = L.updateTaskStep(addOk.steps, 'nope', 'x');
  const updEmpty = L.updateTaskStep(addOk.steps, addOk.step.id, ' ');
  const rmOk = L.removeTaskStep(addOk.steps, addOk.step.id);
  const rmMiss = L.removeTaskStep(addOk.steps, 'nope');
  out.crud = { addOk: addOk.ok, addText: addOk.step.text, addDone: addOk.step.done, addId3: addOk.step.id.slice(0, 3),
    addEmptyCode: addEmpty.ok ? 'ok' : addEmpty.code, addEmptyMsg: addEmpty.error,
    addLongLen: addLong.step.text.length, addMaxCode: addMax.ok ? 'ok' : addMax.code, addMaxMsg: addMax.error,
    origUnchanged: st0.length === 1 && st0[0].text === '하나',
    updOk: updOk.ok && updOk.step.text, updMiss: updMiss.ok ? 'ok' : updMiss.code, updEmpty: updEmpty.ok ? 'ok' : updEmpty.code,
    rmOk: rmOk.ok, rmLeft: rmOk.steps ? rmOk.steps.length : -1, rmMiss: rmMiss.ok ? 'ok' : rmMiss.code };

  /* stepStats */
  out.stats = [L.stepStats([]), L.stepStats([{done: false}, {done: true}, {done: false}]), L.stepStats([{done: true}, {done: true}])]
    .map(x => [x.total, x.done, x.all]);

  /* toggleTaskStep: 원장·XP·별 변화 0 · 다 체크해도 할 일 자동 완료 아님 */
  const st = base();
  st.progress.xp = 100; st.progress.points = 50; st.progress.lifetimePoints = 80;
  const tr = L.saveTask(st, { title: '토글', date: T, priority: 'hard', category: 'work', steps: [
    { id: 's1', text: '첫째', done: false }, { id: 's2', text: '둘째', done: false }
  ] });
  const snap = () => JSON.stringify({ xp: st.progress.xp, pt: st.progress.points, lt: st.progress.lifetimePoints,
    ledger: Object.keys(st.ledger).sort(), ach: Object.keys(st.achievements).sort() });
  const before = snap();
  const view1 = L.tasksForDate(st, T).find(t => t.id === tr.task.id);
  const tg1 = L.toggleTaskStep(st, view1, 's1');
  const view2 = L.tasksForDate(st, T).find(t => t.id === tr.task.id);
  const tg2 = L.toggleTaskStep(st, view2, 's2');
  const taskAfter = L.findTask(st, tr.task.id);
  out.toggle = { tg1: tg1.ok && tg1.done, tg2: tg2.ok && tg2.done, stats2: [tg2.stats.done, tg2.stats.total, tg2.stats.all],
    unchanged: before === snap(), taskDone: taskAfter.done, steps: taskAfter.steps.map(x => x.done),
    noTaskLedger: !Object.keys(st.ledger).some(k => k.indexOf('task:') === 0 || k.indexOf('daily:') === 0),
    viewAfter: L.tasksForDate(st, T).find(t => t.id === tr.task.id).steps.map(x => x.done) };
  out.toggleMiss = L.toggleTaskStep(st, { id: tr.task.id, isOccurrence: false }, 'nope').ok;
  const v3 = L.tasksForDate(st, T).find(t => t.id === tr.task.id);
  const tg3 = L.toggleTaskStep(st, v3, 's2');
  out.toggleOff = { done: tg3.done, stats: [tg3.stats.done, tg3.stats.total, tg3.stats.all] };

  /* 할 일 완료 → 정상 보상(+30 XP · 별 12 · 일일 목표 +20 XP) · 단계 그대로 */
  const v4 = L.tasksForDate(st, T).find(t => t.id === tr.task.id);
  const comp = L.toggleTask(st, v4);
  out.complete = { ok: comp.ok, done: comp.done, award: comp.award && [comp.award.xp, comp.award.points], daily: comp.daily ? [comp.daily.xp, comp.daily.points] : null,
    xp: st.progress.xp, pt: st.progress.points, steps: L.findTask(st, tr.task.id).steps.map(x => x.done) };
  /* 완료 후 단계 토글 → XP/별 그대로 */
  const xpB = st.progress.xp, ptB = st.progress.points, ltB = st.progress.lifetimePoints;
  const v5 = L.tasksForDate(st, T).find(t => t.id === tr.task.id);
  const tgDone = L.toggleTaskStep(st, v5, 's1');
  out.afterCompleteToggle = { ok: tgDone.ok, done: tgDone.done, stats: [tgDone.stats.done, tgDone.stats.total, tgDone.stats.all],
    same: st.progress.xp === xpB && st.progress.points === ptB && st.progress.lifetimePoints === ltB,
    taskStillDone: L.findTask(st, tr.task.id).done };

  /* 반복 회차: 물려받기 · 회차만 덮어쓰기 · 원본 유지 */
  const sr = base();
  const ser = L.saveTask(sr, { title: '반복 단계', date: T, priority: 'normal', category: 'health', repeat: { freq: 'daily', interval: 1 },
    steps: [{ id: 'r1', text: '아침 단계', done: false }, { id: 'r2', text: '저녁 단계', done: false }] });
  const tv = L.tasksForDate(sr, D2).find(t => t.isOccurrence);
  const inherit = tv.steps.map(x => x.text + ':' + x.done);
  const tgOcc = L.toggleTaskStep(sr, tv, 'r1');
  const recSteps = sr.occurrences[tv.id].steps.map(x => x.text + ':' + x.done);
  out.occ = { inherit, tg: tgOcc.ok && tgOcc.done, stats: [tgOcc.stats.done, tgOcc.stats.total],
    recSteps, seriesUnchanged: L.findTask(sr, ser.id).steps.map(x => x.done),
    todaySteps: L.tasksForDate(sr, T).find(t => t.isOccurrence).steps.map(x => x.done),
    d2Again: L.tasksForDate(sr, D2).find(t => t.isOccurrence).steps.map(x => x.done),
    otherDay: L.tasksForDate(sr, L.addDays(T, 2)).find(t => t.isOccurrence).steps.map(x => x.done) };
  /* 회차만 수정(scope one) — 그 회차만 덮어씀 */
  const occEdit = L.saveTask(sr, { id: tv.id, title: tv.title, date: D2, priority: 'normal', category: 'health', scope: 'one',
    steps: [{ id: 'o1', text: '회차 전용', done: true }] });
  out.occEdit = { ok: occEdit.ok, mode: occEdit.mode, occSteps: sr.occurrences[tv.id].steps.map(x => x.text + ':' + x.done),
    seriesSteps: L.findTask(sr, ser.id).steps.map(x => x.text),
    todaySteps: L.tasksForDate(sr, T).find(t => t.isOccurrence).steps.map(x => x.text),
    d2View: L.tasksForDate(sr, D2).find(t => t.isOccurrence).steps.map(x => x.text) };
  /* 전체 반복 수정(scope series) — 원본 교체, rec 없는 회차에 반영, 회차 전용 덮어쓰기는 유지 */
  const occ2id = L.occurrenceId(ser.id, L.addDays(T, 2));
  const serEdit = L.saveTask(sr, { id: occ2id, title: '반복 단계', date: T, priority: 'normal', category: 'health', scope: 'series',
    steps: [{ id: 'x1', text: '바뀐 원본 1', done: false }, { id: 'x2', text: '바뀐 원본 2', done: false }, { id: 'x3', text: '바뀐 원본 3', done: false }] });
  out.seriesEdit = { ok: serEdit.ok, mode: serEdit.mode, seriesSteps: L.findTask(sr, ser.id).steps.map(x => x.text),
    todayView: L.tasksForDate(sr, T).find(t => t.isOccurrence).steps.map(x => x.text),
    d2View: L.tasksForDate(sr, D2).find(t => t.isOccurrence).steps.map(x => x.text),
    occ2View: L.tasksForDate(sr, L.addDays(T, 2)).find(t => t.isOccurrence).steps.map(x => x.text) };
  /* 회차 완료 → 보상 정상 · 단계 유지 */
  const vT = L.tasksForDate(sr, T).find(t => t.isOccurrence);
  const doneOcc = L.toggleTask(sr, vT);
  out.occDone = { done: doneOcc.done, awardXp: doneOcc.award && doneOcc.award.xp,
    stepsAfter: L.tasksForDate(sr, T).find(t => t.isOccurrence).steps.map(x => x.text) };
  /* 회차 날짜 변경 → 별도 할 일로 옮기며 단계 유지 */
  const sr2 = base();
  const ser2 = L.saveTask(sr2, { title: '날짜 변경', date: T, priority: 'normal', category: 'etc', repeat: { freq: 'weekly', days: [L.weekdayOf(T)] },
    steps: [{ id: 'm1', text: '옮길 단계', done: false }] });
  const mv = L.saveTask(sr2, { id: L.occurrenceId(ser2.id, T), title: '날짜 변경', date: D2, priority: 'normal', category: 'etc', scope: 'one' });
  const moved2 = sr2.tasks.find(x => x.id === mv.id);
  out.occMove = { mode: mv.mode, steps: moved2 ? moved2.steps.map(x => x.text) : null };
  /* 반복 회차 미루기 → 옮긴 별도 할 일에 단계 유지 (주간 반복이라 내일은 같은 회차가 없음) */
  const sr3 = base();
  const ser3 = L.saveTask(sr3, { title: '주간 반복', date: T, priority: 'normal', category: 'etc', repeat: { freq: 'weekly', days: [L.weekdayOf(T)] },
    steps: [{ id: 'p1', text: '미룰 단계', done: true }, { id: 'p2', text: '남은 단계', done: false }] });
  const vw = L.tasksForDate(sr3, T).find(t => t.isOccurrence);
  const post = L.postponeTask(sr3, vw, D2);
  const moved3 = sr3.tasks.find(x => x.id === post.id);
  out.occPostpone = { ok: post.ok, mode: post.mode, steps: moved3 ? moved3.steps.map(x => x.text + ':' + x.done) : null };

  /* 루틴 팩: 1.15.0에는 항목에 steps를 담지 않음 · 1.16.0부터 항목 steps는 빈 배열(원본에 단계가 없으면) */
  const sp = base();
  const rpk = L.saveRoutinePack(sp, { name: '팩', items: [{ title: '팩 할 일 1', category: 'health', priority: 'important' }, { title: '팩 할 일 2', category: 'home', priority: 'normal' }] });
  const recPack = ND.ROUTINE_PACKS[0];
  const addRec = L.addRoutinePack(sp, recPack.id, D2);
  const addMine = L.addMyRoutinePack(sp, rpk.pack.id, L.addDays(T, 2));
  out.packs = { itemsHaveSteps: rpk.pack.items.some(x => Object.prototype.hasOwnProperty.call(x, 'steps') && !Array.isArray(x.steps)),
    itemSteps: rpk.pack.items.map(x => (x.steps || []).length),
    recItemsHaveSteps: recPack.items.some(x => Object.prototype.hasOwnProperty.call(x, 'steps')),
    recAdded: addRec.added.length, mineAdded: addMine.added.length,
    recSteps: L.tasksForDate(sp, D2).map(t => t.steps.length),
    mineSteps: L.tasksForDate(sp, L.addDays(T, 2)).map(t => t.steps.length) };

  /* 구세이브 마이그레이션: steps 없는 할 일 → [] · 경고 0 */
  const legacyRaw = JSON.parse(JSON.stringify(base()));
  legacyRaw.tasks.push({ id: 't_old', title: '옛 할 일', date: T, time: null, priority: 'normal', category: 'etc', memo: '', done: false,
    doneAt: null, notify: false, createdAt: '2026-12-01T00:00:00.000Z', updatedAt: '2026-12-01T00:00:00.000Z', repeat: null, seriesId: null, isSeries: false });
  const lg = ND.Storage.validate(legacyRaw);
  out.legacy = { ok: lg.ok, steps: lg.state.tasks[0].steps, warns: lg.warnings };

  /* Storage.validate 잘못된 단계 정리 */
  const badRaw = JSON.parse(JSON.stringify(base()));
  badRaw.tasks.push({ id: 't_bad', title: '엉망 단계', date: T, priority: 'normal', category: 'etc', steps: [
    { id: 'dup', text: '하나', done: true }, { id: 'dup', text: '둘', done: 'yes' }, { id: '', text: '아이디 없음' },
    { id: 'e1', text: '   ' }, '문자열', { id: 'lng', text: '가'.repeat(100) }
  ].concat(Array.from({length: 8}, (_, i) => ({ id: 'm' + i, text: '여분 ' + (i + 1) })))});
  badRaw.tasks.push({ id: 't_notarr', title: '배열 아님', date: T, priority: 'normal', category: 'etc', steps: 'nope' });
  badRaw.occurrences['t_x|' + T] = { id: 't_x|' + T, seriesId: 't_x', date: T, done: false, skipped: false,
    steps: [{ id: 'z', text: ' 회차  단계 ', done: 1 }, { id: 'z', text: '회차 둘' }, { id: 'q', text: '' }] };
  badRaw.occurrences['t_y|' + T] = { id: 't_y|' + T, seriesId: 't_y', date: T, done: false, skipped: false, steps: 'bad' };
  badRaw.occurrences['t_z|' + T] = { id: 't_z|' + T, seriesId: 't_z', date: T, done: false };
  const bv = ND.Storage.validate(badRaw);
  const bt = bv.state.tasks.find(x => x.id === 't_bad');
  out.sanitize = { ok: bv.ok, n: bt.steps.length, texts: bt.steps.map(x => x.text.slice(0, 10)), lens: bt.steps.map(x => x.text.length),
    doneFirst2: bt.steps.slice(0, 2).map(x => x.done),
    uniq: new Set(bt.steps.map(x => x.id)).size === bt.steps.length, allId: bt.steps.every(x => !!x.id), firstId: bt.steps[0].id, stPrefixed: bt.steps.filter(x => x.id.indexOf('st_') === 0).length,
    notArrSteps: bv.state.tasks.find(x => x.id === 't_notarr').steps,
    occ: bv.state.occurrences['t_x|' + T].steps.map(x => x.text + ':' + x.done),
    occIdsUniq: new Set(bv.state.occurrences['t_x|' + T].steps.map(x => x.id)).size === 2,
    occBad: bv.state.occurrences['t_y|' + T].steps,
    occAbsent: bv.state.occurrences['t_z|' + T].steps,
    warns: bv.warnings };

  /* JSON 내보내기/가져오기 왕복 */
  const sr4 = base();
  const w = L.saveTask(sr4, { title: '왕복', date: T, priority: 'normal', category: 'etc', steps: [
    { id: 'w1', text: '왕복 단계 1', done: true }, { id: 'w2', text: '왕복 단계 2', done: false }
  ] });
  const exp = ND.Storage.exportJSON(sr4);
  const back = ND.Storage.parseBackup(exp.text);
  const bt2 = back.state.tasks.find(x => x.title === '왕복');
  out.roundtrip = { ok: back.ok, same: JSON.stringify(bt2.steps) === JSON.stringify(L.findTask(sr4, w.task.id).steps),
    steps: bt2.steps.map(x => x.id + ':' + x.text + ':' + x.done), warns: back.warnings,
    exportHas: JSON.parse(exp.text).data.tasks[0].steps.length === 2 };
  return out;
}"""


def logic_checks(page):
    print('· 2. 로직 (저장·CRUD·토글·보상 0·반복 회차·마이그레이션·JSON 왕복)')
    r = page.evaluate(LOGIC_JS)

    if r['limits'] == [10, 60] and r['freshSteps'] == []:
        ok('상수 10·60 · steps 없는 새 할 일은 빈 배열')
    else:
        bad('상수/기본값 이상: %s / %s' % (r['limits'], r['freshSteps']))
    x = r['r1']
    if (x['ok'] and x['n'] == 4 and x['texts'][0] == '첫 단계' and x['dones'] == [False, True, False, True]
            and x['lens'][2] == 60 and x['allPrefix'] and x['uniq'] and x['ids'][1] == 'st_x' and x['ids'][3] != 'st_x'):
        ok('저장 정리: 공백 정리 · 빈 글자/비객체 버림 · 60자 자르기 · done 유지 · 빠진/겹친 id 재발급')
    else:
        bad('저장 정리 이상: %s' % x)
    if r['max'] == {'n': 10, 'last': '단계 10'}:
        ok('단계 12개 → 최대 10개만 저장')
    else:
        bad('최대 10개 처리 이상: %s' % r['max'])
    if r['edit']['replace'] == ['새 글:false', '둘:true'] and r['edit']['kept'] == ['새 글:false', '둘:true'] and r['edit']['title'] == '단계 정리 수정':
        ok('편집: steps 넘기면 교체 · 안 넘기면 기존 단계 유지')
    else:
        bad('편집 이상: %s' % r['edit'])
    c = r['crud']
    if (c['addOk'] and c['addText'] == '둘 째' and c['addDone'] is False and c['addId3'] == 'st_'
            and c['addEmptyCode'] == 'empty' and '단계 내용을 적어 주세요' in c['addEmptyMsg']
            and c['addLongLen'] == 60 and c['addMaxCode'] == 'max' and '최대 10개' in c['addMaxMsg']
            and c['origUnchanged'] and c['updOk'] == '고친 둘째' and c['updMiss'] == 'missing' and c['updEmpty'] == 'empty'
            and c['rmOk'] and c['rmLeft'] == 1 and c['rmMiss'] == 'missing'):
        ok('단계 CRUD: 추가(공백·60자·최대 10개 안내) · 수정(없는 id/빈 글자 거부) · 빼기 — 원래 배열 안 바뀜')
    else:
        bad('단계 CRUD 이상: %s' % c)
    if r['stats'] == [[0, 0, False], [3, 1, False], [2, 2, True]]:
        ok('stepStats: 0개/부분/전부(all) 판정')
    else:
        bad('stepStats 이상: %s' % r['stats'])
    t = r['toggle']
    if (t['tg1'] and t['tg2'] and t['stats2'] == [2, 2, True] and t['unchanged'] and t['taskDone'] is False
            and t['steps'] == [True, True] and t['noTaskLedger'] and t['viewAfter'] == [True, True] and r['toggleMiss'] is False):
        ok('toggleTaskStep: 토글 반영 · 모두 체크해도 할 일 자동 완료 아님 · XP/별/누적 별/원장/업적 변화 0 · 없는 id 거부')
    else:
        bad('toggleTaskStep 이상: %s' % t)
    if r['toggleOff'] == {'done': False, 'stats': [1, 2, False]}:
        ok('토글 해제: 1/2 · all 해제')
    else:
        bad('토글 해제 이상: %s' % r['toggleOff'])
    cp = r['complete']
    if (cp['ok'] and cp['done'] and cp['award'] == [30, 12] and cp['daily'] == [20, 15] and cp['steps'] == [True, False]
            and cp['xp'] == 100 + 30 + 20 and cp['pt'] == 50 + 12 + 15 + 50):
        ok('할 일 완료: 보상 그대로(어려움 +30 XP·별 12 · 일일 목표 +20 XP·별 15 · 업적 별 50=첫걸음 20+완벽한 하루 30) · 단계 값 유지')
    else:
        bad('완료 보상 이상: %s' % cp)
    ac = r['afterCompleteToggle']
    if ac['ok'] and ac['done'] is False and ac['stats'] == [0, 2, False] and ac['same'] and ac['taskStillDone']:
        ok('완료한 할 일도 단계 토글 가능 · XP/별 변화 0 · 완료 상태 유지')
    else:
        bad('완료 후 단계 토글 이상: %s' % ac)

    o = r['occ']
    if (o['inherit'] == ['아침 단계:false', '저녁 단계:false'] and o['tg'] and o['stats'] == [1, 2]
            and o['recSteps'] == ['아침 단계:true', '저녁 단계:false'] and o['seriesUnchanged'] == [False, False]
            and o['todaySteps'] == [False, False] and o['d2Again'] == [True, False] and o['otherDay'] == [False, False]):
        ok('반복 회차: 원본 단계 물려받기 · 회차에서 토글하면 rec.steps만 덮어씀 · 원본/다른 날 그대로')
    else:
        bad('반복 회차 물려받기 이상: %s' % o)
    oe = r['occEdit']
    if (oe['ok'] and oe['mode'] == 'occurrence' and oe['occSteps'] == ['회차 전용:true']
            and oe['seriesSteps'] == ['아침 단계', '저녁 단계'] and oe['todaySteps'] == ['아침 단계', '저녁 단계'] and oe['d2View'] == ['회차 전용']):
        ok('회차만 수정(scope one): 그 회차 단계만 교체 · 원본·다른 회차 그대로')
    else:
        bad('회차만 수정 이상: %s' % oe)
    se = r['seriesEdit']
    if (se['ok'] and se['mode'] == 'series' and se['seriesSteps'] == ['바뀐 원본 1', '바뀐 원본 2', '바뀐 원본 3']
            and se['todayView'] == ['바뀐 원본 1', '바뀐 원본 2', '바뀐 원본 3'] and se['occ2View'] == ['바뀐 원본 1', '바뀐 원본 2', '바뀐 원본 3']
            and se['d2View'] == ['회차 전용']):
        ok('전체 반복 수정(scope series): 원본 교체 → 물려받는 회차 반영 · 회차 전용 덮어쓰기는 유지')
    else:
        bad('전체 반복 수정 이상: %s' % se)
    od = r['occDone']
    if od['done'] and od['awardXp'] == 10 and od['stepsAfter'] == ['바뀐 원본 1', '바뀐 원본 2', '바뀐 원본 3']:
        ok('반복 회차 완료: 회차 보상 정상(+10 XP) · 단계 유지')
    else:
        bad('회차 완료 이상: %s' % od)
    om = r['occMove']
    if om['mode'] == 'moved' and om['steps'] == ['옮길 단계']:
        ok('회차 날짜 변경: 별도 할 일로 옮기며 단계 유지')
    else:
        bad('회차 날짜 변경 이상: %s' % om)
    op = r['occPostpone']
    if op['ok'] and op['mode'] == 'occurrence' and op['steps'] == ['미룰 단계:true', '남은 단계:false']:
        ok('회차 내일로 미루기: 옮긴 할 일에 단계·체크 상태 유지')
    else:
        bad('회차 미루기 이상: %s' % op)

    pk = r['packs']
    if (pk['itemsHaveSteps'] is False and pk.get('itemSteps') == [0, 0] and pk['recItemsHaveSteps'] is False and pk['recAdded'] == 3 and pk['mineAdded'] == 2
            and all(n == 0 for n in pk['recSteps']) and all(n == 0 for n in pk['mineSteps']) and len(pk['recSteps']) == 3 and len(pk['mineSteps']) == 2):
        ok('루틴 팩: 단계 없는 원본 → 팩 항목 steps [] · 추천 3개/내 팩 2개 추가된 할 일은 빈 단계')
    else:
        bad('루틴 팩 처리 이상: %s' % pk)

    lg = r['legacy']
    if lg['ok'] and lg['steps'] == [] and lg['warns'] == []:
        ok('구세이브 마이그레이션: steps 없는 저장/백업 → 빈 배열 · 경고 0')
    else:
        bad('구세이브 마이그레이션 이상: %s' % lg)

    sn = r['sanitize']
    if (sn['ok'] and sn['n'] == 10 and sn['texts'][0] == '하나' and sn['texts'][0:3] == ['하나', '둘', '아이디 없음']
            and sn['doneFirst2'] == [True, False] and sn['lens'][-1] <= 60 and sn['lens'][3] == 60
            and sn['uniq'] and sn['allId'] and sn['firstId'] == 'dup' and sn['stPrefixed'] == 2 and sn['notArrSteps'] == []
            and sn['occ'] == ['회차 단계:false', '회차 둘:false'] and sn['occIdsUniq'] and sn['occBad'] is None and sn['occAbsent'] is None
            and any('10개만 남겼어요' in w for w in sn['warns']) and any('빈 단계' in w for w in sn['warns'])
            and any('빠지거나 겹친 단계 id' in w for w in sn['warns']) and any('형식이 맞지 않는 할 일 단계를 비웠어요' in w for w in sn['warns'])
            and any('반복 회차 단계를 비웠어요' in w for w in sn['warns'])):
        ok('Storage.validate 정리: 과다 10개 제한 · 빈 단계 버림 · 60자 자르기 · 중복/빠진 id 재발급 · 비배열 [] · 회차 steps(정리/무효 null/없음 null) · 경고 %d개' % len(sn['warns']))
    else:
        bad('Storage.validate 정리 이상: %s' % sn)

    rt = r['roundtrip']
    if rt['ok'] and rt['same'] and rt['steps'] == ['w1:왕복 단계 1:true', 'w2:왕복 단계 2:false'] and rt['warns'] == [] and rt['exportHas']:
        ok('JSON 내보내기/가져오기 왕복: 단계(id·글자·완료) 그대로 복원 · 경고 0')
    else:
        bad('JSON 왕복 이상: %s' % rt)


# ── 3. 화면 검증 ───────────────────────────────────────────────────────────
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

        def st_snapshot():
            return page.evaluate("""() => { const s = ND.App.getState(); return {xp: s.progress.xp, pt: s.progress.points, lt: s.progress.lifetimePoints,
              ledger: Object.keys(s.ledger).sort(), ach: Object.keys(s.achievements).sort()}; }""")

        def find_row(title):
            return "Array.from(document.querySelectorAll('.task-list .task-row')).find(r => r.querySelector('.task-title').innerText === %s)" % repr(title)

        page.evaluate(TASK_SEED, {})
        page.wait_for_timeout(500)

        # ── A. 목록 행 진행 칩
        rows = page.evaluate("""() => Array.from(document.querySelectorAll('.task-list .task-row')).slice(0, 3).map(r => ({
            title: r.querySelector('.task-title').innerText,
            mainTag: r.querySelector('.task-main').tagName, role: r.querySelector('.task-main').getAttribute('role'),
            tab: r.querySelector('.task-main').getAttribute('tabindex'),
            chip: r.querySelector('.task-steps-chip') ? r.querySelector('.task-steps-chip').innerText.replace(/\\s+/g, '') : null,
            all: r.querySelector('.task-steps-chip') ? r.querySelector('.task-steps-chip').classList.contains('is-all') : null,
            inMeta: !!r.querySelector('.task-meta .task-steps-chip'),
            aria: r.querySelector('.task-steps-chip') ? r.querySelector('.task-steps-chip').getAttribute('aria-label') : null,
            act: r.querySelector('.task-steps-chip') ? r.querySelector('.task-steps-chip').getAttribute('data-act') : null,
            haspop: r.querySelector('.task-steps-chip') ? r.querySelector('.task-steps-chip').getAttribute('aria-haspopup') : null
          }))""")
        by = {x['title']: x for x in rows}
        if (by['물 1L 마시기']['chip'] is None and by['책상 정리하기']['chip'] == '1/3' and by['책상 정리하기']['all'] is False
                and by['책상 정리하기']['inMeta'] and by['책상 정리하기']['aria'] == '책상 정리하기 단계 1/3 보기'
                and by['책상 정리하기']['act'] == 'task-steps-open' and by['책상 정리하기']['haspop'] == 'dialog'
                and by['주말 대청소 준비하기']['chip'] == '2/2' and by['주말 대청소 준비하기']['all'] is True
                and all(x['mainTag'] == 'DIV' and x['role'] == 'button' and x['tab'] == '0' for x in rows)):
            ok('목록 행: 단계 있는 할 일만 진행 칩(☑ 1/3 · 2/2 전부 체크 강조=is-all) · 메타 줄 안 · aria-label · 행 제목은 div role=button')
        else:
            bad('목록 행 칩 이상: %s' % rows)
        page.screenshot(path=os.path.join(OUT, '390-home-chips.png'))

        # ── B. 새 할 일 모달: 「단계 나누기(선택)」 빈 상태 + 위치 (캘린더 날짜 상세의 '할 일' 버튼으로)
        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"calendar\"]').click()")
        page.wait_for_timeout(320)
        page.evaluate("() => document.querySelector('[data-act=\"task-new\"]').click()")
        page.wait_for_timeout(320)
        sec = page.evaluate("""() => {
          const sec = document.querySelector('.modal .task-steps');
          if (!sec) return {ok: false};
          const p = (x, y) => !!(x && y && (x.compareDocumentPosition(y) & Node.DOCUMENT_POSITION_FOLLOWING));
          const addBtn = sec.querySelector('.task-step-add__btn');
          const draft = sec.querySelector('[data-field="stepDraft"]');
          const hint = sec.querySelector('.field__hint');
          return {ok: true, title: (document.querySelector('#modal-title') || {}).innerText,
            label: sec.querySelector('.field__label').innerText.trim(),
            count: sec.querySelector('.task-steps__count').innerText.trim(),
            empty: sec.querySelector('.task-steps__empty') ? sec.querySelector('.task-steps__empty').innerText.replace(/\\s+/g, ' ').trim() : '',
            rows: sec.querySelectorAll('.task-step-row').length,
            draftMax: draft.getAttribute('maxlength'), draftPh: draft.getAttribute('placeholder'), draftAria: draft.getAttribute('aria-label'),
            addBtn: addBtn.innerText.trim(), addH: Math.round(addBtn.getBoundingClientRect().height),
            draftH: Math.round(draft.getBoundingClientRect().height),
            hint: hint.innerText.replace(/\\s+/g, ' ').trim(),
            afterTitle: p(document.querySelector('#t-title'), sec), beforePack: p(sec, document.querySelector('.pack-field')),
            beforeDate: p(sec, document.querySelector('#t-date')),
            stepsFields: document.querySelectorAll('.modal .task-steps').length};
        }""")
        if (sec.get('ok') and sec['title'] == '새 할 일' and sec['label'] == '단계 나누기(선택)' and sec['count'] == '0/10' and sec['rows'] == 0
                and '아직 단계가 없어요' in sec['empty'] and sec['draftMax'] == '60' and sec['draftAria'] == '새 단계'
                and '추가' in sec['addBtn'] and sec['addH'] >= 44 and sec['draftH'] >= 44 and sec['stepsFields'] == 1
                and sec['afterTitle'] and sec['beforePack'] and sec['beforeDate']):
            ok('새 할 일 모달: 「단계 나누기(선택)」 0/10 · 빈 안내 · 입력칸(60자·새 단계)+추가 버튼(%dpx) · 제목 아래·추천 팩 위·날짜 위' % sec['addH'])
        else:
            bad('단계 나누기 섹션 이상: %s' % sec)
        if '목록의 진행 칩을 누르면' in sec.get('hint', '') and 'XP·별이 없고' in sec.get('hint', '') and '할 일을 완료할 때 보상을 받아요' in sec.get('hint', ''):
            ok('안내 문구: %s' % sec['hint'])
        else:
            bad('안내 문구 이상: %s' % sec.get('hint'))
        clip = page.evaluate(CLIP_CHECK)
        if clip['sw'] <= clip['cw'] + 1 and not clip['over']:
            ok('390 새 할 일 모달(단계 0개) 넘침 0')
        else:
            bad('390 새 할 일 모달 넘침: %s' % clip)

        # ── C. 단계 추가/빼기/글자 고치기/최대 10개/저장
        page.fill('[data-field="stepDraft"]', '물컵 꺼내기')
        page.click('[data-act="task-step-add"]')
        page.wait_for_timeout(240)
        a1 = page.evaluate("""() => ({count: document.querySelector('.task-steps__count').innerText,
          rows: Array.from(document.querySelectorAll('.task-step-row')).map(r => ({num: r.querySelector('.task-step-row__num').innerText.trim(), val: r.querySelector('input').value, done: r.querySelector('.task-step-row__num').classList.contains('is-done')})),
          draft: document.querySelector('[data-field="stepDraft"]').value,
          focus: document.activeElement ? document.activeElement.getAttribute('data-field') : null,
          empty: !!document.querySelector('.task-steps__empty')})""")
        if a1['count'] == '1/10' and a1['rows'] == [{'num': '1', 'val': '물컵 꺼내기', 'done': False}] and a1['draft'] == '' and a1['focus'] == 'stepDraft' and not a1['empty']:
            ok('단계 추가: 1/10 · 1번 행(입력칸) · 입력줄 비움 · 다음 입력을 위해 포커스 유지')
        else:
            bad('단계 추가 이상: %s' % a1)

        # Enter로 추가
        page.fill('[data-field="stepDraft"]', '물 채우기')
        page.press('[data-field="stepDraft"]', 'Enter')
        page.wait_for_timeout(240)
        a2 = page.evaluate("() => ({count: document.querySelector('.task-steps__count').innerText, vals: Array.from(document.querySelectorAll('.task-step-row input')).map(x => x.value), draft: document.querySelector('[data-field=\"stepDraft\"]').value})")
        if a2 == {'count': '2/10', 'vals': ['물컵 꺼내기', '물 채우기'], 'draft': ''}:
            ok('입력줄에서 Enter → 새 단계 추가(2/10)')
        else:
            bad('Enter 추가 이상: %s' % a2)

        # 3~10번째 추가 (클릭)
        for i in range(3, 11):
            page.fill('[data-field="stepDraft"]', '단계 %d' % i)
            page.click('[data-act="task-step-add"]')
            page.wait_for_timeout(120)
        a10 = page.evaluate("""() => ({count: document.querySelector('.task-steps__count').innerText,
          full: document.querySelector('.task-steps__count').classList.contains('is-full'),
          off: document.querySelector('.task-step-add__btn').classList.contains('is-off'),
          rows: document.querySelectorAll('.task-step-row').length,
          nums: Array.from(document.querySelectorAll('.task-step-row__num')).map(x => x.innerText.trim())})""")
        if a10['count'] == '10/10' and a10['full'] and a10['off'] and a10['rows'] == 10 and a10['nums'] == [str(i) for i in range(1, 11)]:
            ok('10개까지 추가: 10/10 · 번호 1~10 · 추가 버튼 흐림(is-off)')
        else:
            bad('10개 추가 이상: %s' % a10)
        # 11번째 시도 → 안내
        page.fill('[data-field="stepDraft"]', '열한째')
        page.click('[data-act="task-step-add"]')
        page.wait_for_timeout(240)
        a11 = page.evaluate("() => ({count: document.querySelector('.task-steps__count').innerText, rows: document.querySelectorAll('.task-step-row').length, draft: document.querySelector('[data-field=\"stepDraft\"]').value})")
        if a11['count'] == '10/10' and a11['rows'] == 10 and a11['draft'] == '열한째' and '단계는 최대 10개까지 나눌 수 있어요.' in last_toast():
            ok('11번째 추가 거부: 「%s」 · 10/10 유지 · 입력값 유지' % last_toast())
        else:
            bad('11번째 추가 처리 이상: %s / %s' % (a11, last_toast()))

        # 빼기 → 9개, 입력값 유지
        page.click('[data-act="task-step-remove"][data-index="9"]')
        page.wait_for_timeout(240)
        a12 = page.evaluate("() => ({count: document.querySelector('.task-steps__count').innerText, vals: Array.from(document.querySelectorAll('.task-step-row input')).map(x => x.value), draft: document.querySelector('[data-field=\"stepDraft\"]').value})")
        if a12['count'] == '9/10' and len(a12['vals']) == 9 and a12['vals'][-1] == '단계 9' and a12['draft'] == '열한째':
            ok('단계 빼기: 9/10 · 남은 행 값 유지 · 입력줄에 적던 글자 유지')
        else:
            bad('단계 빼기 이상: %s' % a12)

        # 글자 고치기 · 빈 글자(저장 시 정리) · 긴 글자(60자) · 제목 입력 후 저장
        page.fill('[data-field="stepText"][data-index="0"]', '물컵 두 개 꺼내기')
        page.fill('[data-field="stepText"][data-index="1"]', '   ')
        page.fill('[data-field="stepText"][data-index="2"]', '가' * 70)
        page.fill('#t-title', '아침 준비하기')
        page.wait_for_timeout(120)
        page.screenshot(path=os.path.join(OUT, '390-modal-steps.png'))
        page.click('[data-act="task-save"]')
        page.wait_for_timeout(420)
        saved = page.evaluate("""() => { const s = ND.App.getState(); const t = s.tasks.find(x => x.title === '아침 준비하기');
          return t ? {n: t.steps.length, texts: t.steps.map(x => x.text.slice(0, 12)), lens: t.steps.map(x => x.text.length),
            dones: t.steps.map(x => x.done), ids: t.steps.map(x => x.id), modal: !!document.querySelector('.modal'),
            chip: (() => { const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(r => r.querySelector('.task-title').innerText === '아침 준비하기'); const c = r && r.querySelector('.task-steps-chip'); return c ? c.innerText.replace(/\\s+/g, '') : null; })(),
            toast: Array.from(document.querySelectorAll('.toast')).map(x => x.innerText.replace(/\\n/g, ' ')).pop() || ''} : null; }""")
        if (saved and saved['n'] == 8 and saved['texts'][0] == '물컵 두 개 꺼내기' and saved['lens'][1] == 60
                and saved['texts'][2] == '단계 4' and all(x is False for x in saved['dones'])
                and all(i.startswith('st_') for i in saved['ids']) and len(set(saved['ids'])) == 8
                and not saved['modal'] and saved['chip'] == '0/8' and '저장했어요' in saved['toast']):
            ok('저장: 빈 단계 정리(9→8) · 첫 글자 고침 · 긴 글자 60자 · 새 할 일 칩 0/8 · 모달 닫힘 · 「%s」' % saved['toast'].replace('✅ ', ''))
        else:
            bad('새 할 일 저장 이상: %s' % saved)

        # ── D. 단계 체크 시트: 토글 · 즉시 저장 · XP 0 · 자동 완료 아님 · 완료 시 정상 보상
        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"home\"]').click()")
        page.wait_for_timeout(340)
        page.evaluate("() => { %s.querySelector('.task-steps-chip').click(); }" % find_row('책상 정리하기'))
        page.wait_for_timeout(360)
        sheet = page.evaluate("""() => { const m = document.querySelector('.modal');
          return {title: m.querySelector('#modal-title').innerText, sub: m.querySelector('.modal__sub').innerText,
            cat: m.querySelector('.steps-sheet__cat').innerText.trim(), time: m.querySelector('.steps-sheet__time').innerText.trim(),
            count: m.querySelector('.steps-sheet__count').innerText.replace(/\\s+/g, ''),
            state: m.querySelector('.steps-sheet__state').innerText.trim(),
            bar: m.querySelector('.bar i').style.width,
            rows: Array.from(m.querySelectorAll('.step-row')).map(x => ({t: x.querySelector('.step-row__text').innerText, checked: x.getAttribute('aria-checked'), done: x.classList.contains('is-done'), role: x.getAttribute('role'), act: x.getAttribute('data-act')})),
            note: m.querySelector('.steps-sheet__note').innerText.trim(), ready: m.querySelector('.steps-sheet__note').classList.contains('is-ready'),
            foot: Array.from(m.querySelectorAll('.modal__foot .btn')).map(x => x.innerText.trim())}; }""")
        if (sheet['title'] == '단계 체크' and sheet['sub'] == '책상 정리하기' and '집안일' in sheet['cat'] and '오후 2:00' in sheet['time']
                and sheet['count'] == '1/3' and sheet['state'] == '체크할 때마다 바로 저장돼요' and sheet['bar'] == '33%'
                and [x['t'] for x in sheet['rows']] == ['책 쌓기', '먼지 닦기', '펜 꽂기']
                and [x['checked'] for x in sheet['rows']] == ['false', 'true', 'false']
                and [x['done'] for x in sheet['rows']] == [False, True, False]
                and all(x['role'] == 'checkbox' and x['act'] == 'step-toggle' for x in sheet['rows'])
                and sheet['note'] == '단계 체크는 진행 기록만 남겨요. XP와 별 포인트는 할 일을 완료할 때 드려요.' and not sheet['ready']
                and sheet['foot'] == ['할 일 수정', '닫기']):
            ok('단계 체크 시트: 제목·할 일 이름·카테고리/시간 칩 · 1/3 · 막대 33% · 3행(aria-checked) · 안내 문구 · 「할 일 수정」/「닫기」')
        else:
            bad('단계 체크 시트 이상: %s' % sheet)
        page.screenshot(path=os.path.join(OUT, '390-sheet.png'))

        before = st_snapshot()
        page.click('.step-row >> nth=0')
        page.wait_for_timeout(320)
        t1 = page.evaluate("""() => { const m = document.querySelector('.modal');
          return {count: (m.querySelector('.steps-sheet__count') || {}).innerText.replace(/\\s+/g, ''),
            checked: Array.from(m.querySelectorAll('.step-row')).map(x => x.getAttribute('aria-checked')),
            chip: (() => { const r = %s; const c = r && r.querySelector('.task-steps-chip'); return c ? c.innerText.replace(/\\s+/g, '') : null; })(),
            ls: JSON.parse(localStorage.getItem(ND.APP.storageKey)).tasks.find(x => x.title === '책상 정리하기').steps.map(x => x.done),
            done: ND.App.getState().tasks.find(x => x.title === '책상 정리하기').done}; }""" % find_row('책상 정리하기'))
        after = st_snapshot()
        if t1['count'] == '2/3' and t1['checked'] == ['true', 'true', 'false'] and t1['chip'] == '2/3' and t1['ls'] == [True, True, False] and t1['done'] is False and after == before:
            ok('단계 토글: 시트 2/3 · 뒤 목록 칩 2/3 · localStorage 즉시 저장 · 할 일 완료 아님 · XP/별/원장/업적 변화 0')
        else:
            bad('단계 토글 이상: %s / %s' % (t1, after == before))

        page.click('.step-row >> nth=2')
        page.wait_for_timeout(360)
        t2 = page.evaluate("""() => { const m = document.querySelector('.modal');
          return {count: (m.querySelector('.steps-sheet__count') || {}).innerText.replace(/\\s+/g, ''),
            state: m.querySelector('.steps-sheet__state').innerText.trim(),
            note: m.querySelector('.steps-sheet__note').innerText.trim(), ready: m.querySelector('.steps-sheet__note').classList.contains('is-ready'),
            allDone: Array.from(m.querySelectorAll('.step-row')).every(x => x.classList.contains('is-done')),
            chip: (() => { const r = %s; const c = r.querySelector('.task-steps-chip'); return c ? {t: c.innerText.replace(/\\s+/g, ''), all: c.classList.contains('is-all')} : null; })(),
            toast: Array.from(document.querySelectorAll('.toast')).map(x => x.innerText.replace(/\\n/g, ' ')).pop() || '',
            done: ND.App.getState().tasks.find(x => x.title === '책상 정리하기').done}; }""" % find_row('책상 정리하기'))
        after2 = st_snapshot()
        if (t2['count'] == '3/3' and t2['state'] == '단계 모두 체크' and t2['ready'] and '단계를 모두 체크했어요! 목록에서 할 일 완료를 누르면 XP와 별 포인트를 받아요.' == t2['note']
                and t2['allDone'] and t2['chip'] == {'t': '3/3', 'all': True} and '단계를 모두 체크했어요' in t2['toast'] and t2['done'] is False and after2 == before):
            ok('모두 체크: 시트 3/3 · 상태 「단계 모두 체크」 · 준비 안내 · 토스트 · 목록 칩 3/3 강조 · 자동 완료 아님 · XP/별/원장 변화 0')
        else:
            bad('모두 체크 이상: %s / %s' % (t2, after2 == before))

        # 닫기 → 목록 칩 유지
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(260)
        closed = page.evaluate("() => ({modal: !!document.querySelector('.modal'), chip: (() => { const r = %s; const c = r.querySelector('.task-steps-chip'); return c ? {t: c.innerText.replace(/\\s+/g, ''), all: c.classList.contains('is-all')} : null; })()})" % find_row('책상 정리하기'))
        if not closed['modal'] and closed['chip'] == {'t': '3/3', 'all': True}:
            ok('시트 닫기 → 목록 칩 3/3 강조 유지')
        else:
            bad('시트 닫기 이상: %s' % closed)

        # 한 단계 해제 → 2/3
        page.evaluate("() => { %s.querySelector('.task-steps-chip').click(); }" % find_row('책상 정리하기'))
        page.wait_for_timeout(320)
        page.click('.step-row >> nth=1')
        page.wait_for_timeout(300)
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(260)
        off1 = page.evaluate("() => { const r = %s; const c = r.querySelector('.task-steps-chip'); return {t: c.innerText.replace(/\\s+/g, ''), all: c.classList.contains('is-all')}; }" % find_row('책상 정리하기'))
        if off1 == {'t': '2/3', 'all': False}:
            ok('단계 하나 해제 → 칩 2/3 (강조 해제)')
        else:
            bad('단계 해제 후 칩 이상: %s' % off1)

        # 할 일 완료 → 정상 보상(보통 +10 XP · 별 5) · 단계 유지 · 칩 유지
        xp0 = st_snapshot()
        page.evaluate("() => { %s.querySelector('.task-check').click(); }" % find_row('책상 정리하기'))
        page.wait_for_timeout(480)
        comp = page.evaluate("""() => { const s = ND.App.getState(); const t = s.tasks.find(x => x.title === '책상 정리하기'); const r = %s;
          return {done: t.done, steps: t.steps.map(x => x.done), xp: s.progress.xp, pt: s.progress.points,
            rowDone: r.classList.contains('is-done'), chip: r.querySelector('.task-steps-chip').innerText.replace(/\\s+/g, ''),
            ledgerTask: !!Object.keys(s.ledger).find(k => k.indexOf('task:') === 0),
            toast: Array.from(document.querySelectorAll('.toast')).map(x => x.innerText.replace(/\\n/g, ' ')).join(' | ')}; }""" % find_row('책상 정리하기'))
        if comp['done'] and comp['steps'] == [True, False, True] and comp['xp'] == xp0['xp'] + 10 and comp['pt'] >= xp0['pt'] + 5 and comp['rowDone'] and comp['chip'] == '2/3' and comp['ledgerTask']:
            ok('할 일 완료: 보상 그대로(+10 XP · 별 +%d=할 일 5+업적/레벨업) · 단계 [true,false,true] 유지 · 완료 행 · 칩 2/3' % (comp['pt'] - xp0['pt']))
        else:
            bad('할 일 완료 이상: %s (before %s)' % (comp, xp0))

        # 완료한 할 일의 단계 토글 → XP 변화 0 · 시트 안내 다름
        xp1 = st_snapshot()
        page.evaluate("() => { %s.querySelector('.task-steps-chip').click(); }" % find_row('책상 정리하기'))
        page.wait_for_timeout(340)
        doneSheet = page.evaluate("""() => { const m = document.querySelector('.modal');
          return {done: !!m.querySelector('.steps-sheet__done'), state: m.querySelector('.steps-sheet__state').innerText.trim(),
            note: m.querySelector('.steps-sheet__note').innerText.trim()}; }""")
        if doneSheet['done'] and doneSheet['state'] == '완료한 할 일' and doneSheet['note'] == '할 일을 완료했어요. 단계는 언제든 다시 바꿀 수 있어요.':
            ok('완료한 할 일의 시트: 「완료함」 칩 · 상태 「완료한 할 일」 · 완료 안내 문구')
        else:
            bad('완료한 할 일 시트 이상: %s' % doneSheet)
        page.click('.step-row >> nth=1')
        page.wait_for_timeout(300)
        xp2 = st_snapshot()
        tc = page.evaluate("""() => { const m = document.querySelector('.modal');
          return {count: m.querySelector('.steps-sheet__count').innerText.replace(/\\s+/g, ''), state: m.querySelector('.steps-sheet__state').innerText.trim(),
            toast: Array.from(document.querySelectorAll('.toast')).map(x => x.innerText.replace(/\\n/g, ' ')).pop() || ''}; }""")
        if tc['count'] == '3/3' and tc['state'] == '완료한 할 일 · 단계 모두 체크' and xp2 == xp1 and '할 일 완료를 누르면' not in tc['toast']:
            ok('완료한 할 일에서 단계 토글: 3/3 · XP/별/원장 변화 0 · 완료 안내 토스트 없음')
        else:
            bad('완료 후 토글 이상: %s / %s' % (tc, xp2 == xp1))

        # 시트의 「할 일 수정」 → 수정 모달
        page.click('.modal__foot [data-act="task-steps-edit"]')
        page.wait_for_timeout(340)
        ed0 = page.evaluate("""() => { const m = document.querySelector('.modal');
          return {title: (m.querySelector('#modal-title') || {}).innerText,
            vals: Array.from(m.querySelectorAll('.task-step-row input')).map(x => x.value),
            doneNums: Array.from(m.querySelectorAll('.task-step-row__num')).map(x => x.classList.contains('is-done')),
            count: (m.querySelector('.task-steps__count') || {}).innerText}; }""")
        if ed0['title'] == '할 일 수정' and ed0['vals'] == ['책 쌓기', '먼지 닦기', '펜 꽂기'] and ed0['doneNums'] == [True, True, True] and ed0['count'] == '3/10':
            ok('시트 「할 일 수정」 → 할 일 수정 모달 · 단계 값 3개 · 완료 표시(✓) 유지')
        else:
            bad('시트 → 수정 모달 이상: %s' % ed0)

        # 수정 모달에서 글자 고치기 · 빼기 · 추가 → 저장
        page.fill('[data-field="stepText"][data-index="0"]', '책 두 뼘 쌓기')
        page.click('[data-act="task-step-remove"][data-index="2"]')
        page.wait_for_timeout(220)
        page.fill('[data-field="stepDraft"]', '책상 닦기')
        page.click('[data-act="task-step-add"]')
        page.wait_for_timeout(220)
        ed1 = page.evaluate("() => ({count: document.querySelector('.task-steps__count').innerText, vals: Array.from(document.querySelectorAll('.task-step-row input')).map(x => x.value), nums: Array.from(document.querySelectorAll('.task-step-row__num')).map(x => x.classList.contains('is-done'))})")
        page.click('[data-act="task-save"]')
        page.wait_for_timeout(400)
        ed2 = page.evaluate("""() => { const s = ND.App.getState(); const t = s.tasks.find(x => x.title === '책상 정리하기'); const r = %s;
          return {steps: t.steps.map(x => x.text + ':' + x.done), ids: t.steps.map(x => x.id), chip: r.querySelector('.task-steps-chip').innerText.replace(/\\s+/g, ''),
            all: r.querySelector('.task-steps-chip').classList.contains('is-all'), title: t.title, done: t.done}; }""" % find_row('책상 정리하기'))
        if (ed1['count'] == '3/10' and ed1['vals'] == ['책 두 뼘 쌓기', '먼지 닦기', '책상 닦기'] and ed1['nums'] == [True, True, False]
                and ed2['steps'] == ['책 두 뼘 쌓기:true', '먼지 닦기:true', '책상 닦기:false'] and ed2['ids'][0] == 'sa' and ed2['chip'] == '2/3'
                and ed2['all'] is False and ed2['title'] == '책상 정리하기' and ed2['done'] is True):
            ok('수정 저장: 글자 고침(완료 유지) · 빼기 · 추가(새 id) · 칩 2/3 · 할 일 제목/완료 상태 그대로')
        else:
            bad('수정 저장 이상: %s / %s' % (ed1, ed2))

        # ── G. 반복 회차 UI (캘린더 → 내일)
        D2 = page.evaluate("() => ND.Logic.addDays(ND.Logic.todayKey(), 1)")
        T = page.evaluate("() => ND.Logic.todayKey()")
        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"calendar\"]').click()")
        page.wait_for_timeout(320)
        page.evaluate("(k) => { const c = document.querySelector('.cal-cell[data-key=\"' + k + '\"]'); if (c) c.click(); }", D2)
        page.wait_for_timeout(360)
        cal2 = page.evaluate("""() => { const p = document.querySelector('.day-panel');
          const r = Array.from(p.querySelectorAll('.task-row')).find(x => x.querySelector('.task-title').innerText === '주말 대청소 준비하기');
          const c = r ? r.querySelector('.task-steps-chip') : null;
          return {sub: p.querySelector('.day-panel__sub').innerText.replace(/\\s+/g, ' ').trim(),
            chip: c ? {t: c.innerText.replace(/\\s+/g, ''), all: c.classList.contains('is-all')} : null,
            chips: Array.from(p.querySelectorAll('.day-chip')).map(x => x.innerText.replace(/\\s+/g, ' ').trim())}; }""")
        if ('단계 2/2' in cal2['sub'] and cal2['chip'] == {'t': '2/2', 'all': True} and any('단계 2/2' in c for c in cal2['chips'])):
            ok('캘린더 날짜 상세(내일): 할 일 행 칩 2/2 · 요약 줄 「%s」 · 요약 칩 「☑ 단계 2/2」' % cal2['sub'])
        else:
            bad('캘린더 내일 상세 이상: %s' % cal2)
        page.evaluate("() => { const p = document.querySelector('.day-panel'); const r = Array.from(p.querySelectorAll('.task-row')).find(x => x.querySelector('.task-title').innerText === '주말 대청소 준비하기'); r.querySelector('.task-steps-chip').click(); }")
        page.wait_for_timeout(340)
        page.click('.step-row >> nth=0')
        page.wait_for_timeout(320)
        occ1 = page.evaluate("""() => { const s = ND.App.getState(); const T = ND.Logic.todayKey(); const D2 = ND.Logic.addDays(T, 1);
          const p = document.querySelector('.day-panel'); const r = Array.from(p.querySelectorAll('.task-row')).find(x => x.querySelector('.task-title').innerText === '주말 대청소 준비하기');
          const ser = s.tasks.find(x => x.title === '주말 대청소 준비하기');
          return {sheetCount: document.querySelector('.steps-sheet__count').innerText.replace(/\\s+/g, ''),
            rec: s.occurrences[ND.Logic.occurrenceId(ser.id, D2)] && s.occurrences[ND.Logic.occurrenceId(ser.id, D2)].steps.map(x => x.done),
            series: ser.steps.map(x => x.done), chip: r.querySelector('.task-steps-chip').innerText.replace(/\\s+/g, ''),
            todayChip: (() => { const t = ND.Logic.tasksForDate(s, T).find(x => x.title === '주말 대청소 준비하기'); return ND.Logic.stepStats(t.steps).done + '/' + ND.Logic.stepStats(t.steps).total; })(),
            sub: p.querySelector('.day-panel__sub').innerText.replace(/\\s+/g, ' ').trim(),
            dayChip: Array.from(p.querySelectorAll('.day-chip')).map(x => x.innerText.replace(/\\s+/g, ' ').trim()).find(x => x.indexOf('단계') >= 0),
            xpSame: true}; }""")
        if (occ1['sheetCount'] == '1/2' and occ1['rec'] == [False, True] and occ1['series'] == [True, True]
                and occ1['chip'] == '1/2' and occ1['todayChip'] == '2/2' and '단계 1/2' in occ1['sub'] and '단계 1/2' in occ1['dayChip']):
            ok('반복 회차 체크: 시트 1/2 · 그 회차 rec.steps [false,true]만 덮어씀 · 원본 [true,true]·오늘 회차 2/2 그대로 · 날짜 상세 「%s」' % occ1['sub'])
        else:
            bad('반복 회차 체크 이상: %s' % occ1)
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(240)
        page.screenshot(path=os.path.join(OUT, '390-calendar-occurrence.png'))

        # 회차만 수정: 단계 추가 후 저장 (scope one)
        page.evaluate("() => { const p = document.querySelector('.day-panel'); const r = Array.from(p.querySelectorAll('.task-row')).find(x => x.querySelector('.task-title').innerText === '주말 대청소 준비하기'); r.querySelector('.task-main').click(); }")
        page.wait_for_timeout(340)
        oe0 = page.evaluate("""() => { const m = document.querySelector('.modal');
          return {title: m.querySelector('#modal-title').innerText, sub: m.querySelector('.modal__sub').innerText,
            scope: Array.from(m.querySelectorAll('[data-act="task-scope"]')).map(x => x.innerText.trim() + ':' + x.classList.contains('is-active')),
            vals: Array.from(m.querySelectorAll('.task-step-row input')).map(x => x.value),
            nums: Array.from(m.querySelectorAll('.task-step-row__num')).map(x => x.classList.contains('is-done'))}; }""")
        if oe0['title'] == '할 일 수정' and oe0['scope'] == ['이 일정만:true', '전체 반복:false'] and oe0['vals'] == ['창문 닦을 걸레와 세제 준비하기', '방마다 버릴 물건 모으기'] and oe0['nums'] == [False, True]:
            ok('반복 회차 수정 모달: 수정 범위 「이 일정만」 · 물려받은 단계 값 · 회차에서 해제한 단계 표시(false,true)')
        else:
            bad('회차 수정 모달 이상: %s' % oe0)
        page.fill('[data-field="stepDraft"]', '회차만 추가')
        page.click('[data-act="task-step-add"]')
        page.wait_for_timeout(220)
        page.click('[data-act="task-save"]')
        page.wait_for_timeout(380)
        oe1 = page.evaluate("""() => { const s = ND.App.getState(); const T = ND.Logic.todayKey(); const D2 = ND.Logic.addDays(T, 1);
          const ser = s.tasks.find(x => x.title === '주말 대청소 준비하기');
          return {rec: s.occurrences[ND.Logic.occurrenceId(ser.id, D2)].steps.map(x => x.text + ':' + x.done), series: ser.steps.map(x => x.text)}; }""")
        if oe1['rec'] == ['창문 닦을 걸레와 세제 준비하기:false', '방마다 버릴 물건 모으기:true', '회차만 추가:false'] and oe1['series'] == ['창문 닦을 걸레와 세제 준비하기', '방마다 버릴 물건 모으기']:
            ok('회차만 수정 저장: 그 회차만 3단계(회차만 추가) · 원본 2단계 그대로')
        else:
            bad('회차만 수정 저장 이상: %s' % oe1)

        # 오늘 회차로 돌아가 전체 반복 수정: 원본에 단계 추가
        page.evaluate('(k) => { const c = document.querySelector(\'.cal-cell[data-key="\' + k + \'"]\'); if (c) c.click(); }', T)
        page.wait_for_timeout(360)
        page.evaluate("() => { const p = document.querySelector('.day-panel'); const r = Array.from(p.querySelectorAll('.task-row')).find(x => x.querySelector('.task-title').innerText === '주말 대청소 준비하기'); r.querySelector('.task-main').click(); }")
        page.wait_for_timeout(320)
        page.click('[data-act="task-scope"][data-scope="series"]')
        page.wait_for_timeout(260)
        page.fill('[data-field="stepDraft"]', '원본에 추가')
        page.click('[data-act="task-step-add"]')
        page.wait_for_timeout(220)
        page.click('[data-act="task-save"]')
        page.wait_for_timeout(380)
        se1 = page.evaluate("""() => { const s = ND.App.getState(); const T = ND.Logic.todayKey(); const D2 = ND.Logic.addDays(T, 1); const D3 = ND.Logic.addDays(T, 2);
          const ser = s.tasks.find(x => x.title === '주말 대청소 준비하기');
          return {series: ser.steps.map(x => x.text + ':' + x.done),
            recD2: s.occurrences[ND.Logic.occurrenceId(ser.id, D2)].steps.map(x => x.text),
            viewD3: ND.Logic.tasksForDate(s, D3).find(x => x.title === '주말 대청소 준비하기').steps.map(x => x.text + ':' + x.done),
            viewToday: ND.Logic.tasksForDate(s, T).find(x => x.title === '주말 대청소 준비하기').steps.map(x => x.text + ':' + x.done)}; }""")
        if (se1['series'] == ['창문 닦을 걸레와 세제 준비하기:true', '방마다 버릴 물건 모으기:true', '원본에 추가:false']
                and se1['recD2'] == ['창문 닦을 걸레와 세제 준비하기', '방마다 버릴 물건 모으기', '회차만 추가']
                and se1['viewD3'] == ['창문 닦을 걸레와 세제 준비하기:true', '방마다 버릴 물건 모으기:true', '원본에 추가:false']
                and se1['viewToday'] == ['창문 닦을 걸레와 세제 준비하기:true', '방마다 버릴 물건 모으기:true', '원본에 추가:false']):
            ok('전체 반복 수정 저장: 원본 3단계 · 회차 전용 덮어쓴 내일은 유지 · 모레/오늘 회차는 새 원본 물려받음')
        else:
            bad('전체 반복 수정 저장 이상: %s' % se1)

        # ── H. 기록 탭 · 오늘 캘린더 상세
        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"records\"]').click()")
        page.wait_for_timeout(360)
        rec = page.evaluate("""() => { const s = ND.App.getState(); const T = ND.Logic.todayKey(); const info = ND.Logic.dayInfo(s, T);
          const card = document.querySelector('.timeline .record-card');
          return {meta: card ? card.querySelector('.record-card__meta').innerText.replace(/\\s+/g, ' ').trim() : '',
            exp: '단계 ' + info.stepDone + '/' + info.stepTotal, n: document.querySelectorAll('.timeline .record-card').length}; }""")
        if rec['meta'] and rec['exp'] in rec['meta'] and rec['n'] >= 1:
            ok('기록 탭 오늘 카드: 「%s」에 「%s」 포함' % (rec['meta'], rec['exp']))
        else:
            bad('기록 카드 단계 표시 이상: %s' % rec)

        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"calendar\"]').click()")
        page.wait_for_timeout(300)
        page.evaluate("(k) => { const c = document.querySelector('.cal-cell[data-key=\"' + k + '\"]'); if (c) c.click(); }", T)
        page.wait_for_timeout(340)
        calT = page.evaluate("""() => { const p = document.querySelector('.day-panel');
          const r = Array.from(p.querySelectorAll('.task-row')).find(x => x.querySelector('.task-title').innerText === '주말 대청소 준비하기');
          return {chip: r ? r.querySelector('.task-steps-chip').innerText.replace(/\\s+/g, '') : null,
            sub: p.querySelector('.day-panel__sub').innerText.replace(/\\s+/g, ' ').trim()}; }""")
        if calT['chip'] == '2/3' and '단계 4/14' in calT['sub']:
            ok('캘린더 오늘 상세: 반복 할 일 행 칩 2/3 · 요약 줄 「%s」' % calT['sub'])
        else:
            bad('캘린더 오늘 상세 이상: %s' % calT)
        page.screenshot(path=os.path.join(OUT, '390-calendar-today.png'))

        # ── H2. 홈: 완료 숨기기 · 정렬 · 빠른 추가
        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"home\"]').click()")
        page.wait_for_timeout(320)
        page.evaluate("() => document.querySelector('[data-act=\"done-toggle\"]').click()")
        page.wait_for_timeout(300)
        hide = page.evaluate("""() => Array.from(document.querySelectorAll('.task-list .task-row')).map(r => ({t: r.querySelector('.task-title').innerText, done: r.classList.contains('is-done'), chip: r.querySelector('.task-steps-chip') ? r.querySelector('.task-steps-chip').innerText.replace(/\\s+/g, '') : null}))""")
        hidden_titles = [x['t'] for x in hide]
        if '책상 정리하기' not in hidden_titles and '아침 준비하기' in hidden_titles and '주말 대청소 준비하기' in hidden_titles:
            ok('완료 숨기기: 완료한 「책상 정리하기」 숨김 · 단계 있는 다른 할 일(0/8 · 3/3) 유지')
        else:
            bad('완료 숨기기 이상: %s' % hide)
        page.evaluate("() => document.querySelector('[data-act=\"done-toggle\"]').click()")
        page.wait_for_timeout(260)
        page.evaluate("() => document.querySelector('[data-act=\"sort-toggle\"]').click()")
        page.wait_for_timeout(260)
        srt = page.evaluate("""() => ({label: document.querySelector('[data-act="sort-toggle"]').innerText.trim(),
          rows: Array.from(document.querySelectorAll('.task-list .task-row')).map(r => ({t: r.querySelector('.task-title').innerText, all: r.querySelector('.task-steps-chip') ? r.querySelector('.task-steps-chip').classList.contains('is-all') : null}))})""")
        if srt['label'] == '중요도순' and any(x['t'] == '아침 준비하기' for x in srt['rows']):
            ok('정렬 바꾸기(중요도순) · 칩 있는 행 유지')
        else:
            bad('정렬 이상: %s' % srt)
        page.evaluate("() => document.querySelector('[data-act=\"sort-toggle\"]').click()")
        page.wait_for_timeout(220)
        page.fill('.quick-add input[name="title"]', '빠른 추가 할 일')
        page.press('.quick-add input[name="title"]', 'Enter')
        page.wait_for_timeout(340)
        qa = page.evaluate("""() => { const s = ND.App.getState(); const t = s.tasks.find(x => x.title === '빠른 추가 할 일');
          const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(r => r.querySelector('.task-title').innerText === '빠른 추가 할 일');
          return {steps: t ? t.steps : null, chip: r && r.querySelector('.task-steps-chip') ? true : false, n: s.tasks.length}; }""")
        if qa['steps'] == [] and qa['chip'] is False:
            ok('빠른 추가: 새 할 일 steps [] · 칩 없음')
        else:
            bad('빠른 추가 이상: %s' % qa)

        # ── I. 구세이브(steps 없음) 화면 마이그레이션
        page.evaluate("""() => {
          const st = ND.createState(); st.onboarded = true; st.profile = {nickname: '기헌', characterId: 'rabbit', characterName: '몽글'};
          const t = ND.Logic.todayKey();
          st.tasks.push({id: 't_legacy', title: '옛날 할 일', date: t, time: null, priority: 'normal', category: 'etc', memo: '', done: false, doneAt: null,
            notify: false, createdAt: '2026-12-01T00:00:00.000Z', updatedAt: '2026-12-01T00:00:00.000Z', repeat: null, seriesId: null, isSeries: false});
          st.routinePacks = [];
          localStorage.setItem(ND.APP.storageKey, JSON.stringify(st));
        }""")
        page.reload(wait_until='networkidle')
        page.wait_for_timeout(600)
        leg = page.evaluate("""() => { const s = ND.App.getState(); const t = s.tasks.find(x => x.title === '옛날 할 일');
          const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(r => r.querySelector('.task-title').innerText === '옛날 할 일');
          return {steps: t.steps, chip: !!(r && r.querySelector('.task-steps-chip')), rows: s.tasks.length, ver: ND.APP.version}; }""")
        if leg['steps'] == [] and leg['chip'] is False and leg['rows'] == 1 and leg['ver'] == '1.22.0':
            ok('구세이브(steps 없음) 새로고침: 빈 배열 마이그레이션 · 칩 없음 · 정상 렌더')
        else:
            bad('구세이브 화면 마이그레이션 이상: %s' % leg)
        page.evaluate("() => { const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(r => r.querySelector('.task-title').innerText === '옛날 할 일'); r.querySelector('.task-main').click(); }")
        page.wait_for_timeout(320)
        legm = page.evaluate("() => ({title: document.querySelector('#modal-title').innerText, count: document.querySelector('.task-steps__count').innerText, empty: !!document.querySelector('.task-steps__empty'), rows: document.querySelectorAll('.task-step-row').length})")
        if legm == {'title': '할 일 수정', 'count': '0/10', 'empty': True, 'rows': 0}:
            ok('구세이브 할 일 수정 모달: 「단계 나누기(선택)」 0/10 · 빈 안내')
        else:
            bad('구세이브 수정 모달 이상: %s' % legm)
        page.keyboard.press('Escape')
        page.wait_for_timeout(240)

        # ── J. 경계값(10개·긴 글자) + 390·320 레이아웃·줄바꿈·터치 영역
        page.evaluate("""(opts) => {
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
          ND.Logic.saveTask(st, {title: '열 단계 긴 준비 목록 확인하기', date: t, time: '09:30', priority: 'hard', category: 'home', memo: '메모도 함께', steps: steps});
          ND.Logic.saveTask(st, {title: '단계 없는 할 일도 함께 보기', date: t, priority: 'important', category: 'health'});
          ND.Storage.save(st); ND.App.setState(st);
          const h = document.querySelector('.nav-item[data-tab="home"]'); if (h) h.click();
        }""", {})
        page.wait_for_timeout(500)

        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.wait_for_timeout(340)
            page.evaluate("() => { const s = document.querySelector('.section-head'); if (s) s.scrollIntoView(); }")
            page.wait_for_timeout(180)
            c1 = page.evaluate(CLIP_CHECK)
            la1 = page.evaluate(LINE_ANALYZE, '#screen')
            geo = page.evaluate("""() => { const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(x => x.querySelector('.task-title').innerText === '열 단계 긴 준비 목록 확인하기');
              const chip = r.querySelector('.task-steps-chip'), focus = r.querySelector('.task-focus'), later = r.querySelector('.task-later'), main = r.querySelector('.task-main'), check = r.querySelector('.task-check');
              const R = e => { const b = e.getBoundingClientRect(); return {l: Math.round(b.left), r: Math.round(b.right), t: Math.round(b.top), b: Math.round(b.bottom), w: Math.round(b.width), h: Math.round(b.height)}; };
              return {row: R(r), chip: R(chip), chipText: chip.innerText.replace(/\\s+/g, ''), focus: focus ? R(focus) : null, later: later ? R(later) : null, main: R(main), check: R(check)}; }""")
            ov_ok = (geo['chip']['r'] <= geo['main']['r'] + 1 and geo['main']['r'] <= (geo['focus']['l'] + 1 if geo['focus'] else geo['later']['l'] + 1)
                     and geo['chip']['l'] >= geo['row']['l'] and geo['chip']['r'] <= geo['row']['r'] and geo['chip']['t'] >= geo['row']['t'] and geo['chip']['b'] <= geo['row']['b'])
            if c1['sw'] <= c1['cw'] + 1 and not c1['over']:
                ok('%d×%d 홈(10단계·긴 제목) 넘침 0' % (w, h))
            else:
                bad('%d×%d 홈 넘침: %s' % (w, h, c1['over'][:3] or c1['sw']))
            if not la1['orphans'] and not la1['mids']:
                ok('%d×%d 홈 고아 줄 0 · 단어 중간 줄바꿈 0 (텍스트 블록 %d)' % (w, h, la1['blocks']))
            else:
                bad('%d×%d 홈 줄바꿈 이상: %s %s' % (w, h, la1['orphans'][:3], la1['mids'][:3]))
            if geo['chipText'] == '4/10' and ov_ok:
                ok('%d×%d 행 칩 %s — 메타 줄 안, 행 밖으로 나가지 않고 ⚡·내일 버튼과 겹침 0 (칩 %d~%dpx · 행 %dpx)' % (w, h, geo['chipText'], geo['chip']['l'], geo['chip']['r'], geo['row']['w']))
            else:
                bad('%d×%d 칩 배치 이상: %s' % (w, h, geo))
            page.screenshot(path=os.path.join(OUT, '%d-home-10steps.png' % w))

            # 수정 모달 (10단계)
            page.evaluate("() => { const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(x => x.querySelector('.task-title').innerText === '열 단계 긴 준비 목록 확인하기'); r.querySelector('.task-main').click(); }")
            page.wait_for_timeout(360)
            m1 = page.evaluate(CLIP_CHECK)
            la2 = page.evaluate(LINE_ANALYZE, '.modal')
            mg = page.evaluate("""() => { const m = document.querySelector('.modal');
              const rows = Array.from(m.querySelectorAll('.task-step-row'));
              const R = e => { const b = e.getBoundingClientRect(); return {l: Math.round(b.left), r: Math.round(b.right), t: Math.round(b.top), b: Math.round(b.bottom), w: Math.round(b.width), h: Math.round(b.height)}; };
              const inp = rows[0].querySelector('input'), del = rows[0].querySelector('.task-step-row__del');
              const addInp = m.querySelector('.task-step-add__input'), addBtn = m.querySelector('.task-step-add__btn');
              let overlap = 0;
              rows.forEach(r => { const a = R(r.querySelector('input')), d = R(r.querySelector('.task-step-row__del')); if (a.r > d.l + 1) overlap++; });
              return {count: m.querySelector('.task-steps__count').innerText, full: m.querySelector('.task-steps__count').classList.contains('is-full'),
                off: addBtn.classList.contains('is-off'), rows: rows.length,
                inp: R(inp), del: R(del), addInp: R(addInp), addBtn: R(addBtn), overlap: overlap,
                delActs: rows.map(r => r.querySelector('.task-step-row__del').getAttribute('data-act')),
                doneNums: rows.map(r => r.querySelector('.task-step-row__num').classList.contains('is-done')).filter(Boolean).length,
                label: m.querySelector('.task-steps .field__label').innerText.trim(),
                hint: m.querySelector('.task-steps .field__hint').innerText.replace(/\\s+/g, ' ').trim()}; }""")
            if m1['sw'] <= m1['cw'] + 1 and not m1['over']:
                ok('%d×%d 수정 모달(10단계) 넘침 0' % (w, h))
            else:
                bad('%d×%d 수정 모달 넘침: %s' % (w, h, m1['over'][:3] or m1['sw']))
            if not la2['orphans'] and not la2['mids']:
                ok('%d×%d 수정 모달 고아 줄 0 · 단어 중간 줄바꿈 0 (텍스트 블록 %d)' % (w, h, la2['blocks']))
            else:
                bad('%d×%d 수정 모달 줄바꿈 이상: %s %s' % (w, h, la2['orphans'][:3], la2['mids'][:3]))
            if (mg['count'] == '10/10' and mg['full'] and mg['off'] and mg['rows'] == 10 and mg['inp']['h'] >= 44 and mg['del']['w'] >= 44
                    and mg['del']['h'] >= 44 and mg['addInp']['h'] >= 44 and mg['addBtn']['h'] >= 44 and mg['overlap'] == 0
                    and all(a == 'task-step-remove' for a in mg['delActs']) and mg['doneNums'] == 4 and mg['label'] == '단계 나누기(선택)'):
                ok('%d×%d 수정 모달: 10/10 · 추가 버튼 흐림 · 행 입력 %dpx·휴지통 %d×%d · 추가 입력 %dpx/%dpx · 겹침 0 · 완료 표시 4개' % (w, h, mg['inp']['h'], mg['del']['w'], mg['del']['h'], mg['addInp']['h'], mg['addBtn']['h']))
            else:
                bad('%d×%d 수정 모달 디테일 이상: %s' % (w, h, {k: mg[k] for k in ('count', 'full', 'off', 'rows', 'overlap', 'doneNums', 'label')}))
            page.screenshot(path=os.path.join(OUT, '%d-modal-10steps.png' % w))
            page.click('.modal__head [data-act="modal-close"]')
            page.wait_for_timeout(280)

            # 체크 시트 (10단계)
            page.evaluate("() => { const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(x => x.querySelector('.task-title').innerText === '열 단계 긴 준비 목록 확인하기'); r.querySelector('.task-steps-chip').click(); }")
            page.wait_for_timeout(360)
            s1 = page.evaluate(CLIP_CHECK)
            la3 = page.evaluate(LINE_ANALYZE, '.modal')
            sg = page.evaluate("""() => { const m = document.querySelector('.modal');
              const rows = Array.from(m.querySelectorAll('.step-row'));
              const R = e => { const b = e.getBoundingClientRect(); return {l: Math.round(b.left), r: Math.round(b.right), t: Math.round(b.top), b: Math.round(b.bottom), w: Math.round(b.width), h: Math.round(b.height)}; };
              const cnt = R(m.querySelector('.steps-sheet__count')), stt = R(m.querySelector('.steps-sheet__state'));
              const foot = Array.from(m.querySelectorAll('.modal__foot .btn')).map(x => R(x));
              return {count: m.querySelector('.steps-sheet__count').innerText.replace(/\\s+/g, ''), state: m.querySelector('.steps-sheet__state').innerText.trim(),
                rows: rows.length, firstH: Math.round(rows[0].getBoundingClientRect().height), minH: Math.min(...rows.map(r => Math.round(r.getBoundingClientRect().height))),
                doneN: rows.filter(r => r.classList.contains('is-done')).length,
                overlap: cnt.r > stt.l + 1, footH: Math.min(...foot.map(f => f.h)), footW: Math.min(...foot.map(f => f.w)),
                note: m.querySelector('.steps-sheet__note').innerText.trim(), sub: m.querySelector('.modal__sub').innerText,
                bar: m.querySelector('.bar i').style.width, scrollable: (() => { const b = m.querySelector('.modal__body'); return b.scrollHeight > b.clientHeight; })()}; }""")
            if s1['sw'] <= s1['cw'] + 1 and not s1['over']:
                ok('%d×%d 체크 시트(10단계) 넘침 0' % (w, h))
            else:
                bad('%d×%d 체크 시트 넘침: %s' % (w, h, s1['over'][:3] or s1['sw']))
            if not la3['orphans'] and not la3['mids']:
                ok('%d×%d 체크 시트 고아 줄 0 · 단어 중간 줄바꿈 0 (텍스트 블록 %d)' % (w, h, la3['blocks']))
            else:
                bad('%d×%d 체크 시트 줄바꿈 이상: %s %s' % (w, h, la3['orphans'][:3], la3['mids'][:3]))
            if (sg['count'] == '4/10' and sg['rows'] == 10 and sg['doneN'] == 4 and sg['minH'] >= 44 and not sg['overlap']
                    and sg['footH'] >= 36 and sg['bar'] == '40%' and sg['sub'] == '열 단계 긴 준비 목록 확인하기'):
                ok('%d×%d 체크 시트: 4/10 · 10행(완료 4 · 최소 높이 %dpx) · 숫자/상태 문구 겹침 0 · 막대 40%% · 하단 버튼 %d×%d 이상' % (w, h, sg['minH'], sg['footW'], sg['footH']))
            else:
                bad('%d×%d 체크 시트 디테일 이상: %s' % (w, h, {k: sg[k] for k in ('count', 'rows', 'doneN', 'minH', 'overlap', 'footH', 'bar', 'state')}))
            page.screenshot(path=os.path.join(OUT, '%d-sheet-10steps.png' % w))
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(260)

        page.set_viewport_size({'width': 390, 'height': 844})
        page.wait_for_timeout(200)

        # ── K. 최종 상태에서 클리어한 콘솔·페이지·요청 오류 (모든 조작 뒤)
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
        info = page.evaluate("""() => {
          const st = ND.createState(); st.onboarded = true; st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
          const t = ND.Logic.todayKey();
          ND.Logic.saveTask(st, {title: '단일 파일 단계 할 일', date: t, priority: 'normal', category: 'home', steps: [
            {id: 'd1', text: '단일 단계 하나', done: false}, {id: 'd2', text: '단일 단계 둘', done: false}
          ]});
          ND.Storage.save(st); ND.App.setState(st);
          const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(x => x.querySelector('.task-title').innerText === '단일 파일 단계 할 일');
          return {ver: ND.APP.version, max: ND.TASK_STEPS_MAX, chip: r ? r.querySelector('.task-steps-chip').innerText.replace(/\\s+/g, '') : null,
            xp: st.progress.xp, imgN: document.querySelectorAll('img').length}; }""")
        page.evaluate("() => { const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(x => x.querySelector('.task-title').innerText === '단일 파일 단계 할 일'); r.querySelector('.task-steps-chip').click(); }")
        page.wait_for_timeout(340)
        page.click('.step-row >> nth=0')
        page.wait_for_timeout(320)
        after = page.evaluate("""() => { const s = ND.App.getState(); const t = s.tasks.find(x => x.title === '단일 파일 단계 할 일');
          return {steps: t.steps.map(x => x.done), count: document.querySelector('.steps-sheet__count').innerText.replace(/\\s+/g, ''),
            xp: s.progress.xp, mod: document.querySelector('#modal-title').innerText}; }""")
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(260)
        # 새 할 일 모달에서 단계 추가 후 저장 (홈에는 '새 할 일' 버튼이 없어 캘린더 날짜 상세의 '할 일' 버튼으로)
        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"calendar\"]').click()")
        page.wait_for_timeout(320)
        page.evaluate("() => document.querySelector('[data-act=\"task-new\"]').click()")
        page.wait_for_timeout(320)
        page.fill('#t-title', '단일 파일 새 할 일')
        page.fill('[data-field="stepDraft"]', '단일 파일 새 단계')
        page.click('[data-act="task-step-add"]')
        page.wait_for_timeout(220)
        page.click('[data-act="task-save"]')
        page.wait_for_timeout(380)
        nw = page.evaluate("""() => { const s = ND.App.getState(); const t = s.tasks.find(x => x.title === '단일 파일 새 할 일');
          const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(x => x.querySelector('.task-title').innerText === '단일 파일 새 할 일');
          return {steps: t ? t.steps.map(x => x.text + ':' + x.done) : null, chip: r ? r.querySelector('.task-steps-chip').innerText.replace(/\\s+/g, '') : null}; }""")
        if (info['ver'] == '1.22.0' and info['max'] == 10 and info['chip'] == '0/2' and after['count'] == '1/2' and after['steps'] == [True, False]
                and after['xp'] == info['xp'] and after['mod'] == '단계 체크' and nw['steps'] == ['단일 파일 새 단계:false'] and nw['chip'] == '0/1'
                and not derr and not dfail):
            ok('dist 단일 파일: 버전 1.22.0 · 칩 0/2 → 시트에서 단계 토글(1/2 · XP 그대로) → 새 할 일에 단계 추가 저장(0/1) · 오류 0 (assets 없이)')
        else:
            bad('dist 단일 파일 이상: %s / %s / %s / err %s %s' % (info, after, nw, derr[:2], dfail[:2]))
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
    print('1.15.0 할 일 하위 체크리스트 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
