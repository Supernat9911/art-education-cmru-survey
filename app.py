"""แบบสอบถามผู้มีส่วนได้ส่วนเสีย หลักสูตรศิลปศึกษา มหาวิทยาลัยราชภัฏเชียงใหม่

ค่าตั้งทั้งหมดมาจากตัวแปรแวดล้อม (ดู .env.example) ไม่มีความลับหรืออีเมลจริงในโค้ด
"""
import csv
import io
import logging
import os
import re
import secrets
import threading
from collections import Counter
from datetime import datetime, timedelta, timezone
from functools import wraps
from pathlib import Path
from statistics import pstdev

import openpyxl
import qrcode
import requests
from authlib.integrations.base_client import OAuthError
from authlib.integrations.flask_client import OAuth
from flask import (Flask, abort, jsonify, redirect, render_template, request,
                   send_file, session, url_for)
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix

log = logging.getLogger('cmru')
env = os.environ.get
url = env('PUBLIC_URL', 'http://localhost:3000').rstrip('/')
BKK = timezone(timedelta(hours=7))

app = Flask(__name__)
app.config.update(
    SECRET_KEY=env('SECRET_KEY') or secrets.token_hex(32),
    SESSION_COOKIE_SECURE=url.startswith('https://'),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
    SESSION_COOKIE_NAME='arted_cmru_session',
    PERMANENT_SESSION_LIFETIME=timedelta(hours=2),
    MAX_CONTENT_LENGTH=16000,
)
# หลัง reverse proxy / Cloud Run ให้ตั้ง TRUSTED_PROXIES เป็นจำนวน proxy ที่เชื่อถือได้ (เช่น 1)
proxies = int(env('TRUSTED_PROXIES', '0') or 0)
if proxies:
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=proxies, x_proto=proxies, x_host=proxies)

limit = Limiter(get_remote_address, app=app, storage_uri=env('REDIS_URL') or 'memory://')
google_login = OAuth(app).register(
    'google', client_id=env('CLIENT_ID'), client_secret=env('CLIENT_SECRET'),
    server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
    client_kwargs={'scope': 'openid email'})

EMAIL = re.compile(r'[^@\s,]+@[^@\s,]+\.[^@\s,]+')


def canon(email):
    """รูปแบบมาตรฐานของอีเมลสำหรับเทียบสิทธิ์: Gmail ไม่สนจุดและส่วน +tag
    (first.last@gmail.com = firstlast+x@googlemail.com เป็นกล่องเดียวกัน)"""
    email = str(email or '').strip().lower()
    local, _, domain = email.rpartition('@')
    if domain in ('gmail.com', 'googlemail.com') and local:
        return local.split('+', 1)[0].replace('.', '') + '@gmail.com'
    return email


admins = {canon(v) for v in env('ADMIN_EMAILS', '').split(',') if v.strip()}
if not admins or not all(EMAIL.fullmatch(v) for v in admins):
    admins = set()


def mask(email):
    local, _, domain = email.partition('@')
    return (local[:2] + '•' * max(1, len(local) - 3) + local[-1:] if len(local) > 2 else local[:1] + '•') + '@' + domain

# ---------------------------------------------------------------- แบบสอบถาม (คงเดิม)
groups = ['ผู้ใช้บัณฑิตและครูศิลปศึกษา', 'นักศึกษาและศิษย์เก่า', 'ผู้ทรงคุณวุฒิและผู้มีส่วนได้ส่วนเสีย']
group_desc = ['สะท้อนการทำงานในชั้นเรียน', 'บอกเล่าประสบการณ์เรียนและฝึกสอน', 'เสนอทิศทางของวิชาชีพ']
group_basis = ['ประสบการณ์ทำงานร่วมกัน', 'ประสบการณ์ของคุณเอง', 'หลักฐานที่ท่านเคยพิจารณา']
prompts = ['จากการสังเกตชั้นเรียน ครูใหม่ควรปรับวิธีสอนเรื่องใด และจะเห็นการเปลี่ยนแปลงจากผลงานผู้เรียนอย่างไร',
           'ช่วงฝึกสอนมีงานใดที่ยังทำได้ยาก ควรเพิ่มประสบการณ์ใดในรายวิชาและประเมินด้วยหลักฐานอะไร',
           'ในอีกห้าปี บัณฑิตควรสร้างคุณค่าใดแก่ชุมชน โปรดยกภารกิจและเกณฑ์ตัดสินความสำเร็จ']
