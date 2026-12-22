#!/usr/bin/env python3
"""NOAH Daily 1.32.0 신규 검증: 글자 크기 선택(보통/크게) · 복원 직전 스냅샷 되돌리기.

확인 항목
  · 정적: 버전 1.32.0 · sw 캐시 noah-daily-v1.32.0-1 · schemaVersion 2 유지 · 상태 구조·DEFAULT_SETTINGS 그대로(글자 크기는 별도 키) ·
    data(fontKey noah-daily.font.v1 별도 키) · storage(getFontPref·setFontPref·getSnapshotInfo·clearSnapshot·clear 정리) ·
    app(applyTheme data-font · 설정 글자 크기 보통/크게 44px · 설정 데이터 「직전 기록으로 되돌리기」 있음/없음 · modalSnapUndo 확인 시트 · set-font·snapshot-open·snap-undo-apply) ·
    css(365개 font-size px 규칙마다 html[data-font="large"] ×1.125 짝 · 대표 규칙 · 크게 보정) ·
    docs 2개 · README · dist 1.32.0/data URI 93/용량
  · 로직: 글자 크기 별도 키(기본 보통 · large 저장 · normal 키 제거 · 잘못된 값 보통) · state·백업에 글자 크기 없음(state 문자열 불변) ·
    clear(true) 유지 / clear(false) 정리 · 스냅샷 없음 null · 저장 → {at, state, summary} · 깨진/잘못된 스냅샷 null · clearSnapshot
  · 화면(390×844):
    - 설정 → 글자 크기 「보통」/「크게」 44px 버튼 · 기본 보통 · 「크게」 즉시 html[data-font="large"] · body 15→16.875px(×1.125) ·
      카드·시트·버튼·라벨 대표 요소 모두 ×1.125 · state에는 저장 안 함 · 새로고침 후 유지 · 「보통」 되돌리면 15px·키 제거
    - 스냅샷: 없을 때 설정에 안내 줄(#snapshot-none) · snapshot-open 경고 토스트 · 빈 확인 시트 ·
      백업 덮어쓰기 → 스냅샷 생성(저장 시각·할 일/습관/레벨 요약) · 설정 줄(시각·요약) · 새로고침 유지 ·
      확인 시트(보관 시각·할 일·습관·목표·일기·레벨/별·취소/되돌리기) · 「취소」 그대로 · 「되돌리기」 즉시 복원·토스트·재렌더·스냅샷 소비 ·
      글자 크기는 백업 복원·되돌리기에도 유지 · 기록 초기화 스냅샷 되돌리기 · 깨진 스냅샷은 안내 줄
    - 다크 모드 대비: 다크 홈(크게) · 설정(스냅샷 있음/없음) · 되돌리기 확인 시트 · 빈 시트 — 글자·테두리 4.5:1 미만 0
    - 레이아웃(390·320, 글자 크게): 12개 화면·시트 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 하단 버튼 44px 한 줄
    - 스크린샷: .tmp/v1240test/settings-large-390.png · snapundo-sheet-390.png · settings-large-320.png
  · dist 단일 파일(assets 없이): 1.32.0 실행 · 글자 크게 즉시·새로고침 유지 · 백업 → 스냅샷 → 되돌리기 · 글자 크기 유지 · 오류 0
"""
import functools
import http.server
import importlib.util
import json
import os
import re
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v1240test')
os.makedirs(OUT, exist_ok=True)

_spec = importlib.util.spec_from_file_location('v1230test', os.path.join(ROOT, 'tools', 'v1230test.py'))
VT = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(VT)

issues, checks = [], []


def ok(msg):
    checks.append(msg)
    print('  ✓ ' + msg)


def bad(msg):
    issues.append(msg)
    print('  ✗ ' + msg)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


# ── 로직 JS: 글자 크기 별도 키 · 스냅샷 조회 ────────────────────────────────
LOGIC_JS = r"""() => {
  const S = ND.Storage, K = ND.APP.fontKey;
  const out = {key: K};
  out.defaultPref = S.getFontPref();
  out.defaultRaw = localStorage.getItem(K);

  const st = ND.createState(); st.onboarded = true;
  const L = ND.Logic, T = L.todayKey();
  L.saveTask(st, {title: '로그릭 할 일', date: T, category: 'work'});
  const h = L.saveHabit(st, {title: '로그릭 습관', days: [1,2,3,4,5], category: 'health'}).habit;
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  ND.Storage.save(st);
  const stateBefore = localStorage.getItem('noah-daily.state.v1');

  out.setLarge = S.setFontPref('large');
  out.largeRaw = localStorage.getItem(K);
  const stateAfterLarge = localStorage.getItem('noah-daily.state.v1');
  const exp = S.exportJSON(ND.App.getState ? ND.App.getState() : st);
  out.exportFontLeak = (K in JSON.parse(exp.text)) || ('fontKey' in JSON.parse(exp.text)) || (JSON.stringify(JSON.parse(exp.text).data.settings).indexOf('"font"') >= 0);
  out.stateUnchangedByPref = stateBefore === stateAfterLarge;
  out.stateHasFont = JSON.stringify(st.settings).indexOf('font') >= 0;

  out.setNormal = S.setFontPref('normal');
  out.normalRaw = localStorage.getItem(K);
  out.setBogus = S.setFontPref('bogus');
  out.bogusRaw = localStorage.getItem(K);
  out.prefAfterBogus = S.getFontPref();

  /* clear(true) 는 글자 크기 유지, clear(false) 는 정리 */
  S.setFontPref('large');
  S.recordBackup(new Date().toISOString());
  S.clear(true);
  out.keepAfterClearTrue = {pref: S.getFontPref(), raw: localStorage.getItem(K), meta: !!S.getBackupMeta()};
  S.clear(false);
  out.afterClearFalse = {pref: S.getFontPref(), raw: localStorage.getItem(K), meta: !!S.getBackupMeta()};

  /* 스냅샷 API */
  S.clearSnapshot();
  out.snapNone = {info: S.getSnapshotInfo(), has: S.hasSnapshot(), restore: S.restoreSnapshot()};

  const st2 = ND.createState(); st2.onboarded = true;
  st2.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st2.progress.xp = 1240; st2.progress.points = 860; st2.progress.lifetimePoints = 1180; st2.progress.bestLevel = 5;
  L.saveTask(st2, {title: '스냅 할 일 1', date: T, category: 'work'});
  L.saveTask(st2, {title: '스냅 할 일 2', date: L.addDays(T, 1), category: 'work'});
  L.saveHabit(st2, {title: '스냅 습관', days: [1,2,3,4,5], category: 'health'});
  L.setMood(st2, T, 4); L.setNote(st2, T, '스냅 일기');
  L.saveGoal(st2, {title: '스냅 목표', category: 'self', dueDate: L.addDays(T, 20), habitIds: [], linkCategory: false, progressMode: 'manual', manual: 30});
  const pts2 = st2.progress.points, lvl2 = ND.levelInfo(st2.progress.xp).level;
  out.snapWrite = S.snapshot(st2);
  const info = S.getSnapshotInfo();
  out.snapExpect = {points: pts2, level: lvl2};
  out.snapInfo = info ? {
    atOk: typeof info.at === 'string' && !isNaN(Date.parse(info.at)),
    tasks: info.summary.tasks, habits: info.summary.habits, goals: info.summary.goals,
    level: info.summary.level, points: info.summary.points,
    diaries: info.summary.diaries, moods: info.summary.moods,
    taskTitles: info.state.tasks.map(x => x.title),
    name: info.state.profile.characterName, charId: info.state.profile.characterId
  } : null;
  out.snapHas = S.hasSnapshot();
  const rs = S.restoreSnapshot();
  out.snapRestore = rs ? {tasks: rs.tasks.map(x => x.title), name: rs.profile.characterName} : null;
  const manualRaw = localStorage.getItem(ND.APP.backupKey + '.manual') || '';
  out.manualHasFontKey = manualRaw.indexOf('fontKey') >= 0 || manualRaw.indexOf('"font"') >= 0;

  /* 깨진 스냅샷 */
  localStorage.setItem(ND.APP.backupKey + '.manual', '{broken');
  out.snapBroken = {info: S.getSnapshotInfo(), restore: S.restoreSnapshot()};
  localStorage.setItem(ND.APP.backupKey + '.manual', JSON.stringify({at: new Date().toISOString(), data: []}));
  out.snapWrongData = S.getSnapshotInfo();
  localStorage.setItem(ND.APP.backupKey + '.manual', JSON.stringify({at: new Date().toISOString(), data: {hello: 1}}));
  out.snapNotApp = S.getSnapshotInfo();

  /* clearSnapshot */
  S.clearSnapshot();
  out.snapCleared = {info: S.getSnapshotInfo(), has: S.hasSnapshot()};
  S.setFontPref('normal');
  return out;
}"""

