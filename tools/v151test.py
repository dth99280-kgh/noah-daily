#!/usr/bin/env python3
"""NOAH Daily 1.6.0 환경 기준 1.5.1 신규 검증: 방 배경·가구·소품 파스텔 수채화 톤 통일.

확인 항목
  · 버전 1.6.0 · 서비스워커 캐시 noah-daily-v1.6.0-1 · dist 최신 (PGRAD/pastelDefs/fshadow/paper)
  · 방 SVG 파스텔 스타일: 그라데이션 defs · 따뜻한 갈색 외곽선(#7A5540) · 접촉 그림자 · 종이 질감
  · 9개 테마(기본·벚꽃·바다·숲·밤·크리스마스·가을·카페·바닷가) 모두 렌더 + url(#id) 누락 0
  · 테마 미리보기·적용·바닥/벽지 전환 동작
  · 상점 미리보기 카드(가구 40종·벽지·바닥·배경·방 세트 6종) 파스텔 톤 + 참조 누락 0
  · 가구 터치(6슬롯)·쓰다듬기 보너스·말풍선·하트·키보드 반응 100% 유지
  · 실제 픽셀: 외곽선 색 존재 · 방/캐릭터 색 다양성
  · 390×844 · 320×568 넘침 0 · 콘솔·페이지 오류 0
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
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v151test')
os.makedirs(OUT, exist_ok=True)

IDS = ['rabbit', 'cat', 'dog', 'bear', 'fox']
INK = '#7A5540'
issues, checks = [], []
step = {'name': 'boot'}

SEED = """(opts) => {
  opts = opts || {};
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname:'기헌', characterId: opts.cid || 'cat', characterName:'나비'};
  const L = ND.Logic; const t = L.todayKey();
  function task(id, title, cat, done) {
    st.tasks.push({id:id, title:title, date:t, time:null, priority:'normal', category:cat,
      memo:'', done:!!done, doneAt: done?t+'T09:00:00.000Z':null, notify:false,
      createdAt:t+'T08:00:00.000Z', updatedAt:t+'T09:00:00.000Z', repeat:null, seriesId:null, isSeries:false});
  }
  task('f1', '보고서 초안 쓰기', 'work', true);
  task('f2', '영단어 20개 외우기', 'self', false);
  st.progress.xp = opts.xp === undefined ? 120 : opts.xp;
  st.progress.points = 400; st.progress.lifetimePoints = 400;
  ['furniture','wallpaper','floor','background'].forEach(cat => {
    ND.SHOP.filter(it => it.cat === cat).forEach(it => {
      if (st.inventory.owned.indexOf(it.id) < 0) st.inventory.owned.push(it.id);
    });
  });
  if (opts.room) Object.keys(opts.room).forEach(k => { st.inventory.room[k] = opts.room[k]; });
  ND.Storage.save(st); ND.App.setState(st); window.__st = st;
}"""

# 테마별 방 구성 (9종)
THEMES = [
    ('기본 아늑한 방', 'bg_room', 'wp_cream', 'fl_wood'),
    ('봄 벚꽃', 'bg_blossom', 'wp_petal', 'fl_grass'),
    ('여름 바다', 'bg_sea', 'wp_wave', 'fl_sand'),
    ('숲속 오두막', 'bg_forest', 'wp_forest', 'fl_grass'),
    ('별이 빛나는 밤', 'bg_night', 'wp_stars', 'fl_marble'),
    ('크리스마스', 'bg_xmas', 'wp_snow', 'fl_snow'),
    ('가을 단풍', 'bg_autumn', 'wp_maple', 'fl_autumn'),
    ('아늑한 카페', 'bg_cafe', 'wp_cafe', 'fl_cafe'),
    ('바닷가 일몰', 'bg_beach', 'wp_cream', 'fl_sand'),
]

ROOM_SVG_CHECK = """(room) => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname:'기헌', characterId:'cat', characterName:'나비'};
  st.inventory.room = Object.assign({}, st.inventory.room, room);
  const str = ND.Art.roomSvg(st, {interactive:true});
  const host = document.createElement('div'); host.innerHTML = str;
  const svg = host.querySelector('svg');
  if (!svg) return {ok:false};
  const ids = new Set(Array.from(svg.querySelectorAll('[id]')).map(e => e.id));
  const refs = new Set();
  str.replace(/url\\(#([^)]+)\\)/g, (m, id) => { refs.add(id); return m; });
  const missing = Array.from(refs).filter(id => !ids.has(id));
  const wall = svg.querySelector('linearGradient[id$="_wall"] stop');
  const furn = Array.from(svg.querySelectorAll('.furn'));
  return {
    ok: true, missing: missing, furn: furn.length,
    charArt: !!svg.querySelector('.char-art'),
    wallTop: wall ? wall.getAttribute('stop-color') : '',
    hasClass: svg.classList.contains('room-svg'),
    grads: svg.querySelectorAll('linearGradient, radialGradient').length,
    inks: furn.every(g => g.getAttribute('stroke') === '#7A5540'),
    badInk: furn.filter(g => g.getAttribute('stroke') !== '#7A5540').map(g => g.getAttribute('class')),
    fshadow: (str.match(/fshadow/g) || []).length,
    paper: /_paper\\)/.test(str),
    woodGrad: /url\\(#[^)]+wood\\)/.test(str)
  };
}"""

STYLE_CHECK = """() => {
  const st = window.__st;
  const str = ND.Art.roomSvg(st, {interactive:true});
  const host = document.createElement('div'); host.innerHTML = str;
  const svg = host.querySelector('svg');
  const ids = new Set(Array.from(svg.querySelectorAll('[id]')).map(e => e.id));
  const refs = new Set();
  str.replace(/url\\(#([^)]+)\\)/g, (m, id) => { refs.add(id); return m; });
  const missing = Array.from(refs).filter(id => !ids.has(id));
  const furn = Array.from(svg.querySelectorAll('.furn'));
  const placed = ['light','decorA','bed','desk','chair','decorB'].filter(k => st.inventory.room[k]).length;
  const paperRect = Array.from(svg.querySelectorAll('rect')).find(r => /_paper\\)/.test(r.getAttribute('fill') || ''));
  const hitArea = svg.querySelector('.furni-hit__area');
  const gradientNames = ['wood', 'woodDeep', 'rose', 'sky', 'gold', 'leaf', 'leaf', 'fshadow', 'glow', 'paper'];
  const haveGrads = gradientNames.filter(k => Array.from(ids).some(id => id.endsWith('_' + k)));
  return {
    missing: missing,
    furn: furn.length,
    placed: placed,
    allInk: placed > 0 && furn.length === placed && furn.every(g => g.getAttribute('stroke') === '#7A5540'),
    gradientCount: svg.querySelectorAll('linearGradient, radialGradient').length,
    haveGrads: haveGrads,
    fshadowCount: (str.match(/fshadow/g) || []).length,
    fshadowFills: (str.match(/fill="url\(#[^)]*fshadow\)"/g) || []).length,
    woodFillCount: (str.match(/url\\(#[^)]+wood[^)]*\\)/g) || []).length,
    paperRect: paperRect ? paperRect.getAttribute('pointer-events') : null,
    paperPattern: Array.from(ids).some(id => id.endsWith('_paper')),
    wainscot: /_wains\\)/.test(str),
    baseboardStroke: (svg.querySelector('rect[id]') === null),
    hitAreas: svg.querySelectorAll('.furni-hit__area').length,
    hitAreaPointer: hitArea ? hitArea.getAttribute('pointer-events') : '',
    furniHit: svg.querySelectorAll('.furni-hit').length,
    paperBeforeChar: str.indexOf('_paper\\)') < str.indexOf('char-wrap'),
    shadowBeforeChar: str.indexOf('fshadow') < str.indexOf('char-wrap'),
    charArt: !!svg.querySelector('.char-art')
  };
}"""

ALL_PREVIEWS_CHECK = """() => {
  function check(str) {
    const host = document.createElement('div'); host.innerHTML = str;
    const svg = host.querySelector('svg');
    if (!svg) return {ok:false, missing:['NO_SVG'], len:0};
    const ids = new Set(Array.from(svg.querySelectorAll('[id]')).map(e => e.id));
    const refs = new Set();
    str.replace(/url\\(#([^)]+)\\)/g, (m, id) => { refs.add(id); return m; });
    const missing = Array.from(refs).filter(id => !ids.has(id));
    return {ok: missing.length === 0, missing: missing, len: str.length,
            grads: svg.querySelectorAll('linearGradient, radialGradient').length,
            furnInk: Array.from(svg.querySelectorAll('.furn')).every(g => g.getAttribute('stroke') === '#7A5540')};
  }
  const bad = [];
  const cats = ['furniture', 'wallpaper', 'floor', 'background'];
  let total = 0;
  ND.SHOP.filter(it => cats.indexOf(it.cat) >= 0).forEach(it => {
    total++;
    const str = ND.Art.itemPreview(it, window.__st);
    const r = check(str);
    if (!r.ok) bad.push(it.id + ':' + r.missing.join(','));
  });
  ND.ROOM_SETS.forEach(set => {
    total++;
    const str = ND.Art.roomSetPreview(set);
    const r = check(str);
    if (!r.ok) bad.push('set:' + set.id + ':' + r.missing.join(','));
  });
  // 가구 미리보기 파스텔 마커
  const bed = ND.SHOP.find(it => it.id === 'fd_bed_basic');
  const bedStr = ND.Art.itemPreview(bed, window.__st);
  const setStr = ND.Art.roomSetPreview(ND.ROOM_SETS[0]);
  return {total: total, bad: bad, bedPastelBg: /_pvbg\\)/.test(bedStr), bedFshadow: /fshadow/.test(bedStr),
          bedInk: bedStr.indexOf('stroke="#7A5540"') >= 0, setHasDefs: /_wall\\)/.test(setStr),
          setHasFshadow: /fshadow/.test(setStr)};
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
        if ver == '1.20.0':
            ok('앱 버전 1.20.0')
        else:
            bad('버전 표시 이상: %s' % ver)
        m = re.search(r"const VERSION = '([^']+)'", sw)
        if m and m.group(1) == 'noah-daily-v1.20.0-1':
            ok('서비스워커 캐시 noah-daily-v1.20.0-1')
        else:
            bad('서비스워커 캐시 버전 이상: %s' % (m.group(1) if m else '없음'))
        miss = [cid for cid in IDS if ('./assets/characters/%s.webp' % cid) not in sw]
        if miss:
            bad('서비스워커 캐시 목록에 빠진 캐릭터: %s' % ', '.join(miss))
        else:
            ok('서비스워커 캐시에 캐릭터 5종 포함 (유지)')
        need = ["version: '1.20.0'", 'PGRAD', 'pastelDefs', 'fshadow', 'paper', 'INK = ']
        miss2 = [n for n in need if n not in dist]
        if miss2:
            bad('dist에 빠진 내용: %s' % ', '.join(miss2))
        else:
            ok('dist 단일 파일 최신 (%.0fKB · 파스텔 방 스타일 포함)' % (os.path.getsize(dist_path) / 1024))

        # ── 2. 방 파스텔 스타일 구조
        mark('2. 방 파스텔 스타일 구조')
        page.evaluate(SEED, {})
        page.wait_for_timeout(300)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(420)
        st1 = page.evaluate(STYLE_CHECK)
        if not st1['missing']:
            ok('방 SVG url(#) 참조 %d개 모두 해석됨' % st1['gradientCount'])
        else:
            bad('해석되지 않는 url 참조: %s' % st1['missing'])
        if st1['allInk']:
            ok('배치 가구 %d개 모두 따뜻한 갈색 외곽선 %s' % (st1['furn'], INK))
        else:
            bad('가구 외곽선 통일 이상 (furn=%s, placed=%s, allInk=%s)' % (st1['furn'], st1.get('placed'), st1['allInk']))
        if len(st1['haveGrads']) >= 8 and st1['gradientCount'] >= 25:
            ok('파스텔 그라데이션 defs %d개 (wood·rose·sky·gold·leaf·fshadow·glow·paper)' % st1['gradientCount'])
        else:
            bad('그라데이션 defs 부족: %d / %s' % (st1['gradientCount'], st1['haveGrads']))
        if st1['woodFillCount'] >= 10:
            ok('가구에 파스텔 그라데이션 채움 적용 (%d곳)' % st1['woodFillCount'])
        else:
            bad('그라데이션 채움 사용이 적습니다 (%d곳)' % st1['woodFillCount'])
        if st1['fshadowFills'] >= 4:
            ok('바닥 접촉 그림자(fshadow) 적용 (%d곳)' % st1['fshadowFills'])
        else:
            bad('접촉 그림자 부족 (%d곳)' % st1['fshadowFills'])
        if (not st1['paperPattern']) and st1['paperRect'] is None:
            ok('1.11.0: 도트 디더(_paper) 제거 — 매끄러운 셀 애니 방 배경')
        else:
            bad('도트 디더 레이어가 남아 있음 (pattern=%s, pe=%s)' % (st1['paperPattern'], st1['paperRect']))
        if st1['wainscot']:
            ok('기본 방 벽 하단 웨인스코팅 패널 적용')
        else:
            bad('기본 방 웨인스코팅 없음')
        if st1['furniHit'] == st1['placed'] and st1['hitAreas'] == st1['placed'] and st1['hitAreaPointer'] == 'all':
            ok('가구 터치 영역 %d개(.furni-hit / .furni-hit__area) 그대로 유지' % st1['placed'])
        else:
            bad('가구 터치 영역 이상: hit=%s area=%s placed=%s' % (st1['furniHit'], st1['hitAreas'], st1['placed']))
        if st1['paperBeforeChar'] and st1['shadowBeforeChar'] and st1['charArt']:
            ok('질감·그림자 레이어가 캐릭터 아래에 그려지고 캐릭터 일러스트 유지')
        else:
            bad('레이어 순서 이상: paper=%s shadow=%s char=%s' % (st1['paperBeforeChar'], st1['shadowBeforeChar'], st1['charArt']))

        # ── 3. 테마 9종 렌더
        mark('3. 테마 9종 방 렌더')
        walls = set()
        theme_bad = []
        for label, bg, wp, fl in THEMES:
            r = page.evaluate(ROOM_SVG_CHECK, {'background': bg, 'wallpaper': wp, 'floor': fl,
                                               'decorA': 'fd_decor_petal' if bg == 'bg_blossom' else 'fd_decor_plant',
                                               'decorB': 'fd_decor_bear', 'bed': 'fd_bed_basic', 'desk': 'fd_desk_basic',
                                               'chair': 'fd_chair_basic', 'light': 'fd_light_basic'})
            if not r.get('ok'):
                theme_bad.append('%s:SVG없음' % label)
                continue
            if r['missing']:
                theme_bad.append('%s:누락 %s' % (label, ','.join(r['missing'])))
            if not r['hasClass'] or not r['charArt'] or r['furn'] != 6 or not r['inks']:
                theme_bad.append('%s:구성(%s)' % (label, r))
            walls.add(r['wallTop'])
        if not theme_bad:
            ok('테마 9종 모두 방 SVG 렌더 (그라데이션·가구 외곽선·캐릭터 포함, url 누락 0)')
        else:
            bad('테마 렌더 문제: %s' % ' / '.join(theme_bad[:4]))
        if len(walls) >= 8:
            ok('테마마다 벽 색이 달라짐 (%d가지)' % len(walls))
        else:
            bad('테마별 벽 색 구분이 부족: %d' % len(walls))

        # 실제 화면 렌더: 기본 · 벚꽃 · 밤
        dom_bad = []
        for label, bg, wp, fl in [THEMES[0], THEMES[1], THEMES[4]]:
            page.evaluate(SEED, {'room': {'background': bg, 'wallpaper': wp, 'floor': fl,
                                          'decorA': 'fd_decor_petal' if bg == 'bg_blossom' else 'fd_decor_mobile' if bg == 'bg_night' else 'fd_decor_plant',
                                          'decorB': 'fd_decor_bear', 'bed': 'fd_bed_basic', 'desk': 'fd_desk_basic',
                                          'chair': 'fd_chair_basic', 'light': 'fd_light_star' if bg == 'bg_night' else 'fd_light_basic'}})
            page.wait_for_timeout(280)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(420)
            info = page.evaluate("""() => {
              const stage = document.querySelector('.room-stage');
              const svg = stage && stage.querySelector('svg.room-svg');
              if (!svg) return {ok:false};
              const r = svg.getBoundingClientRect();
              return {ok:true, w: Math.round(r.width), h: Math.round(r.height),
                      furn: svg.querySelectorAll('.furn').length,
                      img: !!svg.querySelector('.char-art'),
                      fills: svg.querySelectorAll('[fill^="url("]').length};
            }""")
            if not (info.get('ok') and info['w'] >= 300 and info['h'] >= 250 and info['furn'] == 6 and info['img'] and info['fills'] > 10):
                dom_bad.append('%s:%s' % (label, info))
            if label == '기본 아늑한 방':
                shot(page, 'v151-room-default')
            if label == '봄 벚꽃':
                shot(page, 'v151-room-blossom')
            page.click('.nav-item[data-tab="home"]')
            page.wait_for_timeout(160)
        if not dom_bad:
            ok('실제 화면에 기본·벚꽃·밤 방 렌더 (390px 폭 가득 · 가구 6 · 캐릭터)')
        else:
            bad('실제 방 렌더 문제: %s' % ' / '.join(dom_bad))

        # ── 4. 테마 미리보기 · 적용 · 전환
        mark('4. 테마 미리보기·적용·전환')
        page.evaluate(SEED, {})
        page.wait_for_timeout(280)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(420)

        def wall_top():
            return page.evaluate("""() => {
              const g = document.querySelector('.room-stage svg linearGradient[id$="_wall"] stop');
              return g ? g.getAttribute('stop-color') : '';
            }""")

        before = wall_top()
        page.click('[data-act="room-preview"][data-id="spring"]')
        page.wait_for_timeout(550)
        pv = page.evaluate("""() => ({
          preview: !!document.querySelector('.room-stage.is-preview'),
          tag: !!document.querySelector('.room-stage__preview-tag'),
          banner: !!document.querySelector('.preview-banner'),
          title: (document.querySelector('.preview-banner__title') || {}).textContent || ''
        })""")
        after_pv = wall_top()
        if pv['preview'] and pv['tag'] and pv['banner'] and '봄 벚꽃' in pv['title'] and after_pv and after_pv != before:
            ok('방 세트 미리보기 → 미리보기 배지·배너·방 배경 변경 (%s → %s)' % (before, after_pv))
        else:
            bad('미리보기 이상: %s / %s → %s' % (pv, before, after_pv))
        page.click('[data-act="room-preview-close"]')
        page.wait_for_timeout(420)
        restored = wall_top()
        if restored == before and not page.evaluate("() => !!document.querySelector('.room-stage.is-preview')"):
            ok('미리보기 닫기 → 원래 방으로 복원')
        else:
            bad('미리보기 닫기 복원 이상: %s vs %s' % (restored, before))
        page.click('.set-card__actions [data-act="room-set"][data-id="spring"]')
        page.wait_for_timeout(600)
        applied = page.evaluate("""() => {
          const s = ND.App.getState();
          return {bg: s.inventory.room.background, wp: s.inventory.room.wallpaper, fl: s.inventory.room.floor,
                  preview: !!document.querySelector('.room-stage.is-preview')};
        }""")
        if applied['bg'] == 'bg_blossom' and applied['wp'] == 'wp_petal' and applied['fl'] == 'fl_grass' and not applied['preview']:
            ok('봄 벚꽃 세트 적용 → 배경·벽지·바닥 반영, 미리보기 해제')
        else:
            bad('세트 적용 이상: %s' % applied)
        if wall_top() == after_pv:
            ok('세트 적용 후 방 화면이 벚꽃 톤으로 유지')
        else:
            bad('세트 적용 후 벽 색 이상: %s (기대 %s)' % (wall_top(), after_pv))

        # 슬롯으로 바닥재 전환
        page.click('[data-act="slot-select"][data-slot="floor"]')
        page.wait_for_timeout(350)
        page.click('.item-card[data-act="room-place"][data-id="fl_sand"]')
        page.wait_for_timeout(500)
        floor_now = page.evaluate("() => ({fl: ND.App.getState().inventory.room.floor, sand: /_sandG\\)/.test(document.querySelector('.room-stage svg').outerHTML)})")
        if floor_now['fl'] == 'fl_sand' and floor_now['sand']:
            ok('바닥재를 모래 바닥으로 바꾸면 방 SVG에 모래 그라데이션 반영')
        else:
            bad('바닥재 전환 이상: %s' % floor_now)

        # ── 5. 상점 미리보기 카드
        mark('5. 상점 미리보기 카드')
        page.evaluate(SEED, {})
        page.wait_for_timeout(280)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(380)
        page.click('[data-act="shop-open"]')
        page.wait_for_timeout(500)
        page.evaluate("""() => { ND.App.ui.shopGroup='room'; ND.App.ui.shopCat='furniture'; ND.App.ui.shopOwn='all'; ND.App.ui.shopNewOnly=false; ND.App.actions['shop-cat']({getAttribute:()=> 'furniture'}); }""")
        page.wait_for_timeout(450)
        shop = page.evaluate("""() => {
          const items = Array.from(document.querySelectorAll('.shop-item'));
          const arts = items.map(it => it.querySelector('.shop-item__art svg'));
          const bg = items.length ? getComputedStyle(items[0].querySelector('.shop-item__art')).backgroundImage : '';
          return {items: items.length, svgs: arts.filter(Boolean).length,
                  pastel: arts.filter(s => s && /_pvbg\\)/.test(s.outerHTML)).length,
                  inks: arts.filter(s => s && s.outerHTML.indexOf('stroke="#7A5540"') >= 0).length,
                  bg: bg};
        }""")
        if shop['items'] >= 10 and shop['svgs'] == shop['items'] and shop['pastel'] == shop['items'] and shop['inks'] == shop['items']:
            ok('상점 가구 카드 %d개 모두 파스텔 배경판 + 외곽선 미리보기' % shop['items'])
        else:
            bad('상점 가구 미리보기 이상: %s' % shop)
        if 'linear-gradient' in shop['bg'] and ('255, 248, 241' in shop['bg'] or 'rgb(255, 248, 241)' in shop['bg']):
            ok('상점 미리보기 카드 배경도 파스텔 그라데이션')
        else:
            bad('상점 카드 배경 이상: %s' % shop['bg'])
        shot(page, 'v151-shop-furniture')
        page.click('.modal [data-act="modal-close"]')
        page.wait_for_timeout(250)

        prev = page.evaluate(ALL_PREVIEWS_CHECK)
        if not prev['bad']:
            ok('방 아이템 미리보기 %d종(가구·벽지·바닥·배경·세트) url 참조 누락 0' % prev['total'])
        else:
            bad('미리보기 참조 누락: %s' % prev['bad'][:5])
        if prev['bedPastelBg'] and prev['bedFshadow'] and prev['bedInk']:
            ok('가구 미리보기: 파스텔 배경판·접촉 그림자·외곽선 적용')
        else:
            bad('가구 미리보기 마커 부족: %s' % prev)
        if prev['setHasDefs'] and prev['setHasFshadow']:
            ok('방 세트 미리보기 카드도 같은 파스텔 톤 (테마 벽 defs·그림자)')
        else:
            bad('방 세트 미리보기 마커 부족 (테마 벽·그림자)')

        # ── 6. 가구 터치 · 쓰다듬기 · 말풍선
        mark('6. 가구 터치·말풍선')
        page.evaluate(SEED, {'xp': 0, 'room': {'light': 'fd_light_basic', 'decorA': 'fd_decor_plant', 'bed': 'fd_bed_basic',
                                               'desk': 'fd_desk_basic', 'chair': 'fd_chair_basic', 'decorB': 'fd_decor_bear'}})
        page.wait_for_timeout(280)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(450)
        slots = page.evaluate("""() => Array.from(document.querySelectorAll('.furni-hit')).map(x => ({
          slot: x.getAttribute('data-slot'), role: x.getAttribute('role'), tab: x.getAttribute('tabindex'),
          label: x.getAttribute('aria-label') || ''}))""")
        if len(slots) == 6 and all(s['role'] == 'button' and s['tab'] == '0' and s['label'] for s in slots):
            ok('가구 터치 영역 6개 (role=button · tabindex=0 · aria-label)')
        else:
            bad('가구 터치 접근성 이상: %s' % slots)

        # 침대 터치 영역의 왼쪽 위(다른 가구·캐릭터 영역과 겹치지 않는 곳)를 실제 좌표로 클릭
        bbox = page.locator('.furni-hit[data-slot="bed"] .furni-hit__area').bounding_box()
        page.mouse.click(bbox['x'] + bbox['width'] * 0.25, bbox['y'] + bbox['height'] * 0.2)
        page.wait_for_timeout(380)
        bed = page.evaluate("""() => {
          const s = ND.App.getState(); const t = ND.Logic.todayKey();
          const b = document.querySelector('.room-bubble');
          return {xp: s.progress.xp, ledger: !!(s.ledger['pat:' + t] && s.ledger['pat:' + t].kind === 'pat'),
                  bubble: b.textContent, cheer: b.classList.contains('is-cheer'),
                  inPool: ND.PAT_LINES.bed.indexOf(b.textContent) >= 0,
                  hearts: document.querySelectorAll('.pat-heart').length,
                  pose: (document.querySelector('.room-stage .nd-char') || {}).className.baseVal || '',
                  hint: document.querySelectorAll('.pat-hint--room').length};
        }""")
        if bed['inPool'] and bed['cheer'] and bed['hearts'] >= 4 and bed['xp'] == 5 and bed['ledger']:
            ok('침대 터치 → 가구 대사 + 하트 %d개 + 첫 보너스 +5 XP' % bed['hearts'])
        else:
            bad('침대 터치 반응 이상: %s' % bed)
        if 'pose-celebrate' in bed['pose'] and bed['hint'] == 0:
            ok('가구 터치 → 축하 자세 + 안내 배지 사라짐')
        else:
            bad('가구 터치 연출 이상: pose=%s hint=%s' % (bed['pose'], bed['hint']))

        # 그림자/질감 레이어가 클릭을 가로채지 않는지: .furni-hit__area 직접 클릭 (force 없음)
        page.click('.furni-hit[data-slot="desk"] .furni-hit__area')
        page.wait_for_timeout(350)
        desk = page.evaluate("""() => {
          const s = ND.App.getState(); const b = document.querySelector('.room-bubble');
          return {bubble: b.textContent, inPool: ND.PAT_LINES.desk.indexOf(b.textContent) >= 0,
                  xp: s.progress.xp, hearts: document.querySelectorAll('.pat-heart').length};
        }""")
        if desk['inPool'] and desk['xp'] == 5 and desk['hearts'] >= 4:
            ok('책상 터치 영역 클릭이 질감·빛 레이어에 막히지 않고 반응 (+5 XP 유지)')
        else:
            bad('책상 터치 이상: %s' % desk)

        for slot in ['light', 'chair', 'decorA', 'decorB']:
            page.click('.furni-hit[data-slot="%s"] .furni-hit__area' % slot)
            page.wait_for_timeout(280)
            r = page.evaluate("""(slot) => {
              const b = document.querySelector('.room-bubble');
              return {ok: ND.PAT_LINES[slot].indexOf(b.textContent) >= 0, text: b.textContent};
            }""", slot)
            if r['ok']:
                ok('%s 가구 터치 → 전용 대사 "%s"' % (slot, r['text'][:16]))
            else:
                bad('%s 가구 대사 이상: %s' % (slot, r['text']))

        page.click('.nav-item[data-tab="home"]')
        page.wait_for_timeout(260)
        page.click('.hero__stage')
        page.wait_for_timeout(400)
        pat = page.evaluate("""() => {
          const g = document.querySelector('.hero__stage .nd-char');
          return {pose: g ? g.getAttribute('class') : '', hearts: document.querySelectorAll('.pat-heart').length,
                  cheer: !!document.querySelector('.hero__bubble.is-cheer')};
        }""")
        if 'pose-greet' in pat['pose'] and pat['hearts'] > 0 and pat['cheer']:
            ok('홈 히어로 쓰다듬기 반응 유지 (인사 포즈·하트·말풍선)')
        else:
            bad('홈 쓰다듬기 이상: %s' % pat)

        # ── 7. 픽셀 렌더 확인
        mark('7. 픽셀 렌더')
        page.evaluate(SEED, {})
        page.wait_for_timeout(280)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(450)
        stage_path = os.path.join(OUT, 'v151-stage-crop.png')
        page.query_selector('.room-stage').screenshot(path=stage_path)
        from PIL import Image
        im = Image.open(stage_path).convert('RGB')
        px = list(im.getdata())
        uniq = len(set(px))
        ink_hit = sum(1 for (r0, g0, b0) in px if abs(r0 - 142) < 26 and abs(g0 - 106) < 26 and abs(b0 - 84) < 26)
        if uniq > 1500:
            ok('방 화면이 단색이 아닌 파스텔 일러스트로 렌더 (색 %d종)' % uniq)
        else:
            bad('방 화면 색이 너무 단조롭습니다 (색 %d종)' % uniq)
        if ink_hit > 800:
            ok('방 화면에 따뜻한 갈색 외곽선 픽셀 존재 (%d픽셀)' % ink_hit)
        else:
            bad('외곽선 픽셀이 부족합니다 (%d픽셀)' % ink_hit)
        char_box = page.evaluate("""() => {
          const img = document.querySelector('.room-stage .char-art');
          if (!img) return null;
          const r = img.getBoundingClientRect();
          return {x: r.x + r.width * 0.2, y: r.y + r.height * 0.2, width: r.width * 0.6, height: r.height * 0.6};
        }""")
        if char_box:
            cp = os.path.join(OUT, 'v151-char-crop.png')
            page.screenshot(path=cp, clip=char_box)
            cim = Image.open(cp).convert('RGB')
            cuniq = len(set(cim.getdata()))
            if cuniq > 300:  # 1.7.0: 방 중앙 러그 위로 작아진 픽셀 캐릭터(제한 팔레트) 기준
                ok('캐릭터 일러스트 픽셀 정상 (색 %d종)' % cuniq)
            else:
                bad('캐릭터 영역 색 부족 (%d종)' % cuniq)
        else:
            bad('캐릭터 이미지 영역을 찾지 못했습니다')

        # ── 8. 레이아웃
        mark('8. 레이아웃')
        for (w, h) in [(390, 844), (320, 568)]:
            page.set_viewport_size({'width': w, 'height': h})
            page.evaluate(SEED, {})
            page.wait_for_timeout(320)
            over_home = page.evaluate(CLIP_CHECK)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(360)
            over_room = page.evaluate(CLIP_CHECK)
            page.click('[data-act="shop-open"]')
            page.wait_for_timeout(420)
            over_shop = page.evaluate(CLIP_CHECK)
            shot(page, 'v151-%dx%d-shop' % (w, h))
            page.click('.modal [data-act="modal-close"]')
            page.wait_for_timeout(180)
            shot(page, 'v151-%dx%d-room' % (w, h))
            bad_ = [o for o in (over_home['over'] + over_room['over'] + over_shop['over'])]
            if (over_home['sw'] <= over_home['cw'] + 1 and over_room['sw'] <= over_room['cw'] + 1
                    and over_shop['sw'] <= over_shop['cw'] + 1 and not bad_):
                ok('%d×%d 넘침 0 (홈·방·상점)' % (w, h))
            else:
                bad('%d×%d 넘침: %s / %s / %s' % (w, h, bad_, over_home, over_shop))

        page.set_viewport_size({'width': 390, 'height': 844})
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
    print('1.11.0 환경 기준 1.5.1 신규 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
