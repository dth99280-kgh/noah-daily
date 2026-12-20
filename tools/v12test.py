#!/usr/bin/env python3
"""NOAH Daily 1.2.0 신규 검증: 공유 카드 · 상점/꾸미기 필터 · 방 세트 미리보기 · 레이아웃."""
import os, re, sys, json, base64, struct, threading, http.server, socketserver, functools
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v12test')
os.makedirs(OUT, exist_ok=True)
issues, checks, warns = [], [], []
step = {'name': 'boot'}

SEED = """() => {
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname:'기헌', characterId:'cat', characterName:'나비'};
  const t = ND.Logic.todayKey();
  function task(title, cat, done, pri, time){
    st.tasks.push({id:'t_'+title, title:title, date:t, time:time||null, priority:pri||'normal', category:cat,
      memo:'', done:!!done, doneAt: done?t+'T09:00:00.000Z':null, notify:false,
      createdAt:t+'T08:00:00.000Z', updatedAt:t+'T09:00:00.000Z', repeat:null, seriesId:null, isSeries:false});
  }
  task('아침 스트레칭','health',true,'normal','07:00');
  task('보고서 초안','work',true,'important','10:00');
  task('동네 한 바퀴','health',false,'normal','18:30');
  task('장보기 정리','home',false,'normal','');
  ND.Logic.saveHabit(st,{title:'물 2L 마시기',days:[0,1,2,3,4,5,6],category:'health'});
  ND.Logic.saveHabit(st,{title:'책 10쪽 읽기',days:[0,1,2,3,4,5,6],category:'self'});
  st.habitLog[ND.Logic.habitKey(st.habits[0].id, t)] = {done:true, doneAt:t+'T08:00:00.000Z'};
  ND.Logic.setMood(st,t,4); ND.Logic.setNote(st,t,'오늘은 산책을 했다. 바람이 좋았다.');
  st.progress.xp = 860; st.progress.points = 520; st.progress.lifetimePoints = 700;
  ['ht_crown','tp_knit','fd_bed_cloud','fd_decor_bear','wp_dots','fl_grass','bg_night','theme_mint','theme_starnight','bg_blossom','wp_petal','fd_decor_petal','fd_bed_cloud'].forEach(id=>{ if(st.inventory.owned.indexOf(id)<0) st.inventory.owned.push(id); });
  ['bg_blossom','wp_petal','fl_grass','fd_decor_petal'].forEach(id=>{ if(st.inventory.owned.indexOf(id)<0) st.inventory.owned.push(id); });
  ND.Logic.saveGoal(st,{title:'체력 키우고 건강하게 보내기',category:'health',dueDate:'2027-12-31',habitIds:[st.habits[0].id],linkCategory:true,progressMode:'auto',manual:0});
  ND.Logic.saveGoal(st,{title:'새로운 자격증 따기',category:'self',dueDate:'2027-06-30',habitIds:[],linkCategory:true,progressMode:'manual',manual:35});
  ND.Storage.save(st); ND.App.setState(st);
}"""


def ok(m):
    checks.append(m)
    print('  ✓', m)


def bad(m):
    issues.append(m)
    print('  ✗', m)


def warn(m):
    warns.append(m)
    print('  ! ', m)


def mark(name):
    step['name'] = name


def png_size(raw):
    if raw[:8] != b'\x89PNG\r\n\x1a\n':
        return None
    return struct.unpack('>II', raw[16:24])


