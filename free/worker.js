import {createRemoteJWKSet,jwtVerify} from 'jose'
import {groups,keys} from './dist/data.js'
const google=createRemoteJWKSet(new URL('https://www.googleapis.com/oauth2/v3/certs'))
const admins=['jaruwan_pen@g.cmru.ac.th','supernat99@gmail.com','jaruwanpengsiri@gmail.com']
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
  const reply=(data,status=200)=>Response.json(data,{status,headers:{'Cache-Control':'private, no-store'}})
  if(!path.startsWith('/api/'))return env.ASSETS.fetch(req)
  if(!env.KEY||env.KEY.length<32||!/^https:\/\/script\.google\.com\/macros\/s\/[\w-]+\/exec$/.test(env.GAS_URL))return reply({},503)
  if(path==='/api/client')return reply({client:env.CLIENT_ID})
  if(req.method!=='POST'||req.headers.get('Origin')!==url.origin||req.headers.get('Content-Type')!=='application/json')return reply({},403)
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
      const {payload}=await jwtVerify(req.headers.get('Authorization')?.split(' ')[1],google,{
        algorithms:['RS256'],issuer:['https://accounts.google.com','accounts.google.com'],
        audience:env.CLIENT_ID,requiredClaims:['exp','sub','iat'],maxTokenAge:'1h'})
      message={action:'read',email:adminEmail(payload)}
    }catch{return reply({},403)}
  }else return reply({},404)
  try{
    const data=await sheets(env,message)
    return reply(message.action==='read'?{...data,admin:message.email}:{ok:true})
  }catch{return reply({},502)}
}}
