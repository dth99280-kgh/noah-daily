#!/usr/bin/env python3
"""NOAH Daily 1.11.0 신규 검증: 내 방 프리셋 · 내 코디 프리셋 (각 최대 3개 저장·불러오기).

확인 항목
  · 정적: 버전 1.11.0 · 서비스워커 캐시 noah-daily-v1.35.0-1 · PRESET_LIMIT 3 ·
    data.js(createState roomPresets/outfitPresets·슬롯 상수) · logic.js(저장·적용·삭제·활성·미보유) ·
    storage.js(검증·마이그레이션·백업 요약) · characters.js(roomPreviewFrom·roomPresetPreview) ·
    app.js(내 방 프리셋/내 코디 프리셋 섹션·폼·액션) · css(preset-*) · docs/v1.11.0.md · README ·
    dist 1.11.0 (data URI 93 · 3,000KB 미만 · 프리셋 코드 포함)
  · 로직: 빈 이름 기본값('내 방 N'·'내 코디 N') · 최대 3개 제한 · 같은 이름/id 덮어쓰기 ·
    9슬롯(방)·4슬롯(코디) 스냅샷 · 적용 즉시 반영(roomSet 해제·roomsChanged) · 빈 슬롯 비우기 ·
    미보유 아이템 건너뛰기 + missing 보고 · 삭제 · 지금 상태와 같은지(active) ·
    구버전 세이브 자동 마이그레이션 · 잘못된 백업 방어(배열 아님·객체 아님·ID 오류·슬롯 불일치·최대 3개 초과·긴 이름) ·
    JSON 내보내기/가져오기 왕복(미보유 아이템이 섞인 프리셋 유지 포함)
  · 화면(390×844): 내 방 프리셋 저장(이름·빈 이름·Enter)·카드 썸네일(방 9슬롯 + 현재 캐릭터) ·
    3개 제한 토스트 · 같은 이름 덮어쓰기 · 원탭 적용(방 무대 즉시 반영·메타 '지금 이 방') ·
    삭제 확인(취소/확인) · 미보유 방어(1개 미보유 → 빼고 적용 토스트) · 새로고침 후 유지 ·
    내 코디 프리셋 저장·미리보기(현재 캐릭터+옷 4부위)·벗기/입기 후 적용(캐릭터 유지·4부위 교체) ·
    빈 슬롯(벗은 상태) 저장·적용 · 3개 제한 · 덮어쓰기 · 미보유 방어 · 삭제
  · 레이아웃: 390×844 · 320×568 (긴 이름 20자 포함) 넘침 0
  · dist 단일 파일: 프리셋 저장·미리보기(data URI 로드)·적용 · 콘솔·페이지·요청 오류 0
"""
import functools
import http.server
import json
import os
import re
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v1100test')
os.makedirs(OUT, exist_ok=True)

ROOM_SLOTS = ['background', 'wallpaper', 'floor', 'light', 'decorA', 'bed', 'desk', 'chair', 'decorB']
OUTFIT_SLOTS = ['hat', 'glasses', 'top', 'accessory']

ROOM_XMAS = {'background': 'bg_xmas', 'wallpaper': 'wp_snow', 'floor': 'fl_snow', 'light': 'fd_light_xmas',
             'decorA': 'fd_decor_wreath', 'bed': 'fd_bed_xmas', 'desk': 'fd_desk_xmas',
             'chair': 'fd_chair_cafe', 'decorB': 'fd_decor_tree'}
ROOM_CAFE = {'background': 'bg_cafe', 'wallpaper': 'wp_cafe', 'floor': 'fl_cafe', 'light': 'fd_light_candle',
             'decorA': 'fd_decor_menuboard', 'bed': 'fd_bed_cloud', 'desk': 'fd_desk_cafe',
             'chair': 'fd_chair_cafe', 'decorB': 'fd_decor_coffee'}
EQ_A = {'hat': 'ht_straw', 'glasses': 'gl_round', 'top': 'tp_knit', 'accessory': 'ac_scarf'}
XMAS_FURN_ARTS = ['lightXmas', 'decorWreath', 'bedXmas', 'deskXmas', 'chairCafe', 'decorTree']
XMAS_EQ_ARTS = ['straw', 'round', 'knit', 'scarf']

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


