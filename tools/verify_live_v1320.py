#!/usr/bin/env python3
"""NOAH Daily 1.32.0 라이브(GitHub Pages) 검증:
HTTP 200 (index·sw·js 7·css·dist·docs 1.32.0/1.31.0·자산 93) · sw 캐시 noah-daily-v1.32.0-1 · 앱 버전 1.32.0 ·
healthy: data.js(새 저장 필드 0) · logic.js(변경 0) · app.js(monthMemoOnlyCount·#month-mood-memo-only·새 안내 문구·1.31.0 유지) ·
css(1.32.0 .month-mood__memo-only · 1.31.0/1.30.0 규칙 유지 · html[data-font="large"] 396줄) · docs 라이브 반영 · dist 반영 ·
실행(390×844): 이번 달 요약 「기분 기록 7일」 아래 「메모만 1일」 · 점 1곳(12/14) · 안내 「점(•)은 메모만 있는 날 · 날짜를 눌러 보거나 남겨요」 ·
빈 날(12/5) 메모만 저장 → 「메모만 2일」·점 2곳 → 삭제 → 「메모만 1일」 · 메모만 있던 날(12/14) 기분 추가 → 요약 숨김(0일)·기분 8일 →
기분 끄기 → 「메모만 1일」 · 기록 삭제 → 숨김 · 메모 다시 저장 → 「메모만 1일」 · ‹ 지난달 「메모만 1일」·11/7 점 ·
다크 대비(요약 7.62:1·안내·달력) · 글자 크게(11.8125px) · 390 콘솔 0 ·
320×568 글자 크게: 「메모만 1일」·안내 2줄 균형 · 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 콘솔 0 ·
대표 스크린샷: downloads/art/noah-daily-v1320-live-{summary,dark,320}.png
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
import v1230test as VT  # noqa: E402
import v1270test as V7  # noqa: E402
import v1280test as V8  # noqa: E402
import v1290test as V9  # noqa: E402
import v1310test as V11  # noqa: E402
import v1320test as V12  # noqa: E402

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
          'docs/v1.32.0.md', 'docs/v1.31.0.md'] + \
         ['assets/characters/%s.webp' % c for c in CHARS] + \
         ['assets/rooms/%s.webp' % r for r in ROOMS] + \
         ['assets/furniture/%s.webp' % a for a in FURN_ARTS] + \
         ['assets/wearables/%s.webp' % a for a in WEAR_ARTS]

issues, checks = [], []
HINT_TEXT = V12.HINT_TEXT
OLD_HINT = V12.OLD_HINT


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
        ok('HTTP 200: 셸·js 7·css·dist·docs 2개 + 자산 %d개 (캐릭터 5·방 9·가구 %d·착용 %d)'
           % (len(ASSETS) - 15, len(FURN_ARTS), len(WEAR_ARTS)))
    else:
        bad('HTTP 실패 %d: %s' % (len(bad_req), bad_req[:6]))

    _, sw = get('sw.js?v=1320')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.32.0-1' and './js/app.js' in sw and './js/logic.js' in sw and './css/style.css' in sw:
        ok('sw.js 라이브: 캐시 noah-daily-v1.32.0-1 · SHELL(app·logic·css) 포함')
    else:
        bad('sw.js 라이브 이상: %s' % (m.group(1) if m else '없음'))

    _, dj = get('js/data.js?v=1320')
    if ("version: '1.32.0'" in dj and 'schemaVersion: 2' in dj and "fontKey: 'noah-daily.font.v1'" in dj
            and not any(k in dj for k in ('memoOnly', 'memoSummary', 'memoCount', 'moodCal'))):
        ok('data.js 라이브: 버전 1.32.0 · schemaVersion 2 · 새 저장 필드 없음')
    else:
        bad('data.js 라이브 이상')

    _, lj = get('js/logic.js?v=1320')
    if ('moodMonthCompare: function' in lj and 'moodMonthStats: function (state, year, month, untilDay)' in lj
            and 'moodMonthBounds: function' in lj and 'setMood: function' in lj and 'setNote: function' in lj
            and 'clearLog: function' in lj
            and not any(k in lj for k in ('monthMemoOnlyCount', 'memoOnly', 'memo-only'))):
        ok('logic.js 라이브: 1.32.0 변경 0 (기존 기분·일기 함수 그대로)')
    else:
        bad('logic.js 라이브 내용 이상')

    _, aj = get('js/app.js?v=1320')
    if all(x in aj for x in ('function monthMemoOnlyCount(y, m, last)',
                             "if (key <= today && rec && !(rec.mood && ND.moodByValue(Number(rec.mood))) && rec.note && String(rec.note).trim()) n++;",
                             'var memoOnly = monthMemoOnlyCount(d.year, d.month, d.days);',
                             "id=\"month-mood-memo-only\">메모만 ' + memoOnly + '일</span>'",
                             HINT_TEXT,
                             # 1.31.0 유지
                             'function monthMoodCalendarHtml', 'id="month-mood-cal"',
                             'var memo = !mo && key <= today && rec && rec.note && String(rec.note).trim();',
                             "'is-empty is-memo'", '<span class="mood-cal__memo-dot" aria-hidden="true"></span>',
                             'var hasRec =', 'is-future')):
        ok('app.js 라이브: monthMemoOnlyCount · #month-mood-memo-only 「메모만 N일」 · 새 안내 문구 · 1.31.0 메모 점·hasRec 유지')
    else:
        bad('app.js 라이브 내용 이상')
    if OLD_HINT not in aj:
        ok('app.js 라이브: 1.31.0 안내 문구 제거됨')
    else:
        bad('app.js 라이브에 옛 안내 문구가 남음')

    _, cj = get('css/style.css?v=1320')
    n_large = sum(1 for ln in cj.split('\n') if ln.strip().startswith('html[data-font="large"]'))
    if ('1.32.0: 월 요약 메모만 N일 · 달력 안내에 점 뜻 연결' in cj
            and '.month-mood__memo-only { color: var(--text-soft); }' in cj
            and '1.31.0: 메모만 있는 날 작은 점 · 빈 날 시트 삭제 버튼 숨김' in cj
            and '.mood-cal__memo-dot { width: 5px; height: 5px; border-radius: 50%; background: var(--text-soft); }' in cj
            and '1.30.0: 빈 날 기록 추가 · 상단 바에 가리지 않는 스크롤 여백' in cj
            and '#month-mood-mini, button.mood-cal__cell { scroll-margin-top: 88px; }' in cj
            and 'html[data-font="large"] .mood-cal__hint { font-size: 11.8125px; }' in cj
            and n_large == 396 and '1.28.0: 그 달의 기분 미니 달력' in cj and '1.27.0: 과거 달 하루 기록 타임라인' in cj):
        ok('style.css 라이브: 1.32.0 블록(.month-mood__memo-only) · 1.31.0/1.30.0/1.29.0/1.28.0 규칙 유지 · html[data-font="large"] %d줄' % n_large)
    else:
        bad('style.css 라이브 내용 이상 (짝 %d줄)' % n_large)

    _, dd = get('docs/v1.32.0.md?v=1320')
    if all(x in dd for x in ('1.32.0', 'month-mood__memo-only', 'monthMemoOnlyCount', '메모만 1일',
                             '점(•)은 메모만 있는 날', '5.76', '7.62', 'schemaVersion 2', 'v1320test', '한계')):
        ok('docs/v1.32.0.md 라이브 반영')
    else:
        bad('docs/v1.32.0.md 라이브 내용 부족')
    _, d31 = get('docs/v1.31.0.md?v=1320')
    if '1.31.0' in d31 and 'mood-cal__memo-dot' in d31 and 'hasRec' in d31:
        ok('docs/v1.31.0.md 라이브 유지')
    else:
        bad('docs/v1.31.0.md 라이브 이상')

    _, dh = get('dist/noah-daily.html?v=1320')
    if ("version: '1.32.0'" in dh and 'monthMemoOnlyCount' in dh and 'month-mood__memo-only' in dh
            and HINT_TEXT in dh and OLD_HINT not in dh
            and 'mood-cal__memo-dot' in dh and 'var hasRec =' in dh and 'is-future' in dh):
        ok('dist 단일 파일 라이브 1.32.0 · 메모만 N일·새 안내 문구·1.31.0/1.30.0 기능 포함')
    else:
        bad('dist 라이브 내용 이상')


def live_browser():
    print('· 2. 라이브 실행 — 요약 「메모만 N일」·안내 문구·즉시 갱신·다크 대비·390/320')
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-dev-shm-usage', '--no-sandbox', '--disable-gpu', '--renderer-process-limit=1', '--mute-audio'])
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        errs, failed, page_errs = [], [], []
        page.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'HTTP response code' not in m.text and 'AudioContext' not in m.text else None)
        page.on('pageerror', lambda e: page_errs.append(str(e)) if 'AudioContext' not in str(e) else None)
        page.on('requestfailed', lambda r: failed.append(r.url))
        page.goto(BASE, wait_until='networkidle')
        page.wait_for_timeout(900)
        page.evaluate(V7.SEED_UI, {})
        page.wait_for_timeout(700)
        sd = page.evaluate('() => window.__seed')
        cur, pm = sd['cur'], sd['pm']
        k14, k5 = cur + '-14', cur + '-05'
        s0 = page.evaluate(V12.SUMMARY_JS)
        t0 = page.evaluate(V9.TAP_PROBE_JS)
        a0 = page.evaluate(V11.CELL_JS)
        c14 = V11.cell_by_key(a0, k14)
        mc0 = V12.memo_contrast(s0)
        hc0 = V12.hint_c(s0)
        hl0 = V12.hint_lines_ok(s0, 1)
        if (s0['ver'] == '1.32.0' and s0['total'] == '7일' and V12.summary_shape_ok(s0, 1)
                and s0['dots'] == 1 and s0['memoCells'] == [k14] and c14 and V11.dot_shape_ok(c14)
                and mc0 is not None and mc0 >= 4.5 and hc0 is not None and hc0 >= 4.5 and hl0[0]
                and s0['hint']['txt'] == HINT_TEXT and s0['hint']['hidden'] == 'true'
                and not V9.verify_tap(t0, 'live-cur')):
            ok('라이브 이번 달: 버전 1.32.0 · 「기분 기록 7일」 아래 「메모만 1일」 · 라이트 대비 %.2f:1 · 점 1곳(12/14) 수 일치 · '
               '안내 「%s」 한 줄 · 대비 %.2f:1 · 달력 기대 일치' % (mc0, s0['hint']['txt'], hc0))
        else:
            bad('라이브 이번 달 이상: ver %s / memo %s / dots %s / mc %s / hc %s / hl %s / tap %s'
                % (s0.get('ver'), s0.get('memo'), s0.get('dots'), mc0, hc0, hl0, V9.verify_tap(t0, 'live-cur')[:3]))
        page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        page.wait_for_timeout(360)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1320-live-summary.png'))

        # 빈 날(12/5) 메모만 저장 → 「메모만 2일」 → 삭제 → 「메모만 1일」
        page.click('#month-mood-cal button[data-key="%s"]' % k5)
        page.wait_for_timeout(460)
        page.fill('#modal-root #d-note', 'live 메모만 추가')
        page.click('#modal-root [data-act="diary-save"]')
        page.wait_for_timeout(600)
        s1 = page.evaluate(V12.SUMMARY_JS)
        if V12.summary_shape_ok(s1, 2) and s1['dots'] == 2 and sorted(s1['memoCells']) == sorted([k14, k5]) and s1['total'] == '7일':
            ok('라이브 빈 날(%s) 메모만 저장 → 「메모만 2일」·점 2곳(%s·%s) 즉시 갱신 · 기분 기록 7일 유지' % (k5, k14, k5))
        else:
            bad('라이브 메모 추가 갱신 이상: %s / dots %s / total %s' % (s1.get('memo'), s1.get('memoCells'), s1.get('total')))
        page.click('#month-mood-cal button[data-key="%s"]' % k5)
        page.wait_for_timeout(440)
        page.click('#modal-root [data-act="diary-clear"]')
        page.wait_for_timeout(360)
        page.click('#modal-root [data-act="confirm-ok"]')
        page.wait_for_timeout(600)
        s2 = page.evaluate(V12.SUMMARY_JS)
        if V12.summary_shape_ok(s2, 1) and s2['dots'] == 1 and s2['memoCells'] == [k14]:
            ok('라이브 메모만 있던 날(%s) 삭제 → 「메모만 1일」 즉시 복귀 · 점 1곳' % k5)
        else:
            bad('라이브 메모 삭제 갱신 이상: %s / dots %s' % (s2.get('memo'), s2.get('memoCells')))
        page.wait_for_timeout(2400)

        # 메모만 있던 날(12/14)에 기분 추가 → 0일 숨김 · 기분 8일 → 기분 끄기 → 「메모만 1일」
        page.click('#month-mood-cal button[data-key="%s"]' % k14)
        page.wait_for_timeout(440)
        page.click('#modal-root .mood-btn[data-value="4"]')
        page.wait_for_timeout(420)
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(500)
        s3 = page.evaluate(V12.SUMMARY_JS)
        if not s3['hasMemo'] and s3['total'] == '8일' and s3['dots'] == 0 and '메모만 0일' not in (s3['cardText'] or ''):
            ok('라이브 메모만 있던 날(%s)에 기분 「좋음」 추가 → 요약 「메모만」 숨김(0일·요소 없음) · 기분 기록 8일 · 점 0' % k14)
        else:
            bad('라이브 기분 추가 뒤 요약 이상: hasMemo %s / total %s / dots %s' % (s3.get('hasMemo'), s3.get('total'), s3.get('dots')))
        page.click('#month-mood-cal button[data-key="%s"]' % k14)
        page.wait_for_timeout(440)
        page.click('#modal-root .mood-btn[data-value="4"]')
        page.wait_for_timeout(420)
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(500)
        s4 = page.evaluate(V12.SUMMARY_JS)
        if V12.summary_shape_ok(s4, 1) and s4['dots'] == 1 and s4['memoCells'] == [k14]:
            ok('라이브 기분 「좋음」 다시 끄기 → 「메모만 1일」 복귀 · 점 재생성')
        else:
            bad('라이브 기분 끄기 뒤 요약 이상: %s / dots %s' % (s4.get('memo'), s4.get('dots')))
        page.click('#month-mood-cal button[data-key="%s"]' % k14)
        page.wait_for_timeout(440)
        page.click('#modal-root [data-act="diary-clear"]')
        page.wait_for_timeout(360)
        page.click('#modal-root [data-act="confirm-ok"]')
        page.wait_for_timeout(600)
        s5 = page.evaluate(V12.SUMMARY_JS)
        if not s5['hasMemo'] and s5['dots'] == 0 and s5['total'] == '7일' and '메모만 0일' not in (s5['cardText'] or ''):
            ok('라이브 메모만 있던 날(%s) 기록 삭제 → 요약 「메모만」 숨김(요소 없음) · 점 0 · 기분 기록 7일 유지' % k14)
        else:
            bad('라이브 메모만 있는 날 삭제 뒤 이상: hasMemo %s / dots %s / total %s' % (s5.get('hasMemo'), s5.get('dots'), s5.get('total')))
        page.wait_for_timeout(2400)
        page.click('#month-mood-cal button[data-key="%s"]' % k14)
        page.wait_for_timeout(440)
        page.fill('#modal-root #d-note', '다시 남긴 메모')
        page.click('#modal-root [data-act="diary-save"]')
        page.wait_for_timeout(600)
        s6 = page.evaluate(V12.SUMMARY_JS)
        if V12.summary_shape_ok(s6, 1) and s6['dots'] == 1 and s6['memoCells'] == [k14]:
            ok('라이브 지운 날(%s)에 메모만 다시 저장 → 「메모만 1일」 재표시 · 점 1곳 복귀' % k14)
        else:
            bad('라이브 메모 재저장 뒤 요약 이상: %s / dots %s' % (s6.get('memo'), s6.get('dots')))
        page.wait_for_timeout(2400)

        # ‹ 지난달: 「메모만 1일」 · 11/7 점 · 「이번 달 보기」 복귀
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(520)
        s7 = page.evaluate(V12.SUMMARY_JS)
        t7 = page.evaluate(V9.TAP_PROBE_JS)
        if s7['month'].startswith(pm[:4]) and V12.summary_shape_ok(s7, 1) and s7['dots'] == 1 \
                and s7['memoCells'] == [pm + '-07'] and s7['hint']['txt'] == HINT_TEXT and not V9.verify_tap(t7, 'live-prev'):
            ok('라이브 ‹ 지난달(%s): 「메모만 1일」 · 11/7 점 1곳 · 안내 새 문구 · 달력 기대 일치' % s7['month'])
        else:
            bad('라이브 지난달 이상: %s / cells %s / tap %s' % (s7.get('memo'), s7.get('memoCells'), V9.verify_tap(t7, 'live-prev')[:3]))
        page.click('#month-mood-mini [data-act="mood-month-current"]')
        page.wait_for_timeout(480)
        s8 = page.evaluate(V12.SUMMARY_JS)
        if s8['month'] == cur[:4] + '년 ' + str(int(cur[5:7])) + '월' and V12.summary_shape_ok(s8, 1) and s8['dots'] == 1:
            ok('라이브 「이번 달 보기」 복귀 → 이번 달 「메모만 1일」·점 1곳 유지')
        else:
            bad('라이브 이번 달 복귀 이상: %s / dots %s' % (s8.get('memo'), s8.get('dots')))

        # 다크 대비 + 대표 스크린샷
        page.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'dark'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        page.wait_for_timeout(520)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        s9 = page.evaluate(V12.SUMMARY_JS)
        dmc, dhc = V12.memo_contrast(s9), V12.hint_c(s9)
        cc0 = V8.calendar_contrast(page.evaluate(V8.PROBE_JS))
        if not r['textItems'] and not r['borderItems'] and dmc is not None and dmc >= 4.5 and dhc is not None and dhc >= 4.5 and cc0['min'] >= 4.5:
            ok('라이브 다크 대비 기록(요약 「메모만 1일」 %.2f:1 · 안내 %.2f:1 · 달력 최소 %.2f) — 4.5:1 미만 0' % (dmc, dhc, cc0['min']))
        else:
            bad('라이브 다크 대비 기록 — %s / memo %s / 안내 %s / 달력 %s' % (V11.fmt_fails(r), dmc, dhc, cc0))
        page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        page.wait_for_timeout(360)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1320-live-dark.png'))
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(480)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        s10 = page.evaluate(V12.SUMMARY_JS)
        if not r['textItems'] and not r['borderItems'] and V12.summary_shape_ok(s10, 1) and V12.memo_contrast(s10) >= 4.5:
            ok('라이브 다크 대비 지난달(「메모만 1일」·안내) — 4.5:1 미만 0')
        else:
            bad('라이브 다크 지난달 — %s / %s' % (V11.fmt_fails(r), s10.get('memo')))
        page.click('#month-mood-mini [data-act="mood-month-current"]')
        page.wait_for_timeout(460)

        # 390 글자 크게 (라이트)
        page.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        page.wait_for_timeout(500)
        s11 = page.evaluate(V12.SUMMARY_JS)
        hl11 = V12.hint_lines_ok(s11, 1)
        lp11 = page.evaluate(VT.CLIP_CHECK)
        if V12.summary_shape_ok(s11, 1, 11.8125) and abs(s11['hint']['fs'] - 11.8125) < 0.01 and hl11[0] and lp11['sw'] <= lp11['cw']:
            ok('라이브 390 라이트 글자 크게: 「메모만 1일」·안내 11.8125px · 안내 한 줄 · 넘침 0')
        else:
            bad('라이브 390 글자 크게 이상: %s / %s / %s' % (s11.get('memo'), s11.get('hint'), hl11))
        page.evaluate("() => ND.Storage.setFontPref('normal')")

        if not errs and not page_errs and not [u for u in failed if 'favicon' not in u]:
            ok('라이브 390 콘솔·페이지·요청 오류 0')
        else:
            bad('라이브 390 오류: %s %s %s' % (errs[:2], page_errs[:2], failed[:2]))
        ctx.close()

        # 320 × 568 글자 크게 — 「메모만 1일」·안내 2줄 균형·레이아웃·대표 스크린샷
        ctx2 = b.new_context(viewport={'width': 320, 'height': 568}, device_scale_factor=2, locale='ko-KR',
                             timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        p2 = ctx2.new_page()
        e2l, f2, pe2 = [], [], []
        p2.on('console', lambda m: e2l.append(m.text) if m.type == 'error' and 'HTTP response code' not in m.text and 'AudioContext' not in m.text else None)
        p2.on('pageerror', lambda e: pe2.append(str(e)) if 'AudioContext' not in str(e) else None)
        p2.on('requestfailed', lambda r: f2.append(r.url))
        p2.goto(BASE, wait_until='networkidle')
        p2.wait_for_timeout(800)
        p2.evaluate(V7.SEED_UI, {})
        p2.wait_for_timeout(600)
        sd2 = p2.evaluate('() => window.__seed')
        cur2 = sd2['cur']
        p2.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        p2.wait_for_timeout(480)
        s320 = p2.evaluate(V12.SUMMARY_JS)
        hl320 = V12.hint_lines_ok(s320, 2)
        clip = p2.evaluate(VT.CLIP_CHECK)
        line = p2.evaluate(VT.LINE_ANALYZE, '#screen')
        fails = []
        if not V12.summary_shape_ok(s320, 1, 11.8125):
            fails.append('요약 모양: %s' % s320.get('memo'))
        if not hl320[0]:
            fails.append('안내 줄: %s' % hl320[1])
        if clip['sw'] > clip['cw']:
            fails.append('scrollW %s>%s' % (clip['sw'], clip['cw']))
        if clip['over']:
            fails.append('over:%s' % clip['over'][:2])
        if line['orphans']:
            fails.append('orph:%s' % [(o['cls'][:18], o['last']) for o in line['orphans'][:2]])
        if line['mids']:
            fails.append('mid:%s' % [(m['cls'][:18], m['text'][:12]) for m in line['mids'][:2]])
        if not fails:
            ok('라이브 320×568 글자 크게: 「메모만 1일」 · 안내 2줄 균형 [%s] · 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0' % hl320[1])
        else:
            bad('라이브 320 레이아웃 실패: %s' % fails[:4])
        p2.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        p2.wait_for_timeout(320)
        p2.screenshot(path=os.path.join(OUT, 'noah-daily-v1320-live-320.png'))
        # 320 글자 크게 다크 대비도 확인
        p2.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'dark'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        p2.wait_for_timeout(460)
        r320 = p2.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        if not r320['textItems'] and not r320['borderItems']:
            ok('라이브 320 다크 대비 기록(요약·안내·달력) — 4.5:1 미만 0')
        else:
            bad('라이브 320 다크 대비 — %s' % V11.fmt_fails(r320))
        p2.evaluate("() => ND.Storage.setFontPref('normal')")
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
    print('1.32.0 라이브 검증 통과 (%d개)' % len(checks))
