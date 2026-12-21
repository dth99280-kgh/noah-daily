#!/usr/bin/env python3
"""NOAH Daily 1.23.0 라이브(GitHub Pages) 검증:
HTTP 200 (index·sw·js 7·css·dist·docs 1.23.0/레퍼런스·치비 자산 5+9+40+39) · sw 캐시 noah-daily-v1.23.0-1 · 앱 버전 1.23.0 ·
storage.js(recordBackup·getBackupMeta·backup-meta 키) · app.js(fmtBackupTime·#backup-last·백업 미리보기·덮어쓰기) · css(1.23.0 다크 대비 블록·다크 토큰) ·
docs 2개 라이브 반영 · dist 반영 ·
실행: 다크 모드 홈·캘린더·통계·습관 상세·목표 상세·설정·백업 미리보기 대비 미달 0 (라이트 토큰 그대로) ·
설정 「마지막 백업 · YYYY.MM.DD HH:MM」 (백업 전 → 내보내기 직후 → 새로고침 유지) ·
백업 미리보기 시트(파일명·저장 시각·요약·취소/덮어쓰기) → 깨진 파일 차단 → 「덮어쓰기」 복원 ·
390·320 넘침 0 · 고아 줄 0 · 하단 버튼 44px 한 줄 · 콘솔·페이지·요청 오류 0 ·
대표 스크린샷: downloads/art/noah-daily-v1230-live-{dark-stats,dark-calendar,backup-preview}.png + backup-preview-320.png
"""
import concurrent.futures
import json
import os
import re
import sys
import urllib.request

from playwright.sync_api import sync_playwright

