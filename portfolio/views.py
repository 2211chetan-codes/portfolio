from django import forms
from django.contrib import messages
from django.core.cache import cache
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_GET, require_POST

from .models import Experience, Message, Profile, Project, Tool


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


def page(request, form, status=200):
    projects = list(Project.objects.filter(published=True))
    groups = [
        (category, [project for project in projects if project.category == category])
        for category in Project.Category
    ]
    return render(request, "index.html", {
        "profile": Profile.objects.get(pk=1),
        "experience": Experience.objects.filter(published=True),
        "project_groups": [(category, entries) for category, entries in groups if entries],
        "project_count": len(projects),
        "form": form,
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
    return render(request, "tools.html", {
        "groups": [(category, entries) for category, entries in groups if entries],
        "on_tools": True,
    })


@require_POST
def contact(request):
    form = ContactForm(request.POST)
    wants_json = request.headers.get("Accept") == "application/json"
    status = 400
    if form.is_valid():
        key = "contact:" + request.META.get("REMOTE_ADDR", "unknown")
        cache.add(key, 0, timeout=600)
        if cache.incr(key) > 5:
            form.add_error(None, "Too many messages. Please wait ten minutes and try again.")
            status = 429
        else:
            form.save()
            confirmation = "Thanks! Your message is in my inbox."
            if wants_json:
                return JsonResponse({"confirmation": confirmation}, status=201)
            messages.success(request, confirmation)
            return redirect("/#contact")

    if wants_json:
        return JsonResponse({"errors": form.errors}, status=status)
    return page(request, form, status=status)