# ── 화면 JS: 글자 크기·적용 상태 수집 ──────────────────────────────────────
FONT_JS = r"""() => {
  const q = (s) => document.querySelector(s);
  const fs = (s) => { const el = q(s); return el ? parseFloat(getComputedStyle(el).fontSize) : null; };
  const html = document.documentElement;
  return {
    attr: html.getAttribute('data-font'),
    mode: html.getAttribute('data-mode'),
    stored: ND.Storage.getFontPref(),
    rawKey: localStorage.getItem(ND.APP.fontKey),
    body: parseFloat(getComputedStyle(document.body).fontSize),
    sizes: {
      body: parseFloat(getComputedStyle(document.body).fontSize),
      title: fs('.modal__title'),
      label: fs('.setting-row__label'),
      desc: fs('.setting-row__desc'),
      input: fs('.input, .select'),
      screenTitle: fs('.topbar__title'),
      taskTitle: fs('.task-title'),
      btn: fs('#modal-root .seg__btn'),
      backupLast: fs('#snapshot-summary') || fs('.backup-last')
    },
    stateJson: localStorage.getItem('noah-daily.state.v1') || ''
  };
}"""


# ── 1. 정적 검증 ─────────────────────────────────────────────────────────────
def static_checks():
    print('· 1. 정적 검증')
    data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
    storage = open(os.path.join(ROOT, 'js', 'storage.js'), encoding='utf-8').read()
    app = open(os.path.join(ROOT, 'js', 'app.js'), encoding='utf-8').read()
    logic = open(os.path.join(ROOT, 'js', 'logic.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'css', 'style.css'), encoding='utf-8').read()
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    dist_path = os.path.join(ROOT, 'dist', 'noah-daily.html')
    dist = open(dist_path, encoding='utf-8').read()
    index = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()

    if "version: '1.32.0'" in data:
        ok('앱 버전 1.32.0')
    else:
        bad('data.js 버전이 1.32.0이 아님')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.32.0-1':
        ok('서비스워커 캐시 noah-daily-v1.32.0-1')
    else:
        bad('서비스워커 캐시 이상: %s' % (m.group(1) if m else '없음'))

    if ('schemaVersion: 2' in data and "fontKey: 'noah-daily.font.v1'" in data
            and "storageKey: 'noah-daily.state.v1'" in data and "backupKey: 'noah-daily.backup.v1'" in data
            and "backupMetaKey: 'noah-daily.backup-meta.v1'" in data):
        ok('data.js: schemaVersion 2 유지 · 별도 글자 크기 키 noah-daily.font.v1 (기존 키 그대로)')
    else:
        bad('data.js 저장 키/스키마 이상')
    if ('font' not in data[data.find('ND.DEFAULT_SETTINGS'):data.find('ND.DEFAULT_SETTINGS') + 420].replace('font-family', '')):
        ok('data.js: DEFAULT_SETTINGS·상태 구조에 글자 크기 필드 없음 (상태·백업과 분리)')
    else:
        bad('DEFAULT_SETTINGS 에 font 필드가 들어감')
    if 'schedule' not in storage and 'font' not in storage[storage.find('/* settings */'):storage.find('/* progress */')]:
        ok('storage.js validate: 1.32.0에서 settings 정리 로직 변경 없음 (기존 백업 호환 그대로)')
    else:
        bad('storage.js settings 검증이 바뀜')

    st_need = ['getFontPref: function', 'setFontPref: function', 'ND.APP.fontKey', 'rawGet(ND.APP.fontKey)',
               'rawSet(ND.APP.fontKey, \'large\')', 'rawRemove(ND.APP.fontKey)',
               'getSnapshotInfo: function', 'clearSnapshot: function', 'snapshot: function', 'restoreSnapshot: function',
               'hasSnapshot: function', "ND.APP.backupKey + '.manual'", 'summary: res.summary']
    miss = [x for x in st_need if x not in storage]
    if not miss:
        ok('storage.js: getFontPref·setFontPref(별도 키) · getSnapshotInfo({at,state,summary}) · clearSnapshot · 기존 snapshot/restoreSnapshot/hasSnapshot 유지')
    else:
        bad('storage.js 누락: %s' % miss)
    if storage.count('rawRemove(ND.APP.fontKey)') >= 2:
        ok('storage.js: clear(false) 전체 초기화 때 글자 크기 키도 정리')
    else:
        bad('storage.js: clear(false) 글자 크기 정리 없음')

    app_need = ['data-font', "St.getFontPref() === 'large' ? 'large' : 'normal'",
                "field__label\">글자 크기", 'seg seg--font', "data-act=\"set-font\"", "['normal', '보통'], ['large', '크게']",
                'aria-pressed="', "'set-font': function", 'St.setFontPref(']
    miss = [x for x in app_need if x not in app]
    if not miss:
        ok('app.js: applyTheme data-font · 설정 「글자 크기」 보통/크게(seg--font · aria-pressed) · set-font → St.setFontPref')
    else:
        bad('app.js 글자 크기 누락: %s' % miss)

    snap_need = ['var snapInfo = St.getSnapshotInfo();', 'id="snapshot-row"', 'data-act="snapshot-open"',
                 'id="snapshot-none"', 'id="snapshot-desc"', 'id="snapshot-summary"', '직전 기록으로 되돌리기',
                 'function modalSnapUndo()', "else if (m.type === 'snapundo') html = modalSnapUndo();",
                 "data-act=\"snap-undo-apply\"", 'id="snap-undo-btn"', "'snapshot-open': function",
                 "'snap-undo-apply': function", 'St.clearSnapshot()', "toast('직전 기록으로 되돌렸어요'"]
    miss = [x for x in snap_need if x not in app]
    if not miss:
        ok('app.js: 설정 데이터 「직전 기록으로 되돌리기」 있음/없음 줄 · modalSnapUndo 확인 시트(취소/되돌리기) · snapshot-open·snap-undo-apply(토스트·즉시 재렌더·스냅샷 소비)')
    else:
        bad('app.js 스냅샷 되돌리기 누락: %s' % miss)
    if ('「직전 기록으로 되돌리기」로 되돌릴 수 있어요' in app and '새 기록을 저장하면 사라져요' not in app):
        ok('app.js: 백업 미리보기·기록 초기화 안내 문구를 실제 동작(「직전 기록으로 되돌리기」)에 맞게 수정')
    else:
        bad('app.js 안내 문구가 실제 동작과 맞지 않음')
    if "function modalConfirm" in app and "diary" in app:
        ok('app.js: 기존 모달·확인 시트 구조 유지')

    if 'function unlock' not in logic and 'ND.REWARDS' in data:
        ok('logic.js: 보상·XP·밸런스 규칙 변경 없음 (1.32.0 logic 수정 없음)')
    else:
        bad('logic.js 변경 감지')

    # CSS: 365개 font-size px 규칙마다 html[data-font="large"] ×1.125 짝
    css_no_large = '\n'.join(ln for ln in css.split('\n') if not ln.strip().startswith('html[data-font="large"]'))
    orig = re.findall(r'(?<![0-9.])font-size:\s*([0-9.]+)px', re.sub(r'/\*.*?\*/', '', css_no_large, flags=re.S))
    large = re.findall(r'font-size:\s*([0-9.]+)px', '\n'.join(
        ln for ln in css.split('\n') if ln.strip().startswith('html[data-font="large"]')))
    expect = sorted('%g' % round(float(v) * 1.125, 4) for v in orig)
    got = sorted('%g' % float(v) for v in large)
    if len(orig) >= 365 and expect == got:
        ok('style.css: px font-size %d개 규칙 전부 html[data-font="large"] ×1.125 짝(값 일치 %d개) — 규칙 바로 뒤 삽입으로 캐스케이드 순서 유지' % (len(orig), len(large)))
    else:
        bad('style.css 글자 크게 짝 이상: 원본 %d / 큰 %d / 차이 %s' % (len(orig), len(large), sorted(set(expect) ^ set(got))[:6]))
    css_need = ['html[data-font="large"] body { font-size: 16.875px; }',
                'html[data-font="large"] .btn { font-size: 15.75px; }',
                'html[data-font="large"] .modal__title { font-size: 19.125px; }',
                'html[data-font="large"] .task-title { font-size: 16.3125px; }',
                'html[data-font="large"] .setting-row__label { font-size: 15.1875px; }',
                'html[data-font="large"] .field__hint { font-size: 12.9375px; }',
                'html[data-font="large"] .backup-last { font-size: 12.375px; }',
                '.seg--font .seg__btn { min-height: var(--tap); }',
                'html[data-font="large"] .set-card__actions .btn { gap: 0; padding: 0 5px; white-space: nowrap; }',
                'html[data-font="large"] .set-card__actions .btn .ic { display: none; }',
                'html[data-font="large"] .section-head .muted { word-break: keep-all; overflow-wrap: anywhere; text-wrap: balance; }']
    miss = [x for x in css_need if x not in css]
    if not miss:
        ok('style.css: 대표 규칙(body 16.875 · .btn 15.75 · .modal__title 19.125 · .task-title 16.3125 · 라벨 15.1875 · 힌트 12.9375 · .backup-last 12.375) · 글자 크기 버튼 44px · 크게 보정 3종')
    else:
        bad('style.css 대표 규칙 누락: %s' % miss)
    if 'data-font="normal"' not in css and '1.24.0: 글자 크기 선택' in css:
        ok('style.css: 1.32.0 블록 · 보통 모드에 새는 규칙 없음(html[data-font="large"] 한정)')
    else:
        bad('style.css 1.32.0 블록/보통 누출 이상')
    if '1.23.0 — 다크 모드 대비 보정' in css and '--text-mute: #B2A097;' in css and '--text-mute: #9E8D82;' in css:
        ok('style.css: 1.23.0 다크 대비 보정·라이트 토큰 그대로')

    doc_path = os.path.join(ROOT, 'docs', 'v1.24.0.md')
    ref_path = os.path.join(ROOT, 'docs', 'v1.24.0-references.md')
    if os.path.exists(doc_path) and os.path.getsize(doc_path) >= 5000:
        dd = open(doc_path, encoding='utf-8').read()
        need_d = ['글자 크기', '보통', '크게', 'data-font', '12.5%', '1.125', 'fontKey', 'noah-daily.font.v1',
                  '직전 기록으로 되돌리기', '스냅샷', 'manual', 'getSnapshotInfo', 'clearSnapshot', '취소', '되돌리기',
                  'schemaVersion 2', 'v1240test', '한계']
        if all(x in dd for x in need_d):
            ok('docs/v1.24.0.md: %.1fKB · 글자 크기·스냅샷 되돌리기·검증 절차·한계' % (os.path.getsize(doc_path) / 1024))
        else:
            bad('docs/v1.24.0.md 내용 부족: %s' % [x for x in need_d if x not in dd])
    else:
        bad('docs/v1.24.0.md 없음/작음')
    if os.path.exists(ref_path) and os.path.getsize(ref_path) >= 1000:
        dr = open(ref_path, encoding='utf-8').read()
        names = ['WCAG', 'Material Design', 'Apple', 'Android', 'NN/g']
        links = re.findall(r'https?://[^\s)]+', dr)
        if all(n in dr for n in names) and len(links) >= 5 and '레퍼런스' in dr:
            ok('docs/v1.24.0-references.md: 글자 크기·되돌리기 사례 %d곳(%s) 링크' % (len(links), ', '.join(names)))
        else:
            bad('docs/v1.24.0-references.md 내용 부족 (links %d)' % len(links))
    else:
        bad('docs/v1.24.0-references.md 없음/작음')

    if ('1.32.0' in readme and 'docs/v1.24.0.md' in readme and 'v1.24.0-references.md' in readme
            and 'v1240test.py' in readme and 'verify_live_v1240.py' in readme
            and 'docs/v1.23.0.md' in readme and '글자 크기' in readme and '직전 기록으로 되돌리기' in readme):
        ok('README.md: 1.32.0·글자 크기·직전 기록으로 되돌리기·docs 링크·테스트 안내 반영 · 이전 문서 링크 유지')
    else:
        bad('README.md 1.32.0 반영 부족')

    if ("version: '1.32.0'" in dist and 'noah-daily.font.v1' in dist and 'data-font' in dist
            and 'snapshot-open' in dist and 'snap-undo-apply' in dist and '직전 기록으로 되돌리기' in dist
            and '1.23.0 — 다크 모드 대비 보정' in dist and '--text-mute: #B2A097' in dist):
        ok('dist 단일 파일 1.24.0: 글자 크기·스냅샷 되돌리기 코드·스타일 포함(1.23.0 다크 보정 유지)')
    else:
        bad('dist 에 1.32.0 기능이 없음')
    dkb = os.path.getsize(dist_path) / 1024
    duri = len(re.findall(r'data:image/(?:webp|png|jpeg);base64,', dist))
    if duri == 93 and 2828 < dkb < 3100:
        ok('dist: %.1fKB (1.23.0 2,828.5KB 대비 %+.1fKB) · data URI %d개(그림 자산 그대로) · 3,100KB 미만' % (dkb, dkb - 2828.5, duri))
    else:
        bad('dist 용량/데이터URI 이상: %.1fKB · %d개' % (dkb, duri))
    if 'import-file' in index:
        ok('index.html: 숨은 파일 입력 #import-file 그대로')


# ── 2. 로직 검증 ─────────────────────────────────────────────────────────────
def logic_checks(page):
    print('· 2. 로직 (글자 크기 별도 키 · 스냅샷 조회)')
    d = page.evaluate(LOGIC_JS)
    if d['key'] == 'noah-daily.font.v1' and d['defaultPref'] == 'normal' and d['defaultRaw'] is None:
        ok('글자 크기 기본: 보통(normal) · 별도 키 %s 없음' % d['key'])
    else:
        bad('글자 크기 기본 이상: %s' % {k: d[k] for k in ('key', 'defaultPref', 'defaultRaw')})
    if d['setLarge'] == 'large' and d['largeRaw'] == 'large' and d['setNormal'] == 'normal' and d['normalRaw'] is None:
        ok('setFontPref: large → 별도 키에 "large" 저장 · normal → 키 제거(보통)')
    else:
        bad('setFontPref 이상: %s' % {k: d[k] for k in ('setLarge', 'largeRaw', 'setNormal', 'normalRaw')})
    if d['setBogus'] == 'normal' and d['bogusRaw'] is None and d['prefAfterBogus'] == 'normal':
        ok('setFontPref: 잘못된 값은 보통으로 안전하게')
    else:
        bad('setFontPref 잘못된 값 처리 실패')
    if not d['exportFontLeak'] and d['stateUnchangedByPref'] and not d['stateHasFont']:
        ok('글자 크기는 state·백업에 없음: 설정 전후 state 저장 문자열 동일 · settings에 font 없음 · exportJSON에 fontKey 없음')
    else:
        bad('글자 크기가 state/백업에 들어감: leak %s same %s hasFont %s' % (d['exportFontLeak'], d['stateUnchangedByPref'], d['stateHasFont']))
    kt = d['keepAfterClearTrue']
    af = d['afterClearFalse']
    if kt['pref'] == 'large' and kt['raw'] == 'large' and kt['meta'] and af['pref'] == 'normal' and af['raw'] is None and not af['meta']:
        ok('clear(true) 보관 삭제 때 글자 크기·백업 메타 유지 · clear(false) 전체 초기화 때 글자 크기 키 정리')
    else:
        bad('clear 글자 크기 정리 이상: %s / %s' % (kt, af))

    if d['snapNone']['info'] is None and not d['snapNone']['has'] and d['snapNone']['restore'] is None:
        ok('스냅샷 없음: getSnapshotInfo null · hasSnapshot false · restoreSnapshot null')
    else:
        bad('스냅샷 없음 처리 이상: %s' % d['snapNone'])
    si = d['snapInfo']
    se = d['snapExpect']
    if (d['snapWrite'] and si and si['atOk'] and si['tasks'] == 2 and si['habits'] == 1 and si['goals'] == 1
            and si['level'] == se['level'] and si['points'] == se['points'] and si['diaries'] == 1 and si['moods'] == 1
            and si['taskTitles'] == ['스냅 할 일 1', '스냅 할 일 2'] and si['name'] == '나비' and si['charId'] == 'cat'):
        ok('snapshot(state) → getSnapshotInfo: at ISO · 요약(할 일 2·습관 1·목표 1·일기 1·기분 1·Lv.%d·별 %d) · 검증된 state 반환' % (se['level'], se['points']))
    else:
        bad('getSnapshotInfo 이상: %s expect %s' % (si, se))
    if d['snapHas'] and d['snapRestore'] and d['snapRestore']['tasks'] == ['스냅 할 일 1', '스냅 할 일 2'] and d['snapRestore']['name'] == '나비':
        ok('hasSnapshot true · 기존 restoreSnapshot 그대로 (할 일 2 · 나비)')
    else:
        bad('restoreSnapshot/hasSnapshot 이상: %s %s' % (d['snapHas'], d['snapRestore']))
    if not d['manualHasFontKey']:
        ok('스냅샷 저장 내용에도 글자 크기 없음 (기록 데이터만 보관)')
    else:
        bad('스냅샷에 글자 크기가 들어감')
    if d['snapBroken']['info'] is None and d['snapBroken']['restore'] is None and d['snapWrongData'] is None and d['snapNotApp'] is None:
        ok('깨진 스냅샷 JSON·배열 data·앱 데이터 아님 → 모두 null (오류 없이 안전)')
    else:
        bad('깨진 스냅샷 방어 실패: %s %s %s' % (d['snapBroken'], d['snapWrongData'], d['snapNotApp']))
    if d['snapCleared']['info'] is None and not d['snapCleared']['has']:
        ok('clearSnapshot: 스냅샷 소비 후 null · hasSnapshot false')
    else:
        bad('clearSnapshot 이상: %s' % d['snapCleared'])


# ── 3. 화면 검증: 글자 크기 ───────────────────────────────────────────────────
def _ratio(a, b):
    if not a or not b:
        return None
    return round(a / b, 4)


def font_ui_checks(page):
    print('· 3. 화면 — 글자 크기 보통/크게 · 새로고침 유지')
    errs = []
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(VT.SEED_DARK, {})
    page.wait_for_timeout(600)
    # 글자 크기 확인은 라이트로 (다크 대비는 뒤에서 따로)
    page.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); }")
    page.wait_for_timeout(350)

    page.evaluate("() => ND.App.actions['settings-open']()")
    page.wait_for_timeout(420)
    base = page.evaluate(FONT_JS)
    field = page.evaluate("""() => {
      const btns = Array.from(document.querySelectorAll('#modal-root [data-act="set-font"]')).map(b => { const r = b.getBoundingClientRect();
        return {t: b.textContent.trim(), v: b.getAttribute('data-value'), on: b.classList.contains('is-active'), pressed: b.getAttribute('aria-pressed'), h: Math.round(r.height), w: Math.round(r.width)}; });
      const lbl = Array.from(document.querySelectorAll('#modal-root .field__label')).map(x => x.textContent);
      const hint = document.querySelector('#modal-root .seg--font').closest('.field').querySelector('.field__hint');
      return {btns, idx: lbl.indexOf('글자 크기'), hint: hint ? hint.textContent : ''};
    }""")
    b0, b1 = field['btns'][0], field['btns'][1]
    if (field['idx'] >= 0 and [b['t'] for b in field['btns']] == ['보통', '크게'] and [b['v'] for b in field['btns']] == ['normal', 'large']
            and b0['on'] and not b1['on'] and b0['pressed'] == 'true' and b1['pressed'] == 'false'
            and b0['h'] >= 44 and b1['h'] >= 44 and b0['w'] > 80 and b1['w'] > 80):
        ok('설정 → 모양 「글자 크기」: 보통/크게 버튼 44px(%dpx·%dpx) · 기본 보통 활성(aria-pressed) · 안내 문구 있음' % (b0['h'], b1['h']))
    else:
        bad('글자 크기 설정 UI 이상: %s' % field)
    if base['attr'] == 'normal' and base['stored'] == 'normal' and base['rawKey'] is None and base['body'] == 15:
        ok('기본 상태: html[data-font="normal"] · body 15px · 별도 키 없음')
    else:
        bad('기본 글자 크기 상태 이상: %s' % {k: base[k] for k in ('attr', 'stored', 'rawKey', 'body')})

    # 「크게」 즉시 적용
    page.click('[data-act="set-font"][data-value="large"]')
    page.wait_for_timeout(420)
    large = page.evaluate(FONT_JS)
    after = page.evaluate("""() => {
      const btns = Array.from(document.querySelectorAll('#modal-root [data-act="set-font"]')).map(b => ({v: b.getAttribute('data-value'), on: b.classList.contains('is-active'), pressed: b.getAttribute('aria-pressed')}));
      return {btns, modal: ND.App.ui.modal && ND.App.ui.modal.type};
    }""")
    ratios = {k: _ratio(large['sizes'][k], base['sizes'][k]) for k in large['sizes']}
    rs_ok = all(r is not None and abs(r - 1.125) <= 0.002 for r in ratios.values())
    if (large['attr'] == 'large' and large['stored'] == 'large' and large['rawKey'] == 'large'
            and large['body'] == 16.875 and rs_ok and after['modal'] == 'settings'
            and after['btns'][1]['on'] and not after['btns'][0]['on'] and after['btns'][1]['pressed'] == 'true'):
        ok('「크게」 누르면 즉시 html[data-font="large"] · body 15→16.875px · 대표 글자(시트 제목·라벨·버튼·할 일·카드) ×1.125 (%s) · 설정 시트 유지'
           % {k: (round(v, 3) if v else v) for k, v in ratios.items()})
    else:
        bad('「크게」 적용 이상: %s / ratios %s / after %s' % ({k: large[k] for k in ('attr', 'stored', 'rawKey', 'body')}, ratios, after))
    if large['stateJson'] and '"font"' not in large['stateJson'] and 'fontKey' not in large['stateJson']:
        ok('글자 크기는 state 저장에 없음 (별도 키 noah-daily.font.v1 에만)')
    else:
        bad('글자 크기가 state에 저장됨')

    # 새로고침 유지
    page.reload(wait_until='networkidle')
    page.wait_for_timeout(900)
    page.evaluate("() => ND.App.actions['settings-open']()")
    page.wait_for_timeout(420)
    rel = page.evaluate(FONT_JS)
    rel_btn = page.evaluate("""() => Array.from(document.querySelectorAll('#modal-root [data-act="set-font"]')).map(b => ({v: b.getAttribute('data-value'), on: b.classList.contains('is-active')}))""")
    if (rel['attr'] == 'large' and rel['stored'] == 'large' and rel['body'] == 16.875 and rel['sizes']['label'] == 15.1875
            and rel_btn[1]['on'] and not rel_btn[0]['on']):
        ok('새로고침 후에도 html[data-font="large"]·body 16.875px·설정 「크게」 활성 유지')
    else:
        bad('새로고침 후 글자 크기 유지 실패: %s / %s' % ({k: rel[k] for k in ('attr', 'stored', 'body')}, rel_btn))
    page.screenshot(path=os.path.join(OUT, 'settings-large-390.png'))

    # 「보통」 되돌리기
    page.click('[data-act="set-font"][data-value="normal"]')
    page.wait_for_timeout(380)
    back = page.evaluate(FONT_JS)
    if (back['attr'] == 'normal' and back['stored'] == 'normal' and back['rawKey'] is None and back['body'] == 15
            and back['sizes']['label'] == 13.5):
        ok('「보통」 누르면 즉시 원래 크기(body 15px · 라벨 13.5px) · 별도 키 제거')
    else:
        bad('「보통」 되돌리기 이상: %s' % {k: back[k] for k in ('attr', 'stored', 'rawKey', 'body')})

    # 다시 크게로 두고 콘솔 확인
    page.click('[data-act="set-font"][data-value="large"]')
    page.wait_for_timeout(300)
    if not errs:
        ok('글자 크기 조작 중 콘솔·페이지 오류 0')
    else:
        bad('글자 크기 조작 오류: %s' % errs[:3])


