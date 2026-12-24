# Inventory Admin Frontend

پنل مدیریت فارسی و واکنش‌گرای Inventory API با React، TypeScript، Vite، Framer Motion و Lucide.

## اجرا

از ریشه مخزن:

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

آدرس پیش‌فرض API برابر `http://127.0.0.1:8000/api/v1` است. برای تغییر آن مقدار `VITE_API_BASE_URL` را در فایل `.env` تنظیم کنید.

ابتدا بک‌اند و PostgreSQL را اجرا کنید، migrationها را اعمال کنید، RBAC را seed کنید و کاربر مدیر بسازید. مجوزهای بک‌اند مرجع نهایی دسترسی هستند؛ پاسخ 403 در رابط نمایش داده می‌شود.

توکن‌ها در `sessionStorage` نگهداری می‌شوند و با بسته‌شدن session مرورگر پاک می‌شوند. برای استقرار production، HTTPS و ترجیحاً refresh token در Secure/HttpOnly/SameSite cookie توصیه می‌شود.

## بررسی ساخت

```bash
npm run typecheck
npm run build
```
