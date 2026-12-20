#!/usr/bin/env python3
"""접근성·품질 점검: 이름 없는 버튼, 터치 영역, file:// 동작, 렌더 성능."""
import os, json
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with sync_playwright() as p:
    b=p.chromium.launch(args=['--disable-dev-shm-usage', '--mute-audio'])
    ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,locale='ko-KR',timezone_id='Asia/Seoul',is_mobile=True,has_touch=True)
    pg=ctx.new_page()
    # file:// 로딩 (정적 서버 없이)
    pg.goto('file://'+ROOT+'/index.html')
    pg.wait_for_timeout(800)
    file_ok = pg.evaluate("() => !!window.ND && !!window.ND.App && document.querySelectorAll('[data-act=\"ob-next\"]').length>0")
    print('file:// 로드:', 'OK' if file_ok else 'FAIL')
    pg.screenshot(path='/workspace/.tmp/shots3/file-onboarding.png')

    # 서버로 접속해 점검
    import threading, http.server, socketserver, functools
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*a): pass
    httpd=socketserver.TCPServer(('127.0.0.1',0),functools.partial(Q,directory=ROOT))
    base='http://127.0.0.1:%d/'%httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever,daemon=True).start()
    pg.goto(base+'index.html', wait_until='networkidle'); pg.wait_for_timeout(400)
    pg.evaluate("""() => {
      const st=ND.createState(); st.onboarded=true; st.profile={nickname:'기헌',characterId:'rabbit',characterName:'몽글'};
      st.progress.xp=400; st.progress.points=300;
      const t=ND.Logic.todayKey();
      ND.Logic.saveTask(st,{title:'아침 스트레칭',date:t,time:'07:30',priority:'important',category:'health',memo:'',notify:false,repeat:null});
      ND.Logic.saveHabit(st,{title:'물 마시기',days:[1,2,3,4,5],category:'health'});
      ND.Storage.save(st); ND.App.setState(st);
    }""")
    pg.wait_for_timeout(400)
    res = pg.evaluate("""() => {
      const out = {noName: [], small: []};
      document.querySelectorAll('button').forEach(b => {
        const name = (b.getAttribute('aria-label')||b.textContent||'').trim();
        if (!name) out.noName.push(b.outerHTML.slice(0,80));
        const r = b.getBoundingClientRect();
        if (r.width>0 && (r.width < 40 || r.height < 40) && !b.closest('.cal-grid') && !b.closest('.seg') && !b.closest('.opt-row')) {
          out.small.push({cls:b.className, w:Math.round(r.width), h:Math.round(r.height)});
        }
      });
      out.tabs = document.querySelectorAll('.nav-item').length;
      out.landmarks = {main: !!document.querySelector('main'), nav: !!document.querySelector('nav')};
      out.h1 = document.querySelectorAll('h1').length;
      return out;
    }""")
    print(json.dumps(res, ensure_ascii=False, indent=1)[:1500])
    # 렌더 성능
    perf = pg.evaluate("""() => { const t0=performance.now(); for(let i=0;i<20;i++) ND.App.render(); return Math.round((performance.now()-t0)/20*10)/10; }""")
    print('render 평균(ms):', perf)
    # 30일 데이터로 통계 성능
    pg.evaluate("""() => { const st=ND.App.getState(); const t=ND.Logic.todayKey();
      for(let i=0;i<60;i++){ ND.Logic.saveTask(st,{title:'과거 할 일 '+i,date:ND.Logic.addDays(t,-i%30),time:'',priority:'normal',category:'etc',memo:'',notify:false,repeat:null}); }
      ND.Storage.save(st); ND.App.setState(st); }""")
    for tab in ['home','calendar','character','records','stats']:
        pg.click('.nav-item[data-tab="%s"]'%tab); pg.wait_for_timeout(250)
    perf2 = pg.evaluate("""() => { const t0=performance.now(); for(let i=0;i<10;i++) ND.App.render(); return Math.round((performance.now()-t0)/10*10)/10; }""")
    print('데이터 60건 렌더 평균(ms):', perf2)
    b.close(); httpd.shutdown()
