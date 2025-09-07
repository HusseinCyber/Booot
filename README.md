# Quotex Binary Options Signals (Demo) — Railway Deploy

> تعليمية فقط: هذه الإشارات تعتمد على RSI + EMA + MACD على رمز (افتراضيًا: EURUSDT) عبر بيانات Binance العامة.
> ليست مرتبطة مباشرةً بمنصة Quotex، لكنها تصلح نموذج أولي لواجهة إشارات ويب.

## الملفات
- `app.py` — تطبيق Flask يعرض صفحة إشارات `/` وواجهة JSON على `/api/signal`.
- `requirements.txt` — المتطلبات.
- `Procfile` — أمر التشغيل للإنتاج باستخدام `gunicorn`.

## تشغيل محليًا
```bash
pip install -r requirements.txt
export PORT=8080  # في ويندوز: set PORT=8080
python app.py
```

## النشر على Railway (خطوات مختصرة)
1) ارفع هذا المجلد على GitHub داخل مستودع جديد (Public أو Private).
2) ادخل Railway → New Project → Deploy from GitHub → اختر المستودع.
3) بعد إنشاء الخدمة:
   - افتح **Variables** وأضف اختياريًا:
     - `SYMBOL` (مثل `EURUSDT`)
     - `INTERVAL` (مثل `1m`)
   - افتح **Settings → Start Command** واكتب:
     ```
     gunicorn app:app --bind 0.0.0.0:$PORT --workers 1
     ```
   - اضغط **Deploy**.
4) افتح الرابط العام للخدمة وسترى صفحة الإشارات.
5) واجهة JSON متاحة على: `/api/signal`.

> ملاحظة: حدّث الصفحة كل 15 ثانية تلقائيًا. لتقليل الاستهلاك يمكنك زيادة فترة التحديث.