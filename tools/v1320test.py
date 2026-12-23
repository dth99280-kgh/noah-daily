#!/usr/bin/env python3
"""NOAH Daily 1.37.0 신규 검증: 월 요약 「메모만 N일」 · 달력 안내에 점 뜻 연결.

확인 항목
  · 정적: 버전 1.37.0 · sw 캐시 noah-daily-v1.37.0-1 · schemaVersion 2 유지(새 저장 필드 0) · logic 변경 0 ·
    app(monthMemoOnlyCount — 달력 점과 같은 기준 · #month-mood-memo-only 「메모만 N일」 1일 이상일 때만 ·
    .mood-cal__hint 새 문구 「점(•)은 메모만 있는 날 · 날짜를 눌러 보거나 남겨요」 · 1.31.0 메모 점·hasRec 유지) ·
    css(1.37.0 블록 .month-mood__memo-only --text-soft · 새 글자 크기 규칙 0 → px font-size 392쌍 유지 · 1.31.0~1.28.0 블록 유지) ·
    docs/v1.37.0.md · README · 레퍼런스 메모 · dist 1.37.0/data URI 93/2,900KB 미만
  · 로직(변경 0 확인): 실행 중 버전 1.37.0 · schemaVersion 2 · 상태 키 22개 그대로 ·
    setNote/setMood/clearLog/moodMonthStats 그대로(메모만 있는 날은 기분 통계 0일)
  · 화면(390×844, 시드: 오늘 12/22 · 기분 7일 · 메모만 있는 날 12/14 · 지난달 11/7 메모만):
    - 이번 달 월 요약: 「기분 기록 7일」 아래 「메모만 1일」 — #month-mood-memo-only · 첫 .month-mood__stat 안 ·
      값 아래·겹침 0 · 10.5px · --text-soft(라이트 대비 5.76:1 ≥4.5) · span(버튼 아님·tabindex 없음) ·
      달력 메모 점 1곳과 수 일치
    - 달력 안내: 새 문구 · aria-hidden · 달력 안 · 10.5px · 대비 ≥4.5 · 390 한 줄 · 단어 중간 줄바꿈 0
    - 메모 추가(빈 날 12/5): 입력·저장 → 요약 「메모만 2일」·점 2곳 즉시 갱신 · 삭제 확인 → 「메모만 1일」 복귀
    - 메모만 있던 날(12/14)에 기분 추가 → 요약 「메모만」 사라짐(0일 숨김)·기분 8일·점 0 → 기분 다시 끄기 →
      「메모만 1일」 복귀·점 재생성 → 메모만 남은 날 기록 삭제 → 0일 숨김·점 0 → 같은 날 메모만 다시 저장 →
      「메모만 1일」 재표시
    - 0일 숨김 시드(기분+메모 같은 날·기분만·공백만 메모·미래 메모): #month-mood-memo-only 요소 없음 ·
      카드 글자에 '메모만' 없음 · 점 0 · 빈 날에 메모만 저장 → 「메모만 1일」 나타남 → 삭제 → 다시 숨김
    - ‹ 지난달(2026-11): 「메모만 1일」·11/7 점 1곳 · 「이번 달 보기」 복귀
  · 다크 대비: 기록(요약 「메모만 1일」 7.62:1 · 안내 · 달력) · 지난달 · 글자 크게(11.8125px) — 글자·테두리 4.5:1 미만 0
  · 레이아웃(390×844·320×568, 글자 크게·일반): 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 ·
    320 글자 크게 안내 2줄 균형(점(•)은 메모만 있는 날 · / 날짜를 눌러 보거나 남겨요) · 「메모만 1일」 칸 안 · 값과 겹침 0 · 콘솔 0
  · dist 단일 파일(assets 없이): 1.37.0 · 「메모만 1일」·안내 문구 · 빈 날 메모 저장 → 「메모만 2일」 → 삭제 → 「메모만 1일」 · 오류 0
"""
import functools
import http.server
import importlib.util
import os
import re
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v1320test')
os.makedirs(OUT, exist_ok=True)
RESEARCH = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'research', 'noah-daily-memo-summary-refs.md')
RESEARCH_OLD = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'research', 'noah-daily-memo-dot-refs.md')


def _load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, 'tools', fname))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


VT = _load('v1230test', 'v1230test.py')
V7 = _load('v1270test', 'v1270test.py')
V8 = _load('v1280test', 'v1280test.py')
V9 = _load('v1290test', 'v1290test.py')
V11 = _load('v1310test', 'v1310test.py')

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


SEED_UI = V7.SEED_UI
SEED_NO_MOOD = V7.SEED_NO_MOOD
TAP_PROBE_JS = V9.TAP_PROBE_JS
MODAL_JS = V9.MODAL_JS
verify_tap = V9.verify_tap
hint_contrast = V9.hint_contrast
parse_rgb = V9.parse_rgb
contrast = V8.contrast
CELL_JS = V11.CELL_JS
SHEET_JS = V11.SHEET_JS
cell_by_key = V11.cell_by_key
dot_shape_ok = V11.dot_shape_ok

HINT_TEXT = '점(•)은 메모만 있는 날 · 날짜를 눌러 보거나 남겨요'
OLD_HINT = '날짜를 누르면 그날 기록을 보거나 남길 수 있어요'


def fmt_fails(r):
    return VT._fmt_fails(r)


