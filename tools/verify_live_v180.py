#!/usr/bin/env python3
"""NOAH Daily 1.8.0 라이브(GitHub Pages) 검증: 버전·방 배경 9종/가구 스프라이트 HTTP 200·
계절 쿼터뷰 픽셀 방 6종 렌더·벽지 창문 컷아웃·캐릭터별 히트 박스 5종·가구/캐릭터 터치·상점 배경 미리보기·넘침·콘솔 오류."""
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
SEASON = ROOMS9[3:]
data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
FURN_ARTS = sorted(set(re.findall(r"cat: 'furniture'[^}]*art: '([a-zA-Z]+)'", data)))
ASSETS = ['', 'index.html', 'manifest.json', 'sw.js', 'css/style.css', 'js/data.js', 'js/storage.js',
          'js/logic.js', 'js/characters.js', 'js/sharecard.js', 'js/sound.js', 'js/app.js',
          'icons/icon-192.png', 'icons/icon-512.png', 'icons/icon-180.png',
          'dist/noah-daily.html', 'docs/v1.8.0.md', 'docs/v1.7.0.md'] + \
         ['assets/characters/%s.webp' % cid for cid in IDS] + \
         ['assets/rooms/%s.webp' % r for r in ROOMS9] + \
         ['assets/furniture/%s.webp' % a for a in FURN_ARTS]

