from django.contrib import admin
from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("tools/", views.tools, name="tools"),
    path("contact/", views.contact, name="contact"),
    path("admin/", admin.site.urls),
]
