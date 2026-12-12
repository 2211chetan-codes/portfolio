from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.test import Client, TestCase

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
        self.assertContains(response, "/static/cv/Chetan-Balpande-CV.pdf")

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