items = [
    ('GA1 • สร้างคุณค่าใหม่', 'ออกแบบโครงงานศิลปะที่ตีความภูมิปัญญาล้านนาใหม่ร่วมกับชุมชน พร้อมอธิบายคุณค่าที่เกิดขึ้น', 'ศิลป|ล้านนา|ชุมชน', 'เพิ่มสตูดิโอร่วมกับชุมชน ให้เจ้าของภูมิปัญญาประเมินแฟ้มงาน'),
    ('GA2 • จัดการความขัดแย้ง', 'ปรับกิจกรรมเมื่อเสรีภาพในการแสดงออกขัดกับความเชื่อของผู้เรียน โดยให้ทุกฝ่ายมีส่วนร่วม', 'ขัดแย้ง|ความเชื่อ|แตกต่าง', 'จำลองกรณีขัดแย้งและให้คะแนนเหตุผลในการปรับแผน'),
    ('GA3 • รับผิดชอบ', 'ตรวจสอบสิทธิ์และเปิดเผยแหล่งที่มาของภาพที่ใช้สอน รวมถึงภาพจาก AI', 'ลิขสิทธิ์|ดิจิทัล|AI', 'ตรวจบันทึกแหล่งภาพและสิทธิ์ก่อนจัดนิทรรศการ'),
    ('GA4 • ผู้เรียนกำกับตนเอง', 'ชวนผู้เรียนกำหนดเป้าหมาย เลือกสื่อ และสะท้อนพัฒนาการผ่านแฟ้มผลงาน', 'แฟ้ม|เป้าหมาย|สะท้อน', 'ทดลองใช้แฟ้มงานพร้อมแบบประเมินตนเองก่อนและหลังเรียน'),
    ('GA5 • ออกแบบการเรียนรู้', 'กำหนดผลลัพธ์ที่สังเกตได้และสร้างเกณฑ์ประเมินที่แยกกระบวนการคิดออกจากทักษะเชิงช่าง', 'ประเมิน|เกณฑ์|ผลลัพธ์', 'ให้ผู้ประเมินสองคนทดลองใช้รูบริกกับผลงานเดียวกัน'),
    ('GA5 • พัฒนาการสอน', 'ใช้หลักฐานจากผลงานนักเรียนเพื่อปรับบทเรียนรอบถัดไปและตรวจผลการปรับ', 'สอน|บทเรียน|ฝึก', 'เพิ่มการฝึกสอนสองรอบพร้อมเปรียบเทียบหลักฐานการเรียนรู้')]
scale = ['น้อยที่สุด', 'น้อย', 'ปานกลาง', 'มาก', 'มากที่สุด']
header = ['UTC', 'group', 'consent_v1'] + [f'PLO{i + 1}_{k}' for i in range(len(items)) for k in 'DI'] + ['feedback']
SCORE_KEYS = header[3:-1]
NCOL = len(header)  # 16 คอลัมน์ A:P
SHEET_TAB = env('SHEET_TAB', 'Responses')
REQUIRED = ['ADMIN_EMAILS', 'SHEET_ID', 'CLIENT_ID', 'CLIENT_SECRET', 'NOTICE', 'SECRET_KEY', 'PUBLIC_URL']


