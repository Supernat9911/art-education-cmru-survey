// /share: ready-to-copy LINE messages and QR codes built from the address this page
// is opened at, so the links are always this Worker's (or Pages site's) own short links.
import qrcode from './vendor/qrcode.js';

const GROUPS = [
  ['1', 'กลุ่ม 1', 'ผู้ใช้บัณฑิตและครูศิลปศึกษา'],
  ['2', 'กลุ่ม 2', 'นักศึกษาและศิษย์เก่า'],
  ['3', 'กลุ่ม 3', 'ผู้ทรงคุณวุฒิและผู้มีส่วนได้ส่วนเสีย'],
  ['', 'ทุกกลุ่ม', 'ไม่แน่ใจกลุ่ม เลือกเองในหน้าแรก'],
];
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);

function svg(url) {
  const q = qrcode(0, 'Q');
  q.addData(url);
  q.make();
  return q.createSvgTag({ cellSize: 8, margin: 32, scalable: true });
}

export function messages(origin) {
  const respondent = `🎨✨ เรียน ท่านผู้มีส่วนเกี่ยวข้องทุกท่าน ✨🎨

หลักสูตรศิลปศึกษา มหาวิทยาลัยราชภัฏเชียงใหม่ 🏫
ขอความกรุณาท่านสละเวลาประมาณ 5 นาที ⏱️
ตอบแบบสอบถามเพื่อเป็นประโยชน์ในการพัฒนาหลักสูตร 📚🖌️

👇 กดลิงก์ตามกลุ่มของท่าน

1️⃣ ผู้ใช้บัณฑิตและครูศิลปศึกษา
🔗 ${origin}/1

2️⃣ นักศึกษาและศิษย์เก่า
🔗 ${origin}/2

3️⃣ ผู้ทรงคุณวุฒิและผู้มีส่วนได้ส่วนเสีย
🔗 ${origin}/3

❓ ไม่แน่ใจว่าอยู่กลุ่มไหน กดที่นี่แล้วเลือกเอง
🔗 ${origin}

📱 ตอบผ่านมือถือได้ ไม่ต้องล็อกอิน
🔒 ไม่เก็บชื่อ อีเมล หรือเบอร์โทร

🙏 ขอขอบพระคุณทุกท่านเป็นอย่างสูง 💜
หลักสูตรศิลปศึกษา CMRU`;
  const admin = `🔐 ข้อมูลส่วนนี้สำหรับระบบแอดมิน (หลังบ้าน) 🔐
⚠️ เฉพาะผู้ดูแล กรุณาอย่าส่งต่อให้ผู้ตอบแบบสอบถาม

📊 แดชบอร์ด · Gap Analysis · PNI Modified · Export Excel
🔗 ${origin}/admin

📲 ลิงก์และ QR Code สำหรับแจกทั้ง 3 กลุ่ม
🔗 ${origin}/qr

🔑 วิธีเข้า
1. กดลิงก์แดชบอร์ด
2. ล็อกอินด้วยบัญชี Google ที่ลงทะเบียนเป็นผู้ดูแลไว้
3. ถ้าขึ้น 403 แปลว่าบัญชีนั้นยังไม่ได้รับสิทธิ์ แจ้งผู้ดูแลระบบ

🚪 ใช้เสร็จกด "ออกจากโหมดผู้ดูแล" ทุกครั้ง
📁 ไฟล์ Excel มีคำตอบจริง เก็บในที่ที่เฉพาะผู้ดูแลเปิดได้`;
  return { respondent, admin };
}

