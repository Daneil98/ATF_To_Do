import logging

from django.contrib import messages
from axes.handlers.proxy import AxesProxyHandler
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render, get_object_or_404
from django.urls import reverse
from django.db import IntegrityError
from django.db.models import Q, Count
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST, require_GET, require_http_methods
from django_htmx.http import HttpResponseClientRedirect, reswap, retarget, trigger_client_event

from .forms import ItemForm, ListForm, RegistrationForm, LoginForm
from .models import User, List, Item 


logger = logging.getLogger(__name__)

LOCKED_MESSAGE = "Too many failed attempts. Your account is locked for 1 hour."
# Create your views here.


# HELPERS
def _user_lists(user):
    """List queries should go through this as it scopes to the owner and adds counts."""
    return List.objects.filter(owner=user).annotate(
        open_count=Count("items", filter=Q(items__is_completed=False)),
        item_count=Count("items"),
        overdue_count=Count("items", filter=Q(
            items__is_completed=False, items__due_date__lt=timezone.localdate(),
        )),
    )
    

def _get_list(request, list_id):
    """Get a list by its ID and ensure it belongs to the current user.
    Goes through _user_lists so templates get open_count / item_count."""
    return get_object_or_404(_user_lists(request.user), id=list_id)


def _get_item(request, list_id, item_id):
    return get_object_or_404(Item, id=item_id, list_id=list_id, list__owner=request.user)


def _context(request):
    """Determines where a list action is from: a dashboard row or a list detail page. Used to decide what to return after an action."""
    return "detail" if request.GET.get("ctx", request.POST.get("ctx")) == "detail" else "row"


def _list_template(ctx):
    return "core/partials/list_title.html" if ctx == "detail" else "core/partials/list_row.html"


def _render_items(request, list_id):
    todo_list = _get_list(request, list_id)
    
    return render(request, "core/partials/items_update.html", {
        "todo_list": todo_list,
        "items": todo_list.items.all()
    })
    
    

# AUTHENTICATION VIEWS

def index(request):
    return redirect("dashboard" if request.user.is_authenticated else "login")


@require_http_methods(["GET", "POST"])
def register_view(request):
    
    if request.user.is_authenticated:
        return redirect("dashboard")

    duplicate = False
    if request.method == "POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data["username"]
            password = form.cleaned_data["password1"]

            #Check if username already exists
            if User.objects.filter(username__iexact=username).exists():
                duplicate = True
            else:
                try:
                    user = User.objects.create_user(username=username, password=password)
                except IntegrityError:  #A user signed up with the same username before you could create it
                    duplicate = True
                else:
                    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
                    return redirect("dashboard")
    else:
        form = RegistrationForm()

    return render(request, "auth/register.html", {"form": form, "duplicate": duplicate})



@require_http_methods(["GET", "POST"])
def login_view(request):
    
    if request.user.is_authenticated:
        return redirect("dashboard")
    
    error = None
    next_url = request.POST.get("next") or request.GET.get("next") or ""

    if request.method == "POST":
        form = LoginForm(request.POST)

        if form.is_valid():
            username = form.cleaned_data["username"]
            password = form.cleaned_data["password"]

            if AxesProxyHandler.is_locked(request, {"username": username}):
                error = LOCKED_MESSAGE
            else:
                user = authenticate(request, username=username, password=password)

                if user is not None:
                    # Session fixation protection
                    login(request, user)
                    if url_has_allowed_host_and_scheme(
                        next_url,
                        allowed_hosts={request.get_host()},
                        require_https=request.is_secure(),
                    ):
                        return redirect(next_url)

                    return redirect("dashboard")
                # Generic error message to avoid leaking information about which field is wrong.
                error = "Invalid username or password."
    else:
        form = LoginForm()

    return render(request, "auth/login.html", {"error": error, "next": next_url, "form": form})


@require_POST
@login_required
def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    
    return redirect("login")






# CORE LIST FUNCTIONALITY VIEWS

@login_required
@require_GET
def dashboard_view(request):
    return render(request, "core/dashboard.html", {
        "lists": _user_lists(request.user),
        "form": ListForm(),    
    })


@login_required
@require_POST
def create_list_view(request):
    form = ListForm(request.POST)
    
    if form.is_valid():
        name = form.cleaned_data["name"]
        List.objects.create(name=name, owner=request.user)
        
        if request.htmx:
            return render(request, "core/partials/list_create_success.html", {
                "lists": _user_lists(request.user),
                "form": ListForm(),
            })
            
        return redirect("dashboard")
    
    if request.htmx:
        response = render(request, "core/partials/new_list_form.html", {"form": form, "show": True})
        return retarget(reswap(response, "outerHTML"), "#new-list-form")

    messages.error(request, "List name cannot be empty.")
    return redirect("dashboard")



