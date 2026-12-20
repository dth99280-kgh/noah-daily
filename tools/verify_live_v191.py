#!/usr/bin/env python3
"""NOAH Daily 1.9.1 라이브(GitHub Pages) 검증:
버전 1.9.1 · perchar 착용 스프라이트 195종(+공용 폴백 39종) HTTP 200 · 195종 디코드 800×800 ·
캐릭터 5종 장착(perchar 경로·런타임 transform 없음·y=-5.5·박스 비율 1.000·앞/뒤 레이어) ·
홈 히어로 토끼 밀짚모자 · 곰 산타 모자 꼭지 · 상점 의상 미리보기(여우) · 공유 카드(fox/*) · 넘침 · 콘솔 오류."""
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
PERCHAR = ['%s/%s' % (c, a) for c in IDS for a in WEAR_ARTS]
ASSETS = ['', 'index.html', 'manifest.json', 'sw.js', 'css/style.css', 'js/data.js', 'js/storage.js',
          'js/logic.js', 'js/characters.js', 'js/sharecard.js', 'js/sound.js', 'js/app.js',
          'icons/icon-192.png', 'icons/icon-512.png', 'icons/icon-180.png',
          'dist/noah-daily.html', 'docs/v1.9.1.md', 'docs/v1.9.0.md', 'docs/v1.8.0.md'] + \
         ['assets/characters/%s.webp' % cid for cid in IDS] + \
         ['assets/rooms/%s.webp' % r for r in ROOMS9] + \
         ['assets/furniture/%s.webp' % a for a in FURN_ARTS] + \
         ['assets/wearables/%s.webp' % a for a in WEAR_ARTS] + \
         ['assets/wearables/%s.webp' % p for p in PERCHAR]

