#!/usr/bin/env python3
"""NOAH Daily 1.10.0 라이브(GitHub Pages) 검증:
버전 1.10.0 · sw 캐시 noah-daily-v1.10.0-1 · 앱 셸·문서·자산 HTTP 200 ·
내 방 프리셋 저장(썸네일 12장 로드·현재 캐릭터/코디 포함)·빈 이름·원탭 적용(무대 반영)·덮어쓰기·삭제(확인 모달) ·
미보유 아이템 방어(1개 미보유 → 보유분만 + 토스트) · 새로고침 유지 ·
내 코디 프리셋 저장(초상 썸네일 cat/* 로드)·원탭 적용(캐릭터 유지) · 3/3 입력칸 안내 전환 ·
구버전 세이브 마이그레이션(Kit validate) · 390/320 넘침 0 · 콘솔·페이지·요청 오류 0.
"""
import json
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
          'dist/noah-daily.html', 'docs/v1.10.0.md', 'docs/v1.9.1.md', 'docs/v1.9.0.md'] + \
         ['assets/characters/%s.webp' % cid for cid in IDS] + \
         ['assets/rooms/%s.webp' % r for r in ROOMS9] + \
         ['assets/furniture/%s.webp' % a for a in FURN_ARTS] + \
         ['assets/wearables/%s.webp' % a for a in WEAR_ARTS] + \
         ['assets/wearables/%s.webp' % p for p in PERCHAR]

ROOM_XMAS = {'background': 'bg_xmas', 'wallpaper': 'wp_snow', 'floor': 'fl_snow', 'light': 'fd_light_xmas',
             'decorA': 'fd_decor_wreath', 'bed': 'fd_bed_xmas', 'desk': 'fd_desk_xmas',
             'chair': 'fd_chair_cafe', 'decorB': 'fd_decor_tree'}
ROOM_CAFE = {'background': 'bg_cafe', 'wallpaper': 'wp_cafe', 'floor': 'fl_cafe', 'light': 'fd_light_candle',
             'decorA': 'fd_decor_menuboard', 'bed': 'fd_bed_cloud', 'desk': 'fd_desk_cafe',
             'chair': 'fd_chair_cafe', 'decorB': 'fd_decor_coffee'}