def missing_config():
    """ชื่อค่าตั้งที่ยังขาด (ไม่คืนค่าจริงใด ๆ)"""
    out = [k for k in REQUIRED if not env(k)]
    if env('ADMIN_EMAILS') and not admins:
        out.append('ADMIN_EMAILS (รูปแบบอีเมลไม่ถูกต้อง)')
    if env('PUBLIC_URL') and not url.startswith('https://'):
        out.append('PUBLIC_URL (ต้องเป็น https://)')
    if env('SECRET_KEY') and len(env('SECRET_KEY')) < 32:
        out.append('SECRET_KEY (ต้องยาวอย่างน้อย 32 ตัวอักษร)')
    return out


def ready():
    return not missing_config()


# ---------------------------------------------------------------- Google Sheets
_creds = None
_creds_lock = threading.Lock()
_header_ok = False


def _client():
    global _creds
    import google.auth
    from google.auth.transport.requests import AuthorizedSession
    with _creds_lock:
        if _creds is None:
            _creds, _ = google.auth.default(scopes=['https://www.googleapis.com/auth/spreadsheets'])
    return AuthorizedSession(_creds)


def _fail(what, exc):
    log.warning('Google Sheets %s failed: %s', what, type(exc).__name__)
    status = getattr(getattr(exc, 'response', None), 'status_code', None)
    hint = {403: 'บัญชีบริการไม่มีสิทธิ์แก้ไขชีต', 404: 'ไม่พบชีตตาม SHEET_ID',
            400: f'ไม่พบแท็บ {SHEET_TAB} หรือช่วงข้อมูลไม่ถูกต้อง'}.get(status, 'เชื่อมต่อ Google Sheets ไม่สำเร็จ')
    abort(503, description=hint + ' โปรดลองใหม่ภายหลัง')


def sheet(row=None):
    """sheet(row) เพิ่มคำตอบหนึ่งแถว · sheet() อ่านทุกแถวใต้หัวตาราง"""
    global _header_ok
    base = f"https://sheets.googleapis.com/v4/spreadsheets/{env('SHEET_ID')}/values/{SHEET_TAB}!A:P"
    try:
        with _client() as client:
            if row is not None:
                if not _header_ok:
                    res = client.get(base.replace('A:P', 'A1:P1'), timeout=12)
                    res.raise_for_status()
                    first = res.json().get('values', [])
                    if not first:  # ชีตเปล่า: เขียนหัวตารางให้อัตโนมัติ
                        res = client.put(base.replace('A:P', 'A1:P1') + '?valueInputOption=RAW',
                                         json={'values': [header]}, timeout=12)
                        res.raise_for_status()
                    elif first[0] != header:
                        abort(503, description='หัวตารางในชีตไม่ตรงกับแบบสอบถาม')
                    _header_ok = True
                res = client.post(base + ':append?valueInputOption=RAW&insertDataOption=INSERT_ROWS',
                                  json={'values': [row]}, timeout=12)
                res.raise_for_status()
                if res.json().get('updates', {}).get('updatedRows') != 1:
                    abort(503, description='บันทึกคำตอบไม่สำเร็จ')
                return None
            res = client.get(base, timeout=15)
            res.raise_for_status()
    except (requests.RequestException, OSError, ValueError) as exc:
        _fail('append' if row is not None else 'read', exc)
    except HTTPException:
        raise
    except Exception as exc:  # google.auth.exceptions.* (ไม่มีข้อมูลรับรอง ฯลฯ)
        _fail('auth', exc)
    values = res.json().get('values', [])
    if not values:
        return []
    if values[0] != header:
        abort(503, description='หัวตารางในชีตไม่ตรงกับแบบสอบถาม (ต้องเป็น ' + ','.join(header) + ')')
    return [(r + [''] * NCOL)[:NCOL] for r in values[1:] if any(str(x).strip() for x in r)]


def valid_row(r):
    return (len(r) == NCOL and r[1] in groups and r[2] == 'yes'
            and all(str(x) in list('12345') for x in r[3:3 + len(SCORE_KEYS)]))


def clean_rows(rows):
    good = [r[:3] + [int(x) for x in r[3:-1]] + [str(r[-1])] for r in rows if valid_row(r)]
    return good, len(rows) - len(good)


