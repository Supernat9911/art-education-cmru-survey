# ลิงก์สั้นผ่าน Cloudflare Pages (ฟรี)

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
| อื่น ๆ | หน้าแรก |

## ตั้งค่าใน Cloudflare (ครั้งเดียว)

1. Workers & Pages → Create → **Pages** → Connect to Git → เลือก repo นี้
2. Production branch `main` · Framework preset **None** · Build command เว้นว่าง
   · **Root directory `shortlink`** · Build output directory `public`
3. หลังสร้างโปรเจกต์: Settings → Variables and secrets → Add (Production)
   `TARGET_URL` = ที่อยู่ Cloud Run เช่น `https://cmru-survey-123456789012.asia-southeast1.run.app`
4. Deployments → Retry deployment เพื่อให้ค่าใหม่มีผล

ถ้าเปิดแล้วเห็น "ยังไม่ได้ตั้งค่า TARGET_URL" แปลว่ายังไม่ได้ทำข้อ 3–4

ทดสอบในเครื่อง: `npx wrangler pages dev public --binding TARGET_URL=https://...run.app` (ในโฟลเดอร์ `shortlink`)

QR Code ในหน้า `/admin/share` ของแอปยังชี้ไปที่ลิงก์ Cloud Run ซึ่งใช้ได้ตามปกติ
