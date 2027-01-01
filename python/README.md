# Telegram → Bale Bot

ربات سبک برای انتقال خودکار **پست‌های جدید** کانال تلگرام `@source_channel` به کانال بله `@destination_channel` روی VPS لینوکسی؛ بدون دیتابیس.

## قابلیت‌ها

- انتقال متن، عکس، فیلم، سند، صدا، ویس، GIF، استیکر، ویدئونوت، لوکیشن و مخاطب (متناسب با API بله).
- انتقال آلبوم‌های ۲ تا ۱۰ تصویر/فیلم با `sendMediaGroup`؛ برای گروه‌های نامتعارف، ارسال تکی.
- حذف عبارت‌های ثابت از کل پیام/کپشن و افزودن امضای دلخواه، از طریق `config.json`؛ بارگذاری مجدد بدون ری‌استارت.
- ارسال مستقیم (بدون برچسب Forward).
- ثبت پیشرفت در **یک فایل JSON کوچک** (نه دیتابیس) برای کاهش ازدست‌رفتن پیام‌ها پس از ری‌استارت.
- تلاش مجدد برای خطاها، حداکثر ۵ بار؛ پس از آن ثبت شناسه آپدیت ناموفق در `failed_updates.jsonl` و عبور به پست بعدی. برای خطاهای مبهم، احتمال انتشار تکراری وجود دارد.
- توکن‌ها فقط در فایل محیطی خصوصی؛ نه در ریپازیتوری.

## راه‌اندازی Ubuntu / Debian

در تلگرام از `@BotFather` و در بله از ابزار رسمی ساخت ربات، توکن بگیرید. **ربات تلگرام را ادمین کانال مبدأ و ربات بله را ادمین کانال مقصد با دسترسی ارسال پست کنید.**

```bash
sudo apt update
sudo apt install -y git python3 python3-venv
sudo useradd --system --no-create-home --shell /usr/sbin/nologin relaybot || true
sudo git clone https://github.com/mohammadfasihi98/Telegram-to-Bale-Bot.git /opt/telegram-bale
# مخزن خصوصی است؛ برای clone باید دسترسی GitHub داشته باشید.
cd /opt/telegram-bale/python
sudo python3 -m venv .venv
sudo .venv/bin/pip install -r requirements.txt
sudo mkdir -p /etc/telegram-bale
sudo cp .env.example /etc/telegram-bale/relay.env
sudo nano /etc/telegram-bale/relay.env
sudo chmod 600 /etc/telegram-bale/relay.env
sudo cp telegram-bale.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now telegram-bale
sudo systemctl status telegram-bale
```

در `relay.env` توکن‌های واقعی را وارد کنید. فایل `config.json` نیز کانال‌های مبدأ/مقصد و قوانین متن را تنظیم می‌کند:

```json
{
  "telegram_channel": "@source_channel",
  "bale_channel": "@destination_channel",
  "remove_phrases": ["@oldchannel", "عبارت تبلیغاتی"],
  "footer": "@destination_channel"
}
```

برای عبارات باید مطابقت دقیق رعایت شود (حساس به بزرگی/کوچکی حروف). از کاراکترهای معمول متن استفاده کنید؛ این قابلیت **regex نیست**. عبارت‌ها در همه بخش‌های متن حذف می‌شوند، نه فقط انتها. تغییرات config در پست بعدی اعمال می‌شوند؛ تغییر توکن مستلزم `sudo systemctl restart telegram-bale` است.

### گزارش‌ها و تست

```bash
sudo journalctl -u telegram-bale -f
sudo cat /var/lib/telegram-bale/failed_updates.jsonl
python3 -m unittest discover -s tests -v
```

## نکات عملیاتی و محدودیت‌ها

- **در اولین اجرا** فقط، پست‌های صف قدیمی حذف می‌شوند؛ در ری‌استارت‌های بعدی offset ذخیره‌شده حفظ می‌شود. برای انتقال صرفاً پست‌های جدید است.
- برای جلوگیری از از دست رفتن پیام‌ها، offset بعد از تکمیل ارسال ذخیره می‌شود؛ اگر اتصال هنگام دریافت پاسخ قطع شود، ممکن است پیام قبلاً در بله منتشر شده باشد و در تلاش بعدی تکرار شود.
- **محدودیت دانلود فایل** در Telegram cloud Bot API معمولاً ۲۰ مگابایت است. فایل‌های بزرگ‌تر نیازمند روش متفاوت (مانند local Bot API server) هستند.
- محدودیت اندازه فایل و پشتیبانی روش‌های خاص در API بله باید با توکن‌های واقعی آزموده شود. محتوای پولی/محافظت‌شده و برخی انواع پیام قابل انتقال نیستند.
- در ارسال چندبخشی، در شرایط خطا ممکن است بعضی بخش‌ها تکرار شوند. متن‌بندی پیشرفته، دکمه‌های درون‌خطی و ویرایش/حذف پست‌های قبلی سینک نمی‌شوند.
- `getUpdates` با webhook هم‌زمان کار نمی‌کند. از توکن ربات تلگرام برای polling در برنامه دیگری استفاده نکنید.
- برای تغییر مسیر نصب یا مخزن خصوصی، مسیر `ExecStart` و دسترسی Git را متناسب تنظیم کنید.