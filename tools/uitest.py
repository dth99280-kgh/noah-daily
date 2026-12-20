#!/usr/bin/env python3
"""NOAH Daily 브라우저 동작 테스트 (Playwright + headless chromium).
정적 서버로 앱을 열고 온보딩 → 주요 기능 → 스크린샷까지 확인합니다."""
import os
import sys
import json
import subprocess
import time
import threading
import http.server
import socketserver
import functools

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'shots')
os.makedirs(OUT, exist_ok=True)
PORT = 0
BASE = 'http://127.0.0.1:%d/' % PORT

issues = []
steps = []


def log_ok(msg):
    steps.append(('ok', msg))
    print('  ✓', msg)


def log_fail(msg):
    issues.append(msg)
    print('  ✗', msg)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve():
    handler = functools.partial(Quiet, directory=ROOT)
    httpd = socketserver.TCPServer(('127.0.0.1', PORT), handler)
    global BASE
    BASE = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd


def shot(page, name):
    path = os.path.join(OUT, name + '.png')
    page.screenshot(path=path, full_page=False)
    return path


def main():
    httpd = serve()
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=['--disable-dev-shm-usage', '--mute-audio'])
        ctx = browser.new_context(
            viewport={'width': 390, 'height': 844},
            device_scale_factor=2,
            locale='ko-KR',
            timezone_id='Asia/Seoul',
            is_mobile=True,
            has_touch=True,
        )
        page = ctx.new_page()
        page.on('console', lambda m: errors.append('console:' + m.type + ': ' + m.text) if m.type in ('error',) else None)
        page.on('pageerror', lambda e: errors.append('pageerror: ' + str(e)))
        page.goto(BASE + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(700)

        # 1) 온보딩 0
        if page.locator('text=NOAH Daily').count() and page.locator('[data-act="ob-next"]').count():
            log_ok('온보딩 환영 화면 표시')
        else:
            log_fail('온보딩 환영 화면이 보이지 않음')
        shot(page, '01-onboard-welcome')

        page.click('[data-act="ob-next"]')
        page.wait_for_timeout(400)
        shot(page, '02-onboard-intro')
        page.click('[data-act="ob-next"]')
        page.wait_for_timeout(400)
        shot(page, '03-onboard-char')

        # 캐릭터 선택 (고양이)
        page.click('[data-act="ob-char"][data-id="cat"]')
        page.wait_for_timeout(300)
        page.fill('#ob-name', '나비')
        page.click('[data-act="ob-next"]')
        page.wait_for_timeout(400)
        page.fill('#ob-task', '물 1L 마시기')
        shot(page, '04-onboard-task')
        page.click('[data-act="ob-finish"]')
        page.wait_for_timeout(900)
        shot(page, '05-home')

        # 2) 홈 확인
        st = page.evaluate('() => { const s = ND.App.getState(); return {onboarded:s.onboarded, tasks:s.tasks.length, points:s.progress.points, char:s.profile.characterId, name:s.profile.characterName}; }')
        if st['onboarded'] and st['tasks'] == 1 and st['points'] == 50 and st['char'] == 'cat':
            log_ok('온보딩 완료: 할 일 1개, 별 50개, 고양이 선택')
        else:
            log_fail('온보딩 결과 이상: %s' % st)

        # 3) 할 일 완료 → 경험치
        page.click('.task-check')
        page.wait_for_timeout(600)
        st = page.evaluate('() => { const s = ND.App.getState(); return {xp:s.progress.xp, points:s.progress.points, done:s.tasks[0].done, ledger:Object.keys(s.ledger)}; }')
        if st['xp'] >= 10 and st['done']:
            log_ok('할 일 완료: XP %d, 별 %d' % (st['xp'], st['points']))
        else:
            log_fail('완료 처리 실패: %s' % st)
        shot(page, '06-home-done')

        # 4) 완료 취소 후 재완료 → 중복 지급 없음
        page.click('.task-check')
        page.wait_for_timeout(400)
        page.click('.task-check')
        page.wait_for_timeout(500)
        st2 = page.evaluate('() => { const s = ND.App.getState(); return {xp:s.progress.xp, points:s.progress.points}; }')
        if st2['xp'] == st['xp'] and st2['points'] == st['points']:
            log_ok('재완료 시 중복 지급 없음 (XP %d 유지)' % st2['xp'])
        else:
            log_fail('중복 지급 발생: %s → %s' % (st, st2))

        # 5) 빠른 추가
        page.fill('.quick-add input', '동네 한 바퀴 걷기')
        page.press('.quick-add input', 'Enter')
        page.wait_for_timeout(500)
        cnt = page.evaluate('() => ND.App.getState().tasks.length')
        if cnt == 2:
            log_ok('할 일 빠른 추가')
        else:
            log_fail('빠른 추가 실패 (tasks=%s)' % cnt)

        # 6) 할 일 편집 모달 + 반복 설정
        page.click('.task-main[data-id] >> text=동네 한 바퀴 걷기')
        page.wait_for_timeout(400)
        shot(page, '07-task-editor')
        page.click('[data-act="task-priority"][data-value="important"]')
        page.wait_for_timeout(200)
        page.click('[data-act="task-repeat"][data-value="weekdays"]')
        page.wait_for_timeout(200)
        page.click('[data-act="task-day"][data-day="3"]')
        page.wait_for_timeout(200)
        shot(page, '08-task-repeat')
        page.click('[data-act="task-save"]')
        page.wait_for_timeout(500)
        t = page.evaluate('() => ND.App.getState().tasks.filter(x => x.title === "동네 한 바퀴 걷기")[0]')
        if t.get('repeat') and t['repeat']['freq'] == 'weekdays' and t['priority'] == 'important':
            log_ok('할 일 수정 + 특정 요일 반복 저장')
        else:
            log_fail('반복 설정 저장 실패: %s' % t)

        # 7) 습관 추가
        page.click('[data-act="habit-new"]')
        page.wait_for_timeout(400)
        page.fill('#h-title', '물 마시기')
        page.click('[data-act="habit-day"][data-day="6"]')
        page.click('[data-act="habit-day"][data-day="0"]')
        page.click('[data-act="habit-save"]')
        page.wait_for_timeout(500)
        habits = page.evaluate('() => ND.App.getState().habits.length')
        if habits == 1:
            log_ok('습관 추가')
        else:
            log_fail('습관 추가 실패')
        page.click('.habit-chip')
        page.wait_for_timeout(500)
        hd = page.evaluate('() => Object.keys(ND.App.getState().habitLog).length')
        if hd >= 1:
            log_ok('습관 완료 체크')
        else:
            log_fail('습관 완료 실패')
        shot(page, '09-home-habits')

        # 8) 기분 + 일기
        page.click('[data-act="mood-set"][data-value="4"]')
        page.wait_for_timeout(400)
        page.click('[data-act="diary-open"]')
        page.wait_for_timeout(400)
        page.fill('#d-note', '오늘은 산책을 했다. 바람이 좋았다.')
        page.click('[data-act="diary-save"]')
        page.wait_for_timeout(500)
        log = page.evaluate('() => { const s = ND.App.getState(); const k = Object.keys(s.logs)[0]; return s.logs[k]; }')
        if log.get('mood') == 4 and '산책' in (log.get('note') or ''):
            log_ok('기분·한 줄 일기 저장')
        else:
            log_fail('기분/일기 저장 실패: %s' % log)
        shot(page, '10-home-mood')

        # 9) 캘린더
        page.click('.nav-item[data-tab="calendar"]')
        page.wait_for_timeout(500)
        shot(page, '11-calendar')
        if page.locator('.cal-cell').count() >= 28:
            log_ok('캘린더 그리드 렌더')
        else:
            log_fail('캘린더 그리드 없음')
        page.click('.cal-cell.is-today')
        page.wait_for_timeout(300)

        # 10) 캐릭터 탭 + 방 꾸미기
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(600)
        shot(page, '12-character')
        page.click('[data-act="slot-select"][data-slot="light"]')
        page.wait_for_timeout(300)
        shot(page, '13-room-slot')
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(200)

        # 11) 상점: 구매
        page.click('[data-icon="shop"]') if page.locator('[data-icon="shop"]').count() else page.click('[data-act="shop-open"]')
        page.wait_for_timeout(500)
        shot(page, '14-shop')
        before = page.evaluate('() => ND.App.getState().progress.points')
        buy = page.locator('[data-act="shop-buy"]')
        if buy.count():
            name = page.evaluate('() => { const b=document.querySelector("[data-act=shop-buy]"); return b.getAttribute("data-id"); }')
            page.click('[data-act="shop-buy"] >> nth=0')
            page.wait_for_timeout(400)
            shot(page, '15-shop-confirm')
            page.click('[data-act="confirm-ok"]')
            page.wait_for_timeout(600)
            after = page.evaluate('() => { const s=ND.App.getState(); return {points:s.progress.points, owned:s.inventory.owned.length}; }')
            if after['points'] < before:
                log_ok('상점 구매: 별 %d → %d, 보유 %d개' % (before, after['points'], after['owned']))
            else:
                log_fail('구매 실패: %s → %s' % (before, after))
        else:
            log_fail('상점에 구매 가능한 아이템이 없음')
        shot(page, '16-shop-after')

        # 12) 설정: 다크 모드
        page.click('[data-act="modal-close"]')
        page.wait_for_timeout(300)
        page.click('[data-act="settings-open"]')
        page.wait_for_timeout(500)
        shot(page, '17-settings')
        page.click('[data-act="set-mode"][data-value="dark"]')
        page.wait_for_timeout(400)
        shot(page, '18-settings-dark')
        page.click('[data-act="modal-close"]')
        page.wait_for_timeout(400)
        shot(page, '19-home-dark')
        mode = page.evaluate('() => document.documentElement.getAttribute("data-mode")')
        if mode == 'dark':
            log_ok('다크 모드 적용')
        else:
            log_fail('다크 모드 미적용')

        # 13) 밝게 되돌리기
        page.click('[data-act="settings-open"]')
        page.wait_for_timeout(300)
        page.click('[data-act="set-mode"][data-value="light"]')
        page.wait_for_timeout(300)
        page.click('[data-act="modal-close"]')
        page.wait_for_timeout(300)

        # 14) 기록 / 통계
        page.click('.nav-item[data-tab="records"]')
        page.wait_for_timeout(500)
        shot(page, '20-records')
        page.click('.nav-item[data-tab="stats"]')
        page.wait_for_timeout(500)
        shot(page, '21-stats')
        if page.locator('.stat-card').count() >= 6:
            log_ok('통계 카드 렌더')
        else:
            log_fail('통계 카드 부족')

        # 15) 업적
        page.click('[data-act="achievements-open"]')
        page.wait_for_timeout(500)
        shot(page, '22-achievements')
        page.click('[data-act="modal-close"]')
        page.wait_for_timeout(200)

        # 16) 백업 내보내기 (다운로드)
        page.click('[data-act="settings-open"]')
        page.wait_for_timeout(300)
        try:
            with page.expect_download(timeout=5000) as dl:
                page.click('[data-act="data-export"]')
            d = dl.value
            path = d.path()
            with open(path, encoding='utf-8') as f:
                payload = json.load(f)
            if payload.get('app') == 'NOAH Daily' and payload['data']['tasks']:
                log_ok('백업 내보내기: %s (%d 할 일)' % (d.suggested_filename, len(payload['data']['tasks'])))
            else:
                log_fail('백업 내용 이상')
        except Exception as e:
            log_fail('백업 내보내기 실패: %s' % e)
        page.click('[data-act="modal-close"]')
        page.wait_for_timeout(200)

        # 16b) 연말 결산
        page.click('.nav-item[data-tab="home"]')
        page.wait_for_timeout(500)
        if page.locator('.season-card').count():
            log_ok('홈 연말 시즌 카드 노출')
        else:
            log_fail('연말 시즌 카드 없음')
        page.click('[data-act="review-open"]')
        page.wait_for_timeout(700)
        shot(page, '23-review')
        r = page.evaluate("() => ND.Logic.yearReview(ND.App.getState(), ND.SEASON.reviewYear)")
        shown = page.evaluate("() => document.querySelector('.modal__body').innerText")
        if page.locator('.review-hero').count() and '완료한 할 일' in shown and ('%d개' % r['tasks']['done']) in shown:
            log_ok('결산 화면 표시 (완료 %d개 · 활동 %d일 · 기분 %d일)' % (r['tasks']['done'], r['activeDays'], r['moods']['total']))
        else:
            log_fail('결산 화면 수치 불일치: %s' % r['tasks'])
        if page.locator('.review-months').count() or not r['hasData']:
            log_ok('결산 월별 그래프/빈 상태 처리')
        else:
            log_fail('결산 월별 그래프 없음')
        page.evaluate("() => { const b=document.querySelector('.modal__body'); b.scrollTop=b.scrollHeight; }")
        page.wait_for_timeout(300)
        shot(page, '24-review-bottom')
        page.click('[data-act="modal-close"]')
        page.wait_for_timeout(300)

        # 16c) 2027 목표 + 추천 습관
        page.click('[data-act="goals-open"]')
        page.wait_for_timeout(500)
        before_h = page.evaluate("() => ND.App.getState().habits.length")
        page.click('[data-act="tpl-add"][data-id="water"]')
        page.wait_for_timeout(500)
        after_h = page.evaluate("() => ND.App.getState().habits.length")
        if after_h == before_h + 1:
            log_ok('추천 습관 한 탭 추가 (%d → %d)' % (before_h, after_h))
        else:
            log_fail('추천 습관 추가 실패 (%d → %d)' % (before_h, after_h))
        page.click('[data-act="tpl-add"][data-id="water"]')
        page.wait_for_timeout(400)
        dup_h = page.evaluate("() => ND.App.getState().habits.length")
        if dup_h == after_h:
            log_ok('같은 추천 습관 중복 추가 방지')
        else:
            log_fail('추천 습관 중복 추가됨')
        page.click('[data-act="goal-new"]')
        page.wait_for_timeout(400)
        page.fill('#g-title', '2027 건강 목표')
        page.click('[data-act="goal-category"][data-value="health"]')
        page.wait_for_timeout(200)
        page.click('[data-act="goal-habit"] >> nth=0')
        page.wait_for_timeout(200)
        shot(page, '25-goal-editor')
        page.click('[data-act="goal-save"]')
        page.wait_for_timeout(700)
        goals = page.evaluate("() => ND.App.getState().goals")
        pj = page.evaluate("() => { const s=ND.App.getState(); const g=s.goals[0]; return g ? ND.Logic.goalProgress(s,g) : null; }")
        if len(goals) == 1 and goals[0]['title'] == '2027 건강 목표' and pj and pj['source'] == 'auto' and pj['linkedHabits'] == 1:
            log_ok('목표 저장 + 자동 진행률 연결 (습관 %d/%d)' % (pj['habitDone'], pj['habitScheduled']))
        else:
            log_fail('목표 저장 실패: %s / %s' % (goals, pj))
        shot(page, '26-goals')
        page.click('[data-act="goal-done"] >> nth=0')
        page.wait_for_timeout(500)
        gd = page.evaluate("() => ND.App.getState().goals[0].status")
        if gd == 'done':
            log_ok('목표 완료 처리')
        else:
            log_fail('목표 완료 처리 실패: %s' % gd)
        page.click('[data-act="modal-close"]')
        page.wait_for_timeout(400)
        if page.locator('.goal-card').count():
            log_ok('홈 목표 카드 표시')
        else:
            log_fail('홈 목표 카드 없음')
        shot(page, '27-home-goals')

        # 16d) 상점 새 아이템 구매·장착
        page.evaluate("() => { const s=ND.App.getState(); s.progress.points=3000; s.progress.xp=2400; ND.Storage.save(s); ND.App.render(); }")
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(300)
        page.click('[data-act="shop-open"]')
        page.wait_for_timeout(400)
        page.click('[data-act="shop-new-toggle"]')
        page.wait_for_timeout(400)
        n_items = page.locator('.shop-item').count()
        new_total = page.evaluate("() => ND.SHOP.filter(i => i.isNew).length")
        if n_items == new_total and n_items >= 40:
            log_ok('상점 새 아이템 필터 %d종' % n_items)
        else:
            log_fail('새 아이템 필터 이상 %d / %d' % (n_items, new_total))
        shot(page, '28-shop-new')
        buy_id = page.evaluate("() => document.querySelector('[data-act=shop-buy]').getAttribute('data-id')")
        owned_before = page.evaluate("() => ND.App.getState().inventory.owned.length")
        page.click('[data-act="shop-buy"] >> nth=0')
        page.wait_for_timeout(300)
        page.click('[data-act="confirm-ok"]')
        page.wait_for_timeout(600)
        owned_after = page.evaluate("() => ND.App.getState().inventory.owned.length")
        if owned_after == owned_before + 1 and page.evaluate("(id) => ND.Logic.owns(ND.App.getState(), id)", buy_id):
            log_ok('새 아이템 구매 (%s)' % buy_id)
        else:
            log_fail('새 아이템 구매 실패 (%s)' % buy_id)
        page.click('[data-act="modal-close"]')
        page.wait_for_timeout(300)

        # 16e) 방 테마 세트 적용
        page.evaluate("() => { const s=ND.App.getState(); ['bg_blossom','wp_petal','fl_grass','fd_decor_petal'].forEach(id => { if (s.inventory.owned.indexOf(id) < 0) s.inventory.owned.push(id); }); ND.Storage.save(s); ND.App.render(); }")
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(400)
        page.click('[data-act="room-set"][data-id="spring"]')
        page.wait_for_timeout(600)
        room = page.evaluate("() => ND.App.getState().inventory.room")
        if room['background'] == 'bg_blossom' and room['wallpaper'] == 'wp_petal' and room['floor'] == 'fl_grass' and room['decorA'] == 'fd_decor_petal':
            log_ok('방 테마 세트(봄 벚꽃) 한 번에 적용')
        else:
            log_fail('방 테마 세트 적용 실패: %s' % room)
        shot(page, '29-room-set')

        # 16f) 컬러 테마 10종 적용
        theme_ids = page.evaluate("() => ND.SHOP.filter(i => i.cat === 'theme').map(i => [i.id, i.themeId])")
        applied = 0
        for tid, accent in theme_ids:
            page.evaluate("(id) => { const s=ND.App.getState(); if (s.inventory.owned.indexOf(id) < 0) s.inventory.owned.push(id); ND.Storage.save(s); ND.App.render(); }", tid)
            page.wait_for_timeout(120)
            loc = page.locator('[data-act="theme-set"][data-id="%s"]' % tid)
            if loc.count():
                loc.first.click()
                page.wait_for_timeout(200)
                got = page.evaluate("() => document.documentElement.getAttribute('data-accent')")
                if got == accent:
                    applied += 1
        if applied == len(theme_ids) == 10:
            log_ok('컬러 테마 10종 모두 적용 확인')
        else:
            log_fail('테마 적용 %d / %d' % (applied, len(theme_ids)))
        shot(page, '30-theme-starnight')

        # 다크 모드 + 새 테마
        page.click('[data-act="settings-open"]')
        page.wait_for_timeout(300)
        page.click('[data-act="set-mode"][data-value="dark"]')
        page.wait_for_timeout(300)
        page.click('[data-act="modal-close"]')
        page.wait_for_timeout(300)
        shot(page, '31-dark-starnight')
        if page.evaluate("() => document.documentElement.getAttribute('data-mode')") == 'dark':
            log_ok('새 테마 + 다크 모드 적용')
        else:
            log_fail('다크 모드 미적용')
        page.click('[data-act="settings-open"]')
        page.wait_for_timeout(300)
        page.click('[data-act="set-mode"][data-value="light"]')
        page.wait_for_timeout(200)
        page.click('[data-act="modal-close"]')
        page.wait_for_timeout(300)

        # 16g) 320/390 넘침 확인
        for w in (320, 390):
            page.set_viewport_size({'width': w, 'height': 844})
            page.reload(wait_until='networkidle')
            page.wait_for_timeout(900)
            over = page.evaluate("() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
            home_ok = over['sw'] <= over['cw'] + 1
            page.click('[data-act="review-open"]')
            page.wait_for_timeout(600)
            over2 = page.evaluate("() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
            review_ok = over2['sw'] <= over2['cw'] + 1
            if w == 320:
                shot(page, '32-review-320')
            page.click('[data-act="modal-close"]')
            page.wait_for_timeout(200)
            page.click('[data-act="goals-open"]')
            page.wait_for_timeout(500)
            over3 = page.evaluate("() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
            goals_ok = over3['sw'] <= over3['cw'] + 1
            page.click('[data-act="modal-close"]')
            page.wait_for_timeout(200)
            page.click('.nav-item[data-tab="character"]')
            page.wait_for_timeout(300)
            page.click('[data-act="shop-open"]')
            page.wait_for_timeout(400)
            over4 = page.evaluate("() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
            shop_ok = over4['sw'] <= over4['cw'] + 1
            if w == 320:
                shot(page, '33-shop-320')
            page.click('[data-act="modal-close"]')
            page.wait_for_timeout(200)
            if home_ok and review_ok and goals_ok and shop_ok:
                log_ok('%dpx 넘침 없음 (홈·결산·목표·상점)' % w)
            else:
                log_fail('%dpx 넘침: %s %s %s %s' % (w, over, over2, over3, over4))
        page.set_viewport_size({'width': 390, 'height': 844})
        page.wait_for_timeout(300)

        # 17) 새로고침 후 데이터 유지
        page.reload(wait_until='networkidle')
        page.wait_for_timeout(900)
        cnt2 = page.evaluate('() => ND.App.getState().tasks.length')
        if cnt2 >= 2:
            log_ok('새로고침 후 데이터 유지')
        else:
            log_fail('새로고침 후 데이터 유실')
        rq = page.evaluate("() => ND.Logic.yearReview(ND.App.getState(), ND.SEASON.reviewYear)")
        if rq['tasks']['done'] >= 1 and rq['xp']['earned'] > 0:
            log_ok('새로고침 후 결산 집계 유지 (완료 %d개 · 올해 XP +%d)' % (rq['tasks']['done'], rq['xp']['earned']))
        else:
            log_fail('새로고침 후 결산 집계 유실: %s' % rq['tasks'])

        # 18) 서비스 워커 등록
        sw = page.evaluate('() => navigator.serviceWorker.getRegistrations().then(r => r.length)')
        if sw >= 1:
            log_ok('서비스 워커 등록 (오프라인 캐시)')
        else:
            log_fail('서비스 워커 미등록')

        # 19) 콘솔 에러
        if errors:
            for e in errors[:10]:
                log_fail(e)
        else:
            log_ok('콘솔 에러 없음')

        browser.close()
    httpd.shutdown()

    print('\n' + '=' * 60)
    print('스크린샷:', OUT)
    if issues:
        print('실패 %d건:' % len(issues))
        for i in issues:
            print(' -', i)
        sys.exit(1)
    print('모든 브라우저 테스트 통과 (%d개)' % len(steps))


if __name__ == '__main__':
    main()
