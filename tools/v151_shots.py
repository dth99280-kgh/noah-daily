#!/usr/bin/env python3
"""1.5.1 화면 캡처: 파스텔 수채화 톤으로 통일한 방(기본·벚꽃·밤·크리스마스)·상점 가구 카드·방 세트 카드 (390px).
결과물은 저장소 바깥 downloads/art/noah-daily-v151-*.png 에 남깁니다."""
import functools
import http.server
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'downloads', 'art')
os.makedirs(OUT, exist_ok=True)

SEED = """([cid, room]) => {
  const L = ND.Logic;
  const st = ND.createState();
  st.onboarded = true;
  st.profile = {nickname:'기헌', characterId: cid, characterName: null};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  const t = L.todayKey();
  function task(id, title, cat, time, done, pri) {
    st.tasks.push({id:id, title:title, date:t, time:time, priority:pri||'normal', category:cat,
      memo:'', done:!!done, doneAt: done?t+'T09:00:00.000Z':null, notify:false,
      createdAt:t+'T08:00:00.000Z', updatedAt:t+'T09:00:00.000Z', repeat:null, seriesId:null, isSeries:false});
  }
  task('s1', '보고서 초안 마무리하기', 'work', '10:00', true, 'important');
  task('s2', '영단어 20개 외우기', 'self', '07:30', true);
  task('s3', '저녁 산책 30분', 'health', '19:00', false);
  task('s4', '장보기 목록 정리', 'home', null, false);
  ND.SHOP.filter(it => ['furniture','wallpaper','floor','background'].indexOf(it.cat) >= 0)
    .forEach(it => { if (st.inventory.owned.indexOf(it.id) < 0) st.inventory.owned.push(it.id); });
  if (room) Object.keys(room).forEach(k => { st.inventory.room[k] = room[k]; });
  ND.Storage.save(st); ND.App.setState(st); window.__st = st;
}"""

ROOMS = [
    ('room-default', 'cat', {'background': 'bg_room', 'wallpaper': 'wp_cream', 'floor': 'fl_wood',
                             'light': 'fd_light_basic', 'decorA': 'fd_decor_plant', 'bed': 'fd_bed_basic',
                             'desk': 'fd_desk_basic', 'chair': 'fd_chair_basic', 'decorB': 'fd_decor_bear'}),
    ('room-rabbit', 'rabbit', {'background': 'bg_room', 'wallpaper': 'wp_dots', 'floor': 'fl_wood',
                               'light': 'fd_light_star', 'decorA': 'fd_decor_frame', 'bed': 'fd_bed_cloud',
                               'desk': 'fd_desk_blossom', 'chair': 'fd_chair_ribbon', 'decorB': 'fd_decor_rainbow'}),
    ('room-blossom', 'cat', {'background': 'bg_blossom', 'wallpaper': 'wp_petal', 'floor': 'fl_grass',
                             'light': 'fd_light_basic', 'decorA': 'fd_decor_petal', 'bed': 'fd_bed_basic',
                             'desk': 'fd_desk_blossom', 'chair': 'fd_chair_ribbon', 'decorB': 'fd_decor_cherry'}),
    ('room-night', 'fox', {'background': 'bg_night', 'wallpaper': 'wp_stars', 'floor': 'fl_marble',
                           'light': 'fd_light_moon', 'decorA': 'fd_decor_mobile', 'bed': 'fd_bed_star',
                           'desk': 'fd_desk_basic', 'chair': 'fd_chair_moon', 'decorB': 'fd_decor_lamp'}),
    ('room-xmas', 'bear', {'background': 'bg_xmas', 'wallpaper': 'wp_snow', 'floor': 'fl_snow',
                           'light': 'fd_light_xmas', 'decorA': 'fd_decor_wreath', 'bed': 'fd_bed_xmas',
                           'desk': 'fd_desk_xmas', 'chair': 'fd_chair_cafe', 'decorB': 'fd_decor_tree'}),
]


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        page.goto(base + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(400)

        for name, cid, room in ROOMS:
            page.evaluate(SEED, [cid, room])
            page.wait_for_timeout(380)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(520)
            page.screenshot(path=os.path.join(OUT, 'noah-daily-v151-%s.png' % name))
            page.click('.nav-item[data-tab="home"]')
            page.wait_for_timeout(180)

        # 홈 (파스텔 캐릭터 + 새 방 톤은 캐릭터 탭)
        page.evaluate(SEED, ['cat', ROOMS[0][2]])
        page.wait_for_timeout(320)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v151-home-cat.png'))

        # 상점 가구 미리보기 카드
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(380)
        page.click('[data-act="shop-open"]')
        page.wait_for_timeout(520)
        page.evaluate("""() => { ND.App.ui.shopGroup='room'; ND.App.ui.shopCat='furniture'; ND.App.ui.shopOwn='all'; ND.App.ui.shopNewOnly=false; ND.App.actions['shop-cat']({getAttribute:()=> 'furniture'}); }""")
        page.wait_for_timeout(480)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v151-shop-furniture.png'))
        page.click('.modal [data-act="modal-close"]')
        page.wait_for_timeout(260)

        # 방 테마 세트 카드 (스크롤)
        page.evaluate("""() => { const el = document.querySelector('.set-grid'); const head = document.querySelector('.room-card'); if (el) window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 12); }""")
        page.wait_for_timeout(420)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v151-room-sets.png'))
        b.close()
    httpd.shutdown()
    print('shots →', OUT)


if __name__ == '__main__':
    main()
