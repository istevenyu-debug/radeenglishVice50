from pathlib import Path
import json
menu=Path('pages/menu')
menu.mkdir(exist_ok=True,parents=True)
titles=[f"第{i}卷｜{s['start']}–{s['end']}句抽20格｜{s['label']}" for i,s in enumerate(json.loads(Path('exam/variants.json').read_text()),1)]
(menu/'index.html').write_text(Path('menu.html').read_text().replace('__TITLES__',json.dumps(titles,ensure_ascii=False)))
for n in [51,61]:
    source=Path(f'trade-english-{n}-{n+9}.html').read_text()
    folder=menu/str(n)
    folder.mkdir(exist_ok=True)
    i=source.index('function home(){')
    j=source.index('  const sets=SETS.map',i)
    source=source[:i]+"""function home(){
  window.scrollTo(0,0)
  const active=setById(Number(params.get('set')))||SETS[0];
  const sets=[active].map"""+source[j+len('  const sets=SETS.map'):]
    i=source.index("  let teacher=",i)
    j=source.index("  document.querySelectorAll('[data-cards]')",i)
    source=source[:i]+"""  $('#app').innerHTML='<div class="top"><b>第 UNIT 句</b><a href="../#START" class="btn">返回單元</a></div><div class="sets">'+sets+'</div>';
""".replace('UNIT',f'{n}–{n+9}').replace('START',str(n))+source[j:]
    source=source.replace('回首頁','回本組')
    (folder/'index.html').write_text(source)
