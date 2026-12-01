from django.contrib import admin
from django.contrib.contenttypes.admin import GenericTabularInline
from .models import Screen, Collection, CollectionItem, LayoutSection


class ItemInline(GenericTabularInline):
    model = CollectionItem
    ct_field = "item_ct"
    ct_fk_field = "item_id"
    extra = 0


class ItemTabular(admin.TabularInline):
    model = CollectionItem
    extra = 0


@admin.register(Collection)
class CollectionAdmin(admin.ModelAdmin):
    list_display = ("key", "title", "status")
    inlines = [ItemTabular]


@admin.register(LayoutSection)
class SectionAdmin(admin.ModelAdmin):
    list_display = ("screen", "sort_order", "section_type", "title", "status")
    list_filter = ("screen", "status")


admin.site.register(Screen)