# ---------------------------------------------------------------- การวิเคราะห์
def analyze(rows):
    """Gap = I − D และ PNI Modified = (I − D) / D ต่อข้อ เรียงตาม PNI จากมากไปน้อย"""
    stats = []
    if not rows:
        return stats
    for i, (label, statement, keywords, action) in enumerate(items):
        ds = [int(r[3 + i * 2]) for r in rows]
        is_ = [int(r[4 + i * 2]) for r in rows]
        d, j = sum(ds) / len(ds), sum(is_) / len(is_)
        stats.append(dict(
            no=i + 1, code=f'PLO{i + 1}', label=label, statement=statement, name=f'PLO{i + 1} {label}',
            d=d, i=j, gap=j - d, pni=(j - d) / d, sd_d=pstdev(ds), sd_i=pstdev(is_),
            mentions=sum(bool(re.search(keywords, str(r[-1]), re.I)) for r in rows), action=action))
    stats.sort(key=lambda s: (-s['pni'], -s['gap'], s['no']))
    mean_pni = sum(s['pni'] for s in stats) / len(stats)
    for rank, s in enumerate(stats, 1):
        s['rank'] = rank
        s['priority'] = ('สูง' if s['pni'] > 0 and s['pni'] >= mean_pni
                         else 'รองลงมา' if s['pni'] > 0 else 'บรรลุแล้ว')
    return stats


def totals(rows):
    n = len(rows) * len(items)
    if not n:
        return None
    d, i = [sum(sum(map(int, r[c:15:2])) for r in rows) for c in (3, 4)]
    return dict(current=d, target=i, maximum=n * 5, d=d / n, i=i / n, gap=(i - d) / n, pni=(i - d) / d)


def by_group(rows):
    """ตาราง PNI Modified รายข้อ × รายกลุ่ม (เรียงตามลำดับข้อ)"""
    out = []
    for g in groups:
        sub = [r for r in rows if r[1] == g]
        st = sorted(analyze(sub), key=lambda s: s['no'])
        out.append(dict(group=g, n=len(sub), total=totals(sub), stats=st))
    return out


def daily(rows, days=14):
    count = Counter()
    for r in rows:
        try:
            count[datetime.fromisoformat(str(r[0])).astimezone(BKK).date()] += 1
        except ValueError:
            pass
    today = datetime.now(BKK).date()
    return [(today - timedelta(days=k), count[today - timedelta(days=k)]) for k in range(days - 1, -1, -1)]


def heat(pni):
    return 0 if pni <= 0 else 1 if pni < .1 else 2 if pni < .2 else 3 if pni < .3 else 4


def thai_time(value):
    try:
        return datetime.fromisoformat(str(value)).astimezone(BKK).strftime('%d/%m/%Y %H:%M')
    except ValueError:
        return '-'


app.jinja_env.filters.update(heat=heat, thai_time=thai_time)


# ---------------------------------------------------------------- ความปลอดภัย
def admin_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not is_admin():
            abort(403)
        return view(*args, **kwargs)
    return wrapper


def is_admin():
    return bool(admins) and session.get('email') in admins


@app.after_request
def security(r):
    ancestors = "'none'"
    if not ready() and request.method in ('GET', 'HEAD') and request.endpoint in ('home', 'survey', 'example'):
        # ช่วงยังไม่เปิดรับคำตอบ อนุญาตให้ฝังหน้าตัวอย่างสาธารณะเพื่อพรีวิว
        ancestors = "https://chatgpt.com https://chat.openai.com https://chatgpt.site https://*.chatgpt.site"
    r.headers.update({
        'Cache-Control': 'no-store',
        'Content-Security-Policy': f"default-src 'self'; img-src 'self' data:; frame-ancestors {ancestors}; "
                                   "base-uri 'none'; form-action 'self' https://accounts.google.com; object-src 'none'",
        'Referrer-Policy': 'no-referrer',
        'X-Content-Type-Options': 'nosniff',
        'Permissions-Policy': 'camera=(), microphone=(), geolocation=()',
        'Cross-Origin-Opener-Policy': 'same-origin',
    })
    if request.is_secure or url.startswith('https://'):
        r.headers['Strict-Transport-Security'] = 'max-age=31536000'
    if request.path.startswith('/static/') or request.path == '/logo.png':
        r.headers['Cache-Control'] = 'public, max-age=86400'
    return r


