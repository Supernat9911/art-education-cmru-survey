import {createRemoteJWKSet,jwtVerify,SignJWT} from 'jose'
import {groups,keys} from './dist/data.js'
const google=createRemoteJWKSet(new URL('https://www.googleapis.com/oauth2/v3/certs'))
const admins=['jaruwan_pen@g.cmru.ac.th','supernat99@gmail.com','jaruwanpengsiri@gmail.com']
const sessionName='__Host-arted_admin'
const sessionAge=30*24*60*60
const cookie=(value,age=sessionAge)=>`${sessionName}=${value}; Path=/; HttpOnly; Secure; SameSite=Strict; Max-Age=${age}`
async function sessionKey(env){
  return new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode('arted-admin-session-v1:'+env.CLIENT_ID+':'+env.KEY)))
}
export async function createSession(email,env,origin){
  if(!admins.includes(email))throw Error()
  return new SignJWT({email}).setProtectedHeader({alg:'HS256'}).setSubject(email).setIssuer('arted-admin').setAudience(origin).setIssuedAt().setExpirationTime('30d').sign(await sessionKey(env))
}
export async function readSession(value,env,origin){
  const {payload}=await jwtVerify(value,await sessionKey(env),{algorithms:['HS256'],issuer:'arted-admin',audience:origin,requiredClaims:['exp','iat','sub'],maxTokenAge:'30d'})
  if(!admins.includes(payload.email)||payload.sub!==payload.email)throw Error()
  return payload.email
}
export function adminEmail(payload){
  const email=typeof payload.email==='string'?payload.email.toLowerCase():''
  if(payload.email_verified!==true||!admins.includes(email))throw Error()
  return email
}
export function validate(d){
  if(!d||typeof d!=='object'||Array.isArray(d)||typeof d.feedback!=='string')throw Error()
  const scores=keys.map(k=>d[k])
  const comment=d.feedback?.trim()
  if(!Number.isInteger(d.group)||!groups[d.group]||d.consent!=='yes'||
    typeof comment!=='string'||comment.length>1200||/[@\x00-\x09\x0b-\x1f]|(?:[0-9๐-๙][ .()-]*){9}/u.test(comment)||
    !scores.every(x=>typeof x==='string'&&/^[1-5]$/.test(x))||
    typeof d.id!=='string'||!/^id-[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/.test(d.id))throw Error()
  return [groups[d.group],'yes',...scores.map(Number),comment,d.id]
}
async function sheets(env,message){
  const enc=new TextEncoder()
  const body=JSON.stringify({...message,time:Date.now()})
  const key=await crypto.subtle.importKey('raw',enc.encode(env.KEY),{name:'HMAC',hash:'SHA-256'},false,['sign'])
  const mac=await crypto.subtle.sign('HMAC',key,enc.encode(body))
  const signature=btoa(String.fromCharCode(...new Uint8Array(mac)))
  const res=await fetch(env.GAS_URL,{method:'POST',body:JSON.stringify({body,signature}),redirect:'follow'})
  const data=await res.json()
  if(!res.ok||data.ok!==true)throw Error()
  return data
}
export default {async fetch(req,env){
  const url=new URL(req.url)
  const path=url.pathname
  const reply=(data,status=200,extra={})=>Response.json(data,{status,headers:{'Cache-Control':'private, no-store',...extra}})
  if(!path.startsWith('/api/'))return env.ASSETS.fetch(req)
  if(!env.KEY||env.KEY.length<32||!/^https:\/\/script\.google\.com\/macros\/s\/[\w-]+\/exec$/.test(env.GAS_URL))return reply({},503)
  if(path==='/api/client')return reply({client:env.CLIENT_ID})
  if(req.method!=='POST'||req.headers.get('Origin')!==url.origin||req.headers.get('Content-Type')!=='application/json')return reply({},403)
  if(path==='/api/logout')return reply({ok:true},200,{'Set-Cookie':cookie('',0)})
  let message
  if(path==='/api/save'){
    if(!env.ACCEPTING||env.ACCEPTING!=='yes'||!env.NOTICE?.trim())return reply({},503)
    if(+req.headers.get('Content-Length')>16000)return reply({},413)
    try{
      const raw=await req.text()
      if(raw.length>9000)throw Error()
      const d=JSON.parse(raw)
      if(d.notice!==env.NOTICE.trim())return reply({},409)
      message={action:'save',row:validate(d)}
    }catch{return reply({},400)}
  }else if(path==='/api/admin'){
    try{
      if(!env.CLIENT_ID)throw Error()
      const authorization=req.headers.get('Authorization')
      let email
      if(authorization){
       const {payload}=await jwtVerify(authorization.split(' ')[1],google,{
        algorithms:['RS256'],issuer:['https://accounts.google.com','accounts.google.com'],
        audience:env.CLIENT_ID,requiredClaims:['exp','sub','iat'],maxTokenAge:'1h'})
       email=adminEmail(payload)
      }else{
       const value=req.headers.get('Cookie')?.split(';').map(s=>s.trim()).find(s=>s.startsWith(sessionName+'='))?.slice(sessionName.length+1)
       email=await readSession(value,env,url.origin)
      }
      message={action:'read',email}
    }catch{return reply({},403,{'Set-Cookie':cookie('',0)})}
  }else return reply({},404)
  try{
    const data=await sheets(env,message)
    if(message.action==='read')return reply({...data,admin:message.email},200,{'Set-Cookie':cookie(await createSession(message.email,env,url.origin))})
    return reply({ok:true})
  }catch{return reply({},502)}
}}
