# NeuroVoice Setup Guide (Windows, Android & Linux)

## Prerequisites

- **Python 3.10+** (Python 3.12 tested)
- **Flutter SDK 3.24+** (Flutter 3.50 / Dart 3.14 tested)
- **Git**
- Optional: **Android Studio** (for Android emulator) or a physical Android phone on the same Wi-Fi network
- Optional: **MySQL 8+** for production database deployment

## 1. Quick One-Command Setup

From the repository root:

```bash
python scripts/setup.py
```

This creates `backend/.venv`, installs backend requirements, copies `.env.example` to `.env`, ensures the demo model exists, seeds dev demo accounts, and runs `flutter pub get`.

## 2. Manual Setup (Windows PowerShell / CMD)

### Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python -m ml.train_model --regenerate
python init_db.py --seed-demo
python app.py
```

The Flask API starts at `http://0.0.0.0:5000`. Verify in a browser or terminal:
`http://127.0.0.1:5000/api/health`

### Frontend (Flutter)

Open a second terminal:

```powershell
cd frontend\neurovoice_flutter
flutter pub get
flutter run
```

## 3. Manual Setup (Linux / macOS)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m ml.train_model
python init_db.py --seed-demo
python app.py
```

In a second terminal:

```bash
cd frontend/neurovoice_flutter
flutter pub get
flutter run
```

## 4. Connecting Flutter to Flask on Each Target

| Target | Default / Recommended Backend URL |
|---|---|
| Windows / Linux Desktop / Web | `http://127.0.0.1:5000` (auto-selected) |
| Android Emulator | `http://10.0.2.2:5000` (auto-selected) |
| Physical Android Device (same Wi-Fi) | `http://<YOUR-PC-LAN-IP>:5000` |

To set the URL for a physical device without recompiling, tap the **Server (DNS) icon** on the Welcome or Login screen and enter your PC's LAN IP (e.g., `http://192.168.1.42:5000`), then tap **Test** and **Save**.

Or pass it at build/run time:

```bash
flutter run --dart-define=API_BASE_URL=http://192.168.1.42:5000
```

## 5. Production MySQL Configuration

In `backend/.env`:

```env
FLASK_ENV=production
SECRET_KEY=<generate-strong-random-key>
JWT_SECRET_KEY=<generate-strong-random-key>
DATABASE_URL=mysql+pymysql://neurovoice_user:strong_password@localhost:3306/neurovoice?charset=utf8mb4
SEED_DEMO_ACCOUNTS=0
```

Then run `python init_db.py` to create all tables in MySQL.

## 6. Seeded Development Demo Accounts

Only created when running `python init_db.py --seed-demo` (or when `SEED_DEMO_ACCOUNTS=1` on startup):

- **Patient:** `patient@neurovoice.demo` / `DemoPatient@123` (override via `DEMO_PATIENT_PASSWORD`)
- **Caregiver:** `caregiver@neurovoice.demo` / `DemoCaregiver@123` (override via `DEMO_CAREGIVER_PASSWORD`)

> Never use demo accounts in production deployments.
