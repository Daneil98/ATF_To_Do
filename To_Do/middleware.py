import time

from django.conf import settings
from django.contrib.auth import logout
from django.http import HttpResponse


class HealthCheckMiddleware:
    """Answer platform health probes before Django inspects the request.

    Must sit FIRST in MIDDLEWARE. Container platforms (DigitalOcean App Platform,
    Kubernetes) dial the container directly by IP over plain HTTP, so a probe
    routed through the normal stack would hit two walls: ALLOWED_HOSTS rejects the
    bare IP as a DisallowedHost (400), and with DEBUG=False SECURE_SSL_REDIRECT
    301s it to https. Both read as "unhealthy" and the deploy is rolled back.

    Returning here short-circuits both, because neither check has run yet. It also
    deliberately touches no database or session state — a transient DB blip should
    not cascade into a failed deployment.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path in ('/healthz', '/healthz/'):
            return HttpResponse('ok', content_type='text/plain')
        return self.get_response(request)


class AbsoluteSessionTimeoutMiddleware:
    """Force a logout N hours after login, regardless of activity.

    Django's SESSION_COOKIE_AGE is a single knob — with SESSION_SAVE_EVERY_REQUEST
    it gives a *sliding idle* timeout (24h here) that can renew forever while the
    user stays active. This middleware adds the missing *absolute* cap on top: it
    stamps the login time in the session on the first authenticated request and, once
    MAX_AGE_SECONDS has passed since then, logs the user out no matter how active
    they've been. After logout the request continues as anonymous, so @login_required
    views bounce it to /welcome/.
    """

    MAX_AGE_SECONDS = 24 * 60 * 60  # 24 hours — keep in sync with the settings.py comment
    _KEY = '_session_started'

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            now = int(time.time())
            started = request.session.get(self._KEY)
            if started is None:
                # First request after login — start the absolute clock.
                request.session[self._KEY] = now
            elif now - started > self.MAX_AGE_SECONDS:
                logout(request)   # clears the session; request proceeds anonymous
        return self.get_response(request)


class ContentSecurityPolicyMiddleware:
    """Set a Content-Security-Policy header on every response.

    'unsafe-inline' for script/style is required because the templates use
    many inline <script> blocks (TipTap, Alpine, HTMX initialisation, Chart.js).
    'unsafe-eval' is required by Alpine's CDN build. The policy still provides
    meaningful protection:
      - Blocks scripts from unknown external origins (the two CDNs below are
        pinned and SRI-verified)
      - media/img/connect are scoped to the storage hosts, NOT a blanket
        `https:` — a blanket img-src is an outbound exfiltration channel
      - frame-ancestors 'none' prevents clickjacking
      - form-action 'self' prevents form hijacking
      - object-src 'none' blocks Flash / plugin injection
      - base-uri 'self' prevents <base> tag injection
    """

    _SCRIPT = "'self' 'unsafe-inline' 'unsafe-eval' https://unpkg.com https://cdn.jsdelivr.net"
    _STYLE = "'self' 'unsafe-inline' https://fonts.googleapis.com"

    def __init__(self, get_response):
        self.get_response = get_response
        self._policy = self._build_policy()

    @staticmethod
    def _storage_hosts():
        # Object delivery hosts: R2's public/S3 endpoints plus the configured
        # CDN domain. Kept in one place so img/media/connect all agree.
        hosts = ["https://*.r2.dev", "https://*.r2.cloudflarestorage.com"]
        custom = (getattr(settings, 'AWS_S3_CUSTOM_DOMAIN', '') or '').strip()
        if custom:
            host = custom.split('://', 1)[-1].rstrip('/')
            if host:
                hosts.append(f'https://{host}')
        return " ".join(dict.fromkeys(hosts))

    def _build_policy(self):
        storage = self._storage_hosts()
        return " ".join([
            "default-src 'self';",
            f"script-src {self._SCRIPT};",
            f"style-src {self._STYLE};",
            "font-src 'self' https://fonts.gstatic.com;",
            f"img-src 'self' data: blob: {storage};",
            f"media-src 'self' blob: {storage};",
            f"connect-src 'self' {storage};",
            "frame-ancestors 'none';",
            "frame-src 'none';",
            "base-uri 'self';",
            "form-action 'self';",
            "object-src 'none';",
            "worker-src 'self' blob:;",
        ])

    def __call__(self, request):
        response = self.get_response(request)
        response.setdefault("Content-Security-Policy", self._policy)
        return response
