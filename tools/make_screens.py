#!/usr/bin/env python3
"""보고용 스크린샷 생성: 실제 사용 중인 것 같은 데이터를 넣고 주요 화면을 캡처합니다."""
import os
import threading
import http.server
import socketserver
import functools
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'screenshots')
os.makedirs(OUT, exist_ok=True)


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Q, directory=ROOT))
BASE = 'http://127.0.0.1:%d/' % httpd.server_address[1]
threading.Thread(target=httpd.serve_forever, daemon=True).start()

SEED = """() => {
  const st = ND.createState();
  const t = ND.Logic.todayKey();
  const D = (n) => ND.Logic.addDays(t, n);
  st.onboarded = true;
  st.createdAt = new Date(Date.now() - 26 * 86400000).toISOString();
  st.profile = {nickname: '기헌', characterId: 'rabbit', characterName: '몽글'};
  st.progress = {xp: 1180, points: 260, lifetimePoints: 640, bestLevel: 7};
  st.settings = Object.assign(st.settings, {accent: 'peach', mode: 'light'});

  const owned = ['ht_ribbon','gl_round','tp_knit','ac_scarf','fd_bed_cloud','fd_light_star',
                 'fd_chair_ribbon','fd_desk_sky','fd_decor_bear','wp_dots','fl_grass','bg_blossom','theme_mint'];
  owned.forEach(id => { if (st.inventory.owned.indexOf(id) < 0) st.inventory.owned.push(id); });
  st.inventory.equipped = {hat: 'ht_ribbon', glasses: null, top: 'tp_knit', accessory: 'ac_scarf'};
  st.inventory.room = {background:'bg_blossom', wallpaper:'wp_dots', floor:'fl_grass',
    light:'fd_light_star', decorA:'fd_decor_plant', bed:'fd_bed_cloud', desk:'fd_desk_sky',
    chair:'fd_chair_ribbon', decorB:'fd_decor_bear'};

  // 습관
  ND.Logic.saveHabit(st, {title:'물 마시기', days:[0,1,2,3,4,5,6], category:'health'});
  ND.Logic.saveHabit(st, {title:'20분 운동', days:[1,2,3,4,5], category:'health'});
  ND.Logic.saveHabit(st, {title:'책 10쪽 읽기', days:[0,1,2,3,4,5,6], category:'self'});

  // 지난 2주 기록
  const past = [
    ['아침 스트레칭', 'health', 'important', '07:30'],
    ['팀 회의 준비', 'work', 'hard', '10:00'],
    ['장보기', 'home', 'normal', '18:30'],
    ['영어 단어 20개', 'self', 'normal', '']
  ];
  for (let i = 14; i >= 1; i--) {
    const d = D(-i);
    past.forEach((p, idx) => {
      if ((i + idx) % 3 === 0) return;
      ND.Logic.saveTask(st, {title:p[0], date:d, time:p[3], priority:p[2], category:p[1], memo:'', notify:false, repeat:null});
    });
    const list = ND.Logic.tasksForDate(st, d);
    list.forEach((v, k) => { if ((i + k) % 3 !== 0) ND.Logic.toggleTask(st, v); });
    st.habits.forEach((h, hi) => {
      const wd = ND.Logic.weekdayOf(d);
      if (h.days.indexOf(wd) < 0) return;
      if ((i + hi) % 4 === 0) return;
      ND.Logic.toggleHabit(st, h.id, d);
    });
    st.logs[d] = {mood: [5,4,4,3,4,5,4,3,4,4,5,4,3,4][i % 14], note: '', updatedAt: new Date().toISOString()};
  }
  const notes = {
    '-1': '친구와 오랜만에 만나서 수다를 떨었다.',
    '-2': '오후에 집중이 잘 안 됐지만 운동은 챙겼다.',
    '-4': '오랜만에 책을 끝까지 읽었다. 뿌듯함.',
    '-6': '조금 지치는 하루였다. 일찍 잤다.',
    '-9': '새로 산 화분이 창가에 잘 어울린다.'
  };
  Object.keys(notes).forEach(k => { const key = D(Number(k)); if (st.logs[key]) st.logs[key].note = notes[k]; });

  // 오늘
  ND.Logic.saveTask(st, {title:'아침 스트레칭 10분', date:t, time:'07:30', priority:'important', category:'health', memo:'', notify:false, repeat:null});
  ND.Logic.saveTask(st, {title:'팀 회의 자료 준비', date:t, time:'10:00', priority:'hard', category:'work', memo:'자료 3장 챙기기', notify:true, repeat:null});
  ND.Logic.saveTask(st, {title:'물 1L 마시기', date:t, time:'', priority:'normal', category:'health', memo:'', notify:false, repeat:null});
  ND.Logic.saveTask(st, {title:'저녁 산책', date:t, time:'20:00', priority:'normal', category:'health', memo:'', notify:false, repeat:null});
  ND.Logic.saveTask(st, {title:'주말 정리', date:D(3), time:'', priority:'normal', category:'home', memo:'', notify:false, repeat:null});
  ND.Logic.saveTask(st, {title:'매일 물 마시기', date:D(-3), time:'09:00', priority:'normal', category:'health', memo:'', notify:false, repeat:{freq:'daily', interval:1, days:[]}});
  const todayList = ND.Logic.tasksForDate(st, t);
  ND.Logic.toggleTask(st, todayList[0]);
  ND.Logic.toggleTask(st, todayList[1]);
  st.habits.forEach(h => { if (h.title !== '20분 운동') ND.Logic.toggleHabit(st, h.id, t); });
  st.logs[t] = {mood: 4, note: '아침 공기가 좋아서 산책을 조금 더 길게 했다.', updatedAt: new Date().toISOString()};
  ND.Logic.evaluateAchievements(st);
  st.progress = {xp: 1180, points: 260, lifetimePoints: 640, bestLevel: 7};
  st.ledger['demo:base'] = {xp:0, points:0, kind:'etc', reason:'데모', date:t, at:new Date().toISOString()};
  ND.Storage.clear(true);
  ND.Storage.save(st);
  ND.App.setState(st);
  window.scrollTo(0, 0);
}"""


