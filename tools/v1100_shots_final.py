#!/usr/bin/env python3
"""1.11.0 대표 스크린샷 (390 라이브 기준): 내 방 프리셋 3개 카드 · 내 코디 프리셋 3개 카드 · 방 프리셋 적용 직후
→ downloads/art/noah-daily-v1100-live-*.png

사용: python3 tools/v1100_shots_final.py [--base https://dth99280-kgh.github.io/noah-daily/]
"""
import argparse
import os

from playwright.sync_api import sync_playwright

BASE = 'https://dth99280-kgh.github.io/noah-daily/'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'downloads', 'art')
os.makedirs(OUT, exist_ok=True)

SEED = """(opts) => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname:'기헌', characterId: opts.cid || 'cat', characterName:'나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  ND.SHOP.forEach(it => { if (['hat','top','glasses','accessory','furniture','wallpaper','floor','background'].indexOf(it.cat) >= 0 &&
    st.inventory.owned.indexOf(it.id) < 0) st.inventory.owned.push(it.id); });
  ['hat','glasses','top','accessory'].forEach(k => { st.inventory.equipped[k] = (opts.eq || {})[k] || null; });
  Object.keys(opts.room || {}).forEach(k => { st.inventory.room[k] = opts.room[k]; });
  ND.App.ui.tab = 'character'; ND.App.ui.charTab = opts.tab || 'room';
  ND.App.ui.roomPresetName = ''; ND.App.ui.outfitPresetName = ''; ND.App.ui.setPreview = null;
  ND.Storage.save(st); ND.App.setState(st); window.__st = st;
}"""

ROOM_XMAS = {'background': 'bg_xmas', 'wallpaper': 'wp_snow', 'floor': 'fl_snow', 'light': 'fd_light_xmas',
             'decorA': 'fd_decor_wreath', 'bed': 'fd_bed_xmas', 'desk': 'fd_desk_xmas',
             'chair': 'fd_chair_cafe', 'decorB': 'fd_decor_tree'}
ROOM_CAFE = {'background': 'bg_cafe', 'wallpaper': 'wp_cafe', 'floor': 'fl_cafe', 'light': 'fd_light_candle',
             'decorA': 'fd_decor_menuboard', 'bed': 'fd_bed_cloud', 'desk': 'fd_desk_cafe',
             'chair': 'fd_chair_cafe', 'decorB': 'fd_decor_coffee'}
ROOM_NIGHT = {'background': 'bg_night', 'wallpaper': 'wp_stars', 'floor': 'fl_marble', 'light': 'fd_light_moon',
              'decorA': 'fd_decor_mobile', 'bed': 'fd_bed_star', 'desk': 'fd_desk_blossom',
              'chair': 'fd_chair_moon', 'decorB': 'fd_decor_rainbow'}
EQ_A = {'hat': 'ht_straw', 'glasses': 'gl_round', 'top': 'tp_knit', 'accessory': 'ac_scarf'}


def scroll_to(page, sel, off=64):
    page.evaluate("""([sel, off]) => { const el = document.querySelector(sel); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - off); }""", [sel, off])
    page.wait_for_timeout(200)


def set_room(page, room):
    page.evaluate("""(room) => { const st = ND.App.getState(); Object.keys(room).forEach(k => { st.inventory.room[k] = room[k]; }); ND.Storage.save(st); ND.App.setState(st); }""", room)
    page.wait_for_timeout(300)


def save_preset(page, scope, field, name):
    page.fill('[data-field="%s"]' % field, name)
    page.click('[data-form="%s"] button[type="submit"]' % scope)
    page.wait_for_timeout(440)


def clear_toasts(page):
    page.evaluate("() => { document.getElementById('toast-root').innerHTML = ''; }")
    page.wait_for_timeout(120)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default=BASE)
    args = ap.parse_args()
    base = args.base if args.base.endswith('/') else args.base + '/'
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        page.goto(base, wait_until='networkidle')
        page.wait_for_timeout(800)

        # ── 1. 내 방 프리셋 3개 카드 ──
        page.evaluate(SEED, {'cid': 'cat', 'eq': EQ_A, 'room': ROOM_XMAS, 'tab': 'room'})
        page.wait_for_timeout(420)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(520)
        save_preset(page, 'room-preset-save', 'roomPresetName', '크리스마스 방')
        set_room(page, ROOM_CAFE)
        save_preset(page, 'room-preset-save', 'roomPresetName', '카페 방')
        set_room(page, ROOM_NIGHT)
        save_preset(page, 'room-preset-save', 'roomPresetName', '')
        clear_toasts(page)
        scroll_to(page, '.preset-sec--room', 64)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1100-live-room-presets.png'))
        print('shot room-presets')

        # ── 2. 방 프리셋 적용 직후 (무대 + 토스트) ──
        page.evaluate("() => { window.scrollTo(0, 0); }")
        page.wait_for_timeout(180)
        page.evaluate("""() => { const c = Array.from(document.querySelectorAll('.preset-sec--room .preset-card')).find(x => x.querySelector('.set-card__name').textContent === '크리스마스 방'); c.querySelector('.set-card__actions [data-act="room-preset-apply"]').click(); }""")
        page.wait_for_timeout(420)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1100-live-room-preset-applied.png'))
        print('shot room-preset-applied')

        # ── 3. 내 코디 프리셋 3개 카드 ──
        page.evaluate(SEED, {'cid': 'cat', 'eq': EQ_A, 'room': ROOM_XMAS, 'tab': 'wear'})
        page.wait_for_timeout(420)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(520)
        save_preset(page, 'outfit-preset-save', 'outfitPresetName', '겨울 코디')
        page.click('.mini-item[data-act="wear-set"][data-id="ht_santa"]')
        page.wait_for_timeout(360)
        save_preset(page, 'outfit-preset-save', 'outfitPresetName', '산타 코디')
        page.click('.mini-item[data-act="wear-set"][data-id="ht_beanie"]'); page.wait_for_timeout(320)
        page.click('.mini-item[data-act="wear-set"][data-id="tp_hoodie"]'); page.wait_for_timeout(320)
        page.click('.mini-item[data-act="wear-set"][data-id="gl_heart"]'); page.wait_for_timeout(320)
        page.click('.mini-item[data-act="wear-clear"][data-slot="accessory"]'); page.wait_for_timeout(340)
        save_preset(page, 'outfit-preset-save', 'outfitPresetName', '')
        clear_toasts(page)
        scroll_to(page, '.preset-sec--outfit', 64)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1100-live-outfit-presets.png'))
        print('shot outfit-presets')
        b.close()
    print('shots →', OUT)


if __name__ == '__main__':
    main()