def main():
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT))
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-dev-shm-usage', '--mute-audio'])
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        errs = []
        page.on('pageerror', lambda e: errs.append('[%s] pageerror: %s' % (step['name'], e)))
        page.on('console', lambda m: errs.append('[%s] %s' % (step['name'], m.text)) if m.type == 'error' else None)
        page.goto(base + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(400)
        page.evaluate(SEED)
        page.wait_for_timeout(400)

        # ── 1. 버전
        mark('1. 버전')
        ver = page.evaluate("() => ND.APP.version")
        if re.match(r'^1\.(?:[2-9]|1[0-9]|2[0-9])\.\d+$', ver):
            ok('앱 버전 %s (1.2.0 이후 유지)' % ver)
        else:
            bad('버전 표시 이상: %s' % ver)

        # ── 2. 공유 카드 수치
        mark('2. 공유 카드 수치')
        st = page.evaluate("""() => {
          const s = ND.App.getState();
          const c = ND.ShareCard.stats(s);
          return {done:c.done, total:c.total, habitsDone:c.habitsDone, habitsTotal:c.habitsTotal,
                  mood:c.moodValue, level:c.level, goals:c.goals.length, goalYear:c.goalYear,
                  name:c.characterName, date:c.dateLabel, note:c.note};
        }""")
        if (st['done'], st['total'], st['habitsDone'], st['habitsTotal'], st['mood'], st['goals'], st['goalYear']) == (2, 4, 1, 2, 4, 2, 2027):
            ok('공유 카드 수치 (할 일 2/4 · 습관 1/2 · 기분 좋음 · 목표 2개 · 2027)')
        else:
            bad('공유 카드 수치 이상: %s' % st)
        if st['name'] == '나비' and st['date'].endswith('요일'):
            ok('공유 카드 캐릭터·날짜 문구 (%s / %s)' % (st['name'], st['date']))
        else:
            bad('공유 카드 캐릭터·날짜 이상: %s' % st)

        # ── 3. PNG 생성 (1080×1440)
        mark('3. PNG 생성 (1080×1440)')
        info = page.evaluate("""async () => {
          const i = await ND.ShareCard.png(ND.App.getState());
          return {w:i.width, h:i.height, bytes:i.bytes, dataUrl:i.dataUrl.slice(0, 40), len:i.dataUrl.length,
                  file:ND.ShareCard.fileName(ND.App.getState())};
        }""")
        full = page.evaluate("""async () => (await ND.ShareCard.png(ND.App.getState())).dataUrl""")
        raw = base64.b64decode(full.split(',')[1])
        size = png_size(raw)
        if size == (1080, 1440) and len(raw) > 100000:
            ok('PNG 1080×1440 · %dKB' % (len(raw) // 1024))
            open(os.path.join(OUT, 'share.png'), 'wb').write(raw)
        else:
            bad('PNG 크기/용량 이상: %s %d bytes' % (size, len(raw)))
        if info['file'].startswith('noah-daily-') and info['file'].endswith('.png'):
            ok('파일 이름 규칙 (%s)' % info['file'])
        else:
            bad('파일 이름 이상: %s' % info['file'])

        # ── 4. 세 테마·캐릭터에서도 생성
        mark('4. 세 테마·캐릭터에서도 생성')
        variants = [('starnight', 'fox', '여울'), ('christmas', 'bear', '곰돌'), ('sea', 'dog', '콩이')]
        made = 0
        for accent, char, name in variants:
            d = page.evaluate("""async ({accent, char, name}) => {
              const s = ND.App.getState(); s.settings.accent = accent;
              s.profile.characterId = char; s.profile.characterName = name;
              ND.Storage.save(s); ND.App.render();
              const i = await ND.ShareCard.png(s);
              return i.dataUrl;
            }""", {'accent': accent, 'char': char, 'name': name})
            r = base64.b64decode(d.split(',')[1])
            if png_size(r) == (1080, 1440):
                made += 1
                open(os.path.join(OUT, 'share-%s.png' % accent), 'wb').write(r)
        page.evaluate("""() => { const s=ND.App.getState(); s.settings.accent='peach';
            s.profile.characterId='cat'; s.profile.characterName='나비'; ND.Storage.save(s); ND.App.setState(s); }""")
        page.wait_for_timeout(250)
        if made == 3:
            ok('테마·캐릭터 3종에서도 1080×1440 생성')
        else:
            bad('테마별 생성 실패: %d/3' % made)

        # ── 5. 빈 상태 카드
        mark('5. 빈 상태 카드')
        empty = page.evaluate("""async () => {
          const s = ND.createState(); s.onboarded = true;
          s.profile = {nickname:'', characterId:'rabbit', characterName:'몽글'};
          return (await ND.ShareCard.png(s)).dataUrl;
        }""")
        er = base64.b64decode(empty.split(',')[1])
        if png_size(er) == (1080, 1440) and len(er) > 60000:
            ok('기록 없는 빈 상태 카드도 생성 (%dKB)' % (len(er) // 1024))
            open(os.path.join(OUT, 'share-empty.png'), 'wb').write(er)
        else:
            bad('빈 상태 카드 실패')

        # ── 6. 미리보기 모달 (홈·기록·통계 진입점)
        mark('6. 미리보기 모달 (홈·기록·통계 진입점)')
        for tab, label in [('home', '홈'), ('records', '기록'), ('stats', '통계')]:
            page.click('.nav-item[data-tab="%s"]' % tab)
            page.wait_for_timeout(350)
            if not page.locator('[data-act="share-open"]').count():
                bad('%s 탭에 공유 진입점 없음' % label)
                continue
            page.click('[data-act="share-open"]')
            page.wait_for_timeout(1200)
            has = page.evaluate("""() => { const i = document.querySelector('.share-preview img');
                return {img: !!i, w: i && i.naturalWidth, h: i && i.naturalHeight,
                        save: !!document.querySelector('[data-act=share-save]'),
                        title: (document.querySelector('.modal__title')||{}).textContent}; }""")
            if has['img'] and has['w'] == 1080 and has['h'] == 1440 and has['save']:
                ok('%s 탭 → 공유 카드 미리보기 1080×1440 + 저장 버튼' % label)
            else:
                bad('%s 탭 공유 미리보기 이상: %s' % (label, has))
            if tab == 'home':
                page.screenshot(path=os.path.join(OUT, 'share-modal.png'))
                # 다운로드
                try:
                    with page.expect_download(timeout=8000) as dl:
                        page.click('[data-act="share-save"]')
                    d = dl.value
                    path = d.path()
                    fsize = os.path.getsize(path) if path else 0
                    with open(path, 'rb') as f:
                        head = f.read(24)
                    sig_ok = head[:8] == b'\x89PNG\r\n\x1a\n'
                    w, h = struct.unpack('>II', head[16:24])
                    if d.suggested_filename.endswith('.png') and fsize > 100000 and sig_ok and (w, h) == (1080, 1440):
                        ok('PNG 저장 동작 (%s · %dKB · %dx%d)' % (d.suggested_filename, fsize // 1024, w, h))
                    else:
                        bad('저장 파일 이상: %s %s %d bytes %dx%d' % (d.suggested_filename, sig_ok, fsize, w, h))
                except Exception as e:
                    bad('PNG 저장 실패: %s' % e)
            page.click('[data-act="modal-close"]')
            page.wait_for_timeout(250)

        # ── 7. 상점 보유/미보유 필터
        mark('7. 상점 보유/미보유 필터')
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(300)
        page.click('[data-act="shop-open"]')
        page.wait_for_timeout(450)
        page.screenshot(path=os.path.join(OUT, 'shop-filters.png'))
        counts = page.evaluate("""() => {
          const s = ND.App.getState();
          const cat = ND.App.ui.shopCat;
          const base = ND.itemsByCat(cat);
          return {cat:cat, total:base.length, owned:base.filter(i=>ND.Logic.owns(s,i.id)).length,
                  unowned:base.filter(i=>!ND.Logic.owns(s,i.id)).length,
                  shown:document.querySelectorAll('.shop-item').length,
                  chips:[...document.querySelectorAll('[data-act=shop-own]')].map(b=>b.textContent.trim())};
        }""")
        if counts['shown'] == counts['total']:
            ok('상점 기본(전체) 표시 %d종 (%s)' % (counts['total'], counts['cat']))
        else:
            bad('상점 기본 표시 수 이상: %s' % counts)
        owned_chip = '보유 중 %d' % counts['owned']
        if any(c.startswith('보유 중') for c in counts['chips']):
            ok('보유 필터 칩 노출 (%s)' % ', '.join(counts['chips']))
        else:
            bad('필터 칩 이상: %s' % counts['chips'])

        page.click('[data-act="shop-own"][data-value="owned"]')
        page.wait_for_timeout(350)
        r = page.evaluate("""() => {
          const s = ND.App.getState();
          const ids = [...document.querySelectorAll('.shop-item')].map(el => el.querySelector('[data-act]') );
          const names = [...document.querySelectorAll('.shop-item__name')].map(n => n.textContent.trim());
          return {names:names, ownedAll: names.every(n => ND.SHOP.some(i => i.name===n && ND.Logic.owns(s, i.id))),
                  count:names.length};
        }""")
        if r['count'] == counts['owned'] and r['ownedAll']:
            ok('보유 중 필터 → 보유 %d종만 표시' % r['count'])
        else:
            bad('보유 필터 결과 이상: %s (기대 %d)' % (r, counts['owned']))

        page.click('[data-act="shop-own"][data-value="unowned"]')
        page.wait_for_timeout(350)
        r2 = page.evaluate("""() => {
          const s = ND.App.getState();
          const names = [...document.querySelectorAll('.shop-item__name')].map(n => n.textContent.trim());
          return {count:names.length, unownedAll: names.every(n => ND.SHOP.some(i => i.name===n && !ND.Logic.owns(s, i.id)))};
        }""")
        if r2['count'] == counts['unowned'] and r2['unownedAll']:
            ok('미보유 필터 → 미보유 %d종만 표시' % r2['count'])
        else:
            bad('미보유 필터 결과 이상: %s (기대 %d)' % (r2, counts['unowned']))

        # 보유 0종 카테고리 빈 상태 (옷장 카테고리 중 보유 0)
        empty_cat = page.evaluate("""() => {
          const s = ND.App.getState();
          const cats = ND.SHOP_CATS.map(c=>c.id);
          for (const c of cats) { const base = ND.itemsByCat(c);
            if (base.length && base.every(i => !ND.Logic.owns(s,i.id))) return c; }
          return null;
        }""")
        if empty_cat:
            page.evaluate("""(cat) => {
              const g = ND.SHOP_GROUPS.find(g => g.cats.indexOf(cat) >= 0);
              ND.App.ui.shopGroup = g.id; ND.App.ui.shopCat = cat; ND.App.ui.shopOwn='owned';
              ND.App.ui.shopNewOnly=false; ND.App.actions['shop-cat']({getAttribute:()=>cat});
            }""", empty_cat)
            page.wait_for_timeout(350)
            e = page.evaluate("() => ({empty: !!document.querySelector('.empty'), items: document.querySelectorAll('.shop-item').length})")
            if e['empty'] and e['items'] == 0:
                ok('보유 0종 + 보유 필터 → 빈 상태 안내 (%s)' % empty_cat)
            else:
                bad('빈 상태 미표시: %s' % e)
        page.evaluate("() => { ND.App.ui.shopOwn='all'; ND.App.ui.shopCat='hat'; ND.App.ui.shopGroup='wear'; ND.App.actions['shop-cat']({getAttribute:()=>'hat'}); }")
        page.wait_for_timeout(300)
        page.click('[data-act="modal-close"]')
        page.wait_for_timeout(250)

        # ── 8. 방 테마 세트: 미리보기·적용
        mark('8. 방 테마 세트: 미리보기·적용')
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(400)
        cards = page.evaluate("""() => ({
          sets: document.querySelectorAll('.set-card').length,
          previews: document.querySelectorAll('[data-act=room-preview]').length,
          applies: document.querySelectorAll('.set-card [data-act=room-set]').length,
          grid: !!document.querySelector('.set-grid')})""")
        if cards['sets'] == 6 and cards['previews'] == 6 and cards['applies'] >= 6 and cards['grid']:
            ok('방 세트 그리드 6종 · 카드마다 미리보기/적용 버튼')
        else:
            bad('방 세트 카드 구성 이상: %s' % cards)

        before = page.evaluate("() => JSON.stringify(ND.App.getState().inventory.room)")
        page.click('[data-act="room-preview"][data-id="autumn"]')
        page.wait_for_timeout(500)
        prev = page.evaluate("""() => ({
          banner: !!document.querySelector('.preview-banner'),
          tag: !!document.querySelector('.room-stage__preview-tag'),
          room: JSON.stringify(ND.App.getState().inventory.room),
          roomSet: ND.App.getState().inventory.roomSet,
          bannerText: (document.querySelector('.preview-banner')||{}).innerText || ''})""")
        if prev['banner'] and prev['tag'] and prev['room'] == before:
            ok('가을 단풍 미리보기 표시 · 저장값은 그대로')
        else:
            bad('미리보기 이상: %s' % prev)
        if '4개 부족' in prev['bannerText'] or '부족' in prev['bannerText']:
            ok('미리보기 배너에 부족 아이템 안내')
        else:
            bad('부족 안내 없음: %s' % prev['bannerText'][:80])
        page.screenshot(path=os.path.join(OUT, 'set-preview.png'))

        # 부족한 세트 적용 → 미적용 + 안내
        page.click('.preview-banner [data-act="room-set"]') if page.locator('.preview-banner [data-act="room-set"]').count() else None
        page.wait_for_timeout(200)
        page.click('[data-act="room-set"][data-id="autumn"]')
        page.wait_for_timeout(500)
        after_missing = page.evaluate("""() => ({room: JSON.stringify(ND.App.getState().inventory.room),
            roomSet: ND.App.getState().inventory.roomSet,
            toasts: [...document.querySelectorAll('.toast__text')].map(t=>t.textContent).join(' | ')})""")
        if after_missing['room'] == before and not after_missing['roomSet']:
            ok('미보유 세트 적용 시도 → 방은 그대로, 부족 안내')
        else:
            bad('미보유 세트가 적용됨: %s' % after_missing)

        # 부족한 아이템 보기 → 상점 미보유 필터
        page.click('[data-act="set-shop"]')
        page.wait_for_timeout(500)
        shop = page.evaluate("""() => ({open: !!document.querySelector('.shop-grid'),
            own: ND.App.ui.shopOwn, cat: ND.App.ui.shopCat,
            count: document.querySelectorAll('.shop-item').length})""")
        if shop['open'] and shop['own'] == 'unowned' and shop['count'] > 0:
            ok('부족 아이템 보기 → 상점 미보유 %d종(%s)' % (shop['count'], shop['cat']))
        else:
            bad('부족 아이템 상점 연결 이상: %s' % shop)
        page.click('[data-act="modal-close"]')
        page.wait_for_timeout(300)

        # 보유 완료 세트 적용
        page.click('[data-act="room-preview-close"]') if page.locator('[data-act="room-preview-close"]').count() else None
        page.wait_for_timeout(200)
        page.click('[data-act="room-set"][data-id="spring"]')
        page.wait_for_timeout(600)
        applied = page.evaluate("""() => ({set: ND.App.getState().inventory.roomSet,
            bg: ND.App.getState().inventory.room.background,
            preview: ND.App.ui.setPreview,
            active: !!document.querySelector('.set-card.is-active')})""")
        if applied['set'] == 'spring' and applied['bg'] == 'bg_blossom' and not applied['preview'] and applied['active']:
            ok('보유 완료 세트 → 바로 적용 (봄 벚꽃)')
        else:
            bad('세트 적용 이상: %s' % applied)
        page.screenshot(path=os.path.join(OUT, 'set-applied.png'))

        # ── 9. 방 아이템 배치 (중복 액션 키 회귀)
        mark('9. 방 아이템 배치 (중복 액션 키 회귀)')
        page.evaluate("() => { const s=ND.App.getState(); ['fd_desk_sky','fd_light_star'].forEach(id=>{ if(s.inventory.owned.indexOf(id)<0) s.inventory.owned.push(id); }); ND.Storage.save(s); ND.App.render(); }")
        page.wait_for_timeout(300)
        page.click('[data-act="slot-select"][data-slot="desk"]')
        page.wait_for_timeout(350)
        has_desk = page.locator('[data-act="room-place"][data-id="fd_desk_sky"]').count()
        if has_desk:
            page.click('[data-act="room-place"][data-id="fd_desk_sky"]')
            page.wait_for_timeout(400)
            desk = page.evaluate("() => ND.App.getState().inventory.room.desk")
            if desk == 'fd_desk_sky':
                ok('방 꾸미기 패널에서 아이템 배치 (책상 → 하늘 책상)')
            else:
                bad('방 아이템 배치 실패: %s' % desk)
        else:
            bad('방 아이템 배치 버튼 없음 (room-place)')

        # 상점에서 '놓기'
        page.click('[data-act="shop-open"]')
        page.wait_for_timeout(400)
        page.evaluate("""() => { ND.App.ui.shopGroup='room'; ND.App.ui.shopCat='furniture'; ND.App.ui.shopOwn='owned'; ND.App.ui.shopNewOnly=false; ND.App.actions['shop-cat']({getAttribute:()=>'furniture'}); }""")
        page.wait_for_timeout(400)
        place = page.locator('[data-act="room-place"][data-id="fd_bed_cloud"]')
        if place.count():
            place.first.click()
            page.wait_for_timeout(400)
            bed = page.evaluate("() => ND.App.getState().inventory.room.bed")
            if bed == 'fd_bed_cloud':
                ok('상점에서 바로 방에 놓기 (구름 침대)')
            else:
                bad('상점 놓기 실패: %s' % bed)
        else:
            bad('상점 놓기 버튼 없음')
        page.click('[data-act="modal-close"]')
        page.wait_for_timeout(250)

        # ── 10. 방 슬롯 보유/전체 필터
        mark('10. 방 슬롯 보유/전체 필터')
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(350)
        page.click('[data-act="slot-select"][data-slot="bed"]')
        page.wait_for_timeout(300)
        own_view = page.evaluate("() => ({cards: document.querySelectorAll('.item-card').length, locked: document.querySelectorAll('.item-card.is-locked').length, chips: [...document.querySelectorAll('[data-act=room-own]')].map(b=>b.textContent.trim())})")
        page.click('[data-act="room-own"][data-value="all"]')
        page.wait_for_timeout(400)
        all_view = page.evaluate("() => ({cards: document.querySelectorAll('.item-card').length, locked: document.querySelectorAll('.item-card.is-locked').length})")
        if own_view['locked'] == 0 and all_view['locked'] > 0 and all_view['cards'] > own_view['cards']:
            ok('방 아이템 필터 (보유 %d → 전체 %d, 미보유 %d종 잠금 표시)' % (own_view['cards'], all_view['cards'], all_view['locked']))
        else:
            bad('방 아이템 필터 이상: %s / %s' % (own_view, all_view))
        if page.locator('[data-act="item-shop"]').count():
            page.click('[data-act="item-shop"] >> nth=0')
            page.wait_for_timeout(450)
            link = page.evaluate("() => ({shop: !!document.querySelector('.shop-grid'), own: ND.App.ui.shopOwn})")
            if link['shop'] and link['own'] == 'unowned':
                ok('잠긴 아이템 → 상점 미보유 목록으로 이동')
            else:
                bad('잠긴 아이템 → 상점 연결 실패: %s' % link)
            page.click('[data-act="modal-close"]')
            page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(OUT, 'room-filters.png'))

        # ── 11. 테마 그리드 원클릭 적용
        mark('11. 테마 그리드 원클릭 적용')
        page.evaluate("() => { const s=ND.App.getState(); s.settings.accent='peach'; s.inventory.owned.push('theme_mint'); ND.Storage.save(s); ND.App.setState(s); }")
        page.wait_for_timeout(350)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(400)
        tg = page.evaluate("""() => ({cards: document.querySelectorAll('.theme-card').length,
            locked: document.querySelectorAll('.theme-card.is-locked').length,
            active: document.querySelectorAll('.theme-card.is-active').length})""")
        if tg['cards'] == 10 and tg['locked'] > 0 and tg['active'] == 1:
            ok('앱 테마 10종 그리드 (사용 중 1 · 잠금 %d)' % tg['locked'])
        else:
            bad('테마 그리드 이상: %s' % tg)
        page.click('[data-act="theme-set"][data-id="theme_mint"]')
        page.wait_for_timeout(500)
        accent = page.evaluate("() => document.documentElement.getAttribute('data-accent')")
        if accent == 'mint':
            ok('테마 카드 한 번 눌러 바로 적용 (민트 브리즈)')
        else:
            bad('테마 원클릭 적용 실패: %s' % accent)
        page.click('[data-act="theme-shop"] >> nth=0')
        page.wait_for_timeout(450)
        ts = page.evaluate("() => ({shop: !!document.querySelector('.shop-grid'), group: ND.App.ui.shopGroup, own: ND.App.ui.shopOwn})")
        if ts['shop'] and ts['group'] == 'theme' and ts['own'] == 'unowned':
            ok('잠긴 테마 → 상점 테마 미보유 목록')
        else:
            bad('테마 → 상점 연결 실패: %s' % ts)
        page.click('[data-act="modal-close"]')
        page.wait_for_timeout(250)
        page.evaluate("() => { const s=ND.App.getState(); s.settings.accent='peach'; ND.Storage.save(s); ND.App.setState(s); }")
        page.wait_for_timeout(250)

        # ── 12. 레이아웃: 5개 탭 × 320/390
        mark('12. 레이아웃: 5개 탭 × 320/390')
        for w, h in [(390, 844), (320, 568)]:
            page.set_viewport_size({'width': w, 'height': h})
            page.wait_for_timeout(300)
            for tab in ['home', 'calendar', 'character', 'records', 'stats']:
                page.click('.nav-item[data-tab="%s"]' % tab)
                page.wait_for_timeout(300)
                r = page.evaluate("""() => {
                  const vw = window.innerWidth;
                  const out = {sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, clip: []};
                  function scroller(el) {
                    let q = el.parentElement;
                    while (q) {
                      const qcs = getComputedStyle(q);
                      if ((qcs.overflowX === 'auto' || qcs.overflowX === 'scroll') && q.getBoundingClientRect().width <= vw + 1) return q;
                      if (q === document.body) break;
                      q = q.parentElement;
                    }
                    return null;
                  }
                  ['BUTTON','A','INPUT','SELECT'].forEach(tag => {
                    document.querySelectorAll('#screen ' + tag).forEach(el => {
                      const rect = el.getBoundingClientRect();
                      if (rect.width < 2 || rect.height < 2) return;
                      const cs = getComputedStyle(el);
                      if (cs.visibility === 'hidden' || cs.display === 'none') return;
                      if (rect.right > vw + 1 && !scroller(el)) out.clip.push('over:' + (el.className||tag));
                      let p = el.parentElement;
                      while (p && p !== document.body) {
                        const pcs = getComputedStyle(p);
                        if ((pcs.overflowX === 'hidden' || pcs.overflow === 'hidden') && pcs.overflowY !== 'auto' && pcs.overflowY !== 'scroll') {
                          const pr = p.getBoundingClientRect();
                          if (pr.width > 0 && (rect.left < pr.left - 1 || rect.right > pr.right + 1)) out.clip.push('clip:' + (el.className||tag));
                          break;
                        }
                        p = p.parentElement;
                      }
                    });
                  });
                  return out;
                }""")
                if r['sw'] <= r['cw'] + 1 and not r['clip']:
                    pass
                else:
                    bad('%dx%d %s 탭 넘침/잘림: %s' % (w, h, tab, r))
            ok('%dx%d 5개 탭 가로 넘침·버튼 잘림 없음' % (w, h))
        page.set_viewport_size({'width': 390, 'height': 844})
        page.wait_for_timeout(300)

        # ── 13. 콘솔 오류
        mark('13. 콘솔 오류')
        audio_noise = [e for e in errs if 'AudioContext encountered an error' in e]
        real = [e for e in errs if e not in audio_noise]
        if audio_noise:
            warn('헤드리스 오디오 장치 없음으로 생긴 AudioContext 경고 %d건 (앱 오류 아님, 실기기 미검증 항목)' % len(audio_noise))
        if real:
            for e in real[:8]:
                bad(e)
        else:
            ok('콘솔/페이지 오류 없음 (앱 오류 %d건)' % len(real))
        page.screenshot(path=os.path.join(OUT, 'final.png'))
        b.close()
    httpd.shutdown()

    print('\n' + '=' * 60)
    for w in warns:
        print('  ! ', w)
    if issues:
        print('실패 %d건' % len(issues))
        for i in issues:
            print(' -', i)
        sys.exit(1)
    print('1.2.0 신규 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
