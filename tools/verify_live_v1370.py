#!/usr/bin/env python3
"""NOAH Daily 1.37.0 라이브(GitHub Pages) 검증:
HTTP 200 (index·sw·js 7·css·dist·docs 1.37.0/1.36.0·자산 93) · sw 캐시 noah-daily-v1.37.0-1 · 앱 1.37.0 ·
healthy: data.js(새 저장 필드 0) · logic.js(변경 0 — moodMonthBounds·relativeDay) ·
app.js(변경 0 — 1.36.0 quicks 어제·그제 · .month-mood__quicks · 기존 CTA 클래스 5곳) ·
css(1.37.0 블록 `.month-mood__cta { justify-self: stretch; width: 100%; }` +
`@media (max-width: 385px)` `.mood-cal__dows, .mood-cal__grid { column-gap: clamp(1px, calc((100vw - 370px) / 6), 2.5px); }` ·
1.36.0·1.35.0 블록 유지 · large 396줄) · docs 라이브 반영 · dist 반영 ·
실행(390×844): 이번 달 빈 달 카드 CTA 「오늘 기분 남기기」 328×44px 전체 폭(빠른 버튼과 left/right 일치 · 라벨 가운데) ·
390 칸 44.56×44.56px 정사각형(달력 패딩 2px·간격 2px) · 빠른 버튼 → 시트 → 저장 → 「메모만 1일」 → 삭제 → 복귀 ·
‹ 두 달 전 빈 달 「이번 달 보기」 CTA 328px 전체 폭 → 클릭 → 이번 달 복귀 ·
다크 대비(CTA 9.48:1 · 안내 7.62:1 · 설명 8.40:1 · 감사 0) · 390 글자 크게 · 콘솔 0 ·
320×568 글자 크게: CTA 264×44px 전체 폭 · 칸 36.84×44.00px(gap 1px · 패딩 0 · 격자 264px) · 넘침 0 · 고아 줄 0 ·
경계 376·380·385·386: 44.00×44.00px 정사각형(gap 1 · 1.67 · 2.5 · 규칙 밖 2px) ·
대표 스크린샷: downloads/art/noah-daily-v1370-live-{empty,dark,320}.png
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
import v1310test as V11  # noqa: E402
import v1330test as V13  # noqa: E402
import v1340test as V14  # noqa: E402
import v1350test as V15  # noqa: E402
import v1360test as V16  # noqa: E402
import v1370test as V17  # noqa: E402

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
          'docs/v1.37.0.md', 'docs/v1.36.0.md'] + \
         ['assets/characters/%s.webp' % c for c in CHARS] + \
         ['assets/rooms/%s.webp' % r for r in ROOMS] + \
         ['assets/furniture/%s.webp' % a for a in FURN_ARTS] + \
         ['assets/wearables/%s.webp' % a for a in WEAR_ARTS]

issues, checks = [], []
HINT_TEXT = V14.HINT_TEXT
EMPTY_HINT = V14.EMPTY_HINT
EMPTY_PAST_DESC = V14.EMPTY_PAST_DESC
CUR_DESC_NEW = V16.CUR_DESC_NEW
CUR_DESC_OLD = V16.CUR_DESC_OLD
quicks_ok = V16.quicks_ok
cell320_new_ok = V16.cell320_new_ok
qinfo = V16.quicks_info
CTA_BLOCK = V17.CTA_BLOCK
CTA_JS = V17.CTA_JS
cta_full_ok = V17.cta_full_ok
cta_contrast = V17.cta_contrast
gap_num = V17.gap_num
boundary_ok = V17.boundary_ok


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

    _, sw = get('sw.js?v=1370')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.37.0-1' and './js/app.js' in sw and './js/logic.js' in sw and './css/style.css' in sw:
        ok('sw.js 라이브: 캐시 noah-daily-v1.37.0-1 · SHELL(app·logic·css) 포함')
    else:
        bad('sw.js 라이브 이상: %s' % (m.group(1) if m else '없음'))

    _, dj = get('js/data.js?v=1370')
    if ("version: '1.37.0'" in dj and 'schemaVersion: 2' in dj and "fontKey: 'noah-daily.font.v1'" in dj
            and not any(k in dj for k in ('emptyDesc', 'descTone', 'cellTall', 'calTall', 'quicks', 'ctaFull'))):
        ok('data.js 라이브: 버전 1.37.0 · schemaVersion 2 · 새 저장 필드 없음')
    else:
        bad('data.js 라이브 이상')

    _, lj = get('js/logic.js?v=1370')
    if ('var hasMood = !!(rec.mood && ND.moodByValue(Number(rec.mood)));' in lj
            and 'var hasMemo = !!(rec.note && String(rec.note).trim());' in lj
            and 'if (!hasMood && !hasMemo) return;' in lj
            and "if (diff === -2) return '그제';" in lj
            and 'moodMonthBounds: function' in lj and 'moodMonthCompare: function' in lj
            and 'setMood: function' in lj and 'setNote: function' in lj and 'clearLog: function' in lj
            and not any(k in lj for k in ('emptyDesc', 'descTone', 'cellTall', 'quicks.push', 'month-mood__cta'))):
        ok('logic.js 라이브: 1.37.0 변경 0 — 1.33.0 moodMonthBounds(hasMood·hasMemo)·relativeDay(어제/그제)와 기존 함수 그대로')
    else:
        bad('logic.js 라이브 내용 이상')

    _, aj = get('js/app.js?v=1370')
    if all(x in aj for x in ('1.36.0: 이번 달 빈 카드 빠른 버튼을 최근 지난날 2개(어제·그제)로 넓힘',
                             "if (tDay > 1) quicks.push({ key: L.addDays(tKey, -1), rel: '어제' });",
                             "if (tDay > 2) quicks.push({ key: L.addDays(tKey, -2), rel: '그제' });",
                             "if (!quicks.length) quicks.push({ key: tKey, rel: '' });",
                             "quicks.push({ key: info.sel + '-' + L.pad2(d.days), rel: '' });",
                             "'<div class=\"month-mood__quicks\">' + quicks.map(function (q) {",
                             'month-mood__quick', "'에 메모 남기기</button>';",
                             '<span class="month-mood__empty-desc">' + CUR_DESC_NEW + '</span>',
                             EMPTY_PAST_DESC, 'var emptyExtra = monthMoodCalendarHtml(info, d) +', EMPTY_HINT, HINT_TEXT,
                             'if (!d.total && memoOnly) {', 'id="month-mood-memo"',
                             'function monthMemoOnlyCount(y, m, last)', 'function monthMoodCalendarHtml',
                             'mood-cal__memo-dot', 'is-future')) \
            and CUR_DESC_OLD not in aj and 'var qKey = isCur ?' not in aj and aj.count('emptyExtra +') >= 2 \
            and '1.37.0' not in aj and aj.count('class="btn btn--soft btn--sm month-mood__cta"') == 5:
        ok('app.js 라이브: 1.37.0 변경 0 — quicks(어제·그제) + .month-mood__quicks 래퍼 · 기존 CTA 클래스 5곳 그대로')
    else:
        bad('app.js 라이브 내용 이상')

    _, cj = get('css/style.css?v=1370')
    n_large = sum(1 for ln in cj.split('\n') if ln.strip().startswith('html[data-font="large"]'))
    if (CTA_BLOCK in cj
            and '.month-mood__cta { justify-self: stretch; width: 100%; }' in cj
            and '.mood-cal__dows, .mood-cal__grid { column-gap: clamp(1px, calc((100vw - 370px) / 6), 2.5px); }' in cj
            and '1.36.0: 빈 달 빠른 버튼 2개(어제·그제) · 320 달력 칸 폭 최대화' in cj
            and '.month-mood__quicks { display: flex; flex-wrap: wrap; gap: 6px; }' in cj
            and '.mood-cal { padding-left: 0; padding-right: 0; }' in cj
            and '.mood-cal__dows, .mood-cal__grid { column-gap: 1px; }' in cj
            and '1.35.0: 빈 달 설명 글자 대비 보정 · 좁은 화면 기분 달력 칸 높이 44px' in cj
            and '.mood-cal__cell { aspect-ratio: auto; min-height: var(--tap); }' in cj
            and '.month-mood__quick { justify-self: start; min-height: var(--tap); }' in cj
            and '1.33.0: 빈 달 카드에서 메모만 있는 날 요약 · 기분 미니 달력' in cj
            and 'html[data-font="large"] .mood-cal__hint { font-size: 11.8125px; }' in cj
            and '1.28.0: 그 달의 기분 미니 달력' in cj and n_large == 396):
        ok('style.css 라이브: 1.37.0 블록(.month-mood__cta stretch · clamp column-gap 2.5px) · 1.36.0~1.28.0 유지 · html[data-font="large"] %d줄' % n_large)
    else:
        bad('style.css 라이브 내용 이상 (짝 %d줄)' % n_large)

    _, dd = get('docs/v1.37.0.md?v=1370')
    if all(x in dd for x in ('1.37.0', 'month-mood__cta', 'justify-self: stretch', 'width: 100%',
                             'clamp(1px, calc((100vw - 370px) / 6), 2.5px)', 'column-gap', '2.5px',
                             '44.00', '45.28', '44.56', '36.84', '43.84', '328', '264',
                             '빈 달', '기록 없음', EMPTY_PAST_DESC, CUR_DESC_NEW,
                             'aspect-ratio: auto', 'min-height: var(--tap)', 'max-width: 385px',
                             'month-mood--memo', 'month-mood__memo-only', 'monthMemoOnlyCount',
                             '메모만 1일', '점(•)은 메모만 있는 날', 'moodMonthBounds', 'hasMemo',
                             '5.76', '7.62', '9.48', '6.12', '8.40', 'schemaVersion 2',
                             'v1330test', 'v1340test', 'v1350test', 'v1360test', 'v1370test', '한계')):
        ok('docs/v1.37.0.md 라이브 반영')
    else:
        bad('docs/v1.37.0.md 라이브 내용 부족')
    _, d36 = get('docs/v1.36.0.md?v=1370')
    if '1.36.0' in d36 and 'month-mood__quicks' in d36 and '기록 없음' in d36:
        ok('docs/v1.36.0.md 라이브 유지')
    else:
        bad('docs/v1.36.0.md 라이브 이상')

    _, dh = get('dist/noah-daily.html?v=1370')
    if ("version: '1.37.0'" in dh and CUR_DESC_NEW in dh and CUR_DESC_OLD not in dh
            and CTA_BLOCK in dh
            and '.month-mood__cta { justify-self: stretch; width: 100%; }' in dh
            and '.mood-cal__dows, .mood-cal__grid { column-gap: clamp(1px, calc((100vw - 370px) / 6), 2.5px); }' in dh
            and '1.36.0: 빈 달 빠른 버튼 2개(어제·그제) · 320 달력 칸 폭 최대화' in dh
            and '.month-mood__quicks { display: flex; flex-wrap: wrap; gap: 6px; }' in dh
            and '.mood-cal__cell { aspect-ratio: auto; min-height: var(--tap); }' in dh
            and "rel: '그제'" in dh and "'<div class=\"month-mood__quicks\">'" in dh
            and 'month-mood__quick' in dh and EMPTY_PAST_DESC in dh and EMPTY_HINT in dh
            and 'month-mood--memo' in dh and 'id="month-mood-memo"' in dh and HINT_TEXT in dh and 'is-future' in dh):
        ok('dist 단일 파일 라이브 1.37.0 · CTA 전체 폭·clamp 간격 CSS · 1.36.0/1.35.0 기능 포함 · 옛 문구 없음')
    else:
        bad('dist 라이브 내용 이상')


def live_browser():
    print('· 2. 라이브 실행 — 390 CTA 전체 폭·정사각형 유지·320 36.84×44·경계 376~385·다크 대비')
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
        qexp = V14.expect_quicks(sd, cur, True)

        # 이번 달 빈 달 카드 — CTA 전체 폭 328
        s0 = page.evaluate(V14.EMPTY_JS)
        c0 = page.evaluate(V15.CELL_JS)
        m0 = page.evaluate(CTA_JS)
        dl0 = V15.desc_lines_ok(s0['descLines'])
        dc0 = V15.desc_contrast(s0)
        hc0, qc0 = V14.hint_contrast(s0), V14.quick_contrast(s0)
        cc0 = cta_contrast(m0)
        hl0 = V14.hint_lines_ok(s0, 1)
        qok0, qmsg0 = quicks_ok(s0, cur, True, day)
        cok0, cmsg0 = cta_full_ok(m0, 328, 12.5)
        if (s0['ver'] == '1.37.0' and s0['month'] == cur_lbl and s0['title'] == '이번 달 기분 기록이 아직 없어요'
                and s0['desc'] == CUR_DESC_NEW and V14.empty_card_ok(s0, cur, True, day) and qok0 and cok0 and dl0[0]
                and dc0 is not None and dc0 >= 4.5 and hc0 is not None and hc0 >= 4.5 and qc0 is not None and qc0 >= 4.5
                and cc0 is not None and cc0 >= 4.5 and hl0[0] and V15.square390_ok(c0) and abs(c0['cellMinH'] - 44.56) <= 0.6
                and c0['calPad'] == '8px 2px 6px' and c0['gridGap'] == '2px'):
            ok('라이브 이번 달 빈 달 카드: 버전 1.37.0 · 빠른 버튼 %d개 [%s] · CTA 「%s」 %.2f×%.0fpx 전체 폭(빠른 버튼과 좌우 일치 · 라벨 가운데 %.2fpx) · 390 칸 %.2f×%.2fpx 정사각형(패딩 %s·간격 %s) · 설명 %.2f:1 · 안내 %.2f:1 · 빠른 버튼 %.2f:1 · CTA %.2f:1'
               % (len(qexp), qmsg0, m0['txt'], m0['w'], m0['h'], m0['centerOff'], c0['cellMinW'], c0['cellMinH'], c0['calPad'], c0['gridGap'], dc0, hc0, qc0, cc0))
        else:
            bad('라이브 이번 달 빈 달 이상: ver %s / desc %r / quicks %s / cta %s %s (%.2f) / dc %s / hc %s / qc %s / cc %s / cell %s / pad %s'
                % (s0.get('ver'), s0.get('desc'), qmsg0, cok0, cmsg0, m0.get('w', 0), dc0, hc0, qc0, cc0, c0.get('cellMinH'), c0.get('calPad')))
        page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        page.wait_for_timeout(360)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1370-live-empty.png'))

        # 빠른 버튼(마지막=그제, 그다음 어제) → 시트 → 저장 → 「메모만 1일」 → 삭제 → 빈 달 카드 복귀
        for i in range(len(qexp) - 1, -1, -1):
            qkey, qlabel = qexp[i]
            page.click('#month-mood-mini .month-mood__quicks .month-mood__quick >> nth=%d' % i)
            page.wait_for_timeout(460)
            sh = page.evaluate(V14.SHEET_JS)
            sub = page.evaluate('(k) => ND.Logic.relativeDay(k)', qkey)
            page.fill('#modal-root #d-note', 'live v1370 ' + sub + ' 메모')
            page.click('#modal-root [data-act="diary-save"]')
            page.wait_for_timeout(600)
            m1 = page.evaluate(V13.MEMO_JS)
            if sh['open'] and sh['title'] == '기분과 한 줄 일기' and sh['sub'] == sub and V14.memo_after_save_ok(m1, cur, True, 1, day, [qkey]):
                ok('라이브 빠른 버튼 %d 「%s」 → 시트 「%s」 → 저장 → 메모 카드 「메모만 1일」·점 1곳(%s) 즉시 전환' % (i, qlabel, sub, qkey))
            else:
                bad('라이브 빠른 버튼 %d 저장 이상: sub %r / title %r / aria %r' % (i, sh.get('sub'), m1.get('title'), m1.get('calAria')))
            page.wait_for_timeout(2000)
            page.click('#month-mood-cal button[data-key="%s"]' % qkey)
            page.wait_for_timeout(460)
            page.click('#modal-root [data-act="diary-clear"]')
            page.wait_for_timeout(360)
            page.click('#modal-root [data-act="confirm-ok"]')
            page.wait_for_timeout(600)
            s2 = page.evaluate(V14.EMPTY_JS)
            m2 = page.evaluate(CTA_JS)
            qok2, qmsg2 = quicks_ok(s2, cur, True, day)
            cok2, cmsg2 = cta_full_ok(m2, 328, 12.5)
            if V14.empty_card_ok(s2, cur, True, day) and s2['desc'] == CUR_DESC_NEW and qok2 and cok2 and V15.desc_lines_ok(s2['descLines'])[0]:
                ok('라이브 메모(%s) 삭제 → 빈 달 카드 복귀 — 빠른 버튼 %d개 복귀 [%s] · CTA 다시 %.2fpx 전체 폭 · 설명 두 줄' % (qkey, len(qinfo(s2)), qmsg2, m2['w']))
            else:
                bad('라이브 메모 삭제 복귀 이상: desc %r / aria %r / quicks %s / cta %s %s (%.2f)' % (s2.get('desc'), s2.get('calAria'), qmsg2, cok2, cmsg2, m2.get('w', 0)))
            page.wait_for_timeout(2000)

        # ‹ 두 달 전 빈 달 — 과거 설명 · 말일 빠른 버튼 1개 · 「이번 달 보기」 CTA 328px 전체 폭 → 클릭 → 이번 달 복귀
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(500)
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(500)
        p2 = page.evaluate(V14.EMPTY_JS)
        cp2 = page.evaluate(V15.CELL_JS)
        mp2 = page.evaluate(CTA_JS)
        qokp, qmsgp = quicks_ok(p2, pm2, False, day)
        cokp, cmsgp = cta_full_ok(mp2, 328, 12.5)
        if (p2['month'] == pm2_lbl and p2['hasPastId'] and p2['desc'] == EMPTY_PAST_DESC
                and V14.empty_card_ok(p2, pm2, False, day) and qokp and cokp and mp2['txt'] == '이번 달 보기'
                and V15.square390_ok(cp2)):
            ok('라이브 ‹ 두 달 전 빈 달(%s): 과거 설명 그대로 · 빠른 버튼 1개 [%s] · 「이번 달 보기」 CTA %.2f×%.0fpx 전체 폭 · 390 칸 %.2f×%.2fpx 정사각형'
               % (pm2_lbl, qmsgp, mp2['w'], mp2['h'], cp2['cellMinW'], cp2['cellMinH']))
        else:
            bad('라이브 두 달 전 빈 달 이상: month %r / desc %r / quicks %s / cta %s %s (%.2f) / cells %s'
                % (p2.get('month'), p2.get('desc'), qmsgp, cokp, cmsgp, mp2.get('w', 0), cp2.get('cellMinH')))
        page.click('#month-mood-mini .month-mood__cta')
        page.wait_for_timeout(560)
        back = page.evaluate(V14.EMPTY_JS)
        if back['month'] == cur_lbl and back['hasEmpty'] and back['desc'] == CUR_DESC_NEW:
            ok('라이브 과거 달 「이번 달 보기」 CTA 클릭 → 이번 달 빈 달 카드 복귀')
        else:
            bad('라이브 과거 달 CTA 복귀 이상: month %r / desc %r' % (back.get('month'), back.get('desc')))

        # 다크 대비 + 대표 스크린샷
        page.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'dark'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        page.wait_for_timeout(520)
        r = page.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        s5 = page.evaluate(V14.EMPTY_JS)
        m5 = page.evaluate(CTA_JS)
        dc5 = V15.desc_contrast(s5)
        dhc, dqc = V14.hint_contrast(s5), V14.quick_contrast(s5)
        dcc5 = cta_contrast(m5)
        if not r['textItems'] and not r['borderItems'] and dc5 is not None and dc5 >= 4.5 and dhc is not None and dhc >= 4.5 and dqc is not None and dqc >= 4.5 and dcc5 is not None and dcc5 >= 4.5:
            ok('라이브 다크 대비 빈 달 카드(설명 %.2f:1 · 안내 %.2f:1 · 빠른 버튼 %.2f:1 · CTA %.2f:1 · 글자·테두리 4.5:1 미만 0)' % (dc5, dhc, dqc, dcc5))
        else:
            bad('라이브 다크 대비 빈 달 — %s / 설명 %s / 안내 %s / 빠른 버튼 %s / CTA %s' % (V11.fmt_fails(r), dc5, dhc, dqc, dcc5))
        page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        page.wait_for_timeout(360)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1370-live-dark.png'))

        # 390 글자 크게 (라이트)
        page.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        page.wait_for_timeout(500)
        s7 = page.evaluate(V14.EMPTY_JS)
        m7 = page.evaluate(CTA_JS)
        dl7 = V15.desc_lines_ok(s7['descLines'])
        hl7 = V14.hint_lines_ok(s7, 1)
        lp7 = page.evaluate(VT.CLIP_CHECK)
        qok7, qmsg7 = quicks_ok(s7, cur, True, day, 14.0625)
        cok7, cmsg7 = cta_full_ok(m7, 328, 14.0625)
        if V14.empty_card_ok(s7, cur, True, day, 14.0625) and qok7 and cok7 and dl7[0] and hl7[0] and lp7['sw'] <= lp7['cw'] and V15.desc_contrast(s7) >= 4.5:
            ok('라이브 390 라이트 글자 크게: 빠른 버튼 %d개 [%s] · CTA %.2f×%.0fpx 전체 폭 한 줄(%.4gpx) · 설명 두 줄 균형 [%s] · 안내 한 줄 · 넘침 0'
               % (len(qexp), qmsg7, m7['w'], m7['h'], m7['fs'], dl7[1]))
        else:
            bad('라이브 390 글자 크게 이상: %s / %s / %s / cta %s %s (%.2f) / quicks %s' % (dl7[1], hl7[1], lp7, cok7, cmsg7, m7.get('w', 0), qmsg7))
        page.evaluate("() => ND.Storage.setFontPref('normal')")

        if not errs and not page_errs and not [u for u in failed if 'favicon' not in u]:
            ok('라이브 390 콘솔·페이지·요청 오류 0')
        else:
            bad('라이브 390 오류: %s %s %s' % (errs[:2], page_errs[:2], failed[:2]))
        ctx.close()

        # 320 × 568 글자 크게 — CTA 264 전체 폭 · 칸 36.84×44 · 다크 대비 · 대표 스크린샷
        ctx2 = b.new_context(viewport={'width': 320, 'height': 568}, device_scale_factor=2, locale='ko-KR',
                             timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        p2b = ctx2.new_page()
        e2l, f2, pe2 = [], [], []
        p2b.on('console', lambda m: e2l.append(m.text) if m.type == 'error' and 'HTTP response code' not in m.text and 'AudioContext' not in m.text else None)
        p2b.on('pageerror', lambda e: pe2.append(str(e)) if 'AudioContext' not in str(e) else None)
        p2b.on('requestfailed', lambda r: f2.append(r.url))
        p2b.goto(BASE, wait_until='networkidle')
        p2b.wait_for_timeout(800)
        p2b.evaluate(V14.SEED_EMPTY, {})
        p2b.wait_for_timeout(600)
        sd2 = p2b.evaluate('() => window.__seed')
        cur2 = sd2['cur']
        day2 = sd2['day']
        qexp2 = V14.expect_quicks(sd2, cur2, True)
        p2b.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        p2b.wait_for_timeout(480)
        s320 = p2b.evaluate(V14.EMPTY_JS)
        c320 = p2b.evaluate(V15.CELL_JS)
        m320 = p2b.evaluate(CTA_JS)
        dl320 = V15.desc_lines_ok(s320['descLines'])
        hl320 = V14.hint_lines_ok(s320, 1)
        clip = p2b.evaluate(VT.CLIP_CHECK)
        line = p2b.evaluate(VT.LINE_ANALYZE, '#screen')
        qok320, qmsg320 = quicks_ok(s320, cur2, True, day2, 14.0625)
        cok320, cmsg320 = cta_full_ok(m320, 264, 14.0625)
        ok320c, why320 = cell320_new_ok(c320)
        fails = []
        if not V14.empty_card_ok(s320, cur2, True, day2, 14.0625):
            fails.append('카드 모양: %s / %s' % (s320.get('title'), s320.get('calAria')))
        if not qok320:
            fails.append('빠른 버튼: %s' % qmsg320)
        if not cok320:
            fails.append('CTA: %s (%.2f)' % (cmsg320, m320.get('w', 0)))
        if not dl320[0]:
            fails.append('설명 줄: %s' % dl320[1])
        if not hl320[0]:
            fails.append('안내 줄: %s' % hl320[1])
        if not ok320c:
            fails.append('320 칸: %s %s' % (why320, {k: c320.get(k) for k in ('cellMinW', 'cellMinH', 'calPad', 'gridGap', 'gridW', 'rowH', 'overlap', 'inside', 'shapeOk', 'maxTheoryW')}))
        if clip['sw'] > clip['cw']:
            fails.append('scrollW %s>%s' % (clip['sw'], clip['cw']))
        if clip['over']:
            fails.append('over:%s' % clip['over'][:2])
        if line['orphans']:
            fails.append('orph:%s' % [(o['cls'][:18], o['last']) for o in line['orphans'][:2]])
        if line['mids']:
            fails.append('mid:%s' % [(m['cls'][:18], m['text'][:12]) for m in line['mids'][:2]])
        if not fails:
            ok('라이브 320×568 글자 크게 빈 달 카드: CTA %.2f×%.0fpx 전체 폭(빠른 버튼과 일치) · 칸 %.2f×%.2fpx(폭 이론 %.2fpx의 %.1f%% · gap 1px · 패딩 %s · 격자 %.0fpx) · 빠른 버튼 %d개 [%s] · 설명 두 줄 [%s] · 안내 한 줄 · 넘침 0 · 고아 줄 0'
               % (m320['w'], m320['h'], c320['cellMinW'], c320['cellMinH'], c320['maxTheoryW'], c320['cellMinW'] / c320['maxTheoryW'] * 100,
                  c320['calPad'], c320['gridW'], len(qexp2), qmsg320, dl320[1]))
        else:
            bad('라이브 320 레이아웃 실패: %s' % fails[:4])
        p2b.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        p2b.wait_for_timeout(320)
        p2b.screenshot(path=os.path.join(OUT, 'noah-daily-v1370-live-320.png'))
        p2b.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'dark'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        p2b.wait_for_timeout(460)
        r320 = p2b.evaluate(VT.AUDIT_JS, {'root': '#screen'})
        if not r320['textItems'] and not r320['borderItems']:
            ok('라이브 320 다크 대비 빈 달 카드(설명·달력·안내·빠른 버튼·CTA) — 4.5:1 미만 0')
        else:
            bad('라이브 320 다크 대비 — %s' % V11.fmt_fails(r320))
        p2b.evaluate("() => ND.Storage.setFontPref('normal')")
        if not e2l and not pe2 and not [u for u in f2 if 'favicon' not in u]:
            ok('라이브 320 콘솔·페이지·요청 오류 0')
        else:
            bad('라이브 320 오류: %s %s %s' % (e2l[:2], pe2[:2], f2[:2]))
        ctx2.close()

        # 경계 376·380·385·386 라이브
        bres = {}
        for w in (376, 380, 385, 386):
            ctx3 = b.new_context(viewport={'width': w, 'height': 700}, device_scale_factor=2, locale='ko-KR',
                                 timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
            pg3 = ctx3.new_page()
            pg3.goto(BASE, wait_until='networkidle')
            pg3.wait_for_timeout(800)
            pg3.evaluate(V14.SEED_EMPTY, {})
            pg3.wait_for_timeout(600)
            bres[w] = pg3.evaluate(V15.CELL_JS)
            ctx3.close()
        wf = {}
        for w, c in bres.items():
            bok, why = boundary_ok(c, w)
            if not bok:
                wf[w] = (why, round(c.get('cellMinW', 0), 2), round(c.get('cellMinH', 0), 2), c.get('gridGap'), c.get('calPad'))
        if not wf:
            ok('라이브 경계: 376 %.2f×%.2f(gap %.2fpx) · 380 %.2f×%.2f(gap %.2fpx) · 385 %.2f×%.2f(gap %.2fpx) · 386 %.2f×%.2f(규칙 밖 패딩 2px·gap 2px) — 모두 44.00 정사각형 · 겹침 0 · 넘침 0'
               % (bres[376]['cellMinW'], bres[376]['cellMinH'], gap_num(bres[376]),
                  bres[380]['cellMinW'], bres[380]['cellMinH'], gap_num(bres[380]),
                  bres[385]['cellMinW'], bres[385]['cellMinH'], gap_num(bres[385]),
                  bres[386]['cellMinW'], bres[386]['cellMinH']))
        else:
            bad('라이브 경계 이상: %s' % wf)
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
    print('1.37.0 라이브 검증 통과 (%d개)' % len(checks))