@app.before_request
def protect():
    # ตรวจสิทธิ์ฝั่งเซิร์ฟเวอร์ทุกคำขอใต้ /admin (ไม่พึ่งการซ่อนลิงก์ในหน้าเว็บ)
    if request.path.startswith('/admin') and not is_admin():
        session.pop('email', None)
        abort(403)
    if request.method == 'POST' and (not session.get('csrf') or request.form.get('csrf') != session['csrf']):
        abort(403)


_logo_cache = {}


def logo_image():
    """อ่าน static/logo.png (ต้นฉบับ 1920×1080 ที่มีขอบขาว) แล้วตัดขอบว่างอัตโนมัติ
    ให้ได้อัตราส่วนจริงของตราสัญลักษณ์ คืนค่า (bytes, width, height) หรือ None"""
    path = Path(app.static_folder, 'logo.png')
    if not path.exists():
        return None
    mtime = path.stat().st_mtime
    if _logo_cache.get('mtime') != mtime:
        from PIL import Image, ImageChops
        with Image.open(path) as im:
            im = im.convert('RGBA')
            bg = Image.new('RGBA', im.size, (255, 255, 255, 255))
            flat = Image.alpha_composite(bg, im).convert('RGB')
            diff = ImageChops.difference(flat, Image.new('RGB', im.size, (255, 255, 255)))
            box = diff.convert('L').point(lambda v: 255 if v > 24 else 0).getbbox() or (0, 0, *im.size)
            pad = max(8, round((box[3] - box[1]) * 0.04))
            box = (max(0, box[0] - pad), max(0, box[1] - pad), min(im.width, box[2] + pad), min(im.height, box[3] + pad))
            out = flat.crop(box)
            if out.width > 1600:
                out = out.resize((1600, round(out.height * 1600 / out.width)), Image.LANCZOS)
            buf = io.BytesIO()
            out.save(buf, format='PNG', optimize=True)
        _logo_cache.update(mtime=mtime, data=buf.getvalue(), size=out.size)
    return _logo_cache['data'], *_logo_cache['size']


@app.get('/logo.png')
def logo_png():
    info = logo_image()
    if not info:
        abort(404)
    resp = send_file(io.BytesIO(info[0]), mimetype='image/png')
    resp.headers['Cache-Control'] = 'public, max-age=3600'
    return resp


@app.context_processor
def common():
    info = logo_image()
    return dict(groups=groups, group_desc=group_desc, group_basis=group_basis, items=items, prompts=prompts,
                scale=scale, url=url, notice=env('NOTICE'), ready=ready(), logo=info and dict(w=info[1], h=info[2]),
                is_admin=is_admin(), csrf=session.setdefault('csrf', secrets.token_hex(24)))


@app.errorhandler(HTTPException)
def http_error(e):
    titles = {400: 'ข้อมูลไม่ถูกต้อง', 403: 'ไม่มีสิทธิ์เข้าถึง', 404: 'ไม่พบหน้าที่ต้องการ',
              405: 'ไม่รองรับคำขอนี้', 413: 'ข้อมูลมีขนาดใหญ่เกินไป', 429: 'ส่งคำขอถี่เกินไป',
              503: 'ระบบยังไม่พร้อมให้บริการ'}
    default = e.description if e.description and e.description != type(e).description else None
    detail = {403: 'หน้านี้สำหรับผู้ดูแลที่ได้รับอนุญาตเท่านั้น หรือแบบฟอร์มหมดอายุ โปรดโหลดหน้าใหม่แล้วลองอีกครั้ง',
              429: 'โปรดรอสักครู่แล้วลองใหม่',
              503: 'โปรดลองใหม่อีกครั้งภายหลัง'}.get(e.code, '')
    return render_template('error.html', code=e.code, title=titles.get(e.code, 'เกิดข้อผิดพลาด'),
                           detail=default or detail), e.code


