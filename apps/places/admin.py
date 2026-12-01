from django.contrib import admin
from apps.content.admin import BlockInline
from .models import PlaceCategory, Place, Event, FreePass


@admin.register(Place)
class PlaceAdmin(admin.ModelAdmin):
    list_display = ("name", "kind", "category", "city", "coord_verified", "status")
    list_filter = ("kind", "category", "city", "status", "coord_verified")
    search_fields = ("name",)
    inlines = [BlockInline]


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("title", "when_text", "status")
    inlines = [BlockInline]


@admin.register(FreePass)
class FreePassAdmin(admin.ModelAdmin):
    list_display = ("title", "status")
    inlines = [BlockInline]


admin.site.register(PlaceCategory)
