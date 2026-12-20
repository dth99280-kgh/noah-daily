#!/usr/bin/env python3
"""NOAH Daily 1.20.0 라이브(GitHub Pages) 검증:
HTTP 200 (index·sw·js·css·dist·docs 1.20.0/레퍼런스·치비 자산 5+9+40+39) · sw 캐시 noah-daily-v1.20.0-1 · 앱 버전 1.20.0 ·
통계 탭 「습관별 기록」 행 44px·role=button·aria-label → 습관 상세 시트(머리·요약 3칸·12주 잔디밭 84칸=12열×7행·색 구분·범례·오늘 강조·요일별 7칸·최근 기록 10개·이번 달 N/M회) ·
빈 상태 습관 문구 · 상세 열기·닫기 상태 변경 없음 · 홈 습관 줄 상세 버튼(체크 변화 없음) ·
390/320 넘침 0 · 고아 줄·단어 중간 줄바꿈 0 · 콘솔·페이지·요청 오류 0 ·
대표 스크린샷 4장 저장(downloads/art/noah-daily-v1200-live-{detail,detail-bottom,stats,detail-320}.png)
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
          'docs/v1.20.0.md', 'docs/v1.20.0-references.md'] + \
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


SEED_MAIN = r"""(opts) => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  const L = ND.Logic, T = L.todayKey();
  function mk(title, days, cat, created) {
    const h = L.saveHabit(st, {title: title, days: days, category: cat}).habit;
    h.createdAt = created;
    return h;
  }
  const h = mk('아침 스트레칭', [1,2,3,4,5], 'health', L.addDays(T, -90) + 'T00:00:00.000Z');
  const h2 = mk('주말 산책', [0,6], 'health', L.addDays(T, -90) + 'T00:00:00.000Z');
  const h3 = mk('물 마시기', [1,2,3,4,5,6,0], 'health', T + 'T00:00:00.000Z');
  function setLog(habit, k, done) { st.habitLog[L.habitKey(habit.id, k)] = {done: done, doneAt: done ? k + 'T08:00:00.000Z' : null}; }
  const ws = L.startOfWeek(T, 1);
  const first = L.addDays(ws, -77);
  const sched = [];
  for (let i = 0; i < 84; i++) { const k = L.addDays(first, i); if (k <= T && k >= L.addDays(T, -90) && (h.days.indexOf(L.weekdayOf(k)) >= 0)) sched.push(k); }
  const m = sched.length;
  sched.forEach((k, i) => setLog(h, k, (i >= m - 6) || (i >= m - 10 && i <= m - 8)));
  for (let i = 0; i < 84; i++) { const k = L.addDays(first, i); if (k <= T && i % 4 === 0 && h2.days.indexOf(L.weekdayOf(k)) >= 0) setLog(h2, k, true); }
  const cnt = {done: 0, miss: 0, off: 0, future: 0};
  for (let i = 0; i < 84; i++) {
    const k = L.addDays(first, i); let s;
    if (k > T) s = 'future';
    else if (k >= L.keyOf(new Date(h.createdAt)) && h.days.indexOf(L.weekdayOf(k)) >= 0) {
      const r = st.habitLog[L.habitKey(h.id, k)]; s = (r && r.done) ? 'done' : 'miss';
    } else s = 'off';
    cnt[s]++;
  }
  ND.Storage.save(st); ND.App.setState(st);
  window.__seed = {T: T, hId: h.id, h3Id: h3.id, cnt: cnt, first: first};
  const nav = document.querySelector('.nav-item[data-tab="stats"]'); if (nav) nav.click();
}"""

CLIP_CHECK = r"""() => {
  const vw = window.innerWidth;
  const res = {sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, over: []};
  document.querySelectorAll('#screen *, .modal *').forEach(el => {
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) return;
    const cs = getComputedStyle(el);
    if (cs.position === 'fixed' || cs.visibility === 'hidden' || cs.display === 'none') return;
    const interactive = ['BUTTON', 'A', 'INPUT', 'TEXTAREA', 'SELECT', 'LABEL'].indexOf(el.tagName) >= 0 ||
      el.getAttribute('role') === 'button' || el.getAttribute('role') === 'checkbox';
    if (r.right > vw + 1 && interactive) res.over.push(el.tagName + '.' + String(el.className).slice(0, 24));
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
    with urllib.request.urlopen(BASE + 'sw.js?v=1200', timeout=25) as r:
        sw = r.read().decode('utf-8', 'ignore')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.20.0-1' and './js/app.js' in sw and './js/logic.js' in sw and './css/style.css' in sw:
        ok('sw.js 라이브: 캐시 noah-daily-v1.20.0-1 · SHELL(app·logic·css) 포함')
    else:
        bad('sw.js 라이브 이상: %s' % (m.group(1) if m else '없음'))
    with urllib.request.urlopen(BASE + 'js/data.js?v=1200', timeout=25) as r:
        dj = r.read().decode('utf-8', 'ignore')
    if "version: '1.20.0'" in dj:
        ok('data.js 라이브 버전 1.20.0')
    else:
        bad('data.js 라이브 버전 이상')
    with urllib.request.urlopen(BASE + 'js/logic.js?v=1200', timeout=25) as r:
        lj = r.read().decode('utf-8', 'ignore')
    if 'habitDetail: function' in lj and '12주 잔디밭' in lj and 'bestWeekday' in lj:
        ok('logic.js 라이브: habitDetail(12주 잔디밭·요일별·최근 기록) 포함')
    else:
        bad('logic.js 라이브 내용 이상')
    with urllib.request.urlopen(BASE + 'docs/v1.20.0.md?v=1200', timeout=25) as r:
        dd = r.read().decode('utf-8', 'ignore')
    if '12주 잔디밭' in dd and 'habitDetail' in dd and 'weekStart' in dd and '한계' in dd and 'v1200test' in dd:
        ok('docs/v1.20.0.md 라이브 반영')
    else:
        bad('docs/v1.20.0.md 라이브 내용 부족')
    with urllib.request.urlopen(BASE + 'docs/v1.20.0-references.md?v=1200', timeout=25) as r:
        dr = r.read().decode('utf-8', 'ignore')
    if '레퍼런스' in dr and 'just streak' in dr and 'Habitify' in dr and 'Eudaemon' in dr and 'Streaks' in dr and 'GitHub' in dr:
        ok('docs/v1.20.0-references.md 라이브 반영 (just streak·Habitify·Eudaemon·Streaks·GitHub 등)')
    else:
        bad('docs/v1.20.0-references.md 라이브 내용 부족')
    with urllib.request.urlopen(BASE + 'dist/noah-daily.html?v=1200', timeout=25) as r:
        dh = r.read().decode('utf-8', 'ignore')
    if "version: '1.20.0'" in dh and 'habitDetail' in dh and 'modalHabitDetail' in dh and 'hd-grass' in dh and 'habit-detail' in dh:
        ok('dist 단일 파일 라이브 1.20.0 · 습관 상세(잔디밭·요일·모달) 코드·스타일 포함')
    else:
        bad('dist 라이브 내용 이상')


def main():
    http_checks()
    print('· 2. 브라우저 (390×844 · 320×568)')
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-dev-shm-usage', '--mute-audio'])
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        errs, perrs, failed = [], [], []
        page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: perrs.append(str(e)))
        page.on('requestfailed', lambda r: failed.append(r.url))
        page.goto(BASE + 'index.html?v=1200', wait_until='networkidle')
        page.wait_for_timeout(700)
        ver = page.evaluate('() => ND.APP.version')
        if ver == '1.20.0':
            ok('라이브 실행 버전 1.20.0')
        else:
            bad('라이브 실행 버전 이상: %s' % ver)

        # 1) 통계 탭 「습관별 기록」 → 습관 상세 시트
        page.evaluate(SEED_MAIN, {})
        page.wait_for_timeout(540)
        row = page.evaluate("""() => { const rows = Array.from(document.querySelectorAll('#habit-stats .habit-stat'));
          const hit = rows[0].querySelector('.habit-stat__hit'); const r = hit.getBoundingClientRect();
          return {rows: rows.length, html: !!document.getElementById('habit-stats'), role: hit.getAttribute('role'), act: hit.getAttribute('data-act'),
            aria: hit.getAttribute('aria-label'), popup: hit.getAttribute('aria-haspopup'), h: Math.round(r.height),
            seed: window.__seed}; }""")
        if (row['html'] and row['rows'] == 3 and row['role'] == 'button' and row['act'] == 'habit-detail'
                and '아침 스트레칭' in row['aria'] and '상세' in row['aria'] and row['popup'] == 'dialog' and row['h'] >= 44):
            ok('라이브 습관별 기록: 행 전체가 role=button 상세 버튼(%dpx · aria-label · aria-haspopup=dialog)' % row['h'])
        else:
            bad('라이브 습관별 기록 이상: %s' % row)
        page.evaluate("() => document.getElementById('habit-stats').scrollIntoView({block: 'start'})")
        page.wait_for_timeout(220)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1200-live-stats.png'))

        state_before = page.evaluate("() => JSON.stringify(ND.App.getState())")
        page.click('.habit-stat__hit')
        page.wait_for_timeout(520)
        dt = page.evaluate("""() => { const grid = document.getElementById('habit-grass-grid');
          const cells = grid ? grid.querySelectorAll('.hd-cell') : []; const gs = grid ? getComputedStyle(grid) : null;
          const cs = sel => { const el = grid.querySelector(sel); if (!el) return null; const c = getComputedStyle(el); return {bg: c.backgroundColor, border: c.borderStyle, op: c.opacity}; };
          const today = grid.querySelector('.hd-cell.is-today'); const tc = today ? getComputedStyle(today) : null;
          const wd = Array.from(document.querySelectorAll('.hd-wd__cell')).map(x => x.getAttribute('data-wd') + ':' + x.querySelector('.hd-wd__pct').textContent + ':' + x.querySelector('.hd-wd__sub').textContent);
          return {modal: ND.App.ui.modal && ND.App.ui.modal.type, title: (document.querySelector('#modal-title') || {}).textContent,
            head: (document.querySelector('.hd-head__title') || {}).textContent, cat: (document.querySelector('#habit-tag-cat') || {}).textContent,
            days: (document.querySelector('#habit-tag-days') || {}).textContent, todayChip: (document.querySelector('#habit-today') || {}).textContent,
            sum: Array.from(document.querySelectorAll('.hd-sum__item')).map(x => x.querySelector('.hd-sum__value').textContent),
            cells: cells.length, cols: gs ? gs.gridTemplateColumns.split(' ').length : 0, rows: gs ? gs.gridTemplateRows.split(' ').length : 0,
            states: ['done','miss','off','future'].map(k => grid.querySelectorAll('.hd-cell.is-' + k).length),
            doneC: cs('.hd-cell.is-done'), missC: cs('.hd-cell.is-miss'), offC: cs('.hd-cell.is-off'), futureC: cs('.hd-cell.is-future'),
            todayOutline: tc ? tc.outlineStyle + ' ' + tc.outlineWidth : '', todayKey: today ? today.getAttribute('data-key') : '',
            legend: Array.from(document.querySelectorAll('.hd-legend__item')).map(x => x.textContent.trim()),
            wd: wd, wdNote: (document.getElementById('habit-weekday-note') || {}).textContent,
            recentN: document.querySelectorAll('.hd-recent__item').length,
            recentFirst: (document.querySelector('.hd-recent__item') || {}).textContent.replace(/\\s+/g, ' ').trim(),
            month: (document.getElementById('habit-month-count') || {}).textContent,
            range: (document.getElementById('habit-grass-range') || {}).textContent,
            foot: Array.from(document.querySelectorAll('.modal__foot .btn')).map(x => x.textContent.trim())}; }""")
        seed = row['seed']
        if (dt['modal'] == 'habitdetail' and dt['title'] == '습관 상세' and dt['head'] == '아침 스트레칭' and '건강' in dt['cat'] and '평일' in dt['days']
                and dt['todayChip'] == '오늘 완료' and dt['sum'] == ['6일', '6일', dt['sum'][2]]
                and dt['cells'] == 84 and dt['cols'] == 12 and dt['rows'] == 7
                and dt['states'] == [seed['cnt']['done'], seed['cnt']['miss'], seed['cnt']['off'], seed['cnt']['future']]
                and dt['doneC'] and dt['missC'] and dt['offC'] and dt['futureC']
                and dt['doneC']['bg'] != dt['missC']['bg'] and dt['offC']['border'] == 'dashed' and dt['futureC']['border'] == 'dotted'
                and dt['todayOutline'].startswith('solid') and dt['todayKey'] == seed['T']
                and dt['legend'] == ['완료', '미완료', '예정 없음', '미래', '오늘']
                and len(dt['wd']) == 7 and dt['wd'][0].startswith('1:') and dt['wd'][5].endswith('쉬는 날') and dt['wd'][6].endswith('쉬는 날')
                and '가장 잘 지킨 요일은' in dt['wdNote'] and dt['recentN'] == 10 and '오늘' in dt['recentFirst']
                and dt['month'].startswith('이번 달 ') and dt['month'].endswith('회') and '~' in dt['range']
                and dt['foot'] == ['습관 수정', '닫기']):
            ok('라이브 상세 시트: 아침 스트레칭 · 🌿 건강 · 평일 · 오늘 완료 · 요약 %s · 잔디밭 84칸(12열×7행 · 완료 %d·미완료 %d·예정 없음 %d·미래 %d) · 색/점선 구분 · 오늘 아웃라인 · 범례 5종 · 요일 7칸(토·일 쉬는 날) · 최근 10개 · 「%s」 · %s'
               % (', '.join(dt['sum']), dt['states'][0], dt['states'][1], dt['states'][2], dt['states'][3], dt['month'], dt['range']))
        else:
            bad('라이브 상세 시트 이상: %s' % dt)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1200-live-detail.png'))
        page.evaluate("() => { const b = document.querySelector('.modal__body'); b.scrollTop = b.scrollHeight; }")
        page.wait_for_timeout(220)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1200-live-detail-bottom.png'))
        page.evaluate("() => { document.querySelector('.modal__body').scrollTop = 0; }")
        page.wait_for_timeout(140)

        # 닫기 → 상태 변화 없음
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(260)
        state_after = page.evaluate("() => JSON.stringify(ND.App.getState())")
        closed = page.evaluate("() => ({modal: ND.App.ui.modal, root: document.querySelector('#modal-root').innerHTML.length})")
        if closed['modal'] is None and closed['root'] == 0 and state_before == state_after:
            ok('라이브 상세 시트 닫기: 모달 닫힘 · 앱 상태(habitLog·XP·별·원장) 그대로(상태 변경 없음)')
        else:
            bad('라이브 닫기/상태 이상: %s / same %s' % (closed, state_before == state_after))

        # 2) 빈 상태 습관(오늘 생성 · 기록 없음)
        page.evaluate("""() => { const rows = Array.from(document.querySelectorAll('#habit-stats .habit-stat'));
          rows.find(x => x.getAttribute('data-habit-id') === window.__seed.h3Id).querySelector('.habit-stat__hit').click(); }""")
        page.wait_for_timeout(460)
        em = page.evaluate("""() => { const grid = document.getElementById('habit-grass-grid');
          return {head: (document.querySelector('.hd-head__title') || {}).textContent,
            banner: !!document.getElementById('habit-detail-empty'), bannerText: (document.getElementById('habit-detail-empty') || {}).textContent.replace(/\\s+/g, ' ').trim(),
            today: (document.querySelector('#habit-today') || {}).textContent,
            sum: Array.from(document.querySelectorAll('.hd-sum__item')).map(x => x.querySelector('.hd-sum__value').textContent),
            states: ['done','miss','off','future'].map(k => grid.querySelectorAll('.hd-cell.is-' + k).length),
            wdDash: Array.from(document.querySelectorAll('.hd-wd__cell')).filter(x => x.querySelector('.hd-wd__pct').textContent === '–').length,
            wdNote: (document.getElementById('habit-weekday-note') || {}).textContent,
            recent: Array.from(document.querySelectorAll('.hd-recent__item')).map(x => x.textContent.replace(/\\s+/g, ' ').trim()),
            month: (document.getElementById('habit-month-count') || {}).textContent}; }""")
        if (em['head'] == '물 마시기' and em['banner'] and '아직 완료 기록이 없어요' in em['bannerText'] and em['today'] == '오늘 미완료'
                and em['sum'] == ['0일', '0일', '0%'] and em['states'][0] == 0 and em['states'][1] == 1 and em['states'][3] == 6
                and em['wdDash'] == 6 and em['wdNote'] == '아직 완료한 목표 요일이 없어요.'
                and len(em['recent']) == 1 and '미완료' in em['recent'][0] and em['month'] == '이번 달 0/11회'):
            ok('라이브 빈 상태 습관: 🌱 「아직 완료 기록이 없어요…」 · 오늘 미완료 · 0일/0일/0%% · 잔디밭(오늘만 미완료 1 · 예정 없음 77 · 미래 6) · 요일 6칸 – · 최근 1개(미완료) · 「%s」' % em['month'])
        else:
            bad('라이브 빈 상태 이상: %s' % em)
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(240)

        # 3) 홈 습관 줄 상세 버튼(체크 변화 없음)
        page.evaluate("() => { document.querySelector('.nav-item[data-tab=\"home\"]').click(); }")
        page.wait_for_timeout(480)
        home = page.evaluate("""() => ({more: document.querySelectorAll('.habit-more').length,
          h: document.querySelector('.habit-more') ? Math.round(document.querySelector('.habit-more').getBoundingClientRect().height) : 0,
          aria: (document.querySelector('.habit-more') || {}).getAttribute ? document.querySelector('.habit-more').getAttribute('aria-label') : ''})""")
        log_before = page.evaluate("() => JSON.stringify(ND.App.getState().habitLog)")
        if home['more'] >= 1 and home['h'] >= 44 and '상세 보기' in home['aria']:
            page.click('.habit-more')
            page.wait_for_timeout(440)
            hm = page.evaluate("() => ({modal: ND.App.ui.modal && ND.App.ui.modal.type, head: (document.querySelector('.hd-head__title') || {}).textContent})")
            log_after = page.evaluate("() => JSON.stringify(ND.App.getState().habitLog)")
            if hm['modal'] == 'habitdetail' and hm['head'] == '아침 스트레칭' and log_before == log_after:
                ok('라이브 홈 습관 줄: 차트 상세 버튼(%dpx · aria-label) → 상세 시트 · habitLog 그대로(체크 변화 없음)' % home['h'])
            else:
                bad('라이브 홈 상세 버튼 이상: %s / same %s' % (hm, log_before == log_after))
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(220)
        else:
            bad('라이브 홈 상세 버튼 이상: %s' % home)

        # 4) 390 · 320 넘침 · 줄바꿈
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.wait_for_timeout(300)
            page.evaluate(SEED_MAIN, {})
            page.wait_for_timeout(460)
            page.evaluate("() => document.getElementById('habit-stats').scrollIntoView({block: 'start'})")
            page.wait_for_timeout(220)
            c0 = page.evaluate(CLIP_CHECK)
            l0 = page.evaluate(LINE_ANALYZE, '#habit-stats')
            page.click('.habit-stat__hit')
            page.wait_for_timeout(480)
            c1 = page.evaluate(CLIP_CHECK)
            l1 = page.evaluate(LINE_ANALYZE, '#modal-root')
            ov = page.evaluate("""() => Array.from(document.querySelectorAll('.hd-wd__cell, .hd-wd__pct, .hd-recent__item, .hd-sum__item, .hd-legend, .hd-grass')).filter(x => x.scrollWidth > x.clientWidth + 1).map(x => String(x.className).slice(0, 30) + ':' + x.scrollWidth + '>' + x.clientWidth)""")
            if w == 320:
                page.screenshot(path=os.path.join(OUT, 'noah-daily-v1200-live-detail-320.png'))
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(240)
            page.evaluate("""() => { const rows = Array.from(document.querySelectorAll('#habit-stats .habit-stat'));
              rows.find(x => x.getAttribute('data-habit-id') === window.__seed.h3Id).querySelector('.habit-stat__hit').click(); }""")
            page.wait_for_timeout(460)
            c2 = page.evaluate(CLIP_CHECK)
            l2 = page.evaluate(LINE_ANALYZE, '#modal-root')
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(220)
            if all(c['sw'] <= c['cw'] + 1 and not c['over'] for c in (c0, c1, c2)) and not ov:
                ok('%d×%d 넘침 0 (습관별 기록 · 상세 시트 · 빈 상태 시트 · 칸 내부 가로 넘침 0)' % (w, h))
            else:
                bad('%d×%d 넘침: %s %s' % (w, h, [c['over'][:2] or c['sw'] for c in (c0, c1, c2)], ov[:3]))
            mids = l0['mids'] + l1['mids'] + l2['mids']
            orph = l0['orphans'] + l1['orphans'] + l2['orphans']
            if not orph and not mids:
                ok('%d×%d 고아 줄 0 · 단어 중간 줄바꿈 0 (습관별 기록 · 상세 시트 · 빈 상태 시트)' % (w, h))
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
    print('스크린샷: %s/noah-daily-v1200-live-*.png' % OUT)
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗ ' + i)
        sys.exit(1)
    print('1.20.0 라이브 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
