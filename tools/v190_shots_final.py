#!/usr/bin/env python3
"""1.9.0 대표 스크린샷 (390 라이브 기준): 모자·안경·상의 착용 모습 + 상점 의상 카드 → downloads/art/.

사용: python3 tools/v190_shots_final.py [--base https://dth99280-kgh.github.io/noah-daily/]
"""
import argparse
import os

from playwright.sync_api import sync_playwright

BASE = 'https://dth99280-kgh.github.io/noah-daily/'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'downloads', 'art')
os.makedirs(OUT, exist_ok=True)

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

# (파일 접미사, 캐릭터, 착용 조합)
SHOTS = [
    ('hat', 'rabbit', {'hat': 'ht_straw', 'glasses': None, 'top': 'tp_knit', 'accessory': 'ac_scarf'}),
    ('glasses', 'cat', {'hat': 'ht_ribbon', 'glasses': 'gl_round', 'top': 'tp_hoodie', 'accessory': None}),
    ('top', 'dog', {'hat': None, 'glasses': None, 'top': 'tp_cardigan', 'accessory': None}),
]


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
        page.wait_for_timeout(700)

        for suffix, cid, eq in SHOTS:
            page.evaluate(SEED, [cid, eq])
            page.wait_for_timeout(320)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(560)
            page.screenshot(path=os.path.join(OUT, 'noah-daily-v190-%s.png' % suffix))
            page.query_selector('.room-stage').screenshot(path=os.path.join(OUT, 'noah-daily-v190-%s-stage.png' % suffix))

        # 상점 의상(상의) 카드
        page.click('[data-act="shop-open"]')
        page.wait_for_timeout(460)
        chip = page.query_selector('.shop-cat[data-value="top"]')
        if chip:
            chip.click()
            page.wait_for_timeout(460)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v190-shop-top.png'))

        # 홈 히어로: 여우 + 왕관·하트 안경·후드티
        page.click('.modal [data-act="modal-close"]')
        page.wait_for_timeout(220)
        page.evaluate(SEED, ['fox', {'hat': 'ht_crown', 'glasses': 'gl_heart', 'top': 'tp_hoodie', 'accessory': 'ac_wings'}])
        page.wait_for_timeout(300)
        page.click('.nav-item[data-tab="home"]')
        page.wait_for_timeout(560)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v190-home.png'))
        b.close()
    print('shots →', OUT)


if __name__ == '__main__':
    main()
