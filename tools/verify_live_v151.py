#!/usr/bin/env python3
"""NOAH Daily 1.5.1 라이브(GitHub Pages) 검증: 버전·에셋 HTTP·파스텔 방 렌더·테마 전환·가구 터치·상점 미리보기·콘솔 오류."""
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
          'dist/noah-daily.html', 'docs/v1.5.1.md', 'docs/v1.5.0.md', 'docs/v1.4.1.md'] + \
         ['assets/characters/%s.webp' % cid for cid in IDS]

SEED = """([cid, room, freshPat]) => {
  const L = ND.Logic; const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname:'기헌', characterId: cid, characterName:'몽글'};
  const t = L.todayKey();
  function task(id, cat, done, title) {
    st.tasks.push({id:id, title:title || ('일 '+id), date:t, time:null, priority:'normal', category:cat,
      memo:'', done:!!done, doneAt: done?t+'T09:00:00.000Z':null, notify:false,
      createdAt:t+'T08:00:00.000Z', updatedAt:t+'T09:00:00.000Z', repeat:null, seriesId:null, isSeries:false});
  }
  task('l1', 'work', false, '라이브 점검용 할 일');
  task('l2', 'health', true);
  L.setMood(st, t, 5);
  st.progress.xp = 300; st.progress.points = 200; st.progress.lifetimePoints = 400;
  if (freshPat && st.ledger['pat:' + t]) delete st.ledger['pat:' + t];
  ND.SHOP.filter(it => ['furniture','wallpaper','floor','background'].indexOf(it.cat) >= 0)
    .forEach(it => { if (st.inventory.owned.indexOf(it.id) < 0) st.inventory.owned.push(it.id); });
  if (room) Object.keys(room).forEach(k => { st.inventory.room[k] = room[k]; });
  ND.Storage.save(st); ND.App.setState(st); window.__st = st;
}"""

DEFAULT_ROOM = {'background': 'bg_room', 'wallpaper': 'wp_cream', 'floor': 'fl_wood',
                'light': 'fd_light_basic', 'decorA': 'fd_decor_plant', 'bed': 'fd_bed_basic',
                'desk': 'fd_desk_basic', 'chair': 'fd_chair_basic', 'decorB': 'fd_decor_bear'}
BLOSSOM_ROOM = {'background': 'bg_blossom', 'wallpaper': 'wp_petal', 'floor': 'fl_grass',
                'light': 'fd_light_basic', 'decorA': 'fd_decor_petal', 'bed': 'fd_bed_basic',
                'desk': 'fd_desk_blossom', 'chair': 'fd_chair_ribbon', 'decorB': 'fd_decor_cherry'}

