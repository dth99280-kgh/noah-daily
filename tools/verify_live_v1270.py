#!/usr/bin/env python3
"""NOAH Daily 1.27.0 라이브(GitHub Pages) 검증:
HTTP 200 (index·sw·js 7·css·dist·docs 1.27.0/레퍼런스·치비 자산 5+9+40+39) · sw 캐시 noah-daily-v1.27.0-1 · 앱 버전 1.27.0 ·
healthy: data.js · logic.js(moodMonthCompare·moodMonthStats untilDay·dayCount) · app.js(records-recent·record-scope·monthMoodCompareHtml) ·
css(1.27.0 블록·html[data-font="large"] 391줄) · docs 2개 라이브 반영 · dist 반영 ·
실행: 이번 달 전달 대비 두 줄(지난달 같은 기간 4일 늘었어요·나쁨→매우 좋음) · ‹ 지난달 범위 줄(2026년 11월·기록 6개·최근 45일 보기 44px)·그 달 타임라인·결과 줄 ·
「최근 45일 보기」 복귀 · 「이번 달 보기」 · 기분 기록 없는 달 원인 빈 상태 · 기록 없는 달 빈 안내 · 다크 대비 0 · 320 글자 크게 넘침 0·고아 줄 0 · 콘솔·페이지·요청 오류 0 ·
대표 스크린샷: downloads/art/noah-daily-v1270-live-{mood-compare,month-timeline,back-to-recent}.png (+ 320 캡처)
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
import v1270test as V7  # noqa: E402  (시드·화면 JS 재사용)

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
          'docs/v1.27.0.md', 'docs/v1.27.0-references.md'] + \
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

    _, sw = get('sw.js?v=1270')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.27.0-1' and './js/app.js' in sw and './js/logic.js' in sw and './css/style.css' in sw:
        ok('sw.js 라이브: 캐시 noah-daily-v1.27.0-1 · SHELL(app·logic·css) 포함')
    else:
        bad('sw.js 라이브 이상: %s' % (m.group(1) if m else '없음'))

    _, dj = get('js/data.js?v=1270')
    if ("version: '1.27.0'" in dj and 'schemaVersion: 2' in dj and "fontKey: 'noah-daily.font.v1'" in dj
            and 'moodMonth' not in dj and 'moodFilter' not in dj):
        ok('data.js 라이브: 버전 1.27.0 · schemaVersion 2 · 새 저장 필드 없음')
    else:
        bad('data.js 라이브 이상')

    _, lj = get('js/logic.js?v=1270')
    if ('moodMonthCompare: function' in lj and 'moodMonthStats: function (state, year, month, untilDay)' in lj
            and 'dayCount: upto' in lj and 'prevUpto = isThisMonth ? Math.min(tp.getDate(), prevLast) : prevLast' in lj
            and 'moodMonthBounds: function' in lj and 'focusCatSessions: function' in lj):
        ok('logic.js 라이브: moodMonthCompare · moodMonthStats untilDay·dayCount · 기존 기분/집중 함수 유지')
    else:
        bad('logic.js 라이브 내용 이상')

    _, aj = get('js/app.js?v=1270')
    if all(x in aj for x in ('function recordsMonthScope', 'function monthMoodCompareHtml', 'data-act="records-recent"',
                             'id="record-scope"', 'id="month-mood-cmp"', '지난달 같은 기간', '최근 45일 보기',
                             'data-act="mood-month-prev"', 'data-act="focus-cat"')):
        ok('app.js 라이브: 범위 줄(달 이름·개수·최근 45일 보기) · 달 범위 타임라인 · 전달 대비 두 줄 · 기존 월 이동/카테고리 필터')
    else:
        bad('app.js 라이브 내용 이상')

    _, cj = get('css/style.css?v=1270')
    n_large = sum(1 for ln in cj.split('\n') if ln.strip().startswith('html[data-font="large"]'))
    if ('1.27.0: 과거 달 하루 기록 타임라인 · 전달 대비 기분 변화 한 줄' in cj and '.month-mood__cmp {' in cj
            and '.record-scope {' in cj and 'html[data-font="large"] .month-mood__cmp { font-size: 12.9375px; }' in cj
            and 'html[data-font="large"] .record-scope__label { font-size: 13.5px; }' in cj
            and n_large == 391 and '1.26.0: 기록 탭 월 이동 기분 요약' in cj and '1.25.0: 기록 탭 기분 필터' in cj
            and '1.24.0: 글자 크기 선택' in cj and '--text-mute: #B2A097;' in cj and '--text-mute: #9E8D82;' in cj):
        ok('style.css 라이브: 1.27.0 블록 · 글자 크게 짝 391줄 · 1.26.0/1.25.0/1.24.0/1.23.0 유지' % ())
    else:
        bad('style.css 라이브 내용 이상 (짝 %d줄)' % n_large)

    _, dd = get('docs/v1.27.0.md?v=1270')
    if all(x in dd for x in ('과거 달', '하루 기록', '최근 45일 보기', '지난달 같은 기간', 'moodMonthCompare',
                             'untilDay', 'recordsMonthScope', 'schemaVersion 2', 'v1270test', '한계')):
        ok('docs/v1.27.0.md 라이브 반영')
    else:
        bad('docs/v1.27.0.md 라이브 내용 부족')
    _, dr = get('docs/v1.27.0-references.md?v=1270')
    if '레퍼런스' in dr and 'NN/g' in dr and 'Cloudscape' in dr and 'Statecraft' in dr and 'Visa' in dr and 'Daylio' in dr:
        ok('docs/v1.27.0-references.md 라이브 반영 (NN/g·Cloudscape·Statecraft·Visa·Daylio·Wybe·Moon)')
    else:
        bad('docs/v1.27.0-references.md 라이브 내용 부족')

    _, dh = get('dist/noah-daily.html?v=1270')
    if ("version: '1.27.0'" in dh and 'records-recent' in dh and 'record-scope' in dh and 'month-mood__cmp' in dh
            and 'moodMonthCompare' in dh and '1.26.0: 기록 탭 월 이동 기분 요약' in dh and '1.24.0: 글자 크기 선택' in dh):
        ok('dist 단일 파일 라이브 1.27.0 · 전달 대비 비교·과거 달 범위 타임라인 포함')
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
    print('· 2. 라이브 실행 — 전달 대비 비교·과거 달 타임라인·최근 45일 복귀·다크 대비·320 레이아웃')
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
        page.evaluate(V7.SEED_UI, {})
        page.wait_for_timeout(700)
        sd = page.evaluate('() => window.__seed')
        ver = page.evaluate('() => ND.APP.version')
        r0 = page.evaluate(V7.PROBE_JS)
        c0 = r0['cmp']
        if (ver == '1.27.0' and r0['isCur'] and c0['block'] and not c0['none'] and c0['prevHasData']
                and c0['daysText'] == c0['expDays'] and c0['topText'] == c0['expTop'] and c0['daysDiff'] == 4
                and c0['curTotal'] == 7 and c0['prevTotal'] == 3
                and r0['result'] == '결과 %d개 최근 45일' % len(r0['expDates']) and r0['scope'] is None):
            ok('라이브 이번 달: 버전 1.27.0 · 「%s」 · 「%s」 (실제 %d vs %d일) · 최근 45일 타임라인 %d개'
               % (c0['daysText'], c0['topText'], c0['curTotal'], c0['prevTotal'], len(r0['cards'])))
        else:
            bad('라이브 이번 달 비교 이상: ver %s / %s / %s / %s' % (ver, c0['daysText'], c0['topText'], r0['result']))
        page.evaluate("() => { const el = document.getElementById('month-mood-mini'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 90); }")
        page.wait_for_timeout(320)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1270-live-mood-compare.png'))

        # ‹ 지난달 — 범위 줄 + 그 달 타임라인
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(460)
        r1 = page.evaluate(V7.PROBE_JS)
        sc1 = r1['scope']
        pm_lbl = sd['pm'][:4] + '년 ' + str(int(sd['pm'][5:7])) + '월'
        if (r1['shown'] == sd['pm'] and sc1 and sc1['month'] == pm_lbl and sc1['count'] == '6개'
                and sc1['btn'] and sc1['btn']['t'] == '최근 45일 보기' and sc1['btn']['h'] >= 44
                and r1['result'] == '결과 6개 %s' % pm_lbl and len(r1['cards']) == 6 and r1['cards'] == r1['expDates']
                and not any(k.startswith(sd['cur']) for k in r1['cards'])):
            ok('라이브 ‹ 지난달: 범위 줄 「%s」 · 「최근 45일 보기」 %dpx · 결과 「%s」 · 그 달 카드 6개(%s)'
               % (sc1['text'], sc1['btn']['h'], r1['result'], ', '.join(k[5:] for k in r1['cards'])))
        else:
            bad('라이브 지난달 타임라인 이상: scope %s / result %s / cards %s' % (sc1, r1['result'], r1['cards']))
        page.evaluate("() => { const el = document.getElementById('daily-records'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 80); }")
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1270-live-month-timeline.png'))

        # 종류·기분 필터 조합 + 원인 빈 상태
        page.click('#records-kind-filter [data-filter="tasks"]')
        page.wait_for_timeout(360)
        rt = page.evaluate(V7.PROBE_JS)
        page.click('#mood-filter-row [data-mood="2"]')
        page.wait_for_timeout(360)
        re_ = page.evaluate(V7.PROBE_JS)
        if (rt['result'] == '결과 1개 %s · 할 일' % pm_lbl and re_['result'] == '결과 0개 %s · 할 일 · 🙁 나쁨' % pm_lbl
                and re_['empty'] and re_['empty']['title'] == '조건에 맞는 기록이 없어요'
                and ('%s에 기분 「나쁨」과 할 일 필터를 함께 적용했어요.' % pm_lbl) in re_['empty']['desc']
                and re_['empty']['btnH'] >= 44):
            ok('라이브 달 범위 필터 조합: 할 일 1개 → + 🙁 나쁨 0개 · 「%s」 · 「%s」 %dpx'
               % (re_['empty']['title'], re_['empty']['btnT'], re_['empty']['btnH']))
        else:
            bad('라이브 달 범위 필터 이상: %s / %s / %s' % (rt['result'], re_['result'], re_['empty']))
        page.click('#record-empty [data-act="records-filter-reset"]')
        page.wait_for_timeout(360)

        # 두 달 전 → 기분 😄 최고가 없는 달
        page.click('#mood-filter-row [data-mood="5"]')
        page.wait_for_timeout(360)
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(420)
        rm = page.evaluate(V7.PROBE_JS)
        pm2_lbl = sd['pm2'][:4] + '년 ' + str(int(sd['pm2'][5:7])) + '월'
        if (rm['shown'] == sd['pm2'] and rm['result'] == '결과 0개 %s · 😄 최고' % pm2_lbl and rm['empty']
                and rm['empty']['title'] == '%s에는 「매우 좋음」 기분 기록이 없어요' % pm2_lbl
                and rm['empty']['btnT'] == '기분 필터 지우기' and [x['v'] for x in rm['chips']] == ['all', '5', '3']):
            ok('라이브 기분 없는 달: 칩 유지(전체·5·3) · 「%s」 · 「기분 필터 지우기」' % rm['empty']['title'])
        else:
            bad('라이브 기분 없는 달 이상: %s / %s / %s' % (rm['result'], rm['empty'], [x['v'] for x in rm['chips']]))
        page.click('#record-empty [data-act="mood-filter-reset"]')
        page.wait_for_timeout(360)

        # 「최근 45일 보기」로 이번 달·최근 45일 복귀
        page.click('#record-scope [data-act="records-recent"]')
        page.wait_for_timeout(440)
        rb = page.evaluate(V7.PROBE_JS)
        if (rb['isCur'] and rb['uiMonth'] is None and rb['scope'] is None
                and rb['result'] == '결과 %d개 최근 45일' % len(rb['expDates']) and rb['cards'] == rb['expDates']):
            ok('라이브 「최근 45일 보기」: 이번 달·최근 45일 타임라인 %d개 복귀' % len(rb['cards']))
        else:
            bad('라이브 최근 45일 복귀 이상: %s / ui %s / scope %s' % (rb['result'], rb['uiMonth'], rb['scope']))
        page.evaluate("() => { const el = document.getElementById('daily-records'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 80); }")
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1270-live-back-to-recent.png'))

        # 기록 없는 달 빈 안내 + 복귀
        page.evaluate(V7.SEED_EMPTY_MONTH, {})
        page.wait_for_timeout(460)
        re2 = page.evaluate(V7.PROBE_JS)
        if (re2['emptyMonth'] and re2['emptyMonth']['title'] == '%s에는 기록이 없어요' % pm2_lbl
                and re2['emptyMonth']['btnT'] == '최근 45일 보기' and re2['emptyMonth']['btnH'] >= 44
                and re2['scope'] and re2['scope']['count'] == '0개'):
            ok('라이브 기록 없는 달: 「%s에는 기록이 없어요」 · 「최근 45일 보기」 %dpx' % (pm2_lbl, re2['emptyMonth']['btnH']))
        else:
            bad('라이브 빈 달 이상: %s / %s' % (re2['emptyMonth'], re2['scope']))
        page.click('#records-empty .btn')
        page.wait_for_timeout(420)
        rc = page.evaluate(V7.PROBE_JS)
        if rc['isCur'] and rc['scope'] is None and rc['result'] == '결과 %d개 최근 45일' % len(rc['expDates']):
            ok('라이브 빈 달 「최근 45일 보기」: 이번 달 복귀 · 최근 45일 타임라인 %d개' % len(rc['cards']))
        else:
            bad('라이브 빈 달 복귀 이상: %s' % rc['result'])

        # 다크 대비
        page.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'dark'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        page.wait_for_timeout(480)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        if not r['textItems'] and not r['borderItems']:
            ok('라이브 다크 대비 기록(이번 달 · 전달 대비 두 줄) — 4.5:1 미만 0')
        else:
            bad('라이브 다크 대비 이번 달 — %s' % _fmt_fails(r))
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(380)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        if not r['textItems'] and not r['borderItems']:
            ok('라이브 다크 대비 기록(지난달 · 범위 줄 · 비교) — 4.5:1 미만 0')
        else:
            bad('라이브 다크 대비 지난달 — %s' % _fmt_fails(r))
        page.evaluate("() => { ND.App.ui.moodFilter = 5; document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        page.wait_for_timeout(420)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        if not r['textItems'] and not r['borderItems']:
            ok('라이브 다크 대비 기록(기분 없는 달 · 원인 빈 상태) — 4.5:1 미만 0')
        else:
            bad('라이브 다크 대비 원인 빈 상태 — %s' % _fmt_fails(r))
        page.evaluate("() => { ND.App.ui.moodFilter = 'all'; ND.App.ui.moodMonth = null; const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); }")
        page.wait_for_timeout(300)

        if not errs and not page_errs and not [u for u in failed if 'favicon' not in u]:
            ok('라이브 390 콘솔·페이지·요청 오류 0')
        else:
            bad('라이브 390 오류: %s %s %s' % (errs[:2], page_errs[:2], failed[:2]))
        ctx.close()

        # 320 × 568 글자 크게 — 이번 달 비교·지난달 범위 줄·기분 없는 달·빈 달 레이아웃
        ctx2 = b.new_context(viewport={'width': 320, 'height': 568}, device_scale_factor=2, locale='ko-KR',
                             timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        p2 = ctx2.new_page()
        e2, f2, pe2 = [], [], []
        p2.on('console', lambda m: e2.append(m.text) if m.type == 'error' and 'HTTP response code' not in m.text else None)
        p2.on('pageerror', lambda e: pe2.append(str(e)))
        p2.on('requestfailed', lambda r: f2.append(r.url))
        p2.goto(BASE, wait_until='networkidle')
        p2.wait_for_timeout(800)
        p2.evaluate(V7.SEED_UI, {})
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
        probe('기록 · 이번 달 비교')
        p2.screenshot(path=os.path.join(OUT, 'noah-daily-v1270-live-mood-compare-320.png'))
        p2.click('#month-mood-mini [data-act="mood-month-prev"]')
        probe('기록 · 지난달 범위 줄·타임라인')
        p2.evaluate("() => { const el = document.getElementById('daily-records'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 80); }")
        p2.wait_for_timeout(220)
        p2.screenshot(path=os.path.join(OUT, 'noah-daily-v1270-live-month-timeline-320.png'))
        p2.click('#month-mood-mini [data-act="mood-month-prev"]')
        probe('기록 · 두 달 전')
        p2.evaluate("() => { ND.App.ui.moodFilter = 5; document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        p2.wait_for_timeout(400)
        probe('기록 · 기분 없는 달 원인 빈 상태')
        p2.evaluate("() => { ND.App.ui.moodFilter = 'all'; ND.App.ui.moodMonth = null; ND.App.setState(ND.App.getState()); }")
        p2.wait_for_timeout(360)
        p2.evaluate(V7.SEED_EMPTY_MONTH, {})
        p2.wait_for_timeout(440)
        probe('기록 · 기록 없는 달 빈 안내')
        p2.evaluate("() => { const el = document.getElementById('daily-records'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 80); }")
        p2.wait_for_timeout(200)
        p2.evaluate("() => ND.Storage.setFontPref('normal')")
        if not fails:
            ok('라이브 320×568 글자 크게: 이번 달 비교·지난달 범위 줄·기분 없는 달·기록 없는 달 — 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0')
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
    print('1.27.0 라이브 검증 통과 (%d개)' % len(checks))