@app.errorhandler(Exception)
def server_error(e):
    log.exception('unhandled error')
    return render_template('error.html', code=500, title='เกิดข้อผิดพลาดในระบบ',
                           detail='โปรดลองใหม่อีกครั้ง หากยังพบปัญหาโปรดแจ้งผู้ดูแล'), 500


# ---------------------------------------------------------------- หน้าสาธารณะ
@app.get('/')
def home():
    return render_template('index.html', g=None)


PII = re.compile(r'[\x00-\x08\x0b-\x1f]|@|(?:\d[ -]?){9}')


@app.route('/survey/<int:g>', methods=['GET', 'POST'])
@limit.limit('15/minute', methods=['POST'])
def survey(g):
    if g >= len(groups):
        abort(404)
    if request.method == 'GET':
        return render_template('index.html', g=g, values={}, errors=[])
    if not ready():
        abort(503)
    f = request.form
    scores = [f.get(k) for k in SCORE_KEYS]
    comment = f.get('feedback', '').strip()
    errors = []
    if any(s not in list('12345') for s in scores):
        errors.append('โปรดให้คะแนนให้ครบทั้ง 12 รายการ (ระดับ 1–5)')
    if len(comment) > 1200:
        errors.append('ข้อเสนอแนะยาวเกิน 1,200 ตัวอักษร')
    if PII.search(comment):
        errors.append('ข้อเสนอแนะต้องไม่มีอีเมล เบอร์โทร หรือตัวเลขยาวที่อาจระบุตัวบุคคล')
    if f.get('consent') != 'yes':
        errors.append('โปรดยืนยันการยินยอมให้ใช้ข้อมูล')
    if errors:
        values = {k: f.get(k) for k in SCORE_KEYS if f.get(k) in list('12345')}
        values['feedback'] = comment[:1200]
        return render_template('index.html', g=g, values=values, errors=errors), 400
    sheet([datetime.now(timezone.utc).isoformat(), groups[g], 'yes', *map(int, scores), comment])
    session.pop('csrf')
    session['saved'] = g
    return redirect('/thanks', 303)


@app.get('/thanks')
def thanks():
    g = session.pop('saved', None)
    if g is None or g is False:
        return redirect('/')
    return render_template('index.html', done=True)


@app.get('/qr.png')
def qr():
    if not ready():
        abort(503)
    g = request.args.get('g', type=int)
    target = url + (f'/survey/{g}' if g is not None and 0 <= g < len(groups) else '/')
    img = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=12, border=3)
    img.add_data(target)
    buf = io.BytesIO()
    img.make_image(fill_color='#2b1659', back_color='white').save(buf, format='PNG')
    buf.seek(0)
    name = f'ArtEd-CMRU-survey-QR{"-group" + str(g + 1) if target != url + "/" else ""}.png'
    return send_file(buf, mimetype='image/png', download_name=name)


@app.get('/example')
def example():
    if ready():
        abort(404)
    rows = [['', groups[0], 'yes', 3, 5, 4, 4, 3, 4, 4, 5, 2, 4, 4, 4, '']]
    return render_template('example.html', stats=analyze(rows), score=totals(rows))


@app.get('/healthz')
@limit.exempt
def health():
    return jsonify(ok=True, ready=ready())


# ---------------------------------------------------------------- เข้าสู่ระบบผู้ดูแล (Google)
@app.get('/login')
@limit.limit('15/minute')
def login():
    if not ready():
        abort(503)
    if is_admin():
        return redirect('/admin')
    session.clear()
    return google_login.authorize_redirect(url + '/callback', prompt='select_account')


