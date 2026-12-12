# ส่งต่องาน Art Education CMRU Stakeholder Survey System
ปรับปรุง 12 ธันวาคม 2569 • สาขา free-pages • โค้ดฐาน bc261ea
https://github.com/Supernat9911/art-education-cmru-survey/tree/free-pages

## ข้อความสำหรับแชตใหม่
ช่วยพัฒนาต่อจาก ZIP นี้ อ่าน START-HERE-TH.md และ free/README.md ก่อน ใช้ Cloudflare Pages + Google Apps Script + Google Sheets ภายในโควตาฟรี ไม่ผูกบัตร ไม่เปิด Billing ไม่ใช้ Cloud Run รักษาฟังก์ชันเดิมและโลโก้ศิลปศึกษา CMRU ไว้บนสุด หน้าเว็บภาษาไทยม่วงขาวรองรับมือถือ ตรวจสถานะที่ทำไว้ก่อนสร้างอะไรใหม่ ทำเองเท่าที่เข้าถึงได้ แจ้งเฉพาะขั้นตอนที่เจ้าของต้องดำเนินการ ห้ามขอรหัสผ่าน OTP หรือ KEY ในแชต ทดสอบกับชีตแยกและยืนยันผลก่อนแจกลิงก์จริง

## จุดที่ค้าง
- ผู้ใช้เปิด Cloudflare Pages ขั้นเลือก GitHub (/pages/new/provider/github) แล้ว ยังไม่ยืนยันการ deploy ภาพก่อนหน้ามี Worker art-education-cmru-survey ที่ขึ้น No active routes อย่าลบหรือสร้าง Worker ซ้ำ
- เลือก Supernat9911/art-education-cmru-survey สาขา free-pages ชื่อ Pages ที่ต้องการ artedu-cmru หากว่าง Framework None ราก repo คำสั่ง sh free/build-pages.sh ผลลัพธ์ free/dist ตรวจเวอร์ชัน Python 3.12 และ Node 22+ ใช้ free/README.md เป็นหลัก เอกสาร Flask และ shortlink เป็นระบบเดิม
- ในบัญชี supernat99@gmail.com มี Apps Script ชื่อ Art Education CMRU Survey • Sheets บันทึก free/Code.gs แล้ว ครั้งล่าสุดติดคำเตือน OAuth ยังไม่มีหลักฐานว่า setup สำเร็จ ตรวจประวัติ Executions และไฟล์ Art Education CMRU • Responses ก่อนรันซ้ำ ให้เจ้าของตรวจสิทธิ์เอง
- ตรวจการสร้าง Web app แบบ Execute as Me / Anyone และการตรวจลายเซ็น HMAC ตั้ง GAS_URL และ KEY แบบ Secret ฝั่งเซิร์ฟเวอร์ ตั้ง CLIENT_ID จาก Google OAuth Web ให้ตรงโดเมนจริง จำกัดผู้ดูแลทุกคำขอเฉพาะ jaruwan_pen@g.cmru.ac.th และ supernat99@gmail.com ชีตต้องเป็นส่วนตัว
- ยังขาดไฟล์ภาพต้นฉบับ static/logo.png ใน Git ให้แนบโลโก้จากแชตเดิมด้วย ตรวจสัดส่วนและขอบขาว เปลี่ยน PUBLIC_URL ให้ตรงโดเมนจริงก่อนสร้าง QR
- ปิดรับคำตอบไว้จนตรวจ PDPA และประกาศ NOTICE กับผู้รับผิดชอบ รวมถึงผู้ควบคุมข้อมูล ระยะเก็บ การลบ ช่องทางสิทธิ์ และผู้ประมวลผล ตั้ง NOTICE ให้ตรงกันทั้ง build และ runtime เปิด ACCEPTING=yes เมื่อพร้อมเท่านั้น
- เคยผ่าน 20 การทดสอบระบบเดิม 3 ชุด Node กับชีตจำลอง และ 6 กรณี Chromium ขนาด 360 กับ 1280 พิกเซล ยังไม่ได้ยืนยันการเขียนชีตจริงหรือ Google Login บนเว็บจริง ห้ามนำ demo หรือข้อมูลทดสอบมารวมผล
- ทดสอบ / และ /1 ผู้ใช้บัณฑิตและครูศิลปศึกษา /2 นักศึกษาและศิษย์เก่า /3 ผู้ทรงคุณวุฒิและผู้มีส่วนได้ส่วนเสีย ผู้ตอบไม่ล็อกอิน ตรวจคะแนนปัจจุบันและคาดหวัง 6 คู่ OECD/OBE เพื่อ GA และ PLO ตรวจคำตอบซ้ำและความยินยอม ตรวจ /login สิทธิ์ทั้งสองบัญชีและบัญชีนอกสิทธิ์ กราฟ จำนวน คะแนนรวม ค่าเฉลี่ย Gap I-D, PNI Modified (I-D)/D การสังเคราะห์ด้วยคำสำคัญ CSV Excel และ QR ทดสอบกับชีตทดสอบแยกก่อนเปิดจริง
