# Chetan Balpande • Full-stack portfolio

The site uses Django, SQLite, HTML, CSS and JavaScript. The included Windows launchers use Python 3.12 or newer. Initial setup downloads the dependencies listed in requirements.txt.

## Windows

1. Extract the project and double-click **Start portfolio.cmd**. The site runs at [127.0.0.1:5173](http://127.0.0.1:5173/). Keep the server window open while using it. Press Ctrl+C in that window to stop it.
2. Double-click **Set admin password.cmd**. Enter your chosen password twice. Characters stay hidden as you type. Running this file again lets you reset the local password.
3. Visit [the dashboard](http://127.0.0.1:5173/admin/) and sign in as **chetan**. Each installation starts without an admin account until you run step 2.

## Manage your portfolio

- Edit **Profiles** to change the introduction, bio, skills and social links.
- Use **Tools and components** to edit the [Tools page](http://127.0.0.1:5173/tools/). Select a category and icon, add a short explanation, and tick **Published**. The Spark-E category is for selected core components from the [Robotic Sir catalogue](https://roboticsir.com/store/documents/spark-e/catalogue). Other boards and sensors have separate categories.
- The sun or moon button changes the colour theme for both public pages. It follows the device setting until a visitor chooses a theme in that browser.
- Use **Experiences** and **Projects** to add or reorder items. Choose Software or Electronics for each project. Lower positions appear first within the category. Tick **Published** to make an item visible. Choose a built-in demo or add a website or repository link.
- The gallery contains eleven browser demos and a link to TOGX. The weather app sends city searches to Open-Meteo for geocoding and forecasts. The electronics demos simulate inputs locally. There is no physical sensor connection. Task lists and timer state stay in the visitor’s browser.
- Check **Messages** to read submissions, mark them as read or delete them. Open a message to reply from your own email app. The site does not send automatic email notifications.
- Replace `output/pdf/Chetan-Balpande-CV.pdf` to update the CV, then restart the server to refresh the static files.

## Storage

On Windows the default database is `%LOCALAPPDATA%\ChetanPortfolio\portfolio.sqlite3`. This folder also contains the site key, Python environment and collected static files. Copies of the project under one Windows user share that location by default. Set `PORTFOLIO_DATA` to another private directory for a separate installation. Back up the database while the server is stopped. Keep the database, key and backups private. The source ZIP includes the initial public content only.

## Development

With a Python virtual environment active, use the following commands from the project directory.

```sh
python -m pip install -r requirements.txt
python serve.py --owner
python serve.py
```

Run `python manage.py test` for backend tests. The launcher applies migrations and collects static files. For development with auto-reload, use `python manage.py runserver 127.0.0.1:5173` after initial setup.

## Hosting

The local launcher listens only on the loopback address. This repository supports both **Vercel (Fluid Compute)** (via `vercel.json` + `pyproject.toml`) and persistent-disk/container Python hosts (via `Procfile` + `Dockerfile`).

- **Vercel:** Connect **Neon Postgres** (`DATABASE_URL`/`POSTGRES_URL`) and **Upstash Redis** (`REDIS_URL`/`KV_URL`) from the Vercel Marketplace, set `PORTFOLIO_SECRET_KEY`, run `migrate --noinput` + `createsuperuser` against the Postgres database, and deploy. See [DEPLOYMENT.md](DEPLOYMENT.md) for the exact commands.
- **Persistent-Disk / Container Hosts:** Mount persistent storage for `PORTFOLIO_DATA`, set `PORTFOLIO_HOSTS`, `PORTFOLIO_SECRET_KEY`, `PORTFOLIO_HTTPS=1`, and `PORTFOLIO_TRUSTED_PROXIES=1`, run migrations and `collectstatic`, and serve `portfolio.wsgi:application` (see [DEPLOYMENT.md](DEPLOYMENT.md) and `.env.example`).

Use `/health/` for readiness checks, and back up SQLite safely with `python manage.py backup_db` or PostgreSQL snapshots. The contact form limits requests per client IP to 5 valid messages and 15 POST attempts per 10 minutes, and admin login throttles repeated failed attempts.
