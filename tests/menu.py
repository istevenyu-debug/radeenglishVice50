"""After sh build-pages.sh, run with Python Playwright and Chromium."""
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
import os
from playwright.sync_api import sync_playwright
class Static(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
    def __init__(self,*args,**kwargs):
        super().__init__(*args,directory='pages',**kwargs)
server=ThreadingHTTPServer(('127.0.0.1',0),Static)
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    p=b.new_page(viewport={'width':360,'height':760})
    p.set_default_timeout(2500)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    root=f'http://127.0.0.1:{server.server_port}/menu/'
    p.goto(root)
    assert p.locator('.item').count()==7
    p.click('a[href="/menu/reading/"]')
    assert p.locator('article').count()==19 and p.locator('.word').count()==48
    assert p.locator('.term').count()==48
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    p.click('#toggle')
    assert p.locator('.word[aria-expanded=false]').count()==48
    p.locator('.word').first.click()
    assert p.locator('.word').first.inner_text()=='requested'
    p.click('#toggle')
    assert p.locator('.word[aria-expanded=true]').count()==48
    p.locator('summary').last.click()
    assert p.locator('.term:visible').count()==2
    p.goto(root)
    for start in range(51,110,10):
        p.click(f'[href="#{start}"]')
        p.wait_for_selector('.exam')
        assert p.locator('.item').count()==4
        if start>=71:
            assert p.locator('button:disabled').count()==4
        else:
            for i in range(3):
                p.locator('.item').nth(i).click()
                assert p.inner_text('h2')==f'第 {i+1} 次練習'
                p.click('[data-cards]');p.wait_for_selector('.flashCard');p.click('#homeBtn')
                p.click('[data-practice]');p.wait_for_selector('.blank');p.click('#homeBtn')
                p.click('[data-detail]');p.wait_for_selector('.term');p.click('#homeBtn')
                p.get_by_text('返回單元').click()
        p.click('#back')
    p.click('.mix')
    p.wait_for_selector('#paper')
    assert p.locator('#paper option').count()==16
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert not errors,errors
    print('PASS 7 entries; 6 units x 4; 6 practice groups; 15 dropdown options; 360px')
server.shutdown()
