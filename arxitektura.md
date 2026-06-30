# TaxiTop Bot — Arxitektura va Texnik Hujjat

## 1. Loyiha haqida umumiy ma'lumot

**TaxiTop** — to'lov tizimisiz, faqat haydovchi-yo'lovchi reyting va buyurtma boshqaruv tizimiga asoslangan Telegram bot. Asosiy maqsad: yo'lovchilar buyurtma berishi, haydovchilar buyurtmani qabul qilishi, sayohatdan so'ng o'zaro reyting va sharh qoldirishi.

**Texnologiyalar:**
- Python 3.11+
- aiogram 3.x (async, Router, FSM, middleware)
- SQLite (aiosqlite yoki SQLAlchemy async + aiosqlite)
- APScheduler (eslatmalar, statistikalar uchun)
- Redis (ixtiyoriy — FSM storage va keshlash uchun, productionda tavsiya etiladi)

---

## 2. Loyiha tuzilmasi (Project Structure)

```
taxitop_bot/
├── bot.py                      # Botni ishga tushiruvchi asosiy fayl
├── config.py                   # Sozlamalar (.env orqali)
├── requirements.txt
├── .env
│
├── database/
│   ├── __init__.py
│   ├── engine.py                # DB ulanish va sessiya
│   ├── models.py                # SQLAlchemy modellari (jadvallar)
│   └── crud/
│       ├── users.py
│       ├── drivers.py
│       ├── orders.py
│       ├── ratings.py
│       └── admin.py
│
├── handlers/
│   ├── __init__.py
│   ├── common/
│   │   ├── start.py             # /start, til tanlash, ro'yxatdan o'tish
│   │   └── help.py
│   ├── passenger/
│   │   ├── order.py              # Buyurtma yaratish
│   │   ├── order_status.py       # Buyurtma holatini kuzatish
│   │   ├── rate_driver.py        # Haydovchiga baho berish
│   │   └── history.py            # Sayohatlar tarixi
│   ├── driver/
│   │   ├── registration.py       # Haydovchi anketasi (mashina, raqam, litsenziya)
│   │   ├── status.py              # Online/Offline holat
│   │   ├── accept_order.py       # Buyurtmani qabul qilish/rad etish
│   │   ├── rate_passenger.py     # Yo'lovchiga baho berish
│   │   └── stats.py               # Statistika va reyting ko'rish
│   └── admin/
│       ├── moderation.py          # Haydovchilarni tasdiqlash/bloklash
│       ├── broadcast.py           # Ommaviy xabar yuborish
│       └── reports.py             # Hisobotlar
│
├── keyboards/
│   ├── reply.py
│   ├── inline.py
│   └── callback_data.py          # CallbackData factory klasslari
│
├── states/
│   ├── passenger_states.py        # FSM holatlari
│   ├── driver_states.py
│   └── order_states.py
│
├── middlewares/
│   ├── throttling.py               # Spam/flood himoyasi
│   ├── user_check.py               # Blok/ro'yxatdan o'tganlikni tekshirish
│   └── logging_mw.py
│
├── filters/
│   ├── role_filter.py               # Haydovchi/yo'lovchi/admin filtri
│   └── is_registered.py
│
├── services/
│   ├── geo.py                       # Manzil va masofa hisoblash (geopy/haversine)
│   ├── matching.py                  # Eng yaqin haydovchini topish algoritmi
│   ├── rating_engine.py             # O'rtacha reyting hisoblash, reyting darajalari
│   ├── notifications.py             # Foydalanuvchilarga xabar yuborish servisi
│   └── scheduler.py                 # APScheduler vazifalari
│
├── utils/
│   ├── logger.py
│   ├── validators.py                 # Telefon raqam, davlat raqami validatsiyasi
│   └── texts.py                      # Ko'p tilli matnlar (uz/ru/en)
│
└── locales/
    ├── uz.json
    ├── ru.json
    └── en.json
```

---

## 3. Ma'lumotlar bazasi (SQLite) — Jadvallar (ER Schema)

### 3.1 `users`
| Maydon | Tur | Izoh |
|---|---|---|
| id | INTEGER PK | |
| telegram_id | BIGINT UNIQUE | |
| full_name | TEXT | |
| phone | TEXT | |
| role | TEXT | passenger / driver / admin |
| language | TEXT | uz/ru/en |
| is_blocked | BOOLEAN | |
| created_at | DATETIME | |

