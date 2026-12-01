import uuid
from django.db import models


class UUIDModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True


class TimeStamped(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class ContentStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    IN_REVIEW = "in_review", "In review"
    PUBLISHED = "published", "Published"
    ARCHIVED = "archived", "Archived"  # admin "delete" = archive (soft delete)


class Publishable(UUIDModel, TimeStamped):
    """Base for everything the admin dashboard manages and the app reads (published only)."""
    status = models.CharField(max_length=10, choices=ContentStatus.choices, default=ContentStatus.DRAFT, db_index=True)

    class Meta:
        abstract = True


class Province(models.Model):
    code = models.CharField(max_length=2, primary_key=True)
    name = models.CharField(max_length=60)
    active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class City(models.Model):
    province = models.ForeignKey(Province, on_delete=models.CASCADE, related_name="cities")
    name = models.CharField(max_length=80)
    lat = models.FloatField(null=True, blank=True)
    lng = models.FloatField(null=True, blank=True)
    active = models.BooleanField(default=True)

    class Meta:
        unique_together = [("province", "name")]
        verbose_name_plural = "cities"

    def __str__(self):
        return f"{self.name}, {self.province_id}"


class Translation(models.Model):
    """Any text field of any content row in another language."""
    entity_type = models.CharField(max_length=40)
    entity_id = models.UUIDField()
    field = models.CharField(max_length=40)
    lang = models.CharField(max_length=5)
    value = models.TextField()

    class Meta:
        unique_together = [("entity_type", "entity_id", "field", "lang")]
