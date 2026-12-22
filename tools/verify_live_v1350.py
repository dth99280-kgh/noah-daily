#!/usr/bin/env python3
"""NOAH Daily 1.35.0 라이브(GitHub Pages) 검증:
HTTP 200 (index·sw·js 7·css·dist·docs 1.35.0/1.34.0·자산 93) · sw 캐시 noah-daily-v1.35.0-1 · 앱 1.35.0 ·
healthy: data.js(새 저장 필드 0) · logic.js(변경 0 — moodMonthBounds) ·
app.js(새 이번 달 빈 설명 「오늘 기분이나 메모를 남기면 이번 달 기록이 여기에 보여요.」 · 옛 문구 없음 · 과거 빈 달 설명 · month-mood__quick 유지) ·
css(1.35.0 블록 `.month-mood__empty-desc --text-soft` + `@media (max-width: 385px)` `.mood-cal__cell { aspect-ratio: auto; min-height: var(--tap); }` · large 396줄) ·
docs 라이브 반영 · dist 반영 ·
실행(390×844): 이번 달 빈 달 카드(새 설명 두 줄 균형 15/17자 · 라이트 대비 6.12:1 · 390 칸 44.56×44.56px 정사각형 · aria 「기록 없음 · 오늘 …」 · 안내 한 줄 5.76:1 · 빠른 버튼 44px) ·
빠른 버튼 → 시트 → 저장 → 「메모만 1일」 → 삭제 → 빈 달 카드 복귀 · ‹ 두 달 전 빈 달(과거 설명) ·
다크 대비(빈 달 설명 8.40:1 · 안내 7.62:1 · 빠른 버튼 9.48:1 · 감사 0) · 390 글자 크게 · 콘솔 0 ·
320×568 글자 크게: 칸 35.42×44.00px(높이 44 달성 · 폭 7열 한계 37.71) · 새 설명 두 줄 균형 · 안내 한 줄 · 넘침 0 · 고아 줄 0 · 다크 대비 0 ·
대표 스크린샷: downloads/art/noah-daily-v1350-live-{empty,dark,320}.png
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
import v1310test as V11  # noqa: E402
import v1330test as V13  # noqa: E402
import v1340test as V14  # noqa: E402
import v1350test as V15  # noqa: E402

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
          'docs/v1.35.0.md', 'docs/v1.34.0.md'] + \
         ['assets/characters/%s.webp' % c for c in CHARS] + \
         ['assets/rooms/%s.webp' % r for r in ROOMS] + \
         ['assets/furniture/%s.webp' % a for a in FURN_ARTS] + \
         ['assets/wearables/%s.webp' % a for a in WEAR_ARTS]

issues, checks = [], []
HINT_TEXT = V14.HINT_TEXT
EMPTY_HINT = V14.EMPTY_HINT
EMPTY_PAST_DESC = V14.EMPTY_PAST_DESC
CUR_DESC_NEW = V15.CUR_DESC_NEW
CUR_DESC_OLD = V15.CUR_DESC_OLD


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

    _, sw = get('sw.js?v=1350')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.35.0-1' and './js/app.js' in sw and './js/logic.js' in sw and './css/style.css' in sw:
        ok('sw.js 라이브: 캐시 noah-daily-v1.35.0-1 · SHELL(app·logic·css) 포함')
    else:
        bad('sw.js 라이브 이상: %s' % (m.group(1) if m else '없음'))

    _, dj = get('js/data.js?v=1350')
    if ("version: '1.35.0'" in dj and 'schemaVersion: 2' in dj and "fontKey: 'noah-daily.font.v1'" in dj
            and not any(k in dj for k in ('emptyDesc', 'descTone', 'cellTall', 'calTall'))):
        ok('data.js 라이브: 버전 1.35.0 · schemaVersion 2 · 새 저장 필드 없음')
    else:
        bad('data.js 라이브 이상')

    _, lj = get('js/logic.js?v=1350')
    if ('var hasMood = !!(rec.mood && ND.moodByValue(Number(rec.mood)));' in lj
            and 'var hasMemo = !!(rec.note && String(rec.note).trim());' in lj
            and 'if (!hasMood && !hasMemo) return;' in lj
            and 'moodMonthBounds: function' in lj and 'moodMonthCompare: function' in lj
            and 'setMood: function' in lj and 'setNote: function' in lj and 'clearLog: function' in lj
            and not any(k in lj for k in ('emptyDesc', 'descTone', 'cellTall'))):
        ok('logic.js 라이브: 1.35.0 변경 0 — 1.33.0 moodMonthBounds(hasMood·hasMemo)와 기존 함수 그대로')
    else:
        bad('logic.js 라이브 내용 이상')

    _, aj = get('js/app.js?v=1350')
    if all(x in aj for x in ('1.35.0: 이번 달 빈 카드 설명도 메모 진입을 함께 안내',
                             '<span class="month-mood__empty-desc">' + CUR_DESC_NEW + '</span>',
                             EMPTY_PAST_DESC, 'month-mood__quick', "일에 메모 남기기</button>';",
                             'var emptyExtra = monthMoodCalendarHtml(info, d) +', EMPTY_HINT, HINT_TEXT,
                             'if (!d.total && memoOnly) {', 'id="month-mood-memo"',
                             'function monthMemoOnlyCount(y, m, last)', 'function monthMoodCalendarHtml',
                             'mood-cal__memo-dot', 'is-future')) \
            and CUR_DESC_OLD not in aj and aj.count('emptyExtra +') >= 2:
        ok('app.js 라이브: 이번 달 빈 카드 새 설명 · 옛 문구 없음 · 과거 빈 달 설명·1.34.0 빠른 버튼/달력·1.33.0~1.28.0 유지')
    else:
        bad('app.js 라이브 내용 이상')

    _, cj = get('css/style.css?v=1350')
    n_large = sum(1 for ln in cj.split('\n') if ln.strip().startswith('html[data-font="large"]'))
    if ('1.35.0: 빈 달 설명 글자 대비 보정 · 좁은 화면 기분 달력 칸 높이 44px' in cj
            and '.month-mood__empty-desc { color: var(--text-soft); }' in cj
            and '@media (max-width: 385px) {' in cj
            and '.mood-cal__cell { aspect-ratio: auto; min-height: var(--tap); }' in cj
            and '1.34.0: 빈 달 카드에서 지난날 메모 남기기 — 미니 달력 · 빠른 버튼' in cj
            and '.month-mood__quick { justify-self: start; min-height: var(--tap); }' in cj
            and '1.33.0: 빈 달 카드에서 메모만 있는 날 요약 · 기분 미니 달력' in cj
            and '.month-mood--memo .month-mood__empty-desc { color: var(--text-soft); }' in cj
            and 'html[data-font="large"] .mood-cal__hint { font-size: 11.8125px; }' in cj
            and '1.28.0: 그 달의 기분 미니 달력' in cj and n_large == 396):
        ok('style.css 라이브: 1.35.0 블록(--text-soft · @media 385px aspect-ratio auto/min-height 44) · 1.34.0~1.28.0 유지 · html[data-font="large"] %d줄' % n_large)
    else:
        bad('style.css 라이브 내용 이상 (짝 %d줄)' % n_large)

    _, dd = get('docs/v1.35.0.md?v=1350')
    if all(x in dd for x in ('1.35.0', 'month-mood__quick', '빈 달', '기록 없음', '날짜를 눌러 그날 기록을 남겨요',
                             EMPTY_PAST_DESC, CUR_DESC_NEW, 'aspect-ratio: auto', 'min-height: var(--tap)',
                             'max-width: 385px', '35.42', 'month-mood--memo', 'month-mood__memo-only', 'monthMemoOnlyCount',
                             '메모만 1일', '점(•)은 메모만 있는 날', 'moodMonthBounds', 'hasMemo',
                             '5.76', '7.62', '9.48', '6.12', '8.40', 'schemaVersion 2', 'v1330test', 'v1340test', 'v1350test', '한계')):
        ok('docs/v1.35.0.md 라이브 반영')
    else:
        bad('docs/v1.35.0.md 라이브 내용 부족')
    _, d34 = get('docs/v1.34.0.md?v=1350')
    if '1.34.0' in d34 and 'month-mood__quick' in d34 and '기록 없음' in d34:
        ok('docs/v1.34.0.md 라이브 유지')
    else:
        bad('docs/v1.34.0.md 라이브 이상')

    _, dh = get('dist/noah-daily.html?v=1350')
    if ("version: '1.35.0'" in dh and CUR_DESC_NEW in dh and CUR_DESC_OLD not in dh
            and '@media (max-width: 385px)' in dh and '.mood-cal__cell { aspect-ratio: auto; min-height: var(--tap); }' in dh
            and 'month-mood__quick' in dh and EMPTY_PAST_DESC in dh and EMPTY_HINT in dh
            and 'month-mood--memo' in dh and 'id="month-mood-memo"' in dh and HINT_TEXT in dh and 'is-future' in dh):
        ok('dist 단일 파일 라이브 1.35.0 · 새 설명·385px 높이 44px · 1.34.0/1.33.0 기능 포함 · 옛 문구 없음')
    else:
        bad('dist 라이브 내용 이상')


def live_browser():
    print('· 2. 라이브 실행 — 새 설명·390 정사각형 유지·320 높이 44px·다크 대비')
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
        cur, pm2, day = sd['cur'], sd['pm2'], sd['day']
        cur_lbl = cur[:4] + '년 ' + str(int(cur[5:7])) + '월'
        pm2_lbl = pm2[:4] + '년 ' + str(int(pm2[5:7])) + '월'
        qkey, qlabel = V14.expect_quick(sd, cur, True)

        # 이번 달 빈 달 카드
        s0 = page.evaluate(V14.EMPTY_JS)
        c0 = page.evaluate(V15.CELL_JS)
        dl0 = V15.desc_lines_ok(s0['descLines'])
        dc0 = V15.desc_contrast(s0)
        hc0, qc0 = V14.hint_contrast(s0), V14.quick_contrast(s0)
        hl0 = V14.hint_lines_ok(s0, 1)
        if (s0['ver'] == '1.35.0' and s0['month'] == cur_lbl and s0['title'] == '이번 달 기분 기록이 아직 없어요'
                and s0['desc'] == CUR_DESC_NEW and V14.empty_card_ok(s0, cur, True, day) and dl0[0]
                and dc0 is not None and dc0 >= 4.5 and hc0 is not None and hc0 >= 4.5 and qc0 is not None and qc0 >= 4.5
                and hl0[0] and V15.square390_ok(c0) and abs(c0['cellMinH'] - 44.56) <= 0.6):
            ok('라이브 이번 달 빈 달 카드: 버전 1.35.0 · 새 설명 두 줄 [%s] · 대비 %.2f:1 · 390 칸 %.2f×%.2fpx 정사각형 · '
               'aria 「%s」 · 안내 한 줄 %.2f:1 · 빠른 버튼 「%s」 44px(%.2f:1)'
               % (dl0[1], dc0, c0['cellMinW'], c0['cellMinH'], s0['calAria'], hc0, qlabel, qc0))
        else:
            bad('라이브 이번 달 빈 달 이상: ver %s / desc %r / lines %s / dc %s / hc %s / qc %s / cell %s / ok %s'
                % (s0.get('ver'), s0.get('desc'), dl0[1], dc0, hc0, qc0, c0.get('cellMinH'), V14.empty_card_ok(s0, cur, True, day)))
        page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        page.wait_for_timeout(360)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1350-live-empty.png'))

        # 빠른 버튼 → 메모 저장 → 「메모만 1일」 → 삭제 → 빈 달 카드 복귀
        page.click('#month-mood-mini .month-mood__quick')
        page.wait_for_timeout(460)
        sh0 = page.evaluate(V14.SHEET_JS)
        page.fill('#modal-root #d-note', 'live v1350 빈 달 메모')
        page.click('#modal-root [data-act="diary-save"]')
        page.wait_for_timeout(600)
        m1 = page.evaluate(V13.MEMO_JS)
        if sh0['open'] and sh0['title'] == '기분과 한 줄 일기' and V14.memo_after_save_ok(m1, cur, True, 1, day, [qkey]):
            ok('라이브 빠른 버튼 → 시트 → 메모 저장 → v1.33.0 메모 카드 「메모만 1일」·점 1곳(%s) 즉시 전환' % qkey)
        else:
            bad('라이브 빠른 버튼 저장 이상: sh %s / title %r / aria %r' % (sh0.get('open'), m1.get('title'), m1.get('calAria')))
        page.wait_for_timeout(2000)
        page.click('#month-mood-cal button[data-key="%s"]' % qkey)
        page.wait_for_timeout(460)
        page.click('#modal-root [data-act="diary-clear"]')
        page.wait_for_timeout(360)
        page.click('#modal-root [data-act="confirm-ok"]')
        page.wait_for_timeout(600)
        s2 = page.evaluate(V14.EMPTY_JS)
        if V14.empty_card_ok(s2, cur, True, day) and s2['desc'] == CUR_DESC_NEW and V15.desc_lines_ok(s2['descLines'])[0]:
            ok('라이브 메모 삭제 → 빈 달 카드 복귀 — 새 설명 두 줄·빠른 버튼·달력 「기록 없음」 aria 복귀')
        else:
            bad('라이브 메모 삭제 복귀 이상: desc %r / aria %r' % (s2.get('desc'), s2.get('calAria')))
        page.wait_for_timeout(2000)

        # ‹ 두 달 전 빈 달(과거 설명 그대로 · 390 정사각형)
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(500)
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(500)
        p2 = page.evaluate(V14.EMPTY_JS)
        cp2 = page.evaluate(V15.CELL_JS)
        if (p2['month'] == pm2_lbl and p2['hasPastId'] and p2['desc'] == EMPTY_PAST_DESC
                and V14.empty_card_ok(p2, pm2, False, day) and V15.square390_ok(cp2)):
            ok('라이브 ‹ 두 달 전 빈 달(%s): 과거 설명 「%s」 그대로 · 390 칸 %.2f×%.2fpx 정사각형'
               % (pm2_lbl, EMPTY_PAST_DESC, cp2['cellMinW'], cp2['cellMinH']))
        else:
            bad('라이브 두 달 전 빈 달 이상: month %r / desc %r / cells %s' % (p2.get('month'), p2.get('desc'), cp2.get('cellMinH')))
        page.click('#month-mood-mini [data-act="mood-month-current"]')
        page.wait_for_timeout(520)

        # 다크 대비 + 대표 스크린샷
        page.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'dark'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        page.wait_for_timeout(520)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        s5 = page.evaluate(V14.EMPTY_JS)
        dc5 = V15.desc_contrast(s5)
        dhc, dqc = V14.hint_contrast(s5), V14.quick_contrast(s5)
        if not r['textItems'] and not r['borderItems'] and dc5 is not None and dc5 >= 4.5 and dhc is not None and dhc >= 4.5 and dqc is not None and dqc >= 4.5:
            ok('라이브 다크 대비 빈 달 카드(설명 %.2f:1 · 안내 %.2f:1 · 빠른 버튼 %.2f:1 · 글자·테두리 4.5:1 미만 0)' % (dc5, dhc, dqc))
        else:
            bad('라이브 다크 대비 빈 달 — %s / 설명 %s / 안내 %s / 빠른 버튼 %s' % (V11.fmt_fails(r), dc5, dhc, dqc))
        page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        page.wait_for_timeout(360)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1350-live-dark.png'))

        # 390 글자 크게 (라이트)
        page.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        page.wait_for_timeout(500)
        s7 = page.evaluate(V14.EMPTY_JS)
        dl7 = V15.desc_lines_ok(s7['descLines'])
        hl7 = V14.hint_lines_ok(s7, 1)
        lp7 = page.evaluate(VT.CLIP_CHECK)
        if V14.empty_card_ok(s7, cur, True, day, 14.0625) and dl7[0] and hl7[0] and lp7['sw'] <= lp7['cw'] and V15.desc_contrast(s7) >= 4.5:
            ok('라이브 390 라이트 글자 크게: 새 설명 두 줄 균형 [%s] · 제목 14.0625px · 안내 11.8125px 한 줄 · 빠른 버튼 14.0625px 한 줄 · 넘침 0' % dl7[1])
        else:
            bad('라이브 390 글자 크게 이상: %s / %s / %s' % (dl7[1], hl7[1], lp7))
        page.evaluate("() => ND.Storage.setFontPref('normal')")

        if not errs and not page_errs and not [u for u in failed if 'favicon' not in u]:
            ok('라이브 390 콘솔·페이지·요청 오류 0')
        else:
            bad('라이브 390 오류: %s %s %s' % (errs[:2], page_errs[:2], failed[:2]))
        ctx.close()

        # 320 × 568 글자 크게 — 달력 칸 높이 44px · 새 설명 두 줄 · 다크 대비 · 대표 스크린샷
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
        c320 = p2.evaluate(V15.CELL_JS)
        dl320 = V15.desc_lines_ok(s320['descLines'])
        hl320 = V14.hint_lines_ok(s320, 1)
        clip = p2.evaluate(VT.CLIP_CHECK)
        line = p2.evaluate(VT.LINE_ANALYZE, '#screen')
        fails = []
        if not V14.empty_card_ok(s320, cur2, True, day2, 14.0625):
            fails.append('카드 모양: %s / %s' % (s320.get('title'), s320.get('calAria')))
        if not dl320[0]:
            fails.append('설명 줄: %s' % dl320[1])
        if not hl320[0]:
            fails.append('안내 줄: %s' % hl320[1])
        if not V15.tall320_ok(c320):
            fails.append('320 칸: %s' % {k: c320.get(k) for k in ('cellMinW', 'cellMinH', 'rowH', 'overlap', 'inside', 'shapeOk', 'maxTheoryW')})
        if clip['sw'] > clip['cw']:
            fails.append('scrollW %s>%s' % (clip['sw'], clip['cw']))
        if clip['over']:
            fails.append('over:%s' % clip['over'][:2])
        if line['orphans']:
            fails.append('orph:%s' % [(o['cls'][:18], o['last']) for o in line['orphans'][:2]])
        if line['mids']:
            fails.append('mid:%s' % [(m['cls'][:18], m['text'][:12]) for m in line['mids'][:2]])
        if not fails:
            ok('라이브 320×568 글자 크게 빈 달 카드: 칸 %.2f×%.2fpx(높이 44 · 최대 이론 폭 %.2fpx<44) · 새 설명 두 줄 [%s] · 안내 한 줄 · 넘침 0 · 고아 줄 0'
               % (c320['cellMinW'], c320['cellMinH'], c320['maxTheoryW'], dl320[1]))
        else:
            bad('라이브 320 레이아웃 실패: %s' % fails[:4])
        p2.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        p2.wait_for_timeout(320)
        p2.screenshot(path=os.path.join(OUT, 'noah-daily-v1350-live-320.png'))
        p2.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'dark'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        p2.wait_for_timeout(460)
        r320 = p2.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        if not r320['textItems'] and not r320['borderItems']:
            ok('라이브 320 다크 대비 빈 달 카드(설명·달력·안내·빠른 버튼) — 4.5:1 미만 0')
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
    print('1.35.0 라이브 검증 통과 (%d개)' % len(checks))
