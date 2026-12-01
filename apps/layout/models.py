from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from apps.core.models import Publishable, UUIDModel


class Screen(models.Model):
    key = models.SlugField(unique=True)   # home, journey, explore, help, me
    title = models.CharField(max_length=60, blank=True)

    def __str__(self):
        return self.key


class Collection(Publishable):
    """Admin-curated list: free passes, winter events, featured offers..."""
    key = models.SlugField(unique=True)
    title = models.CharField(max_length=120, blank=True)

    def __str__(self):
        return self.key


class CollectionItem(UUIDModel):
    collection = models.ForeignKey(Collection, on_delete=models.CASCADE, related_name="items")
    item_ct = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    item_id = models.UUIDField()
    item = GenericForeignKey("item_ct", "item_id")
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order"]


class LayoutSection(Publishable):
    """What a main screen contains, in order. Add a section -> app shows it, no release."""
    screen = models.ForeignKey(Screen, on_delete=models.CASCADE, related_name="sections")
    section_type = models.CharField(max_length=30)  # stage_list | card_row | list | banner | map_card | tab_group
    title = models.CharField(max_length=120, blank=True)
    collection = models.ForeignKey(Collection, null=True, blank=True, on_delete=models.SET_NULL)
    query = models.JSONField(default=dict, blank=True)   # alternative to a collection
    rule = models.JSONField(default=dict, blank=True)    # who sees it (move_stage, province...)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["screen", "sort_order"]
