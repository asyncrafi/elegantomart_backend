from django.contrib.contenttypes.fields import GenericRelation
from django.db import models
from apps.core.models import Publishable, UUIDModel, City
from apps.content.models import ContentBlock


class Partner(UUIDModel):
    name = models.CharField(max_length=160, unique=True)
    registered_ref = models.CharField(max_length=80, blank=True)  # CICC register no. for consultants
    active = models.BooleanField(default=False)                   # off until a deal is signed

    def __str__(self):
        return self.name


class Offer(Publishable):
    """Always sponsored. Order everywhere: Official -> Free help -> Sponsored."""
    key = models.SlugField(max_length=160, unique=True)
    partner = models.ForeignKey(Partner, on_delete=models.CASCADE, related_name="offers")
    title = models.CharField(max_length=200)
    category = models.CharField(max_length=60, blank=True)
    city = models.ForeignKey(City, null=True, blank=True, on_delete=models.SET_NULL)
    code = models.CharField(max_length=40, blank=True)            # static code, never a tracking link
    link = models.URLField(blank=True)
    ends_at = models.DateField(null=True, blank=True)
    design_screen = models.CharField(max_length=60, blank=True)
    blocks = GenericRelation(ContentBlock, content_type_field="owner_ct", object_id_field="owner_id")
