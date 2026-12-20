#!/usr/bin/env python3
"""정적 검증: JS 문법(esprima), HTML/CSS 참조 무결성, 매니페스트·서비스워커 캐시 일치, 데이터 무결성."""
import json
import os
import re
import sys
import glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ERRORS = []
WARNS = []
OK = []


def err(msg):
    ERRORS.append(msg)


def warn(msg):
    WARNS.append(msg)


def ok(msg):
    OK.append(msg)


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


# 1) JS 문법
try:
    import esprima
except ImportError:
    esprima = None

js_files = sorted(glob.glob(os.path.join(ROOT, 'js', '*.js'))) + [os.path.join(ROOT, 'sw.js')]
if esprima:
    for f in js_files:
        src = read(f)
        try:
            esprima.parseScript(src)
            ok('JS 문법 OK · %s' % os.path.relpath(f, ROOT))
        except Exception as e:
            err('JS 문법 오류 · %s: %s' % (os.path.relpath(f, ROOT), e))
else:
    warn('esprima 미설치 — JS 문법 검사를 건너뜁니다')

# 2) HTML 참조
html = read(os.path.join(ROOT, 'index.html'))
refs = re.findall(r'(?:src|href)="([^"#:]+\.(?:js|css|png|json|svg))"', html)
for r in refs:
    if r.startswith('http'):
        continue
    path = os.path.join(ROOT, r)
    if not os.path.exists(path):
        err('HTML 참조 파일 없음: %s' % r)
ok('HTML 참조 %d개 확인' % len(refs))

# 아이콘/매니페스트 참조
for m in re.findall(r'<link[^>]+href="([^"]+)"', html):
    if m.endswith('.png') and not os.path.exists(os.path.join(ROOT, m)):
        err('링크된 이미지 없음: %s' % m)

# 3) CSS 참조 클래스가 JS에서 쓰이는지 (간단 점검: 주요 클래스 존재)
css = read(os.path.join(ROOT, 'css', 'style.css'))
for cls in ['.bottom-nav', '.task-row', '.cal-cell', '.shop-item', '.mood-btn', '.hero', '.onboard', '.modal-backdrop']:
    if cls not in css:
        err('CSS에 %s 스타일이 없습니다' % cls)

# 4) 매니페스트
try:
    man = json.loads(read(os.path.join(ROOT, 'manifest.json')))
    for icon in man.get('icons', []):
        if not os.path.exists(os.path.join(ROOT, icon['src'])):
            err('매니페스트 아이콘 없음: %s' % icon['src'])
    if man.get('start_url', '').startswith('http'):
        warn('start_url이 절대 주소입니다')
    ok('manifest.json OK (아이콘 %d개)' % len(man.get('icons', [])))
except Exception as e:
    err('manifest.json 오류: %s' % e)

# 5) 서비스워커 캐시 목록
sw = read(os.path.join(ROOT, 'sw.js'))
cache_block = re.search(r'const SHELL = \[(.*?)\];', sw, re.S)
if not cache_block:
    err('sw.js에서 SHELL 캐시 목록을 찾지 못했습니다')
else:
    entries = re.findall(r"'([^']+)'", cache_block.group(1))
    for e in entries:
        p = e.lstrip('./')
        if p in ('', 'index.html'):
            continue
        if not os.path.exists(os.path.join(ROOT, p)):
            err('서비스워커 캐시 대상 없음: %s' % e)
    ok('서비스워커 캐시 %d개 확인' % len(entries))

# 6) HTML에 로드되는 JS가 캐시 목록에 있는지
loaded = re.findall(r'<script src="(js/[^"]+)"', html)
for l in loaded:
    if l not in sw:
        warn('서비스워커 캐시에 %s 없음' % l)

# 7) index.html id 참조 (app.js에서 쓰는 id가 존재하는지)
appjs = read(os.path.join(ROOT, 'js', 'app.js'))
DYNAMIC_IDS = {'important-section', 'ob-name', 'ob-task', 'weekly-report',
                'focus-link', 'focus-link-sub', 'focus-link-time', 'focus-link-title',
                'focus-ring', 'focus-state', 'focus-time', 'focus-task', 'focus-taskname',
                'focus-toggle', 'focus-toggle-label'}
ids_used = set(re.findall(r"\$\('#([a-zA-Z0-9_-]+)'", appjs)) | set(re.findall(r"getElementById\('([^']+)'\)", appjs))
ids_used -= DYNAMIC_IDS
ids_defined = set(re.findall(r'id="([^"]+)"', html))
missing = sorted(i for i in ids_used if i not in ids_defined)
if missing:
    err('HTML에 없는 id 참조: %s' % ', '.join(missing))
else:
    ok('스크립트가 참조하는 id %d개 모두 존재' % len(ids_used))

