#!/usr/bin/env python3
"""NOAH Daily 1.28.0 라이브(GitHub Pages) 검증:
HTTP 200 (index·sw·js 7·css·dist·docs 1.28.0/레퍼런스·치비 자산 5+9+40+39) · sw 캐시 noah-daily-v1.28.0-1 · 앱 버전 1.28.0 ·
healthy: data.js · logic.js(moodMonthCompare avgDiff) · app.js(monthMoodCalendarHtml·monthMoodAvgRowHtml·mood-cal·month-mood__cmp-avg-line) ·
css(1.28.0 블록·html[data-font="large"] 394줄·다크 요일 머리 보정) · docs 2개 라이브 반영 · dist 반영 ·
실행: 이번 달 기분 미니 달력(7열 일~토·기분 색+이모지·빈 칸·오늘 테두리·aria-label 요약) · 평균 기분 줄(5점 만점·지난달 같은 기간 평균·많이/조금/비슷) ·
‹ 지난달 달력(10월 평균 비교) · 두 달 전(비슷해요) · 세 달 전(비교 없음) · 「이번 달 보기」 복귀 · 기록 없는 달(달력 없음) ·
다크 대비 0 · 320 글자 크게 넘침 0·고아 줄 0 · 콘솔·페이지·요청 오류 0 ·
대표 스크린샷: downloads/art/noah-daily-v1280-live-{calendar,prev-month,calendar-320}.png (+ prev-month-320 캡처)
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
import v1270test as V7  # noqa: E402  (시드 재사용)
import v1280test as V8  # noqa: E402  (달력·평균 기분 화면 JS·대조 함수 재사용)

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
          'docs/v1.28.0.md', 'docs/v1.28.0-references.md'] + \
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

    _, sw = get('sw.js?v=1280')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.28.0-1' and './js/app.js' in sw and './js/logic.js' in sw and './css/style.css' in sw:
        ok('sw.js 라이브: 캐시 noah-daily-v1.28.0-1 · SHELL(app·logic·css) 포함')
    else:
        bad('sw.js 라이브 이상: %s' % (m.group(1) if m else '없음'))

    _, dj = get('js/data.js?v=1280')
    if ("version: '1.28.0'" in dj and 'schemaVersion: 2' in dj and "fontKey: 'noah-daily.font.v1'" in dj
            and 'moodCal' not in dj and 'avgDiff' not in dj):
        ok('data.js 라이브: 버전 1.28.0 · schemaVersion 2 · 새 저장 필드 없음')
    else:
        bad('data.js 라이브 이상')

    _, lj = get('js/logic.js?v=1280')
    if ('moodMonthCompare: function' in lj and 'avgDiff: (cur.total > 0 && prev.total > 0) ? (cur.average - prev.average) : null' in lj
            and 'moodMonthStats: function (state, year, month, untilDay)' in lj and 'moodMonthBounds: function' in lj):
        ok('logic.js 라이브: moodMonthCompare avgDiff(단순 평균 차이) · 기존 기분 함수 유지')
    else:
        bad('logic.js 라이브 내용 이상')

    _, aj = get('js/app.js?v=1280')
    if all(x in aj for x in ('function monthMoodCalendarHtml', 'function monthMoodAvgRowHtml', 'id="month-mood-cal"',
                             'mood-cal__cell', 'month-mood__cmp-avg-line', '평균 기분(5점 만점)', 'data-kind="avg"',
                             'data-act="mood-month-prev"', 'data-act="records-recent"', 'monthMoodCompareHtml(info, d)')):
        ok('app.js 라이브: 기분 미니 달력(7열 격자·색+이모지·빈 칸·오늘 테두리·aria-label) · 평균 기분 줄 · 기존 월 이동/타임라인')
    else:
        bad('app.js 라이브 내용 이상')

    _, cj = get('css/style.css?v=1280')
    n_large = sum(1 for ln in cj.split('\n') if ln.strip().startswith('html[data-font="large"]'))
    if ('1.28.0: 그 달의 기분 미니 달력 · 평균 기분 변화 한 줄' in cj and '.mood-cal {' in cj
            and '.mood-cal__dows, .mood-cal__grid {' in cj
            and 'html[data-font="large"] .mood-cal__dow { font-size: 11.25px; }' in cj
            and 'html[data-font="large"] .mood-cal__num { font-size: 12.375px; }' in cj
            and 'html[data-font="large"] .mood-cal__emoji { font-size: 13.5px; }' in cj
            and 'html[data-mode="dark"] .mood-cal__dow.is-sun { color: #E5A3A3; }' in cj
            and '.mood-cal__cell.is-today { box-shadow: 0 0 0 2px var(--brand-ink); }' in cj
            and '.month-mood__cmp-avg-line { display: block; text-wrap: balance; }' in cj
            and n_large == 394 and '1.27.0: 과거 달 하루 기록 타임라인' in cj and '1.26.0: 기록 탭 월 이동 기분 요약' in cj
            and '1.25.0: 기록 탭 기분 필터' in cj and '1.24.0: 글자 크기 선택' in cj):
        ok('style.css 라이브: 1.28.0 블록 · 글자 크게 짝 394줄 · 다크 요일 머리 보정 · 1.27.0/1.26.0/1.25.0/1.24.0 유지')
    else:
        bad('style.css 라이브 내용 이상 (짝 %d줄)' % n_large)

    _, dd = get('docs/v1.28.0.md?v=1280')
    if all(x in dd for x in ('미니 달력', '기분 달력', '평균 기분', '5점 만점', '일~토', 'monthMoodCalendarHtml',
                             'monthMoodAvgRowHtml', 'avgDiff', 'schemaVersion 2', 'v1280test', '한계')):
        ok('docs/v1.28.0.md 라이브 반영')
    else:
        bad('docs/v1.28.0.md 라이브 내용 부족')
    _, dr = get('docs/v1.28.0-references.md?v=1280')
    if '레퍼런스' in dr and 'Year in Pixels' in dr and 'DearMood' in dr and 'W3C' in dr and 'Solace' in dr and 'TeamMood' in dr:
        ok('docs/v1.28.0-references.md 라이브 반영 (Year in Pixels·HabitBox·DearMood·Moon·W3C·AbsoluteUI·Solace·TeamMood)')
    else:
        bad('docs/v1.28.0-references.md 라이브 내용 부족')

    _, dh = get('dist/noah-daily.html?v=1280')
    if ("version: '1.28.0'" in dh and 'month-mood-cal' in dh and 'monthMoodCalendarHtml' in dh
            and 'monthMoodAvgRowHtml' in dh and 'month-mood__cmp-avg-line' in dh and 'avgDiff' in dh
            and '1.27.0: 과거 달 하루 기록 타임라인' in dh and '1.24.0: 글자 크기 선택' in dh):
        ok('dist 단일 파일 라이브 1.28.0 · 기분 미니 달력·평균 기분 줄 포함')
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
    print('· 2. 라이브 실행 — 기분 미니 달력·평균 기분 줄·‹ 지난달 달력·다크 대비·320 레이아웃')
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
        r0 = page.evaluate(V8.PROBE_JS)
        e0 = V8.verify_calendar(r0, sd, 'live-cur')
        a0, s0 = V8.verify_avg(r0, 'live-cur')
        cc0 = V8.calendar_contrast(r0)
        if ver == '1.28.0' and not e0 and not a0 and r0['cal']['month'] == sd['cur'] and r0['cal']['todayCount'] == 1 \
                and cc0['min'] >= 4.5:
            ok('라이브 이번 달: 버전 1.28.0 · 달력 %d칸(채움 %d·빈 칸 %d·오늘 %d일 테두리) · aria 「%s」'
               % (r0['cal']['n'], r0['cal']['filledCount'], r0['cal']['emptyCount'], int(sd['T'][8:10]), r0['cal']['aria']))
            ok('라이브 이번 달 평균 기분 줄: 「%s」 (data-cur %s · data-prev %s · data-diff %s · trend %s · 기록 %d일 vs %d일) · 달력 글자 대비 최소 %.2f'
               % (s0, r0['cmp']['avgRow']['cur'], r0['cmp']['avgRow']['prev'], r0['cmp']['avgRow']['diff'],
                  r0['cmp']['avgRow']['trend'], r0['exp']['curRaw']['n'], r0['exp']['prevRaw']['n'], cc0['min']))
        else:
            bad('라이브 이번 달 이상: ver %s / e0 %s / a0 %s / cal %s' % (ver, e0[:3], a0, r0['cal'] is not None))
        page.evaluate("() => { const el = document.getElementById('month-mood-mini'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 70); }")
        page.wait_for_timeout(320)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1280-live-calendar.png'))

        # ‹ 지난달 — 달력 그 달로 · 10월 평균 비교
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(460)
        r1 = page.evaluate(V8.PROBE_JS)
        e1 = V8.verify_calendar(r1, sd, 'live-prev')
        a1, s1 = V8.verify_avg(r1, 'live-prev')
        pm_lbl = sd['pm'][:4] + '년 ' + str(int(sd['pm'][5:7])) + '월'
        if not e1 and not a1 and r1['cal']['month'] == sd['pm'] and r1['cal']['todayCount'] == 0 and r1['cal']['filledCount'] == 4:
            ok('라이브 ‹ 지난달(%s): 달력 그 달로(채움 4 · 오늘 0) · aria 「%s」 · 평균 「%s」'
               % (pm_lbl, r1['cal']['aria'], s1))
        else:
            bad('라이브 지난달 이상: e1 %s / a1 %s / cal %s' % (e1[:3], a1, r1['cal']))
        page.evaluate("() => { const el = document.getElementById('month-mood-mini'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 70); }")
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1280-live-prev-month.png'))

        # 두 달 전(같은 평균 → 비슷해요) · 세 달 전(전달 기록 없음 → 비교 없음 · 평균 줄 없음)
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(420)
        r2 = page.evaluate(V8.PROBE_JS)
        e2 = V8.verify_calendar(r2, sd, 'live-pm2')
        a2, s2 = V8.verify_avg(r2, 'live-pm2')
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(420)
        r3 = page.evaluate(V8.PROBE_JS)
        e3 = V8.verify_calendar(r3, sd, 'live-pm3')
        a3, s3 = V8.verify_avg(r3, 'live-pm3')
        if not e2 and not a2 and r2['cmp']['avgRow']['trend'] == 'same' and not e3 and r3['cmp']['none'] and r3['cmp']['avgRow'] is None:
            ok('라이브 두 달 전 「%s」 · 세 달 전 비교 없음 상자(평균 줄 없음) · 달력은 각 달로' % s2)
        else:
            bad('라이브 두/세 달 전 이상: %s / %s / %s / %s' % (e2[:2], a2, e3[:2], r3['cmp']))

        # 「이번 달 보기」 복귀
        page.click('#month-mood-mini [data-act="mood-month-current"]')
        page.wait_for_timeout(440)
        r4 = page.evaluate(V8.PROBE_JS)
        e4 = V8.verify_calendar(r4, sd, 'live-back')
        if not e4 and r4['isCur'] and r4['cal']['month'] == sd['cur'] and r4['cal']['todayCount'] == 1:
            ok('라이브 「이번 달 보기」: 달력 이번 달·오늘 칸 복귀')
        else:
            bad('라이브 이번 달 복귀 이상: %s' % e4[:3])

        # 기록 없는 달: 달력 없음 · 빈 카드
        page.evaluate(V7.SEED_EMPTY_MONTH, {})
        page.wait_for_timeout(480)
        re_ = page.evaluate(V8.PROBE_JS)
        if re_['cal'] is None and re_['emptyCard'] and re_['shown'] == sd['pm2']:
            ok('라이브 기록 없는 달: 달력 없음 · 기존 빈 카드 그대로')
        else:
            bad('라이브 기록 없는 달 이상: cal %s / empty %s' % (re_['cal'] is not None, re_.get('emptyCard')))
        page.click('#records-empty .btn')
        page.wait_for_timeout(440)
        rb = page.evaluate(V8.PROBE_JS)
        if rb['isCur'] and rb['cal'] and rb['cal']['month'] == sd['cur']:
            ok('라이브 빈 달 「최근 45일 보기」: 이번 달 달력 복귀')
        else:
            bad('라이브 빈 달 복귀 이상: %s' % (rb['cal'] is not None))

        # 다크 대비 (이번 달·지난달·글자 크게)
        page.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'dark'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        page.wait_for_timeout(480)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        dr = page.evaluate(V8.PROBE_JS)
        dcc = V8.calendar_contrast(dr)
        if not r['textItems'] and not r['borderItems'] and dcc['min'] >= 4.5:
            ok('라이브 다크 대비 기록(이번 달 달력·평균 기분 줄) — 4.5:1 미만 0 · 달력 글자 최소 %.2f' % dcc['min'])
        else:
            bad('라이브 다크 대비 이번 달 — %s / 달력 대비 %s' % (_fmt_fails(r), dcc))
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(420)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        if not r['textItems'] and not r['borderItems']:
            ok('라이브 다크 대비 기록(지난달 달력·평균 기분 줄) — 4.5:1 미만 0')
        else:
            bad('라이브 다크 대비 지난달 — %s' % _fmt_fails(r))
        page.evaluate("() => { ND.App.ui.moodMonth = null; ND.Storage.setFontPref('large'); const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); }")
        page.wait_for_timeout(400)
        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"records\"]').click()")
        page.wait_for_timeout(360)
        lr = page.evaluate(V8.PROBE_JS)
        lcc = V8.calendar_contrast(lr)
        if lr['cal'] and lcc and lcc['min'] >= 4.5:
            ok('라이브 라이트 글자 크게 달력: 칸 글자 대비 %d개 전부 ≥ 4.5 (최소 %.2f · %s)' % (lcc['n'], lcc['min'], lcc['who']))
        else:
            bad('라이브 라이트 글자 크게 달력 글자 대비 부족: %s' % lcc)
        page.evaluate("() => ND.Storage.setFontPref('normal')")

        if not errs and not page_errs and not [u for u in failed if 'favicon' not in u]:
            ok('라이브 390 콘솔·페이지·요청 오류 0')
        else:
            bad('라이브 390 오류: %s %s %s' % (errs[:2], page_errs[:2], failed[:2]))
        ctx.close()

        # 320 × 568 글자 크게 — 달력·평균 기분 줄·지난달·빈 달
        ctx2 = b.new_context(viewport={'width': 320, 'height': 568}, device_scale_factor=2, locale='ko-KR',
                             timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        p2 = ctx2.new_page()
        e2l, f2, pe2 = [], [], []
        p2.on('console', lambda m: e2l.append(m.text) if m.type == 'error' and 'HTTP response code' not in m.text else None)
        p2.on('pageerror', lambda e: pe2.append(str(e)))
        p2.on('requestfailed', lambda r: f2.append(r.url))
        p2.goto(BASE, wait_until='networkidle')
        p2.wait_for_timeout(800)
        p2.evaluate(V7.SEED_UI, {})
        p2.wait_for_timeout(600)
        sd2 = p2.evaluate('() => window.__seed')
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

        p2.evaluate("() => { const el = document.getElementById('month-mood-mini'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 60); }")
        p2.wait_for_timeout(220)
        probe('기록 · 이번 달 달력·평균 기분 줄')
        r320 = p2.evaluate(V8.PROBE_JS)
        e320 = V8.verify_calendar(r320, sd2, 'live-320') + V8.verify_avg(r320, 'live-320')[0]
        if e320:
            fails.append('320 달력/평균: %s' % e320[:3])
        p2.screenshot(path=os.path.join(OUT, 'noah-daily-v1280-live-calendar-320.png'))
        p2.click('#month-mood-mini [data-act="mood-month-prev"]')
        p2.wait_for_timeout(420)
        probe('기록 · 지난달 달력·평균 기분 줄')
        r320b = p2.evaluate(V8.PROBE_JS)
        e320b = V8.verify_calendar(r320b, sd2, 'live-320-prev') + V8.verify_avg(r320b, 'live-320-prev')[0]
        if e320b:
            fails.append('320 지난달 달력/평균: %s' % e320b[:3])
        p2.evaluate("() => { const el = document.getElementById('month-mood-mini'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 60); }")
        p2.wait_for_timeout(220)
        p2.screenshot(path=os.path.join(OUT, 'noah-daily-v1280-live-prev-month-320.png'))
        p2.evaluate(V7.SEED_EMPTY_MONTH, {})
        p2.wait_for_timeout(440)
        probe('기록 · 기록 없는 달(달력 없음)')
        p2.evaluate("() => ND.Storage.setFontPref('normal')")
        if not fails:
            ok('라이브 320×568 글자 크게: 이번 달 달력·평균 기분 줄·지난달 달력·기록 없는 달 — 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 칸 겹침 0')
        else:
            bad('라이브 320 레이아웃 실패: %s' % fails[:4])
        if not e2l and not pe2 and not [u for u in f2 if 'favicon' not in u]:
            ok('라이브 320 콘솔·페이지·요청 오류 0')
        else:
            bad('라이브 320 오류: %s %s %s' % (e2l[:2], pe2[:2], f2[:2]))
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
    print('1.28.0 라이브 검증 통과 (%d개)' % len(checks))
