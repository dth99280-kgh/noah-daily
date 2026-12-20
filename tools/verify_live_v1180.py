#!/usr/bin/env python3
"""NOAH Daily 1.18.0 라이브(GitHub Pages) 검증:
HTTP 200 (index·sw·js·css·dist·docs 1.18.0/레퍼런스·치비 자산 5+9+40+39) · sw 캐시 noah-daily-v1.18.0-1 · 앱 버전 1.18.0 ·
기록 탭 검색 전 안내(입력 48px·지우기 44px·범위 칩 44px·placeholder) · '물' 검색 결과 4개(날짜순 일기/할 일/습관/일기 · <mark> 4개 · 종류 칩) ·
범위 칩(일기 2개 · 입력칸 유지) · 특수문자 원문 표시 · 결과 없음 · IME 조합 시뮬레이션 중 입력칸 유지 · 일기 결과→일기 시트 · 할 일 결과→캘린더 날짜 상세(패널 화면 안) ·
390/320 넘침 0 · 고아 줄·단어 중간 줄바꿈 0 · 콘솔·페이지·요청 오류 0 · 대표 스크린샷 3장 저장
(downloads/art/noah-daily-v1180-live-{search,diary,calendar}.png)
"""
import os
import re
import sys
import urllib.request

from playwright.sync_api import sync_playwright

BASE = 'https://dth99280-kgh.github.io/noah-daily/'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'downloads', 'art')
os.makedirs(OUT, exist_ok=True)

CHARS = ['rabbit', 'cat', 'dog', 'bear', 'fox']
ROOMS = ['bg_room', 'bg_blossom', 'bg_night', 'bg_forest', 'bg_beach', 'bg_xmas', 'bg_sea', 'bg_autumn', 'bg_cafe']
data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
FURN_ARTS = sorted(set(re.findall(r"cat: 'furniture'[^}]*art: '([a-zA-Z]+)'", data)))
WEAR_ARTS = sorted(set(re.findall(r"cat: '(?:hat|glasses|top|accessory)'[^}]*art: '([a-zA-Z]+)'", data)))
ASSETS = ['', 'index.html', 'manifest.json', 'sw.js', 'css/style.css', 'js/data.js', 'js/characters.js',
          'js/sharecard.js', 'js/app.js', 'js/logic.js', 'js/storage.js', 'js/sound.js', 'dist/noah-daily.html',
          'docs/v1.18.0.md', 'docs/v1.18.0-references.md'] + \
         ['assets/characters/%s.webp' % c for c in CHARS] + \
         ['assets/rooms/%s.webp' % r for r in ROOMS] + \
         ['assets/furniture/%s.webp' % a for a in FURN_ARTS] + \
         ['assets/wearables/%s.webp' % a for a in WEAR_ARTS]

issues, checks = [], []


def ok(msg):
    checks.append(msg)
    print('  ✓ ' + msg)


def bad(msg):
    issues.append(msg)
    print('  ✗ ' + msg)