# 8) 데이터 무결성 (Node 없이 V8로 실행)
try:
    from py_mini_racer import MiniRacer
    ctx = MiniRacer()
    ctx.eval('var window = { localStorage: null }; var document = {createElement:function(){return {};}};')
    for f in ['js/data.js', 'js/storage.js', 'js/logic.js', 'js/characters.js']:
        ctx.eval(read(os.path.join(ROOT, f)))
    res = ctx.eval('''(function(){
      var ND = window.ND;
      var ids = {}, dup = [];
      ND.SHOP.forEach(function(it){ if(ids[it.id]) dup.push(it.id); ids[it.id]=true;
        if (it.price < 0) dup.push('가격오류:'+it.id);
        if (it.unlockLevel < 1 || it.unlockLevel > ND.LEVEL.max) dup.push('레벨오류:'+it.id);
      });
      var slots = {}, badSlot = [];
      ND.SHOP.forEach(function(it){
        if (['hat','glasses','top','accessory'].indexOf(it.cat) >= 0 && it.slot !== it.cat) badSlot.push(it.id);
        var allowed = {furniture:['bed','desk','chair','light','decorA','decorB'],
                       wallpaper:['wallpaper'], floor:['floor'], background:['background'], theme:['theme'],
                       hat:['hat'], glasses:['glasses'], top:['top'], accessory:['accessory']}[it.cat];
        if (!allowed || allowed.indexOf(it.slot) < 0) badSlot.push(it.id);
      });
      var achv = {};
      ND.ACHIEVEMENTS.forEach(function(a){ if(achv[a.id]) dup.push('achv:'+a.id); achv[a.id]=true; if(!a.check) dup.push('check없음:'+a.id); });
      var cats = ND.CATEGORIES.map(function(c){return c.id;});
      var starter = ND.SHOP.filter(function(i){return i.starter;}).map(function(i){return i.id;});
      var st = ND.createState();
      var missingStarter = starter.filter(function(id){ return st.inventory.owned.indexOf(id) < 0; });
      var lv = ND.levelInfo(0);
      var lv2 = ND.levelInfo(ND.xpForLevel(10));
      return JSON.stringify({dup:dup, badSlot:badSlot, missingStarter:missingStarter,
        level0:lv.level, into0:lv.into, levelAt10:lv2.level, items:ND.SHOP.length,
        achv:ND.ACHIEVEMENTS.length, chars:ND.CHARACTERS.length,
        xp10:ND.xpForLevel(10), need: ND.levelNeed(1),
        starterCount: starter.length, owned: st.inventory.owned.length});
    })()''')
    data = json.loads(res)
    if data['dup']:
        err('데이터 중복/오류: %s' % ', '.join(data['dup']))
    if data['badSlot']:
        err('슬롯 정의 오류: %s' % ', '.join(data['badSlot']))
    if data['missingStarter']:
        err('기본 지급 아이템 누락: %s' % ', '.join(data['missingStarter']))
    if data['level0'] != 1:
        err('레벨 계산 오류: xp0 → Lv.%s' % data['level0'])
    if data['levelAt10'] != 10:
        err('레벨 계산 오류: xp%d → Lv.%s' % (data['xp10'], data['levelAt10']))
    if data['chars'] != 5:
        err('캐릭터가 5종이 아닙니다: %s' % data['chars'])
    ok('데이터: 아이템 %d·업적 %d·캐릭터 %d·기본지급 %d' % (
        data['items'], data['achv'], data['chars'], data['starterCount']))
except Exception as e:
    err('V8 데이터 검증 실패: %s' % e)

# 9) 필수 기능 마커
markers = {
    '온보딩': ['onboardStep', 'finishOnboarding', '첫 번째 할 일'],
    '할일 CRUD': ['saveTask', 'deleteTask', 'toggleTask'],
    '반복': ['matchesRepeat', 'repeatLabel', 'isSeries'],
    '습관': ['saveHabit', 'toggleHabit', 'habitStreak'],
    '보상 중복방지': ['awardOnce', 'hasAward', 'ledger'],
    '기분/일기': ['setMood', 'setNote'],
    '통계': ['overview', 'weekBars'],
    '업적': ['evaluateAchievements', 'ACHIEVEMENTS'],
    '상점': ['buyItem', 'shopItemState'],
    '방꾸미기': ['equipRoom', 'resetRoom'],
    '백업': ['exportJSON', 'parseBackup', 'applyRestore'],
    '알림': ['Notification', 'dueNotifications'],
    '효과음': ['AudioContext', 'play'],
    '테마': ['applyTheme', 'data-mode', 'data-accent'],
    '애니메이션 감소': ['data-anim', 'reduced'],
    'PWA': ['serviceWorker', 'beforeinstallprompt'],
}
alljs = appjs + read(os.path.join(ROOT, 'js', 'logic.js')) + read(os.path.join(ROOT, 'js', 'storage.js')) + \
    read(os.path.join(ROOT, 'js', 'characters.js')) + read(os.path.join(ROOT, 'js', 'sound.js')) + html
for name, keys in markers.items():
    missing_k = [k for k in keys if k not in alljs]
    if missing_k:
        err('기능 누락 [%s]: %s' % (name, ', '.join(missing_k)))
    else:
        ok('기능 확인: %s' % name)

