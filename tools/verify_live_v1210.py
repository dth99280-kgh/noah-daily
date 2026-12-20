#!/usr/bin/env python3
"""NOAH Daily 1.21.0 라이브(GitHub Pages) 검증:
HTTP 200 (index·sw·js 7·css·dist·docs 1.21.0/레퍼런스·치비 자산 5+9+40+39) · sw 캐시 noah-daily-v1.21.0-1 · 앱 버전 1.21.0 ·
통계 탭 「습관별 기록」 → 습관 상세: 오늘 상태 칩 button(44px · aria-pressed · aria-label) · 안내 한 줄 · 하단 「습관 수정」·「공유 카드」·「닫기」(44px) ·
오늘 체크 해제/체크(같은 L.toggleHabit · 원장 1회 지급 · 즉시 재렌더 — 요약·잔디밭·요일별·최근 기록) · 해제 후 재체크 중복 없음 ·
쉬는 날 차단(span + 안내 + 기록 불변) · 「공유 카드」 미리보기 시트(1080×1440 PNG · 칩 5개 · 카드 SVG 84칸) · PNG 저장 파일 이름 · 닫으면 상세 복귀 ·
390/320 넘침 0 · 고아 줄·단어 중간 줄바꿈 0 · 콘솔·페이지·요청 오류 0 ·
대표 스크린샷 4장 저장(downloads/art/noah-daily-v1210-live-{detail,detail-bottom,card,sheet}.png + detail-320.png)
"""
import base64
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
          'docs/v1.21.0.md', 'docs/v1.21.0-references.md'] + \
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
  /* 업적을 미리 평가한 뒤 XP·별을 되돌려 오늘 체크의 증감을 깨끗하게 측정 */
  L.evaluateAchievements(st);
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  ND.Storage.save(st); ND.App.setState(st);
  const d = L.habitDetail(st, h, T);
  window.__seed = {T: T, hId: h.id, h2Id: h2.id, h3Id: h3.id,
    fileName: ND.ShareCard.habitFileName(st), xp0: 1240, points0: 860,
    ledgerN0: Object.keys(st.ledger).length, streak0: d.streak, best0: d.bestStreak,
    last30: d.last30, counts: d.grid.counts,
    wd: d.weekday.map(w => ({wd: w.wd, isTarget: w.isTarget, has: w.has, pct: w.pct, done: w.done, scheduled: w.scheduled}))};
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

