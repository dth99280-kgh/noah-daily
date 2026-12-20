#!/usr/bin/env python3
"""NOAH Daily 1.16.0 라이브(GitHub Pages) 검증:
HTTP 200 (index·sw·js·css·dist·docs 1.16.0/레퍼런스·치비 자산 5+9+40+39) · sw 캐시 noah-daily-v1.16.0-1 · 앱 버전 1.16.0 ·
수정 모달 단계 순서 바꾸기(↑ 위로 · 44px · 처음/마지막 비활성 · 저장) →
단계 체크 시트에서 Enter 추가 · 행별 빼기 → 칩 1/3 · 루틴 팩 편집에서 오늘 할 일의 단계 담기(단계 유무 표시) → 팩 추가 시 단계 들어감 ·
390/320 넘침 0 · 고아 줄·단어 중간 줄바꿈 0 · 콘솔·페이지·요청 오류 0 ·
대표 스크린샷 3장 저장 (downloads/art/noah-daily-v1160-live-{order,sheet,pack}.png)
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
          'docs/v1.16.0.md', 'docs/v1.16.0-references.md'] + \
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


SEED = r"""(opts) => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  const t = ND.Logic.todayKey();
  ND.Logic.saveTask(st, {title: '물 1L 마시기', date: t, time: '08:00', priority: 'important', category: 'health'});
  ND.Logic.saveTask(st, {title: '책상 정리하기', date: t, time: '14:00', priority: 'normal', category: 'home', steps: [
    {id: 'sa', text: '책 쌓기', done: false}, {id: 'sb', text: '먼지 닦기', done: true}, {id: 'sc', text: '펜 꽂기', done: false}
  ]});
  ND.Logic.saveTask(st, {title: '주말 대청소 준비하기', date: t, priority: 'hard', category: 'home', repeat: {freq: 'daily', interval: 1}, steps: [
    {id: 's1', text: '창문 닦을 걸레와 세제 준비하기', done: true}, {id: 's2', text: '방마다 버릴 물건 모으기', done: true}
  ]});
  ND.Storage.save(st); ND.App.setState(st); window.__st = st;
  const h = document.querySelector('.nav-item[data-tab="home"]'); if (h) h.click();
}"""

CLIP_CHECK = r"""() => {
  const vw = window.innerWidth;
  const res = {sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, over: []};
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
  document.querySelectorAll('#screen *, .modal *').forEach(el => {
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) return;
    const cs = getComputedStyle(el);
    if (cs.position === 'fixed' || cs.visibility === 'hidden' || cs.display === 'none') return;
    const interactive = ['BUTTON', 'A', 'INPUT', 'TEXTAREA', 'SELECT', 'LABEL'].indexOf(el.tagName) >= 0 ||
      el.getAttribute('role') === 'button' || el.getAttribute('role') === 'checkbox';
    if (r.right > vw + 1 && interactive && !scrollableAncestor(el)) {
      res.over.push(el.tagName + '.' + String(el.className).slice(0, 24));
    }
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
    with urllib.request.urlopen(BASE + 'sw.js?v=1160', timeout=25) as r:
        sw = r.read().decode('utf-8', 'ignore')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.16.0-1' and './assets/wearables/straw.webp' in sw and '/assets/wearables/cat/' not in sw:
        ok('sw.js 라이브: 캐시 noah-daily-v1.16.0-1 · 공용 착용 39종 포함')
    else:
        bad('sw.js 라이브 이상: %s' % (m.group(1) if m else '없음'))
    with urllib.request.urlopen(BASE + 'js/data.js?v=1160', timeout=25) as r:
        dj = r.read().decode('utf-8', 'ignore')
    if "version: '1.16.0'" in dj and 'ND.TASK_STEPS_MAX = 10' in dj and 'ND.TASK_STEP_TEXT_MAX = 60' in dj:
        ok('data.js 라이브 버전 1.16.0 · 단계 상수 10·60')
    else:
        bad('data.js 라이브 버전/상수 이상')
    with urllib.request.urlopen(BASE + 'docs/v1.16.0.md', timeout=25) as r:
        dd = r.read().decode('utf-8', 'ignore')
    if '하위 체크리스트 2차' in dd and 'moveTaskStep' in dd and '한계' in dd:
        ok('docs/v1.16.0.md 라이브 반영')
    else:
        bad('docs/v1.16.0.md 라이브 내용 부족')
    with urllib.request.urlopen(BASE + 'docs/v1.16.0-references.md', timeout=25) as r:
        dr = r.read().decode('utf-8', 'ignore')
    if '레퍼런스' in dr and 'Todoist' in dr and 'TasksBoard' in dr and 'TickTick' in dr:
        ok('docs/v1.16.0-references.md 라이브 반영')
    else:
        bad('docs/v1.16.0-references.md 라이브 내용 부족')
    with urllib.request.urlopen(BASE + 'dist/noah-daily.html?v=1160', timeout=25) as r:
        dh = r.read().decode('utf-8', 'ignore')
    if "version: '1.16.0'" in dh and 'moveTaskStep' in dh and 'addStepToTask' in dh and 'task-step-move' in dh and 'pack-item__steps' in dh:
        ok('dist 단일 파일 라이브 1.16.0 · 순서 바꾸기·시트 추가/빼기·팩 단계 포함')
    else:
        bad('dist 라이브 내용 이상')


def main():
    http_checks()
    print('· 2. 브라우저 (390×844 · 320×568)')
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-dev-shm-usage', '--mute-audio'])
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True, accept_downloads=True)
        page = ctx.new_page()
        errs, perrs, failed = [], [], []
        page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: perrs.append(str(e)))
        page.on('requestfailed', lambda r: failed.append(r.url))
        page.goto(BASE + 'index.html?v=1160', wait_until='networkidle')
        page.wait_for_timeout(700)
        ver = page.evaluate('() => ND.APP.version')
        if ver == '1.16.0':
            ok('라이브 실행 버전 1.16.0')
        else:
            bad('라이브 실행 버전 이상: %s' % ver)

        page.evaluate(SEED, {})
        page.wait_for_timeout(620)

        # 1) 수정 모달: ↑ 위로로 순서 바꾸기 → 저장 (대표 스크린샷 order)
        page.evaluate("""() => { const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(x => x.querySelector('.task-title').innerText === '책상 정리하기'); r.querySelector('.task-main').click(); }""")
        page.wait_for_timeout(380)
        mg = page.evaluate("""() => { const m = document.querySelector('.modal');
          const rows = Array.from(m.querySelectorAll('.task-step-row'));
          const R = e => { const b = e.getBoundingClientRect(); return {w: Math.round(b.width), h: Math.round(b.height)}; };
          return {title: m.querySelector('#modal-title').innerText, rows: rows.length,
            moves: rows.map(r => Array.from(r.querySelectorAll('.task-step-move')).map(b => ({act: b.getAttribute('data-act'), dis: b.disabled, label: b.getAttribute('aria-label'), w: R(b).w, h: R(b).h}))),
            vals: rows.map(r => r.querySelector('input').value)}; }""")
        if (mg['title'] == '할 일 수정' and mg['rows'] == 3 and mg['vals'] == ['책 쌓기', '먼지 닦기', '펜 꽂기']
                and mg['moves'][0][0]['dis'] is True and mg['moves'][0][1]['dis'] is False
                and mg['moves'][2][0]['dis'] is False and mg['moves'][2][1]['dis'] is True
                and all(x['w'] >= 44 and x['h'] >= 44 for r in mg['moves'] for x in r)
                and mg['moves'][0][0]['label'] == '단계 1 위로 옮기기'):
            ok('라이브 수정 모달: 단계 3행 · ↑ 위로/↓ 아래로 %d×%d 이상 · 처음 위로·마지막 아래로 비활성' % (mg['moves'][0][0]['w'], mg['moves'][0][0]['h']))
        else:
            bad('라이브 수정 모달 순서 버튼 이상: %s' % mg)
        page.click('[data-act="task-step-up"][data-index="2"]')
        page.wait_for_timeout(280)
        page.evaluate("() => { const sec = document.querySelector('.task-steps'); if (sec) sec.scrollIntoView({block: 'start'}); }")
        page.wait_for_timeout(220)
        ord_vals = page.evaluate("() => Array.from(document.querySelectorAll('.task-step-row input')).map(x => x.value)")
        if ord_vals == ['책 쌓기', '펜 꽂기', '먼지 닦기']:
            ok('라이브 ↑ 위로(3번째): [책 쌓기, 펜 꽂기, 먼지 닦기]')
        else:
            bad('라이브 순서 바꾸기 이상: %s' % ord_vals)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1160-live-order.png'))
        page.click('[data-act="task-save"]')
        page.wait_for_timeout(420)
        saved = page.evaluate("() => ND.App.getState().tasks.find(x => x.title === '책상 정리하기').steps.map(x => x.text + ':' + x.done)")
        if saved == ['책 쌓기:false', '펜 꽂기:false', '먼지 닦기:true']:
            ok('라이브 순서 저장: 책 쌓기 → 펜 꽂기 → 먼지 닦기(✓ 유지)')
        else:
            bad('라이브 순서 저장 이상: %s' % saved)

        # 2) 시트: Enter로 추가 · 행별 휴지통으로 빼기 (대표 스크린샷 sheet)
        before = page.evaluate("() => { const s = ND.App.getState(); return {xp: s.progress.xp, pt: s.progress.points, led: Object.keys(s.ledger).length}; }")
        page.evaluate("""() => { const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(x => x.querySelector('.task-title').innerText === '책상 정리하기'); r.querySelector('.task-steps-chip').click(); }""")
        page.wait_for_timeout(380)
        sh = page.evaluate("""() => { const m = document.querySelector('.modal');
          return {count: m.querySelector('.steps-sheet__count').innerText.replace(/\\s+/g, ''),
            lines: m.querySelectorAll('.step-line').length, rems: m.querySelectorAll('.step-remove').length,
            remH: Math.round(m.querySelector('.step-remove').getBoundingClientRect().height),
            inpMax: m.querySelector('[data-field="sheetStepDraft"]').getAttribute('maxlength'),
            btnH: Math.round(m.querySelector('[data-act="step-add"]').getBoundingClientRect().height),
            foot: Array.from(m.querySelectorAll('.modal__foot .btn')).map(x => x.innerText.trim())}; }""")
        if sh == {'count': '1/3', 'lines': 3, 'rems': 3, 'remH': 44, 'inpMax': '60', 'btnH': 44, 'foot': ['할 일 수정', '닫기']}:
            ok('라이브 단계 체크 시트: 1/3 · 3행 휴지통 44px · 입력줄(60자)+추가 44px · 「할 일 수정」/「닫기」 유지')
        else:
            bad('라이브 시트 구성 이상: %s' % sh)
        page.fill('[data-field="sheetStepDraft"]', '창문 열기')
        page.press('[data-field="sheetStepDraft"]', 'Enter')
        page.wait_for_timeout(420)
        add1 = page.evaluate("() => ({count: document.querySelector('.steps-sheet__count').innerText.replace(/\\s+/g, ''), texts: Array.from(document.querySelectorAll('.step-row__text')).map(x => x.innerText)})")
        sid = page.evaluate("""() => { const l = Array.from(document.querySelectorAll('.step-line')).find(x => x.querySelector('.step-row__text').innerText === '책 쌓기'); return l ? l.getAttribute('data-step-id') : null; }""")
        page.click('.step-remove[data-step="%s"]' % sid)
        page.wait_for_timeout(420)
        rm1 = page.evaluate("""() => { const s = ND.App.getState(); const t = s.tasks.find(x => x.title === '책상 정리하기');
          const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(x => x.querySelector('.task-title').innerText === '책상 정리하기');
          return {count: document.querySelector('.steps-sheet__count').innerText.replace(/\\s+/g, ''),
            texts: Array.from(document.querySelectorAll('.step-row__text')).map(x => x.innerText),
            st: t.steps.map(x => x.text + ':' + x.done),
            ls: JSON.parse(localStorage.getItem(ND.APP.storageKey)).tasks.find(x => x.title === '책상 정리하기').steps.map(x => x.text),
            chip: r.querySelector('.task-steps-chip').innerText.replace(/\\s+/g, ''), xp: s.progress.xp, pt: s.progress.points, led: Object.keys(s.ledger).length}; }""")
        if (add1 == {'count': '1/4', 'texts': ['책 쌓기', '펜 꽂기', '먼지 닦기', '창문 열기']}
                and rm1['count'] == '1/3' and rm1['texts'] == ['펜 꽂기', '먼지 닦기', '창문 열기']
                and rm1['st'] == ['펜 꽂기:false', '먼지 닦기:true', '창문 열기:false'] and rm1['ls'] == ['펜 꽂기', '먼지 닦기', '창문 열기']
                and rm1['chip'] == '1/3' and rm1['xp'] == before['xp'] and rm1['pt'] == before['pt'] and rm1['led'] == before['led']):
            ok('라이브 시트 추가/빼기: Enter → 창문 열기(1/4) · 「책 쌓기」 빼기 → 1/3 · 즉시 localStorage 저장 · 뒤 칩 1/3 · XP/별/원장 변화 0')
        else:
            bad('라이브 시트 추가/빼기 이상: %s / %s (before %s)' % (add1, rm1, before))
        page.wait_for_timeout(2500)   # 토스트가 사라진 뒤 대표 스크린샷
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1160-live-sheet.png'))
        page.click('.modal__head [data-act="modal-close"]')
        page.wait_for_timeout(260)

        # 3) 루틴 팩: 오늘 할 일에서 담기 → 단계 유무 표시 (대표 스크린샷 pack) → 저장 → 내일 추가 시 단계 들어감
        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"calendar\"]').click()")
        page.wait_for_timeout(320)
        page.evaluate("() => document.querySelector('[data-act=\"task-new\"]').click()")
        page.wait_for_timeout(360)
        page.click('[data-act="my-pack-new"]')
        page.wait_for_timeout(340)
        page.click('[data-act="my-pack-mode"][data-mode="today"]')
        page.wait_for_timeout(360)
        picks = page.evaluate("() => Array.from(document.querySelectorAll('.pack-pick')).map(b => ({id: b.getAttribute('data-id'), title: b.querySelector('.pack-pick__title').innerText.trim(), meta: b.querySelector('.pack-pick__meta').innerText.trim()}))")
        psteps = [x for x in picks if '책상 정리하기' in x['title']]
        pnone = [x for x in picks if '물 1L 마시기' in x['title']]
        if psteps and '단계 3개' in psteps[0]['meta'] and pnone and '단계' not in pnone[0]['meta']:
            ok('라이브 팩 「오늘 할 일에서 담기」: 책상 정리하기 메타 「· 단계 3개」 · 물 1L 마시기는 표시 없음')
        else:
            bad('라이브 픽커 메타 이상: %s' % picks)
        page.click('.pack-pick[data-id="%s"]' % psteps[0]['id'])
        page.wait_for_timeout(240)
        page.click('.pack-pick[data-id="%s"]' % pnone[0]['id'])
        page.wait_for_timeout(240)
        page.click('[data-act="my-pack-mode"][data-mode="manual"]')
        page.wait_for_timeout(360)
        page.fill('#pack-name', '아침 준비')
        page.evaluate("() => { const s = document.querySelector('.pack-item__steps'); if (s) s.scrollIntoView({block: 'center'}); }")
        page.wait_for_timeout(200)
        ed = page.evaluate("() => Array.from(document.querySelectorAll('.pack-item')).map(r => ({title: r.querySelector('[data-field=\"packItemTitle\"]').value, steps: r.querySelector('.pack-item__steps-txt').innerText, none: r.querySelector('.pack-item__steps').classList.contains('is-none')}))")
        if (len(ed) == 2 and ed[0]['title'] == '책상 정리하기' and ed[0]['steps'] == '단계 3개 · 펜 꽂기 · 먼지 닦기 · 창문 열기' and ed[0]['none'] is False
                and ed[1]['title'] == '물 1L 마시기' and ed[1]['steps'] == '단계 없음' and ed[1]['none'] is True):
            ok('라이브 팩 편집: 항목마다 단계 유무 「단계 3개 · 펜 꽂기 · 먼지 닦기 · 창문 열기」 / 「단계 없음」')
        else:
            bad('라이브 팩 편집 단계 표시 이상: %s' % ed)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1160-live-pack.png'))
        page.click('[data-act="my-pack-save"]')
        page.wait_for_timeout(420)
        d2 = page.evaluate("() => ND.Logic.addDays(ND.Logic.todayKey(), 1)")
        page.fill('#t-date', d2)
        page.wait_for_timeout(160)
        page.evaluate("(d) => { ND.App.ui.form.date = d; ND.App.render(); }", d2)
        page.wait_for_timeout(240)
        gmeta = page.evaluate("() => { const c = document.querySelector('.my-pack .pack-btn__meta'); return c ? c.innerText.trim() : ''; }")
        page.click('.my-pack__hit')
        page.wait_for_timeout(440)
        pk = page.evaluate("""(d2) => { const s = ND.App.getState();
          const p = s.routinePacks[0]; const list = ND.Logic.tasksForDate(s, d2).filter(t => !t.isOccurrence);
          return {items: p.items.map(it => it.title + '=' + it.steps.map(x => x.text + ':' + x.done).join(',')),
            tasks: list.map(t => t.title + '=' + t.steps.map(x => x.text + ':' + x.done).join(',')).sort()}; }""", d2)
        if (gmeta == '2종 · 단계 3개 · 책상 정리하기 · 물 1L 마시기'
                and pk['items'] == ['책상 정리하기=펜 꽂기:false,먼지 닦기:false,창문 열기:false', '물 1L 마시기=']
                and pk['tasks'] == ['물 1L 마시기=', '책상 정리하기=펜 꽂기:false,먼지 닦기:false,창문 열기:false']):
            ok('라이브 팩 저장 → 내일 추가: 카드 「%s」 · 새 할 일에 단계 3개(모두 미체크) 들어감 · 빈 항목은 빈 단계' % gmeta)
        else:
            bad('라이브 팩 추가 이상: %s / %s' % (gmeta, pk))
        page.click('.modal__head [data-act="modal-close"]')
        page.wait_for_timeout(280)
        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"home\"]').click()")
        page.wait_for_timeout(300)

        # 4) 390 · 320 넘침 · 줄바꿈 (홈 · 수정 모달 순서 버튼 · 시트 · 팩 편집)
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.wait_for_timeout(340)
            page.evaluate("() => { const s = document.querySelector('.section-head'); if (s) s.scrollIntoView(); }")
            page.wait_for_timeout(180)
            c1 = page.evaluate(CLIP_CHECK)
            la1 = page.evaluate(LINE_ANALYZE, '#screen')
            page.evaluate("""() => { const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(x => x.querySelector('.task-title').innerText === '책상 정리하기'); r.querySelector('.task-main').click(); }""")
            page.wait_for_timeout(360)
            c2 = page.evaluate(CLIP_CHECK)
            la2 = page.evaluate(LINE_ANALYZE, '.modal')
            page.click('.modal__head [data-act="modal-close"]')
            page.wait_for_timeout(240)
            page.evaluate("""() => { const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(x => x.querySelector('.task-title').innerText === '책상 정리하기'); r.querySelector('.task-steps-chip').click(); }""")
            page.wait_for_timeout(340)
            c3 = page.evaluate(CLIP_CHECK)
            la3 = page.evaluate(LINE_ANALYZE, '.modal')
            page.click('.modal__head [data-act="modal-close"]')
            page.wait_for_timeout(240)
            page.evaluate("() => document.querySelector('.nav-item[data-tab=\"calendar\"]').click()")
            page.wait_for_timeout(300)
            page.evaluate("() => document.querySelector('[data-act=\"task-new\"]').click()")
            page.wait_for_timeout(320)
            page.click('.my-pack:nth-child(1) [data-act="my-pack-edit"]')
            page.wait_for_timeout(340)
            c4 = page.evaluate(CLIP_CHECK)
            la4 = page.evaluate(LINE_ANALYZE, '.modal')
            if all(c['sw'] <= c['cw'] + 1 and not c['over'] for c in (c1, c2, c3, c4)):
                ok('%d×%d 넘침 0 (홈 · 순서 버튼 수정 모달 · 시트 · 팩 편집)' % (w, h))
            else:
                bad('%d×%d 넘침: %s' % (w, h, [c['over'][:2] or c['sw'] for c in (c1, c2, c3, c4)]))
            orph = la1['orphans'] + la2['orphans'] + la3['orphans'] + la4['orphans']
            mids = la1['mids'] + la2['mids'] + la3['mids'] + la4['mids']
            if not orph and not mids:
                ok('%d×%d 홈·수정 모달·시트·팩 편집 고아 줄 0 · 단어 중간 줄바꿈 0' % (w, h))
            else:
                bad('%d×%d 줄바꿈 이상: %s %s' % (w, h, orph[:3], mids[:3]))
            page.click('.modal__head [data-act="modal-close"]')
            page.wait_for_timeout(220)
            page.click('.modal__head [data-act="modal-close"]')
            page.wait_for_timeout(220)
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
    print('스크린샷: %s/noah-daily-v1160-live-*.png' % OUT)
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗ ' + i)
        sys.exit(1)
    print('1.16.0 라이브 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
