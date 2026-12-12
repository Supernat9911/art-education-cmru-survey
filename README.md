# Art Education CMRU • แบบสอบถามผู้มีส่วนได้ส่วนเสีย

ระบบแบบสอบถามหลักสูตรศิลปศึกษา มหาวิทยาลัยราชภัฏเชียงใหม่ สำหรับ 3 กลุ่ม
(ผู้ใช้บัณฑิตและครูศิลปศึกษา · นักศึกษาและศิษย์เก่า · ผู้ทรงคุณวุฒิและผู้มีส่วนได้ส่วนเสีย)
ประเมิน 6 สมรรถนะ ทั้งระดับ **ปัจจุบัน (D)** และ **คาดหวัง (I)** แล้ววิเคราะห์ Gap และ PNI Modified

ยังไม่ได้รวม Apps Script เดิม อย่าแทนที่ deployment เดิมหรือชี้ไปยังชีตข้อมูลเก่า

## ความสามารถ
| ส่วน | รายละเอียด |
|---|---|
| แบบสอบถาม | 3 กลุ่ม × 6 ข้อ × (D, I) + ข้อเสนอแนะ · แถบความคืบหน้า · ไฮไลต์และเลื่อนไปข้อที่ยังไม่ตอบ · จำคำตอบชั่วคราวในแท็บ (sessionStorage) · กันกดส่งซ้ำ · ตรวจอีเมล/เบอร์โทรในข้อความ |
| Google Sheets | บันทึกทีละแถวผ่าน Sheets API ด้วย service account · เขียนหัวตารางให้เองเมื่อชีตว่าง · ตรวจหัวตารางทุกครั้งที่อ่าน |
| ผู้ดูแล | Google Login (OpenID) เฉพาะอีเมลใน `ADMIN_EMAILS` ที่ยืนยันแล้ว · ตรวจสิทธิ์ฝั่งเซิร์ฟเวอร์ทุกคำขอใต้ `/admin` · CSRF ทุก POST · session หมดอายุ 2 ชั่วโมง |
| Dashboard | จำนวนผู้ตอบรายกลุ่ม · คำตอบรายวัน 14 วัน · KPI (D, I, Gap, PNI) · กรองรายกลุ่ม · ข้อเสนอแนะต้นฉบับ |
| Gap Analysis | กราฟเปรียบเทียบค่าเฉลี่ย D กับ I รายข้อ พร้อม SD และ Gap = I − D |
| PNI Modified | (I − D) / D เรียงลำดับความต้องการจำเป็น · ระดับความสำคัญ (สูง = PNI ≥ ค่าเฉลี่ย PNI) · ตาราง heatmap เปรียบเทียบรายกลุ่ม |
| Export | Excel (Responses, Overview, Gap_PNI, PNI_by_group, Feedback, About) และ CSV UTF-8 · กันสูตรอันตราย (= + - @) |
| QR Code | `/qr.png` หน้าหลัก และ `/qr.png?g=0..2` รายกลุ่ม · หน้า `/admin/share` สำหรับพิมพ์โปสเตอร์ |
| UI | ฟอนต์ Noto Sans Thai (โฮสต์เอง, OFL) เหมือนหน้าทดลอง GitHub Pages · รองรับมือถือ · กราฟ SVG ฝั่งเซิร์ฟเวอร์ (ผ่าน CSP เข้มงวด) |

## โลโก้
วางไฟล์โลโก้ต้นฉบับ (PNG 1920×1080 พื้นขาว) ที่ `static/logo.png`
ระบบจะตัดขอบขาวอัตโนมัติให้ได้อัตราส่วนจริงของตรา แล้วแสดงที่ `/logo.png` (และใช้เป็น favicon)
ถ้ายังไม่มีไฟล์ จะแสดงชื่อหลักสูตรเป็นตัวอักษรแทน

## งานเจ้าของบัญชี Google
1. **Google Cloud project** เปิด Google Sheets API สร้าง service account เฉพาะแอป (ไม่ต้องให้สิทธิ์ Editor ระดับโครงการ)
   ใช้ attached identity บน Cloud Run หรือ Workload Identity ถ้าจำเป็นต้องใช้ไฟล์กุญแจ ให้ mount แบบอ่านอย่างเดียวนอกโค้ด
   แล้วตั้ง `GOOGLE_APPLICATION_CREDENTIALS` **ห้ามส่งกุญแจในแชตหรือ commit ลง Git**
