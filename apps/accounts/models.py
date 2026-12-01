import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """App users AND admin-dashboard staff. admin_role is set only for staff."""
    class AdminRole(models.TextChoices):
        SUPER = "super_admin", "Super admin"
        EDITOR = "editor", "Editor"
        REVIEWER = "reviewer", "Reviewer"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True, null=True, blank=True)
    admin_role = models.CharField(max_length=12, choices=AdminRole.choices, blank=True)
    paused = models.BooleanField(default=False)      # pause keeps data, stops push/email
    deleted_at = models.DateTimeField(null=True, blank=True)


class AuthIdentity(models.Model):
    class Provider(models.TextChoices):
        APPLE = "apple"
        GOOGLE = "google"
        EMAIL = "email"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="identities")
    provider = models.CharField(max_length=10, choices=Provider.choices)
    subject = models.CharField(max_length=255)
    apple_refresh_token = models.TextField(blank=True)  # revoke on account deletion (App Store 5.1.1(v))

    class Meta:
        unique_together = [("provider", "subject")]


class Device(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="devices")
    apns_token = models.CharField(max_length=255, unique=True)
    locale = models.CharField(max_length=5, default="en")


class ConsentLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="consents")
    kind = models.CharField(max_length=20)  # terms | analytics | push | email | sms | location
    granted = models.BooleanField()
    created_at = models.DateTimeField(auto_now_add=True)
