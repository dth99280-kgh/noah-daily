#!/usr/bin/env python3
"""화면 확인용 스크린샷: 캐릭터 탭(세트·테마), 상점 필터, 방 미리보기, 공유 카드."""
import os, sys, json, threading, http.server, socketserver, functools
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(ROOT), '.tmp', 'v120sh')
os.makedirs(OUT, exist_ok=True)

SEED = open(os.path.join(ROOT, 'tools', 'layout_probe.py'), encoding='utf-8').read().split('SEED = """')[1].split('"""')[0]


def main():
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT))
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                            timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        page = ctx.new_page()
        errs = []
        page.on('pageerror', lambda e: errs.append(str(e)))
        page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        page.goto(base + 'index.html', wait_until='networkidle')
        page.wait_for_timeout(300)
        page.evaluate(SEED)
        page.wait_for_timeout(300)
        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(500)
        for i, y in enumerate([900, 1350, 1900, 2400]):
            page.evaluate('(y) => window.scrollTo(0, y)', y)
            page.wait_for_timeout(250)
            page.screenshot(path=os.path.join(OUT, 'char-%d.png' % i))
        # 방 미리보기
        page.evaluate('() => window.scrollTo(0, 0)')
        page.click('[data-act="room-preview"][data-id="autumn"]')
        page.wait_for_timeout(500)
        page.evaluate('() => window.scrollTo(0, 0)')
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(OUT, 'char-preview.png'))
        page.evaluate('() => window.scrollTo(0, 620)')
        page.wait_for_timeout(250)
        page.screenshot(path=os.path.join(OUT, 'char-preview-banner.png'))
        page.click('[data-act="room-preview-close"]')
        page.wait_for_timeout(300)
        # 상점 필터
        page.click('[data-act="shop-open"]')
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(OUT, 'shop-all.png'))
        page.click('[data-act="shop-own"][data-value="owned"]')
        page.wait_for_timeout(350)
        page.screenshot(path=os.path.join(OUT, 'shop-owned.png'))
        page.click('[data-act="shop-own"][data-value="unowned"]')
        page.wait_for_timeout(350)
        page.screenshot(path=os.path.join(OUT, 'shop-unowned.png'))
        page.click('[data-act="modal-close"]')
        page.wait_for_timeout(300)
        # 방 슬롯 전체 보기
        page.click('[data-act="slot-select"][data-slot="bed"]')
        page.wait_for_timeout(300)
        page.click('[data-act="room-own"][data-value="all"]')
        page.wait_for_timeout(350)
        page.evaluate('() => window.scrollTo(0, 2200)')
        page.wait_for_timeout(250)
        page.screenshot(path=os.path.join(OUT, 'room-slot-all.png'))
        # 공유 카드
        page.evaluate('() => window.scrollTo(0, 0)')
        page.click('.nav-item[data-tab="home"]')
        page.wait_for_timeout(400)
        page.click('[data-act="share-open"]')
        page.wait_for_timeout(1400)
        page.screenshot(path=os.path.join(OUT, 'share-modal.png'))
        chk = page.evaluate("""() => { const img=document.querySelector('.share-preview img');
            return { has: !!img, w: img && img.naturalWidth, h: img && img.naturalHeight,
                     foot: !!document.querySelector('[data-act=share-save]') }; }""")
        print('share:', json.dumps(chk))
        # 다운로드 동작
        try:
            with page.expect_download(timeout=6000) as dl:
                page.click('[data-act="share-save"]')
            d = dl.value
            path = d.path()
            size = os.path.getsize(path) if path else 0
            print('download:', d.suggested_filename, size, 'bytes')
            if path:
                import shutil
                shutil.copy(path, os.path.join(OUT, 'downloaded.png'))
        except Exception as e:
            print('download 실패:', e)
        page.click('[data-act="modal-close"]')
        page.wait_for_timeout(200)
        # 기록 탭 공유 버튼
        page.click('.nav-item[data-tab="records"]')
        page.wait_for_timeout(400)
        page.screenshot(path=os.path.join(OUT, 'records.png'))
        print('errors:', errs[:6])
        b.close()
    httpd.shutdown()


if __name__ == '__main__':
    main()
