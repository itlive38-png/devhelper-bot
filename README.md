# 🤖 DevHelper — dasturlash va telefon narxlari bo'yicha Telegram bot

Bot Python va **aiogram 3** kutubxonasida yozilgan. Barcha ma'lumotlar SQLite bazasida saqlanadi va ularni **kodga tegmasdan, bot ichidagi admin paneldan** boshqarasiz.

---

## ✨ Imkoniyatlar

### Foydalanuvchilar uchun
| Bo'lim | Nima qiladi |
|---|---|
| 📚 **Dasturlash tillari** | 14 ta til: Python, JavaScript, TypeScript, Java, C#, C++, Go, PHP, Kotlin, Swift, Rust, Dart/Flutter, SQL, HTML/CSS. Har bir til uchun 5 ta bo'lim bor: til haqida, nima qila oladi, kod misollari, yo'l xaritasi, manbalar. Qo'shimcha ravishda maslahatlar va testlar |
| 🤖 **AI yordamchi** | Google Gemini yoki Claude orqali dasturlash bo'yicha savol-javob. Bot suhbatni eslab qoladi va kunlik limit qo'yilgan |
| 📱 **Telefon narxi** | Brend → model → xotira → holat → batareya → komplekt → ta'mir. Natijada so'm va dollarda taxminiy narx oralig'i chiqadi |
| 📝 **Test** | Telegram'ning quiz so'rovnomalari, ball to'plash va reyting |
| 💡 **Kunning maslahati** | Har kuni yangi maslahat |
| 🔍 **Qidiruv** | Barcha materiallar ichidan qidirish |
| 🏆 **Reyting** | Test bo'yicha eng yaxshi 10 talik |

