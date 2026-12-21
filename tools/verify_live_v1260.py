#!/usr/bin/env python3
"""NOAH Daily 1.26.0 라이브(GitHub Pages) 검증:
HTTP 200 (index·sw·js 7·css·dist·docs 1.26.0/레퍼런스·치비 자산 5+9+40+39) · sw 캐시 noah-daily-v1.26.0-1 · 앱 버전 1.26.0 ·
healthy: data.js · logic.js(moodMonthBounds·shiftMonthKey·focusCatSessions·focusCatOf) · app.js(mood-month-*·focus-cat-*) ·
css(1.26.0 블록·html[data-font="large"] 짝 386줄+보정 3줄) · docs 2개 라이브 반영 · dist 반영 ·
실행: 기록 탭 월 이동(‹ › 44px·다음 달 비활성)·지난달 기분 요약(3일·🙁 나쁨 2회·색 분포 막대)·기록 없는 달·「이번 달 보기」 복귀 ·
통계 집중 최근 30일 카테고리 줄 버튼→일·공부 필터(2개·55분)·선택 칩 ✕·전체 복귀·빈 필터 상태 · 다크 대비 0 · 320 글자 크게 넘침 0·고아 줄 0 · 콘솔·페이지·요청 오류 0 ·
대표 스크린샷: downloads/art/noah-daily-v1260-live-{month-nav,month-prev,focus-cat}.png (+ month-nav-320.png)
"""
import concurrent.futures
import os
import re
import sys
import urllib.request

from playwright.sync_api import sync_playwright

BASE = 'https://dth99280-kgh.github.io/noah-daily/'
TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import v1230test as VT  # noqa: E402  (감사·레이아웃 JS 재사용)
import v1260test as V6  # noqa: E402  (시드·화면 JS 재사용)

ROOT = os.path.dirname(TOOLS)
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'downloads', 'art')
os.makedirs(OUT, exist_ok=True)

CHARS = ['rabbit', 'cat', 'dog', 'bear', 'fox']
ROOMS = ['bg_room', 'bg_blossom', 'bg_night', 'bg_forest', 'bg_beach', 'bg_xmas', 'bg_sea', 'bg_autumn', 'bg_cafe']
data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
FURN_ARTS = sorted(set(re.findall(r"cat: 'furniture'[^}]*art: '([a-zA-Z]+)'", data)))
WEAR_ARTS = sorted(set(re.findall(r"cat: '(?:hat|glasses|top|accessory)'[^}]*art: '([a-zA-Z]+)'", data)))
ASSETS = ['', 'index.html', 'manifest.json', 'sw.js', 'css/style.css', 'js/data.js', 'js/characters.js',
          'js/sharecard.js', 'js/app.js', 'js/logic.js', 'js/storage.js', 'js/sound.js', 'dist/noah-daily.html',
          'docs/v1.26.0.md', 'docs/v1.26.0-references.md'] + \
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


def get(path, timeout=25):
    with urllib.request.urlopen(BASE + path, timeout=timeout) as r:
        return r.status, r.read().decode('utf-8', 'ignore')


