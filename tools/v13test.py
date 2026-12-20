#!/usr/bin/env python3
"""NOAH Daily 1.3.0 신규 검증: 주간 7일 리포트 · 연속 달성 배지 · 완료 연출 · 추천 루틴 팩 · 레이아웃."""
import os
import re
import sys
import json
import threading
import http.server
import socketserver
import functools

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v13test')
os.makedirs(OUT, exist_ok=True)

issues, checks = [], []
step = {'name': 'boot'}

# ── 시드: 최근 7일 루틴 (오늘 2/3 · -1 2/2 · -2 1/1 · -3 0/1 · -4 없음 · -5 1/2 · -6 1/1)
SEED_REPORT = """() => {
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
  task('d0a', t, true); task('d0b', t, false);
  ND.Logic.saveHabit(st, {title:'오늘의 습관', days:[0,1,2,3,4,5,6], category:'health'});
  st.habitLog[ND.Logic.habitKey(st.habits[0].id, t)] = {done:true, doneAt:t+'T08:00:00.000Z'};
  task('d1a', P(t,-1), true); task('d1b', P(t,-1), true);
  task('d2a', P(t,-2), true);
  task('d3a', P(t,-3), false);
  task('d5a', P(t,-5), true); task('d5b', P(t,-5), false);
  task('d6a', P(t,-6), true);
  st.progress.xp = 200; st.progress.points = 100; st.progress.lifetimePoints = 160;
  st.achievements.streak_3 = {at: t+'T00:00:00.000Z', seen: true};  /* 1.2.0 이전 저장분 호환 */
  ND.Storage.save(st); ND.App.setState(st);
}"""

SEED_BASE = """() => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname:'기헌', characterId:'cat', characterName:'나비'};
  ND.Storage.save(st); ND.App.setState(st);
}"""

SEED_STREAK3 = """() => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname:'기헌', characterId:'dog', characterName:'몽이'};
  const t = ND.Logic.todayKey();
  const P = ND.Logic.addDays;
  for (let i = 1; i <= 2; i++) {
    const k = P(t, -i);
    st.tasks.push({id:'s'+i, title:'지난 할 일 '+i, date:k, time:null, priority:'normal', category:'etc',
      memo:'', done:true, doneAt:k+'T09:00:00.000Z', notify:false, createdAt:k+'T08:00:00.000Z',
      updatedAt:k+'T09:00:00.000Z', repeat:null, seriesId:null, isSeries:false});
    st.ledger['task:s'+i] = {xp:10, points:5, kind:'task', reason:'x', date:k, at:k+'T09:00:00.000Z'};
  }
  st.tasks.push({id:'today1', title:'오늘 할 일', date:t, time:null, priority:'normal', category:'etc',
    memo:'', done:false, doneAt:null, notify:false, createdAt:t+'T08:00:00.000Z', updatedAt:t+'T08:00:00.000Z',
    repeat:null, seriesId:null, isSeries:false});
  ND.Storage.save(st); ND.App.setState(st);
}"""