EQ_A = {'hat': 'ht_straw', 'glasses': 'gl_round', 'top': 'tp_knit', 'accessory': 'ac_scarf'}
EQ_B = {'hat': 'ht_santa', 'glasses': 'gl_snow', 'top': 'tp_santacoat', 'accessory': 'ac_bell'}
XMAS_FURN_ARTS = ['lightXmas', 'decorWreath', 'bedXmas', 'deskXmas', 'chairCafe', 'decorTree']
EQ_ARTS = ['straw', 'round', 'knit', 'scarf']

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
  (opts.unown || []).forEach(id => { st.inventory.owned = st.inventory.owned.filter(x => x !== id); });
  const eq = opts.eq || {};
  ['hat','glasses','top','accessory'].forEach(k => { st.inventory.equipped[k] = eq[k] || null; });
  const room = opts.room || {};
  Object.keys(room).forEach(k => { st.inventory.room[k] = room[k]; });
  ND.App.ui.tab = 'character';
  ND.App.ui.charTab = opts.tab || 'room';
  ND.App.ui.roomPresetName = ''; ND.App.ui.outfitPresetName = ''; ND.App.ui.setPreview = null;
  ND.Storage.save(st); ND.App.setState(st); window.__st = st;
}"""

CLIP_CHECK = """() => {
  const vw = window.innerWidth;
  const res = {sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, over: [], cards: []};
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
  document.querySelectorAll('.preset-card').forEach(c => {
    const r = c.getBoundingClientRect();
    if (r.right > vw + 1 || c.scrollWidth > c.clientWidth + 1) res.cards.push((c.querySelector('.set-card__name') || {}).textContent);
  });
  return res;
}"""

MIGRATE_JS = """() => {
  const st = ND.createState(); st.onboarded = true;
  const raw = JSON.parse(JSON.stringify(st));
  delete raw.roomPresets; delete raw.outfitPresets;
  const v = ND.Storage.validate(raw);
  return { ok: v.ok, errors: v.errors.length, warnings: v.warnings.length,
           rp: Array.isArray(v.state.roomPresets) ? v.state.roomPresets.length : -1,
           op: Array.isArray(v.state.outfitPresets) ? v.state.outfitPresets.length : -1 };
}"""

checks, issues = [], []


def ok(m):
    checks.append(m)
    print('  ✓', m)


def bad(m):
    issues.append(m)
    print('  ✗', m)


def last_toast(page):
    return page.evaluate("() => { const t = document.querySelectorAll('#toast-root .toast__text'); return t.length ? t[t.length - 1].textContent : ''; }")


def clear_toasts(page):
    page.evaluate("() => { const r = document.getElementById('toast-root'); if (r) r.innerHTML = ''; }")


def card_click(page, scope, name, act):
    page.evaluate("""([scope, name, act]) => {
      const cards = Array.from(document.querySelectorAll(scope + ' .preset-card'));
      const c = cards.find(x => x.querySelector('.set-card__name').textContent === name);
      if (!c) throw new Error('no card: ' + name);
      const btns = Array.from(c.querySelectorAll('[data-act="' + act + '"]'));
      btns[btns.length - 1].click();
    }""", [scope, name, act])


def main():
    print('· 에셋 HTTP 상태 (%d개 = 기본 19 + 캐릭터 5 + 방 9 + 가구 %d + 공용 착용 %d + perchar %d)' % (
        len(ASSETS), len(FURN_ARTS), len(WEAR_ARTS), len(PERCHAR)))
    http_bad = []
    for path in ASSETS:
        url = BASE + path + ('?ts=1100' if path.startswith('assets/') else '')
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
        ok('라이브 에셋 %d경로 모두 HTTP 200 (docs/v1.10.0.md·perchar 195·공용 39 포함)' % len(ASSETS))

    with urllib.request.urlopen(BASE + 'sw.js?ts=1100', timeout=25) as r:
        sw_txt = r.read().decode('utf-8', 'replace')
    if 'noah-daily-v1.10.0-1' in sw_txt:
        ok('라이브 sw.js 캐시 noah-daily-v1.10.0-1')
    else:
        bad('라이브 sw.js 캐시가 1.10.0이 아닙니다')
    need_sw = ['./js/app.js', './js/logic.js', './js/storage.js', './js/characters.js', './js/data.js', './css/style.css', './index.html']
    miss_sw = [p for p in need_sw if p not in sw_txt]
    if not miss_sw:
        ok('라이브 sw.js 캐시 목록에 앱 셸 7파일 포함')
    else:
        bad('라이브 sw.js 목록 누락: %s' % miss_sw)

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
        if ver == '1.10.0':
            ok('라이브 버전 1.10.0')
        else:
            bad('라이브 버전 이상: %s' % ver)

        mig = page.evaluate(MIGRATE_JS)
        if mig['ok'] and mig['errors'] == 0 and mig['warnings'] == 0 and mig['rp'] == 0 and mig['op'] == 0:
            ok('라이브 코드: 구버전 세이브(프리셋 필드 없음) → 경고 없이 빈 배열 자동 마이그레이션')
        else:
            bad('라이브 마이그레이션 이상: %s' % mig)

        # ── 내 방 프리셋 ──
        page.evaluate(SEED, {'cid': 'cat', 'eq': EQ_A, 'room': ROOM_XMAS, 'tab': 'room'})
        page.wait_for_timeout(420)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(520)
        sec = page.evaluate("""() => { const s = document.querySelector('.preset-sec--room');
          if (!s) return null;
          return { h2: s.querySelector('h2').textContent, count: s.querySelector('.section-head .muted').textContent.trim(),
                   empty: !!s.querySelector('.preset-empty'), ph: s.querySelector('.preset-save__input').placeholder,
                   btn: s.querySelector('button[type="submit"]').textContent.trim(), cards: s.querySelectorAll('.preset-card').length }; }""")
        if sec and sec['h2'] == '내 방 프리셋' and sec['count'] == '0/3 저장' and sec['empty'] and '내 방 1' in sec['ph'] and sec['cards'] == 0:
            ok('라이브 캐릭터 탭: 「내 방 프리셋」 섹션(0/3 · 빈 상태 · 입력칸 · 지금 방 저장)')
        else:
            bad('라이브 방 프리셋 섹션 이상: %s' % sec)

        clear_toasts(page)
        page.fill('[data-field="roomPresetName"]', '크리스마스 방')
        page.click('[data-form="room-preset-save"] button[type="submit"]')
        page.wait_for_timeout(520)
        t1 = last_toast(page)
        prev = page.evaluate("""async () => {
          const cards = Array.from(document.querySelectorAll('.preset-sec--room .preset-card'));
          const c = cards.find(x => x.querySelector('.set-card__name').textContent === '크리스마스 방');
          if (!c) return { ok: false, cards: cards.length };
          const svg = c.querySelector('svg.room-svg');
          const imgs = svg ? Array.from(svg.querySelectorAll('image')) : [];
          const hrefs = imgs.map(i => i.getAttribute('href') || '');
          const loaded = await Promise.all(hrefs.map(h => new Promise(res => { const im = new Image(); im.onload = () => res(im.naturalWidth > 0); im.onerror = () => res(false); im.src = h; })));
          return { ok: true, n: imgs.length, loaded: loaded.every(Boolean),
                   bg: (svg.querySelector('image.room-bg') || {}).getAttribute ? svg.querySelector('image.room-bg').getAttribute('href') : '',
                   furn: Array.from(svg.querySelectorAll('image.furn-art')).map(i => (i.getAttribute('href') || '').split('/').pop()),
                   char: (svg.querySelector('image.char-art') || {}).getAttribute ? svg.querySelector('image.char-art').getAttribute('href') : '',
                   wear: Array.from(svg.querySelectorAll('image.wear-art')).map(i => (i.getAttribute('href') || '').split('/').slice(-2).join('/')),
                   px: imgs.every(i => getComputedStyle(i).imageRendering === 'pixelated'),
                   meta: c.querySelector('.set-card__meta').textContent, active: c.classList.contains('is-active') };
        }""")
        want_furn = sorted(a + '.webp' for a in XMAS_FURN_ARTS)
        if (prev.get('ok') and prev['n'] == 12 and prev['loaded'] and prev['px'] and prev['bg'].endswith('assets/rooms/bg_xmas.webp')
                and sorted(prev['furn']) == want_furn and prev['char'].endswith('assets/characters/cat.webp')
                and len(prev['wear']) == 4 and all(any(w.endswith('cat/%s.webp' % a) for w in prev['wear']) for a in EQ_ARTS)
                and prev['meta'] == '지금 이 방' and prev['active'] and '크리스마스 방' in t1 and '저장했어요' in t1):
            ok('라이브 방 프리셋 저장: 썸네일 12장(bg_xmas·가구 6·고양이·착용 4) 로드 · pixelated · 「지금 이 방」 · 토스트')
        else:
            bad('라이브 방 프리셋 저장 이상: %s / %s' % (prev, t1))

        # 방을 카페로 바꾸고 「크리스마스 방」 원탭 적용
        page.evaluate("""(room) => { const st = ND.App.getState(); Object.keys(room).forEach(k => { st.inventory.room[k] = room[k]; }); ND.Storage.save(st); ND.App.setState(st); }""", ROOM_CAFE)
        page.wait_for_timeout(380)
        clear_toasts(page)
        card_click(page, '.preset-sec--room', '크리스마스 방', 'room-preset-apply')
        page.wait_for_timeout(520)
        t2 = last_toast(page)
        applied = page.evaluate("""() => { const st = ND.App.getState(); const bg = document.querySelector('.room-stage .room-bg');
          const c = Array.from(document.querySelectorAll('.preset-sec--room .preset-card')).find(x => x.querySelector('.set-card__name').textContent === '크리스마스 방');
          return { room: st.inventory.room, stage: bg ? bg.getAttribute('href') : '', meta: c ? c.querySelector('.set-card__meta').textContent : '' }; }""")
        if applied['room'] == ROOM_XMAS and applied['stage'].endswith('assets/rooms/bg_xmas.webp') and applied['meta'] == '지금 이 방' and '불러왔어요' in t2:
            ok('라이브 방 프리셋 원탭 적용 → 9슬롯 즉시 반영(무대 배경 bg_xmas) · 「지금 이 방」 · 토스트')
        else:
            bad('라이브 방 프리셋 적용 이상: %s / %s' % (applied, t2))

        # 빈 이름 저장 → 내 방 1 → 삭제 확인 모달 → 목록 복귀
        clear_toasts(page)
        page.click('[data-form="room-preset-save"] button[type="submit"]')
        page.wait_for_timeout(480)
        t3 = last_toast(page)
        names3 = page.evaluate("() => ND.App.getState().roomPresets.map(p => p.name)")
        if names3 == ['크리스마스 방', '내 방 1'] and '내 방 1' in t3:
            ok('라이브 빈 이름 저장 → 「내 방 1」 자동 이름')
        else:
            bad('라이브 빈 이름 저장 이상: %s / %s' % (names3, t3))
        page.fill('[data-field="roomPresetName"]', '임시')
        page.click('[data-form="room-preset-save"] button[type="submit"]')
        page.wait_for_timeout(460)
        page.fill('[data-field="roomPresetName"]', '네 번째')
        page.click('[data-form="room-preset-save"] button[type="submit"]')
        page.wait_for_timeout(460)
        t4 = last_toast(page)
        n4 = page.evaluate("() => ND.App.getState().roomPresets.length")
        ph4 = page.evaluate("() => document.querySelector('[data-field=\"roomPresetName\"]').placeholder")
        if n4 == 3 and '최대 3개' in t4 and ph4 == '이름 (같으면 덮어쓰기)':
            ok('라이브 3/3 가득 참: 초과 저장 거부 토스트 · 입력칸 안내 「이름 (같으면 덮어쓰기)」')
        else:
            bad('라이브 3개 제한 이상: n=%s toast=%s ph=%s' % (n4, t4, ph4))

        card_click(page, '.preset-sec--room', '내 방 1', 'room-preset-delete')
        page.wait_for_timeout(380)
        mtitle = page.evaluate("() => { const m = document.querySelector('.modal'); return m ? (m.querySelector('#modal-title') || {}).textContent : ''; }")
        page.click('.modal [data-act="confirm-ok"]')
        page.wait_for_timeout(480)
        n5 = page.evaluate("() => ND.App.getState().roomPresets.length")
        if '내 방 1' in mtitle and '지울까요' in mtitle and n5 == 2:
            ok('라이브 방 프리셋 삭제: 확인 모달 「내 방 1」 프리셋을 지울까요? → 확인 후 2개')
        else:
            bad('라이브 방 프리셋 삭제 이상: modal=%s n=%s' % (mtitle, n5))

        # 미보유 아이템 방어 (백업 복원 시나리오)
        page.evaluate("""([room]) => { const st = ND.App.getState(); const raw = JSON.parse(JSON.stringify(st));
          raw.inventory.room = Object.assign({}, room); raw.inventory.room.bed = 'fd_bed_basic';
          raw.inventory.owned = raw.inventory.owned.filter(x => x !== 'fd_bed_cloud');
          raw.roomPresets = [{ id: 'rp_miss', name: '구름 방', room: Object.assign({}, room, { bed: 'fd_bed_cloud' }) }];
          const v = ND.Storage.validate(raw); ND.Storage.save(v.state); ND.App.setState(v.state); }""", [ROOM_XMAS])
        page.wait_for_timeout(460)
        meta_m = page.evaluate("() => { const c = document.querySelector('.preset-sec--room .preset-card'); return c ? c.querySelector('.set-card__meta').textContent : ''; }")
        clear_toasts(page)
        card_click(page, '.preset-sec--room', '구름 방', 'room-preset-apply')
        page.wait_for_timeout(480)
        t6 = last_toast(page)
        rm6 = page.evaluate("() => ND.App.getState().inventory.room")
        if meta_m == '1개 미보유' and rm6['bed'] == 'fd_bed_basic' and rm6['background'] == 'bg_xmas' and '구름 침대' in t6 and '빼고 적용' in t6:
            ok('라이브 미보유 아이템 섞인 방 프리셋: 「1개 미보유」 · 보유분만 적용(침대 기존 유지) · 빼고 적용 토스트')
        else:
            bad('라이브 미보유 방어 이상: meta=%s room=%s toast=%s' % (meta_m, rm6, t6))

        # 새로고침 유지
        page.reload(wait_until='networkidle')
        page.wait_for_timeout(560)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(520)
        names_r = page.evaluate("() => ND.App.getState().roomPresets.map(p => p.name)")
        if names_r == ['구름 방']:
            ok('라이브 새로고침 후에도 방 프리셋 유지 — 「구름 방」')
        else:
            bad('라이브 새로고침 유지 이상: %s' % names_r)

        # ── 내 코디 프리셋 ──
        page.evaluate(SEED, {'cid': 'cat', 'eq': EQ_A, 'room': ROOM_XMAS, 'tab': 'wear'})
        page.wait_for_timeout(420)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(520)
        osec = page.evaluate("""() => { const s = document.querySelector('.preset-sec--outfit');
          if (!s) return null;
          return { h2: s.querySelector('h2').textContent, count: s.querySelector('.section-head .muted').textContent.trim(),
                   empty: !!s.querySelector('.preset-empty'), ph: s.querySelector('.preset-save__input').placeholder,
                   wardrobe: document.querySelectorAll('.wardrobe-row').length }; }""")
        if osec and osec['h2'] == '내 코디 프리셋' and osec['count'] == '0/3 저장' and osec['empty'] and '내 코디 1' in osec['ph'] and osec['wardrobe'] == 4:
            ok('라이브 옷장 탭: 「내 코디 프리셋」 섹션(0/3 · 빈 상태 · 입력칸 · 지금 코디 저장) · 옷장 4행 유지')
        else:
            bad('라이브 코디 프리셋 섹션 이상: %s' % osec)

        clear_toasts(page)
        page.fill('[data-field="outfitPresetName"]', '겨울 코디')
        page.click('[data-form="outfit-preset-save"] button[type="submit"]')
        page.wait_for_timeout(520)
        ot1 = last_toast(page)
        oprev = page.evaluate("""async () => {
          const c = document.querySelector('.preset-sec--outfit .preset-card');
          if (!c) return { ok: false };
          const svg = c.querySelector('svg.portrait-svg');
          const imgs = svg ? Array.from(svg.querySelectorAll('image')) : [];
          const hrefs = imgs.map(i => i.getAttribute('href') || '');
          const loaded = await Promise.all(hrefs.map(h => new Promise(res => { const im = new Image(); im.onload = () => res(im.naturalWidth === 800); im.onerror = () => res(false); im.src = h; })));
          return { ok: true, n: imgs.length, loaded: loaded.every(Boolean),
                   char: (svg.querySelector('image.char-art') || {}).getAttribute ? svg.querySelector('image.char-art').getAttribute('href') : '',
                   wear: Array.from(svg.querySelectorAll('image.wear-art')).map(i => (i.getAttribute('href') || '').split('/').slice(-2).join('/')),
                   vb: svg.getAttribute('viewBox') || '', meta: c.querySelector('.set-card__meta').textContent,
                   px: imgs.every(i => getComputedStyle(i).imageRendering === 'pixelated') };
        }""")
        if (oprev.get('ok') and oprev['n'] == 5 and oprev['loaded'] and oprev['px'] and oprev['vb'] == '0 -4 200 210'
                and oprev['char'].endswith('assets/characters/cat.webp') and len(oprev['wear']) == 4
                and all(any(w.endswith('cat/%s.webp' % a) for w in oprev['wear']) for a in EQ_ARTS)
                and oprev['meta'] == '지금 이 코디' and '겨울 코디' in ot1):
            ok('라이브 코디 프리셋 저장: 초상 썸네일(고양이 + cat/* 4종) 로드 800×800 · pixelated · 「지금 이 코디」')
        else:
            bad('라이브 코디 프리셋 저장 이상: %s / %s' % (oprev, ot1))

        # 옷장에서 바꾼 뒤 원탭 적용 → 복원 · 캐릭터 유지
        page.click('.mini-item[data-act="wear-clear"][data-slot="hat"]')
        page.wait_for_timeout(320)
        page.click('.mini-item[data-act="wear-set"][data-id="ht_santa"]')
        page.wait_for_timeout(360)
        clear_toasts(page)
        card_click(page, '.preset-sec--outfit', '겨울 코디', 'outfit-preset-apply')
        page.wait_for_timeout(500)
        ot2 = last_toast(page)
        after = page.evaluate("() => { const st = ND.App.getState(); return { eq: st.inventory.equipped, cid: st.profile.characterId }; }")
        if after['eq'] == EQ_A and after['cid'] == 'cat' and '입었어요' in ot2:
            ok('라이브 코디 프리셋 원탭 적용 → 옷 4부위 복원 · 캐릭터(고양이) 유지 · 토스트')
        else:
            bad('라이브 코디 프리셋 적용 이상: %s / %s' % (after, ot2))

        # 미보유 코디 방어
        page.evaluate("""([eqA]) => { const st = ND.App.getState(); const raw = JSON.parse(JSON.stringify(st));
          ['hat','glasses','top','accessory'].forEach(k => { raw.inventory.equipped[k] = eqA[k]; });
          raw.inventory.owned = raw.inventory.owned.filter(x => x !== 'ht_reindeer');
          raw.outfitPresets = [{ id: 'op_miss', name: '루돌프 코디', equipped: { hat: 'ht_reindeer', glasses: 'gl_round', top: 'tp_santacoat', accessory: 'ac_bell' } }];
          const v = ND.Storage.validate(raw); ND.Storage.save(v.state); ND.App.setState(v.state); }""", [EQ_A])
        page.wait_for_timeout(460)
        om = page.evaluate("() => { const c = document.querySelector('.preset-sec--outfit .preset-card'); return c ? c.querySelector('.set-card__meta').textContent : ''; }")
        clear_toasts(page)
        card_click(page, '.preset-sec--outfit', '루돌프 코디', 'outfit-preset-apply')
        page.wait_for_timeout(480)
        ot3 = last_toast(page)
        oe3 = page.evaluate("() => ND.App.getState().inventory.equipped")
        if om == '1개 미보유' and oe3['hat'] == 'ht_straw' and oe3['top'] == 'tp_santacoat' and oe3['accessory'] == 'ac_bell' and '루돌프 뿔' in ot3 and '빼고 입혔어요' in ot3:
            ok('라이브 미보유 아이템 섞인 코디 프리셋: 「1개 미보유」 · 보유분만 입히고 모자 기존 유지 · 빼고 입혔어요 토스트')
        else:
            bad('라이브 미보유 코디 방어 이상: meta=%s eq=%s toast=%s' % (om, oe3, ot3))

        # 넘침 (390 · 320)
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.evaluate(SEED, {'cid': 'bear', 'eq': EQ_B, 'room': ROOM_CAFE, 'tab': 'room'})
            page.wait_for_timeout(320)
            page.evaluate("""() => { const st = ND.App.getState(); const now = new Date().toISOString(); const L = ND.Logic;
              const lr = '아주아주아주아주아주아주아주긴방이름이에요'.slice(0, 20), lf = '아주아주아주아주아주아주아주긴코디이름이에요'.slice(0, 20);
              st.roomPresets = [{ id: 'r1', name: lr, room: L.roomPresetSnapshot(st), createdAt: now, updatedAt: now },
                                { id: 'r2', name: '짧은 방', room: L.roomPresetSnapshot(st), createdAt: now, updatedAt: now },
                                { id: 'r3', name: lr, room: L.roomPresetSnapshot(st), createdAt: now, updatedAt: now }];
              st.outfitPresets = [{ id: 'o1', name: lf, equipped: L.outfitPresetSnapshot(st), createdAt: now, updatedAt: now },
                                  { id: 'o2', name: '짧은 코디', equipped: L.outfitPresetSnapshot(st), createdAt: now, updatedAt: now },
                                  { id: 'o3', name: lf, equipped: L.outfitPresetSnapshot(st), createdAt: now, updatedAt: now }];
              ND.App.ui.charTab = 'room'; ND.App.setState(st); }""")
            page.wait_for_timeout(420)
            over_room = page.evaluate(CLIP_CHECK)
            page.click('[data-act="char-tab"][data-tab="wear"]')
            page.wait_for_timeout(440)
            over_wear = page.evaluate(CLIP_CHECK)
            bads = over_room['over'] + over_wear['over'] + over_room['cards'] + over_wear['cards']
            if over_room['sw'] <= over_room['cw'] + 1 and over_wear['sw'] <= over_wear['cw'] + 1 and not bads:
                ok('라이브 %d×%d 넘침 0 (방 꾸미기·프리셋 3개 + 옷장·코디 프리셋 3개 · 20자 긴 이름 섞음)' % (w, h))
            else:
                bad('라이브 %d×%d 넘침 %s' % (w, h, bads[:4]))
        page.set_viewport_size({'width': 390, 'height': 844})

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
    print('라이브 1.10.0 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
