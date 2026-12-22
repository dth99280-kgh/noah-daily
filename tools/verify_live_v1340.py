#!/usr/bin/env python3
"""NOAH Daily 1.34.0 라이브(GitHub Pages) 검증:
HTTP 200 (index·sw·js 7·css·dist·docs 1.34.0/1.33.0·자산 93) · sw 캐시 noah-daily-v1.34.0-1 · 앱 버전 1.34.0 ·
healthy: data.js(새 저장 필드 0) · logic.js(변경 0 — moodMonthBounds hasMood/hasMemo) ·
app.js(빈 달 두 분기 emptyExtra · month-mood__quick · aria 기록 없음 · hintTxt · 과거 빈 달 설명) ·
css(1.34.0 블록 .month-mood__quick · html[data-font="large"] 396줄) · docs 라이브 반영 · dist 반영 ·
실행(390×844): 이번 달 빈 달 카드(달력·빠른 버튼 「12월 22일에 메모 남기기」·기존 「오늘 기분 남기기」·aria 「기록 없음 · 오늘 …」·안내 「날짜를 눌러 그날 기록을 남겨요」) ·
빠른 버튼 → 어제 시트 → 저장 → v1.33.0 메모 카드 「메모만 1일」 → 삭제 → 빈 달 카드 복귀 ·
‹ 지난달 메모 카드 → ‹ 두 달 전 빈 달(빠른 버튼 「10월 31일에 메모 남기기」·설명) → 빠른 버튼 저장 → 「메모만 1일」 → 15일 추가 「메모만 2일」 →
기분 전환(기존 기분 요약 카드) → 기분 끄기 → 메모 카드 복귀 → 「이번 달 보기」 →
다크 대비(빈 달 카드 · 안내 7.62:1 · 빠른 버튼 9.48:1) · 390 글자 크게(14.0625px/11.8125px) · 콘솔 0 ·
320×568 글자 크게: 안내 한 줄 · 빠른 버튼 한 줄 · 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 다크 대비 · 콘솔 0 ·
대표 스크린샷: downloads/art/noah-daily-v1340-live-{empty,past,after,dark,320}.png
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
import v1280test as V8  # noqa: E402
import v1290test as V9  # noqa: E402
import v1310test as V11  # noqa: E402
import v1330test as V13  # noqa: E402
import v1340test as V14  # noqa: E402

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
          'docs/v1.34.0.md', 'docs/v1.33.0.md'] + \
         ['assets/characters/%s.webp' % c for c in CHARS] + \
         ['assets/rooms/%s.webp' % r for r in ROOMS] + \
         ['assets/furniture/%s.webp' % a for a in FURN_ARTS] + \
         ['assets/wearables/%s.webp' % a for a in WEAR_ARTS]

issues, checks = [], []
HINT_TEXT = V14.HINT_TEXT
EMPTY_HINT = V14.EMPTY_HINT
EMPTY_PAST_DESC = V14.EMPTY_PAST_DESC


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

    _, sw = get('sw.js?v=1340')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.34.0-1' and './js/app.js' in sw and './js/logic.js' in sw and './css/style.css' in sw:
        ok('sw.js 라이브: 캐시 noah-daily-v1.34.0-1 · SHELL(app·logic·css) 포함')
    else:
        bad('sw.js 라이브 이상: %s' % (m.group(1) if m else '없음'))

    _, dj = get('js/data.js?v=1340')
    if ("version: '1.34.0'" in dj and 'schemaVersion: 2' in dj and "fontKey: 'noah-daily.font.v1'" in dj
            and not any(k in dj for k in ('monthQuick', 'quickMemo', 'emptyMemo', 'quickKey'))):
        ok('data.js 라이브: 버전 1.34.0 · schemaVersion 2 · 새 저장 필드 없음')
    else:
        bad('data.js 라이브 이상')

    _, lj = get('js/logic.js?v=1340')
    if ('var hasMood = !!(rec.mood && ND.moodByValue(Number(rec.mood)));' in lj
            and 'var hasMemo = !!(rec.note && String(rec.note).trim());' in lj
            and 'if (!hasMood && !hasMemo) return;' in lj
            and 'moodMonthBounds: function' in lj and 'moodMonthCompare: function' in lj
            and 'setMood: function' in lj and 'setNote: function' in lj and 'clearLog: function' in lj
            and not any(k in lj for k in ('quickMemo', 'quickKey', 'emptyMemo', 'monthQuick'))):
        ok('logic.js 라이브: 1.34.0 변경 0 — 1.33.0 moodMonthBounds(hasMood·hasMemo)와 기존 함수 그대로')
    else:
        bad('logic.js 라이브 내용 이상')

    _, aj = get('js/app.js?v=1340')
    if all(x in aj for x in ('1.34.0: 진짜 빈 달 카드에도 미니 달력',
                             'var qKey = isCur ? (tDay > 1 ? L.addDays(tKey, -1) : tKey) : info.sel + \'-\' + L.pad2(d.days);',
                             'var emptyExtra = monthMoodCalendarHtml(info, d) +',
                             'class="btn btn--soft btn--sm month-mood__quick"', "일에 메모 남기기</button>';",
                             EMPTY_PAST_DESC, "(memoN ? '메모만 ' + memoN + '일' : '기록 없음')",
                             EMPTY_HINT, 'hintTxt',
                             'if (!d.total && memoOnly) {', 'id="month-mood-memo"', HINT_TEXT,
                             'function monthMemoOnlyCount(y, m, last)', 'function monthMoodCalendarHtml',
                             'mood-cal__memo-dot', 'var hasRec =', 'is-future')) \
            and aj.count('emptyExtra +') >= 2 and '다른 달을 골라 보거나 이번 달로 돌아와 보세요.' not in aj:
        ok('app.js 라이브: 빈 달 두 분기 미니 달력+빠른 버튼 · 달력 aria 「기록 없음」·안내 「날짜를 눌러 그날 기록을 남겨요」 · '
           '과거 빈 달 설명 갱신 · 1.33.0~1.28.0 유지')
    else:
        bad('app.js 라이브 내용 이상')

    _, cj = get('css/style.css?v=1340')
    n_large = sum(1 for ln in cj.split('\n') if ln.strip().startswith('html[data-font="large"]'))
    if ('1.34.0: 빈 달 카드에서 지난날 메모 남기기 — 미니 달력 · 빠른 버튼' in cj
            and '.month-mood__quick { justify-self: start; min-height: var(--tap); }' in cj
            and '1.33.0: 빈 달 카드에서 메모만 있는 날 요약 · 기분 미니 달력' in cj
            and '.month-mood--memo .month-mood__empty-title .month-mood__memo-only { white-space: nowrap; }' in cj
            and '1.32.0: 월 요약 메모만 N일 · 달력 안내에 점 뜻 연결' in cj
            and '.month-mood__memo-only { color: var(--text-soft); }' in cj
            and '1.31.0: 메모만 있는 날 작은 점 · 빈 날 시트 삭제 버튼 숨김' in cj
            and '.mood-cal__memo-dot { width: 5px; height: 5px; border-radius: 50%; background: var(--text-soft); }' in cj
            and 'html[data-font="large"] .mood-cal__hint { font-size: 11.8125px; }' in cj
            and n_large == 396 and '1.28.0: 그 달의 기분 미니 달력' in cj):
        ok('style.css 라이브: 1.34.0 블록(.month-mood__quick) · 1.33.0~1.28.0 규칙 유지 · html[data-font="large"] %d줄' % n_large)
    else:
        bad('style.css 라이브 내용 이상 (짝 %d줄)' % n_large)

    _, dd = get('docs/v1.34.0.md?v=1340')
    if all(x in dd for x in ('1.34.0', 'month-mood__quick', '빈 달', '기록 없음', '날짜를 눌러 그날 기록을 남겨요',
                             EMPTY_PAST_DESC, 'month-mood--memo', 'month-mood__memo-only', 'monthMemoOnlyCount',
                             '메모만 1일', '점(•)은 메모만 있는 날', 'moodMonthBounds', 'hasMemo',
                             '5.76', '7.62', '9.48', 'schemaVersion 2', 'v1330test', 'v1340test', '한계')):
        ok('docs/v1.34.0.md 라이브 반영')
    else:
        bad('docs/v1.34.0.md 라이브 내용 부족')
    _, d33 = get('docs/v1.33.0.md?v=1340')
    if '1.33.0' in d33 and 'month-mood--memo' in d33 and 'hasMemo' in d33:
        ok('docs/v1.33.0.md 라이브 유지')
    else:
        bad('docs/v1.33.0.md 라이브 이상')

    _, dh = get('dist/noah-daily.html?v=1340')
    if ("version: '1.34.0'" in dh and 'month-mood__quick' in dh and EMPTY_PAST_DESC in dh and EMPTY_HINT in dh
            and '기록 없음' in dh and 'month-mood--memo' in dh and 'id="month-mood-memo"' in dh
            and HINT_TEXT in dh and 'monthMemoOnlyCount' in dh and 'mood-cal__memo-dot' in dh and 'is-future' in dh):
        ok('dist 단일 파일 라이브 1.34.0 · 빈 달 카드 달력·빠른 버튼 · 1.33.0/1.31.0 기능 포함')
    else:
        bad('dist 라이브 내용 이상')


def live_browser():
    print('· 2. 라이브 실행 — 빈 달 카드에서 바로 지난날 메모 남기기·즉시 갱신·월 이동·다크 대비·390/320')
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
        page.evaluate(V14.SEED_EMPTY, {})
        page.wait_for_timeout(700)
        sd = page.evaluate('() => window.__seed')
        cur, pm, pm2, pm3, day = sd['cur'], sd['pm'], sd['pm2'], sd['pm3'], sd['day']
        cur_lbl = cur[:4] + '년 ' + str(int(cur[5:7])) + '월'
        pm_lbl = pm[:4] + '년 ' + str(int(pm[5:7])) + '월'
        pm2_lbl = pm2[:4] + '년 ' + str(int(pm2[5:7])) + '월'
        pm3_lbl = pm3[:4] + '년 ' + str(int(pm3[5:7])) + '월'
        qkey, qlabel = V14.expect_quick(sd, cur, True)
        qkey2, qlabel2 = V14.expect_quick(sd, pm2, False)
        dim2 = V14.calendar.monthrange(int(pm2[:4]), int(pm2[5:7]))[1]

        # 이번 달 빈 달 카드
        s0 = page.evaluate(V14.EMPTY_JS)
        hc0, qc0 = V14.hint_contrast(s0), V14.quick_contrast(s0)
        hl0 = V14.hint_lines_ok(s0, 1)
        if (s0['ver'] == '1.34.0' and s0['month'] == cur_lbl and V14.empty_card_ok(s0, cur, True, day)
                and hc0 is not None and hc0 >= 4.5 and qc0 is not None and qc0 >= 4.5 and hl0[0]):
            ok('라이브 이번 달 빈 달 카드: 버전 1.34.0 · 달력(버튼 %d · 미래 span %d · aria 「%s」) · 빠른 버튼 「%s」 44px · '
               '「오늘 기분 남기기」 44px · 안내 한 줄 [%s] · 대비 %.2f / %.2f'
               % (s0['nBtn'], s0['nFut'], s0['calAria'], qlabel, hl0[1], hc0, qc0))
        else:
            bad('라이브 이번 달 빈 달 이상: ver %s / title %r / cal %s / aria %r / nBtn %s / nFut %s / quick %s / hint %s / 大%s / %s'
                % (s0.get('ver'), s0.get('title'), s0.get('cal'), s0.get('calAria'), s0.get('nBtn'), s0.get('nFut'), s0.get('quick'), hl0, hc0, qc0))
        page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        page.wait_for_timeout(360)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1340-live-empty.png'))

        # 빠른 버튼 → 어제 시트 → 메모 저장 → 메모 카드 「메모만 1일」
        page.click('#month-mood-mini .month-mood__quick')
        page.wait_for_timeout(460)
        sh0 = page.evaluate(V14.SHEET_JS)
        page.fill('#modal-root #d-note', 'live 빈 달 메모')
        page.click('#modal-root [data-act="diary-save"]')
        page.wait_for_timeout(600)
        m1 = page.evaluate(V13.MEMO_JS)
        if (sh0['open'] and sh0['title'] == '기분과 한 줄 일기' and not sh0['hasDel']
                and V14.memo_after_save_ok(m1, cur, True, 1, day, [qkey])):
            ok('라이브 빠른 버튼 → 빈 날 시트(삭제 버튼 없음) → 메모 저장 → v1.33.0 메모 카드 「이번 달은 기분 기록 없이 메모만 1일」·점 1곳(%s) 즉시 전환' % qkey)
        else:
            bad('라이브 빠른 버튼 저장 이상: sh %s / title %r / cells %s / aria %r' % (sh0.get('open'), m1.get('title'), m1.get('memoCells'), m1.get('calAria')))
        page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1340-live-after.png'))
        page.wait_for_timeout(2200)

        # 점 날짜 열기 → 기록 삭제 → 빈 달 카드 복귀
        page.click('#month-mood-cal button[data-key="%s"]' % qkey)
        page.wait_for_timeout(460)
        sh1 = page.evaluate(V14.SHEET_JS)
        val1 = page.input_value('#modal-root #d-note')
        page.click('#modal-root [data-act="diary-clear"]')
        page.wait_for_timeout(360)
        page.click('#modal-root [data-act="confirm-ok"]')
        page.wait_for_timeout(600)
        s2 = page.evaluate(V14.EMPTY_JS)
        if sh1['hasDel'] and val1 == 'live 빈 달 메모' and V14.empty_card_ok(s2, cur, True, day):
            ok('라이브 메모 날(%s) 열기 → 메모 채워짐 · 삭제 → 빈 달 카드 복귀(빠른 버튼·달력 「기록 없음」 aria 복귀)' % qkey)
        else:
            bad('라이브 메모 삭제 복귀 이상: val %r / hasEmpty %s / aria %r' % (val1, s2.get('hasEmpty'), s2.get('calAria')))
        page.wait_for_timeout(2200)

        # ‹ 지난달 메모 카드 → ‹ 두 달 전 빈 달 → 빠른 버튼 저장 → 15일 추가 → 기분 전환/복귀 → 「이번 달 보기」
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(520)
        sp = page.evaluate(V13.MEMO_JS)
        if sp['month'] == pm_lbl and V13.card_ok(sp, pm_lbl, 1, False) and sp['memoCells'] == [sd['kPrevMemo']]:
            ok('라이브 ‹ 지난달(%s · 메모만 1일): v1.33.0 메모 카드 그대로' % pm_lbl)
        else:
            bad('라이브 지난달 메모 카드 이상: month %r / title %r / cells %s' % (sp.get('month'), sp.get('title'), sp.get('memoCells')))
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(520)
        s3 = page.evaluate(V14.EMPTY_JS)
        if s3['month'] == pm2_lbl and s3['hasPastId'] and V14.empty_card_ok(s3, pm2, False, day):
            ok('라이브 ‹ 두 달 전 빈 달(%s): #month-mood-empty · 설명 「%s」 · 달력 버튼 %d · aria 「%s 기분 달력: 기록 없음」 · 빠른 버튼 「%s」 44px'
               % (pm2_lbl, EMPTY_PAST_DESC, s3['nBtn'], pm2_lbl, qlabel2))
        else:
            bad('라이브 두 달 전 빈 달 이상: title %r / cal %s / aria %r / nBtn %s / nFut %s / quick %s'
                % (s3.get('title'), s3.get('cal'), s3.get('calAria'), s3.get('nBtn'), s3.get('nFut'), s3.get('quick')))
        page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1340-live-past.png'))
        page.click('#month-mood-mini .month-mood__quick')
        page.wait_for_timeout(460)
        keyp = page.evaluate("() => (ND.App.ui.modal && ND.App.ui.modal.data && ND.App.ui.modal.data.key) || null")
        page.fill('#modal-root #d-note', 'live 빈 달 말일 메모')
        page.click('#modal-root [data-act="diary-save"]')
        page.wait_for_timeout(600)
        m2 = page.evaluate(V13.MEMO_JS)
        if keyp == qkey2 and V14.memo_after_save_ok(m2, pm2, False, 1, day, [qkey2]):
            ok('라이브 빈 달 빠른 버튼 → 시트(%s) → 저장 → 「%s에는 기분 기록 없이 메모만 1일」·점 1곳(%d일) 즉시 전환' % (qkey2, pm2_lbl, dim2))
        else:
            bad('라이브 빈 달 빠른 버튼 저장 이상: key %r / title %r / cells %s / aria %r' % (keyp, m2.get('title'), m2.get('memoCells'), m2.get('calAria')))
        page.wait_for_timeout(2200)
        k15 = pm2 + '-15'
        page.click('#month-mood-cal button[data-key="%s"]' % k15)
        page.wait_for_timeout(460)
        page.fill('#modal-root #d-note', 'live 15일 메모')
        page.click('#modal-root [data-act="diary-save"]')
        page.wait_for_timeout(600)
        m3 = page.evaluate(V13.MEMO_JS)
        if V14.memo_after_save_ok(m3, pm2, False, 2, day, [qkey2, k15]):
            ok('라이브 빈 달 메모 카드에 달력으로 15일 추가 → 「메모만 2일」·점 2곳 즉시 갱신')
        else:
            bad('라이브 메모 추가 이상: title %r / cells %s' % (m3.get('title'), m3.get('memoCells')))
        page.wait_for_timeout(2200)
        page.click('#month-mood-cal button[data-key="%s"]' % qkey2)
        page.wait_for_timeout(460)
        page.click('#modal-root .mood-btn[data-value="4"]')
        page.wait_for_timeout(440)
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(520)
        m4 = page.evaluate(V13.MEMO_JS)
        if (not m4['hasMemoCard'] and not m4['hasEmpty'] and m4['total'] == '1일' and m4['statMemo'] == '메모만 1일'
                and m4['dots'] == 1 and m4['memoCells'] == [k15]):
            ok('라이브 빈 달에서 만든 메모 날(%s)에 기분 「좋음」 추가 → 기존 기분 요약 카드 전환(기분 기록 1일 · 「메모만 1일」 · 점 1곳)' % qkey2)
        else:
            bad('라이브 기분 전환 이상: total %s / statMemo %s / dots %s' % (m4.get('total'), m4.get('statMemo'), m4.get('dots')))
        page.wait_for_timeout(2200)
        page.click('#month-mood-cal button[data-key="%s"]' % qkey2)
        page.wait_for_timeout(460)
        page.click('#modal-root .mood-btn[data-value="4"]')
        page.wait_for_timeout(440)
        page.click('#modal-root [data-act="modal-close"]')
        page.wait_for_timeout(520)
        m5 = page.evaluate(V13.MEMO_JS)
        if V14.memo_after_save_ok(m5, pm2, False, 2, day, [qkey2, k15]):
            ok('라이브 기분 「좋음」 다시 끄기 → 빈 달 메모 카드 복귀 「메모만 2일」·점 2곳')
        else:
            bad('라이브 기분 끄기 복귀 이상: title %r / cells %s' % (m5.get('title'), m5.get('memoCells')))
        page.wait_for_timeout(2200)

        # 「이번 달 보기」 → 다크 대비 + 대표 스크린샷
        page.click('#month-mood-mini [data-act="mood-month-current"]')
        page.wait_for_timeout(520)
        s4 = page.evaluate(V14.EMPTY_JS)
        if s4['month'] == cur_lbl and V14.empty_card_ok(s4, cur, True, day):
            ok('라이브 「이번 달 보기」 복귀 → 이번 달 빈 달 카드(빠른 버튼·달력 · 기록 없음)')
        else:
            bad('라이브 이번 달 복귀 이상: month %r / hasEmpty %s' % (s4.get('month'), s4.get('hasEmpty')))
        page.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'dark'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        page.wait_for_timeout(520)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        s5 = page.evaluate(V14.EMPTY_JS)
        dhc, dqc = V14.hint_contrast(s5), V14.quick_contrast(s5)
        if (not r['textItems'] and not r['borderItems'] and dhc is not None and dhc >= 4.5 and dqc is not None and dqc >= 4.5):
            ok('라이브 다크 대비 빈 달 카드(안내 %.2f:1 · 빠른 버튼 %.2f:1 · 글자·테두리 4.5:1 미만 0)' % (dhc, dqc))
        else:
            bad('라이브 다크 대비 빈 달 — %s / 안내 %s / 빠른 버튼 %s' % (V11.fmt_fails(r), dhc, dqc))
        page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        page.wait_for_timeout(360)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1340-live-dark.png'))
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(480)
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(480)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        s6 = page.evaluate(V14.EMPTY_JS)
        if not r['textItems'] and not r['borderItems'] and s6['hasPastId'] and V14.empty_card_ok(s6, pm2, False, day):
            ok('라이브 다크 대비 두 달 전 빈 달 카드 — 4.5:1 미만 0')
        else:
            bad('라이브 다크 두 달 전 빈 달 — %s / %s' % (V11.fmt_fails(r), s6.get('title')))
        page.click('#month-mood-mini [data-act="mood-month-current"]')
        page.wait_for_timeout(460)

        # 390 글자 크게 (라이트)
        page.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        page.wait_for_timeout(500)
        s7 = page.evaluate(V14.EMPTY_JS)
        hl7 = V14.hint_lines_ok(s7, 1)
        lp7 = page.evaluate(VT.CLIP_CHECK)
        if V14.empty_card_ok(s7, cur, True, day, 14.0625) and hl7[0] and lp7['sw'] <= lp7['cw']:
            ok('라이브 390 라이트 글자 크게: 제목 14.0625px · 안내 11.8125px 한 줄 · 빠른 버튼 14.0625px 한 줄 · 넘침 0')
        else:
            bad('라이브 390 글자 크게 이상: %s / %s / %s' % (s7.get('quick'), hl7, lp7))
        page.evaluate("() => ND.Storage.setFontPref('normal')")

        if not errs and not page_errs and not [u for u in failed if 'favicon' not in u]:
            ok('라이브 390 콘솔·페이지·요청 오류 0')
        else:
            bad('라이브 390 오류: %s %s %s' % (errs[:2], page_errs[:2], failed[:2]))
        ctx.close()

        # 320 × 568 글자 크게 — 빈 달 카드 레이아웃 · 다크 대비 · 대표 스크린샷
        ctx2 = b.new_context(viewport={'width': 320, 'height': 568}, device_scale_factor=2, locale='ko-KR',
                             timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        p2 = ctx2.new_page()
        e2l, f2, pe2 = [], [], []
        p2.on('console', lambda m: e2l.append(m.text) if m.type == 'error' and 'HTTP response code' not in m.text and 'AudioContext' not in m.text else None)
        p2.on('pageerror', lambda e: pe2.append(str(e)) if 'AudioContext' not in str(e) else None)
        p2.on('requestfailed', lambda r: f2.append(r.url))
        p2.goto(BASE, wait_until='networkidle')
        p2.wait_for_timeout(800)
        p2.evaluate(V14.SEED_EMPTY, {})
        p2.wait_for_timeout(600)
        sd2 = p2.evaluate('() => window.__seed')
        cur2 = sd2['cur']
        day2 = sd2['day']
        p2.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        p2.wait_for_timeout(480)
        s320 = p2.evaluate(V14.EMPTY_JS)
        hl320 = V14.hint_lines_ok(s320, 1)
        clip = p2.evaluate(VT.CLIP_CHECK)
        line = p2.evaluate(VT.LINE_ANALYZE, '#screen')
        fails = []
        if not V14.empty_card_ok(s320, cur2, True, day2, 14.0625):
            fails.append('카드 모양: %s / %s' % (s320.get('title'), s320.get('calAria')))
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
            ok('라이브 320×568 글자 크게 빈 달 카드: 안내 한 줄 [%s] · 빠른 버튼 한 줄 · 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0' % hl320[1])
        else:
            bad('라이브 320 레이아웃 실패: %s' % fails[:4])
        p2.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        p2.wait_for_timeout(320)
        p2.screenshot(path=os.path.join(OUT, 'noah-daily-v1340-live-320.png'))
        p2.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'dark'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        p2.wait_for_timeout(460)
        r320 = p2.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        if not r320['textItems'] and not r320['borderItems']:
            ok('라이브 320 다크 대비 빈 달 카드(달력·안내·빠른 버튼) — 4.5:1 미만 0')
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
    print('1.34.0 라이브 검증 통과 (%d개)' % len(checks))