def http_checks():
    print('· 1. HTTP 200 · 버전 · 캐시 · 문서')
    bad_req = []

    def fetch(a):
        try:
            with urllib.request.urlopen(BASE + a, timeout=25) as r:
                if r.status != 200:
                    return '%s %d' % (a or '/', r.status)
        except Exception as e:
            return '%s %s' % (a or '/', str(e)[:36])
        return None

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        for res in ex.map(fetch, ASSETS):
            if res:
                bad_req.append(res)
    if not bad_req:
        ok('HTTP 200: 셸·js 7·css·dist·docs 2개 + 자산 %d개 (캐릭터 5·방 9·가구 40·착용 39)' % (len(ASSETS) - 15))
    else:
        bad('HTTP 실패 %d: %s' % (len(bad_req), bad_req[:6]))

    _, sw = get('sw.js?v=1260')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.26.0-1' and './js/app.js' in sw and './js/logic.js' in sw and './css/style.css' in sw:
        ok('sw.js 라이브: 캐시 noah-daily-v1.26.0-1 · SHELL(app·logic·css) 포함')
    else:
        bad('sw.js 라이브 이상: %s' % (m.group(1) if m else '없음'))

    _, dj = get('js/data.js?v=1260')
    if ("version: '1.26.0'" in dj and 'schemaVersion: 2' in dj and "fontKey: 'noah-daily.font.v1'" in dj
            and 'moodMonth' not in dj and 'focusCat' not in dj):
        ok('data.js 라이브: 버전 1.26.0 · schemaVersion 2 · 새 저장 필드 없음')
    else:
        bad('data.js 라이브 이상')

    _, lj = get('js/logic.js?v=1260')
    if ('moodMonthBounds: function' in lj and 'shiftMonthKey: function' in lj and 'focusCatSessions: function' in lj
            and 'function focusCatOf' in lj and "catLabel = '일반 집중'" in lj and 'moodMonthStats: function' in lj
            and 'focusRangeStats: function' in lj):
        ok('logic.js 라이브: moodMonthBounds · shiftMonthKey · focusCatSessions · focusCatOf · moodMonthStats 월 인자')
    else:
        bad('logic.js 라이브 내용 이상')

    _, aj = get('js/app.js?v=1260')
    if all(x in aj for x in ('data-act=\\"mood-month-prev\\"', 'data-act=\\"mood-month-next\\"', 'data-act=\\"mood-month-current\\"',
                             'id=\\"month-mood-month\\"', 'function monthMoodInfo', 'function focusCatFilter',
                             'data-act=\\"focus-cat\\"', 'id=\\"focus-cat-bar\\"', 'id=\\"focus-cat-result\\"', 'id=\\"focus-cat-empty\\"',
                             'fc-row fc-row--btn')):
        ok('app.js 라이브: 월 이동(‹ ›·월 이름·이번 달 보기) · 집중 카테고리 필터(버튼·선택 칩·결과·빈 상태)')
    else:
        bad('app.js 라이브 내용 이상')

    _, cj = get('css/style.css?v=1260')
    n_large = sum(1 for ln in cj.split('\n') if ln.strip().startswith('html[data-font="large"]'))
    if ('1.26.0: 기록 탭 월 이동 기분 요약' in cj and '.month-mood__nav {' in cj and '.fc-row--btn {' in cj
            and 'html[data-font="large"] .focus-cat-result { font-size: 12.9375px; }' in cj
            and n_large == 389 and '1.25.0: 기록 탭 기분 필터' in cj and '1.24.0: 글자 크기 선택' in cj
            and '--text-mute: #B2A097;' in cj and '--text-mute: #9E8D82;' in cj):
        ok('style.css 라이브: 1.26.0 블록 · 글자 크게 짝 386줄+보정 3줄(%d줄) · 1.25.0/1.24.0/1.23.0 유지' % n_large)
    else:
        bad('style.css 라이브 내용 이상 (짝 %d줄)' % n_large)

    _, dd = get('docs/v1.26.0.md?v=1260')
    if all(x in dd for x in ('월 이동', '지난달', '빈 달', '카테고리 필터', 'focusCatSessions', 'moodMonthBounds',
                             'shiftMonthKey', 'moodMonthStats', 'schemaVersion 2', 'v1260test', '한계')):
        ok('docs/v1.26.0.md 라이브 반영')
    else:
        bad('docs/v1.26.0.md 라이브 내용 부족')
    _, dr = get('docs/v1.26.0-references.md?v=1260')
    if '레퍼런스' in dr and 'WAI' in dr and 'eBay' in dr and 'PatternFly' in dr and 'Material' in dr and 'Ipedis' in dr and 'FullSession' in dr:
        ok('docs/v1.26.0-references.md 라이브 반영 (WAI·eBay·PatternFly·Material·Ipedis·FullSession)')
    else:
        bad('docs/v1.26.0-references.md 라이브 내용 부족')

    _, dh = get('dist/noah-daily.html?v=1260')
    if ("version: '1.26.0'" in dh and 'mood-month-prev' in dh and 'focus-cat-bar' in dh and 'focusCatSessions' in dh
            and 'moodMonthBounds' in dh and '1.25.0: 기록 탭 기분 필터' in dh and '1.24.0: 글자 크기 선택' in dh):
        ok('dist 단일 파일 라이브 1.26.0 · 월 이동·카테고리 필터 포함')
    else:
        bad('dist 라이브 내용 이상')


def _fmt_fails(r, limit=3):
    out = []
    for it in r['textItems'][:limit]:
        out.append('T %.2f %s fg=%s bg=%s "%s"' % (it['ratio'], it['sel'][:34], it['color'], it['bg'], it['text']))
    for it in r['borderItems'][:limit]:
        out.append('B %.2f %s border=%s own=%s "%s"' % (it['ratio'], it['sel'][:34], it['border'], it['own'], it['text']))
    return ' | '.join(out)


