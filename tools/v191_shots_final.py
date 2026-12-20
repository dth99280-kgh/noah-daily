#!/usr/bin/env python3
"""1.9.1 대표 스크린샷 (390 라이브 기준): 토끼 홈 히어로(밀짚모자·동글 안경) · 토끼 방 밀짚모자 ·
고양이 동글 안경 · 곰 산타 모자 꼭지 · 여우 홈 히어로 → downloads/art/noah-daily-v191-live-*.png

사용: python3 tools/v191_shots_final.py [--base https://dth99280-kgh.github.io/noah-daily/]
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

# (접미사, 탭, 캐릭터, 착용 조합, 방 사진도 찍을지)
SHOTS = [
    ('rabbit-home', 'home', 'rabbit', {'hat': 'ht_straw', 'glasses': 'gl_round', 'top': 'tp_knit', 'accessory': 'ac_scarf'}, False),
    ('rabbit-hat', 'character', 'rabbit', {'hat': 'ht_straw', 'glasses': None, 'top': 'tp_knit', 'accessory': 'ac_scarf'}, True),
    ('cat-glasses', 'character', 'cat', {'hat': 'ht_ribbon', 'glasses': 'gl_round', 'top': 'tp_hoodie', 'accessory': None}, True),
    ('bear-santa', 'home', 'bear', {'hat': 'ht_santa', 'glasses': 'gl_round', 'top': 'tp_santacoat', 'accessory': None}, False),
    ('fox-home', 'home', 'fox', {'hat': 'ht_crown', 'glasses': 'gl_heart', 'top': 'tp_hoodie', 'accessory': 'ac_wings'}, False),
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

        for suffix, tab, cid, eq, stage in SHOTS:
            page.evaluate(SEED, [cid, eq])
            page.wait_for_timeout(320)
            page.click('.nav-item[data-tab="%s"]' % tab)
            page.wait_for_timeout(600)
            page.screenshot(path=os.path.join(OUT, 'noah-daily-v191-live-%s.png' % suffix))
            if stage:
                page.query_selector('.room-stage').screenshot(
                    path=os.path.join(OUT, 'noah-daily-v191-live-%s-stage.png' % suffix))
            print('shot', suffix)
        b.close()
    print('shots →', OUT)


if __name__ == '__main__':
    main()
