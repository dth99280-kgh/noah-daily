#!/usr/bin/env python3
"""NOAH Daily 1.36.0 신규 검증: 빈 달(기분·메모 0일) 카드에서 지난날 메모 바로 남기기.

확인 항목
  · 정적: 버전 1.36.0 · sw 캐시 noah-daily-v1.36.0-1 · schemaVersion 2 유지(새 저장 필드 0) ·
    logic 변경 0(1.33.0 moodMonthBounds hasMood/hasMemo 그대로) ·
    app(monthMoodMiniHtml 빈 달 두 분기 — 미니 달력 재사용 emptyExtra · month-mood__quick 빠른 버튼 · 가장 최근 지난날 qKey ·
    빈 달 달력 aria 「기록 없음」·안내 「날짜를 눌러 그날 기록을 남겨요」 · 1.33.0~1.28.0 유지 · 새 data-act 0) ·
    css(1.36.0 블록 .month-mood__quick 1줄 · 새 font-size 규칙 0 → px font-size 392쌍 유지 · large 396줄) ·
    docs/v1.36.0.md · README · 레퍼런스 메모 · dist 1.36.0/data URI 93/2,900KB 미만
  · 로직: 실행 중 버전 1.36.0 · schemaVersion 2 · 상태 키 22개 그대로 · moodMonthBounds 그대로(빈 달 포함) ·
    state에 새 필드 없음
  · 화면(390×844, 시드: 이번 달 빈 달(기분·메모 0일) · 지난달 메모만 1일 · 두 달 전 빈 달 · 세 달 전 기분 1일):
    - 이번 달 빈 달 카드: .month-mood.is-empty · 제목 「이번 달 기분 기록이 아직 없어요」 · 설명 그대로 ·
      미니 달력(1일~오늘 버튼 「기록 추가」 · 오늘 aria-current · 미래 is-future span) · 점 0 · data-total 0 ·
      aria 「2026년 12월 기분 달력: 기록 없음 · 오늘 23일」 · 안내 「날짜를 눌러 그날 기록을 남겨요」 한 줄·대비 ≥4.5 ·
      빠른 버튼 「12월 22일에 메모 남기기」(data-act=diary-open[재사용] · data-key=어제 · 44px↑ · 한 줄) · 기존 「오늘 기분 남기기」 44px 그대로
    - 빠른 버튼 → 어제 시트(빈 날: 삭제 버튼 없음) → 메모 저장 → v1.33.0 메모 카드 「이번 달은 기분 기록 없이 메모만 1일」·점 1곳·aria 「메모만 1일」 즉시 전환
    - 점 날짜 열기 → 메모 채워짐 · 기록 삭제 → 빈 달 카드 복귀(빠른 버튼 돌아옴) · 「기록 없음」 aria 복귀
    - 달력 1일 칸 → 시트 → 메모 저장 → 「메모만 1일」·점 1곳(1일) → 삭제 → 빈 달 카드 복귀
    - 오늘 칸(aria-current) → 오늘 시트(닫기만) · 카드 그대로
    - ‹ 지난달(메모만 1일): v1.33.0 메모 카드 그대로 · 빠른 버튼 없음
    - ‹ 두 달 전(빈 달): #month-mood-empty · 제목 「{달}에는 기분 기록이 없어요」 · 설명 「이 달 지난날에 기분이나 메모를 남길 수 있어요.」 ·
      달력(모든 날 버튼 · 미래 칸 0) · aria 「… 기록 없음」 · 빠른 버튼 「10월 31일에 메모 남기기」 44px ·
      빠른 버튼 → 10월 31일 시트 → 메모 저장 → 「2026년 10월에는 기분 기록 없이 메모만 1일」 즉시 전환
    - 빈 달에서 만든 메모 날에 기분 추가 → v1.33.0 기분 요약 카드 전환 · 기분 끄기 → 메모 카드 복귀 (회귀)
    - ‹ 세 달 전(기분 1일) → 이전 달 비활성 · 「이번 달 보기」 → 이번 달 빈 달 카드 복귀
  · 기록 0 사용자: 이번 달 빈 달 달력(1일~오늘) · ‹ › 둘 다 비활성 · 오늘 칸(aria-current)으로 오늘 시트 → 메모 저장 → 「메모만 1일」 → 삭제 복귀
  · 다크 대비: 빈 달 카드(글자·테두리 · 안내 · 빠른 버튼 · 달력) — 4.5:1 미만 0 · 글자 크게(제목 14.0625px · 안내 11.8125px · 빠른 버튼 14.0625px)
  · 레이아웃(390×844·320×568, 글자 크게·일반): 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 안내·빠른 버튼 한 줄 · 빈 달 두 종(이번 달·과거) · 콘솔 0
  · dist 단일 파일(assets 없이): 1.36.0 · 빈 달 카드 · 빠른 버튼 → 메모 저장 → 「메모만 1일」 → 삭제 → 빈 달 카드 · 오류 0
"""
import calendar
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
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), '.tmp', 'v1340test')
os.makedirs(OUT, exist_ok=True)
RESEARCH = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'research', 'noah-daily-empty-month-add-refs.md')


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
V12 = _load('v1320test', 'v1320test.py')
V13 = _load('v1330test', 'v1330test.py')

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


SHEET_JS = V11.SHEET_JS
MODAL_JS = V9.MODAL_JS
parse_rgb = V9.parse_rgb
contrast = V8.contrast
fmt_fails = VT._fmt_fails

HINT_TEXT = '점(•)은 메모만 있는 날 · 날짜를 눌러 보거나 남겨요'
EMPTY_HINT = '날짜를 눌러 그날 기록을 남겨요'
EMPTY_CUR_TITLE = '이번 달 기분 기록이 아직 없어요'
EMPTY_PAST_SUFFIX = '에는 기분 기록이 없어요'
EMPTY_CUR_DESC = '오늘 기분이나 메모를 남기면 이번 달 기록이 여기에 보여요.'
EMPTY_PAST_DESC = '이 달 지난날에 기분이나 메모를 남길 수 있어요.'
QUICK_SUFFIX = '일에 메모 남기기'


# ── 시드: 이번 달 빈 달(기분·메모 0일) · 지난달 메모만 1일 · 두 달 전 빈 달 · 세 달 전 기분 1일 ──
SEED_EMPTY = r"""() => {
  const L = ND.Logic, T = L.todayKey(), cur = T.slice(0, 7), day = L.parseKey(T).getDate();
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.settings.mode = 'light'; st.settings.accent = 'peach';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  const pm = L.shiftMonthKey(cur, -1), pm2 = L.shiftMonthKey(cur, -2), pm3 = L.shiftMonthKey(cur, -3);
  L.setNote(st, pm + '-07', '지난달 메모만');
  L.setMood(st, pm3 + '-03', 3);
  ND.Storage.save(st); ND.App.setState(st);
  window.__seed = {T: T, cur: cur, day: day, pm: pm, pm2: pm2, pm3: pm3, kPrevMemo: pm + '-07', kOldMood: pm3 + '-03'};
  const r = document.querySelector('.nav-item[data-tab="records"]'); if (r) r.click();
}"""

# ── 시드: 기록이 하나도 없는 사용자 (이번 달만 빈 달, ‹ › 둘 다 비활성) ──
SEED_NO_RECORDS = r"""() => {
  const L = ND.Logic, T = L.todayKey(), cur = T.slice(0, 7), day = L.parseKey(T).getDate();
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.settings.mode = 'light'; st.settings.accent = 'peach';
  ND.Storage.save(st); ND.App.setState(st);
  window.__seed = {T: T, cur: cur, day: day};
  const r = document.querySelector('.nav-item[data-tab="records"]'); if (r) r.click();
}"""

