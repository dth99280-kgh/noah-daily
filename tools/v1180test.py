#!/usr/bin/env python3
"""NOAH Daily 1.18.0 신규 검증: 기록 검색 (일기·할 일·습관).

확인 항목
  · 정적: 버전 1.28.0 · sw 캐시 noah-daily-v1.28.0-1 · data(SEARCH_LIMIT 100 · SEARCH_SNIPPET 72) ·
    logic(searchKey·searchSnippet·searchMatchRanges·habitSearchDate·seriesSearchDate·searchRecords) ·
    app(SEARCH_SCOPES·recordSearchHtml·searchResultsHtml·searchItemHtml·searchEmptyHtml·searchGuideHtml·
    searchHighlightHtml·updateSearchView·openDayDetail·search-open/scope/scope-all/clear·recordSearch 입력) ·
    index.html i-search · css(1.18.0: 기록 검색 블록 · 44px · keep-all) · docs/v1.18.0.md·docs/v1.18.0-references.md·
    README · dist 1.18.0/data URI 93/용량
  · 로직: 검색어 정규화(앞뒤·여러 칸 공백·대소문자) · 일기(log.note) · 할 일 제목/단계/메모 · 습관 이름 ·
    반복 일정(가장 가까운 예정일) · 회차 제목 변경(occurrence) · 보관 습관 제외 · 날짜 내림차순 ·
    같은 날 종류 순서(일기→할 일→습관) · 범위 필터(전체/일기/할 일/습관) · counts/allTotal · 0건 ·
    45일 타임라인 밖 지난 날짜 · 미래 날짜 · 100개 상한(limited) · snippet(일치 부분 드러나게 잘라 보여 줌) ·
    matchRanges(대소문자 무시·겹치지 않게) · habitSearchDate(요일 반복·만든 날 전·후) ·
    seriesSearchDate(매일·매주·격주·매월) · 상태 변경 0(XP·별·원장·업적·logs·tasks 그대로)
  · 화면(390×844 · 320×568): 검색 전 안내(입력 48px·지우기 44px·범위 칩 44px·placeholder·aria) ·
    입력 노드 유지(IME 조합 시뮬레이션 중 같은 입력칸·포커스·값 유지) · 결과(개수·날짜·종류 칩·<mark> 강조·
    단계/메모 상세 강조·메타) · 범위 칩(결과·aria-pressed·입력값 유지) · 다른 범위 안내+전체에서 보기 ·
    결과 없음 · 지우기(값 비움·포커스·안내 복귀·기록 영역 복귀) · 일기 결과 → 일기 시트(모달) ·
    할 일/습관/반복 결과 → 캘린더 날짜 상세(상세 패널 보이게 스크롤) · 기록 탭 복귀 시 검색 유지 ·
    긴 제목 120자·긴 일기 500자(일치 부분 잘림 없음) · 100개 상한 문구 · 390/320 넘침 0 · 고아 줄 0 ·
    단어 중간 줄바꿈 0 · 콘솔·페이지·요청 오류 0
  · dist 단일 파일(assets 없이): 1.18.0 실행 · 검색 결과·강조·범위 칩·일기 모달·캘린더 이동 · 오류 0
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
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v1180test')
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
SEED = r"""(opts) => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  const L = ND.Logic, T = L.todayKey();
  const d1 = L.addDays(T, -1), d2 = L.addDays(T, -2), d3 = L.addDays(T, -3), d4 = L.addDays(T, -4),
        d5 = L.addDays(T, -5), d50 = L.addDays(T, -50), dNext = L.addDays(T, 2);
  L.setNote(st, T, '물 1L 마시고 보고서 마무리한 날'); L.setMood(st, T, 5);
  L.setNote(st, d1, '비 오는 날 창밖 풍경');
  L.setNote(st, d3, '오후에 운동하고 단백질 챙겨 먹기');
  L.setNote(st, d50, '가을 산책길에서 물소리 듣기');
  L.setNote(st, d2, 'Noah Daily UI 개선');
  L.setNote(st, d5, '물 <b>강조</b> & 테스트');
  L.setMood(st, d4, 4);
  const t1 = L.saveTask(st, {title: '물 1L 마시기', date: T, time: '09:00', priority: 'important', category: 'health',
    memo: '깨끗한 컵 사용하기', steps: [{text: '주전자 물 채우기', done: true}, {text: '물컵 꺼내기', done: false}]}).task;
  t1.done = true;
  L.saveTask(st, {title: '보고서 초안 쓰기', date: d2, time: '10:00', priority: 'important', category: 'work', memo: '', steps: []});
  L.saveTask(st, {title: '오래된 사진 정리', date: d50, time: '', priority: 'normal', category: 'home', memo: '', steps: []});
  L.saveTask(st, {title: '치과 예약 확인', date: dNext, time: '', priority: 'normal', category: 'health', memo: '', steps: []});
  L.saveTask(st, {title: '매일 스트레칭', date: L.addDays(T, -10), time: '', priority: 'normal', category: 'health', memo: '', steps: [],
    repeat: {freq: 'daily', interval: 1}});
  const walk = L.saveTask(st, {title: '저녁 산책', date: L.addDays(T, -5), time: '', priority: 'normal', category: 'health', memo: '', steps: [],
    repeat: {freq: 'daily', interval: 1}}).task;
  const oid = L.occurrenceId(walk.id, d1);
  st.occurrences[oid] = {id: oid, seriesId: walk.id, date: d1, title: '친구와 산책', done: true, doneAt: d1 + 'T10:00:00.000Z', skipped: false};
  L.saveHabit(st, {title: '하루 20분 운동', days: [0,1,2,3,4,5,6], category: 'health'});
  const hWater = L.saveHabit(st, {title: '물 많이 마시기', days: [1,3,5], category: 'health'}).habit;
  hWater.createdAt = '2026-11-01T00:00:00.000Z';
  const hOld = L.saveHabit(st, {title: '옛 운동 습관', days: [0,1,2,3,4,5,6], category: 'health'}).habit;
  hOld.archived = true;
  ND.Storage.save(st); ND.App.setState(st);
  window.__seed = {T, d1, d2, d3, d4, d5, d50, dNext, habitWaterDate: L.habitSearchDate(hWater, T), t1: t1.id, walk: walk.id};
  const r = document.querySelector('.nav-item[data-tab="records"]'); if (r) r.click();
}"""

LONG_SEED = r"""(opts) => {
  const st = ND.App.getState();
  const L = ND.Logic, T = L.todayKey();
  const longTitle = '가'.repeat(10) + '끝단어' + '나'.repeat(107);
  L.saveTask(st, {title: longTitle + '나', date: T, time: '', priority: 'normal', category: 'work', memo: '', steps: []});
  L.setNote(st, L.addDays(T, -1), '처음 ' + '다'.repeat(150) + ' 가운데단어 ' + '라'.repeat(200) + ' 끝');
  L.setNote(st, L.addDays(T, -2), '짧은 일기 메모');
  ND.Storage.save(st); ND.App.setState(st);
  document.querySelector('.nav-item[data-tab="records"]').click();
  window.__long = {title: longTitle, note: st.logs[L.addDays(T, -1)].note};
}"""

LIMIT_SEED = r"""(opts) => {
  const st = ND.App.getState();
  const L = ND.Logic, T = L.todayKey();
  for (let i = 0; i < 130; i++) L.setNote(st, L.addDays(T, -i), '기록 ' + i + ' 일기');
  ND.Storage.save(st); ND.App.setState(st);
  document.querySelector('.nav-item[data-tab="records"]').click();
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
    app = open(os.path.join(ROOT, 'js', 'app.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'css', 'style.css'), encoding='utf-8').read()
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    dist_path = os.path.join(ROOT, 'dist', 'noah-daily.html')
    dist = open(dist_path, encoding='utf-8').read()

    if "version: '1.28.0'" in data:
        ok('앱 버전 1.28.0')
    else:
        bad('data.js 버전이 1.28.0이 아님')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.28.0-1':
        ok('서비스워커 캐시 noah-daily-v1.28.0-1')
    else:
        bad('서비스워커 캐시 이상: %s' % (m.group(1) if m else '없음'))
    if './js/app.js' in sw and './js/logic.js' in sw and './js/storage.js' in sw and './css/style.css' in sw:
        ok('sw.js SHELL 유지 (app·logic·storage·style 포함)')
    else:
        bad('sw.js SHELL 누락')

    need_data = ['ND.SEARCH_LIMIT = 100', 'ND.SEARCH_SNIPPET = 72']
    miss = [n for n in need_data if n not in data]
    if not miss:
        ok('data.js: 검색 상수(SEARCH_LIMIT 100 · SEARCH_SNIPPET 72)')
    else:
        bad('data.js 누락: %s' % ', '.join(miss))

    need_logic = ['searchKey: function', 'searchSnippet: function', 'searchMatchRanges: function',
                  'habitSearchDate: function', 'seriesSearchDate: function', 'searchRecords: function',
                  'function searchNorm', 'function searchKeyOf', 'ND.SEARCH_LIMIT || 100',
                  "via: 'title'", "via: 'step'", "via: 'memo'", 'rec.skipped', 'h.archived',
                  'kindOrder = { diary: 0, task: 1, habit: 2 }', 'out.limited = Math.max(0, out.total - out.items.length)']
    miss = [n for n in need_logic if n not in logic]
    if not miss:
        ok('logic.js: searchKey·searchSnippet·searchMatchRanges·habitSearchDate·seriesSearchDate·searchRecords(제목/단계/메모 · occurrence · archived 제외 · 100 상한)')
    else:
        bad('logic.js 누락: %s' % ', '.join(miss))

    need_app = ['SEARCH_SCOPES', 'searchQuery:', 'searchScope:', 'function recordSearchHtml', 'function searchResultsHtml',
                'function searchItemHtml', 'function searchEmptyHtml', 'function searchGuideHtml',
                'function searchHighlightHtml', 'function updateSearchView', 'function openDayDetail',
                "'search-scope':", "'search-scope-all':", "'search-clear':", "'search-open':",
                "field === 'recordSearch'", "placeholder=\"일기·할 일 검색\"", 'aria-label="일기·할 일 검색"',
                'aria-label="검색어 지우기"', '<mark class="search-mark">', 'id="record-search-results"',
                'aria-live="polite"', "id=\"records-tab\"", 'records-rest', '찾고 싶은 단어를 입력해 보세요',
                '검색 결과가 없어요', '다른 범위에 ', '전체에서 보기', '검색 결과 <b>', '개만 보여요']
    miss = [n for n in need_app if n not in app]
    if not miss:
        ok('app.js: 기록 검색 UI(recordSearchHtml·결과·강조·빈 상태·안내) · updateSearchView(결과 상자만 갱신) · openDayDetail · ACTIONS 4종 · recordSearch 입력')
    else:
        bad('app.js 누락: %s' % ', '.join(miss))

    if 'id="i-search"' in html and 'id="i-note"' in html:
        ok('index.html: i-search 기호 추가(기존 기호 유지)')
    else:
        bad('index.html i-search 기호 없음')

    need_css = ['1.18.0: 기록 검색', '.record-search__input', '.record-search__clear', '.record-search__scope',
                '.records-tab.is-searching .records-rest', '.search-guide', '.search-summary', '.search-list',
                '.search-item', '.search-mark', '.search-chip--diary', '.search-chip--task', '.search-chip--habit',
                '.search-empty .btn', 'min-height: 48px', 'width: var(--tap)']
    miss = [n for n in need_css if n not in css]
    if not miss and css.count('@media (max-width: 360px)') >= 3:
        ok('style.css: 1.18.0 블록(입력 48px·지우기 44px·범위 칩 44px·결과 카드·강조·빈 상태·360 이하 보정)')
    else:
        bad('style.css 누락: %s' % ', '.join(miss))
    if 'word-break: keep-all;' in css[css.find('1.18.0: 기록 검색'):]:
        ok('style.css: 1.18.0 새 텍스트 줄바꿈 보정(keep-all · overflow-wrap)')
    else:
        bad('style.css 1.18.0 줄바꿈 보정 누락')

    for fn, min_kb, label in (('v1.18.0.md', 5.0, 'docs/v1.18.0.md'), ('v1.18.0-references.md', 1.0, 'docs/v1.18.0-references.md')):
        p = os.path.join(ROOT, 'docs', fn)
        if os.path.exists(p) and os.path.getsize(p) >= min_kb * 1024:
            ok('%s 문서 존재 (%.1fKB)' % (label, os.path.getsize(p) / 1024))
        else:
            bad('%s 없음/너무 짧음' % label)
    ref = open(os.path.join(ROOT, 'docs', 'v1.18.0-references.md'), encoding='utf-8').read()
    names = ['Google Keep', 'Apple Notes', 'Microsoft To Do', 'Todoist', 'Day One', 'TickTick']
    miss = [n for n in names if n not in ref]
    if not miss and 'https://' in ref:
        ok('docs/v1.18.0-references.md: 할 일·일기 앱 검색 사례 6곳(%s) 공개 도움말 링크' % ', '.join(names))
    else:
        bad('레퍼런스 누락: %s' % ', '.join(miss))
    if ('1.18.0' in readme and 'docs/v1.18.0.md' in readme and 'v1.18.0-references.md' in readme
            and '기록 검색' in readme and '검색' in readme and 'docs/v1.17.0.md' in readme):
        ok('README.md: 1.18.0·기록 검색·docs 링크(변경 설명·레퍼런스) 반영 · 이전 문서 링크 유지')
    else:
        bad('README.md 1.18.0 반영 부족')
    if ("version: '1.28.0'" in dist and 'searchRecords' in dist and 'recordSearchHtml' in dist
            and 'search-mark' in dist and 'record-search__input' in dist and 'id="i-search"' in dist):
        ok('dist 단일 파일 1.19.0: 기록 검색 코드·스타일·i-search 기호 포함')
    else:
        bad('dist 에 1.28.0 검색 기능이 없음')
    dkb = os.path.getsize(dist_path) / 1024
    duri = len(re.findall(r'data:image/(?:webp|png|jpeg);base64,', dist))
    if duri == 93 and 2650 < dkb < 2900:
        ok('dist: %.1fKB (1.17.0 2,681.9KB 대비 %+.1fKB) · data URI %d개(그림 자산 그대로) · 2,900KB 미만' % (dkb, dkb - 2681.9, duri))
    else:
        bad('dist 용량/데이터URI 이상: %.1fKB · %d개' % (dkb, duri))


# ── 2. 로직 검증 ────────────────────────────────────────────────────────────
LOGIC_JS = r"""() => {
  const out = {};
  const L = ND.Logic;
  const T = L.todayKey();
  const d1 = L.addDays(T, -1), d2 = L.addDays(T, -2), d3 = L.addDays(T, -3), d4 = L.addDays(T, -4),
        d5 = L.addDays(T, -5), d50 = L.addDays(T, -50), dNext = L.addDays(T, 2);

  function base() { const s = ND.createState(); s.onboarded = true; return s; }
  /* 시드 상태 직접 구성 */
  function seeded() {
    const s = base();
    L.setNote(s, T, '물 1L 마시고 보고서 마무리한 날'); L.setMood(s, T, 5);
    L.setNote(s, d1, '비 오는 날 창밖 풍경');
    L.setNote(s, d3, '오후에 운동하고 단백질 챙겨 먹기');
    L.setNote(s, d50, '가을 산책길에서 물소리 듣기');
    L.setNote(s, d2, 'Noah Daily UI 개선');
    L.setNote(s, d5, '물 <b>강조</b> & 테스트');
    L.setMood(s, d4, 4);
    const t1 = L.saveTask(s, {title: '물 1L 마시기', date: T, time: '09:00', priority: 'important', category: 'health',
      memo: '깨끗한 컵 사용하기', steps: [{text: '주전자 물 채우기', done: true}, {text: '물컵 꺼내기', done: false}]}).task;
    t1.done = true;
    L.saveTask(s, {title: '보고서 초안 쓰기', date: d2, time: '10:00', priority: 'important', category: 'work', memo: '', steps: []});
    L.saveTask(s, {title: '오래된 사진 정리', date: d50, time: '', priority: 'normal', category: 'home', memo: '', steps: []});
    L.saveTask(s, {title: '치과 예약 확인', date: dNext, time: '', priority: 'normal', category: 'health', memo: '', steps: []});
    L.saveTask(s, {title: '매일 스트레칭', date: L.addDays(T, -10), time: '', priority: 'normal', category: 'health', memo: '', steps: [], repeat: {freq: 'daily', interval: 1}});
    const walk = L.saveTask(s, {title: '저녁 산책', date: L.addDays(T, -5), time: '', priority: 'normal', category: 'health', memo: '', steps: [], repeat: {freq: 'daily', interval: 1}}).task;
    const oid = L.occurrenceId(walk.id, d1);
    s.occurrences[oid] = {id: oid, seriesId: walk.id, date: d1, title: '친구와 산책', done: true, doneAt: d1 + 'T10:00:00.000Z', skipped: false};
    L.saveHabit(s, {title: '하루 20분 운동', days: [0,1,2,3,4,5,6], category: 'health'});
    const hWater = L.saveHabit(s, {title: '물 많이 마시기', days: [1,3,5], category: 'health'}).habit;
    hWater.createdAt = '2026-11-01T00:00:00.000Z';
    const hOld = L.saveHabit(s, {title: '옛 운동 습관', days: [0,1,2,3,4,5,6], category: 'health'}).habit;
    hOld.archived = true;
    return {s: s, oid: oid, walk: walk.id};
  }
  const S = seeded();
  const s = S.s;
  const snapBefore = JSON.stringify(s);

  /* 0) 빈 검색어·정규화 */
  const e0 = L.searchRecords(s, '', 'all');
  const e1 = L.searchRecords(s, '   ', 'diary');
  out.empty = {empty: e0.empty, total: e0.total, items: e0.items.length, count0: e0.counts.diary,
    scopeUnknown: L.searchRecords(s, '물', 'weird').scope, emptyScopeOk: L.searchRecords(s, '물', 'habit').scope,
    key1: L.searchKey('  Noah   Daily  '), key2: L.searchKey('  물  '), key3: L.searchKey(null)};

  /* 1) '물' — 일기 3 · 할 일 1 · 습관 1 (최신 날짜순 · 같은 날 종류 순서) */
  const w = L.searchRecords(s, '물', 'all');
  out.water = {total: w.total, allTotal: w.allTotal, counts: w.counts, limited: w.limited,
    kinds: w.items.map(x => x.kind).join(','), dates: w.items.map(x => x.date),
    titles: w.items.map(x => x.title), d5: d5, d50: d50,
    habitDate: L.habitSearchDate(s.habits.find(h => h.title === '물 많이 마시기'), T),
    expectedHabitDate: (function () { const h = s.habits.find(x => x.title === '물 많이 마시기'); return L.habitSearchDate(h, T); })(),
    taskDone: w.items.find(x => x.kind === 'task').done, taskVia: w.items.find(x => x.kind === 'task').via,
    taskCategory: w.items.find(x => x.kind === 'task').category, taskRepeat: w.items.find(x => x.kind === 'task').repeat,
    habitRepeat: w.items.find(x => x.kind === 'habit').repeat, diaryMood: w.items[0].mood,
    sortedDesc: w.items.every((x, i) => i === 0 || w.items[i - 1].date >= x.date)};

  /* 2) 대소문자·앞뒤 공백·여러 칸 공백 무시 */
  const n1 = L.searchRecords(s, 'noah', 'all');
  const n2 = L.searchRecords(s, '  NOAH  ', 'all');
  out.caseSpace = {n1: n1.total, n2: n2.total, n1Title: n1.items[0] && n1.items[0].title, n1Kind: n1.items[0] && n1.items[0].kind,
    n1Date: n1.items[0] && n1.items[0].date, n1DateOk: n1.items[0] && n1.items[0].date === d2,
    trimWater: L.searchRecords(s, '  물  ', 'all').total === w.total,
    multiSpace: L.searchRecords(s, '물  1L', 'all').total,
    multiTitles: L.searchRecords(s, '물  1L', 'all').items.map(x => x.kind).join(',')};

  /* 3) 보고서 — 일기 T + 할 일 d2 (날짜순) · 범위별 */
  const bAll = L.searchRecords(s, '보고서', 'all');
  out.report = {all: bAll.total, kinds: bAll.items.map(x => x.kind).join(','), dates: bAll.items.map(x => x.date),
    diary: L.searchRecords(s, '보고서', 'diary').total, task: L.searchRecords(s, '보고서', 'task').total,
    habit: L.searchRecords(s, '보고서', 'habit').total,
    allScopeCounts: bAll.counts, allScopeAllTotal: bAll.allTotal,
    diaryTitle: L.searchRecords(s, '보고서', 'diary').items[0].title};

  /* 4) 단계·메모 일치 */
  const stp = L.searchRecords(s, '주전자', 'all');
  const memo = L.searchRecords(s, '깨끗한', 'all');
  out.detail = {stepN: stp.total, stepKind: stp.items[0] && stp.items[0].kind, stepVia: stp.items[0] && stp.items[0].via,
    stepDetail: stp.items[0] && stp.items[0].detail, stepTitle: stp.items[0] && stp.items[0].title,
    memoN: memo.total, memoVia: memo.items[0] && memo.items[0].via, memoDetail: memo.items[0] && memo.items[0].detail};

  /* 5) 습관 — 보관 제외 · 요일 반복 날짜 */
  const ex = L.searchRecords(s, '운동', 'all');
  out.exercise = {total: ex.total, kinds: ex.items.map(x => x.kind).join(','), titles: ex.items.map(x => x.title),
    habitDate: ex.items.find(x => x.kind === 'habit') && ex.items.find(x => x.kind === 'habit').date,
    today: T, habitRepeat: ex.items.find(x => x.kind === 'habit') && ex.items.find(x => x.kind === 'habit').repeat,
    archivedFound: ex.items.some(x => x.title === '옛 운동 습관')};
  const hw = s.habits.find(h => h.title === '물 많이 마시기');
  const tue = '2026-12-22', sun = '2026-12-27';
  const hTue = {id: 'h_t', title: '화요일만', days: [2], category: 'health', createdAt: '2026-12-21T00:00:00.000Z', archived: false};
  out.habitDates = {mon: L.habitSearchDate(hw, '2026-12-21'), fromTue: L.habitSearchDate(hw, tue),
    fromSun: L.habitSearchDate(hw, sun), createdTodayForward: L.habitSearchDate(hTue, '2026-12-21')};

  /* 6) 반복 일정 — 가장 가까운 예정일 · 회차 제목 변경 */
  const str = L.searchRecords(s, '스트레칭', 'all');
  const fri = L.searchRecords(s, '친구', 'all');
  const walkS = L.searchRecords(s, '산책', 'all');
  out.series = {stretchN: str.total, stretchDate: str.items[0] && str.items[0].date, stretchToday: !!(str.items[0] && str.items[0].date === T),
    stretchSeries: str.items[0] && str.items[0].series, stretchRepeat: str.items[0] && str.items[0].repeat,
    occN: fri.total, occDate: fri.items[0] && fri.items[0].date, occTodayFlag: !!(fri.items[0] && fri.items[0].date === d1),
    occTitle: fri.items[0] && fri.items[0].title, occOccurrence: fri.items[0] && fri.items[0].occurrence, occDone: fri.items[0] && fri.items[0].done,
    walkN: walkS.total, walkKinds: walkS.items.map(x => x.kind).join(','), walkDates: walkS.items.map(x => x.date),
    walkTitles: walkS.items.map(x => x.title)};
  const mk = function (date, repeat) { return {id: 't_x', title: 'x', date: date, repeat: repeat}; };
  out.seriesDates = {
    daily: L.seriesSearchDate(mk('2026-12-01', {freq: 'daily', interval: 1}), '2026-12-21'),
    weeklyWed: L.seriesSearchDate(mk('2026-11-02', {freq: 'weekly', interval: 1, days: [1]}), '2026-12-23'),
    biweeklyTue: L.seriesSearchDate(mk('2026-12-07', {freq: 'weekly', interval: 2, days: [1]}), '2026-12-22'),
    monthly: L.seriesSearchDate(mk('2026-11-30', {freq: 'monthly', interval: 1}), '2026-12-21')};

  /* 7) 지난 날짜(45일 밖)·미래 날짜·없는 말·범위별 counts */
  out.ranges = {oldDate: d50, oldPhoto: L.searchRecords(s, '사진', 'all').items.map(x => x.date + ':' + x.title),
    future: L.searchRecords(s, '치과', 'all').items.map(x => x.date + ':' + x.title), dNext: dNext,
    none: L.searchRecords(s, '없는단어xyz', 'all').total,
    proteinAll: L.searchRecords(s, '단백질', 'all').total,
    proteinTask: L.searchRecords(s, '단백질', 'task').total,
    proteinTaskCounts: L.searchRecords(s, '단백질', 'task').counts,
    proteinTaskAllTotal: L.searchRecords(s, '단백질', 'task').allTotal,
    nScope: {all: w.total, diary: L.searchRecords(s, '물', 'diary').total, task: L.searchRecords(s, '물', 'task').total, habit: L.searchRecords(s, '물', 'habit').total},
    special: L.searchRecords(s, '강조', 'all').items.map(x => x.title)};

  /* 8) 100개 상한 */
  const big = base();
  for (let i = 0; i < 130; i++) L.setNote(big, L.addDays(T, -i), '기록 ' + i + ' 일기');
  const lim = L.searchRecords(big, '기록', 'all');
  out.limit = {total: lim.total, items: lim.items.length, limited: lim.limited, limit: lim.limit,
    first: lim.items[0].title, last: lim.items[lim.items.length - 1].title,
    firstDate: lim.items[0].date, lastDate: lim.items[lim.items.length - 1].date,
    expectFirst: T, expectLast: L.addDays(T, -99),
    diaryOnly: L.searchRecords(big, '기록', 'diary').items.length};

  /* 9) snippet · matchRanges */
  const longNote = '가'.repeat(150) + '가운데단어' + '나'.repeat(50);
  const sn = L.searchSnippet(longNote, '가운데단어', 72);
  const snSpace = L.searchSnippet('오늘은 날씨가 좋아서 산책을 했다 그리고 집에 왔다 '.repeat(6) + '산책을 또 했다.', '산책', 40);
  out.snippet = {len: sn.length, has: sn.indexOf('가운데단어') >= 0, pre: sn.startsWith('…'), post: sn.endsWith('…'),
    short: L.searchSnippet('짧은 글', '짧은', 72), noQuery: L.searchSnippet('가'.repeat(100), '', 12),
    spaceLen: snSpace.length, spaceHas: snSpace.indexOf('산책') >= 0, spacePre: snSpace.startsWith('…')};
  out.ranges2 = {water: JSON.stringify(L.searchMatchRanges('물을 마시고 물병', '물')),
    caseR: JSON.stringify(L.searchMatchRanges('Noah noah NOAH', 'noah')),
    none: L.searchMatchRanges('가나다', '라').length, empty: L.searchMatchRanges('가나다', '  ').length,
    overlap: JSON.stringify(L.searchMatchRanges('aaa', 'aa'))};

  /* 10) 상태 변경 0 · 정렬 */
  out.noMutation = {same: JSON.stringify(s) === snapBefore,
    xp: s.progress.xp, points: s.progress.points, ledger: Object.keys(s.ledger).length,
    ach: Object.keys(s.achievements).length, logs: Object.keys(s.logs).length, tasks: s.tasks.length};
  const ks = L.searchRecords(s, '물', 'all').items.map(x => x.kind);
  out.order = ks.join(',');
  return out;
}"""


def logic_checks(page):
    r = page.evaluate(LOGIC_JS)
    e = r['empty']
    if (e['empty'] and e['total'] == 0 and e['items'] == 0 and e['scopeUnknown'] == 'all'
            and e['emptyScopeOk'] == 'habit' and e['key1'] == 'noah daily' and e['key2'] == '물' and e['key3'] == ''):
        ok("빈 검색어 → 빈 결과 · 모르는 범위는 all · searchKey('  Noah   Daily  ') → 'noah daily' (여러 칸·앞뒤 공백 정리)")
    else:
        bad('빈 검색어/정규화 이상: %s' % e)

    w = r['water']
    exp_kinds = 'diary,task,habit,diary,diary'
    if (w['total'] == 5 and w['allTotal'] == 5 and w['counts'] == {'diary': 3, 'task': 1, 'habit': 1} and w['limited'] == 0
            and w['kinds'] == exp_kinds and w['dates'][0] == w['dates'][1]
            and w['dates'][2] == w['habitDate'] and w['dates'][3] == w['d5'] and w['dates'][4] == w['d50']
            and (w['dates'][1] >= w['dates'][2] >= w['dates'][3] >= w['dates'][4])
            and w['titles'][0] == '물 1L 마시고 보고서 마무리한 날' and w['titles'][1] == '물 1L 마시기'
            and w['titles'][2] == '물 많이 마시기' and w['titles'][3] == '물 <b>강조</b> & 테스트' and w['titles'][4] == '가을 산책길에서 물소리 듣기'):
        ok("'물' → 5개(일기 3·할 일 1·습관 1) · 최신 날짜순 [오늘 일기, 오늘 할 일, 습관(가장 가까운 예정일 %s), 5일 전 일기, 50일 전 일기]" % w['habitDate'])
    else:
        bad("'물' 결과 이상: %s" % w)
    if w['taskDone'] and w['taskVia'] == 'title' and w['taskCategory'] == 'health' and w['taskRepeat'] == '' \
            and w['habitRepeat'] == '월·수·금요일' and w['diaryMood'] == 5 and w['sortedDesc']:
        ok("'물' 항목 메타: 완료한 할 일도 포함(완료 여부 무관) · 습관 반복 '월·수·금요일' · 일기 기분 5 · 날짜 내림차순")
    else:
        bad("'물' 메타 이상: %s" % {k: w[k] for k in ('taskDone', 'taskVia', 'taskCategory', 'habitRepeat', 'diaryMood', 'sortedDesc')})

    c = r['caseSpace']
    if (c['n1'] == 1 and c['n2'] == 1 and c['n1Title'] == 'Noah Daily UI 개선' and c['n1Kind'] == 'diary' and c['n1DateOk']
            and c['trimWater'] and c['multiSpace'] == 2 and c['multiTitles'] == 'diary,task'):
        ok("대소문자 무시('noah'/'  NOAH  ') · 앞뒤 공백('  물  ') · 여러 칸 공백('물  1L' → 2개) 모두 같은 결과")
    else:
        bad('대소문자/공백 이상: %s' % c)

    rp = r['report']
    if (rp['all'] == 2 and rp['kinds'] == 'diary,task' and rp['dates'][0] > rp['dates'][1] and rp['diary'] == 1
            and rp['task'] == 1 and rp['habit'] == 0 and rp['allScopeCounts'] == {'diary': 1, 'task': 1, 'habit': 0}
            and rp['allScopeAllTotal'] == 2 and rp['diaryTitle'].startswith('물 1L 마시고')):
        ok("'보고서' 전체 2개(오늘 일기 → 그제 할 일) · 범위 일기 1·할 일 1·습관 0 · counts 유지")
    else:
        bad('보고서/범위 이상: %s' % rp)

    d = r['detail']
    if (d['stepN'] == 1 and d['stepKind'] == 'task' and d['stepVia'] == 'step' and d['stepDetail'] == '주전자 물 채우기'
            and d['stepTitle'] == '물 1L 마시기' and d['memoN'] == 1 and d['memoVia'] == 'memo'
            and d['memoDetail'] == '깨끗한 컵 사용하기'):
        ok("할 일 단계 글자('주전자' → via step · '주전자 물 채우기') · 메모('깨끗한' → via memo · '깨끗한 컵 사용하기')")
    else:
        bad('단계/메모 이상: %s' % d)

    ex = r['exercise']
    if (ex['total'] == 2 and ex['kinds'] == 'habit,diary' and ex['titles'][0] == '하루 20분 운동'
            and ex['habitDate'] == ex['today'] and ex['habitRepeat'] == '매일' and not ex['archivedFound']):
        ok("습관 '운동' → 하루 20분 운동(오늘·매일) + 3일 전 일기 · 보관(archived) 습관 '옛 운동 습관' 제외")
    else:
        bad('습관 검색 이상: %s' % ex)
    hd = r['habitDates']
    if hd['mon'] == '2026-12-21' and hd['fromTue'] == '2026-12-21' and hd['fromSun'] == '2026-12-25' and hd['createdTodayForward'] == '2026-12-22':
        ok('habitSearchDate: 월·수·금 습관 — 월→당일 · 화→전날(월) · 일→금요일 · 오늘 만든 화요일 습관은 다음 화요일')
    else:
        bad('habitSearchDate 이상: %s' % hd)

    sr = r['series']
    if (sr['stretchN'] == 1 and sr['stretchToday'] and sr['stretchSeries'] and sr['stretchRepeat'] == '매일' and sr['occN'] == 1
            and sr['occTodayFlag'] and sr['occTitle'] == '친구와 산책' and sr['occOccurrence'] and sr['occDone']
            and sr['walkN'] == 3 and sr['walkKinds'] == 'task,task,diary' and sr['walkTitles'][0] == '저녁 산책'
            and sr['walkTitles'][1] == '친구와 산책' and sr['walkTitles'][2] == '가을 산책길에서 물소리 듣기'):
        ok("반복 일정: '매일 스트레칭' → 오늘(매일) · 회차 제목 변경 '친구와 산책' → 어제 회차(occurrence·완료) · '산책' → 반복 오늘 + 회차 어제 + 50일 전 일기")
    else:
        bad('반복 일정 검색 이상: %s' % sr)
    sd = r['seriesDates']
    if sd == {'daily': '2026-12-21', 'weeklyWed': '2026-12-21', 'biweeklyTue': '2026-12-21', 'monthly': '2026-11-30'}:
        ok('seriesSearchDate: 매일→오늘 · 수요일 기준 매주 월요일→12-21(월) · 격주 월요일(화요일 기준)→12-21 · 매월 30일(12-21 기준)→11-30')
    else:
        bad('seriesSearchDate 이상: %s' % sd)

    rg = r['ranges']
    if (rg['oldPhoto'] == [rg['oldDate'] + ':오래된 사진 정리'] and rg['future'] == [rg['dNext'] + ':치과 예약 확인']
            and rg['none'] == 0 and rg['proteinAll'] == 1
            and rg['proteinTask'] == 0 and rg['proteinTaskCounts'] == {'diary': 1, 'task': 0, 'habit': 0}
            and rg['proteinTaskAllTotal'] == 1
            and rg['nScope'] == {'all': 5, 'diary': 3, 'task': 1, 'habit': 1}
            and rg['special'] == ['물 <b>강조</b> & 테스트']):
        ok("지난 날짜(50일 전 '사진')·미래 날짜('치과', +2일) 포함 · 없는 말 0건 · 범위별 개수(전체 5/일기 3/할 일 1/습관 1) · 범위 밖 1개일 때 counts.diary 1·allTotal 1 · 특수문자 원문 보존")
    else:
        bad('날짜/범위 이상: %s' % rg)

    lm = r['limit']
    if (lm['total'] == 130 and lm['items'] == 100 and lm['limited'] == 30 and lm['limit'] == 100
            and lm['first'] == '기록 0 일기' and lm['last'] == '기록 99 일기' and lm['firstDate'] == lm['expectFirst']
            and lm['lastDate'] == lm['expectLast'] and lm['diaryOnly'] == 100):
        ok('130개 일치 → total 130 · items 100 · limited 30 (최신 100개, 기록 0~기록 99) · 한도 ND.SEARCH_LIMIT 100')
    else:
        bad('100개 상한 이상: %s' % lm)

    sn = r['snippet']
    if (sn['len'] <= 74 and sn['len'] >= 60 and sn['has'] and sn['pre'] and sn['post'] and sn['short'] == '짧은 글'
            and sn['noQuery'].endswith('…') and len(sn['noQuery']) == 12 and sn['spaceHas'] and sn['spaceLen'] <= 42):
        ok('searchSnippet: 긴 글은 일치 부분이 드러나게 양끝 … (≤ maxLen+2) · 짧은 글 그대로 · 빈 검색어도 안전 · 공백 경계')
    else:
        bad('snippet 이상: %s' % sn)
    rr = r['ranges2']
    if rr['water'] == '[[0,1],[7,8]]' and rr['caseR'] == '[[0,4],[5,9],[10,14]]' and rr['none'] == 0 and rr['empty'] == 0 and rr['overlap'] == '[[0,2]]':
        ok('searchMatchRanges: 여러 일치(물 → [0,1],[7,8]) · 대소문자 무시(Noah noah NOAH → 3개) · 겹치지 않게(aaa/aa → [0,2])')
    else:
        bad('matchRanges 이상: %s' % rr)

    nm = r['noMutation']
    if nm['same']:
        ok('검색은 읽기 전용 — 검색 전후 상태 전체(로그·할 일·XP·별·원장·업적·기분) 완전히 그대로 (별 %d · 원장 %d · 업적 %d)' % (nm['points'], nm['ledger'], nm['ach']))
    else:
        bad('검색이 상태를 바꿈: %s' % nm)


# ── 3. 화면 검증 ────────────────────────────────────────────────────────────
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

        def set_query(val):
            """입력칸 값을 바꾸고 input 이벤트를 보냄(렌더 없이 결과만 바뀌는지 보기 위함)."""
            page.evaluate("""(v) => { const i = document.querySelector('#record-search-input'); i.value = v;
              i.dispatchEvent(new InputEvent('input', {bubbles: true, inputType: 'insertText', data: v})); }""", val)
            page.wait_for_timeout(160)

        # ── A. 검색 전 안내 (390)
        page.evaluate(SEED, {})
        page.wait_for_timeout(450)
        pre = page.evaluate("""() => { const inp = document.querySelector('#record-search-input'); const clr = document.querySelector('#record-search-clear');
          const r = inp.getBoundingClientRect();
          return {has: !!document.querySelector('#record-search'), placeholder: inp.placeholder, aria: inp.getAttribute('aria-label'),
            type: inp.type, role: inp.getAttribute('role'), inputmode: inp.getAttribute('inputmode'),
            value: inp.value, inputH: Math.round(r.height), clear: !!clr, clearHidden: clr ? clr.hidden : null,
            clearLabel: clr ? clr.getAttribute('aria-label') : '', clearBox: clr ? [Math.round(clr.getBoundingClientRect().width), Math.round(clr.getBoundingClientRect().height)] : null,
            scopes: Array.from(document.querySelectorAll('.record-search__scope')).map(x => x.textContent),
            scopeStates: Array.from(document.querySelectorAll('.record-search__scope')).map(x => x.getAttribute('aria-pressed')),
            scopeH: Array.from(document.querySelectorAll('.record-search__scope')).map(x => Math.round(x.getBoundingClientRect().height)),
            guideTitle: (document.querySelector('.search-guide__title') || {}).textContent,
            guideDesc: (document.querySelector('.search-guide__desc') || {}).textContent,
            resultsAria: document.querySelector('#record-search-results').getAttribute('aria-live'),
            searching: document.querySelector('#records-tab').classList.contains('is-searching'),
            restDisplay: getComputedStyle(document.querySelector('.records-rest')).display,
            timeline: document.querySelectorAll('.records-rest .timeline .record-card').length,
            moodChart: document.querySelectorAll('.records-rest .mood-chart').length,
            order: Array.from(document.querySelector('#records-tab').children).map(x => x.id || x.className.split(' ')[0])}; }""")
        if (pre['has'] and pre['placeholder'] == '일기·할 일 검색' and pre['aria'] == '일기·할 일 검색'
                and pre['role'] == 'searchbox' and pre['inputmode'] == 'search' and pre['inputH'] >= 44
                and pre['clear'] and pre['clearHidden'] and pre['clearLabel'] == '검색어 지우기'
                and pre['scopes'] == ['전체', '일기', '할 일', '습관']
                and pre['scopeStates'] == ['true', 'false', 'false', 'false'] and all(h >= 44 for h in pre['scopeH'])
                and pre['guideTitle'] == '찾고 싶은 단어를 입력해 보세요'
                and pre['guideDesc'] == '일기·할 일·습관에서 지난 날짜까지 모두 찾아요.'
                and pre['resultsAria'] == 'polite' and not pre['searching'] and pre['restDisplay'] != 'none'
                and pre['timeline'] > 0 and pre['moodChart'] == 1):
            ok('검색 전: 입력 48px(placeholder 「일기·할 일 검색」·role searchbox) · 지우기 숨김 · 범위 칩 4개 44px(전체 active) · 안내 문구 · 기존 기록 영역 그대로')
        else:
            bad('검색 전 상태 이상: %s' % pre)
        if pre['order'][:3] == ['topbar', 'record-search', 'records-rest']:
            ok('기록 탭 맨 위(topbar 바로 아래)에 검색 블록 · 그 아래 기존 기록 영역')
        else:
            bad('검색 블록 위치 이상: %s' % pre['order'])
        page.screenshot(path=os.path.join(OUT, 'guide-390.png'))

        # ── B. 입력 — 노드 유지(IME) · 렌더링 분리
        page.click('#record-search-input')
        page.evaluate("""() => { const i = document.querySelector('#record-search-input'); i.__keep = 77; window.__ref = i; }""")
        page.type('#record-search-input', '물')
        page.wait_for_timeout(220)
        typ = page.evaluate("""() => { const i = document.querySelector('#record-search-input'); const clr = document.querySelector('#record-search-clear');
          const cr = clr.getBoundingClientRect();
          return {same: i === window.__ref, keep: i.__keep, focused: document.activeElement === i, val: i.value,
            clearHidden: clr.hidden, clearBox: [Math.round(cr.width), Math.round(cr.height)], searching: document.querySelector('#records-tab').classList.contains('is-searching'),
            restDisplay: getComputedStyle(document.querySelector('.records-rest')).display,
            summary: document.querySelector('.search-summary').innerText.replace(/\\s+/g, ' ').trim(),
            count: document.querySelectorAll('.search-item').length,
            rows: Array.from(document.querySelectorAll('.search-item')).map(x => ({
              kind: x.getAttribute('data-kind'), key: x.getAttribute('data-key'), h: Math.round(x.getBoundingClientRect().height),
              date: x.querySelector('.search-item__date').textContent, chip: x.querySelector('.search-chip').textContent,
              title: x.querySelector('.search-item__title').textContent, marks: Array.from(x.querySelectorAll('mark.search-mark')).map(m => m.textContent),
              meta: (x.querySelector('.search-item__meta') || {}).textContent || ''})),
            seed: window.__seed}; }""")
        if (typ['same'] and typ['keep'] == 77 and typ['focused'] and typ['val'] == '물' and not typ['clearHidden']
                and typ['clearBox'] == [44, 44] and typ['searching'] and typ['restDisplay'] == 'none'
                and typ['summary'] == '「물」 검색 결과 5개 전체 기록에서' and typ['count'] == 5
                and [x['kind'] for x in typ['rows']] == ['diary', 'task', 'habit', 'diary', 'diary']
                and typ['rows'][0]['chip'] == '일기' and typ['rows'][1]['chip'] == '할 일' and typ['rows'][2]['chip'] == '습관'
                and typ['rows'][0]['date'].startswith('오늘 · ') and typ['rows'][0]['marks'] == ['물']
                and typ['rows'][1]['marks'] == ['물'] and '완료' in typ['rows'][1]['meta'] and '건강' in typ['rows'][1]['meta']
                and typ['rows'][2]['marks'] == ['물'] and '월·수·금요일' in typ['rows'][2]['meta']
                and typ['rows'][3]['key'] == typ['seed']['d5'] and typ['rows'][4]['key'] == typ['seed']['d50']
                and all(x['h'] >= 44 for x in typ['rows'])):
            ok("'물' 입력 → 같은 입력칸 유지(노드·포커스·값) · 결과 상자만 갱신 · 「물」 검색 결과 5개 · 날짜순 [일기/할 일/습관/일기/일기] · 종류 칩 · <mark> 강조 · 완료 표시")
        else:
            bad('입력/결과 이상: %s' % typ)

        # IME 조합 시뮬레이션 — compositionstart/input(isComposing)/compositionend 중 노드·값·포커스 유지
        ime = page.evaluate("""() => { const i = document.querySelector('#record-search-input'); const log = [];
          i.focus();
          i.dispatchEvent(new CompositionEvent('compositionstart', {bubbles: true, data: ''}));
          i.value = '보고'; i.dispatchEvent(new InputEvent('input', {bubbles: true, inputType: 'insertCompositionText', data: '보고', isComposing: true}));
          log.push({step: 'composing', same: i === window.__ref, keep: i.__keep, focused: document.activeElement === i, val: i.value, n: document.querySelectorAll('.search-item').length,
            summary: (document.querySelector('.search-summary') || {}).textContent || ''});
          i.value = '보고서'; i.dispatchEvent(new InputEvent('input', {bubbles: true, inputType: 'insertCompositionText', data: '보고서', isComposing: true}));
          i.dispatchEvent(new CompositionEvent('compositionend', {bubbles: true, data: '보고서'}));
          log.push({step: 'end', same: i === window.__ref, keep: i.__keep, focused: document.activeElement === i, val: i.value, n: document.querySelectorAll('.search-item').length,
            summary: (document.querySelector('.search-summary') || {}).textContent || '',
            kinds: Array.from(document.querySelectorAll('.search-item')).map(x => x.getAttribute('data-kind')).join(',')});
          return log; }""")
        if (len(ime) == 2 and all(x['same'] and x['keep'] == 77 and x['focused'] for x in ime)
                and ime[0]['val'] == '보고' and ime[1]['val'] == '보고서' and ime[1]['n'] == 2
                and ime[1]['kinds'] == 'diary,task' and '「보고서」 검색 결과 2개' in ime[1]['summary']):
            ok('한글 IME 조합 시뮬레이션(compositionstart → isComposing input 2회 → compositionend): 입력칸 노드·expando·포커스 유지 · 조합 중에도 결과 갱신(보고서 2개)')
        else:
            bad('IME 조합 중 입력칸 이상: %s' % ime)

        # ── C. 범위 칩
        set_query('물')
        page.click('.record-search__scope[data-scope="diary"]')
        page.wait_for_timeout(200)
        sc1 = page.evaluate("""() => ({same: document.querySelector('#record-search-input') === window.__ref, val: document.querySelector('#record-search-input').value,
          states: Array.from(document.querySelectorAll('.record-search__scope')).map(x => x.getAttribute('data-scope') + ':' + x.getAttribute('aria-pressed') + ':' + x.classList.contains('is-active')),
          summary: document.querySelector('.search-summary').innerText.replace(/\\s+/g, ' ').trim(),
          kinds: Array.from(document.querySelectorAll('.search-item')).map(x => x.getAttribute('data-kind')).join(',')})""")
        page.click('.record-search__scope[data-scope="task"]')
        page.wait_for_timeout(180)
        sc2 = page.evaluate("""() => ({summary: document.querySelector('.search-summary').innerText.replace(/\\s+/g, ' ').trim(),
          kinds: Array.from(document.querySelectorAll('.search-item')).map(x => x.getAttribute('data-kind')).join(',')})""")
        page.click('.record-search__scope[data-scope="habit"]')
        page.wait_for_timeout(180)
        sc3 = page.evaluate("""() => ({summary: document.querySelector('.search-summary').innerText.replace(/\\s+/g, ' ').trim(),
          kinds: Array.from(document.querySelectorAll('.search-item')).map(x => x.getAttribute('data-kind')).join(','),
          title: document.querySelector('.search-item__title').textContent})""")
        if (sc1['same'] and sc1['val'] == '물'
                and sc1['states'] == ['all:false:false', 'diary:true:true', 'task:false:false', 'habit:false:false']
                and sc1['summary'] == '「물」 검색 결과 3개 일기에서' and sc1['kinds'] == 'diary,diary,diary'
                and sc2['summary'] == '「물」 검색 결과 1개 할 일에서' and sc2['kinds'] == 'task'
                and sc3['summary'] == '「물」 검색 결과 1개 습관에서' and sc3['kinds'] == 'habit' and sc3['title'] == '물 많이 마시기'):
            ok('범위 칩: 일기 3개(일기에서) · 할 일 1개(할 일에서) · 습관 1개(습관에서) · 입력값·입력칸 유지 · aria-pressed/is-active 동기화')
        else:
            bad('범위 칩 동작 이상: %s / %s / %s' % (sc1, sc2, sc3))

        # 다른 범위에 결과가 있을 때 안내 + 전체에서 보기
        set_query('단백질')
        page.click('.record-search__scope[data-scope="task"]')
        page.wait_for_timeout(200)
        oth = page.evaluate("""() => ({title: (document.querySelector('.search-empty .empty__title') || {}).textContent,
          desc: (document.querySelector('.search-empty .empty__desc') || {}).textContent,
          btn: (document.querySelector('.search-empty .btn') || {}).textContent,
          btnH: (() => { const b = document.querySelector('.search-empty .btn'); return b ? Math.round(b.getBoundingClientRect().height) : 0; })(),
          items: document.querySelectorAll('.search-item').length})""")
        if (oth['title'] == '「단백질」 검색 결과가 없어요' and oth['desc'] == '다른 범위에 1개가 있어요.'
                and oth['btn'] == '전체에서 보기' and oth['btnH'] >= 44 and oth['items'] == 0):
            ok('범위 때문에 0개: 「단백질」 검색 결과가 없어요 · 다른 범위에 1개가 있어요 · 「전체에서 보기」 44px')
        else:
            bad('다른 범위 안내 이상: %s' % oth)
        page.screenshot(path=os.path.join(OUT, 'empty-other-390.png'))
        page.click('.search-empty .btn')
        page.wait_for_timeout(200)
        oth2 = page.evaluate("""() => ({scope: document.querySelector('.record-search__scope.is-active').getAttribute('data-scope'),
          summary: document.querySelector('.search-summary').innerText.replace(/\\s+/g, ' ').trim(),
          kinds: Array.from(document.querySelectorAll('.search-item')).map(x => x.getAttribute('data-kind')).join(',')})""")
        if oth2['scope'] == 'all' and oth2['summary'] == '「단백질」 검색 결과 1개 전체 기록에서' and oth2['kinds'] == 'diary':
            ok('「전체에서 보기」 → 범위 전체 · 「단백질」 검색 결과 1개(일기)')
        else:
            bad('전체에서 보기 이상: %s' % oth2)

        # 결과 없음
        set_query('zzzz')
        page.wait_for_timeout(180)
        emp = page.evaluate("""() => ({title: (document.querySelector('.search-empty .empty__title') || {}).textContent,
          desc: (document.querySelector('.search-empty .empty__desc') || {}).textContent,
          btn: !!document.querySelector('.search-empty .btn'), searching: document.querySelector('#records-tab').classList.contains('is-searching')})""")
        if emp['title'] == '「zzzz」 검색 결과가 없어요' and emp['desc'] == '다른 단어로 찾아보거나검색 범위를 바꿔 보세요.' and not emp['btn'] and emp['searching']:
            ok('결과 없음: 「zzzz」 검색 결과가 없어요 · 「다른 단어로 찾아보거나 검색 범위를 바꿔 보세요」 · 전체에서 보기 버튼 없음')
        else:
            bad('빈 결과 상태 이상: %s' % emp)
        page.screenshot(path=os.path.join(OUT, 'empty-390.png'))

        # 지우기 ✕
        page.click('#record-search-clear')
        page.wait_for_timeout(200)
        clr = page.evaluate("""() => ({val: document.querySelector('#record-search-input').value, focused: document.activeElement && document.activeElement.id,
          clearHidden: document.querySelector('#record-search-clear').hidden, guide: !!document.querySelector('.search-guide'),
          searching: document.querySelector('#records-tab').classList.contains('is-searching'),
          rest: getComputedStyle(document.querySelector('.records-rest')).display, timeline: document.querySelectorAll('.records-rest .record-card').length})""")
        if (clr['val'] == '' and clr['focused'] == 'record-search-input' and clr['clearHidden'] and clr['guide']
                and not clr['searching'] and clr['rest'] != 'none' and clr['timeline'] > 0):
            ok('지우기 ✕ → 입력값 비움 · 입력칸 포커스 · 지우기 숨김 · 검색 전 안내 복귀 · 아래 기존 기록 영역(타임라인) 복귀')
        else:
            bad('지우기 동작 이상: %s' % clr)

        # ── D. 강조·상세(단계/메모)·특수문자(XSS) — 390 결과 스크린샷
        page.click('.record-search__scope[data-scope="all"]')
        set_query('물')
        page.wait_for_timeout(180)
        hl = page.evaluate("""() => { const mk = document.querySelector('.search-item__title mark.search-mark');
          const cs = mk ? getComputedStyle(mk) : null;
          return {markBg: cs ? cs.backgroundColor : '', markColor: cs ? cs.color : '', markN: document.querySelectorAll('#record-search-results mark.search-mark').length,
            resultsH: Math.round(document.querySelector('.record-search__results').getBoundingClientRect().height)}; }""")
        if hl['markN'] == 5 and hl['markBg'] not in ('', 'rgba(0, 0, 0, 0)', 'transparent') and hl['markBg'] != hl['markColor']:
            ok('일치 부분 <mark class="search-mark"> 강조: 5개 결과 모두 강조 · 배경/글자색 적용(%s)' % hl['markBg'])
        else:
            bad('강조 이상: %s' % hl)
        page.screenshot(path=os.path.join(OUT, 'results-390.png'))

        set_query('주전자')
        page.wait_for_timeout(180)
        stp = page.evaluate("""() => { const it = document.querySelector('.search-item'); const dt = it.querySelector('.search-item__detail');
          return {kind: it.getAttribute('data-kind'), title: it.querySelector('.search-item__title').textContent,
            tag: dt ? dt.querySelector('.search-item__detail-tag').textContent : '', text: dt ? dt.textContent : '',
            mark: dt ? Array.from(dt.querySelectorAll('mark')).map(m => m.textContent) : []}; }""")
        set_query('깨끗한')
        page.wait_for_timeout(180)
        mem = page.evaluate("""() => { const it = document.querySelector('.search-item'); const dt = it.querySelector('.search-item__detail');
          return {tag: dt ? dt.querySelector('.search-item__detail-tag').textContent : '', text: dt ? dt.textContent : '',
            mark: dt ? Array.from(dt.querySelectorAll('mark')).map(m => m.textContent) : []}; }""")
        if (stp['kind'] == 'task' and stp['title'] == '물 1L 마시기' and stp['tag'] == '단계' and '주전자 물 채우기' in stp['text']
                and stp['mark'] == ['주전자'] and mem['tag'] == '메모' and '깨끗한 컵 사용하기' in mem['text'] and mem['mark'] == ['깨끗한']):
            ok("단계 일치('주전자' → 「단계」 띠 + '주전자 물 채우기' 강조) · 메모 일치('깨끗한' → 「메모」 띠 + 강조)")
        else:
            bad('단계/메모 상세 이상: %s / %s' % (stp, mem))

        set_query('강조')
        page.wait_for_timeout(180)
        xss = page.evaluate("""() => { const it = document.querySelector('.search-item'); const t = it.querySelector('.search-item__title');
          return {text: t.textContent, mark: Array.from(t.querySelectorAll('mark')).map(m => m.textContent), b: t.querySelectorAll('b').length,
            img: t.querySelectorAll('img').length, html: t.innerHTML.slice(0, 120)}; }""")
        if (xss['text'] == '물 <b>강조</b> & 테스트' and xss['mark'] == ['강조'] and xss['b'] == 0 and xss['img'] == 0):
            ok("특수문자 안전: 일기 '물 <b>강조</b> & 테스트'가 글자 그대로 표시(태그 실행 0 · <mark>는 검색어만) — %s" % xss['html'])
        else:
            bad('특수문자 표시 이상: %s' % xss)

        # ── E. 결과를 누르면 — 일기 시트 / 캘린더 날짜 상세
        set_query('보고서')
        page.wait_for_timeout(180)
        page.click('.search-item[data-kind="diary"]')
        page.wait_for_timeout(350)
        dm = page.evaluate("""() => ({title: document.querySelector('#modal-title').textContent, sub: document.querySelector('.modal__sub').textContent,
          note: document.querySelector('#d-note').value, activeMood: (document.querySelector('.mood-btn.is-active') || {}).textContent || ''})""")
        if dm['title'] == '기분과 한 줄 일기' and dm['sub'] == '오늘' and dm['note'] == '물 1L 마시고 보고서 마무리한 날' and '최고' in dm['activeMood']:
            ok('일기 결과 클릭 → 그 날짜의 「기분과 한 줄 일기」 시트(오늘 · 5점 최고 · 일기 원문 그대로)')
        else:
            bad('일기 결과 이동 이상: %s' % dm)
        page.screenshot(path=os.path.join(OUT, 'diary-modal-390.png'))
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(300)
        backm = page.evaluate("""() => ({tab: ND.App.ui.tab, val: document.querySelector('#record-search-input').value,
          searching: document.querySelector('#records-tab').classList.contains('is-searching'), n: document.querySelectorAll('.search-item').length})""")
        if backm['tab'] == 'records' and backm['val'] == '보고서' and backm['searching'] and backm['n'] == 2:
            ok('일기 시트를 닫으면 검색 상태 그대로(검색어 보고서 · 결과 2개)')
        else:
            bad('일기 시트 닫은 뒤 상태 이상: %s' % backm)

        page.click('.search-item[data-kind="task"]')
        page.wait_for_timeout(420)
        tj = page.evaluate("""() => { const p = document.querySelector('.day-panel'); const r = p ? p.getBoundingClientRect() : null;
          return {tab: ND.App.ui.tab, sel: ND.App.ui.calSelected, seedD2: window.__seed.d2,
            human: ND.Logic.humanDate(window.__seed.d2),
            panelDate: p ? p.querySelector('.day-panel__date').textContent : '', panelTop: r ? Math.round(r.top) : null,
            panelBottom: r ? Math.round(r.bottom) : null, vh: window.innerHeight,
            tasks: Array.from(document.querySelectorAll('.day-panel .task-title')).map(x => x.textContent),
            nav: (document.querySelector('.nav-item.is-active') || {}).getAttribute('data-tab'), month: (document.querySelector('.cal-title') || {}).textContent}; }""")
        if (tj['tab'] == 'calendar' and tj['sel'] == tj['seedD2'] and tj['panelDate'].startswith(tj['human'])
                and '보고서 초안 쓰기' in tj['tasks']
                and tj['nav'] == 'calendar' and tj['panelTop'] is not None and 0 <= tj['panelTop'] < tj['vh'] - 120
                and tj['panelBottom'] > 120):
            ok("할 일 결과 클릭 → 캘린더 %s(그제) 날짜 상세로 이동 · 상세 패널이 화면 안(panelTop %spx/%spx) · 그날 할 일 '보고서 초안 쓰기' 표시" % (tj['sel'], tj['panelTop'], tj['vh']))
        else:
            bad('캘린더 날짜 상세 이동 이상: %s' % tj)
        page.screenshot(path=os.path.join(OUT, 'cal-jump-390.png'))

        page.click('.nav-item[data-tab="records"]')
        page.wait_for_timeout(350)
        rr2 = page.evaluate("""() => ({val: document.querySelector('#record-search-input').value, searching: document.querySelector('#records-tab').classList.contains('is-searching'),
          n: document.querySelectorAll('.search-item').length, summary: (document.querySelector('.search-summary') || {}).innerText.replace(/\\s+/g, ' ').trim()})""")
        if rr2['val'] == '보고서' and rr2['searching'] and rr2['n'] == 2 and '「보고서」 검색 결과 2개' in rr2['summary']:
            ok('캘린더에서 기록 탭으로 돌아오면 검색어·결과 유지(보고서 2개)')
        else:
            bad('기록 탭 복귀 상태 이상: %s' % rr2)

        # 습관 결과 → 캘린더 해당 날짜 상세
        set_query('운동')
        page.wait_for_timeout(180)
        hab = page.evaluate("""() => Array.from(document.querySelectorAll('.search-item')).map(x => ({kind: x.getAttribute('data-kind'), key: x.getAttribute('data-key'),
          title: x.querySelector('.search-item__title').textContent, meta: (x.querySelector('.search-item__meta') || {}).textContent || '', seed: window.__seed}))""")
        page.click('.search-item[data-kind="habit"]')
        page.wait_for_timeout(420)
        hj = page.evaluate("""() => ({tab: ND.App.ui.tab, sel: ND.App.ui.calSelected, seedT: window.__seed.T,
          habits: Array.from(document.querySelectorAll('.day-panel .habit-chip')).map(x => x.textContent.replace(/\\s+/g, ' ').trim())})""")
        if (len(hab) == 2 and hab[0]['kind'] == 'habit' and hab[0]['key'] == hab[0]['seed']['T'] and hab[0]['title'] == '하루 20분 운동'
                and '매일' in hab[0]['meta'] and hab[1]['kind'] == 'diary' and hj['tab'] == 'calendar' and hj['sel'] == hj['seedT']
                and any('하루 20분 운동' in h for h in hj['habits'])):
            ok("습관 결과('운동' → 하루 20분 운동 · 오늘 · 매일) 클릭 → 캘린더 오늘 상세 · 습관 칩 '하루 20분 운동' 표시")
        else:
            bad('습관 결과 이동 이상: %s / %s' % (hab, hj))

        # 반복 일정·회차 결과
        page.click('.nav-item[data-tab="records"]')
        page.wait_for_timeout(300)
        set_query('산책')
        page.wait_for_timeout(180)
        wk = page.evaluate("""() => Array.from(document.querySelectorAll('.search-item')).map(x => ({kind: x.getAttribute('data-kind'), key: x.getAttribute('data-key'),
          title: x.querySelector('.search-item__title').textContent, meta: (x.querySelector('.search-item__meta') || {}).textContent || ''}))""")
        if (len(wk) == 3 and wk[0]['title'] == '저녁 산책' and wk[0]['key'] == typ['seed']['T'] and '반복 매일' in wk[0]['meta']
                and wk[1]['title'] == '친구와 산책' and wk[1]['key'] == typ['seed']['d1'] and '반복 일정' in wk[1]['meta']
                and wk[2]['title'] == '가을 산책길에서 물소리 듣기' and wk[2]['key'] == typ['seed']['d50']):
            ok("반복 일정 결과: '저녁 산책'(오늘 · 반복 매일) → '친구와 산책'(어제 회차 · 반복 일정 · 완료) → 50일 전 일기 산책")
        else:
            bad('반복 일정 결과 목록 이상: %s' % wk)
        page.click('.search-item[data-key="' + typ['seed']['d1'] + '"]')
        page.wait_for_timeout(420)
        oj = page.evaluate("""() => ({sel: ND.App.ui.calSelected, seedD1: window.__seed.d1,
          tasks: Array.from(document.querySelectorAll('.day-panel .task-title')).map(x => x.textContent)})""")
        if oj['sel'] == oj['seedD1'] and '친구와 산책' in oj['tasks']:
            ok("회차 결과 '친구와 산책' 클릭 → 캘린더 어제 상세 · 그날 회차 제목 '친구와 산책' 표시")
        else:
            bad('회차 결과 이동 이상: %s' % oj)

        # ── F. 경계값: 긴 제목 120자 · 긴 일기 500자 · 100개 상한
        page.click('.nav-item[data-tab="records"]')
        page.wait_for_timeout(300)
        page.evaluate(LONG_SEED, {})
        page.wait_for_timeout(350)
        set_query('끝단어')
        page.wait_for_timeout(180)
        lg = page.evaluate("""() => { const it = document.querySelector('.search-item'); const t = it.querySelector('.search-item__title');
          const r = t.getBoundingClientRect();
          return {title: t.textContent, len: t.textContent.length, expect: window.__long.title, marks: Array.from(t.querySelectorAll('mark')).map(m => m.textContent),
            sw: t.scrollWidth, cw: t.clientWidth, h: Math.round(r.height)}; }""")
        if lg['len'] == 120 and lg['title'] == lg['expect'] and lg['marks'] == ['끝단어'] and lg['sw'] <= lg['cw'] + 1:
            ok('긴 할 일 제목 120자 — 끝의 일치(끝단어)까지 잘리지 않고 표시(높이 %dpx · 가로 넘침 0)' % lg['h'])
        else:
            bad('긴 제목 이상: %s' % lg)
        set_query('가운데단어')
        page.wait_for_timeout(180)
        lgd = page.evaluate("""() => { const it = document.querySelector('.search-item'); const t = it.querySelector('.search-item__title');
          return {title: t.textContent, marks: Array.from(t.querySelectorAll('mark')).map(m => m.textContent),
            pre: t.textContent.startsWith('…'), post: t.textContent.endsWith('…'), len: t.textContent.length,
            sw: t.scrollWidth, cw: t.clientWidth}; }""")
        if ('가운데단어' in lgd['title'] and lgd['marks'] == ['가운데단어'] and lgd['pre'] and lgd['post'] and lgd['len'] <= 76 and lgd['sw'] <= lgd['cw'] + 1):
            ok("긴 일기(500자) — 일치 부분이 드러나게 잘라 보여 줌('…' 양끝 · %d자 · <mark>강조</mark> · 가로 넘침 0)" % lgd['len'])
        else:
            bad('긴 일기 미리보기 이상: %s' % lgd)
        page.evaluate(LIMIT_SEED, {})
        page.wait_for_timeout(350)
        set_query('기록')
        page.wait_for_timeout(220)
        lm = page.evaluate("""() => ({summary: document.querySelector('.search-summary').innerText.replace(/\\s+/g, ' ').trim(),
          more: (document.querySelector('.search-more') || {}).textContent || '', n: document.querySelectorAll('.search-item').length,
          first: document.querySelector('.search-item__title').textContent})""")
        if (lm['summary'] == '「기록」 검색 결과 130개 전체 기록에서' and lm['more'] == '전체 130개 중 최신 100개만 보여요.'
                and lm['n'] == 100 and lm['first'] == '기록 0 일기'):
            ok('130개 일치 → 「기록」 검색 결과 130개 · 「전체 130개 중 최신 100개만 보여요」 · 카드 100개(맨 위 기록 0 일기)')
        else:
            bad('100개 상한 화면 이상: %s' % lm)

        # ── G. 레이아웃 (390 · 320) — 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 44px
        page.evaluate(SEED, {})
        page.wait_for_timeout(420)
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.wait_for_timeout(360)
            set_query('')
            # 검색 전 (안내 + 기존 기록 영역)
            c0 = page.evaluate(CLIP_CHECK)
            l0 = page.evaluate(LINE_ANALYZE, '#records-tab')
            # 결과
            set_query('물')
            c1 = page.evaluate(CLIP_CHECK)
            l1 = page.evaluate(LINE_ANALYZE, '#record-search')
            if w == 320:
                page.screenshot(path=os.path.join(OUT, 'results-320.png'))
            # 결과 없음
            set_query('zzzz')
            c2 = page.evaluate(CLIP_CHECK)
            l2 = page.evaluate(LINE_ANALYZE, '#record-search')
            if w == 320:
                page.screenshot(path=os.path.join(OUT, 'empty-320.png'))
                set_query('')
                page.wait_for_timeout(160)
                page.screenshot(path=os.path.join(OUT, 'guide-320.png'))
            if all(c['sw'] <= c['cw'] + 1 and not c['over'] for c in (c0, c1, c2)):
                ok('%d×%d 넘침 0 (검색 전 안내+기존 기록 · 결과 5개 · 결과 없음)' % (w, h))
            else:
                bad('%d×%d 넘침: %s' % (w, h, [c['over'][:2] or c['sw'] for c in (c0, c1, c2)]))
            mids = l0['mids'] + l1['mids'] + l2['mids']
            orph = l0['orphans'] + l1['orphans'] + l2['orphans']
            if not orph and not mids:
                ok('%d×%d 고아 줄 0 · 단어 중간 줄바꿈 0 (검색 전 · 결과 · 빈 상태 · 글줄 %d개 검사)' % (w, h, l0['blocks'] + l1['blocks'] + l2['blocks']))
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
        miss = [u for u in failed if 'favicon' not in u]
        if not miss:
            ok('실패한 요청 0')
        else:
            bad('실패한 요청: %s' % miss[:3])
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
        page.evaluate(SEED, {})
        page.wait_for_timeout(450)
        ver = page.evaluate('() => ND.APP.version')
        info = page.evaluate("""() => { const i = document.querySelector('#record-search-input');
          return {placeholder: i ? i.placeholder : null, scopes: Array.from(document.querySelectorAll('.record-search__scope')).map(x => x.textContent),
            guide: !!(document.querySelector('.search-guide')), imgN: document.querySelectorAll('img').length}; }""")
        page.click('#record-search-input')
        page.type('#record-search-input', '물')
        page.wait_for_timeout(240)
        res = page.evaluate("""() => ({summary: document.querySelector('.search-summary').innerText.replace(/\\s+/g, ' ').trim(),
          n: document.querySelectorAll('.search-item').length, marks: Array.from(document.querySelectorAll('.search-item__title mark')).map(m => m.textContent),
          kinds: Array.from(document.querySelectorAll('.search-item')).map(x => x.getAttribute('data-kind')).join(',')})""")
        page.click('.record-search__scope[data-scope="diary"]')
        page.wait_for_timeout(200)
        sc = page.evaluate("""() => ({summary: document.querySelector('.search-summary').innerText.replace(/\\s+/g, ' ').trim(),
          n: document.querySelectorAll('.search-item').length})""")
        page.click('.search-item[data-kind="diary"]')
        page.wait_for_timeout(350)
        dm = page.evaluate("""() => ({title: document.querySelector('#modal-title').textContent, note: document.querySelector('#d-note').value})""")
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(300)
        page.click('.record-search__scope[data-scope="all"]')
        page.fill('#record-search-input', '보고서')
        page.wait_for_timeout(220)
        page.click('.search-item[data-kind="task"]')
        page.wait_for_timeout(420)
        cal = page.evaluate("""() => ({tab: ND.App.ui.tab, sel: ND.App.ui.calSelected, d2: window.__seed.d2,
          tasks: Array.from(document.querySelectorAll('.day-panel .task-title')).map(x => x.textContent),
          panelInView: (() => { const r = document.querySelector('.day-panel').getBoundingClientRect(); return r.top >= 0 && r.top < window.innerHeight - 120; })()})""")
        if (ver == '1.28.0' and info['placeholder'] == '일기·할 일 검색' and info['scopes'] == ['전체', '일기', '할 일', '습관']
                and info['guide'] and res['summary'] == '「물」 검색 결과 5개 전체 기록에서' and res['n'] == 5
                and res['marks'] == ['물', '물', '물', '물', '물'] and res['kinds'] == 'diary,task,habit,diary,diary'
                and sc['summary'] == '「물」 검색 결과 3개 일기에서' and sc['n'] == 3
                and dm['title'] == '기분과 한 줄 일기' and dm['note'] == '물 1L 마시고 보고서 마무리한 날'
                and cal['tab'] == 'calendar' and cal['sel'] == cal['d2'] and '보고서 초안 쓰기' in cal['tasks'] and cal['panelInView']
                and not derr and not dfail):
            ok('dist 단일 파일: 버전 1.28.0 · 검색(안내·물 5개·<mark> 5개·범위 칩 일기 3개) · 일기 결과→시트 · 보고서 할 일→캘린더 날짜 상세(보고서 초안 쓰기 · 패널 화면 안) · 오류 0 (assets 없이)')
        else:
            bad('dist 단일 파일 이상: %s / %s / %s / %s / %s / err %s %s' % (ver, info, res, sc, (dm, cal), derr[:2], dfail[:2]))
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
    print('1.18.0 기록 검색 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
