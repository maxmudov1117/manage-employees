# Shefmat — Davomat Nazorati Backend (API)

Django + DRF asosida qurilgan mobil ilova uchun backend. Autentifikatsiya **JWT (Bearer Token)**, ma'lumotlar bazasi **SQLite** (Postgresga oson o'tadi), admin sifatida **Django admin paneli** ishlatiladi.

## O'rnatish va ishga tushirish

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo        # demo ma'lumot + admin/admin12345, javohir/test12345
python manage.py runserver
```

- API bazasi: `http://127.0.0.1:8000/api/`
- Admin panel: `http://127.0.0.1:8000/admin/`

Sozlamalar `.env` orqali (`.env.example` ga qarang). Postgresga o'tish: `DJANGO_DB_ENGINE=postgres` + DB kalitlari.

## API hujjatlari (Swagger — drf-yasg)

`drf-yasg` orqali interaktiv hujjat:
- **Swagger UI:** `http://127.0.0.1:8000/swagger/`
- **ReDoc:** `http://127.0.0.1:8000/redoc/`
- **JSON/YAML schema:** `http://127.0.0.1:8000/swagger.json` / `swagger.yaml`

Swagger UI'da o'ng yuqoridagi **Authorize** tugmasi orqali `Bearer <token>` kiritib, himoyalangan endpointlarni shu yerda sinab ko'rsa bo'ladi.

## Umumiy format

Barcha javoblar:
```json
{ "status": "success", "message": "...", "data": { } }
```
Xatolik:
```json
{ "status": "error", "message": "...", "errors": { } }
```
Himoyalangan endpointlar uchun header: `Authorization: Bearer <token>`.

Rollar: `1` = Hodim, `2` = Menejer, `3` = Admin.

## Endpointlar

