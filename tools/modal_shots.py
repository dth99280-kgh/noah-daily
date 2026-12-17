#!/usr/bin/env python3
"""모달·연출 화면 캡처 (확인용)."""
import os, threading, http.server, socketserver, functools
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT=os.path.join(os.path.dirname(ROOT),'.tmp','shots3'); os.makedirs(OUT,exist_ok=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
httpd=socketserver.TCPServer(('127.0.0.1',0),functools.partial(Q,directory=ROOT))
BASE='http://127.0.0.1:%d/'%httpd.server_address[1]
threading.Thread(target=httpd.serve_forever,daemon=True).start()
with sync_playwright() as p:
    b=p.chromium.launch()
    ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,locale='ko-KR',timezone_id='Asia/Seoul',is_mobile=True,has_touch=True)
    pg=ctx.new_page(); pg.goto(BASE+'index.html',wait_until='networkidle'); pg.wait_for_timeout(400)
    pg.evaluate("""() => {
      const st=ND.createState(); st.onboarded=true;
      st.profile={nickname:'기헌',characterId:'dog',characterName:'콩이'};
      st.progress={xp:1580,points:640,lifetimePoints:900,bestLevel:9};
      st.inventory.owned.push('ht_straw','gl_round','tp_knit','ac_scarf','ht_crown','theme_lavender','bg_blossom','fd_bed_cloud');
      st.inventory.equipped={hat:'ht_crown',glasses:'gl_round',top:'tp_knit',accessory:'ac_scarf'};
      st.inventory.room.bed='fd_bed_cloud'; st.inventory.room.background='bg_blossom';
      const t=ND.Logic.todayKey();
      ND.Logic.saveTask(st,{title:'아침 스트레칭 10분',date:t,time:'07:30',priority:'important',category:'health',memo:'',notify:false,repeat:null});
      ND.Logic.saveTask(st,{title:'팀 회의 준비하기',date:t,time:'10:00',priority:'hard',category:'work',memo:'자료 3장 챙기기',notify:true,repeat:null});
      ND.Logic.saveHabit(st,{title:'물 마시기',days:[0,1,2,3,4,5,6],category:'health'});
      ND.Logic.setMood(st,t,4); ND.Logic.setNote(st,t,'오늘은 아침에 산책을 했다. 공기가 차서 좋았다.');
      ND.Logic.setMood(st,ND.Logic.addDays(t,-1),5);
      const tasks=ND.Logic.tasksForDate(st,t); ND.Logic.toggleTask(st,tasks[0]);
      ND.Logic.evaluateAchievements(st);
      ND.Storage.save(st); ND.App.setState(st);
    }""")
    pg.wait_for_timeout(400)
    pg.screenshot(path=os.path.join(OUT,'home.png'))
    # 레벨업 연출
    pg.evaluate("""() => { const st=ND.App.getState(); st.progress.xp=ND.xpForLevel(9)-5; ND.App.render(); const v=ND.Logic.tasksForDate(st,ND.Logic.todayKey())[0]; ND.Logic.toggleTask(st,v); }""")
    pg.evaluate("""() => { const NDx=window.ND; const st=NDx.App.getState(); const info={level:9}; NDx.App.actions; }""")
    pg.evaluate("""() => { const st=ND.App.getState(); st.progress.points+=0; }""")
    # 직접 레벨업 오버레이 호출

    pg.evaluate("""() => {
      // 토글 결과로 레벨업이 나도록 XP 조정 후 한 번 더
      const st=ND.App.getState();
      st.progress.xp = ND.xpForLevel(4) - 5;
      ND.App.render();
      const v = ND.Logic.tasksForDate(st, ND.Logic.todayKey()).find(x=>!x.done);
      ND.App.showLevelUp({level:4});
    }""")
    pg.wait_for_timeout(600)
    pg.screenshot(path=os.path.join(OUT,'levelup.png'))
    pg.wait_for_timeout(3600)
    # 업적
    pg.click('[data-act="achievements-open"]')
    pg.wait_for_timeout(500)
    pg.screenshot(path=os.path.join(OUT,'achievements.png'))
    pg.click('[data-act="modal-close"]'); pg.wait_for_timeout(200)
    # 설정
    pg.click('[data-act="settings-open"]')
    pg.wait_for_timeout(500)
    pg.screenshot(path=os.path.join(OUT,'settings.png'))
    pg.click('[data-act="set-mode"][data-value="dark"]'); pg.wait_for_timeout(400)
    pg.screenshot(path=os.path.join(OUT,'settings-dark.png'))
    pg.click('[data-act="data-reset"]'); pg.wait_for_timeout(400)
    pg.screenshot(path=os.path.join(OUT,'reset.png'))
    pg.click('[data-act="modal-close"]'); pg.wait_for_timeout(400)
    # 상점 가구
    pg.click('.nav-item[data-tab="character"]'); pg.wait_for_timeout(300)
    pg.click('[data-act="shop-open"]'); pg.wait_for_timeout(400)
    pg.click('[data-act="shop-group"][data-value="room"]'); pg.wait_for_timeout(500)
    pg.screenshot(path=os.path.join(OUT,'shop-room.png'))
    pg.click('[data-act="shop-cat"][data-value="background"]'); pg.wait_for_timeout(400)
    pg.screenshot(path=os.path.join(OUT,'shop-bg.png'))
    pg.click('[data-act="shop-group"][data-value="theme"]'); pg.wait_for_timeout(400)
    pg.screenshot(path=os.path.join(OUT,'shop-theme.png'))
    pg.click('[data-act="modal-close"]'); pg.wait_for_timeout(200)
    # 캐릭터 선택 모달
    pg.click('[data-act="char-pick-open"]'); pg.wait_for_timeout(500)
    pg.screenshot(path=os.path.join(OUT,'charpick.png'))
    b.close()
httpd.shutdown()
print('modal shots ->',OUT)
