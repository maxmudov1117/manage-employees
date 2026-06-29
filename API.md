# Shefmat Davomat API — Endpointlar va Javoblar

Base URL (lokal WiFi): `http://192.168.1.7:8000`

**Umumiy format**
- Muvaffaqiyat: `{ "status": "success", "message"?: "...", "data": {...} }`
- Xato: `{ "status": "error", "message": "...", "errors"?: {...} }`

**Avtorizatsiya:** himoyalangan endpointlarga header qo'shiladi:
`Authorization: Bearer <token>`

Rollar: `1` = Hodim, `2` = Menejer, `3` = Admin.

---

## 1. POST `/api/auth/login` — Tizimga kirish
**Ruxsat:** ochiq (token shart emas)

**Request:**
```json
{ "username": "lazizbek", "password": "12345" }
```
> `username` o'rniga email yoki telefon ham bo'lishi mumkin.

**Response 200:**
```json
{
  "status": "success",
  "data": {
    "token": "eyJhbGciOiJIUzI1NiIs...",
    "refresh": "eyJhbGciOiJIUzI1NiIs...",
    "user": {
      "id": 9,
      "first_name": "Lazizbek",
      "last_name": "Tojiboyev",
      "role": 1,
      "position": "Himoyachi",
      "branch_id": 1
    }
  }
}
```
**Xatolar:**
- `401` — `{ "status": "error", "message": "Login yoki parol noto'g'ri" }`
- `403` — `{ "status": "error", "message": "Hisob bloklangan" }`
- `400` — maydon bo'sh: `{ "status": "error", "message": "Yuborilgan ma'lumotlarda xatolik bor", "errors": { "username": ["Ushbu maydon to'ldirilishi shart."] } }`

---

## 2. POST `/api/auth/logout` — Tizimdan chiqish
**Ruxsat:** Auth

**Response 200:**
```json
{ "status": "success", "message": "Tizimdan chiqildi", "data": {} }
```

---

## 3. POST `/api/auth/change-password` — Parolni yangilash
**Ruxsat:** Auth. Eski parol so'ralmaydi.

