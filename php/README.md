# PHP Telegram to Bale relay

نسخه مستقل PHP 8.2+، بدون دیتابیس یا Composer. افزونه‌های curl و mbstring لازم هستند.

## Windows
در CMD داخل پوشه php:
```cmd
copy config.example.php config.php
notepad config.php
php bot.php
```
PHP CLI باید در PATH باشد. هر دو ربات را در کانال مربوطه ادمین کنید و توکن و آیدی‌ها را در config.php محلی وارد کنید.

## Linux
```bash
sudo apt install php-cli php-curl php-mbstring
cp config.example.php config.php
chmod 600 config.php
php bot.php
```
برای اجرای دائمی از systemd با مسیر نصب واقعی و کاربر غیر root استفاده کنید.

قوانین حذف و footer برای هر پست دوباره خوانده می‌شوند. تغییر توکن یا مقصد نیازمند restart است. اولین اجرا صف قدیمی را حذف می‌کند؛ وضعیت بعدی در storage ذخیره می‌شود. آلبوم‌ها جداگانه ارسال می‌شوند. محدودیت دانلود Telegram cloud برابر 20MB است. روش‌های رسانه‌ای بله باید با توکن واقعی آزمایش شوند. در خطای مبهم احتمال تکرار وجود دارد. پس از پنج شکست شناسه پیام در failed.jsonl ثبت می‌شود. قالب‌بندی پیشرفته و همگام‌سازی ویرایش/حذف پشتیبانی نمی‌شوند.

تست: php tests/test.php
