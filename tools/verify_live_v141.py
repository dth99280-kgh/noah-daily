#!/usr/bin/env python3
"""NOAH Daily 1.4.1 라이브(GitHub Pages) 검증: 버전·에셋 HTTP·집중 타이머 완료·통계 카드·콘솔 오류."""
import os
import sys
import urllib.request

from playwright.sync_api import sync_playwright

BASE = 'https://dth99280-kgh.github.io/noah-daily/'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'downloads', 'art')
os.makedirs(OUT, exist_ok=True)

ASSETS = ['', 'index.html', 'manifest.json', 'sw.js', 'css/style.css', 'js/data.js', 'js/storage.js',
          'js/logic.js', 'js/characters.js', 'js/sharecard.js', 'js/sound.js', 'js/app.js',
          'icons/icon-192.png', 'icons/icon-512.png', 'icons/icon-180.png',
          'dist/noah-daily.html', 'docs/v1.4.1.md']

SEED = """() => {
  const L = ND.Logic; const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname:'기헌', characterId:'cat', characterName:'나비'};
  const t = L.todayKey(); const P = L.addDays;
  function task(id, dateKey, cat, done, title) {
    st.tasks.push({id:id, title:title || ('일 '+id), date:dateKey, time:null, priority:'normal', category:cat,
      memo:'', done:!!done, doneAt: done?dateKey+'T09:00:00.000Z':null, notify:false,
      createdAt:dateKey+'T08:00:00.000Z', updatedAt:dateKey+'T09:00:00.000Z', repeat:null, seriesId:null, isSeries:false});
  }
  task('l1', t, 'work', false, '라이브 점검용 할 일');
  task('l2', t, 'health', true);
  task('l3', P(t,-1), 'health', true);
  task('l4', t, 'work', false);
  L.setMood(st, t, 5); L.setMood(st, P(t,-1), 4);
  ND.Storage.save(st); ND.App.setState(st);
  return {today: t};
}"""

checks, issues = [], []


def ok(m):
    checks.append(m)
    print('  ✓', m)


def bad(m):
    issues.append(m)
    print('  ✗', m)


def main():
    print('· 에셋 HTTP 상태')
    for a in ASSETS:
        url = BASE + a
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'noah-live-verify'})
            with urllib.request.urlopen(req, timeout=25) as r:
                code = r.status
        except Exception as e:
            code = getattr(e, 'code', 'ERR:%s' % e)
        if code == 200:
            ok('%s 200' % (a or '(root)'))
        else:
            bad('%s → %s' % (a or '(root)', code))

    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-gpu', '--disable-dev-shm-usage'])
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        errs = []
        page.on('pageerror', lambda e: errs.append('pageerror: %s' % e))
        page.on('console', lambda m: errs.append('console: %s' % m.text) if m.type == 'error' else None)
        page.goto(BASE, wait_until='networkidle')
        page.wait_for_timeout(700)

        ver = page.evaluate("() => ND.APP.version")
        if ver == '1.4.1':
            ok('라이브 버전 1.4.1')
        else:
            bad('라이브 버전 이상: %s' % ver)

        sw = page.evaluate("""() => navigator.serviceWorker.getRegistrations().then(rs => rs.length)""")
        ok('서비스워커 등록 %d개' % sw) if sw else bad('서비스워커 미등록')

        page.evaluate(SEED)
        page.wait_for_timeout(500)
        page.click('.nav-item[data-tab="home"]')
        page.wait_for_timeout(400)
        card = page.evaluate("""() => { const l = document.querySelector('#focus-link');
          return {ok: !!l, time: l ? l.querySelector('#focus-link-time').textContent : '',
                  btns: document.querySelectorAll('.task-focus').length}; }""")
        if card['ok'] and card['time'] == '25:00' and card['btns'] == 2:
            ok('라이브 홈 집중 카드 · 미완료 2건에 ⚡ 버튼')
        else:
            bad('라이브 홈 진입점 이상: %s' % card)

        page.click('.task-row .task-focus')
        page.wait_for_timeout(400)
        sheet = page.evaluate("""() => ({modal: !!document.querySelector('#modal-root .focus'),
          presets: document.querySelectorAll('[data-act="focus-preset"]').length,
          time: document.querySelector('#focus-time').textContent})""")
        if sheet['modal'] and sheet['presets'] == 3 and sheet['time'] == '25:00':
            ok('라이브 집중 시트 열림 · 프리셋 3종')
        else:
            bad('라이브 집중 시트 이상: %s' % sheet)

        page.click('#focus-toggle')
        page.wait_for_timeout(500)
        page.evaluate("() => ND.App.focus.setRemaining(1)")
        page.wait_for_timeout(1900)
        done = page.evaluate("""() => { const s = ND.App.getState(); const t = ND.Logic.todayKey();
          return {snap: ND.App.focus.snapshot(), rec: s.ledger['focus:'+t] || null,
                  toasts: document.querySelector('#toast-root').textContent}; }""")
        if done['snap']['status'] == 'done' and done['rec'] and done['rec']['xp'] == 5 and '첫 집중 완료' in done['toasts']:
            ok('라이브에서 집중 완료 → +5 XP 원장 기록 · 축하 토스트')
        else:
            bad('라이브 완료 처리 이상: %s' % done)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v141-live-focus.png'))
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(300)

        page.click('.nav-item[data-tab="stats"]')
        page.wait_for_timeout(600)
        stats = page.evaluate("""() => {
          const md = document.querySelector('#mood-dist');
          const cr = document.querySelector('#cat-rate');
          const m5 = md ? md.querySelector('[data-mood="5"] .mood-dist__count') : null;
          const health = cr ? cr.querySelector('[data-cat="health"]') : null;
          return {mood: !!md, cat: !!cr, m5: m5 ? m5.textContent : '',
                  healthRate: health ? health.getAttribute('data-rate') : null,
                  rows: cr ? cr.querySelectorAll('.cat-stat').length : 0}; }""")
        if stats['mood'] and stats['cat'] and stats['m5'].startswith('1') and stats['healthRate'] == '100' and stats['rows'] == 2:
            ok('라이브 통계: 기분 분포(😄 1회) · 카테고리 2개(건강 100%)')
        else:
            bad('라이브 통계 이상: %s' % stats)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v141-live-stats.png'))

        b.close()

    if errs:
        print('  콘솔/페이지 오류 %d건' % len(errs))
        for e in errs[:6]:
            print('   ', e)
    ok('콘솔/페이지 오류 0') if not errs else bad('콘솔/페이지 오류 %d건' % len(errs))

    print('=' * 60)
    if issues:
        print('실패 %d건' % len(issues))
        for i in issues:
            print('  ✗', i)
        sys.exit(1)
    print('라이브 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
