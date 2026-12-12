import io
import os
import shutil
import tempfile
import unittest
from unittest.mock import MagicMock, patch

import openpyxl
from PIL import Image

import app as a

ADMINS = {'first@example.org', 'second@example.org'}


def answers(d='3', i='3', **extra):
    data = {k: (d if k.endswith('_D') else i) for k in a.SCORE_KEYS}
    data.update(extra)
    return data


class Base(unittest.TestCase):
    def setUp(self):
        self.c = a.app.test_client()

    def token(self, path='/'):
        self.c.get(path)
        with self.c.session_transaction() as s:
            return s['csrf']

    def login(self, email='first@example.org'):
        with self.c.session_transaction() as s:
            s['email'] = email


class PublicTests(Base):
    def test_pages(self):
        home = self.c.get('/')
        self.assertEqual(home.status_code, 200)
        self.assertEqual(home.data.count(b'class="role"'), 3)
        for g in range(3):
            page = self.c.get(f'/survey/{g}')
            self.assertEqual(page.status_code, 200)
            self.assertIn(a.groups[g], page.text)
            self.assertIn(a.prompts[g], page.text)
            self.assertEqual(page.data.count(b'type="radio"'), 60)
        self.assertEqual(self.c.get('/survey/3').status_code, 404)
        self.assertEqual(self.c.post('/survey/0').status_code, 403)  # ไม่มี CSRF
        self.assertEqual(self.c.get('/healthz').json, {'ok': True, 'ready': False})

    def test_not_ready_blocks_submit_and_login(self):
        token = self.token('/survey/0')
        self.assertEqual(self.c.post('/survey/0', data=answers(csrf=token, consent='yes')).status_code, 503)
        self.assertEqual(self.c.get('/login').status_code, 503)
        self.assertEqual(self.c.get('/qr.png').status_code, 503)

    def test_preview_frames(self):
        def policy(path):
            return self.c.get(path).headers['Content-Security-Policy']
        with patch('app.ready', return_value=False):
            for path in ['/', '/example', '/survey/0']:
                self.assertIn('frame-ancestors https://chatgpt.com ', policy(path))
            self.assertIn("frame-ancestors 'none'", policy('/admin'))
        with patch('app.ready', return_value=True):
            self.assertIn("frame-ancestors 'none'", policy('/'))

    def test_example(self):
        page = self.c.get('/example')
        self.assertEqual(page.status_code, 200)
        self.assertIn('PNI Modified', page.text)


@patch('app.ready', return_value=True)
@patch('app.sheet')
class SubmitTests(Base):
    def test_each_group_saves_one_row(self, sheet, ready):
        self.assertEqual(self.c.get('/thanks').status_code, 302)
        for g in range(3):
            path = f'/survey/{g}'
            token = self.token(path)
            data = answers(csrf=token, consent='yes')
            self.assertEqual(self.c.post(path, data={**data, 'PLO1_I': '6'}).status_code, 400)
            from werkzeug.exceptions import ServiceUnavailable
            sheet.side_effect = ServiceUnavailable()
            self.assertEqual(self.c.post(path, data=data).status_code, 503)
            self.assertEqual(self.c.get('/thanks').status_code, 302)
            sheet.side_effect = None
            self.assertEqual(self.c.post(path, data=data).status_code, 303)
            row = sheet.call_args.args[0]
            self.assertEqual(row[1], a.groups[g])
            self.assertEqual(len(row), a.NCOL)
            self.assertIn('บันทึกคำตอบแล้ว', self.c.get('/thanks').text)
            self.assertEqual(self.c.get('/thanks').status_code, 302)
            self.assertEqual(self.c.post(path, data=data).status_code, 403)  # ใช้ CSRF ซ้ำไม่ได้

    def test_validation_keeps_answers(self, sheet, ready):
        token = self.token('/survey/1')
        data = answers('2', '4', csrf=token, feedback='ติดต่อ me@example.org')
        del data['PLO6_I']
        page = self.c.post('/survey/1', data=data)
        self.assertEqual(page.status_code, 400)
        self.assertIn('ครบทั้ง 12 รายการ', page.text)
        self.assertIn('อีเมล เบอร์โทร', page.text)
        self.assertIn('ยินยอม', page.text)
        self.assertEqual(page.data.count(b'checked'), 11)
        sheet.assert_not_called()
        for bad in ['โทร 081 234 5678', 'x\x01']:
            data = answers(csrf=token, consent='yes', feedback=bad)
            self.assertEqual(self.c.post('/survey/1', data=data).status_code, 400)
        sheet.assert_not_called()