SEED = r"""(opts) => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  const L = ND.Logic, T = L.todayKey();
  const d1 = L.addDays(T, -1), d2 = L.addDays(T, -2), d3 = L.addDays(T, -3), d5 = L.addDays(T, -5), d50 = L.addDays(T, -50), dNext = L.addDays(T, 2);
  L.setNote(st, T, '물 1L 마시고 보고서 마무리한 날'); L.setMood(st, T, 5);
  L.setNote(st, d1, '비 오는 날 창밖 풍경');
  L.setNote(st, d3, '오후에 운동하고 단백질 챙겨 먹기');
  L.setNote(st, d50, '가을 산책길에서 물소리 듣기');
  L.setNote(st, d2, 'Noah Daily UI 개선');
  L.setNote(st, d5, '기호 <b>강조</b> & 테스트 점검');
  const t1 = L.saveTask(st, {title: '물 1L 마시기', date: T, time: '09:00', priority: 'important', category: 'health',
    memo: '깨끗한 컵 사용하기', steps: [{text: '주전자 물 채우기', done: true}, {text: '물컵 꺼내기', done: false}]}).task;
  t1.done = true;
  L.saveTask(st, {title: '보고서 초안 쓰기', date: d2, time: '10:00', priority: 'important', category: 'work', memo: '', steps: []});
  L.saveTask(st, {title: '오래된 사진 정리', date: d50, time: '', priority: 'normal', category: 'home', memo: '', steps: []});
  L.saveTask(st, {title: '치과 예약 확인', date: dNext, time: '', priority: 'normal', category: 'health', memo: '', steps: []});
  L.saveTask(st, {title: '매일 스트레칭', date: L.addDays(T, -10), time: '', priority: 'normal', category: 'health', memo: '', steps: [],
    repeat: {freq: 'daily', interval: 1}});
  L.saveHabit(st, {title: '하루 20분 운동', days: [0,1,2,3,4,5,6], category: 'health'});
  const hWater = L.saveHabit(st, {title: '물 많이 마시기', days: [1,3,5], category: 'health'}).habit;
  hWater.createdAt = '2026-11-01T00:00:00.000Z';
  ND.Storage.save(st); ND.App.setState(st);
  window.__seed = {T, d1, d2, d3, d5, d50, dNext, habitWaterDate: L.habitSearchDate(hWater, T)};
  const r = document.querySelector('.nav-item[data-tab="records"]'); if (r) r.click();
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
  if (!root) return {orphans: [], mids: []};
  const orphans = [], mids = [];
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
    if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA' || cs.whiteSpace === 'nowrap' || cs.textOverflow === 'ellipsis') continue;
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
    const isHangul = ch => ch && ch >= '가' && ch <= '힣';
    for (let i = 0; i < lines.length - 1; i++) {
      const rawCur = lines[i].chars, cur = rawCur.replace(/\s+$/, ''), nxt = lines[i + 1].chars.replace(/^\s+/, '');
      if (/\s$/.test(rawCur)) continue;
      if (isHangul(cur[cur.length - 1]) && isHangul(nxt[0])) {
        mids.push({cls: String(el.className).slice(0, 40), text: txt.trim().slice(0, 40)});
        break;
      }
    }
    const last = lines[lines.length - 1], w = lines.map(l => l.right - l.left);
    const maxW = Math.max(...w), lastW = w[w.length - 1];
    const lastChars = last.chars.trim();
    if ((lastChars.length <= 2 || lastW < maxW * 0.22) && maxW > 60) {
      orphans.push({cls: String(el.className).slice(0, 40), text: txt.trim().slice(0, 40), last: lastChars.slice(0, 8)});
    }
  }
  return {orphans: orphans, mids: mids};
}"""


def http_checks():
    print('· 1. HTTP 200 · 버전 · 캐시')
    bad_req = []
    for a in ASSETS:
        url = BASE + a
        try:
            with urllib.request.urlopen(url, timeout=25) as r:
                if r.status != 200:
                    bad_req.append('%s %d' % (a or '/', r.status))
        except Exception as e:
            bad_req.append('%s %s' % (a or '/', str(e)[:40]))
    if not bad_req:
        ok('HTTP 200: 셸·js 7·css·dist·docs 2개 + 치비 자산 %d개 (캐릭터 5·방 9·가구 40·착용 39)' % (len(ASSETS) - 15))
    else:
        bad('HTTP 실패 %d: %s' % (len(bad_req), bad_req[:6]))
    with urllib.request.urlopen(BASE + 'sw.js?v=1180', timeout=25) as r:
        sw = r.read().decode('utf-8', 'ignore')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.18.0-1' and './js/app.js' in sw and './js/logic.js' in sw and './js/storage.js' in sw:
        ok('sw.js 라이브: 캐시 noah-daily-v1.18.0-1 · SHELL(app·logic·storage·css) 포함')
    else:
        bad('sw.js 라이브 이상: %s' % (m.group(1) if m else '없음'))
    with urllib.request.urlopen(BASE + 'js/data.js?v=1180', timeout=25) as r:
        dj = r.read().decode('utf-8', 'ignore')
    if "version: '1.18.0'" in dj and 'ND.SEARCH_LIMIT = 100' in dj and 'ND.SEARCH_SNIPPET = 72' in dj:
        ok('data.js 라이브 버전 1.18.0 · SEARCH_LIMIT 100 · SEARCH_SNIPPET 72')
    else:
        bad('data.js 라이브 버전/상수 이상')
    with urllib.request.urlopen(BASE + 'docs/v1.18.0.md', timeout=25) as r:
        dd = r.read().decode('utf-8', 'ignore')
    if '기록 검색' in dd and 'searchRecords' in dd and '한계' in dd and 'updateSearchView' in dd:
        ok('docs/v1.18.0.md 라이브 반영')
    else:
        bad('docs/v1.18.0.md 라이브 내용 부족')
    with urllib.request.urlopen(BASE + 'docs/v1.18.0-references.md', timeout=25) as r:
        dr = r.read().decode('utf-8', 'ignore')
    if '레퍼런스' in dr and 'Google Keep' in dr and 'Todoist' in dr and 'Day One' in dr and 'TickTick' in dr:
        ok('docs/v1.18.0-references.md 라이브 반영 (Google Keep·Todoist·Day One·TickTick 등)')
    else:
        bad('docs/v1.18.0-references.md 라이브 내용 부족')
    with urllib.request.urlopen(BASE + 'dist/noah-daily.html?v=1180', timeout=25) as r:
        dh = r.read().decode('utf-8', 'ignore')
    if "version: '1.18.0'" in dh and 'searchRecords' in dh and 'recordSearchHtml' in dh and 'search-mark' in dh and 'record-search__input' in dh:
        ok('dist 단일 파일 라이브 1.18.0 · 기록 검색 코드·스타일 포함')
    else:
        bad('dist 라이브 내용 이상')


