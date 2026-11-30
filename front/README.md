# دانا — دستیار پرسش و پاسخ ویکی‌پدیای فارسی

رابط وب سبک و فارسی (RTL) برای دستیار RAG «دانا» با React و Vite.

## نصب و اجرا

```bash
npm install
npm run dev
```

برای ساخت نسخهٔ نهایی:

```bash
npm run build
```

## اتصال به بک‌اند (FastAPI)

تنظیمات اتصال در فایل `src/config.js` قرار دارد:

```js
export const API_BASE = "";
export const USE_MOCK = true;
```

- **حالت آزمایشی (`USE_MOCK = true`)**: بدون نیاز به سرور، پاسخ‌های نمونه را با تأخیر ۱٫۲ ثانیه برمی‌گرداند.
- **حالت سرور واقعی (`USE_MOCK = false`)**: درخواست `POST` به `${API_BASE}/api/ask` ارسال می‌شود.
  - در محیط توسعه، درخواست‌های `/api` از طریق proxy در `vite.config.js` به `http://localhost:8000` هدایت می‌شوند تا مشکل CORS پیش نیاید؛ بنابراین اگر سرور FastAPI روی پورت `8000` اجرا می‌شود، کافی است `USE_MOCK = false` بگذارید و `API_BASE` را خالی نگه دارید.
  - در صورت اجرا روی دامنه یا پورت دیگر، مقدار `API_BASE` را برابر نشانی سرور بگذارید (مثلاً `"http://localhost:8000"`).
