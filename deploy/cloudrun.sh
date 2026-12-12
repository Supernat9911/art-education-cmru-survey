#!/usr/bin/env bash
# Deploy แบบสอบถามศิลปศึกษา CMRU ขึ้น Cloud Run ทีละขั้น
# รันใน Google Cloud Shell (ล็อกอินบัญชีเจ้าของโปรเจกต์อยู่แล้ว) จากโฟลเดอร์ราก repo:
#
#   bash deploy/cloudrun.sh PROJECT_ID setup     # 1) เปิด API, สร้าง service account, บอก URL
#   bash deploy/cloudrun.sh PROJECT_ID secrets   # 3) กรอกค่าลับ (ซ่อนตัวอักษร) เก็บใน Secret Manager
#   bash deploy/cloudrun.sh PROJECT_ID deploy    # 4) build และ deploy
#   bash deploy/cloudrun.sh PROJECT_ID verify    # 5) ตรวจหลัง deploy
#   bash deploy/cloudrun.sh PROJECT_ID info      # ดู URL / redirect URI / อีเมล service account อีกครั้ง
#
# ค่าเลือกได้ (ตั้งก่อนรัน): REGION (asia-southeast1), SERVICE (cmru-survey), SHEET_TAB (Responses),
#   PUBLIC_URL (ถ้าใช้โดเมนของตนเอง), MAX_INSTANCES (3)
# สคริปต์ไม่พิมพ์ค่าลับใด ๆ ออกหน้าจอ และไม่เขียนลงไฟล์
set -euo pipefail

PROJECT_ID="${1:-}"
STEP="${2:-}"
REGION="${REGION:-asia-southeast1}"
SERVICE="${SERVICE:-cmru-survey}"
SHEET_TAB="${SHEET_TAB:-Responses}"
MAX_INSTANCES="${MAX_INSTANCES:-3}"
RUN_SA_NAME="${SERVICE}-run"
# ชื่อตัวแปรในแอป -> ชื่อ secret ใน Secret Manager
SECRETS=(ADMIN_EMAILS:cmru-admin-emails SHEET_ID:cmru-sheet-id CLIENT_ID:cmru-oauth-client-id
         CLIENT_SECRET:cmru-oauth-client-secret SECRET_KEY:cmru-flask-secret-key NOTICE:cmru-privacy-notice)

say()  { printf '\n\033[1;35m▶ %s\033[0m\n' "$*"; }
ok()   { printf '  \033[32m✔\033[0m %s\n' "$*"; }
warn() { printf '  \033[33m!\033[0m %s\n' "$*"; }
die()  { printf '\n\033[31m✖ %s\033[0m\n' "$*" >&2; exit 1; }

usage() { sed -n '2,15p' "$0" | sed 's/^# \{0,1\}//'; exit 1; }
[[ -n "$PROJECT_ID" && -n "$STEP" ]] || usage
[[ -f app.py && -f Dockerfile ]] || die "โปรดรันจากโฟลเดอร์ราก repo (ที่มี app.py และ Dockerfile)"
command -v gcloud >/dev/null || die "ไม่พบ gcloud — แนะนำให้ใช้ Google Cloud Shell"

