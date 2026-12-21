#!/usr/bin/env python3
"""NOAH Daily 1.4.0 신규 검증: 월간 달성 히트맵 · 날짜별 상세 · 내일로 미루기 ·
습관 요일 반복 · 캐릭터 쓰다듬기·가구 터치 반응 · 레이아웃 · 저장 호환."""
import os
import re
import sys
import threading
import http.server
import socketserver
import functools

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v14test')
os.makedirs(OUT, exist_ok=True)

issues, checks = [], []
step = {'name': 'boot'}

# ── 시드: 히트맵 (오늘 2/3 · -1 0/1 · -2 1/1 · -3 루틴 없음) + 기분/일기
SEED_HEAT = """() => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname:'기헌', characterId:'cat', characterName:'나비'};
  const t = ND.Logic.todayKey();
  const P = ND.Logic.addDays;
  function task(id, dateKey, done) {
    st.tasks.push({id:id, title:'할 일 '+id, date:dateKey, time:null, priority:'normal', category:'etc',
      memo:'', done:!!done, doneAt: done?dateKey+'T09:00:00.000Z':null, notify:false,
      createdAt:dateKey+'T08:00:00.000Z', updatedAt:dateKey+'T09:00:00.000Z', repeat:null, seriesId:null, isSeries:false});
    if (done) st.ledger['task:'+id] = {xp:10, points:5, kind:'task', reason:'할 일 '+id, date:dateKey, at:dateKey+'T09:00:00.000Z'};
  }
  task('h0a', t, true); task('h0b', t, false);
  ND.Logic.saveHabit(st, {title:'매일 물', days:[0,1,2,3,4,5,6], category:'health'});
  st.habitLog[ND.Logic.habitKey(st.habits[0].id, t)] = {done:true, doneAt:t+'T08:00:00.000Z'};
  task('h2a', P(t,-2), true);
  task('h1a', P(t,-1), false);
  ND.Logic.setMood(st, t, 4); ND.Logic.setNote(st, t, '오늘은 산책을 했다. 바람이 좋았다.');
  st.progress.xp = 0; st.progress.points = 0; st.progress.lifetimePoints = 0;
  ND.Storage.save(st); ND.App.setState(st);
}"""

SEED_BASE = """() => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname:'기헌', characterId:'cat', characterName:'나비'};
  ND.Storage.save(st); ND.App.setState(st);
}"""

# ── 시드: 내일로 (오늘 미완료 1 · 오늘 완료 1 · 내일 할 일 1 · 매일 반복 1)
SEED_LATER = """() => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname:'기헌', characterId:'cat', characterName:'나비'};
  const t = ND.Logic.todayKey();
  const P = ND.Logic.addDays;
  function task(id, dateKey, done, title) {
    st.tasks.push({id:id, title:title, date:dateKey, time:null, priority:'normal', category:'etc',
      memo:'', done:!!done, doneAt: done?dateKey+'T09:00:00.000Z':null, notify:false,
      createdAt:dateKey+'T08:00:00.000Z', updatedAt:dateKey+'T09:00:00.000Z', repeat:null, seriesId:null, isSeries:false});
  }
  task('p1', t, false, '미룰 일');
  task('p2', t, true, '이미 끝난 일');
  task('p3', P(t,1), false, '내일 일');
  const res = ND.Logic.saveTask(st, {title:'매일 스트레칭', date:P(t,-7), priority:'normal',
    category:'health', memo:'', notify:false, repeat:{freq:'daily', interval:1}});
  const wd = ND.Logic.weekdayOf(t);
  const res2 = ND.Logic.saveTask(st, {title:'주 1회 회의 준비', date:P(t,-7), priority:'normal',
    category:'work', memo:'', notify:false, repeat:{freq:'weekdays', interval:1, days:[wd]}});
  ND.Storage.save(st); ND.App.setState(st);
  return {seriesId: res.id, weeklyId: res2.id};
}"""


def ok(m):
    checks.append(m)
    print('  ✓', m)


def bad(m):
    issues.append(m)
    print('  ✗', m)


def mark(name):
    step['name'] = name
    print('·', name)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def shot(page, name):
    path = os.path.join(OUT, name + '.png')
    try:
        page.screenshot(path=path)
    except Exception:
        pass
    return path


def overflow(page):
    return page.evaluate("() => { const d = document.documentElement; return {sw: d.scrollWidth, cw: d.clientWidth}; }")


