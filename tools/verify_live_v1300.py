#!/usr/bin/env python3
"""NOAH Daily 1.30.0 라이브(GitHub Pages) 검증:
HTTP 200 (index·sw·js 7·css·dist·docs 1.30.0/1.29.0·자산 93) · sw 캐시 noah-daily-v1.30.0-1 · 앱 버전 1.30.0 ·
healthy: data.js · logic.js(변경 0) · app.js(monthMoodCalendarHtml 기록 추가 버튼 · is-future span · 새 안내 문구) ·
css(1.30.0 블록 · scroll-margin-top 88/94px · html[data-font="large"] 396줄 · 1.29.0 규칙 유지) · docs 라이브 반영 · dist 반영 ·
실행(390×844): 이번 달 빈 날 「기록 추가」 버튼·미래 is-future span·390 44.56px · 빈 날 탭 → 시트(기분 없음) → 기분·메모 저장 → 달력 채운 버튼(data-total 8) ·
다시 열기 → 기록 보기 · ‹ 지난달 30칸 모두 버튼 · 「이번 달 보기」 · 다크 대비 0(빈 날 시트 포함) ·
상단 여백 390 일반·글자 크게: scrollIntoView → 섹션 top 88/94px(섹션·달력 버튼 scroll-margin-top) · 상단 바→제목 여백 ≥ 8px · 겹침 0 · 초점 가림 0 ·
320×568 글자 크게: 상단 여백(94px · 겹침 0) · 빈 날 버튼 35.42px(물리 한계 기록) · 넘침 0 · 고아 줄 0 · 콘솔 0 ·
대표 스크린샷: downloads/art/noah-daily-v1300-live-{calendar,add-modal,320}.png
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
import v1300test as V10  # noqa: E402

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
          'docs/v1.30.0.md', 'docs/v1.29.0.md'] + \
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

    _, sw = get('sw.js?v=1300')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.30.0-1' and './js/app.js' in sw and './js/logic.js' in sw and './css/style.css' in sw:
        ok('sw.js 라이브: 캐시 noah-daily-v1.30.0-1 · SHELL(app·logic·css) 포함')
    else:
        bad('sw.js 라이브 이상: %s' % (m.group(1) if m else '없음'))

    _, dj = get('js/data.js?v=1300')
    if ("version: '1.30.0'" in dj and 'schemaVersion: 2' in dj and "fontKey: 'noah-daily.font.v1'" in dj
            and not any(k in dj for k in ('emptyAdd', 'emptyDay', 'addRefs', 'moodCal'))):
        ok('data.js 라이브: 버전 1.30.0 · schemaVersion 2 · 새 저장 필드 없음')
    else:
        bad('data.js 라이브 이상')

    _, lj = get('js/logic.js?v=1300')
    if ('moodMonthCompare: function' in lj and 'moodMonthStats: function (state, year, month, untilDay)' in lj
            and 'moodMonthBounds: function' in lj and 'setMood: function' in lj and 'setNote: function' in lj
            and not any(k in lj for k in ('emptyAdd', 'emptyDay', 'record-add'))):
        ok('logic.js 라이브: 1.30.0 변경 0 (기존 기분·일기 함수 그대로)')
    else:
        bad('logic.js 라이브 내용 이상')

    _, aj = get('js/app.js?v=1300')
    if all(x in aj for x in ('function monthMoodCalendarHtml', 'id="month-mood-cal"', 'role="group"',
                             "' · 기록 보기'", "var addLbl = (m + 1) + '월 ' + day + '일 · 기록 추가';",
                             'else if (key <= today) {', 'aria-current="date"',
                             'is-future" data-day="\' + day + \'" data-key="\' + key + \'" data-mood="" aria-hidden="true"',
                             'class="mood-cal__hint"', '날짜를 누르면 그날 기록을 보거나 남길 수 있어요',
                             'data-act="mood-month-prev"', 'data-act="records-recent"')) \
            and '기록이 있는 날을 누르면 그날 기록이 열려요' not in aj:
        ok('app.js 라이브: 빈 날 「기록 추가」 버튼(data-act=diary-open) · 미래 is-future span · 새 안내 문구 · 1.29.0 문구 제거')
    else:
        bad('app.js 라이브 내용 이상')

    _, cj = get('css/style.css?v=1300')
    n_large = sum(1 for ln in cj.split('\n') if ln.strip().startswith('html[data-font="large"]'))
    if ('1.30.0: 빈 날 기록 추가 · 상단 바에 가리지 않는 스크롤 여백' in cj
            and '.mood-cal__cell.is-future { background: transparent; box-shadow: inset 0 0 0 1px var(--line); }' in cj
            and '.topbar { background: var(--bg); }' in cj
            and '#month-mood-mini, button.mood-cal__cell { scroll-margin-top: 88px; }' in cj
            and 'html[data-font="large"] #month-mood-mini, html[data-font="large"] button.mood-cal__cell { scroll-margin-top: 94px; }' in cj
            and '1.29.0: 기분 달력 날짜 칸 누르기 — 기록 있는 날 버튼 · 터치 영역 키우기' in cj
            and 'button.mood-cal__cell:focus-visible { outline: 2.5px solid var(--brand-ink); outline-offset: 2px; border-radius: 10px; }' in cj
            and 'html[data-font="large"] .mood-cal__hint { font-size: 11.8125px; }' in cj
            and n_large == 396 and '1.28.0: 그 달의 기분 미니 달력' in cj and '1.27.0: 과거 달 하루 기록 타임라인' in cj
            and '1.24.0: 글자 크기 선택' in cj):
        ok('style.css 라이브: 1.30.0 블록(is-future · 불투명 topbar · scroll-margin-top 88/94px) · html[data-font="large"] %d줄 · 1.29.0/1.28.0 규칙 유지' % n_large)
    else:
        bad('style.css 라이브 내용 이상 (짝 %d줄)' % n_large)

    _, dd = get('docs/v1.30.0.md?v=1300')
    if all(x in dd for x in ('기록 추가', 'aria-label', 'is-future', 'diary-open', 'scroll-margin-top',
                             '88px', '94px', '2.4.11', 'monthMoodCalendarHtml', 'schemaVersion 2', 'v1300test', '한계')):
        ok('docs/v1.30.0.md 라이브 반영')
    else:
        bad('docs/v1.30.0.md 라이브 내용 부족')
    _, d29 = get('docs/v1.29.0.md?v=1300')
    if '1.29.0' in d29 and '기록 보기' in d29:
        ok('docs/v1.29.0.md 라이브 유지')
    else:
        bad('docs/v1.29.0.md 라이브 이상')

    _, dh = get('dist/noah-daily.html?v=1300')
    if ("version: '1.30.0'" in dh and 'month-mood-cal' in dh and '날짜를 누르면 그날 기록을 보거나 남길 수 있어요' in dh
            and "'일 · 기록 추가'" in dh and 'is-future' in dh and 'scroll-margin-top: 88px' in dh
            and '1.29.0: 기분 달력 날짜 칸 누르기' in dh and '1.28.0: 그 달의 기분 미니 달력' in dh):
        ok('dist 단일 파일 라이브 1.30.0 · 빈 날 기록 추가 버튼·is-future·scroll-margin-top 포함')
    else:
        bad('dist 라이브 내용 이상')


def live_browser():
    print('· 2. 라이브 실행 — 빈 날 기록 추가 · 상단 여백 · 다크 대비 · 320')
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
        t0 = page.evaluate(V9.TAP_PROBE_JS)
        a0 = page.evaluate(V10.ADD_JS)
        e0 = V8.verify_calendar(r0, sd, 'live-cur') + V9.verify_tap(t0, 'live-cur')
        add_btns = [c for c in a0['cells'] if c['tag'] == 'BUTTON' and c['empty']]
        fut = [c for c in a0['cells'] if c['tag'] == 'SPAN']
        if ver == '1.30.0' and not e0 and t0['minBtnW'] >= 44 and t0['minBtnH'] >= 44 and add_btns and fut \
                and all(c['future'] and c['hidden'] == 'true' and c['ti'] == -1 for c in fut) \
                and all(c['aria'].endswith(' · 기록 추가') and c['act'] == 'diary-open' and c['bg'] and c['cursor'] == 'pointer' for c in add_btns):
            ok('라이브 이번 달: 버전 1.30.0 · 버튼 %d개(채운 날 %d + 기록 추가 %d) · 미래 is-future span %d칸 · 최소 %.2f×%.2fpx(≥44)'
               % (t0['btnN'], sum(1 for c in a0['cells'] if c['filled']), len(add_btns), len(fut), t0['minBtnW'], t0['minBtnH']))
            ok('라이브 안내 문구 「%s」 · 대비 %.2f · 빈 날 버튼 예 「%s」'
               % (t0['hint']['txt'], V9.hint_contrast(t0), add_btns[0]['aria']))
        else:
            bad('라이브 이번 달 이상: ver %s / e0 %s / btn %.2f / add %d / fut %d' % (ver, e0[:3], t0.get('minBtnW', 0), len(add_btns), len(fut)))

        # 상단 여백 (390 일반)
        page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        page.wait_for_timeout(320)
        tp0 = page.evaluate(V10.TOP_JS)
        if not tp0.get('none') and abs(tp0['scrollMarginTop'] - 88) < 0.1 and tp0['topbar']['h'] < 88 \
                and abs(tp0['sec']['top'] - 88) <= 2.5 and not tp0['overlap'] and tp0['gapH2'] >= 8 and tp0['h2InView'] \
                and V10.parse_rgb(tp0['tbBg'])[3] == 1.0 and tp0['tbBgImg'] == 'none':
            ok('라이브 390 일반 상단 여백: scroll-margin-top %.0fpx · scrollIntoView → 섹션 top %.1f · 상단 바 %.1fpx(불투명) → 제목 여백 %.1fpx · 겹침 0'
               % (tp0['scrollMarginTop'], tp0['sec']['top'], tp0['topbar']['h'], tp0['gapH2']))
        else:
            bad('라이브 390 상단 여백 이상: %s' % tp0)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1300-live-calendar.png'))

        # 빈 날 탭 → 시트(기분 없음) → 기분·메모 저장 → 달력 채운 버튼
        k_add = add_btns[0]['key']
        page.click('#month-mood-cal button[data-key="%s"]' % k_add)
        page.wait_for_timeout(460)
        m0 = page.evaluate(V9.MODAL_JS)
        rel0 = page.evaluate('(k) => ND.Logic.relativeDay(k)', k_add)
        me0 = V9.check_modal(m0, k_add, '', '', rel0, 'live-add')
        if not me0:
            ok('라이브 빈 날(%s) 탭 → 「%s」 시트: 날짜 %s · 기분 선택 없음 · 메모 빈칸 (버튼 aria 「%s」)'
               % (k_add, m0['title'], rel0, add_btns[0]['aria']))
        else:
            bad('라이브 빈 날 시트 이상: %s' % me0)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1300-live-add-modal.png'))
        page.click('#modal-root .mood-btn[data-value="4"]')
        page.wait_for_timeout(300)
        page.fill('#modal-root #d-note', '라이브 빈 날 기록')
        page.click('#modal-root [data-act="diary-save"]')
        page.wait_for_timeout(520)
        saved = page.evaluate("""(k) => {
          const log = ND.App.getState().logs[k] || {}; const b = document.querySelector('#month-mood-cal button[data-key="' + k + '"]');
          const cal = document.querySelector('#month-mood-cal'); const toast = document.querySelector('.toast__text');
          return {mood: log.mood, note: log.note, modal: !!document.querySelector('#modal-root .modal'),
            toast: toast ? toast.textContent : null, cls: b ? b.className : null, aria: b ? b.getAttribute('aria-label') : null,
            dm: b ? b.getAttribute('data-mood') : null, total: cal ? cal.getAttribute('data-total') : null,
            calAria: cal ? cal.getAttribute('aria-label') : null};
        }""", k_add)
        day_n = '%d월 %d일' % (int(k_add[5:7]), int(k_add[8:10]))
        if (str(saved['mood']) == '4' and saved['note'] == '라이브 빈 날 기록' and not saved['modal'] and saved['toast'] == '기록했어요'
                and 'is-filled' in (saved['cls'] or '') and saved['dm'] == '4' and saved['aria'] == day_n + ' · 좋음 · 기록 보기'
                and saved['total'] == '8' and '8일 기록' in saved['calAria']):
            ok('라이브 빈 날에 기분 「좋음」·메모 저장 → 달력 칸 채운 버튼 「%s」 · 토스트 · data-total 8 · 요약 aria 갱신' % saved['aria'])
        else:
            bad('라이브 빈 날 저장 결과 이상: %s' % saved)
        page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1300-live-calendar.png'))
        page.click('#month-mood-cal button[data-key="%s"]' % k_add)
        page.wait_for_timeout(420)
        m1 = page.evaluate(V9.MODAL_JS)
        me1 = V9.check_modal(m1, k_add, '4', '라이브 빈 날 기록', rel0, 'live-reopen')
        if not me1:
            ok('라이브 채운 날 다시 열기 → 기분 4 선택 · 메모 「라이브 빈 날 기록」 (기록 보기 동작 그대로)')
        else:
            bad('라이브 재열기 이상: %s' % me1)
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(320)
        closed = page.evaluate("() => ({modal: !!document.querySelector('#modal-root .modal'), tab: ND.App.ui.tab, cal: !!document.querySelector('#month-mood-cal')})")
        if not closed['modal'] and closed['tab'] == 'records' and closed['cal']:
            ok('라이브 시트 닫기 → 기록 탭·달력 유지')
        else:
            bad('라이브 시트 닫기 이상: %s' % closed)

        # ‹ 지난달: 30칸 모두 버튼 · 미래 칸 0 · 「이번 달 보기」 복귀
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(480)
        t1 = page.evaluate(V9.TAP_PROBE_JS)
        a1 = page.evaluate(V10.ADD_JS)
        e1 = V8.verify_calendar(page.evaluate(V8.PROBE_JS), sd, 'live-prev') + V9.verify_tap(t1, 'live-prev')
        pm_lbl = sd['pm'][:4] + '년 ' + str(int(sd['pm'][5:7])) + '월'
        pm_btn = [c for c in a1['cells'] if c['tag'] == 'BUTTON']
        pm_span = [c for c in a1['cells'] if c['tag'] == 'SPAN']
        if not e1 and t1['month'] == sd['pm'] and len(pm_btn) == 30 and len(pm_span) == 0 and all(c['ariaCurrent'] is None for c in a1['cells']):
            ok('라이브 ‹ 지난달(%s): 30칸 모두 버튼(채운 날 %d · 기록 추가 %d) · 미래 칸 0 · aria-current 0'
               % (pm_lbl, sum(1 for c in pm_btn if c['filled']), sum(1 for c in pm_btn if c['empty'])))
        else:
            bad('라이브 지난달 달력 이상: %s / btn %d span %d' % (e1[:3], len(pm_btn), len(pm_span)))
        page.click('#month-mood-mini [data-act="mood-month-current"]')
        page.wait_for_timeout(460)
        t2 = page.evaluate(V9.TAP_PROBE_JS)
        if t2['month'] == sd['cur'] and not V9.verify_tap(t2, 'live-back'):
            ok('라이브 「이번 달 보기」: 이번 달 버튼 달력 복귀 · 오늘 aria-current 1개')
        else:
            bad('라이브 이번 달 복귀 이상: %s' % V9.verify_tap(t2, 'live-back')[:3])

        # 다크 대비 (이번 달 · 빈 날 시트 · 지난달 · 글자 크게)
        page.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'dark'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        page.wait_for_timeout(480)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        dt = page.evaluate(V9.TAP_PROBE_JS)
        dcc = V8.calendar_contrast(page.evaluate(V8.PROBE_JS))
        dhc = V9.hint_contrast(dt)
        if not r['textItems'] and not r['borderItems'] and dcc['min'] >= 4.5 and dhc and dhc >= 4.5:
            ok('라이브 다크 대비 기록(이번 달 빈 날 버튼·미래 칸·안내 문구) — 4.5:1 미만 0 · 달력 최소 %.2f · 안내 %.2f' % (dcc['min'], dhc))
        else:
            bad('라이브 다크 대비 이번 달 — %s / 달력 %s / 안내 %s' % (V10.fmt_fails(r), dcc, dhc))
        dkey = page.evaluate("() => { const b = document.querySelector('#month-mood-cal button.mood-cal__cell.is-empty'); return b ? b.getAttribute('data-key') : null; }")
        page.click('#month-mood-cal button[data-key="%s"]' % dkey)
        page.wait_for_timeout(440)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#modal-root'})
        if not r['textItems'] and not r['borderItems']:
            ok('라이브 다크 대비 빈 날에서 연 시트(기분과 한 줄 일기) — 4.5:1 미만 0')
        else:
            bad('라이브 다크 대비 빈 날 시트 — %s' % V10.fmt_fails(r))
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(300)
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(440)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        if not r['textItems'] and not r['borderItems']:
            ok('라이브 다크 대비 기록(지난달 빈 날 버튼·안내 문구) — 4.5:1 미만 0')
        else:
            bad('라이브 다크 대비 지난달 — %s' % V10.fmt_fails(r))
        page.evaluate("() => { ND.App.ui.moodMonth = null; ND.Storage.setFontPref('large'); const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); }")
        page.wait_for_timeout(420)
        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"records\"]').click()")
        page.wait_for_timeout(380)
        lt = page.evaluate(V9.TAP_PROBE_JS)
        lcc = V8.calendar_contrast(page.evaluate(V8.PROBE_JS))
        page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        page.wait_for_timeout(300)
        ltp = page.evaluate(V10.TOP_JS)
        if lt['minBtnW'] >= 44 and lcc and lcc['min'] >= 4.5 and abs(lt['hint']['fs'] - 11.8125) < 0.01 \
                and abs(ltp['scrollMarginTop'] - 94) < 0.1 and abs(ltp['sec']['top'] - 94) <= 2.5 and not ltp['overlap'] and ltp['gapH2'] >= 8:
            ok('라이브 390 라이트 글자 크게: 버튼 %.2fpx(≥44) · 달력 대비 최소 %.2f · 안내 %.2fpx · 상단 여백 scroll-margin 94px → 제목 여백 %.1fpx · 겹침 0'
               % (lt['minBtnW'], lcc['min'], lt['hint']['fs'], ltp['gapH2']))
        else:
            bad('라이브 390 라이트 글자 크게 이상: 버튼 %.2f / 대비 %s / 안내 %s / top %s' % (lt['minBtnW'], lcc, lt.get('hint'), ltp))
        page.evaluate("() => ND.Storage.setFontPref('normal')")

        if not errs and not page_errs and not [u for u in failed if 'favicon' not in u]:
            ok('라이브 390 콘솔·페이지·요청 오류 0')
        else:
            bad('라이브 390 오류: %s %s %s' % (errs[:2], page_errs[:2], failed[:2]))
        ctx.close()

        # 320 × 568 글자 크게 — 상단 여백 · 빈 날 버튼 · 레이아웃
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

        p2.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        p2.wait_for_timeout(280)
        probe('기록 · 이번 달 빈 날 버튼·미래 칸·안내 문구')
        t320 = p2.evaluate(V9.TAP_PROBE_JS)
        e320 = V8.verify_calendar(p2.evaluate(V8.PROBE_JS), sd2, 'live-320') + V9.verify_tap(t320, 'live-320', large=True)
        tp320 = p2.evaluate(V10.TOP_JS)
        if e320:
            fails.append('320 달력: %s' % e320[:3])
        if not (abs(tp320['scrollMarginTop'] - 94) < 0.1 and abs(tp320['sec']['top'] - 94) <= 2.5 and not tp320['overlap']
                and tp320['gapH2'] >= 8 and tp320['topbar']['h'] < tp320['scrollMarginTop'] and tp320['h2InView']
                and V10.parse_rgb(tp320['tbBg'])[3] == 1.0 and tp320['tbBgImg'] == 'none'):
            fails.append('320 상단 여백: %s' % {k: tp320[k] for k in ('scrollMarginTop', 'gapH2', 'gapSec', 'overlap', 'h2InView')})
        # 초점 가림 0
        p2.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
        p2.wait_for_timeout(240)
        p2.evaluate("() => { document.querySelector('#month-mood-cal button.mood-cal__cell').focus(); }")
        p2.wait_for_timeout(260)
        f320 = p2.evaluate(V10.FOCUS_JS)
        if not f320 or f320['obscured'] or f320['top'] < f320['tbBottom'] + 8:
            fails.append('320 초점 가림: %s' % f320)
        p2.evaluate("() => { if (document.activeElement && document.activeElement.blur) document.activeElement.blur(); document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        p2.wait_for_timeout(260)
        p2.screenshot(path=os.path.join(OUT, 'noah-daily-v1300-live-320.png'))
        p2.click('#month-mood-cal button.mood-cal__cell.is-empty')
        p2.wait_for_timeout(420)
        probe('빈 날 시트(320 글자 크게)', '#modal-root')
        p2.click('#modal-root [data-act="modal-close"]')
        p2.wait_for_timeout(320)
        p2.click('#month-mood-mini [data-act="mood-month-prev"]')
        p2.wait_for_timeout(440)
        probe('기록 · 지난달 빈 날 버튼 30칸·안내 문구')
        t320b = p2.evaluate(V9.TAP_PROBE_JS)
        e320b = V9.verify_tap(t320b, 'live-320-prev', large=True)
        if e320b:
            fails.append('320 지난달 달력: %s' % e320b[:3])
        p2.evaluate("() => ND.Storage.setFontPref('normal')")
        if not fails:
            ok('라이브 320×568 글자 크게: 상단 여백 scroll-margin 94px → 섹션 top %.1f · 상단 바 %.1fpx → 제목 여백 %.1fpx · 겹침 0 · 초점 가림 0 · '
               '빈 날 버튼 %.2fpx(카드 안 최대 %.1fpx < 44 — 물리 한계 기록) · 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0'
               % (tp320['sec']['top'], tp320['topbar']['h'], tp320['gapH2'], t320['minBtnW'], t320['calW'] / 7.0))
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
    print('1.30.0 라이브 검증 통과 (%d개)' % len(checks))