gcloud config set project "$PROJECT_ID" --quiet >/dev/null 2>&1 || die "ตั้งโปรเจกต์ $PROJECT_ID ไม่ได้ ตรวจ PROJECT_ID และสิทธิ์"
PROJECT_NUMBER="$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)')"
RUN_SA="${RUN_SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"
BUILD_SA="${PROJECT_NUMBER}-compute@developer.gserviceaccount.com"
# URL แบบ deterministic ของ Cloud Run: https://SERVICE-PROJECT_NUMBER.REGION.run.app
DEFAULT_URL="https://${SERVICE}-${PROJECT_NUMBER}.${REGION}.run.app"
URL="${PUBLIC_URL:-$DEFAULT_URL}"
URL="${URL%/}"
[[ "$URL" == https://* ]] || die "PUBLIC_URL ต้องขึ้นต้นด้วย https://"

info() {
  cat <<EOF

  โปรเจกต์            $PROJECT_ID (number $PROJECT_NUMBER) · region $REGION
  PUBLIC_URL          $URL
  OAuth redirect URI  $URL/callback        ← ใส่ใน OAuth client ให้ตรงทุกตัวอักษร
  Service account     $RUN_SA
                      ← แชร์ Google Sheets ให้อีเมลนี้เป็น Editor
EOF
}

secret_exists() { gcloud secrets describe "$1" >/dev/null 2>&1; }

step_setup() {
  say "1/3 เปิด API ที่ต้องใช้ (อาจใช้เวลา 1–2 นาที)"
  gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com \
    secretmanager.googleapis.com sheets.googleapis.com --quiet
  ok "Cloud Run, Cloud Build, Artifact Registry, Secret Manager, Sheets API"

  say "2/3 service account สำหรับรันแอป (ไม่มีสิทธิ์ระดับโปรเจกต์)"
  if gcloud iam service-accounts describe "$RUN_SA" >/dev/null 2>&1; then
    ok "มีอยู่แล้ว: $RUN_SA"
  else
    gcloud iam service-accounts create "$RUN_SA_NAME" --display-name="ArtEd CMRU survey (Cloud Run)" --quiet
    ok "สร้าง $RUN_SA"
  fi

  say "3/3 สิทธิ์ build จากซอร์สให้ service account ที่ Cloud Build ใช้"
  gcloud projects add-iam-policy-binding "$PROJECT_ID" --member="serviceAccount:$BUILD_SA" \
    --role=roles/run.builder --condition=None --quiet >/dev/null
  ok "roles/run.builder → $BUILD_SA (อาจใช้เวลา 2–3 นาทีกว่าจะมีผล)"

  info
  cat <<EOF

  ขั้นต่อไป (ทำในหน้าเว็บ Google Cloud Console):
   2a. สร้าง Google Sheets ใหม่ แท็บชื่อ $SHEET_TAB แชร์ Editor ให้ $RUN_SA
   2b. Google Auth Platform: Branding → Audience = External → Data Access: openid, email
       → Clients → Create client (Web application) → Authorized redirect URI = $URL/callback
   แล้วรัน:  bash deploy/cloudrun.sh $PROJECT_ID secrets
EOF
}

read_secret() {  # $1 prompt, $2 var name (ไม่แสดงตัวอักษร)
  local v=""
  while [[ -z "$v" ]]; do read -r -s -p "  $1: " v; echo; done
  printf -v "$2" '%s' "$v"
}

put_secret() {  # $1 secret name, value from stdin
  if secret_exists "$1"; then
    gcloud secrets versions add "$1" --data-file=- --quiet >/dev/null
  else
    gcloud secrets create "$1" --replication-policy=automatic --data-file=- --quiet >/dev/null
  fi
  gcloud secrets add-iam-policy-binding "$1" --member="serviceAccount:$RUN_SA" \
    --role=roles/secretmanager.secretAccessor --condition=None --quiet >/dev/null
  ok "$1 (อ่านได้เฉพาะ $RUN_SA_NAME)"
}

step_secrets() {
  gcloud iam service-accounts describe "$RUN_SA" >/dev/null 2>&1 || die "ยังไม่มี service account — รันขั้น setup ก่อน"
  say "กรอกค่าลับ (ตัวอักษรจะไม่แสดงบนจอ) · กด Enter เปล่าที่คำถาม 'เปลี่ยน?' เพื่อคงค่าเดิม"
  local pair env name val notice_file
  for pair in "${SECRETS[@]}"; do
    env="${pair%%:*}"; name="${pair#*:}"
    if secret_exists "$name"; then
      read -r -p "  $env มีอยู่แล้ว เปลี่ยน? [y/N] " ans
      [[ "$ans" =~ ^[Yy]$ ]] || { ok "$name (คงเดิม)"; continue; }
    fi
    case "$env" in
      SECRET_KEY)
        openssl rand -hex 32 | tr -d '\n' | put_secret "$name"; continue ;;
      NOTICE)
        read -r -p "  ไฟล์ประกาศความเป็นส่วนตัวที่ DPO อนุมัติ (เช่น deploy/notice-th.txt): " notice_file
        [[ -s "$notice_file" ]] || die "ไม่พบไฟล์ $notice_file — อัปโหลดไฟล์ขึ้น Cloud Shell ก่อน (เมนู ⋮ → Upload)"
        if grep -q '«' "$notice_file"; then
          die "ไฟล์ประกาศยังมีช่องที่ต้องกรอก (ข้อความใน « ») — แก้ให้ครบและให้ DPO อนุมัติก่อน"
        fi
        put_secret "$name" < "$notice_file"; continue ;;
      ADMIN_EMAILS)
        read_secret "ADMIN_EMAILS (อีเมลผู้ดูแลคั่นด้วย comma)" val
        [[ "$val" == *@*.* ]] || die "ADMIN_EMAILS ไม่ใช่รูปแบบอีเมล" ;;
      SHEET_ID)
        read_secret "SHEET_ID (ส่วนระหว่าง /d/ และ /edit ของลิงก์ชีต)" val
        [[ "$val" =~ ^[A-Za-z0-9_-]{20,}$ ]] || die "SHEET_ID ไม่ถูกรูปแบบ (ใส่เฉพาะ ID ไม่ใช่ทั้งลิงก์)" ;;
      CLIENT_ID)
        read_secret "OAuth Client ID" val
        [[ "$val" == *.apps.googleusercontent.com ]] || die "Client ID ต้องลงท้ายด้วย .apps.googleusercontent.com" ;;
      CLIENT_SECRET)
        read_secret "OAuth Client secret" val ;;
    esac
    printf '%s' "$val" | put_secret "$name"
    val=""
  done
  echo; echo "  ขั้นต่อไป:  bash deploy/cloudrun.sh $PROJECT_ID deploy"
}