| Metod | Yo'l | Ruxsat | Tavsif |
|-------|------|--------|--------|
| POST | `/api/auth/login` | Ochiq | username/email/telefon + parol → JWT + user |
| POST | `/api/auth/logout` | Auth | Tizimdan chiqish |
| POST | `/api/auth/change-password` | Auth | Parolni yangilash (eski parolsiz). `user_id` berilsa — admin/menejer boshqa hodim parolini tiklaydi |
| POST | `/api/attendance/submit` | Auth | `multipart/form-data`: rasm + GPS, geofence tekshiruvi |
| GET | `/api/employee/dashboard` | Auth | Balans, faollik %, vazifalar, tarix |
| GET | `/api/admin/dashboard-stats` | Admin/Menejer | Kelgan/kelmagan/kechikkan + bo'limlar faolligi |
| GET | `/api/admin/employees?search=` | Admin/Menejer | Xodimlar ro'yxati + online/offline holati |
| GET | `/api/notifications` | Auth | Bildirishnomalar ro'yxati + o'qilmaganlar soni |
| POST | `/api/notifications/<id>/read` | Auth | Bildirishnomani o'qilgan deb belgilash |
| POST | `/api/admin/send-task` | Admin/Menejer | Xodim(lar)ga vazifa yuborish (bo'sh `employee_ids` = hammaga) |
| POST | `/api/tasks/<id>/complete` | Auth | Hodim vazifani bajardim deydi (mukofot balansga qo'shiladi) |

### Davomat (attendance/submit) form-data maydonlari
`image` (fayl), `latitude`, `longitude`, `accuracy`, `is_mock_location`, `device_id`, `type` (`check-in`/`check-out`).

Backend filial markazidan masofani (Haversine) hisoblab `within_geofence` va `distance_m` qaytaradi. `is_mock_location: true` bo'lsa ogohlantirish bildirishnomasi yoziladi.

## Admin panel dizayni (Jazzmin)

Admin panel **django-jazzmin** (Bootstrap/AdminLTE) bilan chiroyli qilingan — yon menyu ikonkalari, qidiruv, yuqori menyuda Swagger havolasi, light/dark rejim. Sozlamalar `config/settings.py` → `JAZZMIN_SETTINGS` / `JAZZMIN_UI_TWEAKS`.

> Eslatma: dizayn statik fayllari uchun bir marta `python manage.py collectstatic` ishga tushiriladi (DEBUG=True da shart emas).

## Excel import / export (django-import-export)

Xodimlar bo'limida (`/admin/accounts/user/`) yuqorida **Import** va **Export** tugmalari bor (xlsx, csv).

**Import (Excel → baza):** Excel ustunlari:
`username, password, first_name, last_name, role, position, phone, birth_date, address, branch, work_start_time, work_end_time, balance`
- `branch` — filial **nomi** (mavjud bo'lishi kerak).
- `password` — berilmasa standart `shefmat123` qo'yiladi; berilsa hashlanadi.
- `role` — `1` Hodim, `2` Menejer, `3` Admin.
- Takroriy `username` bo'lsa yangilanadi (yangilari yaratiladi).

Bu ommaviy ravishda xodim qo'shishni osonlashtiradi — keyin ular shu login/parol bilan ilovaga kiradi.

> Kunlik davomat jurnali (`DailyAttendance`) uchun esa alohida rangli **Excel eksport** amali bor (pastga qarang).

## Admin panel orqali hodim qo'shish (register)

`/admin/accounts/user/add/` — admin yangi hodim qo'shadi va o'sha yerda **login + parol** belgilaydi. Hodim shu login/parol bilan ilovaga kiradi. Formada quyidagilar kiritiladi:
**ism, familiya, rasm (Face ID namunasi), tug'ilgan sana, yashash manzili, telefon, lavozim, filial, ish boshlanish/tugash vaqti.**

## Kunlik davomat holati (keldi / kech qoldi / kelmadi)

Har bir hodimning **ish boshlanish/tugash vaqti** bor (masalan 08:00–18:00). Hamma xodim aniq 08:00 da face ID dan o'ta olmasligi mumkin, shuning uchun **1 soatlik oyna (grace)** qo'yilgan (`.env` da sozlanadi).

**Kelish holati:**
- **Keldi** — ish boshlanishidan keyin **1 soat ichida** o'tdi (masalan 08:00–09:00).
- **Kech qoldi** — 1 soatdan keyin o'tdi (09:01 va undan keyin).
- **Kelmadi** — kun davomida umuman face ID dan o'tmadi.

**Ketish holati:**
- **O'z vaqtida ketdi** — ish tugashidan **1 soat oldin yoki keyin** (17:00 dan keyin).
- **Erta ketdi** — ish tugashidan 1 soatdan ko'proq oldin (17:00 dan oldin).
- **Ketmadi** — check-out qilmadi.

Oynani o'zgartirish: `.env` da `ATTENDANCE_LATE_GRACE_MINUTES` (kelish) va `ATTENDANCE_CHECKOUT_GRACE_MINUTES` (ketish), default `60`.

"Kelmadi" holatini yozish uchun har kuni ish oxirida quyidagi buyruq ishga tushiriladi (cron):
```bash
python manage.py mark_absentees            # bugun uchun
python manage.py mark_absentees --date 2026-06-29
```
Bu o'sha kuni hech qachon face ID dan o'tmagan hodimlarni jurnaliga "Kelmadi" qilib yozadi.

### Admin panelda ko'rish va Excel
`/admin/attendance/dailyattendance/` — kunlik holatlar (sana, hodim, holat rangli, kelgan/ketgan vaqt). Sana va holat bo'yicha filtr bor. Kerakli yozuvlarni belgilab, **"Tanlanganlarni Excel (.xlsx) ga eksport qilish"** amalini tanlab `.xlsx` faylga yuklab olinadi (holatga qarab rangli).

## Face ID — yuzni taqqoslash (OpenCV)

Yuz tekshiruvi **OpenCV** bilan ishlaydi (dlib/tensorflow shart emas):
- **YuNet** — rasmда yuzni topadi
- **SFace** — yuz embedding'ini olib, xodimning `reference_image` (namuna) rasmiga taqqoslaydi (kosinus o'xshashlik)

### Qanday ishlaydi (`/api/attendance/submit`)
1. Hodimning **reference_image** (namuna yuz rasmi) admin panelда qo'yilgan bo'lishi kerak.
2. Mobil yuborgan rasmда yuz topilmasa → `400` "Yuzingiz aniqlanmadi".
3. Yuz **mos kelsa** (kosinus ≥ chegara) → davomat **saqlanadi**, `match_percentage` qaytadi.
4. Yuz **mos kelmasa** → `403` "Yuz mos kelmadi", davomat **saqlanmaydi**.

### Modellar
ONNX modellari `models/face/` papkasida bo'lishi shart (git'да saqlanmaydi). Bir marta yuklab olish:
```bash
mkdir -p models/face && cd models/face
curl -sL -o face_detection_yunet_2023mar.onnx "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx"
curl -sL -o face_recognition_sface_2021dec.onnx "https://github.com/opencv/opencv_zoo/raw/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx"
```

### Sozlamalar (`.env`)
| O'zgaruvchi | Default | Tavsif |
|-------------|---------|--------|
| `FACE_RECOGNITION_ENABLED` | `true` | Yuz tekshiruvini yoqish/o'chirish |
| `FACE_MATCH_COSINE_THRESHOLD` | `0.363` | Mos kelish chegarasi (yuqori = qattiqroq) |
| `FACE_ALLOW_WITHOUT_REFERENCE` | `true` | Namuna rasmi yo'q hodimni qabul qilaverishmi |

> Modellar topilmasa yoki o'chirilgan bo'lsa — tizim avtomatik MVP rejimiga tushadi (rasmni saqlaydi, `match_percentage=null`).

## Tuzilma

```
config/            # settings, urls
apps/accounts/     # User, Branch, BalanceTransaction, login/logout, ruxsatlar
apps/attendance/   # Attendance + geofence (haversine)
apps/tasks/        # Task, TaskAssignment, send-task, complete
apps/notifications/# Notification
apps/dashboard/    # employee/admin dashboard, employees list
```