@login_required
@require_GET
def list_detail_view(request, list_id):
    todo_list = _get_list(request, list_id)

    return render(request, "core/list_detail.html", {
        "todo_list": todo_list, 
        "items": todo_list.items.all(),
    })
    

@login_required
@require_GET
def list_row_view(request, list_id):
    todo_list = _get_list(request, list_id)

    return render(request, _list_template(_context(request)), {
        "todo_list": todo_list,
    })
    


@login_required
@require_http_methods(["GET", "POST"])
def list_rename_view(request, list_id):
    todo_list = _get_list(request, list_id)
    ctx = _context(request)

    if request.method == "POST":
        form = ListForm(request.POST)
        
        if form.is_valid():
            todo_list.name = form.cleaned_data["name"]
            todo_list.save(update_fields=["name", "updated_at"])
            
            if not request.htmx:
                if ctx == "detail":
                    return redirect("list_detail", list_id=todo_list.id)
                return redirect("dashboard")
            
            return render(request, _list_template(ctx), {"todo_list": todo_list})
    else:
        form = ListForm(initial={"name": todo_list.name})

    return render(request, "core/partials/list_rename_form.html", {
        "todo_list": todo_list, "form": form, "ctx": ctx,
    })




@login_required
@require_http_methods(["GET", "POST"])
def delete_list_view(request, list_id):
    todo_list = _get_list(request, list_id)
    ctx = _context(request)
    
    # GET shows the confirmation; only POST deletes.
    if request.method == "GET":
        template = "core/partials/delete_list_modal.html" if request.htmx else "core/confirm_delete.html"
        return render(request, template, {"todo_list": todo_list, "ctx": ctx})
    
    name = todo_list.name
    todo_list.delete()
    
    if request.htmx and ctx == "row":
        return render(request, "core/partials/list_delete_success.html", {
            "lists": _user_lists(request.user),
        })
    
    messages.success(request, f"Deleted “{name}”.")
    
    if request.htmx:
        return HttpResponseClientRedirect(reverse("dashboard"))
    
    return redirect("dashboard")




# Core Item Functionality Views

@login_required
@require_POST
def create_item_view(request, list_id):
    todo_list = _get_list(request, list_id)
    form = ItemForm(request.POST)

    if form.is_valid():
        Item.objects.create(
            list=todo_list,
            name=form.cleaned_data["name"],
            description=form.cleaned_data["description"],
            due_date=form.cleaned_data["due_date"],
        )

        if request.htmx:
            # "itemAdded" tells app.js to clear and refocus the add input.
            return trigger_client_event(_render_items(request, list_id), "itemAdded")

        return redirect("list_detail", list_id=list_id)

    # Invalid input: show the first error (empty text, bad date, ...)
    first_error = next(iter(form.errors.values()))
    if request.htmx:
        response = render(request, "core/partials/field_error.html", {
            "error_id": "add-error", "errors": first_error,
        })
        return retarget(reswap(response, "outerHTML"), "#add-error")

    messages.error(request, first_error[0])
    return redirect("list_detail", list_id=list_id)
        


@login_required
@require_POST
def item_toggle_view(request, list_id, item_id):
    item = _get_item(request, list_id, item_id)
    item.is_completed = not item.is_completed
    item.save(update_fields=["is_completed", "updated_at"])
    
    if request.htmx:
        return _render_items(request, list_id)
    
    return redirect("list_detail", list_id=list_id)



@login_required
@require_POST
def item_delete_view(request, list_id, item_id):
    _get_item(request, list_id, item_id).delete()
    
    if request.htmx:
        return _render_items(request, list_id)
    
    return redirect("list_detail", list_id=list_id)



@login_required
@require_GET
def item_row_view(request, list_id, item_id):
    """Read-only item row. Used by Cancel / Esc when editing."""
    item = _get_item(request, list_id, item_id)
    
    return render(request, "core/partials/item_row.html", {"item": item})



@login_required
@require_http_methods(["POST", "GET"])
def edit_item_view(request, list_id, item_id):
    item = _get_item(request, list_id, item_id)
    
    if request.method == "POST":
        form = ItemForm(request.POST)
        
        if form.is_valid():
            old_due_date = item.due_date
            item.name = form.cleaned_data["name"]
            item.description = form.cleaned_data["description"]
            item.due_date = form.cleaned_data["due_date"]
            item.save(update_fields=["name", "description", "due_date", "updated_at"])

            if request.htmx:
                if item.due_date != old_due_date:
                    # Due date decides sort order: re-render the whole list.
                    return retarget(reswap(_render_items(request, list_id), "outerHTML"), "#items")
                return render(request, "core/partials/item_row.html", {"item": item})

            return redirect("list_detail", list_id=list_id)
    else:
        form = ItemForm(initial={
            "name": item.name,
            "description": item.description,
            "due_date": item.due_date,
        })
        
    return render(request, "core/partials/item_edit_form.html", {"item": item, "form": form})