# ── 4. 화면 검증: 스냅샷 되돌리기 흐름 ─────────────────────────────────────────
def snapshot_ui_checks(ctx):
    print('· 4. 화면 — 백업 복원 직전 스냅샷 · 되돌리기/취소/없음')
    page = ctx.new_page()
    errs, failed = [], []
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('requestfailed', lambda r: failed.append(r.url))
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(VT.BACKUP_SEED, {})
    page.wait_for_timeout(600)
    seedA = page.evaluate('() => window.__stateA')
    seedB = page.evaluate('() => window.__backupB')
    seedA_lv = page.evaluate('(xp) => ND.levelInfo(xp).level', seedA['xp'])
    seedA_pts = format(seedA['points'], ',')

    # 글자 크기를 크게로 두고 백업 흐름 내내 유지되는지 본다
    page.evaluate("() => { ND.Storage.setFontPref('large'); ND.App.setState(ND.App.getState()); }")
    page.wait_for_timeout(300)

    # 스냅샷 없음 상태
    page.evaluate("() => ND.App.actions['settings-open']()")
    page.wait_for_timeout(420)
    none1 = page.evaluate("""() => ({
      none: !!document.getElementById('snapshot-none'),
      row: !!document.getElementById('snapshot-row'),
      txt: (document.getElementById('snapshot-none') || {}).textContent.replace(/\\s+/g, ' ').trim(),
      tap: !!document.querySelector('#modal-root [data-act="snapshot-open"]')
    })""")
    if none1['none'] and not none1['row'] and '되돌릴 기록이 없어요' in none1['txt'] and not none1['tap']:
        ok('스냅샷 없을 때 설정 데이터: 「직전 기록으로 되돌리기」 안내 줄(#snapshot-none)만 · 누를 수 없음 · 되돌리기 줄 없음')
    else:
        bad('스냅샷 없음 UI 이상: %s' % none1)
    page.evaluate("() => ND.App.actions['snapshot-open']()")
    page.wait_for_timeout(420)
    none_try = page.evaluate("() => ({modal: ND.App.ui.modal && ND.App.ui.modal.type, toasts: Array.from(document.querySelectorAll('.toast__text')).map(x => x.textContent)})")
    if none_try['modal'] == 'settings' and any('되돌릴 직전 기록이 없어요' in t for t in none_try['toasts']):
        ok('스냅샷 없이 snapshot-open → 설정 유지 + 경고 토스트 「되돌릴 직전 기록이 없어요.」')
    else:
        bad('스냅샷 없음 snapshot-open 처리 이상: %s' % none_try)

    # 스냅샷 없이 확인 시트를 직접 열면 빈 안내
    page.evaluate("() => { ND.App.ui.modal = {type: 'snapundo', data: {}}; ND.App.render(); }")
    page.wait_for_timeout(380)
    empty_sheet = page.evaluate("""() => ({
      title: (document.getElementById('modal-title') || {}).textContent,
      empty: !!document.querySelector('#modal-root .empty'),
      etitle: (document.querySelector('#modal-root .empty__title') || {}).textContent,
      desc: (document.querySelector('#modal-root .empty__desc') || {}).textContent,
      foot: Array.from(document.querySelectorAll('.modal__foot .btn')).map(b => b.textContent.trim())
    })""")
    if (empty_sheet['title'] == '직전 기록으로 되돌리기' and empty_sheet['empty'] and empty_sheet['etitle'] == '되돌릴 기록이 없어요'
            and '백업을 복원하거나 기록을 초기화하면' in empty_sheet['desc']
            and empty_sheet['foot'] == ['닫기']):
        ok('스냅샷 없이 확인 시트: 빈 안내 「되돌릴 기록이 없어요」 + 「닫기」만 (되돌리기 버튼 없음)')
    else:
        bad('빈 스냅샷 시트 이상: %s' % empty_sheet)
    page.evaluate("() => ND.App.actions['modal-close']()")
    page.wait_for_timeout(300)

    # 백업 덮어쓰기 → 스냅샷 생성
    page.evaluate("() => ND.App.actions['settings-open']()")
    page.wait_for_timeout(360)
    page.click('[data-act="data-import"]')
    page.wait_for_timeout(380)
    page.set_input_files('#import-file', {'name': 'noah-daily-backup-20261221-0844.json', 'mimeType': 'application/json', 'buffer': seedB['text'].encode('utf-8')})
    page.wait_for_timeout(620)
    page.click('#import-apply-btn')
    page.wait_for_timeout(800)
    after_import = page.evaluate("""() => { const st = ND.App.getState(); const info = ND.Storage.getSnapshotInfo();
      return {modal: ND.App.ui.modal, tasks: st.tasks.map(x => x.title), name: st.profile.characterName,
        font: document.documentElement.getAttribute('data-font'), pref: ND.Storage.getFontPref(),
        info: info ? {at: info.at, summary: info.summary, taskTitles: info.state.tasks.map(x => x.title), name: info.state.profile.characterName} : null,
        toasts: Array.from(document.querySelectorAll('.toast__text')).map(x => x.textContent)}; }""")
    inf = after_import['info']
    if (after_import['modal'] is None and after_import['tasks'] == seedB['tasks'] and after_import['name'] == '보리'
            and inf and inf['taskTitles'] == seedA['tasks'] and inf['name'] == '나비'
            and inf['summary']['tasks'] == 1 and inf['summary']['habits'] == 1 and inf['summary']['level'] == 7
            and after_import['font'] == 'large' and after_import['pref'] == 'large'
            and '백업을 복원했어요' in after_import['toasts']):
        ok('백업 「덮어쓰기」: 보리(dog)·할 일 3으로 복원 · 직전 A(나비·할 일 1) 스냅샷 보관 · 글자 크기 「크게」 유지')
    else:
        bad('백업 복원/스냅샷 생성 이상: %s' % after_import)

    # 새로고침 후에도 스냅샷 유지
    page.reload(wait_until='networkidle')
    page.wait_for_timeout(900)
    page.evaluate("() => ND.App.actions['settings-open']()")
    page.wait_for_timeout(420)
    row_after_reload = page.evaluate("() => !!document.getElementById('snapshot-row')")
    if row_after_reload:
        ok('새로고침 후에도 스냅샷 유지 (설정에 되돌리기 줄 표시)')
    else:
        bad('새로고침 후 스냅샷 사라짐')
    snap_at = page.evaluate("() => { const i = ND.Storage.getSnapshotInfo(); return i ? i.at : null; }")
    kstSnap = VT.kst_text(snap_at) if snap_at else ''
    row = page.evaluate("""() => ({
      row: !!document.getElementById('snapshot-row'),
      none: !!document.getElementById('snapshot-none'),
      desc: (document.getElementById('snapshot-desc') || {}).textContent,
      summary: (document.getElementById('snapshot-summary') || {}).textContent,
      label: (document.querySelector('#snapshot-row .setting-row__label') || {}).textContent,
      tap: !!document.querySelector('#modal-root [data-act="snapshot-open"]')
    })""")
    if (row['row'] and not row['none'] and row['label'] == '직전 기록으로 되돌리기'
            and row['desc'] == kstSnap + ' · 할 일 1개 · 습관 1개 · Lv.%d' % seedA_lv
            and row['summary'] == '별 %s개 · 백업 복원·초기화 직전에 보관한 기록' % seedA_pts and row['tap']):
        ok('설정 데이터 「직전 기록으로 되돌리기」 줄: %s · %s' % (row['desc'], row['summary']))
    else:
        bad('스냅샷 줄 표시 이상: %s (기대 시각 %s)' % (row, kstSnap))

    # 확인 시트
    page.click('#snapshot-row')
    page.wait_for_timeout(420)
    sheet = page.evaluate("""() => ({
      title: (document.getElementById('modal-title') || {}).textContent,
      sub: (document.querySelector('.modal__sub') || {}).textContent,
      rows: Array.from(document.querySelectorAll('#snap-preview .row')).map(r => Array.from(r.children).map(c => c.textContent.trim()).join(' = ')),
      at: (document.getElementById('snap-at') || {}).textContent,
      hint: (document.querySelector('#modal-root .field__hint') || {}).textContent,
      foot: Array.from(document.querySelectorAll('.modal__foot .btn')).map(b => ({t: b.textContent.trim(), h: Math.round(b.getBoundingClientRect().height)})),
      btn: !!document.getElementById('snap-undo-btn'),
      state: localStorage.getItem('noah-daily.state.v1')
    })""")
    want_rows = ['보관 시각 = ' + kstSnap, '할 일 = 1개', '습관 = 1개', '목표 = 1개', '일기 · 기분 = 1편 · 1일', '레벨 / 별 = Lv.%d · %s개' % (seedA_lv, seedA_pts)]
    if (sheet['title'] == '직전 기록으로 되돌리기' and sheet['sub'] == '되돌리기 전에 내용을 확인해 주세요'
            and sheet['rows'] == want_rows and sheet['at'] == kstSnap and '지금 기록은 이 내용으로 바뀌어요' in sheet['hint']
            and [f['t'] for f in sheet['foot']] == ['취소', '되돌리기'] and all(f['h'] >= 44 for f in sheet['foot'])
            and sheet['btn'] and '백업 할 일 1' in sheet['state']):
        ok('확인 시트: 보관 시각 %s · 할 일 1 · 습관 1 · 목표 1 · 일기 1편/기분 1일 · Lv.%d·별 %s · 안내 · 「취소」/「되돌리기」 44px · 아직 복원 전' % (kstSnap, seedA_lv, seedA_pts))
    else:
        bad('되돌리기 확인 시트 이상: %s (기대 %s)' % (sheet, want_rows))
    page.screenshot(path=os.path.join(OUT, 'snapundo-sheet-390.png'))

    # 「취소」 → 그대로
    page.click('.modal__foot [data-act="modal-close"]')
    page.wait_for_timeout(420)
    cancelled = page.evaluate("""() => ({modal: ND.App.ui.modal, name: ND.App.getState().profile.characterName,
      tasks: ND.App.getState().tasks.map(x => x.title), snap: !!ND.Storage.getSnapshotInfo()})""")
    if cancelled['modal'] is None and cancelled['name'] == '보리' and cancelled['tasks'] == seedB['tasks'] and cancelled['snap']:
        ok('확인 시트 「취소」: 시트만 닫히고 데이터(보리·백업 할 일 3)·스냅샷 그대로')
    else:
        bad('스냅샷 되돌리기 취소 이상: %s' % cancelled)

    # 「되돌리기」 → 복원
    page.evaluate("() => ND.App.actions['settings-open']()")
    page.wait_for_timeout(360)
    page.click('#snapshot-row')
    page.wait_for_timeout(380)
    page.click('#snap-undo-btn')
    page.wait_for_timeout(700)
    undone = page.evaluate("""() => { const st = ND.App.getState();
      return {modal: ND.App.ui.modal, tasks: st.tasks.map(x => x.title), name: st.profile.characterName, cid: st.profile.characterId,
        points: st.progress.points, level: ND.levelInfo(st.progress.xp).level, habits: st.habits.map(x => x.title),
        goals: st.goals.map(x => x.title), notes: Object.keys(st.logs).filter(k => st.logs[k] && st.logs[k].note).map(k => st.logs[k].note),
        stored: localStorage.getItem('noah-daily.state.v1') || '', homeText: (document.getElementById('screen') || {}).textContent || '',
        snap: ND.Storage.getSnapshotInfo(), hasSnap: ND.Storage.hasSnapshot(), rawSnap: localStorage.getItem('noah-daily.backup.v1.manual'),
        font: document.documentElement.getAttribute('data-font'), pref: ND.Storage.getFontPref(),
        toasts: Array.from(document.querySelectorAll('.toast__text')).map(x => x.textContent)}; }""")
    if (undone['modal'] is None and undone['tasks'] == seedA['tasks'] and undone['name'] == '나비' and undone['cid'] == 'cat'
            and undone['points'] == seedA['points'] and undone['level'] == seedA_lv and undone['habits'] == ['아침 스트레칭']
            and undone['goals'] == ['현재 목표'] and undone['notes'] == ['현재 상태의 일기']
            and '현재 할 일 1' in undone['stored'] and '현재 할 일 1' in undone['homeText']
            and undone['snap'] is None and not undone['hasSnap'] and undone['rawSnap'] is None
            and undone['font'] == 'large' and undone['pref'] == 'large'
            and '직전 기록으로 되돌렸어요' in undone['toasts']):
        ok('「되돌리기」: 나비(cat)·할 일 [현재 할 일 1]·습관·목표·일기·별 %s·Lv.%d 즉시 복원 · 저장 반영 · 홈 재렌더 · 토스트 · 스냅샷 소비 · 글자 크기 「크게」 유지' % (seedA_pts, seedA_lv))
    else:
        bad('스냅샷 되돌리기 결과 이상: %s' % {k: undone[k] for k in ('modal', 'tasks', 'name', 'cid', 'points', 'habits', 'goals', 'notes', 'snap', 'hasSnap', 'font', 'toasts')})

    # 되돌린 뒤 설정에는 다시 안내 줄
    page.evaluate("() => ND.App.actions['settings-open']()")
    page.wait_for_timeout(400)
    none2 = page.evaluate("() => ({none: !!document.getElementById('snapshot-none'), row: !!document.getElementById('snapshot-row')})")
    if none2['none'] and not none2['row']:
        ok('되돌린 뒤 설정 데이터: 스냅샷 소비 → 다시 「되돌릴 기록이 없어요」 안내 줄')
    else:
        bad('되돌린 뒤 설정 표시 이상: %s' % none2)
    page.evaluate("() => ND.App.actions['modal-close']()")
    page.wait_for_timeout(260)

    # 기록 초기화 → 스냅샷 → 되돌리기
    page.evaluate("() => ND.App.actions['settings-open']()")
    page.wait_for_timeout(340)
    page.click('[data-act="data-reset"]')
    page.wait_for_timeout(380)
    reset_hint = page.evaluate("() => (document.querySelector('#modal-root .field__hint') || {}).textContent")
    page.click('[data-act="reset-apply"]')
    page.wait_for_timeout(700)
    after_reset = page.evaluate("""() => { const st = ND.App.getState(); const info = ND.Storage.getSnapshotInfo();
      return {tasks: st.tasks.length, habits: st.habits.length, info: info ? {summary: info.summary, taskTitles: info.state.tasks.map(x => x.title)} : null,
        font: document.documentElement.getAttribute('data-font')}; }""")
    if ('「직전 기록으로 되돌리기」로 되돌릴 수 있어요' in reset_hint and after_reset['tasks'] == 0 and after_reset['habits'] == 0
            and after_reset['info'] and after_reset['info']['summary']['tasks'] == 1
            and after_reset['info']['taskTitles'] == seedA['tasks'] and after_reset['font'] == 'large'):
        ok('기록 초기화(기록만) → 스냅샷 보관(할 일 1) · 초기화 안내 문구도 「직전 기록으로 되돌리기」로 안내')
    else:
        bad('기록 초기화 스냅샷 이상: hint %r / %s' % (reset_hint[:40], after_reset))
    page.evaluate("() => ND.App.actions['settings-open']()")
    page.wait_for_timeout(360)
    page.click('#snapshot-row')
    page.wait_for_timeout(380)
    page.click('#snap-undo-btn')
    page.wait_for_timeout(700)
    res_undo = page.evaluate("() => ({tasks: ND.App.getState().tasks.map(x => x.title), snap: !!ND.Storage.getSnapshotInfo(), toasts: Array.from(document.querySelectorAll('.toast__text')).map(x => x.textContent)})")
    if res_undo['tasks'] == seedA['tasks'] and not res_undo['snap'] and any('직전 기록으로 되돌렸어요' in t for t in res_undo['toasts']):
        ok('기록 초기화 되돌리기: 할 일 [현재 할 일 1] 복원 · 스냅샷 소비 · 토스트')
    else:
        bad('기록 초기화 되돌리기 이상: %s' % res_undo)

    # 깨진 스냅샷은 안내 줄로
    page.evaluate("() => localStorage.setItem('noah-daily.backup.v1.manual', '{broken'); ND.App.actions['settings-open']();")
    page.wait_for_timeout(380)
    broken_ui = page.evaluate("() => ({none: !!document.getElementById('snapshot-none'), row: !!document.getElementById('snapshot-row')})")
    if broken_ui['none'] and not broken_ui['row']:
        ok('깨진 스냅샷: 설정에 되돌리기 줄 없이 안내 줄만 (안전)')
    else:
        bad('깨진 스냅샷 UI 이상: %s' % broken_ui)
    page.evaluate("() => { ND.App.actions['modal-close'](); localStorage.removeItem('noah-daily.backup.v1.manual'); }")
    page.wait_for_timeout(260)

    if not errs and not [u for u in failed if 'favicon' not in u]:
        ok('스냅샷 되돌리기 흐름 콘솔·페이지·요청 오류 0')
    else:
        bad('스냅샷 흐름 오류: %s %s' % (errs[:2], failed[:2]))
    page.close()


