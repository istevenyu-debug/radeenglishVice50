from pathlib import Path
import json,re,hashlib,zipfile,sys,subprocess
from mixed import compile_papers
subprocess.run([sys.executable,'build-menu.py'],cwd='..',check=True)
pages={('/menu/'+str(f.parent.relative_to('../pages/menu'))+'/').replace('/./','/'):f.read_text() for f in Path('../pages/menu').glob('**/index.html') if f.parent.name in ('menu','51','61','reading')}
titles=json.loads(re.search(r'const titles=(.*)',pages['/menu/'])[1])
papers=compile_papers()
src=Path('../trade-english-61-70.html').read_text()
data=json.loads(re.search(r'id="qdata" type="application/json">(.+?)</script>',src)[1])
# Show four words in context. Number remaining gaps in reading order.
shown={(62,2),(63,1),(64,1),(66,2)}
questions=[];key=[];notes=[]
for q in data:
    def slot(m):
        j=int(m[1]); word=q['answers'][j]
        if (q['id'],j) in shown:return word
        item=q['items'][j]
        assert item['term']==word
        notes.append(dict(full=q['full'],correct=word,meaning=item['meaning'],note=item['note'],phrase=item['key'],example=item['example']))
        key.append(word)
        return '{'+str(len(key)-1)+'}'
    questions.append([q['id'],q['zh'],re.sub(r'{(\d+)}',slot,q['template'])])
assert len(key)==20
token=Path(sys.argv[1]).read_text().strip()
assert len(token)>=24
worker=Path('worker.mjs').read_text().replace('__HASH__',hashlib.sha256(token.encode()).hexdigest()).replace('__KEY__',json.dumps(key)).replace('__NOTES__',json.dumps(notes,ensure_ascii=False))
page=Path('index.html').read_text().replace('__Q__',json.dumps(questions,ensure_ascii=False))
page=page.replace('__TITLES__',json.dumps(titles,ensure_ascii=False))
worker=worker.replace('__PAPERS__',json.dumps(papers,ensure_ascii=False)).replace('__PAGES__',json.dumps(pages,ensure_ascii=False))
with zipfile.ZipFile(sys.argv[2],'w',zipfile.ZIP_DEFLATED) as z:
    z.writestr('index.html',page)
    z.writestr('_worker.js',worker)
