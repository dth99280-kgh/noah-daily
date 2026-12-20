#!/usr/bin/env python3
"""NOAH Daily 1.9.0 라이브(GitHub Pages) 검증: 버전·착용 스프라이트 39종 HTTP 200·5종 캐릭터 장착·앞/뒤 레이어·
상점 의상 미리보기·공유 카드·넘침·콘솔 오류."""
import os
import re
import sys
import urllib.request

from playwright.sync_api import sync_playwright

BASE = 'https://dth99280-kgh.github.io/noah-daily/'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'downloads', 'art')
os.makedirs(OUT, exist_ok=True)

IDS = ['rabbit', 'cat', 'dog', 'bear', 'fox']
ROOMS9 = ['bg_room', 'bg_blossom', 'bg_night', 'bg_forest', 'bg_beach', 'bg_xmas', 'bg_sea', 'bg_autumn', 'bg_cafe']
data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
FURN_ARTS = sorted(set(re.findall(r"cat: 'furniture'[^}]*art: '([a-zA-Z]+)'", data)))
WEAR_ARTS = sorted(set(re.findall(r"cat: '(?:hat|glasses|top|accessory)'[^}]*art: '([a-zA-Z]+)'", data)))
ASSETS = ['', 'index.html', 'manifest.json', 'sw.js', 'css/style.css', 'js/data.js', 'js/storage.js',
          'js/logic.js', 'js/characters.js', 'js/sharecard.js', 'js/sound.js', 'js/app.js',
          'icons/icon-192.png', 'icons/icon-512.png', 'icons/icon-180.png',
          'dist/noah-daily.html', 'docs/v1.9.0.md', 'docs/v1.8.0.md', 'docs/v1.7.0.md'] + \
         ['assets/characters/%s.webp' % cid for cid in IDS] + \
         ['assets/rooms/%s.webp' % r for r in ROOMS9] + \
         ['assets/furniture/%s.webp' % a for a in FURN_ARTS] + \
         ['assets/wearables/%s.webp' % a for a in WEAR_ARTS]

SEED = """([cid, eq]) => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname:'기헌', characterId: cid, characterName:'나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 300; st.progress.points = 200; st.progress.lifetimePoints = 400;
  ND.SHOP.filter(it => ['hat','top','glasses','accessory','furniture','wallpaper','floor','background'].indexOf(it.cat) >= 0)
    .forEach(it => { if (st.inventory.owned.indexOf(it.id) < 0) st.inventory.owned.push(it.id); });
  ['hat','glasses','top','accessory'].forEach(k => { st.inventory.equipped[k] = (eq || {})[k] || null; });
  ND.Storage.save(st); ND.App.setState(st); window.__st = st;
}"""

