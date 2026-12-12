import {DatabaseSync} from 'node:sqlite'
import http from 'node:https'
import fs from 'node:fs'
import worker from './_worker.mjs'
const db=new DatabaseSync(':memory:')
const DB={prepare(sql){let a=[];return {bind(...args){a=args;return this},first(){return db.prepare(sql).get(...a)},all(){return {results:db.prepare(sql).all(...a)}},run(){return {meta:db.prepare(sql).run(...a)}}}},batch(stmt){db.exec('BEGIN');try{const results=stmt.map(s=>s.run());db.exec('COMMIT');return results}catch(e){db.exec('ROLLBACK');throw e}}}
const ASSETS={fetch(){return new Response(fs.readFileSync('index.html'),{headers:{'Content-Type':'text/html; charset=utf-8'}})}}
http.createServer({key:fs.readFileSync('local.key'),cert:fs.readFileSync('local.crt')},async(req,res)=>{
 let body='';for await(const c of req)body+=c
 let r=await worker.fetch(new Request('https://localhost:8111'+req.url,{headers:req.headers,method:req.method,body:body||undefined}),{DB,ASSETS})
 res.writeHead(r.status,Object.fromEntries(r.headers));res.end(await r.text())
}).listen(8111)