# ─────────────────────────────────────────────────────────────
# 1. 정적 검사
# ─────────────────────────────────────────────────────────────
def static_checks():
    print('· 1. 버전·코드·문서·dist')
    data = open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8').read()
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    logic = open(os.path.join(ROOT, 'js', 'logic.js'), encoding='utf-8').read()
    storage = open(os.path.join(ROOT, 'js', 'storage.js'), encoding='utf-8').read()
    chars = open(os.path.join(ROOT, 'js', 'characters.js'), encoding='utf-8').read()
    app = open(os.path.join(ROOT, 'js', 'app.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'css', 'style.css'), encoding='utf-8').read()
    dist_path = os.path.join(ROOT, 'dist', 'noah-daily.html')
    dist = open(dist_path, encoding='utf-8').read()

    if "version: '1.35.0'" in data:
        ok('앱 버전 1.35.0')
    else:
        bad('data.js 버전이 1.35.0이 아님')
    m = re.search(r"const VERSION = '([^']+)'", sw)
    if m and m.group(1) == 'noah-daily-v1.35.0-1':
        ok('서비스워커 캐시 noah-daily-v1.35.0-1')
    else:
        bad('서비스워커 캐시 버전 이상: %s' % (m.group(1) if m else '없음'))
    miss_sw = [f for f in ('./js/data.js', './js/storage.js', './js/logic.js', './js/characters.js',
                           './js/app.js', './css/style.css', './index.html') if f not in sw]
    if not miss_sw:
        ok('sw.js 캐시 목록에 앱 셸(data·storage·logic·characters·app·css·index) 유지')
    else:
        bad('sw.js 캐시 목록 누락: %s' % miss_sw)

    need_data = ["ND.PRESET_LIMIT = 3;", "ND.ROOM_PRESET_SLOTS = ['background', 'wallpaper', 'floor', 'light', 'decorA', 'bed', 'desk', 'chair', 'decorB'];",
                 "ND.OUTFIT_SLOTS = ['hat', 'glasses', 'top', 'accessory'];", 'roomPresets: []', 'outfitPresets: []']
    miss = [n for n in need_data if n not in data]
    if not miss:
        ok('data.js: PRESET_LIMIT 3 · ROOM_PRESET_SLOTS 9칸 · OUTFIT_SLOTS 4부위 · createState에 roomPresets/outfitPresets 빈 배열')
    else:
        bad('data.js 프리셋 정의 누락: %s' % miss)

    need_logic = ['saveRoomPreset: function', 'applyRoomPreset: function', 'deleteRoomPreset: function',
                  'saveOutfitPreset: function', 'applyOutfitPreset: function', 'deleteOutfitPreset: function',
                  'roomPresetActive: function', 'outfitPresetActive: function', 'roomPresetMissing: function',
                  'outfitPresetMissing: function', 'presetDefaultName: function', 'roomPresetSnapshot: function',
                  "presetDefaultName('내 방', list)", "presetDefaultName('내 코디', list)",
                  'list.length >= ND.PRESET_LIMIT', "state.inventory.roomSet = null;"]
    miss = [n for n in need_logic if n not in logic]
    if not miss:
        ok('logic.js: 방·코디 프리셋 저장/덮어쓰기/적용/삭제/활성/미보유 + 기본 이름 + 최대 3개 제한')
    else:
        bad('logic.js 프리셋 함수 누락: %s' % miss)

    need_storage = ['Array.isArray(raw.roomPresets)', 'Array.isArray(raw.outfitPresets)',
                    'state.roomPresets.length >= ND.PRESET_LIMIT', 'state.outfitPresets.length >= ND.PRESET_LIMIT',
                    "ND.ROOM_PRESET_SLOTS.forEach", "ND.OUTFIT_SLOTS.forEach", 'ND.ROOM_PRESET_DEFAULTS',
                    '방 프리셋 목록 형식이 맞지 않아 비웠어요', '코디 프리셋 목록 형식이 맞지 않아 비웠어요',
                    'roomPresets: state.roomPresets.length', 'outfitPresets: state.outfitPresets.length']
    miss = [n for n in need_storage if n not in storage]
    if not miss:
        ok('storage.js: roomPresets/outfitPresets 검증·상한(3)·잘못된 ID/슬롯 방어·마이그레이션·백업 요약')
    else:
        bad('storage.js 프리셋 검증 누락: %s' % miss)

    need_chars = ['function roomPreviewFrom(room, cid, equipped)', 'function roomPresetPreview(preset, cid, equipped)',
                  'return roomPreviewFrom(set.items, \'rabbit\');', 'roomPresetPreview: roomPresetPreview']
    miss = [n for n in need_chars if n not in chars]
    if not miss:
        ok('characters.js: 방 미리보기 공용 roomPreviewFrom 위에 roomSetPreview·roomPresetPreview 재사용')
    else:
        bad('characters.js 프리셋 미리보기 누락: %s' % miss)

    need_app = ['function roomPresetSectionHtml()', 'function roomPresetCardHtml(', 'function outfitPresetSectionHtml()',
                'function outfitPresetCardHtml(', "data-form=\"room-preset-save\"", "data-form=\"outfit-preset-save\"",
                'data-field="roomPresetName"', 'data-field="outfitPresetName"',
                "'room-preset-save': function", "'room-preset-apply': function", "'room-preset-delete': function",
                "'outfit-preset-save': function", "'outfit-preset-apply': function", "'outfit-preset-delete': function",
                'A.roomPresetPreview(p, state.profile.characterId, state.inventory.equipped)',
                "A.portraitSvg(state.profile.characterId, { equipped: p.equipped"]
    miss = [n for n in need_app if n not in app]
    if not miss:
        ok('app.js: 내 방/내 코디 프리셋 섹션·이름 입력 폼·저장/적용/삭제 액션·방·초상 미리보기 재사용')
    else:
        bad('app.js 프리셋 UI 코드 누락: %s' % miss)

    need_css = ['.preset-sec', '.preset-save', '.preset-card__art--outfit', '.preset-empty', '@media (max-width: 360px)']
    miss = [n for n in need_css if n not in css]
    if not miss:
        ok('css: 프리셋 섹션·저장 폼·빈 상태·360px 이하 1열 폼 규칙')
    else:
        bad('css 프리셋 스타일 누락: %s' % miss)

    doc = os.path.join(ROOT, 'docs', 'v1.11.0.md')
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    if os.path.exists(doc) and os.path.getsize(doc) > 1500:
        ok('docs/v1.11.0.md 문서 존재 (%.1fKB)' % (os.path.getsize(doc) / 1024))
    else:
        bad('docs/v1.11.0.md 없음/너무 짧음')
    if '1.11.0' in readme and 'docs/v1.11.0.md' in readme:
        ok('README.md 버전 기록·문서 링크에 1.11.0 반영')
    else:
        bad('README.md에 1.11.0 기록/링크 없음')

    if "version: '1.35.0'" in dist:
        ok('dist 단일 파일 1.35.0 (%.1fKB)' % (os.path.getsize(dist_path) / 1024))
    else:
        bad('dist 버전이 1.35.0이 아님')
    embeds = dist.count('data:image/webp;base64,')
    if embeds >= 5 + 9 + 40 + 39:
        ok('dist data URI 이미지 %d개 (캐릭터 5 + 방 9 + 가구 40 + 공용 착용 39 = 93)' % embeds)
    else:
        bad('dist 내장 이미지 부족: %d < 93' % embeds)
    dkb = os.path.getsize(dist_path) / 1024
    if dkb < 3000:
        ok('dist %.1fKB — 1.9.1 858.7KB 대비 +%.0fKB (1.11.0 치비 전면 교체 기준 3,000KB 미만)' % (dkb, dkb - 858.7))
    else:
        bad('dist가 3,000KB를 넘음: %.1fKB' % dkb)
    miss_d = [n for n in ('roomPresetSectionHtml', 'outfitPresetSectionHtml', 'saveRoomPreset', 'applyOutfitPreset',
                          'PRESET_LIMIT', 'roomPresetPreview') if n not in dist]
    if not miss_d:
        ok('dist에 1.11.0 프리셋 코드 내장 (섹션·저장/적용·미리보기·PRESET_LIMIT)')
    else:
        bad('dist 프리셋 코드 누락: %s' % miss_d)


# ─────────────────────────────────────────────────────────────
# 2. 로직 검사 (페이지 안에서 ND.Logic·ND.Storage 직접 호출)
# ─────────────────────────────────────────────────────────────
LOGIC_JS = """() => {
  const out = [];
  const T = (name, cond, info) => out.push({ name: name, pass: !!cond, info: info === undefined ? '' : String(info) });
  const Lg = ND.Logic, ST = ND.Storage;
  const allWearRoom = it => ['hat','top','glasses','accessory','furniture','wallpaper','floor','background'].indexOf(it.cat) >= 0;
  const makeState = () => {
    const s = ND.createState(); s.onboarded = true;
    ND.SHOP.filter(allWearRoom).forEach(it => { if (s.inventory.owned.indexOf(it.id) < 0) s.inventory.owned.push(it.id); });
    return s;
  };
  const ROOM_A = {background:'bg_xmas', wallpaper:'wp_snow', floor:'fl_snow', light:'fd_light_xmas', decorA:'fd_decor_wreath', bed:'fd_bed_xmas', desk:'fd_desk_xmas', chair:'fd_chair_cafe', decorB:'fd_decor_tree'};
  const ROOM_B = {background:'bg_cafe', wallpaper:'wp_cafe', floor:'fl_cafe', light:'fd_light_candle', decorA:'fd_decor_menuboard', bed:'fd_bed_cloud', desk:'fd_desk_cafe', chair:'fd_chair_cafe', decorB:'fd_decor_coffee'};
  const setRoom = (s, r) => Object.keys(r).forEach(k => { s.inventory.room[k] = r[k]; });
  const EQ_A = {hat:'ht_straw', glasses:'gl_round', top:'tp_knit', accessory:'ac_scarf'};
  const EQ_B = {hat:'ht_santa', glasses:'gl_snow', top:'tp_santacoat', accessory:'ac_bell'};
  const setEq = (s, e) => OUTFIT_SLOTS.forEach(k => { s.inventory.equipped[k] = e[k]; });
  const OUTFIT_SLOTS = ND.OUTFIT_SLOTS;
  const ROOM_SLOTS = ND.ROOM_PRESET_SLOTS;
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);

  /* 1. 기본 상태 */
  const s0 = ND.createState();
  T('새 상태: roomPresets [] · outfitPresets [] (빈 배열)',
    Array.isArray(s0.roomPresets) && s0.roomPresets.length === 0 && Array.isArray(s0.outfitPresets) && s0.outfitPresets.length === 0);

  /* 2. 내 방 프리셋 — 빈 이름 기본값 */
  let s = makeState(); setRoom(s, ROOM_A);
  const r1 = Lg.saveRoomPreset(s, '');
  const r2 = Lg.saveRoomPreset(s, '   ');
  const r3 = Lg.saveRoomPreset(s, null);
  T('방 프리셋 빈 이름 → 내 방 1 · 내 방 2 · 내 방 3 (공백·null도 빈 이름)',
    r1.ok && r2.ok && r3.ok && same(s.roomPresets.map(p => p.name), ['내 방 1', '내 방 2', '내 방 3']) && !r1.overwritten,
    s.roomPresets.map(p => p.name).join(','));

  /* 3. 최대 3개 */
  const r4 = Lg.saveRoomPreset(s, '네 번째 방');
  T('방 프리셋 최대 3개 — 4번째는 code=limit 으로 거부, 목록 3개 유지',
    !r4.ok && r4.code === 'limit' && s.roomPresets.length === 3 && /최대 3개/.test(r4.error || ''), r4.error);

  /* 4. 같은 이름 덮어쓰기 */
  setRoom(s, ROOM_B);
  const r5 = Lg.saveRoomPreset(s, '내 방 2');
  T('방 프리셋 같은 이름으로 저장 → 덮어쓰기(개수 3 유지 · 이름 유지 · 새 배치 반영)',
    r5.ok && r5.overwritten && s.roomPresets.length === 3 && s.roomPresets[1].name === '내 방 2'
    && same(s.roomPresets[1].room, ROOM_B), JSON.stringify(s.roomPresets[1].room));

  /* 5. id 덮어쓰기(이름 변경 포함) */
  setRoom(s, ROOM_A);
  const pid0 = s.roomPresets[0].id;
  const r6 = Lg.saveRoomPreset(s, '  리노베이션   방  ', pid0);
  T('방 프리셋 id 지정 덮어쓰기 → 이름 변경·공백 정리·배치 갱신·개수 유지',
    r6.ok && r6.overwritten && s.roomPresets.length === 3 && s.roomPresets[0].name === '리노베이션 방'
    && same(s.roomPresets[0].room, ROOM_A), s.roomPresets[0].name);

  /* 6. 스냅샷 9슬롯 + 빈 슬롯 (자리 확보를 위해 내 방 3 삭제) */
  Lg.deleteRoomPreset(s, s.roomPresets[2].id);
  s.inventory.room.decorB = null;
  const r7 = Lg.saveRoomPreset(s, '심플 방');
  const last = s.roomPresets[s.roomPresets.length - 1];
  T('방 스냅샷: 9슬롯 전부 기록(빈 슬롯 null 포함)',
    r7.ok && Object.keys(last.room).length === 9 && ROOM_SLOTS.every(k => last.room[k] === (s.inventory.room[k] || null))
    && last.room.decorB === null, JSON.stringify(last.room));

  /* 7. 적용 — 즉시 반영 */
  s.inventory.roomSet = 'spring';
  const beforeChanges = s.meta.counters.roomsChanged || 0;
  setRoom(s, {background:'bg_room', wallpaper:'wp_cream', floor:'fl_wood', light:null, decorA:null, bed:'fd_bed_basic', desk:'fd_desk_basic', chair:'fd_chair_basic', decorB:null});
  const a1 = Lg.applyRoomPreset(s, pid0);
  T('방 프리셋 적용 → 9슬롯 그대로 반영 · roomSet 해제 · roomsChanged +1',
    a1.ok && same(a1.applied.sort(), ROOM_SLOTS.slice().sort())
    && ROOM_SLOTS.every(k => s.inventory.room[k] === ROOM_A[k]) && s.inventory.roomSet === null
    && s.meta.counters.roomsChanged === beforeChanges + 1, JSON.stringify(s.inventory.room));

  /* 8. 빈 슬롯 비우기 */
  s.inventory.room.decorB = 'fd_decor_tree';
  const simple = s.roomPresets.find(p => p.name === '심플 방');
  const a2 = Lg.applyRoomPreset(s, simple.id);
  T('빈 슬롯이 저장된 방 프리셋 적용 → 그 슬롯을 비움 (나머지 반영)',
    a2.ok && s.inventory.room.decorB === null && s.inventory.room.background === ROOM_A.background, JSON.stringify(s.inventory.room));

  /* 9. 없는 프리셋 */
  const a3 = Lg.applyRoomPreset(s, 'rp_없음');
  T('없는 방 프리셋 적용 → ok:false + 안내 문구', !a3.ok && !!a3.error, a3.error);

  /* 10. 미보유 아이템 방어 (자리 확보를 위해 내 방 2 삭제) */
  Lg.deleteRoomPreset(s, s.roomPresets[1].id);
  setRoom(s, ROOM_B);            // bed: fd_bed_cloud
  const rMiss = Lg.saveRoomPreset(s, '구름 방');
  s.inventory.owned = s.inventory.owned.filter(x => x !== 'fd_bed_cloud');
  const missList = Lg.roomPresetMissing(s, rMiss.preset);
  s.inventory.room.bed = 'fd_bed_basic';
  s.inventory.room.background = 'bg_room';
  const aMiss = Lg.applyRoomPreset(s, rMiss.preset.id);
  T('미보유 아이템 섞인 방 프리셋 → 보유분만 적용 · 그 슬롯은 기존 유지 · missing으로 이름 보고 · 미보유 아이템 장착 안 함',
    aMiss.ok && aMiss.missing.length === 1 && aMiss.missing[0].name === '구름 침대' && aMiss.missing[0].id === 'fd_bed_cloud'
    && s.inventory.room.bed === 'fd_bed_basic' && s.inventory.room.background === 'bg_cafe'
    && s.inventory.room.light === 'fd_light_candle' && s.inventory.owned.indexOf('fd_bed_cloud') < 0
    && missList.length === 1 && missList[0].name === '구름 침대', JSON.stringify({ bed: s.inventory.room.bed, missing: aMiss.missing }));

  /* 11. active */
  setRoom(s, ROOM_A);
  const act1 = Lg.roomPresetActive(s, s.roomPresets[0]);
  s.inventory.room.chair = 'fd_chair_basic';
  const act2 = Lg.roomPresetActive(s, s.roomPresets[0]);
  T('roomPresetActive: 9슬롯이 모두 같으면 true → 한 칸만 바꿔도 false', act1 === true && act2 === false,
    JSON.stringify({ act1, act2 }));

  /* 12. 삭제 */
  const nBefore = s.roomPresets.length;
  const d1 = Lg.deleteRoomPreset(s, s.roomPresets[1].id);
  const d2 = Lg.deleteRoomPreset(s, 'rp_없음');
  T('방 프리셋 삭제 → 1개 감소 · 없는 id는 ok:false', d1.ok && s.roomPresets.length === nBefore - 1 && !d2.ok);

  /* ── 내 코디 프리셋 ── */
  let o = makeState();
  setEq(o, EQ_A);
  const o1 = Lg.saveOutfitPreset(o, '');
  const o2 = Lg.saveOutfitPreset(o, ' ');
  const o3 = Lg.saveOutfitPreset(o, '');
  T('코디 프리셋 빈 이름 → 내 코디 1 · 내 코디 2 · 내 코디 3',
    o1.ok && o2.ok && o3.ok && same(o.outfitPresets.map(p => p.name), ['내 코디 1', '내 코디 2', '내 코디 3']),
    o.outfitPresets.map(p => p.name).join(','));
  const o4 = Lg.saveOutfitPreset(o, '네 번째 코디');
  T('코디 프리셋 최대 3개 — 4번째 거부(code=limit) · 목록 3개 유지',
    !o4.ok && o4.code === 'limit' && o.outfitPresets.length === 3 && /최대 3개/.test(o4.error || ''), o4.error);

  setEq(o, EQ_B);
  const o5 = Lg.saveOutfitPreset(o, '내 코디 2');
  T('코디 프리셋 같은 이름 저장 → 덮어쓰기(개수 3 · 새 착용 4부위 반영)',
    o5.ok && o5.overwritten && o.outfitPresets.length === 3 && same(o.outfitPresets[1].equipped, EQ_B) && o.outfitPresets[1].name === '내 코디 2');
  setEq(o, EQ_A);
  const o6 = Lg.saveOutfitPreset(o, '가을 외출', o.outfitPresets[2].id);
  T('코디 프리셋 id 지정 덮어쓰기 → 이름 변경·착용 갱신·개수 유지',
    o6.ok && o6.overwritten && o.outfitPresets[2].name === '가을 외출' && same(o.outfitPresets[2].equipped, EQ_A)
    && Object.keys(o.outfitPresets[2].equipped).length === 4);

  /* 적용 — 4부위만 교체, 캐릭터 유지 */
  o.profile.characterId = 'fox';
  setEq(o, {hat:null, glasses:null, top:null, accessory:null});
  const oa = Lg.applyOutfitPreset(o, o.outfitPresets[1].id);
  T('코디 프리셋 적용 → 옷 4부위만 교체 · 캐릭터(fox) 그대로 유지',
    oa.ok && same(o.inventory.equipped, EQ_B) && o.profile.characterId === 'fox' && oa.missing.length === 0,
    JSON.stringify({ eq: o.inventory.equipped, cid: o.profile.characterId }));
  const oActive = Lg.outfitPresetActive(o, o.outfitPresets[1]);
  o.inventory.equipped.accessory = 'ac_scarf';
  const oActive2 = Lg.outfitPresetActive(o, o.outfitPresets[1]);
  T('outfitPresetActive: 4부위가 모두 같으면 true · 하나라도 다르면 false', oActive === true && oActive2 === false,
    JSON.stringify({ oActive, oActive2 }));

  /* 빈 슬롯(벗은 상태) 저장·적용 */
  Lg.deleteOutfitPreset(o, o.outfitPresets[0].id);
  setEq(o, {hat:null, glasses:'gl_round', top:null, accessory:'ac_scarf'});
  const oNull = Lg.saveOutfitPreset(o, '가벼운 차림');
  setEq(o, EQ_B);
  const oa2 = Lg.applyOutfitPreset(o, oNull.preset.id);
  T('벗은 부위(null)가 있는 코디 저장·적용 → 그 부위를 벗김(4부위 모두 반영)',
    oNull.ok && oa2.ok && o.inventory.equipped.hat === null && o.inventory.equipped.top === null
    && o.inventory.equipped.glasses === 'gl_round' && o.inventory.equipped.accessory === 'ac_scarf');

  /* 미보유 코디 방어 */
  Lg.deleteOutfitPreset(o, o.outfitPresets[1].id);   // 가을 외출 비우기
  setEq(o, {hat:'ht_reindeer', glasses:'gl_round', top:'tp_knit', accessory:'ac_scarf'});
  const oMiss = Lg.saveOutfitPreset(o, '루돌프 코디');
  o.inventory.owned = o.inventory.owned.filter(x => x !== 'ht_reindeer');
  const oMissList = Lg.outfitPresetMissing(o, oMiss.preset);
  setEq(o, EQ_B);
  const oaMiss = Lg.applyOutfitPreset(o, oMiss.preset.id);
  T('미보유 아이템 섞인 코디 프리셋 → 보유분만 입히고 미보유 부위는 기존 유지 · missing 보고',
    oaMiss.ok && oaMiss.missing.length === 1 && oaMiss.missing[0].name === '루돌프 뿔'
    && o.inventory.equipped.hat === EQ_B.hat && o.inventory.equipped.glasses === 'gl_round'
    && o.inventory.equipped.top === 'tp_knit' && o.inventory.equipped.accessory === 'ac_scarf'
    && oMissList.length === 1 && o.inventory.owned.indexOf('ht_reindeer') < 0, JSON.stringify(oaMiss.missing));

  const od1 = Lg.deleteOutfitPreset(o, o.outfitPresets[1].id);
  const od2 = Lg.deleteOutfitPreset(o, 'op_없음');
  T('코디 프리셋 삭제 → 1개 감소 · 없는 id는 ok:false', od1.ok && o.outfitPresets.length === 2 && !od2.ok);

  /* ── 마이그레이션 · 검증 ── */
  const oldRaw = JSON.parse(JSON.stringify(makeState()));
  delete oldRaw.roomPresets; delete oldRaw.outfitPresets;
  const vOld = ST.validate(oldRaw);
  T('구버전 세이브(roomPresets/outfitPresets 없음) → 오류 없이 빈 배열로 자동 마이그레이션',
    vOld.ok && vOld.errors.length === 0 && vOld.warnings.length === 0
    && Array.isArray(vOld.state.roomPresets) && vOld.state.roomPresets.length === 0
    && Array.isArray(vOld.state.outfitPresets) && vOld.state.outfitPresets.length === 0,
    JSON.stringify({ errors: vOld.errors, warnings: vOld.warnings }));

  /* 잘못된 roomPresets 방어 */
  const rawBad = JSON.parse(JSON.stringify(makeState()));
  rawBad.roomPresets = [
    { id: 'p1', name: '  방 A  ', room: { background: 'bg_cafe', wallpaper: 'wp_없는벽지', floor: 'fl_tile', light: 'ht_santa', bed: 'not_exist', desk: 'fd_desk_cafe', chair: null, decorB: null, decorA: 'fd_decor_wreath' } },
    null,
    '문자열',
    { id: 'p1', name: '', room: { background: null, wallpaper: null, floor: null } },
    { id: 'p3', name: '가나다라마바사아자차카타파하가나다라마바사아자', room: {} },
    { id: 'p4', name: '초과 1', room: {} },
    { id: 'p5', name: '초과 2', room: {} }
  ];
  const vBad = ST.validate(rawBad);
  const rp = vBad.state.roomPresets;
  T('방 프리셋 검증: 최대 3개로 절단 · 객체 아님 2건 건너뛰고 경고 · 중복 id 재발급 · 이름 20자 절단/공백 정리',
    vBad.ok && rp.length === 3 && rp[0].name === '방 A' && rp[0].id === 'p1' && rp[1].id !== 'p1' && rp[1].name === '내 방 2'
    && rp[2].name.length === 20 && vBad.warnings.length >= 2, JSON.stringify({ names: rp.map(p => p.name), n: rp.length, w: vBad.warnings }));
  T('방 프리셋 검증: 없는 ID·다른 슬롯 아이템(조명 자리에 모자) → null · 배경/벽지/바닥 비면 기본값 · 정상 아이템 유지',
    rp[0].room.light === null && rp[0].room.bed === null && rp[0].room.wallpaper === 'wp_cream'
    && rp[0].room.floor === 'fl_tile' && rp[0].room.desk === 'fd_desk_cafe' && rp[0].room.decorA === 'fd_decor_wreath'
    && rp[0].room.chair === null && rp[1].room.background === 'bg_room' && rp[1].room.wallpaper === 'wp_cream' && rp[1].room.floor === 'fl_wood',
    JSON.stringify(rp[0].room));

  /* 잘못된 outfitPresets 방어 */
  const rawBadO = JSON.parse(JSON.stringify(makeState()));
  rawBadO.outfitPresets = [
    { id: 'o1', name: '', equipped: { hat: 'gl_round', glasses: 'gl_round', top: 'not_exist', accessory: null } },
    { id: 'o1', name: '둘째', equipped: { hat: 'ht_straw' } },
    123,
    { id: 'o3', name: '셋째', equipped: {} },
    { id: 'o4', name: '초과', equipped: {} }
  ];
  const vBadO = ST.validate(rawBadO);
  const op = vBadO.state.outfitPresets;
  T('코디 프리셋 검증: 최대 3개 · 다른 슬롯/없는 ID → null · 빈 이름 기본값 · 중복 id 재발급 · 객체 아님 경고',
    vBadO.ok && op.length === 3 && op[0].name === '내 코디 1' && op[0].equipped.hat === null && op[0].equipped.glasses === 'gl_round'
    && op[0].equipped.top === null && op[0].equipped.accessory === null && op[1].id !== 'o1' && op[1].equipped.hat === 'ht_straw'
    && op[1].equipped.glasses === null && op[2].name === '셋째' && vBadO.warnings.length >= 1,
    JSON.stringify({ op: op.map(p => p.name), w: vBadO.warnings }));

  /* 배열 아님 */
  const rawStr = JSON.parse(JSON.stringify(makeState()));
  rawStr.roomPresets = 'oops'; rawStr.outfitPresets = { a: 1 };
  const vStr = ST.validate(rawStr);
  T('프리셋이 배열이 아니면 비우고 경고 (방·코디 각각)',
    vStr.ok && vStr.state.roomPresets.length === 0 && vStr.state.outfitPresets.length === 0
    && vStr.warnings.some(w => w.indexOf('방 프리셋') >= 0) && vStr.warnings.some(w => w.indexOf('코디 프리셋') >= 0), vStr.warnings.join(' / '));

  /* 미보유 아이템이 섞인 프리셋은 백업 복원에서 유지 */
  const rawUn = JSON.parse(JSON.stringify(makeState()));
  rawUn.inventory.owned = rawUn.inventory.owned.filter(x => x !== 'fd_bed_cloud' && x !== 'ht_reindeer');
  rawUn.inventory.room.bed = 'fd_bed_cloud';
  rawUn.inventory.equipped.hat = 'ht_reindeer';
  rawUn.roomPresets = [{ id: 'rp_u', name: '백업 방', room: Object.assign({}, ROOM_B) }];
  rawUn.outfitPresets = [{ id: 'op_u', name: '백업 코디', equipped: Object.assign({}, EQ_B, { hat: 'ht_reindeer' }) }];
  const vUn = ST.validate(rawUn);
  const uRoom = vUn.state.roomPresets[0], uOut = vUn.state.outfitPresets[0];
  T('백업 복원: 현재 배치/착용의 미보유 아이템은 제거하되, 프리셋 안의 미보유 아이템 ID는 남겨 적용 시 건너뛰게 함',
    vUn.ok && vUn.state.inventory.room.bed !== 'fd_bed_cloud' && vUn.state.inventory.equipped.hat !== 'ht_reindeer'
    && uRoom.room.bed === 'fd_bed_cloud' && uOut.equipped.hat === 'ht_reindeer'
    && vUn.summary.roomPresets === 1 && vUn.summary.outfitPresets === 1,
    JSON.stringify({ bed: uRoom.room.bed, hat: uOut.equipped.hat, sum: vUn.summary }));

  /* JSON 내보내기 → 가져오기 왕복 */
  const ex = makeState();
  setRoom(ex, ROOM_B); setEq(ex, EQ_A);
  Lg.saveRoomPreset(ex, '겨울 방');
  Lg.saveRoomPreset(ex, '가을 방');
  Lg.saveOutfitPreset(ex, '봄 코디');
  ex.profile.characterId = 'dog';
  const exported = ST.exportJSON(ex);
  const payload = JSON.parse(exported.text);
  const parsed = ST.parseBackup(exported.text);
  T('JSON 내보내기: data.roomPresets 2 · data.outfitPresets 1 · summary에 개수 포함',
    payload.app === 'NOAH Daily' && payload.data.roomPresets.length === 2 && payload.data.outfitPresets.length === 1
    && payload.summary.roomPresets === 2 && payload.summary.outfitPresets === 1, JSON.stringify(payload.summary));
  T('JSON 가져오기 왕복: 방 프리셋 2개(9슬롯 값 그대로)·코디 프리셋 1개(4부위 그대로) 복원',
    parsed.ok && parsed.state.roomPresets.length === 2 && parsed.state.outfitPresets.length === 1
    && same(parsed.state.roomPresets[0].name, '겨울 방') && same(parsed.state.roomPresets[0].room, ROOM_B)
    && same(parsed.state.roomPresets[1].name, '가을 방')
    && same(parsed.state.outfitPresets[0].equipped, EQ_A) && parsed.state.outfitPresets[0].name === '봄 코디',
    JSON.stringify({ rp: parsed.state.roomPresets.map(p => p.name), op: parsed.state.outfitPresets.map(p => p.name) }));

  /* 구버전 백업(1.9.1 시절: 프리셋 필드 없음) */
  const oldBk = ST.exportJSON(makeState());
  const oldObj = JSON.parse(oldBk.text);
  delete oldObj.data.roomPresets; delete oldObj.data.outfitPresets;
  delete oldObj.summary.roomPresets; delete oldObj.summary.outfitPresets;
  const pOld = ST.parseBackup(JSON.stringify(oldObj));
  T('구버전 백업(프리셋 필드 없음) 가져오기 → 오류 없이 빈 프리셋으로 복원',
    pOld.ok && pOld.state.roomPresets.length === 0 && pOld.state.outfitPresets.length === 0 && pOld.errors.length === 0,
    JSON.stringify({ w: pOld.warnings }));

  return out;
}"""


def logic_checks(page):
    print('· 2. 로직 (저장·적용·삭제·제한·덮어쓰기·마이그레이션·백업)')
    res = page.evaluate(LOGIC_JS)
    for r in res:
        if r['pass']:
            ok(r['name'])
        else:
            bad('%s — %s' % (r['name'], r.get('info', '')))


# ─────────────────────────────────────────────────────────────
# 3. 화면 검사
# ─────────────────────────────────────────────────────────────
SEED = """(opts) => {
  opts = opts || {};
  const st = ND.createState(); st.onboarded = true;
  st.profile = {nickname: '기헌', characterId: opts.cid || 'cat', characterName: '나비'};
  st.createdAt = '2026-11-08T00:00:00.000Z';
  st.progress.xp = 1240; st.progress.points = 860; st.progress.lifetimePoints = 1180; st.progress.bestLevel = 5;
  ND.SHOP.forEach(it => {
    if (['hat','top','glasses','accessory','furniture','wallpaper','floor','background'].indexOf(it.cat) >= 0 &&
        st.inventory.owned.indexOf(it.id) < 0) st.inventory.owned.push(it.id);
  });
  (opts.unown || []).forEach(id => { st.inventory.owned = st.inventory.owned.filter(x => x !== id); });
  const eq = opts.eq || {};
  ['hat','glasses','top','accessory'].forEach(k => { st.inventory.equipped[k] = eq[k] || null; });
  const room = opts.room || {};
  Object.keys(room).forEach(k => { st.inventory.room[k] = room[k]; });
  ND.App.ui.tab = 'character';
  ND.App.ui.charTab = opts.tab || 'room';
  ND.App.ui.roomPresetName = '';
  ND.App.ui.outfitPresetName = '';
  ND.App.ui.setPreview = null;
  ND.Storage.save(st); ND.App.setState(st); window.__st = st;
}"""

CLIP_CHECK = """() => {
  const vw = window.innerWidth;
  const res = {sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, over: [], cards: []};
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
  document.querySelectorAll('.preset-card').forEach(c => {
    const r = c.getBoundingClientRect();
    if (r.right > vw + 1 || c.scrollWidth > c.clientWidth + 1) res.cards.push((c.querySelector('.set-card__name') || {}).textContent);
  });
  return res;
}"""


def last_toast(page):
    return page.evaluate("() => { const t = document.querySelectorAll('#toast-root .toast__text'); return t.length ? t[t.length - 1].textContent : ''; }")


def clear_toasts(page):
    page.evaluate("() => { const r = document.getElementById('toast-root'); if (r) r.innerHTML = ''; }")


def card_click(page, scope, name, act, first=False):
    page.evaluate("""([scope, name, act, first]) => {
      const cards = Array.from(document.querySelectorAll(scope + ' .preset-card'));
      const c = cards.find(x => x.querySelector('.set-card__name').textContent === name);
      if (!c) throw new Error('no card: ' + name);
      const btns = Array.from(c.querySelectorAll('[data-act="' + act + '"]'));
      (first ? btns[0] : btns[btns.length - 1]).click();
    }""", [scope, name, act, first])


def card_info(page, scope):
    return page.evaluate("""(scope) => Array.from(document.querySelectorAll(scope + ' .preset-card')).map(c => ({
      name: c.querySelector('.set-card__name').textContent,
      meta: c.querySelector('.set-card__meta').textContent,
      active: c.classList.contains('is-active'),
      active_btn: c.querySelector('.set-card__actions .btn--primary').textContent,
      roomSvg: c.querySelectorAll('svg.room-svg').length,
      portraitSvg: c.querySelectorAll('svg.portrait-svg').length
    }))""", scope)


def room_preview_info(page, name):
    return page.evaluate("""(name) => {
      const cards = Array.from(document.querySelectorAll('.preset-sec--room .preset-card'));
      const c = cards.find(x => x.querySelector('.set-card__name').textContent === name);
      if (!c) return null;
      const svg = c.querySelector('svg.room-svg');
      if (!svg) return { svg: false };
      const bg = svg.querySelector('image.room-bg');
      const furn = Array.from(svg.querySelectorAll('image.furn-art')).map(i => (i.getAttribute('href') || '').split('/').pop());
      const ch = svg.querySelector('image.char-art');
      const wear = Array.from(svg.querySelectorAll('image.wear-art')).map(i => (i.getAttribute('href') || '').split('/').slice(-2).join('/'));
      const imgs = Array.from(svg.querySelectorAll('image'));
      return { svg: true, bg: bg ? bg.getAttribute('href') : '', furn: furn, char: ch ? ch.getAttribute('href') : '',
               wear: wear, nImg: imgs.length, datUri: imgs.filter(i => (i.getAttribute('href') || '').indexOf('data:') === 0).length };
    }""", name)


def outfit_preview_info(page, name):
    return page.evaluate("""(name) => {
      const cards = Array.from(document.querySelectorAll('.preset-sec--outfit .preset-card'));
      const c = cards.find(x => x.querySelector('.set-card__name').textContent === name);
      if (!c) return null;
      const svg = c.querySelector('svg.portrait-svg');
      if (!svg) return { svg: false };
      const ch = svg.querySelector('image.char-art');
      const wear = Array.from(svg.querySelectorAll('image.wear-art')).map(i => (i.getAttribute('href') || '').split('/').slice(-2).join('/'));
      const imgs = Array.from(svg.querySelectorAll('image'));
      return { svg: true, char: ch ? ch.getAttribute('href') : '', wear: wear, nImg: imgs.length,
               viewBox: svg.getAttribute('viewBox') || '',
               datUri: imgs.filter(i => (i.getAttribute('href') || '').indexOf('data:') === 0).length };
    }""", name)


def browser_checks():
    print('· 3. 화면 (390×844)')
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-dev-shm-usage', '--mute-audio'])
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        errs, page_errs, failed = [], [], []
        page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: page_errs.append(str(e)))
        page.on('requestfailed', lambda r: failed.append(r.url))
        page.goto(base + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(400)

        ver = page.evaluate('() => ND.APP.version')
        if ver == '1.35.0':
            ok('실행 중 앱 버전 1.35.0')
        else:
            bad('실행 버전 이상: %s' % ver)

        logic_checks(page)

        # ── 1. 내 방 프리셋 (빈 상태 → 저장 → 미리보기) ──
        print('· 1. 내 방 프리셋 UI')
        page.evaluate(SEED, {'cid': 'cat', 'eq': EQ_A, 'room': ROOM_XMAS, 'tab': 'room'})
        page.wait_for_timeout(320)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(480)
        sec = page.evaluate("""() => {
          const sec = document.querySelector('.preset-sec--room');
          if (!sec) return null;
          const inp = sec.querySelector('input[data-field="roomPresetName"]');
          return { h2: sec.querySelector('h2').textContent, count: sec.querySelector('.section-head .muted').textContent,
                   empty: !!sec.querySelector('.preset-empty'), emptyText: (sec.querySelector('.preset-empty') || {}).textContent || '',
                   placeholder: inp ? inp.placeholder : '', maxlength: inp ? inp.getAttribute('maxlength') : '', btn: sec.querySelector('button[type="submit"]').textContent.trim(),
                   cards: sec.querySelectorAll('.preset-card').length };
        }""")
        if (sec and sec['h2'] == '내 방 프리셋' and sec['count'].strip() == '0/3 저장' and sec['empty']
                and '내 방 1' in sec['placeholder'] and sec['maxlength'] == '20' and '지금 방 저장' in sec['btn'] and sec['cards'] == 0):
            ok('캐릭터 탭 방 꾸미기 상단 「내 방 프리셋」 섹션 · 0/3 저장 · 빈 상태 안내 · 이름 입력(최대 20자 · 비우면 내 방 1) · 「지금 방 저장」 버튼')
        else:
            bad('내 방 프리셋 섹션 이상: %s' % sec)

        # 이름 저장
        clear_toasts(page)
        page.fill('[data-field="roomPresetName"]', '크리스마스 방')
        page.click('[data-form="room-preset-save"] button[type="submit"]')
        page.wait_for_timeout(460)
        t1 = last_toast(page)
        st1 = page.evaluate("() => { const s = ND.App.getState(); return { n: s.roomPresets.length, name: s.roomPresets[0] && s.roomPresets[0].name, room: s.roomPresets[0] && s.roomPresets[0].room, saved: JSON.parse(localStorage.getItem('noah-daily.state.v1') || '{}').roomPresets }; }")
        cards1 = card_info(page, '.preset-sec--room')
        inp_val = page.evaluate("() => document.querySelector('[data-field=\"roomPresetName\"]').value")
        if (st1['n'] == 1 and st1['name'] == '크리스마스 방' and st1['room'] == ROOM_XMAS and st1['saved'] and len(st1['saved']) == 1
                and len(cards1) == 1 and cards1[0]['name'] == '크리스마스 방' and cards1[0]['meta'] == '지금 이 방' and cards1[0]['active']
                and '크리스마스 방' in t1 and '저장했어요' in t1 and inp_val == ''):
            ok('「크리스마스 방」 저장 → 카드 1개(이름·지금 이 방) · 9슬롯 스냅샷 일치 · localStorage 저장 · 토스트 · 입력창 비움')
        else:
            bad('방 프리셋 저장 이상: st=%s cards=%s toast=%s inp=%r' % (st1, cards1, t1, inp_val))

        # 입력 중 재렌더(예: 주기 갱신)가 일어나도 이름 초안이 유지되는지
        page.fill('[data-field="roomPresetName"]', '임시 이름')
        page.evaluate("() => { ND.App.setState(ND.App.getState()); }")
        page.wait_for_timeout(340)
        draft = page.evaluate("() => { const i = document.querySelector('[data-field=\"roomPresetName\"]'); return { val: i ? i.value : null, ui: ND.App.ui.roomPresetName }; }")
        if draft['val'] == '임시 이름' and draft['ui'] == '임시 이름':
            ok('이름 입력 중 화면이 다시 그려져도 입력칸 초안이 유지됨 (ui.roomPresetName)')
        else:
            bad('이름 초안 유지 이상: %s' % draft)
        page.fill('[data-field="roomPresetName"]', '')

        prev = room_preview_info(page, '크리스마스 방')
        want_furn = sorted(a + '.webp' for a in XMAS_FURN_ARTS)
        if (prev and prev.get('svg') and prev['bg'].endswith('assets/rooms/bg_xmas.webp') and sorted(prev['furn']) == want_furn
                and prev['char'].endswith('assets/characters/cat.webp') and len(prev['wear']) == 4
                and all(any(w.endswith('wearables/%s.webp' % a) for w in prev['wear']) for a in XMAS_EQ_ARTS)):
            ok('방 프리셋 카드 썸네일: 방 미리보기 재사용 — bg_xmas · 가구 6종(lightXmas·decorWreath·bedXmas·deskXmas·chairCafe·decorTree) · 현재 캐릭터(고양이)+착용 4종(공용 39종)')
        else:
            bad('방 프리셋 썸네일 이상: %s' % prev)

        # 빈 이름 저장 → 내 방 1
        clear_toasts(page)
        page.click('[data-form="room-preset-save"] button[type="submit"]')
        page.wait_for_timeout(440)
        t2 = last_toast(page)
        names2 = page.evaluate("() => ND.App.getState().roomPresets.map(p => p.name)")
        if names2 == ['크리스마스 방', '내 방 1'] and '내 방 1' in t2 and '저장했어요' in t2:
            ok('빈 이름으로 저장 → 「내 방 1」 자동 이름 · 자동 이름 토스트 안내')
        else:
            bad('빈 이름 저장 이상: %s / %s' % (names2, t2))

        # Enter 키로 저장 (봄 방) → 3/3
        clear_toasts(page)
        page.fill('[data-field="roomPresetName"]', '봄 방')
        page.press('[data-field="roomPresetName"]', 'Enter')
        page.wait_for_timeout(460)
        t3 = last_toast(page)
        info3 = page.evaluate("() => ({ names: ND.App.getState().roomPresets.map(p => p.name), count: document.querySelector('.preset-sec--room .section-head .muted').textContent, cards: document.querySelectorAll('.preset-sec--room .preset-card').length, foot: document.querySelector('.preset-sec--room .preset-sec__foot').textContent, ph: document.querySelector('[data-field=\"roomPresetName\"]').placeholder })")
        if info3['names'] == ['크리스마스 방', '내 방 1', '봄 방'] and info3['cards'] == 3 and info3['count'].strip() == '3/3 저장' and '봄 방' in t3 and '3개를 모두 채웠어요' in info3['foot'] and info3['ph'] == '이름 (같으면 덮어쓰기)':
            ok('이름 입력 후 Enter 로도 저장(「봄 방」) → 3/3 저장 · 카드 3개 · 안내 「3개를 모두 채웠어요」 · 입력칸 안내 「이름 (같으면 덮어쓰기)」로 전환')
        else:
            bad('Enter 저장 이상: %s / %s' % (info3, t3))

        # 3개 초과 → 거부
        clear_toasts(page)
        page.fill('[data-field="roomPresetName"]', '네 번째 방')
        page.click('[data-form="room-preset-save"] button[type="submit"]')
        page.wait_for_timeout(420)
        t4 = last_toast(page)
        n4 = page.evaluate("() => ND.App.getState().roomPresets.length")
        if n4 == 3 and '최대 3개' in t4:
            ok('방 프리셋 3개 초과 저장 → 거부 + 경고 토스트(최대 3개) · 목록 3개 유지')
        else:
            bad('3개 초과 거부 이상: n=%s toast=%s' % (n4, t4))

        # 방을 바꾸고 같은 이름으로 덮어쓰기
        page.evaluate("""(room) => { const st = ND.App.getState(); Object.keys(room).forEach(k => { st.inventory.room[k] = room[k]; }); ND.Storage.save(st); ND.App.setState(st); }""", ROOM_CAFE)
        page.wait_for_timeout(360)
        clear_toasts(page)
        page.fill('[data-field="roomPresetName"]', '봄 방')
        page.click('[data-form="room-preset-save"] button[type="submit"]')
        page.wait_for_timeout(460)
        t5 = last_toast(page)
        s5 = page.evaluate("() => { const s = ND.App.getState(); const p = s.roomPresets.find(x => x.name === '봄 방'); return { n: s.roomPresets.length, room: p && p.room }; }")
        cards5 = card_info(page, '.preset-sec--room')
        if s5['n'] == 3 and s5['room'] == ROOM_CAFE and '덮어썼어요' in t5 and len(cards5) == 3:
            ok('같은 이름 「봄 방」으로 다시 저장 → 덮어쓰기(개수 3 유지 · 새 배치(카페) 반영 · 덮어썼어요 토스트)')
        else:
            bad('같은 이름 덮어쓰기 이상: %s / %s' % (s5, t5))

        # 원탭 적용 — 방 무대 즉시 반영
        clear_toasts(page)
        card_click(page, '.preset-sec--room', '크리스마스 방', 'room-preset-apply')
        page.wait_for_timeout(480)
        t6 = last_toast(page)
        s6 = page.evaluate("() => { const s = ND.App.getState(); const bg = document.querySelector('.room-stage .room-bg'); return { room: s.inventory.room, roomSet: s.inventory.roomSet, stageBg: bg ? bg.getAttribute('href') : '' }; }")
        cards6 = {c['name']: c for c in card_info(page, '.preset-sec--room')}
        if (s6['room'] == ROOM_XMAS and s6['stageBg'].endswith('assets/rooms/bg_xmas.webp')
                and cards6['크리스마스 방']['meta'] == '지금 이 방' and cards6['봄 방']['meta'] == '눌러서 적용'
                and '크리스마스 방' in t6 and '불러왔어요' in t6):
            ok('카드/적용 버튼 원탭 → 방 9슬롯 즉시 반영(무대 배경 bg_xmas) · 「지금 이 방」 메타 이동 · 토스트')
        else:
            bad('방 프리셋 적용 이상: %s cards=%s toast=%s' % (s6, cards6, t6))

        # 삭제 — 취소 후 유지, 확인 후 삭제
        page.evaluate("() => { document.getElementById('toast-root').innerHTML = ''; }")
        card_click(page, '.preset-sec--room', '내 방 1', 'room-preset-delete')
        page.wait_for_timeout(360)
        modal1 = page.evaluate("() => { const m = document.querySelector('.modal'); return m ? { title: (m.querySelector('#modal-title') || {}).textContent || '', ok: !!m.querySelector('[data-act=\"confirm-ok\"]'), close: !!m.querySelector('[data-act=\"modal-close\"]') } : null; }")
        page.click('.modal [data-act="modal-close"]')
        page.wait_for_timeout(260)
        n_after_cancel = page.evaluate("() => ND.App.getState().roomPresets.length")
        if modal1 and '내 방 1' in modal1['title'] and modal1['ok'] and modal1['close'] and n_after_cancel == 3:
            ok('방 프리셋 삭제 → 확인 모달(프리셋 이름) · 취소하면 그대로 유지(3개)')
        else:
            bad('삭제 확인 모달 이상: %s n=%s' % (modal1, n_after_cancel))

        clear_toasts(page)
        card_click(page, '.preset-sec--room', '내 방 1', 'room-preset-delete')
        page.wait_for_timeout(320)
        page.click('.modal [data-act="confirm-ok"]')
        page.wait_for_timeout(460)
        t7 = last_toast(page)
        s7 = page.evaluate("() => ({ names: ND.App.getState().roomPresets.map(p => p.name), cards: document.querySelectorAll('.preset-sec--room .preset-card').length, modal: !!document.querySelector('.modal') })")
        if s7['names'] == ['크리스마스 방', '봄 방'] and s7['cards'] == 2 and not s7['modal'] and '지웠어요' in t7:
            ok('삭제 확인 → 카드·상태에서 제거(2개) · 모달 닫힘 · 「지웠어요」 토스트')
        else:
            bad('삭제 확인 이상: %s / %s' % (s7, t7))

        # 미보유 아이템 섞인 프리셋 (백업 복원 시나리오) — 방어 + 토스트
        page.evaluate("""([room]) => {
          const st = ND.App.getState();
          const raw = JSON.parse(JSON.stringify(st));
          raw.inventory.room = Object.assign({}, room);
          raw.inventory.room.bed = 'fd_bed_basic';
          raw.inventory.owned = raw.inventory.owned.filter(x => x !== 'fd_bed_cloud');
          raw.roomPresets = [{ id: 'rp_miss', name: '구름 방', room: Object.assign({}, room, { bed: 'fd_bed_cloud' }) }];
          const v = ND.Storage.validate(raw);
          ND.Storage.save(v.state); ND.App.setState(v.state);
        }""", [ROOM_XMAS])
        page.wait_for_timeout(420)
        cards8 = card_info(page, '.preset-sec--room')
        clear_toasts(page)
        card_click(page, '.preset-sec--room', '구름 방', 'room-preset-apply')
        page.wait_for_timeout(480)
        t8 = last_toast(page)
        s8 = page.evaluate("() => { const s = ND.App.getState(); return { room: s.inventory.room, owned: s.inventory.owned.indexOf('fd_bed_cloud') }; }")
        if (len(cards8) == 1 and cards8[0]['meta'] == '1개 미보유' and s8['owned'] < 0
                and s8['room']['bed'] == 'fd_bed_basic' and s8['room']['background'] == 'bg_xmas' and s8['room']['light'] == 'fd_light_xmas'
                and '구름 침대' in t8 and '빼고 적용' in t8):
            ok('미보유 아이템이 섞인 방 프리셋: 카드 「1개 미보유」 표시 · 적용 시 보유분 8칸만 반영(침대는 기존 유지) · 「구름 침대 … 빼고 적용」 토스트')
        else:
            bad('미보유 방 프리셋 방어 이상: cards=%s room=%s toast=%s' % (cards8, s8, t8))

        # 새로고침 후 유지
        page.reload(wait_until='networkidle')
        page.wait_for_timeout(460)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(460)
        reload_info = page.evaluate("() => ({ names: ND.App.getState().roomPresets.map(p => p.name), cards: Array.from(document.querySelectorAll('.preset-sec--room .preset-card .set-card__name')).map(n => n.textContent) })")
        if reload_info['names'] == ['구름 방'] and reload_info['cards'] == ['구름 방']:
            ok('새로고침(재시작) 후에도 저장한 방 프리셋 유지 — 「구름 방」 카드 표시')
        else:
            bad('새로고침 후 프리셋 유지 이상: %s' % reload_info)

        # ── 2. 내 코디 프리셋 ──
        print('· 2. 내 코디 프리셋 UI')
        page.evaluate(SEED, {'cid': 'cat', 'eq': EQ_A, 'room': ROOM_XMAS, 'tab': 'wear'})
        page.wait_for_timeout(320)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(460)
        osec = page.evaluate("""() => {
          const sec = document.querySelector('.preset-sec--outfit');
          if (!sec) return null;
          const inp = sec.querySelector('input[data-field="outfitPresetName"]');
          return { h2: sec.querySelector('h2').textContent, count: sec.querySelector('.section-head .muted').textContent,
                   empty: !!sec.querySelector('.preset-empty'), placeholder: inp ? inp.placeholder : '', maxlength: inp ? inp.getAttribute('maxlength') : '',
                   btn: sec.querySelector('button[type="submit"]').textContent.trim(), cards: sec.querySelectorAll('.preset-card').length,
                   wardrobe: document.querySelectorAll('.wardrobe-row').length };
        }""")
        if (osec and osec['h2'] == '내 코디 프리셋' and osec['count'].strip() == '0/3 저장' and osec['empty']
                and '내 코디 1' in osec['placeholder'] and osec['maxlength'] == '20' and '지금 코디 저장' in osec['btn'] and osec['cards'] == 0 and osec['wardrobe'] == 4):
            ok('캐릭터 탭 「옷장」 영역 상단 「내 코디 프리셋」 섹션 · 0/3 저장 · 빈 상태 안내 · 이름 입력(최대 20자 · 비우면 내 코디 1) · 「지금 코디 저장」 · 옷장 4행 유지')
        else:
            bad('내 코디 프리셋 섹션 이상: %s' % osec)

        clear_toasts(page)
        page.fill('[data-field="outfitPresetName"]', '겨울 코디')
        page.click('[data-form="outfit-preset-save"] button[type="submit"]')
        page.wait_for_timeout(460)
        ot1 = last_toast(page)
        os1 = page.evaluate("() => { const s = ND.App.getState(); return { n: s.outfitPresets.length, name: s.outfitPresets[0] && s.outfitPresets[0].name, eq: s.outfitPresets[0] && s.outfitPresets[0].equipped, saved: (JSON.parse(localStorage.getItem('noah-daily.state.v1') || '{}').outfitPresets || []).length }; }")
        oc1 = card_info(page, '.preset-sec--outfit')
        if (os1['n'] == 1 and os1['name'] == '겨울 코디' and os1['eq'] == EQ_A and os1['saved'] == 1
                and len(oc1) == 1 and oc1[0]['name'] == '겨울 코디' and oc1[0]['meta'] == '지금 이 코디' and oc1[0]['active']
                and '겨울 코디' in ot1 and '저장했어요' in ot1):
            ok('「겨울 코디」 저장 → 카드 1개(이름·지금 이 코디) · 4부위 스냅샷 일치 · localStorage 저장 · 토스트')
        else:
            bad('코디 프리셋 저장 이상: %s cards=%s toast=%s' % (os1, oc1, ot1))

        oprev = outfit_preview_info(page, '겨울 코디')
        if (oprev and oprev.get('svg') and oprev['char'].endswith('assets/characters/cat.webp')
                and len(oprev['wear']) == 4 and all(any(w.endswith('wearables/%s.webp' % a) for w in oprev['wear']) for a in XMAS_EQ_ARTS)
                and oprev['viewBox'] == '0 -4 200 210'):
            ok('코디 프리셋 카드 썸네일: 초상 렌더 재사용 — 현재 캐릭터(고양이) + 모자·안경·상의·액세서리 4종(공용 39종)')
        else:
            bad('코디 프리셋 썸네일 이상: %s' % oprev)

        # 옷장에서 옷을 바꾼 뒤 프리셋 적용 → 4부위 복원 · 캐릭터 유지
        page.click('.mini-item[data-act="wear-clear"][data-slot="hat"]')
        page.wait_for_timeout(320)
        page.click('.mini-item[data-act="wear-set"][data-id="ht_santa"]')
        page.wait_for_timeout(360)
        page.click('.mini-item[data-act="wear-clear"][data-slot="top"]')
        page.wait_for_timeout(360)
        mid_eq = page.evaluate("() => ND.App.getState().inventory.equipped")
        clear_toasts(page)
        card_click(page, '.preset-sec--outfit', '겨울 코디', 'outfit-preset-apply')
        page.wait_for_timeout(460)
        ot2 = last_toast(page)
        os2 = page.evaluate("() => { const s = ND.App.getState(); return { eq: s.inventory.equipped, cid: s.profile.characterId }; }")
        oc2 = {c['name']: c for c in card_info(page, '.preset-sec--outfit')}
        if (mid_eq['hat'] == 'ht_santa' and mid_eq['top'] is None and os2['eq'] == EQ_A and os2['cid'] == 'cat'
                and oc2['겨울 코디']['meta'] == '지금 이 코디' and '겨울 코디' in ot2 and '입었어요' in ot2):
            ok('옷장에서 모자(산타)·상의를 바꾼 뒤 코디 프리셋 원탭 적용 → 옷 4부위 그대로 복원 · 캐릭터(고양이) 유지 · 「지금 이 코디」')
        else:
            bad('코디 프리셋 적용 이상: mid=%s after=%s toast=%s' % (mid_eq, os2, ot2))

        # 벗은 부위(null) 있는 코디 저장·적용
        page.click('.mini-item[data-act="wear-clear"][data-slot="glasses"]')
        page.wait_for_timeout(300)
        page.click('.mini-item[data-act="wear-clear"][data-slot="accessory"]')
        page.wait_for_timeout(340)
        page.fill('[data-field="outfitPresetName"]', '가벼운 코디')
        page.click('[data-form="outfit-preset-save"] button[type="submit"]')
        page.wait_for_timeout(460)
        os3 = page.evaluate("() => { const p = ND.App.getState().outfitPresets.find(x => x.name === '가벼운 코디'); return p ? p.equipped : null; }")
        page.click('.mini-item[data-act="wear-set"][data-id="gl_round"]')
        page.wait_for_timeout(320)
        page.click('.mini-item[data-act="wear-set"][data-id="ac_scarf"]')
        page.wait_for_timeout(340)
        clear_toasts(page)
        card_click(page, '.preset-sec--outfit', '가벼운 코디', 'outfit-preset-apply')
        page.wait_for_timeout(460)
        os3b = page.evaluate("() => ND.App.getState().inventory.equipped")
        if (os3 == {'hat': 'ht_straw', 'glasses': None, 'top': 'tp_knit', 'accessory': None} and os3b == os3):
            ok('안경·액세서리를 벗은 상태로 「가벼운 코디」 저장 → 다시 입힌 뒤 적용하면 벗어 둔 두 부위만 벗겨짐(4부위 반영)')
        else:
            bad('빈 슬롯 코디 저장·적용 이상: %s → %s' % (os3, os3b))

        # 세 번째(빈 이름 → 내 코디 1) + 4번째 거부
        clear_toasts(page)
        page.click('[data-form="outfit-preset-save"] button[type="submit"]')
        page.wait_for_timeout(440)
        ot4 = last_toast(page)
        onames = page.evaluate("() => ND.App.getState().outfitPresets.map(p => p.name)")
        clear_toasts(page)
        page.fill('[data-field="outfitPresetName"]', '네 번째 코디')
        page.click('[data-form="outfit-preset-save"] button[type="submit"]')
        page.wait_for_timeout(420)
        ot5 = last_toast(page)
        n5 = page.evaluate("() => ND.App.getState().outfitPresets.length")
        if onames == ['겨울 코디', '가벼운 코디', '내 코디 1'] and '내 코디 1' in ot4 and n5 == 3 and '최대 3개' in ot5:
            ok('코디 빈 이름 저장 → 「내 코디 1」 · 3개 초과 저장 → 거부 + 경고 토스트(최대 3개) · 목록 3개 유지')
        else:
            bad('코디 3개 제한 이상: %s / %s / n=%s / %s' % (onames, ot4, n5, ot5))

        # 같은 이름 덮어쓰기
        page.click('.mini-item[data-act="wear-set"][data-id="ht_beanie"]')
        page.wait_for_timeout(360)
        clear_toasts(page)
        page.fill('[data-field="outfitPresetName"]', '가벼운 코디')
        page.click('[data-form="outfit-preset-save"] button[type="submit"]')
        page.wait_for_timeout(460)
        ot6 = last_toast(page)
        os6 = page.evaluate("() => { const s = ND.App.getState(); const p = s.outfitPresets.find(x => x.name === '가벼운 코디'); return { n: s.outfitPresets.length, eq: p && p.equipped }; }")
        if os6['n'] == 3 and os6['eq'] and os6['eq']['hat'] == 'ht_beanie' and os6['eq']['glasses'] is None and os6['eq']['top'] == 'tp_knit' and '덮어썼어요' in ot6:
            ok('같은 이름 「가벼운 코디」로 다시 저장 → 덮어쓰기(개수 3 유지 · 새 착용(베레모) 반영 · 덮어썼어요 토스트)')
        else:
            bad('코디 덮어쓰기 이상: %s / %s' % (os6, ot6))

        # 미보유 코디 프리셋 방어
        page.evaluate("""([eqA]) => {
          const st = ND.App.getState();
          const raw = JSON.parse(JSON.stringify(st));
          ['hat','glasses','top','accessory'].forEach(k => { raw.inventory.equipped[k] = eqA[k]; });
          raw.inventory.owned = raw.inventory.owned.filter(x => x !== 'ht_reindeer');
          raw.outfitPresets = [{ id: 'op_miss', name: '루돌프 코디', equipped: { hat: 'ht_reindeer', glasses: 'gl_round', top: 'tp_santacoat', accessory: 'ac_bell' } }];
          const v = ND.Storage.validate(raw);
          ND.Storage.save(v.state); ND.App.setState(v.state);
        }""", [EQ_A])
        page.wait_for_timeout(420)
        oc7 = card_info(page, '.preset-sec--outfit')
        clear_toasts(page)
        card_click(page, '.preset-sec--outfit', '루돌프 코디', 'outfit-preset-apply')
        page.wait_for_timeout(460)
        ot7 = last_toast(page)
        os7 = page.evaluate("() => { const s = ND.App.getState(); return { eq: s.inventory.equipped, owned: s.inventory.owned.indexOf('ht_reindeer') }; }")
        if (len(oc7) == 1 and oc7[0]['meta'] == '1개 미보유' and os7['owned'] < 0
                and os7['eq']['hat'] == 'ht_straw' and os7['eq']['glasses'] == 'gl_round' and os7['eq']['top'] == 'tp_santacoat' and os7['eq']['accessory'] == 'ac_bell'
                and '루돌프 뿔' in ot7 and '빼고 입혔어요' in ot7):
            ok('미보유 아이템이 섞인 코디 프리셋: 카드 「1개 미보유」 · 적용 시 보유분 3부위만 입히고 모자는 기존 유지 · 「루돌프 뿔 … 빼고 입혔어요」 토스트')
        else:
            bad('미보유 코디 프리셋 방어 이상: cards=%s eq=%s toast=%s' % (oc7, os7, ot7))

        # 코디 삭제 (확인 → 제거)
        clear_toasts(page)
        card_click(page, '.preset-sec--outfit', '루돌프 코디', 'outfit-preset-delete')
        page.wait_for_timeout(340)
        omodal = page.evaluate("() => { const m = document.querySelector('.modal'); return m ? (m.querySelector('#modal-title') || {}).textContent || '' : ''; }")
        page.click('.modal [data-act="confirm-ok"]')
        page.wait_for_timeout(460)
        ot8 = last_toast(page)
        os8 = page.evaluate("() => ({ n: ND.App.getState().outfitPresets.length, cards: document.querySelectorAll('.preset-sec--outfit .preset-card').length, modal: !!document.querySelector('.modal') })")
        if '루돌프 코디' in omodal and os8['n'] == 0 and os8['cards'] == 0 and not os8['modal'] and '지웠어요' in ot8:
            ok('코디 프리셋 삭제 → 확인 모달(프리셋 이름) · 확인 후 카드·상태에서 제거 · 모달 닫힘 · 「지웠어요」 토스트')
        else:
            bad('코디 삭제 이상: modal=%s %s / %s' % (omodal, os8, ot8))

        # 스크린샷 (테스트용 증거)
        page.evaluate(SEED, {'cid': 'cat', 'eq': EQ_A, 'room': ROOM_XMAS, 'tab': 'room'})
        page.wait_for_timeout(320)
        page.fill('[data-field="roomPresetName"]', '크리스마스 방')
        page.click('[data-form="room-preset-save"] button[type="submit"]')
        page.wait_for_timeout(420)
        page.evaluate("""(room) => { const st = ND.App.getState(); Object.keys(room).forEach(k => { st.inventory.room[k] = room[k]; }); ND.Storage.save(st); ND.App.setState(st); }""", ROOM_CAFE)
        page.wait_for_timeout(300)
        page.fill('[data-field="roomPresetName"]', '카페 방')
        page.click('[data-form="room-preset-save"] button[type="submit"]')
        page.wait_for_timeout(420)
        page.fill('[data-field="roomPresetName"]', '')
        page.click('[data-form="room-preset-save"] button[type="submit"]')
        page.wait_for_timeout(420)
        page.evaluate("() => { document.getElementById('toast-root').innerHTML = ''; }")
        page.wait_for_timeout(120)
        page.query_selector('.preset-sec--room').screenshot(path=os.path.join(OUT, 'room-presets.png'))
        page.click('[data-act="char-tab"][data-tab="wear"]')
        page.wait_for_timeout(460)
        page.fill('[data-field="outfitPresetName"]', '겨울 코디')
        page.click('[data-form="outfit-preset-save"] button[type="submit"]')
        page.wait_for_timeout(420)
        page.click('.mini-item[data-act="wear-set"][data-id="ht_santa"]')
        page.wait_for_timeout(340)
        page.fill('[data-field="outfitPresetName"]', '산타 코디')
        page.click('[data-form="outfit-preset-save"] button[type="submit"]')
        page.wait_for_timeout(420)
        page.fill('[data-field="outfitPresetName"]', '')
        page.click('[data-form="outfit-preset-save"] button[type="submit"]')
        page.wait_for_timeout(420)
        page.evaluate("() => { document.getElementById('toast-root').innerHTML = ''; }")
        page.wait_for_timeout(120)
        page.query_selector('.preset-sec--outfit').screenshot(path=os.path.join(OUT, 'outfit-presets.png'))

        # ── 3. 레이아웃 넘침 (390 · 320) ──
        print('· 3. 레이아웃 넘침 (390×844 · 320×568 · 긴 이름 20자 포함)')
        LONG_JS = """() => {
          const st = ND.App.getState();
          const now = new Date().toISOString();
          st.roomPresets = []; st.outfitPresets = [];
          const longRoom = '아주아주아주아주아주아주아주긴방이름이에요'.slice(0, 20);
          const longFit = '아주아주아주아주아주아주아주긴코디이름이에요'.slice(0, 20);
          ['LONG', 'SHORT', 'LONG'].forEach((kind, i) => {
            st.roomPresets.push({ id: 'rp_l' + i, name: kind === 'LONG' ? longRoom : '짧은 방', room: ND.Logic.roomPresetSnapshot(st), createdAt: now, updatedAt: now });
            st.outfitPresets.push({ id: 'op_l' + i, name: kind === 'LONG' ? longFit : '짧은 코디', equipped: ND.Logic.outfitPresetSnapshot(st), createdAt: now, updatedAt: now });
          });
          ND.App.ui.charTab = 'room';
          ND.App.setState(st);
        }"""
        PH_FIT = """(scope) => {
          const inp = document.querySelector(scope + ' .preset-save__input');
          const btn = document.querySelector(scope + ' .preset-save__btn');
          if (!inp || !btn) return null;
          const cs = getComputedStyle(inp); const cv = document.createElement('canvas').getContext('2d');
          cv.font = cs.fontWeight + ' ' + cs.fontSize + ' ' + cs.fontFamily;
          const ir = inp.getBoundingClientRect(), br = btn.getBoundingClientRect();
          return { ph: inp.placeholder, w: Math.round(cv.measureText(inp.placeholder).width), avail: inp.clientWidth - 26,
                   fit: cv.measureText(inp.placeholder).width <= inp.clientWidth - 26,
                   overlap: !(ir.right <= br.left + 1 || ir.bottom <= br.top + 1 || br.right <= ir.left + 1 || br.bottom <= ir.top + 1) };
        }"""
        ROW_ALIGN = """(scope) => {
          const cards = Array.from(document.querySelectorAll(scope + ' .preset-card'));
          const rows = {};
          cards.forEach(c => { const r = c.getBoundingClientRect(); const a = c.querySelector('.set-card__actions').getBoundingClientRect();
            const key = Math.round(r.top / 4) + '';
            (rows[key] = rows[key] || []).push({ top: Math.round(r.top), h: Math.round(r.height), actTop: Math.round(a.top), nameH: Math.round(c.querySelector('.set-card__name').getBoundingClientRect().height),
              actBottom: Math.round(a.bottom), right: Math.round(r.right), vw: window.innerWidth, over: c.querySelector('.set-card__actions .btn:last-child').getBoundingClientRect().right > r.right + 0.5 }); });
          let aligned = true, within = true, anyMulti = false;
          Object.values(rows).forEach(row => { if (row.length > 1) {
            if (row.some(x => x.actTop !== row[0].actTop || x.h !== row[0].h)) aligned = false;
            if (row.some(x => x.nameH > 24)) anyMulti = true; } });
          cards.forEach(c => { const r = c.getBoundingClientRect(); if (r.right > window.innerWidth + 1) within = false; });
          return { cards: cards.length, aligned: aligned, within: within, anyMulti: anyMulti, over: cards.some(c => c.querySelector('.set-card__actions .btn:last-child').getBoundingClientRect().right > c.getBoundingClientRect().right + 0.5) };
        }"""
        for w, h in ((390, 844), (320, 568)):
            page.set_viewport_size({'width': w, 'height': h})
            page.evaluate(SEED, {'cid': 'bear', 'eq': EQ_A, 'room': ROOM_XMAS, 'tab': 'room'})
            page.wait_for_timeout(280)
            # 비어 있을 때(0/3) 입력칸 안내 문구가 입력칸 폭에 맞게 다 보이는지
            ph_r0 = page.evaluate(PH_FIT, '.preset-sec--room')
            page.evaluate(LONG_JS)
            page.wait_for_timeout(400)
            ph_r3 = page.evaluate(PH_FIT, '.preset-sec--room')
            over_room = page.evaluate(CLIP_CHECK)
            align_room = page.evaluate(ROW_ALIGN, '.preset-sec--room')
            page.click('[data-act="char-tab"][data-tab="wear"]')
            page.wait_for_timeout(420)
            over_wear = page.evaluate(CLIP_CHECK)
            align_wear = page.evaluate(ROW_ALIGN, '.preset-sec--outfit')
            ph_o3 = page.evaluate(PH_FIT, '.preset-sec--outfit')
            bads = over_room['over'] + over_wear['over'] + over_room['cards'] + over_wear['cards']
            if (over_room['sw'] <= over_room['cw'] + 1 and over_wear['sw'] <= over_wear['cw'] + 1 and not bads):
                ok('%d×%d 넘침 0 (방 꾸미기 + 내 방 프리셋 3개 · 옷장 + 내 코디 프리셋 3개 · 20자 긴 이름)' % (w, h))
            else:
                bad('%d×%d 넘침 %s sw=%s/%s %s/%s' % (w, h, bads[:4], over_room['sw'], over_room['cw'], over_wear['sw'], over_wear['cw']))
            if (ph_r0 and ph_r0['fit'] and not ph_r0['overlap'] and ph_r3 and ph_r3['fit'] and ph_o3 and ph_o3['fit'] and not ph_r3['overlap'] and not ph_o3['overlap']):
                ok('%d×%d 입력칸 안내 문구가 폭 안에 모두 표시 (0/3 「%s」 · 3/3 「%s」) · 입력칸과 저장 버튼 겹침 없음' % (w, h, ph_r0['ph'], ph_r3['ph']))
            else:
                bad('%d×%d 입력칸 안내 이상: r0=%s r3=%s o3=%s' % (w, h, ph_r0, ph_r3, ph_o3))
            if (align_room['aligned'] and align_room['within'] and not align_room['over'] and align_wear['aligned'] and align_wear['within'] and not align_wear['over'] and align_room['anyMulti'] and align_wear['anyMulti']):
                ok('%d×%d 긴 이름·짧은 이름이 한 줄에 섞여도 카드 높이·적용/삭제 버튼 줄이 가지런히 정렬 (방·코디 모두 이름 2줄 이상 줄바꿈 확인)' % (w, h))
            else:
                bad('%d×%d 카드 정렬 이상: room=%s outfit=%s' % (w, h, align_room, align_wear))
        page.set_viewport_size({'width': 390, 'height': 844})
        page.wait_for_timeout(180)

        # ── 4. dist 단일 파일 ──
        print('· 4. dist 단일 파일 (프리셋 저장·미리보기·적용)')
        dist_dir = os.path.join(ROOT, 'dist')
        dhttp = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=dist_dir))
        dbase = 'http://127.0.0.1:%d/' % dhttp.server_address[1]
        threading.Thread(target=dhttp.serve_forever, daemon=True).start()
        derr, dfail = [], []
        dpage = ctx.new_page()
        dpage.on('pageerror', lambda e: derr.append(str(e)))
        dpage.on('console', lambda m: derr.append(m.text) if (m.type == 'error' and 'HTTP response code' not in m.text) else None)
        dpage.on('requestfailed', lambda r: dfail.append(r.url))
        dpage.goto(dbase + 'noah-daily.html', wait_until='networkidle')
        dpage.wait_for_timeout(400)
        dver = dpage.evaluate('() => ND.APP.version')
        dpage.evaluate(SEED, {'cid': 'cat', 'eq': EQ_A, 'room': ROOM_XMAS, 'tab': 'room'})
        dpage.wait_for_timeout(320)
        dpage.click('.nav-item[data-tab="character"]')
        dpage.wait_for_timeout(460)
        dpage.fill('[data-field="roomPresetName"]', '단일 방')
        dpage.click('[data-form="room-preset-save"] button[type="submit"]')
        dpage.wait_for_timeout(460)
        dinfo = dpage.evaluate("""async () => {
          const cards = Array.from(document.querySelectorAll('.preset-sec--room .preset-card'));
          const c = cards[cards.length - 1];
          if (!c) return { ok: false };
          const svg = c.querySelector('svg.room-svg');
          const imgs = svg ? Array.from(svg.querySelectorAll('image')) : [];
          const hrefs = imgs.map(i => i.getAttribute('href') || '');
          const loaded = await Promise.all(hrefs.map(h => new Promise(res => { const im = new Image(); im.onload = () => res(im.naturalWidth > 0); im.onerror = () => res(false); im.src = h; })));
          c.querySelector('.set-card__actions [data-act="room-preset-apply"]').click();
          await new Promise(r => setTimeout(r, 420));
          const st = ND.App.getState();
          const stage = document.querySelector('.room-stage .room-bg');
          return { ok: true, n: imgs.length, dataUri: hrefs.length > 0 && hrefs.every(h => h.indexOf('data:image/webp;base64,') === 0),
                   loaded: loaded.every(Boolean), room: st.inventory.room, presetN: st.roomPresets.length,
                   stageData: stage ? (stage.getAttribute('href') || '').indexOf('data:image/webp;base64,') === 0 : false, ver: ND.APP.version };
        }""")
        dpage.click('[data-act="char-tab"][data-tab="wear"]')
        dpage.wait_for_timeout(440)
        dpage.fill('[data-field="outfitPresetName"]', '단일 코디')
        dpage.click('[data-form="outfit-preset-save"] button[type="submit"]')
        dpage.wait_for_timeout(440)
        doinfo = dpage.evaluate("""async () => {
          const c = document.querySelector('.preset-sec--outfit .preset-card');
          if (!c) return { ok: false };
          const svg = c.querySelector('svg.portrait-svg');
          const imgs = svg ? Array.from(svg.querySelectorAll('image')) : [];
          const hrefs = imgs.map(i => i.getAttribute('href') || '');
          const loaded = await Promise.all(hrefs.map(h => new Promise(res => { const im = new Image(); im.onload = () => res(im.naturalWidth === 800); im.onerror = () => res(false); im.src = h; })));
          const wear = Array.from(svg ? svg.querySelectorAll('image.wear-art') : []).map(i => i.getAttribute('href') || '');
          return { ok: true, n: imgs.length, wear: wear.length, wearData: wear.every(h => h.indexOf('data:image/webp;base64,') === 0),
                   loaded: loaded.every(Boolean), eq: ND.App.getState().outfitPresets[0] && ND.App.getState().outfitPresets[0].equipped };
        }""")
        if (dver == '1.35.0' and dinfo.get('ok') and dinfo['n'] == 12 and dinfo['dataUri'] and dinfo['loaded']
                and dinfo['room'] == ROOM_XMAS and dinfo['presetN'] == 1 and dinfo['stageData'] and dinfo['ver'] == '1.35.0'):
            ok('dist 단일 파일: 방 프리셋 저장 → 썸네일 %d장(방 배경·가구 6·캐릭터·착용 4) 모두 data URI 로드 · 적용 즉시 반영(무대 배경도 data URI)' % (dinfo['n'] if dinfo.get('ok') else 0))
        else:
            bad('dist 방 프리셋 이상: ver=%s %s' % (dver, dinfo))
        if doinfo.get('ok') and doinfo['wear'] == 4 and doinfo['wearData'] and doinfo['loaded'] and doinfo['eq'] == EQ_A:
            ok('dist 단일 파일: 코디 프리셋 저장 → 초상 썸네일(캐릭터+착용 4종) 모두 data URI 로드(800×800)')
        else:
            bad('dist 코디 프리셋 이상: %s' % doinfo)
        if not derr and not dfail:
            ok('dist 단일 파일: 페이지 오류 0 · 실패한 요청 0')
        else:
            bad('dist 오류: err=%s fail=%s' % (derr[:3], dfail[:3]))
        dpage.close()
        dhttp.shutdown()

        if not errs:
            ok('콘솔 오류 0')
        else:
            bad('콘솔 오류 %d: %s' % (len(errs), errs[:3]))
        if not page_errs:
            ok('페이지 오류 0')
        else:
            bad('페이지 오류: %s' % page_errs[:3])
        missing_req = [u for u in failed if 'favicon' not in u]
        if not missing_req:
            ok('실패한 요청 0')
        else:
            bad('실패한 요청: %s' % missing_req[:3])
        b.close()
    httpd.shutdown()


def main():
    static_checks()
    browser_checks()
    print('=' * 62)
    print('스크린샷: %s' % OUT)
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print('  ✗ ' + i)
        sys.exit(1)
    print('1.11.0 신규 검증 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
