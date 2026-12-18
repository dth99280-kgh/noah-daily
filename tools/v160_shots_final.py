#!/usr/bin/env python3
"""1.6.0 대표 스크린샷: 방(고양이)·캐릭터 선택·홈 히어로 → downloads/art/."""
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
  st.profile = {nickname:'기헌', characterId: opts.cid, characterName: null};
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

ROOM = {'background': 'bg_room', 'wallpaper': 'wp_cream', 'floor': 'fl_wood',
        'light': 'fd_light_basic', 'decorA': 'fd_decor_plant', 'bed': 'fd_bed_basic',
        'desk': 'fd_desk_basic', 'chair': 'fd_chair_basic', 'decorB': 'fd_decor_bear'}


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

        # 홈 히어로
        page.evaluate(SEED, {'cid': 'cat', 'room': ROOM})
        page.wait_for_timeout(420)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v160-home.png'))

        # 방 (고양이)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(560)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v160-room-cat.png'))

        # 캐릭터 선택 카드 5종 — 다섯 장이 한 번에 보이도록 세로로 긴 뷰포트에서 캡처
        page.set_viewport_size({'width': 390, 'height': 1180})
        page.click('[data-act="char-pick-open"]')
        page.wait_for_timeout(720)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v160-pick.png'))
        page.click('.modal [data-act="modal-close"]')
        page.wait_for_timeout(200)
        b.close()
    httpd.shutdown()
    print('shots →', OUT)


if __name__ == '__main__':
    main()