# ── 화면 JS: 빈 달 카드(이번 달/과거)·달력·빠른 버튼·기존 CTA ──
EMPTY_JS = r"""() => {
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
  const mini = q('#month-mood-mini');
  const card = mini ? mini.querySelector('.month-mood') : null;
  const memoCard = q('#month-mood-memo'), pastEmpty = q('#month-mood-empty');
  const emptyCard = (!memoCard && card && card.classList.contains('is-empty')) ? card : null;
  const title = emptyCard ? emptyCard.querySelector('.month-mood__empty-title') : null;
  const desc = emptyCard ? emptyCard.querySelector('.month-mood__empty-desc') : null;
  const cal = q('#month-mood-cal'), hint = q('.mood-cal__hint');
  /* 1.36.0: 빠른 버튼이 2개(어제·그제)일 수 있어 모두 읽습니다 — quick 은 첫 번째 */
  const quicks = mini ? Array.from(mini.querySelectorAll('.month-mood__quicks .month-mood__quick')) : [];
  const quick = quicks[0] || null;
  const cta = mini ? mini.querySelector('.month-mood__cta') : null;
  const qcs = quick ? getComputedStyle(quick) : null, qr = quick ? quick.getBoundingClientRect() : null;
  const cs = card ? getComputedStyle(card) : null, mr = card ? card.getBoundingClientRect() : null;
  const tr = title ? title.getBoundingClientRect() : null, dr = desc ? desc.getBoundingClientRect() : null;
  const titleCS = title ? getComputedStyle(title) : null, descCS = desc ? getComputedStyle(desc) : null;
  const hintCS = hint ? getComputedStyle(hint) : null;
  const calRect = cal ? cal.getBoundingClientRect() : null, hr = hint ? hint.getBoundingClientRect() : null;
  const cells = cal ? Array.from(cal.querySelector('.mood-cal__grid').children) : [];
  const dayCells = cells.filter(c => c.getAttribute('data-day'));
  const btnCells = dayCells.filter(c => c.tagName === 'BUTTON');
  const futCells = dayCells.filter(c => c.tagName === 'SPAN');
  const sq = dayCells.map(c => { const r = c.getBoundingClientRect(); return Math.abs(r.width - r.height); });
  const shapeOk = dayCells.every(c => { const r = c.getBoundingClientRect(); return Math.abs(r.width - r.height) <= 1.5 || (Math.abs(r.height - 44) <= 0.6 && r.height > r.width); });
  const overflow = calRect ? dayCells.filter(c => { const r = c.getBoundingClientRect(); return r.left < calRect.left - 0.5 || r.right > calRect.right + 0.5 || r.top < calRect.top - 0.5 || r.bottom > calRect.bottom + 0.5; }).length : 0;
  const first = btnCells[0], last = btnCells[btnCells.length - 1], todayBtn = cal ? cal.querySelector('button[aria-current="date"]') : null;
  const grid = cal ? cal.querySelector('.mood-cal__grid') : null;
  return {
    ver: ND.APP.version, month: txt(q('#month-mood-month')), heading: mini ? txt(mini.querySelector('.section-head h2')) : null,
    cardCls: card ? card.className : null, cardId: card ? card.id : null, cardBg: cs ? cs.backgroundColor : null,
    hasMemoCard: !!memoCard, hasEmpty: !!emptyCard, hasPastId: !!pastEmpty,
    title: title ? txt(title) : null, titleFs: titleCS ? parseFloat(titleCS.fontSize) : null, titleColor: titleCS ? titleCS.color : null,
    desc: desc ? txt(desc) : null, descColor: descCS ? descCS.color : null, descLines: desc ? lines(desc) : [],
    descInside: !!(mr && dr && dr.left >= mr.left - 0.5 && dr.right <= mr.right + 0.5),
    cal: !!cal, calMonth: cal ? cal.getAttribute('data-month') : null, calTotal: cal ? cal.getAttribute('data-total') : null,
    calAria: cal ? cal.getAttribute('aria-label') : null, calCols: grid ? getComputedStyle(grid).gridTemplateColumns.split(' ').length : null,
    calBg: cal ? getComputedStyle(cal).backgroundColor : null,
    dots: document.querySelectorAll('#month-mood-cal .mood-cal__memo-dot').length,
    nCell: cells.length, nDay: dayCells.length, nBtn: btnCells.length, nFut: futCells.length,
    btnFirst: first ? {d: Number(first.getAttribute('data-day')), key: first.getAttribute('data-key'), act: first.getAttribute('data-act'), aria: first.getAttribute('aria-label'), cur: first.getAttribute('aria-current')} : null,
    btnLast: last ? {d: Number(last.getAttribute('data-day')), key: last.getAttribute('data-key'), act: last.getAttribute('data-act'), aria: last.getAttribute('aria-label'), cur: last.getAttribute('aria-current')} : null,
    todayBtn: todayBtn ? {key: todayBtn.getAttribute('data-key'), aria: todayBtn.getAttribute('aria-label'), act: todayBtn.getAttribute('data-act')} : null,
    futOk: futCells.length > 0 && futCells.every(c => c.classList.contains('is-future') && c.getAttribute('aria-hidden') === 'true' && c.tabIndex === -1 && !c.getAttribute('data-act')),
    allBtnOk: btnCells.length > 0 && btnCells.every(c => c.getAttribute('data-act') === 'diary-open' && c.type === 'button' && c.tabIndex === 0 && c.classList.contains('is-empty') && !c.classList.contains('is-filled') && !c.querySelector('.mood-cal__emoji') && !c.querySelector('.mood-cal__memo-dot')),
    maxSq: sq.length ? Math.max.apply(null, sq) : 0, shapeOk: shapeOk, overflow: overflow,
    hint: hint ? {txt: txt(hint), fs: parseFloat(hintCS.fontSize), color: hintCS.color, bg: getComputedStyle(cal).backgroundColor,
      hidden: hint.getAttribute('aria-hidden'), inCal: cal.contains(hint),
      inside: !!(hr && calRect && hr.left >= calRect.left - 0.5 && hr.right <= calRect.right + 0.5 && hr.top >= calRect.top - 0.5 && hr.bottom <= calRect.bottom + 0.5),
      lines: lines(hint), w: hr ? hr.width : 0, h: hr ? hr.height : 0} : null,
    quick: quick ? {txt: txt(quick), key: quick.getAttribute('data-key'), act: quick.getAttribute('data-act'), type: quick.type,
      h: qr.height, w: qr.width, fs: parseFloat(qcs.fontSize), color: qcs.color, bg: qcs.backgroundColor, tag: quick.tagName,
      lines: lines(quick), inside: !!(mr && qr.left >= mr.left - 0.5 && qr.right <= mr.right + 0.5)} : null,
    quicks: quicks.map(q => { const c = getComputedStyle(q), b = q.getBoundingClientRect(); return {txt: txt(q), key: q.getAttribute('data-key'), act: q.getAttribute('data-act'), type: q.type, tag: q.tagName, h: b.height, w: b.width, top: b.top, left: b.left, fs: parseFloat(c.fontSize), color: c.color, bg: c.backgroundColor, lines: lines(q), inside: !!(mr && b.left >= mr.left - 0.5 && b.right <= mr.right + 0.5)}; }),
    quicksRowN: quicks.length ? new Set(quicks.map(q => Math.round(q.getBoundingClientRect().top))).size : 0,
    quicksOrderOk: !!(mini && mini.querySelector('.month-mood__quicks') && quicks.length > 0 && mini.querySelector('.month-mood__quicks').contains(quicks[0]) && (cta && (quicks[quicks.length - 1].compareDocumentPosition(cta) & Node.DOCUMENT_POSITION_FOLLOWING))),
    cta: cta ? {txt: txt(cta), act: cta.getAttribute('data-act'), key: cta.getAttribute('data-key'), h: cta.getBoundingClientRect().height} : null,
    ctaCount: mini ? mini.querySelectorAll('.month-mood__cta').length : 0,
    memoOnly: txt(q('#month-mood-memo-only')), total: txt(q('#month-mood-total')),
    quickBeforeCta: !!(quick && cta && (quick.compareDocumentPosition(cta) & Node.DOCUMENT_POSITION_FOLLOWING)),
    sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth
  };
}"""


def hint_lines_ok(s, want_lines, want_text=EMPTY_HINT):
    """안내 문구 줄: want_lines줄 · 각 줄 6자 이상 · 단어 중간 줄바꿈 0 · 문구 일치."""
    h = s.get('hint')
    if not h:
        return False, 'hint 없음'
    ls = h['lines']
    if len(ls) != want_lines:
        return False, '줄 수 %d(기대 %d): %s' % (len(ls), want_lines, [l['text'] for l in ls])
    if ''.join(l['text'] for l in ls).strip() != want_text:
        return False, '줄 합침이 문구와 다름: %r' % ''.join(l['text'] for l in ls)
    for l in ls:
        if len(l['text'].strip()) < 6:
            return False, '짧은 줄: %r' % l['text']
    for i in range(len(ls) - 1):
        cur = ls[i]['text'].rstrip()
        nxt = ls[i + 1]['text'].lstrip()
        if not ls[i]['text'].endswith(' ') and cur and nxt and ('가' <= cur[-1] <= '힣') and ('가' <= nxt[0] <= '힣'):
            return False, '단어 중간 줄바꿈: %r | %r' % (cur[-4:], nxt[:4])
    return True, ' / '.join(l['text'].strip() for l in ls)


def hint_contrast(s):
    h = s.get('hint')
    if not h or not h.get('bg'):
        return None
    fg, bg = parse_rgb(h['color']), parse_rgb(h['bg'])
    if not fg or not bg:
        return None
    return contrast(fg, bg)


def blend_over(fg, bg):
    a = fg[3] if len(fg) > 3 else 1.0
    return (fg[0] * a + bg[0] * (1 - a), fg[1] * a + bg[1] * (1 - a), fg[2] * a + bg[2] * (1 - a), 1.0)


def _one_quick_contrast(s, q):
    fg, bg = parse_rgb(q['color']), parse_rgb(q['bg'])
    if not fg or not bg:
        return None
    if len(bg) > 3 and bg[3] < 0.999:
        card = parse_rgb(s.get('cardBg'))
        if not card:
            return None
        bg = blend_over(bg, card)
    return contrast(fg, bg)


def quick_contrast(s):
    """빠른 버튼 대비 — 1.36.0부터 여러 개면 가장 낮은 값."""
    qs = s.get('quicks') or ([s['quick']] if s.get('quick') else [])
    vals = [v for v in (_one_quick_contrast(s, q) for q in qs) if v is not None]
    return min(vals) if vals else None


