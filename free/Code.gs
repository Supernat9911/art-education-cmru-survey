// Run once from the Apps Script editor as the owner.
function setup() {
  const p = PropertiesService.getScriptProperties()
  if (p.getProperty('KEY') || p.getProperty('ID')) throw Error('Already configured')
  const book = SpreadsheetApp.create('Art Education CMRU • Responses')
  const sheet = book.getSheets()[0].setName('Responses')
  sheet.appendRow(columns_())
  sheet.setFrozenRows(1)
  p.setProperties({ID:book.getId(), KEY:Utilities.getUuid()+Utilities.getUuid()})
}
function columns_(){
  return ['UTC','group','consent_v1',...Array.from({length:12},(_,i)=>'PLO'+(1+Math.floor(i/2))+'_'+('DI'[i%2])),'feedback','request_id']
}
function doPost(e){
  try {
    const p=PropertiesService.getScriptProperties()
    const {body,signature}=JSON.parse(e.postData.contents)
    const key=p.getProperty('KEY')
    if(!key || typeof body!=='string'||body.length>9000) throw Error()
    const mac=Utilities.base64Encode(Utilities.computeHmacSha256Signature(body,key,Utilities.Charset.UTF_8))
    if(signature!==mac) throw Error()
    const {time,action,row,email}=JSON.parse(body)
    if(!Number.isFinite(time)||Math.abs(Date.now()-time)>90000) throw Error()
    const sheet=SpreadsheetApp.openById(p.getProperty('ID')).getSheetByName('Responses')
    if(sheet.getRange(1,1,1,17).getValues()[0].join()!=columns_().join()) throw Error()
    if(action==='read' && ['jaruwan_pen@g.cmru.ac.th','supernat99@gmail.com','jaruwanpengsiri@gmail.com'].includes(email)){
      return json_({ok:true,rows:sheet.getDataRange().getValues().slice(1).map(r=>r.slice(0,16))})
    }
    if(action!=='save'||!Array.isArray(row)||row.length!==16||row[1]!=='yes'||
       !row.slice(2,14).every(n=>Number.isInteger(n)&&n>=1&&n<=5)||
       typeof row[14]!=='string'||row[14].length>1200||!/^id-[a-f0-9-]{36}$/.test(row[15])) throw Error()
    saveRow_(sheet,row)
    return json_({ok:true})
  }catch(err){return json_({ok:false})}
}
function saveRow_(sheet,row){
    const lock=LockService.getScriptLock()
    lock.waitLock(12000)
    try{
      if(!sheet.getRange('Q:Q').createTextFinder(row[15]).matchEntireCell(true).findNext()){
        if(/^[\s]*[=+@-]/.test(row[14])) row[14]="'"+row[14]
        sheet.appendRow([new Date().toISOString(),...row])
        SpreadsheetApp.flush()
      }
    }finally{lock.releaseLock()}
}

// Editor-only verification. Uses a separate private workbook, never production ID.
function testStorage(){
  const p=PropertiesService.getScriptProperties()
  let id=p.getProperty('TEST_ID')
  if(id && id===p.getProperty('ID')) throw Error('Test and production must be separate')
  let book
  if(!id){
    book=SpreadsheetApp.create('ArtEd-CMRU • TEST ONLY • Storage verification')
    book.getSheets()[0].setName('Responses').appendRow(columns_())
    id=book.getId()
    p.setProperty('TEST_ID',id)
  }else book=SpreadsheetApp.openById(id)
  if(id===p.getProperty('ID')) throw Error('Test and production must be separate')
  const sheet=book.getSheetByName('Responses')
  if(sheet.getRange(1,1,1,17).getValues()[0].join()!==columns_().join()) throw Error('Invalid test headers')
  const before=sheet.getLastRow()
  const groups=['ผู้ใช้บัณฑิตและครูศิลปศึกษา','นักศึกษาและศิษย์เก่า','ผู้ทรงคุณวุฒิและผู้มีส่วนได้ส่วนเสีย']
  for(const group of groups){
    const row=[group,'yes',...Array.from({length:12},(_,i)=>i%2?4:2),'TEST ONLY — not research data','id-'+Utilities.getUuid()]
    saveRow_(sheet,row.slice())
    saveRow_(sheet,row.slice())
  }
  if(sheet.getLastRow()!==before+3) throw Error('Duplicate protection failed')
  const rows=sheet.getRange(before+1,1,3,17).getValues()
  rows.forEach((row,i)=>{
    if(row[1]!==groups[i] || !row.slice(3,15).every((n,j)=>n===(j%2?4:2))) throw Error('Read-back failed')
  })
  console.log('PASS: 3 groups written and read back; retry deduplicated; separate TEST_ID workbook only.')
}
function json_(data){
  return ContentService.createTextOutput(JSON.stringify(data)).setMimeType(ContentService.MimeType.JSON)
}