DETAIL_JS = r"""() => {
  const st = ND.App.getState();
  const L = ND.Logic, T = L.todayKey();
  const hid = (ND.App.ui.modal && ND.App.ui.modal.data && ND.App.ui.modal.data.id) || window.__seed.hId;
  const h = L.habitById(st, hid);
  const d = L.habitDetail(st, h, T);
  const chip = document.getElementById('habit-today');
  const cr = chip ? chip.getBoundingClientRect() : null;
  const grid = document.getElementById('habit-grass-grid');
  const cells = grid ? Array.from(grid.querySelectorAll('.hd-cell')) : [];
  const todayCell = grid ? grid.querySelector('.hd-cell.is-today') : null;
  const recent0 = document.querySelector('.hd-recent__item');
  return {
    modal: ND.App.ui.modal && ND.App.ui.modal.type,
    head: (document.querySelector('.hd-head__title') || {}).textContent,
    chip: chip ? {tag: chip.tagName, cls: chip.className, txt: chip.textContent.trim(), h: Math.round(cr.height),
      act: chip.getAttribute('data-act'), id: chip.getAttribute('data-id'), pressed: chip.getAttribute('aria-pressed'), aria: chip.getAttribute('aria-label')} : null,
    hint: (document.getElementById('habit-today-hint') || {}).textContent,
    sum: Array.from(document.querySelectorAll('.hd-sum__item')).map(x => x.querySelector('.hd-sum__value').textContent),
    cells: cells.length, states: ['done','miss','off','future'].map(k => grid ? grid.querySelectorAll('.hd-cell.is-' + k).length : 0),
    todayState: todayCell ? todayCell.getAttribute('data-state') : null,
    wd0: (document.querySelector('.hd-wd__cell') || {}).getAttribute ? document.querySelector('.hd-wd__cell').getAttribute('data-rate') : null,
    wd0pct: (document.querySelector('.hd-wd__pct') || {}).textContent,
    recent0: recent0 ? {done: recent0.getAttribute('data-done'), txt: recent0.textContent.replace(/\s+/g, ' ').trim()} : null,
    foot: Array.from(document.querySelectorAll('.modal__foot .btn')).map(x => ({t: x.textContent.trim(), act: x.getAttribute('data-act'), h: Math.round(x.getBoundingClientRect().height)})),
    logic: {doneToday: d.doneToday, restToday: d.restToday, streak: d.streak, best: d.bestStreak, last30: d.last30, counts: d.grid.counts,
      wd0: d.weekday[0]},
    state: {xp: st.progress.xp, points: st.progress.points, ledgerN: Object.keys(st.ledger).length,
      ledgerKey: !!st.ledger['habit:' + L.habitKey(h.id, T)], logToday: st.habitLog[L.habitKey(h.id, T)] || null},
    toasts: Array.from(document.querySelectorAll('.toast__text')).map(x => x.textContent)
  };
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
    with urllib.request.urlopen(BASE + 'sw.js?v=1210', timeout=25) as r:
        sw = r.read().decode('utf-8', 'ignore')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.21.0-1' and './js/app.js' in sw and './js/logic.js' in sw and './css/style.css' in sw:
        ok('sw.js 라이브: 캐시 noah-daily-v1.21.0-1 · SHELL(app·logic·sharecard·css) 포함')
    else:
        bad('sw.js 라이브 이상: %s' % (m.group(1) if m else '없음'))
    with urllib.request.urlopen(BASE + 'js/data.js?v=1210', timeout=25) as r:
        dj = r.read().decode('utf-8', 'ignore')
    if "version: '1.21.0'" in dj:
        ok('data.js 라이브 버전 1.21.0')
    else:
        bad('data.js 라이브 버전 이상')
    with urllib.request.urlopen(BASE + 'js/sharecard.js?v=1210', timeout=25) as r:
        sj = r.read().decode('utf-8', 'ignore')
    if 'function habitStats' in sj and 'function buildHabit' in sj and 'function habitPng' in sj and 'noah-daily-habit-' in sj:
        ok('sharecard.js 라이브: habitStats·buildHabit·habitPng·habitFileName(noah-daily-habit-) 포함')
    else:
        bad('sharecard.js 라이브 내용 이상')
    with urllib.request.urlopen(BASE + 'js/app.js?v=1210', timeout=25) as r:
        aj = r.read().decode('utf-8', 'ignore')
    if "'habit-detail-toggle'" in aj and 'function openHabitShare' in aj and 'function modalHabitShare' in aj and 'hd-today--btn' in aj:
        ok('app.js 라이브: habit-detail-toggle·openHabitShare·modalHabitShare·hd-today--btn 포함')
    else:
        bad('app.js 라이브 내용 이상')
    with urllib.request.urlopen(BASE + 'docs/v1.21.0.md?v=1210', timeout=25) as r:
        dd = r.read().decode('utf-8', 'ignore')
    if '습관 리포트 공유 카드' in dd and 'habitDetail' in dd and 'habitStats' in dd and 'buildHabit' in dd and '한계' in dd and 'v1210test' in dd:
        ok('docs/v1.21.0.md 라이브 반영')
    else:
        bad('docs/v1.21.0.md 라이브 내용 부족')
    with urllib.request.urlopen(BASE + 'docs/v1.21.0-references.md?v=1210', timeout=25) as r:
        dr = r.read().decode('utf-8', 'ignore')
    if '레퍼런스' in dr and 'Simply Habits' in dr and 'Streaks' in dr and 'Habitify' in dr and 'Goal4' in dr and 'Streaky' in dr:
        ok('docs/v1.21.0-references.md 라이브 반영 (Simply Habits·Streaks·Habitify·Goal4·Streaky 등)')
    else:
        bad('docs/v1.21.0-references.md 라이브 내용 부족')
    with urllib.request.urlopen(BASE + 'dist/noah-daily.html?v=1210', timeout=25) as r:
        dh = r.read().decode('utf-8', 'ignore')
    if "version: '1.21.0'" in dh and 'habitStats' in dh and 'buildHabit' in dh and 'habitPng' in dh and 'habit-detail-toggle' in dh and 'habitshare' in dh:
        ok('dist 단일 파일 라이브 1.21.0 · 오늘 체크·습관 리포트 공유 카드 코드·스타일 포함')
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
        page.goto(BASE + 'index.html?v=1210', wait_until='networkidle')
        page.wait_for_timeout(700)
        ver = page.evaluate('() => ND.APP.version')
        if ver == '1.21.0':
            ok('라이브 실행 버전 1.21.0')
        else:
            bad('라이브 실행 버전 이상: %s' % ver)

        page.evaluate(SEED_MAIN, {})
        page.wait_for_timeout(540)
        seed = page.evaluate('() => window.__seed')
        page.evaluate("() => document.getElementById('habit-stats').scrollIntoView({block: 'start'})")
        page.wait_for_timeout(220)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1200-live-stats.png')) if False else None

        # 1) 습관 상세 → 오늘 상태 칩 버튼
        page.evaluate("""(id) => { const rows = Array.from(document.querySelectorAll('#habit-stats .habit-stat'));
          rows.find(x => x.getAttribute('data-habit-id') === id).querySelector('.habit-stat__hit').click(); }""", seed['hId'])
        page.wait_for_timeout(520)
        dt = page.evaluate(DETAIL_JS)
        if (dt['modal'] == 'habitdetail' and dt['head'] == '아침 스트레칭' and dt['chip']['tag'] == 'BUTTON'
                and dt['chip']['txt'] == '오늘 완료' and 'hd-today--btn' in dt['chip']['cls'] and 'is-done' in dt['chip']['cls']
                and dt['chip']['h'] >= 44 and dt['chip']['act'] == 'habit-detail-toggle' and dt['chip']['id'] == seed['hId']
                and dt['chip']['pressed'] == 'true' and '체크 해제' in dt['chip']['aria']
                and dt['hint'] == '오늘 상태를 누르면 체크를 해제해요.'
                and dt['sum'][0] == '%d일' % seed['streak0'] and dt['sum'][1] == '%d일' % seed['best0']
                and dt['cells'] == 84 and dt['states'] == [seed['counts']['done'], seed['counts']['miss'], seed['counts']['off'], seed['counts']['future']]
                and [f['t'] for f in dt['foot']] == ['습관 수정', '공유 카드', '닫기']
                and [f['act'] for f in dt['foot']] == ['habit-edit', 'habit-share-open', 'modal-close']
                and all(f['h'] >= 44 for f in dt['foot'])):
            ok('라이브 상세: 아침 스트레칭 · 오늘 완료 칩 button(%dpx · aria-pressed=true · data-act=habit-detail-toggle · aria-label에 체크 해제) · 안내 「%s」 · 요약 %s · 잔디밭 84칸(완료 %d·미완료 %d·예정 없음 %d·미래 %d) · 하단 「습관 수정」·「공유 카드」·「닫기」(44px)'
               % (dt['chip']['h'], dt['hint'], ' / '.join(dt['sum']), dt['states'][0], dt['states'][1], dt['states'][2], dt['states'][3]))
        else:
            bad('라이브 상세 시트 이상: %s' % dt)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1210-live-detail.png'))

        # 2) 오늘 체크 해제 → 즉시 재렌더
        before = dt['state']
        page.click('#habit-today')
        page.wait_for_timeout(480)
        off = page.evaluate(DETAIL_JS)
        w0 = off['logic']['wd0']
        if (not off['logic']['doneToday'] and off['logic']['streak'] == 0 and off['logic']['best'] == seed['best0'] - 1
                and off['logic']['last30']['done'] == seed['last30']['done'] - 1
                and off['logic']['counts'] == {'done': seed['counts']['done'] - 1, 'miss': seed['counts']['miss'] + 1, 'off': seed['counts']['off'], 'future': seed['counts']['future']}
                and off['chip']['txt'] == '오늘 미완료' and 'is-todo' in off['chip']['cls'] and off['chip']['pressed'] == 'false'
                and '완료 체크' in off['chip']['aria'] and off['hint'] == '오늘 상태를 누르면 바로 체크해요.'
                and off['sum'][0] == '0일' and off['sum'][1] == '%d일' % (seed['best0'] - 1)
                and off['states'] == [seed['counts']['done'] - 1, seed['counts']['miss'] + 1, seed['counts']['off'], seed['counts']['future']]
                and off['todayState'] == 'miss'
                and off['wd0pct'] == str(w0['pct']) + '%' and off['wd0'] == str(w0['pct']) and w0['done'] == seed['wd'][0]['done'] - 1
                and off['recent0']['done'] == '0' and '미완료' in off['recent0']['txt']
                and off['state']['xp'] == before['xp'] and off['state']['points'] == before['points']
                and off['state']['ledgerN'] == before['ledgerN'] and not off['state']['ledgerKey']
                and any('오늘 체크를 해제했어요' in t for t in off['toasts'])):
            ok('라이브 오늘 체크 해제: 같은 L.toggleHabit로 기록만 해제(원장·XP·별 그대로) · 시트 즉시 재렌더 — 「오늘 미완료」 · 잔디밭 %d/%d · 월요일 %s(%d/%d) · 최근 기록 오늘 미완료 · 요약 %s'
               % (off['states'][0], off['states'][1], off['wd0pct'], w0['done'], w0['scheduled'], ' / '.join(off['sum'])))
        else:
            bad('라이브 체크 해제 이상: %s' % {k: off[k] for k in ('chip', 'hint', 'sum', 'states', 'todayState', 'wd0pct', 'recent0', 'state', 'toasts')})
        page.evaluate("() => { const b = document.querySelector('.modal__body'); b.scrollTop = b.scrollHeight; }")
        page.wait_for_timeout(220)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1210-live-detail-bottom.png'))
        page.evaluate("() => { document.querySelector('.modal__body').scrollTop = 0; }")
        page.wait_for_timeout(140)

        # 3) 체크 — 원장 1회 지급
        page.click('#habit-today')
        page.wait_for_timeout(520)
        on = page.evaluate(DETAIL_JS)
        if (on['logic']['doneToday'] and on['logic']['streak'] == seed['streak0'] and on['logic']['best'] == seed['best0']
                and on['logic']['last30']['done'] == seed['last30']['done'] and on['logic']['counts'] == seed['counts']
                and on['chip']['txt'] == '오늘 완료' and on['chip']['pressed'] == 'true'
                and on['hint'] == '오늘 상태를 누르면 체크를 해제해요.'
                and on['sum'][0] == '%d일' % seed['streak0'] and on['sum'][1] == '%d일' % seed['best0']
                and on['states'] == [seed['counts']['done'], seed['counts']['miss'], seed['counts']['off'], seed['counts']['future']]
                and on['todayState'] == 'done' and on['wd0pct'] == str(seed['wd'][0]['pct']) + '%'
                and on['recent0']['done'] == '1' and '완료' in on['recent0']['txt']
                and on['state']['xp'] == before['xp'] + 10 and on['state']['points'] == before['points'] + 5
                and on['state']['ledgerN'] == before['ledgerN'] + 1 and on['state']['ledgerKey']
                and any('+10 XP · 별 5개' in t for t in on['toasts'])):
            ok('라이브 오늘 체크: L.toggleHabit(state, id, today)로 +10 XP · 별 +5 · 원장 1회 기록 · 시트 즉시 재렌더 — 오늘 완료 · 요약 %s · 잔디밭 %d/%d · 월요일 %s · 최근 기록 오늘 완료'
               % (' / '.join(on['sum']), on['states'][0], on['states'][1], on['wd0pct']))
        else:
            bad('라이브 체크 이상: %s' % {k: on[k] for k in ('chip', 'hint', 'sum', 'states', 'todayState', 'wd0pct', 'recent0', 'state', 'toasts')})

        # 해제 → 재체크 중복 없음
        page.click('#habit-today'); page.wait_for_timeout(360)
        page.click('#habit-today'); page.wait_for_timeout(420)
        again = page.evaluate(DETAIL_JS)
        if (again['logic']['doneToday'] and again['state']['xp'] == on['state']['xp'] and again['state']['points'] == on['state']['points']
                and again['state']['ledgerN'] == on['state']['ledgerN'] and again['state']['ledgerKey']
                and any('이미 보상을 받은 습관이에요' in t for t in again['toasts'])):
            ok('라이브 해제 후 재체크: XP·별·원장 그대로(중복 지급 없음) · 「이미 보상을 받은 습관이에요」')
        else:
            bad('라이브 재체크 중복 이상: %s / %s' % (again['state'], again['toasts']))

        # 4) 공유 카드 미리보기 시트
        page.click('.modal__foot [data-act="habit-share-open"]')
        page.wait_for_function("() => ND.App.ui.habitShare && ND.App.ui.habitShare.status === 'ready'", timeout=12000)
        page.wait_for_timeout(320)
        sh = page.evaluate("""() => { const img = document.querySelector('.modal .share-preview img');
          const hs = ND.App.ui.habitShare; const st = ND.App.getState(); const svg = ND.ShareCard.buildHabit(st, window.__seed.hId);
          return {modal: ND.App.ui.modal && ND.App.ui.modal.type, title: document.getElementById('modal-title').textContent,
            sub: document.querySelector('.modal__sub').textContent,
            imgW: img ? img.naturalWidth : 0, imgH: img ? img.naturalHeight : 0, src: img ? img.src.slice(0, 22) : '',
            attrW: img ? img.getAttribute('width') : null, attrH: img ? img.getAttribute('height') : null,
            chips: Array.from(document.querySelectorAll('.share-chip')).map(x => x.textContent.trim()),
            hint: Array.from(document.querySelectorAll('.modal .field__hint')).map(x => x.textContent).join(' | '),
            foot: Array.from(document.querySelectorAll('.modal__foot .btn')).map(x => x.textContent.trim()),
            footH: Array.from(document.querySelectorAll('.modal__foot .btn')).map(x => Math.round(x.getBoundingClientRect().height)),
            status: hs && hs.status, w: hs && hs.w, h: hs && hs.h, bytes: hs && hs.bytes, dataUrl: hs && hs.dataUrl,
            file: ND.ShareCard.habitFileName(st), seedFile: window.__seed.fileName,
            svgLen: svg.length,
            svgOk: svg.includes('습관 리포트') && svg.includes('아침 스트레칭') && svg.includes('🌿 건강 · 평일') && svg.includes('12주 잔디밭') && svg.includes('요일별 달성률') && svg.includes('오늘도 한 걸음, NOAH Daily'),
            svgCells: (svg.match(/width="38" height="38"/g) || []).length + (svg.match(/width="35" height="35"/g) || []).length,
            svgToday: (svg.match(/width="43" height="43"/g) || []).length,
            svgTitleFooterChar: svg.includes('나비') && svg.includes('Lv.7') && svg.includes('고양이')}; }""")
        if (sh['modal'] == 'habitshare' and sh['title'] == '습관 리포트 공유 카드'
                and sh['sub'] == '아침 스트레칭 · 최근 12주 기록을 한 장으로 모았어요'
                and sh['imgW'] == 1080 and sh['imgH'] == 1440 and sh['attrW'] == '1080' and sh['attrH'] == '1440'
                and sh['src'] == 'data:image/png;base64,' and sh['status'] == 'ready'
                and sh['w'] == 1080 and sh['h'] == 1440 and sh['bytes'] > 20000 and sh['svgLen'] > 18000
                and len(sh['chips']) == 5 and sh['chips'][0] == '🌿 아침 스트레칭'
                and sh['chips'][1] == '🔥 현재 %d일 연속' % seed['streak0'] and sh['chips'][2] == '🏆 최고 %d일' % seed['best0']
                and sh['chips'][3] == '📊 최근 30일 %d%%' % seed['last30']['pct'] and '나비 Lv.' in sh['chips'][4]
                and '1080×1440 PNG' in sh['hint'] and 'KB' in sh['hint'] and '기록으로 만든 카드예요' in sh['hint'] and '길게 눌러' in sh['hint']
                and sh['foot'] == ['닫기', 'PNG 저장'] and all(h >= 44 for h in sh['footH'])
                and sh['file'] == sh['seedFile'] and re.match(r'^noah-daily-habit-\d{8}\.png$', sh['file'])
                and sh['svgOk'] and sh['svgCells'] == 84 and sh['svgToday'] == 1 and sh['svgTitleFooterChar']):
            ok('라이브 공유 카드 시트: 「습관 리포트 공유 카드」 · 1080×1440 PNG 미리보기(%dKB) · 칩 5개(아침 스트레칭 · 현재 %d일 연속 · 최고 %d일 · 최근 30일 %d%% · 나비 Lv.7) · 안내 · 「닫기」·「PNG 저장」(44px) · 파일 %s · 카드 SVG(84칸·오늘 아웃라인·요일별·캐릭터·푸터)'
               % (sh['bytes'] // 1024, seed['streak0'], seed['best0'], seed['last30']['pct'], sh['file']))
        else:
            bad('라이브 공유 카드 시트 이상: %s' % {k: sh[k] for k in ('modal', 'title', 'sub', 'imgW', 'imgH', 'src', 'chips', 'hint', 'foot', 'status', 'w', 'h', 'bytes', 'file', 'svgLen', 'svgOk', 'svgCells', 'svgToday', 'svgTitleFooterChar')})
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1210-live-sheet.png'))
        if sh.get('dataUrl'):
            with open(os.path.join(OUT, 'noah-daily-v1210-live-card.png'), 'wb') as f:
                f.write(base64.b64decode(sh['dataUrl'].split(',', 1)[1]))

        # PNG 저장
        with page.expect_download(timeout=9000) as dl_info:
            page.click('.modal__foot [data-act="habit-share-save"]')
        dlname = dl_info.value.suggested_filename
        page.wait_for_timeout(300)
        toast = page.evaluate("() => Array.from(document.querySelectorAll('.toast')).map(x => x.textContent).join(' | ')")
        if dlname == seed['fileName'] and re.match(r'^noah-daily-habit-\d{8}\.png$', dlname) and 'PNG 카드를 저장했어요' in toast and dlname in toast:
            ok('라이브 PNG 저장: 다운로드 파일 이름 %s · 토스트 「PNG 카드를 저장했어요 · %s」' % (dlname, dlname))
        else:
            bad('라이브 PNG 저장 이상: file=%s toast=%s' % (dlname, toast))

        # 공유 시트 닫기 → 상세 복귀 → 상세 닫기
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(420)
        back = page.evaluate("() => ({modal: ND.App.ui.modal && ND.App.ui.modal.type, head: (document.querySelector('.hd-head__title') || {}).textContent, chip: (document.getElementById('habit-today') || {}).textContent})")
        if back['modal'] == 'habitdetail' and back['head'] == '아침 스트레칭' and back['chip'] == '오늘 완료':
            ok('라이브 공유 시트 「닫기」 → 습관 상세 시트 복귀(오늘 완료 유지)')
        else:
            bad('라이브 공유 시트 닫기 이상: %s' % back)
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(280)

        # 5) 쉬는 날 습관
        page.evaluate("""(id) => { const rows = Array.from(document.querySelectorAll('#habit-stats .habit-stat'));
          rows.find(x => x.getAttribute('data-habit-id') === id).querySelector('.habit-stat__hit').click(); }""", seed['h2Id'])
        page.wait_for_timeout(460)
        rest = page.evaluate(DETAIL_JS)
        log_before = page.evaluate("() => JSON.stringify(ND.App.getState().habitLog)")
        page.evaluate("() => ND.App.actions['habit-detail-toggle']({ getAttribute: () => window.__seed.h2Id })")
        page.wait_for_timeout(320)
        log_after = page.evaluate("() => JSON.stringify(ND.App.getState().habitLog)")
        rest_toast = page.evaluate("() => Array.from(document.querySelectorAll('.toast__text')).map(x => x.textContent)")
        if (rest['modal'] == 'habitdetail' and rest['head'] == '주말 산책' and rest['chip']['tag'] == 'SPAN'
                and rest['chip']['txt'] == '오늘은 쉬는 날' and not rest['chip']['act']
                and rest['hint'] == '오늘은 쉬는 날이에요. 목표 요일에 체크할 수 있어요.'
                and rest['logic']['restToday'] and not rest['logic']['doneToday']
                and log_before == log_after and any('오늘은 쉬는 날이에요' in t for t in rest_toast)):
            ok('라이브 쉬는 날 습관(주말 산책): 오늘 상태 칩은 span(「오늘은 쉬는 날」 · 버튼 아님) · 안내 「%s」 · 액션을 직접 불러도 토스트만 하고 habitLog 그대로' % rest['hint'])
        else:
            bad('라이브 쉬는 날 이상: %s / same %s / %s' % (rest['chip'], log_before == log_after, rest_toast))
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(260)

        # 6) 390 · 320 넘침 · 줄바꿈
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.wait_for_timeout(300)
            page.evaluate(SEED_MAIN, {})
            page.wait_for_timeout(460)
            seed = page.evaluate('() => window.__seed')
            page.evaluate("() => document.getElementById('habit-stats').scrollIntoView({block: 'start'})")
            page.wait_for_timeout(200)
            c0 = page.evaluate(CLIP_CHECK)
            l0 = page.evaluate(LINE_ANALYZE, '#habit-stats')
            page.evaluate("""(id) => { const rows = Array.from(document.querySelectorAll('#habit-stats .habit-stat'));
              rows.find(x => x.getAttribute('data-habit-id') === id).querySelector('.habit-stat__hit').click(); }""", seed['hId'])
            page.wait_for_timeout(480)
            c1 = page.evaluate(CLIP_CHECK)
            l1 = page.evaluate(LINE_ANALYZE, '#modal-root')
            ov = page.evaluate("""() => Array.from(document.querySelectorAll('.hd-today, .hd-head__hint, .hd-sum__item, .hd-wd__cell, .hd-recent__item, .hd-legend, .hd-grass, .modal__foot .btn')).filter(x => x.scrollWidth > x.clientWidth + 1).map(x => String(x.className).slice(0, 30) + ':' + x.scrollWidth + '>' + x.clientWidth)""")
            foot_ok = page.evaluate("""() => { const bs = Array.from(document.querySelectorAll('.modal__foot .btn')); return {h: bs.map(x => Math.round(x.getBoundingClientRect().height)), sameRow: new Set(bs.map(x => Math.round(x.getBoundingClientRect().top))).size === 1}; }""")
            if w == 320:
                page.screenshot(path=os.path.join(OUT, 'noah-daily-v1210-live-detail-320.png'))
            page.click('.modal__foot [data-act="habit-share-open"]')
            page.wait_for_function("() => ND.App.ui.habitShare && ND.App.ui.habitShare.status === 'ready'", timeout=12000)
            page.wait_for_timeout(300)
            c2 = page.evaluate(CLIP_CHECK)
            l2 = page.evaluate(LINE_ANALYZE, '#modal-root')
            ovs = page.evaluate("""() => Array.from(document.querySelectorAll('.share-chip, .share-preview, .modal__foot .btn, .modal__sub')).filter(x => x.scrollWidth > x.clientWidth + 1).map(x => String(x.className).slice(0, 30) + ':' + x.scrollWidth + '>' + x.clientWidth)""")
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(320)
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(240)
            # 쉬는 날 · 빈 상태
            page.evaluate("""(id) => { const rows = Array.from(document.querySelectorAll('#habit-stats .habit-stat'));
              rows.find(x => x.getAttribute('data-habit-id') === id).querySelector('.habit-stat__hit').click(); }""", seed['h2Id'])
            page.wait_for_timeout(460)
            c3 = page.evaluate(CLIP_CHECK)
            l3 = page.evaluate(LINE_ANALYZE, '#modal-root')
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(240)
            page.evaluate("""(id) => { const rows = Array.from(document.querySelectorAll('#habit-stats .habit-stat'));
              rows.find(x => x.getAttribute('data-habit-id') === id).querySelector('.habit-stat__hit').click(); }""", seed['h3Id'])
            page.wait_for_timeout(460)
            c4 = page.evaluate(CLIP_CHECK)
            l4 = page.evaluate(LINE_ANALYZE, '#modal-root')
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(240)
            if all(c['sw'] <= c['cw'] + 1 and not c['over'] for c in (c0, c1, c2, c3, c4)) and not ov and not ovs:
                ok('%d×%d 넘침 0 (습관별 기록 · 상세 · 공유 시트 · 쉬는 날 · 빈 상태 · 칸 내부 가로 넘침 0)' % (w, h))
            else:
                bad('%d×%d 넘침: %s %s %s' % (w, h, [c['over'][:2] or c['sw'] for c in (c0, c1, c2, c3, c4)], ov[:3], ovs[:3]))
            if all(x >= 44 for x in foot_ok['h']) and foot_ok['sameRow']:
                ok('%d×%d 하단 버튼 3개(습관 수정·공유 카드·닫기): 44px 이상 · 한 줄 (%s)' % (w, h, '·'.join('%dpx' % x for x in foot_ok['h'])))
            else:
                bad('%d×%d 하단 버튼 배치 이상: %s' % (w, h, foot_ok))
            mids = l0['mids'] + l1['mids'] + l2['mids'] + l3['mids'] + l4['mids']
            orph = l0['orphans'] + l1['orphans'] + l2['orphans'] + l3['orphans'] + l4['orphans']
            if not orph and not mids:
                ok('%d×%d 고아 줄 0 · 단어 중간 줄바꿈 0 (습관별 기록 · 상세 · 공유 시트 · 쉬는 날 · 빈 상태)' % (w, h))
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
    print('스크린샷: %s/noah-daily-v1210-live-*.png' % OUT)
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗ ' + i)
        sys.exit(1)
    print('1.21.0 라이브 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
