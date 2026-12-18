#!/usr/bin/env python3
"""NOAH Daily 1.6.0 라이브(GitHub Pages) 검증: 버전·픽셀 에셋 HTTP·5종 렌더·픽셀 렌더링·
선택 카드·상점 미리보기·방 쓰다듬기·넘침·콘솔 오류."""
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
          'dist/noah-daily.html', 'docs/v1.6.0.md', 'docs/v1.5.1.md'] + \
         ['assets/characters/%s.webp' % cid for cid in IDS]

SEED = """([cid, room, freshPat]) => {
  const L = ND.Logic; const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname:'기헌', characterId: cid, characterName:'나비'};
  const t = L.todayKey();
  st.tasks.push({id:'l1', title:'라이브 점검용 할 일', date:t, time:null, priority:'normal', category:'work',
    memo:'', done:true, doneAt:t+'T09:00:00.000Z', notify:false, createdAt:t+'T08:00:00.000Z',
    updatedAt:t+'T09:00:00.000Z', repeat:null, seriesId:null, isSeries:false});
  st.progress.xp = 300; st.progress.points = 200; st.progress.lifetimePoints = 400;
  if (freshPat && st.ledger['pat:' + t]) delete st.ledger['pat:' + t];
  ND.SHOP.filter(it => ['hat','top','glasses','accessory','furniture','wallpaper','floor','background'].indexOf(it.cat) >= 0)
    .forEach(it => { if (st.inventory.owned.indexOf(it.id) < 0) st.inventory.owned.push(it.id); });
  if (room) Object.keys(room).forEach(k => { st.inventory.room[k] = room[k]; });
  ND.Storage.save(st); ND.App.setState(st); window.__st = st;
}"""

DEFAULT_ROOM = {'background': 'bg_room', 'wallpaper': 'wp_cream', 'floor': 'fl_wood',
                'light': 'fd_light_basic', 'decorA': 'fd_decor_plant', 'bed': 'fd_bed_basic',
                'desk': 'fd_desk_basic', 'chair': 'fd_chair_basic', 'decorB': 'fd_decor_bear'}

