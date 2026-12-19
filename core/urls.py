from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),

    path("dashboard/", views.dashboard_view, name="dashboard"),
    path("dashboard/lists/new/", views.create_list_view, name="create_list"),
    path("dashboard/<uuid:list_id>/", views.list_detail_view, name="list_detail"),
    path("dashboard/<uuid:list_id>/row/", views.list_row_view, name="list_row"),
    path("dashboard/<uuid:list_id>/rename/", views.list_rename_view, name="rename_list"),
    path("dashboard/<uuid:list_id>/delete/", views.delete_list_view, name="delete_list"),

    path("dashboard/<uuid:list_id>/items/new/", views.create_item_view, name="create_item"),
    path("dashboard/<uuid:list_id>/item/<uuid:item_id>/", views.item_row_view, name="item_row"),
    path("dashboard/<uuid:list_id>/item/<uuid:item_id>/edit/", views.edit_item_view, name="edit_item"),
    path("dashboard/<uuid:list_id>/item/<uuid:item_id>/toggle/", views.item_toggle_view, name="toggle_item"),
    path("dashboard/<uuid:list_id>/item/<uuid:item_id>/delete/", views.item_delete_view, name="delete_item"),
]