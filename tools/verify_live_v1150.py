#!/usr/bin/env python3
"""NOAH Daily 1.15.0 라이브(GitHub Pages) 검증:
HTTP 200 (index·sw·js·css·dist·docs 1.15.0/레퍼런스·치비 자산 5+9+40+39) · sw 캐시 noah-daily-v1.15.0-1 · 앱 버전 1.15.0 ·
목록 진행 칩(☑ 1/3 · 2/2 강조) → 단계 체크 시트(토글 즉시 저장 · XP 변화 0 · 자동 완료 아님) →
새 할 일 모달 「단계 나누기(선택)」에서 단계 2개 추가·저장 → 칩 0/2 · 390/320 넘침 0 · 고아 줄·단어 중간 줄바꿈 0 ·
콘솔·페이지·요청 오류 0 · 대표 스크린샷 3장 저장 (downloads/art/noah-daily-v1150-live-*.png)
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
          'docs/v1.15.0.md', 'docs/v1.15.0-references.md'] + \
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

CLIP_CHECK = """() => {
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
    with urllib.request.urlopen(BASE + 'sw.js?v=1150', timeout=25) as r:
        sw = r.read().decode('utf-8', 'ignore')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.15.0-1' and './assets/wearables/straw.webp' in sw and '/assets/wearables/cat/' not in sw:
        ok('sw.js 라이브: 캐시 noah-daily-v1.15.0-1 · 공용 착용 39종 포함')
    else:
        bad('sw.js 라이브 이상: %s' % (m.group(1) if m else '없음'))
    with urllib.request.urlopen(BASE + 'js/data.js?v=1150', timeout=25) as r:
        dj = r.read().decode('utf-8', 'ignore')
    if "version: '1.15.0'" in dj and 'ND.TASK_STEPS_MAX = 10' in dj and 'ND.TASK_STEP_TEXT_MAX = 60' in dj:
        ok('data.js 라이브 버전 1.15.0 · 단계 상수 10·60')
    else:
        bad('data.js 라이브 버전/상수 이상')
    with urllib.request.urlopen(BASE + 'docs/v1.15.0.md', timeout=25) as r:
        dd = r.read().decode('utf-8', 'ignore')
    if '하위 체크리스트' in dd and 'toggleTaskStep' in dd and '한계' in dd:
        ok('docs/v1.15.0.md 라이브 반영')
    else:
        bad('docs/v1.15.0.md 라이브 내용 부족')
    with urllib.request.urlopen(BASE + 'docs/v1.15.0-references.md', timeout=25) as r:
        dr = r.read().decode('utf-8', 'ignore')
    if '하위 체크리스트' in dr and 'Todoist' in dr and 'TickTick' in dr:
        ok('docs/v1.15.0-references.md 라이브 반영')
    else:
        bad('docs/v1.15.0-references.md 라이브 내용 부족')
    with urllib.request.urlopen(BASE + 'dist/noah-daily.html?v=1150', timeout=25) as r:
        dh = r.read().decode('utf-8', 'ignore')
    if "version: '1.15.0'" in dh and 'toggleTaskStep' in dh and 'task-steps-chip' in dh and 'modalSteps' in dh:
        ok('dist 단일 파일 라이브 1.15.0 · 하위 체크리스트 포함')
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
        page.goto(BASE + 'index.html?v=1150', wait_until='networkidle')
        page.wait_for_timeout(700)
        ver = page.evaluate('() => ND.APP.version')
        if ver == '1.15.0':
            ok('라이브 실행 버전 1.15.0')
        else:
            bad('라이브 실행 버전 이상: %s' % ver)

        page.evaluate(SEED, {})
        page.wait_for_timeout(620)

        # 목록 진행 칩 (390 라이브 스크린샷)
        chips = page.evaluate("""() => Array.from(document.querySelectorAll('.task-list .task-row')).slice(0, 3).map(r => ({
            title: r.querySelector('.task-title').innerText,
            chip: r.querySelector('.task-steps-chip') ? r.querySelector('.task-steps-chip').innerText.replace(/\\s+/g, '') : null,
            all: r.querySelector('.task-steps-chip') ? r.querySelector('.task-steps-chip').classList.contains('is-all') : null,
            inMeta: !!r.querySelector('.task-meta .task-steps-chip')
          }))""")
        by = {x['title']: x for x in chips}
        if (by.get('물 1L 마시기', {}).get('chip') is None and by.get('책상 정리하기', {}).get('chip') == '1/3'
                and by.get('책상 정리하기', {}).get('all') is False and by.get('책상 정리하기', {}).get('inMeta')
                and by.get('주말 대청소 준비하기', {}).get('chip') == '2/2' and by.get('주말 대청소 준비하기', {}).get('all') is True):
            ok('라이브 목록 진행 칩: 물(없음) · 책상 ☑ 1/3(진행 중) · 주말 대청소 ☑ 2/2(강조) — 메타 줄 안')
        else:
            bad('라이브 목록 칩 이상: %s' % chips)
        page.evaluate("() => { const s = document.querySelector('.section-head'); if (s) s.scrollIntoView(); }")
        page.wait_for_timeout(200)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1150-live-chip.png'))

        # 칩 → 단계 체크 시트: 토글 즉시 저장 · XP 0 · 자동 완료 아님
        before = page.evaluate("() => { const s = ND.App.getState(); return {xp: s.progress.xp, pt: s.progress.points, led: Object.keys(s.ledger).length}; }")
        page.evaluate("() => { const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(x => x.querySelector('.task-title').innerText === '책상 정리하기'); r.querySelector('.task-steps-chip').click(); }")
        page.wait_for_timeout(360)
        sheet = page.evaluate("""() => { const m = document.querySelector('.modal');
          return {title: m.querySelector('#modal-title').innerText, sub: m.querySelector('.modal__sub').innerText,
            count: m.querySelector('.steps-sheet__count').innerText.replace(/\\s+/g, ''),
            state: m.querySelector('.steps-sheet__state').innerText.trim(),
            rows: Array.from(m.querySelectorAll('.step-row')).map(x => x.querySelector('.step-row__text').innerText + ':' + x.getAttribute('aria-checked')),
            note: m.querySelector('.steps-sheet__note').innerText.trim(),
            foot: Array.from(m.querySelectorAll('.modal__foot .btn')).map(x => x.innerText.trim())}; }""")
        if (sheet['title'] == '단계 체크' and sheet['sub'] == '책상 정리하기' and sheet['count'] == '1/3'
                and sheet['rows'] == ['책 쌓기:false', '먼지 닦기:true', '펜 꽂기:false']
                and sheet['foot'] == ['할 일 수정', '닫기'] and 'XP와 별 포인트는 할 일을 완료할 때' in sheet['note']):
            ok('라이브 단계 체크 시트: 「%s」 · %s · %s · 3행 · 「%s」/「%s」' % (sheet['title'], sheet['sub'], sheet['count'], sheet['foot'][0], sheet['foot'][1]))
        else:
            bad('라이브 단계 체크 시트 이상: %s' % sheet)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1150-live-sheet.png'))

        page.click('.step-row >> nth=0')
        page.wait_for_timeout(340)
        tog = page.evaluate("""() => { const s = ND.App.getState(); const t = s.tasks.find(x => x.title === '책상 정리하기');
          const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(x => x.querySelector('.task-title').innerText === '책상 정리하기');
          return {xp: s.progress.xp, pt: s.progress.points, led: Object.keys(s.ledger).length, done: t.done,
            steps: t.steps.map(x => x.done), count: document.querySelector('.steps-sheet__count').innerText.replace(/\\s+/g, ''),
            chip: r.querySelector('.task-steps-chip').innerText.replace(/\\s+/g, ''),
            ls: JSON.parse(localStorage.getItem(ND.APP.storageKey)).tasks.find(x => x.title === '책상 정리하기').steps.map(x => x.done)}; }""")
        if (tog['count'] == '2/3' and tog['chip'] == '2/3' and tog['steps'] == [True, True, False] and tog['ls'] == [True, True, False]
                and not tog['done'] and tog['xp'] == before['xp'] and tog['pt'] == before['pt'] and tog['led'] == before['led']):
            ok('라이브 단계 토글: 시트 2/3 · 뒤 칩 2/3 · localStorage 저장 · 할 일 자동 완료 아님 · XP/별/원장 변화 0')
        else:
            bad('라이브 단계 토글 이상: %s (before %s)' % (tog, before))
        page.click('.modal__head [data-act="modal-close"]')
        page.wait_for_timeout(260)

        # 새 할 일 모달: 「단계 나누기(선택)」에서 단계 2개 추가 → 저장 → 칩 0/2 (390 라이브 모달 스크린샷)
        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"calendar\"]').click()")
        page.wait_for_timeout(320)
        page.evaluate("() => document.querySelector('[data-act=\"task-new\"]').click()")
        page.wait_for_timeout(340)
        sec = page.evaluate("""() => { const sec = document.querySelector('.modal .task-steps'); if (!sec) return {ok: false};
          return {ok: true, title: (document.querySelector('#modal-title') || {}).innerText,
            label: sec.querySelector('.field__label').innerText.trim(), count: sec.querySelector('.task-steps__count').innerText.trim(),
            empty: !!sec.querySelector('.task-steps__empty'),
            addBtn: sec.querySelector('.task-step-add__btn').innerText.trim(),
            hint: sec.querySelector('.field__hint').innerText.replace(/\\s+/g, ' ').trim()}; }""")
        if sec.get('ok') and sec['title'] == '새 할 일' and sec['label'] == '단계 나누기(선택)' and sec['count'] == '0/10' and sec['empty'] and '추가' in sec['addBtn']:
            ok('라이브 새 할 일 모달: 「%s」 %s · 빈 안내 · 「%s」 버튼' % (sec['label'], sec['count'], sec['addBtn']))
        else:
            bad('라이브 단계 나누기 섹션 이상: %s' % sec)
        page.fill('#t-title', '아침 준비하기')
        page.fill('[data-field="stepDraft"]', '물컵 꺼내기')
        page.click('[data-act="task-step-add"]')
        page.wait_for_timeout(220)
        page.fill('[data-field="stepDraft"]', '물 채우기')
        page.press('[data-field="stepDraft"]', 'Enter')
        page.wait_for_timeout(240)
        page.evaluate("() => { const sec = document.querySelector('.task-steps'); if (sec) sec.scrollIntoView({block: 'start'}); }")
        page.wait_for_timeout(200)
        ed = page.evaluate("""() => ({count: document.querySelector('.task-steps__count').innerText,
          vals: Array.from(document.querySelectorAll('.task-step-row input')).map(x => x.value),
          kills: document.querySelectorAll('.task-step-row__del').length})""")
        if ed == {'count': '2/10', 'vals': ['물컵 꺼내기', '물 채우기'], 'kills': 2}:
            ok('라이브 단계 추가: 입력줄+추가 → 물컵 꺼내기 · Enter → 물 채우기 (2/10)')
        else:
            bad('라이브 단계 추가 이상: %s' % ed)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1150-live-modal.png'))
        page.click('[data-act="task-save"]')
        page.wait_for_timeout(420)
        saved = page.evaluate("""() => { const s = ND.App.getState(); const t = s.tasks.find(x => x.title === '아침 준비하기');
          const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(x => x.querySelector('.task-title').innerText === '아침 준비하기');
          return {steps: t ? t.steps.map(x => x.text + ':' + x.done) : null, chip: r && r.querySelector('.task-steps-chip') ? r.querySelector('.task-steps-chip').innerText.replace(/\\s+/g, '') : null,
            modal: !!document.querySelector('.modal')}; }""")
        if saved['steps'] == ['물컵 꺼내기:false', '물 채우기:false'] and saved['chip'] == '0/2' and not saved['modal']:
            ok('라이브 저장: 새 할 일 「아침 준비하기」 steps 2개 · 목록 칩 0/2 · 모달 닫힘')
        else:
            bad('라이브 저장 이상: %s' % saved)

        # 390 · 320 넘침 · 줄바꿈 (홈 칩 · 새 할 일 모달 · 체크 시트)
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.wait_for_timeout(340)
            page.evaluate("() => document.querySelector('.nav-item[data-tab=\"home\"]').click()")
            page.wait_for_timeout(300)
            page.evaluate("() => { const s = document.querySelector('.section-head'); if (s) s.scrollIntoView(); }")
            page.wait_for_timeout(180)
            c1 = page.evaluate(CLIP_CHECK)
            la1 = page.evaluate(LINE_ANALYZE, '#screen')
            page.evaluate("() => { const r = Array.from(document.querySelectorAll('.task-list .task-row')).find(x => x.querySelector('.task-title').innerText === '책상 정리하기'); r.querySelector('.task-steps-chip').click(); }")
            page.wait_for_timeout(340)
            c2 = page.evaluate(CLIP_CHECK)
            la2 = page.evaluate(LINE_ANALYZE, '.modal')
            page.click('.modal__head [data-act="modal-close"]')
            page.wait_for_timeout(240)
            page.evaluate("() => document.querySelector('.nav-item[data-tab=\"calendar\"]').click()")
            page.wait_for_timeout(300)
            page.evaluate("() => document.querySelector('[data-act=\"task-new\"]').click()")
            page.wait_for_timeout(320)
            page.fill('[data-field="stepDraft"]', '물컵 꺼내기')
            page.click('[data-act="task-step-add"]')
            page.wait_for_timeout(220)
            c3 = page.evaluate(CLIP_CHECK)
            la3 = page.evaluate(LINE_ANALYZE, '.modal')
            if c1['sw'] <= c1['cw'] + 1 and not c1['over'] and c2['sw'] <= c2['cw'] + 1 and not c2['over'] and c3['sw'] <= c3['cw'] + 1 and not c3['over']:
                ok('%d×%d 넘침 0 (홈 칩 · 체크 시트 · 새 할 일 단계 모달)' % (w, h))
            else:
                bad('%d×%d 넘침: %s / %s / %s' % (w, h, c1['over'][:2] or c1['sw'], c2['over'][:2] or c2['sw'], c3['over'][:2] or c3['sw']))
            orph = la1['orphans'] + la2['orphans'] + la3['orphans']
            mids = la1['mids'] + la2['mids'] + la3['mids']
            if not orph and not mids:
                ok('%d×%d 홈·시트·모달 고아 줄 0 · 단어 중간 줄바꿈 0' % (w, h))
            else:
                bad('%d×%d 줄바꿈 이상: %s %s' % (w, h, orph[:3], mids[:3]))
            page.click('.modal__head [data-act="modal-close"]')
            page.wait_for_timeout(240)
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
    print('스크린샷: %s/noah-daily-v1150-live-*.png' % OUT)
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗ ' + i)
        sys.exit(1)
    print('1.15.0 라이브 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
