#!/usr/bin/env python3
"""v1.2.0 보고용 스크린샷을 downloads/art 에 저장합니다."""
import os, sys, threading, http.server, socketserver, functools
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = '/workspace/downloads/art'
os.makedirs(ART, exist_ok=True)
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
        page.wait_for_timeout(400)

        page.click('.nav-item[data-tab="home"]')
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(ART, 'noah-daily-v120-home.png'))

        page.click('[data-act="share-open"]')
        page.wait_for_timeout(1500)
        page.screenshot(path=os.path.join(ART, 'noah-daily-v120-share-card.png'))
        # 카드 PNG 원본도 함께 저장
        data = page.evaluate("""async () => (await ND.ShareCard.png(ND.App.getState())).dataUrl""")
        import base64
        open(os.path.join(ART, 'noah-daily-v120-share-card-1080x1440.png'), 'wb').write(base64.b64decode(data.split(',')[1]))
        page.click('[data-act="modal-close"]')
        page.wait_for_timeout(300)

        page.click('.nav-item[data-tab="character"]')
        page.wait_for_timeout(500)
        page.evaluate('() => window.scrollTo(0, 940)')
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(ART, 'noah-daily-v120-decor.png'))

        page.evaluate('() => window.scrollTo(0, 0)')
        page.click('[data-act="room-preview"][data-id="spring"]')
        page.wait_for_timeout(600)
        page.evaluate('() => window.scrollTo(0, 0)')
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(ART, 'noah-daily-v120-decor-preview.png'))

        page.click('[data-act="room-preview-close"]')
        page.wait_for_timeout(300)
        page.click('[data-act="shop-open"]')
        page.wait_for_timeout(500)
        page.click('[data-act="shop-own"][data-value="unowned"]')
        page.wait_for_timeout(400)
        page.screenshot(path=os.path.join(ART, 'noah-daily-v120-shop-filter.png'))

        print('errors:', errs[:5])
        print('saved to', ART)
        b.close()
    httpd.shutdown()


if __name__ == '__main__':
    main()