def expect_quicks(sd, ym, is_cur):
    """1.36.0 빠른 버튼 기대값 목록.
    이번 달: 어제·그제(달 안의 지난날만) · 오늘이 2일이면 어제 하나 · 1일이면 오늘 하나. 과거 달: 말일 하나."""
    y, m = int(ym[:4]), int(ym[5:7])
    dim = calendar.monthrange(y, m)[1]
    out = []
    if is_cur:
        day = sd['day']
        if day > 1:
            out.append((ym + '-%02d' % (day - 1), '어제(%d월 %d일)에 메모 남기기' % (m, day - 1)))
        if day > 2:
            out.append((ym + '-%02d' % (day - 2), '그제(%d월 %d일)에 메모 남기기' % (m, day - 2)))
        if not out:
            out.append((ym + '-%02d' % day, '%d월 %d%s' % (m, day, QUICK_SUFFIX)))
    else:
        out.append((ym + '-%02d' % dim, '%d월 %d%s' % (m, dim, QUICK_SUFFIX)))
    return out


def expect_quick(sd, ym, is_cur):
    """첫 번째 빠른 버튼(어제 — 1일이면 오늘 · 과거 달은 말일)만 돌려줍니다."""
    return expect_quicks(sd, ym, is_cur)[0]


def empty_card_ok(s, ym, is_cur, day, fs=12.5):
    y, m = int(ym[:4]), int(ym[5:7])
    dim = calendar.monthrange(y, m)[1]
    lbl = '%d년 %d월' % (y, m)
    title = EMPTY_CUR_TITLE if is_cur else lbl + EMPTY_PAST_SUFFIX
    desc = EMPTY_CUR_DESC if is_cur else EMPTY_PAST_DESC
    aria = '%s 기분 달력: 기록 없음' % lbl + ((' · 오늘 %d일' % day) if is_cur else '')
    want_btn = day if is_cur else dim
    want_fut = (dim - day) if is_cur else 0
    last_d = day if is_cur else dim
    qexp = expect_quicks({'day': day}, ym, is_cur)
    qgot = [(q['key'], q['txt']) for q in (s.get('quicks') or [])]
    quicks_ok = (len(qgot) == len(qexp) and all(a == b for a, b in zip(qgot, qexp)) and len(set(k for k, _ in qgot)) == len(qgot)
                 and all(q['tag'] == 'BUTTON' and q['type'] == 'button' and q['act'] == 'diary-open'
                         and q['h'] >= 44 and q['inside'] and len(q['lines']) == 1
                         and abs(q['fs'] - (14.0625 if fs > 13 else 12.5)) < 0.01 for q in (s.get('quicks') or [])))
    return bool(
        s['hasEmpty'] and not s['hasMemoCard'] and s['cardId'] == ('' if is_cur else 'month-mood-empty') and 'is-empty' in (s['cardCls'] or '')
        and s['title'] == title and s['desc'] == desc and abs(s['titleFs'] - fs) < 0.01 and s['descInside']
        and s['cal'] and s['calMonth'] == ym and s['calTotal'] == '0' and s['dots'] == 0 and s['calCols'] == 7
        and s['calAria'] == aria and s['nDay'] == dim and s['nBtn'] == want_btn and s['nFut'] == want_fut
        and s['allBtnOk'] and (s['futOk'] or want_fut == 0) and s['shapeOk'] and s['overflow'] == 0
        and s['btnFirst'] and s['btnFirst']['d'] == 1 and s['btnFirst']['key'] == ym + '-01' and s['btnFirst']['act'] == 'diary-open'
        and s['btnFirst']['aria'] == '%d월 1일 · 기록 추가' % m
        and s['btnLast'] and s['btnLast']['d'] == last_d and s['btnLast']['key'] == ym + '-%02d' % last_d
        and s['btnLast']['aria'] == '%d월 %d일 · 기록 추가' % (m, last_d)
        and s['btnLast']['cur'] == ('date' if is_cur else None)
        and ((s['todayBtn'] is not None) if is_cur else (s['todayBtn'] is None))
        and (not is_cur or (s['todayBtn']['key'] == ym + '-%02d' % day and s['todayBtn']['act'] == 'diary-open'))
        and s['hint'] and s['hint']['txt'] == EMPTY_HINT and s['hint']['hidden'] == 'true' and s['hint']['inCal'] and s['hint']['inside']
        and abs(s['hint']['fs'] - (11.8125 if fs > 13 else 10.5)) < 0.01
        and quicks_ok and s['quicksOrderOk']
        and s['cta'] and s['cta']['h'] >= 44 and s['ctaCount'] == 1 and s['quickBeforeCta']
        and s['memoOnly'] is None and s['total'] is None
    )


