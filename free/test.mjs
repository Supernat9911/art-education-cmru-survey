import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {createHmac} from 'node:crypto'
import vm from 'node:vm'
import worker,{validate,adminEmail,createSession,readSession} from './worker.js'
import {SignJWT,decodeJwt} from 'jose'
import {keys,groups} from './dist/data.js'
import {stats,valid,safe} from './stats.js'
const env={GAS_URL:'https://script.google.com/macros/s/test/exec',KEY:'x'.repeat(64),NOTICE:'test',ACCEPTING:'yes',CLIENT_ID:'test'}
const d={id:'id-'+crypto.randomUUID(),group:0,feedback:'=cmd',consent:'yes',notice:'test',...Object.fromEntries(keys.map((k,i)=>[k,i%2?'3':'2']))}
test('verified admin emails accept Google letter casing only for listed accounts',()=>{
 for(const email of ['JaruwanPengsiri@gmail.com','SUPERNAT99@GMAIL.COM','jaruwan_pen@g.cmru.ac.th'])assert.equal(adminEmail({email,email_verified:true}),email.toLowerCase())
 for(const payload of [{email:'jaruwanpengsiri@gmail.com',email_verified:false},{email:'unlisted@example.test',email_verified:true},{email_verified:true}])assert.throws(()=>adminEmail(payload))
})
test('persistent admin session restores access and logout clears its cookie',async t=>{
 const origin='https://survey.test'
 const email='jaruwanpengsiri@gmail.com'
 const session=await createSession(email,env,origin)
 assert.equal(await readSession(session,env,origin),email)
 const claims=decodeJwt(session)
 assert.equal(claims.exp-claims.iat,2592000)
 await assert.rejects(()=>readSession(session,{...env,KEY:'y'.repeat(64)},origin))
 await assert.rejects(()=>readSession(session,env,'https://other.test'))
 const key=new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode('arted-admin-session-v1:'+env.CLIENT_ID+':'+env.KEY)))
 const expired=await new SignJWT({email}).setProtectedHeader({alg:'HS256'}).setSubject(email).setIssuer('arted-admin').setAudience(origin).setIssuedAt(1).setExpirationTime(2).sign(key)
 await assert.rejects(()=>readSession(expired,env,origin))
 t.mock.method(globalThis,'fetch',async()=>Response.json({ok:true,rows:[]}))
 const call=(path,value=session,from=origin)=>worker.fetch(new Request(origin+'/api/'+path,{method:'POST',headers:{Origin:from,'Content-Type':'application/json',Cookie:'__Host-arted_admin='+value},body:'{}'}),env)
 const restored=await call('admin')
 assert.equal(restored.status,200)
 assert.equal((await restored.json()).admin,email)
 const renewed=restored.headers.get('Set-Cookie')
 for(const flag of ['HttpOnly','Secure','SameSite=Strict','Path=/','Max-Age=2592000'])assert(renewed.includes(flag))
 assert.equal((await call('admin',expired)).status,403)
 assert.equal((await call('admin',session,'https://other.test')).status,403)
 const out=await call('logout')
 assert.equal(out.status,200);assert(out.headers.get('Set-Cookie').includes('Max-Age=0'))
 assert.equal((await call('admin','')).status,403)
})
function request(path,body=d,origin='https://example.org'){
 return worker.fetch(new Request('https://example.org/api/'+path,{method:'POST',headers:{Origin:origin,'Content-Type':'application/json'},body:JSON.stringify(body)}),env)
}
test('deny forged login, malformed values and foreign origins',async()=>{
 assert.equal((await request('admin')).status,403)
 assert.equal((await request('save',d,'https://other.test')).status,403)
 for(const bad of [{consent:''},{group:3},{PLO1_I:6},{feedback:'099-1234567'},{feedback:'a@b'}])assert.equal((await request('save',{...d,...bad})).status,400)
})
test('scores and exports',()=>{
 const row=[new Date().toISOString(),...validate(d).slice(0,-1)]
 assert(valid(row));assert.equal(stats([row])[0].pni,.5)
 assert.equal(stats([row])[0].gap,1);assert.deepEqual(stats([]),[])
 assert.equal(safe(' =cmd'),"' =cmd")
})

