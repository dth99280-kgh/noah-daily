#!/usr/bin/env python3
"""NOAH Daily 1.12.0 라이브(GitHub Pages) 검증:
HTTP 200 (index·sw·js·css·dist·docs 1.12.0/레퍼런스·치비 자산 5+9+40+39) · sw 캐시 noah-daily-v1.12.0-1 · 앱 버전 1.12.0 ·
통계 탭 「이번 달 리포트 보기」 입구 → 이번 달 리포트 모달(값·지난달 비교·기분·총평) → 공유 카드 미리보기 → 「PNG 저장」 다운로드 ·
390/320 넘침 0 · 고아 줄·단어 중간 줄바꿈 0 · 콘솔·페이지·요청 오류 0 ·
대표 스크린샷 3장 저장 (downloads/art/noah-daily-v1120-live-*.png)
"""
import os
import re
import sys
import urllib.request

from PIL import Image
from playwright.sync_api import sync_playwright

BASE = 'https://dth99280-kgh.github.io/noah-daily/'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'downloads', 'art')
os.makedirs(OUT, exist_ok=True)

CHARS = ['rabbit', 'cat', 'dog', 'bear', 'fox']
ROOMS = ['bg_room', 'bg_blossom', 'bg_night', 'bg_forest', 'bg_beach', 'bg_xmas', 'bg_sea', 'bg_autumn', 'bg_cafe']
data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
FURN_ARTS = sorted(set(re.findall(r"cat: 'furniture'[^}]*art: '([a-zA-Z]+)'", data)))
WEAR_ARTS = sorted(set(re.findall(r"cat: '(?:hat|glasses|top|accessory)'[^}]*art: '([a-zA-Z]+)'", data)))
ASSETS = ['', 'index.html', 'manifest.json', 'sw.js', 'css/style.css', 'js/data.js', 'js/characters.js',
          'js/sharecard.js', 'js/app.js', 'js/logic.js', 'dist/noah-daily.html',
          'docs/v1.12.0.md', 'docs/v1.12.0-references.md'] + \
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


SEED = r"""(opts) => {
  opts = opts || {};
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  ND.SHOP.forEach(it => {
    if (['hat','top','glasses','accessory','furniture','wallpaper','floor','background'].indexOf(it.cat) >= 0 &&
        st.inventory.owned.indexOf(it.id) < 0) st.inventory.owned.push(it.id);
  });
  st.inventory.equipped = {hat: 'ht_straw', glasses: 'gl_round', top: 'tp_knit', accessory: 'ac_scarf'};
  const y = 2026, m = 11;
  const pad = n => (n < 10 ? '0' : '') + n;
  const cats = ['work','health','home','self','social','etc'];
  const titles = ['책 10쪽 읽기','물 2L 마시기','책상 정리','영어 단어 20개','가족에게 연락','산책 20분','복습 노트'];
  for (let d = 1; d <= 21; d++) {
    const k = y + '-' + pad(m + 1) + '-' + pad(d);
    for (let i = 0; i < 2; i++) {
      const done = !((d === 4 || d === 11 || d === 18) && i === 1) && d !== 20;
      st.tasks.push({id: 't' + d + i, title: titles[(d + i) % titles.length], date: k, time: i ? '19:00' : null,
        priority: i ? 'important' : 'normal', category: cats[(d + i) % 6],
        memo: '', done: done, doneAt: done ? k + 'T10:00:00.000Z' : null, notify: false,
        createdAt: '2026-11-30T00:00:00.000Z', updatedAt: '2026-11-30T00:00:00.000Z', repeat: null, seriesId: null, isSeries: false});
    }
  }
  st.habits.push({id: 'h1', title: '아침 스트레칭', category: 'health', days: [0,1,2,3,4,5,6], emoji: '🧘', createdAt: '2026-11-08T00:00:00.000Z'});
  st.habits.push({id: 'h2', title: '물 2L 마시기', category: 'health', days: [0,1,2,3,4,5,6], emoji: '💧', createdAt: '2026-11-08T00:00:00.000Z'});
  st.habits.push({id: 'h3', title: '영어 단어 20개', category: 'work', days: [1,2,3,4,5], emoji: '📖', createdAt: '2026-11-08T00:00:00.000Z'});
  for (let d = 1; d <= 21; d++) {
    const k = y + '-' + pad(m + 1) + '-' + pad(d);
    if (d % 7 !== 6) st.habitLog['h1|' + k] = {done: true};
    if (d % 3 !== 0) st.habitLog['h2|' + k] = {done: true};
    if (d % 5 !== 0) st.habitLog['h3|' + k] = {done: true};
  }
  const moods = [4,5,3,4,4,2,3,5,4,4,3,5,4,2,4,5,4,3,4,5,4];
  const notes = ['오늘은 산책하기 좋은 날이었다.', '책을 한 챕터 읽었다.', '조금 피곤했지만 해냈다.', '', '', '비가 와서 집에서 쉬었다.', '단어 외우기 재밌었다.'];
  for (let d = 1; d <= 21; d++) {
    const k = y + '-' + pad(m + 1) + '-' + pad(d);
    st.logs[k] = {mood: moods[d-1], note: notes[d % notes.length] || '', updatedAt: k + 'T21:00:00.000Z'};
  }
  ND.Storage.save(st); ND.App.setState(st); window.__st = st;
  if (opts.tab) { const n = document.querySelector('.nav-item[data-tab="' + opts.tab + '"]'); if (n) n.click(); }
}"""

