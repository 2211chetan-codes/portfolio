# Chetan Balpande — Full-Stack Portfolio

[![Live Site](https://img.shields.io/badge/Live_Site-chetan--portfolio--three--delta.vercel.app-204cff?style=for-the-badge)](https://chetan-portfolio-three-delta.vercel.app/)
[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat-square&logo=python&logoColor=white)](pyproject.toml)
[![Django](https://img.shields.io/badge/Django-6.0-092E20?style=flat-square&logo=django&logoColor=white)](requirements.txt)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Neon-4169E1?style=flat-square&logo=postgresql&logoColor=white)](DEPLOYMENT.md)
[![Hosted on Vercel](https://img.shields.io/badge/Hosted_on-Vercel-000000?style=flat-square&logo=vercel&logoColor=white)](vercel.json)

A production-hardened full-stack portfolio built with **Django 6**, **PostgreSQL / SQLite**, **HTML/CSS**, and **vanilla JavaScript** — combining ECE & VLSI engineering highlights, full-stack software projects, an interactive hardware/software demo lab, a searchable tools catalog, and a database-backed Admin CMS.

> **Live Website:** https://chetan-portfolio-three-delta.vercel.app/
> **Tools & Components:** https://chetan-portfolio-three-delta.vercel.app/tools/
> **Health Endpoint:** https://chetan-portfolio-three-delta.vercel.app/health/

---

## Highlights & Features

- **Curated Projects & Interactive Demo Lab (12 Projects, 11 Browser Demos + TOGX)**
  - **Software & Utility Demos:** *Weather app* (live Open-Meteo geocoding & 5-day forecast), *Focus timer*, *Task tracker* (browser-persisted), *Pixel studio* (16x16 interactive canvas with keyboard support & PNG export), and *Base converter* (Decimal / Binary / Octal / Hexadecimal).
  - **Electronics & Simulation Demos:** *Weather station* (ESP32 + DHT22 simulator with SVG sample history), *MPU6050 plane simulator* (interactive 3D pitch & roll canvas), *Resistor decoder* (4-band colour-code calculator), *RGB LED mixer* (PWM duty-cycle simulation), *Logic gates* truth-table simulator, and a waveform visualizer.
- **Searchable Tools & Components Inventory (`/tools/`)**
  - `33` categorized tools and components spanning *Boards*, *Sensors & displays*, *Spark-E kit* (inspired by the [Robotic Sir catalogue](https://roboticsir.com/store/documents/spark-e/catalogue)), *Engineering tools*, and *Web development*, with live search and category filtering.
- **Django Admin CMS & Contact Inbox (`/admin/` & `POST /contact/`)**
  - Manage **Profile**, **Experiences**, **Projects**, and **Tools** dynamically without code edits.
  - Visitor contact submissions are validated, stored directly in the database under **Messages** (no external email relay needed), and surfaced in Django Admin.
- **Responsive Design & Accessibility**
  - System-aware light/dark theme toggle, semantic landmarks, keyboard-accessible modal dialogs and canvases, responsive desktop/mobile layout, and built-in PDF CV download ([Chetan-Balpande-CV.pdf](output/pdf/Chetan-Balpande-CV.pdf)).

---

## Security & Production Engineering

- **Content Security Policy:** Strict nonce-based `script-src` via Django `ContentSecurityPolicyMiddleware` with zero inline script execution without per-request nonces.
- **Transport, Session & Header Hardening:** HTTPS/reverse-proxy awareness, HSTS, `HttpOnly` & `Secure` cookies, `X-Frame-Options: DENY`, `Referrer-Policy: same-origin`, `Cross-Origin-Opener-Policy: same-origin`, and strict `Permissions-Policy`.
- **CSRF & Abuse Protection:** Per-IP sliding rate limiting (`POST /contact/` and `POST /admin/login/`) with optional Redis (`REDIS_URL` / `KV_URL`) or in-memory cache fallback, plus proxy-header spoofing protection (`PORTFOLIO_TRUSTED_PROXIES`).
- **Dual-Database Architecture:** Automatically connects to **PostgreSQL** (`DATABASE_URL` / `DATABASE_URL_UNPOOLED` on Neon or any Postgres host) in cloud deployments and uses **SQLite (`WAL` mode)** locally outside the source tree.
- **SEO & Observability:** Dynamic `robots.txt`, `sitemap.xml`, JSON-LD structured data, `/health/` database readiness check, and custom `403` / `404` / `500` templates.

---

## Project Structure

```text
.
├── portfolio/
│   ├── management/commands/   # backup_db & prune_messages utilities
│   ├── migrations/            # Schema + seeded initial content (0001–0009)
│   ├── admin.py               # Admin CMS & inbox configuration
│   ├── middleware.py          # Security headers, CSP scoping & login throttling
│   ├── models.py              # Profile, Experience, Project, Tool & Message models
│   ├── security.py            # Trusted-proxy IP extraction & rate limiting helpers
│   ├── settings.py            # Cloud (Vercel/Postgres/Redis) & local SQLite config
│   ├── tests.py               # 22 unit, security & integration tests
│   ├── urls.py                # Public, SEO, health & admin routes
│   ├── views.py               # SSR views, JSON-LD & CSRF-protected contact endpoint
│   └── wsgi.py                # Production WSGI entrypoint (`application` / `app`)
├── static/                    # Modular CSS, vanilla JS demos, SVG marks & fonts
├── templates/                 # Base layout, home, tools, demo dialogs & error pages
├── output/pdf/                # Downloadable CV PDF
├── DEPLOYMENT.md              # Vercel, PaaS & Docker production deployment runbook
├── Dockerfile & Procfile      # Container / Render / Railway deployment options
├── pyproject.toml & vercel.json
├── requirements.txt
└── serve.py                   # Local Waitress server & owner password setup
```

---

## Local Development

### Option 1: Cross-Platform / Virtual Environment

```sh
python -m venv .venv
# Activate your virtual environment, then:
python -m pip install -r requirements.txt
python manage.py test portfolio
python serve.py --owner    # create/update local 'chetan' admin user
python serve.py            # serve at http://127.0.0.1:5173/
```

For development auto-reload after initial setup:

```sh
python manage.py runserver 127.0.0.1:5173
```

### Option 2: Windows One-Click Launchers

1. Run **[Start portfolio.cmd](Start%20portfolio.cmd)** to set up the local environment, migrate SQLite (`%LOCALAPPDATA%\ChetanPortfolio\portfolio.sqlite3`), collect static files, and open `http://127.0.0.1:5173/`.
2. Run **[Set admin password.cmd](Set%20admin%20password.cmd)** to set or reset the local `/admin/` password for user `chetan`.

Local state (`portfolio.sqlite3`, `django.key`, and backups) is stored outside the repository under `%LOCALAPPDATA%\ChetanPortfolio` (or `$PORTFOLIO_DATA`).

---

## Cloud Deployment

This repository supports **Vercel Fluid Compute + Neon Postgres** (currently live), as well as **Render / Railway / Fly.io** (`Procfile`) and **Docker** (`Dockerfile`).

- Environment template: [.env.example](.env.example)
- Full deployment & operations guide: [DEPLOYMENT.md](DEPLOYMENT.md)
- Useful management commands:
  - `python manage.py backup_db` — creates a safe SQLite `.backup()` snapshot
  - `python manage.py prune_messages --days 180` — dry-run contact inbox retention cleanup (`--apply` to execute)