# 10) FAB/탭/모달 data-act 연결 (app.js ACTIONS에 존재하는지)
acts_used = set(re.findall(r'data-act="([a-zA-Z0-9_-]+)"', appjs))
acts_defined = set(re.findall(r"'([a-zA-Z0-9_-]+)':\s*function", appjs)) | set(re.findall(r'([a-zA-Z0-9_-]+):\s*function', appjs))
missing_acts = sorted(a for a in acts_used if a not in acts_defined and a not in ('modal-backdrop',))
if missing_acts:
    err('처리되지 않는 data-act: %s' % ', '.join(missing_acts))
else:
    ok('data-act 핸들러 %d개 연결 확인' % len(acts_used))

# 11) HTML 기본 구조
for must in ['<html lang="ko"', 'viewport', 'manifest.json', 'js/app.js', 'css/style.css', 'bottom-nav']:
    if must not in html:
        err('index.html 필수 요소 없음: %s' % must)
ok('index.html 기본 구조 확인')

# 12) 1.1.0 확장: 결산·목표·테마·아이템·세트
try:
    ctx2 = MiniRacer()
    ctx2.eval('var window = { localStorage: null }; var document = {createElement:function(){return {};}};')
    for f in ['js/data.js', 'js/storage.js', 'js/logic.js', 'js/characters.js']:
        ctx2.eval(read(os.path.join(ROOT, f)))
    res = ctx2.eval('''(function(){
      var ND = window.ND;
      var out = {err: []};
      var pal = Object.keys(ND.PALETTES);
      out.palettes = pal;
      out.paletteKeysOk = pal.every(function(id){
        var p = ND.PALETTES[id];
        return ['brand','strong','soft','tint','ink','onBrand'].every(function(k){ return p.light[k] && p.dark[k]; });
      });
      out.themes = ND.SHOP.filter(function(i){return i.cat==='theme';}).length;
      out.themeMatch = ND.SHOP.filter(function(i){return i.cat==='theme';}).every(function(i){ return !!ND.PALETTES[i.themeId]; });
      out.newItems = ND.SHOP.filter(function(i){return i.isNew;}).length;
      out.items = ND.SHOP.length;
      out.cats = {};
      ND.SHOP.filter(function(i){return i.isNew;}).forEach(function(i){ out.cats[i.cat] = (out.cats[i.cat]||0)+1; });
      out.sets = ND.ROOM_SETS.length;
      out.setBad = [];
      ND.ROOM_SETS.forEach(function(s){
        Object.keys(s.items).forEach(function(slot){
          var it = ND.itemById(s.items[slot]);
          if (!it || it.slot !== slot) out.setBad.push(s.id+':'+slot);
        });
      });
      out.templates = ND.HABIT_TEMPLATES.length;
      out.tplBad = ND.HABIT_TEMPLATES.filter(function(t){
        return !t.title || !t.days.length || !ND.categoryById(t.category).id;
      }).map(function(t){return t.id;});
      var fresh = ND.createState();
      out.defaults = {goals: Array.isArray(fresh.goals) && fresh.goals.length===0,
        roomSet: Object.prototype.hasOwnProperty.call(fresh.inventory, 'roomSet'),
        reviewSeen: !!fresh.meta.reviewSeen};

      /* 결산 계산 샘플 */
      var st = ND.createState(); st.onboarded = true;
      st.profile = {nickname:'', characterId:'rabbit', characterName:'몽글'};
      function task(date, title, cat, done){
        st.tasks.push({id:'t_'+date+'_'+title, title:title, date:date, time:null, priority:'normal', category:cat,
          memo:'', done:!!done, doneAt: done?date+'T09:00:00.000Z':null, notify:false, createdAt:date+'T08:00:00.000Z',
          updatedAt:date+'T09:00:00.000Z', repeat:null, seriesId:null, isSeries:false});
      }
      task('2026-03-10','a','work',true);
      task('2026-03-11','b','work',true);
      task('2026-07-05','c','health',false);
      task('2027-01-02','d','work',true);  /* 다른 해 */
      ND.Logic.saveHabit(st, {title:'테스트 습관', days:[0,1,2,3,4,5,6], category:'health'});
      st.habits[0].createdAt = '2026-01-01T00:00:00.000Z';
      for (var d=1; d<=5; d++){
        var kk = '2026-03-0'+d;
        st.habitLog[ND.Logic.habitKey(st.habits[0].id, kk)] = {done:true, doneAt: kk+'T09:00:00.000Z'};
      }
      st.logs['2026-05-01'] = {mood:5, note:'', updatedAt:'2026-05-01T10:00:00.000Z'};
      st.logs['2026-05-02'] = {mood:2, note:'힘든 날', updatedAt:'2026-05-02T10:00:00.000Z'};
      st.logs['2026-06-01'] = {mood:null, note:'한 줄', updatedAt:'2026-06-01T10:00:00.000Z'};
      st.achievements['first_task'] = {at:'2026-03-10T09:30:00.000Z', seen:true};
      st.inventory.owned.push('ht_santa');

      var rv = ND.Logic.yearReview(st, 2026);
      out.review = {done:rv.tasks.done, total:rv.tasks.total, bestMonth:rv.bestMonth&&rv.bestMonth.month,
        topCat:rv.topCategory&&rv.topCategory.id, topCatCount:rv.topCategory&&rv.topCategory.count,
        diaries:rv.diaries, moods:rv.moods.total, topMood:rv.moods.top&&rv.moods.top.value,
        streak:rv.habits.bestStreak, achv:rv.achievementCount, active:rv.activeDays, spent:rv.spent.wear,
        has:rv.hasData, records:rv.records};
      out.reviewLine = ND.Logic.reviewLine(rv, st).text;
      out.seasonDec = ND.Logic.seasonState('2026-12-13');
      out.seasonJan = ND.Logic.seasonState('2027-01-05');
      out.seasonOff = ND.Logic.seasonState('2026-11-05');
      out.review2027 = ND.Logic.yearReview(st, 2027).tasks.done;

      /* 목표 */
      var gs = ND.createState(); gs.onboarded = true;
      gs.profile = {nickname:'', characterId:'rabbit', characterName:'몽글'};
      ND.Logic.saveHabit(gs, {title:'물 2L', days:[0,1,2,3,4,5,6], category:'health'});
      gs.habits[0].createdAt = '2026-03-01T00:00:00.000Z';
      for (var i=0;i<5;i++){ gs.habitLog[ND.Logic.habitKey(gs.habits[0].id,'2026-03-0'+(i+1))] = {done:true, doneAt:'2026-03-0'+(i+1)+'T09:00:00.000Z'}; }
      gs.tasks.push({id:'tg1', title:'건강 검진', date:'2026-04-01', time:null, priority:'normal', category:'health',
        memo:'', done:true, doneAt:'2026-04-01T09:00:00.000Z', notify:false, createdAt:'2026-03-01T09:00:00.000Z', updatedAt:'2026-04-01T09:00:00.000Z', repeat:null, seriesId:null, isSeries:false});
      var g1 = ND.Logic.saveGoal(gs, {title:'건강 챙기지',category:'health',reason:'올해는 건강',dueDate:'2026-12-31',habitIds:[gs.habits[0].id],linkCategory:true,progressMode:'auto',manual:0});
      gs.goals[0].createdAt = '2026-03-01T00:00:00.000Z';
      var gp = ND.Logic.goalProgress(gs, gs.goals[0], '2026-12-13');
      out.goal1 = {ok:g1.ok, percent:gp.percent, src:gp.source, hd:gp.habitDone, hs:gp.habitScheduled, td:gp.taskDone, tt:gp.taskTotal};
      ND.Logic.setGoalManual(gs, gs.goals[0].id, 60);
      out.goalManual = ND.Logic.goalProgress(gs, gs.goals[0], '2026-12-13').percent;
      out.goalDone = ND.Logic.toggleGoalDone(gs, gs.goals[0].id).done;
      out.goalDonePct = ND.Logic.goalProgress(gs, gs.goals[0], '2026-12-13').percent;
      gs.goals = [];
      var a1 = ND.Logic.saveGoal(gs, {title:'첫째',category:'health',habitIds:[gs.habits[0].id],linkCategory:false});
      var a2 = ND.Logic.saveGoal(gs, {title:'둘째',category:'self'});
      var a3 = ND.Logic.saveGoal(gs, {title:'셋째',category:'self'});
      var a4 = ND.Logic.saveGoal(gs, {title:'넷째',category:'self'});
      out.goalLimit = {a1:a1.ok, a2:a2.ok, a3:a3.ok, a4:a4.ok, err:(a4.errors||[])[0]||''};
      out.goalDel = ND.Logic.deleteGoal(gs, a3.id).ok && gs.goals.length===2;
      var gu = ND.Logic.saveGoal(gs, {id:a2.id, title:'둘째 목표 수정', category:'self', dueDate:'2027-06-30', habitIds:[]});
      out.goalUpdate = {ok:gu.ok, created:gu.created, title:(ND.Logic.goalById(gs,a2.id)||{}).title, due:(ND.Logic.goalById(gs,a2.id)||{}).dueDate};

      /* 추천 습관 */
      var hs0 = ND.createState(); hs0.onboarded = true;
      var ta = ND.Logic.addHabitFromTemplate(hs0, 'water');
      var tb = ND.Logic.addHabitFromTemplate(hs0, 'water');
      out.tpl = {first:ta.ok, dup:tb.duplicate, count:hs0.habits.length};

      /* 방 테마 세트 */
      var rs = ND.createState(); rs.onboarded = true;
      var m1 = ND.Logic.applyRoomSet(rs, 'spring');
      ['bg_blossom','wp_petal','fl_grass','fd_decor_petal'].forEach(function(id){ rs.inventory.owned.push(id); });
      var m2 = ND.Logic.applyRoomSet(rs, 'spring');
      out.roomSet = {missing:(m1.missing||[]).length, ok2:m2.ok, bg:rs.inventory.room.background, wp:rs.inventory.room.wallpaper, set:rs.inventory.roomSet, active:ND.Logic.roomSetStatus(rs,'spring').active};

      /* 백업 왕복 (목표·세트 포함) */
      gs.inventory.owned.push('bg_blossom','wp_petal','fl_grass','fd_decor_petal');
      ND.Logic.applyRoomSet(gs, 'spring');
      var payload = ND.Storage.exportJSON(gs);
      var parsed = ND.Storage.parseBackup(payload.text);
      out.backup = {ok:parsed.ok, goals:parsed.summary&&parsed.summary.goals, roomSet:parsed.state&&parsed.state.inventory.roomSet,
        goalTitle:parsed.state&&parsed.state.goals[0]&&parsed.state.goals[0].title, habits:parsed.state&&parsed.state.goals[0].habitIds.length};
      /* 예전 백업(목표·세트 없음) 호환 */
      var oldObj = {app:'NOAH Daily', schemaVersion:1, onboarded:true, tasks:[], habits:[], logs:{}, ledger:{}, occurrences:{}, habitLog:{}, progress:{xp:0,points:0}, settings:{accent:'peach'}, inventory:{owned:[],equipped:{},room:{}}};
      var oldRes = ND.Storage.validate(oldObj);
      out.oldBackup = {ok:oldRes.ok, goals:oldRes.state.goals.length, roomSet:oldRes.state.inventory.roomSet, accent:oldRes.state.settings.accent};
      /* 원장 날짜 보존 (새로고침 후 결산 정확도) */
      var lt = ND.Storage.validate({app:'NOAH Daily', tasks:[], ledger:{'task:a':{xp:10, points:5, kind:'task', reason:'a', date:'2026-03-10', at:'2026-03-10T09:00:00.000Z'}},
        habits:[], logs:{}, occurrences:{}, habitLog:{}, progress:{xp:10,points:5}, settings:{}, inventory:{owned:[]}});
      out.ledgerDate = lt.state && lt.state.ledger['task:a'] ? lt.state.ledger['task:a'].date : null;
      return JSON.stringify(out);
    })()''')
    d2 = json.loads(res)
    if len(d2['palettes']) != 10:
        err('컬러 테마가 10종이 아닙니다: %s' % len(d2['palettes']))
    elif not d2['paletteKeysOk']:
        err('테마 팔레트에 필수 색상 키가 빠졌습니다')
    else:
        ok('컬러 테마 10종 팔레트 (라이트/다크 7키)')
    for pid in d2['palettes']:
        if ('html[data-accent="%s"]' % pid) not in css:
            err('CSS에 %s 테마 규칙이 없습니다' % pid)
        if ('html[data-mode="dark"][data-accent="%s"]' % pid) not in css:
            err('CSS에 %s 다크 테마 규칙이 없습니다' % pid)
    ok('CSS 컬러 테마 규칙 확인 (%d종)' % len(d2['palettes']))
    if d2['themes'] != 10 or not d2['themeMatch']:
        err('테마 상점 항목이 팔레트 10종과 맞지 않습니다: %s' % d2['themes'])
    else:
        ok('테마 상점 10종 ↔ 팔레트 연결')
    if d2['items'] < 98 or d2['newItems'] < 40:
        err('아이템 수 부족: 전체 %s · 신규 %s' % (d2['items'], d2['newItems']))
    else:
        ok('상점 아이템 전체 %d종 · 신규 %d종' % (d2['items'], d2['newItems']))
    ok('신규 아이템 카테고리: %s' % ', '.join('%s %d' % (k, v) for k, v in sorted(d2['cats'].items())))
    chjs = read(os.path.join(ROOT, 'js', 'characters.js'))
    datjs = read(os.path.join(ROOT, 'js', 'data.js'))
    arts = re.findall(r"art: '([a-zA-Z]+)'", datjs)
    # 1.9.0/1.9.1: 가구(40)는 assets/furniture/*.webp, 착용 아이템(모자·안경·상의·액세서리 39)은 1.9.1부터
    # 캐릭터별 perchar 5종×39종 assets/wearables/<cid>/<art>.webp (공용 폴백 assets/wearables/<art>.webp 도 유지),
    # 방 배경 9종(기본 3 + 계절 6)은 assets/rooms/*.webp, 나머지(벽지·바닥)는 characters.js 레이어로 구현되어 있습니다.
    furn_arts = set(re.findall(r"cat: 'furniture'[^}]*art: '([a-zA-Z]+)'", datjs))
    wear_arts = set(re.findall(r"cat: '(?:hat|glasses|top|accessory)'[^}]*art: '([a-zA-Z]+)'", datjs))
    wear_cids = ('rabbit', 'cat', 'dog', 'bear', 'fox')
    missing_art = []
    for a in set(arts):
        if a in furn_arts:
            if not os.path.exists(os.path.join(ROOT, 'assets', 'furniture', a + '.webp')):
                missing_art.append(a)
        elif a in wear_arts:
            if not os.path.exists(os.path.join(ROOT, 'assets', 'wearables', a + '.webp')):
                missing_art.append(a)
            for cid in wear_cids:
                if not os.path.exists(os.path.join(ROOT, 'assets', 'wearables', cid, a + '.webp')):
                    missing_art.append(cid + '/' + a)
        elif ("'" + a + "'") not in chjs and (a + ':') not in chjs:
            missing_art.append(a)
    room_keys = ('bg_room', 'bg_blossom', 'bg_night', 'bg_forest', 'bg_beach', 'bg_xmas', 'bg_sea', 'bg_autumn', 'bg_cafe')
    rooms_ok = all(os.path.exists(os.path.join(ROOT, 'assets', 'rooms', r + '.webp')) for r in room_keys)
    if not rooms_ok:
        missing_art.append('rooms(%s)' % '/'.join(room_keys))
    if missing_art:
        err('아트 미구현: %s' % ', '.join(sorted(missing_art)))
    else:
        ok('아트 구현 확인 (픽셀 가구 스프라이트 %d종 · 착용 픽셀 스프라이트 %d종 · 쿼터뷰 방 배경 9종 · 벽지/바닥 레이어)' % (len(furn_arts), len(wear_arts)))
    if d2['sets'] != 6 or d2['setBad']:
        err('방 테마 세트 오류: %d개 %s' % (d2['sets'], ','.join(d2['setBad'])))
    else:
        ok('방 테마 세트 6종 · 구성 아이템 슬롯 일치')
    if d2['templates'] < 8 or d2['tplBad']:
        err('추천 습관 템플릿 오류: %d개 %s' % (d2['templates'], d2['tplBad']))
    else:
        ok('추천 습관 템플릿 %d종' % d2['templates'])
    if not (d2['defaults']['goals'] and d2['defaults']['roomSet'] and d2['defaults']['reviewSeen']):
        err('새 기본 상태 필드 누락: %s' % d2['defaults'])
    else:
        ok('기본 상태에 목표·방세트·결산 필드 포함')
    rv = d2['review']
    exp = {'done': 2, 'total': 3, 'bestMonth': 3, 'topCat': 'work', 'topCatCount': 2, 'diaries': 2, 'moods': 2,
           'streak': 5, 'achv': 1, 'active': 10, 'spent': 90, 'has': True}
    bad_keys = [k for k, v in exp.items() if rv.get(k) != v]
    if bad_keys:
        err('결산 계산 불일치: %s → %s' % (','.join(bad_keys), {k: rv.get(k) for k in bad_keys}))
    else:
        ok('결산 계산 (완료·카테고리·달·일기·기분·연속·업적·활동일)')
    if d2['review2027'] != 0 or d2['review']['done'] != 2:
        err('연도 경계 계산 오류: 2026 완료 %s · 2027 완료 %s' % (d2['review']['done'], d2['review2027']))
    else:
        ok('연도 경계 분리 확인 (2026 완료 2 · 2027 0)')
    if not (d2['seasonDec']['active'] and d2['seasonJan']['active'] and not d2['seasonOff']['active']):
        err('시즌 노출 기간 오류: %s / %s / %s' % (d2['seasonDec'], d2['seasonJan'], d2['seasonOff']))
    else:
        ok('시즌 노출 12월~1월')
    if not d2['reviewLine']:
        err('올해의 한 줄 문구 없음')
    g1 = d2['goal1']
    if not g1['ok'] or g1['src'] != 'auto' or g1['hs'] <= 0 or g1['hd'] != 5 or g1['td'] != 1 or g1['percent'] <= 0:
        err('목표 자동 진행률 오류: %s' % g1)
    else:
        ok('목표 자동 진행률 (습관 %d/%d · 할 일 %d/%d → %d%%)' % (g1['hd'], g1['hs'], g1['td'], g1['tt'], g1['percent']))
    if d2['goalManual'] != 60 or d2['goalDone'] is not True or d2['goalDonePct'] != 100:
        err('목표 수동/완료 처리 오류: %s %s %s' % (d2['goalManual'], d2['goalDone'], d2['goalDonePct']))
    else:
        ok('목표 수동 진행률 · 완료 처리')
    lim = d2['goalLimit']
    if not (lim['a1'] and lim['a2'] and lim['a3'] and not lim['a4']) or not d2['goalDel']:
        err('목표 개수 제한/삭제 오류: %s %s' % (lim, d2['goalDel']))
    else:
        ok('목표 최대 3개 제한 · 삭제')
    gu = d2['goalUpdate']
    if not gu['ok'] or gu['created'] or gu['title'] != '둘째 목표 수정' or gu['due'] != '2027-06-30':
        err('목표 수정 오류: %s' % gu)
    else:
        ok('목표 수정 (제목·목표일 변경)')
    tp = d2['tpl']
    if not (tp['first'] and tp['dup'] and tp['count'] == 1):
        err('추천 습관 추가/중복 방지 오류: %s' % tp)
    else:
        ok('추천 습관 한 번 추가 · 중복 방지')
    rset = d2['roomSet']
    if rset['missing'] != 4 or not rset['ok2'] or rset['bg'] != 'bg_blossom' or rset['set'] != 'spring' or not rset['active']:
        err('방 테마 세트 적용 오류: %s' % rset)
    else:
        ok('방 테마 세트 (미보유 차단 → 보유 후 적용)')
    bk = d2['backup']
    if not bk['ok'] or bk['goals'] != 2 or bk['roomSet'] != 'spring' or bk['goalTitle'] != '첫째' or bk['habits'] != 1:
        err('백업 왕복에 목표/세트 누락: %s' % bk)
    else:
        ok('백업 왕복에 목표 2개 · 방 세트 포함')
    ob = d2['oldBackup']
    if not ob['ok'] or ob['goals'] != 0 or ob['roomSet'] is not None:
        err('예전 백업 호환 실패: %s' % ob)
    else:
        ok('예전(schemaVersion 1) 백업 호환')
    if d2.get('ledgerDate') != '2026-03-10':
        err('원장 날짜 보존 실패: %s' % d2.get('ledgerDate'))
    else:
        ok('저장/복원 후 보상 원장 날짜 보존')