### Admin panel (`/admin`)
- 📊 **Statistika:** foydalanuvchilar, faollik, AI savollari, eng ko'p ko'rilgan tillar va telefonlar
- 📢 **Xabar yuborish:** barcha foydalanuvchilarga matn, rasm, video yoki fayl yuborish
- 📚 **Tillar:** til qo'shish, o'chirish, yashirish, tartibini o'zgartirish; bo'limlarni tahrirlash; maslahat va test savollari qo'shish
- 📱 **Telefonlar:** Excel orqali import/eksport, qo'lda qo'shish, narxni tahrirlash, koeffitsiyentlar
- 📝 **Narx xabarlari:** foydalanuvchilar yuborgan haqiqiy sotuv narxlarini tasdiqlash yoki rad etish
- 👤 **Foydalanuvchilar:** bloklash, premium berish (AI limiti ko'proq), admin tayinlash
- ⚙️ **Sozlamalar:** AI'ni yoqish/o'chirish, AI limitlari, dollar kursi (cbu.uz dan avtomatik olinadi), narx oralig'i, majburiy kanal obunasi

---

## 🚀 O'rnatish (5 qadam)

### 1. Bot yaratish
1. Telegram'da **@BotFather** ga kiring va `/newbot` buyrug'ini yuboring.
2. Bot nomi va username kiriting. Sizga **token** beriladi.
3. **@userinfobot** ga yozib, o'z Telegram **ID** raqamingizni bilib oling.

### 2. AI kaliti (ixtiyoriy)
**Google Gemini (tavsiya, bepul tarifi bor):**
1. https://aistudio.google.com/apikey sahifasiga Google hisobingiz bilan kiring.
2. **Create API key** tugmasini bosing va kalitni nusxalang.
3. Uni `GEMINI_API_KEY` ga yozing.

**Qo'shimcha bepul zaxiralar (karta kerak emas):**
- **Groq:** https://console.groq.com/keys → kalitni `GROQ_API_KEY` ga yozing
- **OpenRouter:** https://openrouter.ai/settings/keys → kalitni `OPENROUTER_API_KEY` ga yozing

Bir nechta kalit berilsa, bot ularni navbat bilan ishlatadi: Gemini → Groq → OpenRouter → Claude. Bittasi band bo'lsa yoki limiti tugasa, avtomatik keyingisiga o'tadi.

**Yoki Anthropic Claude:** https://platform.claude.com/settings/keys dan kalit oling (balans to'ldirish kerak) va `ANTHROPIC_API_KEY` ga yozing.

> Kalit bermasangiz ham bot ishlaydi, faqat AI bo'limi o'chiq turadi. Ikkala kalit ham bo'lsa, standart bo'yicha Gemini ishlatiladi (`AI_PROVIDER` bilan o'zgartiriladi).

### 3. Sozlash
```bash
cp .env.example .env
```
`.env` faylini oching va kamida quyidagilarni to'ldiring:
```
BOT_TOKEN=BotFather bergan token
ADMIN_IDS=sizning ID raqamingiz
GEMINI_API_KEY=AIza...            # ixtiyoriy (yoki ANTHROPIC_API_KEY)
```

### 4. Ishga tushirish
Python 3.11 yoki undan yangi versiya kerak.
```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
python bot.py
```
Birinchi ishga tushishda baza avtomatik yaratiladi va tillar, maslahatlar, testlar hamda **namunaviy** telefon narxlari bilan to'ldiriladi.

### 5. Telefon narxlarini yangilash ⚠️
Bazadagi telefon narxlari **faqat namuna**. Ular botning ishlashini ko'rsatish uchun qo'yilgan. Botni odamlarga ochishdan oldin:
1. Botda `/admin` → 📱 Telefonlar → **📥 Excel yuklab olish** ni bosing.
2. Narx ustuniga O'zbekiston bozoridagi (OLX, do'konlar, Telegram kanallar) **ishlatilgan, ideal holatdagi** o'rtacha narxlarni so'mda yozing.
3. **📤 Excel yuklash** orqali faylni qaytarib yuboring.

Yangi model chiqqanda Excel'ga yangi qator qo'shsangiz kifoya. Bot uni o'zi qo'shadi.

---

## 🧮 Narx qanday hisoblanadi

```
Yakuniy narx = Bazaviy narx × Holat × Batareya × Komplekt × Ta'mir
```

| Omil | Standart koeffitsiyent |
|---|---|
| Yangi / Ideal / Yaxshi / O'rtacha / Yomon | 1.25 / 1.00 / 0.90 / 0.75 / 0.55 |
| Batareya: yaxshi / o'rtacha / yomon | 1.00 / 0.96 / 0.90 |
| Quti bor / yo'q | 1.00 / 0.95 |
| Ta'mirlanmagan / ta'mirlangan | 1.00 / 0.85 |

- Barcha koeffitsiyentlarni admin paneldan o'zgartirasiz: 📱 Telefonlar → 🧮 Koeffitsiyentlar.
- Natija ±6% oraliq bilan ko'rsatiladi. Oraliqni sozlamalardan o'zgartirish mumkin.
- Foydalanuvchilar **«📝 Haqiqiy narxni ulashish»** orqali qanchaga sotganini yuborishi mumkin. Siz tasdiqlagan xabarlar (bitta model uchun kamida 3 ta, oxirgi 60 kun ichida) narxni aniqlashtirishda hisobga olinadi. G'ayrioddiy narxlar avtomatik chiqarib tashlanadi.

---

## ✏️ Kontentni boshqarish

**Til bo'limini tahrirlash:** `/admin` → 📚 Tillar → tilni tanlang → ✏️ bo'lim. Bot joriy matnni yuboradi. Siz yangi matnni Telegram'ning oddiy formatlashi bilan yozasiz: qalin, kursiv, `monospace`, havola. Kod blokini ``` bilan yozasiz. Saqlashdan oldin bot natija qanday ko'rinishini ko'rsatadi.

**Test savoli qo'shish formati:**
```
Python'da qaysi tip o'zgarmas?
+ tuple
- list
- dict
- set
? tuple yaratilgandan keyin o'zgarmaydi
```

**Telefonni qo'lda qo'shish formati** (bir xabarda bir nechta qator yozish mumkin):
```
Apple | iPhone 16 Pro | 2024 | 256GB | 11 500 000
Samsung | Galaxy S25 | 2025 | 8/256GB | 7.6 mln
```

---

## ☁️ Serverga joylash

Kompyuteringiz o'chsa, bot ham to'xtaydi. Bot 24/7 ishlashi uchun uni serverga joylash kerak.

### Variant A — VPS (tavsiya etiladi, oyiga ~$4–6)
```bash
# serverda
git clone <sizning repo> devbot && cd devbot
python3 -m venv venv && venv/bin/pip install -r requirements.txt
nano .env                                   # sozlamalarni yozing
sudo cp devbot.service /etc/systemd/system/
sudo systemctl enable --now devbot
journalctl -u devbot -f                     # loglarni ko'rish
```

### Variant B — Docker
```bash
docker compose up -d --build
docker compose logs -f
```
Baza `./data` papkasida saqlanadi va konteyner qayta yaratilganda ham o'chmaydi.

### Variant C — Railway.app
1. Railway'da yangi loyiha yarating va shu GitHub repozitoriyini ulang. Bot `Dockerfile` va `railway.json` asosida avtomatik quriladi.
2. Xizmatga **Volume** ulang. Mount path `/data` bo'lsin.
3. **Variables** bo'limida `BOT_TOKEN`, `ADMIN_IDS`, `GEMINI_API_KEY` ni yozing va `DB_PATH=/data/bot.db` qo'shing.

Railway serveri uxlamaydi, shuning uchun bot polling rejimida ishlaydi.

### Variant D — Render.com
Render'da **Background Worker** xizmati yarating va start buyrug'iga `python bot.py` yozing. Muhim: SQLite bazasi saqlanib qolishi uchun xizmatga **Persistent Disk** ulang (bu pullik rejalarda bor) va `DB_PATH=/var/data/bot.db` qilib belgilang. Disk ulanmasa, har deploy'da baza o'chib ketadi.

---

## 🔒 Xavfsizlik
- `.env` faylni hech kimga bermang va GitHub'ga yuklamang (`.gitignore` da yozilgan).
- AI limitlari balansingizni himoya qiladi: oddiy foydalanuvchi uchun kuniga 20 ta, premium uchun 100 ta savol. Limitni sozlamalardan o'zgartirasiz.
- Anthropic konsolida oylik xarajat chegarasini (spend limit) ham qo'yib qo'ying.
- AI xizmatida xato bo'lsa (kalit noto'g'ri yoki balans tugagan), bot adminga avtomatik xabar yuboradi.
- Spamdan himoya bor: juda tez yuborilgan xabarlar e'tiborsiz qoldiriladi.

---

## 🗂 Loyiha tuzilmasi
```
bot.py                  ishga tushirish nuqtasi
app/
├── config.py           .env sozlamalari
├── states.py           ko'p qadamli jarayonlar holatlari
├── database/           SQLite sxemasi va repozitoriylar
├── services/           AI, narx hisoblash, valyuta kursi, Excel
├── handlers/           foydalanuvchi bo'limlari
│   └── admin/          admin panel
├── keyboards/          tugmalar
├── middlewares/        ro'yxatga olish, bloklash, spam, obuna
├── utils/              matn va formatlash yordamchilari
└── data/               boshlang'ich ma'lumotlar (tillar, telefonlar)
tests/                  avtomatik testlar (pytest tests/)
```

## 🛣 Keyingi bosqich g'oyalari
- 💳 Premium obunani Click/Payme yoki Telegram Stars orqali sotish
- ⚖️ Ikki telefonni solishtirish
- 🔔 Narx kuzatuvi: "narx tushsa xabar ber"
- 🌐 Rus va ingliz tillari
- 🗄 Katta yuklama uchun PostgreSQL va Redis (FSM storage)
