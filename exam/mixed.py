import re,json,random
from pathlib import Path
from collections import Counter
def load(n):
    html=Path(f'../trade-english-{n}-{n+9}.html').read_text()
    return json.loads(re.search(r'id="qdata" type="application/json">(.+?)</script>',html)[1])
bank=load(51)+load(61)+json.loads(Path('additional.json').read_text())
groups=[(20,[51,71,91],'AB'),(30,[51,81],'ABC'),(60,[51],'易中難')]
easy=set('by meet receive copy line stock delay touch invoice model where range price list products lighter supply delivery check quality but cancel make discount payment import up possible in as send need once agent term information'.split())
hard=set('manufacturer certificate inspector concerning distribution arisen specialize affordable comparison relatively theirs showrooms appreciate following best-selling filed considerably competitors requesting consignment reasonably circumstances construed flexible instructed amend overdue settle association reduction maintain separate discontinued'.split())
def difficulty(word):
    return 1 if word in easy else 3 if word in hard or ' ' in word else 2
def produce():
    variants=[]
    for size,starts,labels in groups:
        for start in starts:
            uses=Counter()
            candidates=[(q['id'],j,w) for q in bank if start<=q['id']<start+size for j,w in enumerate(q['answers'])]
            for k,label in enumerate(labels):
                level=k+1 if size==60 else None
                rng=random.Random(4600+len(variants))
                selected=[];per_sentence=Counter();per_word=Counter();per_unit=Counter()
                for _ in range(20):
                    def weight(t):
                        i,j,w=t
                        return ((abs(difficulty(w)-level) if level else 0),per_word[w],uses[t],per_sentence[i],per_unit[(i-51)//10],rng.random())
                    choice=min((t for t in candidates if t not in selected),key=weight)
                    i,j,w=choice
                    selected.append(choice);per_sentence[i]+=1;per_word[w]+=1;per_unit[(i-51)//10]+=1
                uses.update(selected)
                variants.append(dict(start=start,end=start+size-1,label=label+('卷' if not level else ''),slots=sorted(selected)))
    return variants
def compile_papers():
    papers=[]
    for spec in json.loads(Path('variants.json').read_text()):
        slots={(i,j):w for i,j,w in spec['slots']}
        qs=[];key=[];notes=[]
        for q in bank:
            i=q['id']
            if not any(n==i for n,j in slots):continue
            assert spec['start']<=i<=spec['end']
            def replace(m):
                j=int(m[1]);word=q['answers'][j]
                if (i,j) not in slots:return word
                assert slots[i,j]==word
                item=q['items'][j] if 'items' in q else {}
                notes.append(dict(full=q['full'],correct=word,meaning=item.get('meaning',''),note=item.get('note',q.get('note')),phrase=item.get('key',''),example=item.get('example','')))
                key.append(word)
                return '{'+str(len(key)-1)+'}'
            qs.append([i,q['zh'],re.sub(r'{(\d+)}',replace,q['template'])])
        assert len(key)==len(slots)==20
        papers.append(dict(q=qs,key=key,notes=notes))
    assert len(papers)==15
    return papers
if __name__=='__main__':
    with open('variants.json','x') as f:
        f.write('[\n'+',\n'.join(json.dumps(s,ensure_ascii=False) for s in produce())+'\n]\n')
    for p in compile_papers():print(len(p['q']),sum(map(difficulty,p['key'])),len(set(p['key'])))
