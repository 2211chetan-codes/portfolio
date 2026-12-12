"""Security response header enforcement and admin login throttling middleware."""
import logging

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse
from django.utils.csp import CSP

from .security import get_client_ip, hit_rate_limit, peek_rate_limit

security_logger = logging.getLogger("django.security")

ADMIN_LOGIN_LIMIT = 5
ADMIN_LOGIN_IP_LIMIT = 12
ADMIN_LOGIN_WINDOW = 600


class SecurityAndRateLimitMiddleware:
    """Apply Permissions-Policy, route-scoped CSP adjustments, and /admin/login/ throttling."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        is_admin_login_post = request.path == "/admin/login/" and request.method == "POST"
        ip = None
        user_key = None
        ip_key = None

        if is_admin_login_post:
            ip = get_client_ip(request)
            username = (request.POST.get("username") or "").strip().lower()[:150]
            user_key = f"admin_login_fail:{ip}:{username}"
            ip_key = f"admin_login_ip:{ip}"
            if peek_rate_limit(user_key, ADMIN_LOGIN_LIMIT) or peek_rate_limit(ip_key, ADMIN_LOGIN_IP_LIMIT):
                security_logger.warning("Throttled admin login attempt from %s", ip)
                return HttpResponse(
                    "Too many failed login attempts. Please wait ten minutes and try again.",
                    status=429,
                    content_type="text/plain; charset=utf-8",
                    headers={"Retry-After": str(ADMIN_LOGIN_WINDOW)},
                )

        response = self.get_response(request)

        # Allow Django Admin built-in inline <style> blocks without relaxing public route CSP.
        if request.path.startswith("/admin/") and getattr(settings, "SECURE_CSP", None):
            admin_csp = dict(settings.SECURE_CSP)
            admin_csp["style-src"] = [CSP.SELF, CSP.UNSAFE_INLINE]
            response._csp_config = admin_csp

        response.headers.setdefault(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=(), payment=(), usb=()",
        )

        if is_admin_login_post:
            if response.status_code == 302:
                cache.delete(user_key)
            elif response.status_code == 200:
                hit_rate_limit(user_key, ADMIN_LOGIN_LIMIT, ADMIN_LOGIN_WINDOW)
                hit_rate_limit(ip_key, ADMIN_LOGIN_IP_LIMIT, ADMIN_LOGIN_WINDOW)
                security_logger.warning("Failed admin login attempt from %s", ip)

        return response
