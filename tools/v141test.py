#!/usr/bin/env python3
"""NOAH Daily 1.4.1 신규 검증: 오늘의 집중 타이머(뽀모도로) · 하루 첫 집중 보너스 ·
이번 달 기분 분포 · 카테고리별 달성률 · 레이아웃 · 저장 호환."""
import os
import re
import sys
import threading
import http.server
import socketserver
import functools

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v141test')
os.makedirs(OUT, exist_ok=True)

issues, checks = [], []
step = {'name': 'boot'}

# ── 시드: 오늘 할 일 3개(미완료 2 · 완료 1) + XP 0
SEED_FOCUS = """() => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname:'기헌', characterId:'cat', characterName:'나비'};
  const t = ND.Logic.todayKey();
  function task(id, title, cat, done) {
    st.tasks.push({id:id, title:title, date:t, time:null, priority:'normal', category:cat,
      memo:'', done:!!done, doneAt: done?t+'T09:00:00.000Z':null, notify:false,
      createdAt:t+'T08:00:00.000Z', updatedAt:t+'T09:00:00.000Z', repeat:null, seriesId:null, isSeries:false});
    if (done) st.ledger['task:'+id] = {xp:10, points:5, kind:'task', reason:title, date:t, at:t+'T09:00:00.000Z'};
  }
  task('f1', '보고서 초안 쓰기', 'work', false);
  task('f2', '영단어 20개 외우기', 'self', false);
  task('f3', '아침 스트레칭', 'health', true);
  st.progress.xp = 0; st.progress.points = 0; st.progress.lifetimePoints = 0;
  ND.Storage.save(st); ND.App.setState(st);
}"""

