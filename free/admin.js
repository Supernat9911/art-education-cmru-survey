import ExcelJS from 'exceljs'
import {groups,keys} from './dist/data.js'
import {stats,valid,safe} from './stats.js'
const el=id=>document.getElementById(id)
const message=t=>el('status').textContent=t
let token=''
let googleReady
function welcome(email=''){
 el('admin-email').textContent=email
 el('admin-welcome').hidden=!email
 el('admin-label').hidden=!!email
}
const headers=['UTC','กลุ่ม','consent_v1',...keys,'ข้อเสนอแนะ']
function add(parent,tag,text){
 const n=document.createElement(tag)
 n.textContent=text
 parent.append(n)
 return n
}
function card(title){
 const c=add(el('report'),'section','')
 c.className='card'
 add(c,'h2',title).className='h3'
 return c
}
function bar(c,label,value,max){
 add(c,'p',label)
 const b=add(c,'progress','')
 b.max=max||1;b.value=value;b.style.cssText='width:100%;accent-color:#6431b8'
}
async function getRows(){
 const r=await fetch('/api/admin',{method:'POST',credentials:'same-origin',headers:{...(token?{Authorization:'Bearer '+token}:{}),'Content-Type':'application/json'},body:'{}'})
 if(!r.ok)throw Error(String(r.status))
 const data=await r.json()
 token=''
 welcome(typeof data.admin==='string'?data.admin:'')
 return data.rows
}
function show(raw){
 const all=raw.filter(valid),rows=all.filter(r=>!el('group').value||r[1]===el('group').value)
 el('report').replaceChildren()
 message('ผู้ตอบทั้งหมด '+all.length+' ชุด · ข้ามแถวผิดรูปแบบ '+(raw.length-all.length))
 const c=card('จำนวนผู้ตอบแยกตามกลุ่ม')
 for(const g of groups){
   const n=all.filter(r=>r[1]===g).length
   bar(c,g+' · '+n,n,all.length)
 }
 const days=card('คำตอบ 14 วันล่าสุด · '+rows.length+' ชุดในกลุ่มที่เลือกทุกวันรวมกัน')
 const day=t=>new Date(+new Date(t)+25200000).toISOString().slice(0,10)
 const dates=rows.map(r=>day(r[0]))
 for(let j=13;j>=0;j--){
   const date=day(Date.now()-j*86400000),n=dates.filter(x=>x===date).length
   if(n)bar(days,date+' · '+n,n,rows.length)
 }
 if(!rows.length)return add(days,'p','ยังไม่มีข้อมูล')
 const scores=stats(rows)
 const fmt=x=>x.toFixed(2)
 const total=k=>rows.reduce((s,r)=>s+keys.reduce((a,_,j)=>a+(j%2===k?r[3+j]:0),0),0)
 const d=total(0),i=total(1),count=6*rows.length
 const sum=card('ภาพรวม · '+rows.length+' ชุด')
 add(sum,'p','ปัจจุบัน '+d+' คะแนน เฉลี่ย '+fmt(d/count)+' · คาดหวัง '+i+' คะแนน เฉลี่ย '+fmt(i/count))
 add(sum,'p','Gap '+fmt((i-d)/count)+' · PNI Modified '+((i-d)/d).toFixed(3))
 const matrix=groups.map(g=>stats(all.filter(r=>r[1]===g)))
 for(const [j,s] of scores.entries()){
   const box=card((j+1)+'. '+s.code+' · '+s.label)
   add(box,'p',s.statement)
   bar(box,'ปัจจุบัน '+fmt(s.d)+' (SD '+fmt(s.sdD)+')',s.d,5)
   bar(box,'คาดหวัง '+fmt(s.i)+' (SD '+fmt(s.sdI)+')',s.i,5)
   add(box,'strong','Gap '+fmt(s.gap)+' · PNI Modified '+s.pni.toFixed(3))
   if(!el('group').value)add(box,'p','PNI กลุ่ม 1 / 2 / 3 · '+matrix.map(m=>m.find(x=>x.code===s.code)?.pni.toFixed(3)??'–').join(' / '))
   if(s.mentions||s.gap>0)add(box,'p','พบคำสำคัญใน '+s.mentions+' ข้อความ · แนวทางให้พิจารณา — '+s.idea)
 }
 const feedback=card('ข้อเสนอแนะต้นฉบับ')
 feedback.style.overflowWrap='anywhere'
 for(const r of rows)if(r[15])add(feedback,'p',r[1]+' · '+r[15])
}
function download(blob,ext){
 const a=document.createElement('a')
 a.download='ArtEd-CMRU-survey-'+new Date().toISOString().slice(0,10)+'.'+ext;a.href=URL.createObjectURL(blob);a.click()
 setTimeout(()=>URL.revokeObjectURL(a.href),5000)
}
async function load(format){
 try{
   const raw=await getRows()
   el('tools').hidden=false;el('google').hidden=true
   el('logout').disabled=false
   show(raw)
   if(!format)return true
   const rows=raw.filter(valid).filter(r=>!el('group').value||r[1]===el('group').value)
   const data=[headers,...rows.map(r=>r.map(safe))]
   if(format==='csv'){
     download(new Blob(['\ufeff'+data.map(r=>r.map(v=>'"'+String(v).replaceAll('"','""')+'"').join(',')).join('\r\n')],{type:'text/csv'}),'csv')
   }else{
     const book=new ExcelJS.Workbook()
     const responses=book.addWorksheet('Responses')
     responses.addRows(data)
     responses.views=[{state:'frozen',ySplit:1}]
     responses.autoFilter={from:'A1',to:'P1'}
     responses.columns.forEach((column,j)=>{column.width=j===15?60:j<3?28:12})
     responses.getRow(1).font={bold:true,color:{argb:'FFFFFFFF'}}
     responses.getRow(1).fill={type:'pattern',pattern:'solid',fgColor:{argb:'FF6431B8'}}
     const summary=book.addWorksheet('PNI')
     const results=stats(rows)
     if(results.length)summary.addRows([Object.keys(results[0]),...results.map(Object.values)])
     summary.views=[{state:'frozen',ySplit:1}]
     summary.columns.forEach(column=>{column.width=22})
     const notes=book.addWorksheet('Method')
     notes.addRows([['Art Education CMRU Stakeholder Survey'],['D','ค่าเฉลี่ยสภาพปัจจุบัน'],['I','ค่าเฉลี่ยสภาพที่คาดหวัง'],['Gap','I-D'],['PNI Modified','(I-D)/D'],['SD','ส่วนเบี่ยงเบนมาตรฐานตัวอย่าง'],['จำนวนคำตอบ',rows.length],['กลุ่ม',el('group').value||'ทุกกลุ่ม'],['หมายเหตุ','การสังเคราะห์ใช้คำสำคัญ ควรอ่านข้อเสนอแนะประกอบ']])
     notes.getColumn(1).width=25;notes.getColumn(2).width=75
     download(new Blob([await book.xlsx.writeBuffer()]),'xlsx')
   }
 }catch(err){
   welcome()
   el('report').replaceChildren();el('tools').hidden=true;el('google').hidden=false
   message('ตรวจสิทธิ์หรือโหลดข้อมูลไม่สำเร็จ กรุณาลงชื่อเข้าใช้อีกครั้ง')
   token=''
   startGoogle().catch(()=>message('โหลด Google Login ไม่สำเร็จ กรุณาโหลดหน้าใหม่'))
   return false
 }
}
groups.forEach(g=>el('group').add(new Option(g,g)))
el('group').onchange=()=>load()
el('csv').onclick=()=>load('csv')
el('excel').onclick=()=>load('xlsx')
el('logout').onclick=async()=>{
 el('logout').disabled=true
 try{
  const r=await fetch('/api/logout',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:'{}'})
  if(!r.ok)throw Error()
  token='';welcome();el('report').replaceChildren()
  window.google?.accounts?.id?.disableAutoSelect?.()
  location.replace('/')
 }catch{el('logout').disabled=false;message('ออกจากระบบไม่สำเร็จ กรุณาลองอีกครั้ง')}
}
window.onpagehide=()=>{token='';welcome();el('report').replaceChildren()}
window.addEventListener('pageshow',e=>{if(e.persisted)load()})
function startGoogle(){
 if(!googleReady)googleReady=initGoogle().catch(err=>{googleReady=null;throw err})
 return googleReady
}
async function initGoogle(){
 const {client}=await (await fetch('/api/client')).json()
 if(!client)throw Error()
 const s=document.createElement('script')
 s.src='https://accounts.google.com/gsi/client'
 s.onload=()=>{
   message('ลงชื่อเข้าใช้ด้วยบัญชีผู้ดูแลหลักสูตร')
   google.accounts.id.initialize({client_id:client,callback:r=>{token=r.credential;load()}})
   google.accounts.id.renderButton(el('google'),{theme:'outline',size:'large'})
 }
 s.onerror=()=>message('โหลด Google Login ไม่สำเร็จ')
 document.head.append(s)
}
load()