**Request (o'z parolini):**
```json
{ "new_password": "yangi123" }
```
**Request (admin/menejer boshqa hodimni tiklaydi):**
```json
{ "new_password": "yangi123", "user_id": 9 }
```

**Response 200:**
```json
{ "status": "success", "message": "Parol yangilandi", "data": {} }
```
**Xatolar:**
- `403` — oddiy hodim boshqaning parolini o'zgartirsa: `{ "status": "error", "message": "Boshqa hodim parolini o'zgartirishga ruxsat yo'q" }`
- `404` — `{ "status": "error", "message": "Hodim topilmadi" }`

---

## 4. POST `/api/attendance/submit` — Davomat (Face ID + GPS)
**Ruxsat:** Auth · **Content-Type:** `multipart/form-data`

**Form-data:**
| Maydon | Turi | Majburiy | Izoh |
|--------|------|----------|------|
| `image` | fayl | ✅ | Yuz rasmi (JPG/PNG) |
| `latitude` | number | ✅ | Kenglik |
| `longitude` | number | ✅ | Uzunlik |
| `accuracy` | number | — | GPS aniqligi (m) |
| `is_mock_location` | bool | — | Soxta GPS |
| `device_id` | string | — | Qurilma ID |
| `type` | string | ✅ | `check-in` yoki `check-out` |

**Response 200 (yuz mos keldi):** `message` holatga qarab o'zgaradi.
```json
{
  "status": "success",
  "message": "Vaqtida keldingiz (08:30). Xayrli ish!",
  "data": {
    "id": 11,
    "type": "check-in",
    "status": "present",
    "daily_status": "present",
    "checkout_status": "none",
    "match_percentage": 100.0,
    "within_geofence": true,
    "distance_m": 2.27,
    "is_mock_location": false,
    "time_logged": "2026-06-29T08:00:56Z"
  }
}
```

**Holatga qarab `message` (1 soatlik oyna asosida):**
| Holat | `status` | `message` |
|-------|----------|-----------|
| Vaqtida keldi (check-in) | `present` | `Vaqtida keldingiz (08:30). Xayrli ish!` |
| Kech qoldi (check-in) | `late` | `Kech qoldingiz. Soat 09:30 da keldingiz.` |
| O'z vaqtida ketdi (check-out) | `on_time` | `Ish kuningiz yakunlandi (18:10). Xayrli kun!` |
| Erta ketdi (check-out) | `early` | `Belgilangan vaqtdan erta ketyapsiz (16:00).` |
| Hudud tashqarisida (har qanday) | — | yuqoridagi xabar + ` Diqqat: belgilangan hududdan tashqaridasiz.` |
**Xatolar:**
- `403` — yuz mos kelmadi (saqlanmaydi):
```json
{
  "status": "error",
  "message": "Yuz mos kelmadi. Bu hodimning rasmi emas.",
  "errors": { "match_percentage": 40.0, "similarity": 0.2904 }
}
```
- `400` — rasmда yuz topilmadi: `{ "status": "error", "message": "Rasmdan yuzingiz aniqlanmadi. Yorug' joyda qaytadan urinib ko'ring." }`
- `400` — namuna rasm yo'q (agar talab qilinsa): `{ "status": "error", "message": "Sizda yuz namunasi yo'q. Admin yuz rasmingizni qo'shishi kerak." }`

> Eslatma: `match_percentage` faqat hodimda reference (namuna) rasm bo'lsa hisoblanadi, aks holda `null`.

---

## 5. GET `/api/employee/dashboard` — Hodim asosiy sahifasi
**Ruxsat:** Auth

**Response 200:**
```json
{
  "status": "success",
  "data": {
    "balance": 3000.0,
    "daily_activity_percent": 100,
    "tasks": [
      {
        "id": 3,
        "title": "Test vazifa",
        "subtitle": "",
        "report_time_type": "1 soatlik hisobot",
        "end_time": "15:00"
      }
    ],
    "history": [
      { "title": "Vazifa bajarildi: Test vazifa", "amount": "+ 3000" }
    ]
  }
}
```
- `tasks` — bajarilmagan (pending) vazifalar.
- `history` — balans tarixi (oxirgi 50 ta).

---

## 6. GET `/api/admin/dashboard-stats` — Admin statistikasi
**Ruxsat:** Admin / Menejer

**Response 200:**
```json
{
  "status": "success",
  "data": {
    "attendance": { "present": 3, "absent": 4, "late": 3 },
    "departments_activity": { "Markaziy do'kon": 50 }
  }
}
```
- `present` — kelganlar (kech qolganlar ham shu yerда), `absent` — kelmaganlar, `late` — kech qolganlar.
- `departments_activity` — filial nomi → kelganlar foizi.

**Xato:** `403` — hodim kirsa: `{ "status": "error", "message": "Bu amal uchun ruxsatingiz yo'q." }`

---

## 7. GET `/api/admin/employees?search=...` — Xodimlar ro'yxati
**Ruxsat:** Admin / Menejer · `search` ixtiyoriy (ism/familiya/login/lavozim/telefon)

**Response 200:**
```json
{
  "status": "success",
  "data": [
    {
      "id": 9,
      "name": "Lazizbek Tojiboyev",
      "position": "Himoyachi",
      "status": "online",
      "last_seen_time": "13:31",
      "last_location": { "lat": 41.2995, "lng": 69.2401 }
    }
  ]
}
```
- `status` — `online` (oxirgi 5 daqiqada faol) yoki `offline`.
- `last_location` — joylashuv bo'lmasa `null`.

---

## 8. GET `/api/notifications` — Bildirishnomalar
**Ruxsat:** Auth

**Response 200:**
```json
{
  "status": "success",
  "data": {
    "unread_count": 1,
    "items": [
      {
        "id": 1,
        "title": "Yangi vazifa: Test vazifa",
        "message": "tekshiruv",
        "type": "task",
        "is_read": false,
        "created_at": "2026-06-29T08:00:00Z"
      }
    ]
  }
}
```
- `type` — `info` | `task` | `attendance` | `warning`.

---

## 9. POST `/api/notifications/<id>/read` — O'qilgan deb belgilash
**Ruxsat:** Auth

**Response 200:**
```json
{ "status": "success", "message": "O'qilgan deb belgilandi", "data": {} }
```

---

## 10. POST `/api/admin/send-task` — Vazifa yuborish
**Ruxsat:** Admin / Menejer

**Request:**
```json
{
  "employee_ids": [9, 10],
  "title": "Yangi tovarlarni joylash",
  "description": "2-qavat vitrinalari",
  "subtitle": "",
  "report_time_type": "1 soatlik hisobot",
  "deadline": "2026-06-29T18:00:00Z",
  "reward_amount": 3000
}
```
> `employee_ids` bo'sh `[]` bo'lsa — barcha hodimlarga yuboriladi.

**Response 201:**
```json
{
  "status": "success",
  "message": "Vazifa 2 ta hodimga yuborildi",
  "data": { "task_id": 3, "assigned_count": 2 }
}
```
**Xato:** `400` — hodim topilmadi: `{ "status": "error", "message": "Vazifa yuborish uchun hodim topilmadi" }`

---

## 11. POST `/api/tasks/<id>/complete` — Vazifani bajardim
**Ruxsat:** Auth (vazifa biriktirilgan hodim)

**Response 200 (mukofotli):**
```json
{
  "status": "success",
  "message": "Vazifa bajarildi! Balansingizga +5000 so'm qo'shildi.",
  "data": { "reward": 5000.0, "balance": 8000.0 }
}
```
**Response 200 (mukofotsiz):** `message`: `"Vazifa bajarildi deb belgilandi."`, `data.reward = 0`.
> Vazifa mukofoti (`reward_amount`) hodim balansiga qo'shiladi va tarixга yoziladi.

**Xatolar:**
- `404` — `{ "status": "error", "message": "Vazifa topilmadi" }`
- `400` — `{ "status": "error", "message": "Vazifa allaqachon bajarilgan" }`

---

## Umumiy avtorizatsiya xatolari (barcha himoyalangan endpointlar)
- `401` — token yo'q/eskirgan: `{ "status": "error", "message": "Authentication credentials were not provided." }`
- `403` — rol yetarli emas: `{ "status": "error", "message": "Bu amal uchun ruxsatingiz yo'q." }`