# ── 시드: 이번 달 기분 6일(😄3 · 🙂2 · 😐1) + 카테고리별 할 일
SEED_STATS = """() => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname:'기헌', characterId:'cat', characterName:'나비'};
  const L = ND.Logic; const t = L.todayKey(); const P = L.addDays;
  const y = L.parseKey(t).getFullYear(); const m = L.parseKey(t).getMonth();
  const pad = n => (n < 10 ? '0' : '') + n;
  const lastDay = y + '-' + pad(m + 1) + '-' + pad(new Date(y, m + 1, 0).getDate());
  const future = lastDay > t ? lastDay : null;
  function task(id, dateKey, cat, done) {
    st.tasks.push({id:id, title:'일 '+id, date:dateKey, time:null, priority:'normal', category:cat,
      memo:'', done:!!done, doneAt: done?dateKey+'T09:00:00.000Z':null, notify:false,
      createdAt:dateKey+'T08:00:00.000Z', updatedAt:dateKey+'T09:00:00.000Z', repeat:null, seriesId:null, isSeries:false});
  }
  /* 건강 2/3 · 일·공부 0/1 · 자기계발 1/1 */
  task('c1', t, 'health', true);
  task('c2', t, 'health', false);
  task('c3', P(t,-2), 'health', true);
  task('c4', t, 'work', false);
  task('c5', P(t,-1), 'self', true);
  if (future) task('c6', future, 'work', false);   /* 아직 오지 않은 날 → 모수에서 빠져야 함 */
  L.setMood(st, t, 5); L.setMood(st, P(t,-1), 5); L.setMood(st, P(t,-2), 5);
  L.setMood(st, P(t,-3), 4); L.setMood(st, P(t,-4), 4); L.setMood(st, P(t,-5), 3);
  ND.Storage.save(st); ND.App.setState(st);
  return {today: t, future: future, monthStart: y + '-' + pad(m + 1) + '-01'};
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


CLIP_CHECK = """() => {
  const vw = window.innerWidth;
  const res = {sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, over: [], clipped: [], tiny: []};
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
  const INTERACTIVE = ['BUTTON', 'A', 'INPUT', 'TEXTAREA', 'SELECT', 'LABEL'];
  document.querySelectorAll('#screen *, .modal *').forEach(el => {
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) return;
    const cs = getComputedStyle(el);
    if (cs.position === 'fixed') return;
    if (cs.visibility === 'hidden' || cs.display === 'none' || Number(cs.opacity) === 0) return;
    const interactive = INTERACTIVE.indexOf(el.tagName) >= 0 || el.getAttribute('role') === 'button';
    if (r.right > vw + 1 && interactive && !scrollableAncestor(el)) res.over.push({el: label(el), right: Math.round(r.right)});
    if (!interactive) return;
    let p = el.parentElement;
    while (p && p !== document.body) {
      const pcs = getComputedStyle(p);
      if ((pcs.overflow === 'hidden' || pcs.overflowX === 'hidden') && pcs.overflowY !== 'auto' && pcs.overflowY !== 'scroll') {
        const pr = p.getBoundingClientRect();
        if (pr.width > 0 && (r.left < pr.left - 1 || r.right > pr.right + 1)) { res.clipped.push({el: label(el), by: label(p)}); break; }
      }
      p = p.parentElement;
    }
    if (r.width < 28 || r.height < 28) res.tiny.push({el: label(el), w: Math.round(r.width), h: Math.round(r.height)});
  });
  return res;
}"""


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
        if ver == '1.34.0':
            ok('앱 버전 1.34.0 (1.4.1 기능 기준 검증)')
        else:
            bad('버전 표시 이상: %s' % ver)
        m = re.search(r"const VERSION = '([^']+)'", sw)
        if m and m.group(1) == 'noah-daily-v1.34.0-1':
            ok('서비스워커 캐시 noah-daily-v1.34.0-1')
        else:
            bad('서비스워커 캐시 버전 이상: %s' % (m.group(1) if m else '없음'))
        need = ['FOCUS_PRESETS', 'FOCUS_LINES', 'focusBonus', 'moodMonthStats', 'categoryMonthStats',
                'focus-link', 'focus-ring', 'mood-dist', 'cat-rate', "version: '1.34.0'",
                "case 'focusend':", "case 'breakend':"]
        miss = [n for n in need if n not in dist_txt]
        if miss:
            bad('dist 단일 파일에 빠진 내용: %s' % ', '.join(miss))
        else:
            ok('dist 단일 파일에 1.4.1 기능 포함 (%.0fKB)' % (os.path.getsize(os.path.join(ROOT, 'dist', 'noah-daily.html')) / 1024))

        # ── 2. 집중 타이머 진입 (홈 카드 · 할 일 줄 버튼)
        mark('2. 집중 타이머 진입')
        page.evaluate(SEED_FOCUS)
        page.wait_for_timeout(400)
        page.click('.nav-item[data-tab="home"]')
        page.wait_for_timeout(350)
        entry = page.evaluate("""() => {
          const link = document.querySelector('[data-act="focus-open"].focus-link');
          const rows = Array.from(document.querySelectorAll('.task-row')).map(r => ({
            id: (r.querySelector('.task-check') || {}).getAttribute('data-id'),
            btn: !!r.querySelector('.task-focus')
          }));
          return {link: !!link, linkTitle: link ? (link.querySelector('.focus-link__title') || {}).textContent : '',
                  linkSub: link ? (link.querySelector('.focus-link__sub') || {}).textContent : '',
                  linkTime: link ? (link.querySelector('.focus-link__time') || {}).textContent : '',
                  rows: rows, focusBtns: document.querySelectorAll('.task-focus').length};
        }""")
        if entry['link'] and entry['linkTime'] == '25:00':
            ok('홈에 집중 타이머 카드 (25:00 · %s)' % entry['linkSub'])
        else:
            bad('홈 집중 카드 이상: %s' % entry)
        f1 = [r for r in entry['rows'] if r['id'] == 'f1']
        f3 = [r for r in entry['rows'] if r['id'] == 'f3']
        if entry['focusBtns'] == 2 and f1 and f1[0]['btn'] and f3 and not f3[0]['btn']:
            ok('미완료 할 일 2개에만 집중 버튼 · 완료한 일에는 없음')
        else:
            bad('할 일 줄 집중 버튼 이상: %s' % entry)

        # 할 일 줄에서 바로 열기 → 그 할 일 이름 표시
        page.click('.task-row[data-id="f1"] .task-focus')
        page.wait_for_timeout(400)
        opened = page.evaluate("""() => {
          const f = document.querySelector('#modal-root .focus');
          return {modal: !!f, title: (document.querySelector('#modal-title') || {}).textContent || '',
                  time: (document.querySelector('#focus-time') || {}).textContent || '',
                  state: (document.querySelector('#focus-state') || {}).textContent || '',
                  taskname: (document.querySelector('#focus-taskname') || {}).textContent || '',
                  selected: (document.querySelector('#focus-task') || {}).value || '',
                  presets: document.querySelectorAll('[data-act="focus-preset"]').length,
                  active: (document.querySelector('[data-act="focus-preset"].is-active') || {}).getAttribute
                    ? document.querySelector('[data-act="focus-preset"].is-active').getAttribute('data-preset') : null,
                  snap: ND.App.focus.snapshot()};
        }""")
        if opened['modal'] and opened['presets'] == 3 and opened['active'] == 'focus25' and opened['time'] == '25:00':
            ok('집중 시트 열림 · 프리셋 3종 · 기본 25분(25:00)')
        else:
            bad('집중 시트 열기 이상: %s' % opened)
        if opened['taskname'] == '보고서 초안 쓰기' and opened['selected'] == 'f1' and opened['snap']['taskTitle'] == '보고서 초안 쓰기':
            ok('고른 할 일 이름 표시 (보고서 초안 쓰기)')
        else:
            bad('할 일 선택 표시 이상: %s' % opened)

        # ── 3. 프리셋 · 시작 · 일시정지 · 이어서 · 초기화
        mark('3. 시작·일시정지·초기화')
        page.click('[data-act="focus-preset"][data-preset="focus15"]')
        page.wait_for_timeout(300)
        p15 = page.evaluate("() => ({time: document.querySelector('#focus-time').textContent, snap: ND.App.focus.snapshot()})")
        if p15['time'] == '15:00' and p15['snap']['duration'] == 900 and p15['snap']['presetId'] == 'focus15':
            ok('15분 프리셋 → 15:00 · 900초')
        else:
            bad('15분 프리셋 이상: %s' % p15)

        page.click('#focus-toggle')
        page.wait_for_timeout(1300)
        run1 = page.evaluate("() => ({snap: ND.App.focus.snapshot(), label: document.querySelector('#focus-toggle-label').textContent, st: document.querySelector('#focus-state').textContent})")
        if run1['snap']['running'] and 896 <= run1['snap']['remaining'] <= 899 and run1['label'] == '일시정지':
            ok('시작하면 1초씩 줄어듦 (%d초 남음 · 버튼 「일시정지」)' % run1['snap']['remaining'])
        else:
            bad('타이머 시작 이상: %s' % run1)

        page.click('#focus-toggle')
        page.wait_for_timeout(250)
        paused_a = page.evaluate("() => ND.App.focus.snapshot()")
        page.wait_for_timeout(900)
        paused_b = page.evaluate("() => ({snap: ND.App.focus.snapshot(), label: document.querySelector('#focus-toggle-label').textContent})")
        if (not paused_a['running']) and paused_a['remaining'] == paused_b['snap']['remaining'] and paused_b['label'] in ('이어서',):
            ok('일시정지하면 시간이 멈춤 (%d초 유지 · 버튼 「이어서」)' % paused_b['snap']['remaining'])
        else:
            bad('일시정지 이상: %s / %s' % (paused_a, paused_b))

        page.click('#focus-toggle')
        page.wait_for_timeout(1200)
        resumed = page.evaluate("() => ND.App.focus.snapshot()")
        if resumed['running'] and resumed['remaining'] < paused_b['snap']['remaining']:
            ok('이어서 하면 멈춘 지점에서 계속')
        else:
            bad('이어서 하기 이상: %s' % resumed)

        page.click('[data-act="focus-reset"]')
        page.wait_for_timeout(300)
        reset = page.evaluate("() => ({snap: ND.App.focus.snapshot(), time: document.querySelector('#focus-time').textContent, st: document.querySelector('#focus-state').textContent})")
        if (not reset['snap']['running']) and reset['snap']['status'] == 'idle' and reset['time'] == '15:00':
            ok('초기화 → 15:00 · 준비 상태(시간 멈춤)')
        else:
            bad('초기화 이상: %s' % reset)

        # ── 4. 완료 보너스 (+5 XP · 원장 키 · 말풍선 · 소리 호출)
        mark('4. 완료 보너스')
        page.evaluate("""() => {
          window.__snd = [];
          const orig = ND.Sound.play;
          ND.Sound.play = function (n) { window.__snd.push(n); return orig.apply(this, arguments); };
          const t = ND.Logic.todayKey();
          window.__core = {xp: ND.App.getState().progress.xp, ledger: !!ND.App.getState().ledger['focus:' + t], today: t};
        }""")
        page.click('#focus-toggle')
        page.wait_for_timeout(400)
        page.evaluate("() => ND.App.focus.setRemaining(1)")
        page.wait_for_timeout(1700)
        done1 = page.evaluate("""() => {
          const s = ND.App.getState(); const t = ND.Logic.todayKey();
          const rec = s.ledger['focus:' + t] || null;
          const bub = document.querySelector('.hero__bubble');
          return {snap: ND.App.focus.snapshot(), xp: s.progress.xp, rec: rec,
                  toasts: document.querySelector('#toast-root').textContent,
                  bubble: bub ? bub.textContent : '', cheer: bub ? bub.classList.contains('is-cheer') : false,
                  snd: window.__snd.slice(), doneEl: !!document.querySelector('.focus__done'),
                  ledgerKeys: Object.keys(s.ledger).filter(k => k.indexOf('focus:') === 0)};
        }""")
        core = page.evaluate("() => window.__core")
        if done1['snap']['status'] == 'done' and done1['snap']['doneKind'] == 'focus' and done1['doneEl']:
            ok('시간이 다 되면 집중 완료 상태 (완료 안내 표시)')
        else:
            bad('완료 상태 이상: %s' % done1)
        if done1['rec'] and done1['rec']['xp'] == 5 and done1['rec']['kind'] == 'focus' and done1['xp'] == core['xp'] + 5:
            ok('첫 집중 완료 +5 XP 지급 · 원장 키 focus:%s' % core['today'])
        else:
            bad('완료 보너스 이상: xp %s → %s / %s' % (core['xp'], done1['xp'], done1['rec']))
        if '첫 집중 완료' in done1['toasts'] and done1['cheer']:
            ok('축하 말풍선 + 토스트 표시')
        else:
            bad('축하 표시 이상: %s / cheer=%s' % (done1['toasts'], done1['cheer']))
        if 'focusend' in done1['snd']:
            ok('WebAudio 완료 효과음 호출 (focusend)')
        else:
            bad('완료 효과음 미호출: %s' % done1['snd'])

        # ── 5. 같은 날 두 번째 완료는 보너스 없음
        mark('5. 중복 방지')
        xp_before = done1['xp']
        page.click('#focus-toggle')   # 「다시 시작」 → 초기화 후 시작
        page.wait_for_timeout(500)
        restart = page.evaluate("() => ND.App.focus.snapshot()")
        if restart['running'] and restart['status'] == 'running' and restart['remaining'] > 800:
            ok('완료 뒤 「다시 시작」은 같은 프리셋으로 새로 시작')
        else:
            bad('다시 시작 이상: %s' % restart)
        page.evaluate("() => ND.App.focus.setRemaining(1)")
        page.wait_for_timeout(1700)
        done2 = page.evaluate("""() => {
          const s = ND.App.getState(); const t = ND.Logic.todayKey();
          return {snap: ND.App.focus.snapshot(), xp: s.progress.xp, rec: s.ledger['focus:' + t] || null,
                  toasts: document.querySelector('#toast-root').textContent,
                  awards: Object.keys(s.ledger).filter(k => k.indexOf('focus:') === 0).length,
                  snd: window.__snd.slice()};
        }""")
        if done2['xp'] == xp_before and done2['awards'] == 1 and done2['snap']['award'] is None:
            ok('두 번째 완료는 XP 변화 없음 (원장 1건 유지 · +5 XP 그대로)')
        else:
            bad('중복 지급 발생: xp %s → %s / 원장 %s건' % (xp_before, done2['xp'], done2['awards']))
        if '이미 받았어요' in done2['toasts']:
            ok('“오늘 첫 집중 보너스는 이미 받았어요” 안내')
        else:
            bad('중복 안내 없음: %s' % done2['toasts'])

        # ── 6. 휴식 프리셋은 XP 없음
        mark('6. 휴식')
        page.click('[data-act="focus-preset"][data-preset="break5"]')
        page.wait_for_timeout(300)
        brk = page.evaluate("() => ({snap: ND.App.focus.snapshot(), time: document.querySelector('#focus-time').textContent, hint: document.querySelector('.focus__hint').textContent})")
        if brk['time'] == '05:00' and brk['snap']['kind'] == 'break' and '경험치가 없' in brk['hint']:
            ok('5분 휴식 프리셋 · 휴식에는 XP 없음 안내')
        else:
            bad('휴식 프리셋 이상: %s' % brk)
        page.click('#focus-toggle')
        page.wait_for_timeout(400)
        page.evaluate("() => ND.App.focus.setRemaining(1)")
        page.wait_for_timeout(1700)
        done3 = page.evaluate("""() => {
          const s = ND.App.getState();
          return {snap: ND.App.focus.snapshot(), xp: s.progress.xp,
                  toasts: document.querySelector('#toast-root').textContent, snd: window.__snd.slice()};
        }""")
        if done3['xp'] == xp_before and done3['snap']['doneKind'] == 'break' and '휴식 완료' in done3['toasts'] and 'breakend' in done3['snd']:
            ok('휴식 완료는 XP 없이 축하·소리만 (breakend)')
        else:
            bad('휴식 완료 이상: %s' % done3)

        # ── 7. 시트를 닫아도 타이머는 계속 (홈 카드에 남은 시간)
        mark('7. 닫아도 계속')
        page.click('[data-act="focus-preset"][data-preset="focus25"]')
        page.wait_for_timeout(250)
        page.click('#focus-toggle')
        page.wait_for_timeout(600)
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(1400)
        while_closed = page.evaluate("""() => {
          const snap = ND.App.focus.snapshot();
          const link = document.querySelector('#focus-link');
          return {snap: snap, modal: !!document.querySelector('#modal-root .focus'),
                  linkTitle: link ? (link.querySelector('#focus-link-title') || link.querySelector('.focus-link__title')).textContent : '',
                  linkSub: link ? link.querySelector('.focus-link__sub').textContent : '',
                  linkTime: link ? link.querySelector('.focus-link__time').textContent : ''};
        }""")
        if (not while_closed['modal']) and while_closed['snap']['running'] and '진행 중' in while_closed['linkTitle']:
            ok('시트를 닫아도 계속 진행 · 홈 카드에 「집중 중 · %s」' % while_closed['linkSub'])
        else:
            bad('닫은 뒤 상태 이상: %s' % while_closed)
        if re.match(r'^\d\d:\d\d$', while_closed['linkTime']) and while_closed['linkTime'] < '25:00':
            ok('홈 카드에 남은 시간 %s 표시' % while_closed['linkTime'])
        else:
            bad('홈 카드 남은 시간 이상: %s' % while_closed['linkTime'])
        page.click('#focus-link')
        page.wait_for_timeout(350)
        reopened = page.evaluate("() => ({modal: !!document.querySelector('#modal-root .focus'), time: document.querySelector('#focus-time').textContent, label: document.querySelector('#focus-toggle-label').textContent})")
        if reopened['modal'] and reopened['label'] == '일시정지':
            ok('다시 열면 진행 중인 타이머가 이어짐 (%s)' % reopened['time'])
        else:
            bad('다시 열기 이상: %s' % reopened)
        page.click('[data-act="focus-reset"]')
        page.wait_for_timeout(250)
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(250)

        # ── 8. 이번 달 기분 분포
        mark('8. 기분 분포')
        page.evaluate(SEED_STATS)
        page.wait_for_timeout(400)
        page.click('.nav-item[data-tab="stats"]')
        page.wait_for_timeout(500)
        md = page.evaluate("""() => {
          const s = ND.App.getState();
          const d = ND.Logic.moodMonthStats(s);
          const row = v => {
            const el = document.querySelector('#mood-dist [data-mood="' + v + '"]');
            if (!el) return null;
            return {count: el.querySelector('.mood-dist__count').textContent.replace('회', ''),
                    w: el.querySelector('.mood-dist__bar > i').style.width,
                    emoji: el.querySelector('.mood-dist__emoji').textContent};
          };
          const head = document.querySelector('#mood-dist .section-head');
          return {total: d.total, avg: Math.round(d.average * 100) / 100, top: d.top ? d.top.value : null,
                  counts: d.rows.map(r => [r.value, r.count]),
                  rows: {'5': row(5), '4': row(4), '3': row(3), '2': row(2), '1': row(1)},
                  headSub: head ? head.querySelector('.muted').textContent : '',
                  topText: (document.querySelector('.mood-dist__top') || {}).textContent || '',
                  zero: (document.querySelector('#mood-dist [data-mood="1"]') || {}).className || ''};
        }""")
        if md['total'] == 6 and md['counts'] == [[5, 3], [4, 2], [3, 1], [2, 0], [1, 0]] and md['top'] == 5:
            ok('이번 달 기분 6일 집계 (😄3 · 🙂2 · 😐1 · 평균 %s)' % md['avg'])
        else:
            bad('기분 분포 계산 이상: %s' % md)
        if md['rows']['5'] and md['rows']['5']['count'] == '3' and md['rows']['5']['w'].startswith('50'):
            ok('😄 막대 50% · 3회 표시')
        else:
            bad('기분 막대/횟수 이상: %s' % md['rows']['5'])
        if md['rows']['1'] and 'is-zero' in md['zero']:
            ok('기록 없는 기분(😢)은 흐리게 0회')
        else:
            bad('0회 행 표시 이상: %s' % md['zero'])
        if '가장 많았' in md['topText'] and '6일 기록' in md['headSub']:
            ok('“이번 달은 😄 매우 좋음이 가장 많았어요” 요약')
        else:
            bad('기분 요약 문구 이상: %s / %s' % (md['topText'], md['headSub']))

        # ── 9. 카테고리별 달성률
        mark('9. 카테고리별 달성률')
        cat = page.evaluate("""() => {
          const s = ND.App.getState();
          const c = ND.Logic.categoryMonthStats(s);
          const row = id => {
            const el = document.querySelector('#cat-rate [data-cat="' + id + '"]');
            if (!el) return null;
            return {rate: el.getAttribute('data-rate'),
                    num: el.querySelector('.cat-stat__num').textContent.trim(),
                    w: el.querySelector('.cat-stat__bar > i').style.width};
          };
          return {rows: c.rows.map(r => [r.id, Math.round(r.rate * 100), r.done, r.total]),
                  total: c.total, done: c.done, to: c.to,
                  dom: {health: row('health'), work: row('work'), self: row('self'), home: row('home')},
                  head: (document.querySelector('#cat-rate .section-head .muted') || {}).textContent || '',
                  best: (document.querySelector('.cat-stat__best') || {}).textContent || '',
                  order: Array.from(document.querySelectorAll('#cat-rate .cat-stat')).map(x => x.getAttribute('data-cat'))};
        }""")
        if cat['rows'] == [['self', 100, 1, 1], ['health', 67, 2, 3], ['work', 0, 0, 1]] and cat['total'] == 5:
            ok('카테고리별 완료율 (자기계발 100% · 건강 67% · 일·공부 0%) · 달성률 순 정렬')
        else:
            bad('카테고리 계산 이상: %s' % cat)
        if cat['total'] == 5 and cat['done'] == 3 and cat['to'] <= cat['to']:
            ok('아직 오지 않은 날의 할 일은 모수에서 제외 (이번 달 %d/%d)' % (cat['done'], cat['total']))
        else:
            bad('모수 범위 이상: %s' % cat)
        if cat['dom']['health'] and cat['dom']['health']['rate'] == '67' and '2/3' in cat['dom']['health']['num']:
            ok('건강 카드에 67% · 2/3 표시')
        else:
            bad('카테고리 카드 이상: %s' % cat['dom']['health'])
        if cat['dom']['self']['rate'] == '100' and not cat['dom']['home']:
            ok('100% 달성 카테고리 표시 · 할 일 없는 카테고리는 숨김')
        else:
            bad('카테고리 표시 이상: %s' % cat['dom'])
        if '자기계발' in cat['best'] and cat['order'] == ['self', 'health', 'work']:
            ok('“가장 잘 지킨 카테고리는 ✨ 자기계발 (100%)” · 화면 순서 일치')
        else:
            bad('카테고리 요약/순서 이상: %s / %s' % (cat['best'], cat['order']))
        shot(page, '01-390-stats')

        # ── 10. 레이아웃 (390 · 320)
        mark('10. 레이아웃')
        for (w, hh) in [(390, 844), (320, 568)]:
            c2 = b.new_context(viewport={'width': w, 'height': hh}, device_scale_factor=2, locale='ko-KR',
                               timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
            pg = c2.new_page()
            perrs = []
            pg.on('pageerror', lambda e, t=(w, hh): perrs.append('pageerror %sx%s: %s' % (t[0], t[1], e)))
            pg.on('console', lambda m, t=(w, hh): perrs.append('console %sx%s: %s' % (t[0], t[1], m.text)) if m.type == 'error' else None)
            pg.goto(base + 'index.html', wait_until='networkidle')
            pg.wait_for_timeout(300)
            pg.evaluate(SEED_FOCUS)
            pg.wait_for_timeout(300)
            views = [
                ('home', None),
                ('stats', None),
                ('focus-idle', None),
                ('focus-running', None),
            ]
            for name, _ in views:
                if name == 'home':
                    pg.click('.nav-item[data-tab="home"]')
                elif name == 'stats':
                    pg.click('.nav-item[data-tab="stats"]')
                elif name == 'focus-idle':
                    pg.click('.nav-item[data-tab="home"]')
                    pg.wait_for_timeout(200)
                    pg.click('#focus-link')
                elif name == 'focus-running':
                    pg.click('#focus-toggle')
                pg.wait_for_timeout(450)
                r = pg.evaluate(CLIP_CHECK)
                fits = r['sw'] <= r['cw'] + 1 and not r['over'] and not r['clipped']
                if fits:
                    ok('%d×%d %s 넘침 0 (작은 버튼 %d)' % (w, hh, name, len(r['tiny'])))
                else:
                    bad('%d×%d %s 넘침: sw=%s cw=%s over=%s clip=%s' % (w, hh, name, r['sw'], r['cw'], r['over'][:3], r['clipped'][:3]))
                if w == 320 and name == 'focus-idle':
                    shot(pg, '02-320-focus')
                if w == 390 and name == 'focus-running':
                    shot(pg, '03-390-focus')
            if perrs:
                bad('%d×%d 콘솔 오류 %d건: %s' % (w, hh, len(perrs), perrs[:3]))
            else:
                ok('%d×%d 콘솔 오류 0' % (w, hh))
            c2.close()

        # ── 11. 저장 호환 (focus 원장 · 백업 왕복)
        mark('11. 저장 호환')
        compat = page.evaluate("""() => {
          const t = ND.Logic.todayKey();
          const raw = {app:'NOAH Daily', schemaVersion:2, onboarded:true,
            profile:{nickname:'기헌', characterId:'fox', characterName:'여우'},
            tasks:[{id:'c1', title:'1.4.0 할 일', date:t, priority:'normal', category:'etc', done:true}],
            habits:[], habitLog:{}, logs:{}, occurrences:{}, achievements:{},
            ledger:{'task:c1':{xp:10, points:5, kind:'task', reason:'', date:t}},
            progress:{xp:10, points:5, lifetimePoints:5, bestLevel:1},
            settings:{mode:'system', accent:'peach', animations:'full'}};
          raw.ledger['focus:'+t] = {xp:5, points:0, kind:'focus', reason:'첫 집중 완료 보너스', date:t, at:t+'T10:00:00.000Z'};
          const v = ND.Storage.validate(raw, {silent:true});
          if (!v.ok) return {ok:false, errors:v.errors};
          ND.App.setState(v.state);
          const s = ND.App.getState();
          const ex = ND.Storage.exportJSON(s);
          const back = ND.Storage.parseBackup(ex.text);
          const md = ND.Logic.moodMonthStats(s);
          const cc = ND.Logic.categoryMonthStats(s);
          return {ok:true, focus: s.ledger['focus:'+t] ? s.ledger['focus:'+t].kind : null,
                  xp: s.progress.xp, done: ND.Logic.focusDone(s),
                  restore: back.ok && back.state.ledger['focus:'+t] ? back.state.ledger['focus:'+t].xp : null,
                  emptyMood: md.total, catRows: cc.rows.length};
        }""")
        if compat['ok'] and compat['focus'] == 'focus' and compat['xp'] == 10 and compat['done']:
            ok('1.4.0 저장분 + focus 원장 복원 · 그날 보너스 중복 없음')
        else:
            bad('저장 호환 이상: %s' % compat)
        if compat['restore'] == 5:
            ok('백업 내보내기 → 복원 왕복에 focus 원장 유지')
        else:
            bad('백업 왕복 이상: %s' % compat)
        page.evaluate("""() => { const st = ND.createState(); st.onboarded = true;
          st.profile = {nickname:'기헌', characterId:'cat', characterName:'나비'};
          ND.App.setState(st); }""")
        page.wait_for_timeout(350)
        page.click('.nav-item[data-tab="stats"]')
        page.wait_for_timeout(450)
        empty = page.evaluate("""() => {
          const t = sel => { const el = document.querySelector(sel); return el ? el.textContent.trim() : null; };
          return {moodTitle: t('#mood-dist .empty__title'), moodBtn: !!document.querySelector('#mood-dist [data-act=\"diary-open\"]'),
                  catTitle: t('#cat-rate .empty__title'), catRows: document.querySelectorAll('#cat-rate .cat-stat').length,
                  moodRows: document.querySelectorAll('#mood-dist .mood-dist__row').length};
        }""")
        if empty['moodTitle'] and '아직 기록하지 않았어요' in empty['moodTitle'] and empty['moodBtn'] and empty['moodRows'] == 0:
            ok('기분 기록이 없으면 빈 안내 + 오늘 기분 남기기 버튼')
        else:
            bad('기분 빈 상태 이상: %s' % empty)
        if empty['catTitle'] and '아직 없어요' in empty['catTitle'] and empty['catRows'] == 0:
            ok('이번 달 할 일이 없으면 카테고리 빈 안내')
        else:
            bad('카테고리 빈 상태 이상: %s' % empty)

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
    print('1.4.1 신규 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
