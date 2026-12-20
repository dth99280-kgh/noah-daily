#!/usr/bin/env python3
"""공유 카드 PNG를 실제로 구워 확인합니다 (개발·검증용).
사용: python3 tools/share_probe.py [출력폴더]
"""
import os, sys, json, base64, struct, threading, http.server, socketserver, functools
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(ROOT), '.tmp', 'share')
os.makedirs(OUT, exist_ok=True)

SEED = """() => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname:'기헌', characterId:'cat', characterName:'나비'};
  const t = ND.Logic.todayKey();
  function task(date, title, cat, done, pri, time){
    st.tasks.push({id:'t_'+date+'_'+title, title:title, date:date, time:time||null, priority:pri||'normal', category:cat,
      memo:'', done:!!done, doneAt: done?date+'T09:00:00.000Z':null, notify:false,
      createdAt:date+'T08:00:00.000Z', updatedAt:date+'T09:00:00.000Z', repeat:null, seriesId:null, isSeries:false});
  }
  task(t,'아침 스트레칭으로 몸 깨우기','health',true,'normal','07:00');
  task(t,'보고서 초안 작성하기','work',true,'important','10:00');
  task(t,'동네 한 바퀴 걷기','health',false,'normal','18:30');
  task(t,'장보기 목록 정리','home',false,'normal','');
  ND.Logic.saveHabit(st,{title:'물 2L 마시기',days:[0,1,2,3,4,5,6],category:'health'});
  ND.Logic.saveHabit(st,{title:'책 10쪽 읽기',days:[0,1,2,3,4,5,6],category:'self'});
  ND.Logic.saveHabit(st,{title:'12시 전에 잠들기',days:[0,1,2,3,4,5,6],category:'health'});
  st.habitLog[ND.Logic.habitKey(st.habits[0].id, t)] = {done:true, doneAt:t+'T08:00:00.000Z'};
  st.habitLog[ND.Logic.habitKey(st.habits[1].id, t)] = {done:true, doneAt:t+'T08:00:00.000Z'};
  ND.Logic.setMood(st,t,4); ND.Logic.setNote(st,t,'오늘은 산책을 했다. 바람이 좋았다.');
  st.progress.xp = 860; st.progress.points = 520; st.progress.lifetimePoints = 700;
  ND.Logic.saveGoal(st,{title:'체력 키우고 건강하게 보내기',category:'health',reason:'올해는 건강',dueDate:'2027-12-31',habitIds:[st.habits[0].id],linkCategory:true,progressMode:'auto',manual:0});
  ND.Logic.saveGoal(st,{title:'새로운 자격증 따기',category:'self',dueDate:'2027-06-30',habitIds:[],linkCategory:true,progressMode:'manual',manual:35});
  ND.Logic.saveGoal(st,{title:'한 달에 책 네 권 읽기',category:'self',dueDate:'2027-12-31',habitIds:[st.habits[1].id],linkCategory:false,progressMode:'auto',manual:0});
  ND.Storage.save(st); ND.App.setState(st);
}"""


def png_size(data):
    assert data[:8] == b'\x89PNG\r\n\x1a\n', 'PNG 시그니처 아님'
    w, h = struct.unpack('>II', data[16:24])
    return w, h


