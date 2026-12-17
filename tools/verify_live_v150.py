#!/usr/bin/env python3
"""NOAH Daily 1.5.0 라이브(GitHub Pages) 검증: 버전·캐릭터 에셋 HTTP·5종 렌더·공유 카드·콘솔 오류."""
import os
import sys
import urllib.request

from playwright.sync_api import sync_playwright

BASE = 'https://dth99280-kgh.github.io/noah-daily/'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'downloads', 'art')
os.makedirs(OUT, exist_ok=True)

IDS = ['rabbit', 'cat', 'dog', 'bear', 'fox']
ASSETS = ['', 'index.html', 'manifest.json', 'sw.js', 'css/style.css', 'js/data.js', 'js/storage.js',
          'js/logic.js', 'js/characters.js', 'js/sharecard.js', 'js/sound.js', 'js/app.js',
          'icons/icon-192.png', 'icons/icon-512.png', 'icons/icon-180.png',
          'dist/noah-daily.html', 'docs/v1.5.0.md', 'docs/v1.4.1.md'] + \
         ['assets/characters/%s.webp' % cid for cid in IDS]

SEED = """([cid, eq]) => {
  const L = ND.Logic; const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname:'기헌', characterId: cid, characterName:'몽글'};
  const t = L.todayKey();
  function task(id, dateKey, cat, done, title) {
    st.tasks.push({id:id, title:title || ('일 '+id), date:dateKey, time:null, priority:'normal', category:cat,
      memo:'', done:!!done, doneAt: done?dateKey+'T09:00:00.000Z':null, notify:false,
      createdAt:dateKey+'T08:00:00.000Z', updatedAt:dateKey+'T09:00:00.000Z', repeat:null, seriesId:null, isSeries:false});
  }
  task('l1', t, 'work', false, '라이브 점검용 할 일');
  task('l2', t, 'health', true);
  L.setMood(st, t, 5);
  st.progress.xp = 300; st.progress.points = 200; st.progress.lifetimePoints = 400;
  ['ht_beanie','gl_round','tp_knit','ac_scarf','ac_halo'].forEach(id => { if (st.inventory.owned.indexOf(id) < 0) st.inventory.owned.push(id); });
  st.inventory.equipped = eq || {};
  ND.Storage.save(st); ND.App.setState(st); window.__st = st;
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
            with urllib.request.urlopen(req, timeout=30) as r:
                code = r.status
                size = len(r.read())
        except Exception as e:
            code = getattr(e, 'code', 'ERR:%s' % e)
            size = 0
        if code == 200:
            ok('%s 200 (%.0fKB)' % (a or '(root)', size / 1024) if size else '%s 200' % (a or '(root)'))
        else:
            bad('%s → %s' % (a or '(root)', code))

    with sync_playwright() as p:
        b = p.chromium.launch(args=['--single-process', '--no-zygote'])
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        errs = []
        page.on('pageerror', lambda e: errs.append('pageerror: %s' % e))
        page.on('console', lambda m: errs.append('console: %s' % m.text) if m.type == 'error' else None)
        page.goto(BASE, wait_until='networkidle')
        page.wait_for_timeout(900)

        ver = page.evaluate("() => ND.APP.version")
        if ver == '1.5.0':
            ok('라이브 버전 1.5.0')
        else:
            bad('라이브 버전 이상: %s' % ver)

        loaded = page.evaluate("""async (ids) => {
          const out = {};
          for (const id of ids) {
            out[id] = await new Promise(res => {
              const im = new Image();
              im.onload = () => res(im.naturalWidth);
              im.onerror = () => res(0);
              im.src = 'assets/characters/' + id + '.webp';
            });
          }
          return out;
        }""", IDS)
        for cid in IDS:
            if loaded.get(cid, 0) > 0:
                ok('라이브 %s 일러스트 로드 (%dpx)' % (cid, loaded[cid]))
            else:
                bad('라이브 %s 일러스트 로드 실패' % cid)

        # 5종 홈·방 렌더
        for cid in IDS:
            page.evaluate(SEED, [cid, {}])
            page.wait_for_timeout(420)
            home = page.evaluate("""() => { const i = document.querySelector('.hero__stage .char-art');
              return i ? i.getAttribute('href') : ''; }""")
            if ('assets/characters/%s.webp' % cid) in (home or ''):
                ok('라이브 홈 %s 일러스트' % cid)
            else:
                bad('라이브 홈 %s 이미지 없음: %s' % (cid, home))
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(480)
            room = page.evaluate("""() => { const i = document.querySelector('.room-stage .char-art');
              return i ? i.getAttribute('href') : ''; }""")
            if ('assets/characters/%s.webp' % cid) in (room or ''):
                ok('라이브 방 %s 일러스트' % cid)
            else:
                bad('라이브 방 %s 이미지 없음: %s' % (cid, room))
            if cid == 'cat':
                page.screenshot(path=os.path.join(OUT, 'noah-daily-v150-live-cat.png'))
            page.click('.nav-item[data-tab="home"]')
            page.wait_for_timeout(240)

        # 쓰다듬기 반응
        page.evaluate(SEED, ['rabbit', {}])
        page.wait_for_timeout(380)
        page.click('.hero__stage')
        page.wait_for_timeout(420)
        pat = page.evaluate("""() => { const g = document.querySelector('.hero__stage .nd-char');
          return {pose: g ? g.getAttribute('class') : '', hearts: document.querySelectorAll('.pat-heart').length}; }""")
        if 'pose-greet' in pat['pose'] and pat['hearts'] > 0:
            ok('라이브 쓰다듬기 반응 (인사 포즈 · 하트 %d)' % pat['hearts'])
        else:
            bad('라이브 쓰다듬기 반응 이상: %s' % pat)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v150-live-pat.png'))

        # 캐릭터 변경 5종
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(400)
        page.click('[data-act="char-pick-open"]')
        page.wait_for_timeout(600)
        cards = page.evaluate("""() => Array.from(document.querySelectorAll('.pick-card .char-art')).map(i => i.getAttribute('href'))""")
        if len(cards) == 5 and all(any(cid in (h or '') for h in cards) for cid in IDS):
            ok('라이브 캐릭터 변경 카드 5종')
        else:
            bad('라이브 카드 이상: %s' % cards)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v150-live-pick.png'))
        page.click('.modal [data-act="modal-close"]')
        page.wait_for_timeout(250)

        # 공유 카드 (data URI 내장)
        card = page.evaluate("""async () => {
          const info = await ND.ShareCard.png(window.__st);
          return {bytes: info.bytes || 0};
        }""")
        if card['bytes'] > 200000:
            ok('라이브 공유 카드 PNG (%.0fKB)' % (card['bytes'] / 1024))
        else:
            bad('라이브 공유 카드 이상: %s' % card)

        # 서비스워커 캐시에 캐릭터 포함
        swcache = page.evaluate("""async () => {
          if (!('caches' in window)) return null;
          await new Promise(r => setTimeout(r, 800));
          const keys = await caches.keys();
          let hit = 0;
          for (const k of keys) {
            const c = await caches.open(k);
            const ks = await c.keys();
            hit += ks.filter(r => r.url.indexOf('/assets/characters/') >= 0).length;
          }
          return {keys: keys, chars: hit};
        }""")
        if swcache and swcache['chars'] >= 5:
            ok('라이브 오프라인 캐시에 캐릭터 %d개' % swcache['chars'])
        else:
            bad('라이브 캐시에 캐릭터가 없습니다: %s' % swcache)

        b.close()

    print('=' * 62)
    if errs:
        print('콘솔/페이지 오류 %d건:' % len(errs))
        for e in errs[:10]:
            print('  ', e)
        issues.append('콘솔/페이지 오류 %d건' % len(errs))
    else:
        ok('콘솔·페이지 오류 0')
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗', i)
        sys.exit(1)
    print('라이브 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