CLIP_CHECK = """() => {
  const vw = window.innerWidth;
  const res = {sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, over: []};
  function scrollableAncestor(el) {
    let p = el.parentElement;
    while (p) {
      const cs = getComputedStyle(p);
      if ((cs.overflowX === 'auto' || cs.overflowX === 'scroll') && p.getBoundingClientRect().width <= vw + 1) return p;
      if (p === document.body) break;
      p = p.parentElement;
    }
    return null;
  }
  document.querySelectorAll('#screen *, .modal *').forEach(el => {
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) return;
    const cs = getComputedStyle(el);
    if (cs.position === 'fixed' || cs.visibility === 'hidden' || cs.display === 'none') return;
    const interactive = ['BUTTON', 'A', 'INPUT', 'TEXTAREA', 'SELECT', 'LABEL'].indexOf(el.tagName) >= 0 ||
      el.getAttribute('role') === 'button';
    if (r.right > vw + 1 && interactive && !scrollableAncestor(el)) {
      res.over.push(el.tagName + '.' + String(el.className).slice(0, 24));
    }
  });
  return res;
}"""

LINE_ANALYZE = r"""(rootSel) => {
  const root = document.querySelector(rootSel);
  if (!root) return {orphans: [], mids: []};
  const orphans = [], mids = [];
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = walker.nextNode())) {
    const txt = n.textContent || '';
    if (txt.trim().length < 2) continue;
    const el = n.parentElement;
    if (!el) continue;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || cs.opacity === '0') continue;
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) continue;
    const lines = [];
    for (let i = 0; i < txt.length; i++) {
      const range = document.createRange();
      range.setStart(n, i); range.setEnd(n, i + 1);
      const rects = range.getClientRects();
      if (!rects.length) continue;
      const top = Math.round(rects[0].top + rects[0].height / 2);
      const left = rects[0].left, right = rects[0].right;
      if (!lines.length || Math.abs(lines[lines.length - 1].top - top) > 4) {
        lines.push({top: top, left: left, right: right, chars: txt[i]});
      } else {
        const ln = lines[lines.length - 1];
        ln.left = Math.min(ln.left, left); ln.right = Math.max(ln.right, right); ln.chars += txt[i];
      }
    }
    if (lines.length < 2) continue;
    const isHangul = ch => ch && ch >= '가' && ch <= '힣';
    for (let i = 0; i < lines.length - 1; i++) {
      const rawCur = lines[i].chars, cur = rawCur.replace(/\s+$/, ''), nxt = lines[i + 1].chars.replace(/^\s+/, '');
      if (/\s$/.test(rawCur)) continue;
      if (isHangul(cur[cur.length - 1]) && isHangul(nxt[0])) {
        mids.push({cls: String(el.className).slice(0, 40), text: txt.trim().slice(0, 40)});
        break;
      }
    }
    const last = lines[lines.length - 1], w = lines.map(l => l.right - l.left);
    const maxW = Math.max(...w), lastW = w[w.length - 1];
    const lastChars = last.chars.trim();
    if ((lastChars.length <= 2 || lastW < maxW * 0.22) && maxW > 60) {
      orphans.push({cls: String(el.className).slice(0, 40), text: txt.trim().slice(0, 40), last: lastChars.slice(0, 8)});
    }
  }
  return {orphans: orphans, mids: mids};
}"""


