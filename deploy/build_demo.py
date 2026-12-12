"""สร้างเดโมแบบ static ของระบบจริงลงโฟลเดอร์ demo/ สำหรับ GitHub Pages

ใช้เทมเพลตและ CSS ของแอปจริง ข้อมูลเป็นตัวอย่างสุ่ม (seed คงที่) ไม่เชื่อมต่อ Google ใด ๆ
การส่งแบบสอบถามในเดโมไม่บันทึกข้อมูล และหน้าแดชบอร์ดเปิดได้โดยไม่ต้องล็อกอิน (เฉพาะเดโม)

    python deploy/build_demo.py
"""
import io
import os
import random
import re
import shutil
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'demo'
DEMO_URL = 'https://supernat9911.github.io/art-education-cmru-survey/demo'
sys.path.insert(0, str(ROOT))
os.environ.update(ADMIN_EMAILS='demo@example.org', NOTICE='(ตัวอย่าง) ประกาศความเป็นส่วนตัวฉบับจริงจะแสดงตรงนี้หลังได้รับอนุมัติจาก DPO')

import qrcode  # noqa: E402

import app as a  # noqa: E402


def sample_rows(n=57, seed=4):
    rnd = random.Random(seed)
    notes = ['', '', '', 'ควรเพิ่มกิจกรรมร่วมกับชุมชนล้านนาให้มากขึ้น', 'อยากให้ฝึกสอนมากขึ้นและมีเกณฑ์ประเมินที่ชัดเจน',
             'เรื่องลิขสิทธิ์ภาพและภาพจาก AI สำคัญมากสำหรับครูรุ่นใหม่', 'ควรให้ผู้เรียนสะท้อนตนเองผ่านแฟ้มผลงานทุกภาคเรียน']
    rows = []
    for _ in range(n):
        g = rnd.choice(a.groups)
        sc = []
        for _ in range(6):
            d = rnd.randint(2, 4)
            sc += [str(d), str(min(5, d + rnd.choice([0, 1, 1, 2])))]
        day, hour = rnd.randint(1, 12), rnd.randint(1, 9)
        rows.append([f'2026-12-{day:02d}T0{hour}:00:00+00:00', g, 'yes', *sc, rnd.choice(notes)])
    return rows


BANNER = ('<p class="banner-note demo-note" role="status"><b>โหมดสาธิต</b> · ข้อมูลตัวอย่าง '
          'ไม่บันทึกคำตอบจริง และเปิดหน้าผู้ดูแลได้โดยไม่ต้องล็อกอิน (ระบบจริงต้องใช้ Google)</p>')


def rewrite(html, gmap):
    html = html.replace('href="/static/', 'href="../static/').replace('src="/static/', 'src="../static/')
    html = re.sub(r'href="/admin\?group=([^"&]*)&amp;export=(xlsx|csv)"',
                  lambda m: f'href="ArtEd-CMRU-survey-sample{gmap.get(m.group(1), "")}.{m.group(2)}" download', html)
    html = re.sub(r'href="/admin\?group=([^"]*)"', lambda m: f'href="admin{gmap.get(m.group(1), "")}.html"', html)
    html = html.replace('href="/admin/share"', 'href="share.html"').replace('href="/admin"', 'href="admin.html"')
    html = html.replace('href="/login"', 'href="admin.html"')
    html = re.sub(r'href="/survey/(\d)"', r'href="survey-\1.html"', html)
    html = html.replace('href="/"', 'href="index.html"')
    html = re.sub(r'(src|href)="/qr\.png\?g=(\d)"', r'\1="qr-g\2.png"', html)
    html = re.sub(r'(src|href)="/qr\.png"', r'\1="qr.png"', html)
    html = re.sub(r'<form method="post" action="/admin/logout">.*?</form>',
                  '<a class="btn ghost small" href="index.html">ออกจากโหมดผู้ดูแล</a>', html, flags=re.S)
    html = html.replace('<form method="post" class="survey"', '<form method="post" class="survey" data-demo-next="thanks.html"')
    html = html.replace(a.url + '/survey/', DEMO_URL + '/survey-').replace(a.url + '/', DEMO_URL + '/')
    html = re.sub(r'(<main id="main" class="wrap">)', r'\1' + BANNER, html, count=1)
    html = html.replace('</body>', '<script src="demo.js" defer></script>\n</body>')
    html = re.sub(r'(<title>)', r'\1[เดโม] ', html, count=1)
    return html.replace('<meta name="description"', '<meta name="robots" content="noindex">\n<meta name="description"')


def qr(path, target):
    img = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=12, border=3)
    img.add_data(target)
    img.make_image(fill_color='#2b1659', back_color='white').save(path)


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    rows = sample_rows()
    gmap = {'': ''}
    from urllib.parse import quote
    for i, g in enumerate(a.groups):
        gmap[quote(g)] = f'-g{i + 1}'
        gmap[quote(g, safe='')] = f'-g{i + 1}'
    pages = {'index.html': '/', 'survey-0.html': '/survey/0', 'survey-1.html': '/survey/1', 'survey-2.html': '/survey/2',
             'admin.html': '/admin', 'share.html': '/admin/share'}
    for i, g in enumerate(a.groups):
        pages[f'admin-g{i + 1}.html'] = '/admin?group=' + quote(g)
    with patch('app.ready', return_value=True), patch('app.sheet', return_value=rows), \
            patch('app.logo_image', return_value=None):
        c = a.app.test_client()
        with c.session_transaction() as s:
            s['email'] = 'demo@example.org'
        for name, path in pages.items():
            res = c.get(path)
            assert res.status_code == 200, (path, res.status_code)
            (OUT / name).write_text(rewrite(res.text, gmap), encoding='utf-8')
        with c.session_transaction() as s:
            s['saved'] = 0
        (OUT / 'thanks.html').write_text(rewrite(c.get('/thanks').text, gmap), encoding='utf-8')
        for suffix, q in [('', '')] + [(f'-g{i + 1}', quote(g)) for i, g in enumerate(a.groups)]:
            for fmt in ('xlsx', 'csv'):
                res = c.get(f'/admin?group={q}&export={fmt}')
                assert res.status_code == 200
                (OUT / f'ArtEd-CMRU-survey-sample{suffix}.{fmt}').write_bytes(res.data)
    qr(OUT / 'qr.png', DEMO_URL + '/')
    for i in range(len(a.groups)):
        qr(OUT / f'qr-g{i}.png', f'{DEMO_URL}/survey-{i}.html')
    (OUT / 'demo.js').write_text("""// เดโม: ส่งแบบสอบถามที่ผ่านการตรวจแล้วไปหน้าขอบคุณโดยไม่บันทึกข้อมูล
document.querySelectorAll('form[data-demo-next]').forEach(function (f) {
  f.addEventListener('submit', function (ev) {
    if (ev.defaultPrevented) return;
    ev.preventDefault();
    location.href = f.dataset.demoNext;
  });
});
""", encoding='utf-8')
    print('built', len(list(OUT.iterdir())), 'files in', OUT.relative_to(ROOT))


if __name__ == '__main__':
    main()