def memo_after_save_ok(m, ym, is_cur, n, day, cells):
    lbl = '%d년 %d월' % (int(ym[:4]), int(ym[5:7]))
    aria = '%s 기분 달력: 메모만 %d일' % (lbl, n) + ((' · 오늘 %d일' % day) if is_cur else '')
    return bool(V13.card_ok(m, lbl, n, is_cur) and sorted(m['memoCells']) == sorted(cells)
                and m['calAria'] == aria and m['hint']['txt'] == HINT_TEXT)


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

    if "version: '1.36.0'" in data:
        ok('앱 버전 1.36.0')
    else:
        bad('data.js 버전이 1.36.0이 아님')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.36.0-1':
        ok('서비스워커 캐시 noah-daily-v1.36.0-1')
    else:
        bad('서비스워커 캐시 이상: %s' % (m.group(1) if m else '없음'))
    if ('schemaVersion: 2' in data and "storageKey: 'noah-daily.state.v1'" in data
            and "fontKey: 'noah-daily.font.v1'" in data
            and not any(k in data for k in ('monthQuick', 'quickMemo', 'emptyMemo', 'quickKey', 'emptyCal'))):
        ok('data.js: schemaVersion 2·기존 저장 키 그대로 (새 저장 필드 0)')
    else:
        bad('data.js 저장 키/스키마 이상')

    lg_need = ['moodMonthBounds: function',
               'var hasMood = !!(rec.mood && ND.moodByValue(Number(rec.mood)));',
               'var hasMemo = !!(rec.note && String(rec.note).trim());',
               'if (!hasMood && !hasMemo) return;',
               'moodMonthCompare: function', 'moodMonthStats: function (state, year, month, untilDay)',
               'shiftMonthKey: function', 'setMood: function', 'setNote: function', 'clearLog: function']
    miss = [x for x in lg_need if x not in logic]
    if not miss and not any(k in logic for k in ('quickMemo', 'quickKey', 'emptyMemo', 'monthQuick', 'month-mood__quick')):
        ok('logic.js: 1.36.0 변경 0 — 1.33.0 moodMonthBounds(hasMood·hasMemo)와 기존 기분·일기 함수 그대로 · 빠른 버튼 날짜 계산은 app.js')
    else:
        bad('logic.js 1.36.0 이상: %s' % miss)

    app_need = ['1.34.0: 진짜 빈 달 카드에도 미니 달력',
                'var tKey = L.todayKey(), tDay = Number(tKey.slice(8, 10));',
                # 1.36.0: 빠른 버튼 2개(어제·그제) — 달 안의 지난날만 · 1일이면 오늘 · 과거 달은 말일
                "if (tDay > 1) quicks.push({ key: L.addDays(tKey, -1), rel: '어제' });",
                "if (tDay > 2) quicks.push({ key: L.addDays(tKey, -2), rel: '그제' });",
                "if (!quicks.length) quicks.push({ key: tKey, rel: '' });",
                "quicks.push({ key: info.sel + '-' + L.pad2(d.days), rel: '' });",
                'var emptyExtra = monthMoodCalendarHtml(info, d) +',
                "'<div class=\"month-mood__quicks\">' + quicks.map(function (q) {",
                'class="btn btn--soft btn--sm month-mood__quick" type="button" data-act="diary-open" data-key="\' + q.key + \'">\' +',
                "'에 메모 남기기</button>';",
                '이 달 지난날에 기분이나 메모를 남길 수 있어요.',
                "(memoN ? '메모만 ' + memoN + '일' : '기록 없음')",
                "var hintTxt = (d.total || memoN) ? '점(•)은 메모만 있는 날 · 날짜를 눌러 보거나 남겨요' : '날짜를 눌러 그날 기록을 남겨요';",
                "'<span class=\"mood-cal__hint\" aria-hidden=\"true\">' + hintTxt + '</span>'",
                # 1.33.0~1.28.0 유지
                'if (!d.total && memoOnly) {', 'id="month-mood-memo"', 'month-mood__memo-only',
                'function monthMemoOnlyCount(y, m, last)', 'function monthMoodCalendarHtml', 'function monthMoodMiniHtml',
                'var memo = !mo && key <= today && rec && rec.note && String(rec.note).trim();', "'is-empty is-memo'", 'mood-cal__memo-dot']
    miss = [x for x in app_need if x not in app]
    if not miss and app.count('emptyExtra +') >= 2 and '다른 달을 골라 보거나 이번 달로 돌아와 보세요.' not in app:
        ok('app.js: 빈 달 두 분기에 미니 달력(emptyExtra)+빠른 버튼 month-mood__quick(diary-open 재사용 · qKey) · '
           '달력 aria 「기록 없음」·안내 「날짜를 눌러 그날 기록을 남겨요」 · 과거 빈 달 설명 갱신 · 1.33.0~1.28.0 유지')
    else:
        bad('app.js 1.36.0 누락/이상: %s / emptyExtra %d' % (miss, app.count('emptyExtra +')))
    if not any(x in app for x in ('data-act="memo-quick"', 'data-act="quick-memo"', 'data-act="empty-memo"', 'data-act="memo-add"')):
        ok('app.js: 새 data-act 0 — 빠른 버튼·달력 칸 모두 기존 diary-open 재사용')
    else:
        bad('app.js 에 새 data-act 가 생김')
    if ('날짜를 누르면 그날 기록을 보거나 남길 수 있어요' not in app and '이번 달 기분 기록이 아직 없어요' in app
            and '에는 기분 기록이 없어요' in app and HINT_TEXT in app):
        ok('app.js: 기존 빈 카드 제목 두 분기·점 안내 문구 유지 · 1.30.0 옛 안내 문구 없음')
    else:
        bad('app.js 빈 카드/옛 안내 문구 이상')

    css_no_large = '\n'.join(ln for ln in css.split('\n') if not ln.strip().startswith('html[data-font="large"]'))
    orig = re.findall(r'(?<![0-9.])font-size:\s*([0-9.]+)px', re.sub(r'/\*.*?\*/', '', css_no_large, flags=re.S))
    large = re.findall(r'font-size:\s*([0-9.]+)px', '\n'.join(
        ln for ln in css.split('\n') if ln.strip().startswith('html[data-font="large"]')))
    large_n = sum(1 for ln in css.split('\n') if ln.strip().startswith('html[data-font="large"]'))
    expect = sorted('%g' % round(float(v) * 1.125, 4) for v in orig)
    got = sorted('%g' % float(v) for v in large)
    if len(orig) == 392 and expect == got and large_n == 396:
        ok('style.css: px font-size %d개 규칙 전부 html[data-font="large"] ×1.125 짝(값 일치 %d개) · large %d줄 — 1.36.0 새 글자 크기 규칙 0(기존 .btn--sm·.mood-cal__hint·.month-mood__empty-title 재사용)'
           % (len(orig), len(got), large_n))
    else:
        bad('style.css 글자 크게 짝 이상: 원본 %d / 큰 %d / large줄 %d / 차이 %s' % (len(orig), len(large), large_n, sorted(set(expect) ^ set(got))[:6]))
    css_need = ['1.34.0: 빈 달 카드에서 지난날 메모 남기기 — 미니 달력 · 빠른 버튼',
                '.month-mood__quick { justify-self: start; min-height: var(--tap); }',
                '1.33.0: 빈 달 카드에서 메모만 있는 날 요약 · 기분 미니 달력',
                '.month-mood--memo .month-mood__empty-title .month-mood__memo-only { white-space: nowrap; }',
                '.month-mood--memo .month-mood__empty-desc { color: var(--text-soft); }',
                '1.32.0: 월 요약 메모만 N일 · 달력 안내에 점 뜻 연결',
                '.month-mood__memo-only { color: var(--text-soft); }',
                '1.31.0: 메모만 있는 날 작은 점 · 빈 날 시트 삭제 버튼 숨김',
                '.mood-cal__memo-dot { width: 5px; height: 5px; border-radius: 50%; background: var(--text-soft); }',
                '1.30.0: 빈 날 기록 추가 · 상단 바에 가리지 않는 스크롤 여백',
                '.mood-cal__hint { display: block; text-align: center; font-size: 10.5px;',
                '1.28.0: 그 달의 기분 미니 달력']
    miss = [x for x in css_need if x not in css]
    blk = css.split('1.34.0: 빈 달 카드에서 지난날 메모 남기기')[1] if '1.34.0: 빈 달 카드에서 지난날 메모 남기기' in css else ''
    if not miss and 'font-size' not in blk:
        ok('style.css: 1.36.0 블록 1줄(.month-mood__quick · 새 font-size 0) + 1.33.0~1.28.0 블록 그대로 유지')
    else:
        bad('style.css 1.36.0 규칙 누락: %s' % miss)

    doc_path = os.path.join(ROOT, 'docs', 'v1.36.0.md')
    if os.path.exists(doc_path) and os.path.getsize(doc_path) >= 5000:
        dd = open(doc_path, encoding='utf-8').read()
        need_d = ['1.36.0', 'noah-daily-v1.36.0-1', 'month-mood__quick', '빈 달', '기록 없음',
                  '날짜를 눌러 그날 기록을 남겨요', '이 달 지난날에 기분이나 메모를 남길 수 있어요.',
                  'month-mood--memo', 'month-mood-memo', 'month-mood__memo-only', 'monthMemoOnlyCount',
                  '메모만 1일', '메모만 2일', '점(•)은 메모만 있는 날', 'moodMonthBounds', 'hasMemo',
                  '5.76', '7.62', '5.30', '6.87', 'schemaVersion 2', 'v1330test', 'v1340test', '한계']
        if all(x in dd for x in need_d):
            ok('docs/v1.36.0.md: %.1fKB · 빈 달 메모 진입·달력/빠른 버튼·대비·검증 절차·한계' % (os.path.getsize(doc_path) / 1024))
        else:
            bad('docs/v1.36.0.md 내용 부족: %s' % [x for x in need_d if x not in dd])
    else:
        bad('docs/v1.36.0.md 없음/작음')
    if os.path.exists(RESEARCH) and os.path.getsize(RESEARCH) >= 1500:
        rs = open(RESEARCH, encoding='utf-8').read()
        links = re.findall(r'https?://[^\s)]+', rs)
        if ('빈 달' in rs and 'month-mood__quick' in rs and '기록 없음' in rs and len(links) >= 8):
            ok('research/noah-daily-empty-month-add-refs.md: 빈 달 메모 진입 레퍼런스 메모 %.1fKB (%d링크)'
               % (os.path.getsize(RESEARCH) / 1024, len(links)))
        else:
            bad('research 레퍼런스 메모 내용 부족')
    else:
        bad('research/noah-daily-empty-month-add-refs.md 없음/작음')

    if ('1.36.0' in readme and 'month-mood__quick' in readme and '이 달 지난날에 기분이나 메모를 남길 수 있어요.' in readme
            and '날짜를 눌러 그날 기록을 남겨요' in readme
            and 'docs/v1.36.0.md' in readme and 'docs/v1.33.0.md' in readme
            and 'v1340test.py' in readme and 'verify_live_v1340.py' in readme and 'v1330test.py' in readme):
        ok('README.md: 1.36.0·빈 달 카드에서 지난날 메모 진입·docs 링크(1.36.0·1.33.0 유지)·테스트 안내 반영')
    else:
        bad('README.md 1.36.0 반영 부족')

    duri = len(re.findall(r'data:image/(?:webp|png|jpeg);base64,', dist))
    dkb = os.path.getsize(dist_path) / 1024
    if (duri == 93 and 2820 < dkb < 2900 and "version: '1.36.0'" in dist
            and 'month-mood__quick' in dist and '이 달 지난날에 기분이나 메모를 남길 수 있어요.' in dist
            and '날짜를 눌러 그날 기록을 남겨요' in dist and '기록 없음' in dist
            and '다른 달을 골라 보거나 이번 달로 돌아와 보세요.' not in dist
            and 'month-mood--memo' in dist and 'id="month-mood-memo"' in dist and 'monthMemoOnlyCount' in dist and HINT_TEXT in dist
            and 'mood-cal__memo-dot' in dist and 'var hasRec =' in dist and 'is-future' in dist):
        ok('dist: %.2fKB · data URI %d개(새 이미지 0) · 2,900KB 미만 · 1.36.0 빈 달 카드 달력·빠른 버튼 포함' % (dkb, duri))
    else:
        bad('dist 용량/내용 이상: %.2fKB · dataURI %d' % (dkb, duri))
    if ('<meta name="description" content="오늘의 작은 실천이 나와 캐릭터를 함께 성장시킨다.' in index
            and 'import-file' in index and 'js/logic.js' in index and 'js/app.js' in index
            and '<title>NOAH Daily' in index and 'viewport-fit=cover' in index):
        ok('index.html: 메타(제목·설명·뷰포트·color-scheme)와 스크립트 구성 그대로')
    else:
        bad('index.html 메타/스크립트 구성 이상')