except Exception as e:
    err('확장 데이터 검증 실패: %s' % e)

# 13) 1.1.0 기능 마커
markers2 = {
    '연말 결산': ['yearReview', 'reviewLine', 'seasonState', 'YEAR IN REVIEW'],
    '새해 목표': ['saveGoal', 'goalProgress', 'toggleGoalDone', 'HABIT_TEMPLATES'],
    '방 테마 세트': ['ROOM_SETS', 'applyRoomSet', 'roomSetPreview'],
    '테마 10종': ['christmas', 'winter', 'blossom', 'starnight'],
}
markers2_src = alljs + datjs
for name, keys in markers2.items():
    miss = [k for k in keys if k not in markers2_src]
    if miss:
        err('기능 누락 [%s]: %s' % (name, ', '.join(miss)))
    else:
        ok('기능 확인: %s' % name)

# 14) 단일 파일 빌드 최신 여부
try:
    dist_path = os.path.join(ROOT, 'dist', 'noah-daily.html')
    if not os.path.exists(dist_path):
        err('dist/noah-daily.html이 없습니다 (build_standalone.py 실행 필요)')
    else:
        dist = read(dist_path)
        need = ['YEAR IN REVIEW', 'ROOM_SETS', 'goalProgress', 'ND.ShareCard', 'ROUTINE_PACKS', 'STREAK_MILESTONES', 'weekReport',
                'HABIT_PRESETS', 'PAT_LINES', 'postponeTask', 'dayHeat', 'FOCUS_PRESETS', 'moodMonthStats', 'CHAR_ART', 'PGRAD', 'pastelDefs', 'CHAR_HITS', 'ROOM_WINDOW', 'roomPresetSectionHtml', 'PRESET_LIMIT', "version: '1.10.0'"]
        miss = [n for n in need if n not in dist]
        if miss:
            err('dist 빌드가 오래되었습니다: %s' % ', '.join(miss))
        else:
            ok('dist 단일 파일 최신 (%.0fKB)' % (os.path.getsize(dist_path) / 1024))
