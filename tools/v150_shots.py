#!/usr/bin/env python3
"""1.5.0 화면 캡처: 홈·방·캐릭터 변경(5종)·상점·의상 (390px).
결과물은 저장소 바깥 downloads/art/noah-daily-v150-*.png 에 남깁니다."""
import functools
import http.server
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'downloads', 'art')
os.makedirs(OUT, exist_ok=True)

SEED = """([cid, eq]) => {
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
  ['ht_beanie','gl_round','tp_knit','ac_scarf','ac_halo','ht_straw','tp_hoodie','ht_crown','gl_sun','ac_bell','ht_ribbon']
    .forEach(id => { if (st.inventory.owned.indexOf(id) < 0) st.inventory.owned.push(id); });
  st.inventory.equipped = eq || {};
  ND.Storage.save(st); ND.App.setState(st); window.__st = st;
}"""

NAMES = {'rabbit': '몽글', 'cat': '나비', 'dog': '콩이', 'bear': '곰탱', 'fox': '여울'}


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

        # 홈 · 방 (5종)
        for cid in ['rabbit', 'cat', 'dog', 'bear', 'fox']:
            page.evaluate(SEED, [cid, {}])
            page.wait_for_timeout(400)
            page.screenshot(path=os.path.join(OUT, 'noah-daily-v150-home-%s.png' % cid))
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(500)
            page.screenshot(path=os.path.join(OUT, 'noah-daily-v150-room-%s.png' % cid))
            page.click('.nav-item[data-tab="home"]')
            page.wait_for_timeout(250)

        # 캐릭터 변경 모달 (5종 카드 전체가 보이도록 스크롤 포함 캡처)
        page.evaluate(SEED, ['rabbit', {}])
        page.wait_for_timeout(300)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(350)
        page.click('[data-act="char-pick-open"]')
        page.wait_for_timeout(600)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v150-pick.png'))
        page.evaluate("""() => { const m = document.querySelector('.modal__body, .modal'); if (m) m.scrollTop = m.scrollHeight; }""")
        page.wait_for_timeout(400)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v150-pick-all.png'))
        page.click('.modal [data-act="modal-close"]')
        page.wait_for_timeout(300)

        # 의상 입은 모습 (고양이) + 상점
        page.evaluate(SEED, ['cat', {'top': 'tp_knit', 'hat': 'ht_beanie', 'glasses': 'gl_round', 'accessory': 'ac_scarf'}])
        page.wait_for_timeout(450)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v150-worn.png'))
        page.click('[data-act="shop-open"]')
        page.wait_for_timeout(600)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v150-shop.png'))
        page.click('.modal [data-act="modal-close"]')
        page.wait_for_timeout(300)

        # 표정/상태: 위로(기분 낮음) · 수면 · 레벨업 카드
        page.evaluate(SEED, ['dog', {}])
        page.wait_for_timeout(300)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(400)
        page.evaluate("""() => {
          const st = window.__st;
          const host = document.querySelector('.room-stage');
          if (host) host.innerHTML = ND.Art.roomSvg(st, {pose:'comfort', expression:'comfort', interactive:true});
        }""")
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v150-mood-comfort.png'))
        page.evaluate("""() => {
          const st = window.__st;
          const host = document.querySelector('.room-stage');
          if (host) host.innerHTML = ND.Art.roomSvg(st, {pose:'rest', expression:'sleep', interactive:true});
        }""")
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v150-mood-sleep.png'))
        b.close()
    httpd.shutdown()
    print('shots →', OUT)


if __name__ == '__main__':
    main()
