#!/usr/bin/env python3
"""NOAH Daily 1.22.0 라이브(GitHub Pages) 검증:
HTTP 200 (index·sw·js 7·css·dist·docs 1.22.0/레퍼런스·치비 자산 5+9+40+39) · sw 캐시 noah-daily-v1.22.0-1 · 앱 버전 1.22.0 ·
홈 「2027 목표」 카드 각 줄 button(role=button · 44px · aria-label · data-act=goal-detail) → 목표 상세 시트:
머리(제목·진행 중·기간·D-30) · 진행률 39% 막대+숫자 · 합산 달성률 3칸(이번 주 14%·이번 달 35%·최근 30일 40%) ·
연결한 습관 2개(아침 스트레칭 6일 연속·최근 7일 100%·최근 30일 43% 오늘 완료 / 주말 산책 1일 연속·최근 7일 50%·최근 30일 33% 오늘은 쉬는 날) ·
할 일 1/2 완료 2줄 · 이유 · 하단 「목표 수정」·「완료」·「닫기」(44px 한 줄) ·
연결 습관 → 습관 상세(84칸) → 닫기 → 목표 상세 복귀 · 완료/되돌리기(100% ↔ 39% · XP·별·원장 불변) ·
목표 관리 목록(본문 버튼 · 수정/완료/삭제 분리) → 상세(back=goals) → 닫기 → 목록 복귀 ·
빈 상태 목표(직접 맞춤 40% · D+3 · 할 일 연결 꺼짐 / D-DAY · 기록 없음 / 달성 완료 · 되돌리기) ·
390/320 넘침 0 · 하단 3버튼 44px 한 줄 · 고아 줄·단어 중간 줄바꿈 0 · 콘솔·페이지·요청 오류 0 ·
대표 스크린샷 4~5장 저장(downloads/art/noah-daily-v1220-live-{detail,detail-bottom,empty,list}.png + detail-320.png)
"""
import os
import re
import sys
import urllib.request

from playwright.sync_api import sync_playwright

BASE = 'https://dth99280-kgh.github.io/noah-daily/'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'downloads', 'art')
os.makedirs(OUT, exist_ok=True)

CHARS = ['rabbit', 'cat', 'dog', 'bear', 'fox']
ROOMS = ['bg_room', 'bg_blossom', 'bg_night', 'bg_forest', 'bg_beach', 'bg_xmas', 'bg_sea', 'bg_autumn', 'bg_cafe']
data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
FURN_ARTS = sorted(set(re.findall(r"cat: 'furniture'[^}]*art: '([a-zA-Z]+)'", data)))
WEAR_ARTS = sorted(set(re.findall(r"cat: '(?:hat|glasses|top|accessory)'[^}]*art: '([a-zA-Z]+)'", data)))
ASSETS = ['', 'index.html', 'manifest.json', 'sw.js', 'css/style.css', 'js/data.js', 'js/characters.js',
          'js/sharecard.js', 'js/app.js', 'js/logic.js', 'js/storage.js', 'js/sound.js', 'dist/noah-daily.html',
          'docs/v1.22.0.md', 'docs/v1.22.0-references.md'] + \
         ['assets/characters/%s.webp' % c for c in CHARS] + \
         ['assets/rooms/%s.webp' % r for r in ROOMS] + \
         ['assets/furniture/%s.webp' % a for a in FURN_ARTS] + \
         ['assets/wearables/%s.webp' % a for a in WEAR_ARTS]

issues, checks = [], []


def ok(msg):
    checks.append(msg)
    print('  ✓ ' + msg)


def bad(msg):
    issues.append(msg)
    print('  ✗ ' + msg)