except Exception as e:
    err('dist 확인 실패: %s' % e)

# 15) 1.2.0: 버전·공유 카드·꾸미기 필터
# 액션 중복 정의(나중 것이 앞을 덮어쓰는 사고) 감지
acts_block = appjs[appjs.find('var ACTIONS = {'):]
acts_block = acts_block[:acts_block.find('\n  };')]
act_keys = re.findall(r"^    '?([a-zA-Z0-9_-]+)'?: function", acts_block, re.M)
dup_acts = sorted(set(k for k in act_keys if act_keys.count(k) > 1))
if dup_acts:
    err('ACTIONS에 중복 정의된 액션: %s' % ', '.join(dup_acts))
else:
    ok('ACTIONS 액션 키 %d개 중복 없음' % len(act_keys))

try:
    ver = re.search(r"version: '([0-9.]+)'", datjs).group(1)
    sw_ver = re.search(r"const VERSION = 'noah-daily-v([0-9.]+(?:-[0-9]+)?)'", sw).group(1)
    if ver != '1.10.0':
        err('앱 버전이 1.10.0이 아닙니다: %s' % ver)
    elif not sw_ver.startswith('1.10.0-'):
        err('서비스워커 캐시 버전이 1.10.0-* 형식이 아닙니다: %s' % sw_ver)
    else:
        ok('버전 1.10.0 · 서비스워커 캐시 noah-daily-v%s' % sw_ver)
    if 'js/sharecard.js' not in html:
        err('index.html이 js/sharecard.js를 불러오지 않습니다')
    elif './js/sharecard.js' not in sw:
        err('서비스워커 캐시에 sharecard.js가 없습니다')
    else:
        ok('공유 카드 스크립트 로드 · 오프라인 캐시 포함')
    if "version: '1.10.0'" not in dist:
        err('dist의 버전이 1.10.0이 아닙니다')
    if 'noah-daily-v1.1.0' in dist or 'noah-daily-v1.1.0' in sw:
        warn('1.1.0 캐시 이름이 남아 있습니다')
    if 'noah-daily-v1.2.0' in sw:
        warn('1.2.0 캐시 이름이 남아 있습니다')
