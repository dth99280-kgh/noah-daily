#!/usr/bin/env python3
"""1.1.0 화면 캡처: 연말 결산·새해 목표·꾸미기 확장.
결과물은 저장소 바깥 downloads/art/noah-daily-v11-*.png 에 남깁니다."""
import os
import sys
import threading
import http.server
import socketserver
import functools

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(ROOT), 'downloads', 'art')
os.makedirs(OUT, exist_ok=True)

SEED = """() => {
  const L = ND.Logic;
  const st = ND.createState();
  st.onboarded = true;
  st.profile = {nickname:'기헌', characterId:'rabbit', characterName:'몽글'};
  st.createdAt = '2026-01-02T00:00:00.000Z';
  st.progress.xp = 4200; st.progress.points = 3200; st.progress.lifetimePoints = 5400; st.progress.bestLevel = 12;
  const cats = ['work','health','home','self','social','etc'];
  const prs = ['normal','important','hard'];
  for (let m = 0; m < 12; m++) {
    for (let i = 0; i < 9; i++) {
      const day = String(2 + i * 3).padStart(2, '0');
      const date = '2026-' + String(m + 1).padStart(2, '0') + '-' + day;
      if (date > '2026-12-13') continue;
      L.saveTask(st, {title: '작은 실천 ' + (m + 1) + '-' + (i + 1), date: date, time: '', priority: prs[i % 3], category: cats[i % 6], memo: '', notify: false, repeat: null});
      if (i % 4 !== 3) {
        const v = L.tasksForDate(st, date).find(x => x.title === '작은 실천 ' + (m + 1) + '-' + (i + 1));
        if (v) L.toggleTask(st, v);
      }
    }
  }
  ['물 2L 마시기','30분 걷기','한 줄 일기 쓰기'].forEach(t => L.saveHabit(st, {title: t, days: [0,1,2,3,4,5,6], category: 'health'}));
  st.habits.forEach(h => { h.createdAt = '2026-01-01T00:00:00.000Z'; });
  const h0 = st.habits[0], h1 = st.habits[1];
  for (let d = 0; d < 340; d++) {
    const dt = new Date(2026, 0, 2); dt.setDate(dt.getDate() + d);
    const k = L.keyOf(dt); if (k > '2026-12-13') break;
    function mark(h) {
      const hk = L.habitKey(h.id, k);
      st.habitLog[hk] = {done: true, doneAt: dt.toISOString()};
      if (!st.ledger['habit:' + hk]) {
        st.ledger['habit:' + hk] = {xp: 10, points: 5, kind: 'habit', reason: '습관: ' + h.title, date: k, at: dt.toISOString()};
      }
    }
    if (d % 2 === 0) mark(h0);
    if (d % 5 !== 0) mark(h1);
  }
  for (let d = 0; d < 200; d++) {
    const dt = new Date(2026, 5, 1); dt.setDate(dt.getDate() + d);
    const k = L.keyOf(dt); if (k > '2026-12-13') break;
    st.logs[k] = {mood: 3 + ((d * 7) % 3), note: (d % 2 === 0 ? '오늘의 한 줄 기록 ' + d : ''), updatedAt: dt.toISOString()};
  }
  ['bg_xmas','wp_snow','fl_snow','fd_decor_wreath','fd_decor_tree','fd_light_string','fd_bed_xmas','fd_desk_xmas','fd_chair_cafe',
   'ht_santa','tp_santacoat','ac_halo','gl_snow','bg_blossom','bg_sea','bg_autumn','bg_cafe','wp_petal','wp_wave','wp_maple','wp_cafe',
   'fl_cafe','fl_autumn','fl_grass','fd_decor_petal','fd_decor_shellframe','fd_decor_mapleframe','fd_decor_mobile','fd_decor_menuboard',
   'theme_christmas','theme_winter','theme_blossom','theme_sea','theme_starnight','theme_mint','theme_lavender','theme_sky','theme_rose'].forEach(id => {
    if (!L.owns(st, id)) st.inventory.owned.push(id);
  });
  L.evaluateAchievements(st);
  /* 목표 3개 */
  const g1 = L.saveGoal(st, {title:'매일 30분 운동하기', category:'health', reason:'체력을 기르고 싶어요', dueDate:'2027-12-31', habitIds:[st.habits[1].id], linkCategory:true, progressMode:'auto'});
  const g2 = L.saveGoal(st, {title:'책 24권 읽기', category:'self', reason:'한 달에 두 권', dueDate:'2027-12-31', habitIds:[], linkCategory:false, progressMode:'manual', manual:35});
  const g3 = L.saveGoal(st, {title:'방 정리 습관 만들기', category:'home', reason:'아침을 깨끗하게 시작', dueDate:'2027-06-30', habitIds:[], linkCategory:true, progressMode:'auto'});
  if (st.goals[0]) st.goals[0].createdAt = '2026-01-02T00:00:00.000Z';
  ND.Storage.save(st);
  ND.App.setState(st);
  ND.App.render();
}"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    made = []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                  locale='ko-KR', timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
        page.goto(base + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(400)
        page.evaluate(SEED)
        page.wait_for_timeout(2600)

        def shot(name):
            path = os.path.join(OUT, 'noah-daily-v11-%s.png' % name)
            page.screenshot(path=path)
            made.append(path)

        shot('01-home-season')
        page.evaluate("()=>{const g=document.querySelector('.goal-card'); if(g) g.scrollIntoView({block:'center'});}")
        page.wait_for_timeout(400)
        shot('01b-home-goals')
        page.evaluate("()=>window.scrollTo(0,0)")
        page.wait_for_timeout(200)
        page.click('[data-act="review-open"]')
        page.wait_for_timeout(800)
        shot('02-review-top')
        page.evaluate("()=>{const b=document.querySelector('.modal__body'); b.scrollTop=b.scrollHeight*0.42;}")
        page.wait_for_timeout(400)
        shot('03-review-middle')
        page.evaluate("()=>{const b=document.querySelector('.modal__body'); b.scrollTop=b.scrollHeight;}")
        page.wait_for_timeout(400)
        shot('04-review-bottom')
        page.click('[data-act="modal-close"]')
        page.wait_for_timeout(400)

        page.click('[data-act="goals-open"]')
        page.wait_for_timeout(700)
        shot('05-goals')
        page.click('[data-act="goal-edit"] >> nth=0')
        page.wait_for_timeout(500)
        shot('06-goal-editor')
        page.click('[data-act="modal-close"]')
        page.wait_for_timeout(300)
        page.click('[data-act="modal-close"]')
        page.wait_for_timeout(300)

        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(400)
        page.click('[data-act="shop-open"]')
        page.wait_for_timeout(500)
        page.click('[data-act="shop-new-toggle"]')
        page.wait_for_timeout(500)
        shot('07-shop-new')
        page.click('[data-act="modal-close"]')
        page.wait_for_timeout(300)

        page.evaluate("()=>{const c=document.querySelector('.carousel'); if(c) c.scrollIntoView({block:'center'});}")
        page.wait_for_timeout(400)
        shot('08-room-sets')

        page.evaluate("""() => {
          const st = ND.App.getState();
          ND.Logic.applyRoomSet(st, 'winter');
          ['fd_decor_tree','fd_bed_xmas','fd_desk_xmas','fd_light_string'].forEach(id => ND.Logic.equipRoom(st, id));
          ['ht_santa','tp_santacoat','gl_snow'].forEach(id => ND.Logic.equip(st, id));
          ND.Storage.save(st); ND.App.render();
          window.scrollTo(0, 0);
        }""")
        page.wait_for_timeout(600)
        shot('09-room-winter')

        page.click('.nav-item[data-tab="home"]')
        page.wait_for_timeout(400)
        page.evaluate("()=>{const s=ND.App.getState(); s.settings.accent='christmas'; s.settings.mode='light'; ND.Logic.markReviewSeen(s, 2026); ND.Storage.save(s); ND.App.setState(s);}")
        page.wait_for_timeout(500)
        page.evaluate("()=>window.scrollTo(0,0)")
        page.wait_for_timeout(200)
        shot('10-theme-christmas')

        page.evaluate("()=>{const s=ND.App.getState(); s.settings.accent='starnight'; s.settings.mode='dark'; ND.Storage.save(s); ND.App.setState(s);}")
        page.wait_for_timeout(500)
        page.evaluate("()=>window.scrollTo(0,0)")
        page.wait_for_timeout(200)
        shot('11-theme-starnight-dark')

        page.set_viewport_size({'width': 320, 'height': 844})
        page.wait_for_timeout(500)
        shot('12-home-320')
        page.click('[data-act="review-open"]')
        page.wait_for_timeout(700)
        shot('13-review-320')
        page.click('[data-act="modal-close"]')
        page.wait_for_timeout(300)

        browser.close()
    httpd.shutdown()

    for m in made:
        print('  ✓', m)
    if errors:
        print('에러:', errors[:5])
        sys.exit(1)
    print('완료: %d장 (%s)' % (len(made), OUT))


if __name__ == '__main__':
    main()
