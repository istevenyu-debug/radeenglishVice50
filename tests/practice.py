"""From repo root run python tests/practice.py after installing Playwright Chromium."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    page=browser.new_page(viewport={'width':360,'height':740})
    page.set_default_timeout(2000)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('dialog',lambda d:d.accept())
    page.goto(Path('trade-english-61-70.html').resolve().as_uri())
    assert page.evaluate('Q.map(q=>q.id)')==[61,62,63,64,65,66,67,69,70]
    for i,n in enumerate([8,9,7],1):
        page.click(f'[data-cards="{i}"]')
        for j in range(n):
            assert page.inner_text('.n')==f'{j+1} / {n}'
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            page.click('#next')
        page.click('#homeBtn')
        page.click(f'[data-practice="{i}"]')
        for j in range(3):
            q=page.evaluate('qById(state.ids[state.i])')
            assert q['template'].format(*q['answers'])==q['full']
            assert page.locator('.blank').count()==len(q['answers'])
            for field,answer in zip(page.locator('.blank').all(),q['answers']):
                field.fill(answer)
            page.click('#check')
            assert page.locator('.explain').count()==len(q['answers'])
            page.click('#nextBtn')
        assert page.inner_text('.score')=='100 分'
        page.click('#detail')
        assert page.locator('.term').count()==n
        page.click('#homeBtn')
    page.click('[data-practice="3"]')
    for j in range(3):
        page.click('#check')
        page.click('#nextBtn')
    assert page.inner_text('.score')=='0 分'
    page.click('#retry')
    assert page.evaluate('state.ids')==[67,69,70]
    assert not errors,errors
    print('PASS: 3 sets, 24 cards, correct answers, explanations and blank retries')
