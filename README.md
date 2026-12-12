# Art Education CMRU • รุ่นแยกสำหรับตรวจรับ
ยังไม่ได้รวม Apps Script เดิม อย่าแทนที่ deployment เดิมหรือชี้ไปยังชีตข้อมูลเก่า วางโลโก้ PNG ต้นฉบับที่ static/logo.png แล้ว build ใหม่

## งานเจ้าของบัญชี Google
1. สร้าง Google Cloud project เปิด Google Sheets API สร้าง service account เฉพาะแอป ไม่ต้องให้สิทธิ์ Editor ระดับโครงการ ใช้ attached identity หรือ Workload Identity ที่รองรับ Sheets scope หากใช้ไฟล์กุญแจ ให้ mount แบบอ่านอย่างเดียวไว้นอกโค้ดและตั้ง GOOGLE_APPLICATION_CREDENTIALS เป็น path ภายในเครื่องที่รัน ห้ามส่งกุญแจในแชต
2. สร้าง Google Sheets ใหม่แบบ Restricted แชร์ Editor เฉพาะ service account เก็บ ID ระหว่าง /d/ และ /edit เป็น SHEET_ID ตั้งชื่อแท็บ Responses แล้วใส่หัว A1:P1 ตามนี้โดยแยกด้วย comma

UTC,group,consent_v1,PLO1_D,PLO1_I,PLO2_D,PLO2_I,PLO3_D,PLO3_I,PLO4_D,PLO4_I,PLO5_D,PLO5_I,PLO6_D,PLO6_I,feedback

3. ใน Google Auth Platform ตั้ง Branding, Audience เป็น External เพื่อรองรับ Gmail และบัญชีมหาวิทยาลัย เลือก openid email เพิ่ม บัญชีผู้ดูแลสองบัญชี เป็น test users สร้าง OAuth Client แบบ Web application ลงทะเบียน redirect URI ตรงกับ PUBLIC_URL ตามด้วย /callback จัดเก็บ CLIENT_ID และ CLIENT_SECRET ใน secret manager ผู้ดูแลทั้งสองต้องกดยินยอมเองครั้งแรก ตรวจนโยบาย Workspace และเผยแพร่ OAuth app ตามที่ Google กำหนดก่อนเปิดจริง

## ติดตั้ง
ใช้ Python 3.12 ในโฟลเดอร์ที่แตกไฟล์

    python -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python -m unittest -v
    .venv/bin/python -m flask --app app run --port 3000

เปิด http://localhost:3000 ดูแบบฟอร์ม การส่งจะถูกปิดจนตั้งค่าครบ
สำหรับเซิร์ฟเวอร์ Linux สร้างไฟล์ /etc/cmru.env แบบ chmod 600 บรรทัดละ KEY=value ใส่ ADMIN_EMAILS (อีเมลผู้ดูแลที่กำหนดทั้งสองบัญชีคั่นด้วย comma ห้ามเว้นว่าง), SHEET_ID, CLIENT_ID, CLIENT_SECRET, PUBLIC_URL (https ที่ไม่มี / ท้าย), SECRET_KEY (openssl rand -hex 32), REDIS_URL (rediss:// สำหรับ Redis ส่วนตัว), NOTICE (ประกาศภาษาไทยที่อนุมัติแล้ว) และ GOOGLE_APPLICATION_CREDENTIALS=/run/identity.json หากใช้กุญแจ

    docker build -t cmru-survey .
    docker run -d --restart unless-stopped --env-file /etc/cmru.env -v /etc/cmru-identity.json:/run/identity.json:ro -p 127.0.0.1:3000:3000 cmru-survey

ให้ UID 65532 อ่านกุญแจได้เฉพาะที่จำเป็น กรณีใช้ attached identity ตัด -v และตัวแปรกุญแจออก ตั้ง reverse proxy HTTPS ไป 127.0.0.1:3000 จำกัดคำขอที่ edge ปิด log query string ของ /callback และ body ทั้งหมด ตรวจ remote_addr ให้ถูกต้องหลัง proxy ก่อนเปิด เพราะหากทุกคนใช้ IP เดียวจะติดโควตาร่วมกัน ใช้ ProxyFix เฉพาะเมื่อรู้จำนวน proxy ที่เชื่อถือได้และปิดทางเข้าโดยตรง

## ตรวจรับก่อนแจก
แยก staging ใช้ชีตเปล่าและ OAuth redirect ของ staging ทดสอบทั้งสามกลุ่มด้วยเบราว์เซอร์ส่วนตัวและมือถือ ตรวจเพิ่มครั้งละหนึ่งแถว ทดสอบ /login สองบัญชีและบัญชีที่สามต้องเข้าไม่ได้ ตรวจ logout และ /admin?export=csv หลังออกต้องได้ 403 เทียบ Excel กับชีต ทดสอบเพิกถอนสิทธิ์ชีตต้องไม่แสดงผลสำเร็จ สแกน /qr.png ให้เข้า PUBLIC_URL/ แล้วค่อยใช้ค่าจริงกับชีตใหม่ที่ไม่มีข้อมูลทดสอบ ห้ามนำข้อมูลทดสอบไปรายงาน

## ข้อมูลและการวิเคราะห์
ให้ DPO ตรวจฐานกฎหมาย ความสมัครใจ การถอนความยินยอม ข้อจำกัดการตามหาคำตอบที่ไม่มีชื่อ ผู้ควบคุม ช่องทางใช้สิทธิ์ ผู้รับข้อมูล Google และผู้ให้บริการ การโอนข้อมูล คุกกี้ IP และระยะเก็บใน NOTICE ก่อนใช้ เก็บสำเนาประกาศ v1 แยกต่างหาก กำหนดผู้รับผิดชอบลบชีต สำเนา export และ log ตามกำหนดด้วยตนเอง ตรวจข้อความอิสระก่อนเผยแพร่ การกรองอีเมลและตัวเลขไม่ครอบคลุมข้อมูลบุคคลทุกแบบ

ร่างอิง OECD Learning Compass 2030 ด้านการสร้างคุณค่า การจัดการความขัดแย้ง ความรับผิดชอบ และ learner agency เชื่อม OBE ผ่านพฤติกรรมและหลักฐาน ให้คณะกรรมการตรวจ GA/PLO และทดลองเครื่องมือก่อนใช้ ไม่ใช่แบบวัดมาตรฐาน OECD คำนวณค่าเฉลี่ยรายข้อจากชุดที่เลือก Gap = I-D และ PNI Modified = (I-D)/D เปรียบเทียบก่อนปัดเศษ นับชุดคำตอบ ผู้ตอบซ้ำได้ การสังเคราะห์จับคำสำคัญและเสนอวิธีประเมินที่กำหนดไว้ล่วงหน้า ไม่ตีความเจตนา ควรอ่านคำตอบจริงทุกครั้ง