2. **Google Sheets** สร้างชีตใหม่แบบ Restricted แชร์ Editor เฉพาะอีเมล service account
   ตั้งชื่อแท็บ `Responses` เก็บ ID (ส่วนระหว่าง `/d/` และ `/edit`) เป็น `SHEET_ID`
   แถวหัวตารางจะถูกเขียนให้อัตโนมัติเมื่อมีคำตอบแรก หรือใส่เองที่ A1:P1:

       UTC,group,consent_v1,PLO1_D,PLO1_I,PLO2_D,PLO2_I,PLO3_D,PLO3_I,PLO4_D,PLO4_I,PLO5_D,PLO5_I,PLO6_D,PLO6_I,feedback

3. **Google Auth Platform** ตั้ง Branding, Audience = External (รองรับ Gmail และบัญชีมหาวิทยาลัย) scope `openid email`
   เพิ่มบัญชีผู้ดูแลเดิมเป็น test users สร้าง OAuth Client แบบ *Web application*
   ลงทะเบียน Authorized redirect URI = `PUBLIC_URL/callback` เก็บ `CLIENT_ID` / `CLIENT_SECRET` ใน Secret Manager
   ผู้ดูแลต้องกดยินยอมเองครั้งแรก ตรวจนโยบาย Workspace และเผยแพร่ OAuth app ตามที่ Google กำหนดก่อนเปิดจริง

## เชื่อม Google Login สำหรับผู้ดูแล (Gmail) — ทีละขั้น
ใช้ได้ทั้ง Gmail ส่วนตัวและบัญชีมหาวิทยาลัย ระบบขอเฉพาะ `openid email` (ไม่ขอเข้าถึง Gmail, Drive หรือข้อมูลอื่น)

1. **กำหนด URL ก่อน** ใช้ URL ของ Cloud Run ซึ่งคาดเดาได้ล่วงหน้า
   `https://cmru-survey-[PROJECT_NUMBER].asia-southeast1.run.app` (PROJECT_NUMBER ดูที่หน้า Dashboard ของโปรเจกต์)
   หรือโดเมนของมหาวิทยาลัยที่จะ map ไว้ ค่านี้คือ `PUBLIC_URL`
2. **Google Auth Platform → Branding** ตั้งชื่อแอปและอีเมลติดต่อ ถ้าใช้โดเมนของตนเองให้เพิ่มใน Authorized domains
3. **Audience** เลือก *External* (จำเป็นสำหรับ Gmail) สถานะ *Testing* ใช้งานจริงได้ เพราะแอปขอเฉพาะ openid/email
   — Google ไม่บังคับ verify และไม่จำกัดผู้ใช้ทดสอบสำหรับ scope ระดับนี้ จะเพิ่มอีเมลผู้ดูแลใน Test users ด้วยก็ได้
4. **Data Access** เพิ่ม scope `openid` และ `.../auth/userinfo.email` เท่านั้น
5. **Clients → Create client → Web application**
   Authorized redirect URI = `PUBLIC_URL/callback` ต้องตรงทุกตัวอักษร (https, ไม่มี / ท้าย)
   ไม่ต้องใส่ Authorized JavaScript origins
6. นำ Client ID / Client secret ไปเก็บใน Secret Manager เป็น `CLIENT_ID`, `CLIENT_SECRET`
7. ตั้ง `ADMIN_EMAILS` = อีเมลผู้ดูแลทุกคนคั่นด้วย comma **เก็บใน Secret Manager ไม่ใส่ใน Git**
   Gmail ไม่สนจุดและ +tag (`first.last@gmail.com` = `firstlast@gmail.com`) ระบบเทียบให้อัตโนมัติ
   ตรวจด้วย `flask --app app check` จะแสดงอีเมลแบบปิดบางส่วนให้ตรวจการสะกด
8. ทดสอบ: เปิด `PUBLIC_URL/login` ด้วยบัญชีผู้ดูแลแต่ละคน → ต้องเข้า /admin ได้
   ด้วยบัญชีอื่น → ต้องได้ “บัญชี Google นี้ไม่ได้รับสิทธิ์ผู้ดูแล” (403)

**อาการที่พบบ่อย**
| ข้อความ | สาเหตุ / วิธีแก้ |
|---|---|
| `Error 400: redirect_uri_mismatch` | redirect URI ใน Client ไม่ตรงกับ `PUBLIC_URL/callback` (http/https, โดเมน, / ท้าย) |
| `Error 401: invalid_client` | `CLIENT_ID`/`CLIENT_SECRET` ผิดหรือสลับกัน |
| `access_denied` / “Access blocked” | Audience เป็น Internal (ใช้ได้เฉพาะบัญชีใน Workspace เดียวกัน) → เปลี่ยนเป็น External |
| ล็อกอินแล้วได้ 403 ไม่ได้รับสิทธิ์ | อีเมลไม่อยู่ใน `ADMIN_EMAILS` หรือสะกดผิด — ดูด้วย `flask --app app check` |
| “การเข้าสู่ระบบถูกยกเลิกหรือหมดอายุ” | กดยกเลิกที่หน้า Google, เปิดหน้า login ค้างนาน หรือคุกกี้ถูกบล็อก → ลองใหม่ |
| /login ได้ 503 | ค่าตั้งยังไม่ครบ หรือ `PUBLIC_URL` ไม่ใช่ https |