SEED_MAIN = r"""(opts) => {
  const L = ND.Logic, T = L.todayKey();
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  function mk(title, days, cat, created) {
    const h = L.saveHabit(st, {title: title, days: days, category: cat}).habit;
    h.createdAt = created;
    return h;
  }
  const h = mk('아침 스트레칭', [1,2,3,4,5], 'health', L.addDays(T, -90) + 'T00:00:00.000Z');
  const h2 = mk('주말 산책', [0,6], 'health', L.addDays(T, -90) + 'T00:00:00.000Z');
  const h4 = mk('일요일 정리', [0], 'work', L.addDays(T, -40) + 'T00:00:00.000Z');
  function setLog(habit, k, done) { st.habitLog[L.habitKey(habit.id, k)] = {done: done, doneAt: done ? k + 'T08:00:00.000Z' : null}; }
  const ws = L.startOfWeek(T, 1);
  const first = L.addDays(ws, -77);
  const sched = [];
  for (let i = 0; i < 84; i++) { const k = L.addDays(first, i); if (k <= T && k >= L.addDays(T, -90) && (h.days.indexOf(L.weekdayOf(k)) >= 0)) sched.push(k); }
  const m = sched.length;
  sched.forEach((k, i) => setLog(h, k, (i >= m - 6) || (i >= m - 10 && i <= m - 8)));
  for (let i = 0; i < 84; i++) { const k = L.addDays(first, i); if (k <= T && i % 4 === 0 && h2.days.indexOf(L.weekdayOf(k)) >= 0) setLog(h2, k, true); }
  const g1 = L.saveGoal(st, {title: '2027 건강 목표', category: 'health', reason: '올해는 꾸준히 움직이고 싶어요', dueDate: L.addDays(T, 30), habitIds: [h.id, h2.id], linkCategory: true, progressMode: 'auto'}).goal;
  g1.createdAt = L.addDays(T, -30) + 'T00:00:00.000Z';
  const tOk = L.saveTask(st, {title: '아침 스트레칭 하기', date: L.addDays(T, -1), category: 'health'}).task;
  L.toggleTask(st, L.tasksForDate(st, L.addDays(T, -1)).find(x => x.id === tOk.id));
  L.saveTask(st, {title: '건강 검진 예약하기', date: T, time: '09:00', category: 'health'});
  const g2 = L.saveGoal(st, {title: '책 12권 읽기', category: 'self', dueDate: L.addDays(T, -3), habitIds: [], linkCategory: false, progressMode: 'manual', manual: 40}).goal;
  g2.createdAt = L.addDays(T, -20) + 'T00:00:00.000Z';
  const g3 = L.saveGoal(st, {title: '가벼워지기', category: 'health', reason: '몸을 가볍게', dueDate: L.addDays(T, 10), habitIds: [], linkCategory: false, progressMode: 'manual', manual: 100}).goal;
  g3.createdAt = L.addDays(T, -5) + 'T00:00:00.000Z';
  L.toggleGoalDone(st, g3.id);
  const g4 = L.saveGoal(st, {title: '주말만 운동', category: 'work', dueDate: T, habitIds: [h4.id], linkCategory: true, progressMode: 'auto'}).goal;
  g4.createdAt = T + 'T00:00:00.000Z';
  /* 업적을 미리 평가한 뒤 XP·별을 되돌려 완료 토글의 증감만 깨끗하게 측정 */
  L.evaluateAchievements(st);
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  ND.Storage.save(st); ND.App.setState(st);
  window.__seed = {T: T, hId: h.id, g1Id: g1.id,
    xp0: st.progress.xp, points0: st.progress.points, ledgerN0: Object.keys(st.ledger).length};
  const nav = document.querySelector('.nav-item[data-tab="home"]'); if (nav) nav.click();
}"""

CLIP_CHECK = r"""() => {
  const vw = window.innerWidth;
  const res = {sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, over: []};
  document.querySelectorAll('#screen *, .modal *').forEach(el => {
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) return;
    const cs = getComputedStyle(el);
    if (cs.position === 'fixed' || cs.visibility === 'hidden' || cs.display === 'none') return;
    const interactive = ['BUTTON', 'A', 'INPUT', 'TEXTAREA', 'SELECT', 'LABEL'].indexOf(el.tagName) >= 0 ||
      el.getAttribute('role') === 'button' || el.getAttribute('role') === 'checkbox';
    if (r.right > vw + 1 && interactive) res.over.push(el.tagName + '.' + String(el.className).slice(0, 24));
  });
  return res;
}"""

LINE_ANALYZE = r"""(rootSel) => {
  const root = document.querySelector(rootSel);
  if (!root) return {orphans: [], mids: []};
  const orphans = [], mids = [];
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = walker.nextNode())) {
    const txt = n.textContent || '';
    if (txt.trim().length < 2) continue;
    const el = n.parentElement;
    if (!el) continue;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || cs.opacity === '0') continue;
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) continue;
    if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA' || cs.whiteSpace === 'nowrap' || cs.textOverflow === 'ellipsis') continue;
    if (cs.overflow === 'hidden' && el.scrollHeight <= el.clientHeight + 1) continue;
    const lines = [];
    for (let i = 0; i < txt.length; i++) {
      const range = document.createRange();
      range.setStart(n, i); range.setEnd(n, i + 1);
      const rects = range.getClientRects();
      if (!rects.length) continue;
      const top = Math.round(rects[0].top + rects[0].height / 2);
      const left = rects[0].left, right = rects[0].right;
      if (!lines.length || Math.abs(lines[lines.length - 1].top - top) > 4) {
        lines.push({top: top, left: left, right: right, chars: txt[i]});
      } else {
        const ln = lines[lines.length - 1];
        ln.left = Math.min(ln.left, left); ln.right = Math.max(ln.right, right); ln.chars += txt[i];
      }
    }
    if (lines.length < 2) continue;
    const isHangul = ch => ch && ch >= '가' && ch <= '힣';
    for (let i = 0; i < lines.length - 1; i++) {
      const rawCur = lines[i].chars, cur = rawCur.replace(/\s+$/, ''), nxt = lines[i + 1].chars.replace(/^\s+/, '');
      if (/\s$/.test(rawCur)) continue;
      if (isHangul(cur[cur.length - 1]) && isHangul(nxt[0])) {
        mids.push({cls: String(el.className).slice(0, 40), text: txt.trim().slice(0, 40)});
        break;
      }
    }
    const last = lines[lines.length - 1], w = lines.map(l => l.right - l.left);
    const maxW = Math.max(...w), lastW = w[w.length - 1];
    const lastChars = last.chars.trim();
    if ((lastChars.length <= 2 || lastW < maxW * 0.22) && maxW > 60) {
      orphans.push({cls: String(el.className).slice(0, 40), text: txt.trim().slice(0, 40), last: lastChars.slice(0, 8)});
    }
  }
  return {orphans: orphans, mids: mids};
}"""

