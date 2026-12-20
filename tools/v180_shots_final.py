#!/usr/bin/env python3
"""1.8.0 대표 스크린샷: 계절 쿼터뷰 픽셀 방(숲·크리스마스·여름 바다·카페)·상점 배경 카드·320px → downloads/art/."""
import functools
import http.server
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'downloads', 'art')
os.makedirs(OUT, exist_ok=True)

SEED = """(opts) => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname:'기헌', characterId: opts.cid || 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  const t = ND.Logic.todayKey();
  function task(id, title, cat, time, done, pri) {
    st.tasks.push({id:id, title:title, date:t, time:time, priority:pri||'normal', category:cat,
      memo:'', done:!!done, doneAt: done?t+'T09:00:00.000Z':null, notify:false,
      createdAt:t+'T08:00:00.000Z', updatedAt:t+'T09:00:00.000Z', repeat:null, seriesId:null, isSeries:false});
  }
  task('s1', '보고서 초안 마무리하기', 'work', '10:00', true, 'important');
  task('s2', '영단어 20개 외우기', 'self', '07:30', true);
  task('s3', '저녁 산책 30분', 'health', '19:00', false);
  task('s4', '장보기 목록 정리', 'home', null, false);
  ND.SHOP.filter(it => ['hat','top','glasses','accessory','furniture','wallpaper','floor','background'].indexOf(it.cat) >= 0)
    .forEach(it => { if (st.inventory.owned.indexOf(it.id) < 0) st.inventory.owned.push(it.id); });
  if (opts.room) Object.keys(opts.room).forEach(k => { st.inventory.room[k] = opts.room[k]; });
  ND.Storage.save(st); ND.App.setState(st); window.__st = st;
}"""

ROOM_FOREST = {'background': 'bg_forest', 'wallpaper': 'wp_forest', 'floor': 'fl_wood',
               'light': 'fd_light_basic', 'decorA': 'fd_decor_plant', 'bed': 'fd_bed_basic',
               'desk': 'fd_desk_basic', 'chair': 'fd_chair_basic', 'decorB': 'fd_decor_lamp'}
ROOM_XMAS = {'background': 'bg_xmas', 'wallpaper': 'wp_snow', 'floor': 'fl_snow',
             'light': 'fd_light_xmas', 'decorA': 'fd_decor_wreath', 'bed': 'fd_bed_xmas',
             'desk': 'fd_desk_xmas', 'chair': 'fd_chair_basic', 'decorB': 'fd_decor_tree'}
ROOM_SEA = {'background': 'bg_sea', 'wallpaper': 'wp_wave', 'floor': 'fl_sand',
            'light': 'fd_light_string', 'decorA': 'fd_decor_shellframe', 'bed': 'fd_bed_ocean',
            'desk': 'fd_desk_basic', 'chair': 'fd_chair_basic', 'decorB': 'fd_decor_surf'}
ROOM_CAFE = {'background': 'bg_cafe', 'wallpaper': 'wp_cafe', 'floor': 'fl_cafe',
             'light': 'fd_light_candle', 'decorA': 'fd_decor_menuboard', 'bed': 'fd_bed_basic',
             'desk': 'fd_desk_cafe', 'chair': 'fd_chair_cafe', 'decorB': 'fd_decor_coffee'}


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

        for name, cid, room in (('forest', 'cat', ROOM_FOREST), ('xmas', 'fox', ROOM_XMAS),
                                ('sea', 'dog', ROOM_SEA), ('cafe', 'bear', ROOM_CAFE)):
            page.evaluate(SEED, {'cid': cid, 'room': room})
            page.wait_for_timeout(300)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(520)
            page.screenshot(path=os.path.join(OUT, 'noah-daily-v180-room-%s.png' % name))
            page.query_selector('.room-stage').screenshot(path=os.path.join(OUT, 'noah-daily-v180-room-%s-stage.png' % name))

        # 320px 숲 방
        page.set_viewport_size({'width': 320, 'height': 568})
        page.evaluate(SEED, {'cid': 'cat', 'room': ROOM_FOREST})
        page.wait_for_timeout(300)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(420)
        page.query_selector('.room-stage').screenshot(path=os.path.join(OUT, 'noah-daily-v180-room-320.png'))

        # 상점 방 배경 카드 9장
        page.set_viewport_size({'width': 390, 'height': 844})
        page.wait_for_timeout(200)
        page.click('[data-act="shop-open"]')
        page.wait_for_timeout(420)
        page.evaluate("""() => { ND.App.ui.shopGroup='room'; ND.App.ui.shopCat='background'; ND.App.ui.shopOwn='all'; ND.App.actions['shop-cat']({getAttribute:()=> 'background'}); }""")
        page.wait_for_timeout(460)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v180-shop-background.png'))
        b.close()
    httpd.shutdown()
    print('shots →', OUT)


if __name__ == '__main__':
    main()
