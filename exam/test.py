# Run against local.mjs only, with generated index.html and _worker.mjs
from playwright.sync_api import sync_playwright
from pathlib import Path
import os,re,json,sys
url='https://localhost:8111'
token=Path(sys.argv[1]).read_text().strip()
key=json.loads(re.search(r'const KEY=(\[.*?\]),',Path('_worker.mjs').read_text())[1])
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv('CHROMIUM'))
 t,s=[b.new_page(ignore_https_errors=True,viewport={'width':360,'height':740}) for _ in range(2)]
 errors=[]
 for x in [t,s]:
  x.set_default_timeout(3000)
  x.on('dialog',lambda d:d.accept())
  x.on('pageerror',lambda e:errors.append(str(e)))
 t.goto(url+'/teacher')
 t.fill('#pin',token);t.click('button.primary')
 t.locator('summary').first.click()
 t.fill('#new','82B');t.locator('form button').click()
 t.wait_for_selector('.seat')
 assert t.locator('.seat').count()==35
 t.click('[data-seat="3"]');t.click('#save')
 t.get_by_text('已儲存名單').wait_for()
 assert '34 人' in t.inner_text('#size')
 t.click('#members summary');t.click('#gate')
 t.get_by_text('停止收件',exact=True).wait_for()
 for x in [t,s]:assert x.evaluate('document.documentElement.scrollWidth<=innerWidth')
 s.goto(url);s.select_option('#cls','82B');s.fill('#seat','3');s.click('form button')
 s.get_by_text('座號不在本班名單內',exact=False).wait_for()
 s.fill('#seat','8');s.click('form button')
 for i in range(9):
  s.wait_for_selector('[data-n]')
  for f in s.locator('[data-n]').all():
   n=int(f.get_attribute('data-n'))
   f.fill(key[n] if n!=3 else ' ')
  s.click('#next')
 assert '未填 1 格' in s.inner_text('.warn')
 s.click('#send');s.get_by_text('收件成功').wait_for()
 t.click('#refresh');t.get_by_text('平均 95.0 分').wait_for()
 def post(path,**kw):
  return s.request.post(url+'/api/'+path,data=kw,headers={'Origin':url,'Content-Type':'application/json'}).status
 assert post('submit',c='82B',seat=8,answers=key)==409
 assert post('admin',c='82B')==401
 assert post('submit',c='82B',seat=9,answers=key[:-1])==400
 assert post('submit',c='82B',seat=9,answers=['']*20,score=100)==200
 t.click('#gate');t.get_by_text('開放收件',exact=True).wait_for()
 assert post('submit',c='82B',seat=10,answers=key)==400
 assert '平均 47.5 分' in t.inner_text('#app')
 assert not errors,errors
 print('PASS: class, 35 seats, absence, gate, 20 answers, 95/0, duplicate, auth, 360px')
