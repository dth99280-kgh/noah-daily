#!/usr/bin/env python3
"""NOAH Daily 1.25.0 라이브(GitHub Pages) 검증:
HTTP 200 (index·sw·js 7·css·dist·docs 1.25.0/레퍼런스·치비 자산 5+9+40+39) · sw 캐시 noah-daily-v1.25.0-1 · 앱 버전 1.25.0 ·
healthy: data.js · logic.js(focusRangeStats·moodRangeStats·searchRecords opts.mood) · app.js(mood-filter·month-mood-mini·focus-30) ·
css(1.25.0 블록·html[data-font="large"] 짝 385줄+보정 3줄) · docs 2개 라이브 반영 · dist 반영 ·
실행: 기록 기분 필터 칩(전체+5종)·결과 개수·월별 기분 요약(색 분포 막대)·검색어+기분 조합·조합 빈 상태/필터 지우기 ·
통계 집중 최근 30일 합계·카테고리 분포(일반 집중)·가장 집중한 요일 · 다크 대비 0 · 320 글자 크게 넘침 0·고아 줄 0 · 콘솔·페이지·요청 오류 0 ·
대표 스크린샷: downloads/art/noah-daily-v1250-live-{records-mood,month-mood,focus-30}.png (+ records-mood-320.png)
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
import v1250test as V5  # noqa: E402  (시드·화면 JS 재사용)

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
          'docs/v1.25.0.md', 'docs/v1.25.0-references.md'] + \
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

    _, sw = get('sw.js?v=1250')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.25.0-1' and './js/app.js' in sw and './js/logic.js' in sw and './css/style.css' in sw:
        ok('sw.js 라이브: 캐시 noah-daily-v1.25.0-1 · SHELL(app·logic·css) 포함')
    else:
        bad('sw.js 라이브 이상: %s' % (m.group(1) if m else '없음'))

    _, dj = get('js/data.js?v=1250')
    if ("version: '1.25.0'" in dj and 'schemaVersion: 2' in dj and "fontKey: 'noah-daily.font.v1'" in dj
            and 'moodFilter' not in dj):
        ok('data.js 라이브: 버전 1.25.0 · schemaVersion 2 · 새 저장 필드 없음')
    else:
        bad('data.js 라이브 이상')

    _, lj = get('js/logic.js?v=1250')
    if ('focusRangeStats: function' in lj and 'moodRangeStats: function' in lj and 'opts.mood' in lj
            and "catLabel = '일반 집중'" in lj and 'moodMonthStats: function' in lj):
        ok('logic.js 라이브: focusRangeStats · moodRangeStats · searchRecords opts.mood · 일반 집중')
    else:
        bad('logic.js 라이브 내용 이상')

    _, aj = get('js/app.js?v=1250')
    if all(x in aj for x in ('id="mood-filter-row"', "data-act=\"mood-filter\"", 'id="record-result"', 'id="record-empty"',
                             'id="month-mood-mini"', 'function focusRange30Html', 'id="focus-30"', 'id="focus-30-cats"',
                             'id="focus-30-best"', 'search-mood')):
        ok('app.js 라이브: 기분 필터 칩·결과 개수·빈 상태·검색 조합·월별 기분 요약·집중 최근 30일')
    else:
        bad('app.js 라이브 내용 이상')

    _, cj = get('css/style.css?v=1250')
    n_large = sum(1 for ln in cj.split('\n') if ln.strip().startswith('html[data-font="large"]'))
    if ('1.25.0: 기록 탭 기분 필터' in cj and '.month-mood__seg' in cj and '.focus-30 {' in cj
            and 'html[data-font="large"] .focus-30__total { font-size: 22.5px; }' in cj
            and 'html[data-font="large"] .month-mood__value { font-size: 15.75px; }' in cj
            and n_large == 388 and '1.24.0: 글자 크기 선택' in cj
            and '--text-mute: #B2A097;' in cj and '--text-mute: #9E8D82;' in cj):
        ok('style.css 라이브: 1.25.0 블록 · 글자 크게 짝 385줄+보정 3줄(%d줄) · 1.24.0/1.23.0 유지' % n_large)
    else:
        bad('style.css 라이브 내용 이상 (짝 %d줄)' % n_large)

    _, dd = get('docs/v1.25.0.md?v=1250')
    if all(x in dd for x in ('기분 필터', '이번 달 기분 요약', '색 분포', '최근 30일', '일반 집중', '가장 집중한 요일',
                             'focusRangeStats', 'moodRangeStats', 'schemaVersion 2', 'v1250test', '한계')):
        ok('docs/v1.25.0.md 라이브 반영')
    else:
        bad('docs/v1.25.0.md 라이브 내용 부족')
    _, dr = get('docs/v1.25.0-references.md?v=1250')
    if '레퍼런스' in dr and 'Stripe' in dr and 'Cloudscape' in dr and 'Kombine' in dr and 'Focusmeter' in dr and 'Finch' in dr:
        ok('docs/v1.25.0-references.md 라이브 반영 (Stripe·Cloudscape·Kombine·Focusmeter·Finch)')
    else:
        bad('docs/v1.25.0-references.md 라이브 내용 부족')

    _, dh = get('dist/noah-daily.html?v=1250')
    if ("version: '1.25.0'" in dh and 'mood-filter-row' in dh and 'month-mood-mini' in dh and 'focus-30' in dh
            and '일반 집중' in dh and '1.24.0: 글자 크기 선택' in dh and 'snapshot-open' in dh):
        ok('dist 단일 파일 라이브 1.25.0 · 기분 필터·월별 요약·집중 30일 포함')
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
    print('· 2. 라이브 실행 — 기록 기분 필터·월별 요약·집중 30일·다크 대비·320 레이아웃')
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
        page.evaluate(V5.SEED_UI, {})
        page.wait_for_timeout(700)
        ver = page.evaluate('() => ND.APP.version')

        r0 = page.evaluate(V5.RECORDS_JS)
        if (ver == '1.25.0' and len(r0['chips']) == 6 and [c['v'] for c in r0['chips']] == ['all', '5', '4', '3', '2', '1']
                and r0['chips'][0]['pressed'] == 'true' and r0['result'] == '결과 9개 최근 45일' and len(r0['cards']) == 9):
            ok('라이브 기록 탭: 버전 1.25.0 · 기분 필터 칩 6개(전체+5종) · 결과 9개 · 타임라인 9개')
        else:
            bad('라이브 기록 초기 상태 이상: ver %s / chips %s / %s' % (ver, [c['v'] for c in r0['chips']], r0['result']))
        mn = r0['mini']
        ex = r0['expected']
        widths = [float(s['w'].replace('%', '')) for s in mn['segs']] if mn else []
        if (mn and mn['total'] == '%d일' % ex['total'] and mn['top'] and (ex['top']['emoji'] + ' ' + ex['top']['label']) in mn['top']
                and len(mn['segs']) == len(ex['present']) and abs(sum(widths) - 100) < 0.05 and mn['legend']):
            ok('라이브 월별 기분 요약: %s · 가장 많은 기분 %s · 색 분포 막대 %d색(합 %.2f%%) · 범례 %d개'
               % (mn['total'], mn['top'], len(mn['segs']), sum(widths), len(mn['legend'])))
        else:
            bad('라이브 월별 요약 이상: %s / %s' % (mn, ex))

        # 좋음 선택 → 결과 2개
        page.click('#mood-filter-row [data-mood="4"]')
        page.wait_for_timeout(450)
        r4 = page.evaluate(V5.RECORDS_JS)
        if r4['result'] == '결과 2개 최근 45일 · 🙂 좋음' and len(r4['cards']) == 2 and all(c == '🙂' for c in r4['cards']):
            ok('라이브 기분 칩 「🙂 좋음」: 결과 2개 · 타임라인 2개(모두 🙂) · 조건 줄 갱신')
        else:
            bad('라이브 기분 칩 필터 이상: %s / %s' % (r4['result'], r4['cards']))
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1250-live-records-mood.png'))
        # 월별 요약·하루 기록이 함께 보이게 스크롤
        page.evaluate("""() => { const el = document.getElementById('month-mood-mini'); if (el) window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 12); }""")
        page.wait_for_timeout(320)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1250-live-month-mood.png'))
        page.evaluate("() => window.scrollTo(0, 0)")
        page.wait_for_timeout(260)

        # 조합 빈 상태 → 필터 지우기
        page.click('#records-kind-filter [data-filter="diary"]')
        page.wait_for_timeout(360)
        page.click('#mood-filter-row [data-mood="1"]')
        page.wait_for_timeout(420)
        em = page.evaluate(V5.RECORDS_JS)
        if (em['result'] == '결과 0개 최근 45일 · 일기 · 😢 힘듦' and em['empty'] and em['empty']['title'] == '조건에 맞는 기록이 없어요'
                and '기분 「매우 나쁨」과 일기 필터를 함께 적용했어요.' in em['empty']['desc'] and em['empty']['btn'] == '필터 지우기'
                and em['empty']['btnH'] >= 44):
            ok('라이브 조합 빈 상태: 결과 0개 · 「조건에 맞는 기록이 없어요」 · 기분·일기 안내 · 「필터 지우기」 44px')
        else:
            bad('라이브 조합 빈 상태 이상: %s / %s' % (em['result'], em['empty']))
        page.click('#record-empty .btn')
        page.wait_for_timeout(420)
        rback = page.evaluate(V5.RECORDS_JS)
        if rback['result'] == '결과 9개 최근 45일' and len(rback['cards']) == 9 and [c['v'] for c in rback['chips'] if c['on']] == ['all']:
            ok('라이브 「필터 지우기」: 종류·기분 전체로 → 결과 9개 복귀')
        else:
            bad('라이브 필터 지우기 이상: %s' % rback['result'])

        # 검색어 + 기분 필터 조합
        page.click('#mood-filter-row [data-mood="4"]')
        page.wait_for_timeout(360)
        page.fill('#record-search-input', '산책')
        page.wait_for_timeout(450)
        s1 = page.evaluate(V5.SEARCH_JS)
        if (s1['searching'] and len(s1['items']) == 2 and all(x['kind'] == 'diary' for x in s1['items'])
                and '「산책」 검색 결과 2개' in s1['summary'] and '🙂 좋음' in s1['summary']
                and s1['moodChip'] and s1['moodChip']['h'] >= 44 and s1['moodChip']['aria'] == '기분 필터 좋음 지우기'):
            ok('라이브 검색어+기분 조합: 「산책」+🙂 좋음 → 일기 2개 · 요약 「검색 결과 2개 🙂 좋음 ✕」 · 기분 칩 44px')
        else:
            bad('라이브 검색 조합 이상: %s' % s1)
        page.click('.search-mood')
        page.wait_for_timeout(420)
        s2 = page.evaluate(V5.SEARCH_JS)
        if s2['searching'] and len(s2['items']) == 4 and s2['summary'] == '「산책」 검색 결과 4개 전체 기록에서' and not s2['moodChip']:
            ok('라이브 검색 기분 칩 ✕: 기분만 해제 → 「산책」 4개 · 검색 유지')
        else:
            bad('라이브 검색 기분 칩 해제 이상: %s' % s2['summary'])
        page.fill('#record-search-input', '')
        page.wait_for_timeout(380)

        # 통계 탭 — 집중 최근 30일
        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"stats\"]').click()")
        page.wait_for_timeout(520)
        stt = page.evaluate(V5.STATS_JS)
        f = stt['f30']
        if (stt['hasSec'] and stt['flSum'] == 3 and f and f['total'] == '2시간 20분' and f['sub'] == '140분 · 6회 · 5일 집중'
                and len(f['cats']) == 4 and [c['cat'] for c in f['cats']] == ['work', 'home', 'general', 'health']
                and f['cats'][2]['name'] == '🎯 일반 집중' and f['best'] and f['best'].startswith('가장 집중한 요일은 ')):
            ok('라이브 통계 집중 30일: 「2시간 20분」·「140분 · 6회 · 5일 집중」 · 카테고리 4줄(일반 집중 포함) · %s' % f['best'])
        else:
            bad('라이브 집중 30일 이상: %s' % f)
        page.evaluate("""() => { const el = document.getElementById('focus-30'); if (el) window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 90); }""")
        page.wait_for_timeout(320)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1250-live-focus-30.png'))
        page.evaluate("() => window.scrollTo(0, 0)")
        page.wait_for_timeout(260)

        # 다크 대비 (기록·통계)
        page.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'dark'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        page.wait_for_timeout(480)
        for label, root in [('기록', '#screen')]:
            page.wait_for_timeout(300)
            r = page.evaluate(VT.AUDIT_JS, {'root': root})
            if not r['textItems'] and not r['borderItems']:
                ok('라이브 다크 대비 %s — 글자·테두리 4.5:1 미만 0' % label)
            else:
                bad('라이브 다크 대비 %s — %d/%d: %s' % (label, len(r['textItems']), len(r['borderItems']), _fmt_fails(r)))
        page.click('#mood-filter-row [data-mood="4"]')
        page.wait_for_timeout(360)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        if not r['textItems'] and not r['borderItems']:
            ok('라이브 다크 대비 기록(🙂 좋음 선택) — 4.5:1 미만 0')
        else:
            bad('라이브 다크 대비 기록(선택) — %s' % _fmt_fails(r))
        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"stats\"]').click()")
        page.wait_for_timeout(420)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        if not r['textItems'] and not r['borderItems']:
            ok('라이브 다크 대비 통계(집중 30일) — 4.5:1 미만 0')
        else:
            bad('라이브 다크 대비 통계 — %s' % _fmt_fails(r))
        ok_dark_light = page.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); return true; }")

        if not errs and not page_errs and not [u for u in failed if 'favicon' not in u]:
            ok('라이브 390 콘솔·페이지·요청 오류 0')
        else:
            bad('라이브 390 오류: %s %s %s' % (errs[:2], page_errs[:2], failed[:2]))
        ctx.close()

        # 320 × 568 글자 크게 — 기록 필터·빈 상태·통계 레이아웃
        ctx2 = b.new_context(viewport={'width': 320, 'height': 568}, device_scale_factor=2, locale='ko-KR',
                             timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        p2 = ctx2.new_page()
        e2, f2, pe2 = [], [], []
        p2.on('console', lambda m: e2.append(m.text) if m.type == 'error' and 'HTTP response code' not in m.text else None)
        p2.on('pageerror', lambda e: pe2.append(str(e)))
        p2.on('requestfailed', lambda r: f2.append(r.url))
        p2.goto(BASE, wait_until='networkidle')
        p2.wait_for_timeout(800)
        p2.evaluate(V5.SEED_UI, {})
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

        probe('기록')
        p2.click('#mood-filter-row [data-mood="4"]')
        probe('기록 · 좋음')
        p2.screenshot(path=os.path.join(OUT, 'noah-daily-v1250-live-records-mood-320.png'))
        p2.click('#records-kind-filter [data-filter="diary"]')
        probe('기록 · 일기+좋음')
        p2.click('#mood-filter-row [data-mood="1"]')
        probe('기록 · 조합 빈 상태')
        p2.evaluate("() => { const b = document.querySelector('#record-empty .btn'); if (b) b.click(); }")
        p2.wait_for_timeout(340)
        p2.fill('#record-search-input', '산책')
        probe('검색 · 기분 조합', '#record-search')
        p2.fill('#record-search-input', 'zzzz')
        probe('검색 · 기분 빈 결과', '#record-search')
        p2.fill('#record-search-input', '')
        p2.wait_for_timeout(300)
        p2.evaluate("() => document.querySelector('.nav-item[data-tab=\"stats\"]').click()")
        probe('통계')
        p2.evaluate("() => ND.Storage.setFontPref('normal')")
        if not fails:
            ok('라이브 320×568 글자 크게: 기록·필터·빈 상태·검색 조합·통계 — 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0')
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
    print('1.25.0 라이브 검증 통과 (%d개)' % len(checks))