def main():
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    errs = []

    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-dev-shm-usage', '--mute-audio'])
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        page.on('pageerror', lambda e: errs.append('[%s] pageerror: %s' % (step['name'], e)))
        page.on('console', lambda m: errs.append('[%s] %s' % (step['name'], m.text)) if m.type == 'error' else None)
        page.goto(base + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(400)

        # ── 1. 버전 · 빌드
        mark('1. 버전')
        ver = page.evaluate("() => ND.APP.version")
        sw = page.evaluate("() => fetch('sw.js').then(r => r.text())")
        dist_txt = open(os.path.join(ROOT, 'dist', 'noah-daily.html'), encoding='utf-8').read()
        if ver in ('1.4.0','1.4.1','1.5.0','1.5.1','1.6.0','1.7.0','1.8.0','1.9.1','1.11.0','1.26.0'):
            ok('앱 버전 %s' % ver)
        else:
            bad('버전 표시 이상: %s' % ver)
        m = re.search(r"const VERSION = '([^']+)'", sw)
        if m and m.group(1) in ('noah-daily-v1.4.0-1','noah-daily-v1.4.1-1','noah-daily-v1.5.0-1','noah-daily-v1.5.1-1','noah-daily-v1.6.0-1','noah-daily-v1.8.0-1','noah-daily-v1.9.1-1','noah-daily-v1.26.0-1'):
            ok('서비스워커 캐시 %s' % (m.group(1) if m else ''))
        else:
            bad('서비스워커 캐시 버전 이상: %s' % (m.group(1) if m else '없음'))
        need = ['HABIT_PRESETS', 'PAT_LINES', 'postponeTask', 'dayHeat', 'furni-hit', 'day-chip', "version: '1.26.0'"]
        miss = [n for n in need if n not in dist_txt]
        if miss:
            bad('dist 단일 파일에 빠진 내용: %s' % ', '.join(miss))
        else:
            ok('dist 단일 파일에 1.4.x 기능 6종 포함 (%.0fKB)' % (os.path.getsize(os.path.join(ROOT, 'dist', 'noah-daily.html')) / 1024))

        # ── 2. 히트맵 계산
        mark('2. 히트맵 계산')
        page.evaluate(SEED_HEAT)
        page.wait_for_timeout(500)
        h = page.evaluate("""() => {
          const s = ND.App.getState();
          const t = ND.Logic.todayKey();
          const P = ND.Logic.addDays;
          const pack = k => { const x = ND.Logic.dayHeat(s, k); return {lv:x.level, r:Math.round(x.rate*100), d:x.done, n:x.total, empty:x.empty}; };
          const mh = ND.Logic.monthHeat(s, ND.Logic.parseKey(t).getFullYear(), ND.Logic.parseKey(t).getMonth());
          return {today: pack(t), m1: pack(P(t,-1)), m2: pack(P(t,-2)), m3: pack(P(t,-3)),
                  month: {active: mh.active, perfect: mh.perfect, avg: Math.round(mh.avgRate*100),
                          last: mh.days.length ? mh.days[mh.days.length-1].key : null, today: t}};
        }""")
        if h['today'] == {'lv': 3, 'r': 67, 'd': 2, 'n': 3, 'empty': False}:
            ok('오늘 히트 2/3 완료 → 67% · 3단계')
        else:
            bad('오늘 히트 계산 이상: %s' % h['today'])
        if h['m2']['lv'] == 4 and h['m2']['r'] == 100:
            ok('그제 히트 1/1 완료 → 100% · 4단계(가장 진함)')
        else:
            bad('그제 히트 계산 이상: %s' % h['m2'])
        if h['m1']['lv'] == 0 and h['m1']['n'] == 1 and h['m1']['d'] == 0:
            ok('어제 히트 0/1 → 0단계(안 한 날)')
        else:
            bad('어제 히트 계산 이상: %s' % h['m1'])
        if h['m3']['empty'] and h['m3']['lv'] == 0:
            ok('루틴 없던 날은 빈 칸(0단계 · empty)')
        else:
            bad('빈 날 계산 이상: %s' % h['m3'])
        if h['month']['active'] == 2 and h['month']['perfect'] == 1 and h['month']['last'] == h['month']['today']:
            ok('월 요약: 실천 2일 · 완벽한 날 1일 · 집계는 오늘까지 (평균 %d%%)' % h['month']['avg'])
        else:
            bad('월 요약 이상: %s' % h['month'])

        # ── 3. 캘린더 히트맵 화면
        mark('3. 캘린더 히트맵')
        page.click('[data-act="tab"][data-tab="calendar"]')
        page.wait_for_timeout(500)
        dom = page.evaluate("""() => {
          const t = ND.Logic.todayKey(); const P = ND.Logic.addDays;
          const cell = k => document.querySelector('.cal-cell[data-key="' + k + '"]');
          const c = cell(t), c2 = cell(P(t,-2)), c1 = cell(P(t,-1));
          const levels = Array.from(document.querySelectorAll('.cal-cell')).map(x => x.getAttribute('data-heat'));
          return {today: c ? c.getAttribute('data-heat') : null,
                  m2: c2 ? c2.getAttribute('data-heat') : null,
                  m1: c1 ? c1.getAttribute('data-heat') : null,
                  cells: levels.length, missing: levels.filter(v => v === null).length,
                  swatches: document.querySelectorAll('.cal-legend--heat .cal-legend__sw').length,
                  legend: !!document.querySelector('.cal-legend--heat'),
                  sum: (document.querySelector('.heat-sum') || {}).textContent || '',
                  label: c ? c.getAttribute('aria-label') : ''};
        }""")
        if dom['today'] == '3' and dom['m2'] == '4' and dom['m1'] == '0':
            ok('날짜 칸마다 히트 단계 표시 (오늘 3 · 그제 4 · 어제 0)')
        else:
            bad('칸 히트 단계 이상: %s' % dom)
        if dom['cells'] >= 28 and dom['missing'] == 0:
            ok('모든 날짜 칸(%d개)에 data-heat 있음' % dom['cells'])
        else:
            bad('히트 속성 누락: %d칸 중 %d개' % (dom['cells'], dom['missing']))
        if dom['legend'] and dom['swatches'] == 5:
            ok('히트맵 범례 5단계 표시')
        else:
            bad('범례 이상: %s' % dom['legend'])
        if '2' in dom['sum'] and '일 실천' in dom['sum'] and '완벽한 날' in dom['sum']:
            ok('월 요약 줄: "2일 실천 · 평균 …% · 완벽한 날 …"')
        else:
            bad('월 요약 줄 이상: %s' % dom['sum'])
        if '달성 67%' in dom['label']:
            ok('날짜 칸 이름에 달성률 포함 (%s)' % dom['label'])
        else:
            bad('칸 aria-label 이상: %s' % dom['label'])
        shot(page, '01-calendar-heatmap')

        # ── 4. 날짜별 상세 모아보기
        mark('4. 날짜 상세')
        page.click('.cal-cell.is-today')
        page.wait_for_timeout(400)
        detail = page.evaluate("""() => {
          const panel = document.querySelector('.day-panel');
          const chips = Array.from(panel.querySelectorAll('.day-chip')).map(x => x.textContent.replace(/\\s+/g, ' ').trim());
          return {chips: chips,
                  tasks: panel.querySelectorAll('.task-row').length,
                  habits: panel.querySelectorAll('.habit-chip').length,
                  note: (panel.querySelector('.note-card__text') || {}).textContent || '',
                  rate: (panel.querySelector('.day-chip--rate') || {}).getAttribute ? panel.querySelector('.day-chip--rate').getAttribute('data-heat') : '',
                  date: (panel.querySelector('.day-panel__date') || {}).textContent || '',
                  later: panel.querySelectorAll('.task-later').length};
        }""")
        joined = ' | '.join(detail['chips'])
        if len(detail['chips']) == 5 and '달성 67%' in joined and '1/2' in joined and '1/1' in joined and '좋음' in joined and '한 줄 일기' in joined:
            ok('상세 요약 칩 5개 (달성 67% · 할 일 1/2 · 습관 1/1 · 기분 · 일기)')
        else:
            bad('상세 칩 이상: %s' % joined)
        if detail['tasks'] == 2 and detail['habits'] == 1 and '산책' in detail['note']:
            ok('상세: 할 일 2개 · 습관 1개 · 한 줄 일기 원문 표시')
        else:
            bad('상세 내용 이상: %s' % detail)
        if detail['rate'] == '3' and detail['later'] == 1:
            ok('상세 칩이 히트 단계(3) 공유 · 미완료 할 일에 내일 버튼')
        else:
            bad('상세 칩/내일 버튼 이상: %s' % detail)
        shot(page, '02-day-detail')

        page.evaluate("() => { const k = ND.Logic.addDays(ND.Logic.todayKey(), -2); document.querySelector('.cal-cell[data-key=\"' + k + '\"]').click(); }")
        page.wait_for_timeout(400)
        other = page.evaluate("""() => ({
          sub: (document.querySelector('.day-panel__sub') || {}).textContent || '',
          note: (document.querySelector('.day-panel .note-card__text') || {}).textContent || '',
          chips: Array.from(document.querySelectorAll('.day-panel .day-chip')).map(x => x.textContent.replace(/\\s+/g, ' ').trim())
        })""")
        if '할 일 1/1 완료' in other['sub'] and '아직 기록이 없어요' in other['note']:
            ok('다른 날짜를 누르면 그날 내용으로 바뀜 (%s)' % other['sub'])
        else:
            bad('날짜 전환 이상: %s' % other)

        # ── 5. 내일로 미루기
        mark('5. 내일로 미루기')
        series = page.evaluate(SEED_LATER)
        page.wait_for_timeout(500)
        page.click('[data-act="tab"][data-tab="home"]')
        page.wait_for_timeout(400)
        btns = page.evaluate("""() => Array.from(document.querySelectorAll('.task-later')).map(x => x.getAttribute('data-id'))""")
        t0 = page.evaluate("() => ND.Logic.todayKey()")
        series_id = series['seriesId']
        weekly_id = series['weeklyId']
        if len(btns) == 3 and 'p1' in btns and (series_id + '|' + t0) in btns and (weekly_id + '|' + t0) in btns:
            ok('미완료·오늘 이하 할 일에만 「내일」 버튼 (완료·내일 일에는 없음)')
        else:
            bad('내일 버튼 노출 이상: %s' % btns)
        page.click('.task-later[data-id="p1"]')
        page.wait_for_timeout(500)
        moved = page.evaluate("""() => {
          const s = ND.App.getState();
          const t = ND.Logic.todayKey();
          const p1 = s.tasks.filter(x => x.id === 'p1')[0];
          const toast = document.querySelectorAll('.toast');
          return {date: p1.date, tomorrow: ND.Logic.addDays(t,1), pairs: (p1.memo||'') + (p1.time||'') === '',
                  toast: toast.length ? toast[toast.length-1].textContent : '',
                  onHome: !!document.querySelector('.task-later[data-id="p1"]')};
        }""")
        if moved['date'] == moved['tomorrow']:
            ok('원탭으로 날짜가 내일(%s)로 이동' % moved['date'])
        else:
            bad('날짜 이동 실패: %s' % moved)
        if '내일로 옮겼어요' in moved['toast']:
            ok('토스트 "내일로 옮겼어요" + 되돌리기 안내')
        else:
            bad('토스트 이상: %s' % moved['toast'])
        if not moved['onHome']:
            ok('오늘 목록에서는 사라짐')
        else:
            bad('오늘 목록에 그대로 남음')
        page.evaluate("""() => { const t = document.querySelectorAll('.toast'); if (t.length) t[t.length-1].click(); }""")
        page.wait_for_timeout(400)
        undone = page.evaluate("() => ND.App.getState().tasks.filter(x => x.id === 'p1')[0].date")
        if undone == t0:
            ok('토스트를 누르면 원래 날짜(오늘)로 되돌림')
        else:
            bad('되돌리기 실패: %s' % undone)

        # 매일 반복: 내일에 같은 회차가 이미 있어 오늘 회차만 건너뜀
        page.click('.task-later[data-id="%s|%s"]' % (series_id, t0))
        page.wait_for_timeout(500)
        occ = page.evaluate("""() => {
          const s = ND.App.getState();
          const t = ND.Logic.todayKey();
          const P = ND.Logic.addDays;
          const rec = s.occurrences['%s|' + t] || null;
          const moved = s.tasks.filter(x => x.title === '매일 스트레칭' && x.date === P(t,1));
          const toast = document.querySelectorAll('.toast');
          return {skipped: rec ? !!rec.skipped : null, moved: moved.length,
                  today: ND.Logic.tasksForDate(s, t).map(x => x.title),
                  tomorrow: ND.Logic.tasksForDate(s, P(t,1)).map(x => x.title),
                  other: ND.Logic.tasksForDate(s, P(t,3)).map(x => x.title),
                  toast: toast.length ? toast[toast.length-1].textContent : ''};
        }""" % series_id)
        if occ['skipped'] and occ['moved'] == 0 and '매일 스트레칭' not in occ['today']:
            ok('매일 반복: 내일에 같은 회차가 있어 오늘 회차만 건너뜀 (중복 생성 없음)')
        else:
            bad('매일 반복 건너뛰기 이상: %s' % occ)
        if occ['tomorrow'].count('매일 스트레칭') == 1 and '매일 스트레칭' in occ['other']:
            ok('내일 회차 1개만 남고 다음 회차(3일 뒤)도 그대로')
        else:
            bad('반복 유지 이상: %s' % occ)
        if '건너뛰었어요' in occ['toast']:
            ok('토스트로 "오늘 회차만 건너뛰었어요" 안내')
        else:
            bad('토스트 안내 이상: %s' % occ['toast'])
        page.wait_for_timeout(200)
        page.evaluate("""() => { const t = document.querySelectorAll('.toast'); if (t.length) t[t.length-1].click(); }""")
        page.wait_for_timeout(400)
        occ2 = page.evaluate("""() => {
          const s = ND.App.getState();
          const t = ND.Logic.todayKey();
          const rec = s.occurrences['%s|' + t] || null;
          return {skipped: rec ? !!rec.skipped : null,
                  today: ND.Logic.tasksForDate(s, t).map(x => x.title)};
        }""" % series_id)
        if occ2['skipped'] is False and '매일 스트레칭' in occ2['today']:
            ok('건너뛰기 되돌리기: 오늘 회차 복귀')
        else:
            bad('건너뛰기 되돌리기 이상: %s' % occ2)

        # 주 1회(오늘 요일) 반복: 내일에 같은 회차가 없어 별도 할 일로 이동
        page.click('.task-later[data-id="%s|%s"]' % (weekly_id, t0))
        page.wait_for_timeout(500)
        occ3 = page.evaluate("""() => {
          const s = ND.App.getState();
          const t = ND.Logic.todayKey();
          const P = ND.Logic.addDays;
          const rec = s.occurrences['%s|' + t] || null;
          const moved = s.tasks.filter(x => x.title === '주 1회 회의 준비' && x.date === P(t,1));
          return {skipped: rec ? !!rec.skipped : null, moved: moved.length,
                  repeat: moved.length ? moved[0].repeat : 'x',
                  today: ND.Logic.tasksForDate(s, t).map(x => x.title),
                  tomorrow: ND.Logic.tasksForDate(s, P(t,1)).map(x => x.title)};
        }""" % weekly_id)
        if occ3['skipped'] and occ3['moved'] == 1 and occ3['repeat'] is None:
            ok('주 1회 반복: 그 회차만 건너뛰고 내일로 별도 할 일 생성 (반복 아님)')
        else:
            bad('회차 이동 이상: %s' % occ3)
        if '주 1회 회의 준비' not in occ3['today'] and occ3['tomorrow'].count('주 1회 회의 준비') == 1:
            ok('오늘 목록에서 빠지고 내일 목록에 1개로 표시')
        else:
            bad('회차 표시 이상: %s' % occ3)
        page.wait_for_timeout(200)
        page.evaluate("""() => { const t = document.querySelectorAll('.toast'); if (t.length) t[t.length-1].click(); }""")
        page.wait_for_timeout(400)
        occ4 = page.evaluate("""() => {
          const s = ND.App.getState();
          const t = ND.Logic.todayKey();
          const rec = s.occurrences['%s|' + t] || null;
          const P = ND.Logic.addDays;
          return {skipped: rec ? !!rec.skipped : null,
                  moved: s.tasks.filter(x => x.title === '주 1회 회의 준비' && x.date === P(t,1)).length,
                  today: ND.Logic.tasksForDate(s, t).map(x => x.title)};
        }""" % weekly_id)
        if occ4['skipped'] is False and occ4['moved'] == 0 and '주 1회 회의 준비' in occ4['today']:
            ok('회차 이동 되돌리기: 임시 할 일 삭제 · 원래 회차 복귀')
        else:
            bad('회차 되돌리기 이상: %s' % occ4)
        shot(page, '03-postpone')

        # ── 6. 습관 요일 반복
        mark('6. 습관 요일 반복')
        page.evaluate(SEED_BASE)
        page.wait_for_timeout(400)
        page.click('[data-act="tab"][data-tab="home"]')
        page.wait_for_timeout(300)
        page.click('[data-act="habit-new"]')
        page.wait_for_timeout(400)
        if page.locator('[data-act="habit-preset"]').count() == 3:
            ok('습관 편집에 반복 프리셋 3개 (매일·평일·주말)')
        else:
            bad('프리셋 버튼 수 이상')
        page.click('[data-act="habit-preset"][data-preset="weekday"]')
        page.wait_for_timeout(300)
        days_preset = page.evaluate("""() => Array.from(document.querySelectorAll('.opt--day.is-active')).map(x => x.getAttribute('data-day')).sort()""")
        hint = page.locator('.field__hint').first.inner_text()
        if days_preset == ['1', '2', '3', '4', '5'] and '평일' in hint:
            ok('「평일」 선택 → 월~금 5일 · 안내 문구 "평일에만 …"')
        else:
            bad('평일 프리셋 이상: %s / %s' % (days_preset, hint))
        shot(page, '04-habit-preset')
        page.fill('#h-title', '출근 전 스트레칭')
        page.click('[data-act="habit-save"]')
        page.wait_for_timeout(500)
        # 주말에는 평일 습관만 있을 때 홈에 「습관 관리」 버튼이 없으므로(오늘의 습관 비어 있음) 빈 상태의 「습관 추가」로 연다
        if page.locator('[data-act="habit-manage"]').count():
            page.click('[data-act="habit-manage"]')
            page.wait_for_timeout(400)
            page.click('[data-act="habit-new"]')
        else:
            page.click('[data-act="habit-new"]')
        page.wait_for_timeout(300)
        page.click('[data-act="habit-preset"][data-preset="weekend"]')
        page.wait_for_timeout(200)
        page.fill('#h-title', '주말 산책')
        page.click('[data-act="habit-save"]')
        page.wait_for_timeout(500)
        hab = page.evaluate("""() => {
          const s = ND.App.getState();
          return s.habits.map(h => ({title:h.title, days:h.days.slice().sort()}));
        }""")
        expect = [{'title': '출근 전 스트레칭', 'days': [1, 2, 3, 4, 5]}, {'title': '주말 산책', 'days': [0, 6]}]
        if hab == expect:
            ok('저장된 반복 요일: 평일 [1~5] · 주말 [0,6]')
        else:
            bad('저장 요일 이상: %s' % hab)
        sched = page.evaluate("""() => {
          const s = ND.App.getState();
          const t = ND.Logic.todayKey();
          const P = ND.Logic.addDays;
          let sat = t;
          for (let i = 0; i < 7; i++) { if (ND.Logic.weekdayOf(P(t,i)) === 6) { sat = P(t,i); break; } }
          let mon = t;
          for (let i = 0; i < 7; i++) { if (ND.Logic.weekdayOf(P(t,i)) === 1) { mon = P(t,i); break; } }
          const list = k => ND.Logic.habitsForDate(s, k).map(x => x.habit.title);
          const wk = ND.Logic.habitRangeStats(s, s.habits[0], mon, P(mon,6));
          const we = ND.Logic.habitRangeStats(s, s.habits[1], mon, P(mon,6));
          return {sat: list(sat), mon: list(mon), wk: wk.scheduled, we: we.scheduled,
                  labels: s.habits.map(h => ND.Logic.habitDaysLabel(h.days))};
        }""")
        if '주말 산책' in sched['sat'] and '출근 전 스트레칭' not in sched['sat']:
            ok('토요일 목록: 주말 습관만 (평일 습관 제외)')
        else:
            bad('토요일 목록 이상: %s' % sched['sat'])
        if '출근 전 스트레칭' in sched['mon'] and '주말 산책' not in sched['mon']:
            ok('월요일 목록: 평일 습관만')
        else:
            bad('월요일 목록 이상: %s' % sched['mon'])
        if sched['wk'] == 5 and sched['we'] == 2:
            ok('달성률 모수: 평일 습관 주 5회 · 주말 습관 주 2회만 계산')
        else:
            bad('달성률 모수 이상: 평일 %s · 주말 %s' % (sched['wk'], sched['we']))
        if sched['labels'] == ['평일', '주말']:
            ok('요일 문구 "평일" · "주말"')
        else:
            bad('요일 문구 이상: %s' % sched['labels'])

        # 직접 고른 요일 + 기존 습관(매일) 호환
        custom = page.evaluate("""() => {
          const s = ND.App.getState();
          const r = ND.Logic.saveHabit(s, {title:'월수금 근력', days:[1,3,5], category:'health'});
          ND.Storage.save(s); ND.App.setState(s);
          const raw = {app:'NOAH Daily', schemaVersion:2, onboarded:true, profile:{characterId:'cat'},
            tasks:[], habits:[{id:'old1', title:'예전 습관', category:'health', createdAt:'2026-01-01T00:00:00.000Z'}],
            habitLog:{}, logs:{}, ledger:{}, occurrences:{}, progress:{xp:0,points:0}, settings:{}};
          const v = ND.Storage.validate(raw, {silent:true});
          return {label: ND.Logic.habitDaysLabel([1,3,5]), preset: ND.Logic.habitPresetOf([1,3,5]),
                  oldDays: v.ok ? v.state.habits[0].days : null, oldLabel: v.ok ? ND.Logic.habitDaysLabel(v.state.habits[0].days) : ''};
        }""")
        if custom['label'] == '월·수·금요일' and custom['preset'] == 'custom':
            ok('직접 고른 요일 "월·수·금요일" · 프리셋 custom')
        else:
            bad('직접 요일 문구 이상: %s' % custom)
        if custom['oldDays'] == [0, 1, 2, 3, 4, 5, 6] and custom['oldLabel'] == '매일':
            ok('기존 습관(요일 정보 없음)은 「매일」로 호환')
        else:
            bad('기존 습관 호환 이상: %s' % custom)
        shot(page, '05-habit-list')

        # ── 7. 쓰다듬기 · 가구 터치
        mark('7. 쓰다듬기 · 가구 반응')
        page.evaluate(SEED_BASE)
        page.wait_for_timeout(400)
        page.click('[data-act="tab"][data-tab="home"]')
        page.wait_for_timeout(300)
        if page.locator('.hero__stage.is-tappable').count() == 1 and page.locator('.pat-hint').count() == 1:
            ok('홈 캐릭터를 누를 수 있음 (쓰다듬기 안내 표시)')
        else:
            bad('홈 캐릭터 터치 영역 이상')
        page.click('.hero__stage')
        page.wait_for_timeout(350)
        pat = page.evaluate("""() => {
          const s = ND.App.getState();
          const t = ND.Logic.todayKey();
          const b = document.querySelector('.hero__bubble');
          return {xp: s.progress.xp, ledger: s.ledger['pat:'+t] ? s.ledger['pat:'+t].kind : null,
                  hearts: document.querySelectorAll('.pat-heart').length,
                  cheer: b.classList.contains('is-cheer'), text: b.textContent,
                  hint: document.querySelectorAll('.pat-hint').length,
                  pool: ND.PAT_LINES.char.indexOf(b.textContent) >= 0};
        }""")
        if pat['xp'] == 5 and pat['ledger'] == 'pat':
            ok('첫 쓰다듬기 → +5 XP (원장 키 pat:오늘)')
        else:
            bad('쓰다듬기 보상 이상: %s' % pat)
        if pat['hearts'] >= 4 and pat['cheer'] and pat['pool']:
            ok('하트 %d개 + 말풍선 반응 "%s"' % (pat['hearts'], pat['text']))
        else:
            bad('쓰다듬기 연출 이상: %s' % pat)
        if pat['hint'] == 0:
            ok('보너스를 받은 뒤에는 안내 배지가 사라짐')
        else:
            bad('안내 배지가 남아 있음')
        shot(page, '06-home-pat')
        page.click('.hero__stage')
        page.wait_for_timeout(350)
        again = page.evaluate("() => ({xp: ND.App.getState().progress.xp, hearts: document.querySelectorAll('.pat-heart').length, cheer: document.querySelector('.hero__bubble').classList.contains('is-cheer')})")
        if again['xp'] == 5 and again['hearts'] >= 4 and again['cheer']:
            ok('두 번째 쓰다듬기는 연출만, 보너스 중복 없음 (XP 5 유지)')
        else:
            bad('중복 지급 의심: %s' % again)

        page.evaluate(SEED_BASE)
        page.wait_for_timeout(300)
        page.click('[data-act="tab"][data-tab="character"]')
        page.wait_for_timeout(500)
        room = page.evaluate("""() => ({
          bubble: (document.querySelector('.room-bubble') || {}).textContent || '',
          furni: Array.from(document.querySelectorAll('.furni-hit')).map(x => x.getAttribute('data-slot')),
          charHit: document.querySelectorAll('.char-hit').length,
          slots: ['light','decorA','bed','desk','chair','decorB'].filter(k => ND.App.getState().inventory.room[k]).length
        })""")
        if room['bubble'] == page.evaluate("() => ND.PAT_LINES.hint") and room['charHit'] == 1:
            ok('캐릭터 방에 안내 말풍선 · 캐릭터 터치 영역')
        else:
            bad('방 말풍선/터치 영역 이상: %s' % room)
        if len(room['furni']) == room['slots'] and 'bed' in room['furni']:
            ok('배치된 가구 %d개 모두 터치 가능 (%s)' % (len(room['furni']), ', '.join(room['furni'])))
        else:
            bad('가구 터치 영역 이상: %s' % room)

        # 키보드(Enter)로도 반응
        page.focus('.char-hit')
        page.keyboard.press('Enter')
        page.wait_for_timeout(400)
        kb = page.evaluate("""() => {
          const s = ND.App.getState();
          const t = ND.Logic.todayKey();
          return {xp: s.progress.xp, bubble: document.querySelector('.room-bubble').textContent,
                  cheer: document.querySelector('.room-bubble').classList.contains('is-cheer'),
                  inPool: ND.PAT_LINES.char.indexOf(document.querySelector('.room-bubble').textContent) >= 0};
        }""")
        if kb['xp'] == 5 and kb['cheer'] and kb['inPool']:
            ok('키보드 Enter로도 쓰다듬기 반응 + 보너스')
        else:
            bad('키보드 반응 이상: %s' % kb)

        page.click('.furni-hit[data-slot="bed"]', force=True)
        page.wait_for_timeout(400)
        bed = page.evaluate("""() => {
          const s = ND.App.getState();
          const t = ND.Logic.todayKey();
          return {xp: s.progress.xp, bubble: document.querySelector('.room-bubble').textContent,
                  inPool: ND.PAT_LINES.bed.indexOf(document.querySelector('.room-bubble').textContent) >= 0,
                  hearts: document.querySelectorAll('.pat-heart').length};
        }""")
        if bed['inPool'] and bed['hearts'] >= 4:
            ok('침대를 누르면 가구 전용 대사 + 하트 "%s"' % bed['bubble'])
        else:
            bad('가구 반응 이상: %s' % bed)
        if bed['xp'] == 5:
            ok('가구 터치도 하루 1회 보너스만 (XP 5 유지)')
        else:
            bad('가구 보너스 중복: %s' % bed)
        shot(page, '07-room-touch')

        page.click('.furni-hit[data-slot="desk"] .furni-hit__area')
        page.wait_for_timeout(300)
        desk = page.evaluate("() => ({bubble: document.querySelector('.room-bubble').textContent, inPool: ND.PAT_LINES.desk.indexOf(document.querySelector('.room-bubble').textContent) >= 0})")
        if desk['inPool']:
            ok('다른 가구(책상)는 그 가구의 대사로 반응')
        else:
            bad('가구별 대사 이상: %s' % desk)

        # ── 8. 레이아웃
        mark('8. 레이아웃')
        for w, hh in [(390, 844), (320, 568)]:
            c = b.new_context(viewport={'width': w, 'height': hh}, device_scale_factor=2, locale='ko-KR',
                              timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
            pg = c.new_page()
            pg.on('pageerror', lambda e: errs.append('[layout %d] pageerror: %s' % (w, e)))
            pg.on('console', lambda m: errs.append('[layout %d] %s' % (w, m.text)) if m.type == 'error' else None)
            pg.goto(base + 'index.html', wait_until='networkidle')
            pg.evaluate(SEED_HEAT)
            pg.wait_for_timeout(400)
            home = overflow(pg)
            pg.click('[data-act="tab"][data-tab="calendar"]')
            pg.wait_for_timeout(400)
            cal = overflow(pg)
            fits = pg.evaluate("""() => {
              const grid = document.querySelector('.cal-grid').getBoundingClientRect();
              const chips = Array.from(document.querySelectorAll('.day-chip')).every(x => { const r = x.getBoundingClientRect(); return r.left >= -1 && r.right <= window.innerWidth + 1; });
              const later = Array.from(document.querySelectorAll('.task-later')).every(x => { const r = x.getBoundingClientRect(); return r.left >= -1 && r.right <= window.innerWidth + 1 && r.width >= 40; });
              return {grid: grid.left >= -1 && grid.right <= window.innerWidth + 1, chips: chips, later: later};
            }""")
            pg.click('[data-act="tab"][data-tab="character"]')
            pg.wait_for_timeout(400)
            ch = overflow(pg)
            if home['sw'] <= home['cw'] and cal['sw'] <= cal['cw'] and ch['sw'] <= ch['cw']:
                ok('%d×%d 가로 넘침 0 (홈 %d=%d · 캘린더 %d=%d · 캐릭터 %d=%d)' % (
                    w, hh, home['sw'], home['cw'], cal['sw'], cal['cw'], ch['sw'], ch['cw']))
            else:
                bad('%d×%d 가로 넘침: 홈 %s · 캘린더 %s · 캐릭터 %s' % (w, hh, home, cal, ch))
            if fits['grid'] and fits['chips'] and fits['later']:
                ok('%d×%d 히트맵 격자·상세 칩·내일 버튼 화면 안' % (w, hh))
            else:
                bad('%d×%d 요소 폭 이상: %s' % (w, hh, fits))
            if w == 320:
                shot(pg, '08-320-calendar')
            c.close()

        # ── 9. 저장 호환
        mark('9. 저장 호환')
        compat = page.evaluate("""() => {
          const t = ND.Logic.todayKey();
          const raw = {app:'NOAH Daily', schemaVersion:2, onboarded:true,
            profile:{nickname:'기헌', characterId:'fox', characterName:'여우'},
            tasks:[{id:'c1', title:'1.3.0 할 일', date:t, priority:'normal', category:'etc', done:true}],
            habits:[{id:'h1', title:'1.3.0 습관', days:[0,1,2,3,4,5,6], category:'health', createdAt:'2026-12-01T00:00:00.000Z'}],
            habitLog:{}, logs:{}, occurrences:{}, achievements:{},
            ledger:{'task:c1':{xp:10, points:5, kind:'task', reason:'', date:t}},
            progress:{xp:10, points:5, lifetimePoints:5, bestLevel:1},
            settings:{mode:'system', accent:'peach', animations:'full'}};
          raw.ledger['pat:'+t] = {xp:5, points:0, kind:'pat', reason:'쓰다듬기 보너스', date:t};
          const v = ND.Storage.validate(raw, {silent:true});
          if (!v.ok) return {ok:false, errors:v.errors};
          ND.App.setState(v.state);
          const s = ND.App.getState();
          const ex = ND.Storage.exportJSON(s);
          const back = ND.Storage.parseBackup(ex.text);
          return {ok:true, pat: s.ledger['pat:'+t] ? s.ledger['pat:'+t].kind : null, xp: s.progress.xp,
                  today: !!ND.Logic.patDone(s), restore: back.ok && back.state.ledger['pat:'+t] ? back.state.ledger['pat:'+t].xp : null,
                  habits: s.habits.length};
        }""")
        if compat['ok'] and compat['pat'] == 'pat' and compat['xp'] == 10 and compat['today']:
            ok('1.3.0 저장분 + 쓰다듬기 원장 복원 · 그날 보너스 중복 없음')
        else:
            bad('저장 호환 이상: %s' % compat)
        if compat['restore'] == 5 and compat['habits'] == 1:
            ok('백업 내보내기 → 복원 왕복에 pat 원장·습관 유지')
        else:
            bad('백업 왕복 이상: %s' % compat)

        b.close()

    httpd.shutdown()
    print('=' * 62)
    if errs:
        print('콘솔/페이지 오류 %d건:' % len(errs))
        for e in errs[:12]:
            print('  ', e)
        issues.append('콘솔/페이지 오류 %d건' % len(errs))
    else:
        ok('콘솔·페이지 오류 0')
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗', i)
        sys.exit(1)
    print('1.4.0 신규 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
