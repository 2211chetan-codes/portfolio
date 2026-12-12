# Production Deployment & Operations Guide

This guide covers deploying **Chetan Balpande’s Portfolio** (`portfolio.wsgi:application`) across **Vercel (Fluid Compute)**, **Render / Railway / Fly.io**, **Docker**, or a **Linux VPS**, while keeping the local Windows workflow (`Start portfolio.cmd`) intact.

---

## 1. Deployment Architectures

| Target Platform | Database | Cache / Rate Limiting | Config Files Used |
|---|---|---|---|
| **Option A: Vercel (Fluid Compute)** | Neon or Supabase Postgres (`DATABASE_URL` / `POSTGRES_URL`) | Upstash Redis (`REDIS_URL` / `KV_URL`) | `vercel.json`, `pyproject.toml`, `.vercelignore`, `portfolio/wsgi.py` |
| **Option B: Single-Instance Persistent Disk** *(Render/Railway/VPS)* | SQLite (`WAL` mode) at `$PORTFOLIO_DATA/portfolio.sqlite3` | In-process `LocMemCache` | `Procfile`, `Dockerfile`, `portfolio/wsgi.py` |
| **Option C: Multi-Worker Container / PaaS** | Managed PostgreSQL (`DATABASE_URL`) | Managed Redis (`PORTFOLIO_REDIS_URL`) | `Dockerfile` / `Procfile` |

> **Important:** Vercel Functions have a stateless/ephemeral filesystem. You **must** connect a managed database (such as Neon Postgres) and set `PORTFOLIO_SECRET_KEY` when hosting on Vercel so `/admin/` sessions, projects, and contact messages persist.

---

## 2. Deploying on Vercel (Recommended Serverless Path)

`vercel.json` and `pyproject.toml` configure Vercel's native Django Fluid Compute runtime automatically, while `portfolio/settings.py` auto-detects `VERCEL=1` (setting `STATIC_ROOT` to `./staticfiles`, enabling HTTPS/proxy headers, and trusting `VERCEL_URL` / `VERCEL_BRANCH_URL` / `VERCEL_PROJECT_PRODUCTION_URL`).

1. **Link project & provision Marketplace storage:**
   ```sh
   vercel link
   vercel integration add neon       # provisions DATABASE_URL / POSTGRES_URL / DATABASE_URL_UNPOOLED
   vercel integration add upstash    # provisions REDIS_URL / KV_URL for shared rate limiting
   ```
2. **Set your production `PORTFOLIO_SECRET_KEY` (and custom domains if any):**
   ```sh
   python -c "import secrets; print(secrets.token_urlsafe(64))"
   vercel env add PORTFOLIO_SECRET_KEY production preview
   # Optional if using a custom domain:
   # vercel env add PORTFOLIO_HOSTS production
   ```
3. **Pull env vars locally & initialize the Neon database (first deploy / schema changes):**
   ```sh
   vercel env pull .env.local --yes
   # Load .env.local variables into your shell, then run migrations directly against unpooled Postgres:
   PORTFOLIO_DIRECT_DB=1 python manage.py migrate --noinput
   PORTFOLIO_DIRECT_DB=1 python manage.py createsuperuser --username chetan --email ""
   ```
   *(Delete `.env.local` or keep it gitignored—`.gitignore` already excludes `.env.*`.)*
4. **Deploy preview first, then production after sign-off:**
   ```sh
   vercel deploy          # staging / preview URL
   vercel --prod          # launch only when approved
   ```

---

## 3. Pre-Deployment Verification & Content Export

Before launching on a new host:
1. **Back up local SQLite database privately:**
   ```sh
   python manage.py backup_db
   ```
2. **Transfer custom edits (only if local DB differs from seed migrations):**
   - Migrations `0001`–`0009` automatically seed the baseline profile, 3 experiences, 12 projects, and 33 tools.
   - If you edited public content locally in `/admin/`, export **only** public tables (never `portfolio.Message` or `auth.User`):
     ```sh
     python manage.py dumpdata portfolio.Profile portfolio.Experience portfolio.Project portfolio.Tool --indent 2 > private_content_export.json
     ```
   - Load privately against the cloud database (`python manage.py loaddata private_content_export.json`) and delete the JSON file afterward.

---

## 4. Environment Variables Reference

Copy [.env.example](.env.example) as a reference and configure secrets in your hosting dashboard:

### Core Variables
- `PORTFOLIO_HOSTS`: Comma-separated hostnames with no spaces or `https://` (auto-augmented with `VERCEL_*` URLs when `VERCEL=1`).
- `PORTFOLIO_DATA`: Private writable directory outside web/static roots (auto-defaults safely on Vercel).
- `PORTFOLIO_SECRET_KEY`: Random string `>= 32` characters (required on Vercel & multi-instance hosts).
- `PORTFOLIO_HTTPS`: `1` (auto-enabled on Vercel).
- `PORTFOLIO_TRUSTED_PROXIES`: `1` behind a single reverse proxy (defaults to `1` on Vercel, `0` locally).

### HSTS & Deployment Warnings Policy
- Initially keep `PORTFOLIO_HSTS_SECONDS=3600` (1 hour), `PORTFOLIO_HSTS_INCLUDE_SUBDOMAINS=0`, and `PORTFOLIO_HSTS_PRELOAD=0` while validating staging TLS and redirects.
- Once HTTPS is confirmed stable across your root domain and any subdomains, set `PORTFOLIO_HSTS_SECONDS=31536000` and review enabling `PORTFOLIO_HSTS_INCLUDE_SUBDOMAINS=1` and `PORTFOLIO_HSTS_PRELOAD=1` (setting both clears all remaining `manage.py check --deploy` warnings).

---

## 5. Traditional PaaS / Docker Startup (Non-Vercel)

```sh
pip install -r requirements.txt
python manage.py migrate --noinput
python manage.py collectstatic --noinput
waitress-serve --listen=0.0.0.0:$PORT --ident= --max-request-body-size=262144 portfolio.wsgi:application
python manage.py createsuperuser --username chetan --email ""
```

---

## 6. Health Monitoring, Backups & Data Retention

- **Health Check:** Probe `GET /health/` (exempt from SSL redirect, returns `200 {"status":"ok"}` after `SELECT 1`, `Cache-Control: no-store`).
- **Logging:** Errors and security events log to `stderr` without logging visitor email addresses, message bodies, or passwords.
- **Database Backups & Rollback:**
  - **PostgreSQL (Vercel/Neon/PaaS):** Use Neon branching/point-in-time recovery or `pg_dump` snapshots before schema migrations; roll back via `vercel rollback` / previous deployment + DB restore.
  - **SQLite (Persistent Volume):** Schedule `python manage.py backup_db`, copy `$PORTFOLIO_DATA/backups/*.sqlite3` off-host privately, and restore by stopping the process, restoring the file (clearing `-wal`/`-shm`), and verifying `/health/`.
- **Contact Inbox Retention:** Review retention periodically (`python manage.py prune_messages --days 180` for dry-run; add `--apply` only when approved).
