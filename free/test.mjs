import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {createHmac} from 'node:crypto'
import vm from 'node:vm'
import worker,{validate} from './worker.js'
import {keys,groups} from './dist/data.js'
import {stats,valid,safe} from './stats.js'
const env={GAS_URL:'https://script.google.com/macros/s/test/exec',KEY:'x'.repeat(64),NOTICE:'test',ACCEPTING:'yes',CLIENT_ID:'test'}
const d={id:'id-'+crypto.randomUUID(),group:0,feedback:'=cmd',consent:'yes',notice:'test',...Object.fromEntries(keys.map((k,i)=>[k,i%2?'3':'2']))}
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
test('Worker to Apps Script integration with in-memory sheet',async t=>{
 const rows=[]
 const sheet={getRange:()=>({getValues:()=>[ctx.columns_()],createTextFinder:id=>({matchEntireCell:()=>({findNext:()=>rows.some(r=>r[16]===id)})})}),appendRow:r=>rows.push(r)}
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
})