# ── 2. 로직 검증 ─────────────────────────────────────────────────────────────
LOGIC_JS = r"""() => {
  const L = ND.Logic, T = L.todayKey(), cur = T.slice(0, 7);
  const pm = L.shiftMonthKey(cur, -1), pm3 = L.shiftMonthKey(cur, -3);
  const out = {version: ND.APP.version, schema: ND.APP.schemaVersion, stateKeys: Object.keys(ND.createState()).sort()};
  const s = ND.createState(); s.onboarded = true;
  const before = JSON.stringify(s);
  /* 빈 달: 기록 0 → earliest null */
  out.empty = L.moodMonthBounds(s);
  /* 이번 달엔 기록 없이 지난달에만 메모 → earliest 지난달 */
  L.setNote(s, pm + '-07', '메모만');
  const b1 = L.moodMonthBounds(s);
  out.memoBounds = {earliest: b1.earliest, cur: b1.current, pm: pm};
  /* 세 달 전 기분 → earliest 세 달 전 */
  L.setMood(s, pm3 + '-02', 4);
  const b2 = L.moodMonthBounds(s);
  out.moodBounds = {earliest: b2.earliest, pm3: pm3};
  /* 빈 달에 setNote 한 날만 생기고 새 state 키 없음 */
  L.setNote(s, cur + '-01', '빈 달 첫 메모');
  out.afterNote = {log: s.logs[cur + '-01'] ? {mood: s.logs[cur + '-01'].mood, note: s.logs[cur + '-01'].note} : null,
    keysAfter: Object.keys(s).sort().length, keysBefore: JSON.parse(before) ? Object.keys(JSON.parse(before)).length : 0,
    stats: L.moodMonthStats(s, Number(cur.slice(0, 4)), Number(cur.slice(5, 7)) - 1).total};
  return out;
}"""


def logic_checks(page):
    print('· 2. 로직 — 1.36.0 변경 0 (moodMonthBounds·setNote 그대로 · 새 state 필드 0)')
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    r = page.evaluate(LOGIC_JS)
    if r['version'] == '1.36.0' and r['schema'] == 2:
        ok('실행 중 앱 버전 1.36.0 · schemaVersion 2')
    else:
        bad('실행 버전/스키마 이상: %s / %s' % (r.get('version'), r.get('schema')))
    if len(r['stateKeys']) == 22 and 'logs' in r['stateKeys'] and not any(k in r['stateKeys'] for k in ('quickMemo', 'emptyMemo', 'monthQuick')):
        ok('상태 키 %d개 그대로(새 저장 필드 0 · logs 그대로)' % len(r['stateKeys']))
    else:
        bad('상태 키 이상: %d %s' % (len(r['stateKeys']), r['stateKeys']))
    if r['empty']['earliest'] is None and r['empty']['current'] == r['empty']['current'] \
            and r['memoBounds']['earliest'] == r['memoBounds']['pm'] and r['moodBounds']['earliest'] == r['moodBounds']['pm3']:
        ok('moodMonthBounds 그대로: 기록 0이면 earliest null · 메모만 있는 달 포함 · 기분 있는 달 포함')
    else:
        bad('moodMonthBounds 이상: %s %s %s' % (r['empty'], r['memoBounds'], r['moodBounds']))
    an = r['afterNote']
    if an['log'] and an['log']['note'] == '빈 달 첫 메모' and an['log']['mood'] is None and an['keysAfter'] == an['keysBefore'] and an['stats'] == 0:
        ok('빈 달에 setNote: note만 있는 로그 1개 생김 · state 키 %d개 그대로 · 기분 통계 0일' % an['keysAfter'])
    else:
        bad('빈 달 setNote 이상: %s' % an)