### 3.2 `drivers`
| Maydon | Tur | Izoh |
|---|---|---|
| id | INTEGER PK | |
| user_id | FK → users.id | |
| car_model | TEXT | |
| car_number | TEXT | |
| car_color | TEXT | |
| license_photo | TEXT | file_id |
| is_verified | BOOLEAN | admin tasdig'i |
| is_online | BOOLEAN | |
| current_lat | FLOAT | |
| current_lon | FLOAT | |
| avg_rating | FLOAT | default 5.0 |
| total_trips | INTEGER | |

### 3.3 `orders`
| Maydon | Tur | Izoh |
|---|---|---|
| id | INTEGER PK | |
| passenger_id | FK → users.id | |
| driver_id | FK → drivers.id (nullable) | |
| from_address | TEXT | |
| to_address | TEXT | |
| from_lat/lon | FLOAT | |
| to_lat/lon | FLOAT | |
| status | TEXT | pending/accepted/in_progress/completed/cancelled |
| created_at | DATETIME | |
| completed_at | DATETIME | |

### 3.4 `ratings`
| Maydon | Tur | Izoh |
|---|---|---|
| id | INTEGER PK | |
| order_id | FK → orders.id | |
| from_user_id | FK → users.id | baho beruvchi |
| to_user_id | FK → users.id | baho olinuvchi |
| score | INTEGER | 1-5 |
| comment | TEXT (nullable) | |
| created_at | DATETIME | |

### 3.5 `complaints` (shikoyatlar)
| Maydon | Tur | Izoh |
|---|---|---|
| id | INTEGER PK | |
| order_id | FK | |
| from_user_id | FK | |
| reason | TEXT | |
| status | TEXT | open/resolved |

### 3.6 `favorites` (sevimli haydovchilar — yo'lovchi tomonidan)
### 3.7 `blacklist` (qora ro'yxat)
### 3.8 `bonus_points` (faollik uchun bonus ball tizimi — ixtiyoriy)

---

## 4. Asosiy funksiyalar ro'yxati (20+)