GOAL_JS = r"""() => {
  const st = ND.App.getState();
  const L = ND.Logic, T = L.todayKey();
  const gid = (ND.App.ui.modal && ND.App.ui.modal.data && ND.App.ui.modal.data.id) || null;
  const g = gid ? L.goalById(st, gid) : null;
  const d = g ? L.goalDetail(st, g, T) : null;
  const txt = sel => { const el = document.querySelector(sel); return el ? el.textContent.replace(/\s+/g, ' ').trim() : null; };
  const q = sel => document.querySelector(sel);
  const rates = ['week', 'month', '30'].map(k => {
    const el = document.getElementById('goal-rate-' + k);
    return el ? {value: (el.querySelector('.gd-sum__value') || {}).textContent, sub: (el.querySelector('.gd-sum__sub') || {}).textContent} : null;
  });
  const habits = Array.from(document.querySelectorAll('#goal-habits .gd-habit')).map(x => ({
    title: (x.querySelector('.gd-habit__title') || {}).textContent,
    today: (x.querySelector('.gd-habit__today') || {}).textContent,
    stats: Array.from(x.querySelectorAll('.gd-habit__stat')).map(s => s.textContent.trim()),
    tag: x.tagName, h: Math.round(x.getBoundingClientRect().height)}));
  const tasks = Array.from(document.querySelectorAll('#goal-tasks .gd-task')).map(x => ({
    title: (x.querySelector('.gd-task__title') || {}).textContent, date: (x.querySelector('.gd-task__date') || {}).textContent,
    done: x.getAttribute('data-done')}));
  const foot = Array.from(document.querySelectorAll('.modal__foot .btn')).map(x => ({t: x.textContent.trim(), act: x.getAttribute('data-act'),
    h: Math.round(x.getBoundingClientRect().height), top: Math.round(x.getBoundingClientRect().top)}));
  return {
    modal: ND.App.ui.modal && ND.App.ui.modal.type,
    back: ND.App.ui.modal && ND.App.ui.modal.back && ND.App.ui.modal.back.type,
    title: txt('#goal-detail-title'), status: txt('#goal-detail-status'), statusCls: q('#goal-detail-status') ? q('#goal-detail-status').className : null,
    cat: txt('#goal-detail-cat'), period: txt('#goal-detail-period'), dday: txt('#goal-detail-dday'),
    ddayCls: q('#goal-detail-dday') ? q('#goal-detail-dday').className : null, hint: txt('#goal-detail-hint'),
    pct: txt('#goal-progress-pct'), detail: txt('#goal-progress-detail'),
    progEmpty: !!q('#goal-progress-empty'), rates: rates, ratesNote: txt('#goal-rates-note'),
    habits: habits, habitsEmpty: txt('#goal-habits-empty .gd-empty__text'),
    tasksNote: txt('#goal-tasks-note'), tasks: tasks, tasksEmpty: txt('#goal-tasks-empty .gd-empty__text'),
    reason: txt('#goal-reason-text'), reasonEmpty: txt('#goal-reason-empty .gd-empty__text'),
    foot: foot,
    state: {goals: st.goals.map(x => ({id: x.id, title: x.title, status: x.status, doneAt: !!x.doneAt, reason: x.reason})),
      xp: st.progress.xp, points: st.progress.points, ledgerN: Object.keys(st.ledger).length},
    scroll: (q('#modal-root .modal__body') || {}).scrollTop || 0,
    maxScroll: (function () { const b = q('#modal-root .modal__body'); return b ? Math.max(0, b.scrollHeight - b.clientHeight) : 0; })(),
    toasts: Array.from(document.querySelectorAll('.toast__text')).map(x => x.textContent),
    logic: d ? {percent: d.progress.percent, ddayState: d.ddayState, habitCount: d.habitCount, taskTotal: d.taskTotal, taskDone: d.taskDone} : null
  };
}"""


