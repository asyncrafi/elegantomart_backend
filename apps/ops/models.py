from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from apps.core.models import UUIDModel


class AuditLog(models.Model):
    """Who changed what in the admin dashboard."""
    admin = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    entity_type = models.CharField(max_length=60)
    entity_id = models.UUIDField()
    action = models.CharField(max_length=20)   # create | update | publish | archive
    before = models.JSONField(null=True, blank=True)
    after = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["entity_type", "entity_id"])]


class ContentReport(UUIDModel):
    """'Report outdated info' -> CMS review queue."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    target_ct = models.ForeignKey(ContentType, null=True, on_delete=models.SET_NULL)
    target_id = models.UUIDField(null=True)
    target = GenericForeignKey("target_ct", "target_id")
    note = models.TextField(blank=True)
    status = models.CharField(max_length=10, default="open")  # open | verified | fixed | dismissed
    created_at = models.DateTimeField(auto_now_add=True)


class ContentUpdateNotice(UUIDModel):
    """Source monitor found a change, content team verified -> users with that task see 'step changed'."""
    task = models.ForeignKey("content.Task", on_delete=models.CASCADE)
    summary = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)


class ExportJob(UUIDModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    status = models.CharField(max_length=10, default="queued")
    file_url = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class DeletionJob(UUIDModel):
    user_hash = models.CharField(max_length=64)   # the user row is gone; keep a hash only
    status = models.CharField(max_length=10, default="queued")
    steps_done = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
