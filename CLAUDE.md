# แนวทางของโปรเจกต์ (สำหรับ Claude และผู้พัฒนา)

## กติกาการตั้งชื่อ: "arted" ขึ้นก่อน "cmru" เสมอ

ทุกชื่อที่สร้างหรือออกแบบใหม่ ให้ส่วนที่เป็น Art Education (arted / artedu / ArtEd / ART EDUCATION)
ขึ้นก่อน CMRU เสมอ ใช้กับชื่อบริการ, โดเมน/ลิงก์สั้น, ชื่อไฟล์, คีย์, คุกกี้, secret, branch, หัวข้อเอกสารและงานออกแบบ

| ถูก | ไม่ใช้ |
|---|---|
| `artedu-cmru`, `arted-cmru-…`, `ArtEd-CMRU-…`, `ART EDUCATION CMRU` | `cmru-artedu`, `cmru-arted-…`, `CMRU-ArtEd-…` |

ตัวอย่างที่ใช้อยู่: Worker `artedu-cmru`, ไฟล์ส่งออก `ArtEd-CMRU-survey-….xlsx`,
คุกกี้ `arted_cmru_session`, คีย์ร่างคำตอบ `arted-cmru-draft-<กลุ่ม>`

## ชื่อเดิมที่ยังไม่เปลี่ยน (ระบบจริงใช้งานอยู่)

ชื่อบน Google Cloud ต่อไปนี้สร้างไว้ก่อนกติกานี้ และแบบสอบถามกำลังเก็บข้อมูลจริง
การเปลี่ยนชื่อจะทำให้ได้ URL ใหม่ ต้องแก้ OAuth redirect URI, `TARGET_URL` ของ Worker และ secret ทั้งหมด
จึงคงไว้จนกว่าจะย้ายระบบตามแผน (เช่น หลังปิดรอบเก็บข้อมูล):

- Cloud Run service `cmru-survey` และ URL `https://cmru-survey-<เลขโปรเจกต์>.<region>.run.app`
- Service account `cmru-survey-run@<project>.iam.gserviceaccount.com`
- Secret Manager: `cmru-admin-emails`, `cmru-sheet-id`, `cmru-oauth-client-id`, `cmru-oauth-client-secret`,
  `cmru-flask-secret-key`, `cmru-privacy-notice`

`deploy/cloudrun.sh` ยังใช้ชื่อเหล่านี้เป็นค่าเริ่มต้น อย่าเปลี่ยนค่าเริ่มต้นโดยไม่ได้วางแผนย้ายระบบ
เพราะการรัน `deploy` ครั้งถัดไปจะสร้างบริการใหม่แทนการอัปเดตบริการเดิม

## ข้อมูลส่วนบุคคลและ credentials

ห้าม commit อีเมลผู้ดูแลจริง, Sheet ID, OAuth client, ที่อยู่ Cloud Run จริง หรือข้อมูลคำตอบ
ค่าเหล่านี้อยู่ใน Secret Manager หรือตัวแปรของ Cloudflare เท่านั้น