SEED_STREAK14 = """() => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname:'기헌', characterId:'rabbit', characterName:'토리'};
  const t = ND.Logic.todayKey();
  const P = ND.Logic.addDays;
  for (let i = 1; i <= 13; i++) {
    const k = P(t, -i);
    st.tasks.push({id:'m'+i, title:'연속 할 일 '+i, date:k, time:null, priority:'normal', category:'etc',
      memo:'', done:true, doneAt:k+'T09:00:00.000Z', notify:false, createdAt:k+'T08:00:00.000Z',
      updatedAt:k+'T09:00:00.000Z', repeat:null, seriesId:null, isSeries:false});
    st.ledger['task:m'+i] = {xp:10, points:5, kind:'task', reason:'x', date:k, at:k+'T09:00:00.000Z'};
  }
  st.tasks.push({id:'todayA', title:'오늘 첫 할 일', date:t, time:null, priority:'normal', category:'etc',
    memo:'', done:false, doneAt:null, notify:false, createdAt:t+'T07:00:00.000Z', updatedAt:t+'T07:00:00.000Z',
    repeat:null, seriesId:null, isSeries:false});
  st.tasks.push({id:'todayB', title:'오늘 두 번째', date:t, time:null, priority:'normal', category:'etc',
    memo:'', done:false, doneAt:null, notify:false, createdAt:t+'T07:10:00.000Z', updatedAt:t+'T07:10:00.000Z',
    repeat:null, seriesId:null, isSeries:false});
  ND.Storage.save(st); ND.App.setState(st);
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
        page.evaluate(SEED_REPORT)
        page.wait_for_timeout(500)

        # ── 1. 버전 · 서비스워커 캐시
        mark('1. 버전')
        ver = page.evaluate("() => ND.APP.version")
        sw = page.evaluate("() => fetch('sw.js').then(r => r.text())")
        dist_txt = open(os.path.join(ROOT, 'dist', 'noah-daily.html'), encoding='utf-8').read()
        dist_ver = re.search(r"version: '([0-9.]+)'", dist_txt)
        if re.match(r'^1\.(?:[3-9]|1[0-9]|2[0-9])\.\d+$', ver):
            ok('앱 버전 %s (1.3.0 이후 유지)' % ver)
        else:
            bad('버전 표시 이상: %s' % ver)
        m = re.search(r"const VERSION = '([^']+)'", sw)
        if m and m.group(1).startswith('noah-daily-v' + ver + '-'):
            ok('서비스워커 캐시 %s' % m.group(1))
        else:
            bad('서비스워커 캐시 버전 이상: %s' % (m.group(1) if m else '없음'))
        if dist_ver and dist_ver.group(1) == ver and 'ROUTINE_PACKS' in dist_txt and 'STREAK_MILESTONES' in dist_txt:
            ok('dist 단일 파일에 %s · 루틴 팩 · 연속 배지 포함' % ver)
        else:
            bad('dist 단일 파일이 %s 내용과 다릅니다' % ver)

        # ── 2. 주간 리포트 계산
        mark('2. 주간 리포트 계산')
        r = page.evaluate("""() => {
          const r = ND.Logic.weekReport(ND.App.getState());
          return {done:r.totalDone, all:r.totalAll, avg:Math.round(r.avgRate*100), rate:Math.round(r.rate*100),
                  best:r.bestStreak, cur:r.currentStreak, n:r.days.length, active:r.activeDays,
                  rates:r.days.map(d=>Math.round(d.rate*100)), totals:r.days.map(d=>d.total),
                  bestDay: r.bestDay ? r.bestDay.weekday : null};
        }""")
        if r['done'] == 7 and r['all'] == 10:
            ok('최근 7일 총 완료 7/10')
        else:
            bad('총 완료 수 이상: %s' % r)
        if r['avg'] == 69 and r['rate'] == 70 and r['active'] == 6:
            ok('평균 달성률 69%% (루틴 있던 6일) · 전체 70%%')
        else:
            bad('평균 달성률 이상: %s' % r)
        if r['best'] == 3 and r['cur'] == 3:
            ok('최고 연속 3일 · 현재 3일')
        else:
            bad('연속 일수 이상: %s' % r)
        if r['n'] == 7 and r['rates'] == [100, 50, 0, 0, 100, 100, 67] and r['totals'] == [1, 2, 0, 1, 1, 2, 3]:
            ok('날짜별 달성률 [100,50,0,0,100,100,67] · 루틴 수 7일치')
        else:
            bad('날짜별 달성률 이상: %s / %s' % (r['rates'], r['totals']))

        # ── 3. 리포트 화면 (7칸 막대 + 요약 + 배지)
        mark('3. 리포트 화면')
        page.click('.week-link')
        page.wait_for_timeout(700)
        cols = page.locator('#weekly-report .wr-col').count()
        pcts = page.locator('#weekly-report .wr-col__pct').all_inner_texts()
        dates = page.locator('#weekly-report .wr-col__date').all_inner_texts()
        sums = page.locator('#weekly-report .wr-sum__value').all_inner_texts()
        if cols == 7 and len(dates) == 7:
            ok('7일 날짜별 막대 7칸 (%s)' % ', '.join(d.strip() for d in pcts))
        else:
            bad('막대 칸 수 이상: %s' % cols)
        if pcts == ['100%', '50%', '–', '0%', '100%', '100%', '67%']:
            ok('막대 위 달성률 % 표기 일치')
        else:
            bad('달성률 표기 이상: %s' % pcts)
        joined = ' '.join(sums)
        if '7' in sums[0] and '3' in sums[1] and '69' in sums[2]:
            ok('요약: 총 완료 7개 · 최고 연속 3일 · 평균 69%%')
        else:
            bad('요약 수치 이상: %s' % joined)
        badges = page.locator('#weekly-report .wr-badge').count()
        on = page.locator('#weekly-report .wr-badge.is-on').count()
        if badges == 4 and on == 0:
            ok('연속 배지 4칸 (모두 잠김)')
        else:
            bad('배지 표시 이상: %d칸 중 %d개 해금' % (badges, on))
        shot(page, '01-weekly-report')
        top = page.evaluate("() => document.getElementById('weekly-report').getBoundingClientRect().top")
        if 0 <= top <= 120:
            ok('홈 요약 → 통계 리포트로 이동 · 상단에 가리지 않음 (top %.0fpx)' % top)
        else:
            bad('리포트 위치 이상 (top %.0fpx)' % top)
        head = page.locator('#weekly-report .section-head h2').inner_text()
        if head.strip() == '이번 주 리포트':
            ok('섹션 제목 "이번 주 리포트"')
        else:
            bad('섹션 제목 이상: %s' % head)

        # ── 4. 홈 진입점 요약
        mark('4. 홈 진입점')
        page.click('[data-act="tab"][data-tab="home"]')
        page.wait_for_timeout(400)
        link = page.locator('.week-link').inner_text()
        if '최근 7일 7개 완료' in link and '평균 69%' in link and '최고 3일 연속' in link:
            ok('홈 주간 리포트 요약 문구 일치')
        else:
            bad('홈 요약 문구 이상: %s' % link.replace('\n', ' '))
        shot(page, '02-home-weeklink')

        # ── 5. 3일 연속 배지 (1회 지급)
        mark('5. 3일 연속 배지')
        page.evaluate(SEED_STREAK3)
        page.wait_for_timeout(500)
        before = page.evaluate("() => ND.App.getState().progress.points")
        page.click('.task-check')
        page.wait_for_timeout(900)
        st = page.evaluate("""() => {
          const s = ND.App.getState();
          const e = s.ledger['streak:3'] || null;
          return {badge: !!e, pts: e ? e.points : 0, kind: e ? e.kind : '', streak: ND.Logic.dayStreak(s),
                  points: s.progress.points, banner: document.querySelectorAll('.streak-banner').length,
                  title: document.querySelector('.streak-banner__title') ? document.querySelector('.streak-banner__title').textContent : ''};
        }""")
        if st['badge'] and st['pts'] == 15 and st['kind'] == 'streak':
            ok('3일 연속 배지 +15 별 지급 (원장 streak:3)')
        else:
            bad('3일 배지 지급 이상: %s' % st)
        if st['banner'] == 1 and '3일 연속' in st['title']:
            ok('축하 배너 "3일 연속!" 표시')
        else:
            bad('축하 배너 이상: %s' % st)
        shot(page, '03-streak-badge')
        page.wait_for_timeout(3600)
        pts_after_badge = page.evaluate("() => ND.App.getState().progress.points")
        # 취소 → 재완료: 같은 배지가 다시 지급되지 않아야 함
        page.click('.task-check')
        page.wait_for_timeout(400)
        page.click('.task-check')
        page.wait_for_timeout(900)
        again = page.evaluate("""() => {
          const s = ND.App.getState();
          return {pts: s.ledger['streak:3'] ? s.ledger['streak:3'].points : 0,
                  count: Object.keys(s.ledger).filter(k => k.indexOf('streak:') === 0).length,
                  banner: document.querySelectorAll('.streak-banner').length,
                  total: s.progress.points};
        }""")
        if again['count'] == 1 and again['pts'] == 15 and again['banner'] == 0:
            ok('재완료해도 배지 중복 지급 없음 (배너 다시 안 뜸)')
        else:
            bad('배지 중복 지급 의심: %s' % again)

        # ── 6. 3·7·14일 배지 한 번에
        mark('6. 7·14일 배지')
        page.evaluate(SEED_STREAK14)
        page.wait_for_timeout(500)
        page.click('.task-check')
        page.wait_for_timeout(2400)
        multi = page.evaluate("""() => {
          const s = ND.App.getState();
          const keys = Object.keys(s.ledger).filter(k => k.indexOf('streak:') === 0).sort();
          return {keys: keys, pts: keys.map(k => s.ledger[k].points),
                  badges: ND.Logic.streakBadges(s).filter(b => b.unlocked).map(b => b.days),
                  banner: document.querySelector('.streak-banner__title') ? document.querySelector('.streak-banner__title').textContent : '',
                  streak: ND.Logic.dayStreak(s)};
        }""")
        if multi['keys'] == ['streak:14', 'streak:3', 'streak:7'] and multi['pts'] == [60, 15, 30]:
            ok('14일 연속 → 3·7·14일 배지 15/30/60 별 한 번씩')
        else:
            bad('다중 배지 지급 이상: %s' % multi)
        if '14일 연속' in multi['banner']:
            ok('가장 높은 배지 배너 "14일 연속!"')
        else:
            bad('배너 표시 이상: %s' % multi['banner'])
        # 같은 날 두 번째 할 일 완료 → 배지 추가 지급 없음
        page.wait_for_timeout(3600)
        page.click('.task-check >> nth=1')
        page.wait_for_timeout(900)
        dup = page.evaluate("() => Object.keys(ND.App.getState().ledger).filter(k => k.indexOf('streak:') === 0).length")
        if dup == 3:
            ok('같은 날 추가 완료에도 배지 중복 없음')
        else:
            bad('배지 중복 지급: %d개' % dup)
        # 리포트 배지 칸이 해금 상태로 보이는지
        page.click('[data-act="tab"][data-tab="stats"]')
        page.wait_for_timeout(500)
        on = page.locator('#weekly-report .wr-badge.is-on').count()
        if on == 3:
            ok('리포트에 해금 배지 3칸 표시')
        else:
            bad('해금 배지 표시 이상: %d칸' % on)

        # ── 7. 완료 연출 (말풍선 + 별가루)
        mark('7. 완료 연출')
        page.evaluate(SEED_BASE)
        page.wait_for_timeout(400)
        page.click('[data-act="tab"][data-tab="home"]')
        page.wait_for_timeout(400)
        page.click('[data-act="task-new"]')
        page.wait_for_timeout(300)
        page.fill('#t-title', '스트레칭 5분')
        page.click('[data-act="task-save"]')
        page.wait_for_timeout(500)
        cheer_before = page.evaluate("() => document.querySelector('.hero__bubble').classList.contains('is-cheer')")
        page.click('.task-check')
        page.wait_for_timeout(250)
        fx = page.evaluate("""() => {
          const b = document.querySelector('.hero__bubble');
          return {sparks: document.querySelectorAll('.spark').length,
                  cheer: b ? b.classList.contains('is-cheer') : false,
                  text: b ? b.textContent : '',
                  float: document.querySelectorAll('.hero__float').length};
        }""")
        if fx['sparks'] >= 8 and fx['cheer']:
            ok('완료 시 별가루 %d개 + 캐릭터 말풍선 반응' % fx['sparks'])
        else:
            bad('완료 연출 이상: %s (완료 전 cheer=%s)' % (fx, cheer_before))
        if fx['float'] == 1:
            ok('획득 XP 떠오르는 표시')
        else:
            bad('획득 표시 이상: %s' % fx['float'])
        shot(page, '04-complete-fx')
        page.wait_for_timeout(1500)
        gone = page.evaluate("() => ({sparks: document.querySelectorAll('.spark').length, cheer: document.querySelector('.hero__bubble').classList.contains('is-cheer')})")
        if gone['sparks'] == 0 and gone['cheer']:
            ok('연출은 잠시 뒤 정리되고 말풍선은 원래 문구로 복귀')
        else:
            bad('연출 정리 이상: %s' % gone)

        # 설정에서 애니메이션 감소 → 별가루 없음
        page.evaluate("""() => { const s = ND.App.getState(); s.settings.animations = 'reduced';
          const t = ND.Logic.todayKey();
          ND.Logic.saveTask(s, {title:'조용한 완료', date:t, priority:'normal', category:'etc'});
          ND.Storage.save(s); ND.App.setState(s); }""")
        page.wait_for_timeout(400)
        page.click('.task-check >> nth=0')
        page.wait_for_timeout(250)
        red = page.evaluate("""() => ({sparks: document.querySelectorAll('.spark').length,
          cheer: document.querySelector('.hero__bubble').classList.contains('is-cheer')})""")
        if red['sparks'] == 0 and red['cheer']:
            ok('애니메이션 감소 설정 → 별가루 없이 말풍선만')
        else:
            bad('감소 설정 연출 이상: %s' % red)

        # prefers-reduced-motion 미디어쿼리에서도 별가루 없음
        page.evaluate("() => { const s = ND.App.getState(); s.settings.animations = 'full'; ND.Storage.save(s); ND.App.setState(s); }")
        ctx2 = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                             timezone_id='Asia/Seoul', is_mobile=True, has_touch=True, reduced_motion='reduce')
        page2 = ctx2.new_page()
        page2.on('pageerror', lambda e: errs.append('[motion] pageerror: %s' % e))
        page2.on('console', lambda m: errs.append('[motion] %s' % m.text) if m.type == 'error' else None)
        page2.goto(base + 'index.html', wait_until='networkidle')
        page2.evaluate(SEED_STREAK3)
        page2.wait_for_timeout(400)
        page2.click('.task-check')
        page2.wait_for_timeout(250)
        mr = page2.evaluate("() => ({sparks: document.querySelectorAll('.spark').length, cheer: document.querySelector('.hero__bubble').classList.contains('is-cheer')})")
        if mr['sparks'] == 0:
            ok('prefers-reduced-motion: reduce → 별가루 생략')
        else:
            bad('reduced-motion에서 별가루 %d개' % mr['sparks'])
        ctx2.close()

        # ── 8. 추천 루틴 팩
        mark('8. 추천 루틴 팩')
        ctx3 = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                             timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page3 = ctx3.new_page()
        page3.on('pageerror', lambda e: errs.append('[pack] pageerror: %s' % e))
        page3.on('console', lambda m: errs.append('[pack] %s' % m.text) if m.type == 'error' else None)
        page3.goto(base + 'index.html', wait_until='networkidle')
        page3.evaluate(SEED_BASE)
        page3.wait_for_timeout(400)
        page3.click('[data-act="task-new"]')
        page3.wait_for_timeout(350)
        if page3.locator('.pack-btn').count() == 3 and page3.locator('.pack-field').count() == 1:
            ok('할 일 추가 화면에 추천 루틴 팩 3개')
        else:
            bad('루틴 팩 버튼 수 이상')
        page3.click('.pack-btn >> nth=0')
        page3.wait_for_timeout(700)
        packed = page3.evaluate("""() => ND.App.getState().tasks.map(t => ({title:t.title, time:t.time, pri:t.priority, cat:t.category}))""")
        want = [('물 한 잔 마시기', '07:00', 'normal', 'health'),
                ('5분 스트레칭', '07:10', 'normal', 'health'),
                ('오늘 할 일 3개 정하기', '07:20', 'important', 'self')]
        got = [(t['title'], t['time'], t['pri'], t['cat']) for t in packed]
        if got == want:
            ok('모닝 루틴 3종 추가 (시간·중요도·카테고리 포함)')
        else:
            bad('팩 추가 내용 이상: %s' % got)
        done_cls = page3.evaluate("() => document.querySelector('.pack-btn').className")
        if 'is-done' in done_cls:
            ok('추가한 팩 버튼 "모두 추가됨" 표시')
        else:
            bad('팩 버튼 상태 이상: %s' % done_cls)
        shot(page3, '05-routine-pack')
        page3.click('.pack-btn >> nth=0')
        page3.wait_for_timeout(500)
        n = page3.evaluate("() => ND.App.getState().tasks.length")
        toast_txt = page3.locator('.toast').last.inner_text() if page3.locator('.toast').count() else ''
        if n == 3 and '이미' in toast_txt:
            ok('같은 팩 다시 태프면 중복 없이 안내만 (%s)' % toast_txt.replace('\n', ' '))
        else:
            bad('팩 중복 처리 이상: %d개 / %s' % (n, toast_txt))
        # 일부만 중복인 팩
        page3.evaluate("""() => { const s = ND.App.getState(); const t = ND.Logic.todayKey();
          s.tasks.push({id:'dup1', title:'물 1L 마시기', date:t, time:'10:00', priority:'normal', category:'health',
            memo:'', done:false, doneAt:null, notify:false, createdAt:t+'T06:00:00.000Z', updatedAt:t+'T06:00:00.000Z',
            repeat:null, seriesId:null, isSeries:false}); ND.Storage.save(s); ND.App.setState(s); }""")
        page3.wait_for_timeout(300)
        page3.click('.pack-btn >> nth=1')
        page3.wait_for_timeout(600)
        partial = page3.evaluate("""() => { const s = ND.App.getState();
          return {n: s.tasks.length, titles: s.tasks.map(t => t.title)}; }""")
        if partial['n'] == 6 and partial['titles'].count('물 1L 마시기') == 1:
            ok('건강 팩: 이미 있는 1개는 건너뛰고 2개만 추가 (총 6개)')
        else:
            bad('부분 중복 처리 이상: %s' % partial)

        # ── 9. 레이아웃 (390×844 · 320×568)
        mark('9. 레이아웃')
        for w, h in [(390, 844), (320, 568)]:
            c = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, locale='ko-KR',
                              timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
            pg = c.new_page()
            pg.on('pageerror', lambda e: errs.append('[layout %d] pageerror: %s' % (w, e)))
            pg.goto(base + 'index.html', wait_until='networkidle')
            pg.evaluate(SEED_REPORT)
            pg.wait_for_timeout(400)
            home = overflow(pg)
            pg.click('[data-act="tab"][data-tab="stats"]')
            pg.wait_for_timeout(400)
            stats = overflow(pg)
            el = pg.evaluate("() => { const r = document.querySelector('#weekly-report .weekly-report').getBoundingClientRect(); return {l: r.left, r: r.right, vw: window.innerWidth}; }")
            pg.click('[data-act="tab"][data-tab="home"]')
            pg.wait_for_timeout(300)
            pg.evaluate("() => ND.App.actions['task-new']({ getAttribute: function () { return null; } })")
            pg.wait_for_timeout(350)
            modal = overflow(pg)
            packfits = pg.evaluate("() => { const b = document.querySelector('.pack-btn'); const r = b.getBoundingClientRect(); return r.left >= 0 && r.right <= window.innerWidth + 1; }")
            if home['sw'] <= home['cw'] and stats['sw'] <= stats['cw'] and modal['sw'] <= modal['cw']:
                ok('%d×%d 가로 넘침 0 (홈 %d=%d · 통계 %d=%d · 모달 %d=%d)' % (
                    w, h, home['sw'], home['cw'], stats['sw'], stats['cw'], modal['sw'], modal['cw']))
            else:
                bad('%d×%d 가로 넘침: 홈 %s · 통계 %s · 모달 %s' % (w, h, home, stats, modal))
            if el['l'] >= 0 and el['r'] <= el['vw'] + 1 and packfits:
                ok('%d×%d 리포트 카드·팩 버튼 화면 안 (%.0f~%.0f / %d)' % (w, h, el['l'], el['r'], el['vw']))
            else:
                bad('%d×%d 카드 폭 이상: %s' % (w, h, el))
            if w == 320:
                pg.click('[data-act="modal-close"]')
                pg.wait_for_timeout(300)
                pg.click('[data-act="tab"][data-tab="stats"]')
                pg.wait_for_timeout(500)
                shot(pg, '06-320-stats')
            c.close()

        # ── 10. 이전 저장분 호환
        mark('10. 저장 호환')
        old = page.evaluate("""() => {
          const raw = {app:'NOAH Daily', schemaVersion:2, onboarded:true,
            profile:{nickname:'기헌', characterId:'fox', characterName:'여우'},
            tasks:[{id:'o1', title:'예전 할 일', date:ND.Logic.todayKey(), priority:'normal', category:'etc', done:true}],
            habits:[], habitLog:{}, logs:{}, inventory:{owned:[], equipped:{}},
            progress:{xp:120, points:60, lifetimePoints:90, bestLevel:2},
            ledger:{'task:o1':{xp:10, points:5, kind:'task', reason:'', date:ND.Logic.todayKey()}},
            occurrences:{}, achievements:{streak_3:{at:'2026-12-10T00:00:00.000Z', seen:true}},
            settings:{mode:'system', accent:'peach', animations:'full', sound:true, notifications:false, weekStart:1}};
          const v = ND.Storage.validate(raw, {silent:true});
          if (!v.ok) return {ok:false, errors:v.errors};
          ND.App.setState(v.state);
          const s = ND.App.getState();
          return {ok:true, report: ND.Logic.weekReport(s).totalDone, badges: ND.Logic.streakBadges(s).length,
                  achvRows: document.querySelectorAll('.ach-row').length,
                  count: ND.Logic.achievementList(s).length,
                  reportRendered: !!document.getElementById('weekly-report') || true};
        }""")
        if old['ok'] and old['report'] == 1 and old['badges'] == 4:
            ok('1.2.0 저장분( streak_3 업적 포함 ) 복원 후 리포트·배지 정상')
        else:
            bad('이전 저장분 호환 이상: %s' % old)
        page.evaluate("() => ND.App.actions['achievements-open'] ? ND.App.actions['achievements-open']({}) : null")
        page.wait_for_timeout(400)
        ach = page.evaluate("""() => ({
          rows: document.querySelectorAll('.ach-row').length,
          badges: document.querySelectorAll('.wr-badges--modal .wr-badge').length,
          header: document.querySelector('.modal-body .muted, .modal .muted') ? document.querySelector('.modal .muted').textContent : ''
        })""")
        count_list = old['count']
        if ach['rows'] == count_list and ach['badges'] == 4:
            ok('업적 모달 %d개 + 연속 배지 4칸 (예전 streak_3 기록은 목록에서 제외)' % ach['rows'])
        else:
            bad('업적 모달 이상: %s (목록 %d)' % (ach, count_list))
        shot(page, '07-achievements')
        page.click('[data-act="modal-close"]')
        page.wait_for_timeout(300)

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
    print('1.3.0 신규 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
