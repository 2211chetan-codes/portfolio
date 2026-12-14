import json
import os
import subprocess
import sys
import tempfile
from datetime import timedelta
from io import StringIO
from pathlib import Path

from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from .models import Experience, Message, Profile, Project, Tool


class PortfolioTests(TestCase):
    def setUp(self):
        cache.clear()
        self.fields = {"name": "Example", "email": "reader@example.org", "message": "Hello Chetan!"}

    def test_home_content(self):
        response = self.client.get("/")
        self.assertContains(response, "Ramdeobaba University")
        self.assertContains(response, 'data-open="signal"')
        self.assertContains(response, 'data-open="logic"')
        self.assertNotContains(response, "Download CV")
        self.assertNotContains(response, "Chetan-Balpande-CV.pdf")
        self.assertIsNone(finders.find("cv/Chetan-Balpande-CV.pdf"))

    def test_tools_inventory(self):
        self.assertContains(self.client.get("/"), 'href="/tools/"')
        response = self.client.get("/tools/")
        self.assertContains(response, 'class="tool-entry"', count=33)
        self.assertNotContains(response, 'https://roboticsir.com/store/documents/spark-e/catalogue')
        groups = {category.value: entries for category, entries in response.context["groups"]}
        self.assertEqual(len(groups["kit"]), 16)
        modules = {tool.name for tool in groups["modules"]}
        self.assertTrue({"OLED display", "NTC thermistor", "MPU6050"} <= modules)
        for tool in Tool.objects.all():
            self.assertContains(response, f'id="icon-{tool.icon}"')

    def test_project_gallery(self):
        response = self.client.get("/")
        self.assertEqual(response.context["project_count"], 12)
        self.assertEqual({label.value: len(items) for label, items in response.context["project_groups"]},
                         {"software": 6, "electronics": 6})
        self.assertContains(response, 'href="https://togx.vercel.app/"')
        for project in Project.objects.exclude(demo=""):
            self.assertContains(response, f'data-open="{project.demo}"', count=1)
            self.assertContains(response, f'id="{project.demo}"', count=1)

    def test_project_category_filter_when_one_group_hidden(self):
        Project.objects.filter(category="software").update(published=False)
        response = self.client.get("/")
        self.assertNotContains(response, 'data-show="software"')
        self.assertNotContains(response, 'data-open="weather"')
        self.assertContains(response, 'data-open="station"')

    def test_unpublished_tools_are_hidden(self):
        Tool.objects.filter(category="kit").update(published=False)
        response = self.client.get("/tools/")
        self.assertNotContains(response, 'data-filter="kit"')
        self.assertNotContains(response, "LM7805")
        self.assertContains(response, "ESP32")

    def test_contact_and_inbox(self):
        response = self.client.post("/contact/", self.fields, HTTP_ACCEPT="application/json")
        self.assertEqual(response.status_code, 201)
        message = Message.objects.get()
        self.assertEqual(message.message, self.fields["message"])
        self.assertFalse(message.read)
        self.assertNotContains(self.client.get("/"), message.email)
        self.assertEqual(self.client.get("/admin/portfolio/message/").status_code, 302)
        self.client.force_login(get_user_model().objects.create_superuser("owner"))
        self.assertContains(self.client.get("/admin/portfolio/message/"), message.email)

    def test_invalid_submission(self):
        for key, value in [("name", "   "), ("message", "x" * 3001), ("email", "bad")]:
            response = self.client.post("/contact/", {**self.fields, key: value}, HTTP_ACCEPT="application/json")
            self.assertEqual(response.status_code, 400)
            self.assertIn(key, response.json()["errors"])
        self.assertFalse(Message.objects.exists())

    def test_submission_with_csrf_and_no_javascript(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post("/contact/", self.fields).status_code, 403)
        client.get("/")
        response = client.post("/contact/", {
            **self.fields, "csrfmiddlewaretoken": client.cookies["csrftoken"].value,
        })
        self.assertRedirects(response, "/#contact")
        self.assertEqual(Message.objects.count(), 1)

    def test_contact_limit(self):
        for _ in range(5):
            self.assertEqual(self.client.post("/contact/", self.fields).status_code, 302)
        self.assertEqual(self.client.post("/contact/", self.fields).status_code, 429)
        self.assertEqual(Message.objects.count(), 5)

    def test_publishing_and_edits(self):
        project = Project.objects.create(title="Example project", technologies="Python", summary="Overview")
        self.assertNotContains(self.client.get("/"), project.title)
        project.published = True
        with self.assertRaises(ValidationError):
            project.full_clean()
        project.website = "https://example.org/"
        project.full_clean()
        project.save()
        Profile.objects.update(headline="Updated profile")
        Experience.objects.filter(category="Education").update(published=False)
        response = self.client.get("/")
        self.assertContains(response, project.title)
        self.assertContains(response, "Updated profile")
        self.assertNotContains(response, "B.Tech in Electronics")

    def test_security_headers_and_csp_nonce(self):
        response = self.client.get("/")
        csp = response.headers.get("Content-Security-Policy", "")
        self.assertIn("default-src 'self'", csp)
        self.assertIn("'nonce-", csp)
        self.assertNotIn("'unsafe-inline'", csp)
        self.assertEqual(
            response.headers.get("Permissions-Policy"),
            "camera=(), microphone=(), geolocation=(), payment=(), usb=()",
        )

    def test_contact_multi_accept_and_invalid_burst_limit(self):
        response = self.client.post(
            "/contact/", self.fields, HTTP_ACCEPT="application/json, text/plain, */*"
        )
        self.assertEqual(response.status_code, 201)
        self.assertIn("application/json", response.headers["Content-Type"])

        statuses = [
            self.client.post(
                "/contact/", {**self.fields, "email": "invalid"}, HTTP_ACCEPT="application/json"
            ).status_code
            for _ in range(16)
        ]
        self.assertIn(429, statuses)

    def test_untrusted_forwarded_for_cannot_bypass_rate_limit(self):
        for idx in range(5):
            resp = self.client.post("/contact/", self.fields, HTTP_X_FORWARDED_FOR=f"203.0.113.{idx}")
            self.assertEqual(resp.status_code, 302)
        blocked = self.client.post("/contact/", self.fields, HTTP_X_FORWARDED_FOR="203.0.113.99")
        self.assertEqual(blocked.status_code, 429)

    def test_admin_login_rate_limiting(self):
        get_user_model().objects.create_superuser("owner", "owner@example.test", "StrongPass!234")
        for _ in range(5):
            resp = self.client.post("/admin/login/", {"username": "owner", "password": "wrong"})
            self.assertEqual(resp.status_code, 200)
        throttled = self.client.post("/admin/login/", {"username": "owner", "password": "wrong"})
        self.assertEqual(throttled.status_code, 429)

    def test_https_reverse_proxy_csrf(self):
        client = Client(enforce_csrf_checks=True)
        with override_settings(
            ALLOWED_HOSTS=["portfolio.example.test"],
            SESSION_COOKIE_SECURE=True,
            CSRF_COOKIE_SECURE=True,
            SECURE_PROXY_SSL_HEADER=("HTTP_X_FORWARDED_PROTO", "https"),
            CSRF_TRUSTED_ORIGINS=["https://portfolio.example.test"],
        ):
            client.get("/", HTTP_HOST="portfolio.example.test", HTTP_X_FORWARDED_PROTO="https")
            token = client.cookies["csrftoken"].value
            resp = client.post(
                "/contact/",
                {**self.fields, "csrfmiddlewaretoken": token},
                HTTP_HOST="portfolio.example.test",
                HTTP_ORIGIN="https://portfolio.example.test",
                HTTP_REFERER="https://portfolio.example.test/",
                HTTP_X_FORWARDED_PROTO="https",
                HTTP_ACCEPT="application/json",
            )
            self.assertEqual(resp.status_code, 201)

    def test_seo_health_and_error_resilience(self):
        health = self.client.get("/health/")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json(), {"status": "ok"})

        robots = self.client.get("/robots.txt")
        self.assertEqual(robots.status_code, 200)
        self.assertContains(robots, "Disallow: /admin/")

        sitemap = self.client.get("/sitemap.xml")
        self.assertEqual(sitemap.status_code, 200)
        self.assertContains(sitemap, "/tools/")

        self.assertEqual(self.client.get("/favicon.ico").status_code, 301)
        self.assertEqual(self.client.get("/missing-route-check/").status_code, 404)

        Profile.objects.all().delete()
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_message_clean_rejects_whitespace(self):
        msg = Message(name="   ", email="a@example.org", message="   ")
        with self.assertRaises(ValidationError):
            msg.full_clean()
        resp = self.client.post("/contact/", {**self.fields, "name": "A" * 81}, HTTP_ACCEPT="application/json")
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(len(resp.json()["errors"]["name"]), 1)

    def test_privacy_notice_and_no_pii_in_contact_logs(self):
        self.assertContains(self.client.get("/"), "stored in the private site inbox only")
        with self.assertLogs("portfolio", level="INFO") as logs:
            resp = self.client.post("/contact/", self.fields, HTTP_ACCEPT="application/json")
        self.assertEqual(resp.status_code, 201)
        joined = "\n".join(logs.output)
        self.assertNotIn(self.fields["email"], joined)
        self.assertNotIn(self.fields["message"], joined)

    def test_trusted_proxy_ip_extraction(self):
        with override_settings(TRUSTED_PROXY_COUNT=1):
            for _ in range(5):
                resp = self.client.post("/contact/", self.fields, HTTP_X_FORWARDED_FOR="198.51.100.10")
                self.assertEqual(resp.status_code, 302)
            blocked = self.client.post("/contact/", self.fields, HTTP_X_FORWARDED_FOR="198.51.100.10")
            self.assertEqual(blocked.status_code, 429)
            other_client = self.client.post("/contact/", self.fields, HTTP_X_FORWARDED_FOR="198.51.100.11")
            self.assertEqual(other_client.status_code, 302)

    def test_prune_messages_dry_run_and_apply(self):
        old_read = Message.objects.create(name="Old", email="old@example.org", message="Old read", read=True)
        old_unread = Message.objects.create(name="Unread", email="u@example.org", message="Unread", read=False)
        cutoff = timezone.now() - timedelta(days=200)
        Message.objects.filter(pk__in=[old_read.pk, old_unread.pk]).update(received=cutoff)

        out = StringIO()
        call_command("prune_messages", days=180, stdout=out)
        self.assertIn("Dry run: 1 read message(s)", out.getvalue())
        self.assertEqual(Message.objects.count(), 2)

        call_command("prune_messages", days=180, apply=True, stdout=StringIO())
        self.assertFalse(Message.objects.filter(pk=old_read.pk).exists())
        self.assertTrue(Message.objects.filter(pk=old_unread.pk).exists())

    def test_backup_db_command_on_file_sqlite(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_file = Path(tmp) / "test.sqlite3"
            bak_file = Path(tmp) / "backup.sqlite3"
            import sqlite3
            conn = sqlite3.connect(db_file)
            conn.execute("CREATE TABLE t (x INT)")
            conn.execute("INSERT INTO t VALUES (42)")
            conn.commit()
            conn.close()
            with override_settings(
                DATA_DIR=Path(tmp),
                STATIC_ROOT=Path(tmp) / "static",
                DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": db_file}},
            ):
                out = StringIO()
                call_command("backup_db", output=str(bak_file), stdout=out)
                self.assertIn("Backup verified (ok)", out.getvalue())
                bconn = sqlite3.connect(bak_file)
                self.assertEqual(bconn.execute("SELECT x FROM t").fetchone()[0], 42)
                bconn.close()

    def test_vercel_postgres_redis_env_configuration(self):
        script = (
            "import json, portfolio.settings as s; "
            "print(json.dumps({"
            "'hosts': s.ALLOWED_HOSTS, "
            "'csrf': s.CSRF_TRUSTED_ORIGINS, "
            "'https': s.HTTPS_ENABLED, "
            "'proxies': s.TRUSTED_PROXY_COUNT, "
            "'static_root': str(s.STATIC_ROOT), "
            "'db_engine': s.DATABASES['default']['ENGINE'], "
            "'db_host': s.DATABASES['default']['HOST'], "
            "'conn_max_age': s.DATABASES['default']['CONN_MAX_AGE'], "
            "'no_cursors': s.DATABASES['default']['DISABLE_SERVER_SIDE_CURSORS'], "
            "'cache_backend': s.CACHES['default']['BACKEND']"
            "}))"
        )
        env = {
            **os.environ,
            "VERCEL": "1",
            "VERCEL_URL": "preview-123.vercel.app",
            "VERCEL_BRANCH_URL": "branch-abc.vercel.app",
            "VERCEL_PROJECT_PRODUCTION_URL": "chetan.vercel.app",
            "PORTFOLIO_SECRET_KEY": "vercel-test-secret-key-at-least-thirty-two-chars-long",
            "POSTGRES_URL": "postgresql://neondb_owner:pass@ep-pooled.neon.tech/neondb?sslmode=require",
            "DATABASE_URL_UNPOOLED": "postgresql://neondb_owner:pass@ep-direct.neon.tech/neondb?sslmode=require",
            "KV_URL": "rediss://default:token@upstash.io:6379",
        }
        res = subprocess.run(
            [sys.executable, "-c", script],
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(res.stdout.strip().splitlines()[-1])
        self.assertTrue(data["https"])
        self.assertEqual(data["proxies"], 1)
        self.assertTrue(data["static_root"].endswith("staticfiles"))
        self.assertIn("chetan.vercel.app", data["hosts"])
        self.assertIn("https://preview-123.vercel.app", data["csrf"])
        self.assertEqual(data["db_engine"], "django.db.backends.postgresql")
        self.assertEqual(data["db_host"], "ep-pooled.neon.tech")
        self.assertEqual(data["conn_max_age"], 0)
        self.assertTrue(data["no_cursors"])
        self.assertEqual(data["cache_backend"], "django.core.cache.backends.redis.RedisCache")

        res_direct = subprocess.run(
            [sys.executable, "-c", "import portfolio.settings as s; print(s.DATABASES['default']['HOST'])"],
            env={**env, "PORTFOLIO_DIRECT_DB": "1"},
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(res_direct.stdout.strip().splitlines()[-1], "ep-direct.neon.tech")

        # Verify WSGI entrypoint (app & application) boots cleanly when VERCEL=1
        wsgi_env = {k: v for k, v in env.items() if k not in ("POSTGRES_URL", "DATABASE_URL_UNPOOLED", "KV_URL")}
        res_wsgi = subprocess.run(
            [sys.executable, "-c", "import portfolio.wsgi as w; print(callable(w.app) and w.app is w.application)"],
            env=wsgi_env,
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(res_wsgi.stdout.strip().splitlines()[-1], "True")