def main():
    http_checks()
    print('· 2. 브라우저 (390×844 · 320×568)')
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-dev-shm-usage', '--mute-audio'])
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True, accept_downloads=True)
        page = ctx.new_page()
        errs, perrs, failed = [], [], []
        page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: perrs.append(str(e)))
        page.on('requestfailed', lambda r: failed.append(r.url))
        page.goto(BASE + 'index.html?v=1180', wait_until='networkidle')
        page.wait_for_timeout(700)
        ver = page.evaluate('() => ND.APP.version')
        if ver == '1.18.0':
            ok('라이브 실행 버전 1.18.0')
        else:
            bad('라이브 실행 버전 이상: %s' % ver)

        page.evaluate(SEED, {})
        page.wait_for_timeout(560)

        # 1) 검색 전 안내
        pre = page.evaluate("""() => { const inp = document.querySelector('#record-search-input'); const clr = document.querySelector('#record-search-clear');
          return {placeholder: inp.placeholder, inputH: Math.round(inp.getBoundingClientRect().height), clearHidden: clr.hidden,
            scopes: Array.from(document.querySelectorAll('.record-search__scope')).map(x => x.textContent).join(','),
            scopeH: Array.from(document.querySelectorAll('.record-search__scope')).map(x => Math.round(x.getBoundingClientRect().height)),
            guide: (document.querySelector('.search-guide__title') || {}).textContent,
            guideDesc: (document.querySelector('.search-guide__desc') || {}).textContent,
            rest: getComputedStyle(document.querySelector('.records-rest')).display,
            timeline: document.querySelectorAll('.records-rest .record-card').length}; }""")
        if (pre['placeholder'] == '일기·할 일 검색' and pre['inputH'] >= 44 and pre['clearHidden']
                and pre['scopes'] == '전체,일기,할 일,습관' and all(h >= 44 for h in pre['scopeH'])
                and pre['guide'] == '찾고 싶은 단어를 입력해 보세요'
                and pre['guideDesc'] == '일기·할 일·습관에서 지난 날짜까지 모두 찾아요.'
                and pre['rest'] != 'none' and pre['timeline'] > 0):
            ok('라이브 검색 전: 입력 %dpx(placeholder 「일기·할 일 검색」) · 지우기 숨김 · 범위 칩 44px(전체/일기/할 일/습관) · 안내 문구 · 기존 기록 영역 표시' % pre['inputH'])
        else:
            bad('라이브 검색 전 이상: %s' % pre)

        # 2) '물' 입력 — 노드 유지 · 결과 5개 (대표 스크린샷 search)
        page.click('#record-search-input')
        page.evaluate("""() => { const i = document.querySelector('#record-search-input'); i.__keep = 9; window.__ref = i; }""")
        page.type('#record-search-input', '물')
        page.wait_for_timeout(260)
        res = page.evaluate("""() => { const i = document.querySelector('#record-search-input'); const clr = document.querySelector('#record-search-clear');
          const cr = clr.getBoundingClientRect();
          return {same: i === window.__ref, keep: i.__keep, focused: document.activeElement === i, val: i.value,
            clearBox: [Math.round(cr.width), Math.round(cr.height)], searching: document.querySelector('#records-tab').classList.contains('is-searching'),
            summary: document.querySelector('.search-summary').innerText.replace(/\\s+/g, ' ').trim(),
            kinds: Array.from(document.querySelectorAll('.search-item')).map(x => x.getAttribute('data-kind')).join(','),
            n: document.querySelectorAll('.search-item').length,
            marks: Array.from(document.querySelectorAll('.search-item__title mark.search-mark')).map(m => m.textContent).join(','),
            chips: Array.from(document.querySelectorAll('.search-item .search-chip')).map(x => x.textContent).join(','),
            rows: Array.from(document.querySelectorAll('.search-item')).map(x => ({date: x.querySelector('.search-item__date').textContent,
              title: x.querySelector('.search-item__title').textContent, h: Math.round(x.getBoundingClientRect().height)})),
            seed: window.__seed}; }""")
        if (res['same'] and res['keep'] == 9 and res['focused'] and res['val'] == '물' and res['clearBox'] == [44, 44]
                and res['searching'] and res['summary'] == '「물」 검색 결과 4개 전체 기록에서' and res['n'] == 4
                and res['kinds'] == 'diary,task,habit,diary' and res['marks'] == '물,물,물,물'
                and res['chips'] == '일기,할 일,습관,일기'
                and res['rows'][0]['date'].startswith('오늘 · ') and res['rows'][3]['date'].find('11월 1일') >= 0
                and all(x['h'] >= 44 for x in res['rows'])):
            ok('라이브「물」: 입력칸 유지(노드·포커스) · 지우기 44×44 · 「물」 검색 결과 4개(전체 기록에서) · 날짜순 [일기,할 일,습관,일기] · <mark> 강조 4개 · 50일 전 일기(11월 1일) 포함')
        else:
            bad('라이브 「물」 결과 이상: %s' % res)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1180-live-search.png'))

        # 3) 범위 칩 · IME 조합
        page.click('.record-search__scope[data-scope="diary"]')
        page.wait_for_timeout(220)
        sc = page.evaluate("""() => ({val: document.querySelector('#record-search-input').value,
          summary: document.querySelector('.search-summary').innerText.replace(/\\s+/g, ' ').trim(),
          kinds: Array.from(document.querySelectorAll('.search-item')).map(x => x.getAttribute('data-kind')).join(','),
          active: document.querySelector('.record-search__scope.is-active').getAttribute('data-scope')})""")
        if sc['val'] == '물' and sc['summary'] == '「물」 검색 결과 2개 일기에서' and sc['kinds'] == 'diary,diary' and sc['active'] == 'diary':
            ok('라이브 범위 칩 「일기」: 「물」 검색 결과 2개(일기에서) · 입력값 유지 · is-active 이동')
        else:
            bad('라이브 범위 칩 이상: %s' % sc)
        page.click('.record-search__scope[data-scope="all"]')
        # 특수문자 원문 표시(태그 실행 0)
        page.evaluate("""() => { const i = document.querySelector('#record-search-input'); i.value = '강조'; i.dispatchEvent(new InputEvent('input', {bubbles: true, data: '강조'})); }""")
        page.wait_for_timeout(200)
        xss = page.evaluate("""() => { const t = document.querySelector('.search-item__title');
          return {text: t ? t.textContent : '', mark: t ? Array.from(t.querySelectorAll('mark')).map(m => m.textContent).join(',') : '',
            b: t ? t.querySelectorAll('b').length : -1, html: t ? t.innerHTML : ''}; }""")
        if xss['text'] == '기호 <b>강조</b> & 테스트 점검' and xss['mark'] == '강조' and xss['b'] == 0:
            ok('라이브 특수문자 안전: 「강조」 → 일기 원문이 글자 그대로(<b> 태그 0 · <mark>만 검색어)')
        else:
            bad('라이브 특수문자 표시 이상: %s' % xss)
        itype = page.evaluate("""() => { const i = document.querySelector('#record-search-input'); const out = [];
          i.focus(); i.value = '보고'; i.dispatchEvent(new InputEvent('input', {bubbles: true, inputType: 'insertCompositionText', data: '보고', isComposing: true}));
          out.push({step: 'c', same: i === window.__ref, keep: i.__keep, focused: document.activeElement === i, val: i.value, n: document.querySelectorAll('.search-item').length});
          i.value = '보고서'; i.dispatchEvent(new CompositionEvent('compositionend', {bubbles: true, data: '보고서'}));
          i.dispatchEvent(new InputEvent('input', {bubbles: true, inputType: 'insertText', data: '서'}));
          out.push({step: 'e', same: i === window.__ref, keep: i.__keep, focused: document.activeElement === i, val: i.value,
            n: document.querySelectorAll('.search-item').length, summary: (document.querySelector('.search-summary') || {}).textContent || ''});
          return out; }""")
        if (len(itype) == 2 and all(x['same'] and x['keep'] == 9 and x['focused'] for x in itype)
                and itype[0]['val'] == '보고' and itype[0]['n'] == 2 and itype[1]['val'] == '보고서' and itype[1]['n'] == 2
                and '「보고서」 검색 결과 2개' in itype[1]['summary']):
            ok('라이브 IME 조합 흉내(조합 중 input → compositionend): 입력칸 노드·포커스 유지 · 조합 중에도 결과 갱신(보고 2개 → 보고서 2개)')
        else:
            bad('라이브 IME 입력칸 이상: %s' % itype)

        # 4) 일기 결과 → 일기 시트 (대표 스크린샷 diary)
        page.click('.search-item[data-kind="diary"]')
        page.wait_for_timeout(380)
        dm = page.evaluate("""() => ({title: document.querySelector('#modal-title').textContent, sub: document.querySelector('.modal__sub').textContent,
          note: document.querySelector('#d-note').value, mood: (document.querySelector('.mood-btn.is-active') || {}).textContent || ''})""")
        if dm['title'] == '기분과 한 줄 일기' and dm['sub'] == '오늘' and dm['note'] == '물 1L 마시고 보고서 마무리한 날' and '최고' in dm['mood']:
            ok('라이브 일기 결과 클릭 → 「기분과 한 줄 일기」 시트(오늘 · 최고 · 일기 원문)')
        else:
            bad('라이브 일기 시트 이상: %s' % dm)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1180-live-diary.png'))
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(300)

        # 결과 없음 + 지우기
        page.evaluate("""() => { const i = document.querySelector('#record-search-input'); i.value = 'zzzz'; i.dispatchEvent(new InputEvent('input', {bubbles: true, data: 'zzzz'})); }""")
        page.wait_for_timeout(200)
        emp = page.evaluate("""() => ({title: (document.querySelector('.search-empty .empty__title') || {}).textContent,
          desc: (document.querySelector('.search-empty .empty__desc') || {}).textContent, btn: !!document.querySelector('.search-empty .btn')})""")
        if emp['title'] == '「zzzz」 검색 결과가 없어요' and emp['desc'] == '다른 단어로 찾아보거나검색 범위를 바꿔 보세요.' and not emp['btn']:
            ok('라이브 결과 없음: 「zzzz」 검색 결과가 없어요 · 안내 문구')
        else:
            bad('라이브 결과 없음 이상: %s' % emp)

        # 5) 할 일 결과 → 캘린더 날짜 상세 (대표 스크린샷 calendar)
        page.fill('#record-search-input', '보고서')
        page.wait_for_timeout(240)
        page.click('.search-item[data-kind="task"]')
        page.wait_for_timeout(460)
        tj = page.evaluate("""() => { const p = document.querySelector('.day-panel'); const r = p ? p.getBoundingClientRect() : null;
          return {tab: ND.App.ui.tab, sel: ND.App.ui.calSelected, seedD2: window.__seed.d2, human: ND.Logic.humanDate(window.__seed.d2),
            panelDate: p ? p.querySelector('.day-panel__date').textContent : '', top: r ? Math.round(r.top) : null, bottom: r ? Math.round(r.bottom) : null,
            vh: window.innerHeight, tasks: Array.from(document.querySelectorAll('.day-panel .task-title')).map(x => x.textContent),
            nav: (document.querySelector('.nav-item.is-active') || {}).getAttribute('data-tab')}; }""")
        if (tj['tab'] == 'calendar' and tj['sel'] == tj['seedD2'] and tj['panelDate'].startswith(tj['human'])
                and '보고서 초안 쓰기' in tj['tasks'] and tj['nav'] == 'calendar'
                and tj['top'] is not None and 0 <= tj['top'] < tj['vh'] - 120 and tj['bottom'] > 120):
            ok('라이브 할 일 결과 클릭 → 캘린더 그 날짜(%s) 상세로 이동 · 상세 패널이 화면 안(top %spx/%spx) · 그날 할 일 표시' % (tj['sel'], tj['top'], tj['vh']))
        else:
            bad('라이브 캘린더 이동 이상: %s' % tj)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1180-live-calendar.png'))

        # 기록 탭 복귀 시 검색 유지
        page.click('.nav-item[data-tab="records"]')
        page.wait_for_timeout(360)
        back = page.evaluate("""() => ({val: document.querySelector('#record-search-input').value,
          summary: (document.querySelector('.search-summary') || {}).innerText.replace(/\\s+/g, ' ').trim(),
          n: document.querySelectorAll('.search-item').length})""")
        if back['val'] == '보고서' and back['n'] == 2 and '「보고서」 검색 결과 2개' in back['summary']:
            ok('라이브 캘린더 → 기록 탭 복귀 시 검색어·결과 유지(보고서 2개)')
        else:
            bad('라이브 기록 탭 복귀 이상: %s' % back)

        # 6) 390 · 320 넘침 · 줄바꿈
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.wait_for_timeout(360)
            page.evaluate("""() => { const i = document.querySelector('#record-search-input'); i.value = ''; i.dispatchEvent(new InputEvent('input', {bubbles: true, data: ''})); }""")
            page.wait_for_timeout(200)
            c0 = page.evaluate(CLIP_CHECK)
            l0 = page.evaluate(LINE_ANALYZE, '#records-tab')
            page.fill('#record-search-input', '물')
            page.wait_for_timeout(240)
            c1 = page.evaluate(CLIP_CHECK)
            l1 = page.evaluate(LINE_ANALYZE, '#record-search')
            page.fill('#record-search-input', 'zzzz')
            page.wait_for_timeout(220)
            c2 = page.evaluate(CLIP_CHECK)
            l2 = page.evaluate(LINE_ANALYZE, '#record-search')
            # 일기 시트
            page.fill('#record-search-input', '보고서')
            page.wait_for_timeout(220)
            page.click('.search-item[data-kind="diary"]')
            page.wait_for_timeout(380)
            c3 = page.evaluate(CLIP_CHECK)
            l3 = page.evaluate(LINE_ANALYZE, '#modal-root')
            page.click('#modal-root [data-act="modal-close"]')
            page.wait_for_timeout(260)
            if all(c['sw'] <= c['cw'] + 1 and not c['over'] for c in (c0, c1, c2, c3)):
                ok('%d×%d 넘침 0 (검색 전·결과·결과 없음·일기 시트)' % (w, h))
            else:
                bad('%d×%d 넘침: %s' % (w, h, [c['over'][:2] or c['sw'] for c in (c0, c1, c2, c3)]))
            mids = l0['mids'] + l1['mids'] + l2['mids'] + l3['mids']
            orph = l0['orphans'] + l1['orphans'] + l2['orphans']
            if not orph and not mids:
                ok('%d×%d 고아 줄 0 · 단어 중간 줄바꿈 0 (검색 전·결과·빈 상태·일기 시트)' % (w, h))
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
        b.close()
    print('=' * 62)
    print('스크린샷: %s/noah-daily-v1180-live-*.png' % OUT)
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗ ' + i)
        sys.exit(1)
    print('1.18.0 라이브 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