def http_checks():
    print('· 1. HTTP 200 · 버전 · 캐시')
    bad_req = []
    for a in ASSETS:
        url = BASE + a
        try:
            with urllib.request.urlopen(url, timeout=25) as r:
                if r.status != 200:
                    bad_req.append('%s %d' % (a or '/', r.status))
        except Exception as e:
            bad_req.append('%s %s' % (a or '/', str(e)[:40]))
    if not bad_req:
        ok('HTTP 200: 셸·js 7·css·dist·docs 2개 + 치비 자산 %d개 (캐릭터 5·방 9·가구 40·착용 39)' % (len(ASSETS) - 14))
    else:
        bad('HTTP 실패 %d: %s' % (len(bad_req), bad_req[:6]))
    with urllib.request.urlopen(BASE + 'sw.js?v=1120', timeout=25) as r:
        sw = r.read().decode('utf-8', 'ignore')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.12.0-1' and './assets/wearables/straw.webp' in sw and '/assets/wearables/cat/' not in sw:
        ok('sw.js 라이브: 캐시 noah-daily-v1.12.0-1 · 공용 착용 39종 포함')
    else:
        bad('sw.js 라이브 이상: %s' % (m.group(1) if m else '없음'))
    with urllib.request.urlopen(BASE + 'js/data.js?v=1120', timeout=25) as r:
        dj = r.read().decode('utf-8', 'ignore')
    if "version: '1.12.0'" in dj:
        ok('data.js 라이브 버전 1.12.0')
    else:
        bad('data.js 라이브 버전이 1.12.0이 아님')
    with urllib.request.urlopen(BASE + 'docs/v1.12.0.md', timeout=25) as r:
        dd = r.read().decode('utf-8', 'ignore')
    if '이번 달 리포트' in dd and '고아 줄' in dd:
        ok('docs/v1.12.0.md 라이브 반영')
    else:
        bad('docs/v1.12.0.md 라이브 내용 부족')