# ── 5. 화면 검증: 다크 모드 대비 (새 UI 포함) ────────────────────────────────
def _audit(page, root='#screen'):
    return page.evaluate(VT.AUDIT_JS, {'root': root})


def _assert_dark(page, label, root='#screen'):
    page.wait_for_timeout(420)
    r = _audit(page, root)
    if not r['textItems'] and not r['borderItems']:
        ok('다크 대비 %s — 글자·테두리 4.5:1 미만 0' % label)
    else:
        bad('다크 대비 %s — 글자 %d · 테두리 %d건: %s' % (label, len(r['textItems']), len(r['borderItems']), VT._fmt_fails(r)))


def dark_contrast_checks(ctx):
    print('· 5. 화면 — 다크 모드 대비 (새 UI·글자 크게 포함)')
    page = ctx.new_page()
    errs = []
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(VT.SEED_DARK, {})
    page.wait_for_timeout(600)

    # 1) 다크 + 보통: 설정(스냅샷 없음) → 다크 + 크게
    page.evaluate("() => ND.App.actions['settings-open']()")
    _assert_dark(page, '설정(스냅샷 없음 · 보통)', '#modal-root')
    page.evaluate("() => { ND.Storage.setFontPref('large'); ND.App.setState(ND.App.getState()); ND.App.actions['settings-open'](); }")
    page.wait_for_timeout(360)
    _assert_dark(page, '설정(스냅샷 없음 · 크게)', '#modal-root')

    # 2) 빈 확인 시트
    page.evaluate("() => { ND.Storage.clearSnapshot(); ND.App.ui.modal = {type: 'snapundo', data: {}}; ND.App.render(); }")
    _assert_dark(page, '되돌리기 빈 시트 · 크게', '#modal-root')
    page.evaluate("() => ND.App.actions['modal-close']()")
    page.wait_for_timeout(300)

    # 3) 스냅샷 있는 설정 + 확인 시트
    page.evaluate("""() => { const out = ND.Storage.exportJSON(ND.App.getState()); const res = ND.Storage.parseBackup(out.text); res.fileName = 'live.json';
      ND.App.ui.pendingImport = res; ND.App.ui.modal = {type: 'import', data: {}}; ND.App.render(); document.body.style.overflow = 'hidden'; }""")
    page.wait_for_timeout(400)
    _assert_dark(page, '백업 미리보기 · 크게', '#modal-root')
    page.evaluate("() => { ND.App.actions['import-apply'](); }")
    page.wait_for_timeout(800)
    page.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'dark'; ND.App.setState(s); ND.App.actions['settings-open'](); }")
    page.wait_for_timeout(420)
    _assert_dark(page, '설정(스냅샷 있음 · 크게)', '#modal-root')
    page.evaluate("() => ND.App.actions['snapshot-open']()")
    page.wait_for_timeout(420)
    _assert_dark(page, '되돌리기 확인 시트 · 크게', '#modal-root')
    page.evaluate("() => ND.App.actions['modal-close']()")
    page.wait_for_timeout(300)

    # 4) 다크 홈 (크게)
    page.evaluate("() => document.querySelector('.nav-item[data-tab=\"home\"]').click()")
    page.wait_for_timeout(340)
    _assert_dark(page, '홈 · 다크 · 크게')

    if not errs:
        ok('다크 대비 점검 중 콘솔·페이지 오류 0')
    else:
        bad('다크 대비 점검 오류: %s' % errs[:3])
    page.close()


