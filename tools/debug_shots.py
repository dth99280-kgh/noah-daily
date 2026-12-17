#!/usr/bin/env python3
"""특정 화면을 확대/부분 캡처해 확인하는 디버그 도구."""
import os, sys, threading, http.server, socketserver, functools
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'shots')
os.makedirs(OUT, exist_ok=True)
PORT = 0


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


def main():
    handler = functools.partial(Q, directory=ROOT)
    httpd = socketserver.TCPServer(('127.0.0.1', PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                            locale='ko-KR', timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        errs = []
        page.on('pageerror', lambda e: errs.append(str(e)))
        page.on('console', lambda m: errs.append('console:' + m.text) if m.type == 'error' else None)
        page.goto('http://127.0.0.1:%d/index.html' % PORT, wait_until='networkidle')
        page.wait_for_timeout(500)

        # 온보딩 건너뛰고 데이터 심기
        page.evaluate("""() => {
          const st = ND.createState();
          st.onboarded = true;
          st.profile = {nickname:'기헌', characterId:'rabbit', characterName:'몽글'};
          st.progress = {xp: 320, points: 260, lifetimePoints: 300, bestLevel: 4};
          const today = ND.Logic.todayKey();
          ND.App.setState(st);
        }""")
        page.evaluate("""() => {
          const st = ND.App.getState();
          const t = ND.Logic.todayKey();
          ND.Logic.saveTask(st, {title:'아침 스트레칭 10분', date:t, time:'07:30', priority:'important', category:'health', memo:'', notify:false, repeat:null});
          ND.Logic.saveTask(st, {title:'팀 회의 준비하기', date:t, time:'10:00', priority:'hard', category:'work', memo:'자료 3장', notify:true, repeat:null});
          ND.Logic.saveTask(st, {title:'장보기', date:t, time:'', priority:'normal', category:'home', memo:'', notify:false, repeat:{freq:'weekdays', interval:1, days:[1,3,5]}});
          ND.Logic.saveTask(st, {title:'영어 단어 20개', date:ND.Logic.addDays(t,1), time:'', priority:'normal', category:'self', memo:'', notify:false, repeat:null});
          ND.Logic.saveTask(st, {title:'주말 정리', date:ND.Logic.addDays(t,2), time:'', priority:'normal', category:'home', memo:'', notify:false, repeat:null});
          ND.Logic.saveHabit(st, {title:'물 마시기', days:[0,1,2,3,4,5,6], category:'health'});
          ND.Logic.saveHabit(st, {title:'20분 운동', days:[1,2,3,4,5], category:'health'});
          const h = st.habits[0];
          ND.Logic.toggleHabit(st, h.id, t);
          ND.Logic.setMood(st, t, 4);
          ND.Logic.setNote(st, t, '오늘은 아침에 산책을 했다. 공기가 차가워서 좋았다.');
          ND.Logic.setMood(st, ND.Logic.addDays(t,-1), 5);
          ND.Logic.setNote(st, ND.Logic.addDays(t,-1), '친구와 오랜만에 만났다.');
          ND.Logic.setMood(st, ND.Logic.addDays(t,-3), 2);
          ND.Logic.setNote(st, ND.Logic.addDays(t,-3), '조금 지쳤던 하루.');
          const tasks = ND.Logic.tasksForDate(st, t);
          ND.Logic.toggleTask(st, tasks[0]);
          ND.Storage.save(st);
          ND.App.render();
        }""")
        page.wait_for_timeout(400)

        # 홈
        page.screenshot(path=os.path.join(OUT, 'dbg-home.png'))
        # 캘린더
        page.click('.nav-item[data-tab="calendar"]')
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(OUT, 'dbg-calendar.png'))
        info = page.evaluate("""() => {
          const cells = Array.from(document.querySelectorAll('.cal-cell')).slice(0,10).map(c => ({
            key: c.getAttribute('data-key'), html: c.innerHTML.replace(/\\s+/g,' ').slice(0,120)
          }));
          const row = document.querySelector('.task-row');
          const title = document.querySelector('.task-title');
          return {cells, rowH: row ? row.getBoundingClientRect().height : null,
                  titleBox: title ? title.getBoundingClientRect() : null,
                  screenScroll: window.scrollY};
        }""")
        print('CELLS:', info['cells'][:6])
        print('row height:', info['rowH'], 'scroll:', info['screenScroll'])
        # 캘린더 하단 상세 확대
        el = page.query_selector('.day-panel')
        if el:
            el.screenshot(path=os.path.join(OUT, 'dbg-calendar-detail.png'))
        # 캐릭터
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(600)
        page.screenshot(path=os.path.join(OUT, 'dbg-character.png'))
        # 옷장
        page.click('[data-act="char-tab"][data-tab="wear"]')
        page.wait_for_timeout(400)
        page.screenshot(path=os.path.join(OUT, 'dbg-wardrobe.png'))
        # 통계
        page.click('.nav-item[data-tab="stats"]')
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(OUT, 'dbg-stats.png'))
        # 기록
        page.click('.nav-item[data-tab="records"]')
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(OUT, 'dbg-records.png'))
        # 설정/상점 모달
        page.click('[data-act="settings-open"]')
        page.wait_for_timeout(400)
        page.screenshot(path=os.path.join(OUT, 'dbg-settings.png'))
        page.click('[data-act="modal-close"]')
        page.wait_for_timeout(200)
        page.click('.nav-item[data-tab="character"]'); page.wait_for_timeout(300); page.click('[data-act="shop-open"]')
        page.wait_for_timeout(500)
        page.click('[data-act="shop-group"][data-value="room"]')
        page.wait_for_timeout(400)
        page.screenshot(path=os.path.join(OUT, 'dbg-shop-room.png'))
        page.click('[data-act="modal-close"]')
        print('errors:', errs[:5])
        b.close()
    httpd.shutdown()


if __name__ == '__main__':
    main()
