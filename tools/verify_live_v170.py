#!/usr/bin/env python3
"""NOAH Daily 1.7.0 라이브(GitHub Pages) 검증: 버전·방 배경/가구 스프라이트 HTTP 200·
쿼터뷰 픽셀 방 렌더·배경 3종·벽지/바닥 클립·히트 박스 비겹침·가구/캐릭터 터치·상점 미리보기·넘침·콘솔 오류."""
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
ROOMS = ['bg_room', 'bg_blossom', 'bg_night']
data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
FURN_ARTS = sorted(set(re.findall(r"cat: 'furniture'[^}]*art: '([a-zA-Z]+)'", data)))
ASSETS = ['', 'index.html', 'manifest.json', 'sw.js', 'css/style.css', 'js/data.js', 'js/storage.js',
          'js/logic.js', 'js/characters.js', 'js/sharecard.js', 'js/sound.js', 'js/app.js',
          'icons/icon-192.png', 'icons/icon-512.png', 'icons/icon-180.png',
          'dist/noah-daily.html', 'docs/v1.7.0.md', 'docs/v1.6.0.md'] + \
         ['assets/characters/%s.webp' % cid for cid in IDS] + \
         ['assets/rooms/%s.webp' % r for r in ROOMS] + \
         ['assets/furniture/%s.webp' % a for a in FURN_ARTS]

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
BLOSSOM_ROOM = {'background': 'bg_blossom', 'wallpaper': 'wp_petal', 'floor': 'fl_grass',
                'light': 'fd_light_basic', 'decorA': 'fd_decor_petal', 'bed': 'fd_bed_basic',
                'desk': 'fd_desk_blossom', 'chair': 'fd_chair_ribbon', 'decorB': 'fd_decor_cherry'}
