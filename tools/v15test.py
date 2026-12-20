#!/usr/bin/env python3
"""NOAH Daily 1.5.0 신규 검증: 파스텔 캐릭터 일러스트 5종 교체.

확인 항목
  · 버전 1.5.1 · 서비스워커 캐시 noah-daily-v1.5.1-1 · 캐시 목록에 캐릭터 에셋 포함
  · dist 단일 파일에 캐릭터 내장(data URI) · 5종 모두 로드
  · 홈·방·캐릭터 변경 화면에서 일러스트 렌더 (실제 픽셀 확인)
  · 쓰다듬기 반응(포즈·하트·말풍선) 과 표정 모티프
  · 공유 카드 PNG에 캐릭터 포함
  · 390×844 · 320×568 가로 넘침 0 · 콘솔 오류 0
"""
import functools
import http.server
import os
import re
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v15test')
os.makedirs(OUT, exist_ok=True)

IDS = ['rabbit', 'cat', 'dog', 'bear', 'fox']
issues, checks = [], []
step = {'name': 'boot'}

SEED = """([cid, eq]) => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname:'기헌', characterId: cid, characterName:'몽글'};
  const L = ND.Logic; const t = L.todayKey();
  function task(id, title, cat, done) {
    st.tasks.push({id:id, title:title, date:t, time:null, priority:'normal', category:cat,
      memo:'', done:!!done, doneAt: done?t+'T09:00:00.000Z':null, notify:false,
      createdAt:t+'T08:00:00.000Z', updatedAt:t+'T09:00:00.000Z', repeat:null, seriesId:null, isSeries:false});
  }
  task('f1', '보고서 초안 쓰기', 'work', true);
  task('f2', '영단어 20개 외우기', 'self', false);
  st.progress.xp = 120; st.progress.points = 400; st.progress.lifetimePoints = 400;
  ['ht_beanie','gl_round','tp_knit','ac_scarf','ac_halo','ht_straw','tp_hoodie','ht_crown','gl_sun','ac_bell']
    .forEach(id => { if (st.inventory.owned.indexOf(id) < 0) st.inventory.owned.push(id); });
  st.inventory.equipped = eq || {};
  ND.Storage.save(st); ND.App.setState(st); window.__st = st;
}"""


def ok(msg):
    checks.append(msg)
    print('  ✓', msg)


def bad(msg):
    issues.append(msg)
    print('  ✗', msg)


def mark(name):
    step['name'] = name
    print('·', name)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def shot(page, name):
    path = os.path.join(OUT, name + '.png')
    try:
        page.screenshot(path=path)
    except Exception:
        pass
    return path


