#!/usr/bin/env python3
"""NOAH Daily 1.24.0 라이브(GitHub Pages) 검증:
HTTP 200 (index·sw·js 7·css·dist·docs 1.24.0/레퍼런스·치비 자산 5+9+40+39) · sw 캐시 noah-daily-v1.24.0-1 · 앱 버전 1.24.0 ·
healthy: data.js(fontKey) · storage.js(getFontPref·setFontPref·getSnapshotInfo·clearSnapshot) · app.js(applyTheme data-font·set-font·snapshot-open·snap-undo-apply·modalSnapUndo) ·
css(1.24.0 글자 크게 블록·html[data-font="large"] 짝·seg--font) · docs 2개 라이브 반영 · dist 반영 ·
실행: 다크(글자 크게) 홈·설정(스냅샷 없음/있음)·되돌리기 빈 시트·확인 시트·백업 미리보기 대비 미달 0 (라이트 토큰 그대로) ·
설정 「글자 크기」 보통/크게 44px → 즉시 data-font="large"·body 16.875px → 새로고침 유지 ·
백업 「덮어쓰기」 → 스냅샷 줄(시각·요약) → 확인 시트(취소/되돌리기) → 「취소」 그대로 → 「되돌리기」 복원·토스트·스냅샷 소비·글자 크기 유지 ·
320 넘침 0 · 고아 줄 0 · 하단 버튼 44px 한 줄 · 콘솔·페이지·요청 오류 0 ·
대표 스크린샷: downloads/art/noah-daily-v1240-live-{settings-large,snapundo,home-large}.png + settings-large-320.png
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
import v1230test as VT  # noqa: E402  (같은 프로젝트의 시드·감사 JS 재사용)
import v1240test as V4  # noqa: E402  (FONT_JS 재사용)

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
          'docs/v1.24.0.md', 'docs/v1.24.0-references.md'] + \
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
        ok('HTTP 200: 셸·js 7·css·dist·docs 2개 + 치비 자산 %d개 (캐릭터 5·방 9·가구 40·착용 39)' % (len(ASSETS) - 15))
    else:
        bad('HTTP 실패 %d: %s' % (len(bad_req), bad_req[:6]))

    _, sw = get('sw.js?v=1240')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.24.0-1' and './js/app.js' in sw and './js/logic.js' in sw and './css/style.css' in sw:
        ok('sw.js 라이브: 캐시 noah-daily-v1.24.0-1 · SHELL(app·logic·sharecard·css) 포함')
    else:
        bad('sw.js 라이브 이상: %s' % (m.group(1) if m else '없음'))

    _, dj = get('js/data.js?v=1240')
    if ("version: '1.24.0'" in dj and "fontKey: 'noah-daily.font.v1'" in dj
            and "backupMetaKey: 'noah-daily.backup-meta.v1'" in dj and 'schemaVersion: 2' in dj):
        ok('data.js 라이브: 버전 1.24.0 · fontKey 별도 키 · backupMetaKey · schemaVersion 2')
    else:
        bad('data.js 라이브 이상')

    _, sj = get('js/storage.js?v=1240')
    if ('getFontPref: function' in sj and 'setFontPref: function' in sj and 'getSnapshotInfo: function' in sj
            and 'clearSnapshot: function' in sj and 'ND.APP.fontKey' in sj):
        ok('storage.js 라이브: getFontPref·setFontPref(별도 fontKey) · getSnapshotInfo·clearSnapshot')
    else:
        bad('storage.js 라이브 내용 이상')

    _, aj = get('js/app.js?v=1240')
    if ("setAttribute('data-font'" in aj and "field__label\">글자 크기" in aj and 'function modalSnapUndo' in aj
            and "data-act=\"snap-undo-apply\"" in aj and '직전 기록으로 되돌리기' in aj and 'St.getSnapshotInfo()' in aj):
        ok('app.js 라이브: applyTheme data-font · 설정 글자 크기 · modalSnapUndo · snapshot-open·snap-undo-apply')
    else:
        bad('app.js 라이브 내용 이상')

    _, cj = get('css/style.css?v=1240')
    n_large = sum(1 for ln in cj.split('\n') if ln.strip().startswith('html[data-font="large"]'))
    if ('1.24.0: 글자 크기 선택' in cj and 'html[data-font="large"] body { font-size: 16.875px; }' in cj
            and '.seg--font .seg__btn { min-height: var(--tap); }' in cj and n_large == 368
            and 'html[data-font="large"] .section-head .muted' in cj
            and '--text-mute: #B2A097;' in cj and '--text-mute: #9E8D82;' in cj):
        ok('style.css 라이브: 1.24.0 글자 크게 짝 365줄+보정 3줄(%d줄) · 44px 버튼 · 1.23.0 다크 토큰·라이트 토큰 유지' % n_large)
    else:
        bad('style.css 라이브 내용 이상 (짝 %d줄)' % n_large)

    _, dd = get('docs/v1.24.0.md?v=1240')
    if all(x in dd for x in ('글자 크기', '보통', '크게', 'data-font', 'noah-daily.font.v1', '직전 기록으로 되돌리기',
                             'getSnapshotInfo', 'clearSnapshot', 'schemaVersion 2', 'v1240test', '한계')):
        ok('docs/v1.24.0.md 라이브 반영')
    else:
        bad('docs/v1.24.0.md 라이브 내용 부족')
    _, dr = get('docs/v1.24.0-references.md?v=1240')
    if '레퍼런스' in dr and 'WCAG' in dr and 'Material Design' in dr and 'Apple' in dr and 'Android' in dr and 'NN/g' in dr:
        ok('docs/v1.24.0-references.md 라이브 반영 (WCAG·Material Design·Apple·Android·NN/g)')
    else:
        bad('docs/v1.24.0-references.md 라이브 내용 부족')

    _, dh = get('dist/noah-daily.html?v=1240')
    if ("version: '1.24.0'" in dh and 'noah-daily.font.v1' in dh and 'data-font' in dh
            and 'snapshot-open' in dh and 'snap-undo-apply' in dh and '1.23.0 — 다크 모드 대비 보정' in dh):
        ok('dist 단일 파일 라이브 1.24.0 · 글자 크기·스냅샷 되돌리기 코드·스타일 포함')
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
    print('· 2. 라이브 실행 — 글자 크기 · 스냅샷 되돌리기 · 다크 대비 · 레이아웃')
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-dev-shm-usage', '--no-sandbox', '--disable-gpu', '--renderer-process-limit=1', '--mute-audio'])

        # ── A. 다크 대비 (글자 크게 + 새 UI) ─────────────────────────────────
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        errs, failed = [], []
        page.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'HTTP response code' not in m.text else None)
        page.on('pageerror', lambda e: errs.append(str(e)) if 'HTTP response code' not in str(e) else None)
        page.on('requestfailed', lambda r: failed.append(r.url))
        page.goto(BASE + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(900)
        page.evaluate(VT.SEED_DARK, {})
        page.wait_for_timeout(700)
        ver = page.evaluate('() => ND.APP.version')
        if ver == '1.24.0':
            ok('라이브 실행 버전 1.24.0 · 다크 모드 적용 %s' % page.evaluate("() => document.documentElement.getAttribute('data-mode')"))
        else:
            bad('라이브 실행 버전 이상: %s' % ver)
        page.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); s.settings.mode = 'dark'; ND.App.setState(s); }")
        page.wait_for_timeout(380)

        fails = []

        def audit(label, root='#screen'):
            page.wait_for_timeout(440)
            r = page.evaluate(VT.AUDIT_JS, {'root': root})
            if r['textItems'] or r['borderItems']:
                fails.append('%s: %s' % (label, _fmt_fails(r)))

        audit('홈(크게)')
        page.evaluate("() => ND.App.actions['settings-open']()")
        audit('설정(스냅샷 없음·크게)', '#modal-root')
        page.evaluate("() => { ND.App.actions['modal-close'](); ND.Storage.clearSnapshot(); ND.App.ui.modal = {type: 'snapundo', data: {}}; ND.App.render(); }")
        audit('되돌리기 빈 시트(크게)', '#modal-root')
        page.evaluate("() => { ND.App.actions['modal-close'](); const st = ND.App.getState(); ND.Storage.snapshot(st); ND.App.actions['settings-open'](); }")
        audit('설정(스냅샷 있음·크게)', '#modal-root')
        page.evaluate("() => ND.App.actions['snapshot-open']()")
        audit('되돌리기 확인 시트(크게)', '#modal-root')
        page.evaluate("() => { ND.App.actions['modal-close'](); ND.App.actions['modal-close'](); ND.App.actions['settings-open'](); }")
        page.wait_for_timeout(300)
        page.evaluate("""() => { const out = ND.Storage.exportJSON(ND.App.getState()); const res = ND.Storage.parseBackup(out.text); res.fileName = 'live.json';
          ND.App.ui.pendingImport = res; ND.App.ui.modal = {type: 'import', data: {}}; ND.App.render(); document.body.style.overflow = 'hidden'; }""")
        audit('백업 미리보기(크게)', '#modal-root')
        if not fails:
            ok('라이브 다크 대비: 홈·설정(없음/있음)·되돌리기 빈 시트·확인 시트·백업 미리보기(글자 크게) — 글자·테두리 4.5:1 미만 0')
        else:
            bad('라이브 다크 대비 미달: %s' % fails[:5])

        page.evaluate("() => { ND.App.ui.pendingImport = null; ND.App.actions['modal-close'](); ND.Storage.clearSnapshot(); }")
        page.wait_for_timeout(300)
        page.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); }")
        page.wait_for_timeout(340)
        light = page.evaluate("""() => { const cs = getComputedStyle(document.documentElement);
          return {mode: document.documentElement.getAttribute('data-mode'), tm: cs.getPropertyValue('--text-mute').trim().toLowerCase(),
            ln: cs.getPropertyValue('--line').trim().toLowerCase(), ls: cs.getPropertyValue('--line-strong').trim().toLowerCase(),
            font: document.documentElement.getAttribute('data-font'), body: parseFloat(getComputedStyle(document.body).fontSize)}; }""")
        if light['mode'] == 'light' and light['tm'] == '#9e8d82' and light['ln'] == '#f1e4d9' and light['ls'] == '#e3d2c4':
            ok('라이브 라이트 모드 토큰 그대로 (text-mute #9E8D82 · line #F1E4D9 · line-strong #E3D2C4)')
        else:
            bad('라이브 라이트 토큰 달라짐: %s' % light)
        if light['font'] == 'large' and light['body'] == 16.875:
            ok('라이브 다크 점검 중 글자 크게 유지 (data-font=large · body 16.875px)')
        else:
            bad('라이브 글자 크기 적용 이상: %s' % light)
        if not errs and not [u for u in failed if 'favicon' not in u]:
            ok('라이브 다크 대비 점검 콘솔·페이지·요청 오류 0')
        else:
            bad('라이브 다크 점검 오류: %s %s' % (errs[:2], failed[:2]))
        ctx.close()

        # ── B. 글자 크기 · 스냅샷 되돌리기 (라이트) ─────────────────────────
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        errs, failed = [], []
        page.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'HTTP response code' not in m.text else None)
        page.on('pageerror', lambda e: errs.append(str(e)) if 'HTTP response code' not in str(e) else None)
        page.on('requestfailed', lambda r: failed.append(r.url))
        page.goto(BASE + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(900)
        page.evaluate(VT.BACKUP_SEED, {})
        page.wait_for_timeout(650)
        seedA = page.evaluate('() => window.__stateA')
        seedB = page.evaluate('() => window.__backupB')
        seedA_lv = page.evaluate('(xp) => ND.levelInfo(xp).level', seedA['xp'])
        seedA_pts = format(seedA['points'], ',')

        # 글자 크기 보통 → 크게
        page.evaluate("() => ND.App.actions['settings-open']()")
        page.wait_for_timeout(420)
        ffields = page.evaluate("""() => ({
          labels: Array.from(document.querySelectorAll('#modal-root .field__label')).map(x => x.textContent),
          btns: Array.from(document.querySelectorAll('#modal-root [data-act="set-font"]')).map(b => { const r = b.getBoundingClientRect();
            return {t: b.textContent.trim(), v: b.getAttribute('data-value'), on: b.classList.contains('is-active'), pressed: b.getAttribute('aria-pressed'), h: Math.round(r.height)}; }),
          attr: document.documentElement.getAttribute('data-font'), body: parseFloat(getComputedStyle(document.body).fontSize)
        })""")
        bs = ffields['btns']
        if ('글자 크기' in ffields['labels'] and [x['t'] for x in bs] == ['보통', '크게'] and [x['v'] for x in bs] == ['normal', 'large']
                and bs[0]['on'] and bs[0]['pressed'] == 'true' and not bs[1]['on'] and bs[0]['h'] >= 44 and bs[1]['h'] >= 44
                and ffields['attr'] == 'normal' and ffields['body'] == 15):
            ok('라이브 설정 「글자 크기」: 보통/크게 44px(%d·%dpx) · 기본 보통 활성 · data-font=normal · body 15px' % (bs[0]['h'], bs[1]['h']))
        else:
            bad('라이브 글자 크기 설정 UI 이상: %s' % ffields)
        page.click('[data-act="set-font"][data-value="large"]')
        page.wait_for_timeout(420)
        large = page.evaluate(V4.FONT_JS)
        ratio_ok = (large['body'] == 16.875 and large['sizes']['label'] == 15.1875 and large['sizes']['title'] == 19.125
                    and large['sizes']['desc'] == 12.9375 and large['sizes']['btn'] == 14.0625)
        if (large['attr'] == 'large' and large['rawKey'] == 'large' and large['body'] == 16.875 and ratio_ok
                and '"font"' not in large['stateJson'] and 'fontKey' not in large['stateJson']):
            ok('라이브 「크게」 즉시: html[data-font="large"] · body 16.875px · 라벨 15.1875 · 시트 제목 19.125 · 버튼 14.0625 · state에 없음')
        else:
            bad('라이브 「크게」 적용 이상: %s' % {k: large[k] for k in ('attr', 'rawKey', 'body')} + str(large['sizes']))

        page.reload(wait_until='networkidle')
        page.wait_for_timeout(1000)
        page.evaluate("() => ND.App.actions['settings-open']()")
        page.wait_for_timeout(420)
        rel = page.evaluate(V4.FONT_JS)
        rel_btn = page.evaluate("() => Array.from(document.querySelectorAll('#modal-root [data-act=\"set-font\"]')).map(b => b.classList.contains('is-active'))")
        if rel['attr'] == 'large' and rel['body'] == 16.875 and rel['sizes']['label'] == 15.1875 and rel_btn == [False, True]:
            ok('라이브 새로고침 후 「크게」 유지 (data-font=large · body 16.875px · 설정 「크게」 활성)')
        else:
            bad('라이브 새로고침 유지 실패: %s / %s' % ({k: rel[k] for k in ('attr', 'body')}, rel_btn))
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1240-live-settings-large.png'))

        # 스냅샷 없음 안내
        none_ui = page.evaluate("""() => ({none: !!document.getElementById('snapshot-none'), row: !!document.getElementById('snapshot-row'),
          txt: (document.getElementById('snapshot-none') || {}).textContent.replace(/\\s+/g, ' ').trim()})""")
        if none_ui['none'] and not none_ui['row'] and '되돌릴 기록이 없어요' in none_ui['txt']:
            ok('라이브 설정 데이터: 스냅샷 없을 때 「되돌릴 기록이 없어요」 안내 줄만')
        else:
            bad('라이브 스냅샷 없음 UI 이상: %s' % none_ui)

        # 백업 「덮어쓰기」 → 스냅샷
        page.click('[data-act="data-import"]')
        page.wait_for_timeout(400)
        page.set_input_files('#import-file', {'name': 'noah-daily-backup-20261221-0844.json', 'mimeType': 'application/json', 'buffer': seedB['text'].encode('utf-8')})
        page.wait_for_timeout(640)
        page.click('#import-apply-btn')
        page.wait_for_timeout(900)
        imp = page.evaluate("""() => { const st = ND.App.getState(); const info = ND.Storage.getSnapshotInfo();
          return {tasks: st.tasks.map(x => x.title), name: st.profile.characterName, font: document.documentElement.getAttribute('data-font'),
            info: info ? {at: info.at, summary: info.summary, taskTitles: info.state.tasks.map(x => x.title)} : null,
            toasts: Array.from(document.querySelectorAll('.toast__text')).map(x => x.textContent)}; }""")
        if (imp['tasks'] == seedB['tasks'] and imp['name'] == '보리' and imp['font'] == 'large' and imp['info']
                and imp['info']['summary']['tasks'] == 1 and imp['info']['taskTitles'] == seedA['tasks']
                and '백업을 복원했어요' in imp['toasts']):
            ok('라이브 백업 「덮어쓰기」: 보리(dog)·할 일 3 복원 · 직전 A 스냅샷 보관 · 글자 크기 「크게」 유지')
        else:
            bad('라이브 백업 복원/스냅샷 이상: %s' % imp)

        page.evaluate("() => ND.App.actions['settings-open']()")
        page.wait_for_timeout(420)
        kstSnap = VT.kst_text(imp['info']['at'])
        row = page.evaluate("""() => ({row: !!document.getElementById('snapshot-row'), desc: (document.getElementById('snapshot-desc') || {}).textContent,
          summary: (document.getElementById('snapshot-summary') || {}).textContent})""")
        if (row['row'] and row['desc'] == kstSnap + ' · 할 일 1개 · 습관 1개 · Lv.%d' % seedA_lv
                and row['summary'] == '별 %s개 · 백업 복원·초기화 직전에 보관한 기록' % seedA_pts):
            ok('라이브 설정 「직전 기록으로 되돌리기」 줄: %s · %s' % (row['desc'], row['summary']))
        else:
            bad('라이브 스냅샷 줄 이상: %s (기대 시각 %s)' % (row, kstSnap))

        page.click('#snapshot-row')
        page.wait_for_timeout(440)
        sheet = page.evaluate("""() => ({
          title: (document.getElementById('modal-title') || {}).textContent,
          rows: Array.from(document.querySelectorAll('#snap-preview .row')).map(r => Array.from(r.children).map(c => c.textContent.trim()).join(' = ')),
          foot: Array.from(document.querySelectorAll('.modal__foot .btn')).map(b => ({t: b.textContent.trim(), h: Math.round(b.getBoundingClientRect().height)}))
        })""")
        want = ['보관 시각 = ' + kstSnap, '할 일 = 1개', '습관 = 1개', '목표 = 1개', '일기 · 기분 = 1편 · 1일', '레벨 / 별 = Lv.%d · %s개' % (seedA_lv, seedA_pts)]
        if sheet['title'] == '직전 기록으로 되돌리기' and sheet['rows'] == want and [f['t'] for f in sheet['foot']] == ['취소', '되돌리기'] and all(f['h'] >= 44 for f in sheet['foot']):
            ok('라이브 되돌리기 확인 시트: 보관 시각 %s · 6줄 요약 · 「취소」/「되돌리기」 44px' % kstSnap)
        else:
            bad('라이브 확인 시트 이상: %s (기대 %s)' % (sheet, want))
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1240-live-snapundo.png'))

        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(420)
        cancel = page.evaluate("() => ({modal: ND.App.ui.modal, name: ND.App.getState().profile.characterName, snap: !!ND.Storage.getSnapshotInfo()})")
        if cancel['modal'] is None and cancel['name'] == '보리' and cancel['snap']:
            ok('라이브 확인 시트 「취소」: 그대로 (보리·스냅샷 유지)')
        else:
            bad('라이브 취소 이상: %s' % cancel)

        page.evaluate("() => ND.App.actions['settings-open']()")
        page.wait_for_timeout(380)
        page.click('#snapshot-row')
        page.wait_for_timeout(400)
        page.click('#snap-undo-btn')
        page.wait_for_timeout(800)
        undone = page.evaluate("""() => { const st = ND.App.getState();
          return {modal: ND.App.ui.modal, tasks: st.tasks.map(x => x.title), name: st.profile.characterName, cid: st.profile.characterId,
            points: st.progress.points, habits: st.habits.map(x => x.title), goals: st.goals.map(x => x.title),
            snap: ND.Storage.getSnapshotInfo(), font: document.documentElement.getAttribute('data-font'),
            stored: (localStorage.getItem('noah-daily.state.v1') || '').includes('현재 할 일 1'),
            toasts: Array.from(document.querySelectorAll('.toast__text')).map(x => x.textContent)}; }""")
        if (undone['modal'] is None and undone['tasks'] == seedA['tasks'] and undone['name'] == '나비' and undone['cid'] == 'cat'
                and undone['points'] == seedA['points'] and undone['habits'] == ['아침 스트레칭'] and undone['goals'] == ['현재 목표']
                and undone['snap'] is None and undone['font'] == 'large' and undone['stored']
                and '직전 기록으로 되돌렸어요' in undone['toasts']):
            ok('라이브 「되돌리기」: 나비(cat)·할 일 %s·습관·목표·별 %s 복원 · 스냅샷 소비 · 글자 크기 「크게」 유지 · 토스트' % (seedA['tasks'], seedA_pts))
        else:
            bad('라이브 되돌리기 결과 이상: %s' % {k: undone[k] for k in ('tasks', 'name', 'cid', 'points', 'habits', 'goals', 'snap', 'font', 'toasts')})

        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"home\"]').click()")
        page.wait_for_timeout(460)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1240-live-home-large.png'))

        # 320 레이아웃 (스냅샷 시트 + 설정)
        page.set_viewport_size({'width': 320, 'height': 568})
        page.wait_for_timeout(360)
        page.evaluate("() => { const st = ND.App.getState(); ND.Storage.snapshot(st); ND.App.actions['settings-open'](); }")
        page.wait_for_timeout(480)
        clip1 = page.evaluate(VT.CLIP_CHECK)
        line1 = page.evaluate(VT.LINE_ANALYZE, '#modal-root')
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1240-live-settings-large-320.png'))
        page.click('#snapshot-row')
        page.wait_for_timeout(460)
        clip2 = page.evaluate(VT.CLIP_CHECK)
        line2 = page.evaluate(VT.LINE_ANALYZE, '#modal-root')
        foot = page.evaluate("""() => Array.from(document.querySelectorAll('.modal__foot .btn')).map(b => { const r = b.getBoundingClientRect();
          return {t: b.textContent.trim(), h: Math.round(r.height), top: Math.round(r.top), right: Math.round(r.right)}; })""")
        if (clip1['sw'] <= clip1['cw'] and not clip1['over'] and not line1['orphans'] and not line1['mids']
                and clip2['sw'] <= clip2['cw'] and not clip2['over'] and not line2['orphans'] and not line2['mids']
                and len(foot) == 2 and all(f['h'] >= 44 for f in foot) and foot[0]['top'] == foot[1]['top'] and foot[1]['right'] <= 320):
            ok('라이브 320 글자 크게: 설정·되돌리기 확인 시트 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 하단 44px 한 줄')
        else:
            bad('라이브 320 레이아웃 이상: %s / %s / %s / %s / %s' % (clip1, line1, clip2, line2, foot))
        page.evaluate("() => { ND.App.actions['modal-close'](); ND.App.actions['modal-close'](); ND.Storage.clearSnapshot(); ND.Storage.setFontPref('normal'); }")
        page.wait_for_timeout(300)
        if not errs and not [u for u in failed if 'favicon' not in u]:
            ok('라이브 글자 크기·스냅샷 흐름 콘솔·페이지·요청 오류 0')
        else:
            bad('라이브 흐름 오류: %s %s' % (errs[:2], failed[:2]))
        ctx.close()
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
    print('1.24.0 라이브 검증 통과 (%d개)' % len(checks))
