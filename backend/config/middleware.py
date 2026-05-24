from django.core.cache import cache
from django.http import JsonResponse
from django.utils import timezone


class RateLimitMiddleware:
    GLOBAL_LIMIT = 100
    AUTH_LIMIT = 10
    WINDOW = 60

    def __init__(self, get_response):
        self.get_response = get_response

    def _ip(self, request):
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return request.META.get("REMOTE_ADDR", "unknown")

    def _hit(self, key, limit):
        current = cache.get(key, 0)
        if current >= limit:
            return False
        if current == 0:
            cache.set(key, 1, self.WINDOW)
        else:
            cache.incr(key)
        return True

    def __call__(self, request):
        if request.path.startswith("/api/"):
            ip = self._ip(request)
            minute = int(timezone.now().timestamp() // self.WINDOW)
            if not self._hit(f"rl:g:{ip}:{minute}", self.GLOBAL_LIMIT):
                return JsonResponse({"detail": "Rate limit exceeded."}, status=429)
            if request.path.startswith("/api/auth/"):
                if not self._hit(f"rl:a:{ip}:{minute}", self.AUTH_LIMIT):
                    return JsonResponse({"detail": "Auth rate limit exceeded."}, status=429)
        return self.get_response(request)