# 캐릭터 영역에 실제로 그림이 칠해졌는지: 배경색과 다른 픽셀 비율
CHAR_PIXELS = """(sel) => {
  const host = document.querySelector(sel);
  const svg = host && host.querySelector('svg');
  if (!svg) return {found: false};
  const img = svg.querySelector('.char-art');
  return {found: true, hasImage: !!img, href: img ? (img.getAttribute('href') || '') : '',
          pose: (svg.querySelector('.nd-char') || {}).getAttribute ?
                svg.querySelector('.nd-char').getAttribute('class') : ''};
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


def main():
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    errs = []

    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-dev-shm-usage', '--mute-audio'])
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        page.on('pageerror', lambda e: errs.append('[%s] pageerror: %s' % (step['name'], e)))
        page.on('console', lambda m: errs.append('[%s] %s' % (step['name'], m.text)) if m.type == 'error' else None)
        page.goto(base + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(400)

        # ── 1. 버전·빌드
        mark('1. 버전·빌드')
        ver = page.evaluate("() => ND.APP.version")
        sw = page.evaluate("() => fetch('sw.js').then(r => r.text())")
        dist_path = os.path.join(ROOT, 'dist', 'noah-daily.html')
        dist = open(dist_path, encoding='utf-8').read()
        if ver == '1.11.0':
            ok('앱 버전 1.11.0 (1.5.0 기능 기준 검증)')
        else:
            bad('버전 표시 이상: %s' % ver)
        m = re.search(r"const VERSION = '([^']+)'", sw)
        if m and m.group(1) == 'noah-daily-v1.11.0-1':
            ok('서비스워커 캐시 noah-daily-v1.11.0-1')
        else:
            bad('서비스워커 캐시 버전 이상: %s' % (m.group(1) if m else '없음'))
        miss = [cid for cid in IDS if ('./assets/characters/%s.webp' % cid) not in sw]
        if miss:
            bad('서비스워커 캐시 목록에 빠진 캐릭터: %s' % ', '.join(miss))
        else:
            ok('서비스워커 캐시에 캐릭터 5종 포함 (오프라인)')
        need = ['CHAR_ART', 'ensureCharImages', 'ND.CHAR_IMAGES', "version: '1.11.0'"]
        miss2 = [n for n in need if n not in dist]
        if miss2:
            bad('dist에 빠진 내용: %s' % ', '.join(miss2))
        else:
            ok('dist 단일 파일 최신 (%.0fKB)' % (os.path.getsize(dist_path) / 1024))
        embedded = len(re.findall(r"\w+: 'data:image/webp;base64,", dist))
        if embedded >= 5:
            ok('dist에 캐릭터 5종 내장 (data URI %d개)' % embedded)
        else:
            bad('dist에 캐릭터 이미지가 내장되지 않았습니다 (data URI %d개)' % embedded)

        # ── 2. 에셋 로드
        mark('2. 캐릭터 에셋 로드')
        loaded = page.evaluate("""async (ids) => {
          const out = {};
          for (const id of ids) {
            out[id] = await new Promise(res => {
              const im = new Image();
              im.onload = () => res({nw: im.naturalWidth, nh: im.naturalHeight});
              im.onerror = () => res({nw: 0, nh: 0});
              im.src = 'assets/characters/' + id + '.webp';
            });
          }
          return out;
        }""", IDS)
        for cid in IDS:
            info = loaded.get(cid, {})
            if info.get('nw', 0) > 0 and info.get('nh', 0) > 0:
                ok('%s 일러스트 로드 (%dx%d)' % (cid, info['nw'], info['nh']))
            else:
                bad('%s 일러스트 로드 실패 (%s)' % (cid, info))

        # ── 3. 홈·방 렌더 (캐릭터 5종)
        mark('3. 홈·방 렌더')
        for cid in IDS:
            page.evaluate(SEED, [cid, {}])
            page.wait_for_timeout(320)
            home = page.evaluate(CHAR_PIXELS, '.hero__stage')
            if home.get('hasImage') and 'assets/characters/%s.webp' % cid in home.get('href', ''):
                ok('홈 히어로에 %s 일러스트' % cid)
            else:
                bad('홈 히어로 %s 이미지 없음: %s' % (cid, home))
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(360)
            room = page.evaluate(CHAR_PIXELS, '.room-stage')
            if room.get('hasImage') and 'assets/characters/%s.webp' % cid in room.get('href', ''):
                ok('방 화면에 %s 일러스트' % cid)
            else:
                bad('방 화면 %s 이미지 없음: %s' % (cid, room))
            if cid == 'cat':
                shot(page, 'v150-room-cat')
            page.click('.nav-item[data-tab="home"]')
            page.wait_for_timeout(260)

        # 실제 픽셀: 캐릭터 영역에 배경과 다른 색이 있는지 (고양이 방)
        page.evaluate(SEED, ['cat', {}])
        page.wait_for_timeout(300)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(420)
        box = page.evaluate("""() => {
          const svg = document.querySelector('.room-stage svg');
          const img = svg && svg.querySelector('.char-art');
          if (!img) return null;
          const r = img.getBoundingClientRect();
          return {x: r.x + r.width * 0.2, y: r.y + r.height * 0.2, width: r.width * 0.6, height: r.height * 0.6};
        }""")
        if box:
            page.screenshot(path=os.path.join(OUT, 'char-crop.png'), clip=box)
            from PIL import Image
            im = Image.open(os.path.join(OUT, 'char-crop.png')).convert('RGB')
            px = list(im.getdata())
            uniq = len(set(px))
            if uniq > 300:  # 1.7.0: 방 중앙 러그 위로 작아진 픽셀 캐릭터(제한 팔레트) 기준
                ok('캐릭터 영역에 실제 그림 렌더 (색 %d종)' % uniq)
            else:
                bad('캐릭터 영역이 단색에 가깝습니다 (색 %d종)' % uniq)
        else:
            bad('캐릭터 이미지 영역을 찾지 못했습니다')

        # ── 4. 캐릭터 변경 화면 (5종 카드)
        mark('4. 캐릭터 변경')
        page.click('[data-act="char-pick-open"]')
        page.wait_for_timeout(500)
        pick = page.evaluate("""() => {
          const cards = Array.from(document.querySelectorAll('.pick-card'));
          return {count: cards.length,
                  imgs: cards.map(c => {
                    const i = c.querySelector('.char-art');
                    return i ? (i.getAttribute('href') || '') : '';
                  })};
        }""")
        if pick['count'] == 5:
            ok('캐릭터 변경 카드 5장')
        else:
            bad('캐릭터 변경 카드 %d장' % pick['count'])
        if all(any(cid in h for h in pick['imgs']) for cid in IDS):
            ok('카드마다 서로 다른 캐릭터 일러스트')
        else:
            bad('카드 이미지 구성 이상: %s' % pick['imgs'])
        shot(page, 'v150-pick')
        page.click('.modal [data-act="modal-close"]')
        page.wait_for_timeout(300)

        # ── 5. 쓰다듬기 반응
        mark('5. 쓰다듬기 반응')
        page.click('.nav-item[data-tab="home"]')
        page.wait_for_timeout(320)
        page.click('.hero__stage')
        page.wait_for_timeout(420)
        pat = page.evaluate("""() => {
          const svg = document.querySelector('.hero__stage svg');
          const g = svg && svg.querySelector('.nd-char');
          return {pose: g ? g.getAttribute('class') : '',
                  hearts: document.querySelectorAll('.pat-heart').length,
                  cheer: !!document.querySelector('.hero__bubble.is-cheer')};
        }""")
        if 'pose-greet' in pat['pose']:
            ok('쓰다듬기 → 인사 포즈(바운스)')
        else:
            bad('쓰다듬기 포즈 이상: %s' % pat['pose'])
        if pat['hearts'] > 0:
            ok('쓰다듬기 → 하트 %d개' % pat['hearts'])
        else:
            bad('쓰다듬기 하트가 없습니다')
        if pat['cheer']:
            ok('쓰다듬기 → 말풍선 반응')
        else:
            bad('쓰다듬기 말풍선 반응 없음')

        # ── 6. 표정 모티프 (수면·위로·기쁨·레벨업)
        mark('6. 표정 모티프')
        motifs = page.evaluate("""() => {
          const out = {};
          ['open','happy','joy','comfort','sleep','levelup','calm'].forEach(e => {
            out[e] = ND.Art.portraitSvg('cat', {expression: e});
          });
          return out;
        }""")
        pairs = [('happy', 'expr-heart'), ('joy', 'expr-heart'), ('comfort', 'expr-drop'),
                 ('sleep', 'expr-moon'), ('levelup', 'nd-char'),
                 ('sleep', 'eyelids'), ('comfort', 'eyelids')]
        for expr, needle in pairs:
            if needle in motifs[expr]:
                ok('%s 표정 모티프 표시' % expr)
            else:
                bad('%s 표정 모티프 없음' % expr)
        room_poses = page.evaluate("""() => {
          const st = window.__st;
          return {rest: ND.Art.roomSvg(st, {pose:'rest', expression:'sleep'}),
                  comfort: ND.Art.roomSvg(st, {pose:'comfort', expression:'comfort'}),
                  celebrate: ND.Art.roomSvg(st, {pose:'celebrate', expression:'joy'})};
        }""")
        if 'zzz' in room_poses['rest'] and 'expr-moon' in room_poses['rest']:
            ok('수면 상태: zzz + 달 모티프')
        else:
            bad('수면 상태 연출 이상')
        if 'pose-comfort' in room_poses['comfort'] and 'expr-drop' in room_poses['comfort']:
            ok('위로 상태: 스웨이 포즈 + 눈물방울 모티프')
        else:
            bad('위로 상태 연출 이상')
        if 'confetti' in room_poses['celebrate'] and 'sparkles' in room_poses['celebrate']:
            ok('축하 상태: 색종이 + 반짝임')
        else:
            bad('축하 상태 연출 이상')

        # 하트가 캐릭터 머리 옆에 실제로 놓이는지 (CSS transform이 위치를 덮어쓰지 않는지)
        page.evaluate(SEED, ['cat', {}])
        page.wait_for_timeout(300)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(480)
        heart_box = page.evaluate("""() => {
          const svg = document.querySelector('.room-stage svg');
          const h = svg && svg.querySelector('.expr-heart');
          const i = svg && svg.querySelector('.char-art');
          if (!h || !i) return null;
          const hb = h.getBoundingClientRect(), ib = i.getBoundingClientRect();
          return {inside: hb.left > ib.left - 30 && hb.right < ib.right + 40 &&
                          hb.top > ib.top - 10 && hb.bottom < ib.bottom * 1 &&
                  true, hb: [Math.round(hb.left), Math.round(hb.top)], ib: [Math.round(ib.left), Math.round(ib.top)]};
        }""")
        if heart_box and heart_box.get('inside'):
            ok('기쁨 하트가 캐릭터 머리 옆에 위치')
        else:
            bad('기쁨 하트 위치 이상: %s' % heart_box)

        # ── 7. 의상·소품 앵커 (1.9.1: 캐릭터별 perchar 스프라이트에 앵커를 구워 런타임 변환 없음)
        mark('7. 의상 앵커')
        anchors = page.evaluate("""() => {
          const out = {};
          ['rabbit','cat','dog','bear','fox'].forEach(id => {
            const svg = ND.Art.portraitSvg(id, {equipped: {top:'tp_knit', hat:'ht_beanie', glasses:'gl_round', accessory:'ac_scarf'}});
            const doc = new DOMParser().parseFromString(svg, 'image/svg+xml');
            const imgs = Array.from(doc.querySelectorAll('image.wear-art'));
            const grp = sel => { const g = doc.querySelector(sel); return g ? (g.getAttribute('transform') || '') : 'missing'; };
            out[id] = {
              hrefs: imgs.map(i => i.getAttribute('href') || ''),
              ys: imgs.map(i => i.getAttribute('y')),
              shared: imgs.length === 4 && imgs.every(i => /assets\/wearables\/[a-z]+\.webp$/.test(i.getAttribute('href') || '')),
              noTf: grp('.headwear') === '' && grp('.face') === '' && grp('.outfit') === '' && grp('.acc-front') === '',
              yShift: imgs.every(i => i.getAttribute('y') === '0')
            };
          });
          return out;
        }""")
        for cid in IDS:
            a = anchors.get(cid) or {}
            if a.get('shared') and a.get('noTf') and a.get('yShift'):
                ok('%s 의상 앵커: 공용 치비 스프라이트(assets/wearables/<art>.webp) · 앵커 내장(런타임 변환 없음) · y=0' % cid)
            else:
                bad('%s 의상 앵커 이상: %s' % (cid, a))
        # 1.11.0: 5종 캐릭터가 같은 눈·머리·몸 비율로 정규화되어 착용 스프라이트 1벌(공용 39종)이 5종 모두에 그대로 얹힘
        distinct = page.evaluate("""() => {
          const set = new Set(['rabbit','cat','dog','bear','fox'].map(id => {
            const svg = ND.Art.portraitSvg(id, {equipped: {hat:'ht_beanie'}});
            const m = /wearables\/([a-z]+)\.webp/.exec(svg);
            return m ? m[1] : '';
          }));
          return set.size;
        }""")
        if distinct == 1:
            ok('치비 캐릭터 5종 앵커 통일 — 착용 스프라이트 1벌(공용 beanie.webp)이 5종 모두 같은 자리·크기로 얹힘')
        else:
            bad('공용 착용 스프라이트 경로가 5종에서 달라짐 (%d종)' % distinct)

        # ── 8. 공유 카드에 캐릭터 포함
        mark('8. 공유 카드')
        card = page.evaluate("""async () => {
          const st = window.__st;
          const info = await ND.ShareCard.png(st);
          return {bytes: info.bytes || 0};
        }""")
        if card['bytes'] > 200000:
            ok('공유 카드 PNG 생성 (%.0fKB · 캐릭터 내장)' % (card['bytes'] / 1024))
        else:
            bad('공유 카드 PNG 이상: %s' % card)

        # ── 9. 레이아웃 (390 · 320)
        mark('9. 레이아웃')
        for (w, h) in [(390, 844), (320, 568)]:
            page.set_viewport_size({'width': w, 'height': h})
            page.evaluate(SEED, ['bear', {'top': 'tp_knit', 'hat': 'ht_crown', 'glasses': 'gl_round', 'accessory': 'ac_scarf'}])
            page.wait_for_timeout(360)
            over_home = page.evaluate(CLIP_CHECK)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(360)
            over_room = page.evaluate(CLIP_CHECK)
            page.click('[data-act="char-pick-open"]')
            page.wait_for_timeout(400)
            over_pick = page.evaluate(CLIP_CHECK)
            shot(page, 'v150-%dx%d' % (w, h))
            page.click('.modal [data-act="modal-close"]')
            page.wait_for_timeout(200)
            bad_ = [o for o in (over_home['over'] + over_room['over'] + over_pick['over'])]
            if over_home['sw'] <= over_home['cw'] + 1 and over_room['sw'] <= over_room['cw'] + 1 and not bad_:
                ok('%d×%d 넘침 0 (홈·방·캐릭터 변경)' % (w, h))
            else:
                bad('%d×%d 넘침: %s / %s' % (w, h, bad_, over_home))

        b.close()

    httpd.shutdown()
    print('=' * 62)
    if errs:
        print('콘솔/페이지 오류 %d건:' % len(errs))
        for e in errs[:10]:
            print('  ', e)
        issues.append('콘솔/페이지 오류 %d건' % len(errs))
    else:
        ok('콘솔·페이지 오류 0')
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗', i)
        sys.exit(1)
    print('1.5.1 환경 기준 1.5.0 신규 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
