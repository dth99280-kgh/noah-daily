#!/usr/bin/env python3
"""1.4.1 화면 캡처: 오늘의 집중 타이머 · 이번 달 기분 분포 · 카테고리별 달성률.
결과물은 저장소 바깥 downloads/art/noah-daily-v141-*.png 에 남깁니다."""
import os
import sys
import threading
import http.server
import socketserver
import functools

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'downloads', 'art')
os.makedirs(OUT, exist_ok=True)

SEED = """() => {
  const L = ND.Logic;
  const st = ND.createState();
  st.onboarded = true;
  st.profile = {nickname:'기헌', characterId:'rabbit', characterName:'몽글'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  const t = L.todayKey();
  const P = L.addDays;
  const cats = ['work','health','home','self','social','etc'];
  const marks = [
    {title:'보고서 초안 마무리하기', cat:'work',    time:'10:00', done:true,  pri:'important'},
    {title:'오후 회의 자료 정리',   cat:'work',    time:'14:00', done:false, pri:'important'},
    {title:'영단어 20개 외우기',    cat:'self',    time:'07:30', done:true,  pri:'normal'},
    {title:'동네 한 바퀴 걷기',     cat:'health',  time:'18:30', done:false, pri:'normal'},
    {title:'장보기 목록 정리',      cat:'home',    time:'',      done:false, pri:'normal'},
    {title:'친구에게 답장하기',     cat:'social',  time:'',      done:false, pri:'normal'}
  ];
  marks.forEach(m => {
    const r = L.saveTask(st, {title: m.title, date: t, time: m.time, priority: m.pri, category: m.cat, memo: '', notify: false, repeat: null});
    if (m.done) {
      const v = L.tasksForDate(st, t).find(x => x.id === r.id);
      if (v) L.toggleTask(st, v);
    }
  });
  /* 지난 날들: 카테고리별 달성률·기분 분포가 채워지도록 */
  for (let d = 1; d <= 16; d++) {
    const key = P(t, -d);
    cats.forEach((c, i) => {
      if ((d + i) % 3 === 2) return;
      const r = L.saveTask(st, {title: c + ' 실천 ' + d, date: key, time: '', priority: 'normal', category: c, memo: '', notify: false, repeat: null});
      if ((d + i) % 3 !== 0) {
        const v = L.tasksForDate(st, key).find(x => x.id === r.id);
        if (v) L.toggleTask(st, v);
      }
    });
    const moods = [5,5,4,4,4,3,5,4,3,5,4,4,3,5,4,4];
    L.setMood(st, key, moods[d - 1]);
  }
  L.setMood(st, t, 4);
  L.setNote(st, t, '집중 타이머로 25분을 채웠다. 생각보다 잘 됐다.');
  ['물 2L 마시기','30분 걷기','책 10쪽 읽기'].forEach((title, i) =>
    L.saveHabit(st, {title: title, days: [0,1,2,3,4,5,6], category: i === 2 ? 'self' : 'health'}));
  st.habitLog[L.habitKey(st.habits[0].id, t)] = {done: true, doneAt: t + 'T07:10:00.000Z'};
  ND.Storage.save(st); ND.App.setState(st);
  return {today: t};
}"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    errs = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        page.on('pageerror', lambda e: errs.append('pageerror: %s' % e))
        page.on('console', lambda m: errs.append('console: %s' % m.text) if m.type == 'error' else None)
        page.goto(base + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(400)
        page.evaluate(SEED)
        page.wait_for_timeout(600)

        # 1) 홈 — 오늘의 집중 카드
        page.click('.nav-item[data-tab="home"]')
        page.wait_for_timeout(600)
        page.evaluate("() => { const el = document.querySelector('#focus-link'); if (el) window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 108); }")
        page.wait_for_timeout(450)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v141-home.png'))
        print('저장: noah-daily-v141-home.png')
        page.evaluate("() => window.scrollTo(0, 0)")
        page.wait_for_timeout(300)

        # 2) 집중 타이머 — 할 일 고르고 12분 남은 진행 중 모습
        page.click('.task-row[data-id] .task-focus')
        page.wait_for_timeout(400)
        page.select_option('#focus-task', index=2)
        page.click('#focus-toggle')
        page.wait_for_timeout(600)
        page.evaluate("() => ND.App.focus.setRemaining(12 * 60 + 34)")
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v141-focus.png'))
        print('저장: noah-daily-v141-focus.png')

        # 3) 집중 완료 모습
        page.evaluate("() => ND.App.focus.setRemaining(1)")
        page.wait_for_timeout(1900)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v141-focus-done.png'))
        print('저장: noah-daily-v141-focus-done.png')
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(300)

        # 4) 통계 — 기분 분포 + 카테고리별 달성률 (축하 연출이 사라진 뒤 새로 열어 담백하게)
        page.goto(base + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(600)
        page.click('.nav-item[data-tab="stats"]')
        page.wait_for_timeout(700)
        page.evaluate("() => { const el = document.querySelector('#mood-dist'); if (el) window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 92); }")
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v141-stats.png'))
        print('저장: noah-daily-v141-stats.png')
        page.evaluate("() => { const el = document.querySelector('#cat-rate'); if (el) window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 92); }")
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v141-category.png'))
        print('저장: noah-daily-v141-category.png')

        b.close()
    httpd.shutdown()
    if errs:
        print('콘솔/페이지 오류 %d건:' % len(errs))
        for e in errs[:8]:
            print(' ', e)
        sys.exit(1)
    print('캡처 완료 (오류 0)')


if __name__ == '__main__':
    main()