@app.get('/callback')
@limit.limit('15/minute')
def callback():
    if not ready():
        abort(503)
    try:
        user = google_login.authorize_access_token().get('userinfo') or {}
    except OAuthError as exc:
        log.info('OAuth callback rejected: %s', exc.error)
        session.clear()
        abort(403, description='การเข้าสู่ระบบถูกยกเลิกหรือหมดอายุ โปรดลองใหม่อีกครั้ง')
    email = canon(user.get('email'))
    session.clear()
    if user.get('email_verified') is not True or email not in admins:
        log.info('admin login denied')
        abort(403, description='บัญชี Google นี้ไม่ได้รับสิทธิ์ผู้ดูแล โปรดเข้าสู่ระบบด้วยบัญชีผู้ดูแลที่กำหนดไว้')
    session.permanent = True
    session['email'] = email
    return redirect('/admin')


@app.post('/admin/logout')
def logout():
    session.clear()
    return redirect('/')


# ---------------------------------------------------------------- แดชบอร์ดผู้ดูแล
def load(group=''):
    raw = sheet()
    rows, skipped = clean_rows(raw)
    counts = [sum(r[1] == name for r in rows) for name in groups]
    if group and group not in groups:
        abort(400)
    all_rows = rows
    if group:
        rows = [r for r in rows if r[1] == group]
    return all_rows, rows, counts, skipped


@app.get('/admin')
@limit.limit('30/minute')
@admin_required
def dashboard():
    if not ready():
        abort(503)
    group = request.args.get('group', '')
    all_rows, rows, counts, skipped = load(group)
    fmt = request.args.get('export')
    if fmt:
        return export(fmt, rows, group)
    stats = analyze(rows)
    return render_template(
        'admin.html', rows=rows, score=totals(rows), stats=stats, counts=counts, group=group,
        skipped=skipped, matrix=by_group(all_rows), days=daily(rows),
        last=max((r[0] for r in rows), default=None),
        comments=[r for r in reversed(rows) if r[-1]][:200])


@app.get('/admin/share')
@admin_required
def share():
    if not ready():
        abort(503)
    return render_template('share.html')


def safe(v):
    """กันข้อความที่ขึ้นต้นด้วย = + - @ ไม่ให้กลายเป็นสูตรใน Excel/Sheets"""
    v = str(v)
    return "'" + v if re.match(r'^[\s﻿]*[=+@\-＝＋＠－]', v) else v