## ค่าตั้ง (environment)
ดูตัวอย่างทั้งหมดใน [`.env.example`](.env.example) — ค่าบังคับ: `ADMIN_EMAILS`, `SHEET_ID`, `CLIENT_ID`, `CLIENT_SECRET`,
`PUBLIC_URL` (https), `SECRET_KEY` (≥ 32 ตัวอักษร), `NOTICE` · ไม่บังคับ: `SHEET_TAB`, `REDIS_URL`, `TRUSTED_PROXIES`
ระบบจะไม่เปิดรับคำตอบและไม่เปิด /login จนกว่าค่าบังคับครบ ตรวจได้ด้วย `flask --app app check` (แสดงเฉพาะชื่อค่าที่ขาด)

## รันและทดสอบในเครื่อง
ใช้ Python 3.12

    python -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python -m unittest -v
    .venv/bin/python -m flask --app app run --port 3000

เปิด http://localhost:3000 ดูแบบฟอร์ม (การส่งจะถูกปิดจนตั้งค่าครบ) และ http://localhost:3000/example ดูตัวอย่างกราฟ

## Deploy
### Cloud Run (แนะนำ) — ใช้สคริปต์ `deploy/cloudrun.sh` ใน Google Cloud Shell
ไม่ต้องติดตั้งอะไรในเครื่อง ค่าลับพิมพ์ในช่องที่ซ่อนตัวอักษรและเก็บใน Secret Manager เท่านั้น

