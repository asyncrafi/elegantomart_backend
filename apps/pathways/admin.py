from django.contrib import admin
from apps.content.admin import BlockInline
from .models import Profession, Regulator, Pathway


@admin.register(Pathway)
class PathwayAdmin(admin.ModelAdmin):
    list_display = ("profession", "province", "regulator", "regulated", "needs_confirm", "status")
    list_filter = ("province", "regulated", "status")
    inlines = [BlockInline]


@admin.register(Profession)
class ProfessionAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "noc_code")
    search_fields = ("title",)


admin.site.register(Regulator)
