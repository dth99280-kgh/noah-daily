#!/usr/bin/env python3
"""레이아웃 점검: 여러 뷰포트에서 5개 탭 + 주요 모달의 가로 넘침·잘린 버튼·콘솔 오류를 확인합니다.
사용: python3 tools/layout_probe.py [--shots]
"""
import os, sys, json, threading, http.server, socketserver, functools
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'layout')
os.makedirs(OUT, exist_ok=True)
SHOTS = '--shots' in sys.argv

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
  task(ND.Logic.addDays(t,1),'내일 치과 예약','health',false,'hard','11:00');
  task(ND.Logic.addDays(t,-1),'어제 한 일','work',true,'normal','');
  ND.Logic.saveHabit(st,{title:'물 2L 마시기',days:[0,1,2,3,4,5,6],category:'health'});
  ND.Logic.saveHabit(st,{title:'책 10쪽 읽기',days:[0,1,2,3,4,5,6],category:'self'});
  ND.Logic.saveHabit(st,{title:'12시 전에 잠들기',days:[0,1,2,3,4,5,6],category:'health'});
  st.habitLog[ND.Logic.habitKey(st.habits[0].id, t)] = {done:true, doneAt:t+'T08:00:00.000Z'};
  ND.Logic.setMood(st,t,4); ND.Logic.setNote(st,t,'오늘은 산책을 했다. 바람이 좋았다.');
  st.progress.xp = 860; st.progress.points = 520; st.progress.lifetimePoints = 700;
  ['ht_crown','gl_round','tp_knit','fd_bed_cloud','fd_decor_bear','wp_dots','fl_grass','bg_night','theme_mint','theme_starnight','bg_blossom','wp_petal','fd_decor_petal'].forEach(id=>{ if(st.inventory.owned.indexOf(id)<0) st.inventory.owned.push(id); });
  ['bg_blossom','wp_petal','fl_grass','fd_decor_petal'].forEach(id=>{ if(st.inventory.owned.indexOf(id)<0) st.inventory.owned.push(id); });
  ND.Logic.saveGoal(st,{title:'체력 키우고 건강하게 보내기',category:'health',reason:'올해는 건강',dueDate:'2027-12-31',habitIds:[st.habits[0].id],linkCategory:true,progressMode:'auto',manual:0});
  ND.Logic.saveGoal(st,{title:'새로운 자격증 따기',category:'self',dueDate:'2027-06-30',habitIds:[],linkCategory:true,progressMode:'manual',manual:35});
  ND.Storage.save(st); ND.App.setState(st);
}"""

CHECK = """() => {
  const vw = window.innerWidth;
  const res = {vw: vw, sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
               over: [], clipped: [], tiny: []};
  function scrollableAncestor(el) {
    let p = el.parentElement;
    while (p) {
      const cs = getComputedStyle(p);
      if ((cs.overflowX === 'auto' || cs.overflowX === 'scroll') && p.getBoundingClientRect().width <= vw + 1) return p;
      if (p === document.body) break;
      p = p.parentElement;
    }
    return null;
  }
  function label(el) {
    const cls = (el.className && el.className.baseVal !== undefined) ? el.className.baseVal : (el.className || '');
    return el.tagName.toLowerCase() + (cls ? '.' + String(cls).split(' ').slice(0, 2).join('.') : '');
  }
  const scope = document.querySelectorAll('#screen *, .modal *, .toast-root *');
  const INTERACTIVE = ['BUTTON', 'A', 'INPUT', 'TEXTAREA', 'SELECT', 'LABEL'];
  scope.forEach(el => {
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) return;
    const cs = getComputedStyle(el);
    if (cs.position === 'fixed') return;
    if (cs.visibility === 'hidden' || cs.display === 'none' || Number(cs.opacity) === 0) return;
    const interactive = INTERACTIVE.indexOf(el.tagName) >= 0 || el.getAttribute('role') === 'button';
    if (r.right > vw + 1 && interactive) {
      if (!scrollableAncestor(el)) {
        res.over.push({el: label(el), right: Math.round(r.right), w: Math.round(r.width)});
      }
    }
    if (!interactive) return;
    // 잘림: overflow hidden 조상 밖으로 나간 버튼/입력
    let p = el.parentElement;
    while (p && p !== document.body) {
      const pcs = getComputedStyle(p);
      if ((pcs.overflow === 'hidden' || pcs.overflowX === 'hidden') && pcs.overflowY !== 'auto' && pcs.overflowY !== 'scroll') {
        const pr = p.getBoundingClientRect();
        if (pr.width > 0 && (r.left < pr.left - 1 || r.right > pr.right + 1)) {
          res.clipped.push({el: label(el), by: label(p), l: Math.round(r.left), r: Math.round(r.right), pl: Math.round(pr.left), pr: Math.round(pr.right)});
          break;
        }
      }
      p = p.parentElement;
    }
    if (r.width < 28 || r.height < 28) res.tiny.push({el: label(el), w: Math.round(r.width), h: Math.round(r.height)});
  });
  function uniq(arr) { const seen = {}, out = []; arr.forEach(x => { const k = JSON.stringify(x); if (!seen[k]) { seen[k] = 1; out.push(x); } }); return out; }
  res.over = uniq(res.over).slice(0, 12);
  res.clipped = uniq(res.clipped).slice(0, 12);
  res.tiny = uniq(res.tiny).slice(0, 12);
  return res;
}"""


def main():
    report = {}
    errors = []
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT))
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    fails = 0
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-dev-shm-usage', '--mute-audio'])
        for (w, h) in [(390, 844), (320, 568)]:
            ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, locale='ko-KR',
                                timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
            page = ctx.new_page()
            errs = []
            page.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
            page.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
            page.goto(base + 'index.html', wait_until='networkidle')
            page.wait_for_timeout(400)
            page.evaluate(SEED)
            page.wait_for_timeout(400)
            tag = '%dx%d' % (w, h)
            report[tag] = {}
            steps = [
                ('home', "document.querySelector('.nav-item[data-tab=\"home\"]').click()", None),
                ('calendar', "document.querySelector('.nav-item[data-tab=\"calendar\"]').click()", None),
                ('character', "document.querySelector('.nav-item[data-tab=\"character\"]').click()", None),
                ('character-wear', "document.querySelector('[data-act=\"char-tab\"][data-tab=\"wear\"]').click()", None),
                ('records', "document.querySelector('.nav-item[data-tab=\"records\"]').click()", None),
                ('stats', "document.querySelector('.nav-item[data-tab=\"stats\"]').click()", None),
                ('shop', "document.querySelector('.nav-item[data-tab=\"character\"]').click(); document.querySelector('[data-act=\"shop-open\"]').click()", 'close'),
                ('shop-room', "document.querySelector('.nav-item[data-tab=\"character\"]').click(); document.querySelector('[data-act=\"shop-open\"]').click(); document.querySelector('[data-act=\"shop-group\"][data-value=\"room\"]').click()", 'close'),
                ('settings', "document.querySelector('.nav-item[data-tab=\"home\"]').click(); document.querySelector('[data-act=\"settings-open\"]').click()", 'close'),
                ('goals', "document.querySelector('[data-act=\"goals-open\"]').click()", 'close'),
                ('review', "document.querySelector('[data-act=\"review-open\"]').click()", 'close'),
                ('share', "document.querySelector('[data-act=\"share-open\"]').click()", 'close'),
                ('focus', "document.querySelector('.nav-item[data-tab=\\\"home\\\"]').click(); document.querySelector('[data-act=\\\"focus-open\\\"].focus-link').click()", 'close'),
                ('focus-running', "document.querySelector('[data-act=\\\"focus-open\\\"].focus-link').click(); document.querySelector('[data-act=\\\"focus-preset\\\"][data-preset=\\\"break5\\\"]').click(); document.querySelector('#focus-toggle').click()", 'close'),
                ('task-editor', "document.querySelector('.task-main').click()", 'close'),
                ('diary', "document.querySelector('[data-act=\"diary-open\"]').click()", 'close'),
                ('achievements', "document.querySelector('[data-act=\"achievements-open\"]').click()", 'close'),
                ('charpick', "document.querySelector('.nav-item[data-tab=\"character\"]').click(); document.querySelector('[data-act=\"char-pick-open\"]').click()", 'close'),
            ]
            for name, js, close in steps:
                try:
                    page.evaluate("() => { " + js + " }")
                    page.wait_for_timeout(450)
                    r = page.evaluate(CHECK)
                    report[tag][name] = r
                    bad = (r['sw'] > r['cw'] + 1) or r['over'] or r['clipped']
                    if bad:
                        fails += 1
                    print('%s %-14s sw=%s cw=%s over=%d clip=%d tiny=%d' % (
                        '✗' if bad else '✓', tag + '/' + name, r['sw'], r['cw'], len(r['over']), len(r['clipped']), len(r['tiny'])))
                    if r['over']:
                        print('    over:', json.dumps(r['over'][:5], ensure_ascii=False))
                    if r['clipped']:
                        print('    clip:', json.dumps(r['clipped'][:5], ensure_ascii=False))
                    if SHOTS:
                        page.screenshot(path=os.path.join(OUT, '%s-%s.png' % (tag, name)))
                    if close:
                        page.evaluate("() => { const c=document.querySelector('[data-act=\"modal-close\"]'); if(c) c.click(); }")
                        page.wait_for_timeout(250)
                except Exception as e:
                    print('✗ %s/%s 실행 실패: %s' % (tag, name, e))
                    fails += 1
                    report[tag][name] = {'error': str(e)}
            if errs:
                print('✗ %s 콘솔 오류 %d건' % (tag, len(errs)))
                for e in errs[:6]:
                    print('   ', e)
                fails += 1
                report[tag]['console'] = errs[:10]
            ctx.close()
        b.close()
    httpd.shutdown()
    with open(os.path.join(OUT, 'report.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print('\n결과: %s' % ('문제 %d건' % fails if fails else '모든 화면 통과'))
    if fails:
        sys.exit(1)


if __name__ == '__main__':
    main()
