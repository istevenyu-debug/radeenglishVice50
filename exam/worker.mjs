const KEY=__KEY__, HASH='__HASH__', all=Array.from({length:35},(_,i)=>i+1)
const json=(v,status=200)=>Response.json(v,{status,headers:{'Cache-Control':'no-store'}})
const fail=(msg,status=400)=>json({error:msg},status)
const norm=x=>x.trim().toLowerCase().replace(/\s+/g,' ')
const digest=async x=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(x))),b=>b.toString(16).padStart(2,'0')).join('')
const NOTES=__NOTES__
async function derive(password,salt){
  const enc=new TextEncoder()
  const key=await crypto.subtle.importKey('raw',enc.encode(password),'PBKDF2',false,['deriveBits'])
  const bits=await crypto.subtle.deriveBits({name:'PBKDF2',hash:'SHA-256',iterations:100000,salt:enc.encode(salt)},key,256)
  return Array.from(new Uint8Array(bits),b=>b.toString(16).padStart(2,'0')).join('')
}
let ready
async function init(db){
  await db.batch([
    db.prepare('CREATE TABLE IF NOT EXISTS mix_gates(paper INTEGER,c TEXT,opened INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(paper,c))'),
    db.prepare('CREATE TABLE IF NOT EXISTS history(c TEXT,seat INTEGER,answers TEXT NOT NULL,score INTEGER,ts INTEGER,PRIMARY KEY(c,seat,ts))'),
    db.prepare('CREATE TABLE IF NOT EXISTS credentials(id INTEGER PRIMARY KEY,salt TEXT,hash TEXT)'),
    db.prepare('CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY,version TEXT,expires INTEGER)'),
    db.prepare('CREATE TABLE IF NOT EXISTS attempts(ip TEXT PRIMARY KEY,n INTEGER,expiry INTEGER)'),
    db.prepare('CREATE TABLE IF NOT EXISTS classes(name TEXT PRIMARY KEY, seats TEXT NOT NULL, opened INTEGER DEFAULT 0, rev INTEGER DEFAULT 1)'),
    db.prepare('CREATE TABLE IF NOT EXISTS results(c TEXT, seat INTEGER, answers TEXT NOT NULL, score INTEGER, ts INTEGER, PRIMARY KEY(c,seat))'),
    db.prepare('INSERT OR IGNORE INTO classes(name,seats) VALUES(?,?)').bind('82A',JSON.stringify(all))
  ])
}
const mixedPapers=__PAPERS__,menuPages=__PAGES__
async function handle(req,env){
  const url=new URL(req.url), path=url.pathname
  if(!path.startsWith('/api/')){
    if(path==='/menu')return Response.redirect(url.origin+'/menu/',302)
    if(Object.hasOwn(menuPages,path))return new Response(menuPages[path],{headers:{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store','X-Frame-Options':'DENY'}})
    if(path!=='/' && path!=='/teacher')return new Response('Not found',{status:404})
    const r=await env.ASSETS.fetch(new Request(url.origin+'/',req))
    const res=new Response(r.body,r)
    res.headers.set('Cache-Control','no-store')
    res.headers.set('Content-Security-Policy',"default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
    res.headers.set('Referrer-Policy','no-referrer')
    return res
  }
  if(!env.DB)return fail('資料庫尚未連接',503)
  const db=env.DB
  await (ready??=init(db).catch(e=>{ready=null;throw e}))
  const id=url.searchParams.get('paper')??'0'
  if(!/^(0|[1-9]|1[0-5])$/.test(id))return fail('卷號無效')
  const paper=Number(id),mix=mixedPapers[paper-1]
  const answersKey=mix?mix.key:KEY,explanations=mix?mix.notes:NOTES
  const scoped=name=>paper?'@mix'+paper+':'+name:name
  const classQuery=paper?db.prepare('SELECT name,seats,rev,coalesce(g.opened,0) AS opened FROM classes LEFT JOIN mix_gates g ON g.c=classes.name AND g.paper=? ORDER BY name').bind(paper):db.prepare('SELECT * FROM classes ORDER BY name')
  if(path==='/api/classes'&&req.method==='GET')
    return json((await classQuery.all()).results.map(({name,opened})=>({name,opened})))
  if(req.method!=='POST'||req.headers.get('Origin')!==url.origin||req.headers.get('Content-Type')!=='application/json')return fail('請由本站操作',403)
  const body=await req.text()
  if(body.length>20000)return fail('資料過長')
  let b
  try{b=JSON.parse(body)}catch{return fail('格式錯誤')}
  if(!b||typeof b!=='object')return fail('格式錯誤')
  const {c,seat,answers,seats,opened,rev}=b
  if(path==='/api/enter'||path==='/api/submit'){
    if(typeof c!=='string'||!all.includes(seat))return fail('請選班級並輸入 01～35 號')
    const row=(await classQuery.all()).results.find(x=>x.name===c)
    if(!row?.opened)return fail('已停止收件，請聯絡老師。')
    if(!JSON.parse(row.seats).includes(seat))return fail('座號不在本班名單內，請向老師確認。')
    if(path==='/api/enter'){
      const done=await db.prepare('SELECT 1 FROM results WHERE c=? AND seat=?').bind(scoped(c),seat).first()
      return done?fail('此座號已繳交，無法重複作答。'):json({ok:true,questions:mix?.q})
    }
    if(!Array.isArray(answers)||answers.length!==20||answers.some(a=>typeof a!=='string'||a.length>120))return fail('答案格式有誤')
    const clean=answers.map(x=>x.trim())
    const score=answersKey.reduce((n,k,i)=>n+(norm(clean[i])===k?5:0),0)
    const r=await db.prepare(`INSERT OR IGNORE INTO results(c,seat,answers,score,ts)
      SELECT ?,?,?,?,? FROM classes WHERE name=? AND (CASE WHEN ?=0 THEN opened ELSE (SELECT opened FROM mix_gates WHERE c=classes.name AND paper=?) END)=1 AND EXISTS(SELECT 1 FROM json_each(classes.seats) WHERE value=?)`)
      .bind(scoped(c),seat,JSON.stringify(clean),score,Date.now(),c,paper,paper,seat).run()
    return r.meta.changes?json({ok:true}):fail('此座號已繳交，或老師已變更收件設定。請向老師確認。',409)
  }
  const cookie=(req.headers.get('Cookie')||'').match(/(?:^|; )__Host-te=([a-zA-Z0-9_-]+)/)?.[1]
  const sid=cookie?await digest(cookie):''
  if(path==='/api/logout'){
    await db.prepare('DELETE FROM sessions WHERE id=?').bind(sid).run()
    const r=json({ok:true});r.headers.set('Set-Cookie','__Host-te=; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age=0');return r
  }
  const auth=await db.prepare('SELECT salt,hash FROM credentials WHERE id=1').first()
  const version=auth?.hash||HASH
  const login=path==='/api/login'
  if(!login && (!sid || !(!auth && sid===HASH) &&
      !await db.prepare('SELECT 1 FROM sessions WHERE id=? AND version=? AND expires>?').bind(sid,version,Date.now()).first()))
    return fail('請重新登入教師後台',401)
  if(login||path==='/api/password'){
    const ip=await digest(req.headers.get('CF-Connecting-IP')||'local')
    const now=Date.now()
    const attempts=await db.prepare('SELECT n FROM attempts WHERE ip=? AND expiry>?').bind(ip,now).first()
    if(attempts?.n>=8)return fail('嘗試次數過多，請 10 分鐘後再試。',429)
    if(typeof b.token!=='string'||!b.token||b.token.length>128)return fail('請輸入目前密碼或專用碼')
    const check=auth?await derive(b.token,auth.salt):await digest(b.token)
    if(check!==version){
      await db.prepare('INSERT INTO attempts VALUES(?,1,?) ON CONFLICT(ip) DO UPDATE SET n=CASE WHEN expiry<=? THEN 1 ELSE n+1 END,expiry=excluded.expiry').bind(ip,now+600000,now).run()
      return fail('密碼或教師專用碼不正確',login?401:400)
    }
    let next=version
    if(!login){
      if(typeof b.password!=='string'||b.password.trim()!==b.password||b.password.length<10||b.password.length>128||b.password===b.token)
        return fail('新密碼需與舊密碼不同，長度 10～128 字，首尾不留空白。')
      const salt=crypto.randomUUID()
      next=await derive(b.password,salt)
      const changed=auth?await db.prepare('UPDATE credentials SET salt=?,hash=? WHERE id=1 AND hash=?').bind(salt,next,version).run():
        await db.prepare('INSERT OR IGNORE INTO credentials VALUES(1,?,?)').bind(salt,next).run()
      if(!changed.meta.changes)return fail('密碼已變更，請重新登入。',401)
    }
    const token=crypto.randomUUID()+crypto.randomUUID()
    await db.batch([
      db.prepare('DELETE FROM attempts WHERE ip=? OR expiry<=?').bind(ip,now),
      db.prepare('DELETE FROM sessions WHERE expires<=? OR id=?').bind(now,sid),
      db.prepare('INSERT INTO sessions VALUES(?,?,?)').bind(await digest(token),next,now+2592000000)
    ])
    const r=json({ok:true});r.headers.set('Set-Cookie','__Host-te='+token+'; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age=2592000');return r
  }
  if(['/api/detail','/api/retake','/api/restore'].includes(path)){
    if(typeof c!=='string'||c.includes(':')||!all.includes(seat)||!Number.isSafeInteger(b.ts))return fail('請重新整理成績')
    if(path==='/api/detail'){
      const table=b.archive===true?'history':'results'
      const row=await db.prepare('SELECT answers,score FROM '+table+' WHERE c=? AND seat=? AND ts=?').bind(scoped(c),seat,b.ts).first()
      if(!row)return fail('成績已變更，請更新名單。',409)
      const a=JSON.parse(row.answers)
      return json({score:row.score,wrong:answersKey.flatMap((k,i)=>norm(a[i])===k?[]:[{i,answer:a[i],...explanations[i]}])})
    }
    const args=[scoped(c),seat,b.ts]
    if(path==='/api/restore'){
      const restored=await db.batch([
        db.prepare('INSERT OR IGNORE INTO results(c,seat,answers,score,ts) SELECT c,seat,answers,score,ts FROM history WHERE c=? AND seat=? AND ts=? AND ts=(SELECT max(ts) FROM history WHERE c=? AND seat=?)').bind(...args,scoped(c),seat),
        db.prepare('DELETE FROM history WHERE c=? AND seat=? AND ts=? AND EXISTS(SELECT 1 FROM results WHERE c=? AND seat=? AND ts=?)').bind(...args,...args)
      ])
      return restored[0].meta.changes?json({ok:true}):fail('已有新成績或紀錄已變動，無法還原。',409)
    }
    // D1 batch runs both statements in a single transaction. Guard against a stale tab.
    const moved=await db.batch([
      db.prepare('INSERT INTO history SELECT c,seat,answers,score,ts FROM results WHERE c=? AND seat=? AND ts=?').bind(...args),
      db.prepare('DELETE FROM results WHERE c=? AND seat=? AND ts=? AND EXISTS(SELECT 1 FROM history WHERE c=? AND seat=? AND ts=?)').bind(...args,...args)
    ])
    return moved[1].meta.changes?json({ok:true}):fail('成績已變更，請更新名單。',409)
  }
  if(path==='/api/admin'){
    const classes=(await classQuery.all()).results
    const name=classes.find(x=>x.name===c)?.name||classes[0].name
    const rows=(await db.prepare('SELECT seat,score,answers,ts FROM results WHERE c=? ORDER BY seat').bind(scoped(name)).all()).results
    const stats=answersKey.map(k=>({key:k,blank:0,wrong:0}))
    for(const row of rows){
      const a=JSON.parse(row.answers)
      row.blank=a.filter(x=>!x).length
      a.forEach((x,i)=>{if(!x)stats[i].blank++;if(norm(x)!==answersKey[i])stats[i].wrong++})
      delete row.answers
    }
    const history=(await db.prepare('SELECT seat,score,ts FROM history WHERE c=? ORDER BY ts DESC').bind(scoped(name)).all()).results
    return json({questions:mix?.q,history,custom:!!auth,classes:classes.map(x=>({...x,seats:JSON.parse(x.seats)})),name,rows,stats})
  }
  if(typeof c!=='string'||!/^[\p{L}\p{N}_-]{1,16}$/u.test(c))return fail('班名限中英文、數字、底線或連字號，最多 16 字')
  if(path==='/api/create'){
    const r=await db.prepare('INSERT OR IGNORE INTO classes(name,seats) VALUES(?,?)').bind(c,JSON.stringify(all)).run()
    return r.meta.changes?json({ok:true}):fail('班級已存在')
  }
  if(path==='/api/save'){
    if(!Array.isArray(seats)||!seats.length||new Set(seats).size!==seats.length||seats.some(n=>!all.includes(n))||typeof opened!=='boolean'||!Number.isInteger(rev))return fail('請至少選一名學生')
    if(paper){
      const changed=await db.batch([
        db.prepare('INSERT INTO mix_gates(paper,c,opened) SELECT ?,name,? FROM classes WHERE name=? AND rev=? ON CONFLICT(paper,c) DO UPDATE SET opened=excluded.opened').bind(paper,+opened,c,rev),
        db.prepare('UPDATE classes SET seats=?,rev=rev+1 WHERE name=? AND rev=?').bind(JSON.stringify(seats),c,rev)
      ])
      return changed[1].meta.changes?json({ok:true}):fail('設定已變動，請重新整理後再試。',409)
    }
    const r=await db.prepare('UPDATE classes SET seats=?,opened=?,rev=rev+1 WHERE name=? AND rev=?').bind(JSON.stringify(seats),+opened,c,rev).run()
    return r.meta.changes?json({ok:true}):fail('設定已變動，請重新整理後再試。',409)
  }
  return fail('無此操作',404)
}
export default {async fetch(req,env){try{return await handle(req,env)}catch{return fail('連線暫時異常，請稍後再試。',503)}}}