SEED = """([cid, eq]) => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname:'기헌', characterId: cid, characterName:'나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  ND.SHOP.filter(it => ['hat','top','glasses','accessory','furniture','wallpaper','floor','background'].indexOf(it.cat) >= 0)
    .forEach(it => { if (st.inventory.owned.indexOf(it.id) < 0) st.inventory.owned.push(it.id); });
  ['hat','glasses','top','accessory'].forEach(k => { st.inventory.equipped[k] = (eq || {})[k] || null; });
  ND.Storage.save(st); ND.App.setState(st); window.__st = st;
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
    print('· 에셋 HTTP 상태 (%d개 = 기본 19 + 캐릭터 5 + 방 9 + 가구 %d + 공용 착용 %d + perchar %d)' % (
        len(ASSETS), len(FURN_ARTS), len(WEAR_ARTS), len(PERCHAR)))
    http_bad = []
    for path in ASSETS:
        url = BASE + path + ('?ts=191' if path.startswith('assets/') else '')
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
        ok('라이브 에셋 %d경로 모두 HTTP 200 (perchar 착용 195 + 공용 폴백 39 포함)' % len(ASSETS))

    with urllib.request.urlopen(BASE + 'sw.js?ts=191', timeout=25) as r:
        sw_txt = r.read().decode('utf-8', 'replace')
    if 'noah-daily-v1.9.1-1' in sw_txt:
        ok('라이브 sw.js 캐시 noah-daily-v1.9.1-1')
    else:
        bad('라이브 sw.js 캐시가 1.9.1이 아닙니다')
    miss_sw = [p for p in PERCHAR if ('./assets/wearables/%s.webp' % p) not in sw_txt]
    miss_sh = ['wearables/%s.webp' % a for a in WEAR_ARTS if ('./assets/wearables/%s.webp' % a) not in sw_txt]
    if not miss_sw and not miss_sh:
        ok('라이브 sw.js 캐시 목록에 perchar 195종 + 공용 39종 포함')
    else:
        bad('라이브 sw.js 목록 누락 perchar=%d 공용=%d: %s' % (len(miss_sw), len(miss_sh), (miss_sw + miss_sh)[:5]))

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
        if ver == '1.9.1':
            ok('라이브 버전 1.9.1')
        else:
            bad('라이브 버전 이상: %s' % ver)

        # 라이브 perchar 195종 디코드
        dec = page.evaluate("""async (keys) => {
          const out = {bad: [], n: 0};
          for (const k of keys) {
            out.n++;
            const im = new Image(); im.src = 'assets/wearables/' + k + '.webp?ts=191';
            try { await im.decode(); if (im.naturalWidth !== 800 || im.naturalHeight !== 800) out.bad.push(k + ':' + im.naturalWidth); }
            catch (e) { out.bad.push(k + ':ERR'); }
          }
          return out;
        }""", PERCHAR)
        if dec['n'] == 195 and not dec['bad']:
            ok('라이브 perchar 착용 스프라이트 195종 모두 디코드 800×800')
        else:
            bad('라이브 perchar 디코드 이상: %s' % dec['bad'][:5])

        # 캐릭터 5종에 다른 조합 장착 — perchar 경로 · transform 없음 · y=-5.5 · 박스 비율 1.000
        sets = [
            ('rabbit', {'hat': 'ht_straw', 'glasses': 'gl_round', 'top': 'tp_knit', 'accessory': 'ac_scarf'}, 'straw/round/knit/scarf'),
            ('cat', {'hat': 'ht_ribbon', 'glasses': 'gl_round', 'top': 'tp_hoodie', 'accessory': None}, 'ribbon/round/hoodie'),
            ('dog', {'hat': 'ht_beanie', 'glasses': 'gl_heart', 'top': 'tp_overall', 'accessory': 'ac_backpack'}, 'beanie/heart/overall/backpack(뒤)'),
            ('bear', {'hat': 'ht_santa', 'glasses': 'gl_snow', 'top': 'tp_santacoat', 'accessory': 'ac_halo'}, 'santa/snow/santacoat/halo(뒤)'),
            ('fox', {'hat': 'ht_crown', 'glasses': 'gl_star', 'top': 'tp_cardigan', 'accessory': 'ac_wand'}, 'crown/star/cardigan/wand'),
        ]
        equip_bad = []
        ratios = {}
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
              const cr = svg.querySelector('image.char-art').getBoundingClientRect();
              return {ok: true, n: wear.length, hrefs: hrefs, loaded: loaded,
                      ys: wear.map(i => i.getAttribute('y')),
                      ratio: wear.map(i => i.getBoundingClientRect().width / cr.width),
                      rend: wear.every(i => getComputedStyle(i).imageRendering === 'pixelated'),
                      back: Array.from(svg.querySelectorAll('.acc-back image.wear-art')).map(i => i.getAttribute('href') || ''),
                      front: Array.from(svg.querySelectorAll('.acc-front image.wear-art')).map(i => i.getAttribute('href') || ''),
                      tf: {hat: g('.headwear').getAttribute('transform') || '', glasses: g('.face').getAttribute('transform') || '', outfit: g('.outfit').getAttribute('transform') || ''}};
            }""")
            arts = [page.evaluate("(id) => ND.itemById(id)", eq[k])['art'] for k in ('hat', 'glasses', 'top', 'accessory') if eq.get(k)]
            n_exp = len(arts)
            okc = (r.get('ok') and r['n'] == n_exp and all(r['loaded']) and r['rend']
                   and all(y == '-5.5' for y in r['ys'])
                   and all(abs(x - 1.0) <= 0.01 for x in r['ratio'])
                   and all(any(h.endswith('assets/wearables/%s/%s.webp' % (cid, a)) for h in r['hrefs']) for a in arts)
                   and r['tf']['hat'] == '' and r['tf']['glasses'] == '' and r['tf']['outfit'] == '')
            if eq.get('accessory') and arts[-1] in ('wings', 'backpack', 'halo'):
                okc = okc and len(r['back']) == 1 and r['back'][0].endswith('assets/wearables/%s/%s.webp' % (cid, arts[-1]))
            elif eq.get('accessory'):
                okc = okc and len(r['front']) == 1 and r['front'][0].endswith('assets/wearables/%s/%s.webp' % (cid, arts[-1]))
            ratios[cid] = r.get('ratio', [])
            if okc:
                ok('라이브 %s 장착: %s · perchar 경로 · 런타임 transform 없음 · y=-5.5 · 박스 비율 %s' % (
                    cid, label, ' '.join('%.3f' % x for x in r['ratio'])))
            else:
                equip_bad.append('%s: %s' % (cid, {k: r.get(k) for k in ('ok', 'n', 'loaded', 'rend', 'ys', 'ratio', 'hrefs', 'tf')}))
        if not equip_bad:
            ok('라이브 캐릭터 5종 착용(모자·안경·상의·액세서리 · 앞/뒤 레이어) 모두 정상 · 도트 굵기 비율 1.000')
        else:
            bad('라이브 5종 장착 이상: %s' % equip_bad[:3])

        # 홈 히어로 토끼 밀짚모자 / 곰 산타 모자
        page.evaluate(SEED, ['rabbit', {'hat': 'ht_straw', 'glasses': 'gl_round', 'top': 'tp_knit', 'accessory': 'ac_scarf'}])
        page.wait_for_timeout(280)
        page.click('.nav-item[data-tab="home"]')
        page.wait_for_timeout(560)
        hero = page.evaluate("""() => {
          const svg = document.querySelector('.hero__stage svg, .portrait-svg');
          const wear = svg ? Array.from(svg.querySelectorAll('image.wear-art')) : [];
          const cr = svg ? svg.querySelector('image.char-art') : null;
          const hat = wear.find(i => (i.getAttribute('class') || '').indexOf('wear-art--hat') >= 0);
          return {n: wear.length, vb: svg ? (svg.getAttribute('viewBox') || '') : '',
                  ratio: (cr && wear[0]) ? wear[0].getBoundingClientRect().width / cr.getBoundingClientRect().width : 0,
                  hatHref: hat ? hat.getAttribute('href') : '', hatY: hat ? hat.getAttribute('y') : '',
                  hrefs: wear.map(i => i.getAttribute('href'))};
        }""")
        if (hero['n'] == 4 and abs(hero['ratio'] - 1.0) <= 0.01 and hero['hatY'] == '-5.5'
                and hero['hatHref'].endswith('assets/wearables/rabbit/straw.webp')
                and all('assets/wearables/rabbit/' in h for h in hero['hrefs']) and float(hero['vb'].split()[1]) <= -4):
            ok('라이브 홈 히어로 토끼: 밀짚모자·동글 안경·니트·목도리 perchar · 비율 %.3f · 뷰박스 위 %.0f' % (
                hero['ratio'], float(hero['vb'].split()[1])))
        else:
            bad('라이브 홈 히어로 이상: %s' % hero)
        page.evaluate(SEED, ['bear', {'hat': 'ht_santa', 'glasses': 'gl_round', 'top': 'tp_santacoat', 'accessory': None}])
        page.wait_for_timeout(280)
        page.click('.nav-item[data-tab="home"]')
        page.wait_for_timeout(560)
        bs = page.evaluate("""() => {
          const svg = document.querySelector('.hero__stage svg, .portrait-svg');
          const hat = svg ? svg.querySelector('image.wear-art--hat') : null;
          const cr = svg ? svg.querySelector('image.char-art') : null;
          return {href: hat ? hat.getAttribute('href') : '', y: hat ? hat.getAttribute('y') : '',
                  vb: svg ? (svg.getAttribute('viewBox') || '') : '',
                  ratio: (hat && cr) ? hat.getBoundingClientRect().width / cr.getBoundingClientRect().width : 0};
        }""")
        if (bs['href'].endswith('assets/wearables/bear/santa.webp') and bs['y'] == '-5.5'
                and abs(bs['ratio'] - 1.0) <= 0.01 and float(bs['vb'].split()[1]) <= -4):
            ok('라이브 홈 히어로 곰 산타 모자: perchar bear/santa · 비율 %.3f · 뷰박스 위 %.0f (꼭지 잘림 없음)' % (
                bs['ratio'], float(bs['vb'].split()[1])))
        else:
            bad('라이브 곰 산타 모자 이상: %s' % bs)

        # 상점 의상 4카테고리 미리보기 (여우)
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
              return {cards: cards.length, arts: arts.length, hrefs: hrefs, ys: arts.map(a => a.getAttribute('y')),
                      px: arts.every(a => getComputedStyle(a).imageRendering === 'pixelated'), loaded: loaded.every(Boolean)};
            }""")
            if not (s['cards'] == n_exp and s['arts'] == n_exp and s['px'] and s['loaded']
                    and all(('assets/wearables/fox/' in h and h.endswith('.webp')) for h in s['hrefs'])
                    and all(y == '-5.5' for y in s['ys'])):
                shop_bad.append('%s cards=%d arts=%d px=%s loaded=%s' % (cat, s['cards'], s['arts'], s['px'], s['loaded']))
        if not shop_bad:
            ok('라이브 상점 의상 4카테고리 카드 12·7·10·10장 모두 여우 perchar 미리보기 로드(800×800) · y=-5.5 · pixelated')
        else:
            bad('라이브 상점 미리보기 이상: %s' % shop_bad)
        page.click('.modal [data-act="modal-close"]')
        page.wait_for_timeout(220)

        # 공유 카드: 여우 perchar 4종 data URI 내장
        page.evaluate(SEED, ['fox', {'hat': 'ht_crown', 'glasses': 'gl_heart', 'top': 'tp_hoodie', 'accessory': 'ac_wings'}])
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
                  ys: imgs.map(i => i.getAttribute('y')),
                  cached: Object.keys(ND.WEAR_IMAGES || {}).sort()};
        }""")
        if (card['bytes'] > 200000 and card['n'] == 4 and card['dataUri'] and all(y == '-5.5' for y in card['ys'])
                and card['cached'] == ['fox/crown', 'fox/heart', 'fox/hoodie', 'fox/wings']):
            ok('라이브 공유 카드 PNG(%.0fKB): 장착 4종 perchar fox/* data:image/webp 내장' % (card['bytes'] / 1024))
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
    print('라이브 1.9.1 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
