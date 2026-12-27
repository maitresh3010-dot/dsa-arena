# DSA Arena — DSA Hub & Real-Time Battle Playground

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-DRF%20%2B%20Channels-092E20?style=for-the-badge&logo=django&logoColor=white)
![React](https://img.shields.io/badge/React-Vite%20%2B%20Tailwind-61DAFB?style=for-the-badge&logo=react&logoColor=black)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-7-DC382D?style=for-the-badge&logo=redis&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)

A scalable, production-grade **Data Structures & Algorithms (DSA) Practice Hub** and **Real-Time Multiplayer Coding Arena**. Students can follow a structured Basic-to-Advanced DSA roadmap, track personal notes and revision queues, and compete in live 1v1 or multiplayer coding battles with automated sandboxed code evaluation.

---

## Key Features

* **Structured Topic-Wise DSA Roadmap:** Curated problems from **Basic $\rightarrow$ Advanced** across Arrays, Strings, Linked Lists, Trees, Graphs, Dynamic Programming, and Advanced topics.
* **Progress Tracking & Revision Queue:** Mark problems as `Todo`, `Solved`, or `Revision`, and attach personal intuition notes and C++/Python code snippets.
* **Real-Time Multiplayer Battle Rooms:** Create or join private rooms (`DSA-4F2`) via WebSockets with a server-authoritative countdown timer and live opponent status pings.
* **Automated Sandboxed Code Execution:** Asynchronous grading of C++, Python, and Java submissions against hidden test cases using Celery and Judge0 CE.
* **Competitive ELO & Leaderboard:** Atomic ELO rating updates with a real-time $O(\log N)$ global leaderboard powered by Redis Sorted Sets (`ZSET`).

---

## System Architecture

```mermaid
flowchart LR
    subgraph Client["Client Layer (Vercel / CDN)"]
        UI["React + Tailwind + Monaco Editor"]
    end

    subgraph App["Application Server (Daphne ASGI)"]
        DRF["Django + DRF (REST API & JWT)"]
        CH["Django Channels (WebSockets)"]
    end

    subgraph Data["Data & Caching Layer"]
        PG[("PostgreSQL 16<br/>Composite Indexes & Row Locks")]
        RD[("Redis 7<br/>Cache • Pub/Sub • ELO ZSET • Broker")]
    end

    subgraph Async["Async Execution Layer"]
        CW["Celery Workers"]
        J0["Judge0 CE Sandbox (Docker)"]
    end

    UI -- "HTTPS REST" --> DRF
    UI <-- "WebSockets (WSS)" --> CH
    DRF --> PG
    DRF <--> RD
    CH <--> RD
    RD -- "Enqueue Job" --> CW
    CW -- "Hidden Tests & Verdict" --> PG
    CW -- "Run Code" --> J0
    J0 -- "Result" --> CW
    CW -- "Publish Verdict" --> RD
```

---

## Tech Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Frontend** | React (Vite), Tailwind CSS, Monaco Editor | Responsive dark-mode UI & in-browser VS Code editor |
| **Backend API** | Django, Django REST Framework, `drf-spectacular` | REST APIs, `HttpOnly` JWT auth, Swagger docs |
| **Real-Time** | Django Channels, Daphne (ASGI) | Persistent WebSocket connections for live battle rooms |
| **Database** | PostgreSQL 16 | Primary storage with composite B-Tree indexes & `JSONField` |
| **Cache & Broker** | Redis 7 (`django-redis`) | API caching, Channels Pub/Sub, rate limiting, ELO leaderboard |
| **Async & Sandbox** | Celery, Judge0 CE | Non-blocking, isolated code compilation and grading |
| **Infrastructure** | Docker Compose | Local containerized PostgreSQL, Redis, and sandbox setup |

---

## Local Development Setup (Windows / Linux)

### Prerequisites
* **Docker Desktop** (running with WSL 2 on Windows)
* **Python 3.11+**
* **Git**

### 1. Clone the Repository
```bash
git clone https://github.com/<your-username>/dsa-arena-backend.git
cd dsa-arena-backend
```

### 2. Start PostgreSQL & Redis
```bash
docker compose up -d
docker compose ps
```

### 3. Set Up Virtual Environment & Dependencies
**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

**Linux / macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### 4. Run Migrations, Seed Data & Start Server
```bash
python manage.py makemigrations
python manage.py migrate
python manage.py seed_dsa
python manage.py runserver
```

### 5. Explore Interactive API Docs
Open your browser and visit:
* **Swagger UI:** `http://127.0.0.1:8000/api/docs/`

---

## Core API Endpoints (Milestone 1)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/auth/register/` | Register a new user |
| `POST` | `/api/auth/login/` | Authenticate and set `HttpOnly` JWT cookies |
| `GET` | `/api/auth/me/` | Get current authenticated user profile |
| `GET` | `/api/dsa/topics/` | List ordered DSA topics (Redis cached, 10 min TTL) |
| `GET` | `/api/dsa/problems/` | Paginated & filterable problem list (excludes `hidden_cases`) |
| `PATCH` | `/api/dsa/progress/<id>/` | Update personal status (`Solved`/`Revision`), notes, and code |

---

## Development Roadmap

- [x] **Architecture & System Design:** Database ERD, indexing strategy, caching, and scaling blueprint
- [ ] **Milestone 1:** Django + DRF + PostgreSQL composite indexes + Redis cache + Seed script
- [ ] **Milestone 2:** React + Tailwind DSA Roadmap UI, filters, progress bars, and notes modal
- [ ] **Milestone 3:** Real-Time Battle Rooms with Django Channels, Redis Pub/Sub, and Monaco Editor
- [ ] **Milestone 4:** Asynchronous code execution with Celery + Judge0 CE & Redis `ZSET` Leaderboard
- [ ] **Milestone 5:** Production hardening, Stage 1 ₹0/month deployment (Render + Neon + Upstash + Vercel), and Locust load testing

---

## License

This project is open-source and available under the [MIT License](LICENSE).
