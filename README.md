# Cashierless Mini Store

A premium, future-ready, AI-powered smart shopping system featuring barcode scanning, automatic checkout, inventory management, analytics, a chatbot, a responsive UI, and a scalable global language library supporting 100+ languages with automatic RTL/LTR adaptation.

**Stack:** Python, Flask, SQLite (Python's built-in database), HTML, CSS, JavaScript, Ollama.

## Highlights
- **Barcode entry**: type the barcode and press Enter (a USB barcode scanner also works). No camera needed
- **Automatic checkout**: after the last scan, a countdown completes the purchase and opens a digital receipt (can be switched off or cancelled)
- **Inventory management**: scan a barcode, enter the number of pieces, register new products, low-stock alerts, full stock history
- **Analytics dashboard**: revenue trend, best sellers, revenue by category, recent sales, CSV export
- **AI features**: multilingual chatbot for customers and admins, product suggestions, business insights
- **100+ languages** with automatic RTL/LTR layout, browser-language detection and a light/dark theme
- **Responsive, premium UI** that works on desktop, tablet and phone

## Payment (demo)
After checkout (button or auto checkout) the customer opens the payment page, chooses a method used in Saudi Arabia (**mada, Visa, Mastercard, STC Pay, Apple Pay**), enters the **amount** (must equal the total exactly) and a **4-digit PIN**, and then the receipt opens showing the payment method. The sale, the payment (`payments` table: method, amount, status) and the stock change are saved together in the database. The PIN is only checked for format and is never stored. To change the methods, edit `METHODS` in `backend/checkout.py`.

## Quick start
1. Open the project folder in a terminal and run:
   ```
   python -m venv venv
   venv\Scripts\activate          (Linux/Mac: source venv/bin/activate)
   pip install -r requirements.txt
   ```
2. (Optional, for the AI chatbot) install Ollama and run once: `ollama pull llama3.2`
3. Set a strong `ADMIN_PASSWORD` in `.env` **before the first run**. Keep this local configuration file private; it is excluded from Git.
4. Start the app: `python backend/app.py`. The database file `database/store.db` (Python SQLite - no MySQL/XAMPP needed), the admin account and **10 sample products** (barcodes `10001` to `10010`) are created automatically.
5. Store: http://127.0.0.1:5000 - Admin: http://127.0.0.1:5000/admin (default login: `admin` / `admin123`).

Sample products are defined in `backend/seed_data.py` (used only while the database has no products). To reload them, stop the app and delete `database/store.db`. Everything the admin adds or changes is saved in that database file.

## How to use
**Customer:** scan or type a barcode, review the basket, then check out (or wait for the automatic checkout countdown) and print the receipt.
**Admin:** log in, open *Add Stock*, scan a barcode, enter how many pieces to add (new products also need a name, category and price). Use *Products* to search, edit and delete products, and the *Dashboard* for analytics and AI insights.

## Languages (100+)
- The registry in `backend/languages.py` contains 116 languages with their direction (RTL for Arabic, Urdu, Persian, Hebrew, Pashto, Sindhi, Uyghur, Yiddish, Dhivehi and Sorani Kurdish).
- English, Arabic, Urdu, Hindi, Persian, French and Spanish are bundled in `translations/`.
- Every other language is translated automatically with Claude the first time someone selects it, then cached as `translations/<code>.json`. This needs `ANTHROPIC_API_KEY` in `.env` and an internet connection. Without a key, the interface falls back to English.
- Pre-generate languages from the terminal: `python backend/languages.py --generate all` or `--generate hi,de,tr`.
- Add a language manually by copying `translations/english.json` to `translations/<code>.json` and translating the values (keep the keys and `{placeholders}`).
- The page direction (`rtl`/`ltr`) switches automatically, and the first visit uses the browser language.

## AI features
Set `ANTHROPIC_API_KEY` in `.env` to enable Claude. Without it, the app still works with a built-in chatbot (price, stock, out-of-stock replies, similar products) and rule-based insights.

## Project structure
```
Cashierless-Mini-Store/
├── backend/        app.py, database.py, auth.py, admin.py, detection.py, basket.py, checkout.py,
│                   receipt.py, stock.py, chatbot.py, suggestions.py, reports.py, languages.py
├── database/       store.sql (schema); store.db is created on first run
├── templates/      customer/, admin/, components/
├── static/         css/, js/, images/
├── translations/   english.json, arabic.json, urdu.json, hi.json, fa.json, fr.json, es.json, ...
├── requirements.txt
├── README.md
└── .env
```

## Security
Passwords are hashed, admin login locks after 5 failed attempts, every state-changing request needs a CSRF token, all SQL is parameterized, user input is validated and escaped, receipts are visible only to their owner or an admin, CSV export is protected against formula injection, and cookies are HTTP-only.

## Troubleshooting
- **Database:** nothing to install. To start again with fresh sample data, stop the app and delete `database/store.db`.
- **Product not found:** register it first in Admin > Add Stock.
- **Production:** set a strong `SECRET_KEY` and `ADMIN_PASSWORD`, and use `FLASK_DEBUG=0`.


## Chatbot (Ollama)
The chatbot and the dashboard "Ask AI" insights use Ollama (no API key). Install Ollama, run `ollama pull llama3.2`, keep it running, and set `OLLAMA_URL` / `OLLAMA_MODEL` in `.env` if needed. If the model is not installed, another installed model is used. If Ollama is not running, the built-in chatbot answers. The chatbot only answers questions about the store's products.
