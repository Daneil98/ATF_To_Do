import email
import hmac
import logging
import threading

from django.core.checks import messages

from django.core.checks import messages

from axes.handlers.proxy import AxesProxyHandler
from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import ForgotPasswordForm, LoginForm, RegistrationForm, ResetPasswordForm
from .models import User, List, Item 

logger = logging.getLogger(__name__)
# Create your views here.




def register_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data["first_name"]
            password = form.cleaned_data["password1"]

            # Anti-enumeration: always show the same success message
            try:
                user = User.objects.get(username=username)
                if user.is_active:
                    logger.debug("Registration attempt for an existing active account;")
                    messages.error(request, "An account with this username already exists. Please log in or reset your password.")
                else:
                    user.username = username
                    user.set_password(password)
                    user.save(update_fields=[
                        "username", "password"
                    ])
                    logger.debug("Registration for an unverified account")
            except User.DoesNotExist:
                logger.debug("Registration created a new account; sending OTP.")
                user = User.objects.create_user(
                    username=username,
                    password=password,
                )
            request.session.modified = True

    else:
        form = RegistrationForm()

    return render(request, "register.html", {"form": form})


# Login


def login_view(request):


    if request.method == "POST":
        form = LoginForm(request.POST)
        username_value = request.POST.get("username", "").strip().lower()

        # Check axes lockout before touching the DB
        if AxesProxyHandler.is_locked(request, {"username": username_value}):
            error = "Too many failed attempts. Your account is locked for 1 hour."
        elif form.is_valid():
            email = form.cleaned_data["email"]
            password = form.cleaned_data["password"]

            user = authenticate(request, username=email, password=password)

            if user is not None:
                # Session fixation protection
                request.session.cycle_key()
                login(request, user)
                next_url = request.GET.get("next") or ""
                if next_url and url_has_allowed_host_and_scheme(
                    next_url,
                    allowed_hosts={request.get_host()},
                    require_https=request.is_secure(),
                ):
                    return redirect(next_url)

                return redirect("dashboard")
            else:
                # Distinguish: locked (axes just tripped) vs wrong credentials
                # vs unverified account
                if AxesProxyHandler.is_locked(request, {"username": username_value}):
                    error = "Too many failed attempts. Your account is locked for 1 hour."
                else:
                    # Check if the user exists but is unverified — give a helpful
                    # (but non-revealing) nudge
                    try:
                        candidate = User.objects.get(username=username_value)
                        if not candidate.is_active:
                            unverified = True
                            error = "Your account has not been verified yet."
                        else:
                            error = "Invalid username or password."
                    except User.DoesNotExist:
                        error = "Invalid username or password."
        else:
            error = "Please enter a valid username and password."

    return render(
        request,
        "auth/login.html",
        {"error": error, "username_value": username_value, "unverified": unverified},
    )



# Logout  (POST only to prevent CSRF-based forced logout)

@require_POST
@login_required
def logout_view(request):
    logout(request)
    return redirect("login")


# Core List Functionality Views

@login_required
def create_list_view(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        if name:
            new_list = List.objects.create(name=name, owner=request.user)
            return redirect("list_detail", list_id=new_list.id)
    return render(request, "core/create_list.html")


@login_required
def list_detail_view(request, list_id):
    try:
        todo_list = List.objects.get(id=list_id, owner=request.user)
        item_list = todo_list.items.all()
        count = item_list.count()
    except List.DoesNotExist:
        return redirect("dashboard")

    if request.method == "POST":
        item_name = request.POST.get("item_name", "").strip()
        if item_name:
            Item.objects.create(list=todo_list, name=item_name)
            return redirect("list_detail", list_id=list_id)

    return render(request, "core/list_detail.html", {"list": todo_list, "items": item_list, "count": count})


@login_required
def delete_list_view(request, list_id):
    try:
        todo_list = List.objects.get(id=list_id, owner=request.user)
        todo_list.delete()
    except List.DoesNotExist:
        pass
    return redirect("dashboard")



# Core Item Functionality Views

@login_required
def create_item_view(request, list_id):
    try:
        todo_list = List.objects.get(id=list_id, owner=request.user)
    except List.DoesNotExist:
        return redirect("dashboard")

    if request.method == "POST":
        item_name = request.POST.get("item_name", "").strip()
        if item_name:
            Item.objects.create(list=todo_list, name=item_name)
            return redirect("list_detail", list_id=list_id)

    return render(request, "core/create_item.html", {"list": todo_list})



@login_required
def edit_item_view(request, list_id, item_id):
    try:
        todo_list = List.objects.get(id=list_id, owner=request.user)
        item = Item.objects.get(id=item_id, list=todo_list)
    except (List.DoesNotExist, Item.DoesNotExist):
        return redirect("dashboard")

    if request.method == "POST":
        item_name = request.POST.get("item_name", "").strip()
        if item_name:
            item.name = item_name
            item.save()
            return redirect("list_detail", list_id=list_id)

    return render(request, "core/edit_item.html", {"list": todo_list, "item": item})


