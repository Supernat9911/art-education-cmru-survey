# เปิดแบบสำรวจบน Cloudflare Pages และ Apps Script

ใช้สาขา free-pages โดยไม่ต้องเปิด Cloud Run หรือ Billing เก็บระบบ Flask ไว้แยกกัน
1. ใน script.google.com สร้างโครงการส่วนตัว วาง Code.gs ใช้ V8 รัน setup ครั้งเดียวด้วยบัญชีผู้ดูแล ตรวจสิทธิ์ Google Sheets ก่อนอนุญาต จะสร้างไฟล์ใหม่ส่วนตัวพร้อมหัวตาราง ห้ามเผยแพร่ชีตหรือให้สิทธิ์แก้ไขสคริปต์
2. Deploy → New deployment → Web app → Execute as Me → Anyone คัดลอก URL /exec เป็น GAS_URL ส่วน Project Settings → Script properties → KEY ให้คัดลอกไปยัง Secret ชื่อ KEY ใน Cloudflare โดยตรง ห้ามส่งในแชต เก็บค่า ID ไว้ใน Apps Script เท่านั้น สคริปต์ตรวจ HMAC ก่อนอ่านเขียนเสมอ
3. Google Auth Platform ตั้ง Audience เป็น External เพิ่มผู้ดูแลทั้งสองเป็น Test users ระหว่างทดสอบ สร้าง OAuth Client แบบ Web application ตั้ง Authorized JavaScript origin เป็น https://artedu-cmru.pages.dev หรือ origin จริง ใช้เพียง CLIENT_ID ไม่ใช้ client secret
4. Cloudflare Pages เลือกโปรเจกต์เดิม artedu-cmru หากเป็น Git integration ตั้ง branch free-pages, root /, build command ตามด้านล่าง, output free/dist หากเป็น Direct Upload ให้ build เครื่องตนเอง แล้วใช้ npx wrangler pages deploy free/dist --project-name artedu-cmru จาก root ตรวจชื่อบัญชีและโดเมนก่อนเผยแพร่ ห้ามใช้ shortlink เป็น root และไม่ต้องมี TARGET_URL
   
       sh free/build-pages.sh

   ใช้ Node 22+ และ Python 3.12 พร้อม pip install Jinja2 qrcode pillow ตั้ง GAS_URL, KEY (encrypted), CLIENT_ID เฉพาะ Production ตั้ง PUBLIC_URL ตามโดเมนจริงตอน build สำหรับ QR และกำหนด NOTICE ทั้งตอน build และ runtime เป็นข้อความเดียวกันหลังผู้รับผิดชอบตรวจผู้ควบคุมข้อมูล ช่องทางใช้สิทธิ์ ฐานกฎหมาย ระยะเก็บและลบข้อมูล ผู้ประมวลผล Google กับ Cloudflare การส่งข้อมูลต่างประเทศ บันทึกทางเทคนิค และ sessionStorage อย่าคัดลอกประกาศ Flask โดยไม่แก้ไข
5. ใส่โลโก้จริงที่ static/logo.png ก่อน build ตั้ง ACCEPTING=yes ทั้งตอน build และ runtime เมื่อพร้อมเท่านั้น แล้ว redeploy ตรวจ / /1 /2 /3 /login และ QR ทั้งสี่ ทดสอบส่งครบกลุ่มและ export ด้วยโครงการ Apps Script และชีตทดสอบแยกจากจริง ใช้คีย์แยก อย่าใช้ production secrets ใน preview ตรวจบัญชีนอกสิทธิ์ได้ 403 เปิดกฎจำกัดอัตราที่ /api/save หากแผนรองรับ ติดตามโควตาฟรีและลบข้อมูลตามกำหนด
6. หลังแก้ Code.gs ให้อัปเดตเวอร์ชัน deployment เดิม ไม่ต้องรัน setup อีก การสังเคราะห์ใช้คำสำคัญ ควรอ่านคำตอบประกอบก่อนปรับ PLO

## ตรวจสอบก่อนเปิดรับคำตอบ

- `free/form.js` เป็นฟอร์มสำหรับ Pages โดยตรง เก็บ request ID ของคำตอบที่รอยืนยันใน sessionStorage เพื่อให้ลองใหม่หลังรีโหลดได้โดยไม่สร้างแถวซ้ำ เมื่อแก้คำตอบจะใช้ ID ใหม่
- `testStorage()` ใน Apps Script เป็นฟังก์ชันสำหรับเรียกจาก editor เท่านั้น สร้างหรือใช้ชีตส่วนตัวชื่อ `ArtEd-CMRU • TEST ONLY • Storage verification` ผ่าน property `TEST_ID` ซึ่งต้องไม่ตรงกับ `ID` ของ production ทดสอบเขียน/อ่านกลับทั้งสามกลุ่มและการส่งซ้ำ ไม่ลบข้อมูลทดสอบอัตโนมัติและไม่มี API เปิดเรียกฟังก์ชันนี้
- การผ่าน `testStorage()` ยังไม่เท่ากับผ่านการส่งจากเว็บจริง ต้องทดสอบ deployment และ Google Login เพิ่ม โดยใช้ Apps Script/ชีต/Secret ของระบบทดสอบแยกจาก production
- CI `Free Pages checks` ทดสอบสูตร การปิดรับคำตอบ ลายเซ็นและการส่งซ้ำกับชีตในหน่วยความจำ รวม UI 360/1280 พิกเซลและเปิดอ่านโครงสร้าง Excel ข้อมูลจำลองไม่มีการเรียก Google Sheets และไม่ถูกรวมในผลจริง
- Excel มี Responses, PNI และ Method พร้อมระบุสูตรและกลุ่มที่กรอง ชื่อไฟล์ขึ้นต้น ArtEd-CMRU
- Windows: ติดตั้ง dependency ใน `free` ด้วย `npm ci` แล้วเรียก Python 3.12 ที่มี Jinja2/qrcode/pillow รัน `free/build.py` ใช้ UTF-8 และ esbuild API ได้ทั้ง Windows/Linux

สถานะการตรวจในเครื่อง 12 ธันวาคม 2569: Node ผ่าน 5 ชุด, ฟอร์มผ่าน 6 กรณี, Dashboard/Excel/CSV ผ่าน 2 ขนาดจอ ยังไม่ใช่หลักฐานการเชื่อมต่อ production และไม่ควรเปิด ACCEPTING จนตรวจบริการจริงครบ

## โลโก้และการเข้าสู่ระบบ

ใช้ชุดตรามหาวิทยาลัยและหลักสูตรจาก Canva ที่เจ้าของส่ง: https://www.canva.com/design/DAHdgDKRyAE/edit หน้า 1 โดยคงภาพต้นฉบับที่เครื่องมือ Canva ส่งกลับไว้ใน `static/logo.png` (ภาพ preview 596px) และจัดกรอบด้วย CSS เพื่อลดพื้นที่ว่างบน/ล่าง ไม่มีการวาดตราใหม่หรือยืดสัดส่วน แสดงในหน้าแรก แบบสอบถาม และ Admin; หากมีไฟล์ export ความละเอียดสูงให้แทนที่ภาพโดยรักษาสัดส่วนหน้าต้นฉบับเดิม

ตามที่เจ้าของยืนยัน ผู้ตอบไม่ต้องเข้าสู่ระบบ ส่วน Admin เท่านั้นที่ต้องเข้าสู่ระบบ Google และผ่านรายการบัญชีที่ได้รับสิทธิ์ ไม่เพิ่มชื่อหรืออีเมลผู้ตอบในชีต