BASE = 'https://dth99280-kgh.github.io/noah-daily/'
TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import v1230test as VT  # noqa: E402  (같은 프로젝트의 시드·감사 JS 재사용)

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
          'docs/v1.23.0.md', 'docs/v1.23.0-references.md'] + \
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

    _, sw = get('sw.js?v=1230')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.23.0-1' and './js/app.js' in sw and './js/logic.js' in sw and './css/style.css' in sw:
        ok('sw.js 라이브: 캐시 noah-daily-v1.23.0-1 · SHELL(app·logic·sharecard·css) 포함')
    else:
        bad('sw.js 라이브 이상: %s' % (m.group(1) if m else '없음'))

    _, dj = get('js/data.js?v=1230')
    if "version: '1.23.0'" in dj and "backupMetaKey: 'noah-daily.backup-meta.v1'" in dj and 'schemaVersion: 2' in dj:
        ok('data.js 라이브: 버전 1.23.0 · backupMetaKey 별도 키 · schemaVersion 2')
    else:
        bad('data.js 라이브 이상')

    _, sj = get('js/storage.js?v=1230')
    if 'recordBackup: function' in sj and 'getBackupMeta: function' in sj and 'ND.APP.backupMetaKey' in sj and 'savedAt: exportedAt || updatedAt || null' in sj:
        ok('storage.js 라이브: recordBackup·getBackupMeta·parseBackup meta(savedAt)·backup-meta 키')
    else:
        bad('storage.js 라이브 내용 이상')

    _, aj = get('js/app.js?v=1230')
    if 'function fmtBackupTime' in aj and 'id="backup-last"' in aj and "title = '백업 미리보기'" in aj and 'id="import-apply-btn"' in aj and '덮어쓰기' in aj:
        ok('app.js 라이브: fmtBackupTime·#backup-last·백업 미리보기·덮어쓰기·깨진 파일 안내')
    else:
        bad('app.js 라이브 내용 이상')

    _, cj = get('css/style.css?v=1230')
    if ('1.23.0 — 다크 모드 대비 보정' in cj and '--text-mute: #B2A097;' in cj and '--line: #9C948D;' in cj
            and '--line-strong: #A39B94;' in cj and '--text-mute: #9E8D82;' in cj and '.import-preview__error-title' in cj):
        ok('style.css 라이브: 1.23.0 다크 대비 블록·다크 토큰 3개·라이트 토큰 유지·미리보기 스타일')
    else:
        bad('style.css 라이브 내용 이상')

    _, dd = get('docs/v1.23.0.md?v=1230')
    if all(x in dd for x in ('다크 모드', '4.5:1', '백업', '마지막 백업', '미리보기', '덮어쓰기', 'backup-meta', 'v1230test', '한계')):
        ok('docs/v1.23.0.md 라이브 반영')
    else:
        bad('docs/v1.23.0.md 라이브 내용 부족')
    _, dr = get('docs/v1.23.0-references.md?v=1230')
    if '레퍼런스' in dr and 'WCAG' in dr and 'WebAIM' in dr and 'Material Design' in dr and 'Apple' in dr and 'Android' in dr:
        ok('docs/v1.23.0-references.md 라이브 반영 (WCAG·WebAIM·Material Design·Apple·Android·NN/g)')
    else:
        bad('docs/v1.23.0-references.md 라이브 내용 부족')

    _, dh = get('dist/noah-daily.html?v=1230')
    if ("version: '1.23.0'" in dh and 'backupMetaKey' in dh and 'lastBackupAt' in dh and 'import-preview' in dh
            and '1.23.0 — 다크 모드 대비 보정' in dh and '--text-mute: #B2A097' in dh):
        ok('dist 단일 파일 라이브 1.23.0 · 다크 대비 보정·백업 미리보기 코드·스타일 포함')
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
    print('· 2. 라이브 실행 — 다크 대비 · 백업 미리보기 · 레이아웃')
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-dev-shm-usage', '--no-sandbox', '--disable-gpu', '--renderer-process-limit=1', '--mute-audio'])

        # ── A. 다크 대비 점검 ──────────────────────────────────────────────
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
        if ver == '1.23.0':
            ok('라이브 실행 버전 1.23.0 · 다크 모드 적용 %s' % page.evaluate("() => document.documentElement.getAttribute('data-mode')"))
        else:
            bad('라이브 실행 버전 이상: %s' % ver)

        fails = []

        def audit(label, root='#screen'):
            page.wait_for_timeout(460)
            r = page.evaluate(VT.AUDIT_JS, {'root': root})
            if r['textItems'] or r['borderItems']:
                fails.append('%s: %s' % (label, _fmt_fails(r)))

        audit('홈')
        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"calendar\"]').click()")
        page.wait_for_timeout(320)
        audit('캘린더')
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1230-live-dark-calendar.png'))
        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"stats\"]').click()")
        page.wait_for_timeout(320)
        audit('통계')
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1230-live-dark-stats.png'))
        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"home\"]').click()")
        page.wait_for_timeout(320)
        page.evaluate("() => { const el = document.querySelector('[data-act=\"habit-detail\"]'); if (el) el.click(); }")
        page.wait_for_timeout(420)
        audit('습관 상세', '#modal-root')
        page.evaluate("() => { const el = document.querySelector('#modal-root [data-act=\"modal-close\"]'); if (el) el.click(); }")
        page.wait_for_timeout(300)
        page.evaluate("() => { const el = document.querySelector('[data-act=\"goal-detail\"]'); if (el) el.click(); }")
        page.wait_for_timeout(420)
        audit('목표 상세', '#modal-root')
        page.evaluate("() => { const el = document.querySelector('#modal-root [data-act=\"modal-close\"]'); if (el) el.click(); }")
        page.wait_for_timeout(300)
        page.evaluate("() => ND.App.actions['settings-open']()")
        page.wait_for_timeout(420)
        audit('설정', '#modal-root')
        page.evaluate("""() => {
          const out = ND.Storage.exportJSON(ND.App.getState());
          const res = ND.Storage.parseBackup(out.text); res.fileName = 'noah-daily-backup-20261221-0900.json';
          ND.App.ui.pendingImport = res; ND.App.ui.modal = {type: 'import', data: {}};
          ND.App.render(); document.body.style.overflow = 'hidden';
        }""")
        page.wait_for_timeout(420)
        audit('백업 미리보기', '#modal-root')
        if not fails:
            ok('라이브 다크 대비: 홈·캘린더·통계·습관 상세·목표 상세·설정·백업 미리보기 — 글자·테두리 4.5:1 미만 0')
        else:
            bad('라이브 다크 대비 미달: %s' % fails[:5])

        page.evaluate("() => { ND.App.ui.pendingImport = null; ND.App.actions['modal-close'](); }")
        page.wait_for_timeout(300)
        page.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); }")
        page.wait_for_timeout(340)
        light = page.evaluate("""() => { const cs = getComputedStyle(document.documentElement);
          return {mode: document.documentElement.getAttribute('data-mode'), tm: cs.getPropertyValue('--text-mute').trim().toLowerCase(),
            ln: cs.getPropertyValue('--line').trim().toLowerCase(), ls: cs.getPropertyValue('--line-strong').trim().toLowerCase()}; }""")
        if light['mode'] == 'light' and light['tm'] == '#9e8d82' and light['ln'] == '#f1e4d9' and light['ls'] == '#e3d2c4':
            ok('라이브 라이트 모드 토큰 그대로 (text-mute #9E8D82 · line #F1E4D9 · line-strong #E3D2C4)')
        else:
            bad('라이브 라이트 토큰 달라짐: %s' % light)
        if not errs and not [u for u in failed if 'favicon' not in u]:
            ok('라이브 다크 대비 점검 콘솔·페이지·요청 오류 0')
        else:
            bad('라이브 다크 점검 오류: %s %s' % (errs[:2], failed[:2]))
        ctx.close()

        # ── B. 백업 메타·미리보기·복원 (라이트) ─────────────────────────────
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True, accept_downloads=True)
        page = ctx.new_page()
        errs, failed = [], []
        page.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'HTTP response code' not in m.text else None)
        page.on('pageerror', lambda e: errs.append(str(e)) if 'HTTP response code' not in str(e) else None)
        page.on('requestfailed', lambda r: failed.append(r.url))
        page.goto(BASE + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(900)
        page.evaluate(VT.BACKUP_SEED, {})
        page.wait_for_timeout(650)
        seedB = page.evaluate('() => window.__backupB')
        seedA = page.evaluate('() => window.__stateA')
        kstB = VT.kst_text(seedB['exportedAt'])

        page.evaluate("() => ND.App.actions['settings-open']()")
        page.wait_for_timeout(420)
        pre = page.evaluate("() => (document.getElementById('backup-last') || {}).textContent")
        if pre == '아직 백업한 적 없어요':
            ok('라이브 설정: 백업 전 「아직 백업한 적 없어요」')
        else:
            bad('라이브 백업 전 문구 이상: %r' % pre)

        state_before = page.evaluate("() => localStorage.getItem('noah-daily.state.v1')")
        with page.expect_download(timeout=10000) as dl_info:
            page.click('[data-act="data-export"]')
        exported = json.load(open(dl_info.value.path(), encoding='utf-8'))
        page.wait_for_timeout(400)
        exp_at = exported.get('exportedAt')
        after = page.evaluate("() => (document.getElementById('backup-last') || {}).textContent")
        state_after = page.evaluate("() => localStorage.getItem('noah-daily.state.v1')")
        meta = page.evaluate("() => JSON.parse(localStorage.getItem('noah-daily.backup-meta.v1') || 'null')")
        exp_text = '마지막 백업 · ' + VT.kst_text(exp_at) if exp_at else ''
        if (exported.get('app') == 'NOAH Daily' and exported.get('schemaVersion') == 2 and exported.get('appVersion') == '1.23.0'
                and exp_at and meta and meta.get('lastBackupAt') == exp_at and after == exp_text and state_after == state_before
                and 'backupMeta' not in json.dumps(exported['data'])):
            ok('라이브 내보내기: schemaVersion 2 · 메타 키 기록 · state 저장 불변 · 설정 「%s」 즉시 표시' % after)
        else:
            bad('라이브 내보내기 이상: after=%r meta=%s exp=%s same=%s' % (after, meta, exp_at, state_after == state_before))

        page.reload(wait_until='networkidle')
        page.wait_for_timeout(1000)
        page.evaluate("() => ND.App.actions['settings-open']()")
        page.wait_for_timeout(420)
        reload_text = page.evaluate("() => (document.getElementById('backup-last') || {}).textContent")
        if reload_text == exp_text:
            ok('라이브 새로고침 후 「%s」 유지' % reload_text)
        else:
            bad('라이브 새로고침 후 표시 이상: %r' % reload_text)
        page.click('[data-act="data-import"]')
        page.wait_for_timeout(420)

        # 깨진 파일 차단
        before_bad = page.evaluate("() => localStorage.getItem('noah-daily.state.v1')")
        page.set_input_files('#import-file', {'name': 'broken.json', 'mimeType': 'application/json', 'buffer': b'{oops'})
        page.wait_for_timeout(560)
        err_sheet = page.evaluate("""() => ({
          title: (document.getElementById('modal-title') || {}).textContent,
          err: !!document.getElementById('import-error'),
          text: (document.querySelector('#modal-root .modal__body') || {}).textContent.replace(/\\s+/g, ' ').trim(),
          apply: !!document.getElementById('import-apply-btn'),
          state: localStorage.getItem('noah-daily.state.v1')
        })""")
        if (err_sheet['err'] and '이 파일은 복원할 수 없어요.' in err_sheet['text'] and 'JSON 형식이 아니에요' in err_sheet['text']
                and '기존 데이터는 그대로 두었어요.' in err_sheet['text'] and not err_sheet['apply'] and err_sheet['state'] == before_bad):
            ok('라이브 깨진 파일: 안내 문구로 차단 · 덮어쓰기 버튼 없음 · 기존 데이터 그대로')
        else:
            bad('라이브 깨진 파일 차단 이상: %s' % err_sheet)

        # 정상 미리보기
        page.set_input_files('#import-file', {'name': 'noah-daily-backup-20261221-0834.json', 'mimeType': 'application/json', 'buffer': seedB['text'].encode('utf-8')})
        page.wait_for_timeout(650)
        pv = page.evaluate("""() => ({
          title: (document.getElementById('modal-title') || {}).textContent,
          sub: (document.querySelector('.modal__sub') || {}).textContent,
          file: (document.querySelector('.import-preview__file') || {}).textContent.replace(/\\s+/g, ' ').trim(),
          rows: Array.from(document.querySelectorAll('#import-preview .row')).map(r => r.textContent.replace(/\\s+/g, ' ').trim()),
          savedAt: (document.getElementById('import-saved-at') || {}).textContent,
          foot: Array.from(document.querySelectorAll('.modal__foot .btn')).map(b => b.textContent.trim()),
          state: localStorage.getItem('noah-daily.state.v1'),
          tasks: ND.App.getState().tasks.map(x => x.title)
        })""")
        rows_ok = any(r.startswith('저장 시각') and kstB in r for r in pv['rows']) and any(r.startswith('할 일') and ('%d개' % len(seedB['tasks'])) in r for r in pv['rows']) \
            and any(r.startswith('습관') and ('%d개' % len(seedB['habitTitles'])) in r for r in pv['rows']) \
            and any(r.startswith('일기') and ('%d편 · 기분 %d일' % (seedB['diaries'], seedB['moods'])) in r for r in pv['rows']) \
            and any(r.startswith('목표') and ('%d개' % len(seedB['goalTitles'])) in r for r in pv['rows']) \
            and any(r.startswith('레벨 / 별') and ('Lv.%d · %s개' % (seedB['level'], format(seedB['points'], ','))) in r for r in pv['rows'])
        if (pv['title'] == '백업 미리보기' and pv['sub'] == '덮어쓰기 전에 내용을 확인해 주세요' and 'noah-daily-backup-20261221-0834.json' in pv['file']
                and pv['savedAt'] == kstB and rows_ok and pv['foot'] == ['취소', '덮어쓰기']
                and pv['state'] == before_bad and pv['tasks'] == seedA['tasks']):
            ok('라이브 백업 미리보기: 파일명·저장 시각 %s · 할 일 %d·습관 %d·일기 %d편/기분 %d일·목표 %d·Lv.%d·%s별 · 「취소」/「덮어쓰기」 · 덮어쓰지 않음'
               % (kstB, len(seedB['tasks']), len(seedB['habitTitles']), seedB['diaries'], seedB['moods'], len(seedB['goalTitles']), seedB['level'], format(seedB['points'], ',')))
        else:
            bad('라이브 미리보기 이상: %s / rows_ok %s' % ({k: pv[k] for k in ('title', 'sub', 'file', 'savedAt', 'rows', 'foot')}, rows_ok))
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1230-live-backup-preview.png'))

        # 「취소」 → 그대로
        page.click('.modal__foot [data-act="modal-close"]')
        page.wait_for_timeout(420)
        cancel = page.evaluate("() => ({modal: ND.App.ui.modal, state: localStorage.getItem('noah-daily.state.v1'), tasks: ND.App.getState().tasks.map(x => x.title)})")
        if cancel['modal'] is None and cancel['state'] == before_bad and cancel['tasks'] == seedA['tasks']:
            ok('라이브 미리보기 「취소」: 그대로 (할 일 %s)' % seedA['tasks'])
        else:
            bad('라이브 취소 이상: %s' % cancel)

        # 「덮어쓰기」 → 복원
        page.evaluate("() => ND.App.actions['settings-open']()")
        page.wait_for_timeout(380)
        page.click('[data-act="data-import"]')
        page.wait_for_timeout(380)
        page.set_input_files('#import-file', {'name': 'noah-daily-backup-20261221-0834.json', 'mimeType': 'application/json', 'buffer': seedB['text'].encode('utf-8')})
        page.wait_for_timeout(620)
        page.click('#import-apply-btn')
        page.wait_for_timeout(900)
        restored = page.evaluate("""() => { const st = ND.App.getState();
          return {modal: ND.App.ui.modal, tasks: st.tasks.map(x => x.title), name: st.profile.characterName, cid: st.profile.characterId,
            points: st.progress.points, level: ND.levelInfo(st.progress.xp).level, habits: st.habits.map(x => x.title),
            goals: st.goals.map(x => x.title), notes: Object.keys(st.logs).filter(k => st.logs[k] && st.logs[k].note).map(k => st.logs[k].note),
            stored: (localStorage.getItem('noah-daily.state.v1') || '').includes('백업 할 일 1'),
            toasts: Array.from(document.querySelectorAll('.toast__text')).map(x => x.textContent)}; }""")
        if (restored['modal'] is None and restored['tasks'] == seedB['tasks'] and restored['name'] == '보리' and restored['cid'] == 'dog'
                and restored['points'] == seedB['points'] and restored['level'] == seedB['level']
                and restored['habits'] == seedB['habitTitles'] and restored['goals'] == seedB['goalTitles']
                and restored['notes'] == [seedB['note']] and restored['stored'] and '백업을 복원했어요' in restored['toasts']):
            ok('라이브 「덮어쓰기」 복원: 보리(dog) · 할 일 %d · 습관 %s · 목표 %s · Lv.%d·%s별 · 일기 %s · 토스트'
               % (len(seedB['tasks']), seedB['habitTitles'], seedB['goalTitles'], seedB['level'], seedB['points'], seedB['note']))
        else:
            bad('라이브 복원 이상: %s' % restored)

        # 320 미리보기 레이아웃 + 대표 스크린샷
        page.set_viewport_size({'width': 320, 'height': 568})
        page.wait_for_timeout(320)
        page.evaluate("""() => {
          const out = ND.Storage.exportJSON(ND.App.getState());
          const res = ND.Storage.parseBackup(out.text); res.fileName = 'noah-daily-backup-20261221-0834.json';
          ND.App.ui.pendingImport = res; ND.App.ui.modal = {type: 'import', data: {}};
          ND.App.render(); document.body.style.overflow = 'hidden';
        }""")
        page.wait_for_timeout(460)
        clip = page.evaluate(VT.CLIP_CHECK)
        line = page.evaluate(VT.LINE_ANALYZE, '#modal-root')
        foot = page.evaluate("""() => Array.from(document.querySelectorAll('.modal__foot .btn')).map(b => {
          const r = b.getBoundingClientRect(); return {t: b.textContent.trim(), h: Math.round(r.height), top: Math.round(r.top), right: Math.round(r.right)}; })""")
        if clip['sw'] <= clip['cw'] and not clip['over'] and not line['orphans'] and not line['mids'] and len(foot) == 2 \
                and foot[0]['h'] >= 44 and foot[1]['h'] >= 44 and foot[0]['top'] == foot[1]['top'] and foot[1]['right'] <= 320:
            ok('라이브 320 백업 미리보기: 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 하단 44px 한 줄')
        else:
            bad('라이브 320 미리보기 레이아웃 이상: %s / %s / %s' % (clip, line, foot))
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1230-live-backup-preview-320.png'))
        page.evaluate("() => { ND.App.ui.pendingImport = null; ND.App.actions['modal-close'](); }")
        page.wait_for_timeout(300)
        if not errs and not [u for u in failed if 'favicon' not in u]:
            ok('라이브 백업 흐름 콘솔·페이지·요청 오류 0')
        else:
            bad('라이브 백업 흐름 오류: %s %s' % (errs[:2], failed[:2]))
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
    print('1.23.0 라이브 검증 통과 (%d개)' % len(checks))
