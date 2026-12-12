import {items,groups} from './dist/data.js'
export function valid(r){
  return Array.isArray(r)&&r.length===16&&Number.isFinite(Date.parse(r[0]))&&groups.includes(r[1])&&r[2]==='yes'&&r.slice(3,15).every(n=>Number.isInteger(n)&&n>=1&&n<=5)&&typeof r[15]==='string'
}
export function stats(rows){
  if(!rows.length)return []
  const avg=a=>a.reduce((x,y)=>x+y,0)/a.length
  const sd=(a,m)=>Math.sqrt(a.reduce((s,n)=>s+(n-m)**2,0)/Math.max(1,a.length-1))
  return items.map(([label,statement,pattern,idea],j)=>{
    const ds=rows.map(r=>r[3+j*2]),is=rows.map(r=>r[4+j*2])
    const d=avg(ds),i=avg(is),gap=i-d
    const re=new RegExp(pattern,'i')
    return {code:'PLO'+(j+1),label,statement,d,i,sdD:sd(ds,d),sdI:sd(is,i),gap,pni:gap/d,mentions:rows.filter(r=>re.test(r[15])).length,idea}
  }).sort((a,b)=>b.pni-a.pni)
}
export const safe=v=>typeof v==='string'&&/^[\s\u0000-\u001f]*[=+@-]/.test(v)?"'"+v:v
