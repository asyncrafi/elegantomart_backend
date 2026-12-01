from django.contrib.contenttypes.fields import GenericRelation
from django.db import models
from apps.core.models import Publishable, City
from apps.content.models import ContentBlock, OfficialSource


def _blocks():
    return GenericRelation(ContentBlock, content_type_field="owner_ct", object_id_field="owner_id")


class PlaceCategory(models.Model):
    key = models.SlugField(unique=True)   # serviceontario, library, clinic...
    title = models.CharField(max_length=80)
    icon = models.CharField(max_length=40, blank=True)

    class Meta:
        verbose_name_plural = "place categories"

    def __str__(self):
        return self.title


class Place(Publishable):
    """Service offices (nearby search) AND explore places (parks, museums) in one table."""
    KINDS = [("service", "Service office"), ("explore", "Explore place"), ("community", "Community group")]
    key = models.SlugField(max_length=160, unique=True)
    kind = models.CharField(max_length=10, choices=KINDS)
    category = models.ForeignKey(PlaceCategory, on_delete=models.PROTECT, related_name="places")
    name = models.CharField(max_length=200)
    city = models.ForeignKey(City, null=True, blank=True, on_delete=models.SET_NULL)
    address = models.CharField(max_length=200, blank=True)
    lat = models.FloatField(null=True, blank=True)
    lng = models.FloatField(null=True, blank=True)
    coord_verified = models.BooleanField(default=False)   # seeded coordinates are city-centre placeholders
    phone = models.CharField(max_length=30, blank=True)
    website = models.URLField(blank=True)
    hours = models.JSONField(default=dict, blank=True)
    details = models.JSONField(default=dict, blank=True)  # cost, transit, good_for, why_go[], before_you_go[]
    is_community_shared = models.BooleanField(default=False)
    source = models.ForeignKey(OfficialSource, null=True, blank=True, on_delete=models.SET_NULL)
    design_screen = models.CharField(max_length=60, blank=True)
    blocks = _blocks()

    class Meta:
        indexes = [models.Index(fields=["lat", "lng"]), models.Index(fields=["category", "city"])]

    def __str__(self):
        return self.name


class Event(Publishable):
    key = models.SlugField(max_length=160, unique=True)
    place = models.ForeignKey(Place, null=True, blank=True, on_delete=models.SET_NULL)
    city = models.ForeignKey(City, null=True, blank=True, on_delete=models.SET_NULL)
    title = models.CharField(max_length=200)
    when_text = models.CharField(max_length=120, blank=True)   # placeholder until real dates exist
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    cost = models.CharField(max_length=60, blank=True)
    details = models.JSONField(default=dict, blank=True)
    source = models.ForeignKey(OfficialSource, null=True, blank=True, on_delete=models.SET_NULL)
    design_screen = models.CharField(max_length=60, blank=True)
    blocks = _blocks()


class FreePass(Publishable):
    """Free programs: Canoo, library pass, PAMA, Ontario Parks, swim/skate."""
    key = models.SlugField(max_length=160, unique=True)
    title = models.CharField(max_length=160)
    city = models.ForeignKey(City, null=True, blank=True, on_delete=models.SET_NULL)
    source = models.ForeignKey(OfficialSource, null=True, blank=True, on_delete=models.SET_NULL)
    design_screen = models.CharField(max_length=60, blank=True)
    blocks = _blocks()

    class Meta:
        db_table = "passes"
