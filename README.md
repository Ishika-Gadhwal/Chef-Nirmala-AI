# 🍛 Chef Nirmala — Personal Chef Web App

A full-stack FastAPI web app with a beautiful UI featuring **Chef Nirmala**, your personal Indian recipe assistant powered by Google Gemini + Tavily search.

---

## ✨ Features

- 🔐 User authentication (register / login / logout) with JWT cookies
- 💬 Multi-turn AI chat with Chef Nirmala (Gemini 2.5 Flash lite + LangGraph memory)
- 📸 Fridge photo upload → ingredient detection → recipe suggestions
- 🔍 Real-time web search via Tavily for up-to-date recipes
- 🗃️ PostgreSQL database — saves all chat sessions & history
- 📱 Fully responsive design

---

## 📁 Project Structure

```
ChefNirmala/
├── main.py                  # FastAPI app entry point
├── config.py                # Settings from .env
├── database.py              # Async SQLAlchemy engine & session
├── models.py                # ORM models (User, ChatSession, ChatMessage)
├── routers/
│   ├── auth.py              # /register, /login, /logout
│   └── chef.py              # /chat, /api/chat, /api/new-session
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── register.html
│   └── chat.html
├── static/
│   └── css/main.css
├── myalembic/               # Alembic migrations folder
├── test/
│   └── test_example.py
├── .env.example
├── alembic.ini
└── requirements.txt
```

---

## 🚀 Setup Guide (Step by Step)

### 1. Prerequisites

Install these first if you haven't:
- **Python 3.11+** → https://python.org
- **PostgreSQL** → https://postgresql.org/download
- **Git** (optional)

---

### 2. Create & Activate Virtual Environment

```bash
# Create venv
python -m venv venv

# Activate — Windows
venv\Scripts\activate

# Activate — Mac/Linux
source venv/bin/activate
```

---

### 3. Install Dependencies

```bash
pip install -r requirements.txt
pip install pydantic-settings   # needed for config.py
```

---

### 4. Create PostgreSQL Database

Open **pgAdmin** or **psql** and run:

```sql
CREATE DATABASE chefnirmala;
```

---

### 5. Get Your API Keys

#### Google Gemini API Key
1. Go to → https://aistudio.google.com/app/apikey
2. Click **Create API Key**
3. Copy the key

#### Tavily API Key
1. Go to → https://app.tavily.com
2. Sign up (free tier available)
3. Copy your API key from the dashboard

---

### 6. Create Your `.env` File

Copy the example and fill in your values:

```bash
cp .env.example .env
```

Edit `.env`:

```env
DATABASE_URL=postgresql+asyncpg://postgres:YOUR_PG_PASSWORD@localhost:5432/chefnirmala
SECRET_KEY=any-long-random-string-you-make-up-eg-abc123xyz789
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
GOOGLE_API_KEY=your-google-gemini-api-key-here
TAVILY_API_KEY=your-tavily-api-key-here
```

> 💡 For `SECRET_KEY`, just type any long random string. It's used to sign JWT tokens.

---

### 7. Run the App

The app **auto-creates all database tables** on first startup — no migrations needed for a fresh install:

```bash
uvicorn main:app --reload
```

Open your browser → **http://localhost:8000**

---

### 8. (Optional) Alembic Migrations

Use Alembic when you add new columns/tables after the initial setup:

```bash
# Generate a migration after changing models.py
alembic revision --autogenerate -m "describe your change"

# Apply the migration
alembic upgrade head
```

---

### 9. Run Tests

```bash
pip install pytest pytest-anyio httpx aiosqlite
pytest test/ -v
```

---

## 🔑 Environment Variables Reference

| Variable | Description | Example |
|---|---|---|
| `DATABASE_URL` | PostgreSQL async connection string | `postgresql+asyncpg://postgres:pass@localhost:5432/chefnirmala` |
| `SECRET_KEY` | JWT signing secret (make it long & random) | `my-super-secret-key-12345` |
| `ALGORITHM` | JWT algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Session duration | `60` |
| `GOOGLE_API_KEY` | Google Gemini API key | `AIza...` |
| `TAVILY_API_KEY` | Tavily search API key | `tvly-...` |

---

## 🛠 Troubleshooting

**`asyncpg.exceptions.InvalidCatalogNameError`** → Database doesn't exist. Run `CREATE DATABASE chefnirmala;` in PostgreSQL.

**`google.api_core.exceptions.PermissionDenied`** → Your Gemini API key is wrong or not enabled.

**`tavily.errors.UsageLimitExceededError`** → You've hit the free tier limit. Check https://app.tavily.com.

**Port already in use** → Change port: `uvicorn main:app --reload --port 8001`