NIGHT_ROOM = {'background': 'bg_night', 'wallpaper': 'wp_stars', 'floor': 'fl_marble',
              'light': 'fd_light_moon', 'decorA': 'fd_decor_mobile', 'bed': 'fd_bed_star',
              'desk': 'fd_desk_sky', 'chair': 'fd_chair_moon', 'decorB': 'fd_decor_lamp'}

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
    const hit = el && el.closest('[data-act]');
    pts[key] = hit ? hit.getAttribute('data-act') : '';
  });
  return {
    ok: true, missing: Array.from(refs).filter(id => !ids.has(id)),
    furn: furn.length, allInk: furn.length > 0 && furn.every(g => g.getAttribute('stroke') === '#7A5540'),
    bgHref: bg ? (bg.getAttribute('href') || '') : '', bgRender: bg ? getComputedStyle(bg).imageRendering : '',
    furnArts: fa.length, faRender: fa.length > 0 && fa.every(i => getComputedStyle(i).imageRendering === 'pixelated'),
    charArt: !!img, charHref: img ? (img.getAttribute('href') || '') : '',
    rendering: img ? getComputedStyle(img).imageRendering : '',
    hitArea: svg.querySelectorAll('.char-hit__area').length,
    furniHit: svg.querySelectorAll('.furni-hit').length,
    overlap: overlap, pts: pts, rects: rects.length,
    paper: /_paper\\)/.test(str), clipFloor: /_flclip"/.test(str), clipWall: /_wpclip"/.test(str)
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
                status, ctype = r.status, r.headers.get('content-type', '')
            if status == 200 and body:
                if path.endswith('.webp') or path.endswith('.html') or path == 'sw.js' or path == '' or path.endswith('.json'):
                    ok('%s 200 (%0.1fKB)' % (path or '/', len(body) / 1024))
            else:
                http_bad.append('%s:%s' % (path, status))
        except Exception as e:
            http_bad.append('%s:%s' % (path, e))
    if http_bad:
        bad('HTTP 실패: %s' % ' / '.join(http_bad[:6]))
    else:
        ok('라이브 에셋 %d경로 모두 HTTP 200 (캐릭터 5 · 방 3 · 가구 %d · 문서 2)' % (len(ASSETS), len(FURN_ARTS)))

    with urllib.request.urlopen(BASE + 'sw.js?ts=170', timeout=25) as r:
        sw_txt = r.read().decode('utf-8', 'replace')
    if 'noah-daily-v1.7.0-1' in sw_txt:
        ok('라이브 sw.js 캐시 noah-daily-v1.7.0-1')
    else:
        bad('라이브 sw.js 캐시가 1.7.0이 아닙니다')
    miss_sw = [r_ for r_ in ROOMS if ('./assets/rooms/%s.webp' % r_) not in sw_txt] + \
              ['furniture/%s.webp' % a for a in FURN_ARTS if ('./assets/furniture/%s.webp' % a) not in sw_txt]
    if not miss_sw:
        ok('라이브 sw.js 캐시 목록에 방 3종·가구 %d종 포함' % len(FURN_ARTS))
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
        if ver == '1.7.0':
            ok('라이브 버전 1.7.0')
        else:
            bad('라이브 버전 이상: %s' % ver)

        # 기본 방 (고양이) — 쿼터뷰 픽셀 방 렌더·구조·히트 박스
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
                ok('라이브 기본 방: 픽셀 배경 bg_room.webp · image-rendering=pixelated')
            else:
                bad('라이브 방 배경 이상: %s / %s' % (st['bgHref'], st['bgRender']))
            if st['furnArts'] == 6 and st['faRender'] and st['allInk'] and st['furn'] == 6:
                ok('라이브 가구 6슬롯 픽셀 스프라이트 6개(pixelated) · 외곽선 #7A5540')
            else:
                bad('라이브 가구 스프라이트 이상: %s' % {k: st.get(k) for k in ('furnArts', 'faRender', 'allInk', 'furn')})
            if st['charArt'] and st['charHref'].endswith('cat.webp') and st['rendering'] == 'pixelated':
                ok('라이브 픽셀 캐릭터 로드 + pixelated')
            else:
                bad('라이브 캐릭터 렌더 이상: %s / %s' % (st['charHref'], st['rendering']))
            if not st['missing'] and st['hitArea'] == 1 and st['furniHit'] == 6 and st['paper'] and st['clipFloor'] and st['clipWall']:
                ok('라이브 방 SVG: url 참조 누락 0 · 클립(벽/바닥) · 질감 · 히트(캐릭터1/가구6)')
            else:
                bad('라이브 방 SVG 이상: %s' % {k: st.get(k) for k in ('missing', 'hitArea', 'furniHit', 'paper', 'clipFloor', 'clipWall')})
            if st['rects'] == 7 and not st['overlap']:
                ok('라이브 히트 영역 7개 서로 겹침 0')
            else:
                bad('라이브 히트 영역 겹침: %s' % st.get('overlap'))
            own = [k for k, v in (st.get('pts') or {}).items() if not v]
            if not own:
                ok('라이브 히트 영역 중심 elementFromPoint → 7곳 모두 터치 영역 잡힘')
            else:
                bad('라이브 히트 영역 가로채기: %s' % own)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v170-live-room.png'))

        # 배경 3종
        seen = {}
        for label, cid, room, shot in (('벚꽃', 'cat', BLOSSOM_ROOM, 'noah-daily-v170-live-blossom.png'),
                                       ('별밤', 'fox', NIGHT_ROOM, 'noah-daily-v170-live-night.png')):
            page.evaluate(SEED, [cid, room, True])
            page.wait_for_timeout(300)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(520)
            r = page.evaluate(ROOM_STATE)
            key = room['background']
            seen[key] = r.get('bgHref', '')
            if r.get('ok') and r['bgHref'].endswith('assets/rooms/%s.webp' % key) and r['furniHit'] == 6 and not r['missing']:
                ok('라이브 %s 방: 배경 %s.webp · 가구 6 · 참조 누락 0' % (label, key))
            else:
                bad('라이브 %s 방 이상: %s' % (label, {k: r.get(k) for k in ('bgHref', 'furniHit', 'missing')} if r else r))
            page.screenshot(path=os.path.join(OUT, shot))

        # 6슬롯 + 캐릭터 터치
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

        # 상점 방 꾸미기 미리보기 (가구 픽셀 스프라이트)
        page.click('[data-act="shop-open"]')
        page.wait_for_timeout(460)
        page.evaluate("""() => { ND.App.ui.shopGroup='room'; ND.App.ui.shopCat='furniture'; ND.App.ui.shopOwn='all'; ND.App.actions['shop-cat']({getAttribute: () => 'furniture'}); }""")
        page.wait_for_timeout(460)
        shop = page.evaluate("""() => {
          const arts = Array.from(document.querySelectorAll('.shop-item image.furn-art'));
          return {cards: document.querySelectorAll('.shop-item').length, n: arts.length,
                  pixel: arts.length > 0 && arts.every(a => getComputedStyle(a).imageRendering === 'pixelated'),
                  webp: arts.every(a => (a.getAttribute('href') || '').indexOf('.webp') >= 0)};
        }""")
        if shop['cards'] >= 10 and shop['n'] == shop['cards'] and shop['pixel'] and shop['webp']:
            ok('라이브 상점 가구 카드 %d장 모두 픽셀 스프라이트' % shop['cards'])
        else:
            bad('라이브 상점 미리보기 이상: %s' % shop)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v170-live-shop.png'))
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
    print('라이브 1.7.0 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
