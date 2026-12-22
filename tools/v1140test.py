#!/usr/bin/env python3
"""NOAH Daily 1.16.0 신규 검증: 내 루틴 팩 (직접 만든 할 일 묶음 저장·원탭 추가).

확인 항목
  · 정적: 버전 1.33.0 · sw 캐시 noah-daily-v1.33.0-1 · data(한도 상수·routinePacks) ·
    logic(routinePack*·saveRoutinePack·deleteRoutinePack·addMyRoutinePack) · storage(검증·요약·내보내기) ·
    app(myPackSectionHtml·openPackEditor·readPackForm·modalPackEdit·packedit·my-pack-* 액션·가져오기 요약) ·
    css(내 루틴 팩 블록) · docs/v1.14.0.md·docs/v1.14.0-references.md·README · dist 1.18.0/data URI 93/용량
  · 로직: 저장·이름 정리(20자·기본 이름)·항목 정리(빈 제목 제외·60자·카테고리·중요도) ·
    최소 2개·최대 8개·최대 5팩 거부·편집(수정 저장)·없는 id·삭제 · routinePackStatus(정규화 제목) ·
    addMyRoutinePack(카테고리·중요도·시간 없음·같은 날 중복 제외·부분 제외·다른 날은 추가·XP/별 변화 0) ·
    저장 호환(구세이브 빈 배열 마이그레이션·7팩→5팩·9항목→8개·1항목 팩 건너뛰기·잘못된 카테고리/중요도 보정·긴 이름 자르기·중복 id 재발급) ·
    JSON 내보내기/가져오기 왕복(요약 개수 포함) · 초기화(기록만 초기화는 유지·전체 초기화는 비움)
  · 화면(390×844 · 320×568): 할 일 추가 모달의 「내 루틴 팩」 섹션(추천 팩 아래·날짜 위, 할 일 수정 모달엔 없음) ·
    만들기 시트(이름·2개 빈 항목·모드 seg·카테고리 6/중요도 3) · 빈 제목 거부·최소 2개 거부·항목 추가/빼기·최대 8개 안내 ·
    저장 → 할 일 모달 복귀 + 토스트 + 카드(이름·미리보기·1/5) · 오늘 할 일에서 담기(체크/해제·빈 줄 정리·기본 이름) ·
    원탭 추가(토스트·모달 유지·모두 추가됨·다시 탭 시 안내) · 부분 중복 제외 토스트 · 날짜 바꿔 추가 ·
    편집(이름·항목·중요도·긴 이름 20자) · 삭제 확인 모달(취소/지우기·추가된 할 일 유지) · 5개 가득 참 안내 ·
    구세이브 마이그레이션 · 넘침 0 · 고아 줄·단어 중간 줄바꿈 0 · 디테일 눈 검사 · 콘솔/페이지/요청 오류 0
  · dist 단일 파일(assets 없이): 1.18.0 실행 · 내 루틴 팩 만들기 → 원탭 추가 (오류 0)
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
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v1140test')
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


# ── 시드: 오늘 할 일 3개가 있는 상태 ───────────────────────────────────────
TASK_SEED = r"""(opts) => {
  opts = opts || {};
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  const t = ND.Logic.todayKey();
  ND.Logic.saveTask(st, {title: '물 1L 마시기', date: t, priority: 'important', category: 'health'});
  ND.Logic.saveTask(st, {title: '20분 산책하기', date: t, priority: 'normal', category: 'health'});
  ND.Logic.saveTask(st, {title: '책상 10분 정리', date: t, priority: 'hard', category: 'home'});
  if (opts.packs) {
    opts.packs.forEach(p => {
      const r = ND.Logic.saveRoutinePack(st, p);
      if (!r.ok) throw new Error('seed pack fail: ' + JSON.stringify(r));
    });
  }
  ND.Storage.save(st); ND.App.setState(st); window.__st = st;
  const n = document.querySelector('.nav-item[data-tab="calendar"]'); if (n) n.click();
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
    /* 한 줄 말줄임(ellipsis)은 여러 줄 검사에서 제외 */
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

# ── 로직 검증 ────────────────────────────────────────────────────────────────
LOGIC_JS = r"""() => {
  const out = {};
  const L = ND.Logic;
  function base() { const s = ND.createState(); s.onboarded = true; return s; }
  const T = L.todayKey();
  const D2 = '2027-01-05';

  /* 기본 상태 · 마이그레이션 */
  const fresh = base();
  out.fresh = Array.isArray(fresh.routinePacks) && fresh.routinePacks.length === 0;
  out.limits = [ND.ROUTINE_PACK_LIMIT, ND.ROUTINE_PACK_ITEMS_MIN, ND.ROUTINE_PACK_ITEMS_MAX, ND.ROUTINE_PACK_NAME_MAX, ND.ROUTINE_PACK_TITLE_MAX];

  /* 저장: 이름·항목 정리 */
  const s = base();
  const r1 = L.saveRoutinePack(s, { name: '  아침   준비  ', items: [
    { title: '  물  한 잔  마시기 ', category: 'health', priority: 'important' },
    { title: '5분 스트레칭', category: 'nope', priority: 'weird' },
    { title: '   ', category: 'home', priority: 'normal' }
  ]});
  out.r1 = { ok: r1.ok, updated: r1.updated, name: r1.pack && r1.pack.name, items: r1.pack && r1.pack.items,
    idPrefix: r1.pack && r1.pack.id.slice(0, 4), hasTimes: !!r1.pack.createdAt && !!r1.pack.updatedAt, len: s.routinePacks.length };

  /* 이름 20자 자르기 · 빈 이름 기본 이름 */
  const rBlank = L.saveRoutinePack(s, { name: '', items: [{ title: 'A', category: 'work', priority: 'normal' }, { title: 'B', category: 'work', priority: 'normal' }] });
  const rBlank2 = L.saveRoutinePack(s, { name: '   ', items: [{ title: 'C', category: 'work', priority: 'normal' }, { title: 'D', category: 'work', priority: 'normal' }] });
  out.defaultNames = [rBlank.pack && rBlank.pack.name, rBlank2.pack && rBlank2.pack.name];
  const sLong = base();
  const rLong = L.saveRoutinePack(sLong, { name: 'ㄱ'.repeat(40), items: [{ title: 'ㄴ'.repeat(80), category: 'etc', priority: 'normal' }, { title: '둘', category: 'etc', priority: 'normal' }] });
  out.longName = rLong.pack && rLong.pack.name.length;
  out.longItem = rLong.pack && rLong.pack.items[0].title.length;

  /* 최소 2개 · 최대 8개 */
  const sMin = base();
  const m0 = L.saveRoutinePack(sMin, { name: 'x', items: [] });
  const m1 = L.saveRoutinePack(sMin, { name: 'x', items: [{ title: '하나', category: 'etc', priority: 'normal' }] });
  const mOv = L.saveRoutinePack(sMin, { name: 'x', items: [{ title: '하나', category: 'etc', priority: 'normal' }, { title: '', category: 'etc', priority: 'normal' }] });
  out.min = { c0: m0.code, c1: m1.code, msg: m1.error, ok0: m0.ok, ok1: m1.ok, ov: mOv.code, len: sMin.routinePacks.length };
  const many = (n) => Array.from({length: n}, (_, i) => ({ title: '일 ' + (i + 1), category: 'work', priority: 'normal' }));
  const m8 = L.saveRoutinePack(sMin, { name: '여덟', items: many(8) });
  const m9 = L.saveRoutinePack(sMin, { name: '아홉', items: many(9) });
  out.max = { ok8: m8.ok, n8: m8.pack && m8.pack.items.length, ok9: m9.ok, c9: m9.code, msg9: m9.error, len: sMin.routinePacks.length };

  /* 최대 5팩 */
  const s5 = base();
  let okCount = 0;
  for (let i = 0; i < 5; i++) { const r = L.saveRoutinePack(s5, { name: '팩 ' + (i + 1), items: [{ title: '하나 ' + i, category: 'etc', priority: 'normal' }, { title: '둘 ' + i, category: 'etc', priority: 'normal' }] }); if (r.ok) okCount++; }
  const six = L.saveRoutinePack(s5, { name: '여섯째', items: [{ title: '하나', category: 'etc', priority: 'normal' }, { title: '둘', category: 'etc', priority: 'normal' }] });
  out.limit = { okCount, len: s5.routinePacks.length, sixOk: six.ok, c6: six.code, msg6: six.error };

  /* 편집(수정 저장) · 없는 id */
  const pid = s5.routinePacks[0].id;
  const ed = L.saveRoutinePack(s5, { id: pid, name: '바뀐 이름', items: [{ title: '새 항목 1', category: 'health', priority: 'hard' }, { title: '새 항목 2', category: 'home', priority: 'important' }, { title: '새 항목 3', category: 'self', priority: 'normal' }] });
  const miss = L.saveRoutinePack(s5, { id: 'rpk_nope', name: 'x', items: [{ title: 'a', category: 'etc', priority: 'normal' }, { title: 'b', category: 'etc', priority: 'normal' }] });
  out.edit = { ok: ed.ok, updated: ed.updated, name: s5.routinePacks[0].name, n: s5.routinePacks[0].items.length, first: s5.routinePacks[0].items[0],
    len: s5.routinePacks.length, missOk: miss.ok, missCode: miss.code };

  /* 삭제 */
  const del = L.deleteRoutinePack(s5, pid);
  const del2 = L.deleteRoutinePack(s5, pid);
  out.del = { ok: del.ok, len: s5.routinePacks.length, ok2: del2.ok, has: !!L.routinePackById(s5, pid) };

  /* routinePackStatus · addMyRoutinePack (중복 제외·부분 제외·다른 날·카테고리/중요도·시간 없음·XP/별 변화 0) */
  const sa = base();
  L.saveTask(sa, { title: '물한잔마시기', date: T, priority: 'normal', category: 'etc' });
  const pA = L.saveRoutinePack(sa, { name: '건강', items: [
    { title: '물 한 잔 마시기', category: 'health', priority: 'important' },
    { title: '20분 산책하기', category: 'health', priority: 'normal' },
    { title: '스트레칭', category: 'health', priority: 'hard' }
  ] }).pack;
  const st1 = L.routinePackStatus(sa, pA.id, T);
  out.status = st1.map(x => x.exists);
  const before = { xp: sa.progress.xp, points: sa.progress.points, lifetime: sa.progress.lifetimePoints, n: L.tasksForDate(sa, T).length };
  const add1 = L.addMyRoutinePack(sa, pA.id, T);
  const after = { xp: sa.progress.xp, points: sa.progress.points, lifetime: sa.progress.lifetimePoints, n: L.tasksForDate(sa, T).length };
  const addedTasks = L.tasksForDate(sa, T).filter(t => ['20분 산책하기', '스트레칭'].indexOf(t.title) >= 0)
    .map(t => ({ title: t.title, category: t.category, priority: t.priority, time: t.time, repeat: t.repeat, done: t.done }))
    .sort((a, b) => a.title < b.title ? -1 : 1);
  const add2 = L.addMyRoutinePack(sa, pA.id, T);
  const addOther = L.addMyRoutinePack(sa, pA.id, D2);
  const st2 = L.routinePackStatus(sa, pA.id, T);
  out.add = { ok: add1.ok, added: add1.added, skipped: add1.skipped, before, after,
    addedTasks, add2: { added: add2.added, skipped: add2.skipped }, other: { added: addOther.added, skipped: addOther.skipped, n: L.tasksForDate(sa, D2).length },
    statusAfter: st2.map(x => x.exists), badDate: L.addMyRoutinePack(sa, pA.id, 'nope').ok, noPack: L.addMyRoutinePack(sa, 'rpk_nope', T).ok };

  /* 8항목 팩 추가 시 8개 */
  const sb = base();
  const p8 = L.saveRoutinePack(sb, { name: '여덟', items: many(8) }).pack;
  const a8 = L.addMyRoutinePack(sb, p8.id, T);
  out.eight = { ok: a8.ok, added: a8.added.length, tasks: L.tasksForDate(sb, T).length, skipped: a8.skipped.length };

  /* 저장 호환: 구세이브(schemaVersion 2 · routinePacks 없음) → 빈 배열, 경고 없음 */
  const legacy = JSON.parse(JSON.stringify(ND.createState()));
  delete legacy.routinePacks;
  legacy.app = ND.APP.name; legacy.schemaVersion = 2; legacy.onboarded = true;
  const legacyRes = ND.Storage.validate(legacy);
  out.legacy = { ok: legacyRes.ok, arr: Array.isArray(legacyRes.state.routinePacks), len: legacyRes.state.routinePacks.length,
    warn: legacyRes.warnings.filter(w => w.indexOf('루틴') >= 0) };

  /* validate 정리: 7팩→5팩 · 9항목→8개 · 1항목 팩 건너뛰기 · 잘못된 값 보정 · 긴 이름 · 빈 이름 · 중복 id */
  const raw = JSON.parse(JSON.stringify(ND.createState()));
  raw.app = ND.APP.name; raw.schemaVersion = 2;
  const item = (i) => ({ title: '항목 ' + i, category: 'health', priority: 'normal' });
  raw.routinePacks = [];
  for (let i = 0; i < 7; i++) raw.routinePacks.push({ id: 'same', name: '팩 ' + i, items: [item(1), item(2)] });
  raw.routinePacks[0].name = '가'.repeat(30);
  raw.routinePacks[1].name = '   ';
  raw.routinePacks[1].items = Array.from({length: 9}, (_, i) => ({ title: '항목 ' + (i + 1), category: 'ZZZ', priority: 'WWW' }));
  raw.routinePacks.splice(2, 0, { id: 'one', name: '하나뿐', items: [{ title: '하나', category: 'etc', priority: 'normal' }] });
  raw.routinePacks.splice(3, 0, 'garbage');
  raw.routinePacks.splice(4, 0, { id: 'blankitems', name: '빈항목', items: [{ title: '  ', category: 'etc', priority: 'normal' }, { title: '', category: 'etc', priority: 'normal' }] });
  const val = ND.Storage.validate(raw);
  const rp = val.state.routinePacks;
  const ids = rp.map(p => p.id);
  out.sanitize = { ok: val.ok, len: rp.length, names: rp.map(p => p.name), lens: rp.map(p => p.items.length),
    idsUnique: new Set(ids).size === ids.length, idPrefixOk: ids.every(x => typeof x === 'string' && x.length > 3),
    cat1: rp[1] && rp[1].items[0].category, pr1: rp[1] && rp[1].items[0].priority,
    warns: val.warnings.filter(w => w.indexOf('루틴') >= 0) };

  /* JSON 내보내기/가져오기 왕복 + 요약 */
  const exp = ND.Storage.exportJSON(sa);
  const payload = JSON.parse(exp.text);
  const parsed = ND.Storage.parseBackup(exp.text);
  out.roundtrip = { payloadSummary: payload.summary.routinePacks, exportN: payload.data.routinePacks.length,
    ok: parsed.ok, summaryN: parsed.summary.routinePacks, stateN: parsed.state.routinePacks.length,
    same: JSON.stringify(parsed.state.routinePacks) === JSON.stringify(sa.routinePacks) };

  /* 초기화 성질: 기록만 초기화 → 루틴 팩 유지 · 전체 초기화(createState) → 빈 배열 · 성장만 초기화 → 유지 */
  const sc = base(); L.saveRoutinePack(sc, { name: '유지', items: [{ title: 'a', category: 'etc', priority: 'normal' }, { title: 'b', category: 'etc', priority: 'normal' }] });
  L.resetRecords(sc); const keep1 = sc.routinePacks.length;
  L.resetProgress(sc); const keep2 = sc.routinePacks.length;
  const fresh2 = ND.createState(); const cleared = fresh2.routinePacks.length;
  out.reset = { keep1, keep2, cleared };

  return out;
}"""


# ── 1. 정적 ───────────────────────────────────────────────────────────────
def static_checks():
    print('· 1. 정적 (버전·캐시·코드·CSS·문서·dist)')
    data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    app = open(os.path.join(ROOT, 'js', 'app.js'), encoding='utf-8').read()
    logic = open(os.path.join(ROOT, 'js', 'logic.js'), encoding='utf-8').read()
    stg = open(os.path.join(ROOT, 'js', 'storage.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'css', 'style.css'), encoding='utf-8').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    dist_path = os.path.join(ROOT, 'dist', 'noah-daily.html')
    dist = open(dist_path, encoding='utf-8').read()

    if "version: '1.33.0'" in data:
        ok('앱 버전 1.33.0')
    else:
        bad('data.js 버전이 1.33.0이 아님')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.33.0-1':
        ok('서비스워커 캐시 noah-daily-v1.33.0-1')
    else:
        bad('서비스워커 캐시 이상: %s' % (m.group(1) if m else '없음'))
    if './assets/wearables/straw.webp' in sw and './assets/rooms/bg_night.webp' in sw and '/assets/wearables/cat/' not in sw:
        ok('sw.js SHELL 유지: 방 9종·가구 40종·공용 착용 39종')
    else:
        bad('sw.js SHELL 이상')

    need_data = ["ND.ROUTINE_PACK_LIMIT = 5", "ND.ROUTINE_PACK_ITEMS_MIN = 2", "ND.ROUTINE_PACK_ITEMS_MAX = 8",
                 "ND.ROUTINE_PACK_NAME_MAX = 20", "ND.ROUTINE_PACK_TITLE_MAX = 60",
                 "routinePacks: [],    // 1.14.0 내 루틴 팩"]
    miss = [x for x in need_data if x not in data]
    if not miss:
        ok('data.js: 내 루틴 팩 상수(최대 5팩·항목 2~8개·이름 20자·항목 제목 60자) + createState routinePacks: []')
    else:
        bad('data.js 누락: %s' % miss)

    need_logic = ["routinePackCleanName: function", "routinePackDefaultName: function", "routinePackById: function",
                  "routinePackCleanItems: function", "saveRoutinePack: function", "deleteRoutinePack: function",
                  "routinePackStatus: function", "addMyRoutinePack: function",
                  "ND.ROUTINE_PACK_ITEMS_MIN", "ND.ROUTINE_PACK_ITEMS_MAX", "ND.ROUTINE_PACK_LIMIT",
                  "내 루틴 팩은 최대 ' + ND.ROUTINE_PACK_LIMIT + '개까지 저장할 수 있어요",
                  "항목은 최소 ' + ND.ROUTINE_PACK_ITEMS_MIN + '개 이상 담아 주세요",
                  "항목은 최대 ' + ND.ROUTINE_PACK_ITEMS_MAX + '개까지 담을 수 있어요",
                  "id: 'rpk_' + Math.random().toString(36).slice(2, 9)", "내 루틴 ' + n"]
    miss = [x for x in need_logic if x not in logic]
    if not miss:
        ok('logic.js: 내 루틴 팩 정리·저장(최소/최대/5팩 검증)·편집·삭제·상태·원탭 추가(addMyRoutinePack)')
    else:
        bad('logic.js 누락: %s' % miss)

    need_stg = ["raw.routinePacks", "state.routinePacks.push", "routinePacks: state.routinePacks.length",
                "routinePacks: (state.routinePacks || []).length",
                "항목이 모자란 내 루틴 팩 1건을 건너뛰었어요.", "항목이 많은 내 루틴 팩 1건은",
                "presetId('rpk_', routinePackIds)"]
    miss = [x for x in need_stg if x not in stg]
    if not miss:
        ok('storage.js: routinePacks 검증(최대 5팩·항목 2~8개·잘못된 값 보정·중복 id 재발급·경고) + 요약·내보내기 개수')
    else:
        bad('storage.js 누락: %s' % miss)

    need_app = ["function myPackSectionHtml()", "function openPackEditor(packId)", "function readPackForm()",
                "function modalPackEdit()", "'my-pack-new'", "'my-pack-edit'", "'my-pack-delete'", "'my-pack-add'",
                "'my-pack-mode'", "'my-pack-item-add'", "'my-pack-item-remove'", "'my-pack-today-toggle'", "'my-pack-save'",
                "body += myPackSectionHtml();", "m.type === 'packedit'", "packForm: null",
                "내 루틴 팩", "새 루틴 팩", "팩 저장", "수정 저장", "오늘 할 일에서 담기", "직접 적기",
                "빈 항목이 있어요", "이미 이 팩의 항목이 모두 있어요", "내 루틴 팩은 최대 '", "5개를 모두 채웠어요",
                "모두 추가됨", "루틴 팩을 지울까요?", "이미 오늘 할 일로 추가한 항목은 그대로 남아요",
                "s.routinePacks || 0", "내 루틴 팩</span>"]
    miss = [x for x in need_app if x not in app]
    if not miss:
        ok('app.js: 「내 루틴 팩」 섹션·만들기/편집 시트(packedit)·모드 seg·오늘 할 일 고르기·액션 9종·삭제 확인·가져오기 요약')
    else:
        bad('app.js 누락: %s' % miss)

    i_rec = app.find('<span class="field__label">추천 루틴 팩</span>')
    i_mine = app.find('body += myPackSectionHtml();')
    i_date = app.find('for="t-date"')
    i_if = app.find('if (!f.id) {', 0)
    if 0 < i_if < i_rec < i_mine < i_date:
        ok('app.js: 「내 루틴 팩」은 새 할 일 모달(!f.id)의 추천 루틴 팩 아래·날짜 필드 위에만 나옴')
    else:
        bad('내 루틴 팩 위치 이상: %s' % [i_if, i_rec, i_mine, i_date])

    css_need = ['/* ── 1.14.0: 내 루틴 팩', '.pack-mine__head', '.my-pack__hit', '.my-pack__tool', '.pack-empty',
                '.pack-new-btn', '.pack-item__opts', '.pack-item__sel', '.pack-pick', '.pack-pick__box',
                'grid-template-columns: minmax(0, 1fr);', 'text-wrap: pretty']
    miss = [x for x in css_need if x not in css]
    if not miss:
        ok('style.css: 1.14.0 내 루틴 팩 블록(카드·편집 항목·고르기·320 1열)')
    else:
        bad('style.css 누락: %s' % miss)

    for fn, min_kb, label in (('v1.14.0.md', 5.0, 'docs/v1.14.0.md'), ('v1.14.0-references.md', 1.0, 'docs/v1.14.0-references.md')):
        p = os.path.join(ROOT, 'docs', fn)
        if os.path.exists(p) and os.path.getsize(p) >= min_kb * 1024:
            ok('%s 문서 존재 (%.1fKB)' % (label, os.path.getsize(p) / 1024))
        else:
            bad('%s 없음/너무 짧음' % label)
    if ('1.18.0' in readme and 'docs/v1.14.0.md' in readme and '내 루틴 팩' in readme and 'v1.14.0-references.md' in readme):
        ok('README.md: 1.18.0·내 루틴 팩·docs 링크(변경 설명·레퍼런스) 반영')
    else:
        bad('README.md 1.18.0 반영 부족')
    if "version: '1.33.0'" in dist and 'saveRoutinePack' in dist and 'my-pack-add' in dist and 'modalPackEdit' in dist and '.pack-item__sel' in dist and 'routinePacks' in dist:
        ok('dist 단일 파일 1.19.0: 내 루틴 팩 코드·스타일 포함')
    else:
        bad('dist 에 1.33.0 내 루틴 팩이 없음')
    dkb = os.path.getsize(dist_path) / 1024
    duri = len(re.findall(r'data:image/(?:webp|png|jpeg);base64,', dist))
    if duri == 93 and 2596.0 < dkb < 3000:
        ok('dist: %.1fKB (1.13.0 2,596.1KB 대비 +%.1fKB) · data URI %d개(그림 자산 그대로) · 3,000KB 미만' % (dkb, dkb - 2596.1, duri))
    else:
        bad('dist 용량/데이터URI 이상: %.1fKB · %d개' % (dkb, duri))


# ── 2. 로직 ───────────────────────────────────────────────────────────────
def logic_checks(page):
    r = page.evaluate(LOGIC_JS)
    if r['fresh'] and r['limits'] == [5, 2, 8, 20, 60]:
        ok('기본 상태 routinePacks: [] · 상수 [최대 팩 5, 항목 최소 2, 최대 8, 이름 20자, 항목 제목 60자]')
    else:
        bad('기본 상태/상수 이상: %s / %s' % (r['fresh'], r['limits']))

    r1 = r['r1']
    exp_items = [{'title': '물 한 잔 마시기', 'category': 'health', 'priority': 'important', 'steps': []},
                 {'title': '5분 스트레칭', 'category': 'etc', 'priority': 'normal', 'steps': []}]
    if (r1['ok'] and r1['updated'] is False and r1['name'] == '아침 준비' and r1['items'] == exp_items
            and r1['idPrefix'] == 'rpk_' and r1['hasTimes'] and r1['len'] == 1):
        ok('saveRoutinePack: 이름 공백 정리 · 빈 제목 제외 · 카테고리/중요도 보정(없는 값→기타/보통) · rpk_ id · created/updated')
    else:
        bad('saveRoutinePack 새 팩 이상: %s' % r1)

    if r['defaultNames'] == ['내 루틴 1', '내 루틴 2']:
        ok('빈 이름 → 기본 이름 「내 루틴 1」「내 루틴 2」(아직 안 쓴 가장 작은 번호)')
    else:
        bad('기본 이름 이상: %s' % r['defaultNames'])
    if r['longName'] == 20 and r['longItem'] == 60:
        ok('긴 이름은 20자 · 긴 항목 제목은 60자로 잘림')
    else:
        bad('긴 이름/제목 자르기 이상: %s / %s' % (r['longName'], r['longItem']))

    mi = r['min']
    if (not mi['ok0'] and mi['c0'] == 'min' and not mi['ok1'] and mi['c1'] == 'min' and '최소 2개' in mi['msg']
            and mi['ov'] == 'min' and mi['len'] == 0):
        ok('항목 0~1개(빈 제목 포함) 거부: 「%s」' % mi['msg'])
    else:
        bad('최소 2개 검증 이상: %s' % mi)
    mx = r['max']
    if mx['ok8'] and mx['n8'] == 8 and not mx['ok9'] and mx['c9'] == 'max' and '최대 8개' in mx['msg9'] and mx['len'] == 1:
        ok('항목 8개 저장 성공 · 9개 거부: 「%s」' % mx['msg9'])
    else:
        bad('최대 8개 검증 이상: %s' % mx)
    lm = r['limit']
    if lm['okCount'] == 5 and lm['len'] == 5 and not lm['sixOk'] and lm['c6'] == 'limit' and '최대 5개' in lm['msg6']:
        ok('5팩까지 저장 · 6번째 거부: 「%s」' % lm['msg6'])
    else:
        bad('최대 5팩 검증 이상: %s' % lm)

    ed = r['edit']
    if (ed['ok'] and ed['updated'] is True and ed['name'] == '바뀐 이름' and ed['n'] == 3
            and ed['first'] == {'title': '새 항목 1', 'category': 'health', 'priority': 'hard', 'steps': []} and ed['len'] == 5
            and not ed['missOk'] and ed['missCode'] == 'missing'):
        ok('편집 저장(id): 이름·항목·중요도 교체 · 팩 수 유지 · 없는 id 는 missing')
    else:
        bad('편집 저장 이상: %s' % ed)
    dl = r['del']
    if dl['ok'] and dl['len'] == 4 and not dl['ok2'] and not dl['has']:
        ok('deleteRoutinePack: 한 팩 삭제 · 없는 id 삭제는 false')
    else:
        bad('삭제 이상: %s' % dl)

    st = r['status']
    ad = r['add']
    if st == [True, False, False]:
        ok('routinePackStatus: 같은 날 제목(공백 무시 "물한잔마시기")이 이미 있으면 exists=true')
    else:
        bad('routinePackStatus 이상: %s' % st)
    if (ad['ok'] and ad['added'] == ['20분 산책하기', '스트레칭'] and ad['skipped'] == ['물 한 잔 마시기']
            and ad['after']['n'] == ad['before']['n'] + 2
            and ad['after']['xp'] == ad['before']['xp'] and ad['after']['points'] == ad['before']['points']
            and ad['after']['lifetime'] == ad['before']['lifetime']):
        ok('addMyRoutinePack: 중복 1개 제외하고 2개 추가 · 할 일 +2 · XP/별/누적 별 변화 0')
    else:
        bad('addMyRoutinePack 중복 제외 이상: %s' % {k: ad[k] for k in ('ok', 'added', 'skipped', 'before', 'after')})
    exp_t = sorted([{'title': '20분 산책하기', 'category': 'health', 'priority': 'normal', 'time': None, 'repeat': None, 'done': False},
             {'title': '스트레칭', 'category': 'health', 'priority': 'hard', 'time': None, 'repeat': None, 'done': False}], key=lambda x: x['title'])
    if ad['addedTasks'] == exp_t:
        ok('추가된 할 일: 팩의 카테고리·중요도 그대로 · 시간/반복 없음 · 미완료 상태')
    else:
        bad('추가된 할 일 속성 이상: %s' % ad['addedTasks'])
    if ad['add2'] == {'added': [], 'skipped': ['물 한 잔 마시기', '20분 산책하기', '스트레칭']} and ad['statusAfter'] == [True, True, True]:
        ok('같은 날 다시 탭: 추가 0 · 모두 건너뜀 · 카드 상태 [True, True, True](모두 추가됨)')
    else:
        bad('같은 날 재추가 이상: %s / %s' % (ad['add2'], ad['statusAfter']))
    if ad['other']['added'] == ['물 한 잔 마시기', '20분 산책하기', '스트레칭'] and ad['other']['n'] == 3 and not ad['badDate'] and not ad['noPack']:
        ok('다른 날짜에는 3개 모두 추가 · 잘못된 날짜/없는 팩은 거부')
    else:
        bad('다른 날짜/오류 처리 이상: %s' % ad['other'])
    e8 = r['eight']
    if e8['ok'] and e8['added'] == 8 and e8['tasks'] == 8 and e8['skipped'] == 0:
        ok('8항목 팩 원탭 추가 → 할 일 8개')
    else:
        bad('8항목 추가 이상: %s' % e8)

    lg = r['legacy']
    if lg['ok'] and lg['arr'] and lg['len'] == 0 and lg['warn'] == []:
        ok('구세이브 마이그레이션: routinePacks 없는 저장/schemaVersion 2 백업 → 빈 배열 · 경고 0')
    else:
        bad('구세이브 마이그레이션 이상: %s' % lg)

    sn = r['sanitize']
    if (sn['ok'] and sn['len'] == 5 and sn['names'][0] == '가' * 20 and sn['names'][1] == '내 루틴 2'
            and sn['lens'][0] == 2 and sn['lens'][1] == 8 and sn['idsUnique'] and sn['idPrefixOk']
            and sn['cat1'] == 'etc' and sn['pr1'] == 'normal' and len(sn['warns']) >= 3):
        ok('Storage.validate 정리: 7팩→5팩 · 9항목→8개 · 1항목/빈 항목/비객체 건너뛰기 · 긴 이름 20자 · 빈 이름→기본 이름 · 중복 id 재발급 · 잘못된 카테고리/중요도 보정 · 경고 %d개' % len(sn['warns']))
    else:
        bad('Storage.validate 정리 이상: %s' % sn)

    rt = r['roundtrip']
    if rt['payloadSummary'] == 1 and rt['exportN'] == 1 and rt['ok'] and rt['summaryN'] == 1 and rt['stateN'] == 1 and rt['same']:
        ok('JSON 내보내기/가져오기 왕복: routinePacks 1개 그대로 복원 · 요약 개수(내보내기·가져오기) 1개')
    else:
        bad('JSON 왕복 이상: %s' % rt)

    rs = r['reset']
    if rs['keep1'] == 1 and rs['keep2'] == 1 and rs['cleared'] == 0:
        ok('초기화: 기록만/성장만 초기화엔 내 루틴 팩 유지(방·코디 프리셋과 같은 결) · 전체 초기화(createState)엔 빈 배열')
    else:
        bad('초기화 처리 이상: %s' % rs)


# ── 3. 화면 ───────────────────────────────────────────────────────────────
def browser_checks():
    print('· 2. 로직 (저장·검증·원탭 추가·마이그레이션·JSON 왕복)')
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
        print('· 3. 화면 (390×844)')

        def toast_text():
            return page.evaluate("() => Array.from(document.querySelectorAll('.toast')).map(x => x.innerText.replace(/\\n/g, ' ').trim())")

        def last_toast():
            return page.evaluate("() => { const t = Array.from(document.querySelectorAll('.toast')); return t.length ? t[t.length - 1].innerText.replace(/\\n/g, ' ').trim() : ''; }")

        def open_new_task():
            page.evaluate("() => { const b = document.querySelector('[data-act=\"task-new\"]'); if (b) b.click(); }")
            page.wait_for_timeout(260)

        def state_tasks(key_expr="ND.Logic.todayKey()"):
            return page.evaluate("() => { const s = ND.App.getState(); return ND.Logic.tasksForDate(s, %s).map(t => ({title: t.title, category: t.category, priority: t.priority})); }" % key_expr)

        def packs():
            return page.evaluate("() => ND.App.getState().routinePacks.map(p => ({id: p.id, name: p.name, n: p.items.length, items: p.items}))")

        # ── 1. 할 일 추가 모달의 「내 루틴 팩」 섹션 (빈 상태)
        page.evaluate(TASK_SEED, {})
        page.wait_for_timeout(520)
        open_new_task()
        sec = page.evaluate("""() => {
          const sec = document.querySelector('.pack-mine-field');
          if (!sec) return {ok: false};
          const rec = Array.from(document.querySelectorAll('.modal .field__label')).find(x => x.innerText.trim() === '추천 루틴 팩');
          const dateLbl = document.querySelector('#t-date');
          const p = (x, y) => !!(x && y && (x.compareDocumentPosition(y) & Node.DOCUMENT_POSITION_FOLLOWING));
          const btn = sec.querySelector('.pack-new-btn');
          return {ok: true, title: (document.querySelector('#modal-title') || {}).innerText,
            label: sec.querySelector('.field__label').innerText.trim(), count: sec.querySelector('.pack-mine__count').innerText.trim(),
            empty: sec.querySelector('.pack-empty') ? sec.querySelector('.pack-empty').innerText.replace(/\\s+/g, ' ').trim() : '',
            btn: btn ? btn.innerText.replace(/\\s+/g, ' ').trim() : '', btnH: btn ? Math.round(btn.getBoundingClientRect().height) : 0,
            afterRec: p(rec, sec), beforeDate: p(sec, dateLbl),
            hint: sec.querySelector('.field__hint') ? sec.querySelector('.field__hint').innerText.replace(/\\s+/g, ' ').trim() : '',
            recalls: Array.from(document.querySelectorAll('.pack-mine-field')).length};
        }""")
        if (sec.get('ok') and sec['title'] == '새 할 일' and sec['label'] == '내 루틴 팩' and sec['count'] == '0/5'
                and '아직 만든 루틴 팩이 없어요' in sec['empty'] and '새 루틴 팩' in sec['btn'] and sec['afterRec'] and sec['beforeDate'] and sec['recalls'] == 1):
            ok('새 할 일 모달: 「내 루틴 팩」 섹션 — 추천 루틴 팩 아래·날짜 위 · 0/5 · 빈 안내 · 「%s」 버튼(%dpx)' % (sec['btn'], sec['btnH']))
        else:
            bad('내 루틴 팩 섹션 이상: %s' % sec)
        if sec.get('btnH', 0) >= 44 and '한 번 탭하면' in sec.get('hint', ''):
            ok('「새 루틴 팩」 44px 이상 · 안내 문구: %s' % sec['hint'][:44])
        else:
            bad('새 루틴 팩 버튼/안내 이상: %s / %s' % (sec.get('btnH'), sec.get('hint')))
        clip = page.evaluate(CLIP_CHECK)
        if clip['sw'] <= clip['cw'] + 1 and not clip['over']:
            ok('390 새 할 일 모달(내 루틴 팩 빈 상태) 넘침 0')
        else:
            bad('390 새 할 일 모달 넘침: %s' % clip)
        page.screenshot(path=os.path.join(OUT, '390-task-modal-empty.png'))

        # 할 일 수정 모달에는 「내 루틴 팩」이 없음
        page.keyboard.press('Escape')
        page.wait_for_timeout(250)
        page.evaluate("""() => { const s = ND.App.getState(); window.__tid = ND.Logic.tasksForDate(s, ND.Logic.todayKey())[0].id; }""")
        page.evaluate("() => { const b = document.querySelector('[data-act=\"task-edit\"][data-id=\"' + window.__tid + '\"]'); if (b) b.click(); }")
        page.wait_for_timeout(260)
        edit_modal = page.evaluate("() => ({title: (document.querySelector('#modal-title') || {}).innerText, mine: !!document.querySelector('.pack-mine-field'), rec: !!document.querySelector('.pack-field')})")
        if edit_modal['title'] == '할 일 수정' and not edit_modal['mine'] and not edit_modal['rec']:
            ok('할 일 수정 모달에는 「내 루틴 팩」 섹션이 없음(새 할 일 모달 전용)')
        else:
            bad('할 일 수정 모달 이상: %s' % edit_modal)
        page.keyboard.press('Escape')
        page.wait_for_timeout(250)

        # ── 2. 만들기 시트: 열기·기본 2항목·모드 seg·선택지
        open_new_task()
        page.click('.pack-new-btn')
        page.wait_for_timeout(260)
        ed = page.evaluate("""() => {
          const m = document.querySelector('.modal');
          return {title: (m.querySelector('#modal-title') || {}).innerText, sub: (m.querySelector('.modal__sub') || {}).innerText,
            name: !!m.querySelector('#pack-name'), nameMax: (m.querySelector('#pack-name') || {}).getAttribute('maxlength'),
            rows: m.querySelectorAll('.pack-item').length, blankTitles: Array.from(m.querySelectorAll('[data-field="packItemTitle"]')).every(x => x.value === ''),
            titleMax: (m.querySelector('[data-field="packItemTitle"]') || {}).getAttribute('maxlength'),
            count: (m.querySelector('.pack-edit__count') || {}).innerText,
            modes: Array.from(m.querySelectorAll('.pack-edit__mode .seg__btn')).map(x => x.innerText.trim() + (x.classList.contains('is-active') ? '*' : '')),
            cats: Array.from(m.querySelectorAll('[data-field="packItemCategory"]')).slice(0,1).map(s => Array.from(s.options).map(o => o.value)),
            prs: Array.from(m.querySelectorAll('[data-field="packItemPriority"]')).slice(0,1).map(s => Array.from(s.options).map(o => o.value)),
            foot: Array.from(m.querySelectorAll('.modal__foot .btn')).map(x => x.innerText.trim()),
            addBtn: (m.querySelector('.pack-add-item') || {}).innerText.trim()};
        }""")
        if (ed['title'] == '새 루틴 팩' and '자주 하는 일을 묶어' in ed['sub'] and ed['name'] and ed['nameMax'] == '20'
                and ed['rows'] == 2 and ed['blankTitles'] and ed['titleMax'] == '60' and ed['count'] == '2/8 · 최소 2개'
                and ed['modes'] == ['직접 적기*', '오늘 할 일에서 담기'] and ed['cats'] == [['work', 'health', 'home', 'self', 'social', 'etc']]
                and ed['prs'] == [['normal', 'important', 'hard']] and ed['foot'] == ['취소', '팩 저장'] and '항목 추가' in ed['addBtn']):
            ok('새 루틴 팩 시트: 이름(20자)·항목 2줄(제목 60자·카테고리 6·중요도 3)·2/8·모드 seg 「직접 적기」/「오늘 할 일에서 담기」·하단 취소/팩 저장')
        else:
            bad('새 루틴 팩 시트 이상: %s' % ed)
        clip = page.evaluate(CLIP_CHECK)
        if clip['sw'] <= clip['cw'] + 1 and not clip['over']:
            ok('390 새 루틴 팩 시트 넘침 0')
        else:
            bad('390 새 루틴 팩 시트 넘침: %s' % clip)
        page.screenshot(path=os.path.join(OUT, '390-pack-editor-blank.png'))

        # ── 3. 빈 제목 거부 · 최소 2개 보호 · 항목 추가/빼기
        page.click('[data-act="my-pack-save"]')
        page.wait_for_timeout(200)
        t_blank = last_toast()
        still_ed = page.evaluate("() => ({title: (document.querySelector('#modal-title') || {}).innerText, n: ND.App.getState().routinePacks.length})")
        if '빈 항목이 있어요' in t_blank and still_ed['title'] == '새 루틴 팩' and still_ed['n'] == 0:
            ok('빈 항목 저장 거부: 「%s」 · 시트 유지 · 저장 0팩' % t_blank.replace('🧺 ', ''))
        else:
            bad('빈 항목 거부 이상: %s / %s' % (t_blank, still_ed))
        page.fill('[data-field="packItemTitle"][data-index="0"]', '물 한 잔 마시기')
        page.click('[data-act="my-pack-save"]')
        page.wait_for_timeout(200)
        t_blank2 = last_toast()
        if '빈 항목이 있어요' in t_blank2 and page.evaluate("() => ND.App.getState().routinePacks.length") == 0:
            ok('항목 하나만 채우고 저장 → 두 번째 빈 항목 거부')
        else:
            bad('두 번째 빈 항목 거부 이상: %s' % t_blank2)
        # 빈 항목 포커스
        focused = page.evaluate("() => document.activeElement && document.activeElement.getAttribute('data-field') === 'packItemTitle' && document.activeElement.getAttribute('data-index')")
        if focused == '1':
            ok('빈 항목 저장 시 첫 번째 빈 항목 입력칸으로 포커스 이동')
        else:
            bad('빈 항목 포커스 이상: %s' % focused)
        # 2개일 때 빼기 → 최소 2개 안내
        page.click('[data-act="my-pack-item-remove"][data-index="1"]')
        page.wait_for_timeout(180)
        rm2 = page.evaluate("() => ({rows: document.querySelectorAll('.pack-item').length})")
        if rm2['rows'] == 2 and '최소 2개' in last_toast():
            ok('항목이 2개일 때 빼기 → 「%s」 · 그대로 2줄' % last_toast().replace('🧺 ', ''))
        else:
            bad('최소 2개 보호 이상: %s / %s' % (rm2, last_toast()))
        # 추가 → 3줄, 빼기 → 2줄
        page.click('[data-act="my-pack-item-add"]')
        page.wait_for_timeout(180)
        n3 = page.evaluate("() => document.querySelectorAll('.pack-item').length")
        page.click('[data-act="my-pack-item-remove"][data-index="2"]')
        page.wait_for_timeout(180)
        n2 = page.evaluate("() => document.querySelectorAll('.pack-item').length")
        if n3 == 3 and n2 == 2:
            ok('항목 추가 → 3줄 · 빼기 → 2줄 (입력값 유지)')
        else:
            bad('항목 추가/빼기 이상: %d / %d' % (n3, n2))
        kept = page.evaluate("() => document.querySelector('[data-field=\"packItemTitle\"][data-index=\"0\"]').value")
        if kept == '물 한 잔 마시기':
            ok('항목을 더하고 빼도 적어 둔 제목 유지')
        else:
            bad('입력값 유지 이상: %s' % kept)

        # ── 4. 채워서 저장 → 할 일 모달 복귀 · 카드 표시
        page.fill('#pack-name', '아침 준비')
        page.fill('[data-field="packItemTitle"][data-index="1"]', '5분 스트레칭')
        page.select_option('[data-field="packItemCategory"][data-index="0"]', 'health')
        page.select_option('[data-field="packItemPriority"][data-index="1"]', 'important')
        page.screenshot(path=os.path.join(OUT, '390-pack-editor-filled.png'))
        page.click('[data-act="my-pack-save"]')
        page.wait_for_timeout(360)
        back = page.evaluate("""() => {
          const card = document.querySelector('.my-pack');
          return {title: (document.querySelector('#modal-title') || {}).innerText,
            count: (document.querySelector('.pack-mine__count') || {}).innerText.trim(),
            name: card ? card.querySelector('.pack-btn__name').innerText.trim() : '',
            meta: card ? card.querySelector('.pack-btn__meta').innerText.trim() : '',
            hitAct: card && card.querySelector('.my-pack__hit').getAttribute('data-act'),
            tools: card ? Array.from(card.querySelectorAll('.my-pack__tool')).map(x => x.getAttribute('data-act')) : [],
            toolH: card ? Math.round(card.querySelector('.my-pack__tool').getBoundingClientRect().height) : 0,
            toolW: card ? Math.round(card.querySelector('.my-pack__tool').getBoundingClientRect().width) : 0,
            hitH: card ? Math.round(card.querySelector('.my-pack__hit').getBoundingClientRect().height) : 0};
        }""")
        t_save = last_toast()
        if back['title'] == '새 할 일' and back['count'] == '1/5' and back['name'] == '아침 준비' and back['meta'] == '2종 · 물 한 잔 마시기 · 5분 스트레칭' and back['hitAct'] == 'my-pack-add' and back['tools'] == ['my-pack-edit', 'my-pack-delete']:
            ok('저장 → 새 할 일 모달 복귀 · 토스트 「%s」 · 카드 「%s / %s」 · 편집·삭제 아이콘 버튼' % (t_save.replace('🧺 ', ''), back['name'], back['meta']))
        else:
            bad('저장 후 카드 이상: %s / %s' % (back, t_save))
        if back['toolH'] >= 44 and back['toolW'] >= 44 and back['hitH'] >= 44:
            ok('팩 카드 터치 영역: 추가 버튼 %dpx · 편집/삭제 %d×%dpx (≥44)' % (back['hitH'], back['toolW'], back['toolH']))
        else:
            bad('팩 카드 터치 영역 이상: %s' % back)
        clip = page.evaluate(CLIP_CHECK)
        if clip['sw'] <= clip['cw'] + 1 and not clip['over']:
            ok('390 새 할 일 모달(내 루틴 팩 1개) 넘침 0')
        else:
            bad('390 새 할 일 모달(1팩) 넘침: %s' % clip)
        page.screenshot(path=os.path.join(OUT, '390-task-modal-1pack.png'))

        # ── 5. 최대 8개: 편집 시트에서 8줄까지 늘리고 9번째 안내 → 취소하면 원래 2개 유지
        page.click('[data-act="my-pack-edit"]')
        page.wait_for_timeout(260)
        ed2 = page.evaluate("""() => ({title: (document.querySelector('#modal-title') || {}).innerText,
          name: (document.querySelector('#pack-name') || {}).value,
          rows: document.querySelectorAll('.pack-item').length,
          t0: (document.querySelector('[data-field="packItemTitle"][data-index="0"]') || {}).value,
          c0: (document.querySelector('[data-field="packItemCategory"][data-index="0"]') || {}).value,
          p1: (document.querySelector('[data-field="packItemPriority"][data-index="1"]') || {}).value,
          foot: Array.from(document.querySelectorAll('.modal__foot .btn')).map(x => x.innerText.trim())})""")
        if ed2['title'] == '루틴 팩 편집' and ed2['name'] == '아침 준비' and ed2['rows'] == 2 and ed2['t0'] == '물 한 잔 마시기' and ed2['c0'] == 'health' and ed2['p1'] == 'important' and ed2['foot'] == ['취소', '수정 저장']:
            ok('편집 시트: 이름·항목 제목·카테고리·중요도 미리 채워짐 · 하단 취소/수정 저장')
        else:
            bad('편집 시트 초기값 이상: %s' % ed2)
        for _ in range(6):
            page.click('[data-act="my-pack-item-add"]')
            page.wait_for_timeout(70)
        n8 = page.evaluate("() => ({rows: document.querySelectorAll('.pack-item').length, count: (document.querySelector('.pack-edit__count') || {}).innerText, addOff: document.querySelector('.pack-add-item').classList.contains('is-off')})")
        page.click('[data-act="my-pack-item-add"]')
        page.wait_for_timeout(160)
        n9 = page.evaluate("() => document.querySelectorAll('.pack-item').length")
        if n8['rows'] == 8 and n8['count'] == '8/8 · 최소 2개' and n8['addOff'] and n9 == 8 and '최대 8개' in last_toast():
            ok('편집 시트: 항목 추가로 8줄(8/8) · 9번째 추가 → 「%s」 · 8줄 유지' % last_toast().replace('🧺 ', ''))
        else:
            bad('최대 8개 UI 이상: %s / %s / %s' % (n8, n9, last_toast()))
        # 8줄일 때 모달 본문 스크롤로 마지막 항목·추가 버튼에 닿는지
        scr = page.evaluate("""() => { const b = document.querySelector('.modal__body'); const foot = document.querySelector('.modal__foot'); b.scrollTop = b.scrollHeight;
          const add = document.querySelector('.pack-add-item'); const ra = add.getBoundingClientRect(); const rf = foot.getBoundingClientRect();
          return {scrollable: b.scrollHeight > b.clientHeight + 2, addBottom: Math.round(ra.bottom), footTop: Math.round(rf.top), scrollTop: b.scrollTop}; }""")
        if scr['scrollable'] and scr['addBottom'] <= scr['footTop'] + 1:
            ok('8줄 편집 시트: 본문 스크롤로 마지막 항목·「항목 추가」 버튼까지 닿음 (하단 버튼에 가리지 않음)')
        else:
            bad('편집 시트 스크롤 이상: %s' % scr)
        page.screenshot(path=os.path.join(OUT, '390-pack-editor-8items.png'))
        # 취소 → 새 할 일 모달 복귀 · 팩은 그대로
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(260)
        after_cancel = page.evaluate("() => ({title: (document.querySelector('#modal-title') || {}).innerText, n: ND.App.getState().routinePacks[0].items.length, name: ND.App.getState().routinePacks[0].name})")
        if after_cancel == {'title': '새 할 일', 'n': 2, 'name': '아침 준비'}:
            ok('편집 취소 → 새 할 일 모달 복귀 · 팩은 원래 2항목 그대로')
        else:
            bad('편집 취소 이상: %s' % after_cancel)

        # ── 6. 오늘 할 일에서 담기: 체크/해제 · 빈 줄 정리 · 빈 이름 기본 이름 · 저장
        page.click('.pack-new-btn')
        page.wait_for_timeout(240)
        page.click('[data-act="my-pack-mode"][data-mode="today"]')
        page.wait_for_timeout(220)
        pk = page.evaluate("""() => { const m = document.querySelector('.modal');
          const items = Array.from(m.querySelectorAll('.pack-pick'));
          return {n: items.length, mode: Array.from(m.querySelectorAll('.pack-edit__mode .seg__btn')).filter(x => x.classList.contains('is-active')).map(x => x.innerText.trim()),
            titles: items.map(x => x.querySelector('.pack-pick__title').innerText.trim()),
            metas: items.map(x => x.querySelector('.pack-pick__meta').innerText.trim()),
            checked: items.map(x => x.getAttribute('aria-checked')),
            hint: (m.querySelector('.pack-edit .field__hint') || {}).innerText || ''}; }""")
        if (pk['n'] == 3 and pk['mode'] == ['오늘 할 일에서 담기'] and all(x == 'false' for x in pk['checked'])
                and '책상 10분 정리' in ' '.join(pk['titles']) and '물 1L 마시기' in ' '.join(pk['titles']) and '20분 산책하기' in ' '.join(pk['titles'])
                and any('집안일 · 어려움' in x for x in pk['metas']) and any('건강 · 중요' in x for x in pk['metas'])):
            ok('「오늘 할 일에서 담기」: 오늘 할 일 3개 체크박스(미체크) · 제목·카테고리/중요도 표시 · seg 활성')
        else:
            bad('오늘 할 일 고르기 목록 이상: %s' % pk)
        clip = page.evaluate(CLIP_CHECK)
        if clip['sw'] <= clip['cw'] + 1 and not clip['over']:
            ok('390 오늘 할 일에서 담기 넘침 0')
        else:
            bad('390 고르기 넘침: %s' % clip)
        page.screenshot(path=os.path.join(OUT, '390-pack-editor-picker.png'))
        for i in range(3):
            page.locator('.pack-pick').nth(i).click()
            page.wait_for_timeout(130)
        picked = page.evaluate("() => ({checked: Array.from(document.querySelectorAll('.pack-pick')).map(x => x.getAttribute('aria-checked')), count: (document.querySelector('.pack-edit__count') || {}).innerText})")
        if picked['checked'] == ['true', 'true', 'true'] and picked['count'].startswith('3/8'):
            ok('3개 체크 → 모두 체크 표시 · 항목 3/8 (처음의 빈 입력줄 2개는 정리됨)')
        else:
            bad('체크 상태/개수 이상: %s' % picked)
        # 하나 해제 → 2개로
        page.locator('.pack-pick').nth(2).click()
        page.wait_for_timeout(140)
        un = page.evaluate("() => ({checked: Array.from(document.querySelectorAll('.pack-pick')).map(x => x.getAttribute('aria-checked')), count: (document.querySelector('.pack-edit__count') || {}).innerText})")
        if un['checked'] == ['true', 'true', 'false'] and un['count'].startswith('2/8'):
            ok('체크 해제 → 항목 2/8 (고르기 모드에서는 2개 아래로도 해제 가능)')
        else:
            bad('체크 해제 이상: %s' % un)
        # 다시 체크 → 3개, 이름 비운 채 저장 → 기본 이름 「내 루틴 1」
        page.locator('.pack-pick').nth(2).click()
        page.wait_for_timeout(140)
        page.click('[data-act="my-pack-save"]')
        page.wait_for_timeout(360)
        ps = packs()
        if len(ps) == 2 and ps[1]['name'] == '내 루틴 1' and ps[1]['n'] == 3 and page.evaluate("() => (document.querySelector('#modal-title') || {}).innerText") == '새 할 일':
            ok('이름을 비우고 저장 → 기본 이름 「내 루틴 1」 · 오늘 할 일 3개를 항목으로 담아 저장 · 새 할 일 모달 복귀')
        else:
            bad('고르기 저장 이상: %s' % [(p['name'], p['n']) for p in ps])
        # 카테고리·중요도가 할 일에서 그대로 왔는지
        src_ok = page.evaluate("""() => { const p = ND.App.getState().routinePacks[1]; const by = {}; p.items.forEach(it => { by[it.title] = it; });
          return by['20분 산책하기'] && by['20분 산책하기'].category === 'health' && by['20분 산책하기'].priority === 'normal'
            && by['책상 10분 정리'] && by['책상 10분 정리'].category === 'home' && by['책상 10분 정리'].priority === 'hard'
            && by['물 1L 마시기'] && by['물 1L 마시기'].priority === 'important'; }""")
        if src_ok:
            ok('오늘 할 일에서 담은 항목: 할 일의 카테고리·중요도 그대로 저장')
        else:
            bad('고르기 항목 속성 이상')

        # ── 7. 원탭 추가: 모달 유지 · 토스트 · 모두 추가됨 · 다시 탭 안내 · 날짜 지정 추가
        before_n = len(state_tasks())
        page.click('.my-pack[data-pack-id] [data-act="my-pack-add"]')
        page.wait_for_timeout(380)
        after_n = len(state_tasks())
        t_add = last_toast()
        st_ui = page.evaluate("""() => { const c = document.querySelector('.my-pack'); return {done: c.classList.contains('is-done'), meta: c.querySelector('.pack-btn__meta').innerText.trim(),
          modal: (document.querySelector('#modal-title') || {}).innerText, titleVal: (document.querySelector('#t-title') || {}).value}; }""")
        if after_n == before_n + 2 and '「아침 준비」 2개를 추가했어요' in t_add and st_ui['modal'] == '새 할 일' and st_ui['done'] and st_ui['meta'] == '모두 추가됨':
            ok('팩 카드 원탭 → 「아침 준비」 2개 추가(할 일 %d→%d) · 모달 유지 · 카드 「모두 추가됨」 · 토스트 「%s」' % (before_n, after_n, t_add.replace('🧺 ', '')))
        else:
            bad('원탭 추가 이상: %d→%d / %s / %s' % (before_n, after_n, t_add, st_ui))
        tasks_now = state_tasks()
        added_ok = any(t['title'] == '물 한 잔 마시기' and t['category'] == 'health' and t['priority'] == 'normal' for t in tasks_now) and \
                   any(t['title'] == '5분 스트레칭' and t['category'] == 'etc' and t['priority'] == 'important' for t in tasks_now)
        if added_ok:
            ok('추가된 할 일에 팩의 카테고리(건강)·중요도(중요)가 그대로 반영')
        else:
            bad('추가된 할 일 속성 이상: %s' % tasks_now)
        page.screenshot(path=os.path.join(OUT, '390-task-modal-added.png'))
        # 다시 탭 → 이미 있음 안내, 개수 그대로
        page.click('.my-pack[data-pack-id] [data-act="my-pack-add"]')
        page.wait_for_timeout(320)
        t_again = last_toast()
        if '이미 이 팩의 항목이 모두 있어요' in t_again and len(state_tasks()) == after_n:
            ok('모두 추가된 팩을 다시 탭 → 「%s」 · 할 일 수 그대로 %d' % (t_again.replace('🧺 ', ''), after_n))
        else:
            bad('재탭 안내 이상: %s / %d' % (t_again, len(state_tasks())))

        # 날짜를 바꿔 추가: 날짜 필드를 다른 날로 바꾸고 탭 → 그 날에 추가
        page.fill('#t-date', '2026-12-25')
        page.wait_for_timeout(120)
        page.click('.my-pack[data-pack-id] [data-act="my-pack-add"]')
        page.wait_for_timeout(360)
        d25 = state_tasks("'2026-12-25'")
        if len(d25) == 2 and '2개를 추가했어요' in last_toast() and len(state_tasks()) == after_n:
            ok('할 일 모달의 날짜를 2026-12-25로 바꿔 탭 → 그 날짜에 2개 추가(오늘은 그대로 %d개)' % after_n)
        else:
            bad('날짜 지정 추가 이상: %s / %s' % ([t['title'] for t in d25], last_toast()))
        # 오늘 날짜로 되돌림
        page.evaluate("() => { const s = ND.Logic.todayKey(); const inp = document.querySelector('#t-date'); inp.value = s; }")
        page.wait_for_timeout(100)

        # ── 8. 부분 중복: 직접 적기 팩(이미 있는 1 + 새 1) → 1개 추가(이미 있던 1개 제외)
        page.click('.pack-new-btn')
        page.wait_for_timeout(240)
        page.fill('#pack-name', '주말 아침')
        page.fill('[data-field="packItemTitle"][data-index="0"]', '물 한 잔 마시기')
        page.select_option('[data-field="packItemCategory"][data-index="0"]', 'health')
        page.fill('[data-field="packItemTitle"][data-index="1"]', '스트레칭 10분')
        page.select_option('[data-field="packItemPriority"][data-index="1"]', 'hard')
        page.screenshot(path=os.path.join(OUT, '390-pack-editor-filled2.png'))
        page.click('[data-act="my-pack-save"]')
        page.wait_for_timeout(340)
        n_before_partial = len(state_tasks())
        page.click('.my-pack:nth-child(3) [data-act="my-pack-add"]')
        page.wait_for_timeout(360)
        t_part = last_toast()
        if len(state_tasks()) == n_before_partial + 1 and '「주말 아침」 1개를 추가했어요' in t_part and '이미 있던 1개 제외' in t_part:
            ok('부분 중복 팩 원탭: 새 항목 1개만 추가 · 토스트 「%s」' % t_part.replace('🧺 ', ''))
        else:
            bad('부분 중복 추가 이상: %d→%d / %s' % (n_before_partial, len(state_tasks()), t_part))
        card3 = page.evaluate("() => { const c = document.querySelectorAll('.my-pack')[2]; return {meta: c.querySelector('.pack-btn__meta').innerText.trim(), done: c.classList.contains('is-done')}; }")
        if card3['meta'] == '모두 추가됨' and card3['done']:
            ok('부분 추가된 카드: 빠진 1개가 채워져 이제 「모두 추가됨」')
        else:
            bad('부분 추가 카드 상태 이상: %s' % card3)

        # ── 9. 편집: 이름 바꾸기 · 항목 제목/중요도 바꾸기 · 긴 이름 20자
        page.click('.my-pack:nth-child(1) [data-act="my-pack-edit"]')
        page.wait_for_timeout(260)
        page.fill('#pack-name', '아침 루틴')
        page.fill('[data-field="packItemTitle"][data-index="1"]', '5분 스트레칭·호흡')
        page.select_option('[data-field="packItemPriority"][data-index="1"]', 'hard')
        page.click('[data-act="my-pack-save"]')
        page.wait_for_timeout(340)
        p0 = packs()[0]
        if p0['name'] == '아침 루틴' and p0['n'] == 2 and p0['items'][1] == {'title': '5분 스트레칭·호흡', 'category': 'etc', 'priority': 'hard', 'steps': []} and '「아침 루틴」 루틴 팩을 수정했어요' in last_toast():
            ok('편집 저장: 「아침 준비」→「아침 루틴」 · 항목 제목·중요도(어려움) 변경 · 수정 토스트')
        else:
            bad('편집 저장 이상: %s / %s' % (p0, last_toast()))
        # 긴 이름 20자 제한
        page.click('.my-pack:nth-child(1) [data-act="my-pack-edit"]')
        page.wait_for_timeout(240)
        page.fill('#pack-name', '아주아주긴이름의루틴팩테스트스무글자넘기기')
        len_val = page.evaluate("() => document.querySelector('#pack-name').value.length")
        page.click('[data-act="my-pack-save"]')
        page.wait_for_timeout(320)
        p0len = len(packs()[0]['name'])
        card_long = page.evaluate("""() => { const c = document.querySelector('.my-pack .pack-btn__name'); const r = c.getBoundingClientRect(); const pr = c.closest('.my-pack__hit').getBoundingClientRect();
          return {text: c.innerText, clipped: c.scrollWidth > c.clientWidth + 1, right: Math.round(r.right), hitRight: Math.round(pr.right)}; }""")
        if len_val == 20 and p0len == 20 and card_long['right'] <= card_long['hitRight'] + 1:
            ok('긴 이름: 입력 20자 제한 · 저장 이름 20자 · 카드에서 넘침 없이 말줄임(잘림=%s)' % card_long['clipped'])
        else:
            bad('긴 이름 처리 이상: %s / %s / %s' % (len_val, p0len, card_long))
        page.screenshot(path=os.path.join(OUT, '390-task-modal-long-name.png'))

        # ── 10. 삭제 확인 모달: 취소 → 유지 · 지우기 → 삭제 · 추가된 할 일은 남음
        n_tasks_before_del = len(state_tasks())
        page.click('.my-pack:nth-child(1) .my-pack__tool--del')
        page.wait_for_timeout(260)
        cf = page.evaluate("""() => { const m = document.querySelector('.modal'); return {title: (m.querySelector('#modal-title') || {}).innerText,
          body: (m.querySelector('.modal__body') || {}).innerText.replace(/\\s+/g, ' ').trim(),
          btns: Array.from(m.querySelectorAll('.modal__foot .btn')).map(x => x.innerText.trim()), center: m.classList.contains('modal--center')}; }""")
        if ('루틴 팩을 지울까요?' in cf['title'] and '이미 오늘 할 일로 추가한 항목은 그대로 남아요' in cf['body'] and cf['btns'] == ['취소', '지우기'] and cf['center']):
            ok('삭제 확인 모달: 「%s」 · %s · 버튼 %s' % (cf['title'], cf['body'], cf['btns']))
        else:
            bad('삭제 확인 모달 이상: %s' % cf)
        page.screenshot(path=os.path.join(OUT, '390-pack-delete-confirm.png'))
        # 취소 → 새 할 일 모달로 복귀, 팩 유지
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(260)
        canc = page.evaluate("() => ({title: (document.querySelector('#modal-title') || {}).innerText, n: ND.App.getState().routinePacks.length, cards: document.querySelectorAll('.my-pack').length})")
        if canc == {'title': '새 할 일', 'n': 3, 'cards': 3}:
            ok('삭제 취소 → 새 할 일 모달 · 내 루틴 팩 3개 그대로')
        else:
            bad('삭제 취소 이상: %s' % canc)
        # 다시 삭제 → 지우기
        page.click('.my-pack:nth-child(1) .my-pack__tool--del')
        page.wait_for_timeout(240)
        page.click('.modal [data-act="confirm-ok"]')
        page.wait_for_timeout(340)
        dl = page.evaluate("() => ({title: (document.querySelector('#modal-title') || {}).innerText, n: ND.App.getState().routinePacks.length, cards: document.querySelectorAll('.my-pack').length, count: (document.querySelector('.pack-mine__count') || {}).innerText.trim(), names: ND.App.getState().routinePacks.map(p => p.name)})")
        if dl['title'] == '새 할 일' and dl['n'] == 2 and dl['cards'] == 2 and dl['count'] == '2/5' and '아침 루틴' not in dl['names'] and '주말 아침' in dl['names'] and '루틴 팩을 지웠어요' in last_toast() and '아주아주긴이름' in last_toast() and len(state_tasks()) == n_tasks_before_del:
            ok('삭제 확인 → 「지우기」: 긴 이름 팩 삭제(2/5) · 새 할 일 모달 유지 · 이미 추가한 할 일 %d개 그대로 · 토스트 「%s」' % (len(state_tasks()), last_toast().replace('🗑️ ', '')))
        else:
            bad('삭제 실행 이상: %s / %s' % (dl, last_toast()))

        # ── 11. 5개 가득 참 안내 → 하나 지우면 다시 만들 수 있음
        page.keyboard.press('Escape')
        page.wait_for_timeout(240)
        page.evaluate(TASK_SEED, {'packs': [
            {'name': 'X1', 'items': [{'title': 'x1', 'category': 'etc', 'priority': 'normal'}, {'title': 'x2', 'category': 'etc', 'priority': 'normal'}]},
            {'name': 'X2', 'items': [{'title': 'x3', 'category': 'etc', 'priority': 'normal'}, {'title': 'x4', 'category': 'etc', 'priority': 'normal'}]},
            {'name': 'X3', 'items': [{'title': 'x5', 'category': 'etc', 'priority': 'normal'}, {'title': 'x6', 'category': 'etc', 'priority': 'normal'}]},
            {'name': 'X4', 'items': [{'title': 'x7', 'category': 'etc', 'priority': 'normal'}, {'title': 'x8', 'category': 'etc', 'priority': 'normal'}]},
            {'name': 'X5', 'items': [{'title': 'x9', 'category': 'etc', 'priority': 'normal'}, {'title': 'x10', 'category': 'etc', 'priority': 'normal'}]}
        ]})
        page.wait_for_timeout(500)
        open_new_task()
        full = page.evaluate("""() => { const sec = document.querySelector('.pack-mine-field'); const b = sec.querySelector('.pack-new-btn');
          return {count: sec.querySelector('.pack-mine__count').innerText.trim(), cards: sec.querySelectorAll('.my-pack').length,
            fullBtn: b.classList.contains('is-full'), hint: sec.querySelector('.field__hint').innerText.replace(/\\s+/g, ' ').trim()}; }""")
        if full['count'] == '5/5' and full['cards'] == 5 and full['fullBtn'] and '5개를 모두 채웠어요' in full['hint']:
            ok('5팩 가득 참: 5/5 · 카드 5개 · 안내 「%s」' % full['hint'])
        else:
            bad('5팩 가득 참 표시 이상: %s' % full)
        page.evaluate("() => { const b = document.querySelector('.pack-new-btn'); b.scrollIntoView({block: 'center'}); }")
        page.wait_for_timeout(120)
        page.click('.pack-new-btn')
        page.wait_for_timeout(240)
        t_full = last_toast()
        still = page.evaluate("() => ({title: (document.querySelector('#modal-title') || {}).innerText, n: ND.App.getState().routinePacks.length})")
        if '최대 5개까지 만들 수 있어요' in t_full and still == {'title': '새 할 일', 'n': 5}:
            ok('5팩 가득 찬 채 「새 루틴 팩」 탭 → 「%s」 · 시트 안 열림' % t_full.replace('🧺 ', ''))
        else:
            bad('5팩 가득 참 안내 이상: %s / %s' % (t_full, still))
        clip = page.evaluate(CLIP_CHECK)
        if clip['sw'] <= clip['cw'] + 1 and not clip['over']:
            ok('390 새 할 일 모달(5팩) 넘침 0')
        else:
            bad('390 5팩 모달 넘침: %s' % clip)
        page.screenshot(path=os.path.join(OUT, '390-task-modal-5packs.png'))
        # 하나 지우면 다시 만들기 가능
        page.click('.my-pack:nth-child(1) .my-pack__tool--del')
        page.wait_for_timeout(220)
        page.click('.modal [data-act="confirm-ok"]')
        page.wait_for_timeout(320)
        page.click('.pack-new-btn')
        page.wait_for_timeout(240)
        reopen = page.evaluate("() => ({title: (document.querySelector('#modal-title') || {}).innerText, n: ND.App.getState().routinePacks.length, rows: document.querySelectorAll('.pack-item').length})")
        if reopen == {'title': '새 루틴 팩', 'n': 4, 'rows': 2}:
            ok('5팩에서 하나 지우면 4/5 · 「새 루틴 팩」 시트 다시 열림')
        else:
            bad('4/5 후 새 팩 열기 이상: %s' % reopen)
        page.click('.modal__head [data-act="modal-close"]')
        page.wait_for_timeout(220)
        page.click('.modal__head [data-act="modal-close"]')
        page.wait_for_timeout(220)

        # ── 12. 구세이브 마이그레이션(브라우저): routinePacks 없는 저장 → 0/5 정상
        page.evaluate("""() => { const raw = JSON.parse(localStorage.getItem(ND.APP.storageKey)); delete raw.routinePacks; localStorage.setItem(ND.APP.storageKey, JSON.stringify(raw)); }""")
        page.reload(wait_until='networkidle')
        page.wait_for_timeout(600)
        mig = page.evaluate("""() => { const s = ND.App.getState(); const n = document.querySelector('.nav-item[data-tab="calendar"]'); if (n) n.click(); return {arr: Array.isArray(s.routinePacks), len: s.routinePacks.length}; }""")
        page.wait_for_timeout(260)
        open_new_task()
        mig2 = page.evaluate("() => ({count: (document.querySelector('.pack-mine__count') || {}).innerText.trim(), empty: !!document.querySelector('.pack-mine-field .pack-empty')})")
        if mig['arr'] and mig['len'] == 0 and mig2['count'] == '0/5' and mig2['empty']:
            ok('구세이브(routinePacks 없음)로 다시 열기: 빈 배열로 마이그레이션 · 모달 0/5 · 빈 안내')
        else:
            bad('구세이브 UI 마이그레이션 이상: %s / %s' % (mig, mig2))
        page.keyboard.press('Escape')
        page.wait_for_timeout(220)

        # ── 13. 390 · 320 고아 줄·단어 중간 줄바꿈 0 · 넘침 0 · 320 레이아웃
        print('· 4. 디테일 (390·320 넘침 0 · 고아 줄 0 · 320 레이아웃)')
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.wait_for_timeout(260)
            page.evaluate(TASK_SEED, {'packs': [
                {'name': '아침 준비', 'items': [{'title': '물 한 잔 마시기', 'category': 'health', 'priority': 'important'}, {'title': '5분 스트레칭', 'category': 'health', 'priority': 'normal'}]},
                {'name': '퇴근 후 정리', 'items': [{'title': '책상 10분 정리', 'category': 'home', 'priority': 'normal'}, {'title': '내일 할 일 3개 적기', 'category': 'self', 'priority': 'important'}, {'title': '20분 산책하기', 'category': 'health', 'priority': 'normal'}]}
            ]})
            page.wait_for_timeout(500)
            open_new_task()
            orphan_all, mid_all, blocks_all = [], [], 0

            def collect(root_sel, label):
                nonlocal blocks_all
                res = page.evaluate(LINE_ANALYZE, root_sel)
                blocks_all += res.get('blocks', 0)
                orphan_all.extend(['%s %s [%s]' % (label, o['cls'], o['text']) for o in res['orphans']])
                mid_all.extend(['%s %s [%s → %s]' % (label, m['cls'], m['end'], m['next']) for m in res['mids']])
                clip = page.evaluate(CLIP_CHECK)
                if clip['sw'] > clip['cw'] + 1 or clip['over']:
                    bad('%d×%d %s 넘침: %s' % (w, h, label, clip['over'][:4] or clip['sw']))

            # 할 일 모달 (내 루틴 팩 카드 2개)
            page.evaluate("() => { const b = document.querySelector('.pack-mine-field'); if (b) b.scrollIntoView({block: 'center'}); }")
            page.wait_for_timeout(120)
            collect('.modal', '%d 할 일 모달' % w)
            page.screenshot(path=os.path.join(OUT, 'task-modal-%d.png' % w))
            # 320: 카드 아이콘 버튼·추가 버튼 겹침/크기
            if w == 320:
                geo = page.evaluate("""() => { const c = document.querySelector('.my-pack'); const hit = c.querySelector('.my-pack__hit').getBoundingClientRect();
                  const tools = Array.from(c.querySelectorAll('.my-pack__tool')).map(t => { const r = t.getBoundingClientRect(); return {w: Math.round(r.width), h: Math.round(r.height), left: Math.round(r.left), right: Math.round(r.right)}; });
                  return {hitRight: Math.round(hit.right), hitLeft: Math.round(hit.left), hitH: Math.round(hit.height), tools,
                    overlap: tools.some(t => t.left < hit.right - 1) || (tools.length === 2 && tools[1].left < tools[0].right - 1)}; }""")
                if geo['hitH'] >= 44 and all(t['w'] >= 44 and t['h'] >= 44 for t in geo['tools']) and not geo['overlap'] and geo['hitLeft'] >= 0:
                    ok('320 팩 카드: 추가 버튼 높이 %dpx · 편집/삭제 44×44px · 겹침 없음' % geo['hitH'])
                else:
                    bad('320 팩 카드 배치 이상: %s' % geo)
            # 편집 시트 (직접 적기)
            page.click('.pack-new-btn')
            page.wait_for_timeout(240)
            page.fill('#pack-name', '아침 준비')
            page.fill('[data-field="packItemTitle"][data-index="0"]', '물 한 잔 마시기')
            page.fill('[data-field="packItemTitle"][data-index="1"]', '5분 스트레칭')
            collect('.modal', '%d 편집 시트' % w)
            page.screenshot(path=os.path.join(OUT, 'pack-editor-%d.png' % w))
            if w == 320:
                ov = page.evaluate("""() => { const out = []; document.querySelectorAll('.pack-item').forEach((row, i) => {
                    const kids = Array.from(row.querySelectorAll('input, select, button'));
                    for (let a = 0; a < kids.length; a++) for (let c = a + 1; c < kids.length; c++) {
                      const r1 = kids[a].getBoundingClientRect(), r2 = kids[c].getBoundingClientRect();
                      if (r1.left < r2.right - 1 && r2.left < r1.right - 1 && r1.top < r2.bottom - 1 && r2.top < r1.bottom - 1) out.push([i, a, c]);
                    }
                    const sels = Array.from(row.querySelectorAll('select'));
                    if (sels.length === 2) { const a = sels[0].getBoundingClientRect(), b = sels[1].getBoundingClientRect(); out.push([i, 'selHi', Math.round(a.height), Math.round(b.height)]); }
                  });
                  const sels = Array.from(document.querySelector('.pack-item').querySelectorAll('select'));
                  return {over: out.filter(x => x.length === 3 && typeof x[1] === 'number'), heights: sels.map(s => Math.round(s.getBoundingClientRect().height)), modeBtns: Array.from(document.querySelectorAll('.pack-edit__mode .seg__btn')).map(b => b.innerText.trim())}; }""")
                if not ov['over'] and all(x >= 44 for x in ov['heights']) and ov['modeBtns'] == ['직접 적기', '오늘 할 일에서 담기']:
                    ok('320 편집 시트: 항목 입력·선택 겹침 0 · 카테고리/중요도 선택 위아래 1열(높이 %s) · 모드 seg 한 줄' % ov['heights'])
                else:
                    bad('320 편집 시트 배치 이상: %s' % ov)
                # 320 하단 버튼 한 줄
                foots = page.evaluate("() => Array.from(document.querySelectorAll('.modal .modal__foot .btn')).map(b => { const r = b.getBoundingClientRect(); return {t: b.innerText.trim(), h: Math.round(r.height), sw: b.scrollWidth, cw: b.clientWidth}; })")
                if [f['t'] for f in foots] == ['취소', '팩 저장'] and all(f['sw'] <= f['cw'] + 1 and f['h'] <= 54 for f in foots):
                    ok('320 편집 시트 하단 버튼(취소 · 팩 저장) 한 줄 유지')
                else:
                    bad('320 하단 버튼 이상: %s' % foots)
            # 오늘 할 일에서 담기
            page.click('[data-act="my-pack-mode"][data-mode="today"]')
            page.wait_for_timeout(220)
            collect('.modal', '%d 고르기' % w)
            page.screenshot(path=os.path.join(OUT, 'pack-picker-%d.png' % w))
            if w == 320:
                gp = page.evaluate("""() => { const m = document.querySelector('.modal'); const btns = Array.from(m.querySelectorAll('.pack-edit__mode .seg__btn')).map(b => { const r = b.getBoundingClientRect(); return {t: b.innerText.trim(), h: Math.round(r.height), oneLine: b.scrollHeight <= b.clientHeight + 1}; });
                  const picks = Array.from(m.querySelectorAll('.pack-pick')).map(p => { const r = p.getBoundingClientRect(); return {h: Math.round(r.height), right: Math.round(r.right)}; });
                  return {btns, picks, vw: window.innerWidth}; }""")
                if all(b['oneLine'] and b['h'] >= 44 for b in gp['btns']) and all(p['h'] >= 44 and p['right'] <= gp['vw'] for p in gp['picks']):
                    ok('320 고르기: 모드 seg 한 줄(높이 ≥44) · 할 일 행 높이 ≥44 · 화면 안에 들어옴')
                else:
                    bad('320 고르기 배치 이상: %s' % gp)
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(240)
            page.click('.modal__head [data-act="modal-close"]')
            page.wait_for_timeout(220)
            if not orphan_all and not mid_all:
                ok('%d×%d 고아 줄 0 · 단어 중간 줄바꿈 0 (할 일 모달 + 편집 시트 + 고르기 · 여러 줄 문단 %d곳)' % (w, h, blocks_all))
            else:
                bad('%d×%d 줄바꿈 이상 — 고아 %s / 중간 %s' % (w, h, orphan_all[:4], mid_all[:4]))
        if not any('넘침' in x for x in issues):
            ok('390×844 · 320×568 내 루틴 팩 화면 넘침 0')

        # ── 14. dist 단일 파일 (assets 없이)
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
        dpage.evaluate(TASK_SEED, {})
        dpage.wait_for_timeout(520)
        d = dpage.evaluate("() => ({ver: ND.APP.version})")
        dpage.evaluate("() => { const b = document.querySelector('[data-act=\"task-new\"]'); if (b) b.click(); }")
        dpage.wait_for_timeout(260)
        dpage.click('.pack-new-btn')
        dpage.wait_for_timeout(240)
        dpage.click('[data-act="my-pack-mode"][data-mode="today"]')
        dpage.wait_for_timeout(220)
        for i in range(2):
            dpage.locator('.pack-pick').nth(i).click()
            dpage.wait_for_timeout(130)
        dpage.fill('#pack-name', '단일 파일 팩')
        dpage.click('[data-act="my-pack-save"]')
        dpage.wait_for_timeout(340)
        # 오늘 할 일에서 담은 팩이라 오늘 날짜엔 이미 있음 -> 날짜를 2027-01-05로 바꿔 원탭 추가
        dpage.fill('#t-date', '2027-01-05')
        dpage.wait_for_timeout(120)
        dpage.click('.my-pack[data-pack-id] [data-act="my-pack-add"]')
        dpage.wait_for_timeout(360)
        dr = dpage.evaluate("""() => { const s = ND.App.getState(); const t = ND.Logic.todayKey();
          return {packs: s.routinePacks.map(p => p.name + ':' + p.items.length), tasks: ND.Logic.tasksForDate(s, t).length,
            added: ND.Logic.tasksForDate(s, '2027-01-05').map(x => x.title),
            title: (document.querySelector('#modal-title') || {}).innerText, done: !!document.querySelector('.my-pack.is-done'),
            toast: Array.from(document.querySelectorAll('.toast')).map(x => x.innerText.replace(/\\n/g, ' ')).join(' | ')}; }""")
        if d['ver'] == '1.33.0' and dr['packs'] == ['단일 파일 팩:2'] and dr['tasks'] == 3 and len(dr['added']) == 2 and dr['title'] == '새 할 일' and dr['done'] and '2개를 추가했어요' in dr['toast'] and not derr and not dfail:
            ok('dist 단일 파일: 버전 1.33.0 · 「오늘 할 일에서 담기」로 팩 저장 → 날짜를 바꿔 원탭 추가(2027-01-05에 2개) · 모달 유지 · 오류 0 (assets 없이)')
        else:
            bad('dist 단일 파일 이상: %s / %s err=%s fail=%s' % (d, dr, derr[:2], dfail[:2]))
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
    print('스크린샷: %s' % OUT)
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗ ' + i)
        sys.exit(1)
    print('1.18.0 내 루틴 팩 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