# ── 6. 화면 검증: 레이아웃 (390·320 · 글자 크게) ─────────────────────────────
def layout_checks(browser):
    print('· 6. 레이아웃 — 390×844 · 320×568 (글자 크게)')
    for w, h in [(390, 844), (320, 568)]:
        ctx = browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, locale='ko-KR',
                                  timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        errs, failed = [], []
        page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: errs.append(str(e)))
        page.on('requestfailed', lambda r: failed.append(r.url))
        page.goto(BASE + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(700)
        page.evaluate(VT.SEED_DARK, {})
        page.wait_for_timeout(600)
        page.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); }")
        page.wait_for_timeout(380)

        fails = []

        def probe(name, root='#screen'):
            page.wait_for_timeout(300)
            clip = page.evaluate(VT.CLIP_CHECK)
            line = page.evaluate(VT.LINE_ANALYZE, root)
            msgs = []
            if clip['sw'] > clip['cw']:
                msgs.append('scrollW %s>%s' % (clip['sw'], clip['cw']))
            if clip['over']:
                msgs.append('over:%s' % clip['over'][:3])
            if line['orphans']:
                msgs.append('orph:%s' % [(o['cls'][:20], o['last']) for o in line['orphans'][:3]])
            if line['mids']:
                msgs.append('mid:%s' % [(m['cls'][:20], m['text'][:14]) for m in line['mids'][:2]])
            if msgs:
                fails.append('%s: %s' % (name, ' | '.join(msgs)))

        def click(sel):
            page.evaluate("(s) => { const el = document.querySelector(s); if (el) el.click(); }", sel)
            page.wait_for_timeout(380)

        def close():
            page.evaluate("() => { const el = document.querySelector('#modal-root [data-act=\"modal-close\"]'); if (el) el.click(); }")
            page.wait_for_timeout(260)

        for t, nm in [('home', '홈'), ('calendar', '캘린더'), ('character', '캐릭터'), ('records', '기록'), ('stats', '통계')]:
            page.evaluate("(t) => { const n = document.querySelector('.nav-item[data-tab=\"' + t + '\"]'); if (n) n.click(); }", t)
            probe(nm)
        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"home\"]').click()")
        page.wait_for_timeout(300)
        click('[data-act="habit-detail"]'); probe('습관 상세', '#modal-root'); close()
        click('[data-act="goal-detail"]'); probe('목표 상세', '#modal-root'); close()
        click('.task-main[data-act="task-edit"]'); probe('할 일 편집', '#modal-root'); close()
        page.evaluate("() => document.querySelector('.nav-item[data-tab=\"stats\"]').click()")
        page.wait_for_timeout(300)
        click('[data-act="month-open"]'); probe('이번 달 리포트', '#modal-root'); close()
        # 스냅샷 있는 설정 + 확인 시트
        page.evaluate("() => { const st = ND.App.getState(); ND.Storage.snapshot(st); ND.App.actions['settings-open'](); }")
        page.wait_for_timeout(380)
        probe('설정(스냅샷 있음)', '#modal-root')
        click('#snapshot-row'); probe('되돌리기 확인 시트', '#modal-root')
        foot = page.evaluate("""() => Array.from(document.querySelectorAll('.modal__foot .btn')).map(b => { const r = b.getBoundingClientRect();
          return {t: b.textContent.trim(), h: Math.round(r.height), top: Math.round(r.top), right: Math.round(r.right)}; })""")
        if len(foot) == 2 and all(f['h'] >= 44 for f in foot) and foot[0]['top'] == foot[1]['top'] and foot[1]['right'] <= w:
            ok('%d 되돌리기 확인 시트 하단 「취소」「되돌리기」 44px 한 줄 (right %d ≤ %d)' % (w, foot[1]['right'], w))
        else:
            bad('%d 확인 시트 하단 버튼 이상: %s' % (w, foot))
        if w == 320:
            page.screenshot(path=os.path.join(OUT, 'settings-large-320.png'))
        close()
        page.evaluate("() => { ND.Storage.clearSnapshot(); ND.App.ui.modal = {type: 'snapundo', data: {}}; ND.App.render(); }")
        page.wait_for_timeout(300)
        probe('되돌리기 빈 시트', '#modal-root'); close()

        # 글자 크기 버튼 44px
        page.evaluate("() => ND.App.actions['settings-open']()")
        page.wait_for_timeout(360)
        seg_h = page.evaluate("""() => Array.from(document.querySelectorAll('#modal-root .seg--font .seg__btn')).map(b => Math.round(b.getBoundingClientRect().height))""")
        close()
        if len(seg_h) == 2 and all(x >= 44 for x in seg_h):
            ok('%d 글자 크기 「보통」「크게」 버튼 높이 %s (≥44px)' % (w, seg_h))
        else:
            bad('%d 글자 크기 버튼 높이 이상: %s' % (w, seg_h))

        if not fails:
            ok('%d×%d 글자 크게: 12개 화면·시트 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0' % (w, h))
        else:
            bad('%d 레이아웃 실패 %d: %s' % (w, len(fails), fails[:5]))
        if not errs and not [u for u in failed if 'favicon' not in u]:
            ok('%d 레이아웃 점검 오류 0' % w)
        else:
            bad('%d 오류: %s %s' % (w, errs[:2], failed[:2]))
        ctx.close()


