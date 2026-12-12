import unittest,io,openpyxl
from unittest.mock import patch
import app as a
class Tests(unittest.TestCase):
 def setUp(self):
  self.c=a.app.test_client()
 def test_public(self):
  self.assertEqual(self.c.get("/").data.count(b'class="card"'),3)
  for p in ['/','/survey/0','/survey/1','/survey/2']:
   self.assertEqual(self.c.get(p).status_code,200)
  self.assertEqual(self.c.post('/survey/0').status_code,403)
 def test_private(self):
  for p in ['/admin','/admin?export=xlsx','/admin?export=csv']:
   self.assertEqual(self.c.get(p).status_code,403)
 @patch('app.ready',return_value=True)
 @patch('app.sheet')
 @patch("app.admins",{"first@example.org","second@example.org"})
 def test_flow(self,sheet,ready):
  self.c.get('/survey/1')
  with self.c.session_transaction() as s: token=s['csrf']
  f=dict.fromkeys(a.header[3:-1],'2')
  f.update(csrf=token,feedback='=1+1',PLO1_I='4')
  self.assertEqual(self.c.post('/survey/1',data=f).status_code,400)
  f.update(consent='yes')
  self.assertEqual(self.c.post('/survey/1',data=f).status_code,303)
  row=sheet.call_args.args[0]
  self.assertEqual(a.analyze([row])[0][4],1)
  sheet.return_value=[row]
  with self.c.session_transaction() as s: s['email']=next(iter(a.admins))
  self.assertEqual(self.c.get('/admin').status_code,200)
  self.assertIn(b"'=1+1",self.c.get('/admin?export=csv').data)
  w=openpyxl.load_workbook(io.BytesIO(self.c.get('/admin?export=xlsx').data))
  self.assertEqual(w.active['P2'].data_type,'s')
  self.assertEqual(self.c.get('/qr.png').mimetype,'image/png')
 def test_totals(self):
  self.assertIsNone(a.totals([]))
  result=a.totals([['','','yes']+[d,i]*6+[''] for d,i in [(1,4),(3,5)]])
  self.assertEqual(result,dict(current=24,target=54,maximum=60,d=2,i=4.5,gap=2.5,pni=1.25))
 @patch('app.admins',{'test@example.org'})
 @patch('app.ready',return_value=True)
 @patch('app.sheet')
 def test_filtered_scores(self,sheet,ready):
  sheet.return_value=[['',name,'yes']+[n,5]*6+[''] for n,name in enumerate(a.groups,1)]
  with self.c.session_transaction() as s: s['email']='test@example.org'
  self.assertEqual(self.c.get('/example').status_code,404)
  page=self.c.get('/admin',query_string={'group':a.groups[1]})
  self.assertIn(b'<b>12</b> / 30',page.data)
  self.assertEqual(page.data.count(b'<progress max="5"'),12)
  w=openpyxl.load_workbook(io.BytesIO(self.c.get('/admin?export=xlsx').data))
  self.assertEqual(w['Overview']['C2'].value,36)
  sheet.return_value[0][3]=0
  self.assertEqual(self.c.get('/admin').status_code,503)
 @patch('app.ready',return_value=True)
 @patch('app.sheet')
 def test_receipt(self,sheet,ready):
  self.assertEqual(self.c.get('/thanks').status_code,302)
  for g in range(3):
   path=f'/survey/{g}'
   self.c.get(path)
   with self.c.session_transaction() as s: token=s['csrf']
   data=dict.fromkeys(a.header[3:-1],'3')
   data.update(csrf=token,consent='yes')
   self.assertEqual(self.c.post(path,data={**data,'PLO1_I':'6'}).status_code,400)
   from werkzeug.exceptions import ServiceUnavailable
   sheet.side_effect=ServiceUnavailable()
   self.assertEqual(self.c.post(path,data=data).status_code,503)
   self.assertEqual(self.c.get('/thanks').status_code,302)
   sheet.side_effect=None
   self.assertEqual(self.c.post(path,data=data).status_code,303)
   self.assertEqual(sheet.call_args.args[0][1],a.groups[g])
   self.assertIn('บันทึกคำตอบแล้ว',self.c.get('/thanks').text)
   self.assertEqual(self.c.get('/thanks').status_code,302)
   self.assertEqual(self.c.post(path,data=data).status_code,403)
 def test_preview_frames(self):
  def policy(path):
   return self.c.get(path).headers['Content-Security-Policy']
  with patch('app.ready',return_value=False):
   for path in ['/','/example','/survey/0']:
    self.assertIn('frame-ancestors https://chatgpt.com ',policy(path))
   self.assertIn("frame-ancestors 'none'",policy('/admin'))
  with patch('app.ready',return_value=True):
   self.assertIn("frame-ancestors 'none'",policy('/'))
 @patch('app.admins',{'one@example.org','two@example.org'})
 @patch('app.ready',return_value=True)
 @patch('app.sheet',return_value=[])
 @patch.object(a.google_login,'authorize_access_token')
 def test_login_permissions(self,token,sheet,ready):
  for email,verified,allowed in [('one@example.org',True,True),('two@example.org',True,True),('third@example.org',True,False),('one@example.org',False,False)]:
   token.return_value={'userinfo':{'email':email,'email_verified':verified}}
   self.assertEqual(self.c.get('/callback').status_code,302 if allowed else 403)
   self.assertEqual(self.c.get('/admin').status_code,200 if allowed else 403)
   if allowed:
    with self.c.session_transaction() as s: csrf=s['csrf']
    self.c.post('/admin/logout',data={'csrf':csrf})
    self.assertEqual(self.c.get('/admin').status_code,403)
  self.assertEqual(sheet.call_count,2)
