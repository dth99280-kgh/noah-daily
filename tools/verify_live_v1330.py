#!/usr/bin/env python3
"""NOAH Daily 1.33.0 라이브(GitHub Pages) 검증:
HTTP 200 (index·sw·js 7·css·dist·docs 1.33.0/1.32.0·자산 93) · sw 캐시 noah-daily-v1.33.0-1 · 앱 버전 1.33.0 ·
healthy: data.js(새 저장 필드 0) · logic.js(moodMonthBounds hasMood/hasMemo) · app.js(빈 달 메모 분기·달력 aria 메모만 N일·1.32.0/1.31.0 유지) ·
css(1.33.0 블록 · html[data-font="large"] 396줄) · docs 라이브 반영 · dist 반영 ·
실행(390×844): 빈 달 메모 카드(제목 「이번 달은 기분 기록 없이 메모만 2일」·점 2곳·aria 「메모만 2일 · 오늘 …」·안내·「오늘 기분 남기기」) ·
빈 날 메모 저장 → 「메모만 3일」 → 삭제 → 「메모만 2일」 · 메모 날 기분 추가 → 기존 기분 요약 카드 전환(기분 기록 1일·「메모만 1일」) → 기분 끄기 → 메모 카드 복귀 ·
‹ 지난달 메모 카드 → 두 달 전 빈 달 → 세 달 전 기분 달 → 「이번 달 보기」 · 기분 0 사용자(이번 달·지난달 메모만) ‹ 이동 ·
다크 대비(「메모만 2일」·설명·안내·달력) · 390 글자 크게(14.0625px/11.8125px) · 콘솔 0 ·
320×568 글자 크게: 「메모만 2일」·안내 2줄 균형 · 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 다크 대비 · 콘솔 0 ·
대표 스크린샷: downloads/art/noah-daily-v1330-live-{memo,prev,dark,320}.png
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
import v1330test as V13  # noqa: E402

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
          'docs/v1.33.0.md', 'docs/v1.32.0.md'] + \
         ['assets/characters/%s.webp' % c for c in CHARS] + \
         ['assets/rooms/%s.webp' % r for r in ROOMS] + \
         ['assets/furniture/%s.webp' % a for a in FURN_ARTS] + \
         ['assets/wearables/%s.webp' % a for a in WEAR_ARTS]

issues, checks = [], []
HINT_TEXT = V13.HINT_TEXT
OLD_HINT = V13.OLD_HINT
DESC_TEXT = V13.DESC_TEXT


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

    _, sw = get('sw.js?v=1330')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.33.0-1' and './js/app.js' in sw and './js/logic.js' in sw and './css/style.css' in sw:
        ok('sw.js 라이브: 캐시 noah-daily-v1.33.0-1 · SHELL(app·logic·css) 포함')
    else:
        bad('sw.js 라이브 이상: %s' % (m.group(1) if m else '없음'))

    _, dj = get('js/data.js?v=1330')
    if ("version: '1.33.0'" in dj and 'schemaVersion: 2' in dj and "fontKey: 'noah-daily.font.v1'" in dj
            and not any(k in dj for k in ('memoCard', 'memoMonth', 'memoCount', 'moodCal'))):
        ok('data.js 라이브: 버전 1.33.0 · schemaVersion 2 · 새 저장 필드 없음')
    else:
        bad('data.js 라이브 이상')

    _, lj = get('js/logic.js?v=1330')
    if ('var hasMood = !!(rec.mood && ND.moodByValue(Number(rec.mood)));' in lj
            and 'var hasMemo = !!(rec.note && String(rec.note).trim());' in lj
            and 'if (!hasMood && !hasMemo) return;' in lj
            and 'moodMonthBounds: function' in lj and 'moodMonthCompare: function' in lj
            and 'setMood: function' in lj and 'setNote: function' in lj and 'clearLog: function' in lj):
        ok('logic.js 라이브: moodMonthBounds 기분 또는 trim한 메모(hasMemo) 포함 — 1.33.0 최소 변경 · 기존 함수 유지')
    else:
        bad('logic.js 라이브 내용 이상')

    _, aj = get('js/app.js?v=1330')
    if all(x in aj for x in ('if (!d.total && memoOnly) {', 'id="month-mood-memo"',
                             '기분 기록 없이 <span class="month-mood__memo-only" id="month-mood-memo-only">메모만 \' + memoOnly + \'일</span>',
                             DESC_TEXT, 'if (memo) memoN++;', ": '메모만 ' + memoN + '일')",
                             'function monthMemoOnlyCount(y, m, last)', HINT_TEXT,
                             'function monthMoodCalendarHtml', 'id="month-mood-cal"',
                             'var memo = !mo && key <= today && rec && rec.note && String(rec.note).trim();',
                             "'is-empty is-memo'", 'mood-cal__memo-dot', 'var hasRec =', 'is-future')):
        ok('app.js 라이브: 빈 달 메모 분기(#month-mood-memo·「기분 기록 없이 메모만 N일」·설명·달력·CTA) · 달력 aria 메모만 N일 · 1.32.0/1.31.0 유지')
    else:
        bad('app.js 라이브 내용 이상')
    if OLD_HINT not in aj and '이번 달 기분 기록이 아직 없어요' in aj and '에는 기분 기록이 없어요' in aj:
        ok('app.js 라이브: 기존 빈 카드 유지 · 1.31.0 옛 안내 문구 없음')
    else:
        bad('app.js 라이브 옛 안내 문구/빈 카드 이상')

    _, cj = get('css/style.css?v=1330')
    n_large = sum(1 for ln in cj.split('\n') if ln.strip().startswith('html[data-font="large"]'))
    if ('1.33.0: 빈 달 카드에서 메모만 있는 날 요약 · 기분 미니 달력' in cj
            and '.month-mood--memo .month-mood__empty-title .month-mood__memo-only { white-space: nowrap; }' in cj
            and '.month-mood--memo .month-mood__empty-desc { color: var(--text-soft); }' in cj
            and '1.32.0: 월 요약 메모만 N일 · 달력 안내에 점 뜻 연결' in cj
            and '.month-mood__memo-only { color: var(--text-soft); }' in cj
            and '1.31.0: 메모만 있는 날 작은 점 · 빈 날 시트 삭제 버튼 숨김' in cj
            and '.mood-cal__memo-dot { width: 5px; height: 5px; border-radius: 50%; background: var(--text-soft); }' in cj
            and '1.30.0: 빈 날 기록 추가 · 상단 바에 가리지 않는 스크롤 여백' in cj
            and 'html[data-font="large"] .mood-cal__hint { font-size: 11.8125px; }' in cj
            and n_large == 396 and '1.28.0: 그 달의 기분 미니 달력' in cj):
        ok('style.css 라이브: 1.33.0 블록(nowrap·설명 색) · 1.32.0~1.28.0 규칙 유지 · html[data-font="large"] %d줄' % n_large)
    else:
        bad('style.css 라이브 내용 이상 (짝 %d줄)' % n_large)

    _, dd = get('docs/v1.33.0.md?v=1330')
    if all(x in dd for x in ('1.33.0', 'month-mood--memo', 'month-mood-memo', 'month-mood__memo-only',
                             'monthMemoOnlyCount', '메모만 1일', '점(•)은 메모만 있는 날', 'moodMonthBounds', 'hasMemo',
                             '5.76', '7.62', 'schemaVersion 2', 'v1330test', '한계')):
        ok('docs/v1.33.0.md 라이브 반영')
    else:
        bad('docs/v1.33.0.md 라이브 내용 부족')
    _, d32 = get('docs/v1.32.0.md?v=1330')
    if '1.32.0' in d32 and 'monthMemoOnlyCount' in d32 and 'month-mood__memo-only' in d32:
        ok('docs/v1.32.0.md 라이브 유지')
    else:
        bad('docs/v1.32.0.md 라이브 이상')

    _, dh = get('dist/noah-daily.html?v=1330')
    if ("version: '1.33.0'" in dh and 'month-mood--memo' in dh and 'id="month-mood-memo"' in dh
            and 'if (memo) memoN++;' in dh and HINT_TEXT in dh and OLD_HINT not in dh
            and 'monthMemoOnlyCount' in dh and 'mood-cal__memo-dot' in dh and 'is-future' in dh):
        ok('dist 단일 파일 라이브 1.33.0 · 빈 달 메모 카드·달력 aria · 1.32.0/1.31.0 기능 포함')
    else:
        bad('dist 라이브 내용 이상')


def live_browser():
    print('· 2. 라이브 실행 — 빈 달 메모 카드·즉시 갱신·월 이동·다크 대비·390/320')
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
        page.evaluate(V13.SEED_MEMO, {})
        page.wait_for_timeout(700)
        sd = page.evaluate('() => window.__seed')
        cur, pm, pm2, pm3, day = sd['cur'], sd['pm'], sd['pm2'], sd['pm3'], sd['day']
        kA, kB, kAdd, kPrev = sd['kA'], sd['kB'], sd['kAdd'], sd['kPrevMemo']
        cur_lbl = cur[:4] + '년 ' + str(int(cur[5:7])) + '월'
        pm_lbl = pm[:4] + '년 ' + str(int(pm[5:7])) + '월'
        pm2_lbl = pm2[:4] + '년 ' + str(int(pm2[5:7])) + '월'
        pm3_lbl = pm3[:4] + '년 ' + str(int(pm3[5:7])) + '월'

        s0 = page.evaluate(V13.MEMO_JS)
        t0 = page.evaluate(V9.TAP_PROBE_JS)
        mc0, dc0, hc0 = V13.memo_contrast(s0), V13.desc_contrast(s0), V13.hint_c(s0)
        hl0 = V13.hint_lines_ok(s0, 1)
        if (s0['ver'] == '1.33.0' and s0['month'] == cur_lbl and V13.card_ok(s0, cur_lbl, 2, True)
                and sorted(s0['memoCells']) == sorted([kA, kB])
                and s0['calAria'] == '%s 기분 달력: 메모만 2일 · 오늘 %d일' % (cur_lbl, day)
                and not V9.verify_tap(t0, 'live-cur')
                and mc0 is not None and mc0 >= 4.5 and dc0 is not None and dc0 >= 4.5 and hc0 is not None and hc0 >= 4.5
                and hl0[0]):
            ok('라이브 이번 달: 버전 1.33.0 · #month-mood-memo 「이번 달은 기분 기록 없이 메모만 2일」 · 점 2곳(%s·%s) · '
               'aria 「%s」 · 대비 %.2f / %.2f / %.2f · 안내 한 줄 · 달력 기대 일치'
               % (kA, kB, s0['calAria'], mc0, dc0, hc0))
        else:
            bad('라이브 이번 달 이상: ver %s / title %r / memo %s / dots %s / aria %r / mc %s / dc %s / hc %s / hl %s / tap %s'
                % (s0.get('ver'), s0.get('title'), s0.get('memo'), s0.get('dots'), s0.get('calAria'), mc0, dc0, hc0, hl0, V9.verify_tap(t0, 'live-cur')[:3]))
        page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        page.wait_for_timeout(360)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1330-live-memo.png'))

        # 빈 날 메모 저장 → 「메모만 3일」 → 삭제 → 「메모만 2일」
        page.click('#month-mood-cal button[data-key="%s"]' % kAdd)
        page.wait_for_timeout(460)
        page.fill('#modal-root #d-note', 'live 빈 달 메모')
        page.click('#modal-root [data-act="diary-save"]')
        page.wait_for_timeout(600)
        s1 = page.evaluate(V13.MEMO_JS)
        if V13.card_ok(s1, cur_lbl, 3, True) and sorted(s1['memoCells']) == sorted([kA, kB, kAdd]):
            ok('라이브 빈 날(%s) 메모 저장 → 「메모만 3일」·점 3곳 즉시 갱신' % kAdd)
        else:
            bad('라이브 메모 추가 갱신 이상: %s / cells %s' % (s1.get('memo'), s1.get('memoCells')))
        page.click('#month-mood-cal button[data-key="%s"]' % kAdd)
        page.wait_for_timeout(440)
        page.click('#modal-root [data-act="diary-clear"]')
        page.wait_for_timeout(360)
        page.click('#modal-root [data-act="confirm-ok"]')
        page.wait_for_timeout(600)
        s2 = page.evaluate(V13.MEMO_JS)
        if V13.card_ok(s2, cur_lbl, 2, True) and sorted(s2['memoCells']) == sorted([kA, kB]):
            ok('라이브 메모 삭제 → 「메모만 2일」·점 2곳 즉시 복귀')
        else:
            bad('라이브 메모 삭제 갱신 이상: %s / cells %s' % (s2.get('memo'), s2.get('memoCells')))
        page.wait_for_timeout(2400)

        # 메모만 있던 날(kA)에 기분 「좋음」 추가 → 기존 기분 요약 카드 → 기분 끄기 → 메모 카드 복귀
        page.click('#month-mood-cal button[data-key="%s"]' % kA)
        page.wait_for_timeout(460)
        page.click('#modal-root .mood-btn[data-value="4"]')
        page.wait_for_timeout(440)
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(520)
        s3 = page.evaluate(V13.MEMO_JS)
        if (not s3['hasMemoCard'] and not s3['hasEmpty'] and s3['total'] == '1일' and s3['statMemo'] == '메모만 1일'
                and s3['dots'] == 1 and s3['memoCells'] == [kB]):
            ok('라이브 메모만 있던 날(%s)에 기분 「좋음」 추가 → 기존 기분 요약 카드로 전환(기분 기록 1일 · 「메모만 1일」 · 점 1곳)' % kA)
        else:
            bad('라이브 기분 전환 이상: hasMemoCard %s / total %s / statMemo %s / dots %s'
                % (s3.get('hasMemoCard'), s3.get('total'), s3.get('statMemo'), s3.get('dots')))
        page.click('#month-mood-cal button[data-key="%s"]' % kA)
        page.wait_for_timeout(440)
        page.click('#modal-root .mood-btn[data-value="4"]')
        page.wait_for_timeout(440)
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(520)
        s4 = page.evaluate(V13.MEMO_JS)
        if V13.card_ok(s4, cur_lbl, 2, True) and sorted(s4['memoCells']) == sorted([kA, kB]):
            ok('라이브 기분 「좋음」 다시 끄기 → 빈 달 메모 카드 복귀 「메모만 2일」·점 2곳')
        else:
            bad('라이브 기분 끄기 복귀 이상: title %r / memo %s / dots %s' % (s4.get('title'), s4.get('memo'), s4.get('dots')))
        page.wait_for_timeout(2400)

        # ‹ 지난달 메모 카드 → 두 달 전 빈 달 → 세 달 전 기분 달 → 「이번 달 보기」
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(520)
        s5 = page.evaluate(V13.MEMO_JS)
        t5 = page.evaluate(V9.TAP_PROBE_JS)
        if (s5['month'] == pm_lbl and V13.card_ok(s5, pm_lbl, 1, False) and s5['memoCells'] == [kPrev]
                and s5['calAria'] == '%s 기분 달력: 메모만 1일' % pm_lbl and not V9.verify_tap(t5, 'live-prev')):
            ok('라이브 ‹ 지난달(%s): 「%s에는 기분 기록 없이 메모만 1일」 · 점 1곳(7일) · aria 「메모만 1일」 · 「이번 달 보기」 44px'
               % (pm_lbl, pm_lbl))
        else:
            bad('라이브 지난달 이상: month %r / title %r / memo %s / cells %s / aria %r / tap %s'
                % (s5.get('month'), s5.get('title'), s5.get('memo'), s5.get('memoCells'), s5.get('calAria'), V9.verify_tap(t5, 'live-prev')[:3]))
        page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1330-live-prev.png'))
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(500)
        s6 = page.evaluate(V13.MEMO_JS)
        if (s6['month'] == pm2_lbl and not s6['hasMemoCard'] and s6['hasEmpty']
                and s6['emptyTitle'] == pm2_lbl + V13.EMPTY_PAST_SUFFIX and not s6['cal']):
            ok('라이브 ‹ 두 달 전(%s): 진짜 빈 달 기존 빈 카드 「%s에는 기분 기록이 없어요」 · 달력 없음' % (pm2_lbl, pm2_lbl))
        else:
            bad('라이브 빈 달 이상: hasEmpty %s / title %r / cal %s' % (s6.get('hasEmpty'), s6.get('emptyTitle'), s6.get('cal')))
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(500)
        s7 = page.evaluate(V13.MEMO_JS)
        if (s7['month'] == pm3_lbl and not s7['hasMemoCard'] and not s7['hasEmpty'] and s7['total'] == '1일'
                and not s7['hasSpan'] and s7['prevDis'] is True):
            ok('라이브 ‹ 세 달 전(%s): 기존 기분 요약 카드(기분 기록 1일·메모 문구 없음) · 이전 달 비활성' % pm3_lbl)
        else:
            bad('라이브 세 달 전 이상: month %r / total %s / span %s / prevDis %s' % (s7.get('month'), s7.get('total'), s7.get('hasSpan'), s7.get('prevDis')))
        page.click('#month-mood-mini [data-act="mood-month-current"]')
        page.wait_for_timeout(480)
        s8 = page.evaluate(V13.MEMO_JS)
        if s8['month'] == cur_lbl and V13.card_ok(s8, cur_lbl, 2, True):
            ok('라이브 「이번 달 보기」 복귀 → 이번 달 메모 카드 「메모만 2일」·점 2곳 유지')
        else:
            bad('라이브 이번 달 복귀 이상: %s / %s' % (s8.get('month'), s8.get('memo')))

        # 다크 대비 + 대표 스크린샷
        page.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'dark'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        page.wait_for_timeout(520)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        s9 = page.evaluate(V13.MEMO_JS)
        dmc, ddc, dhc = V13.memo_contrast(s9), V13.desc_contrast(s9), V13.hint_c(s9)
        cc0 = V8.calendar_contrast(page.evaluate(V8.PROBE_JS))
        if (not r['textItems'] and not r['borderItems'] and dmc is not None and dmc >= 4.5 and ddc is not None and ddc >= 4.5
                and dhc is not None and dhc >= 4.5 and cc0['min'] >= 4.5):
            ok('라이브 다크 대비 기록(「메모만 2일」 %.2f:1 · 설명 %.2f:1 · 안내 %.2f:1 · 달력 최소 %.2f) — 4.5:1 미만 0'
               % (dmc, ddc, dhc, cc0['min']))
        else:
            bad('라이브 다크 대비 기록 — %s / memo %s / desc %s / 안내 %s / 달력 %s' % (V11.fmt_fails(r), dmc, ddc, dhc, cc0))
        page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        page.wait_for_timeout(360)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1330-live-dark.png'))
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(480)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        s10 = page.evaluate(V13.MEMO_JS)
        if not r['textItems'] and not r['borderItems'] and V13.card_ok(s10, pm_lbl, 1, False):
            ok('라이브 다크 대비 지난달(메모만 1일) — 4.5:1 미만 0')
        else:
            bad('라이브 다크 지난달 — %s / %s' % (V11.fmt_fails(r), s10.get('title')))
        page.click('#month-mood-mini [data-act="mood-month-current"]')
        page.wait_for_timeout(460)

        # 390 글자 크게 (라이트)
        page.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        page.wait_for_timeout(500)
        s11 = page.evaluate(V13.MEMO_JS)
        hl11 = V13.hint_lines_ok(s11, 1)
        lp11 = page.evaluate(VT.CLIP_CHECK)
        if (V13.card_ok(s11, cur_lbl, 2, True, 14.0625) and abs(s11['hint']['fs'] - 11.8125) < 0.01
                and hl11[0] and lp11['sw'] <= lp11['cw']):
            ok('라이브 390 라이트 글자 크게: 「메모만 2일」 14.0625px · 안내 11.8125px 한 줄 · 넘침 0')
        else:
            bad('라이브 390 글자 크게 이상: %s / %s / %s' % (s11.get('memo'), s11.get('hint'), hl11))
        page.evaluate("() => ND.Storage.setFontPref('normal')")

        if not errs and not page_errs and not [u for u in failed if 'favicon' not in u]:
            ok('라이브 390 콘솔·페이지·요청 오류 0')
        else:
            bad('라이브 390 오류: %s %s %s' % (errs[:2], page_errs[:2], failed[:2]))
        ctx.close()

        # 320 × 568 글자 크게 — 「메모만 2일」·안내 2줄 균형·레이아웃·대표 스크린샷
        ctx2 = b.new_context(viewport={'width': 320, 'height': 568}, device_scale_factor=2, locale='ko-KR',
                             timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        p2 = ctx2.new_page()
        e2l, f2, pe2 = [], [], []
        p2.on('console', lambda m: e2l.append(m.text) if m.type == 'error' and 'HTTP response code' not in m.text and 'AudioContext' not in m.text else None)
        p2.on('pageerror', lambda e: pe2.append(str(e)) if 'AudioContext' not in str(e) else None)
        p2.on('requestfailed', lambda r: f2.append(r.url))
        p2.goto(BASE, wait_until='networkidle')
        p2.wait_for_timeout(800)
        p2.evaluate(V13.SEED_MEMO, {})
        p2.wait_for_timeout(600)
        sd2 = p2.evaluate('() => window.__seed')
        cur2 = sd2['cur']
        cur2_lbl = cur2[:4] + '년 ' + str(int(cur2[5:7])) + '월'
        p2.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        p2.wait_for_timeout(480)
        s320 = p2.evaluate(V13.MEMO_JS)
        hl320 = V13.hint_lines_ok(s320, 2)
        clip = p2.evaluate(VT.CLIP_CHECK)
        line = p2.evaluate(VT.LINE_ANALYZE, '#screen')
        fails = []
        if not V13.card_ok(s320, cur2_lbl, 2, True, 14.0625):
            fails.append('카드 모양: %s / %s' % (s320.get('title'), s320.get('memo')))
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
            ok('라이브 320×568 글자 크게: 「메모만 2일」 한 줄 · 안내 2줄 균형 [%s] · 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0' % hl320[1])
        else:
            bad('라이브 320 레이아웃 실패: %s' % fails[:4])
        p2.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        p2.wait_for_timeout(320)
        p2.screenshot(path=os.path.join(OUT, 'noah-daily-v1330-live-320.png'))
        p2.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'dark'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        p2.wait_for_timeout(460)
        r320 = p2.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        if not r320['textItems'] and not r320['borderItems']:
            ok('라이브 320 다크 대비 기록(메모 카드·안내·달력) — 4.5:1 미만 0')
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
    print('1.33.0 라이브 검증 통과 (%d개)' % len(checks))