0. ใน [Google Cloud Console](https://console.cloud.google.com) สร้างโปรเจกต์ (แนะนำด้วยบัญชีผู้ดูแลหลัก) และผูก Billing
   จด **Project ID** ไว้ แล้วเปิด Cloud Shell (ไอคอน `>_` มุมขวาบน)
1. ใน Cloud Shell:

       git clone https://github.com/Supernat9911/art-education-cmru-survey.git
       cd art-education-cmru-survey
       bash deploy/cloudrun.sh PROJECT_ID setup

   เปิด API, สร้าง service account สำหรับรันแอป (ไม่มีสิทธิ์ระดับโปรเจกต์), ให้สิทธิ์ build
   แล้วพิมพ์ **PUBLIC_URL**, **OAuth redirect URI** และ **อีเมล service account** ไว้ใช้ขั้นถัดไป
2. ในหน้าเว็บ:
   - สร้าง Google Sheets ใหม่ เปลี่ยนชื่อแท็บเป็น `Responses` กด Share ให้อีเมล service account เป็น Editor
   - ตั้ง Google Login ตามหัวข้อ “เชื่อม Google Login สำหรับผู้ดูแล” ด้านบน โดยใช้ redirect URI ที่สคริปต์พิมพ์
   - ประกาศความเป็นส่วนตัว: มีร่างที่ `deploy/notice-th-draft.txt` (อธิบายข้อมูลที่ระบบเก็บจริง)
     ใน Cloud Shell คัดลอกเป็น `cp deploy/notice-th-draft.txt deploy/notice-th.txt` แล้วเปิดแก้ด้วย Editor
     เติมช่อง « » ให้ครบและให้ DPO อนุมัติ — สคริปต์จะไม่ยอมรับไฟล์ที่ยังมี « » เหลืออยู่
3. `bash deploy/cloudrun.sh PROJECT_ID secrets` — กรอก ADMIN_EMAILS, SHEET_ID, Client ID, Client secret และ path ไฟล์ประกาศ
   (SECRET_KEY สร้างให้อัตโนมัติ) รันซ้ำได้ กด Enter เพื่อคงค่าเดิม
4. `bash deploy/cloudrun.sh PROJECT_ID deploy` — build และ deploy (ปักเวอร์ชัน secret) แล้วตรวจ `/healthz`, `/login`, `/admin` ให้อัตโนมัติ
5. ทดสอบด้วยมือตามที่สคริปต์แสดง แล้วลบแถวทดสอบออกจากชีตก่อนแจกจริง

ค่าเลือกได้: `REGION` (ค่าเริ่มต้น asia-southeast1), `SERVICE` (cmru-survey), `MAX_INSTANCES` (3),
`PUBLIC_URL` เมื่อใช้โดเมนของตนเอง เช่น `PUBLIC_URL=https://survey.example.ac.th bash deploy/cloudrun.sh PROJECT_ID deploy`
อัปเดตโค้ดภายหลัง: `git pull` แล้วรันขั้น deploy อีกครั้ง · เปลี่ยนค่าลับ: รันขั้น secrets แล้ว deploy
ดูบันทึก: `gcloud run services logs read cmru-survey --region asia-southeast1`
หากโปรเจกต์อยู่ใน Google Workspace ขององค์กร นโยบายองค์กรอาจห้ามเปิดบริการสาธารณะ (allUsers) ทำให้ผู้ตอบเปิดหน้าไม่ได้ —
ให้ผู้ดูแลระบบองค์กรอนุญาต หรือสร้างโปรเจกต์ด้วยบัญชีที่ไม่อยู่ภายใต้องค์กร

### เซิร์ฟเวอร์ Linux + Docker
สร้าง `/etc/cmru.env` (chmod 600) ตาม `.env.example`

    docker build -t cmru-survey .
    docker run -d --restart unless-stopped --env-file /etc/cmru.env -v /etc/cmru-identity.json:/run/identity.json:ro -p 127.0.0.1:3000:3000 cmru-survey

ให้ UID 65532 อ่านกุญแจได้เฉพาะที่จำเป็น กรณีใช้ attached identity ตัด `-v` และตัวแปรกุญแจออก
ตั้ง reverse proxy HTTPS ไป 127.0.0.1:3000 แล้วตั้ง `TRUSTED_PROXIES=1` จำกัดคำขอที่ edge
ปิด log query string ของ `/callback` และ body ทั้งหมด ตรวจ `/healthz` สำหรับ health check

## ตรวจรับก่อนแจก
- แยก staging ใช้ชีตเปล่าและ OAuth redirect ของ staging
- ทดสอบทั้งสามกลุ่มด้วยเบราว์เซอร์ส่วนตัวและมือถือ ตรวจว่าชีตเพิ่มครั้งละหนึ่งแถว
- ทดสอบ `/login` ด้วยบัญชีผู้ดูแลทุกบัญชี และบัญชีอื่นต้องเข้าไม่ได้ (403)
- ตรวจ logout แล้ว `/admin?export=csv` ต้องได้ 403
- เปิดไฟล์ Excel เทียบกับชีต · ทดสอบเพิกถอนสิทธิ์ชีตต้องไม่แสดงผลสำเร็จ (ได้ 503)
- สแกน QR ทุกอันให้เข้า `PUBLIC_URL` ถูกหน้า แล้วค่อยใช้ค่าจริงกับชีตใหม่ที่ไม่มีข้อมูลทดสอบ ห้ามนำข้อมูลทดสอบไปรายงาน

## ข้อมูลและการวิเคราะห์
ให้ DPO ตรวจฐานกฎหมาย ความสมัครใจ การถอนความยินยอม ข้อจำกัดการตามหาคำตอบที่ไม่มีชื่อ ผู้ควบคุม ช่องทางใช้สิทธิ์
ผู้รับข้อมูล Google และผู้ให้บริการ การโอนข้อมูล คุกกี้ IP และระยะเก็บใน NOTICE ก่อนใช้ เก็บสำเนาประกาศ v1 แยกต่างหาก
กำหนดผู้รับผิดชอบลบชีต สำเนา export และ log ตามกำหนดด้วยตนเอง ตรวจข้อความอิสระก่อนเผยแพร่
การกรองอีเมลและตัวเลขไม่ครอบคลุมข้อมูลบุคคลทุกแบบ

ร่างอิง OECD Learning Compass 2030 ด้านการสร้างคุณค่า การจัดการความขัดแย้ง ความรับผิดชอบ และ learner agency
เชื่อม OBE ผ่านพฤติกรรมและหลักฐาน ให้คณะกรรมการตรวจ GA/PLO และทดลองเครื่องมือก่อนใช้ ไม่ใช่แบบวัดมาตรฐาน OECD

- ค่าเฉลี่ยรายข้อคำนวณจากชุดที่เลือก (ทุกกลุ่มหรือรายกลุ่ม) · SD เป็นส่วนเบี่ยงเบนมาตรฐานของประชากร
- Gap = I − D · PNI Modified = (I − D) / D เปรียบเทียบก่อนปัดเศษ
- แถวในชีตที่ข้อมูลไม่ครบหรือคะแนนผิดช่วงจะถูกข้ามและแจ้งจำนวนบนแดชบอร์ด
- นับเป็นชุดคำตอบ ผู้ตอบซ้ำได้
- การสังเคราะห์จับคำสำคัญและเสนอวิธีประเมินที่กำหนดไว้ล่วงหน้า ไม่ตีความเจตนา ควรอ่านคำตอบจริงทุกครั้ง