except Exception as e:
    err('버전 확인 실패: %s' % e)

markers3 = {
    '공유 카드': ['ND.ShareCard', 'WIDTH: W', 'rasterize', 'image/svg+xml', 'toDataURL', 'share-save', 'share-open'],
    '상점 필터': ['shop-own', 'shopOwn'],
    '방 꾸미기 필터': ['room-own', 'roomOwn'],
    '방 세트 미리보기': ['room-preview', 'setPreview', 'previewState', 'set-shop'],
    '방 아이템 배치': ['room-place'],
}
src3 = alljs + read(os.path.join(ROOT, 'js', 'sharecard.js'))
for name, keys in markers3.items():
    miss = [k for k in keys if k not in src3]
    if miss:
        err('기능 누락 [%s]: %s' % (name, ', '.join(miss)))
    else:
        ok('기능 확인: %s' % name)

# 공유 카드 수치 계산 (V8)
try:
    ctx3 = MiniRacer()
    ctx3.eval('var window = { localStorage: null }; var document = {createElement:function(){return {};}};')
    for f in ['js/data.js', 'js/storage.js', 'js/logic.js', 'js/characters.js', 'js/sharecard.js']:
        ctx3.eval(read(os.path.join(ROOT, f)))
    res = ctx3.eval('''(function(){
      var ND = window.ND;
      var st = ND.createState(); st.onboarded = true;
      st.profile = {nickname:'기헌', characterId:'cat', characterName:'나비'};
      var t = ND.Logic.todayKey();
      function task(title, done, cat){
        st.tasks.push({id:'t_'+title, title:title, date:t, time:null, priority:'normal', category:cat||'etc',
          memo:'', done:!!done, doneAt: done?t+'T09:00:00.000Z':null, notify:false,
          createdAt:t+'T08:00:00.000Z', updatedAt:t+'T09:00:00.000Z', repeat:null, seriesId:null, isSeries:false});
      }
      task('a', true); task('b', true); task('c', false);
      ND.Logic.saveHabit(st,{title:'물 2L',days:[0,1,2,3,4,5,6],category:'health'});
      ND.Logic.saveHabit(st,{title:'책 읽기',days:[0,1,2,3,4,5,6],category:'self'});
      st.habitLog[ND.Logic.habitKey(st.habits[0].id, t)] = {done:true, doneAt:t+'T08:00:00.000Z'};
      ND.Logic.setMood(st, t, 4);
      ND.Logic.saveGoal(st,{title:'건강', category:'health'});
      st.progress.xp = ND.xpForLevel(6);
      var s = ND.ShareCard.stats(st);
      var svg = ND.ShareCard.build(st);
      return JSON.stringify({done:s.done, total:s.total, habitsDone:s.habitsDone, habitsTotal:s.habitsTotal,
        mood:s.moodValue, level:s.level, goals:s.goals.length, goalYear:s.goalYear,
        w:ND.ShareCard.WIDTH, h:ND.ShareCard.HEIGHT, name:ND.ShareCard.fileName(st).indexOf('noah-daily-')===0,
        svgW:(svg.match(/width="(\\d+)"/)||[])[1], svgH:(svg.match(/height="(\\d+)"/)||[])[1]});
    })()''')
    d3 = json.loads(res)
    exp3 = {'done': 2, 'total': 3, 'habitsDone': 1, 'habitsTotal': 2, 'mood': 4, 'goals': 1, 'goalYear': 2027}
    bad3 = [k for k, v in exp3.items() if d3.get(k) != v]
    if bad3:
        err('공유 카드 수치 오류: %s → %s' % (','.join(bad3), d3))
    elif (d3['w'], d3['h']) != (1080, 1440) or (d3['svgW'], d3['svgH']) != ('1080', '1440'):
        err('공유 카드 크기가 1080×1440이 아닙니다: %s' % d3)
    elif not d3['name']:
        err('공유 카드 파일 이름 형식이 이상합니다')
    else:
        ok('공유 카드 수치·크기 (할 일 %d/%d · 습관 %d/%d · Lv.%d · 목표 %d개 · 1080×1440)' % (
            d3['done'], d3['total'], d3['habitsDone'], d3['habitsTotal'], d3['level'], d3['goals']))
except Exception as e:
    err('공유 카드 데이터 검증 실패: %s' % e)


print('=' * 62)
for line in OK:
    print('  ✓', line)
if WARNS:
    print('-' * 62)
    for line in WARNS:
        print('  ! ', line)
print('=' * 62)
if ERRORS:
    for line in ERRORS:
        print('  ✗', line)
    print('\n실패: 오류 %d개' % len(ERRORS))
    sys.exit(1)
print('\n통과: 검사 %d개' % len(OK))