# ── 7. dist 단일 파일 ────────────────────────────────────────────────────────
def dist_checks(browser):
    print('· 7. dist 단일 파일 (assets 없이)')
    dhttp = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=os.path.join(ROOT, 'dist')))
    dbase = 'http://127.0.0.1:%d/' % dhttp.server_address[1]
    threading.Thread(target=dhttp.serve_forever, daemon=True).start()
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                              timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
    page = ctx.new_page()
    errs, failed = [], []
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'HTTP response code' not in m.text else None)
    page.on('pageerror', lambda e: errs.append(str(e)) if 'HTTP response code' not in str(e) else None)
    page.on('requestfailed', lambda r: failed.append(r.url))
    page.goto(dbase + 'noah-daily.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(VT.BACKUP_SEED, {})
    page.wait_for_timeout(600)
    seedA = page.evaluate('() => window.__stateA')
    seedB = page.evaluate('() => window.__backupB')
    ver = page.evaluate('() => ND.APP.version')
    # 글자 크게
    page.evaluate("() => ND.App.actions['settings-open']()")
    page.wait_for_timeout(360)
    page.click('[data-act="set-font"][data-value="large"]')
    page.wait_for_timeout(360)
    large = page.evaluate(FONT_JS)
    # 백업 → 스냅샷 → 되돌리기
    page.click('[data-act="data-import"]')
    page.wait_for_timeout(360)
    page.set_input_files('#import-file', {'name': 'dist-backup.json', 'mimeType': 'application/json', 'buffer': seedB['text'].encode('utf-8')})
    page.wait_for_timeout(560)
    page.click('#import-apply-btn')
    page.wait_for_timeout(800)
    page.evaluate("() => ND.App.actions['settings-open']()")
    page.wait_for_timeout(400)
    row = page.evaluate("() => ({row: !!document.getElementById('snapshot-row'), desc: (document.getElementById('snapshot-desc') || {}).textContent})")
    page.click('#snapshot-row')
    page.wait_for_timeout(380)
    page.click('#snap-undo-btn')
    page.wait_for_timeout(700)
    undone = page.evaluate("""() => ({tasks: ND.App.getState().tasks.map(x => x.title), name: ND.App.getState().profile.characterName,
      font: document.documentElement.getAttribute('data-font'), snap: ND.Storage.getSnapshotInfo(),
      toasts: Array.from(document.querySelectorAll('.toast__text')).map(x => x.textContent)})""")
    # 새로고침 후 글자 크기 유지
    page.reload(wait_until='networkidle')
    page.wait_for_timeout(800)
    rel = page.evaluate("() => ({attr: document.documentElement.getAttribute('data-font'), body: parseFloat(getComputedStyle(document.body).fontSize)})")
    if (ver == '1.32.0' and large['attr'] == 'large' and large['body'] == 16.875
            and row['row'] and '할 일 1개 · 습관 1개' in row['desc']
            and undone['tasks'] == seedA['tasks'] and undone['name'] == '나비' and undone['font'] == 'large' and undone['snap'] is None
            and '직전 기록으로 되돌렸어요' in undone['toasts']
            and rel['attr'] == 'large' and rel['body'] == 16.875 and not errs and not [u for u in failed if 'favicon' not in u]):
        ok('dist 단일 파일: 버전 1.32.0 · 글자 크게 즉시(body 16.875px) · 백업 → 스냅샷 줄 · 되돌리기(나비·할 일 1·토스트) · 새로고침 유지(body 16.875px) · 오류 0 (assets 없이)')
    else:
        bad('dist 단일 파일 이상: ver %s / large %s / row %s / undone %s / rel %s / err %s %s'
            % (ver, large['attr'], row, {k: undone[k] for k in ('tasks', 'name', 'font', 'toasts')}, rel, errs[:2], failed[:2]))
    ctx.close()
    dhttp.shutdown()


# ── 실행 ─────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    static_checks()

    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    BASE = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-dev-shm-usage', '--no-sandbox', '--disable-gpu', '--renderer-process-limit=1', '--mute-audio'])
        ctx_logic = b.new_context(viewport={'width': 390, 'height': 844}, locale='ko-KR', timezone_id='Asia/Seoul')
        page_logic = ctx_logic.new_page()
        page_logic.goto(BASE + 'index.html', wait_until='networkidle')
        page_logic.wait_for_timeout(700)
        logic_checks(page_logic)
        ctx_logic.close()

        ctx_font = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                                 timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        font_ui_checks(ctx_font.new_page())
        ctx_font.close()

        ctx_snap = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                                 timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        snapshot_ui_checks(ctx_snap)
        ctx_snap.close()

        ctx_dark = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                                 timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        dark_contrast_checks(ctx_dark)
        ctx_dark.close()

        layout_checks(b)
        dist_checks(b)
        b.close()
    httpd.shutdown()

    print('=' * 62)
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗ ' + i)
        sys.exit(1)
    print('1.32.0 글자 크기·스냅샷 되돌리기 검증 통과 (%d개)' % len(checks))
