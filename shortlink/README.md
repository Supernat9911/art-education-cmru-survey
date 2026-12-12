# ลิงก์สั้นผ่าน Cloudflare Workers หรือ Pages (ฟรี)

แอปจริงยังรันบน Cloud Run ส่วนนี้ทำหน้าที่ **ส่งต่อ (redirect)** จากลิงก์สั้นไปยังแอปจริงเท่านั้น
ไม่เก็บข้อมูลใด ๆ และไม่มีที่อยู่จริงของแอปอยู่ใน repo (ตั้งใน Cloudflare เป็นตัวแปร `TARGET_URL`)

| ลิงก์สั้น | ไปที่ |
|---|---|
| `/` | หน้าแรก เลือกกลุ่ม |
| `/1` | กลุ่ม 1 ผู้ใช้บัณฑิตและครูศิลปศึกษา |
| `/2` | กลุ่ม 2 นักศึกษาและศิษย์เก่า |
| `/3` | กลุ่ม 3 ผู้ทรงคุณวุฒิและผู้มีส่วนได้ส่วนเสีย |
| `/admin` | แดชบอร์ดผู้ดูแล (ยังต้องล็อกอิน Google และตรวจสิทธิ์ที่เซิร์ฟเวอร์) |
| `/qr` | หน้าลิงก์และ QR Code ของผู้ดูแล |
| `/share` | **ข้อความไลน์พร้อมคัดลอก + QR Code ทุกกลุ่ม** สร้างจากที่อยู่ที่เปิดอยู่ (ไม่ redirect) |
| อื่น ๆ | หน้าแรก |

หลัง deploy เปิด `<ที่อยู่ Worker>/share` เพื่อคัดลอกข้อความไลน์และบันทึก QR ได้ทันที ลิงก์ในหน้านั้นตรงกับที่อยู่จริงเสมอ

## แบบ Worker (แนะนำ) · ตั้งค่าครั้งเดียว

ชื่อ Worker ต้องตรงกับ `"name"` ใน `wrangler.jsonc` (ตอนนี้คือ `artedu-cmru`)

1. Workers & Pages → เปิด Worker `artedu-cmru` → Settings → **Build** → Git repository: **Connect** → เลือก repo นี้
   (ถ้าสร้างใหม่: Create → Import a repository → เลือก repo นี้ ตั้งชื่อ `artedu-cmru`)
2. Build configuration: Branch `main` · Build command เว้นว่าง · Deploy command `npx wrangler deploy`
   · **Root directory `shortlink`**
3. Settings → **Variables and secrets** → Add → Type Text · Name `TARGET_URL`
   · Value = ที่อยู่ Cloud Run เช่น `https://cmru-survey-123456789012.asia-southeast1.run.app`
   (`keep_vars` ใน `wrangler.jsonc` ทำให้ deploy ครั้งต่อไปไม่ลบค่านี้)
4. Deployments → ตรวจว่าเวอร์ชันล่าสุดสำเร็จ (หรือ push ใหม่/กด Retry build)
5. Settings → **Domains & Routes** → เปิด `workers.dev` → ที่อยู่จะเป็น `artedu-cmru.<ชื่อบัญชี>.workers.dev`

## แบบ Pages (ทางเลือก)

Workers & Pages → Create → แท็บ Pages → Connect to Git → Framework None · Build command เว้นว่าง
· Root directory `shortlink` · Build output directory `public` · ตั้ง `TARGET_URL` เหมือนข้างบน แล้ว Retry deployment

ถ้าเปิดแล้วเห็น "ยังไม่ได้ตั้งค่า TARGET_URL" แปลว่ายังไม่ได้ตั้งตัวแปรหรือยังไม่ได้ deploy ใหม่หลังตั้ง

## ทดสอบในเครื่อง (ในโฟลเดอร์ `shortlink`)

- Worker: `npx wrangler dev --var TARGET_URL:https://...run.app`
- Pages: `npx wrangler pages dev public --binding TARGET_URL=https://...run.app`

QR Code ในหน้า `/admin/share` ของแอปยังชี้ไปที่ลิงก์ Cloud Run ซึ่งใช้ได้ตามปกติ