test('closed collection and changed notices cannot save',async()=>{
 const requestFor=e=>worker.fetch(new Request('https://example.org/api/save',{method:'POST',headers:{Origin:'https://example.org','Content-Type':'application/json'},body:JSON.stringify(d)}),e)
 assert.equal((await requestFor({...env,ACCEPTING:'no'})).status,503)
 assert.equal((await requestFor({...env,NOTICE:''})).status,503)
 assert.equal((await requestFor({...env,NOTICE:'updated'})).status,409)
 assert.equal((await requestFor({...env,KEY:''})).status,503)
})

test('all groups and paired-score calculations preserve ordering',()=>{
 const row=(group,d,i)=>[new Date().toISOString(),groups[group],'yes',...keys.map((_,j)=>j%2?i:d),'']
 const rows=[row(0,2,4),row(1,4,4),row(2,3,1)]
 const result=stats(rows)[0]
 assert.equal(result.d,3);assert.equal(result.i,3);assert.equal(result.gap,0);assert.equal(result.pni,0)
 assert.equal(result.sdD,1)
 assert.equal(stats([row(0,4,2)])[0].pni,-.5)
 assert.equal(stats([row(0,5,5)])[0].pni,0)
 for(const bad of [null,{},[...row(0,1,1),42],row(0,0,5),row(0,2,6)])assert.equal(valid(bad),false)
 for(const bad of [null,[],{...d,feedback:3},{...d,id:'id-'+'-'.repeat(36)}])assert.throws(()=>validate(bad))
})
test('Worker to Apps Script integration with in-memory sheet',async t=>{
 const rows=[]
 const sheet={getDataRange:()=>({getValues:()=>[ctx.columns_(),...rows]}),getRange:()=>({getValues:()=>[ctx.columns_()],createTextFinder:id=>({matchEntireCell:()=>({findNext:()=>rows.some(r=>r[16]===id)})})}),appendRow:r=>rows.push(r)}
 const ctx=vm.createContext({
 PropertiesService:{getScriptProperties:()=>({getProperty:k=>env[k]})},
 SpreadsheetApp:{openById:()=>({getSheetByName:()=>sheet}),flush(){}},
 ContentService:{MimeType:{},createTextOutput:v=>({setMimeType:()=>v})},
 LockService:{getScriptLock:()=>({waitLock(){},releaseLock(){}})},
 Utilities:{Charset:{},base64Encode:b=>b.toString('base64'),computeHmacSha256Signature:(s,k)=>createHmac('sha256',k).update(s).digest()}
 })
 vm.runInContext(readFileSync('Code.gs','utf8'),ctx)
 const post=contents=>ctx.doPost({postData:{contents}})
 assert.equal(JSON.parse(post('{"body":"{}","signature":"bad"}')).ok,false)
 t.mock.method(globalThis,'fetch',async(url,opts)=>new Response(post(opts.body)))
 for(let i=0;i<3;i++){
   const input={...d,group:i,id:'id-'+crypto.randomUUID()}
   for(let j=0;j<2;j++)assert.equal((await request('save',input)).status,200)
   assert.equal(rows[i][1],groups[i]);assert.equal(rows[i][15],"'=cmd")
 }
 assert.equal(rows.length,3)
 for(const email of ['jaruwan_pen@g.cmru.ac.th','supernat99@gmail.com','jaruwanpengsiri@gmail.com','unlisted@example.test']){
   const body=JSON.stringify({time:Date.now(),action:'read',email})
   const signature=createHmac('sha256',env.KEY).update(body).digest('base64')
   const result=JSON.parse(post(JSON.stringify({body,signature})))
   assert.equal(result.ok,email!=='unlisted@example.test')
   if(result.ok){assert.equal(result.rows.length,3);assert.equal(result.rows[0].length,16)}
 }
})
