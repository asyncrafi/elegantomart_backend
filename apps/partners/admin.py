from django.contrib import admin
from apps.content.admin import BlockInline
from .models import Partner, Offer


@admin.register(Offer)
class OfferAdmin(admin.ModelAdmin):
    list_display = ("title", "partner", "category", "ends_at", "status")
    inlines = [BlockInline]


admin.site.register(Partner)
