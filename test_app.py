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
