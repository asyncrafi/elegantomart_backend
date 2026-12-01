from django.contrib import admin
from django.contrib.contenttypes.admin import GenericTabularInline
from .models import (OfficialSource, BlockType, ContentBlock, Stage, Task, TaskDependency, ChecklistItem, Guide)


class BlockInline(GenericTabularInline):
    """Edit a page's blocks right on the page - this is how admin changes what a screen shows."""
    model = ContentBlock
    ct_field = "owner_ct"
    ct_fk_field = "owner_id"
    extra = 0
    fields = ("block_type", "sort_order", "data", "status")


class ChecklistInline(admin.TabularInline):
    model = ChecklistItem
    extra = 0


class DependsInline(admin.TabularInline):
    model = TaskDependency
    fk_name = "task"
    extra = 0


@admin.register(Stage)
class StageAdmin(admin.ModelAdmin):
    list_display = ("sort_order", "key", "title", "stream", "status")
    list_editable = ("status",)
    list_filter = ("stream", "status")
    inlines = [BlockInline]


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ("title", "key", "province", "stage", "location_mode", "status", "needs_confirm")
    list_filter = ("stage", "province", "location_mode", "status", "needs_confirm")
    search_fields = ("title", "key")
    inlines = [BlockInline, ChecklistInline, DependsInline]
    actions = ["publish", "archive"]

    @admin.action(description="Publish selected")
    def publish(self, request, qs):
        qs.update(status="published")

    @admin.action(description="Archive selected (soft delete)")
    def archive(self, request, qs):
        qs.update(status="archived")


@admin.register(Guide)
class GuideAdmin(admin.ModelAdmin):
    list_display = ("title", "key", "status")
    inlines = [BlockInline]


admin.site.register(OfficialSource)
admin.site.register(BlockType)
admin.site.register(ContentBlock)
