#!/usr/bin/env python3
"""NOAH Daily 1.14.0 라이브(GitHub Pages) 검증:
HTTP 200 (index·sw·js·css·dist·docs 1.14.0/레퍼런스·치비 자산 5+9+40+39) · sw 캐시 noah-daily-v1.14.0-1 · 앱 버전 1.14.0 ·
할 일 추가 모달 「내 루틴 팩」 섹션(0/5 → 새 루틴 팩 만들기 → 저장 → 카드) → 원탭 추가(토스트·모달 유지·모두 추가됨) →
삭제 확인 모달 → 390/320 넘침 0 · 고아 줄·단어 중간 줄바꿈 0 · 콘솔·페이지·요청 오류 0 ·
대표 스크린샷 3장 저장 (downloads/art/noah-daily-v1140-live-*.png)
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
          'docs/v1.14.0.md', 'docs/v1.14.0-references.md'] + \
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
  ND.Logic.saveTask(st, {title: '물 1L 마시기', date: t, priority: 'important', category: 'health'});
  ND.Logic.saveTask(st, {title: '20분 산책하기', date: t, priority: 'normal', category: 'health'});
  ND.Logic.saveTask(st, {title: '책상 10분 정리', date: t, priority: 'hard', category: 'home'});
  ND.Storage.save(st); ND.App.setState(st); window.__st = st;
  const n = document.querySelector('.nav-item[data-tab="calendar"]'); if (n) n.click();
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
    if (cs.whiteSpace === 'nowrap' || cs.textOverflow === 'ellipsis') continue;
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
    with urllib.request.urlopen(BASE + 'sw.js?v=1140', timeout=25) as r:
        sw = r.read().decode('utf-8', 'ignore')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.14.0-1' and './assets/wearables/straw.webp' in sw and '/assets/wearables/cat/' not in sw:
        ok('sw.js 라이브: 캐시 noah-daily-v1.14.0-1 · 공용 착용 39종 포함')
    else:
        bad('sw.js 라이브 이상: %s' % (m.group(1) if m else '없음'))
    with urllib.request.urlopen(BASE + 'js/data.js?v=1140', timeout=25) as r:
        dj = r.read().decode('utf-8', 'ignore')
    if "version: '1.14.0'" in dj and 'ND.ROUTINE_PACK_LIMIT = 5' in dj:
        ok('data.js 라이브 버전 1.14.0 · 내 루틴 팩 상수')
    else:
        bad('data.js 라이브 버전이 1.14.0이 아님')
    with urllib.request.urlopen(BASE + 'docs/v1.14.0.md', timeout=25) as r:
        dd = r.read().decode('utf-8', 'ignore')
    if '내 루틴 팩' in dd and 'saveRoutinePack' in dd and '한계' in dd:
        ok('docs/v1.14.0.md 라이브 반영')
    else:
        bad('docs/v1.14.0.md 라이브 내용 부족')
    with urllib.request.urlopen(BASE + 'docs/v1.14.0-references.md', timeout=25) as r:
        dr = r.read().decode('utf-8', 'ignore')
    if '내 루틴 팩' in dr and ('TickTick' in dr and 'Todoist' in dr):
        ok('docs/v1.14.0-references.md 라이브 반영')
    else:
        bad('docs/v1.14.0-references.md 라이브 내용 부족')
    with urllib.request.urlopen(BASE + 'dist/noah-daily.html?v=1140', timeout=25) as r:
        dh = r.read().decode('utf-8', 'ignore')
    if "version: '1.14.0'" in dh and 'saveRoutinePack' in dh and 'my-pack-add' in dh:
        ok('dist 단일 파일 라이브 1.14.0 · 내 루틴 팩 포함')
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
        page.goto(BASE + 'index.html?v=1140', wait_until='networkidle')
        page.wait_for_timeout(700)
        ver = page.evaluate('() => ND.APP.version')
        if ver == '1.14.0':
            ok('라이브 실행 버전 1.14.0')
        else:
            bad('라이브 실행 버전 이상: %s' % ver)

        page.evaluate(SEED, {})
        page.wait_for_timeout(620)
        page.evaluate("() => { const b = document.querySelector('[data-act=\"task-new\"]'); if (b) b.click(); }")
        page.wait_for_timeout(360)
        sec = page.evaluate("""() => {
          const sec = document.querySelector('.pack-mine-field');
          if (!sec) return {ok: false};
          const rec = Array.from(document.querySelectorAll('.modal .field__label')).find(x => x.innerText.trim() === '추천 루틴 팩');
          const p = (x, y) => !!(x && y && (x.compareDocumentPosition(y) & Node.DOCUMENT_POSITION_FOLLOWING));
          return {ok: true, title: (document.querySelector('#modal-title') || {}).innerText,
            label: sec.querySelector('.field__label').innerText.trim(), count: sec.querySelector('.pack-mine__count').innerText.trim(),
            empty: !!sec.querySelector('.pack-empty'), btn: sec.querySelector('.pack-new-btn').innerText.replace(/\\s+/g, ' ').trim(),
            afterRec: p(rec, sec), beforeDate: p(sec, document.querySelector('#t-date'))};
        }""")
        if sec.get('ok') and sec['title'] == '새 할 일' and sec['label'] == '내 루틴 팩' and sec['count'] == '0/5' and sec['empty'] and '새 루틴 팩' in sec['btn'] and sec['afterRec'] and sec['beforeDate']:
            ok('라이브 새 할 일 모달: 「내 루틴 팩」 0/5 · 빈 안내 · 「%s」 (추천 루틴 팩 아래)' % sec['btn'])
        else:
            bad('라이브 내 루틴 팩 섹션 이상: %s' % sec)

        # 새 루틴 팩 시트
        page.click('.pack-new-btn')
        page.wait_for_timeout(320)
        page.fill('#pack-name', '아침 준비')
        page.fill('[data-field="packItemTitle"][data-index="0"]', '물 한 잔 마시기')
        page.select_option('[data-field="packItemCategory"][data-index="0"]', 'health')
        page.fill('[data-field="packItemTitle"][data-index="1"]', '5분 스트레칭')
        page.select_option('[data-field="packItemPriority"][data-index="1"]', 'important')
        page.wait_for_timeout(200)
        ed = page.evaluate("""() => { const m = document.querySelector('.modal');
          return {title: (m.querySelector('#modal-title') || {}).innerText, rows: m.querySelectorAll('.pack-item').length,
            count: (m.querySelector('.pack-edit__count') || {}).innerText, modes: Array.from(m.querySelectorAll('.pack-edit__mode .seg__btn')).map(x => x.innerText.trim())}; }""")
        if ed['title'] == '새 루틴 팩' and ed['rows'] == 2 and ed['count'] == '2/8 · 최소 2개' and ed['modes'] == ['직접 적기', '오늘 할 일에서 담기']:
            ok('라이브 새 루틴 팩 시트: 이름·항목 2줄·%s·모드 「%s」/「%s」' % (ed['count'], ed['modes'][0], ed['modes'][1]))
        else:
            bad('라이브 편집 시트 이상: %s' % ed)
        page.wait_for_timeout(220)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1140-live-pack-editor.png'))

        # 저장 → 새 할 일 모달 복귀 · 카드
        page.click('[data-act="my-pack-save"]')
        page.wait_for_timeout(420)
        card = page.evaluate("""() => { const c = document.querySelector('.my-pack');
          return {title: (document.querySelector('#modal-title') || {}).innerText,
            count: (document.querySelector('.pack-mine__count') || {}).innerText.trim(),
            name: c ? c.querySelector('.pack-btn__name').innerText.trim() : '',
            meta: c ? c.querySelector('.pack-btn__meta').innerText.trim() : '',
            tools: c ? Array.from(c.querySelectorAll('.my-pack__tool')).map(x => x.getAttribute('data-act')) : [],
            toast: Array.from(document.querySelectorAll('.toast')).map(x => x.innerText.replace(/\\n/g, ' ')).join(' | ')}; }""")
        if card['title'] == '새 할 일' and card['count'] == '1/5' and card['name'] == '아침 준비' and card['meta'] == '2종 · 물 한 잔 마시기 · 5분 스트레칭' and card['tools'] == ['my-pack-edit', 'my-pack-delete'] and '루틴 팩을 저장했어요' in card['toast']:
            ok('라이브 저장 → 새 할 일 모달 복귀 · 카드 「%s / %s」 · 편집·삭제 버튼 · 토스트 「%s」' % (card['name'], card['meta'], card['toast'].split(' | ')[-1].replace('🧺 ', '')))
        else:
            bad('라이브 저장 후 카드 이상: %s' % card)
        page.evaluate("() => { const b = document.querySelector('.pack-mine-field'); if (b) b.scrollIntoView({block: 'center'}); }")
        page.wait_for_timeout(2600)  # 토스트가 사라진 뒤 섹션 캡처
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1140-live-pack-section.png'))

        # 원탭 추가 → 토스트 · 모두 추가됨 · 모달 유지
        before_n = page.evaluate("() => { const s = ND.App.getState(); return ND.Logic.tasksForDate(s, ND.Logic.todayKey()).length; }")
        page.click('.my-pack[data-pack-id] [data-act="my-pack-add"]')
        page.wait_for_timeout(520)
        ad = page.evaluate("""() => { const s = ND.App.getState(); const c = document.querySelector('.my-pack');
          return {tasks: ND.Logic.tasksForDate(s, ND.Logic.todayKey()).length, title: (document.querySelector('#modal-title') || {}).innerText,
            done: c.classList.contains('is-done'), meta: c.querySelector('.pack-btn__meta').innerText.trim(),
            toast: Array.from(document.querySelectorAll('.toast')).map(x => x.innerText.replace(/\\n/g, ' ')).pop() || ''}; }""")
        if ad['tasks'] == before_n + 2 and ad['title'] == '새 할 일' and ad['done'] and ad['meta'] == '모두 추가됨' and '「아침 준비」 2개를 추가했어요' in ad['toast']:
            ok('라이브 원탭 추가: 할 일 %d→%d · 「%s」 · 카드 「모두 추가됨」 · 모달 유지' % (before_n, ad['tasks'], ad['toast'].replace('🧺 ', '')))
        else:
            bad('라이브 원탭 추가 이상: %d→%s' % (before_n, ad))
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1140-live-pack-added.png'))

        # 삭제 확인 모달 → 취소
        page.evaluate("() => { const b = document.querySelector('.my-pack__tool--del'); if (b) b.scrollIntoView({block: 'center'}); }")
        page.wait_for_timeout(180)
        page.click('.my-pack__tool--del')
        page.wait_for_timeout(320)
        cf = page.evaluate("""() => { const m = document.querySelector('.modal');
          return {title: (m.querySelector('#modal-title') || {}).innerText, btns: Array.from(m.querySelectorAll('.modal__foot .btn')).map(x => x.innerText.trim()),
            body: (m.querySelector('.modal__body') || {}).innerText.replace(/\\s+/g, ' ').trim()}; }""")
        if '「아침 준비」 루틴 팩을 지울까요?' in cf['title'] and cf['btns'] == ['취소', '지우기'] and '그대로 남아요' in cf['body']:
            ok('라이브 삭제 확인 모달: 「%s」 · 버튼 %s' % (cf['title'], cf['btns']))
        else:
            bad('라이브 삭제 확인 모달 이상: %s' % cf)
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(320)
        back = page.evaluate("() => ({title: (document.querySelector('#modal-title') || {}).innerText, n: ND.App.getState().routinePacks.length})")
        if back == {'title': '새 할 일', 'n': 1}:
            ok('라이브 삭제 취소 → 새 할 일 모달 · 팩 1개 유지')
        else:
            bad('라이브 삭제 취소 이상: %s' % back)

        # 390 · 320 넘침 · 줄바꿈 (새 할 일 모달 + 편집 시트)
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.wait_for_timeout(320)
            page.evaluate("() => { const b = document.querySelector('.pack-mine-field'); if (b) b.scrollIntoView({block: 'center'}); }")
            page.wait_for_timeout(160)
            c1 = page.evaluate(CLIP_CHECK)
            la1 = page.evaluate(LINE_ANALYZE, '.modal')
            page.click('.pack-new-btn')
            page.wait_for_timeout(320)
            c2 = page.evaluate(CLIP_CHECK)
            la2 = page.evaluate(LINE_ANALYZE, '.modal')
            if c1['sw'] <= c1['cw'] + 1 and not c1['over'] and c2['sw'] <= c2['cw'] + 1 and not c2['over']:
                ok('%d×%d 넘침 0 (새 할 일 모달 · 새 루틴 팩 시트)' % (w, h))
            else:
                bad('%d×%d 넘침: %s / %s' % (w, h, c1['over'][:3] or c1['sw'], c2['over'][:3] or c2['sw']))
            orph = la1['orphans'] + la2['orphans']
            mids = la1['mids'] + la2['mids']
            if not orph and not mids:
                ok('%d×%d 새 할 일 모달·편집 시트 고아 줄 0 · 단어 중간 줄바꿈 0' % (w, h))
            else:
                bad('%d×%d 줄바꿈 이상: %s %s' % (w, h, orph[:3], mids[:3]))
            page.click('.modal__head [data-act="modal-close"]')
            page.wait_for_timeout(260)
            page.keyboard.press('Escape')
            page.wait_for_timeout(260)
            page.evaluate("() => { const b = document.querySelector('[data-act=\"task-new\"]'); if (b) b.click(); }")
            page.wait_for_timeout(280)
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
    print('스크린샷: %s/noah-daily-v1140-live-*.png' % OUT)
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗ ' + i)
        sys.exit(1)
    print('1.14.0 라이브 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