# ── 화면 JS: 월 요약 「메모만 N일」·안내 문구·줄 나눔 ─────────────────────────
SUMMARY_JS = r"""() => {
  const q = (s) => document.querySelector(s);
  const txt = (el) => el ? el.textContent.replace(/\s+/g, ' ').trim() : null;
  function lines(el) {
    const node = el.firstChild; if (!node) return [];
    const t = el.textContent, range = document.createRange(), out = [];
    for (let i = 0; i < t.length; i++) {
      range.setStart(node, i); range.setEnd(node, i + 1);
      const rects = range.getClientRects();
      if (!rects.length) continue;
      const top = Math.round(rects[0].top + rects[0].height / 2);
      if (out.length && out[out.length - 1].top === top) {
        out[out.length - 1].text += t[i];
        out[out.length - 1].right = Math.max(out[out.length - 1].right, rects[0].right);
        out[out.length - 1].left = Math.min(out[out.length - 1].left, rects[0].left);
      } else {
        out.push({top: top, text: t[i], left: rects[0].left, right: rects[0].right});
      }
    }
    return out.map(l => ({top: l.top, text: l.text, w: l.right - l.left}));
  }
  const mini = q('#month-mood-mini'), card = mini ? mini.querySelector('.month-mood') : null;
  const memo = q('#month-mood-memo-only'), total = q('#month-mood-total');
  const stat = memo ? memo.closest('.month-mood__stat') : null;
  const cal = q('#month-mood-cal'), hint = q('.mood-cal__hint');
  const mr = memo ? memo.getBoundingClientRect() : null, tr = total ? total.getBoundingClientRect() : null;
  const sr = stat ? stat.getBoundingClientRect() : null, hr = hint ? hint.getBoundingClientRect() : null;
  const cr = cal ? cal.getBoundingClientRect() : null;
  const mcs = memo ? getComputedStyle(memo) : null;
  const firstStat = mini ? mini.querySelector('.month-mood__stat') : null;
  return {
    ver: ND.APP.version, month: txt(q('#month-mood-month')), title: mini ? txt(mini.querySelector('.section-head h2')) : null,
    total: txt(total), totalN: total ? parseInt(total.textContent, 10) : null,
    hasMemo: !!memo, memo: memo ? {
      txt: txt(memo), raw: memo.textContent, id: memo.id, cls: memo.className, tag: memo.tagName,
      fs: parseFloat(mcs.fontSize), fw: mcs.fontWeight, color: mcs.color, bg: getComputedStyle(stat).backgroundColor,
      inStat: !!stat && stat.contains(memo), firstStat: !!firstStat && stat === firstStat,
      below: mr && tr ? mr.top >= tr.bottom - 0.5 : null,
      overlap: mr && tr ? !(mr.bottom <= tr.top + 0.5 || tr.bottom <= mr.top + 0.5 || mr.right <= tr.left + 0.5 || tr.right <= mr.left + 0.5) : null,
      insideStat: mr && sr ? (mr.left >= sr.left - 0.5 && mr.right <= sr.right + 0.5 && mr.top >= sr.top - 0.5 && mr.bottom <= sr.bottom + 0.5) : null,
      lines: lines(memo), w: mr ? mr.width : 0, h: mr ? mr.height : 0,
      tabindex: memo.getAttribute('tabindex'), role: memo.getAttribute('role'), ariaHidden: memo.getAttribute('aria-hidden')
    } : null,
    dots: document.querySelectorAll('#month-mood-cal .mood-cal__memo-dot').length,
    memoCells: Array.from(document.querySelectorAll('#month-mood-cal .mood-cal__cell.is-memo')).map(c => c.getAttribute('data-key')),
    hint: hint ? {
      txt: txt(hint), fs: parseFloat(getComputedStyle(hint).fontSize), color: getComputedStyle(hint).color,
      bg: getComputedStyle(cal).backgroundColor, hidden: hint.getAttribute('aria-hidden'), inCal: cal.contains(hint),
      inside: hr && cr ? (hr.left >= cr.left - 0.5 && hr.right <= cr.right + 0.5 && hr.top >= cr.top - 0.5 && hr.bottom <= cr.bottom + 0.5) : null,
      lines: lines(hint), w: hr ? hr.width : 0, h: hr ? hr.height : 0
    } : null,
    cardText: card ? txt(card) : null,
    hasMoodEmpty: !!q('#month-mood-empty') || !!(card && card.classList.contains('is-empty')),
    sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth
  };
}"""

# 0일 숨김 시드: 기분+메모 같은 날(메모만 아님) · 기분만 · 공백만 메모 · 미래 메모 → 메모만 있는 날 0
SEED_ZERO = r"""() => {
  const L = ND.Logic, T = L.todayKey(), cur = T.slice(0, 7), day = L.parseKey(T).getDate();
  const pad = (n) => (n < 10 ? '0' : '') + n;
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.settings.mode = 'light'; st.settings.accent = 'peach';
  L.setMood(st, cur + '-01', 4); L.setNote(st, cur + '-01', '기분과 메모 같이');
  L.setMood(st, cur + '-02', 2);
  st.logs[cur + '-03'] = {mood: null, note: '   ', updatedAt: new Date().toISOString()};
  const last = new Date(Number(cur.slice(0, 4)), Number(cur.slice(5, 7)), 0).getDate();
  st.logs[cur + '-' + pad(last)] = {mood: null, note: '미래 메모', updatedAt: new Date().toISOString()};
  ND.Storage.save(st); ND.App.setState(st);
  window.__seed = {T: T, cur: cur, day: day, last: last, pm: L.shiftMonthKey(cur, -1)};
  const r = document.querySelector('.nav-item[data-tab="records"]'); if (r) r.click();
}"""


def memo_contrast(s):
    m = s.get('memo')
    if not m:
        return None
    fg, bg = parse_rgb(m['color']), parse_rgb(m['bg'])
    if not fg or not bg:
        return None
    return contrast(fg, bg)


def hint_c(s):
    h = s.get('hint')
    if not h:
        return None
    fg, bg = parse_rgb(h['color']), parse_rgb(h['bg'])
    if not fg or not bg:
        return None
    return contrast(fg, bg)


def hint_lines_ok(s, want_lines):
    """안내 문구 줄: want_lines줄 · 각 줄 6자 이상 · 단어 중간 줄바꿈 0 · 마지막 줄 고아 아님."""
    h = s.get('hint')
    if not h:
        return False, 'hint 없음'
    ls = h['lines']
    if len(ls) != want_lines:
        return False, '줄 수 %d(기대 %d): %s' % (len(ls), want_lines, [l['text'] for l in ls])
    if ''.join(l['text'] for l in ls) != HINT_TEXT:
        return False, '줄 합침이 문구와 다름: %r' % ''.join(l['text'] for l in ls)
    for i, l in enumerate(ls):
        if len(l['text'].strip()) < 6:
            return False, '짧은 줄: %r' % l['text']
    for i in range(len(ls) - 1):
        cur = ls[i]['text'].rstrip()
        nxt = ls[i + 1]['text'].lstrip()
        if not ls[i]['text'].endswith(' ') and cur and nxt and ('가' <= cur[-1] <= '힣') and ('가' <= nxt[0] <= '힣'):
            return False, '단어 중간 줄바꿈: %r | %r' % (cur[-6:], nxt[:6])
    maxw = max(l['w'] for l in ls)
    if ls[-1]['w'] < maxw * 0.22:
        return False, '고아 줄: %r' % ls[-1]['text']
    return True, ' / '.join(l['text'] for l in ls)


