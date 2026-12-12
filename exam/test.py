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
 t.get_by_text('新增班級',exact=True).click()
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
 assert post('retake',c='82B',seat=8,ts=1)==401
 assert post('detail',c='82B',seat=8,ts=1)==401
 t.click('[aria-label="08 號錯題詳解"]')
 t.wait_for_selector('dialog[open]')
 assert '未填' in t.inner_text('dialog') and 'comparison' in t.inner_text('dialog')
 t.click('#close')
 t.click('[aria-label="08 號重考"]')
 t.get_by_text('平均 0.0 分').wait_for()
 t.locator('summary',has_text='重考前').click()
 t.click('button:text-is("還原")')
 t.get_by_text('平均 47.5 分').wait_for()
 t.click('[aria-label="08 號重考"]')
 t.get_by_text('平均 0.0 分').wait_for()
 assert post('submit',c='82B',seat=8,answers=key)==400
 t.click('#gate')
 t.get_by_text('停止收件',exact=True).wait_for()
 assert post('submit',c='82B',seat=8,answers=key)==200
 assert post('submit',c='82B',seat=8,answers=key)==409
 t.click('#refresh')
 t.get_by_text('平均 50.0 分').wait_for()
 t.click('[aria-label="08 號錯題詳解"]')
 t.wait_for_selector('dialog[open]')
 assert '全部答對' in t.inner_text('dialog')
 t.click('#close')
 t.click('#security summary')
 new=os.urandom(14).hex()
 for field,val in [('current',token),('newpass',new),('again',new)]:t.fill('#'+field,val)
 t.click('#change')
 t.get_by_text('密碼已更新',exact=False).wait_for()
 t.click('#logout');t.wait_for_selector('#pin')
 assert post('login',token=token)==401
 t.fill('#pin',new);t.click('button.primary')
 t.wait_for_selector('#gate')
 assert t.evaluate('document.documentElement.scrollWidth<=innerWidth')
 assert not errors,errors
 print('PASS: detail, archive, restore, closed gate, retake once, new score, password change and login')
 source=Path('_worker.mjs').read_text()
 papers=json.JSONDecoder().raw_decode(source.split('const mixedPapers=')[1])[0]
 def request(page,path,i,**kw):
  return page.request.post(url+'/api/'+path+'?paper='+str(i),data=kw,headers={'Origin':url,'Content-Type':'application/json'})
 for i,spec in enumerate(papers,1):
  s.goto(url+'/menu/#mix')
  s.select_option('#paper',str(i))
  s.wait_for_url(url+'/?paper='+str(i))
  s.wait_for_selector('#seat')
  assert '第'+str(i)+'卷' in s.inner_text('h1')
  assert request(s,'enter',i,c='82B',seat=8).status==400
  t.select_option('#paper',str(i))
  t.wait_for_url(url+'/teacher?paper='+str(i))
  t.get_by_text('開放收件',exact=True).wait_for()
  assert t.input_value('#cls')=='82B'
  assert '已交 0 人' in t.inner_text('#app')
  t.click('#gate')
  t.get_by_text('停止收件',exact=True).wait_for()
  assert request(s,'enter',i,c='82A',seat=8).status==400
  if i in (1,5,15):
   s.select_option('#cls','82B');s.fill('#seat','08');s.click('form button')
   for j in range(len(spec['q'])):
    s.wait_for_selector('[data-n]')
    for f in s.locator('[data-n]').all():
     n=int(f.get_attribute('data-n'))
     f.fill(spec['key'][n] if n else '')
    s.click('#next')
   assert '未填 1 格' in s.inner_text('.warn')
   s.click('#send');s.get_by_text('收件成功').wait_for()
  else:
   assert request(s,'submit',i,c='82B',seat=8,answers=['']+spec['key'][1:]).status==200
  assert request(s,'submit',i,c='82B',seat=8,answers=spec['key']).status==409
  d=request(t,'admin',i,c='82B').json()
  assert len(d['rows'])==1 and d['rows'][0]['score']==95 and len(d['stats'])==20
  ts=d['rows'][0]['ts']
  assert request(t,'detail',i,c='82B',seat=8,ts=ts).json()['wrong'][0]['note']
 assert request(t,'retake',15,c='82B',seat=8,ts=ts).status==200
 assert request(t,'admin',15,c='82B').json()['rows']==[]
 assert request(t,'admin',1,c='82B').json()['rows'][0]['score']==95
 assert len(request(t,'admin',0,c='82B').json()['rows'])==2
 assert request(t,'restore',15,c='82B',seat=8,ts=ts).status==200
 assert request(s,'enter',16,c='82B',seat=8).status==400
 assert not errors,errors
 print('PASS 15 papers, 20 blanks each, separate gates, grading, history and class isolation')
