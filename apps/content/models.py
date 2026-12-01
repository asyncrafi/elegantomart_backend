from django.contrib.contenttypes.fields import GenericForeignKey, GenericRelation
from django.contrib.contenttypes.models import ContentType
from django.db import models
from apps.core.models import Publishable, TimeStamped, UUIDModel, ContentStatus


class OfficialSource(UUIDModel):
    """Link-out target. The source monitor re-hashes the page and flags changes."""
    key = models.SlugField(max_length=200, unique=True)
    url = models.URLField(blank=True)
    title = models.CharField(max_length=200, blank=True)
    publisher = models.CharField(max_length=120, blank=True)
    last_verified = models.DateField(null=True, blank=True)
    content_hash = models.CharField(max_length=64, blank=True)
    last_checked = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.publisher}: {self.title}"


class BlockType(models.Model):
    """The components the app knows how to draw. New type = app release; new block = just data."""
    key = models.CharField(max_length=40, primary_key=True)
    title = models.CharField(max_length=80)
    json_schema = models.JSONField(default=dict, blank=True)  # admin form is generated from this
    app_component = models.CharField(max_length=60, blank=True)

    def __str__(self):
        return self.key


class ContentBlock(UUIDModel, TimeStamped):
    """One section of a detail page. Attaches to ANY content row (task, place, offer, pathway...)."""
    owner_ct = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    owner_id = models.UUIDField()
    owner = GenericForeignKey("owner_ct", "owner_id")
    block_type = models.ForeignKey(BlockType, on_delete=models.PROTECT)
    sort_order = models.PositiveIntegerField(default=0)
    data = models.JSONField(default=dict)
    status = models.CharField(max_length=10, choices=ContentStatus.choices, default=ContentStatus.PUBLISHED)

    class Meta:
        ordering = ["sort_order"]
        indexes = [models.Index(fields=["owner_ct", "owner_id", "sort_order"])]


class Stage(Publishable):
    key = models.SlugField(unique=True)
    title = models.CharField(max_length=80)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=40, blank=True)
    stream = models.CharField(max_length=12, default="settling")  # pre_arrival | settling | university
    sort_order = models.PositiveIntegerField(default=0)           # journey order - any number of stages
    rule = models.JSONField(default=dict, blank=True)
    blocks = GenericRelation(ContentBlock, content_type_field="owner_ct", object_id_field="owner_id")

    class Meta:
        ordering = ["sort_order"]

    def __str__(self):
        return self.title


class Task(Publishable):
    key = models.SlugField()                                      # same key across provinces
    province = models.CharField(max_length=2, blank=True, db_index=True)  # "" = default; BC/QC/MB = variant
    stage = models.ForeignKey(Stage, on_delete=models.PROTECT, related_name="tasks")
    title = models.CharField(max_length=200)
    summary = models.TextField(blank=True)
    LOCATION = [("none", "No location"), ("nearby", "Nearby services"), ("online", "Done online")]
    location_mode = models.CharField(max_length=8, choices=LOCATION, default="none")
    place_category = models.ForeignKey("places.PlaceCategory", null=True, blank=True, on_delete=models.SET_NULL)
    applies_to = models.CharField(max_length=10, blank=True)      # "" = whole household | adult | child | student
    rule = models.JSONField(default=dict, blank=True)             # rules-engine input (see apps/planner/rules.py)
    why_reasons = models.JSONField(default=list, blank=True)      # "Why you're seeing this"
    source = models.ForeignKey(OfficialSource, null=True, blank=True, on_delete=models.SET_NULL)
    needs_confirm = models.BooleanField(default=False)
    sort_order = models.PositiveIntegerField(default=0)
    design_screen = models.CharField(max_length=60, blank=True)   # which design screen this came from
    blocks = GenericRelation(ContentBlock, content_type_field="owner_ct", object_id_field="owner_id")

    class Meta:
        unique_together = [("key", "province")]
        ordering = ["stage__sort_order", "sort_order"]

    def __str__(self):
        return f"{self.title} [{self.province or 'default'}]"


class TaskDependency(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="depends_on")
    requires = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="unlocks")

    class Meta:
        unique_together = [("task", "requires")]


class ChecklistItem(UUIDModel):
    """'What to bring' - kept as rows (not a block) because users tick them."""
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="checklist")
    text = models.CharField(max_length=240)
    per_person = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order"]


class Guide(Publishable):
    """Free-form pages (Help, crisis lines, how guidance works, privacy) built only from blocks."""
    key = models.SlugField(unique=True)
    title = models.CharField(max_length=160)
    stage = models.ForeignKey(Stage, null=True, blank=True, on_delete=models.SET_NULL)
    design_screen = models.CharField(max_length=60, blank=True)
    blocks = GenericRelation(ContentBlock, content_type_field="owner_ct", object_id_field="owner_id")
