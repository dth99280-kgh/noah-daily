#!/usr/bin/env python3
"""NOAH Daily 1.17.0 라이브(GitHub Pages) 검증:
HTTP 200 (index·sw·js·css·dist·docs 1.17.0/레퍼런스·치비 자산 5+9+40+39) · sw 캐시 noah-daily-v1.17.0-1 · 앱 버전 1.17.0 ·
홈 「오늘의 집중」 카드 오늘 줄 「오늘 2회 · 50분」 · 통계 탭 「집중 기록」(요약 3칸 · 7칸 막대 · 최근 10개 · 할 일 없이 집중) ·
집중 시트 「오늘 기록 2회 · 50분」 · 라이브 타이머 25분 완료 → focusLog 3건째 · 토스트 기록 줄 · 시트 3회 · 홈 3회 ·
390/320 넘침 0 · 고아 줄·단어 중간 줄바꿈 0 · 콘솔·페이지·요청 오류 0 ·
대표 스크린샷 3장 저장 (downloads/art/noah-daily-v1170-live-{stats,home,sheet}.png)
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
          'docs/v1.17.0.md', 'docs/v1.17.0-references.md'] + \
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
  L.saveTask(st, {title: '보고서 초안 쓰기', date: T, time: '10:00', priority: 'important', category: 'work'});
  L.saveTask(st, {title: '책상 정리하기', date: T, time: '14:00', priority: 'normal', category: 'home'});
  const ws = L.startOfWeek(T, 1);
  const prevSun = L.addDays(ws, -1);
  const tId = st.tasks[0].id, tId2 = st.tasks[1].id;
  const nowMs = Date.now();
  L.addFocusLog(st, {date: T, at: new Date(nowMs - 7200000).toISOString(), taskId: tId, taskTitle: '보고서 초안 쓰기', minutes: 25, kind: 'focus'});
  L.addFocusLog(st, {date: T, at: new Date(nowMs - 3600000).toISOString(), taskId: null, taskTitle: '', minutes: 25, kind: 'focus'});
  L.addFocusLog(st, {date: prevSun, at: prevSun + 'T09:00:00.000Z', taskId: tId2, taskTitle: '책상 정리하기', minutes: 15, kind: 'focus'});
  for (let i = 1; i <= 8; i++) {
    const d = L.addDays(prevSun, -i);
    L.addFocusLog(st, {date: d, at: d + 'T08:00:00.000Z', taskId: null, taskTitle: '', minutes: 25, kind: 'focus'});
  }
  ND.Storage.save(st); ND.App.setState(st);
  window.__seed = {T: T, ws: ws, prevSun: prevSun, tId: tId, tId2: tId2};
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
    with urllib.request.urlopen(BASE + 'sw.js?v=1170', timeout=25) as r:
        sw = r.read().decode('utf-8', 'ignore')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.17.0-1' and './js/app.js' in sw and './js/logic.js' in sw and './js/storage.js' in sw:
        ok('sw.js 라이브: 캐시 noah-daily-v1.17.0-1 · SHELL(app·logic·storage·css) 포함')
    else:
        bad('sw.js 라이브 이상: %s' % (m.group(1) if m else '없음'))
    with urllib.request.urlopen(BASE + 'js/data.js?v=1170', timeout=25) as r:
        dj = r.read().decode('utf-8', 'ignore')
    if "version: '1.17.0'" in dj and 'ND.FOCUS_LOG_LIMIT = 500' in dj and 'focusLog: []' in dj:
        ok('data.js 라이브 버전 1.17.0 · FOCUS_LOG_LIMIT 500 · createState focusLog []')
    else:
        bad('data.js 라이브 버전/상수 이상')
    with urllib.request.urlopen(BASE + 'docs/v1.17.0.md', timeout=25) as r:
        dd = r.read().decode('utf-8', 'ignore')
    if '집중 기록' in dd and 'state.focusLog' in dd and 'addFocusLog' in dd and '한계' in dd:
        ok('docs/v1.17.0.md 라이브 반영')
    else:
        bad('docs/v1.17.0.md 라이브 내용 부족')
    with urllib.request.urlopen(BASE + 'docs/v1.17.0-references.md', timeout=25) as r:
        dr = r.read().decode('utf-8', 'ignore')
    if '레퍼런스' in dr and 'PomoFocus' in dr and 'TickTick' in dr and 'Forest' in dr:
        ok('docs/v1.17.0-references.md 라이브 반영')
    else:
        bad('docs/v1.17.0-references.md 라이브 내용 부족')
    with urllib.request.urlopen(BASE + 'dist/noah-daily.html?v=1170', timeout=25) as r:
        dh = r.read().decode('utf-8', 'ignore')
    if "version: '1.17.0'" in dh and 'addFocusLog' in dh and 'focusLogHtml' in dh and 'focus-link__today' in dh and 'fl-col__fill' in dh:
        ok('dist 단일 파일 라이브 1.17.0 · 집중 기록·주간 통계·오늘 줄 포함')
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
        page.goto(BASE + 'index.html?v=1170', wait_until='networkidle')
        page.wait_for_timeout(700)
        ver = page.evaluate('() => ND.APP.version')
        if ver == '1.17.0':
            ok('라이브 실행 버전 1.17.0')
        else:
            bad('라이브 실행 버전 이상: %s' % ver)

        page.evaluate(SEED, {})
        page.wait_for_timeout(620)

        # 1) 홈 「오늘의 집중」 카드 오늘 줄 (대표 스크린샷 home)
        home = page.evaluate("""() => { const l = document.querySelector('#focus-link');
          const t = document.querySelector('.focus-link__today');
          return {title: document.querySelector('#focus-link-title').textContent,
            sub: document.querySelector('#focus-link-sub').textContent, time: document.querySelector('#focus-link-time').textContent,
            today: t ? t.textContent : null, seed: window.__seed}; }""")
        if (home['title'] == '오늘의 집중' and home['time'] == '25:00'
                and home['sub'] == '25분 집중 · 오늘 첫 집중 +5 XP' and home['today'] == '오늘 2회 · 50분'):
            ok('라이브 홈 「오늘의 집중」 카드: 오늘 기록 요약 줄 「오늘 2회 · 50분」 (기존 제목·부제·25:00 유지)')
        else:
            bad('라이브 홈 카드 이상: %s' % home)
        page.evaluate("() => { const l = document.querySelector('#focus-link'); l.scrollIntoView({block: 'center'}); }")
        page.wait_for_timeout(280)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1170-live-home.png'))
        page.evaluate("() => window.scrollTo(0, 0)")
        page.wait_for_timeout(150)

        # 2) 통계 탭 「집중 기록」 (대표 스크린샷 stats)
        page.click('.nav-item[data-tab="stats"]')
        page.wait_for_timeout(560)
        st = page.evaluate("""() => { const sec = document.querySelector('#focus-log');
          if (!sec) return null;
          const seed = window.__seed;
          const items = Array.from(sec.querySelectorAll('.fl-item')).map(x => ({
            task: x.querySelector('.fl-item__task').textContent, date: x.querySelector('.fl-item__date').textContent,
            min: x.querySelector('.fl-item__min').innerText.replace(/\\s+/g, ''), free: x.querySelector('.fl-item__task').classList.contains('is-free')
          }));
          const cols = Array.from(sec.querySelectorAll('.fl-col')).map(c => ({min: c.querySelector('.fl-col__min').textContent,
            day: c.querySelector('.fl-col__day').textContent, date: c.querySelector('.fl-col__date').textContent,
            h: c.querySelector('.fl-col__fill').style.height, cls: c.className}));
          return {head: sec.querySelector('.section-head h2').textContent,
            muted: sec.querySelector('.section-head .muted').textContent,
            sums: Array.from(sec.querySelectorAll('.fl-sum__item')).map(x => x.innerText.replace(/\\s+/g, ' ').trim()),
            cols: cols, labels: cols.map(c => c.day).join(','),
            note: sec.querySelector('.fl-note').textContent,
            items: items, recentHead: sec.querySelector('.fl-recent__head').innerText.replace(/\\s+/g, ' ').trim(),
            aria: sec.querySelector('.fl-chart').getAttribute('aria-label'),
            expectedDate: ND.Logic.humanDate(seed.T), expectedPrev: ND.Logic.humanDate(seed.prevSun)}; }""")
        if st is None:
            bad('라이브 통계 탭에 #focus-log 없음')
        else:
            if (st['head'] == '집중 기록' and st['muted'] == '이번 주 · 요일별 집중 시간'
                    and '이번 주 2회 · 50분' in st['sums'][0] and '월~일' in st['sums'][0]
                    and '오늘 2회 · 50분' in st['sums'][1] and '누적 11회 · 265분' in st['sums'][2]):
                ok('라이브 「집중 기록」 요약: 이번 주 2회·50분(월~일) · 오늘 2회·50분 · 누적 11회·265분')
            else:
                bad('라이브 요약 이상: %s' % st['sums'])
            tc = [c for c in st['cols'] if 'is-today' in c['cls']]
            ec = [c for c in st['cols'] if 'is-today' not in c['cls']]
            if (len(st['cols']) == 7 and st['labels'] == '월,화,수,목,금,토,일'
                    and len(tc) == 1 and tc[0]['min'] == '50분' and tc[0]['h'] == '100%'
                    and all('is-empty' in c['cls'] and c['min'] == '–' for c in ec)):
                ok('라이브 이번 주 요일별 막대 7칸(월~일) · 오늘 50분·100% 강조 · 빈 6칸 –')
            else:
                bad('라이브 막대 이상: %s' % [(c['day'], c['min'], c['cls']) for c in st['cols']])
            if ('끝까지 마친 집중만 기록해요' in st['note'] and '휴식·초기화는 세지 않아요' in st['note']
                    and st['note'].find('이번 주 최고') >= 0 and '이번 주 요일별 집중 시간' in st['aria']):
                ok('라이브 안내 문구·막대 aria-label(%s)' % st['aria'])
            else:
                bad('라이브 안내/aria 이상: %s / %s' % (st['note'], st['aria']))
            it = st['items']
            if (st['recentHead'] == '최근 기록 최근 10개' and len(it) == 10
                    and it[0]['task'] == '할 일 없이 집중' and it[0]['free'] and it[0]['min'] == '25분'
                    and st['expectedDate'] in it[0]['date'] and it[0]['date'].startswith('오늘')
                    and it[1]['task'] == '보고서 초안 쓰기' and it[1]['min'] == '25분'
                    and it[2]['task'] == '책상 정리하기' and it[2]['min'] == '15분' and st['expectedPrev'] in it[2]['date']):
                ok('라이브 최근 기록 10개: 최신순 · 할 일 없이 집중 / 보고서 초안 쓰기 / 책상 정리하기 · 날짜·분 표시')
            else:
                bad('라이브 최근 기록 이상: %s / %s' % (st['recentHead'], it[:3]))
        page.evaluate("() => { const s = document.querySelector('#focus-log'); const r = s.getBoundingClientRect(); window.scrollBy(0, r.top - 92); }")
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1170-live-stats.png'))
        page.evaluate("() => window.scrollTo(0, 0)")
        page.wait_for_timeout(150)

        # 3) 집중 시트 오늘 합계 (대표 스크린샷 sheet)
        page.click('.nav-item[data-tab="home"]')
        page.wait_for_timeout(320)
        page.click('#focus-link')
        page.wait_for_timeout(420)
        sheet = page.evaluate("""() => { const m = document.querySelector('#modal-root .focus');
          const e = document.querySelector('.focus__today');
          return {modal: !!m, today: e ? e.innerText.replace(/\\s+/g, ' ').trim() : null,
            label: e ? e.querySelector('.focus__today-label').textContent : '',
            value: e ? e.querySelector('.focus__today-value').textContent : '',
            title: document.querySelector('#modal-title').textContent,
            presets: document.querySelectorAll('[data-act="focus-preset"]').length}; }""")
        if sheet['modal'] and sheet['title'] == '오늘의 집중' and sheet['today'] == '오늘 기록 2회 · 50분' and sheet['presets'] == 3:
            ok('라이브 집중 시트: 「오늘 기록 2회 · 50분」 한 줄 · 프리셋 3종')
        else:
            bad('라이브 집중 시트 이상: %s' % sheet)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1170-live-sheet.png'))

        # 4) 라이브 타이머 25분 완료 → 기록 3건째 · 토스트 · 오늘 3회 75분
        before = page.evaluate("() => { const s = ND.App.getState(); return {xp: s.progress.xp, pt: s.progress.points, n: s.focusLog.length, tId: window.__seed.tId}; }")
        page.select_option('#focus-task', value=before['tId'])
        page.wait_for_timeout(220)
        page.click('#focus-toggle')
        page.wait_for_timeout(450)
        page.evaluate("() => ND.App.focus.setRemaining(1)")
        page.wait_for_timeout(1750)
        done = page.evaluate("""() => { const s = ND.App.getState(); const T = ND.Logic.todayKey();
          const e = document.querySelector('.focus__today');
          const saved = JSON.parse(localStorage.getItem(ND.APP.storageKey) || '{}');
          return {n: s.focusLog.length, last: s.focusLog[s.focusLog.length - 1],
            xp: s.progress.xp, pt: s.progress.points, rec: s.ledger['focus:' + T] || null,
            savedN: (saved.focusLog || []).length,
            toasts: Array.from(document.querySelectorAll('.toast__text')).map(x => x.textContent),
            sheet: e ? e.innerText.replace(/\\s+/g, ' ').trim() : null, T: T}; }""")
        lg = done['last']
        if (done['n'] == 12 and lg['kind'] == 'focus' and lg['minutes'] == 25 and lg['date'] == done['T']
                and lg['taskId'] == before['tId'] and lg['taskTitle'] == '보고서 초안 쓰기' and re.match(r'^fl_', lg['id'])
                and done['savedN'] == 12):
            ok('라이브 25분 집중 완료 → focusLog 12건째(시드 11 + 새 기록) {fl_·오늘·보고서 초안 쓰기·25분·focus} · localStorage 12건')
        else:
            bad('라이브 완료 기록 이상: %s' % done)
        joined = ' | '.join(done['toasts'])
        if ('첫 집중 완료' in joined and '집중 25분을 기록했어요 · 오늘 3회' in joined) and done['xp'] == before['xp'] + 5 and done['pt'] == before['pt'] and done['rec'] and done['rec']['xp'] == 5:
            ok('라이브 완료 토스트 「첫 집중 완료! +5 XP · 집중 25분을 기록했어요 · 오늘 3회」 · 첫 집중 보너스 +5 XP 한 번(기록 추가 보상 0)')
        else:
            bad('라이브 완료 토스트/보상 이상: %s / xp %s→%s' % (done['toasts'], before['xp'], done['xp']))
        if done['sheet'] == '오늘 기록 3회 · 75분':
            ok('라이브 완료 뒤 시트 「오늘 기록 3회 · 75분」')
        else:
            bad('라이브 완료 뒤 시트 이상: %s' % done['sheet'])
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(300)
        home2 = page.evaluate("() => { const t = document.querySelector('.focus-link__today'); return t ? t.textContent : null; }")
        if home2 == '오늘 3회 · 75분':
            ok('라이브 완료 뒤 홈 카드 「오늘 3회 · 75분」')
        else:
            bad('라이브 완료 뒤 홈 카드 이상: %s' % home2)
        page.click('.nav-item[data-tab="stats"]')
        page.wait_for_timeout(480)
        st2 = page.evaluate("""() => { const sec = document.querySelector('#focus-log');
          return {sums: Array.from(sec.querySelectorAll('.fl-sum__value')).map(x => x.textContent),
            items: Array.from(sec.querySelectorAll('.fl-item')).map(x => x.querySelector('.fl-item__task').textContent + '=' + x.querySelector('.fl-item__min').innerText.replace(/\\s+/g, '')),
            today: sec.querySelector('.fl-col.is-today .fl-col__min').textContent,
            recentHead: sec.querySelector('.fl-recent__head').innerText.replace(/\\s+/g, ' ').trim()}; }""")
        if (st2['sums'] == ['3회 · 75분', '3회 · 75분', '12회 · 290분'] and st2['recentHead'] == '최근 기록 최근 10개'
                and len(st2['items']) == 10 and st2['items'][0] == '보고서 초안 쓰기=25분' and st2['items'][1] == '할 일 없이 집중=25분'
                and st2['today'] == '75분'):
            ok('라이브 완료 뒤 통계 「집중 기록」: 이번 주·오늘 3회·75분 · 누적 12회·290분 · 최근 맨 앞 새 기록(보고서 초안 쓰기) · 오늘 막대 75분')
        else:
            bad('라이브 완료 뒤 통계 이상: %s' % st2)

        # 5) 390 · 320 넘침 · 줄바꿈
        page.click('.nav-item[data-tab="home"]')
        page.wait_for_timeout(280)
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.wait_for_timeout(360)
            c1 = page.evaluate(CLIP_CHECK)
            la1 = page.evaluate(LINE_ANALYZE, '.focus-link')
            page.click('.nav-item[data-tab="stats"]')
            page.wait_for_timeout(420)
            c2 = page.evaluate(CLIP_CHECK)
            la2 = page.evaluate(LINE_ANALYZE, '#focus-log')
            page.evaluate("() => ND.App.focus.open()")
            page.wait_for_timeout(380)
            c3 = page.evaluate(CLIP_CHECK)
            la3 = page.evaluate(LINE_ANALYZE, '.focus__today')
            la3b = page.evaluate(LINE_ANALYZE, '#modal-root')
            page.click('#modal-root [data-act="modal-close"]')
            page.wait_for_timeout(260)
            page.click('.nav-item[data-tab="home"]')
            page.wait_for_timeout(240)
            if all(c['sw'] <= c['cw'] + 1 and not c['over'] for c in (c1, c2, c3)):
                ok('%d×%d 넘침 0 (홈 오늘 줄 · 통계 집중 기록 · 집중 시트)' % (w, h))
            else:
                bad('%d×%d 넘침: %s' % (w, h, [c['over'][:2] or c['sw'] for c in (c1, c2, c3)]))
            mids = la1['mids'] + la2['mids'] + la3['mids'] + la3b['mids']
            orph = la1['orphans'] + la2['orphans'] + la3['orphans']
            if not orph and not mids:
                ok('%d×%d 홈·통계 집중 기록·시트 오늘 합계 고아 줄 0 · 단어 중간 줄바꿈 0' % (w, h))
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
    print('스크린샷: %s/noah-daily-v1170-live-*.png' % OUT)
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗ ' + i)
        sys.exit(1)
    print('1.17.0 라이브 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
