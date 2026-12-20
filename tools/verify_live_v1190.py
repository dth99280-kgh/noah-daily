#!/usr/bin/env python3
"""NOAH Daily 1.19.0 라이브(GitHub Pages) 검증:
HTTP 200 (index·sw·js·css·dist·docs 1.19.0/레퍼런스·치비 자산 5+9+40+39) · sw 캐시 noah-daily-v1.19.0-1 · 앱 버전 1.19.0 ·
통계 탭 「이번 주 리포트」 한 줄 총평(🏆 이번 주 평균 달성률 93%!…) · 지난주 비교(📈 달성률 +64%p · 완료 +22개 + 이전 7일 수치) · 진행 중 안내 · 공유 카드 버튼 44px ·
약한 주/빈 주에서 문장이 달라짐(🌿 완료 2개… / 🌱 기록 없음…) · 「이번 주 리포트 공유 카드」 시트(미리보기 1080×1440 · 칩 5개) ·
PNG 저장 다운로드(noah-daily-weekly-YYYYMMDD.png) · 390/320 넘침 0 · 고아 줄·단어 중간 줄바꿈 0 · 콘솔·페이지·요청 오류 0 ·
대표 스크린샷 3장 저장(downloads/art/noah-daily-v1190-live-{weekly,card,sheet}.png)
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
          'docs/v1.19.0.md', 'docs/v1.19.0-references.md'] + \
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


SEED_STRONG = r"""(opts) => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  const L = ND.Logic, T = L.todayKey();
  function add(date, title, cat, done) {
    const t = L.saveTask(st, {title: title, date: date, time: '', priority: 'normal', category: cat, memo: '', steps: []}).task;
    if (done) { t.done = true; t.doneAt = date + 'T10:00:00.000Z'; }
    return t;
  }
  for (let i = 6; i >= 0; i--) {
    const k = L.addDays(T, -i); const full = i >= 1;
    add(k, '물 마시기', 'health', true);
    add(k, '산책하기', 'health', true);
    add(k, '공부하기', 'study', full);
    add(k, '정리하기', 'home', full);
  }
  for (let i = 13; i >= 7; i--) {
    const k = L.addDays(T, -i);
    add(k, '지난주 물 마시기', 'health', i >= 10);
    add(k, '지난주 산책', 'health', false);
  }
  ND.Storage.save(st); ND.App.setState(st);
  const r = L.weekReport(st);
  window.__seed = {T: T, from: r.from, to: r.to, prevFrom: r.prevFrom, prevTo: r.prevTo,
    file: 'noah-daily-weekly-' + T.replace(/-/g, '') + '.png'};
  const nav = document.querySelector('.nav-item[data-tab="stats"]'); if (nav) nav.click();
}"""

SEED_WEAK = r"""(opts) => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  const L = ND.Logic, T = L.todayKey();
  function add(date, title, cat, done) {
    const t = L.saveTask(st, {title: title, date: date, time: '', priority: 'normal', category: cat, memo: '', steps: []}).task;
    if (done) { t.done = true; t.doneAt = date + 'T10:00:00.000Z'; }
    return t;
  }
  add(L.addDays(T, -1), '물 마시기', 'health', true);
  add(L.addDays(T, -1), '정리하기', 'home', false);
  add(L.addDays(T, -3), '공부하기', 'study', true);
  add(L.addDays(T, -3), '정리하기', 'home', false);
  ND.Storage.save(st); ND.App.setState(st);
  const nav = document.querySelector('.nav-item[data-tab="stats"]'); if (nav) nav.click();
}"""

SEED_EMPTY = r"""(opts) => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  ND.Storage.save(st); ND.App.setState(st);
  const nav = document.querySelector('.nav-item[data-tab="stats"]'); if (nav) nav.click();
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
    with urllib.request.urlopen(BASE + 'sw.js?v=1190', timeout=25) as r:
        sw = r.read().decode('utf-8', 'ignore')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.19.0-1' and './js/app.js' in sw and './js/logic.js' in sw and './js/sharecard.js' in sw:
        ok('sw.js 라이브: 캐시 noah-daily-v1.19.0-1 · SHELL(app·logic·sharecard·css) 포함')
    else:
        bad('sw.js 라이브 이상: %s' % (m.group(1) if m else '없음'))
    with urllib.request.urlopen(BASE + 'js/data.js?v=1190', timeout=25) as r:
        dj = r.read().decode('utf-8', 'ignore')
    if "version: '1.19.0'" in dj:
        ok('data.js 라이브 버전 1.19.0')
    else:
        bad('data.js 라이브 버전 이상')
    with urllib.request.urlopen(BASE + 'js/logic.js?v=1190', timeout=25) as r:
        lj = r.read().decode('utf-8', 'ignore')
    if 'weekReportLine: function' in lj and 'weekCompare: function' in lj and 'weekPeriod: function' in lj:
        ok('logic.js 라이브: weekPeriod·weekCompare·weekReportLine 포함')
    else:
        bad('logic.js 라이브 내용 이상')
    with urllib.request.urlopen(BASE + 'docs/v1.19.0.md?v=1190', timeout=25) as r:
        dd = r.read().decode('utf-8', 'ignore')
    if '주간 리포트' in dd and '한 줄 총평' in dd and 'weekReportLine' in dd and '한계' in dd and 'noah-daily-weekly' in dd:
        ok('docs/v1.19.0.md 라이브 반영')
    else:
        bad('docs/v1.19.0.md 라이브 내용 부족')
    with urllib.request.urlopen(BASE + 'docs/v1.19.0-references.md?v=1190', timeout=25) as r:
        dr = r.read().decode('utf-8', 'ignore')
    if '레퍼런스' in dr and 'Streaks' in dr and 'Todoist' in dr and 'Afternoon' in dr and 'Aura' in dr:
        ok('docs/v1.19.0-references.md 라이브 반영 (Streaks·Todoist·Afternoon·Aura 등)')
    else:
        bad('docs/v1.19.0-references.md 라이브 내용 부족')
    with urllib.request.urlopen(BASE + 'dist/noah-daily.html?v=1190', timeout=25) as r:
        dh = r.read().decode('utf-8', 'ignore')
    if "version: '1.19.0'" in dh and 'weekReportLine' in dh and 'buildWeek' in dh and 'wr-line' in dh and 'week-share-open' in dh:
        ok('dist 단일 파일 라이브 1.19.0 · 주간 총평·공유 카드 코드·스타일 포함')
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
        page.goto(BASE + 'index.html?v=1190', wait_until='networkidle')
        page.wait_for_timeout(700)
        ver = page.evaluate('() => ND.APP.version')
        if ver == '1.19.0':
            ok('라이브 실행 버전 1.19.0')
        else:
            bad('라이브 실행 버전 이상: %s' % ver)

        # 1) 강한 주 — 통계 탭 주간 리포트
        page.evaluate(SEED_STRONG, {})
        page.wait_for_timeout(540)
        a = page.evaluate("""() => { const el = document.querySelector('#weekly-report'); const ln = document.querySelector('#weekly-line');
          const cmp = document.querySelector('#weekly-compare'); const prog = document.querySelector('#weekly-progress');
          const btn = document.querySelector('#weekly-share-btn'); const br = btn ? btn.getBoundingClientRect() : null;
          const r = ND.Logic.weekReport(ND.App.getState());
          return {line: ln ? ln.querySelector('.wr-line__text').textContent : null,
            label: ln ? ln.querySelector('.wr-line__label').textContent : null,
            emoji: ln ? ln.querySelector('.wr-line__emoji').textContent : null,
            cmp: cmp ? cmp.querySelector('.wr-cmp__text').textContent : null,
            cmpSub: cmp ? cmp.querySelector('.wr-cmp__sub').textContent : null,
            icon: cmp ? cmp.querySelector('.wr-cmp__icon').textContent : null,
            prog: prog ? prog.textContent : null, btn: btn ? btn.textContent : null, btnH: br ? Math.round(br.height) : 0,
            cols: el ? el.querySelectorAll('.wr-col').length : 0,
            seed: window.__seed, prevLabel: r.compare.prevLabel, prevPct: r.compare.prevAvgPct, prevDone: r.compare.prevDone}; }""")
        if (a['label'] == '이번 주 한 줄 총평' and a['line'] == '이번 주 평균 달성률 93%! 완벽에 가까운 한 주였어요.' and a['emoji'] == '🏆'
                and a['cmp'] == '지난주보다 달성률 +64%p · 완료 +22개' and a['icon'] == '📈'
                and a['prevLabel'] in a['cmpSub'] and ('달성률 %d%%' % a['prevPct']) in a['cmpSub'] and ('완료 %d개' % a['prevDone']) in a['cmpSub']
                and a['prog'] == '⏳ 오늘은 아직 진행 중이에요. 오늘 완료를 더하면 총평이 바뀔 수 있어요.'
                and a['btn'] and '이번 주 리포트 공유 카드' in a['btn'] and a['btnH'] >= 44 and a['cols'] == 7):
            ok('라이브 주간 리포트: 한 줄 총평 「🏆 이번 주 평균 달성률 93%%!…」 · 지난주 비교 「📈 지난주보다 달성률 +64%%p · 완료 +22개」+이전 7일 수치 · 진행 중 안내 · 공유 버튼 %dpx · 7일 막대 7개' % a['btnH'])
        else:
            bad('라이브 주간 리포트 이상: %s' % a)
        page.evaluate("() => document.getElementById('weekly-report').scrollIntoView({block: 'start'})")
        page.wait_for_timeout(260)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1190-live-weekly.png'))

        # 2) 데이터가 다르면 문장이 달라짐 (약한 주 · 빈 주)
        page.evaluate(SEED_WEAK, {})
        page.wait_for_timeout(420)
        wk = page.evaluate("""() => ({line: document.querySelector('#weekly-line .wr-line__text').textContent,
          emoji: document.querySelector('#weekly-line .wr-line__emoji').textContent,
          cmp: document.querySelector('#weekly-compare .wr-cmp__text').textContent,
          none: document.querySelector('#weekly-compare').classList.contains('is-none')})""")
        page.evaluate(SEED_EMPTY, {})
        page.wait_for_timeout(420)
        em = page.evaluate("""() => ({line: document.querySelector('#weekly-line .wr-line__text').textContent,
          emoji: document.querySelector('#weekly-line .wr-line__emoji').textContent,
          prog: !!(document.getElementById('weekly-progress'))})""")
        if (wk['line'] == '완료 2개. 작은 실천이 이번 주를 채웠어요.' and wk['emoji'] == '🌿'
                and wk['cmp'] == '지난주에는 기록이 없어 비교할 수 없어요.' and wk['none']
                and em['line'] == '이번 주는 아직 기록이 없어요. 작은 실천 하나로 시작해 볼까요?' and em['emoji'] == '🌱' and em['prog']):
            ok('라이브 데이터별 문장: 약한 주 「🌿 완료 2개…」·지난주 기록 없음 / 빈 주 「🌱 이번 주는 아직 기록이 없어요…」 (강한 주와 3종 모두 다름)')
        else:
            bad('라이브 문장 변화 이상: %s / %s' % (wk, em))

        # 3) 공유 카드 미리보기 시트 (390) — 대표 스크린샷 sheet·card
        page.evaluate(SEED_STRONG, {})
        page.wait_for_timeout(440)
        page.evaluate("() => document.getElementById('weekly-report').scrollIntoView({block: 'start'})")
        page.wait_for_timeout(200)
        page.click('#weekly-share-btn')
        page.wait_for_timeout(1500)
        sh = page.evaluate("""() => { const img = document.querySelector('.modal .share-preview img');
          return {title: (document.querySelector('#modal-title') || {}).textContent,
            sub: (document.querySelector('.modal__sub') || {}).textContent,
            img: !!img, w: img ? img.naturalWidth : 0, h: img ? img.naturalHeight : 0,
            src: img ? img.src.slice(0, 22) : '',
            chips: Array.from(document.querySelectorAll('.modal .share-chip')).map(x => x.textContent.trim()),
            foot: Array.from(document.querySelectorAll('.modal__foot .btn')).map(x => x.textContent.trim()),
            hint: Array.from(document.querySelectorAll('.modal .field__hint')).map(x => x.textContent).join(' | '),
            file: ND.ShareCard.weekFileName(ND.App.getState()), seedFile: window.__seed.file,
            dataUrl: img ? img.src : ''}; }""")
        if (sh['title'] == '이번 주 리포트 공유 카드' and '기록을 한 장으로 모았어요' in sh['sub']
                and sh['img'] and sh['w'] == 1080 and sh['h'] == 1440 and sh['src'] == 'data:image/png;base64,'
                and len(sh['chips']) == 5 and sh['chips'][0] == '📊 평균 달성률 93%' and sh['chips'][1] == '완료 26개'
                and sh['chips'][2] == '🔥 최고 연속 7일' and '달성률 +64%p · 완료 +22개' in sh['chips'][3] and '나비 Lv.7' in sh['chips'][4]
                and sh['foot'] == ['닫기', 'PNG 저장'] and sh['file'] == sh['seedFile']
                and re.match(r'^noah-daily-weekly-\d{8}\.png$', sh['file'])
                and '1080×1440 PNG' in sh['hint'] and 'KB' in sh['hint']):
            ok('라이브 공유 카드 시트: 「이번 주 리포트 공유 카드」 · 1080×1440 PNG · 칩 5개(평균 93%%·완료 26개·최고 연속 7일·달성률 +64%%p·나비 Lv.7) · 파일 %s' % sh['file'])
        else:
            bad('라이브 공유 카드 시트 이상: %s' % {k: v for k, v in sh.items() if k != 'dataUrl'})
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1190-live-sheet.png'))
        if sh['dataUrl'].startswith('data:image/png;base64,'):
            open(os.path.join(OUT, 'noah-daily-v1190-live-card.png'), 'wb').write(base64.b64decode(sh['dataUrl'].split(',', 1)[1]))
            ok('대표 스크린샷 저장: noah-daily-v1190-live-weekly.png · noah-daily-v1190-live-sheet.png · noah-daily-v1190-live-card.png')
        else:
            bad('카드 PNG 데이터 없음')

        # 4) PNG 저장 다운로드
        with page.expect_download(timeout=8000) as dl_info:
            page.click('.modal__foot [data-act="week-share-save"]')
        dl = dl_info.value
        page.wait_for_timeout(260)
        dlname = dl.suggested_filename
        toast = page.evaluate("() => Array.from(document.querySelectorAll('.toast')).map(x => x.textContent).join(' | ')")
        if dlname == sh['seedFile'] and 'PNG 카드를 저장했어요' in toast and dlname in toast:
            ok('라이브 PNG 저장: 다운로드 %s · 토스트 「PNG 카드를 저장했어요 · %s」' % (dlname, dlname))
        else:
            bad('라이브 PNG 저장 이상: %s / %s' % (dlname, toast))
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(260)
        closed = page.evaluate("() => ND.App.ui.modal === null")
        if closed:
            ok('라이브 공유 시트 닫기 → 모달 닫힘')
        else:
            bad('라이브 모달 닫힘 이상')

        # 5) 390 · 320 넘침 · 줄바꿈
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.wait_for_timeout(300)
            page.evaluate(SEED_STRONG, {})
            page.wait_for_timeout(420)
            page.evaluate("() => document.getElementById('weekly-report').scrollIntoView({block: 'start'})")
            page.wait_for_timeout(220)
            c1 = page.evaluate(CLIP_CHECK)
            l1 = page.evaluate(LINE_ANALYZE, '#weekly-report')
            page.evaluate(SEED_EMPTY, {})
            page.wait_for_timeout(400)
            page.evaluate("() => document.getElementById('weekly-report').scrollIntoView({block: 'start'})")
            page.wait_for_timeout(180)
            c2 = page.evaluate(CLIP_CHECK)
            l2 = page.evaluate(LINE_ANALYZE, '#weekly-report')
            page.evaluate(SEED_STRONG, {})
            page.wait_for_timeout(420)
            page.evaluate("() => document.getElementById('weekly-report').scrollIntoView({block: 'start'})")
            page.wait_for_timeout(160)
            page.click('#weekly-share-btn')
            page.wait_for_timeout(1500)
            c3 = page.evaluate(CLIP_CHECK)
            l3 = page.evaluate(LINE_ANALYZE, '#modal-root')
            if w == 320:
                page.screenshot(path=os.path.join(OUT, 'noah-daily-v1190-live-weekly-320.png'))
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(240)
            if all(c['sw'] <= c['cw'] + 1 and not c['over'] for c in (c1, c2, c3)):
                ok('%d×%d 넘침 0 (강한 주 주간 리포트 · 빈 주 · 공유 카드 시트)' % (w, h))
            else:
                bad('%d×%d 넘침: %s' % (w, h, [c['over'][:2] or c['sw'] for c in (c1, c2, c3)]))
            mids = l1['mids'] + l2['mids']
            orph = l1['orphans'] + l2['orphans']
            if not orph and not mids and not l3['mids']:
                ok('%d×%d 고아 줄 0 · 단어 중간 줄바꿈 0 (주간 리포트 강한 주·빈 주 · 시트 중간 줄바꿈 0)' % (w, h))
            else:
                bad('%d×%d 줄바꿈 이상: %s %s %s' % (w, h, orph[:3], mids[:3], l3['mids'][:2]))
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
    print('스크린샷: %s/noah-daily-v1190-live-*.png' % OUT)
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗ ' + i)
        sys.exit(1)
    print('1.19.0 라이브 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