def export(fmt, rows, group):
    data = [header] + [r[:-1] + [safe(r[-1])] for r in rows]
    stamp = datetime.now(BKK).strftime('%Y%m%d-%H%M')
    suffix = f'-group{groups.index(group) + 1}' if group else ''
    if fmt == 'csv':
        out = io.StringIO()
        csv.writer(out).writerows(data)
        buf = io.BytesIO(out.getvalue().encode('utf-8-sig'))
        return send_file(buf, mimetype='text/csv', download_name=f'ArtEd-CMRU-survey{suffix}-{stamp}.csv', as_attachment=True)
    if fmt != 'xlsx':
        abort(400)
    return send_file(workbook(data, rows, group), download_name=f'ArtEd-CMRU-survey{suffix}-{stamp}.xlsx', as_attachment=True,
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')


HEAD_FILL = PatternFill('solid', fgColor='5826AD')
HEAD_FONT = Font(bold=True, color='FFFFFF')


def _style(ws, widths=None):
    for cell in ws[1]:
        cell.fill, cell.font = HEAD_FILL, HEAD_FONT
        cell.alignment = Alignment(vertical='center', wrap_text=True)
    ws.freeze_panes = 'A2'
    for idx, col in enumerate(ws.iter_cols(min_row=1, max_row=min(ws.max_row, 60)), 1):
        width = (widths or {}).get(idx) or min(60, max(10, max(len(str(c.value or '')) for c in col) + 2))
        ws.column_dimensions[get_column_letter(idx)].width = width


def workbook(data, rows, group):
    w = openpyxl.Workbook()
    ws = w.active
    ws.title = 'Responses'
    for r in data:
        ws.append(r)
    _style(ws, {1: 28, 2: 32, NCOL: 60})
    score = totals(rows)
    if score:
        ov = w.create_sheet('Overview')
        ov.append(['Group', 'Responses', 'Total D', 'Total I', 'Max each', 'Mean D', 'Mean I', 'Gap', 'PNI Modified'])
        ov.append([group or 'ทุกกลุ่ม', len(rows), *score.values()])
        if not group:
            for g in by_group(rows):
                if g['total']:
                    ov.append([g['group'], g['n'], *g['total'].values()])
        for row in ov.iter_rows(min_row=2, min_col=6):
            for c in row:
                c.number_format = '0.000'
        _style(ov, {1: 36})
    stats = analyze(rows)
    pni = w.create_sheet('Gap_PNI')
    pni.append(['Rank', 'PLO', 'Attribute', 'Statement', 'Mean D', 'SD D', 'Mean I', 'SD I',
                'Gap (I-D)', 'PNI Modified', 'Priority', 'Keyword mentions', 'Suggested action'])
    for s in stats:
        pni.append([s['rank'], s['code'], s['label'], s['statement'], s['d'], s['sd_d'], s['i'], s['sd_i'],
                    s['gap'], s['pni'], s['priority'], s['mentions'], s['action']])
    for row in pni.iter_rows(min_row=2, min_col=5, max_col=10):
        for c in row:
            c.number_format = '0.000'
    _style(pni, {3: 26, 4: 50, 13: 50})
    if not group and rows:
        mx = w.create_sheet('PNI_by_group')
        mx.append(['PLO', 'Attribute'] + groups)
        table = by_group(rows)
        for i, (label, *_rest) in enumerate(items):
            mx.append([f'PLO{i + 1}', label] + [g['stats'][i]['pni'] if g['stats'] else None for g in table])
        mx.append(['n', ''] + [g['n'] for g in table])
        for row in mx.iter_rows(min_row=2, max_row=len(items) + 1, min_col=3):
            for c in row:
                c.number_format = '0.000'
        _style(mx, {2: 26, 3: 30, 4: 30, 5: 30})
    fb = w.create_sheet('Feedback')
    fb.append(['Time (UTC+7)', 'Group', 'Feedback'])
    for r in rows:
        if r[-1]:
            fb.append([thai_time(r[0]), r[1], safe(r[-1])])
    _style(fb, {1: 18, 2: 34, 3: 90})
    meta = w.create_sheet('About')
    for line in [['Art Education CMRU · Stakeholder survey'], ['Exported (UTC+7)', datetime.now(BKK).strftime('%Y-%m-%d %H:%M')],
                 ['Filter', group or 'ทุกกลุ่ม'], ['Responses', len(rows)],
                 ['D', 'ระดับปัจจุบัน (Degree of success) 1–5'], ['I', 'ระดับที่คาดหวัง (Importance/Expected) 1–5'],
                 ['Gap', 'I − D'], ['PNI Modified', '(I − D) / D  เรียงจากมากไปน้อย = ลำดับความต้องการจำเป็น']]:
        meta.append(line)
    meta.column_dimensions['A'].width = 22
    meta.column_dimensions['B'].width = 60
    buf = io.BytesIO()
    w.save(buf)
    buf.seek(0)
    return buf


@app.cli.command('check')
def check_command():
    """ตรวจว่าค่าตั้งครบหรือไม่ (แสดงเฉพาะชื่อค่าที่ขาด)"""
    miss = missing_config()
    print('พร้อมใช้งาน' if not miss else 'ยังขาด: ' + ', '.join(miss))
    for e in sorted(admins):
        print('  ผู้ดูแล:', mask(e))
    print(f'ผู้ดูแลที่ตั้งไว้: {len(admins)} บัญชี · แท็บชีต: {SHEET_TAB} · Redis: {"ใช้" if env("REDIS_URL") else "ไม่ใช้ (memory)"}')
