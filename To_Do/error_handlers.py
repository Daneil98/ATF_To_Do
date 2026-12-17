"""Friendly, status-preserving error handlers.

In production (DEBUG=False) Django would otherwise show bare 403/404/500 pages. We
never want a raw error page to reach a user: instead we flash an explanation and
bounce them to the dashboard.

Crucially we PRESERVE the original HTTP status code. The security test suite asserts
403/404 on permission/lookup failures, and returning a 302 redirect would break that
contract. So a normal request gets the original status with a tiny body that
client-redirects to the dashboard; an HTMX request gets an HX-Redirect header (HTMX
turns that into a full-page navigation).
"""

from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import render

DASHBOARD_URL = '/dashboard/'

_MESSAGES = {
    400: "That request didn't look right, so we brought you back to your dashboard.",
    403: "You don't have access to that page.",
    404: "We couldn't find that page.",
    # Don't promise "the team has been notified" — nothing pushes an alert; the
    # traceback only lands in the logs (see settings.LOGGING).
    500: "Something went wrong on our end. Please try again in a moment.",
}


def _friendly(request, status):
    # Best-effort flash message never let the error handler itself raise (a 500
    # handler that throws would fall back to Django's bare 500 page).
    try:
        messages.warning(request, _MESSAGES.get(status, _MESSAGES[404]))
    except Exception:
        pass

    # HTMX: swapping an error into a partial would be jarring; force a full redirect.
    if getattr(request, 'htmx', False):
        resp = HttpResponse(status=status)
        resp['HX-Redirect'] = DASHBOARD_URL
        return resp

    # Normal request: keep the status code, but the body immediately sends the
    # browser to the dashboard. Tests still observe 403/404/etc.
    return render(request, 'errors/redirect.html', {'target': DASHBOARD_URL}, status=status)


def handler400(request, exception=None):
    return _friendly(request, 400)


def handler403(request, exception=None):
    return _friendly(request, 403)


def handler404(request, exception=None):
    return _friendly(request, 404)


def handler500(request):
    return _friendly(request, 500)


def csrf_failure(request, reason=''):
    # CSRF failures render their own 403 page by default; route them through the
    # same friendly redirect.
    return _friendly(request, 403)