# ── 3. 화면 — 빈 달 카드 · 빠른 버튼/달력 → 메모 저장 → 메모 카드 전환 → 삭제 복귀 ──
def ui_checks(ctx):
    print('· 3. 화면 — 빈 달 카드에서 바로 지난날 메모 남기기 · 즉시 갱신 (390×844)')
    page = ctx.new_page()
    errs, failed = [], []
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'AudioContext' not in m.text else None)
    page.on('pageerror', lambda e: errs.append(str(e)) if 'AudioContext' not in str(e) else None)
    page.on('requestfailed', lambda r: failed.append(r.url))
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(SEED_EMPTY, {})
    page.wait_for_timeout(600)
    sd = page.evaluate('() => window.__seed')
    T, cur, day = sd['T'], sd['cur'], sd['day']
    pm, pm2, pm3 = sd['pm'], sd['pm2'], sd['pm3']
    cur_lbl = cur[:4] + '년 ' + str(int(cur[5:7])) + '월'
    pm_lbl = pm[:4] + '년 ' + str(int(pm[5:7])) + '월'
    pm2_lbl = pm2[:4] + '년 ' + str(int(pm2[5:7])) + '월'
    pm3_lbl = pm3[:4] + '년 ' + str(int(pm3[5:7])) + '월'
    qkey, qlabel = expect_quick(sd, cur, True)
    qkey2, qlabel2 = expect_quick(sd, pm2, False)
    dim2 = calendar.monthrange(int(pm2[:4]), int(pm2[5:7]))[1]

    # (1) 이번 달 빈 달 카드: 달력 · 빠른 버튼 · 기존 CTA
    s0 = page.evaluate(EMPTY_JS)
    if (s0['ver'] == '1.36.0' and s0['month'] == cur_lbl and s0['heading'] == '이번 달 기분 요약'
            and empty_card_ok(s0, cur, True, day)):
        ok('이번 달 빈 달 카드: .month-mood.is-empty · 「%s」 · 설명 그대로 · 달력(버튼 %d · 미래 span %d · 점 0 · aria 「%s」) · '
           '빠른 버튼 「%s」 44px(diary-open · data-key %s) · 기존 「오늘 기분 남기기」 44px 그대로'
           % (EMPTY_CUR_TITLE, s0['nBtn'], s0['nFut'], s0['calAria'], qlabel, qkey))
    else:
        bad('이번 달 빈 달 카드 이상: %s' % {k: s0.get(k) for k in ('hasEmpty', 'cardId', 'title', 'desc', 'cal', 'calAria', 'nBtn', 'nFut', 'hint', 'quick', 'cta', 'ctaCount', 'quickBeforeCta')})
    hl0 = hint_lines_ok(s0, 1)
    hc0, qc0 = hint_contrast(s0), quick_contrast(s0)
    if hl0[0] and hc0 is not None and hc0 >= 4.5 and qc0 is not None and qc0 >= 4.5:
        ok('빈 달 달력 안내 한 줄 [%s] · 라이트 대비 안내 %.2f:1 · 빠른 버튼 %.2f:1 — ≥4.5' % (hl0[1], hc0, qc0))
    else:
        bad('빈 달 안내/대비 이상: %s / hint %s / quick %s' % (hl0[1], hc0, qc0))
    page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
    page.wait_for_timeout(280)
    page.screenshot(path=os.path.join(OUT, 'empty-390.png'))

    # (2) 빠른 버튼 → 시트(어제) → 메모 저장 → v1.33.0 메모 카드로 즉시 전환
    page.click('#month-mood-mini .month-mood__quick')
    page.wait_for_timeout(440)
    sh0 = page.evaluate(SHEET_JS)
    sub0 = page.evaluate('(k) => ND.Logic.relativeDay(k)', qkey)
    val0 = page.input_value('#modal-root #d-note')
    if sh0['open'] and sh0['title'] == '기분과 한 줄 일기' and sh0['sub'] == sub0 and not sh0['hasDel'] and val0 == '':
        ok('빠른 버튼(%s) → 시트 열림: 「기분과 한 줄 일기」 · 날짜 「%s」 · 빈 날이라 삭제 버튼 없음 · 메모 빈칸' % (qkey, sub0))
    else:
        bad('빠른 버튼 시트 이상: open %s / title %r / sub %r(기대 %r) / hasDel %s / val %r' % (sh0.get('open'), sh0.get('title'), sh0.get('sub'), sub0, sh0.get('hasDel'), val0))
    page.fill('#modal-root #d-note', '빈 달에서 바로 남긴 메모')
    page.click('#modal-root [data-act="diary-save"]')
    page.wait_for_timeout(600)
    m1 = page.evaluate(V13.MEMO_JS)
    if memo_after_save_ok(m1, cur, True, 1, day, [qkey]) and not page.evaluate("() => !!document.querySelector('#month-mood-mini .month-mood__quick')"):
        ok('빠른 버튼으로 메모 저장 → v1.33.0 메모 카드로 즉시 전환: 「이번 달은 기분 기록 없이 메모만 1일」 · 점 1곳(%s) · '
           'aria 「%s 기분 달력: 메모만 1일 · 오늘 %d일」 · 안내 점 문구 · 빠른 버튼 사라짐' % (qkey, cur_lbl, day))
    else:
        bad('빠른 버튼 저장 전환 이상: title %r / memo %s / cells %s / aria %r / quick %s'
            % (m1.get('title'), m1.get('memo'), m1.get('memoCells'), m1.get('calAria'), page.evaluate("() => !!document.querySelector('#month-mood-mini .month-mood__quick')")))
    page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
    page.wait_for_timeout(260)
    page.screenshot(path=os.path.join(OUT, 'after-quick-390.png'))
    page.wait_for_timeout(1500)

    # (3) 점 날짜 열기 → 메모 채워짐 → 기록 삭제 → 빈 달 카드 복귀
    page.click('#month-mood-cal button[data-key="%s"]' % qkey)
    page.wait_for_timeout(440)
    sh1 = page.evaluate(SHEET_JS)
    val1 = page.input_value('#modal-root #d-note')
    page.click('#modal-root [data-act="diary-clear"]')
    page.wait_for_timeout(340)
    page.click('#modal-root [data-act="confirm-ok"]')
    page.wait_for_timeout(600)
    s2 = page.evaluate(EMPTY_JS)
    if sh1['hasDel'] and val1 == '빈 달에서 바로 남긴 메모' and empty_card_ok(s2, cur, True, day):
        ok('메모 날(%s) 열기 → 메모 채워짐 · 기록 삭제 → 빈 달 카드 복귀(빠른 버튼·달력 「기록 없음」 aria 즉시 복귀)' % qkey)
    else:
        bad('메모 삭제 복귀 이상: val %r / hasEmpty %s / calAria %r / quick %s' % (val1, s2.get('hasEmpty'), s2.get('calAria'), (s2.get('quick') or {}).get('txt')))
    page.wait_for_timeout(1500)

    # (4) 달력 1일 칸 → 시트 → 메모 저장 → 「메모만 1일」 → 삭제 → 빈 달 카드 복귀
    kPick = cur + '-01'
    page.click('#month-mood-cal button[data-key="%s"]' % kPick)
    page.wait_for_timeout(440)
    sh2 = page.evaluate(SHEET_JS)
    sub2 = page.evaluate('(k) => ND.Logic.relativeDay(k)', kPick)
    page.fill('#modal-root #d-note', '달력에서 고른 1일')
    page.click('#modal-root [data-act="diary-save"]')
    page.wait_for_timeout(600)
    m3 = page.evaluate(V13.MEMO_JS)
    if sh2['open'] and sh2['sub'] == sub2 and not sh2['hasDel'] and memo_after_save_ok(m3, cur, True, 1, day, [kPick]):
        ok('달력 1일 칸(%s) → 시트 「%s」 → 메모 저장 → 「메모만 1일」·점 1곳(1일)·aria 즉시 갱신' % (kPick, sub2))
    else:
        bad('달력 칸 저장 이상: sub %r(기대 %r) / title %r / cells %s / aria %r' % (sh2.get('sub'), sub2, m3.get('title'), m3.get('memoCells'), m3.get('calAria')))
    page.wait_for_timeout(1500)
    page.click('#month-mood-cal button[data-key="%s"]' % kPick)
    page.wait_for_timeout(440)
    page.click('#modal-root [data-act="diary-clear"]')
    page.wait_for_timeout(340)
    page.click('#modal-root [data-act="confirm-ok"]')
    page.wait_for_timeout(600)
    s4 = page.evaluate(EMPTY_JS)
    if empty_card_ok(s4, cur, True, day):
        ok('1일 메모 삭제 → 빈 달 카드 복귀(빠른 버튼·달력 · 기록 없음)')
    else:
        bad('1일 메모 삭제 복귀 이상: hasEmpty %s / aria %r' % (s4.get('hasEmpty'), s4.get('calAria')))
    page.wait_for_timeout(1500)

    # (5) 오늘 칸(aria-current) → 오늘 시트 (닫기만) · 카드 그대로
    page.click('#month-mood-cal button[aria-current="date"]')
    page.wait_for_timeout(440)
    sh3 = page.evaluate(SHEET_JS)
    page.click('#modal-root [data-act="modal-close"]')
    page.wait_for_timeout(420)
    s5 = page.evaluate(EMPTY_JS)
    if sh3['open'] and sh3['sub'] == '오늘' and not sh3['hasDel'] and empty_card_ok(s5, cur, True, day):
        ok('이번 달 빈 달 달력에서 오늘 칸(aria-current) 선택 가능 → 「오늘」 시트 · 닫으면 빈 달 카드 그대로')
    else:
        bad('오늘 칸 이상: sub %r / hasDel %s / hasEmpty %s' % (sh3.get('sub'), sh3.get('hasDel'), s5.get('hasEmpty')))

    if not errs and not [u for u in failed if 'favicon' not in u]:
        ok('이번 달 빈 달 카드·빠른 버튼·달력 칸·삭제 복귀 흐름 콘솔·페이지·요청 오류 0')
    else:
        bad('이번 달 빈 달 흐름 오류: %s %s' % (errs[:2], failed[:2]))
    page.close()

    # (6) 월 이동: 지난달(메모만 1일) → 두 달 전(빈 달) → 빠른 버튼으로 메모 저장 → 기분 전환/복귀 → 세 달 전(기분) → 이번 달 복귀
    page = ctx.new_page()
    errs2, failed2 = [], []
    page.on('console', lambda m: errs2.append(m.text) if m.type == 'error' and 'AudioContext' not in m.text else None)
    page.on('pageerror', lambda e: errs2.append(str(e)) if 'AudioContext' not in str(e) else None)
    page.on('requestfailed', lambda r: failed2.append(r.url))
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(SEED_EMPTY, {})
    page.wait_for_timeout(600)
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(520)
    pmp = page.evaluate(V13.MEMO_JS)
    if (pmp['month'] == pm_lbl and V13.card_ok(pmp, pm_lbl, 1, False) and pmp['memoCells'] == [sd['kPrevMemo']]
            and pmp['calAria'] == '%s 기분 달력: 메모만 1일' % pm_lbl
            and not page.evaluate("() => !!document.querySelector('#month-mood-mini .month-mood__quick')")):
        ok('‹ 지난달(%s · 메모만 1일): v1.33.0 메모 카드 그대로 · 빠른 버튼 없음' % pm_lbl)
    else:
        bad('지난달 메모 카드 이상: month %r / title %r / cells %s' % (pmp.get('month'), pmp.get('title'), pmp.get('memoCells')))

    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(520)
    p2 = page.evaluate(EMPTY_JS)
    if p2['month'] == pm2_lbl and p2['heading'] == '월별 기분 요약' and p2['hasPastId'] and empty_card_ok(p2, pm2, False, day):
        ok('‹ 두 달 전(%s · 진짜 빈 달): #month-mood-empty 「%s에는 기분 기록이 없어요」 · 설명 「%s」 · '
           '달력(버튼 %d · 미래 0 · aria 「%s 기분 달력: 기록 없음」) · 빠른 버튼 「%s」 44px'
           % (pm2_lbl, pm2_lbl, EMPTY_PAST_DESC, p2['nBtn'], pm2_lbl, qlabel2))
    else:
        bad('두 달 전 빈 달 카드 이상: %s' % {k: p2.get(k) for k in ('month', 'hasPastId', 'hasEmpty', 'title', 'desc', 'cal', 'calAria', 'nBtn', 'nFut', 'hint', 'quick', 'cta')})
    page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
    page.wait_for_timeout(280)
    page.screenshot(path=os.path.join(OUT, 'past-empty-390.png'))

    # 빠른 버튼 → 그 달 말일 시트 → 메모 저장 → v1.33.0 메모 카드로 즉시 전환
    page.click('#month-mood-mini .month-mood__quick')
    page.wait_for_timeout(440)
    shp = page.evaluate(SHEET_JS)
    keyp = page.evaluate("() => (ND.App.ui.modal && ND.App.ui.modal.data && ND.App.ui.modal.data.key) || null")
    page.fill('#modal-root #d-note', '빈 달 말일에 남긴 메모')
    page.click('#modal-root [data-act="diary-save"]')
    page.wait_for_timeout(600)
    m6 = page.evaluate(V13.MEMO_JS)
    if shp['open'] and keyp == qkey2 and not shp['hasDel'] and memo_after_save_ok(m6, pm2, False, 1, day, [qkey2]):
        ok('‹ 빈 달 빠른 버튼 → 시트(%s) → 메모 저장 → 「%s에는 기분 기록 없이 메모만 1일」·점 1곳(%d일)·aria 즉시 전환'
           % (qkey2, pm2_lbl, dim2))
    else:
        bad('빈 달 빠른 버튼 저장 이상: key %r(기대 %s) / title %r / cells %s / aria %r' % (keyp, qkey2, m6.get('title'), m6.get('memoCells'), m6.get('calAria')))
    page.wait_for_timeout(1500)

    # 같은 달 다른 날(15일)에 달력으로 메모 추가 → 「메모만 2일」
    k15 = pm2 + '-15'
    page.click('#month-mood-cal button[data-key="%s"]' % k15)
    page.wait_for_timeout(440)
    page.fill('#modal-root #d-note', '15일 메모')
    page.click('#modal-root [data-act="diary-save"]')
    page.wait_for_timeout(600)
    m7 = page.evaluate(V13.MEMO_JS)
    if memo_after_save_ok(m7, pm2, False, 2, day, [qkey2, k15]):
        ok('빈 달에서 만든 메모 카드에 달력으로 한 날(%s) 더 추가 → 「메모만 2일」·점 2곳 즉시 갱신' % k15)
    else:
        bad('메모 추가 이상: title %r / memo %s / cells %s / aria %r' % (m7.get('title'), m7.get('memo'), m7.get('memoCells'), m7.get('calAria')))
    page.wait_for_timeout(1500)

    # 빈 달에서 만든 메모 날(qkey2)에 기분 「좋음」 추가 → v1.33.0 기분 요약 카드로 전환 → 끄기 → 메모 카드 복귀
    page.click('#month-mood-cal button[data-key="%s"]' % qkey2)
    page.wait_for_timeout(440)
    page.click('#modal-root .mood-btn[data-value="4"]')
    page.wait_for_timeout(440)
    page.click('#modal-root [data-act="modal-close"]')
    page.wait_for_timeout(520)
    m8 = page.evaluate(V13.MEMO_JS)
    if (not m8['hasMemoCard'] and not m8['hasEmpty'] and m8['total'] == '1일' and m8['statMemo'] == '메모만 1일'
            and m8['dots'] == 1 and m8['memoCells'] == [k15]
            and m8['calAria'] == '%s 기분 달력: 1일 기록 (좋음 1일)' % pm2_lbl):
        ok('빈 달에서 만든 메모 날(%s)에 기분 「좋음」 추가 → 기존 기분 요약 카드 전환(기분 기록 1일 · 「메모만 1일」 칸 안 · 점 1곳(%s))' % (qkey2, k15))
    else:
        bad('기분 전환 이상: total %s / statMemo %s / dots %s / cells %s / aria %r' % (m8.get('total'), m8.get('statMemo'), m8.get('dots'), m8.get('memoCells'), m8.get('calAria')))
    page.wait_for_timeout(1500)
    page.click('#month-mood-cal button[data-key="%s"]' % qkey2)
    page.wait_for_timeout(440)
    page.click('#modal-root .mood-btn[data-value="4"]')
    page.wait_for_timeout(440)
    page.click('#modal-root [data-act="modal-close"]')
    page.wait_for_timeout(520)
    m9 = page.evaluate(V13.MEMO_JS)
    if memo_after_save_ok(m9, pm2, False, 2, day, [qkey2, k15]):
        ok('기분 「좋음」 다시 끄기 → 빈 달 메모 카드 복귀 「메모만 2일」·점 2곳(%s·%s)' % (qkey2, k15))
    else:
        bad('기분 끄기 복귀 이상: title %r / memo %s / cells %s / aria %r' % (m9.get('title'), m9.get('memo'), m9.get('memoCells'), m9.get('calAria')))
    page.wait_for_timeout(1500)

    # 세 달 전(기분 1일) → 이전 달 비활성 · 「이번 달 보기」 → 이번 달 빈 달 카드 복귀
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(520)
    p3 = page.evaluate(V13.MEMO_JS)
    if (p3['month'] == pm3_lbl and not p3['hasMemoCard'] and not p3['hasEmpty'] and p3['total'] == '1일'
            and p3['dots'] == 0 and not p3['hasSpan'] and p3['prevDis'] is True and p3['nextDis'] is False):
        ok('‹ 세 달 전(%s · 기분 1일): 기존 기분 요약 카드(기분 기록 1일) · 빈 달 달력/문구 없음 · 가장 이른 달이라 이전 달 비활성' % pm3_lbl)
    else:
        bad('세 달 전 이상: month %r / total %s / hasSpan %s / dots %s / prevDis %s' % (p3.get('month'), p3.get('total'), p3.get('hasSpan'), p3.get('dots'), p3.get('prevDis')))
    page.click('#month-mood-mini [data-act="mood-month-current"]')
    page.wait_for_timeout(520)
    p4 = page.evaluate(EMPTY_JS)
    if p4['month'] == cur_lbl and empty_card_ok(p4, cur, True, day):
        ok('「이번 달 보기」 복귀 → 이번 달 빈 달 카드(빠른 버튼·달력 · 기록 없음) · 다음 달 비활성')
    else:
        bad('이번 달 복귀 이상: month %r / hasEmpty %s / aria %r' % (p4.get('month'), p4.get('hasEmpty'), p4.get('calAria')))
    if not errs2 and not [u for u in failed2 if 'favicon' not in u]:
        ok('월 이동(메모 카드 → 빈 달 → 빠른 버튼 저장 → 기분 전환/복귀 → 기분 달 → 이번 달) 콘솔·페이지·요청 오류 0')
    else:
        bad('월 이동 오류: %s %s' % (errs2[:2], failed2[:2]))
    page.close()

    # (7) 기록이 하나도 없는 사용자: 이번 달 빈 달만 · ‹ › 비활성 · 오늘 칸으로 오늘 시트 → 메모 저장 → 「메모만 1일」 → 삭제 복귀
    page = ctx.new_page()
    errs3 = []
    page.on('console', lambda m: errs3.append(m.text) if m.type == 'error' and 'AudioContext' not in m.text else None)
    page.on('pageerror', lambda e: errs3.append(str(e)) if 'AudioContext' not in str(e) else None)
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(SEED_NO_RECORDS, {})
    page.wait_for_timeout(600)
    sd3 = page.evaluate('() => window.__seed')
    q0 = page.evaluate(EMPTY_JS)
    prev_dis = page.evaluate("() => document.querySelector('#month-mood-mini [data-act=\"mood-month-prev\"]').disabled")
    next_dis = page.evaluate("() => document.querySelector('#month-mood-mini [data-act=\"mood-month-next\"]').disabled")
    if empty_card_ok(q0, sd3['cur'], True, sd3['day']) and prev_dis is True and next_dis is True:
        ok('기록 0 사용자: 이번 달 빈 달 카드 · 달력(1일~오늘 %d 버튼 · 미래 %d span) · 빠른 버튼 · ‹ › 둘 다 비활성' % (q0['nBtn'], q0['nFut']))
    else:
        bad('기록 0 사용자 이상: hasEmpty %s / nBtn %s / aria %r / prev %s / next %s' % (q0.get('hasEmpty'), q0.get('nBtn'), q0.get('calAria'), prev_dis, next_dis))
    page.click('#month-mood-cal button[aria-current="date"]')
    page.wait_for_timeout(440)
    sh4 = page.evaluate(SHEET_JS)
    page.fill('#modal-root #d-note', '오늘 첫 메모')
    page.click('#modal-root [data-act="diary-save"]')
    page.wait_for_timeout(900)
    m10 = page.evaluate(V13.MEMO_JS)
    if sh4['sub'] == '오늘' and memo_after_save_ok(m10, sd3['cur'], True, 1, sd3['day'], [sd3['T']]):
        ok('기록 0 사용자: 오늘 칸(aria-current · 오늘도 선택 가능) → 「오늘」 시트 → 메모 저장 → 「이번 달은 기분 기록 없이 메모만 1일」·점 1곳(오늘)')
    else:
        bad('기록 0 사용자 오늘 저장 이상: sub %r / title %r / cells %s' % (sh4.get('sub'), m10.get('title'), m10.get('memoCells')))
    page.wait_for_timeout(1500)
    page.click('#month-mood-cal button[data-key="%s"]' % sd3['T'])
    page.wait_for_timeout(440)
    page.click('#modal-root [data-act="diary-clear"]')
    page.wait_for_timeout(340)
    page.click('#modal-root [data-act="confirm-ok"]')
    page.wait_for_timeout(600)
    q2 = page.evaluate(EMPTY_JS)
    prev_dis2 = page.evaluate("() => document.querySelector('#month-mood-mini [data-act=\"mood-month-prev\"]').disabled")
    if empty_card_ok(q2, sd3['cur'], True, sd3['day']) and prev_dis2 is True:
        ok('기록 0 사용자: 오늘 메모 삭제 → 빈 달 카드 복귀 · 기록이 다시 0이면 ‹ 비활성 유지')
    else:
        bad('기록 0 사용자 삭제 복귀 이상: hasEmpty %s / aria %r / prev %s' % (q2.get('hasEmpty'), q2.get('calAria'), prev_dis2))
    if not errs3:
        ok('기록 0 사용자 흐름 콘솔·페이지 오류 0')
    else:
        bad('기록 0 사용자 흐름 오류: %s' % errs3[:2])
    page.close()