class AnalysisTests(unittest.TestCase):
    def test_totals(self):
        self.assertIsNone(a.totals([]))
        result = a.totals([['', '', 'yes'] + [d, i] * 6 + [''] for d, i in [(1, 4), (3, 5)]])
        self.assertEqual(result, dict(current=24, target=54, maximum=60, d=2, i=4.5, gap=2.5, pni=1.25))

    def test_pni_ranking(self):
        row = ['', a.groups[0], 'yes', 2, 4, 4, 4, 3, 4, 4, 5, 2, 3, 5, 4, '']
        stats = a.analyze([row])
        self.assertEqual([s['code'] for s in stats][:2], ['PLO1', 'PLO5'])
        self.assertEqual(stats[0]['pni'], 1)
        self.assertEqual(stats[0]['rank'], 1)
        self.assertEqual(stats[0]['priority'], 'สูง')
        last = {s['code']: s for s in stats}
        self.assertEqual(last['PLO6']['priority'], 'บรรลุแล้ว')
        self.assertAlmostEqual(last['PLO6']['gap'], -1)

    def test_clean_rows(self):
        good = ['2026-12-01T00:00:00+00:00', a.groups[0], 'yes'] + ['3'] * 12 + ['']
        bad = good[:3] + ['0'] + ['3'] * 11 + ['']
        rows, skipped = a.clean_rows([good, bad, good[:5] + [''] * 11])
        self.assertEqual(len(rows), 1)
        self.assertEqual(skipped, 2)
        self.assertEqual(rows[0][3], 3)


@patch('app.admins', ADMINS)
class AdminTests(Base):
    def test_private_without_login(self):
        for p in ['/admin', '/admin?export=xlsx', '/admin?export=csv', '/admin/share']:
            self.assertEqual(self.c.get(p).status_code, 403)
        self.login('intruder@example.org')
        self.assertEqual(self.c.get('/admin').status_code, 403)
        with self.c.session_transaction() as s:
            self.assertNotIn('email', s)

    @patch('app.ready', return_value=True)
    @patch('app.sheet')
    def test_dashboard_and_exports(self, sheet, ready):
        rows = [[f'2026-12-0{n}T03:00:00+00:00', name, 'yes'] + [str(n), '5'] * 6 + ['=1+1' if n == 1 else 'ชุมชน']
                for n, name in enumerate(a.groups, 1)]
        rows.append(rows[0][:3] + ['9'] * 12 + [''])  # แถวเสีย ต้องถูกข้าม
        sheet.return_value = rows
        self.login()
        page = self.c.get('/admin')
        self.assertEqual(page.status_code, 200)
        self.assertIn('ข้ามข้อมูล 1 แถว', page.text)
        self.assertIn('Gap Analysis', page.text)
        self.assertIn('เปรียบเทียบ PNI Modified รายกลุ่ม', page.text)
        page = self.c.get('/admin', query_string={'group': a.groups[1]})
        self.assertIn('2.00', page.text)
        self.assertNotIn('รายกลุ่ม</h2>', page.text)
        self.assertEqual(self.c.get('/admin', query_string={'group': 'x'}).status_code, 400)
        self.assertEqual(self.c.get('/admin?export=pdf').status_code, 400)

        csv_data = self.c.get('/admin?export=csv').data
        self.assertIn(b"'=1+1", csv_data)
        self.assertTrue(csv_data.startswith('﻿'.encode()))

        res = self.c.get('/admin?export=xlsx')
        self.assertIn('attachment', res.headers['Content-Disposition'])
        w = openpyxl.load_workbook(io.BytesIO(res.data))
        self.assertEqual(w.sheetnames, ['Responses', 'Overview', 'Gap_PNI', 'PNI_by_group', 'Feedback', 'About'])
        self.assertEqual(w['Responses'].max_row, 4)
        self.assertEqual(w['Responses']['P2'].value, "'=1+1")
        self.assertEqual(w['Overview']['B2'].value, 3)
        self.assertEqual(w['Overview']['C2'].value, 36)
        self.assertEqual(w['Gap_PNI']['B2'].value, 'PLO1')
        self.assertAlmostEqual(w['PNI_by_group']['C2'].value, 4.0)

        w = openpyxl.load_workbook(io.BytesIO(self.c.get('/admin', query_string={'group': a.groups[1], 'export': 'xlsx'}).data))
        self.assertEqual(w['Overview']['C2'].value, 12)
        self.assertNotIn('PNI_by_group', w.sheetnames)

        self.assertEqual(self.c.get('/admin/share').status_code, 200)
        for q in ['', '?g=0', '?g=2']:
            self.assertEqual(self.c.get('/qr.png' + q).mimetype, 'image/png')

    @patch('app.ready', return_value=True)
    @patch('app.sheet', return_value=[])
    def test_empty_and_logout(self, sheet, ready):
        self.login()
        self.assertIn('ยังไม่มีคำตอบ', self.c.get('/admin').text)
        with self.c.session_transaction() as s:
            token = s['csrf']
        self.assertEqual(self.c.post('/admin/logout', data={'csrf': 'bad'}).status_code, 403)
        self.assertEqual(self.c.post('/admin/logout', data={'csrf': token}).status_code, 302)
        self.assertEqual(self.c.get('/admin?export=csv').status_code, 403)

    @patch('app.ready', return_value=True)
    def test_google_callback(self, ready):
        cases = [({'email': 'First@Example.org', 'email_verified': True}, 302),
                 ({'email': 'first@example.org', 'email_verified': False}, 403),
                 ({'email': 'third@example.org', 'email_verified': True}, 403)]
        for info, code in cases:
            with patch.object(a.google_login, 'authorize_access_token', return_value={'userinfo': info}):
                c = a.app.test_client()
                res = c.get('/callback')
                self.assertEqual(res.status_code, code)
                with c.session_transaction() as s:
                    self.assertEqual(s.get('email'), 'first@example.org' if code == 302 else None)
        from authlib.integrations.base_client import OAuthError
        with patch.object(a.google_login, 'authorize_access_token', side_effect=OAuthError('access_denied')):
            res = self.c.get('/callback')
            self.assertEqual(res.status_code, 403)
            self.assertIn('ยกเลิก', res.text)