SEED = """([cid, room, freshPat]) => {
  const L = ND.Logic; const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname:'기헌', characterId: cid, characterName:'나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  const t = L.todayKey();
  st.tasks.push({id:'l1', title:'라이브 점검용 할 일', date:t, time:null, priority:'normal', category:'work',
    memo:'', done:true, doneAt:t+'T09:00:00.000Z', notify:false, createdAt:t+'T08:00:00.000Z',
    updatedAt:t+'T09:00:00.000Z', repeat:null, seriesId:null, isSeries:false});
  st.tasks.push({id:'l2', title:'저녁 산책 30분', date:t, time:'19:00', priority:'normal', category:'health',
    memo:'', done:false, doneAt:null, notify:false, createdAt:t+'T08:00:00.000Z',
    updatedAt:t+'T08:00:00.000Z', repeat:null, seriesId:null, isSeries:false});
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
THEME_ROOM = {
    'bg_forest': {'background': 'bg_forest', 'wallpaper': 'wp_forest', 'floor': 'fl_wood',
                  'light': 'fd_light_basic', 'decorA': 'fd_decor_plant', 'bed': 'fd_bed_basic',
                  'desk': 'fd_desk_basic', 'chair': 'fd_chair_basic', 'decorB': 'fd_decor_lamp'},
    'bg_beach': {'background': 'bg_beach', 'wallpaper': 'wp_cream', 'floor': 'fl_sand',
                 'light': 'fd_light_candle', 'decorA': 'fd_decor_shellframe', 'bed': 'fd_bed_ocean',
                 'desk': 'fd_desk_basic', 'chair': 'fd_chair_basic', 'decorB': 'fd_decor_surf'},
    'bg_xmas': {'background': 'bg_xmas', 'wallpaper': 'wp_snow', 'floor': 'fl_snow',
                'light': 'fd_light_xmas', 'decorA': 'fd_decor_wreath', 'bed': 'fd_bed_xmas',
                'desk': 'fd_desk_xmas', 'chair': 'fd_chair_basic', 'decorB': 'fd_decor_tree'},
    'bg_sea': {'background': 'bg_sea', 'wallpaper': 'wp_wave', 'floor': 'fl_sand',
               'light': 'fd_light_string', 'decorA': 'fd_decor_shellframe', 'bed': 'fd_bed_ocean',
               'desk': 'fd_desk_basic', 'chair': 'fd_chair_basic', 'decorB': 'fd_decor_surf'},
    'bg_autumn': {'background': 'bg_autumn', 'wallpaper': 'wp_maple', 'floor': 'fl_autumn',
                  'light': 'fd_light_basic', 'decorA': 'fd_decor_mapleframe', 'bed': 'fd_bed_basic',
                  'desk': 'fd_desk_basic', 'chair': 'fd_chair_maple', 'decorB': 'fd_decor_bear'},
    'bg_cafe': {'background': 'bg_cafe', 'wallpaper': 'wp_cafe', 'floor': 'fl_cafe',
                'light': 'fd_light_candle', 'decorA': 'fd_decor_menuboard', 'bed': 'fd_bed_basic',
                'desk': 'fd_desk_cafe', 'chair': 'fd_chair_cafe', 'decorB': 'fd_decor_coffee'},
}

ROOM_STATE = """() => {
  const svg = document.querySelector('.room-stage svg.room-svg') || document.querySelector('svg.room-svg');
  if (!svg) return {ok:false};
  const str = svg.outerHTML;
  const ids = new Set(Array.from(svg.querySelectorAll('[id]')).map(e => e.id));
  const refs = new Set();
  str.replace(/url\\(#([^)]+)\\)/g, (m, id) => { refs.add(id); return m; });
  const furn = Array.from(svg.querySelectorAll('.furn'));
  const bg = svg.querySelector('image.room-bg');
  const fa = Array.from(svg.querySelectorAll('image.furn-art'));
  const img = svg.querySelector('image.char-art');
  const clip = svg.querySelector('clipPath[id$="_wpclip"] path');
  const area = svg.querySelector('.char-hit__area');
  const hit = svg.querySelector('.char-hit');
  const rects = Array.from(svg.querySelectorAll('.furni-hit__area, .char-hit__area')).map(a => {
    const r = a.getBoundingClientRect();
    return {key: a.closest('.char-hit') ? 'char' : a.closest('.furni-hit').getAttribute('data-slot'), r: [r.left, r.top, r.right, r.bottom]};
  });
  let overlap = [];
  for (let i = 0; i < rects.length; i++) for (let j = i + 1; j < rects.length; j++) {
    const a = rects[i].r, c = rects[j].r;
    if (a[0] < c[2] - 0.5 && c[0] < a[2] - 0.5 && a[1] < c[3] - 0.5 && c[1] < a[3] - 0.5) overlap.push(rects[i].key + '×' + rects[j].key);
  }
  const pts = {};
  rects.forEach(({key, r}) => {
    const el = document.elementFromPoint((r[0] + r[2]) / 2, (r[1] + r[3]) / 2);
    const h = el && el.closest('[data-act]');
    pts[key] = h ? h.getAttribute('data-act') : '';
  });
  return {
    ok: true, missing: Array.from(refs).filter(id => !ids.has(id)),
    furn: furn.length, allInk: furn.length > 0 && furn.every(g => g.getAttribute('stroke') === '#7A5540'),
    bgHref: bg ? (bg.getAttribute('href') || '') : '', bgRender: bg ? getComputedStyle(bg).imageRendering : '',
    furnArts: fa.length, faRender: fa.length > 0 && fa.every(i => getComputedStyle(i).imageRendering === 'pixelated'),
    charArt: !!img, charHref: img ? (img.getAttribute('href') || '') : '',
    rendering: img ? getComputedStyle(img).imageRendering : '',
    hitArea: svg.querySelectorAll('.char-hit__area').length, furniHit: svg.querySelectorAll('.furni-hit').length,
    overlap: overlap, pts: pts, rects: rects.length,
    paper: /_paper\\)/.test(str), clipFloor: /_flclip"/.test(str), clipWall: /_wpclip"/.test(str),
    clipRule: clip ? clip.getAttribute('clip-rule') : '', subpaths: clip ? ((clip.getAttribute('d') || '').match(/M/g) || []).length : 0,
    charId: hit ? hit.getAttribute('data-char') : '',
    charBox: area ? [parseFloat(area.getAttribute('x')), parseFloat(area.getAttribute('y')),
                     parseFloat(area.getAttribute('width')), parseFloat(area.getAttribute('height'))] : null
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
        ok('라이브 에셋 %d경로 모두 HTTP 200 (캐릭터 5 · 방 9 · 가구 %d · 문서)' % (len(ASSETS), len(FURN_ARTS)))

    with urllib.request.urlopen(BASE + 'sw.js?ts=180', timeout=25) as r:
        sw_txt = r.read().decode('utf-8', 'replace')
    if 'noah-daily-v1.8.0-1' in sw_txt:
        ok('라이브 sw.js 캐시 noah-daily-v1.8.0-1')
    else:
        bad('라이브 sw.js 캐시가 1.8.0이 아닙니다')
    miss_sw = [r_ for r_ in ROOMS9 if ('./assets/rooms/%s.webp' % r_) not in sw_txt] + \
              ['furniture/%s.webp' % a for a in FURN_ARTS if ('./assets/furniture/%s.webp' % a) not in sw_txt]
    if not miss_sw:
        ok('라이브 sw.js 캐시 목록에 방 9종·가구 %d종 포함' % len(FURN_ARTS))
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
        if ver == '1.8.0':
            ok('라이브 버전 1.8.0')
        else:
            bad('라이브 버전 이상: %s' % ver)

        layout = page.evaluate("() => ND.Art.roomLayout")
        sc = layout['charScale']

        # 기본 방 (고양이)
        page.evaluate(SEED, ['cat', DEFAULT_ROOM, True])
        page.wait_for_timeout(320)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(520)
        st = page.evaluate(ROOM_STATE)
        if not st.get('ok'):
            bad('라이브 방 SVG 없음')
            st = {}
        else:
            if st['bgHref'].endswith('assets/rooms/bg_room.webp') and st['bgRender'] == 'pixelated':
                ok('라이브 기본 방: 픽셀 배경 bg_room.webp · pixelated')
            else:
                bad('라이브 방 배경 이상: %s / %s' % (st['bgHref'], st['bgRender']))
            if st['furnArts'] == 6 and st['faRender'] and st['allInk'] and st['furn'] == 6:
                ok('라이브 가구 6슬롯 픽셀 스프라이트 · 외곽선 #7A5540')
            else:
                bad('라이브 가구 스프라이트 이상: %s' % {k: st.get(k) for k in ('furnArts', 'faRender', 'allInk', 'furn')})
            if (not st['missing'] and st['hitArea'] == 1 and st['furniHit'] == 6 and st['paper'] and st['clipFloor']
                    and st['clipWall'] and st['clipRule'] == 'evenodd' and st['subpaths'] == 3):
                ok('라이브 방 SVG: url 참조 누락 0 · 벽/바닥 클립 · 창문 컷아웃(evenodd 3갈래) · 질감 · 히트(캐릭터1/가구6)')
            else:
                bad('라이브 방 SVG 이상: %s' % {k: st.get(k) for k in ('missing', 'hitArea', 'furniHit', 'paper', 'clipFloor', 'clipWall', 'clipRule', 'subpaths')})
            if st['rects'] == 7 and not st['overlap']:
                ok('라이브 히트 영역 7개 서로 겹침 0')
            else:
                bad('라이브 히트 영역 겹침: %s' % st.get('overlap'))
            own = [k for k, v in (st.get('pts') or {}).items() if not v]
            if not own:
                ok('라이브 히트 영역 중심 elementFromPoint → 7곳 모두 터치 영역 잡힘')
            else:
                bad('라이브 히트 영역 가로채기: %s' % own)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v180-live-default.png'))

        # 계절 6종 렌더 + 창문 컷아웃 + 캐릭터별 히트 박스
        cids = ['cat', 'rabbit', 'dog', 'fox', 'bear', 'cat']
        seen = {}
        shot_map = {'bg_forest': 'noah-daily-v180-room-forest.png', 'bg_beach': 'noah-daily-v180-room-beach.png',
                    'bg_xmas': 'noah-daily-v180-room-xmas.png', 'bg_sea': 'noah-daily-v180-room-sea.png',
                    'bg_autumn': 'noah-daily-v180-room-autumn.png', 'bg_cafe': 'noah-daily-v180-room-cafe.png'}
        for i, key in enumerate(SEASON):
            cid = cids[i]
            page.evaluate(SEED, [cid, THEME_ROOM[key], True])
            page.wait_for_timeout(300)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(520)
            r = page.evaluate(ROOM_STATE)
            seen[key] = r.get('bgHref', '')
            G = layout['geom'][key]
            lb = layout['charHits'][cid]
            tx = G['rug']['x'] - 100 * sc
            ty = G['feetY'] - 188 * sc
            exp = [tx + lb[0] * sc, ty + lb[1] * sc, (lb[2] - lb[0]) * sc, (lb[3] - lb[1]) * sc]
            box_ok = r.get('charBox') and all(abs(r['charBox'][j] - exp[j]) < 0.06 for j in range(4))
            ok_room = (r.get('ok') and r['bgHref'].endswith('assets/rooms/%s.webp' % key) and r['bgRender'] == 'pixelated'
                       and r['furniHit'] == 6 and not r['missing'] and r['clipRule'] == 'evenodd' and r['subpaths'] == 3
                       and r['charId'] == cid and box_ok and not r['overlap'])
            if ok_room:
                ok('라이브 %s 방: 배경 %s.webp · 가구 6 · 창문 컷아웃 · 캐릭터(%s) 히트 박스 일치 · 겹침 0' % (key[3:], key, cid))
            else:
                bad('라이브 %s 방 이상: %s (exp=%s)' % (key, {k: r.get(k) for k in ('bgHref', 'furniHit', 'missing', 'clipRule', 'subpaths', 'charId', 'charBox', 'overlap')}, [round(v, 2) for v in exp]))
            page.screenshot(path=os.path.join(OUT, shot_map[key]))
        if len(set(seen.values())) == 6:
            ok('라이브 계절 6종이 각각 다른 쿼터뷰 방 이미지를 렌더')
        else:
            bad('라이브 계절 배경 이미지 구분 안 됨: %s' % seen)

        # 6슬롯 + 캐릭터 터치 (기본 방)
        page.evaluate(SEED, ['cat', DEFAULT_ROOM, True])
        page.wait_for_timeout(300)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(500)
        pts = page.evaluate("""() => {
          const out = {};
          document.querySelectorAll('.room-stage .furni-hit__area, .room-stage .char-hit__area').forEach(a => {
            const r = a.getBoundingClientRect();
            const key = a.closest('.char-hit') ? 'char' : a.closest('.furni-hit').getAttribute('data-slot');
            out[key] = [r.left + r.width / 2, r.top + r.height / 2];
          });
          return out;
        }""")
        tap_bad = []
        for slot in ['light', 'decorA', 'bed', 'desk', 'chair', 'decorB', 'char']:
            page.mouse.click(pts[slot][0], pts[slot][1])
            page.wait_for_timeout(320)
            r = page.evaluate("""(slot) => {
              const b = document.querySelector('.room-bubble');
              const pool = slot === 'char' ? ND.PAT_LINES.char : ND.PAT_LINES[slot];
              return {ok: pool.indexOf(b.textContent) >= 0, text: b.textContent, xp: ND.App.getState().progress.xp};
            }""", slot)
            if not r['ok']:
                tap_bad.append('%s:%s' % (slot, r['text']))
            if slot == 'char' and r['xp'] != 305:
                tap_bad.append('char:xp=%s' % r['xp'])
        if not tap_bad:
            ok('라이브 터치: 가구 6슬롯 전용 대사 · 캐릭터 쓰다듬기(첫 +5 XP 300→305)')
        else:
            bad('라이브 터치 이상: %s' % tap_bad)

        # 상점 방 꾸미기 미리보기 (배경 9종 카드)
        page.click('[data-act="shop-open"]')
        page.wait_for_timeout(460)
        page.evaluate("""() => { ND.App.ui.shopGroup='room'; ND.App.ui.shopCat='background'; ND.App.ui.shopOwn='all'; ND.App.actions['shop-cat']({getAttribute: () => 'background'}); }""")
        page.wait_for_timeout(460)
        shop = page.evaluate("""() => {
          const bgs = Array.from(document.querySelectorAll('.shop-item image.room-bg'));
          return {cards: document.querySelectorAll('.shop-item').length, n: bgs.length,
                  hrefs: bgs.map(b => b.getAttribute('href') || '')};
        }""")
        if shop['cards'] == 9 and shop['n'] == 9 and len(set(shop['hrefs'])) == 9 and all('assets/rooms/bg_' in h for h in shop['hrefs']):
            ok('라이브 상점 「방 배경」 카드 9장 모두 각자의 쿼터뷰 배경 미리보기')
        else:
            bad('라이브 상점 배경 카드 이상: %s' % shop)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v180-shop-background.png'))
        page.click('.modal [data-act="modal-close"]')
        page.wait_for_timeout(220)

        # 넘침 (390 · 320)
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.wait_for_timeout(300)
            over_home = page.evaluate(CLIP_CHECK)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(340)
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
    print('라이브 1.8.0 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
