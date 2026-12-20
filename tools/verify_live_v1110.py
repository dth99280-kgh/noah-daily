#!/usr/bin/env python3
"""NOAH Daily 1.11.0 라이브(GitHub Pages) 검증:
HTTP 200 (index·sw·js·dist·docs·치비 자산 5+9+40+39) · sw 캐시 noah-daily-v1.11.0-1 · 앱 버전 1.11.0 ·
캐릭터 5종 800×800 로드 · 방 배경 9종 1024×960 로드 · 가구 40종 · 착용 39종(공용) ·
방 렌더(배경·가구·캐릭터·창문 컷아웃) · 5종 장착(공용 경로·y=0·매끄러운 확대) · 상점 미리보기 ·
방·코디 프리셋 카드 썸네일 · 공유 카드 PNG · 390/320 넘침 0 · 콘솔·페이지·요청 오류 0 ·
대표 스크린샷 4장 저장 (downloads/art/noah-daily-v1110-live-*.png)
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
          'js/sharecard.js', 'js/app.js', 'dist/noah-daily.html', 'docs/v1.11.0.md'] + \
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


SEED = """(opts) => {
  opts = opts || {};
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: opts.cid || 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  ND.SHOP.forEach(it => {
    if (['hat','top','glasses','accessory','furniture','wallpaper','floor','background'].indexOf(it.cat) >= 0 &&
        st.inventory.owned.indexOf(it.id) < 0) st.inventory.owned.push(it.id);
  });
  const eq = opts.eq || {};
  ['hat','glasses','top','accessory'].forEach(k => { st.inventory.equipped[k] = eq[k] || null; });
  if (opts.room) Object.keys(opts.room).forEach(k => { st.inventory.room[k] = opts.room[k]; });
  ND.Storage.save(st); ND.App.setState(st); window.__st = st;
  if (opts.tab) { const n = document.querySelector('.nav-item[data-tab="' + opts.tab + '"]'); if (n) n.click(); }
  if (opts.charTab) { const n = document.querySelector('[data-act="char-tab"][data-tab="' + opts.charTab + '"]'); if (n) n.click(); }
}"""

CLIP_CHECK = """() => {
  const vw = window.innerWidth;
  return {sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth};
}"""

EQ = {'hat': 'ht_straw', 'glasses': 'gl_round', 'top': 'tp_knit', 'accessory': 'ac_scarf'}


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
        ok('HTTP 200: 셸·js·dist·docs/v1.11.0.md + 치비 자산 %d개 (캐릭터 5·방 9·가구 40·착용 39)' % (len(ASSETS) - 11))
    else:
        bad('HTTP 실패 %d: %s' % (len(bad_req), bad_req[:6]))
    with urllib.request.urlopen(BASE + 'sw.js?v=1110', timeout=25) as r:
        sw = r.read().decode('utf-8', 'ignore')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.11.0-1' and './assets/wearables/straw.webp' in sw and '/assets/wearables/cat/' not in sw:
        ok('sw.js 라이브: 캐시 noah-daily-v1.11.0-1 · 공용 착용 39종 포함 · perchar 항목 없음')
    else:
        bad('sw.js 라이브 이상: %s perchar=%s' % (m.group(1) if m else '없음', '/assets/wearables/cat/' in sw))
    with urllib.request.urlopen(BASE + 'js/data.js?v=1110', timeout=25) as r:
        dj = r.read().decode('utf-8', 'ignore')
    if "version: '1.11.0'" in dj:
        ok('data.js 라이브 버전 1.11.0')
    else:
        bad('data.js 라이브 버전이 1.11.0이 아님')


def main():
    http_checks()
    print('· 2. 브라우저 (390×844 · 320×568)')
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-dev-shm-usage', '--mute-audio'])
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        errs, perrs, failed = [], [], []
        page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: perrs.append(str(e)))
        page.on('requestfailed', lambda r: failed.append(r.url))
        page.goto(BASE + 'index.html?v=1110', wait_until='networkidle')
        page.wait_for_timeout(700)
        ver = page.evaluate('() => ND.APP.version')
        if ver == '1.11.0':
            ok('라이브 실행 버전 1.11.0')
        else:
            bad('라이브 실행 버전 이상: %s' % ver)

        # 자산 로드 (치비 캐릭터 5 · 방 9 · 가구 40 · 착용 39)
        assets = page.evaluate("""async (a) => {
          const chk = urls => Promise.all(urls.map(u => new Promise(res => { const im = new Image(); im.onload = () => res([im.naturalWidth, im.naturalHeight]); im.onerror = () => res(null); im.src = u; })));
          const chars = await chk(a.chars.map(c => 'assets/characters/' + c + '.webp'));
          const rooms = await chk(a.rooms.map(r => 'assets/rooms/' + r + '.webp'));
          const furn = await chk(a.furn.map(f => 'assets/furniture/' + f + '.webp'));
          const wear = await chk(a.wear.map(w => 'assets/wearables/' + w + '.webp'));
          return {chars: chars, rooms: rooms, furn: furn.filter(Boolean).length, wear: wear.filter(Boolean).length,
                  wearOk: wear.every(x => x && x[0] === 800 && x[1] === 800), chOk: chars.every(x => x && x[0] === 800 && x[1] === 800),
                  rmOk: rooms.every(x => x && x[0] === 1024 && x[1] === 960)};
        }""", {'chars': CHARS, 'rooms': ROOMS, 'furn': FURN_ARTS, 'wear': WEAR_ARTS})
        if assets['chOk'] and assets['rmOk'] and assets['furn'] == 40 and assets['wear'] == 39 and assets['wearOk']:
            ok('라이브 치비 자산 로드: 캐릭터 5종 800×800 · 방 9종 1024×960 · 가구 40종 · 착용 39종 800×800')
        else:
            bad('라이브 자산 이상: ch=%s room=%s furn=%s wear=%s' % (assets['chOk'], assets['rmOk'], assets['furn'], assets['wear']))

        # 캐릭터 5종 변경 + 방 렌더 + 착용
        c_bad = []
        for cid in CHARS:
            page.evaluate(SEED, {'cid': cid, 'eq': EQ, 'tab': 'character', 'charTab': 'room'})
            page.wait_for_timeout(340)
            r = page.evaluate("""async () => {
              const svg = document.querySelector('.room-stage svg.room-svg');
              if (!svg) return {ok: false};
              const ch = svg.querySelector('image.char-art');
              const wear = Array.from(svg.querySelectorAll('image.wear-art'));
              const bg = svg.querySelector('image.room-bg');
              const hrefs = [ch, bg].concat(wear).map(i => i ? (i.getAttribute('href') || '') : '');
              const loaded = await Promise.all(hrefs.map(h => new Promise(res => { const im = new Image(); im.onload = () => res(im.naturalWidth > 0); im.onerror = () => res(false); im.src = h; })));
              return {ok: true, ch: ch ? ch.getAttribute('href') : '', bg: bg ? bg.getAttribute('href') : '',
                      wear: wear.length, ys: wear.map(i => i.getAttribute('y')), loaded: loaded.every(Boolean),
                      rend: getComputedStyle(ch).imageRendering, furn: svg.querySelectorAll('.furn').length,
                      wp: !!svg.querySelector('path.wpclip-path')};
            }""")
            if not (r.get('ok') and r['ch'].endswith('assets/characters/%s.webp' % cid) and r['bg'].endswith('assets/rooms/bg_room.webp')
                    and r['wear'] == 4 and all(y == '0' for y in r['ys']) and r['loaded'] and r['rend'] != 'pixelated'
                    and r['furn'] >= 5 and r['wp']):
                c_bad.append('%s %s' % (cid, r))
        if not c_bad:
            ok('라이브 방 렌더 5종: 치비 캐릭터 5종 · 방 배경 1024×960 · 가구 5 · 공용 착용 4종(y=0) · 벽지 창문 클립 · 매끄러운 확대')
        else:
            bad('라이브 캐릭터/방 이상: %s' % c_bad[:3])
        page.query_selector('.room-stage').screenshot(path=os.path.join(OUT, 'noah-daily-v1110-live-room.png'))

        # 방 배경 9종
        r_bad = []
        for rkey in ROOMS:
            page.evaluate(SEED, {'cid': 'fox', 'eq': {}, 'tab': 'character', 'charTab': 'room', 'room': {'background': rkey}})
            page.wait_for_timeout(280)
            h = page.evaluate("() => { const bg = document.querySelector('.room-stage image.room-bg'); return bg ? bg.getAttribute('href') : ''; }")
            if not h.endswith('assets/rooms/%s.webp' % rkey):
                r_bad.append('%s %s' % (rkey, h))
        if not r_bad:
            ok('라이브 방 배경 9종 전환 반영')
        else:
            bad('라이브 방 배경 이상: %s' % r_bad[:4])

        # 상점 착용 39종 미리보기
        shop = page.evaluate("""async () => {
          const wear = ND.SHOP.filter(it => ['hat','glasses','top','accessory'].indexOf(it.cat) >= 0);
          const st = window.__st;
          const bad = [];
          for (const it of wear) {
            const str = ND.Art.itemPreview(it, st);
            if (str.indexOf('assets/wearables/' + it.art + '.webp') < 0 || str.indexOf('char-art') < 0) bad.push(it.id);
          }
          return {n: wear.length, bad: bad};
        }""")
        if shop['n'] == 39 and not shop['bad']:
            ok('라이브 착용 39종 미리보기: 공용 스프라이트 + 치비 캐릭터 경로 39/39')
        else:
            bad('라이브 착용 미리보기 이상: %s' % shop)

        # 대표 스크린샷 1: 홈 히어로
        page.evaluate(SEED, {'cid': 'cat', 'eq': EQ, 'tab': 'home'})
        page.wait_for_timeout(600)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1110-live-home.png'))
        hero = page.evaluate("""async () => {
          const svg = document.querySelector('.hero__stage svg, .portrait-svg');
          if (!svg) return {ok: false};
          const ch = svg.querySelector('image.char-art'); const wear = Array.from(svg.querySelectorAll('image.wear-art'));
          const im = new Image(); im.src = ch.getAttribute('href');
          try { await im.decode(); } catch (e) { return {ok: false}; }
          return {ok: true, w: im.naturalWidth, wear: wear.length};
        }""")
        if hero.get('ok') and hero['w'] == 800 and hero['wear'] == 4:
            ok('라이브 홈 히어로: 치비 고양이 800×800 + 착용 4종')
        else:
            bad('라이브 홈 히어로 이상: %s' % hero)

        # 대표 스크린샷 2: 캐릭터 선택
        page.evaluate(SEED, {'cid': 'cat', 'eq': {}, 'tab': 'character', 'charTab': 'room'})
        page.wait_for_timeout(360)
        op = page.query_selector('[data-act="char-pick-open"]')
        if op:
            op.click(); page.wait_for_timeout(600)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1110-live-charselect.png'))
        pick = page.evaluate("() => document.querySelectorAll('.pick-card').length")
        if pick == 5:
            ok('라이브 캐릭터 선택 카드 5종 표시')
        else:
            bad('라이브 캐릭터 선택 카드 %d' % pick)
        cl = page.query_selector('.modal [data-act="modal-close"], .modal [data-act="char-pick-close"]')
        if cl:
            cl.click(); page.wait_for_timeout(300)

        # 프리셋 저장 → 썸네일 → 대표 스크린샷 3·4
        page.evaluate(SEED, {'cid': 'cat', 'eq': EQ, 'tab': 'character', 'charTab': 'room',
                             'room': {'background': 'bg_xmas', 'wallpaper': 'wp_snow', 'floor': 'fl_snow', 'light': 'fd_light_xmas',
                                      'decorA': 'fd_decor_wreath', 'bed': 'fd_bed_xmas', 'desk': 'fd_desk_xmas', 'chair': 'fd_chair_cafe', 'decorB': 'fd_decor_tree'}})
        page.wait_for_timeout(460)
        page.fill('[data-field="roomPresetName"]', '크리스마스 방')
        page.click('[data-form="room-preset-save"] button[type="submit"]')
        page.wait_for_timeout(520)
        rp = page.evaluate("""async () => {
          const cards = Array.from(document.querySelectorAll('.preset-sec--room .preset-card'));
          const c = cards.find(x => (x.querySelector('.set-card__name') || {}).textContent === '크리스마스 방');
          const svg = c ? c.querySelector('svg.room-svg') : null;
          if (!svg) return {ok: false};
          const imgs = Array.from(svg.querySelectorAll('image'));
          const hrefs = imgs.map(i => i.getAttribute('href') || '');
          const loaded = await Promise.all(hrefs.map(h => new Promise(res => { const im = new Image(); im.onload = () => res(im.naturalWidth > 0); im.onerror = () => res(false); im.src = h; })));
          return {ok: true, n: imgs.length, loaded: loaded.every(Boolean), bg: svg.querySelector('image.room-bg').getAttribute('href')};
        }""")
        if rp.get('ok') and rp['n'] == 12 and rp['loaded'] and rp['bg'].endswith('assets/rooms/bg_xmas.webp'):
            ok('라이브 방 프리셋 썸네일: bg_xmas + 가구 6 + 캐릭터 + 착용 4 = 12장 로드')
        else:
            bad('라이브 방 프리셋 썸네일 이상: %s' % rp)
        page.evaluate("() => { const el = document.querySelector('.preset-sec--room'); if (el) el.scrollIntoView({block: 'start'}); }")
        page.wait_for_timeout(400)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1110-live-room_preset.png'))

        page.click('[data-act="char-tab"][data-tab="wear"]')
        page.wait_for_timeout(480)
        page.fill('[data-field="outfitPresetName"]', '봄 코디')
        page.click('[data-form="outfit-preset-save"] button[type="submit"]')
        page.wait_for_timeout(520)
        opv = page.evaluate("""async () => {
          const cards = Array.from(document.querySelectorAll('.preset-sec--outfit .preset-card'));
          const c = cards.find(x => (x.querySelector('.set-card__name') || {}).textContent === '봄 코디');
          const svg = c ? c.querySelector('svg.portrait-svg') : null;
          if (!svg) return {ok: false};
          const imgs = Array.from(svg.querySelectorAll('image'));
          const loaded = await Promise.all(imgs.map(i => new Promise(res => { const im = new Image(); im.onload = () => res(im.naturalWidth === 800); im.onerror = () => res(false); im.src = i.getAttribute('href') || ''; })));
          return {ok: true, n: imgs.length, wear: svg.querySelectorAll('image.wear-art').length, loaded: loaded.every(Boolean), vb: svg.getAttribute('viewBox')};
        }""")
        if opv.get('ok') and opv['n'] == 5 and opv['wear'] == 4 and opv['loaded'] and opv['vb'] == '0 -4 200 210':
            ok('라이브 코디 프리셋 썸네일: 치비 캐릭터 + 착용 4종(800×800) · 뷰박스 0 -4 200 210')
        else:
            bad('라이브 코디 프리셋 썸네일 이상: %s' % opv)
        page.evaluate("() => { const el = document.querySelector('.preset-sec--outfit'); if (el) el.scrollIntoView({block: 'start'}); }")
        page.wait_for_timeout(400)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1110-live-outfit_preset.png'))

        # 공유 카드
        page.evaluate(SEED, {'cid': 'fox', 'eq': {'hat': 'ht_crown', 'glasses': 'gl_heart', 'top': 'tp_hoodie', 'accessory': 'ac_wings'}, 'tab': 'home'})
        page.wait_for_timeout(300)
        card = page.evaluate("""async () => {
          const st = ND.App.getState();
          ND.WEAR_IMAGES = {};
          const info = await ND.ShareCard.png(st);
          return {bytes: info.bytes || 0, cached: Object.keys(ND.WEAR_IMAGES || {}).sort()};
        }""")
        if card['bytes'] > 150000 and card['cached'] == ['crown', 'heart', 'hoodie', 'wings']:
            ok('라이브 공유 카드 PNG(%.0fKB): 장착 4종 data URI 내장' % (card['bytes'] / 1024))
        else:
            bad('라이브 공유 카드 이상: %s' % card)

        # 넘침 390/320
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.wait_for_timeout(320)
            over = []
            for tab in ('home', 'character'):
                page.evaluate(SEED, {'cid': 'bear', 'eq': EQ, 'tab': tab, 'charTab': 'room'})
                page.wait_for_timeout(360)
                c = page.evaluate(CLIP_CHECK)
                if c['sw'] > c['cw'] + 1:
                    over.append('%s %s>%s' % (tab, c['sw'], c['cw']))
            if not over:
                ok('%d×%d 넘침 0 (홈·캐릭터 방)' % (w, h))
            else:
                bad('%d×%d 넘침 %s' % (w, h, over))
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
    print('스크린샷: %s/noah-daily-v1110-live-*.png' % OUT)
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗ ' + i)
        sys.exit(1)
    print('1.11.0 라이브 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