def main():
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT))
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    fails = 0
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-dev-shm-usage', '--mute-audio'])
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        errs = []
        page.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        page.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
        page.goto(base + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(400)
        page.evaluate(SEED)
        page.wait_for_timeout(300)
        data = page.evaluate("""async () => {
          const s = ND.App.getState();
          const info = await ND.ShareCard.png(s);
          return {w: info.width, h: info.height, bytes: info.bytes, len: info.dataUrl.length,
                  dataUrl: info.dataUrl, stats: ND.ShareCard.stats(s)};
        }""")
        raw = base64.b64decode(data['dataUrl'].split(',')[1])
        w, h = png_size(raw)
        print('PNG %dx%d · %d bytes · IHDR %dx%d' % (data['w'], data['h'], len(raw), w, h))
        if (w, h) != (1080, 1440):
            print('✗ 크기가 1080×1440이 아닙니다'); fails += 1
        else:
            print('✓ 크기 1080×1440')
        if len(raw) < 40000:
            print('✗ PNG 용량이 너무 작습니다 (내용이 비었을 가능성)'); fails += 1
        with open(os.path.join(OUT, 'card.png'), 'wb') as f:
            f.write(raw)
        print('저장:', os.path.join(OUT, 'card.png'))
        print('stats:', json.dumps(data['stats'], ensure_ascii=False))
        # 어두운 테마·다른 캐릭터도
        for accent, char in [('starnight', 'fox'), ('christmas', 'bear')]:
            page.evaluate("""({accent, char}) => {
              const s = ND.App.getState(); s.settings.accent = accent; s.profile.characterId = char;
              s.profile.characterName = char === 'fox' ? '여울' : '곰돌';
              ND.Storage.save(s); ND.App.render();
            }""", {'accent': accent, 'char': char})
            page.wait_for_timeout(200)
            data2 = page.evaluate("""async () => (await ND.ShareCard.png(ND.App.getState())).dataUrl""")
            raw2 = base64.b64decode(data2.split(',')[1])
            path = os.path.join(OUT, 'card-%s-%s.png' % (accent, char))
            open(path, 'wb').write(raw2)
            w2, h2 = png_size(raw2)
            print('✓ %s/%s %dx%d %dKB %s' % (accent, char, w2, h2, len(raw2) // 1024, path))
        if errs:
            print('✗ 콘솔 오류:', errs[:5]); fails += 1
        else:
            print('✓ 콘솔 오류 없음')

        # 변형: 목표 2개(한 줄 일기 자리) · 기록 없는 빈 상태
        variants = [
            ('two-goals', """() => { const s=ND.App.getState(); s.goals.splice(2); s.settings.accent='mint';
                s.profile.characterId='rabbit'; s.profile.characterName='몽글'; ND.Storage.save(s); ND.App.render(); }"""),
            ('fresh', """() => { const s=ND.createState(); s.onboarded=true;
                s.profile={nickname:'',characterId:'dog',characterName:'콩이'}; ND.Storage.save(s); ND.App.setState(s); }"""),
            ('one-goal', """() => { const s=ND.createState(); s.onboarded=true;
                const t=ND.Logic.todayKey();
                s.profile={nickname:'기헌',characterId:'cat',characterName:'나비'};
                function task(id,title,cat,done){ s.tasks.push({id:id,title:title,date:t,time:null,priority:'normal',category:cat,memo:'',done:!!done,doneAt:done?t+'T09:00:00.000Z':null,notify:false,createdAt:t+'T08:00:00.000Z',updatedAt:t+'T09:00:00.000Z',repeat:null,seriesId:null,isSeries:false}); }
                task('a','아침 스트레칭','health',true); task('b','보고서','work',true);
                ND.Logic.saveHabit(s,{title:'물 2L',days:[0,1,2,3,4,5,6],category:'health'});
                ND.Logic.setMood(s,t,4);
                ND.Logic.saveGoal(s,{title:'체력 키우고 건강하게 보내기',category:'health',dueDate:'2027-12-31',habitIds:[s.habits[0].id],linkCategory:true});
                s.progress.xp=860; s.progress.points=520;
                ND.Storage.save(s); ND.App.setState(s); }"""),
        ]
        for name, js in variants:
            page.evaluate(js)
            page.wait_for_timeout(250)
            d = page.evaluate("""async () => (await ND.ShareCard.png(ND.App.getState())).dataUrl""")
            raw = base64.b64decode(d.split(',')[1])
            path = os.path.join(OUT, 'card-%s.png' % name)
            open(path, 'wb').write(raw)
            print('✓ %s %dKB (IHDR %dx%d)' % (name, len(raw) // 1024, *png_size(raw)))
        b.close()
    httpd.shutdown()
    if fails:
        sys.exit(1)


if __name__ == '__main__':
    main()