def http_checks():
    print('· 1. HTTP 200 · 버전 · 캐시')
    bad_req = []
    for a in ASSETS:
        url = BASE + a
        try:
            with urllib.request.urlopen(url, timeout=25) as r:
                if r.status != 200:
                    bad_req.append('%s %d' % (a or '/', r.status))
        except Exception as e:
            bad_req.append('%s %s' % (a or '/', str(e)[:40]))
    if not bad_req:
        ok('HTTP 200: 셸·js 7·css·dist·docs 2개 + 치비 자산 %d개 (캐릭터 5·방 9·가구 40·착용 39)' % (len(ASSETS) - 15))
    else:
        bad('HTTP 실패 %d: %s' % (len(bad_req), bad_req[:6]))
    with urllib.request.urlopen(BASE + 'sw.js?v=1220', timeout=25) as r:
        sw = r.read().decode('utf-8', 'ignore')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.22.0-1' and './js/app.js' in sw and './js/logic.js' in sw and './css/style.css' in sw:
        ok('sw.js 라이브: 캐시 noah-daily-v1.22.0-1 · SHELL(app·logic·sharecard·css) 포함')
    else:
        bad('sw.js 라이브 이상: %s' % (m.group(1) if m else '없음'))
    with urllib.request.urlopen(BASE + 'js/data.js?v=1220', timeout=25) as r:
        dj = r.read().decode('utf-8', 'ignore')
    if "version: '1.22.0'" in dj:
        ok('data.js 라이브 버전 1.22.0')
    else:
        bad('data.js 라이브 버전 이상')
    with urllib.request.urlopen(BASE + 'js/logic.js?v=1220', timeout=25) as r:
        lj = r.read().decode('utf-8', 'ignore')
    if 'goalDetail: function (state, goal, today)' in lj and 'goalProgress: function' in lj and 'habitDetail: function' in lj:
        ok('logic.js 라이브: goalDetail(읽기 전용)·goalProgress·habitDetail 포함')
    else:
        bad('logic.js 라이브 내용 이상')
    with urllib.request.urlopen(BASE + 'js/app.js?v=1220', timeout=25) as r:
        aj = r.read().decode('utf-8', 'ignore')
    if 'function openGoalDetail' in aj and 'function modalGoalDetail' in aj and "'goal-detail': function" in aj and 'goal-item__hit' in aj:
        ok('app.js 라이브: openGoalDetail·modalGoalDetail·goal-detail·goal-item__hit 포함')
    else:
        bad('app.js 라이브 내용 이상')
    with urllib.request.urlopen(BASE + 'docs/v1.22.0.md?v=1220', timeout=25) as r:
        dd = r.read().decode('utf-8', 'ignore')
    if '목표 상세' in dd and 'goalDetail' in dd and 'modalGoalDetail' in dd and '한계' in dd and 'v1220test' in dd:
        ok('docs/v1.22.0.md 라이브 반영')
    else:
        bad('docs/v1.22.0.md 라이브 내용 부족')
    with urllib.request.urlopen(BASE + 'docs/v1.22.0-references.md?v=1220', timeout=25) as r:
        dr = r.read().decode('utf-8', 'ignore')
    if '레퍼런스' in dr and 'Habitify' in dr and 'Streaks' in dr and 'ClickUp' in dr and 'Asana' in dr and 'Todoist' in dr:
        ok('docs/v1.22.0-references.md 라이브 반영 (Habitify·Streaks·ClickUp·Asana·Todoist 등)')
    else:
        bad('docs/v1.22.0-references.md 라이브 내용 부족')
    with urllib.request.urlopen(BASE + 'dist/noah-daily.html?v=1220', timeout=25) as r:
        dh = r.read().decode('utf-8', 'ignore')
    if "version: '1.22.0'" in dh and 'goalDetail' in dh and 'modalGoalDetail' in dh and 'goal-item__hit' in dh and 'gd-habit' in dh:
        ok('dist 단일 파일 라이브 1.22.0 · 목표 상세 코드·스타일 포함')
    else:
        bad('dist 라이브 내용 이상')