ROOM_STATE = """() => {
  const svg = document.querySelector('.room-stage svg.room-svg') || document.querySelector('svg.room-svg');
  if (!svg) return {ok:false};
  const str = svg.outerHTML;
  const ids = new Set(Array.from(svg.querySelectorAll('[id]')).map(e => e.id));
  const refs = new Set();
  str.replace(/url\\(#([^)]+)\\)/g, (m, id) => { refs.add(id); return m; });
  const furn = Array.from(svg.querySelectorAll('.furn'));
  const img = svg.querySelector('image.char-art');
  return {
    ok: true, missing: Array.from(refs).filter(id => !ids.has(id)),
    furn: furn.length, allInk: furn.length > 0 && furn.every(g => g.getAttribute('stroke') === '#7A5540'),
    paper: /_paper\\)/.test(str),
    charArt: !!img, charHref: img ? (img.getAttribute('href') || '') : '',
    rendering: img ? getComputedStyle(img).imageRendering : '',
    hitArea: svg.querySelectorAll('.char-hit__area').length,
    furniHit: svg.querySelectorAll('.furni-hit').length
  };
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
      el.getAttribute('role') === 'button';
    if (r.right > vw + 1 && interactive && !scrollableAncestor(el)) {
      res.over.push(el.tagName + '.' + String(el.className).slice(0, 24));
    }
  });
  return res;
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
    for path in ASSETS:
        url = BASE + path
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'noah-live-check'})
            with urllib.request.urlopen(req, timeout=25) as r:
                body = r.read()
                status, ctype = r.status, r.headers.get('content-type', '')
            if status == 200 and body:
                if path.endswith('.webp'):
                    ok('%s 200 (%s, %0.1fKB)' % (path, ctype.split(';')[0], len(body) / 1024))
                else:
                    ok('%s 200' % (path or '/'))
            else:
                bad('%s 상태 %s' % (path, status))
        except Exception as e:
            bad('%s 요청 실패: %s' % (path, e))

    with urllib.request.urlopen(BASE + 'sw.js', timeout=25) as r:
        sw_txt = r.read().decode('utf-8', 'replace')
    if 'noah-daily-v1.6.0-1' in sw_txt:
        ok('라이브 sw.js 캐시 noah-daily-v1.6.0-1')
    else:
        bad('라이브 sw.js 캐시가 1.6.0이 아닙니다')

    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        errs, page_errs = [], []
        page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: page_errs.append(str(e)))
        page.goto(BASE, wait_until='networkidle')
        page.wait_for_timeout(900)

        ver = page.evaluate('() => ND.APP.version')
        if ver == '1.6.0':
            ok('라이브 버전 1.6.0')
        else:
            bad('라이브 버전 이상: %s' % ver)

        # 5종 방 렌더
        for cid in IDS:
            page.evaluate(SEED, [cid, DEFAULT_ROOM, True])
            page.wait_for_timeout(300)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(430)
            st = page.evaluate(ROOM_STATE)
            if not st.get('ok'):
                bad('%s: 라이브 방 SVG 없음' % cid)
                continue
            if st['charArt'] and st['charHref'].endswith('%s.webp' % cid) and st['rendering'] == 'pixelated':
                ok('%s: 픽셀 캐릭터 로드 + pixelated' % cid)
            else:
                bad('%s: 캐릭터 렌더 이상 %s / %s' % (cid, st['charHref'], st['rendering']))
            if not st['missing'] and st['allInk'] and st['hitArea'] == 1 and st['furniHit'] == 6:
                ok('%s: 방 defs 누락 0 · 외곽선 %s · 히트 영역(캐릭터1/가구6)' % (cid, '#7A5540'))
            else:
                bad('%s: 방 SVG 이상 %s' % (cid, {k: st[k] for k in ('missing', 'allInk', 'hitArea', 'furniHit')}))
            page.click('.nav-item[data-tab="home"]')
            page.wait_for_timeout(140)

        # 방 쓰다듬기 (+5 XP)
        page.evaluate(SEED, ['cat', DEFAULT_ROOM, True])
        page.wait_for_timeout(280)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(420)
        xp0 = page.evaluate('() => ND.App.getState().progress.xp')
        box = page.locator('.char-hit__area').bounding_box()
        page.mouse.click(box['x'] + box['width'] * 0.5, box['y'] + box['height'] * 0.5)
        page.wait_for_timeout(430)
        pat = page.evaluate("""() => {
          const g = document.querySelector('.room-stage .nd-char');
          const b = document.querySelector('.room-bubble');
          return {xp: ND.App.getState().progress.xp, pose: g ? g.getAttribute('class') : '',
                  hearts: document.querySelectorAll('.pat-heart').length,
                  bubble: b ? b.textContent : ''};
        }""")
        if pat['xp'] - xp0 == 5 and 'pose-greet' in pat['pose'] and pat['hearts'] > 0:
            ok('라이브 방 쓰다듬기 +5 XP · 인사 포즈 · 하트 %d개' % pat['hearts'])
        else:
            bad('라이브 쓰다듬기 이상: %s' % pat)

        # 선택 카드 5종
        page.click('[data-act="char-pick-open"]')
        page.wait_for_timeout(520)
        pick = page.evaluate("""() => {
          const cards = Array.from(document.querySelectorAll('.modal .pick-card'));
          const imgs = Array.from(document.querySelectorAll('.modal .pick-card image.char-art'));
          return {cards: cards.length, imgs: imgs.length,
                  rend: imgs.length ? getComputedStyle(imgs[0]).imageRendering : ''};
        }""")
        if pick['cards'] >= 5 and pick['imgs'] >= 5 and pick['rend'] == 'pixelated':
            ok('라이브 선택 카드 5종 + 픽셀 렌더링')
        else:
            bad('라이브 선택 카드 이상: %s' % pick)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v160-live-pick.png'))
        page.click('.modal [data-act="modal-close"]')
        page.wait_for_timeout(220)

        # 상점 미리보기
        page.click('[data-act="shop-open"]')
        page.wait_for_timeout(460)
        page.evaluate("""() => { ND.App.ui.shopGroup='char'; ND.App.ui.shopCat='hat'; ND.App.actions['shop-cat']({getAttribute: () => 'hat'}); }""")
        page.wait_for_timeout(420)
        shop = page.evaluate("""() => {
          const arts = Array.from(document.querySelectorAll('.shop-item image.char-art'));
          return {n: arts.length, allWebp: arts.every(a => (a.getAttribute('href')||'').indexOf('.webp') >= 0)};
        }""")
        if shop['n'] >= 10 and shop['allWebp']:
            ok('라이브 상점 모자 미리보기 %d장 모두 픽셀 캐릭터' % shop['n'])
        else:
            bad('라이브 상점 미리보기 이상: %s' % shop)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v160-live-shop.png'))
        page.click('.modal [data-act="modal-close"]')
        page.wait_for_timeout(220)

        # 넘침 (390 · 320)
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.wait_for_timeout(300)
            over_home = page.evaluate(CLIP_CHECK)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(320)
            over_room = page.evaluate(CLIP_CHECK)
            bads = over_home['over'] + over_room['over']
            if (over_home['sw'] <= over_home['cw'] + 1 and over_room['sw'] <= over_room['cw'] + 1 and not bads):
                ok('라이브 %d×%d 넘침 0' % (w, h))
            else:
                bad('라이브 %d×%d 넘침 %s' % (w, h, bads[:3]))

        if not errs:
            ok('라이브 콘솔 오류 0')
        else:
            bad('라이브 콘솔 오류: %s' % errs[:3])
        if not page_errs:
            ok('라이브 페이지 오류 0')
        else:
            bad('라이브 페이지 오류: %s' % page_errs[:3])
        b.close()

    print('=' * 62)
    if issues:
        print('라이브 실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗ ' + i)
        sys.exit(1)
    print('라이브 1.6.0 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