class LoginPermissionTests(Base):
    @patch('app.admins', {'one@example.org', 'two@example.org'})
    @patch('app.ready', return_value=True)
    @patch('app.sheet', return_value=[])
    @patch.object(a.google_login, 'authorize_access_token')
    def test_login_permissions(self, token, sheet, ready):
        # จาก main: ผู้ดูแลทั้งสองบัญชีเข้าได้ บัญชีที่สามและอีเมลที่ยังไม่ยืนยันเข้าไม่ได้
        for email, verified, allowed in [('one@example.org', True, True), ('two@example.org', True, True),
                                         ('third@example.org', True, False), ('one@example.org', False, False)]:
            token.return_value = {'userinfo': {'email': email, 'email_verified': verified}}
            self.assertEqual(self.c.get('/callback').status_code, 302 if allowed else 403)
            self.assertEqual(self.c.get('/admin').status_code, 200 if allowed else 403)
            if allowed:
                with self.c.session_transaction() as s:
                    csrf = s['csrf']
                self.c.post('/admin/logout', data={'csrf': csrf})
                self.assertEqual(self.c.get('/admin').status_code, 403)
        self.assertEqual(sheet.call_count, 2)


class GmailMatchTests(Base):
    def test_canon(self):
        self.assertEqual(a.canon(' First.Last+admin@GoogleMail.com '), 'firstlast@gmail.com')
        self.assertEqual(a.canon('first.last@cmru.ac.th'), 'first.last@cmru.ac.th')  # โดเมนอื่นไม่ตัดจุด
        self.assertEqual(a.mask('firstlast@gmail.com'), 'fi••••••t@gmail.com')

    @patch('app.admins', {a.canon('Art.Admin@gmail.com')})
    @patch('app.ready', return_value=True)
    @patch.object(a.google_login, 'authorize_access_token')
    def test_gmail_dot_variants_log_in(self, token, ready):
        for email, code in [('artadmin@gmail.com', 302), ('art.admin+x@googlemail.com', 302),
                            ('art.admin@gmail.co', 403), ('artadmin@cmru.ac.th', 403)]:
            token.return_value = {'userinfo': {'email': email, 'email_verified': True}}
            c = a.app.test_client()
            self.assertEqual(c.get('/callback').status_code, code, email)


class SheetTests(unittest.TestCase):
    def setUp(self):
        a._header_ok = False

    def fake(self, get_values):
        client = MagicMock()
        client.__enter__.return_value = client
        client.get.return_value.json.return_value = {'values': get_values}
        client.put.return_value.json.return_value = {}
        client.post.return_value.json.return_value = {'updates': {'updatedRows': 1}}
        return client

    def test_append_writes_header_on_empty_sheet(self):
        client = self.fake([])
        with patch('app._client', return_value=client):
            a.sheet(['x'] * a.NCOL)
            a.sheet(['y'] * a.NCOL)
        self.assertEqual(client.put.call_count, 1)
        self.assertEqual(client.put.call_args.kwargs['json'], {'values': [a.header]})
        self.assertEqual(client.post.call_count, 2)

    def test_read_checks_header(self):
        from werkzeug.exceptions import ServiceUnavailable
        with patch('app._client', return_value=self.fake([a.header, ['1', a.groups[0]]])):
            rows = a.sheet()
        self.assertEqual(rows, [['1', a.groups[0]] + [''] * 14])
        with patch('app._client', return_value=self.fake([['wrong']])):
            self.assertRaises(ServiceUnavailable, a.sheet)

    def test_network_error_is_503(self):
        import requests
        from werkzeug.exceptions import ServiceUnavailable
        client = self.fake([])
        client.get.side_effect = requests.ConnectionError()
        with patch('app._client', return_value=client):
            self.assertRaises(ServiceUnavailable, a.sheet)


class LogoTests(unittest.TestCase):
    def test_trims_wide_canvas(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        im = Image.new('RGB', (1920, 1080), 'white')
        im.paste((40, 20, 160), (175, 395, 1800, 720))
        im.save(os.path.join(tmp, 'logo.png'))
        old = a.app.static_folder
        a.app.static_folder = tmp
        self.addCleanup(setattr, a.app, 'static_folder', old)
        a._logo_cache.clear()
        self.addCleanup(a._logo_cache.clear)
        data, w, h = a.logo_image()
        self.assertLess(abs(w / h - 1625 / 325), 0.4)
        self.assertEqual(a.app.test_client().get('/logo.png').mimetype, 'image/png')
        self.assertIn(b'src="/logo.png"', a.app.test_client().get('/').data)


if __name__ == '__main__':
    unittest.main()