def shot(pg, name):
    pg.wait_for_timeout(850)
    pg.screenshot(path=os.path.join(OUT, name + '.png'))
    print('  ·', name)


with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                        locale='ko-KR', timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE + 'index.html', wait_until='networkidle')

    # 온보딩
    pg.evaluate("() => { localStorage.clear(); }")
    pg.reload(wait_until='networkidle')
    pg.wait_for_timeout(600)
    shot(pg, '01-onboarding-welcome')
    pg.click('[data-act="ob-next"]')
    pg.wait_for_timeout(300)
    shot(pg, '02-onboarding-features')
    pg.click('[data-act="ob-next"]')
    pg.wait_for_timeout(300)
    pg.click('[data-act="ob-char"][data-id="fox"]')
    pg.wait_for_timeout(300)
    shot(pg, '03-onboarding-character')
    pg.click('[data-act="ob-next"]')
    pg.wait_for_timeout(300)
    pg.fill('#ob-task', '아침 스트레칭 10분')
    shot(pg, '04-onboarding-first-task')

    # 데모 데이터
    pg.evaluate(SEED)
    pg.wait_for_timeout(700)
    shot(pg, '05-home')

    # 할 일 편집
    pg.click('.task-main[data-id] >> nth=0')
    pg.wait_for_timeout(400)
    shot(pg, '06-task-editor')
    pg.click('[data-act="modal-close"]')
    pg.wait_for_timeout(250)

    # 캘린더
    pg.click('.nav-item[data-tab="calendar"]')
    pg.wait_for_timeout(500)
    shot(pg, '07-calendar')

    # 캐릭터 방
    pg.click('.nav-item[data-tab="character"]')
    pg.wait_for_timeout(500)
    shot(pg, '08-character-room')
    pg.click('[data-act="char-tab"][data-tab="wear"]')
    pg.wait_for_timeout(400)
    shot(pg, '09-wardrobe')

    # 상점
    pg.click('[data-act="shop-open"]')
    pg.wait_for_timeout(500)
    shot(pg, '10-shop')
    pg.click('[data-act="shop-group"][data-value="room"]')
    pg.wait_for_timeout(400)
    shot(pg, '11-shop-room')
    pg.click('[data-act="modal-close"]')
    pg.wait_for_timeout(250)

    # 기록
    pg.click('.nav-item[data-tab="records"]')
    pg.wait_for_timeout(500)
    shot(pg, '12-records')
    pg.click('[data-act="diary-open"]')
    pg.wait_for_timeout(400)
    shot(pg, '13-diary')
    pg.click('[data-act="modal-close"]')
    pg.wait_for_timeout(250)

    # 통계
    pg.click('.nav-item[data-tab="stats"]')
    pg.wait_for_timeout(500)
    shot(pg, '14-stats')
    pg.evaluate("() => window.scrollTo(0, 900)")
    pg.wait_for_timeout(300)
    shot(pg, '15-stats-detail')
    pg.evaluate("() => window.scrollTo(0, 0)")
    pg.click('[data-act="achievements-open"]')
    pg.wait_for_timeout(400)
    shot(pg, '16-achievements')
    pg.click('[data-act="modal-close"]')
    pg.wait_for_timeout(250)

    # 레벨업 연출
    pg.click('.nav-item[data-tab="home"]')
    pg.wait_for_timeout(300)
    pg.evaluate("() => ND.App.showLevelUp({level: 8})")
    pg.wait_for_timeout(700)
    pg.screenshot(path=os.path.join(OUT, '17-levelup.png'))
    pg.wait_for_timeout(4000)

    # 다크 모드 + 민트
    pg.evaluate("""() => { const st = ND.App.getState(); st.settings.mode='dark'; st.settings.accent='peach'; ND.Storage.save(st); ND.App.setState(st); }""")
    pg.wait_for_timeout(500)
    shot(pg, '18-home-dark')
    pg.click('.nav-item[data-tab="character"]')
    pg.wait_for_timeout(500)
    shot(pg, '19-character-dark')
    pg.click('.nav-item[data-tab="home"]')
    pg.wait_for_timeout(300)

    # 설정
    pg.evaluate("""() => { const st = ND.App.getState(); st.settings.mode='light'; ND.Storage.save(st); ND.App.setState(st); }""")
    pg.wait_for_timeout(300)
    pg.click('[data-act="settings-open"]')
    pg.wait_for_timeout(500)
    shot(pg, '20-settings')

    print('errors:', errs[:3])
    b.close()
httpd.shutdown()
print('screenshots ->', OUT)