# ── 1. 정적 검증 ─────────────────────────────────────────────────────────────
def static_checks():
    print('· 1. 정적 검증')
    data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
    logic = open(os.path.join(ROOT, 'js', 'logic.js'), encoding='utf-8').read()
    app = open(os.path.join(ROOT, 'js', 'app.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'css', 'style.css'), encoding='utf-8').read()
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    dist_path = os.path.join(ROOT, 'dist', 'noah-daily.html')
    dist = open(dist_path, encoding='utf-8').read()
    index = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()

    if "version: '1.37.0'" in data:
        ok('앱 버전 1.37.0')
    else:
        bad('data.js 버전이 1.37.0이 아님')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.37.0-1':
        ok('서비스워커 캐시 noah-daily-v1.37.0-1')
    else:
        bad('서비스워커 캐시 이상: %s' % (m.group(1) if m else '없음'))
    if ('schemaVersion: 2' in data and "storageKey: 'noah-daily.state.v1'" in data
            and "backupKey: 'noah-daily.backup.v1'" in data and "backupMetaKey: 'noah-daily.backup-meta.v1'" in data
            and "fontKey: 'noah-daily.font.v1'" in data):
        ok('data.js: schemaVersion 2·기존 저장 키 그대로 (새 저장 필드 0)')
    else:
        bad('data.js 저장 키/스키마 이상')
    if not any(k in data for k in ('memoOnly', 'memoSummary', 'monthMemo', 'memoCount', 'moodCal')):
        ok('data.js: 1.37.0에서 기본 상태·설정 필드 추가 없음 (메모만 N일은 기존 logs 읽기만)')
    else:
        bad('data.js 에 1.37.0 저장 필드가 생김')
    if all(x in logic for x in ('moodMonthCompare: function', 'moodMonthStats: function (state, year, month, untilDay)',
                                'moodMonthBounds: function', 'shiftMonthKey: function', 'moodRangeStats: function',
                                'setMood: function', 'setNote: function', 'clearLog: function')) \
            and not any(k in logic for k in ('monthMemoOnlyCount', 'memoOnly', 'memo-only', 'moodSummary')):
        ok('logic.js: 1.37.0 로직 변경 0 (메모만 N일은 app.js에서 기존 logs 읽기만)')
    else:
        bad('logic.js 기존 함수 누락/이상')

    app_need = ['function monthMemoOnlyCount(y, m, last)',
                "if (key <= today && rec && !(rec.mood && ND.moodByValue(Number(rec.mood))) && rec.note && String(rec.note).trim()) n++;",
                'var memoOnly = monthMemoOnlyCount(d.year, d.month, d.days);',
                "'<span class=\"month-mood__label month-mood__memo-only\" id=\"month-mood-memo-only\">메모만 ' + memoOnly + '일</span>'",
                '(memoOnly ? \'<span class="month-mood__label month-mood__memo-only"',
                "점(•)은 메모만 있는 날 · 날짜를 눌러 보거나 남겨요",
                # 1.31.0 유지
                'var memo = !mo && key <= today && rec && rec.note && String(rec.note).trim();',
                "'is-empty is-memo'", 'mood-cal__memo-dot', 'var hasRec =', "data-act=\"diary-clear\""]
    miss = [x for x in app_need if x not in app]
    if not miss:
        ok('app.js: monthMemoOnlyCount(달력 점과 같은 기준) · 1일 이상일 때만 #month-mood-memo-only 「메모만 N일」 · '
           '달력 안내 새 문구 · 1.31.0 메모 점·hasRec 유지')
    else:
        bad('app.js 1.37.0 누락: %s' % miss)
    if OLD_HINT not in app:
        ok('app.js: 1.31.0 안내 문구는 새 문구로 교체됨')
    else:
        bad('app.js 에 1.31.0 안내 문구가 남음')

    css_no_large = '\n'.join(ln for ln in css.split('\n') if not ln.strip().startswith('html[data-font="large"]'))
    orig = re.findall(r'(?<![0-9.])font-size:\s*([0-9.]+)px', re.sub(r'/\*.*?\*/', '', css_no_large, flags=re.S))
    large = re.findall(r'font-size:\s*([0-9.]+)px', '\n'.join(
        ln for ln in css.split('\n') if ln.strip().startswith('html[data-font="large"]')))
    expect = sorted('%g' % round(float(v) * 1.125, 4) for v in orig)
    got = sorted('%g' % float(v) for v in large)
    if len(orig) == 392 and expect == got:
        ok('style.css: px font-size %d개 규칙 전부 html[data-font="large"] ×1.125 짝(값 일치 %d개) — 1.37.0 새 글자 크기 규칙 0(기존 .month-mood__label 짝 재사용)'
           % (len(orig), len(large)))
    else:
        bad('style.css 글자 크게 짝 이상: 원본 %d / 큰 %d / 차이 %s' % (len(orig), len(large), sorted(set(expect) ^ set(got))[:6]))
    css_need = ['1.32.0: 월 요약 메모만 N일 · 달력 안내에 점 뜻 연결',
                '.month-mood__memo-only { color: var(--text-soft); }',
                # 1.31.0~1.28.0 유지
                '1.31.0: 메모만 있는 날 작은 점 · 빈 날 시트 삭제 버튼 숨김',
                '.mood-cal__memo-dot { width: 5px; height: 5px; border-radius: 50%; background: var(--text-soft); }',
                '1.30.0: 빈 날 기록 추가 · 상단 바에 가리지 않는 스크롤 여백',
                '#month-mood-mini, button.mood-cal__cell { scroll-margin-top: 88px; }',
                '1.29.0: 기분 달력 날짜 칸 누르기 — 기록 있는 날 버튼 · 터치 영역 키우기',
                '.mood-cal__hint { display: block; text-align: center; font-size: 10.5px;',
                'html[data-font="large"] .mood-cal__hint { font-size: 11.8125px; }',
                '1.28.0: 그 달의 기분 미니 달력']
    miss = [x for x in css_need if x not in css]
    if not miss:
        ok('style.css: 1.37.0 블록(.month-mood__memo-only --text-soft) + 1.31.0~1.28.0 블록 그대로 유지')
    else:
        bad('style.css 1.37.0 규칙 누락: %s' % miss)

    doc_path = os.path.join(ROOT, 'docs', 'v1.37.0.md')
    if os.path.exists(doc_path) and os.path.getsize(doc_path) >= 5000:
        dd = open(doc_path, encoding='utf-8').read()
        need_d = ['1.37.0', 'noah-daily-v1.37.0-1', 'month-mood__memo-only', 'monthMemoOnlyCount',
                  '메모만 1일', '점(•)은 메모만 있는 날', '5.76', '7.62', 'schemaVersion 2', 'v1320test', '한계']
        if all(x in dd for x in need_d):
            ok('docs/v1.37.0.md: %.1fKB · 메모만 N일·달력 안내·대비·검증 절차·한계' % (os.path.getsize(doc_path) / 1024))
        else:
            bad('docs/v1.37.0.md 내용 부족: %s' % [x for x in need_d if x not in dd])
    else:
        bad('docs/v1.37.0.md 없음/작음')
    if os.path.exists(RESEARCH) and os.path.getsize(RESEARCH) >= 1500:
        rs = open(RESEARCH, encoding='utf-8').read()
        links = re.findall(r'https?://[^\s)]+', rs)
        if ('메모만' in rs and 'month-mood__memo-only' in rs and 'text-wrap' in rs and '1.4.10' in rs and len(links) >= 8):
            ok('research/noah-daily-memo-summary-refs.md: 메모만 N일·달력 안내 레퍼런스 메모 %.1fKB (%d링크)'
               % (os.path.getsize(RESEARCH) / 1024, len(links)))
        else:
            bad('research 레퍼런스 메모 내용 부족')
    else:
        bad('research/noah-daily-memo-summary-refs.md 없음/작음')
    if os.path.exists(RESEARCH_OLD) and os.path.getsize(RESEARCH_OLD) >= 1500:
        ok('research/noah-daily-memo-dot-refs.md (1.31.0 레퍼런스 메모) 유지')
    else:
        bad('1.31.0 레퍼런스 메모 유실')

    if ('1.37.0' in readme and '메모만 1일' in readme and 'month-mood__memo-only' in readme
            and '점(•)은 메모만 있는 날' in readme
            and 'docs/v1.37.0.md' in readme and 'docs/v1.31.0.md' in readme
            and 'v1320test.py' in readme and 'verify_live_v1320.py' in readme):
        ok('README.md: 1.37.0·메모만 N일·달력 안내 문구·docs 링크(1.37.0·1.31.0 유지)·테스트 안내 반영')
    else:
        bad('README.md 1.37.0 반영 부족')

    duri = len(re.findall(r'data:image/(?:webp|png|jpeg);base64,', dist))
    dkb = os.path.getsize(dist_path) / 1024
    if (duri == 93 and 2820 < dkb < 2900 and "version: '1.37.0'" in dist
            and 'monthMemoOnlyCount' in dist and 'month-mood__memo-only' in dist
            and '점(•)은 메모만 있는 날 · 날짜를 눌러 보거나 남겨요' in dist and OLD_HINT not in dist
            and 'mood-cal__memo-dot' in dist and 'var hasRec =' in dist and 'is-future' in dist):
        ok('dist: %.2fKB · data URI %d개(새 이미지 0) · 2,900KB 미만 · 1.37.0 메모만 N일·새 안내 문구 포함 · 옛 안내 문구 0'
           % (dkb, duri))
    else:
        bad('dist 용량/내용 이상: %.2fKB · dataURI %d' % (dkb, duri))
    if 'import-file' in index and 'js/logic.js' in index and 'js/app.js' in index:
        ok('index.html: 기존 스크립트 구성 그대로')
    else:
        bad('index.html 스크립트 구성 이상')


# ── 2. 로직 검증 (변경 0 확인) ───────────────────────────────────────────────
LOGIC_JS = r"""() => {
  const L = ND.Logic, T = L.todayKey(), cur = T.slice(0, 7);
  const pad = (n) => (n < 10 ? '0' : '') + n;
  const out = {version: ND.APP.version, schema: ND.APP.schemaVersion, stateKeys: Object.keys(ND.createState()).sort()};
  const y = Number(cur.slice(0, 4)), m = Number(cur.slice(5, 7)) - 1;
  const s = ND.createState(); s.onboarded = true;
  L.setNote(s, cur + '-01', '메모만 있는 날');
  const st0 = L.moodMonthStats(s, y, m);
  out.memoOnly = {log: s.logs[cur + '-01'] ? {mood: s.logs[cur + '-01'].mood, note: s.logs[cur + '-01'].note} : null,
    total: st0.total, avg: st0.average, top: st0.top};
  L.setMood(s, cur + '-01', 4);
  const st1 = L.moodMonthStats(s, y, m);
  out.afterMood = {mood: s.logs[cur + '-01'].mood, note: s.logs[cur + '-01'].note, total: st1.total, avg: st1.average};
  L.clearLog(s, cur + '-01');
  out.cleared = !s.logs[cur + '-01'] && L.moodMonthStats(s, y, m).total === 0;
  L.setNote(s, cur + '-02', '   ');
  out.ws = s.logs[cur + '-02'] ? {mood: s.logs[cur + '-02'].mood, len: s.logs[cur + '-02'].note.length} : null;
  L.setMood(s, cur + '-03', 9);
  out.invalid = {byVal: ND.moodByValue(9) === null, total: L.moodMonthStats(s, y, m).total};
  return out;
}"""


def logic_checks(page):
    print('· 2. 로직 — 1.37.0 변경 0 (기존 setMood·setNote·clearLog·moodMonthStats 그대로)')
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    r = page.evaluate(LOGIC_JS)
    if r['version'] == '1.37.0' and r['schema'] == 2:
        ok('실행 중 앱 버전 1.37.0 · schemaVersion 2')
    else:
        bad('실행 버전/스키마 이상: %s / %s' % (r.get('version'), r.get('schema')))
    if len(r['stateKeys']) == 22 and 'logs' in r['stateKeys'] and 'memoOnly' not in r['stateKeys']:
        ok('상태 키 %d개 그대로(새 저장 필드 0 · logs 그대로)' % len(r['stateKeys']))
    else:
        bad('상태 키 이상: %d %s' % (len(r['stateKeys']), r['stateKeys']))
    mo = r['memoOnly']
    if mo['log'] and mo['log']['mood'] is None and mo['log']['note'] == '메모만 있는 날' and mo['total'] == 0 and mo['top'] is None:
        ok('메모만 있는 날: logs에 note만 저장 · 기분 통계 0일(메모는 기분 기록이 아님) · top 없음')
    else:
        bad('메모만 있는 날 로직 이상: %s' % mo)
    am = r['afterMood']
    if str(am['mood']) == '4' and am['note'] == '메모만 있는 날' and am['total'] == 1 and abs(am['avg'] - 4.0) < 0.001:
        ok('메모만 있는 날에 기분 4 추가 → 기분 통계 1일·평균 4.0 · 메모 유지')
    else:
        bad('기분 추가 로직 이상: %s' % am)
    ws = r['ws']
    if r['cleared'] and ws and ws['mood'] is None and ws['len'] == 3:
        ok('clearLog는 그 날짜 로그만 삭제 · 공백만 메모(3칸)는 setNote가 그대로 저장(logic 변경 0)')
    else:
        bad('clearLog/공백 메모 로직 이상: %s / %s' % (r['cleared'], ws))
    inv = r['invalid']
    if inv['byVal'] and inv['total'] == 0:
        ok('잘못된 기분 값(9): moodByValue null · 기분 통계 제외 그대로')
    else:
        bad('잘못된 기분 값 로직 이상: %s' % inv)


# ── 3. 화면 — 월 요약 「메모만 N일」·달력 안내·추가/삭제 즉시 갱신 (390×844) ─
def summary_shape_ok(s, n, fs=10.5):
    m = s.get('memo')
    return bool(m and m['txt'] == '메모만 %d일' % n and m['id'] == 'month-mood-memo-only'
                and m['tag'] == 'SPAN' and m['inStat'] and m['firstStat'] and m['below'] and not m['overlap']
                and m['insideStat'] and abs(m['fs'] - fs) < 0.01 and m['tabindex'] is None and m['role'] is None
                and m['ariaHidden'] is None and 'month-mood__memo-only' in m['cls'])


def ui_checks(ctx):
    print('· 3. 화면 — 월 요약 「메모만 N일」 · 달력 안내 · 추가/삭제 즉시 갱신 (390×844)')
    page = ctx.new_page()
    errs, failed = [], []
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'AudioContext' not in m.text else None)
    page.on('pageerror', lambda e: errs.append(str(e)) if 'AudioContext' not in str(e) else None)
    page.on('requestfailed', lambda r: failed.append(r.url))
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(SEED_UI, {})
    page.wait_for_timeout(600)
    sd = page.evaluate('() => window.__seed')
    cur, pm = sd['cur'], sd['pm']
    k14, k5 = cur + '-14', cur + '-05'

    # (1) 이번 달: 요약 「메모만 1일」 · 안내 문구 · 점 수 일치
    s0 = page.evaluate(SUMMARY_JS)
    t0 = page.evaluate(TAP_PROBE_JS)
    if s0['ver'] == '1.37.0' and s0['month'] == cur[:4] + '년 ' + str(int(cur[5:7])) + '월' and s0['total'] == '7일' \
            and summary_shape_ok(s0, 1):
        ok('이번 달 월 요약: 「기분 기록 7일」 아래 「메모만 1일」(#month-mood-memo-only) — 첫 .month-mood__stat 안 · '
           '값 아래(겹침 0) · 10.5px · span(버튼 아님·tabindex 없음)')
    else:
        bad('이번 달 요약 「메모만 1일」 이상: %s / %s' % (s0.get('memo'), s0))
    mc0 = memo_contrast(s0)
    if mc0 is not None and mc0 >= 4.5:
        ok('「메모만 1일」 라이트 대비 %.2f:1 (%s on %s, ≥4.5)' % (mc0, s0['memo']['color'], s0['memo']['bg']))
    else:
        bad('「메모만 1일」 라이트 대비 부족: %s' % mc0)
    if s0['dots'] == 1 and s0['memoCells'] == [k14] and s0['memo']['txt'] == '메모만 %d일' % s0['dots']:
        ok('요약 숫자(1일)와 달력 메모 점 1곳(%s) 일치 · is-memo 칸 1개' % k14)
    else:
        bad('요약·달력 점 불일치: dots %s / cells %s / memo %s' % (s0['dots'], s0['memoCells'], s0.get('memo')))
    h0 = s0['hint']
    if h0 and h0['txt'] == HINT_TEXT and h0['hidden'] == 'true' and h0['inCal'] and h0['inside'] \
            and abs(h0['fs'] - 10.5) < 0.01 and not verify_tap(t0, 'cur'):
        ok('달력 안내 「%s」 — 달력 안 · aria-hidden · 10.5px · 달력 마크업 기대 일치' % h0['txt'])
    else:
        bad('달력 안내 이상: %s / %s / %s' % (h0, verify_tap(t0, 'cur')[:3], t0.get('hint')))
    hc0 = hint_c(s0)
    if hc0 is not None and hc0 >= 4.5:
        ok('달력 안내 라이트 대비 %.2f:1' % hc0)
    else:
        bad('달력 안내 라이트 대비 부족: %s' % hc0)
    hl0 = hint_lines_ok(s0, 1)
    if hl0[0]:
        ok('390 안내 문구 한 줄 · 단어 중간 줄바꿈 0: %s' % hl0[1])
    else:
        bad('390 안내 문구 줄 이상: %s' % hl0[1])
    page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
    page.wait_for_timeout(260)
    page.screenshot(path=os.path.join(OUT, 'summary-390.png'))

    # (2) 빈 날(12/5)에 메모만 저장 → 「메모만 2일」 즉시 갱신
    page.click('#month-mood-cal button[data-key="%s"]' % k5)
    page.wait_for_timeout(420)
    sh0 = page.evaluate(SHEET_JS)
    page.fill('#modal-root #d-note', '메모만 추가한 날')
    page.click('#modal-root [data-act="diary-save"]')
    page.wait_for_timeout(560)
    s1 = page.evaluate(SUMMARY_JS)
    a1 = page.evaluate(CELL_JS)
    c5b = cell_by_key(a1, k5)
    if not sh0['hasDel'] and s1['total'] == '7일' and summary_shape_ok(s1, 2) and s1['dots'] == 2 \
            and sorted(s1['memoCells']) == sorted([k14, k5]) and c5b and dot_shape_ok(c5b) \
            and c5b['aria'] == '12월 5일 · 메모 있음 · 기록 보기':
        ok('빈 날(%s)에 메모만 저장 → 요약 「메모만 2일」·점 2곳(%s·%s) 즉시 갱신 · 기분 기록 7일 유지 · 칸 「메모 있음 · 기록 보기」'
           % (k5, k14, k5))
    else:
        bad('메모 추가 갱신 이상: s1 %s / dots %s / c5 %s / sh0 %s' % (s1.get('memo'), s1.get('memoCells'), c5b, sh0.get('hasDel')))
    page.screenshot(path=os.path.join(OUT, 'summary-2days-390.png'))

    # (3) 추가한 메모만 있는 날 삭제 → 「메모만 1일」 복귀
    page.click('#month-mood-cal button[data-key="%s"]' % k5)
    page.wait_for_timeout(420)
    sh1 = page.evaluate(SHEET_JS)
    page.click('#modal-root [data-act="diary-clear"]')
    page.wait_for_timeout(340)
    page.click('#modal-root [data-act="confirm-ok"]')
    page.wait_for_timeout(560)
    s2 = page.evaluate(SUMMARY_JS)
    a2 = page.evaluate(CELL_JS)
    c5c = cell_by_key(a2, k5)
    if sh1['hasDel'] and summary_shape_ok(s2, 1) and s2['dots'] == 1 and c5c and not c5c['dot'] \
            and c5c['aria'] == '12월 5일 · 기록 추가':
        ok('메모만 있던 날(%s) 기록 삭제 → 요약 「메모만 1일」 즉시 복귀 · 점 1곳 · 칸 「기록 추가」' % k5)
    else:
        bad('메모 삭제 갱신 이상: s2 %s / dots %s / c5 %s' % (s2.get('memo'), s2.get('memoCells'), c5c))
    page.wait_for_timeout(2100)

    # (4) 메모만 있던 날(12/14)에 기분 추가 → 메모만 0일(숨김) · 기분 8일
    page.click('#month-mood-cal button[data-key="%s"]' % k14)
    page.wait_for_timeout(420)
    page.click('#modal-root .mood-btn[data-value="4"]')
    page.wait_for_timeout(420)
    page.click('#modal-root [data-act="modal-close"]')
    page.wait_for_timeout(480)
    s3 = page.evaluate(SUMMARY_JS)
    a3 = page.evaluate(CELL_JS)
    c14b = cell_by_key(a3, k14)
    if not s3['hasMemo'] and '메모만 0일' not in (s3['cardText'] or '') and s3['total'] == '8일' and s3['dots'] == 0 \
            and c14b and c14b['filled'] and not c14b['dot'] and c14b['aria'] == '12월 14일 · 좋음 · 기록 보기':
        ok('메모만 있던 날(%s)에 기분 「좋음」 추가 → 요약 「메모만」 사라짐(0일 숨김·요소 없음) · 기분 기록 8일 · 점 0'
           % k14)
    else:
        bad('기분 추가 뒤 요약 이상: hasMemo %s / total %s / dots %s / c14 %s' % (s3.get('hasMemo'), s3.get('total'), s3.get('dots'), c14b))

    # (5) 기분 다시 끄기 → 메모만 있는 날로 복귀 → 「메모만 1일」 재표시
    page.click('#month-mood-cal button[data-key="%s"]' % k14)
    page.wait_for_timeout(420)
    page.click('#modal-root .mood-btn[data-value="4"]')
    page.wait_for_timeout(420)
    page.click('#modal-root [data-act="modal-close"]')
    page.wait_for_timeout(480)
    s4 = page.evaluate(SUMMARY_JS)
    a4 = page.evaluate(CELL_JS)
    c14c = cell_by_key(a4, k14)
    if summary_shape_ok(s4, 1) and s4['dots'] == 1 and c14c and c14c['memo'] and dot_shape_ok(c14c) \
            and c14c['aria'] == '12월 14일 · 메모 있음 · 기록 보기':
        ok('기분 「좋음」 다시 끄기 → 메모만 있는 날 복귀 · 요약 「메모만 1일」·점 재생성 · 「메모 있음 · 기록 보기」')
    else:
        bad('기분 끄기 뒤 요약 이상: s4 %s / c14 %s' % (s4.get('memo'), c14c))

    # (6) 메모만 남은 날 기록 삭제 → 0일 숨김
    page.click('#month-mood-cal button[data-key="%s"]' % k14)
    page.wait_for_timeout(420)
    page.click('#modal-root [data-act="diary-clear"]')
    page.wait_for_timeout(340)
    page.click('#modal-root [data-act="confirm-ok"]')
    page.wait_for_timeout(560)
    s5 = page.evaluate(SUMMARY_JS)
    a5 = page.evaluate(CELL_JS)
    c14d = cell_by_key(a5, k14)
    if not s5['hasMemo'] and '메모만 0일' not in (s5['cardText'] or '') and s5['dots'] == 0 and s5['total'] == '7일' \
            and c14d and not c14d['dot'] and c14d['aria'] == '12월 14일 · 기록 추가':
        ok('메모만 있던 날(%s) 기록 삭제 → 요약 「메모만」 숨김(요소 없음) · 점 0 · 기분 기록 7일 유지' % k14)
    else:
        bad('메모만 있는 날 삭제 뒤 요약 이상: hasMemo %s / dots %s / total %s / c14 %s'
            % (s5.get('hasMemo'), s5.get('dots'), s5.get('total'), c14d))
    page.wait_for_timeout(2100)

    # (7) 같은 날 메모만 다시 저장 → 「메모만 1일」 재표시
    page.click('#month-mood-cal button[data-key="%s"]' % k14)
    page.wait_for_timeout(420)
    page.fill('#modal-root #d-note', '다시 남긴 메모')
    page.click('#modal-root [data-act="diary-save"]')
    page.wait_for_timeout(560)
    s6 = page.evaluate(SUMMARY_JS)
    if not s5['hasMemo'] and summary_shape_ok(s6, 1) and s6['dots'] == 1 and s6['memoCells'] == [k14]:
        ok('지운 날(%s)에 메모만 다시 저장 → 요약 「메모만 1일」 재표시 · 점 1곳 복귀' % k14)
    else:
        bad('메모 재저장 뒤 요약 이상: %s / dots %s' % (s6.get('memo'), s6.get('memoCells')))
    page.wait_for_timeout(2100)

    # (8) ‹ 지난달: 「메모만 1일」 (11/7) · 「이번 달 보기」 복귀
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(520)
    s7 = page.evaluate(SUMMARY_JS)
    t7 = page.evaluate(TAP_PROBE_JS)
    if s7['month'].startswith(pm[:4]) and summary_shape_ok(s7, 1) and s7['dots'] == 1 \
            and s7['memoCells'] == [pm + '-07'] and s7['hint'] and s7['hint']['txt'] == HINT_TEXT \
            and not verify_tap(t7, 'prev'):
        ok('‹ 지난달(%s): 요약 「메모만 1일」 · 11/7 점 1곳 · 달력 안내 새 문구 · 달력 기대 일치' % s7['month'])
    else:
        bad('지난달 요약 이상: s7 %s / cells %s / tap %s' % (s7.get('memo'), s7.get('memoCells'), verify_tap(t7, 'prev')[:3]))
    page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
    page.wait_for_timeout(240)
    page.screenshot(path=os.path.join(OUT, 'prev-390.png'))
    page.click('#month-mood-mini [data-act="mood-month-current"]')
    page.wait_for_timeout(500)
    s8 = page.evaluate(SUMMARY_JS)
    if s8['month'] == cur[:4] + '년 ' + str(int(cur[5:7])) + '월' and summary_shape_ok(s8, 1) and s8['dots'] == 1:
        ok('「이번 달 보기」 복귀 → 이번 달 요약 「메모만 1일」·점 1곳 유지')
    else:
        bad('이번 달 복귀 이상: %s / dots %s' % (s8.get('memo'), s8.get('dots')))

    if not errs and not [u for u in failed if 'favicon' not in u]:
        ok('요약·안내·추가/삭제 흐름 콘솔·페이지·요청 오류 0')
    else:
        bad('요약·안내 흐름 오류: %s %s' % (errs[:2], failed[:2]))
    page.close()

    # (9) 0일 숨김 시드 — 기분+메모 같은 날·기분만·공백만 메모·미래 메모는 메모만 있는 날이 아님
    page = ctx.new_page()
    errs2 = []
    page.on('console', lambda m: errs2.append(m.text) if m.type == 'error' and 'AudioContext' not in m.text else None)
    page.on('pageerror', lambda e: errs2.append(str(e)) if 'AudioContext' not in str(e) else None)
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(SEED_ZERO, {})
    page.wait_for_timeout(560)
    z0 = page.evaluate(SUMMARY_JS)
    if z0['ver'] == '1.37.0' and z0['total'] == '2일' and not z0['hasMemo'] and '메모만 0일' not in (z0['cardText'] or '') \
            and z0['dots'] == 0 and z0['hint'] and z0['hint']['txt'] == HINT_TEXT:
        ok('0일(기분+메모 같은 날 · 기분만 · 공백만 메모 · 미래 메모): #month-mood-memo-only 요소 없음 · 카드 글자에 \'메모만\' 없음 · 점 0')
    else:
        bad('0일 숨김 이상: hasMemo %s / dots %s / total %s / memo %s' % (z0.get('hasMemo'), z0.get('dots'), z0.get('total'), z0.get('memo')))
    # 이 달의 빈 지난날(4일)에 메모만 저장 → 「메모만 1일」 나타남
    k4 = z0['month'] and page.evaluate('(c) => c + "-04"', cur)
    page.click('#month-mood-cal button[data-key="%s"]' % k4)
    page.wait_for_timeout(420)
    page.fill('#modal-root #d-note', '0일 숨김 뒤 첫 메모')
    page.click('#modal-root [data-act="diary-save"]')
    page.wait_for_timeout(540)
    z1 = page.evaluate(SUMMARY_JS)
    page.click('#month-mood-cal button[data-key="%s"]' % k4)
    page.wait_for_timeout(420)
    page.click('#modal-root [data-act="diary-clear"]')
    page.wait_for_timeout(320)
    page.click('#modal-root [data-act="confirm-ok"]')
    page.wait_for_timeout(560)
    z2 = page.evaluate(SUMMARY_JS)
    if summary_shape_ok(z1, 1) and z1['dots'] == 1 and not z2['hasMemo'] and z2['dots'] == 0:
        ok('0일 상태에서 빈 날(%s) 메모만 저장 → 「메모만 1일」 나타남 → 삭제 → 다시 숨김(요소 없음)' % k4)
    else:
        bad('0일 → 나타남/숨김 이상: z1 %s / z2 hasMemo %s' % (z1.get('memo'), z2.get('hasMemo')))
    if not errs2:
        ok('0일 숨김 흐름 콘솔·페이지 오류 0')
    else:
        bad('0일 숨김 흐름 오류: %s' % errs2[:2])
    page.close()


# ── 4. 다크 모드 대비 ────────────────────────────────────────────────────────
def dark_contrast_checks(ctx):
    print('· 4. 화면 — 다크 모드 대비 (요약 「메모만 1일」 7.62:1 · 안내 · 지난달 · 글자 크게)')
    page = ctx.new_page()
    errs = []
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'AudioContext' not in m.text else None)
    page.on('pageerror', lambda e: errs.append(str(e)) if 'AudioContext' not in str(e) else None)
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(SEED_UI, {})
    page.wait_for_timeout(600)
    sd = page.evaluate('() => window.__seed')
    cur, pm = sd['cur'], sd['pm']
    page.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'dark'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
    page.wait_for_timeout(500)

    def audit(label, root='#screen'):
        page.wait_for_timeout(360)
        r = page.evaluate(VT.AUDIT_JS, {'root': root})
        if not r['textItems'] and not r['borderItems']:
            ok('다크 대비 %s — 글자·테두리 4.5:1 미만 0' % label)
        else:
            bad('다크 대비 %s — 글자 %d · 테두리 %d건: %s' % (label, len(r['textItems']), len(r['borderItems']), fmt_fails(r)))

    audit('기록(다크 · 요약 「메모만 1일」·달력 안내)')
    sd0 = page.evaluate(SUMMARY_JS)
    dmc = memo_contrast(sd0)
    dhc = hint_c(sd0)
    cc0 = V8.calendar_contrast(page.evaluate(V8.PROBE_JS))
    if sd0['hasMemo'] and dmc is not None and dmc >= 4.5 and dhc is not None and dhc >= 4.5 and cc0['min'] >= 4.5:
        ok('다크 핵심 대비: 「메모만 1일」 %.2f:1 (%s on %s) · 안내 %.2f:1 · 달력 글자 최소 %.2f'
           % (dmc, sd0['memo']['color'], sd0['memo']['bg'], dhc, cc0['min']))
    else:
        bad('다크 핵심 대비 부족: memo %s / 안내 %s / 달력 %s' % (dmc, dhc, cc0))
    page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
    page.wait_for_timeout(240)
    page.screenshot(path=os.path.join(OUT, 'dark-summary-390.png'))

    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(480)
    audit('기록(다크 · 지난달 「메모만 1일」·안내)')
    sd1 = page.evaluate(SUMMARY_JS)
    if sd1['month'].startswith(pm[:4]) and summary_shape_ok(sd1, 1) and memo_contrast(sd1) >= 4.5:
        ok('다크 지난달: 「메모만 1일」 · 대비 %.2f:1' % memo_contrast(sd1))
    else:
        bad('다크 지난달 이상: %s / %s' % (sd1.get('memo'), sd1.get('month')))
    page.click('#month-mood-mini [data-act="mood-month-current"]')
    page.wait_for_timeout(440)

    page.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
    page.wait_for_timeout(460)
    audit('기록(다크 · 글자 크게 · 「메모만 1일」·안내)')
    sd2 = page.evaluate(SUMMARY_JS)
    if sd2['hasMemo'] and abs(sd2['memo']['fs'] - 11.8125) < 0.01 and abs(sd2['hint']['fs'] - 11.8125) < 0.01 \
            and memo_contrast(sd2) >= 4.5 and hint_c(sd2) >= 4.5:
        ok('다크 글자 크게: 「메모만 1일」·안내 11.8125px · 대비 %.2f / %.2f' % (memo_contrast(sd2), hint_c(sd2)))
    else:
        bad('다크 글자 크게 이상: %s / %s' % (sd2.get('memo'), sd2.get('hint')))
    page.evaluate("() => ND.Storage.setFontPref('normal')")

    if not errs:
        ok('다크 대비 점검 중 콘솔·페이지 오류 0')
    else:
        bad('다크 대비 점검 오류: %s' % errs[:3])
    page.close()


