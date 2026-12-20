#!/usr/bin/env python3
"""NOAH Daily 1.13.0 라이브(GitHub Pages) 검증:
HTTP 200 (index·sw·js·css·dist·docs 1.13.0/레퍼런스·치비 자산 5+9+40+39) · sw 캐시 noah-daily-v1.13.0-1 · 앱 버전 1.13.0 ·
캐릭터 탭 「방 꾸미기」 「📸 방 자랑 카드」 입구 → 미리보기 시트 → 「PNG 저장」 다운로드(noah-daily-room-YYYYMMDD.png · 1080×1440) ·
390/320 넘침 0 · 고아 줄·단어 중간 줄바꿈 0 · 콘솔·페이지·요청 오류 0 ·
대표 스크린샷 3장 저장 (downloads/art/noah-daily-v1130-live-*.png)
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
          'js/sharecard.js', 'js/app.js', 'js/logic.js', 'js/storage.js', 'js/sound.js', 'dist/noah-daily.html',
          'docs/v1.13.0.md', 'docs/v1.13.0-references.md'] + \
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


SPRING_ROOM = {'background': 'bg_blossom', 'wallpaper': 'wp_petal', 'floor': 'fl_grass',
               'light': 'fd_light_basic', 'decorA': 'fd_decor_petal', 'bed': 'fd_bed_basic',
               'desk': 'fd_desk_basic', 'chair': 'fd_chair_basic', 'decorB': 'fd_decor_plant'}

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
  const room = opts.room || {};
  Object.keys(room).forEach(k => { if (k in st.inventory.room) st.inventory.room[k] = room[k]; });
  ND.Storage.save(st); ND.App.setState(st); window.__st = st;
  const n = document.querySelector('.nav-item[data-tab="character"]'); if (n) n.click();
  const rt = document.querySelector('[data-act="char-tab"][data-tab="room"]'); if (rt) rt.click();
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
        ok('HTTP 200: 셸·js 7·css·dist·docs 2개 + 치비 자산 %d개 (캐릭터 5·방 9·가구 40·착용 39)' % (len(ASSETS) - 15))
    else:
        bad('HTTP 실패 %d: %s' % (len(bad_req), bad_req[:6]))
    with urllib.request.urlopen(BASE + 'sw.js?v=1130', timeout=25) as r:
        sw = r.read().decode('utf-8', 'ignore')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.13.0-1' and './assets/wearables/straw.webp' in sw and '/assets/wearables/cat/' not in sw:
        ok('sw.js 라이브: 캐시 noah-daily-v1.13.0-1 · 공용 착용 39종 포함')
    else:
        bad('sw.js 라이브 이상: %s' % (m.group(1) if m else '없음'))
    with urllib.request.urlopen(BASE + 'js/data.js?v=1130', timeout=25) as r:
        dj = r.read().decode('utf-8', 'ignore')
    if "version: '1.13.0'" in dj:
        ok('data.js 라이브 버전 1.13.0')
    else:
        bad('data.js 라이브 버전이 1.13.0이 아님')
    with urllib.request.urlopen(BASE + 'docs/v1.13.0.md', timeout=25) as r:
        dd = r.read().decode('utf-8', 'ignore')
    if '내 방 자랑 카드' in dd and 'ensureRoomImages' in dd and '한계' in dd:
        ok('docs/v1.13.0.md 라이브 반영')
    else:
        bad('docs/v1.13.0.md 라이브 내용 부족')
    with urllib.request.urlopen(BASE + 'docs/v1.13.0-references.md', timeout=25) as r:
        dr = r.read().decode('utf-8', 'ignore')
    if '방 자랑 카드' in dr and ('Planner 5D' in dr or 'planner5d' in dr):
        ok('docs/v1.13.0-references.md 라이브 반영')
    else:
        bad('docs/v1.13.0-references.md 라이브 내용 부족')
    with urllib.request.urlopen(BASE + 'dist/noah-daily.html?v=1130', timeout=25) as r:
        dh = r.read().decode('utf-8', 'ignore')
    if "version: '1.13.0'" in dh and 'buildRoom' in dh and 'room-card-link' in dh:
        ok('dist 단일 파일 라이브 1.13.0 · 방 자랑 카드 포함')
    else:
        bad('dist 라이브 내용 이상')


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
        page.goto(BASE + 'index.html?v=1130', wait_until='networkidle')
        page.wait_for_timeout(700)
        ver = page.evaluate('() => ND.APP.version')
        if ver == '1.13.0':
            ok('라이브 실행 버전 1.13.0')
        else:
            bad('라이브 실행 버전 이상: %s' % ver)
        today = page.evaluate("() => ND.Logic.todayKey()")
        n = today.split('-')
        want_file = 'noah-daily-room-%s%s%s.png' % (n[0], n[1], n[2])

        page.evaluate(SEED, {'room': SPRING_ROOM})
        page.wait_for_timeout(620)
        entry = page.evaluate("""() => {
          const b = document.querySelector('[data-act="room-card-open"]');
          if (!b) return {ok: false};
          const pre = document.querySelector('.preset-sec--room');
          const p = (x, y) => !!(x && y && (x.compareDocumentPosition(y) & Node.DOCUMENT_POSITION_FOLLOWING));
          return {ok: true, text: b.innerText.replace(/\\s+/g, ' ').trim(), beforePreset: p(b, pre)};
        }""")
        if entry.get('ok') and '📸' in entry['text'] and '방 자랑 카드' in entry['text'] and '봄 벚꽃 테마' in entry['text'] and entry['beforePreset']:
            ok('라이브 방 꾸미기 입구: 「%s」 (내 방 프리셋보다 위)' % entry['text'])
        else:
            bad('라이브 입구 이상: %s' % entry)
        page.evaluate("() => { const el = document.querySelector('[data-act=\"room-card-open\"]'); if (el) el.scrollIntoView({block: 'center'}); }")
        page.wait_for_timeout(280)
        page.screenshot(path=os.path.join(OUT, 'noah-daily-v1130-live-room-entry.png'))

        page.click('[data-act="room-card-open"]')
        ready = False
        for _ in range(80):
            page.wait_for_timeout(150)
            if page.evaluate("() => !!document.querySelector('.modal .share-preview img')"):
                ready = True
                break
        if ready:
            sh = page.evaluate("""() => {
              const img = document.querySelector('.modal .share-preview img');
              const m = document.querySelector('.modal');
              return {prefix: img.src.slice(0, 22), len: img.src.length, w: img.getAttribute('width'), h: img.getAttribute('height'),
                title: (m.querySelector('#modal-title') || {}).innerText,
                chips: Array.from(m.querySelectorAll('.share-chip')).map(x => x.innerText.trim()),
                foot: Array.from(m.querySelectorAll('.modal__foot .btn')).map(x => x.innerText.trim())};
            }""")
            if sh['prefix'] == 'data:image/png;base64,' and sh['len'] > 150000 and sh['w'] == '1080' and sh['h'] == '1440' and sh['title'] == '내 방 자랑 카드':
                ok('라이브 미리보기 시트: 「내 방 자랑 카드」 · data:image/png 1080×1440 (data URL %dK자) · 칩 %s' % (sh['len'] // 1024, ' / '.join(sh['chips'])))
            else:
                bad('라이브 미리보기 시트 이상: %s' % sh)
            if '닫기' in sh['foot'] and 'PNG 저장' in sh['foot']:
                ok('라이브 미리보기 하단 버튼: %s' % ' · '.join(sh['foot']))
            else:
                bad('라이브 하단 버튼 이상: %s' % sh['foot'])
            page.wait_for_timeout(480)  # 시트 열림 애니메이션이 끝난 뒤 캡처
            page.screenshot(path=os.path.join(OUT, 'noah-daily-v1130-live-room-share.png'))
            try:
                with page.expect_download(timeout=15000) as dl:
                    page.click('[data-act="room-share-save"]')
                d = dl.value
                fname = d.suggested_filename
                png_path = os.path.join(OUT, 'noah-daily-v1130-live-room-card.png')
                d.save_as(png_path)
                im = Image.open(png_path).convert('RGB')
                if fname == want_file and im.size == (1080, 1440) and os.path.getsize(png_path) > 200 * 1024:
                    ok('라이브 「PNG 저장」 다운로드: %s · 1080×1440 · %.0fKB' % (fname, os.path.getsize(png_path) / 1024))
                else:
                    bad('라이브 다운로드 이상: %s %s %.0fKB' % (fname, im.size, os.path.getsize(png_path) / 1024))
            except Exception as e:
                bad('라이브 PNG 저장 다운로드 실패: %s' % str(e)[:120])
            page.keyboard.press('Escape')
            page.wait_for_timeout(300)
        else:
            bad('라이브 방 자랑 카드 미리보기 준비 실패')

        # 넘침 · 줄바꿈 (390 · 320, 방 꾸미기 화면 + 미리보기 시트)
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.wait_for_timeout(320)
            c1 = page.evaluate(CLIP_CHECK)
            la1 = page.evaluate(LINE_ANALYZE, '#screen')
            page.click('[data-act="room-card-open"]')
            for _ in range(80):
                page.wait_for_timeout(150)
                if page.evaluate("() => !!document.querySelector('.modal .share-preview img')"):
                    break
            page.wait_for_timeout(200)
            c2 = page.evaluate(CLIP_CHECK)
            la2 = page.evaluate(LINE_ANALYZE, '.modal')
            if c1['sw'] <= c1['cw'] + 1 and not c1['over'] and c2['sw'] <= c2['cw'] + 1 and not c2['over']:
                ok('%d×%d 넘침 0 (방 꾸미기 화면 · 미리보기 시트)' % (w, h))
            else:
                bad('%d×%d 넘침: %s / %s' % (w, h, c1['over'][:3] or c1['sw'], c2['over'][:3] or c2['sw']))
            orph = la1['orphans'] + la2['orphans']
            mids = la1['mids'] + la2['mids']
            if not orph and not mids:
                ok('%d×%d 방 꾸미기 화면·미리보기 시트 고아 줄 0 · 단어 중간 줄바꿈 0' % (w, h))
            else:
                bad('%d×%d 줄바꿈 이상: %s %s' % (w, h, orph[:3], mids[:3]))
            page.keyboard.press('Escape')
            page.wait_for_timeout(260)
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
    print('스크린샷: %s/noah-daily-v1130-live-*.png' % OUT)
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗ ' + i)
        sys.exit(1)
    print('1.13.0 라이브 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
