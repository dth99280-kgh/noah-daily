#!/usr/bin/env python3
"""NOAH Daily 1.29.0 라이브(GitHub Pages) 검증:
HTTP 200 (index·sw·js 7·css·dist·docs 1.29.0/레퍼런스·치비 자산 5+9+40+39) · sw 캐시 noah-daily-v1.29.0-1 · 앱 버전 1.29.0 ·
healthy: data.js · logic.js(변경 0) · app.js(monthMoodCalendarHtml 버튼 · role=group · aria-label 「… · 기록 보기」 · aria-current · mood-cal__hint) ·
css(1.29.0 블록·html[data-font="large"] 395줄·1.28.0 규칙 유지) · docs 2개 라이브 반영 · dist 반영 ·
실행: 이번 달 기분 달력 기록 있는 날 버튼 7개(최소 44.56px≥44) · aria-label·aria-current · 빈 날 span(버튼 아님) ·
탭 → 「기분과 한 줄 일기」 시트(날짜 relativeDay·기분·메모 일치) → 닫기 → ‹ 지난달 버튼 탭 → 지난달 시트 → 「이번 달 보기」 ·
다크 대비 0(연 시트 포함) · 320 글자 크게 넘침 0·고아 줄 0·버튼 35.42px(물리 한계 기록) · 콘솔·페이지·요청 오류 0 ·
대표 스크린샷: downloads/art/noah-daily-v1290-live-{calendar,modal,320}.png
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
import v1290test as V9  # noqa: E402  (달력 버튼·시트 화면 JS·대조 함수 재사용)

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
          'docs/v1.29.0.md', 'docs/v1.29.0-references.md'] + \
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

    _, sw = get('sw.js?v=1290')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.29.0-1' and './js/app.js' in sw and './js/logic.js' in sw and './css/style.css' in sw:
        ok('sw.js 라이브: 캐시 noah-daily-v1.29.0-1 · SHELL(app·logic·css) 포함')
    else:
        bad('sw.js 라이브 이상: %s' % (m.group(1) if m else '없음'))

    _, dj = get('js/data.js?v=1290')
    if ("version: '1.29.0'" in dj and 'schemaVersion: 2' in dj and "fontKey: 'noah-daily.font.v1'" in dj
            and 'moodCal' not in dj):
        ok('data.js 라이브: 버전 1.29.0 · schemaVersion 2 · 새 저장 필드 없음')
    else:
        bad('data.js 라이브 이상')

    _, lj = get('js/logic.js?v=1290')
    if ('moodMonthCompare: function' in lj and 'moodMonthStats: function (state, year, month, untilDay)' in lj
            and 'moodMonthBounds: function' in lj and 'moodCal' not in lj):
        ok('logic.js 라이브: 1.29.0 변경 0 (기존 기분 함수 그대로)')
    else:
        bad('logic.js 라이브 내용 이상')

    _, aj = get('js/app.js?v=1290')
    if all(x in aj for x in ('function monthMoodCalendarHtml', 'id="month-mood-cal"', 'role="group"',
                             "' · 기록 보기'", 'aria-current="date"', 'data-act="diary-open" data-key="\' + key + \'" data-day="\' + day + \'" data-mood="\' + mo.value + \'"',
                             'class="mood-cal__hint"', '기록이 있는 날을 누르면 그날 기록이 열려요',
                             'data-act="mood-month-prev"', 'data-act="records-recent"')):
        ok('app.js 라이브: 달력 기록 있는 날 <button data-act=diary-open> · aria-label 「… · 기록 보기」 · 오늘 aria-current · role=group · 안내 문구')
    else:
        bad('app.js 라이브 내용 이상')

    _, cj = get('css/style.css?v=1290')
    n_large = sum(1 for ln in cj.split('\n') if ln.strip().startswith('html[data-font="large"]'))
    if ('1.29.0: 기분 달력 날짜 칸 누르기 — 기록 있는 날 버튼 · 터치 영역 키우기' in cj
            and '.mood-cal { gap: 3px; padding: 8px 2px 6px; }' in cj
            and '.mood-cal__dows, .mood-cal__grid { gap: 2px; }' in cj
            and 'button.mood-cal__cell { appearance: none;' in cj
            and 'button.mood-cal__cell:focus-visible { outline: 2.5px solid var(--brand-ink); outline-offset: 2px; border-radius: 10px; }' in cj
            and '.mood-cal__hint { display: block; text-align: center; font-size: 10.5px;' in cj
            and 'html[data-font="large"] .mood-cal__hint { font-size: 11.8125px; }' in cj
            and '.mood-cal { display: grid; gap: 4px; padding: 10px 8px 8px; border-radius: 12px; background: var(--surface-2); }' in cj
            and n_large == 395 and '1.28.0: 그 달의 기분 미니 달력' in cj and '1.27.0: 과거 달 하루 기록 타임라인' in cj
            and '1.24.0: 글자 크기 선택' in cj):
        ok('style.css 라이브: 1.29.0 블록(여백·간격·버튼 리셋·:focus-visible·안내 문구) · 글자 크게 짝 395줄 · 1.28.0 규칙 유지 · 1.27.0/1.24.0 유지')
    else:
        bad('style.css 라이브 내용 이상 (짝 %d줄)' % n_large)

    _, dd = get('docs/v1.29.0.md?v=1290')
    if all(x in dd for x in ('기분 달력', '기록 보기', 'aria-label', 'role="group"', 'aria-current', 'diary-open',
                             '44px', '320', 'monthMoodCalendarHtml', 'schemaVersion 2', 'v1290test', '한계')):
        ok('docs/v1.29.0.md 라이브 반영')
    else:
        bad('docs/v1.29.0.md 라이브 내용 부족')
    _, dr = get('docs/v1.29.0-references.md?v=1290')
    if '레퍼런스' in dr and 'Moodistory' in dr and 'MoodPixel' in dr and 'Daylio' in dr and 'W3C' in dr and 'eBay' in dr:
        ok('docs/v1.29.0-references.md 라이브 반영 (Moodistory·MoodPixel·Daylio·W3C 2.5.5·Apple·Android·eBay Evo·24 Accessibility)')
    else:
        bad('docs/v1.29.0-references.md 라이브 내용 부족')

    _, dh = get('dist/noah-daily.html?v=1290')
    if ("version: '1.29.0'" in dh and 'month-mood-cal' in dh and 'mood-cal__hint' in dh and 'role="group"' in dh
            and 'button.mood-cal__cell' in dh and "' · 기록 보기'" in dh and 'aria-current="date"' in dh
            and '1.28.0: 그 달의 기분 미니 달력' in dh and '1.27.0: 과거 달 하루 기록 타임라인' in dh):
        ok('dist 단일 파일 라이브 1.29.0 · 달력 버튼·안내 문구·1.28.0 규칙 포함')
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
    print('· 2. 라이브 실행 — 달력 버튼 · 탭 → 그날 시트 · ‹ 지난달 · 다크 대비 · 320 레이아웃')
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
        e0 = V8.verify_calendar(r0, sd, 'live-cur') + V9.verify_tap(t0, 'live-cur')
        a0, s0 = V8.verify_avg(r0, 'live-cur')
        cc0 = V8.calendar_contrast(r0)
        if ver == '1.29.0' and not e0 and not a0 and t0['month'] == sd['cur'] and t0['minBtnW'] >= 44 \
                and t0['minBtnH'] >= 44 and cc0['min'] >= 4.5:
            ok('라이브 이번 달: 버전 1.29.0 · 달력 %d칸 · 버튼 %d개 · 최소 %.2f×%.2fpx(≥44) · role=group · 오늘 aria-current · aria 「%s」'
               % (t0['n'], t0['btnN'], t0['minBtnW'], t0['minBtnH'], r0['cal']['aria']))
            ok('라이브 이번 달 안내 문구 「%s」 · 대비 %.2f · 기존 평균 기분 줄 「%s」 그대로'
               % (t0['hint']['txt'], V9.hint_contrast(t0), s0))
        else:
            bad('라이브 이번 달 이상: ver %s / e0 %s / a0 %s / btn %.2f' % (ver, e0[:3], a0, t0.get('minBtnW', 0)))
        page.evaluate("() => { const el = document.getElementById('month-mood-mini'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 70); }")
        page.wait_for_timeout(320)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1290-live-calendar.png'))

        # 탭 → 그날 시트
        cells = page.evaluate("""() => Array.from(document.querySelectorAll('#month-mood-cal button.mood-cal__cell')).map(b => ({
          key: b.getAttribute('data-key'), mood: b.getAttribute('data-mood'),
          note: ((ND.App.getState().logs[b.getAttribute('data-key')] || {}).note) || '', aria: b.getAttribute('aria-label') }))""")
        note_cell = next((c for c in cells if c['note']), cells[0])
        page.click('#month-mood-cal button[data-key="%s"]' % note_cell['key'])
        page.wait_for_timeout(460)
        m0 = page.evaluate(V9.MODAL_JS)
        rel0 = page.evaluate('(k) => ND.Logic.relativeDay(k)', note_cell['key'])
        me0 = V9.check_modal(m0, note_cell['key'], note_cell['mood'], note_cell['note'], rel0, 'live-tap')
        if not me0:
            ok('라이브 탭 → 「%s」 시트: %s · %s · 기분 %s · 메모 「%s」 (버튼 aria 「%s」)'
               % (m0['title'], note_cell['key'], rel0, m0['activeValue'], m0['note'], note_cell['aria']))
        else:
            bad('라이브 탭 시트 이상: %s' % me0)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1290-live-modal.png'))
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(320)
        closed = page.evaluate("() => ({modal: !!document.querySelector('#modal-root .modal'), tab: ND.App.ui.tab, cal: !!document.querySelector('#month-mood-cal')})")
        if not closed['modal'] and closed['tab'] == 'records' and closed['cal']:
            ok('라이브 시트 닫기 → 기록 탭·달력 유지')
        else:
            bad('라이브 시트 닫기 이상: %s' % closed)

        # ‹ 지난달: 달력 그 달로 · 버튼 탭 → 그 달 날짜 시트
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(480)
        t1 = page.evaluate(V9.TAP_PROBE_JS)
        e1 = V8.verify_calendar(page.evaluate(V8.PROBE_JS), sd, 'live-prev') + V9.verify_tap(t1, 'live-prev')
        pm_cells = page.evaluate("""() => Array.from(document.querySelectorAll('#month-mood-cal button.mood-cal__cell')).map(b => ({
          key: b.getAttribute('data-key'), mood: b.getAttribute('data-mood'),
          note: ((ND.App.getState().logs[b.getAttribute('data-key')] || {}).note) || '', aria: b.getAttribute('aria-label') }))""")
        pm_lbl = sd['pm'][:4] + '년 ' + str(int(sd['pm'][5:7])) + '월'
        if not e1 and t1['month'] == sd['pm'] and pm_cells and all(c['key'].startswith(sd['pm'] + '-') for c in pm_cells) \
                and all(c['aria'].startswith(str(int(sd['pm'][5:7])) + '월 ') for c in pm_cells) \
                and all(c['ariaCurrent'] is None for c in t1['info']):
            ok('라이브 ‹ 지난달(%s): 버튼 %d개 그 달 날짜 · aria 「%s」 · aria-current 0'
               % (pm_lbl, len(pm_cells), pm_cells[0]['aria']))
        else:
            bad('라이브 지난달 달력 이상: %s / month %s' % (e1[:3], t1.get('month')))
        pm_note = next((c for c in pm_cells if c['note']), pm_cells[0])
        page.click('#month-mood-cal button[data-key="%s"]' % pm_note['key'])
        page.wait_for_timeout(460)
        mp = page.evaluate(V9.MODAL_JS)
        relp = page.evaluate('(k) => ND.Logic.relativeDay(k)', pm_note['key'])
        mep = V9.check_modal(mp, pm_note['key'], pm_note['mood'], pm_note['note'], relp, 'live-prev-tap')
        if not mep:
            ok('라이브 지난달 칸 탭 → 그 달 날짜 시트: %s · 기분 %s · 메모 「%s」' % (mp['sub'], mp['activeValue'], mp['note']))
        else:
            bad('라이브 지난달 시트 이상: %s' % mep)
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(300)
        page.click('#month-mood-mini [data-act="mood-month-current"]')
        page.wait_for_timeout(460)
        t2 = page.evaluate(V9.TAP_PROBE_JS)
        if t2['month'] == sd['cur'] and not V9.verify_tap(t2, 'live-back'):
            ok('라이브 「이번 달 보기」: 이번 달 버튼 달력 복귀 · 오늘 aria-current 1개')
        else:
            bad('라이브 이번 달 복귀 이상: %s' % V9.verify_tap(t2, 'live-back')[:3])

        # 다크 대비 (이번 달 · 연 시트 · 지난달 · 글자 크게)
        page.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'dark'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        page.wait_for_timeout(480)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        dt = page.evaluate(V9.TAP_PROBE_JS)
        dcc = V8.calendar_contrast(page.evaluate(V8.PROBE_JS))
        dhc = V9.hint_contrast(dt)
        if not r['textItems'] and not r['borderItems'] and dcc['min'] >= 4.5 and dhc and dhc >= 4.5:
            ok('라이브 다크 대비 기록(이번 달 달력 버튼·안내 문구) — 4.5:1 미만 0 · 달력 최소 %.2f · 안내 %.2f' % (dcc['min'], dhc))
        else:
            bad('라이브 다크 대비 이번 달 — %s / 달력 %s / 안내 %s' % (_fmt_fails(r), dcc, dhc))
        dkey = page.evaluate("() => { const b = document.querySelector('#month-mood-cal button.mood-cal__cell'); return b ? b.getAttribute('data-key') : null; }")
        page.click('#month-mood-cal button[data-key="%s"]' % dkey)
        page.wait_for_timeout(440)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#modal-root'})
        if not r['textItems'] and not r['borderItems']:
            ok('라이브 다크 대비 연 시트(기분과 한 줄 일기 · 달력에서 열기) — 4.5:1 미만 0')
        else:
            bad('라이브 다크 대비 시트 — %s' % _fmt_fails(r))
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(300)
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(440)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        if not r['textItems'] and not r['borderItems']:
            ok('라이브 다크 대비 기록(지난달 달력 버튼·안내 문구) — 4.5:1 미만 0')
        else:
            bad('라이브 다크 대비 지난달 — %s' % _fmt_fails(r))
        page.evaluate("() => { ND.App.ui.moodMonth = null; ND.Storage.setFontPref('large'); const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); }")
        page.wait_for_timeout(420)
        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"records\"]').click()")
        page.wait_for_timeout(380)
        lt = page.evaluate(V9.TAP_PROBE_JS)
        lcc = V8.calendar_contrast(page.evaluate(V8.PROBE_JS))
        if lt['minBtnW'] >= 44 and lcc and lcc['min'] >= 4.5 and abs(lt['hint']['fs'] - 11.8125) < 0.01:
            ok('라이브 라이트 글자 크게: 버튼 %.2fpx(≥44 유지) · 달력 대비 최소 %.2f · 안내 %.2fpx'
               % (lt['minBtnW'], lcc['min'], lt['hint']['fs']))
        else:
            bad('라이브 라이트 글자 크게 이상: 버튼 %.2f / 대비 %s / 안내 %s' % (lt['minBtnW'], lcc, lt.get('hint')))
        page.evaluate("() => ND.Storage.setFontPref('normal')")

        if not errs and not page_errs and not [u for u in failed if 'favicon' not in u]:
            ok('라이브 390 콘솔·페이지·요청 오류 0')
        else:
            bad('라이브 390 오류: %s %s %s' % (errs[:2], page_errs[:2], failed[:2]))
        ctx.close()

        # 320 × 568 글자 크게 — 달력 버튼·레이아웃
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
        probe('기록 · 이번 달 달력 버튼·안내 문구')
        t320 = p2.evaluate(V9.TAP_PROBE_JS)
        e320 = V8.verify_calendar(p2.evaluate(V8.PROBE_JS), sd2, 'live-320') + V9.verify_tap(t320, 'live-320', large=True)
        if e320:
            fails.append('320 달력: %s' % e320[:3])
        p2.screenshot(path=os.path.join(OUT, 'noah-daily-v1290-live-320.png'))
        p2.click('#month-mood-mini [data-act="mood-month-prev"]')
        p2.wait_for_timeout(440)
        probe('기록 · 지난달 달력 버튼·안내 문구')
        t320b = p2.evaluate(V9.TAP_PROBE_JS)
        e320b = V9.verify_tap(t320b, 'live-320-prev', large=True)
        if e320b:
            fails.append('320 지난달 달력: %s' % e320b[:3])
        p2.evaluate("() => ND.Storage.setFontPref('normal')")
        if not fails:
            ok('라이브 320×568 글자 크게: 이번 달·지난달 달력 버튼 %.2fpx(카드 안 최대 %.1fpx < 44 — 물리 한계 기록) · 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 칸 겹침 0'
               % (t320['minBtnW'], t320['calW'] / 7.0))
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
    print('1.29.0 라이브 검증 통과 (%d개)' % len(checks))