EXPECTED_TF_JS = """(cid) => {
  const a = ND.Art.charArt[cid];
  function tf(kind) {
    if (kind === 'glasses') {
      const sg = Math.min(a.eyes[2] / 18, 1);
      return 'translate(' + (a.eyes[0] - 100 * sg).toFixed(2) + ' ' + (a.eyes[1] - 92 * sg).toFixed(2) + ') scale(' + sg.toFixed(3) + ')';
    }
    if (kind === 'head') {
      const sh = a.head[2] / 104;
      return 'translate(' + (a.head[0] - 100 * sh).toFixed(2) + ' ' + (a.head[1] - 39 * sh).toFixed(2) + ') scale(' + sh.toFixed(3) + ')';
    }
    const sx = (a.body[2] / 84) * 0.92;
    const sy = (178 - a.body[1]) / 70;
    return 'translate(' + (a.body[0] - 100 * sx).toFixed(2) + ' ' + (a.body[1] - 118 * sy).toFixed(2) + ') scale(' + sx.toFixed(3) + ' ' + sy.toFixed(3) + ')';
  }
  return {head: tf('head'), glasses: tf('glasses'), body: tf('body')};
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
    print('· 에셋 HTTP 상태 (%d개)' % len(ASSETS))
    http_bad = []
    for path in ASSETS:
        url = BASE + path
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'noah-live-check', 'Cache-Control': 'no-cache'})
            with urllib.request.urlopen(req, timeout=25) as r:
                body = r.read()
                status = r.status
            if not (status == 200 and body):
                http_bad.append('%s:%s' % (path, status))
        except Exception as e:
            http_bad.append('%s:%s' % (path, e))
    if http_bad:
        bad('HTTP 실패: %s' % ' / '.join(http_bad[:6]))
    else:
        ok('라이브 에셋 %d경로 모두 HTTP 200 (캐릭터 5 · 방 9 · 가구 %d · 착용 %d · 문서)' % (
            len(ASSETS), len(FURN_ARTS), len(WEAR_ARTS)))

    with urllib.request.urlopen(BASE + 'sw.js?ts=190', timeout=25) as r:
        sw_txt = r.read().decode('utf-8', 'replace')
    if 'noah-daily-v1.9.0-1' in sw_txt:
        ok('라이브 sw.js 캐시 noah-daily-v1.9.0-1')
    else:
        bad('라이브 sw.js 캐시가 1.9.0이 아닙니다')
    miss_sw = ['wearables/%s.webp' % a for a in WEAR_ARTS if ('./assets/wearables/%s.webp' % a) not in sw_txt]
    if not miss_sw:
        ok('라이브 sw.js 캐시 목록에 착용 스프라이트 39종 포함')
    else:
        bad('라이브 sw.js 목록 누락: %s' % miss_sw[:5])

    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        errs, page_errs, failed = [], [], []
        page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: page_errs.append(str(e)))
        page.on('requestfailed', lambda r: failed.append(r.url))
        page.goto(BASE, wait_until='networkidle')
        page.wait_for_timeout(900)

        ver = page.evaluate('() => ND.APP.version')
        if ver == '1.9.0':
            ok('라이브 버전 1.9.0')
        else:
            bad('라이브 버전 이상: %s' % ver)

        # 라이브 착용 스프라이트 39종 디코드
        dec = page.evaluate("""async (arts) => {
          const out = {bad: [], n: 0};
          for (const a of arts) {
            out.n++;
            const im = new Image(); im.src = 'assets/wearables/' + a + '.webp?ts=190';
            try { await im.decode(); if (im.naturalWidth !== 800 || im.naturalHeight !== 800) out.bad.push(a + ':' + im.naturalWidth); }
            catch (e) { out.bad.push(a + ':ERR'); }
          }
          return out;
        }""", WEAR_ARTS)
        if dec['n'] == 39 and not dec['bad']:
            ok('라이브 착용 스프라이트 39종 모두 디코드 800×800')
        else:
            bad('라이브 착용 스프라이트 디코드 이상: %s' % dec['bad'][:5])

        # 캐릭터 5종에 다른 조합 장착 (앞·뒤 레이어 포함)
        sets = [
            ('rabbit', {'hat': 'ht_straw', 'glasses': 'gl_round', 'top': 'tp_knit', 'accessory': 'ac_scarf'}, 'straw/round/knit/scarf'),
            ('cat', {'hat': 'ht_crown', 'glasses': 'gl_sun', 'top': 'tp_hoodie', 'accessory': 'ac_wings'}, 'crown/sun/hoodie/wings(뒤)'),
            ('dog', {'hat': 'ht_beanie', 'glasses': 'gl_heart', 'top': 'tp_overall', 'accessory': 'ac_backpack'}, 'beanie/heart/overall/backpack(뒤)'),
            ('bear', {'hat': 'ht_santa', 'glasses': 'gl_snow', 'top': 'tp_santacoat', 'accessory': 'ac_halo'}, 'santa/snow/santacoat/halo(뒤)'),
            ('fox', {'hat': 'ht_reindeer', 'glasses': 'gl_star', 'top': 'tp_cardigan', 'accessory': 'ac_bell'}, 'reindeer/star/cardigan/bell'),
        ]
        equip_bad = []
        for cid, eq, label in sets:
            page.evaluate(SEED, [cid, eq])
            page.wait_for_timeout(300)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(520)
            r = page.evaluate("""async () => {
              const svg = document.querySelector('.room-stage svg.room-svg');
              if (!svg) return {ok: false};
              const wear = Array.from(svg.querySelectorAll('image.wear-art'));
              const hrefs = wear.map(i => i.getAttribute('href') || '');
              const loaded = await Promise.all(hrefs.map(h => new Promise(res => { const im = new Image(); im.onload = () => res(im.naturalWidth === 800); im.onerror = () => res(false); im.src = h; })));
              const g = s => svg.querySelector(s);
              return {ok: true, n: wear.length, hrefs: hrefs, loaded: loaded,
                      rend: wear.every(i => getComputedStyle(i).imageRendering === 'pixelated'),
                      back: Array.from(svg.querySelectorAll('.acc-back image.wear-art')).map(i => i.getAttribute('href') || ''),
                      front: Array.from(svg.querySelectorAll('.acc-front image.wear-art')).map(i => i.getAttribute('href') || ''),
                      tf: {hat: g('.headwear').getAttribute('transform'), glasses: g('.face').getAttribute('transform'), outfit: g('.outfit').getAttribute('transform')}};
            }""")
            exp = page.evaluate(EXPECTED_TF_JS, cid)
            arts = []
            for k in ('hat', 'glasses', 'top', 'accessory'):
                it = page.evaluate("(id) => ND.itemById(id)", eq[k])
                arts.append(it['art'])
            okc = (r.get('ok') and r['n'] == 4 and all(r['loaded']) and r['rend']
                   and all(any(h.endswith('assets/wearables/%s.webp' % a) for h in r['hrefs']) for a in arts)
                   and r['tf']['hat'] == exp['head'] and r['tf']['glasses'] == exp['glasses'] and r['tf']['outfit'] == exp['body'])
            is_back = arts[3] in ('wings', 'backpack', 'halo')
            if is_back:
                okc = okc and len(r['back']) == 1 and r['back'][0].endswith('assets/wearables/%s.webp' % arts[3]) and len(r['front']) == 0
            else:
                okc = okc and len(r['front']) == 1 and r['front'][0].endswith('assets/wearables/%s.webp' % arts[3]) and len(r['back']) == 0
            if okc:
                ok('라이브 %s 장착: %s 4종 로드·pixelated·앵커 일치 · %s 레이어' % (cid, label, '뒤(acc-back)' if is_back else '앞(acc-front)'))
            else:
                equip_bad.append('%s: %s' % (cid, {k: r.get(k) for k in ('ok', 'n', 'loaded', 'rend', 'back', 'front', 'tf')}))
            if cid == 'cat':
                page.screenshot(path=os.path.join(OUT, 'noah-daily-v190-glasses.png'))
            if cid == 'rabbit':
                page.screenshot(path=os.path.join(OUT, 'noah-daily-v190-hat.png'))
            if cid == 'bear':
                page.screenshot(path=os.path.join(OUT, 'noah-daily-v190-top.png'))
        if not equip_bad:
            ok('라이브 캐릭터 5종 착용(모자·안경·상의·액세서리 각 4종 · 앞/뒤 레이어) 모두 정상')
        else:
            bad('라이브 5종 장착 이상: %s' % equip_bad[:3])

        # 상점 의상 4카테고리 미리보기
        page.evaluate(SEED, ['fox', {}])
        page.wait_for_timeout(260)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(320)
        page.click('[data-act="shop-open"]')
        page.wait_for_timeout(460)
        shop_bad = []
        for cat, n_exp in (('hat', 12), ('glasses', 7), ('top', 10), ('accessory', 10)):
            chip = page.query_selector('.shop-cat[data-value="%s"]' % cat)
            if not chip:
                shop_bad.append('%s: no chip' % cat)
                continue
            chip.click()
            page.wait_for_timeout(420)
            s = page.evaluate("""async () => {
              const cards = Array.from(document.querySelectorAll('.modal .shop-item'));
              const arts = cards.map(c => c.querySelector('.shop-item__art image.wear-art')).filter(Boolean);
              const hrefs = arts.map(a => a.getAttribute('href') || '');
              const loaded = await Promise.all(hrefs.map(h => new Promise(res => { const im = new Image(); im.onload = () => res(im.naturalWidth === 800); im.onerror = () => res(false); im.src = h; })));
              return {cards: cards.length, arts: arts.length, hrefs: hrefs,
                      px: arts.every(a => getComputedStyle(a).imageRendering === 'pixelated'), loaded: loaded.every(Boolean)};
            }""")
            if not (s['cards'] == n_exp and s['arts'] == n_exp and s['px'] and s['loaded']
                    and all(('assets/wearables/' in h and h.endswith('.webp')) for h in s['hrefs'])):
                shop_bad.append('%s cards=%d arts=%d px=%s loaded=%s' % (cat, s['cards'], s['arts'], s['px'], s['loaded']))
            if cat == 'top':
                page.screenshot(path=os.path.join(OUT, 'noah-daily-v190-shop-wear.png'))
        if not shop_bad:
            ok('라이브 상점 의상 4카테고리 카드 12·7·10·10장 모두 픽셀 스프라이트 미리보기 로드 · pixelated')
        else:
            bad('라이브 상점 미리보기 이상: %s' % shop_bad)
        page.click('.modal [data-act="modal-close"]')
        page.wait_for_timeout(220)

        # 공유 카드: 장착 스프라이트 data URI 내장
        page.evaluate(SEED, ['cat', {'hat': 'ht_crown', 'glasses': 'gl_heart', 'top': 'tp_hoodie', 'accessory': 'ac_wings'}])
        page.wait_for_timeout(260)
        card = page.evaluate("""async () => {
          const st = ND.App.getState();
          ND.WEAR_IMAGES = {};
          const info = await ND.ShareCard.png(st);
          const svg = ND.ShareCard.build(st);
          const host = document.createElement('div'); host.innerHTML = svg;
          const imgs = Array.from(host.querySelectorAll('image.wear-art'));
          return {bytes: info.bytes || 0, n: imgs.length,
                  dataUri: imgs.length === 4 && imgs.every(i => (i.getAttribute('href') || '').indexOf('data:image/webp;base64,') === 0),
                  cached: Object.keys(ND.WEAR_IMAGES || {}).sort()};
        }""")
        if card['bytes'] > 200000 and card['n'] == 4 and card['dataUri'] and card['cached'] == ['crown', 'heart', 'hoodie', 'wings']:
            ok('라이브 공유 카드 PNG(%.0fKB): 장착 4종 data:image/webp 내장' % (card['bytes'] / 1024))
        else:
            bad('라이브 공유 카드 이상: %s' % card)

        # 넘침 (390 · 320)
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.evaluate(SEED, ['bear', {'hat': 'ht_santa', 'glasses': 'gl_round', 'top': 'tp_santacoat', 'accessory': 'ac_scarf'}])
            page.wait_for_timeout(300)
            over_home = page.evaluate(CLIP_CHECK)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(360)
            over_room = page.evaluate(CLIP_CHECK)
            page.click('[data-act="shop-open"]')
            page.wait_for_timeout(380)
            over_shop = page.evaluate(CLIP_CHECK)
            page.click('.modal [data-act="modal-close"]')
            page.wait_for_timeout(160)
            bads = over_home['over'] + over_room['over'] + over_shop['over']
            if (over_home['sw'] <= over_home['cw'] + 1 and over_room['sw'] <= over_room['cw'] + 1
                    and over_shop['sw'] <= over_shop['cw'] + 1 and not bads):
                ok('라이브 %d×%d 넘침 0 (홈·착용 방·상점)' % (w, h))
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
        missing_req = [u for u in failed if 'favicon' not in u]
        if not missing_req:
            ok('라이브 실패 요청 0')
        else:
            bad('라이브 실패 요청: %s' % missing_req[:3])
        b.close()

    print('=' * 62)
    if issues:
        print('라이브 실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗ ' + i)
        sys.exit(1)
    print('라이브 1.9.0 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
