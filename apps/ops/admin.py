from django.contrib import admin
from .models import AuditLog, ContentReport, ContentUpdateNotice, ExportJob, DeletionJob


@admin.register(ContentReport)
class ReportAdmin(admin.ModelAdmin):
    list_display = ("created_at", "status", "note")
    list_filter = ("status",)


for m in (AuditLog, ContentUpdateNotice, ExportJob, DeletionJob):
    admin.site.register(m)