export function sharePage(origin, ready) {
  const { respondent, admin } = messages(origin);
  const host = origin.replace(/^https?:\/\//, '');
  const cards = GROUPS.map(([p, label, name], i) => {
    const url = origin + (p ? '/' + p : '');
    return `<figure class="qr" data-label="${esc(label + ' · ' + name)}" data-url="${esc(url.replace(/^https?:\/\//, ''))}" data-file="qr-${p || 'all'}.png">
  ${svg(url)}
  <figcaption><b>${esc(label)}</b><span>${esc(name)}</span><a href="${esc(url)}">${esc(url.replace(/^https?:\/\//, ''))}</a></figcaption>
  <button type="button" class="save">บันทึกรูป QR</button>
</figure>`;
  }).join('\n');
  const warn = ready ? '' : '<p class="warn">⚠️ ยังไม่ได้ตั้งค่า TARGET_URL ใน Cloudflare ลิงก์ด้านล่างจะยังเปิดแบบสอบถามไม่ได้ ตั้งค่าก่อนแล้วค่อยส่ง</p>';
  const html = `<!doctype html>
<html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>ข้อความและ QR สำหรับแชร์ · ART EDUCATION CMRU</title>
<style>
:root{--brand:#4a1fb8;--navy:#1d2a6b;--soft:#efe9ff;--muted:#605c78}
*{box-sizing:border-box}body{margin:0;font:16px/1.6 system-ui,-apple-system,"Noto Sans Thai",sans-serif;color:#1c1830;background:#f6f4fb}
header{background:var(--brand);color:#fff;padding:18px 16px;text-align:center}header b{display:block;font-size:20px;letter-spacing:.04em}
main{max-width:980px;margin:0 auto;padding:16px}h2{color:var(--navy);margin:28px 0 8px}
.card{background:#fff;border:1px solid #e2dcf5;border-radius:16px;padding:16px;margin:12px 0}
textarea{width:100%;min-height:340px;font:inherit;border:1px solid #d8d0f0;border-radius:12px;padding:12px;resize:vertical}
button{font:inherit;font-weight:600;border:0;border-radius:999px;padding:10px 18px;background:var(--brand);color:#fff;cursor:pointer}
button.done{background:#1f7a4a}.muted{color:var(--muted)}.warn{background:#fff3d6;border:1px solid #f1d48a;border-radius:12px;padding:10px 14px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px}
.qr{margin:0;background:#fff;border:1px solid #e2dcf5;border-radius:16px;padding:12px;text-align:center}
.qr svg{width:100%;height:auto;display:block}.qr svg path{fill:var(--navy)}
.qr figcaption{display:flex;flex-direction:column;gap:2px;margin:6px 0 10px}.qr figcaption b{color:var(--brand)}
.qr a{color:var(--brand);word-break:break-all;font-weight:600}
</style></head><body>
<header><b>ART EDUCATION CMRU</b>ข้อความและ QR Code สำหรับแชร์ทางไลน์</header>
<main>
${warn}
<p class="muted">ลิงก์ทั้งหมดในหน้านี้สร้างจากที่อยู่ <b>${esc(host)}</b> ที่เปิดอยู่ จึงถูกต้องเสมอ กดคัดลอกแล้ววางในไลน์ได้ทันที</p>

<h2>💬 แชต 1 · ส่งผู้ตอบแบบสอบถาม</h2>
<div class="card"><textarea id="m1" readonly>${esc(respondent)}</textarea>
<p><button type="button" data-copy="m1">คัดลอกข้อความผู้ตอบ</button></p></div>

<h2>🔐 แชต 2 · ส่งเฉพาะแอดมิน</h2>
<div class="card"><textarea id="m2" readonly>${esc(admin)}</textarea>
<p><button type="button" data-copy="m2">คัดลอกข้อความแอดมิน</button></p></div>

<h2>📲 QR Code แต่ละกลุ่ม</h2>
<p class="muted">กด "บันทึกรูป QR" เพื่อได้ไฟล์ PNG ส่งในไลน์หรือพิมพ์ บนมือถือถ้าไม่ดาวน์โหลด ให้กดค้างที่รูปแล้วเลือกบันทึก</p>
<div class="grid">
${cards}
</div>
</main>
<script>
document.querySelectorAll('[data-copy]').forEach(function (b) {
  b.addEventListener('click', function () {
    var t = document.getElementById(b.getAttribute('data-copy'));
    var done = function () { var o = b.textContent; b.textContent = 'คัดลอกแล้ว ✓'; b.classList.add('done'); setTimeout(function () { b.textContent = o; b.classList.remove('done'); }, 1800); };
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(t.value).then(done, function () { t.select(); document.execCommand('copy'); done(); });
    else { t.select(); document.execCommand('copy'); done(); }
  });
});
document.querySelectorAll('.qr').forEach(function (f) {
  f.querySelector('.save').addEventListener('click', function () {
    var src = new XMLSerializer().serializeToString(f.querySelector('svg'))
      .replace(/fill="black"/g, 'fill="#1d2a6b"');
    var img = new Image();
    img.onload = function () {
      var W = 1000, Q = 860, c = document.createElement('canvas'); c.width = W; c.height = W + 190;
      var x = c.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, c.width, c.height);
      x.drawImage(img, (W - Q) / 2, 40, Q, Q);
      x.textAlign = 'center'; x.fillStyle = '#1d2a6b'; x.font = '600 40px system-ui, sans-serif';
      x.fillText(f.getAttribute('data-label'), W / 2, Q + 110, W - 60);
      x.fillStyle = '#4a1fb8'; x.font = '600 36px system-ui, sans-serif';
      x.fillText(f.getAttribute('data-url'), W / 2, Q + 165, W - 60);
      var a = document.createElement('a'); a.download = f.getAttribute('data-file'); a.href = c.toDataURL('image/png');
      document.body.appendChild(a); a.click(); a.remove();
      var p = f.querySelector('img.png') || document.createElement('img'); p.className = 'png'; p.src = a.href; p.alt = 'QR ' + f.getAttribute('data-label');
      p.style.cssText = 'width:100%;margin-top:10px;border-radius:12px'; f.appendChild(p);
    };
    img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(src);
  });
});
</script>
</body></html>`;
  return new Response(html, {
    headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store', 'x-robots-tag': 'noindex', 'referrer-policy': 'no-referrer' },
  });
}