def live_browser():
    print('· 2. 라이브 실행 — 기록 월 이동·지난달 요약·카테고리 필터·다크 대비·320 레이아웃')
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-dev-shm-usage', '--no-sandbox', '--disable-gpu', '--renderer-process-limit=1', '--mute-audio'])
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        errs, failed, page_errs = [], [], []
        page.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'HTTP response code' not in m.text else None)
        page.on('pageerror', lambda e: page_errs.append(str(e)))
        page.on('requestfailed', lambda r: failed.append(r.url))
        page.goto(BASE, wait_until='networkidle')
        page.wait_for_timeout(900)
        page.evaluate(V6.SEED_UI, {})
        page.wait_for_timeout(700)
        ver = page.evaluate('() => ND.APP.version')
        r0 = page.evaluate(V6.MINI_JS)
        ex0 = r0['expected']
        if (ver == '1.26.0' and r0['title'] == '이번 달 기분 요약' and r0['prev'] and r0['next'] and r0['prev']['h'] >= 44
                and r0['prev']['aria'] == '이전 달' and r0['next']['aria'] == '다음 달' and r0['next']['dis']
                and not r0['prev']['dis'] and r0['total'] == '%d일' % ex0['total'] and ex0['total'] == 7):
            ok('라이브 기록 탭: 버전 1.26.0 · 이번 달 기분 요약(%s) · ‹ › 44px · 다음 달 비활성' % r0['total'])
        else:
            bad('라이브 기록 초기 상태 이상: ver %s / %s / %s / prev %s / next %s' % (ver, r0['title'], r0['total'], r0['prev'], r0['next']))
        page.evaluate("() => { const el = document.getElementById('month-mood-mini'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 120); }")
        page.wait_for_timeout(320)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1260-live-month-nav.png'))

        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(460)
        r1 = page.evaluate(V6.MINI_JS)
        ex1 = r1['expected']
        w1 = [float(s['w'].replace('%', '')) for s in r1['segs']]
        if (r1['title'] == '월별 기분 요약' and r1['month'] == ex1['label'] and ex1['total'] == 3 and r1['total'] == '3일'
                and r1['top'] and '🙁 나쁨' in r1['top'] and '2회' in r1['top'] and len(r1['segs']) == 2
                and abs(sum(w1) - 100) < 0.05 and r1['legend'] and r1['aria'] == '%s 기분 분포: 좋음 1일, 나쁨 2일' % r1['month']
                and r1['cta'] and r1['cta']['t'] == '이번 달 보기' and r1['cta']['h'] >= 44):
            ok('라이브 ‹ 지난달: 「월별 기분 요약」 %s · 3일 · 🙁 나쁨 2회 · 색 분포 막대 2색(%.2f%%) · 범례 · 「이번 달 보기」 44px' % (r1['month'], sum(w1)))
        else:
            bad('라이브 지난달 요약 이상: %s / %s / %s / %s' % (r1['title'], r1['month'], r1['total'], r1['top']))
        page.evaluate("() => { const el = document.getElementById('month-mood-mini'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 120); }")
        page.wait_for_timeout(260)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1260-live-month-prev.png'))

        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(440)
        r2 = page.evaluate(V6.MINI_JS)
        if r2['empty'] and r2['emptyCard'] and r2['emptyTitle'] == '%s에는 기분 기록이 없어요' % r2['month'] and r2['cta'] and r2['cta']['t'] == '이번 달 보기':
            ok('라이브 기록 없는 달: 「%s에는 기분 기록이 없어요」 + 「이번 달 보기」' % r2['month'])
        else:
            bad('라이브 빈 달 이상: %s / %s' % (r2['month'], r2['emptyTitle']))
        page.click('#month-mood-mini [data-act="mood-month-current"]')
        page.wait_for_timeout(440)
        rb = page.evaluate(V6.MINI_JS)
        if rb['title'] == '이번 달 기분 요약' and rb['uiMonth'] is None and rb['next']['dis'] and rb['total'] == r0['total']:
            ok('라이브 「이번 달 보기」: 이번 달 복귀 · 다음 달 비활성')
        else:
            bad('라이브 이번 달 복귀 이상: %s / %s' % (rb['title'], rb['month']))

        # 통계 탭 — 카테고리 필터
        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"stats\"]').click()")
        page.wait_for_timeout(520)
        c0 = page.evaluate(V6.CAT_JS)
        page.evaluate("() => { const el = document.getElementById('focus-30'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 90); }")
        page.wait_for_timeout(300)
        page.click('#focus-30-cats [data-cat="work"]')
        page.wait_for_timeout(460)
        c1 = page.evaluate(V6.CAT_JS)
        if (len(c0['cats']) == 4 and all(c['tag'] == 'BUTTON' and c['h'] >= 44 for c in c0['cats'])
                and c1['result'] == '최근 30일 · 일·공부 2개 세션 · 55분' and len(c1['items']) == 2
                and all(i['cat'] == 'work' for i in c1['items']) and [i['min'] for i in c1['items']] == ['25분', '30분']
                and c1['chip'] and c1['chip']['h'] >= 44 and c1['allT'] == '전체' and c1['cats'][0]['pressed'] == 'true'):
            ok('라이브 통계 카테고리 필터: 분포 줄 버튼 4개(44px) → 📚 일·공부 2개 세션 55분(25·30분) · 선택 칩 44px · 「전체」')
        else:
            bad('라이브 카테고리 필터 이상: cats %s / %s / %s' % (len(c0['cats']), c1['result'], c1['items']))
        page.wait_for_timeout(200)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1260-live-focus-cat.png'))
        page.click('#focus-cat-bar [data-act="focus-cat-reset"]')
        page.wait_for_timeout(420)
        cr = page.evaluate(V6.CAT_JS)
        if cr['uiCat'] is None and not cr['bar'] and len(cr['items']) == 7:
            ok('라이브 「전체」: 필터 해제 → 최근 기록 7개 복귀')
        else:
            bad('라이브 전체 복귀 이상: %s / %s / %d' % (cr['uiCat'], cr['bar'], len(cr['items'])))
        page.evaluate("() => { ND.App.ui.focusCat = 'self'; document.querySelector('.nav-item[data-tab=\"stats\"]').click(); }")
        page.wait_for_timeout(440)
        ce = page.evaluate(V6.CAT_JS)
        if (ce['empty'] and ce['empty']['title'] == '최근 30일 자기계발 집중 기록이 없어요' and ce['empty']['btnH'] >= 44
                and ce['result'] == '최근 30일 · 자기계발 기록 없음'):
            ok('라이브 빈 필터 상태: 「최근 30일 자기계발 집중 기록이 없어요」 · 「전체 기록 보기」 44px')
        else:
            bad('라이브 빈 필터 이상: %s / %s' % (ce['result'], ce['empty']))
        page.click('#focus-cat-empty .btn')
        page.wait_for_timeout(380)

        # 다크 대비
        page.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'dark'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        page.wait_for_timeout(480)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        if not r['textItems'] and not r['borderItems']:
            ok('라이브 다크 대비 기록(이번 달·월 이동) — 4.5:1 미만 0')
        else:
            bad('라이브 다크 대비 기록 — %s' % _fmt_fails(r))
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(360)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        if not r['textItems'] and not r['borderItems']:
            ok('라이브 다크 대비 기록(지난달 요약·이번 달 보기) — 4.5:1 미만 0')
        else:
            bad('라이브 다크 대비 지난달 — %s' % _fmt_fails(r))
        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"stats\"]').click()")
        page.wait_for_timeout(420)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        if not r['textItems'] and not r['borderItems']:
            ok('라이브 다크 대비 통계(카테고리 줄 버튼) — 4.5:1 미만 0')
        else:
            bad('라이브 다크 대비 통계 — %s' % _fmt_fails(r))
        page.click('#focus-30-cats [data-cat="work"]')
        page.wait_for_timeout(360)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        if not r['textItems'] and not r['borderItems']:
            ok('라이브 다크 대비 통계(일·공부 선택·필터 칩·결과) — 4.5:1 미만 0')
        else:
            bad('라이브 다크 대비 통계 선택 — %s' % _fmt_fails(r))
        page.evaluate("() => { ND.App.ui.focusCat = 'self'; document.querySelector('.nav-item[data-tab=\"stats\"]').click(); }")
        page.wait_for_timeout(380)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        if not r['textItems'] and not r['borderItems']:
            ok('라이브 다크 대비 통계(빈 필터 상태) — 4.5:1 미만 0')
        else:
            bad('라이브 다크 대비 빈 필터 — %s' % _fmt_fails(r))
        page.evaluate("() => { ND.App.ui.focusCat = null; const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); return true; }")
        page.wait_for_timeout(300)

        if not errs and not page_errs and not [u for u in failed if 'favicon' not in u]:
            ok('라이브 390 콘솔·페이지·요청 오류 0')
        else:
            bad('라이브 390 오류: %s %s %s' % (errs[:2], page_errs[:2], failed[:2]))
        ctx.close()

        # 320 × 568 글자 크게 — 월 이동·지난달·빈 달·카테고리 필터 레이아웃
        ctx2 = b.new_context(viewport={'width': 320, 'height': 568}, device_scale_factor=2, locale='ko-KR',
                             timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        p2 = ctx2.new_page()
        e2, f2, pe2 = [], [], []
        p2.on('console', lambda m: e2.append(m.text) if m.type == 'error' and 'HTTP response code' not in m.text else None)
        p2.on('pageerror', lambda e: pe2.append(str(e)))
        p2.on('requestfailed', lambda r: f2.append(r.url))
        p2.goto(BASE, wait_until='networkidle')
        p2.wait_for_timeout(800)
        p2.evaluate(V6.SEED_UI, {})
        p2.wait_for_timeout(600)
        p2.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        p2.wait_for_timeout(420)
        fails = []

        def probe(name, root='#screen'):
            p2.wait_for_timeout(280)
            clip = p2.evaluate(VT.CLIP_CHECK)
            line = p2.evaluate(VT.LINE_ANALYZE, root)
            msgs = []
            if clip['sw'] > clip['cw']:
                msgs.append('scrollW %s>%s' % (clip['sw'], clip['cw']))
            if clip['over']:
                msgs.append('over:%s' % clip['over'][:2])
            if line['orphans']:
                msgs.append('orph:%s' % [(o['cls'][:18], o['last']) for o in line['orphans'][:2]])
            if line['mids']:
                msgs.append('mid:%s' % [(m['cls'][:18], m['text'][:12]) for m in line['mids'][:2]])
            if msgs:
                fails.append('%s: %s' % (name, ' | '.join(msgs)))

        p2.evaluate("() => { const el = document.getElementById('month-mood-mini'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 90); }")
        p2.wait_for_timeout(200)
        probe('기록 · 월 이동')
        p2.screenshot(path=os.path.join(OUT, 'noah-daily-v1260-live-month-nav-320.png'))
        p2.click('#month-mood-mini [data-act="mood-month-prev"]')
        probe('기록 · 지난달 요약')
        p2.click('#month-mood-mini [data-act="mood-month-prev"]')
        probe('기록 · 빈 달')
        p2.click('#month-mood-mini [data-act="mood-month-prev"]')
        probe('기록 · 가장 이른 달')
        p2.click('#month-mood-mini [data-act="mood-month-current"]')
        p2.wait_for_timeout(300)
        p2.evaluate("() => document.querySelector('.nav-item[data-tab=\"stats\"]').click()")
        probe('통계 · 카테고리 줄 버튼')
        p2.click('#focus-30-cats [data-cat="work"]')
        probe('통계 · 일·공부 필터')
        p2.evaluate("() => { const el = document.getElementById('focus-30'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 90); }")
        p2.wait_for_timeout(200)
        p2.screenshot(path=os.path.join(OUT, 'noah-daily-v1260-live-focus-cat-320.png'))
        p2.evaluate("() => { ND.App.ui.focusCat = 'self'; document.querySelector('.nav-item[data-tab=\"stats\"]').click(); }")
        p2.wait_for_timeout(380)
        probe('통계 · 자기계발 빈 필터')
        p2.evaluate("() => { const b = document.querySelector('#focus-cat-empty .btn'); if (b) b.click(); }")
        p2.wait_for_timeout(340)
        probe('통계 · 전체 복귀')
        p2.evaluate("() => ND.Storage.setFontPref('normal')")
        if not fails:
            ok('라이브 320×568 글자 크게: 월 이동·지난달·빈 달·가장 이른 달·통계 카테고리 필터·빈 필터 — 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0')
        else:
            bad('라이브 320 레이아웃 실패: %s' % fails[:4])
        if not e2 and not pe2 and not [u for u in f2 if 'favicon' not in u]:
            ok('라이브 320 콘솔·페이지·요청 오류 0')
        else:
            bad('라이브 320 오류: %s %s %s' % (e2[:2], pe2[:2], f2[:2]))
        ctx2.close()
        b.close()


if __name__ == '__main__':
    http_checks()
    live_browser()
    print('=' * 62)
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗ ' + i)
        sys.exit(1)
    print('1.26.0 라이브 검증 통과 (%d개)' % len(checks))
