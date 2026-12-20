#!/usr/bin/env python3
"""NOAH Daily 심화 동작 테스트: 반복 회차·보상 중복·상점/꾸미기·백업 왕복·초기화·오프라인."""
import os, sys, json, threading, http.server, socketserver, functools
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'shots2')
os.makedirs(OUT, exist_ok=True)
PORT = 0
BASE = 'http://127.0.0.1:%d/' % PORT
issues, checks = [], []


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def ok(m):
    checks.append(m)
    print('  ✓', m)


def bad(m):
    issues.append(m)
    print('  ✗', m)


def main():
    httpd = socketserver.TCPServer(('127.0.0.1', PORT), functools.partial(Q, directory=ROOT))
    global BASE
    BASE = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-dev-shm-usage', '--mute-audio'])
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                            locale='ko-KR', timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        errs = []
        page.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        page.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
        page.goto(BASE + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(400)

        page.evaluate("""() => {
          const st = ND.createState(); st.onboarded = true;
          st.profile = {nickname:'기헌', characterId:'rabbit', characterName:'몽글'};
          ND.Storage.save(st); ND.App.setState(st);
        }""")
        page.wait_for_timeout(300)

        # ── 반복 일정: 회차별 1회 보상, 취소·재완료 반복에도 중복 없음
        res = page.evaluate("""() => {
          const st = ND.App.getState();
          const t = ND.Logic.todayKey(), y = ND.Logic.addDays(t, -1);
          ND.Logic.saveTask(st, {title:'매일 물 마시기', date:y, time:'', priority:'normal', category:'health', memo:'', notify:false, repeat:{freq:'daily', interval:1, days:[]}});
          const get = (d) => ND.Logic.tasksForDate(st, d).find(x => x.title === '매일 물 마시기');
          const r1 = ND.Logic.toggleTask(st, get(t));      // 완료 (+10)
          const xp1 = st.progress.xp;
          const r2 = ND.Logic.toggleTask(st, get(t));      // 취소 (보상 없음)
          const r3 = ND.Logic.toggleTask(st, get(t));      // 재완료 (중복 없음)
          const xp3 = st.progress.xp;
          const r4 = ND.Logic.toggleTask(st, get(t));      // 취소
          const r5 = ND.Logic.toggleTask(st, get(t));      // 재완료
          const xp5 = st.progress.xp;
          const r6 = ND.Logic.toggleTask(st, get(y));      // 어제 회차 완료 (별도 보상)
          return {xp1, xp3, xp5, xp6: st.progress.xp,
                  firstAward: !!r1.award, uncheckAward: !!r2.award, redoAward: !!r3.award,
                  redo2Award: !!r5.award, otherDayAward: !!r6.award,
                  occCount: Object.keys(st.occurrences).length};
        }""")
        if (res['firstAward'] and not res['uncheckAward'] and not res['redoAward'] and not res['redo2Award']
                and res['xp3'] == res['xp1'] and res['xp5'] == res['xp1'] and res['otherDayAward']
                and res['xp6'] > res['xp5']):
            ok('반복 회차: 회차당 1회만 보상, 취소·재완료 반복에도 중복 없음 (XP %d)' % res['xp1'])
        else:
            bad('반복 회차 보상 규칙 이상: %s' % res)

        # ── 삭제해도 XP 유지
        res = page.evaluate("""() => {
          const st = ND.App.getState();
          const before = st.progress.xp;
          const t = ND.Logic.todayKey();
          ND.Logic.saveTask(st, {title:'지울 할 일', date:t, time:'', priority:'hard', category:'etc', memo:'', notify:false, repeat:null});
          const v = ND.Logic.tasksForDate(st, t).find(x => x.title === '지울 할 일');
          ND.Logic.toggleTask(st, v);
          const afterDone = st.progress.xp;
          ND.Logic.deleteTask(st, v.id);
          return {before, afterDone, afterDelete: st.progress.xp, exists: !!ND.Logic.findTask(st, v.id)};
        }""")
        if res['afterDone'] > res['before'] and res['afterDelete'] == res['afterDone'] and not res['exists']:
            ok('할 일 삭제 후에도 획득 XP 유지 (%d → %d)' % (res['before'], res['afterDelete']))
        else:
            bad('삭제 후 보상 규칙 이상: %s' % res)

        # ── 일일 목표 보너스
        res = page.evaluate("""() => {
          const st = ND.App.getState();
          const t = ND.Logic.todayKey();
          let bonus = null;
          ND.Logic.tasksForDate(st, t).filter(x => !x.done).forEach(x => {
            const r = ND.Logic.toggleTask(st, x);
            if (r.daily) bonus = r.daily;
          });
          return {bonus: bonus, hasKey: ND.Logic.hasAward(st, 'daily:' + t), goal: ND.Logic.dailyGoalStatus(st, t)};
        }""")
        if res['hasKey'] and res['goal']['complete']:
            ok('일일 목표 달성 판정·1회 보너스 지급')
        else:
            bad('일일 목표 보너스 미지급: %s' % res)

        # ── 캐릭터 변경 후 성장/구매내역 유지
        res = page.evaluate("""() => {
          const st = ND.App.getState();
          st.progress.points = 500;
          const r = ND.Logic.buyItem(st, 'ht_ribbon');
          const before = {xp: st.progress.xp, owned: st.inventory.owned.length};
          st.profile.characterId = 'fox';
          st.profile.characterName = '여울';
          return {bought: r.ok, before, after: {xp: st.progress.xp, owned: st.inventory.owned.length,
                  equipped: st.inventory.equipped.hat}, level: ND.levelInfo(st.progress.xp).level};
        }""")
        if res['bought'] and res['before']['owned'] == res['after']['owned'] and res['after']['equipped'] == 'ht_ribbon':
            ok('캐릭터 변경 후 레벨·구매내역 유지')
        else:
            bad('캐릭터 변경 데이터 유지 실패: %s' % res)

        # ── 레벨 잠금: Lv.1에서 왕관 구매 불가
        res = page.evaluate("""() => {
          const st = ND.createState(); st.onboarded = true; st.progress.points = 999;
          const r = ND.Logic.buyItem(st, 'ht_starcrown');
          return {ok: r.ok, err: r.error};
        }""")
        if not res['ok'] and '레벨' in (res['err'] or ''):
            ok('레벨 미달 아이템 구매 차단 (%s)' % res['err'])
        else:
            bad('레벨 잠금 미작동: %s' % res)

        # ── 중복 구매 방지 / 포인트 부족
        res = page.evaluate("""() => {
          const st = ND.createState(); st.onboarded = true; st.progress.points = 10;
          const a = ND.Logic.buyItem(st, 'ht_ribbon');
          const b = ND.Logic.buyItem(st, 'ht_straw');
          st.progress.points = 100;
          const c = ND.Logic.buyItem(st, 'ht_ribbon');
          const d = ND.Logic.buyItem(st, 'ht_ribbon');
          return {lowPoints: a.ok, err1: a.error, enoughNow: c.ok, dupErr: d.error};
        }""")
        if (not res['lowPoints']) and res['enoughNow'] and '이미' in (res['dupErr'] or ''):
            ok('포인트 부족 차단 + 중복 구매 방지')
        else:
            bad('상점 구매 정책 이상: %s' % res)

        # ── 방 꾸미기 저장/초기화
        page.evaluate("""() => {
          const st = ND.App.getState();
          ['fd_bed_cloud','wp_dots','fl_grass','bg_night','fd_light_star'].forEach(id => {
            const it = ND.itemById(id); st.inventory.owned.push(id);
            ND.Logic.equipRoom(st, id);
          });
          ND.Storage.save(st); ND.App.render();
        }""")
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(OUT, 'room-decorated.png'))
        res = page.evaluate("""() => {
          const st = ND.App.getState();
          return {bed: st.inventory.room.bed, wp: st.inventory.room.wallpaper, floor: st.inventory.room.floor,
                  bg: st.inventory.room.background, light: st.inventory.room.light};
        }""")
        if res['bed'] == 'fd_bed_cloud' and res['wp'] == 'wp_dots' and res['bg'] == 'bg_night':
            ok('방 꾸미기 적용·자동 저장')
        else:
            bad('방 꾸미기 저장 실패: %s' % res)
        page.reload(wait_until='networkidle')
        page.wait_for_timeout(600)
        res2 = page.evaluate("() => ND.App.getState().inventory.room.bed")
        if res2 == 'fd_bed_cloud':
            ok('새로고침 후 꾸미기 상태 유지')
        else:
            bad('꾸미기 상태 유실')
        # 기본 배치 초기화
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(400)
        page.click('[data-act="room-reset"]')
        page.wait_for_timeout(300)
        page.click('[data-act="confirm-ok"]')
        page.wait_for_timeout(500)
        res3 = page.evaluate("() => ND.App.getState().inventory.room.bed")
        if res3 == 'fd_bed_basic':
            ok('방 기본 배치 초기화')
        else:
            bad('방 초기화 실패: %s' % res3)

        # ── 테마 적용 + 새로고침 유지
        page.evaluate("""() => { const st = ND.App.getState(); st.inventory.owned.push('theme_mint'); ND.Storage.save(st); ND.App.render(); }""")
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(400)
        page.click('[data-act="theme-set"][data-id="theme_mint"]')
        page.wait_for_timeout(400)
        accent = page.evaluate("() => document.documentElement.getAttribute('data-accent')")
        page.reload(wait_until='networkidle')
        page.wait_for_timeout(600)
        accent2 = page.evaluate("() => document.documentElement.getAttribute('data-accent')")
        if accent == 'mint' and accent2 == 'mint':
            ok('컬러 테마 적용·유지 (mint)')
        else:
            bad('테마 유지 실패: %s → %s' % (accent, accent2))
        page.screenshot(path=os.path.join(OUT, 'theme-mint.png'))

        # ── 애니메이션 감소 설정
        page.evaluate("""() => { const st = ND.App.getState(); st.settings.animations='reduced'; ND.Storage.save(st); ND.App.setState(st); }""")
        page.wait_for_timeout(300)
        anim = page.evaluate("() => document.documentElement.getAttribute('data-anim')")
        if anim == 'reduced':
            ok('애니메이션 감소 모드 적용')
        else:
            bad('애니메이션 감소 미적용')

        # ── 백업 왕복(내보내기 → 다른 상태에서 복원)
        backup = page.evaluate("() => JSON.stringify(ND.Storage.exportJSON(ND.App.getState()))")
        res = page.evaluate("""(txt) => {
          const payload = JSON.parse(txt);
          const parsed = ND.Storage.parseBackup(payload.text || JSON.stringify(payload));
          return {ok: parsed.ok, summary: parsed.summary, errors: parsed.errors};
        }""", json.dumps({'text': json.loads(backup)['text']}))
        if res['ok'] and res['summary']['tasks'] >= 1:
            ok('백업 파일 검증·요약 (할 일 %d, 레벨 %d)' % (res['summary']['tasks'], res['summary']['level']))
        else:
            bad('백업 검증 실패: %s' % res)

        # 잘못된 파일 검증
        res = page.evaluate("""() => {
          const a = ND.Storage.parseBackup('{"hello": 1}');
          const b = ND.Storage.parseBackup('not json');
          const c = ND.Storage.parseBackup('{"app":"다른앱","data":{"tasks":[]}}');
          return {a: a.ok, aerr: (a.errors||[])[0], b: b.ok, c: c.ok};
        }""")
        if (not res['a']) and (not res['b']) and (not res['c']):
            ok('잘못된 백업 파일 거부 (기존 데이터 보호)')
        else:
            bad('잘못된 백업 허용: %s' % res)

        # ── 초기화: 기록만
        page.evaluate("""() => {
          const st = ND.App.getState();
          const t = ND.Logic.todayKey();
          ND.Logic.saveHabit(st, {title:'스트레칭', days:[0,1,2,3,4,5,6], category:'health'});
          ND.Logic.setMood(st, t, 4);
          ND.Logic.setNote(st, t, '메모');
          ND.Storage.save(st); ND.App.render();
        }""")
        before = page.evaluate("() => { const s=ND.App.getState(); return {xp:s.progress.xp, tasks:s.tasks.length, logs:Object.keys(s.logs).length}; }")
        page.evaluate("() => ND.Logic.resetRecords(ND.App.getState())")
        after = page.evaluate("() => { const s=ND.App.getState(); return {xp:s.progress.xp, tasks:s.tasks.length, logs:Object.keys(s.logs).length}; }")
        if after['tasks'] == 0 and after['logs'] == 0 and after['xp'] == before['xp']:
            ok('기록만 초기화 (성장 데이터 유지)')
        else:
            bad('초기화 범위 오류: %s → %s' % (before, after))

        page.evaluate("() => { const s=ND.App.getState(); s.progress.points=400; ND.Storage.save(s); ND.App.render(); }")

        # ── 오프라인 로드 (서비스워커)
        page.goto(BASE + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(1200)
        ctx.set_offline(True)
        page.reload(wait_until='domcontentloaded')
        page.wait_for_timeout(1200)
        offline_ok = page.evaluate("() => !!window.ND && !!window.ND.App && document.querySelectorAll('.nav-item').length === 5")
        if offline_ok:
            ok('오프라인에서도 앱 로드 (서비스워커 캐시)')
        else:
            bad('오프라인 로드 실패')
        ctx.set_offline(False)

        # ── 알림 API 및 설정 저장
        page.goto(BASE + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(800)
        res = page.evaluate("""() => {
          const st = ND.App.getState();
          const t = ND.Logic.todayKey();
          const now = new Date();
          const hh = String(now.getHours()).padStart(2,'0');
          const mm = String(now.getMinutes()).padStart(2,'0');
          ND.Logic.saveTask(st, {title:'알림 테스트', date:t, time: hh+':'+mm, priority:'normal', category:'etc', memo:'', notify:true, repeat:null});
          const due = ND.Logic.dueNotifications(st, now);
          return {due: due.length, supported: typeof Notification !== 'undefined'};
        }""")
        if res['due'] >= 1:
            ok('시간 알림 대상 감지 (dueNotifications)')
        else:
            bad('알림 대상 감지 실패: %s' % res)

        # ── 잘못된 id로 액션 (방어)
        res = page.evaluate("""() => {
          const st = ND.App.getState();
          try { ND.App.actions['task-edit']({getAttribute:()=>'nope'}); } catch(e) { return 'throw:'+e.message; }
          return 'safe';
        }""")
        if res == 'safe':
            ok('없는 id 편집 요청이 예외 없이 무시됨')
        else:
            bad('방어 실패: %s' % res)

        # ── 1.1.0 심화: 결산 수치·목표·방 세트·백업·예전 백업
        res = page.evaluate("""() => {
          const L = ND.Logic;
          const st = ND.createState(); st.onboarded = true;
          st.profile = {nickname:'기헌', characterId:'rabbit', characterName:'몽글'};
          function task(date, title, cat, done, pri){
            st.tasks.push({id:'t_'+date+'_'+title, title:title, date:date, time:null, priority:pri||'normal', category:cat,
              memo:'', done:!!done, doneAt: done?date+'T09:00:00.000Z':null, notify:false,
              createdAt:date+'T08:00:00.000Z', updatedAt:date+'T09:00:00.000Z', repeat:null, seriesId:null, isSeries:false});
          }
          task('2026-02-10','보고서','work',true,'hard');
          task('2026-02-11','회의','work',true,'important');
          task('2026-08-03','산책','health',true);
          task('2026-09-09','정리','home',false);
          task('2025-12-31','작년 일','work',true);
          task('2027-01-02','내년 일','work',true);
          L.saveHabit(st, {title:'스트레칭', days:[0,1,2,3,4,5,6], category:'health'});
          st.habits[0].createdAt = '2026-01-01T00:00:00.000Z';
          for (let d=1; d<=6; d++){
            const k = '2026-04-0'+d;
            st.habitLog[L.habitKey(st.habits[0].id, k)] = {done:true, doneAt:k+'T09:00:00.000Z'};
          }
          st.logs['2026-06-01'] = {mood:5, note:'좋은 날', updatedAt:'2026-06-01T10:00:00.000Z'};
          st.logs['2026-06-02'] = {mood:4, note:'', updatedAt:'2026-06-02T10:00:00.000Z'};
          st.logs['2026-07-01'] = {mood:2, note:'힘든 날', updatedAt:'2026-07-01T10:00:00.000Z'};
          st.achievements['first_task'] = {at:'2026-02-10T10:00:00.000Z', seen:true};
          st.achievements['tasks_100'] = {at:'2024-05-05T10:00:00.000Z', seen:true};
          st.inventory.owned.push('ht_santa','theme_starnight');
          ND.Storage.save(st); ND.App.setState(st);

          const rv = L.yearReview(ND.App.getState(), 2026);
          const out = {review: {done: rv.tasks.done, total: rv.tasks.total, bestMonth: rv.bestMonth && rv.bestMonth.month,
            cats: rv.categories.map(c => c.id), diaries: rv.diaries, moods: rv.moods.total, topMood: rv.moods.top && rv.moods.top.value,
            streak: rv.habits.bestStreak, achv: rv.achievementCount, active: rv.activeDays, has: rv.hasData,
            spendWear: rv.spent.wear, spendTheme: rv.spent.theme}};

          const s2 = ND.App.getState();
          /* 목표: 같은 카테고리 할 일 + 습관 연결 */
          const g = L.saveGoal(s2, {title:'건강하게 보내기', category:'health', reason:'체력', dueDate:'2026-12-31',
            habitIds:[s2.habits[0].id], linkCategory:true, progressMode:'auto', manual:0});
          s2.goals[0].createdAt = '2026-01-01T00:00:00.000Z';
          const gp = L.goalProgress(s2, s2.goals[0], '2026-12-13');
          out.goal = {ok:g.ok, src:gp.source, hd:gp.habitDone, hs:gp.habitScheduled, td:gp.taskDone, tt:gp.taskTotal, pct:gp.percent};
          out.goalDetail = L.goalDetailText(gp);
          L.setGoalManual(s2, s2.goals[0].id, 45);
          out.goalManual = L.goalProgress(s2, s2.goals[0], '2026-12-13').percent;
          const g2 = L.saveGoal(s2, {title:'둘째', category:'self'});
          const g3 = L.saveGoal(s2, {title:'셋째', category:'self'});
          const g4 = L.saveGoal(s2, {title:'넷째', category:'self'});
          out.limit = {a:g2.ok, b:g3.ok, c:g4.ok, err:(g4.errors||[])[0]||''};
          out.goalDone = L.toggleGoalDone(s2, s2.goals[0].id).done;
          out.goalDonePct = L.goalProgress(s2, s2.goals[0], '2026-12-13').percent;

          /* 방 세트 */
          const rs = ND.createState(); rs.onboarded = true;
          const m1 = L.applyRoomSet(rs, 'winter');
          ['bg_xmas','wp_snow','fl_snow','fd_decor_wreath'].forEach(id => { if (rs.inventory.owned.indexOf(id)<0) rs.inventory.owned.push(id); });
          const m2 = L.applyRoomSet(rs, 'winter');
          const status = L.roomSetStatus(rs, 'winter');
          out.set = {missing:(m1.missing||[]).length, ok:m2.ok, active:status.active, bg:rs.inventory.room.background, set:rs.inventory.roomSet};
          rs.inventory.owned.push('wp_dots');
          L.equipRoom(rs, 'wp_dots');
          out.setAfterManual = L.roomSetStatus(rs, 'winter').active;

          /* 백업 왕복 */
          s2.inventory.owned.push('bg_blossom','wp_petal','fl_grass','fd_decor_petal');
          L.applyRoomSet(s2, 'spring');
          const payload = ND.Storage.exportJSON(s2);
          const parsed = ND.Storage.parseBackup(payload.text);
          out.backup = {ok:parsed.ok, schema:JSON.parse(payload.text).schemaVersion, goals:parsed.summary.goals,
            roomSet:parsed.state.inventory.roomSet, title:parsed.state.goals[0].title,
            habitLinks:parsed.state.goals[0].habitIds.length, status:parsed.state.goals[0].status};
          const bad = ND.Storage.parseBackup('{"app":"NOAH Daily","data":{"goals":[{"title":""}]}}');
          out.badGoalBackup = bad.ok;
          const old = ND.Storage.validate({app:'NOAH Daily', schemaVersion:1, onboarded:true, tasks:[], habits:[], logs:{},
            ledger:{}, occurrences:{}, habitLog:{}, progress:{xp:0,points:0}, settings:{accent:'mint'},
            inventory:{owned:['theme_starnight'], equipped:{}, room:{}}});
          out.old = {ok:old.ok, goals:old.state.goals.length, roomSet:old.state.inventory.roomSet, accent:old.state.settings.accent};

          /* 새 테마 저장 → 새로고침 후 유지 확인용 */
          s2.settings.accent = 'starnight';
          ND.Storage.save(s2);
          return JSON.stringify(out);
        }""")
        d = json.loads(res)
        r = d['review']
        if (r['done'] == 3 and r['total'] == 4 and r['bestMonth'] == 2 and r['cats'][0] == 'work'
                and r['diaries'] == 2 and r['moods'] == 3 and r['streak'] == 6 and r['achv'] == 1
                and r['active'] == 12 and r['spendWear'] == 90 and r['spendTheme'] == 120):
            ok('결산 수치 정확 (완료 3/4·2월 최다·연속 6·활동 12일·업적 1)')
        else:
            bad('결산 수치 불일치: %s' % r)
        if r['done'] == 3:
            ok('연도 밖(2025·2027) 기록 제외 확인')
        else:
            bad('연도 경계 오류: %s' % r)
        g = d['goal']
        if g['ok'] and g['src'] == 'auto' and g['hd'] == 6 and g['td'] == 1 and g['tt'] == 1 and g['pct'] > 0:
            ok('목표 자동 진행률 (습관 %d/%d · 할 일 %d/%d → %d%%)' % (g['hd'], g['hs'], g['td'], g['tt'], g['pct']))
        else:
            bad('목표 진행률 오류: %s' % g)
        if d['goalManual'] == 45 and d['goalDone'] and d['goalDonePct'] == 100:
            ok('목표 직접 맞추기·완료 100%')
        else:
            bad('목표 수동/완료 오류: %s %s %s' % (d['goalManual'], d['goalDone'], d['goalDonePct']))
        lim = d['limit']
        if lim['a'] and lim['b'] and not lim['c'] and '최대' in lim['err']:
            ok('목표 3개 초과 차단 (%s)' % lim['err'])
        else:
            bad('목표 개수 제한 오류: %s' % lim)
        stt = d['set']
        if stt['missing'] == 4 and stt['ok'] and stt['active'] and stt['bg'] == 'bg_xmas' and stt['set'] == 'winter' and not d['setAfterManual']:
            ok('방 세트 적용·수동 변경 시 적용중 해제')
        else:
            bad('방 세트 상태 오류: %s / manual=%s' % (stt, d['setAfterManual']))
        bk = d['backup']
        if bk['ok'] and bk['schema'] == 2 and bk['goals'] == 3 and bk['title'] == '건강하게 보내기' and bk['habitLinks'] == 1 and bk['status'] == 'done' and bk['roomSet'] == 'spring':
            ok('백업 왕복 (목표 3개·습관 연결·완료 상태·방 세트, schema 2)')
        else:
            bad('백업 왕복 오류: %s' % bk)
        if not d['badGoalBackup']:
            ok('제목 없는 목표가 든 백업 거부/정리')
        else:
            bad('잘못된 목표 백업 허용')
        o = d['old']
        if o['ok'] and o['goals'] == 0 and o['roomSet'] is None and o['accent'] == 'mint':
            ok('예전 schemaVersion 1 백업 호환 (목표 0·세트 없음)')
        else:
            bad('예전 백업 호환 실패: %s' % o)
        page.reload(wait_until='networkidle')
        page.wait_for_timeout(800)
        accent = page.evaluate("() => document.documentElement.getAttribute('data-accent')")
        if accent == 'starnight':
            ok('새 테마(별밤) 저장 후 새로고침 유지')
        else:
            bad('새 테마 유지 실패: %s' % accent)

        # ── 신규 아이템 구매·중복 차단·장착·방 배치·테마
        res = page.evaluate("""() => {
          const st = ND.App.getState();
          st.progress.points = 2000; st.progress.xp = 3000;
          const a = ND.Logic.buyItem(st, 'fd_decor_tree');
          const b = ND.Logic.buyItem(st, 'fd_decor_tree');
          const c = ND.Logic.equipRoom(st, 'fd_decor_tree');
          const d = ND.Logic.buyItem(st, 'ac_halo');
          const auto = st.inventory.equipped.accessory === 'ac_halo';
          const e = ND.Logic.equip(st, 'ac_halo');
          const e2 = ND.Logic.equip(st, 'ac_halo');
          const f = ND.Logic.buyItem(st, 'theme_christmas');
          const g = ND.Logic.applyTheme(st, 'theme_christmas');
          ND.Storage.save(st);
          return {buy:a.ok, dup:b.error, place:c.ok, room:st.inventory.room.decorB,
                  halo:d.ok, auto:auto, equipped:e2.equipped, theme:f.ok, accent:g.accent};
        }""")
        if (res['buy'] and res['dup'] and '이미' in res['dup'] and res['place'] and res['room'] == 'fd_decor_tree'
                and res['halo'] and res['auto'] and res['equipped'] and res['theme'] and res['accent'] == 'christmas'):
            ok('신규 아이템 구매·중복 차단·방 배치·장착·테마 적용')
        else:
            bad('신규 아이템 동작 오류: %s' % res)

        if errs:
            for e in errs[:8]:
                bad(e)
        else:
            ok('콘솔/페이지 에러 없음')

        page.screenshot(path=os.path.join(OUT, 'final-home.png'))
        b.close()
    httpd.shutdown()
    print('\n' + '=' * 60)
    if issues:
        print('실패 %d건' % len(issues))
        for i in issues:
            print(' -', i)
        sys.exit(1)
    print('심화 테스트 통과 (%d개)' % len(checks))


if __name__ == '__main__':
    main()