def main():
    http_checks()
    print('· 2. 브라우저 (390×844 · 320×568)')
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-dev-shm-usage', '--mute-audio'])
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        errs, perrs, failed = [], [], []
        page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: perrs.append(str(e)))
        page.on('requestfailed', lambda r: failed.append(r.url))
        page.goto(BASE + 'index.html?v=1220', wait_until='networkidle')
        page.wait_for_timeout(700)
        ver = page.evaluate('() => ND.APP.version')
        if ver == '1.22.0':
            ok('라이브 실행 버전 1.22.0')
        else:
            bad('라이브 실행 버전 이상: %s' % ver)

        page.evaluate(SEED_MAIN, {})
        page.wait_for_timeout(540)
        seed = page.evaluate('() => window.__seed')
        home = page.evaluate("""() => Array.from(document.querySelectorAll('.goal-card .goal-row--btn')).map(x => ({
          tag: x.tagName, role: x.getAttribute('role'), act: x.getAttribute('data-act'), h: Math.round(x.getBoundingClientRect().height),
          aria: x.getAttribute('aria-label'), title: (x.querySelector('.goal-row__title') || {}).textContent, pct: (x.querySelector('.goal-row__pct') || {}).textContent}))""")
        if (len(home) == 4 and all(x['tag'] == 'BUTTON' and x['role'] == 'button' and x['act'] == 'goal-detail' and x['h'] >= 44
                                   and '목표 상세 보기' in x['aria'] for x in home)
                and home[0]['title'] == '2027 건강 목표' and home[0]['pct'] == '39%'):
            ok('라이브 홈 목표 카드: 각 줄 button(role=button · %dpx · data-act=goal-detail · aria-label) 4줄 · 39%%' % home[0]['h'])
        else:
            bad('라이브 홈 목표 카드 이상: %s' % home)
        page.evaluate("() => { const c = document.querySelector('.goal-card'); if (c) c.scrollIntoView({block: 'start'}); }")
        page.wait_for_timeout(200)
        page.evaluate("() => { const r = document.querySelector('.goal-card .goal-row--btn'); if (r) r.click(); }")
        page.wait_for_timeout(540)
        g = page.evaluate(GOAL_JS)
        if (g['modal'] == 'goaldetail' and g['title'] == '2027 건강 목표' and g['status'] == '진행 중'
                and g['cat'] == '🌿 건강' and g['period'] == '2026.11.21 ~ 2027.01.20' and g['dday'] == 'D-30'
                and g['hint'] == '목표일까지 30일 남았어요.' and g['pct'] == '39%'
                and g['detail'] == '습관 12/31 · 할 일 1/2 자동 계산'
                and [x['value'] for x in g['rates']] == ['14%', '35%', '40%']
                and [x['sub'] for x in g['rates']] == ['1/7회', '11/31회', '12/30회']
                and g['ratesNote'] == '연결한 습관 2개의 달성률을 합쳐 계산했어요.'
                and [x['tag'] for x in g['habits']] == ['BUTTON', 'BUTTON'] and all(x['h'] >= 44 for x in g['habits'])
                and g['habits'][0]['title'] == '🌿 아침 스트레칭' and g['habits'][0]['today'] == '오늘 완료'
                and g['habits'][0]['stats'] == ['🔥 6일 연속', '최근 7일 100%', '최근 30일 43%']
                and g['habits'][1]['title'] == '🌿 주말 산책' and g['habits'][1]['today'] == '오늘은 쉬는 날'
                and g['habits'][1]['stats'] == ['🔥 1일 연속', '최근 7일 50%', '최근 30일 33%']
                and g['tasksNote'] == '1/2 완료' and len(g['tasks']) == 2
                and g['tasks'][0]['title'] == '건강 검진 예약하기' and g['tasks'][0]['done'] == '0'
                and g['tasks'][1]['title'] == '아침 스트레칭 하기' and g['tasks'][1]['done'] == '1'
                and g['reason'] == '올해는 꾸준히 움직이고 싶어요'
                and [x['t'] for x in g['foot']] == ['목표 수정', '완료', '닫기']
                and all(x['h'] >= 44 for x in g['foot']) and len(set(x['top'] for x in g['foot'])) == 1):
            ok('라이브 목표 상세: 머리(진행 중 · 2026.11.21 ~ 2027.01.20 · D-30) · 진행률 39%%(습관 12/31 · 할 일 1/2 자동 계산) · '
               '이번 주 14%%(1/7회) · 이번 달 35%%(11/31회) · 최근 30일 40%%(12/30회) · 연결 습관 2개(연속·최근 7일/30일·오늘 완료/쉬는 날) · '
               '할 일 1/2 완료 · 이유 · 하단 「목표 수정」·「완료」·「닫기」(44px 한 줄)')
        else:
            bad('라이브 목표 상세 이상: %s' % {k: g[k] for k in ('modal', 'title', 'status', 'cat', 'period', 'dday', 'hint', 'pct', 'detail', 'rates', 'ratesNote', 'habits', 'tasksNote', 'tasks', 'reason', 'foot')})
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1220-live-detail.png'))
        page.evaluate("() => { const b = document.querySelector('.modal__body'); b.scrollTop = b.scrollHeight; }")
        page.wait_for_timeout(260)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1220-live-detail-bottom.png'))
        page.evaluate("() => { document.querySelector('.modal__body').scrollTop = 0; }")
        page.wait_for_timeout(160)

        # 2) 연결한 습관 → 습관 상세(1.21.0) → 닫기 → 목표 상세 복귀
        page.click('#goal-habits .gd-habit >> nth=0')
        page.wait_for_timeout(540)
        hd = page.evaluate("""() => ({modal: ND.App.ui.modal && ND.App.ui.modal.type, back: ND.App.ui.modal && ND.App.ui.modal.back && ND.App.ui.modal.back.type,
          title: (document.getElementById('modal-title') || {}).textContent, head: (document.querySelector('.hd-head__title') || {}).textContent,
          chip: (document.getElementById('habit-today') || {}).textContent, grid: document.querySelectorAll('#habit-grass-grid .hd-cell').length,
          sum: Array.from(document.querySelectorAll('.hd-sum__value')).map(x => x.textContent),
          foot: Array.from(document.querySelectorAll('.modal__foot .btn')).map(x => x.textContent.trim())})""")
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(440)
        back = page.evaluate("() => ({modal: ND.App.ui.modal && ND.App.ui.modal.type, title: (document.getElementById('goal-detail-title') || {}).textContent, habits: document.querySelectorAll('#goal-habits .gd-habit').length})")
        if (hd['modal'] == 'habitdetail' and hd['back'] == 'goaldetail' and hd['head'] == '아침 스트레칭'
                and hd['chip'] == '오늘 완료' and hd['grid'] == 84 and hd['sum'] == ['6일', '6일', '43%']
                and hd['foot'] == ['습관 수정', '공유 카드', '닫기']
                and back['modal'] == 'goaldetail' and back['title'] == '2027 건강 목표' and back['habits'] == 2):
            ok('라이브 연결 습관 → 1.21.0 습관 상세(아침 스트레칭 · 오늘 완료 · 84칸 · 6일/6일/43%% · 하단 3버튼 · back=goaldetail) → 「닫기」 → 목표 상세 복귀')
        else:
            bad('라이브 습관 상세 이동/복귀 이상: %s / %s' % (hd, back))

        # 3) 완료/되돌리기 — 시트 즉시 재렌더 · 스크롤 유지 · XP·별·원장 불변
        before_sc = page.evaluate("() => { const b = document.querySelector('.modal__body'); b.scrollTop = Math.min(120, Math.max(0, b.scrollHeight - b.clientHeight)); return b.scrollTop; }")
        page.wait_for_timeout(150)
        page.click('#goal-done-btn')
        page.wait_for_timeout(580)
        d1 = page.evaluate(GOAL_JS)
        if (d1['modal'] == 'goaldetail' and d1['status'] == '달성 완료' and 'is-done' in (d1['statusCls'] or '')
                and d1['pct'] == '100%' and d1['detail'] == '완료한 목표예요' and d1['dday'] == '12월 21일 달성'
                and d1['foot'][1]['t'] == '되돌리기'
                and any(x['id'] == seed['g1Id'] and x['status'] == 'done' and x['doneAt'] for x in d1['state']['goals'])
                and d1['state']['xp'] == seed['xp0'] and d1['state']['points'] == seed['points0']
                and d1['state']['ledgerN'] == seed['ledgerN0']
                and abs(d1['scroll'] - min(before_sc, d1['maxScroll'])) <= 2
                and any('목표를 이뤘어요! 정말 멋져요' in t for t in d1['toasts'])):
            ok('라이브 「완료」: 달성 완료 · 100%% · 「완료한 목표예요」 · 12월 21일 달성 · 「되돌리기」 · 스크롤 %dpx 유지 · XP·별·원장 그대로' % before_sc)
        else:
            bad('라이브 완료 토글 이상: %s' % {k: d1[k] for k in ('status', 'statusCls', 'pct', 'detail', 'dday', 'foot', 'scroll', 'toasts')})
        page.evaluate("() => { document.querySelector('.modal__body').scrollTop = 0; }")
        page.wait_for_timeout(130)
        page.click('#goal-done-btn')
        page.wait_for_timeout(580)
        d2 = page.evaluate(GOAL_JS)
        if (d2['modal'] == 'goaldetail' and d2['status'] == '진행 중' and d2['pct'] == '39%'
                and d2['detail'] == '습관 12/31 · 할 일 1/2 자동 계산' and d2['dday'] == 'D-30' and d2['foot'][1]['t'] == '완료'
                and any(x['id'] == seed['g1Id'] and x['status'] == 'active' and not x['doneAt'] for x in d2['state']['goals'])
                and d2['state']['xp'] == seed['xp0'] and d2['state']['points'] == seed['points0']
                and d2['state']['ledgerN'] == seed['ledgerN0']):
            ok('라이브 「되돌리기」: 다시 진행 중(39%% · 습관 12/31 · 할 일 1/2 자동 계산 · D-30 · 「완료」) · XP·별·원장 그대로')
        else:
            bad('라이브 되돌리기 이상: %s' % {k: d2[k] for k in ('status', 'pct', 'detail', 'dday', 'foot')})
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(380)

        # 4) 목표 관리 목록 — 본문 버튼 + 수정/완료/삭제 분리 · 닫으면 목록 복귀
        page.click('.goal-card__head [data-act="goals-open"]')
        page.wait_for_timeout(540)
        gm = page.evaluate("""() => { const items = Array.from(document.querySelectorAll('#modal-root .goal-item'));
          return {modal: ND.App.ui.modal && ND.App.ui.modal.type, count: items.length,
            items: items.map(it => { const hit = it.querySelector('.goal-item__hit');
              const acts = Array.from(it.querySelectorAll('.goal-item__actions .btn')).map(b => ({t: b.textContent.trim(), act: b.getAttribute('data-act'), inHit: hit ? hit.contains(b) : null}));
              return {hit: hit ? {tag: hit.tagName, role: hit.getAttribute('role'), act: hit.getAttribute('data-act'), h: Math.round(hit.getBoundingClientRect().height), aria: hit.getAttribute('aria-label')} : null,
                title: (it.querySelector('.goal-item__title') || {}).textContent, acts: acts}; })}; }""")
        if (gm['modal'] == 'goals' and gm['count'] == 4
                and [x['title'] for x in gm['items']] == ['2027 건강 목표', '책 12권 읽기', '주말만 운동', '가벼워지기']
                and all(x['hit'] and x['hit']['tag'] == 'BUTTON' and x['hit']['role'] == 'button' and x['hit']['act'] == 'goal-detail'
                        and x['hit']['h'] >= 44 and '목표 상세 보기' in x['hit']['aria'] for x in gm['items'])
                and all([b['act'] for b in x['acts']] == ['goal-edit', 'goal-done', 'goal-delete'] and not any(b['inHit'] for b in x['acts']) for x in gm['items'])):
            ok('라이브 목표 관리 목록: 카드 본문 button(role=button · 44px · goal-detail · aria-label) 4개 · 수정/완료/삭제 버튼 본문 밖 분리')
        else:
            bad('라이브 목표 목록 이상: %s' % gm)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1220-live-list.png'))
        page.click('#modal-root .goal-item__hit >> nth=0')
        page.wait_for_timeout(520)
        from_list = page.evaluate(GOAL_JS)
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(440)
        back_list = page.evaluate("() => ({modal: ND.App.ui.modal && ND.App.ui.modal.type, items: document.querySelectorAll('#modal-root .goal-item').length})")
        if from_list['modal'] == 'goaldetail' and from_list['back'] == 'goals' and back_list['modal'] == 'goals' and back_list['items'] == 4:
            ok('라이브 목록 항목 → 목표 상세(back=goals) → 「닫기」 → 목표 관리 목록 복귀(4개)')
        else:
            bad('라이브 목록→상세→목록 이상: %s / %s' % (from_list['back'], back_list))
        page.click('.modal__head [data-act="modal-close"]')
        page.wait_for_timeout(300)

        # 5) 빈 상태 목표 (직접 맞춤 40% · D+3 · 할 일 연결 꺼짐)
        page.evaluate("""() => { const rows = Array.from(document.querySelectorAll('.goal-card .goal-row--btn'));
          const r = rows.find(x => (x.querySelector('.goal-row__title') || {}).textContent === '책 12권 읽기'); if (r) r.click(); }""")
        page.wait_for_timeout(520)
        e2 = page.evaluate(GOAL_JS)
        if (e2['modal'] == 'goaldetail' and e2['title'] == '책 12권 읽기' and e2['dday'] == 'D+3' and 'is-over' in (e2['ddayCls'] or '')
                and e2['hint'] == '목표일에서 3일 지났어요. 조금만 더 이어가요.'
                and e2['pct'] == '40%' and e2['detail'] == '직접 맞춘 진행률'
                and all(x['value'] == '–' and x['sub'] == '예정일 없음' for x in e2['rates'])
                and e2['habitsEmpty'] == '연결한 습관이 없어요. 목표를 수정해서 함께할 습관을 골라보세요.'
                and e2['tasksNote'] == '할 일 연결 꺼짐'
                and e2['tasksEmpty'] == '같은 카테고리 할 일 포함이 꺼져 있어요. 목표를 수정해서 켜면 할 일 완료율도 진행률에 들어가요.'
                and e2['reasonEmpty'] == '적어 둔 이유가 없어요. 목표를 수정해서 한 줄 남겨보세요.'):
            ok('라이브 빈 상태(책 12권 읽기): D+3(지남) · 직접 맞춤 40%% · 달성률 – · 습관 없음 · 할 일 연결 꺼짐 · 이유 없음 안내')
        else:
            bad('라이브 빈 상태 g2 이상: %s' % {k: e2[k] for k in ('title', 'dday', 'hint', 'pct', 'detail', 'rates', 'habitsEmpty', 'tasksNote', 'tasksEmpty', 'reasonEmpty')})
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1220-live-empty.png'))
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(360)

        # 6) D-DAY · 진행 기록 없음 목표
        page.evaluate("""() => { const rows = Array.from(document.querySelectorAll('.goal-card .goal-row--btn'));
          const r = rows.find(x => (x.querySelector('.goal-row__title') || {}).textContent === '주말만 운동'); if (r) r.click(); }""")
        page.wait_for_timeout(520)
        e4 = page.evaluate(GOAL_JS)
        if (e4['modal'] == 'goaldetail' and e4['dday'] == 'D-DAY' and 'is-today' in (e4['ddayCls'] or '')
                and e4['pct'] == '0%' and e4['detail'] == '연결된 습관·할 일 기록이 아직 없어요' and e4['progEmpty']
                and [x['value'] for x in e4['rates']] == ['0%', '0%', '0%']
                and e4['habits'][0]['title'] == '📚 일요일 정리' and e4['habits'][0]['today'] == '오늘은 쉬는 날'
                and e4['habits'][0]['stats'] == ['연속 0일', '최근 7일 0%', '최근 30일 0%']
                and e4['tasksNote'] == '기간 내 할 일 없음'
                and '\u201c일·공부\u201d 할 일이 없어요' in (e4['tasksEmpty'] or '')):
            ok('라이브 D-DAY 목표(주말만 운동): 0%% · 기록 없음 배너 · 달성률 3칸 0%% · 습관 1개(쉬는 날·연속 0일) · 일·공부 할 일 없음 안내')
        else:
            bad('라이브 D-DAY 목표 이상: %s' % {k: e4[k] for k in ('dday', 'pct', 'detail', 'progEmpty', 'rates', 'habits', 'tasksNote', 'tasksEmpty')})
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(360)

        # 7) 달성한 목표
        page.evaluate("""() => { const rows = Array.from(document.querySelectorAll('.goal-card .goal-row--btn'));
          const r = rows.find(x => (x.querySelector('.goal-row__title') || {}).textContent === '가벼워지기'); if (r) r.click(); }""")
        page.wait_for_timeout(520)
        e3 = page.evaluate(GOAL_JS)
        if (e3['modal'] == 'goaldetail' and e3['status'] == '달성 완료' and e3['pct'] == '100%'
                and e3['detail'] == '완료한 목표예요' and e3['dday'] == '12월 21일 달성' and e3['reason'] == '몸을 가볍게'
                and [x['t'] for x in e3['foot']] == ['목표 수정', '되돌리기', '닫기']):
            ok('라이브 달성한 목표(가벼워지기): 「달성 완료」 · 100%% · 「완료한 목표예요」 · 12월 21일 달성 · 하단 「되돌리기」')
        else:
            bad('라이브 달성 목표 이상: %s' % {k: e3[k] for k in ('status', 'pct', 'detail', 'dday', 'reason', 'foot')})
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(300)

        # 8) 390 · 320 넘침 · 줄바꿈 · 하단 버튼
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.wait_for_timeout(300)
            page.evaluate(SEED_MAIN, {})
            page.wait_for_timeout(480)
            page.evaluate("() => { const c = document.querySelector('.goal-card'); if (c) c.scrollIntoView({block: 'start'}); }")
            page.wait_for_timeout(180)
            c0 = page.evaluate(CLIP_CHECK)
            l0 = page.evaluate(LINE_ANALYZE, '.goal-card')
            page.evaluate("() => { const r = document.querySelector('.goal-card .goal-row--btn'); if (r) r.click(); }")
            page.wait_for_timeout(520)
            c1 = page.evaluate(CLIP_CHECK)
            l1 = page.evaluate(LINE_ANALYZE, '#modal-root')
            ov = page.evaluate("""() => Array.from(document.querySelectorAll('.gd-tag, .gd-sum__item, .gd-sum__value, .gd-habit, .gd-habit__top, .gd-task, .gd-empty, .gd-prog__pct, .gd-prog__detail, .gd-head__hint, .modal__foot .btn')).filter(x => x.scrollWidth > x.clientWidth + 1).map(x => String(x.className).slice(0, 30) + ':' + x.scrollWidth + '>' + x.clientWidth)""")
            foot_ok = page.evaluate("""() => { const bs = Array.from(document.querySelectorAll('.modal__foot .btn')); return {h: bs.map(x => Math.round(x.getBoundingClientRect().height)), sameRow: new Set(bs.map(x => Math.round(x.getBoundingClientRect().top))).size === 1}; }""")
            if w == 320:
                page.screenshot(path=os.path.join(OUT, 'noah-daily-v1220-live-detail-320.png'))
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(300)
            page.evaluate("""() => { const rows = Array.from(document.querySelectorAll('.goal-card .goal-row--btn'));
              const r = rows.find(x => (x.querySelector('.goal-row__title') || {}).textContent === '책 12권 읽기'); if (r) r.click(); }""")
            page.wait_for_timeout(480)
            c2 = page.evaluate(CLIP_CHECK)
            l2 = page.evaluate(LINE_ANALYZE, '#modal-root')
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(280)
            page.evaluate("""() => { const rows = Array.from(document.querySelectorAll('.goal-card .goal-row--btn'));
              const r = rows.find(x => (x.querySelector('.goal-row__title') || {}).textContent === '주말만 운동'); if (r) r.click(); }""")
            page.wait_for_timeout(480)
            c3 = page.evaluate(CLIP_CHECK)
            l3 = page.evaluate(LINE_ANALYZE, '#modal-root')
            page.click('.modal__foot [data-act="modal-close"]')
            page.wait_for_timeout(280)
            page.click('.goal-card__head [data-act="goals-open"]')
            page.wait_for_timeout(500)
            c4 = page.evaluate(CLIP_CHECK)
            l4 = page.evaluate(LINE_ANALYZE, '#modal-root')
            page.click('.modal__head [data-act="modal-close"]')
            page.wait_for_timeout(260)
            if all(c['sw'] <= c['cw'] + 1 and not c['over'] for c in (c0, c1, c2, c3, c4)) and not ov:
                ok('%d×%d 넘침 0 (홈 목표 카드 · 상세 · 빈 상태 g2/g4 · 목표 목록 · 칸 내부 가로 넘침 0)' % (w, h))
            else:
                bad('%d×%d 넘침: %s %s' % (w, h, [c['over'][:2] or c['sw'] for c in (c0, c1, c2, c3, c4)], ov[:3]))
            if all(x >= 44 for x in foot_ok['h']) and foot_ok['sameRow']:
                ok('%d×%d 하단 버튼 3개(목표 수정·완료·닫기): 44px 이상 · 한 줄 (%s)' % (w, h, '·'.join('%dpx' % x for x in foot_ok['h'])))
            else:
                bad('%d×%d 하단 버튼 배치 이상: %s' % (w, h, foot_ok))
            mids = l0['mids'] + l1['mids'] + l2['mids'] + l3['mids'] + l4['mids']
            orph = l0['orphans'] + l1['orphans'] + l2['orphans'] + l3['orphans'] + l4['orphans']
            if not orph and not mids:
                ok('%d×%d 고아 줄 0 · 단어 중간 줄바꿈 0 (홈 목표 카드 · 상세 · 빈 상태 · 목표 목록)' % (w, h))
            else:
                bad('%d×%d 줄바꿈 이상: %s %s' % (w, h, orph[:3], mids[:3]))
        page.set_viewport_size({'width': 390, 'height': 844})
        page.wait_for_timeout(200)

        if not errs:
            ok('콘솔 오류 0')
        else:
            bad('콘솔 오류 %d: %s' % (len(errs), errs[:3]))
        if not perrs:
            ok('페이지 오류 0')
        else:
            bad('페이지 오류: %s' % perrs[:3])
        miss = [u for u in failed if 'favicon' not in u]
        if not miss:
            ok('실패한 요청 0')
        else:
            bad('실패한 요청: %s' % miss[:3])
        b.close()
    print('=' * 62)
    print('스크린샷: %s/noah-daily-v1220-live-*.png' % OUT)
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗ ' + i)
        sys.exit(1)
    print('1.22.0 라이브 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
