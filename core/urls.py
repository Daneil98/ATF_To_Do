from django.urls import path
import views

urlpatterns = [
    # Public pages
    path("", views.index, name="index"),
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    
    path("forgot-password/", views.forgot_password_view, name="forgot_password"),
    path("reset-password/<uidb64>/<token>/", views.reset_password_view, name="reset_password"),
    
    path("dashboard/", views.dashboard_view, name="dashboard"), 
    path("dashboard/<uuid:list_id>/", views.list_detail_view, name="list_detail"),
    path("dashboard/<uuid:list_id>/delete/", views.delete_list_view, name="delete_list"),
    path("dashboard/<uuid:list_id>/create-item/", views.create_item_view, name="create_item"),
    path("dashboard/create-list/", views.create_list_view, name="create_list"),
    path("dashboard/<uuid:list_id>/item/<uuid:item_id>/delete/", views.delete_item_view, name="delete_item"),
    path("dashboard/<uuid:list_id>/item/<uuid:item_id>/toggle-completion/", views.toggle_item_completion_view, name="toggle_item_completion"),
    path("dashboard/<uuid:list_id>/item/<uuid:item_id>/edit/", views.edit_item_view, name="edit_item"),
    
    
    path

]