step_deploy() {
  local pair env name ver refs=()
  for pair in "${SECRETS[@]}"; do
    env="${pair%%:*}"; name="${pair#*:}"
    secret_exists "$name" || die "ยังไม่มี secret $name — รันขั้น secrets ก่อน"
    # ปักหมายเลขเวอร์ชัน (Google แนะนำ) — เปลี่ยนค่าแล้วต้อง deploy ใหม่
    ver="$(gcloud secrets versions list "$name" --filter='state=ENABLED' --sort-by='~createTime' --limit=1 --format='value(name)')"
    refs+=("${env}=${name}:${ver##*/}")
  done
  say "build และ deploy $SERVICE → $REGION (ครั้งแรกใช้เวลา ~3–5 นาที)"
  gcloud run deploy "$SERVICE" --source . --region "$REGION" --quiet \
    --service-account "$RUN_SA" --allow-unauthenticated \
    --max-instances "$MAX_INSTANCES" --memory 512Mi --cpu 1 --timeout 60 \
    --set-env-vars "PUBLIC_URL=${URL},TRUSTED_PROXIES=1,SHEET_TAB=${SHEET_TAB}" \
    --set-secrets "$(IFS=,; echo "${refs[*]}")"
  ok "deploy เสร็จ"
  step_verify
}

step_verify() {
  say "ตรวจหลัง deploy"
  local actual health code
  actual="$(gcloud run services describe "$SERVICE" --region "$REGION" --format='value(status.url)' 2>/dev/null || true)"
  [[ -n "$actual" ]] || die "ไม่พบบริการ $SERVICE ใน $REGION"
  ok "Cloud Run URL: $actual"
  health="$(curl -fsS --max-time 20 "$URL/healthz" 2>/dev/null || true)"
  case "$health" in
    *'"ready":true'*) ok "$URL/healthz → พร้อมใช้งาน" ;;
    *'"ready":false'*) warn "แอปทำงานแต่ค่าตั้งไม่ครบ — ดูบันทึก: gcloud run services logs read $SERVICE --region $REGION" ;;
    *) warn "เปิด $URL/healthz ไม่ได้ — ถ้าใช้โดเมนของตนเอง ตรวจการ map โดเมน; ถ้าได้ 403 อาจติดนโยบายองค์กรที่ห้าม allUsers" ;;
  esac
  code="$(curl -s -o /dev/null -w '%{http_code}' --max-time 20 "$URL/login" || true)"
  [[ "$code" == 302 ]] && ok "/login ส่งต่อไป Google (302)" || warn "/login ตอบ $code (คาดว่า 302)"
  code="$(curl -s -o /dev/null -w '%{http_code}' --max-time 20 "$URL/admin" || true)"
  [[ "$code" == 403 ]] && ok "/admin ปิดสำหรับคนที่ไม่ได้ล็อกอิน (403)" || warn "/admin ตอบ $code (คาดว่า 403)"
  info
  cat <<EOF

  ทดสอบด้วยมือ (เบราว์เซอร์ส่วนตัว + มือถือ):
   • $URL/login ด้วยบัญชีผู้ดูแลทุกคน → ต้องเข้า /admin ได้ · บัญชีอื่น → 403
   • ตอบแบบสอบถามทั้ง 3 กลุ่ม → ชีตต้องเพิ่มกลุ่มละ 1 แถว · แดชบอร์ดและ Export Excel ตรงกับชีต
   • สแกน QR ที่ $URL/admin/share → ต้องเปิดหน้าถูกต้อง
   • เสร็จแล้วลบแถวทดสอบออกจากชีตก่อนแจกจริง
EOF
}

case "$STEP" in
  setup) step_setup ;;
  secrets) step_secrets ;;
  deploy) step_deploy ;;
  verify) step_verify ;;
  info) info ;;
  *) usage ;;
esac