def main():
    http_checks()
    print('· 2. 브라우저 (390×844 · 320×568)')
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-dev-shm-usage', '--mute-audio'])
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True, accept_downloads=True)
        page = ctx.new_page()
        errs, perrs, failed = [], [], []
        page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: perrs.append(str(e)))
        page.on('requestfailed', lambda r: failed.append(r.url))
        page.goto(BASE + 'index.html?v=1120', wait_until='networkidle')
        page.wait_for_timeout(700)
        ver = page.evaluate('() => ND.APP.version')
        if ver == '1.12.0':
            ok('라이브 실행 버전 1.12.0')
        else:
            bad('라이브 실행 버전 이상: %s' % ver)

        page.evaluate(SEED, {'tab': 'stats'})
        page.wait_for_timeout(560)
        rep = page.evaluate("""() => {
          const r = ND.Logic.monthReport(ND.App.getState());
          const l = ND.Logic.monthReportLine(r);
          return {monthLabel: r.monthLabel, uptoDay: r.uptoDay, avgPct: Math.round(r.avgRate * 100), done: r.done,
            perfectDays: r.perfectDays, bestStreak: r.bestStreak, cmpText: r.compare.text, cmpPrevLabel: r.compare.prevLabel,
            lineEmoji: l.emoji, lineText: l.text};
        }""")
        entry = page.evaluate("""() => {
          const sec = document.querySelector('#month-report-link');
          const btn = sec ? sec.querySelector('button.month-link[data-act="month-report-open"]') : null;
          const md = document.querySelector('#mood-dist');
          if (!sec || !btn) return {ok: false};
          return {ok: true, text: btn.innerText.replace(/\\s+/g, ' ').trim(),
            beforeMood: !!(md && (sec.compareDocumentPosition(md) & Node.DOCUMENT_POSITION_FOLLOWING))};
        }""")
        want = '루틴 달성률 %d%% · 완료 %d개 · 완벽한 날 %d일' % (rep['avgPct'], rep['done'], rep['perfectDays'])
        if entry.get('ok') and '이번 달 리포트 보기' in entry['text'] and want in entry['text'] and entry['beforeMood']:
            ok('라이브 통계 탭 입구: 「이번 달 리포트 보기」 · %s (이번 달 기분 분포 위)' % want)
        else:
            bad('라이브 입구 이상: %s' % entry)
        page.evaluate("() => { const el = document.querySelector('#month-report-link'); if (el) el.scrollIntoView({block: 'center'}); }")
        page.wait_for_timeout(260)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1120-live-stats-entry.png'))

        page.click('#month-report-link .month-link')
        page.wait_for_timeout(560)
        md = page.evaluate("""() => {
          const m = document.querySelector('.modal');
          if (!m) return {ok: false};
          return {ok: true, title: (m.querySelector('#modal-title') || {}).innerText,
            heroLine: (m.querySelector('.review-hero__line') || {}).innerText.replace(/\\s+/g, ' ').trim(),
            cmp: (m.querySelector('#month-compare') || {}).innerText.replace(/\\s+/g, ' ').trim(),
            stats: Array.from(m.querySelectorAll('.review-stat')).length,
            moodRows: m.querySelectorAll('.review-mood').length,
            hasShare: !!m.querySelector('[data-act="month-share-open"]')};
        }""")
        if (md.get('ok') and md['title'] == '2026년 %s 리포트' % rep['monthLabel'] and md['heroLine'] == rep['lineEmoji'] + ' ' + rep['lineText']
                and rep['cmpText'] in md['cmp'] and rep['cmpPrevLabel'] in md['cmp'] and md['stats'] == 6 and md['moodRows'] == 5 and md['hasShare']):
            ok('라이브 이번 달 리포트 모달: 「%s」 · 요약 6칸 · 기분 5줄 · 비교 「%s」 · 공유 카드 버튼' % (md['title'], rep['cmpText']))
        else:
            bad('라이브 리포트 모달 이상: %s / 기대 %s' % (md, rep))
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1120-live-month-report.png'))

        page.click('[data-act="month-share-open"]')
        ready = False
        for _ in range(70):
            page.wait_for_timeout(150)
            if page.evaluate("() => !!document.querySelector('.modal .share-preview img')"):
                ready = True
                break
        if ready:
            ok('라이브 공유 카드 미리보기 준비 (data:image/png 1080×1440)')
            page.evaluate("() => { const el = document.querySelector('.modal .share-preview'); if (el) el.scrollIntoView({block: 'start'}); }")
            page.wait_for_timeout(300)
            page.screenshot(path=os.path.join(OUT, 'noah-daily-v1120-live-month-share.png'))
            try:
                with page.expect_download(timeout=15000) as dl:
                    page.click('[data-act="month-share-save"]')
                d = dl.value
                fname = d.suggested_filename
                png_path = os.path.join(OUT, 'noah-daily-v1120-live-month-card.png')
                d.save_as(png_path)
                im = Image.open(png_path)
                if fname == 'noah-daily-month-2026-12.png' and im.size == (1080, 1440):
                    ok('라이브 「PNG 저장」 다운로드: %s · 1080×1440 · %.0fKB' % (fname, os.path.getsize(png_path) / 1024))
                else:
                    bad('라이브 다운로드 이상: %s %s' % (fname, im.size))
            except Exception as e:
                bad('라이브 PNG 저장 다운로드 실패: %s' % str(e)[:120])
            page.evaluate("() => { const fs = Array.from(document.querySelectorAll('.modal .modal__foot .btn')); const b = fs.find(x => x.innerText.trim() === '닫기'); if (b) b.click(); }")
            page.wait_for_timeout(320)
        else:
            bad('라이브 공유 카드 미리보기 준비 실패')

        # 넘침 · 줄바꿈 (390 · 320, 통계 탭 + 리포트 모달)
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.wait_for_timeout(320)
            if not page.query_selector('.modal'):
                page.click('#month-report-link .month-link')
                page.wait_for_timeout(480)
            c1 = page.evaluate(CLIP_CHECK)
            la = page.evaluate(LINE_ANALYZE, '.modal')
            page.click('.modal [data-act="modal-close"]')
            page.wait_for_timeout(300)
            c2 = page.evaluate(CLIP_CHECK)
            if c1['sw'] <= c1['cw'] + 1 and not c1['over'] and c2['sw'] <= c2['cw'] + 1 and not c2['over']:
                ok('%d×%d 넘침 0 (통계 탭 · 이번 달 리포트 모달)' % (w, h))
            else:
                bad('%d×%d 넘침: %s / %s' % (w, h, c2, c1))
            if not la['orphans'] and not la['mids']:
                ok('%d×%d 리포트 모달 고아 줄 0 · 단어 중간 줄바꿈 0' % (w, h))
            else:
                bad('%d×%d 모달 줄바꿈 이상: %s %s' % (w, h, la['orphans'][:3], la['mids'][:3]))
        page.set_viewport_size({'width': 390, 'height': 844})
        page.wait_for_timeout(200)

        if not errs:
            ok('콘솔 오류 0')
        else:
            bad('콘솔 오류 %d: %s' % (len(errs), errs[:3]))
        if not perrs:
            ok('페이지 오류 0')
        else:
            bad('페이지 오류: %s' % perrs[:3])
        miss = [u for u in failed if 'favicon' not in u]
        if not miss:
            ok('실패한 요청 0')
        else:
            bad('실패한 요청: %s' % miss[:3])
        b.close()
    print('=' * 62)
    print('스크린샷: %s/noah-daily-v1120-live-*.png' % OUT)
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗ ' + i)
        sys.exit(1)
    print('1.12.0 라이브 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
