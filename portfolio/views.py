import json
import logging
from xml.sax.saxutils import escape as xml_escape

from django import forms
from django.contrib import messages
from django.db import DatabaseError, connection
from django.http import HttpResponse, HttpResponsePermanentRedirect, JsonResponse
from django.shortcuts import redirect, render
from django.templatetags.static import static
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .models import Experience, Message, Profile, Project, Tool
from .security import get_client_ip, hit_rate_limit

logger = logging.getLogger("portfolio")

CONTACT_VALID_LIMIT = 5
CONTACT_BURST_LIMIT = 15
CONTACT_WINDOW_SECONDS = 600


def _safe_json_ld(payload):
    """Serialize JSON-LD safely for embedding inside a <script> tag."""
    raw = json.dumps(payload, ensure_ascii=False)
    return mark_safe(raw.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e"))


class ContactForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, label_suffix="", **kwargs)

    class Meta:
        model = Message
        fields = ("name", "email", "message")
        widgets = {
            "name": forms.TextInput(attrs={"autocomplete": "name", "placeholder": "Your name"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email", "placeholder": "you@example.com"}),
            "message": forms.Textarea(attrs={"rows": 4, "placeholder": "Tell me about your idea…"}),
        }


def _apply_aria_invalid(form):
    """Mark fields with server-side validation errors for assistive technologies."""
    for name in form.errors:
        if name in form.fields:
            form.fields[name].widget.attrs["aria-invalid"] = "true"


def page(request, form, status=200):
    profile = Profile.load()
    projects = list(Project.objects.filter(published=True))
    groups = [
        (category, [project for project in projects if project.category == category])
        for category in Project.Category
    ]
    person_ld = _safe_json_ld({
        "@context": "https://schema.org",
        "@type": "Person",
        "name": "Chetan Balpande",
        "description": profile.headline,
        "url": request.build_absolute_uri(reverse("home")),
        "sameAs": [u for u in (profile.github, profile.linkedin) if u],
    })
    return render(request, "index.html", {
        "profile": profile,
        "experience": Experience.objects.filter(published=True),
        "project_groups": [(category, entries) for category, entries in groups if entries],
        "project_count": len(projects),
        "form": form,
        "person_ld": person_ld,
    }, status=status)


@require_GET
def home(request):
    return page(request, ContactForm())


@require_GET
def tools(request):
    items = list(Tool.objects.filter(published=True))
    groups = [
        (category, [item for item in items if item.category == category])
        for category in Tool.Category
    ]
    tools_ld = _safe_json_ld({
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "Tools & components — Chetan Balpande",
        "description": "The boards, sensors, Spark-E components, engineering software and web technologies I know.",
        "url": request.build_absolute_uri(reverse("tools")),
    })
    return render(request, "tools.html", {
        "groups": [(category, entries) for category, entries in groups if entries],
        "on_tools": True,
        "tools_ld": tools_ld,
    })


@require_POST
def contact(request):
    form = ContactForm(request.POST)
    wants_json = "application/json" in request.headers.get("Accept", "").lower()
    ip = get_client_ip(request)
    status = 400

    # Rate-limit total POST burst attempts (including invalid/spam payloads).
    burst_allowed, _ = hit_rate_limit(f"contact_burst:{ip}", CONTACT_BURST_LIMIT, CONTACT_WINDOW_SECONDS)
    if not burst_allowed:
        logger.warning("Contact burst rate limit triggered for %s", ip)
        form.add_error(None, "Too many requests. Please wait ten minutes and try again.")
        status = 429
    elif form.is_valid():
        valid_allowed, _ = hit_rate_limit(f"contact:{ip}", CONTACT_VALID_LIMIT, CONTACT_WINDOW_SECONDS)
        if not valid_allowed:
            logger.warning("Contact submission rate limit triggered for %s", ip)
            form.add_error(None, "Too many messages. Please wait ten minutes and try again.")
            status = 429
        else:
            form.save()
            logger.info("Stored contact message")
            confirmation = "Thanks! Your message is in my inbox."
            if wants_json:
                return JsonResponse({"confirmation": confirmation}, status=201)
            messages.success(request, confirmation)
            return redirect("/#contact")

    _apply_aria_invalid(form)
    if wants_json:
        return JsonResponse({"errors": form.errors}, status=status)
    return page(request, form, status=status)


@require_http_methods(["GET", "HEAD"])
def health(request):
    """Lightweight readiness/health check verifying DB connectivity."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except DatabaseError:
        logger.exception("Health check database query failed")
        return JsonResponse({"status": "error"}, status=503, headers={"Cache-Control": "no-store"})
    return JsonResponse({"status": "ok"}, status=200, headers={"Cache-Control": "no-store"})


@require_http_methods(["GET", "HEAD"])
def robots_txt(request):
    """Serve robots.txt pointing crawlers to sitemap.xml and disallowing /admin/."""
    sitemap_url = request.build_absolute_uri(reverse("sitemap"))
    body = f"User-agent: *\nAllow: /\nDisallow: /admin/\nSitemap: {sitemap_url}\n"
    return HttpResponse(body, content_type="text/plain; charset=utf-8")


@require_http_methods(["GET", "HEAD"])
def sitemap_xml(request):
    """Serve XML sitemap for public routes."""
    urls = [request.build_absolute_uri(reverse("home")), request.build_absolute_uri(reverse("tools"))]
    entries = "".join(f"<url><loc>{xml_escape(u)}</loc></url>" for u in urls)
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"{entries}</urlset>"
    )
    return HttpResponse(xml, content_type="application/xml; charset=utf-8")


@require_http_methods(["GET", "HEAD"])
def favicon(request):
    """Redirect legacy /favicon.ico requests to the SVG mark icon."""
    return HttpResponsePermanentRedirect(static("assets/mark.svg"))
