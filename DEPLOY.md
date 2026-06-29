# Shefmat — VPS serverga o'rnatish (Ubuntu/Linux)

Server: SSH `root@<SERVER_IP>` port 22. Loyiha `/opt/shefmat` ga o'rnatiladi.

> ⚠️ Avval server parolini o'zgartiring: `passwd`. Imkon bo'lsa SSH kalit o'rnating.

---

## 1. Serverga ulanish
```bash
ssh root@<SERVER_IP>
```

## 2. Tizim paketlari
```bash
apt update && apt upgrade -y
apt install -y python3 python3-venv python3-pip git nginx
# OpenCV headless uchun odatda hech narsa kerak emas; agar libGL xatosi chiqsa:
# apt install -y libgl1 libglib2.0-0
```

## 3. Kodni olib kelish
```bash
cd /opt
git clone https://github.com/FOYDALANUVCHI/shefmat-backend.git shefmat
cd /opt/shefmat
```
> Yoki lokaldan: `scp -r ./shefmat root@<SERVER_IP>:/opt/shefmat`

## 4. Virtual muhit + kutubxonalar
```bash
cd /opt/shefmat
python3 -m venv venv
source venv/bin/activate
pip install -r requirements-prod.txt     # opencv HEADLESS + gunicorn
```

## 5. Face ID modellarini yuklash (git'da yo'q)
```bash
mkdir -p /opt/shefmat/models/face && cd /opt/shefmat/models/face
curl -sL -o face_detection_yunet_2023mar.onnx "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx"
curl -sL -o face_recognition_sface_2021dec.onnx "https://github.com/opencv/opencv_zoo/raw/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx"
cd /opt/shefmat
```

## 6. .env yaratish
```bash
cat > /opt/shefmat/.env <<'EOF'
DJANGO_SECRET_KEY=BU_YERGA_UZUN_TASODIFIY_KALIT
DJANGO_DEBUG=false
DJANGO_ALLOWED_HOSTS=<SERVER_IP>,sizning-domen.uz
DJANGO_CORS_ORIGINS=
FACE_RECOGNITION_ENABLED=true
FACE_MATCH_COSINE_THRESHOLD=0.363
ATTENDANCE_LATE_GRACE_MINUTES=60
ATTENDANCE_CHECKOUT_GRACE_MINUTES=60
EOF
```
Kalit yaratish:
```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

## 7. Baza, static, demo
```bash
source venv/bin/activate
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py createsuperuser      # admin yaratish
# yoki demo: python manage.py seed_demo
```

## 8. Ruxsatlar
```bash
chown -R www-data:www-data /opt/shefmat
```

## 9. Gunicorn (systemd) — doimiy ishlashi uchun
```bash
cp /opt/shefmat/deploy/shefmat.service /etc/systemd/system/shefmat.service
systemctl daemon-reload
systemctl enable --now shefmat
systemctl status shefmat        # ishlayotganini tekshirish
```

## 10. Nginx
```bash
cp /opt/shefmat/deploy/nginx.conf /etc/nginx/sites-available/shefmat
# server_name ni tahrirlang (IP yoki domen)
nano /etc/nginx/sites-available/shefmat
ln -s /etc/nginx/sites-available/shefmat /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl restart nginx
```

Endi ochiladi: `http://<SERVER_IP>/admin/`, `http://<SERVER_IP>/swagger/`, API base: `http://<SERVER_IP>/api/`

## 11. HTTPS (mobil uchun tavsiya etiladi)
Domen bo'lsa:
```bash
apt install -y certbot python3-certbot-nginx
certbot --nginx -d sizning-domen.uz
```
> Android/iOS shifrlangan (`https://`) ulanishni afzal ko'radi. Domensiz `http://IP` bilan ham ishlaydi, lekin Androidда `usesCleartextTraffic=true` kerak.

## 12. "Kelmadi" cron (har kuni ish oxiri)
```bash
crontab -e
# qo'shing (har kuni 23:00):
0 23 * * * cd /opt/shefmat && /opt/shefmat/venv/bin/python manage.py mark_absentees
```

---

## Yangilanish (keyin kod o'zgarsa)
```bash
cd /opt/shefmat && git pull
source venv/bin/activate
pip install -r requirements-prod.txt
python manage.py migrate
python manage.py collectstatic --noinput
systemctl restart shefmat
```

## Loglarni ko'rish
```bash
journalctl -u shefmat -f        # gunicorn loglari
tail -f /var/log/nginx/error.log
```