# ── 4. 다크 모드 대비 ────────────────────────────────────────────────────────
def dark_contrast_checks(ctx):
    print('· 4. 화면 — 다크 모드 대비 (빈 달 카드 · 안내 · 빠른 버튼 · 달력 · 글자 크게)')
    page = ctx.new_page()
    errs = []
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'AudioContext' not in m.text else None)
    page.on('pageerror', lambda e: errs.append(str(e)) if 'AudioContext' not in str(e) else None)
    page.goto(BASE + 'index.html', wait_until='networkidle')
    page.wait_for_timeout(700)
    page.evaluate(SEED_EMPTY, {})
    page.wait_for_timeout(600)
    page.evaluate("() => { const s = ND.App.getState(); s.settings.mode = 'dark'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
    page.wait_for_timeout(500)

    def audit(label, root='#screen'):
        page.wait_for_timeout(360)
        r = page.evaluate(VT.AUDIT_JS, {'root': root})
        if not r['textItems'] and not r['borderItems']:
            ok('다크 대비 %s — 글자·테두리 4.5:1 미만 0' % label)
        else:
            bad('다크 대비 %s — 글자 %d · 테두리 %d건: %s' % (label, len(r['textItems']), len(r['borderItems']), fmt_fails(r)))

    audit('빈 달 카드(다크 · 이번 달)')
    sd0 = page.evaluate(EMPTY_JS)
    dhc, dqc = hint_contrast(sd0), quick_contrast(sd0)
    if sd0['hasEmpty'] and sd0['cal'] and dhc is not None and dhc >= 4.5 and dqc is not None and dqc >= 4.5:
        ok('다크 빈 달 핵심 대비: 안내 %.2f:1 (%s on %s) · 빠른 버튼 %.2f:1' % (dhc, sd0['hint']['color'], sd0['hint']['bg'], dqc))
    else:
        bad('다크 빈 달 핵심 대비 부족: 안내 %s / 빠른 버튼 %s' % (dhc, dqc))
    page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
    page.wait_for_timeout(240)
    page.screenshot(path=os.path.join(OUT, 'dark-empty-390.png'))

    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(480)
    page.click('#month-mood-mini [data-act="mood-month-prev"]')
    page.wait_for_timeout(480)
    audit('빈 달 카드(다크 · 두 달 전)')
    sd1 = page.evaluate(EMPTY_JS)
    if sd1['hasEmpty'] and sd1['hasPastId'] and hint_contrast(sd1) >= 4.5 and quick_contrast(sd1) >= 4.5:
        ok('다크 두 달 전 빈 달: 안내 %.2f:1 · 빠른 버튼 %.2f:1' % (hint_contrast(sd1), quick_contrast(sd1)))
    else:
        bad('다크 두 달 전 빈 달 이상: %s' % sd1.get('month'))
    page.click('#month-mood-mini [data-act="mood-month-current"]')
    page.wait_for_timeout(440)

    page.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
    page.wait_for_timeout(460)
    audit('빈 달 카드(다크 · 글자 크게)')
    sd2 = page.evaluate(EMPTY_JS)
    if (sd2['hasEmpty'] and abs(sd2['titleFs'] - 14.0625) < 0.01 and abs(sd2['hint']['fs'] - 11.8125) < 0.01
            and abs(sd2['quick']['fs'] - 14.0625) < 0.01 and hint_contrast(sd2) >= 4.5 and quick_contrast(sd2) >= 4.5):
        ok('다크 글자 크게: 제목 %.4gpx · 안내 %.4gpx · 빠른 버튼 %.4gpx · 대비 %.2f / %.2f'
           % (sd2['titleFs'], sd2['hint']['fs'], sd2['quick']['fs'], hint_contrast(sd2), quick_contrast(sd2)))
    else:
        bad('다크 글자 크게 이상: titleFs %s / hint %s / quick %s' % (sd2.get('titleFs'), sd2.get('hint'), sd2.get('quick')))
    page.evaluate("() => ND.Storage.setFontPref('normal')")

    if not errs:
        ok('다크 대비 점검 중 콘솔·페이지 오류 0')
    else:
        bad('다크 대비 점검 오류: %s' % errs[:3])
    page.close()


# ── 5. 레이아웃 (390·320 · 글자 크게·일반) ──────────────────────────────────
def layout_checks(browser):
    print('· 5. 레이아웃 — 390×844 · 320×568 (글자 크게·일반 · 빈 달 카드 이번 달·과거)')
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
        page.evaluate(SEED_EMPTY, {})
        page.wait_for_timeout(600)
        sd = page.evaluate('() => window.__seed')
        cur, day, pm2 = sd['cur'], sd['day'], sd['pm2']

        for large in (False, True):
            tag = '글자 크게' if large else '일반'
            page.evaluate("(lg) => { ND.Storage.setFontPref(lg ? 'large' : 'normal'); const s = ND.App.getState(); s.settings.mode = 'light'; ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }", large)
            page.wait_for_timeout(480)
            clip = page.evaluate(VT.CLIP_CHECK)
            line = page.evaluate(VT.LINE_ANALYZE, '#screen')
            s = page.evaluate(EMPTY_JS)
            fs = 14.0625 if large else 12.5
            fails = []
            if clip['sw'] > clip['cw']:
                fails.append('scrollW %s>%s' % (clip['sw'], clip['cw']))
            if clip['over']:
                fails.append('over:%s' % clip['over'][:3])
            if line['orphans']:
                fails.append('orph:%s' % [(o['cls'][:20], o['last']) for o in line['orphans'][:3]])
            if line['mids']:
                fails.append('mid:%s' % [(m['cls'][:20], m['text'][:14]) for m in line['mids'][:2]])
            if not empty_card_ok(s, cur, True, day, fs):
                fails.append('카드 모양: title %r / aria %r / quick %s / cta %s' % (s.get('title'), s.get('calAria'), s.get('quick'), s.get('cta')))
            hl = hint_lines_ok(s, 1)
            if not hl[0]:
                fails.append('안내 줄: %s' % hl[1])
            if s['quick'] and len(s['quick']['lines']) != 1:
                fails.append('빠른 버튼 줄: %s' % s['quick']['lines'])
            if not fails:
                ok('%d %s(이번 달 빈 달): 넘침 0 · 고아 줄 0 · 단어 중간 줄바꿈 0 · 안내 %.4gpx 한 줄 [%s] · 빠른 버튼 %.4gpx 한 줄'
                   % (w, tag, s['hint']['fs'], hl[1], s['quick']['fs']))
            else:
                bad('%d %s 이번 달 빈 달 레이아웃 실패: %s' % (w, tag, fails[:5]))
            page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
            page.wait_for_timeout(220)
            page.screenshot(path=os.path.join(OUT, 'empty-%d-%s.png' % (w, 'large' if large else 'normal')))

        # 글자 크게로 두 달 전 빈 달 확인
        page.evaluate("() => { ND.Storage.setFontPref('large'); const s = ND.App.getState(); ND.App.setState(s); document.querySelector('.nav-item[data-tab=\"records\"]').click(); }")
        page.wait_for_timeout(420)
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(460)
        page.click('#month-mood-mini [data-act="mood-month-prev"]')
        page.wait_for_timeout(460)
        sp = page.evaluate(EMPTY_JS)
        le = page.evaluate(VT.LINE_ANALYZE, '#screen')
        lc = page.evaluate(VT.CLIP_CHECK)
        hl2 = hint_lines_ok(sp, 1)
        if empty_card_ok(sp, pm2, False, day, 14.0625) and hl2[0] and lc['sw'] <= lc['cw'] and not le['orphans'] and not le['mids']:
            ok('%d 글자 크게 두 달 전 빈 달: 설명 「%s」 · 안내 한 줄 [%s] · 빠른 버튼 한 줄 · 넘침 0 · 고아 줄 0' % (w, EMPTY_PAST_DESC, hl2[1]))
        else:
            bad('%d 글자 크게 빈 달 이상: %s / %s / %s / %s'
                % (w, sp.get('title'), hl2[1], lc, [(o['cls'], o['last']) for o in le['orphans'][:2]]))
        page.evaluate("() => { document.getElementById('month-mood-mini').scrollIntoView({block: 'start'}); }")
        page.wait_for_timeout(220)
        page.screenshot(path=os.path.join(OUT, 'past-empty-%d-large.png' % w))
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
    page.evaluate(SEED_EMPTY, {})
    page.wait_for_timeout(600)
    sd = page.evaluate('() => window.__seed')
    cur, day = sd['cur'], sd['day']
    cur_lbl = cur[:4] + '년 ' + str(int(cur[5:7])) + '월'
    qkey, _ = expect_quick(sd, cur, True)
    s0 = page.evaluate(EMPTY_JS)
    page.click('#month-mood-mini .month-mood__quick')
    page.wait_for_timeout(440)
    page.fill('#modal-root #d-note', 'dist 빈 달 메모')
    page.click('#modal-root [data-act="diary-save"]')
    page.wait_for_timeout(600)
    m1 = page.evaluate(V13.MEMO_JS)
    page.click('#month-mood-cal button[data-key="%s"]' % qkey)
    page.wait_for_timeout(440)
    page.click('#modal-root [data-act="diary-clear"]')
    page.wait_for_timeout(340)
    page.click('#modal-root [data-act="confirm-ok"]')
    page.wait_for_timeout(600)
    s2 = page.evaluate(EMPTY_JS)
    if (s0['ver'] == '1.36.0' and empty_card_ok(s0, cur, True, day) and memo_after_save_ok(m1, cur, True, 1, day, [qkey])
            and empty_card_ok(s2, cur, True, day) and not errs and not [u for u in failed if 'favicon' not in u]):
        ok('dist 단일 파일: 버전 1.36.0 · 빈 달 카드+달력+빠른 버튼 → 저장 → 「메모만 1일」 → 삭제 → 빈 달 카드 복귀 · 오류 0')
    else:
        bad('dist 단일 파일 이상: ver %s / s0 %s / m1 %s / s2 %s / err %s %s'
            % (s0.get('ver'), s0.get('title'), m1.get('title'), s2.get('title'), errs[:2], failed[:2]))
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
    print('1.36.0 빈 달 카드에서 지난날 메모 남기기 검증 통과 (%d개)' % len(checks))