ROOM_STATE = """() => {
  const svg = document.querySelector('.room-stage svg.room-svg');
  if (!svg) return {ok:false};
  const str = svg.outerHTML;
  const ids = new Set(Array.from(svg.querySelectorAll('[id]')).map(e => e.id));
  const refs = new Set();
  str.replace(/url\\(#([^)]+)\\)/g, (m, id) => { refs.add(id); return m; });
  const wall = svg.querySelector('linearGradient[id$="_wall"] stop');
  const furn = Array.from(svg.querySelectorAll('.furn'));
  return {
    ok: true, missing: Array.from(refs).filter(id => !ids.has(id)),
    furn: furn.length, allInk: furn.length > 0 && furn.every(g => g.getAttribute('stroke') === '#8E6A54'),
    paper: /_paper\\)/.test(str), fshadow: (str.match(/fill="url\\(#[^)]*fshadow\\)"/g) || []).length,
    wallTop: wall ? wall.getAttribute('stop-color') : '',
    charArt: !!svg.querySelector('.char-art'), furniHit: svg.querySelectorAll('.furni-hit').length
  };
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
            req = urllib.request.Request(url, headers={'User-Agent': 'noah-live-verify', 'Cache-Control': 'no-cache'})
            with urllib.request.urlopen(req, timeout=30) as r:
                code = r.status
                size = len(r.read())
                body = None
        except Exception as e:
            code = getattr(e, 'code', 'ERR:%s' % e)
            size = 0
        if code == 200:
            ok('%s 200 (%.0fKB)' % (a or '(root)', size / 1024) if size else '%s 200' % (a or '(root)'))
        else:
            bad('%s → %s' % (a or '(root)', code))

    # sw.js 캐시 버전
    try:
        sw_txt = urllib.request.urlopen(urllib.request.Request(BASE + 'sw.js', headers={'Cache-Control': 'no-cache'}), timeout=30).read().decode('utf-8')
        if "noah-daily-v1.5.1-1" in sw_txt:
            ok('라이브 sw.js 캐시 noah-daily-v1.5.1-1')
        else:
            bad('라이브 sw.js 캐시 버전이 1.5.1이 아닙니다')
    except Exception as e:
        bad('sw.js 확인 실패: %s' % e)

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
        if ver == '1.5.1':
            ok('라이브 버전 1.5.1')
        else:
            bad('라이브 버전 이상: %s' % ver)

        # 기본 방: 파스텔 톤 + 캐릭터
        page.evaluate(SEED, ['cat', DEFAULT_ROOM, True])
        page.wait_for_timeout(420)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(560)
        st = page.evaluate(ROOM_STATE)
        if st.get('ok') and not st['missing']:
            ok('라이브 기본 방 렌더 · url 참조 누락 0')
        else:
            bad('라이브 기본 방 렌더 이상: %s' % st)
        if st.get('ok') and st['furn'] == 6 and st['allInk']:
            ok('라이브 배치 가구 6개 따뜻한 갈색 외곽선 #8E6A54')
        else:
            bad('라이브 가구 외곽선 이상: %s' % st)
        if st.get('ok') and st['paper'] and st['fshadow'] >= 4 and st['charArt']:
            ok('라이브 종이 질감 패턴 · 접촉 그림자 %d곳 · 캐릭터 일러스트' % st['fshadow'])
        else:
            bad('라이브 파스텔 레이어 이상: %s' % st)
        if st.get('ok') and st['wallTop'] == '#FBEDE2' and st['furniHit'] == 6:
            ok('라이브 기본 방 벽 색 · 가구 터치 영역 6개')
        else:
            bad('라이브 기본 방 상태 이상: %s' % st)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v151-live-room-default.png'))

        # 다른 테마 방 (봄 벚꽃)
        page.evaluate(SEED, ['cat', BLOSSOM_ROOM, True])
        page.wait_for_timeout(420)
        page.click('.nav-item[data-tab="home"]')
        page.wait_for_timeout(180)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(560)
        s2 = page.evaluate(ROOM_STATE)
        if s2.get('ok') and s2['wallTop'] == '#FDEDF1' and not s2['missing'] and s2['allInk']:
            ok('라이브 봄 벚꽃 방 렌더 (벽 #FDEDF1 · url 누락 0 · 외곽선 통일)')
        else:
            bad('라이브 벚꽃 방 이상: %s' % s2)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v151-live-room-blossom.png'))

        # 가구 터치 + 말풍선
        bbox = page.locator('.furni-hit[data-slot="bed"] .furni-hit__area').bounding_box()
        if bbox:
            page.mouse.click(bbox['x'] + bbox['width'] * 0.25, bbox['y'] + bbox['height'] * 0.2)
            page.wait_for_timeout(420)
            pat = page.evaluate("""() => {
              const b = document.querySelector('.room-bubble');
              return {inPool: ND.PAT_LINES.bed.indexOf(b.textContent) >= 0, cheer: b.classList.contains('is-cheer'),
                      hearts: document.querySelectorAll('.pat-heart').length};
            }""")
            if pat['inPool'] and pat['cheer'] and pat['hearts'] >= 4:
                ok('라이브 가구 터치 반응 (침대 대사 · 말풍선 · 하트 %d)' % pat['hearts'])
            else:
                bad('라이브 가구 터치 이상: %s' % pat)
        else:
            bad('라이브 침대 터치 영역을 찾지 못했습니다')

        # 상점 가구 미리보기 카드
        page.click('[data-act="shop-open"]')
        page.wait_for_timeout(520)
        page.evaluate("""() => { ND.App.ui.shopGroup='room'; ND.App.ui.shopCat='furniture'; ND.App.ui.shopOwn='all'; ND.App.ui.shopNewOnly=false; ND.App.actions['shop-cat']({getAttribute:()=> 'furniture'}); }""")
        page.wait_for_timeout(480)
        shop = page.evaluate("""() => {
          const items = Array.from(document.querySelectorAll('.shop-item'));
          const arts = items.map(it => it.querySelector('.shop-item__art svg')).filter(Boolean);
          const bg = items.length ? getComputedStyle(items[0].querySelector('.shop-item__art')).backgroundImage : '';
          return {items: items.length, pastel: arts.filter(s => /_pvbg\\)/.test(s.outerHTML)).length,
                  ink: arts.filter(s => s.outerHTML.indexOf('stroke="#8E6A54"') >= 0).length,
                  bg: bg};
        }""")
        if shop['items'] >= 10 and shop['pastel'] == shop['items'] and shop['ink'] == shop['items'] and 'linear-gradient' in shop['bg']:
            ok('라이브 상점 가구 카드 %d개 파스텔 미리보기 + 카드 배경 그라데이션' % shop['items'])
        else:
            bad('라이브 상점 미리보기 이상: %s' % shop)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v151-live-shop.png'))
        page.click('.modal [data-act="modal-close"]')
        page.wait_for_timeout(250)

        # 홈 쓰다듬기 반응 유지
        page.click('.nav-item[data-tab="home"]')
        page.wait_for_timeout(300)
        page.click('.hero__stage')
        page.wait_for_timeout(420)
        pat2 = page.evaluate("""() => { const g = document.querySelector('.hero__stage .nd-char');
          return {pose: g ? g.getAttribute('class') : '', hearts: document.querySelectorAll('.pat-heart').length}; }""")
        if 'pose-greet' in pat2['pose'] and pat2['hearts'] > 0:
            ok('라이브 홈 쓰다듬기 반응 (인사 포즈 · 하트 %d)' % pat2['hearts'])
        else:
            bad('라이브 쓰다듬기 반응 이상: %s' % pat2)

        # 서비스워커 캐시에 캐릭터 포함
        swcache = page.evaluate("""async () => {
          if (!('caches' in window)) return null;
          await new Promise(r => setTimeout(r, 800));
          const keys = await caches.keys();
          let hit = 0, v151 = false;
          for (const k of keys) {
            if (k.indexOf('v1.5.1') >= 0) v151 = true;
            const c = await caches.open(k);
            const ks = await c.keys();
            hit += ks.filter(r => r.url.indexOf('/assets/characters/') >= 0).length;
          }
          return {keys: keys, chars: hit, v151: v151};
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
