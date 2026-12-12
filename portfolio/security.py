"""Shared security helpers for client IP resolution and cache-backed rate limiting."""
import ipaddress

from django.conf import settings
from django.core.cache import cache


def _normalize_ip(raw_ip):
    """Return a canonical IP string or 'unknown' if invalid."""
    candidate = (raw_ip or "").strip()
    if not candidate:
        return "unknown"
    try:
        return str(ipaddress.ip_address(candidate))
    except ValueError:
        return "unknown"


def get_client_ip(request):
    """Return the client IP, honoring X-Forwarded-For only for configured trusted proxies."""
    trusted_proxies = getattr(settings, "TRUSTED_PROXY_COUNT", 0)
    if trusted_proxies > 0:
        forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR", "")
        if forwarded_for:
            hops = [part.strip() for part in forwarded_for.split(",") if part.strip()]
            if hops:
                index = max(0, len(hops) - trusted_proxies)
                return _normalize_ip(hops[index])
    return _normalize_ip(request.META.get("REMOTE_ADDR", ""))


def hit_rate_limit(key, limit, window_seconds):
    """Increment a cache counter atomically and return (allowed, current_count)."""
    cache.add(key, 0, timeout=window_seconds)
    try:
        count = cache.incr(key)
    except ValueError:
        # Handle race where key expired between add() and incr().
        cache.add(key, 0, timeout=window_seconds)
        try:
            count = cache.incr(key)
        except ValueError:
            cache.set(key, 1, timeout=window_seconds)
            count = 1
    return count <= limit, count


def peek_rate_limit(key, limit):
    """Return True if the counter has already exceeded limit without incrementing it."""
    return (cache.get(key) or 0) >= limit
