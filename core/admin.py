from django.contrib import admin
from .models import Item, List, User

# Register your models here.



@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("username", "is_active", "is_staff", "date_joined")
    search_fields = ("username",)
    fields = ("username", "is_active", "is_staff", "is_superuser")


class ItemInline(admin.TabularInline):
    model = Item
    extra = 0
    fields = ("name", "description", "due_date", "is_completed")


@admin.register(List)
class ListAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "created_at")
    search_fields = ("name", "owner__username")
    inlines = [ItemInline]