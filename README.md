# Toshkent Kunlik Ma'lumot

O'zbekistondagi foydalanuvchilar uchun kundalik ma'lumotlarni beradigan Telegram bot.

## Imkoniyatlar

- 🕌 Namoz vaqtlari
- 💵 Valyuta kurslari
- 🌤 Ob-havo va 3 kunlik prognoz
- 🌫 Havo sifati (AQI) va tavsiyalar
- 🧲 Magnit bo'ronlar prognozi
- ⏰ Tanlangan vaqtda avtomatik kundalik xabarlar

## Texnologiyalar

Python, python-telegram-bot, aiohttp, BeautifulSoup, PostgreSQL (Supabase), Render.

## Lokal ishga tushirish

```bash
git clone https://github.com/farrux-web/Toshkent_Kunlik_Malumot.git
cd Toshkent_Kunlik_Malumot
pip install -r requirements.txt
```

Loyiha papkasida `.env` faylini yarating:

```env
BOT_TOKEN=BotFather_bergan_token
ADMIN_CHAT_ID=Telegram_chat_ID
```

Botni ishga tushiring:

```bash
python bot.py
```

Lokal kompyuterda bot polling, Render'da esa webhook rejimida ishlaydi.

## Muhit o'zgaruvchilari

| Nomi | Vazifasi |
|---|---|
| `BOT_TOKEN` | Bot tokeni (majburiy) |
| `ADMIN_CHAT_ID` | Admin chat ID raqami |
| `IQAIR_API_KEY` | IQAir API kaliti (ixtiyoriy) |
| `NOTIFICATION_DATABASE_URL` | Xabar sozlamalari saqlanadigan PostgreSQL manzili (ixtiyoriy) |
| `NOTIFICATION_SETTINGS_FILE` | Baza ishlatilmasa, sozlamalar fayli manzili (ixtiyoriy) |

## Testlar

```bash
python tests.py
```

## Deploy

Render va Supabase'ni sozlash bo'yicha qo'llanma: [DEPLOY.md](DEPLOY.md).
