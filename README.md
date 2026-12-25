# DSA Arena — Backend

Backend API for **DSA Arena**, built with **Django 6**, **Django REST Framework**, **PostgreSQL**, and **Redis**.

Provides cookie-based JWT authentication, curated DSA topics & problems with filtering/search/pagination, per-user progress tracking, Redis caching & throttling, and OpenAPI/Swagger documentation.

---

## Tech Stack

- **Framework:** Django 6.1, Django REST Framework 3.18
- **Database:** PostgreSQL 16 (`psycopg` v3)
- **Cache & Rate Limiting:** Redis 7 (`django-redis`)
- **Auth:** JWT in `HttpOnly`, `SameSite=Lax` cookies (`djangorestframework-simplejwt` with refresh token blacklisting)
- **Filtering & Docs:** `django-filter`, `drf-spectacular` (Swagger UI), `django-cors-headers`
- **Local Services:** Docker Compose

---

## Project Structure

```text
dsa-arena-backend/
├── apps/
│   ├── users/          # Custom User model (elo_rating, current_streak) & JWT cookie auth
│   ├── dsa/            # Topic, Problem, UserProgress models, APIs & seed_dsa command
│   └── battles/        # Reserved for battle matchmaking & judging
├── config/
│   ├── settings.py     # Environment-driven config (django-environ)
│   └── urls.py         # API, Swagger UI, and Admin routing
├── docker-compose.yml  # PostgreSQL 16 + Redis 7 services
├── .env.example        # Environment variable template
├── manage.py
└── requirements.txt
```

---

## Quick Start

### 1. Clone & install dependencies

```powershell
git clone https://github.com/maitresh3010-dot/dsa-arena-backend.git
cd dsa-arena-backend

python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Configure environment variables

Copy `.env.example` to `.env` and fill in your values (especially `SECRET_KEY`):

```powershell
Copy-Item .env.example .env
```

```env
DEBUG=True
SECRET_KEY=replace-with-a-strong-random-secret-key
ALLOWED_HOSTS=localhost,127.0.0.1
DATABASE_URL=postgres://postgres:postgrespassword@127.0.0.1:5432/dsa_db
REDIS_URL=redis://127.0.0.1:6379/0
```

### 3. Start PostgreSQL & Redis

Make sure **Docker Desktop** is running, then:

```powershell
docker compose up -d
```

### 4. Migrate, seed data & run server

```powershell
python manage.py migrate
python manage.py seed_dsa
python manage.py runserver
```

- **Swagger UI:** http://127.0.0.1:8000/api/docs/
- **OpenAPI Schema:** http://127.0.0.1:8000/api/schema/
- **Django Admin:** http://127.0.0.1:8000/admin/

---

## API Endpoints

### Auth (`/api/auth/`)
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/auth/register/` | Register a user and set `HttpOnly` JWT cookies |
| `POST` | `/api/auth/login/` | Authenticate and set `HttpOnly` JWT cookies |
| `POST` | `/api/auth/logout/` | Blacklist refresh token and clear auth cookies |
| `GET` | `/api/auth/me/` | Return the currently authenticated user |

### DSA (`/api/dsa/`)
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/dsa/topics/` | List topics ordered by `order_index` (Redis cached 10 min, annotated with `total_problems` & `solved_count`) |
| `GET` | `/api/dsa/problems/` | Paginated list (20/page) filterable by `topic__slug`, `difficulty`, `platform`, `is_battle_ready`, and `search`. Excludes `hidden_cases`. |
| `PUT` / `PATCH` | `/api/dsa/progress/<problem_id>/` | Create/update authenticated user's progress (`TODO`, `SOLVED`, `REVISION`, `notes`, `code_snippet`) |

### Rate Limits (Redis-backed)
- **Anonymous:** `20/min`
- **Authenticated:** `100/min`

### CORS
- `CORS_ALLOW_CREDENTIALS = True`
- Allowed origin: `http://localhost:5173`

---

## Seed Command

`python manage.py seed_dsa` is **idempotent** (safe to run multiple times) and populates:
- **6 Topics:** Arrays, Strings, Linked Lists, Trees, Graphs, Dynamic Programming
- **24 Problems:** Basic to Advanced (including **4 battle-ready** problems with `statement`, `sample_cases`, and `hidden_cases`)

---

## Running Tests

```powershell
# With PostgreSQL running
python manage.py test apps.users apps.dsa --verbosity=2

# Offline with in-memory SQLite
$env:DATABASE_URL="sqlite:///:memory:"; python manage.py test apps.users apps.dsa --verbosity=2
```
