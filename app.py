import csv, io, os, secrets, re
from datetime import datetime, timezone
from pathlib import Path
from flask import Flask, request, abort, session, redirect, render_template, send_file
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from authlib.integrations.flask_client import OAuth
import google.auth
from google.auth.transport.requests import AuthorizedSession
import qrcode, openpyxl

app=Flask(__name__)
env=os.environ.get
url=env('PUBLIC_URL','http://localhost:3000').rstrip('/')
app.config.update(SECRET_KEY=env('SECRET_KEY') or secrets.token_hex(32),SESSION_COOKIE_SECURE=True,
 SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Lax',PERMANENT_SESSION_LIFETIME=1800,
 SESSION_REFRESH_EACH_REQUEST=False,MAX_CONTENT_LENGTH=16000)
limit=Limiter(get_remote_address,app=app,storage_uri=env('REDIS_URL','memory://'))
google_login=OAuth(app).register('google',client_id=env('CLIENT_ID'),client_secret=env('CLIENT_SECRET'),
 server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',client_kwargs={'scope':'openid email'})
admins={v.strip().lower() for v in env('ADMIN_EMAILS','').split(',') if v.strip()}
if len(admins)!=2 or not all(re.fullmatch(r'[^@\s]+@[^@\s]+',v) for v in admins):
 admins=set()
groups=['ผู้ใช้บัณฑิตและครูศิลปศึกษา','นักศึกษาและศิษย์เก่า','ผู้ทรงคุณวุฒิและผู้มีส่วนได้ส่วนเสีย']
prompts=['จากการสังเกตชั้นเรียน ครูใหม่ควรปรับวิธีสอนเรื่องใด และจะเห็นการเปลี่ยนแปลงจากผลงานผู้เรียนอย่างไร',
'ช่วงฝึกสอนมีงานใดที่ยังทำได้ยาก ควรเพิ่มประสบการณ์ใดในรายวิชาและประเมินด้วยหลักฐานอะไร',
'ในอีกห้าปี บัณฑิตควรสร้างคุณค่าใดแก่ชุมชน โปรดยกภารกิจและเกณฑ์ตัดสินความสำเร็จ']
items=[
('GA1 • สร้างคุณค่าใหม่','ออกแบบโครงงานศิลปะที่ตีความภูมิปัญญาล้านนาใหม่ร่วมกับชุมชน พร้อมอธิบายคุณค่าที่เกิดขึ้น','ศิลป|ล้านนา|ชุมชน','เพิ่มสตูดิโอร่วมกับชุมชน ให้เจ้าของภูมิปัญญาประเมินแฟ้มงาน'),
('GA2 • จัดการความขัดแย้ง','ปรับกิจกรรมเมื่อเสรีภาพในการแสดงออกขัดกับความเชื่อของผู้เรียน โดยให้ทุกฝ่ายมีส่วนร่วม','ขัดแย้ง|ความเชื่อ|แตกต่าง','จำลองกรณีขัดแย้งและให้คะแนนเหตุผลในการปรับแผน'),
('GA3 • รับผิดชอบ','ตรวจสอบสิทธิ์และเปิดเผยแหล่งที่มาของภาพที่ใช้สอน รวมถึงภาพจาก AI','ลิขสิทธิ์|ดิจิทัล|AI','ตรวจบันทึกแหล่งภาพและสิทธิ์ก่อนจัดนิทรรศการ'),
('GA4 • ผู้เรียนกำกับตนเอง','ชวนผู้เรียนกำหนดเป้าหมาย เลือกสื่อ และสะท้อนพัฒนาการผ่านแฟ้มผลงาน','แฟ้ม|เป้าหมาย|สะท้อน','ทดลองใช้แฟ้มงานพร้อมแบบประเมินตนเองก่อนและหลังเรียน'),
('GA5 • ออกแบบการเรียนรู้','กำหนดผลลัพธ์ที่สังเกตได้และสร้างเกณฑ์ประเมินที่แยกกระบวนการคิดออกจากทักษะเชิงช่าง','ประเมิน|เกณฑ์|ผลลัพธ์','ให้ผู้ประเมินสองคนทดลองใช้รูบริกกับผลงานเดียวกัน'),
('GA5 • พัฒนาการสอน','ใช้หลักฐานจากผลงานนักเรียนเพื่อปรับบทเรียนรอบถัดไปและตรวจผลการปรับ','สอน|บทเรียน|ฝึก','เพิ่มการฝึกสอนสองรอบพร้อมเปรียบเทียบหลักฐานการเรียนรู้')]
header=['UTC','group','consent_v1']+[f'PLO{i+1}_{k}' for i in range(len(items)) for k in 'DI']+['feedback']
def ready():
 return bool(admins) and url.startswith('https://') and len(env('SECRET_KEY',''))>=32 and all(env(k) for k in ['SHEET_ID','CLIENT_ID','CLIENT_SECRET','NOTICE','REDIS_URL'])
def sheet(row=None):
 creds,_=google.auth.default(scopes=['https://www.googleapis.com/auth/spreadsheets'])
 base=f"https://sheets.googleapis.com/v4/spreadsheets/{env('SHEET_ID')}/values/Responses!A:P"
 with AuthorizedSession(creds) as client:
  if row:
   res=client.post(base+':append?valueInputOption=RAW&insertDataOption=INSERT_ROWS',json={'values':[row]},timeout=12)
   res.raise_for_status()
   if res.json()['updates']['updatedRows']!=1: abort(503)
  else:
   res=client.get(base,timeout=15)
   res.raise_for_status()
   values=res.json().get('values',[])
   if not values or values[0]!=header: abort(503)
   return [r[:15]+[r[15] if len(r)>15 else ''] for r in values[1:] if r]
@app.after_request
def security(r):
 ancestors="'none'"
 if not ready() and request.method in ('GET','HEAD') and request.endpoint in ('home','survey','example'):
  ancestors="https://chatgpt.com https://chat.openai.com https://chatgpt.site https://*.chatgpt.site"
 r.headers.update({'Cache-Control':'no-store','Content-Security-Policy':f"default-src 'self'; frame-ancestors {ancestors}; base-uri 'none'; form-action 'self'",'Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff','Strict-Transport-Security':'max-age=31536000'})
 return r
@app.before_request
def protect():
 if request.path.startswith('/admin') and session.get('email') not in admins: abort(403)
 if request.method=='POST' and (not session.get('csrf') or request.form.get('csrf')!=session['csrf']): abort(403)
@app.context_processor
def common():
 from PIL import Image
 logo_path=Path(app.static_folder,"logo.png")
 layout="banner"
 if logo_path.exists():
  with Image.open(logo_path) as im:
   if abs(im.width/im.height-16/9)<0.01: layout="full"
   elif abs(im.width/im.height-1719/553)<0.005: layout="strip"
 return dict(groups=groups,items=items,prompts=prompts,url=url,notice=env('NOTICE'),ready=ready(),logo=logo_path.exists(),logo_layout=layout,csrf=session.setdefault('csrf',secrets.token_hex(24)))
@app.get('/')
def home(): return render_template('index.html',g=None)
@app.route('/survey/<int:g>',methods=['GET','POST'])
@limit.limit('15/minute',methods=['POST'])
def survey(g):
 if g>=3: abort(404)
 if request.method=='GET': return render_template('index.html',g=g)
 if not ready(): abort(503)
 f=request.form
 scores=[f.get(k) for k in header[3:-1]]
 comment=f.get('feedback','').strip()
 if f.get('consent')!='yes' or any(s not in list('12345') for s in scores) or len(comment)>1200 or re.search(r'[\x00-\x08\x0b-\x1f]|@|(?:\d[ -]?){9}',comment): abort(400)
 sheet([datetime.now(timezone.utc).isoformat(),groups[g],'yes',*map(int,scores),comment])
 session.pop('csrf')
 session['saved']=True
 return redirect('/thanks',303)
@app.get('/thanks')
def thanks():
 if not session.pop('saved',False): return redirect('/')
 return render_template('index.html',done=True)
@app.get('/login')
@limit.limit('15/minute')
def login():
 if not ready(): abort(503)
 session.clear()
 return google_login.authorize_redirect(url+'/callback',prompt='select_account')
@app.get('/callback')
def callback():
 user=google_login.authorize_access_token()['userinfo']
 email=user.get('email','').lower()
 session.clear()
 if user.get('email_verified') is not True or email not in admins: abort(403)
 session.permanent=True
 session['email']=email
 return redirect('/admin')
@app.post('/admin/logout')
def logout():
 session.clear()
 return redirect('/')
@app.get('/qr.png')
def qr():
 if not ready(): abort(503)
 buf=io.BytesIO()
 qrcode.make(url+'/').save(buf,format='PNG')
 buf.seek(0)
 return send_file(buf,mimetype='image/png')
def analyze(rows):
 stats=[]
 if rows:
  for i,item in enumerate(items):
   d,j=[sum(int(r[c]) for r in rows)/len(rows) for c in (3+i*2,4+i*2)]
   stats.append([f'PLO{i+1} '+item[0],d,j,j-d,(j-d)/d,sum(bool(re.search(item[2],r[-1],re.I)) for r in rows),item[3]])
 return sorted(stats,key=lambda s:-s[4])
def totals(rows):
 n=len(rows)*len(items)
 if not n: return None
 d,i=[sum(sum(map(int,r[c:15:2])) for r in rows) for c in (3,4)]
 return dict(current=d,target=i,maximum=n*5,d=d/n,i=i/n,gap=(i-d)/n,pni=(i-d)/d)

@app.get('/example')
def example():
 if ready(): abort(404)
 rows=[['',groups[0],'yes',3,5,4,4,3,4,4,5,2,4,4,4,'']]
 return render_template('example.html',stats=analyze(rows),score=totals(rows))

@app.get('/admin')
@limit.limit('25/minute')
def dashboard():
 if not ready(): abort(503)
 rows=sheet()
 if any(len(r)!=16 or r[1] not in groups or r[2]!='yes' or
        any(str(x) not in list('12345') for x in r[3:15]) for r in rows):
  abort(503,description='ตรวจพบข้อมูลไม่ครบหรือคะแนนผิดช่วงใน Responses')
 counts=[sum(r[1]==name for r in rows) for name in groups]
 group=request.args.get('group','')
 if group and group not in groups: abort(400)
 if group: rows=[r for r in rows if r[1]==group]
 stats=analyze(rows)
 fmt=request.args.get('export')
 if not fmt: return render_template('admin.html',rows=rows,score=totals(rows),stats=stats,counts=counts,group=group)
 data=[header]+[r[:-1]+[("'"+r[-1]) if re.match(r'^[\s\ufeff]*[=+@\-＝＋＠－]',r[-1]) else r[-1]] for r in rows]
 if fmt=='csv':
  out=io.StringIO()
  csv.writer(out).writerows(data)
  b=io.BytesIO(out.getvalue().encode('utf-8-sig'))
 elif fmt=='xlsx':
  w=openpyxl.Workbook()
  for r in data: w.active.append(r)
  score=totals(rows)
  if score:
   overview=w.create_sheet('Overview')
   overview.append(['Group','Responses','Total D','Total I','Max each','Mean D','Mean I','Gap','PNI Modified'])
   overview.append([group or 'ทุกกลุ่ม',len(rows),*score.values()])
  summary=w.create_sheet('PNI')
  for r in [['PLO','D','I','Gap','PNI Modified','mentions','action']]+stats: summary.append(r)
  b=io.BytesIO()
  w.save(b)
  b.seek(0)
 else: abort(400)
 return send_file(b,download_name='CMRU.'+fmt,as_attachment=True)
