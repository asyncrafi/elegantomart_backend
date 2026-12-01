from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, AuthIdentity, Device, ConsentLog


@admin.register(User)
class SettleUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Settle", {"fields": ("admin_role", "paused", "deleted_at")}),)
    list_display = ("username", "email", "admin_role", "is_staff", "paused")


admin.site.register(AuthIdentity)
admin.site.register(Device)
admin.site.register(ConsentLog)