### 👤 Umumiy / Ro'yxatdan o'tish
1. `/start` — til tanlash va rol tanlash (yo'lovchi/haydovchi)
2. Telefon raqamni tasdiqlash (contact share)
3. Profilni to'ldirish va tahrirlash
4. Ko'p tillilik (uz/ru/en)

### 🧍 Yo'lovchi funksiyalari
5. Yangi buyurtma yaratish (manzil — qo'lda yoki lokatsiya orqali)
6. Eng yaqin onlayn haydovchilarni avtomatik topish (geolokatsiya algoritmi)
7. Buyurtma holatini real vaqtda kuzatish (qabul qilindi / yo'lda / yakunlandi)
8. Sayohat tugagach haydovchiga 1-5 yulduz + izoh bilan baho berish
9. Sayohatlar tarixini ko'rish
10. Sevimli haydovchilar ro'yxati (keyingi safar tanlash uchun)
11. Haydovchidan shikoyat qilish funksiyasi
12. Buyurtmani bekor qilish

### 🚗 Haydovchi funksiyalari
13. Haydovchi sifatida ro'yxatdan o'tish (mashina rusumi, raqami, guvohnoma rasmi)
14. Admin tomonidan tasdiqlanishni kutish (verifikatsiya)
15. Online/Offline holatni almashtirish
16. Kiruvchi buyurtmalarni qabul qilish yoki rad etish
17. Yo'lovchiga baho berish (ikki tomonlama reyting tizimi)
18. Shaxsiy statistika: o'rtacha reyting, jami safarlar, so'nggi sharhlar
19. Reyting darajasi (badge): 🥉 Yangi → 🥈 Ishonchli → 🥇 Top haydovchi (reyting va safarlar soniga qarab)
20. Eng past baholangan sharhlarni ko'rish (o'zini yaxshilash uchun)

### 🛠 Admin panel funksiyalari
21. Haydovchilarni tasdiqlash / rad etish
22. Foydalanuvchini bloklash / blokdan chiqarish
23. Barcha foydalanuvchilarga ommaviy xabar yuborish (broadcast)
24. Shikoyatlarni ko'rib chiqish va hal qilish
25. Statistik hisobot (kunlik/haftalik faol foydalanuvchilar, buyurtmalar soni)
26. Eng past reytingli haydovchilarni avtomatik ogohlantirish/bloklash tizimi

### ⚙️ Qo'shimcha (tavsiya etiladigan) funksiyalar
27. Inline qidiruv orqali manzil tanlash (Google Maps/Yandex geocoding API bilan integratsiya — ixtiyoriy)
28. Flood/spam himoyasi (throttling middleware)
29. Push-eslatmalar (uzoq vaqt javob bermagan buyurtmalarni avtomatik bekor qilish — APScheduler)
30. Reyting manipulyatsiyasidan himoya (bir order uchun faqat bitta baho, IP/hisob cheklovlari)

---

## 5. Reyting algoritmi (Rating Engine)

```python
new_avg = ((old_avg * total_ratings) + new_score) / (total_ratings + 1)
```

- Har bir `order` yakunlangach ikkala tomon ham bir-biriga baho beradi.
- Reyting faqat **yakunlangan** (`completed`) buyurtmalar uchun beriladi.
- Bir foydalanuvchi bitta order uchun faqat bir marta baho bera oladi (`UNIQUE(order_id, from_user_id)`).
- Haydovchining `avg_rating` qiymati 3.0 dan pastga tushsa — admin panelga avtomatik signal yuboriladi (moderatsiya uchun).

---

## 6. Haydovchi-yo'lovchi moslashtirish (Matching Service)

- Yo'lovchi buyurtma joylaganda, `services/matching.py` orqali:
  1. `is_online=True` va `is_verified=True` bo'lgan haydovchilar tanlanadi.
  2. Haversine formulasi orqali eng yaqin 5 ta haydovchi aniqlanadi.
  3. Ularga ketma-ket (yoki parallel) inline tugmali xabar yuboriladi: ✅ Qabul qilish / ❌ Rad etish.
  4. Birinchi qabul qilgan haydovchiga order biriktiriladi, qolganlariga "band qilindi" xabari ketadi.

---

## 7. FSM (Holatlar) misoli

```python
class OrderStates(StatesGroup):
    waiting_from_address = State()
    waiting_to_address = State()
    confirming_order = State()

class DriverRegistration(StatesGroup):
    car_model = State()
    car_number = State()
    license_photo = State()
```

---

## 8. Middleware va xavfsizlik

- **ThrottlingMiddleware** — flood/spam oldini olish (Redis yoki memory storage asosida)
- **UserCheckMiddleware** — bloklangan foydalanuvchilarni filtrlash
- **RoleFilter** — handlerlarni faqat tegishli rol (admin/driver/passenger) uchun ochish
- **Logging** — barcha xatoliklar va muhim hodisalar fayl/DB ga yoziladi

---

## 9. Texnologik stack xulosasi

| Qatlam | Texnologiya |
|---|---|
| Bot framework | aiogram 3.x |
| Baza | SQLite + SQLAlchemy (async) / aiosqlite |
| FSM storage | MemoryStorage (dev) / RedisStorage (production) |
| Rejalashtiruvchi | APScheduler |
| Geolokatsiya | Haversine formula / geopy |
| Loglash | loguru / logging |
| Konfiguratsiya | pydantic-settings + .env |
| Deploy | Docker + systemd / VPS (polling yoki webhook) |

---

## 10. Keyingi qadamlar (Roadmap)

1. MVP: ro'yxatdan o'tish, buyurtma berish, qabul qilish, reyting (1-2 hafta)
2. Admin panel va moderatsiya (1 hafta)
3. Geolokatsiya asosida moslashtirish algoritmi (3-5 kun)
4. Ko'p tillilik va UX yaxshilash (3 kun)
5. Test, xatoliklarni bartaraf etish, productionga chiqarish (1 hafta)

---

*Ushbu hujjat TaxiTop loyihasining to'liq arxitekturasini tavsiflaydi va keyingi bosqichda kod yozish (models.py, handlers, va h.k.) uchun asos bo'lib xizmat qiladi.*