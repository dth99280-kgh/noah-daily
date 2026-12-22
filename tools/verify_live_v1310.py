#!/usr/bin/env python3
"""NOAH Daily 1.31.0 라이브(GitHub Pages) 검증:
HTTP 200 (index·sw·js 7·css·dist·docs 1.31.0/1.30.0·자산 93) · sw 캐시 noah-daily-v1.31.0-1 · 앱 버전 1.31.0 ·
healthy: data.js(새 저장 필드 0) · logic.js(변경 0) · app.js(메모 분기·mood-cal__memo-dot·「메모 있음 · 기록 보기」·hasRec footer) ·
css(1.31.0 .mood-cal__memo-dot · 1.30.0/1.29.0 규칙 유지 · html[data-font="large"] 396줄) · docs 라이브 반영 · dist 반영 ·
실행(390×844): 이번 달 메모 점 12/14(5×5px·aria-hidden·대비 5.30:1·aria 「12월 14일 · 메모 있음 · 기록 보기」) · 빈 날(12/5) 점 없음 ·
빈 날 시트 「기록 삭제」 없음(닫기·저장 2버튼) → 기분 「좋음」 고르면 그 자리에서 「기록 삭제」 나타남 → 닫으면 달력 채운 버튼 →
다시 열기 「기록 삭제」 있음 → 삭제 확인 → 빈 날 복귀(점 없음·「기록 추가」) · 메모만 있는 날(12/14) 시트 「기록 삭제」 있음 ·
‹ 지난달 11/7 메모 점 · 다크 대비(점 6.87:1·달력·빈 날/메모 날 시트) · 글자 크게(메모 점·버튼 44.56px) · 390 콘솔 0 ·
320×568 글자 크게: 메모 점·빈 날/메모 날 시트 footer · 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 버튼 35.42px(물리 한계 기록) · 콘솔 0 ·
대표 스크린샷: downloads/art/noah-daily-v1310-live-{calendar,empty-modal,edit-modal}.png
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
          'docs/v1.31.0.md', 'docs/v1.30.0.md'] + \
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
        ok('HTTP 200: 셸·js 7·css·dist·docs 2개 + 자산 %d개 (캐릭터 5·방 9·가구 %d·착용 %d)'
           % (len(ASSETS) - 15, len(FURN_ARTS), len(WEAR_ARTS)))
    else:
        bad('HTTP 실패 %d: %s' % (len(bad_req), bad_req[:6]))

    _, sw = get('sw.js?v=1310')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.31.0-1' and './js/app.js' in sw and './js/logic.js' in sw and './css/style.css' in sw:
        ok('sw.js 라이브: 캐시 noah-daily-v1.31.0-1 · SHELL(app·logic·css) 포함')
    else:
        bad('sw.js 라이브 이상: %s' % (m.group(1) if m else '없음'))

    _, dj = get('js/data.js?v=1310')
    if ("version: '1.31.0'" in dj and 'schemaVersion: 2' in dj and "fontKey: 'noah-daily.font.v1'" in dj
            and not any(k in dj for k in ('memoDot', 'memoOnly', 'hideClear', 'emptySheet', 'moodCal'))):
        ok('data.js 라이브: 버전 1.31.0 · schemaVersion 2 · 새 저장 필드 없음')
    else:
        bad('data.js 라이브 이상')

    _, lj = get('js/logic.js?v=1310')
    if ('moodMonthCompare: function' in lj and 'moodMonthStats: function (state, year, month, untilDay)' in lj
            and 'moodMonthBounds: function' in lj and 'setMood: function' in lj and 'setNote: function' in lj
            and 'clearLog: function' in lj
            and not any(k in lj for k in ('memoDot', 'memo-dot', 'hideDiaryClear', 'emptySheet'))):
        ok('logic.js 라이브: 1.31.0 변경 0 (기존 기분·일기 함수 그대로)')
    else:
        bad('logic.js 라이브 내용 이상')

    _, aj = get('js/app.js?v=1310')
    if all(x in aj for x in ('function monthMoodCalendarHtml', 'id="month-mood-cal"',
                             'var memo = !mo && key <= today && rec && rec.note && String(rec.note).trim();',
                             "'is-empty is-memo'", '<span class="mood-cal__memo-dot" aria-hidden="true"></span>',
                             "'월 ' + day + '일 · ' + (memo ? '메모 있음 · 기록 보기' : '기록 추가')",
                             'var hasRec = !!(log && ((log.mood && ND.moodByValue(Number(log.mood))) || (log.note && String(log.note).trim())));',
                             "(hasRec ? '<button class=\"btn btn--danger-ghost\" type=\"button\" data-act=\"diary-clear\">기록 삭제</button>' : '') +",
                             'is-future" data-day="\' + day + \'" data-key="\' + key + \'" data-mood="" aria-hidden="true"',
                             '날짜를 누르면 그날 기록을 보거나 남길 수 있어요')):
        ok('app.js 라이브: 메모 분기·.mood-cal__memo-dot·is-memo·「메모 있음 · 기록 보기」 · modalDiary hasRec 「기록 삭제」 조건 표시')
    else:
        bad('app.js 라이브 내용 이상')

    _, cj = get('css/style.css?v=1310')
    n_large = sum(1 for ln in cj.split('\n') if ln.strip().startswith('html[data-font="large"]'))
    if ('1.31.0: 메모만 있는 날 작은 점 · 빈 날 시트 삭제 버튼 숨김' in cj
            and '.mood-cal__memo-dot { width: 5px; height: 5px; border-radius: 50%; background: var(--text-soft); }' in cj
            and '1.30.0: 빈 날 기록 추가 · 상단 바에 가리지 않는 스크롤 여백' in cj
            and '#month-mood-mini, button.mood-cal__cell { scroll-margin-top: 88px; }' in cj
            and 'button.mood-cal__cell:focus-visible { outline: 2.5px solid var(--brand-ink); outline-offset: 2px; border-radius: 10px; }' in cj
            and 'html[data-font="large"] .mood-cal__hint { font-size: 11.8125px; }' in cj
            and n_large == 396 and '1.28.0: 그 달의 기분 미니 달력' in cj and '1.27.0: 과거 달 하루 기록 타임라인' in cj):
        ok('style.css 라이브: 1.31.0 블록(.mood-cal__memo-dot 5×5px) · 1.30.0/1.29.0/1.28.0 규칙 유지 · html[data-font="large"] %d줄' % n_large)
    else:
        bad('style.css 라이브 내용 이상 (짝 %d줄)' % n_large)

    _, dd = get('docs/v1.31.0.md?v=1310')
    if all(x in dd for x in ('1.31.0', 'mood-cal__memo-dot', '메모 있음 · 기록 보기', 'diary-clear', 'hasRec',
                             'is-memo', '5.30', '6.87', 'schemaVersion 2', 'v1310test', '한계')):
        ok('docs/v1.31.0.md 라이브 반영')
    else:
        bad('docs/v1.31.0.md 라이브 내용 부족')
    _, d30 = get('docs/v1.30.0.md?v=1310')
    if '1.30.0' in d30 and '기록 추가' in d30 and 'is-future' in d30:
        ok('docs/v1.30.0.md 라이브 유지')
    else:
        bad('docs/v1.30.0.md 라이브 이상')

    _, dh = get('dist/noah-daily.html?v=1310')
    if ("version: '1.31.0'" in dh and 'mood-cal__memo-dot' in dh and "'메모 있음 · 기록 보기'" in dh
            and 'var hasRec =' in dh and 'is-future' in dh and 'scroll-margin-top: 88px' in dh):
        ok('dist 단일 파일 라이브 1.31.0 · 메모 점·삭제 숨김·1.30.0 규칙 포함')
    else:
        bad('dist 라이브 내용 이상')


def live_browser():
    print('· 2. 라이브 실행 — 메모 점·빈 날 삭제 숨김·다크 대비·390/320')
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
        ver = page.evaluate('() => ND.APP.version')
        cur, pm = sd['cur'], sd['pm']
        k14, k5 = cur + '-14', cur + '-05'
        a0 = page.evaluate(V11.CELL_JS)
        c14, c5 = V11.cell_by_key(a0, k14), V11.cell_by_key(a0, k5)
        r0 = page.evaluate(V8.PROBE_JS)
        t0 = page.evaluate(V9.TAP_PROBE_JS)
        e0 = V8.verify_calendar(r0, sd, 'live-cur') + V9.verify_tap(t0, 'live-cur')
        dc0 = V11.dot_contrast(c14) if c14 and c14['dot'] else None
        if (ver == '1.31.0' and not e0 and c14 and V11.dot_shape_ok(c14) and c14['aria'] == '12월 14일 · 메모 있음 · 기록 보기'
                and c5 and not c5['dot'] and c5['aria'] == '12월 5일 · 기록 추가'
                and dc0 is not None and dc0 >= 4.5 and t0['minBtnW'] >= 44 and t0['minBtnH'] >= 44):
            ok('라이브 이번 달: 버전 1.31.0 · 12/14 메모 점 %.0f×%.0fpx·aria-hidden·칸 안·겹침 0 · 대비 %.2f:1 · 「%s」 · '
               '12/5 빈 날 점 없음「기록 추가」 · 버튼 최소 %.2f×%.2fpx(≥44)'
               % (c14['dotW'], c14['dotH'], dc0, c14['aria'], t0['minBtnW'], t0['minBtnH']))
        else:
            bad('라이브 이번 달 이상: ver %s / e0 %s / c14 %s / c5 %s / dc %s' % (ver, e0[:3], c14, c5, dc0))
        page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        page.wait_for_timeout(320)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1310-live-calendar.png'))

        # 빈 날(12/5) 시트: 「기록 삭제」 숨김
        page.click('#month-mood-cal button[data-key="%s"]' % k5)
        page.wait_for_timeout(460)
        m0 = page.evaluate(V9.MODAL_JS)
        rel0 = page.evaluate('(k) => ND.Logic.relativeDay(k)', k5)
        me0 = V9.check_modal(m0, k5, '', '', rel0, 'live-empty')
        sh0 = page.evaluate(V11.SHEET_JS)
        if not me0 and not sh0['hasDel'] and sh0['acts'] == ['modal-close', 'diary-save'] and not sh0['modalHasDelText']:
            ok('라이브 빈 날(%s) 시트: 「기록 삭제」 없음 · 버튼 [닫기, 저장] 2개 · 시트 글자에 \'기록 삭제\' 없음' % k5)
        else:
            bad('라이브 빈 날 시트 이상: %s / %s' % (me0, sh0))
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1310-live-empty-modal.png'))

        # 기분 「좋음」 선택 → 그 자리에서 「기록 삭제」 나타남 → 닫기 → 달력 채운 버튼
        page.click('#modal-root .mood-btn[data-value="4"]')
        page.wait_for_timeout(340)
        sh1 = page.evaluate(V11.SHEET_JS)
        if sh1['hasDel'] and sh1['acts'] == ['diary-clear', 'modal-close', 'diary-save']:
            ok('라이브 빈 날 시트에서 기분 「좋음」 고름 → 그 자리에서 「기록 삭제」 나타남 (버튼 3개)')
        else:
            bad('라이브 기분 선택 뒤 삭제 버튼 이상: %s' % sh1)
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(360)
        a1 = page.evaluate(V11.CELL_JS)
        c5b = V11.cell_by_key(a1, k5)
        if c5b and c5b['filled'] and not c5b['dot'] and c5b['aria'] == '12월 5일 · 좋음 · 기록 보기':
            ok('라이브 시트 닫기 → 달력 %s 칸 채운 버튼 「%s」 · data-total %s' % (k5, c5b['aria'], a1['total']))
        else:
            bad('라이브 기분 저장 뒤 달력 이상: %s' % c5b)
        page.click('#month-mood-cal button[data-key="%s"]' % k5)
        page.wait_for_timeout(420)
        sh2 = page.evaluate(V11.SHEET_JS)
        page.click('#modal-root [data-act="diary-clear"]')
        page.wait_for_timeout(340)
        sc = page.evaluate(V11.SHEET_JS)
        page.click('#modal-root [data-act="confirm-ok"]')
        page.wait_for_timeout(540)
        del5 = page.evaluate("""(k) => { const log = ND.App.getState().logs[k] || null; const b = document.querySelector('#month-mood-cal button[data-key="' + k + '"]');
          const ts = document.querySelectorAll('.toast__text'); const t = ts[ts.length - 1];
          return {log: log, modal: !!document.querySelector('#modal-root .modal'), toast: t ? t.textContent : null,
            aria: b ? b.getAttribute('aria-label') : null, dot: !!(b && b.querySelector('.mood-cal__memo-dot'))}; }""", k5)
        if sh2['hasDel'] and sc['confirm']['open'] and sc['confirm']['title'] == '이 날의 기록을 지울까요?' \
                and del5['log'] is None and not del5['modal'] and del5['toast'] == '기록을 지웠어요' \
                and del5['aria'] == '12월 5일 · 기록 추가' and not del5['dot']:
            ok('라이브 다시 열기 → 기분 4·「기록 삭제」 있음 → 삭제 확인 → 기록 지움·토스트 「기록을 지웠어요」 · 달력 「기록 추가」·점 없음')
        else:
            bad('라이브 삭제 흐름 이상: sh2 %s / sc %s / del %s' % (sh2.get('hasDel'), sc.get('confirm'), del5))
        page.click('#month-mood-cal button[data-key="%s"]' % k5)
        page.wait_for_timeout(400)
        sh3 = page.evaluate(V11.SHEET_JS)
        if not sh3['hasDel']:
            ok('라이브 지운 뒤 빈 날 다시 열기 → 「기록 삭제」 숨김')
        else:
            bad('라이브 지운 뒤 시트 이상: %s' % sh3)
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(2400)

        # 메모만 있는 날(12/14) 시트: 「기록 삭제」 표시
        page.click('#month-mood-cal button[data-key="%s"]' % k14)
        page.wait_for_timeout(440)
        m14 = page.evaluate(V9.MODAL_JS)
        rel14 = page.evaluate('(k) => ND.Logic.relativeDay(k)', k14)
        me14 = V9.check_modal(m14, k14, '', '일기만 있는 날', rel14, 'live-memo')
        sh14 = page.evaluate(V11.SHEET_JS)
        if not me14 and sh14['hasDel'] and sh14['delTxt'] == '기록 삭제' and sh14['acts'] == ['diary-clear', 'modal-close', 'diary-save']:
            ok('라이브 메모만 있는 날(%s) 시트: 메모 「일기만 있는 날」·기분 선택 없음·「기록 삭제」 있음 (수정 모드)' % k14)
        else:
            bad('라이브 메모만 있는 날 시트 이상: %s / %s' % (me14, sh14))
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1310-live-edit-modal.png'))
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(320)

        # ‹ 지난달: 11/7 메모 점 · 「이번 달 보기」 복귀
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(480)
        a2 = page.evaluate(V11.CELL_JS)
        p7 = V11.cell_by_key(a2, pm + '-07')
        t1 = page.evaluate(V9.TAP_PROBE_JS)
        e1 = V8.verify_calendar(page.evaluate(V8.PROBE_JS), sd, 'live-prev') + V9.verify_tap(t1, 'live-prev')
        if not e1 and p7 and V11.dot_shape_ok(p7) and p7['aria'] == '11월 7일 · 메모 있음 · 기록 보기' and V11.dot_contrast(p7) >= 4.5:
            ok('라이브 ‹ 지난달(%s): 11/7 메모 점·「%s」·대비 %.2f:1 · 30칸 달력 기대 일치'
               % (pm[:4] + '년 ' + str(int(pm[5:7])) + '월', p7['aria'], V11.dot_contrast(p7)))
        else:
            bad('라이브 지난달 이상: e1 %s / p7 %s' % (e1[:3], p7))
        page.click('#month-mood-mini [data-act="mood-month-current"]')
        page.wait_for_timeout(460)
        t2 = page.evaluate(V9.TAP_PROBE_JS)
        if t2['month'] == cur and not V9.verify_tap(t2, 'live-back'):
            ok('라이브 「이번 달 보기」: 이번 달 달력 복귀 · 오늘 aria-current 1개')
        else:
            bad('라이브 이번 달 복귀 이상: %s' % V9.verify_tap(t2, 'live-back')[:3])

        # 다크 대비: 이번 달(메모 점)·빈 날 시트·메모 날 시트·지난달·글자 크게
        page.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'dark'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        page.wait_for_timeout(480)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        a3 = page.evaluate(V11.CELL_JS)
        c14d = V11.cell_by_key(a3, k14)
        dcd = V11.dot_contrast(c14d) if c14d and c14d['dot'] else None
        dcc = V8.calendar_contrast(page.evaluate(V8.PROBE_JS))
        dhc = V9.hint_contrast(page.evaluate(V9.TAP_PROBE_JS))
        if not r['textItems'] and not r['borderItems'] and dcd is not None and dcd >= 4.5 and dcc['min'] >= 4.5 and dhc and dhc >= 4.5:
            ok('라이브 다크 대비 기록(이번 달 메모 점 %.2f:1 · 달력 최소 %.2f · 안내 %.2f) — 4.5:1 미만 0' % (dcd, dcc['min'], dhc))
        else:
            bad('라이브 다크 대비 이번 달 — %s / 점 %s / 달력 %s / 안내 %s' % (V11.fmt_fails(r), dcd, dcc, dhc))
        page.click('#month-mood-cal button[data-key="%s"]' % k5)
        page.wait_for_timeout(440)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#modal-root'})
        shd0 = page.evaluate(V11.SHEET_JS)
        if not r['textItems'] and not r['borderItems'] and not shd0['hasDel']:
            ok('라이브 다크 대비 빈 날 시트(「기록 삭제」 숨김) — 4.5:1 미만 0')
        else:
            bad('라이브 다크 대비 빈 날 시트 — %s / %s' % (V11.fmt_fails(r), shd0.get('hasDel')))
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(300)
        page.click('#month-mood-cal button[data-key="%s"]' % k14)
        page.wait_for_timeout(440)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#modal-root'})
        shd1 = page.evaluate(V11.SHEET_JS)
        if not r['textItems'] and not r['borderItems'] and shd1['hasDel']:
            ok('라이브 다크 대비 메모만 있는 날 시트(「기록 삭제」 표시) — 4.5:1 미만 0')
        else:
            bad('라이브 다크 대비 메모 날 시트 — %s / %s' % (V11.fmt_fails(r), shd1.get('hasDel')))
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(300)
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(440)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        if not r['textItems'] and not r['borderItems']:
            ok('라이브 다크 대비 기록(지난달 메모 점·빈 날·안내 문구) — 4.5:1 미만 0')
        else:
            bad('라이브 다크 대비 지난달 — %s' % V11.fmt_fails(r))

        # 390 글자 크게 (라이트)
        page.evaluate("() => { ND.App.ui.moodMonth = null; ND.Storage.setFontPref('large'); const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); }")
        page.wait_for_timeout(420)
        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"records\"]').click()")
        page.wait_for_timeout(380)
        lt = page.evaluate(V9.TAP_PROBE_JS)
        lcc = V8.calendar_contrast(page.evaluate(V8.PROBE_JS))
        la = page.evaluate(V11.CELL_JS)
        lc14 = V11.cell_by_key(la, k14)
        if lt['minBtnW'] >= 44 and lcc and lcc['min'] >= 4.5 and abs(lt['hint']['fs'] - 11.8125) < 0.01 \
                and lc14 and V11.dot_shape_ok(lc14):
            ok('라이브 390 라이트 글자 크게: 메모 점 5×5px·칸 안·겹침 0 · 버튼 %.2fpx(≥44) · 달력 대비 최소 %.2f · 안내 %.2fpx'
               % (lt['minBtnW'], lcc['min'], lt['hint']['fs']))
        else:
            bad('라이브 390 라이트 글자 크게 이상: 버튼 %.2f / 대비 %s / 안내 %s / 점 %s' % (lt['minBtnW'], lcc, lt.get('hint'), lc14))
        page.evaluate("() => ND.Storage.setFontPref('normal')")

        if not errs and not page_errs and not [u for u in failed if 'favicon' not in u]:
            ok('라이브 390 콘솔·페이지·요청 오류 0')
        else:
            bad('라이브 390 오류: %s %s %s' % (errs[:2], page_errs[:2], failed[:2]))
        ctx.close()

        # 320 × 568 글자 크게 — 메모 점·시트 footer·레이아웃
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
        k14b, k5b = cur2 + '-14', cur2 + '-05'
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
        probe('기록 · 이번 달 메모 점·빈 날 버튼·미래 칸·안내 문구')
        t320 = p2.evaluate(V9.TAP_PROBE_JS)
        e320 = V8.verify_calendar(p2.evaluate(V8.PROBE_JS), sd2, 'live-320') + V9.verify_tap(t320, 'live-320', large=True)
        a320 = p2.evaluate(V11.CELL_JS)
        c320 = V11.cell_by_key(a320, k14b)
        if e320:
            fails.append('320 달력: %s' % e320[:3])
        if not (c320 and V11.dot_shape_ok(c320)):
            fails.append('320 메모 점 기하 이상: %s' % c320)
        p2.click('#month-mood-cal button[data-key="%s"]' % k5b)
        p2.wait_for_timeout(420)
        sh320 = p2.evaluate(V11.SHEET_JS)
        probe('빈 날 시트(삭제 숨김 · 320 글자 크게)', '#modal-root')
        if sh320['hasDel'] or sh320['acts'] != ['modal-close', 'diary-save'] or sh320['footOverflow'] or sh320['modalOverflow']:
            fails.append('320 빈 날 시트 footer 이상: %s' % sh320)
        p2.click('#modal-root [data-act="modal-close"]')
        p2.wait_for_timeout(320)
        p2.click('#month-mood-cal button[data-key="%s"]' % k14b)
        p2.wait_for_timeout(420)
        sh321 = p2.evaluate(V11.SHEET_JS)
        probe('메모 날 시트(삭제 표시 · 320 글자 크게)', '#modal-root')
        if not sh321['hasDel'] or sh321['acts'] != ['diary-clear', 'modal-close', 'diary-save'] or sh321['footOverflow'] or sh321['modalOverflow']:
            fails.append('320 메모 날 시트 footer 이상: %s' % sh321)
        p2.click('#modal-root [data-act="modal-close"]')
        p2.wait_for_timeout(320)
        p2.click('#month-mood-mini [data-act="mood-month-prev"]')
        p2.wait_for_timeout(440)
        probe('기록 · 지난달 메모 점·빈 날 버튼 30칸·안내 문구')
        e320b = V9.verify_tap(p2.evaluate(V9.TAP_PROBE_JS), 'live-320-prev', large=True)
        if e320b:
            fails.append('320 지난달 달력: %s' % e320b[:3])
        p2.evaluate("() => ND.Storage.setFontPref('normal')")
        if not fails:
            ok('라이브 320×568 글자 크게: 메모 점 5×5px 칸 안·겹침 0 · 빈 날/메모 날 시트 footer 넘침 0 · 버튼 %.2fpx(카드 안 최대 %.1fpx < 44 — 물리 한계 기록) · '
               '넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0' % (t320['minBtnW'], t320['calW'] / 7.0))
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
    print('1.31.0 라이브 검증 통과 (%d개)' % len(checks))
