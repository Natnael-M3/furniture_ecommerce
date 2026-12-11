# Single-Vendor Furniture E-Commerce & Business Management Platform

Full-stack implementation for **Ready-Made Furniture E-Commerce**, **Custom Furniture Booking & Quotations**, **Chapa Payments (ETB)**, and **Inventory & Financial Profitability Management**.

## Tech Stack
- **Backend:** Django 6 + Django REST Framework + SimpleJWT + Gunicorn + PostgreSQL
- **Frontend:** React + Vite + Tailwind CSS + Nginx
- **Payments:** Chapa (`ETB`) with server-side verification and idempotent webhooks
- **Containerization:** Docker + Docker Compose (`db`, `backend`, `frontend`)

## Project Structure
- `docker-compose.yml` — Orchestrates PostgreSQL 16, Django/Gunicorn backend, and React/Nginx frontend
- `furniture_ecommerce/` — Django backend (`Dockerfile`, `entrypoint.sh`, `config/`, 12 `apps/*`, `requirements.txt`, `manage.py`)
- `frontend/` — React + Vite + Tailwind CSS storefront, custom booking portal, and admin dashboard (`Dockerfile`, `nginx.conf`)

## Run with Docker Desktop (Recommended)

1. Paste your Chapa API secret key directly into `.env.docker.example` (`CHAPA_SECRET_KEY=...`) — no extra `.env` file is required.

2. Build and start all services with Docker Desktop running:
```powershell
docker compose up --build -d
```

3. Open in your browser:
- **Storefront, Custom Booking & Admin Dashboard:** `http://localhost`
- **Django Admin:** `http://localhost/admin/`
- **pgAdmin (Browser PostgreSQL UI):** `http://localhost:5050` (login: `admin@admin.com` / `root`; DB host `db`, port `5432`, database `furniture_ecommerce`, user `furniture_user`, password `furniture_pass`)
- **Backend Health Check:** `http://localhost:8000/api/health/`

Create an admin/superuser account explicitly:
```powershell
docker compose exec backend python manage.py createsuperuser
```

## Run Locally Without Docker

### 1. Backend
```powershell
cd furniture_ecommerce
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_furniture_data
.\.venv\Scripts\python.exe manage.py runserver
```

### 2. Frontend
```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

### 3. Tests
```powershell
cd furniture_ecommerce
.\.venv\Scripts\python.exe manage.py test
```
