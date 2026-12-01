from django.contrib.contenttypes.fields import GenericRelation
from django.db import models
from apps.core.models import Publishable, UUIDModel
from apps.content.models import ContentBlock, OfficialSource


class Profession(UUIDModel):
    key = models.SlugField(unique=True)
    title = models.CharField(max_length=120)
    noc_code = models.CharField(max_length=10, blank=True, db_index=True)
    category = models.CharField(max_length=60, blank=True)

    def __str__(self):
        return self.title


class Regulator(UUIDModel):
    name = models.CharField(max_length=200)
    province = models.CharField(max_length=2, default="ON")
    source = models.ForeignKey(OfficialSource, null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        unique_together = [("name", "province")]

    def __str__(self):
        return self.name


class Pathway(Publishable):
    """Licensing pathway for one profession in one province. Certificates/steps/free help = blocks."""
    profession = models.ForeignKey(Profession, on_delete=models.CASCADE, related_name="pathways")
    province = models.CharField(max_length=2, default="ON")
    regulated = models.BooleanField(default=True)                 # False -> "no licence needed, apply now"
    regulator = models.ForeignKey(Regulator, null=True, blank=True, on_delete=models.SET_NULL)
    source = models.ForeignKey(OfficialSource, null=True, blank=True, on_delete=models.SET_NULL)
    needs_confirm = models.BooleanField(default=False)            # [confirm] items stay hidden until verified
    design_screen = models.CharField(max_length=60, blank=True)
    blocks = GenericRelation(ContentBlock, content_type_field="owner_ct", object_id_field="owner_id")

    class Meta:
        unique_together = [("profession", "province")]