# ── 5. 레이아웃 (390·320 · 글자 크게·일반) ──────────────────────────────────
def layout_checks(browser):
    print('· 5. 레이아웃 — 390×844 · 320×568 (글자 크게·일반 · 요약 「메모만 1일」·안내)')
    for w, h in [(390, 844), (320, 568)]:
        ctx = browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, locale='ko-KR',
                                  timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        errs, failed = [], []
        page.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'AudioContext' not in m.text else None)
        page.on('pageerror', lambda e: errs.append(str(e)) if 'AudioContext' not in str(e) else None)
        page.on('requestfailed', lambda r: failed.append(r.url))
        page.goto(BASE + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(700)
        page.evaluate(SEED_UI, {})
        page.wait_for_timeout(600)
        sd = page.evaluate('() => window.__seed')
        cur, pm = sd['cur'], sd['pm']
        k14 = cur + '-14'

        for large in (False, True):
            tag = '글자 크게' if large else '일반'
            page.evaluate("(lg) => { ND.Storage.setFontPref(lg ? 'large' : 'normal'); const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }", large)
            page.wait_for_timeout(480)
            page.wait_for_timeout(260)
            clip = page.evaluate(VT.CLIP_CHECK)
            line = page.evaluate(VT.LINE_ANALYZE, '#screen')
            s = page.evaluate(SUMMARY_JS)
            fails = []
            if clip['sw'] > clip['cw']:
                fails.append('scrollW %s>%s' % (clip['sw'], clip['cw']))
            if clip['over']:
                fails.append('over:%s' % clip['over'][:3])
            if line['orphans']:
                fails.append('orph:%s' % [(o['cls'][:20], o['last']) for o in line['orphans'][:3]])
            if line['mids']:
                fails.append('mid:%s' % [(m['cls'][:20], m['text'][:14]) for m in line['mids'][:2]])
            want_fs = 11.8125 if large else 10.5
            if not summary_shape_ok(s, 1, want_fs):
                fails.append('요약 모양: %s' % s.get('memo'))
            if s['dots'] != 1:
                fails.append('점 %s' % s.get('dots'))
            if abs(s['memo']['fs'] - want_fs) > 0.01 or abs(s['hint']['fs'] - want_fs) > 0.01:
                fails.append('글자 크기 %s / %s (기대 %s)' % (s['memo']['fs'], s['hint']['fs'], want_fs))
            want_lines = 2 if (w == 320 and large) else 1
            hl = hint_lines_ok(s, want_lines)
            if not hl[0]:
                fails.append('안내 줄: %s' % hl[1])
            if s['memo']['lines'] and len(s['memo']['lines']) > 1:
                fails.append('「메모만 1일」 줄바꿈: %s' % [l['text'] for l in s['memo']['lines']])
            if s['memo']['insideStat'] is False or s['memo']['overlap']:
                fails.append('요약 겹침/이탈')
            if not fails:
                ok('%d %s: 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 「메모만 1일」 %.4gpx 칸 안·겹침 0 · 안내 %.4gpx %d줄 [%s]'
                   % (w, tag, s['memo']['fs'], s['hint']['fs'], len(s['hint']['lines']), hl[1]))
            else:
                bad('%d %s 레이아웃 실패: %s' % (w, tag, fails[:5]))
            page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
            page.wait_for_timeout(220)
            page.screenshot(path=os.path.join(OUT, 'summary-%d-%s.png' % (w, 'large' if large else 'normal')))

        # 지난달 320/390 글자 크게 안내 줄 확인
        page.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        page.wait_for_timeout(420)
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(460)
        sp = page.evaluate(SUMMARY_JS)
        hl = hint_lines_ok(sp, 2 if w == 320 else 1)
        lp = page.evaluate(VT.CLIP_CHECK)
        linep = page.evaluate(VT.LINE_ANALYZE, '#screen')
        if summary_shape_ok(sp, 1, 11.8125) and hl[0] and lp['sw'] <= lp['cw'] and not linep['orphans'] and not linep['mids']:
            ok('%d 글자 크게 지난달: 「메모만 1일」 · 안내 %d줄 · 넘침 0 · 고아 줄 0' % (w, len(sp['hint']['lines'])))
        else:
            bad('%d 글자 크게 지난달 이상: %s / %s / %s / %s' % (w, sp.get('memo'), hl[1], lp, [(o['cls'], o['last']) for o in linep['orphans'][:2]]))
        page.evaluate("() => ND.Storage.setFontPref('normal')")

        if not errs and not [u for u in failed if 'favicon' not in u]:
            ok('%d 레이아웃 점검 오류 0' % w)
        else:
            bad('%d 오류: %s %s' % (w, errs[:2], failed[:2]))
        ctx.close()


# ── 6. dist 단일 파일 (assets 없이) ──────────────────────────────────────────
def dist_checks(browser):
    print('· 6. dist 단일 파일 (assets 없이)')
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
    page.evaluate(SEED_UI, {})
    page.wait_for_timeout(600)
    sd = page.evaluate('() => window.__seed')
    cur = sd['cur']
    k5 = cur + '-05'
    s0 = page.evaluate(SUMMARY_JS)
    page.click('#month-mood-cal button[data-key="%s"]' % k5)
    page.wait_for_timeout(420)
    page.fill('#modal-root #d-note', 'dist 메모만 남김')
    page.click('#modal-root [data-act="diary-save"]')
    page.wait_for_timeout(560)
    s1 = page.evaluate(SUMMARY_JS)
    page.click('#month-mood-cal button[data-key="%s"]' % k5)
    page.wait_for_timeout(420)
    page.click('#modal-root [data-act="diary-clear"]')
    page.wait_for_timeout(340)
    page.click('#modal-root [data-act="confirm-ok"]')
    page.wait_for_timeout(560)
    s2 = page.evaluate(SUMMARY_JS)
    if (s0['ver'] == '1.37.0' and summary_shape_ok(s0, 1) and s0['hint']['txt'] == HINT_TEXT
            and s1['memo'] and s1['memo']['txt'] == '메모만 2일' and s2['memo'] and s2['memo']['txt'] == '메모만 1일'
            and not errs and not [u for u in failed if 'favicon' not in u]):
        ok('dist 단일 파일: 버전 1.37.0 · 「메모만 1일」·새 안내 문구 · 빈 날 메모 저장 → 「메모만 2일」 → 삭제 → 「메모만 1일」 · 오류 0')
    else:
        bad('dist 단일 파일 이상: ver %s / s0 %s / s1 %s / s2 %s / err %s %s'
            % (s0.get('ver'), s0.get('memo'), s1.get('memo'), s2.get('memo'), errs[:2], failed[:2]))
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
        logic_checks(page_logic)
        ctx_logic.close()

        ctx_ui = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                               timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        ui_checks(ctx_ui)
        ctx_ui.close()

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
    print('1.37.0 메모만 N일·달력 안내 검증 통과 (%d개)' % len(checks))
