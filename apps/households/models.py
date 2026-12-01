from django.conf import settings
from django.db import models
from apps.core.models import UUIDModel, TimeStamped, City


class Household(UUIDModel, TimeStamped):
    class MoveStage(models.TextChoices):
        EXPLORING = "exploring"
        WAITING = "waiting"
        APPROVED = "approved"
        ARRIVED = "arrived"
        SETTLED = "settled"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="households")
    province = models.CharField(max_length=2, default="ON")
    city = models.ForeignKey(City, null=True, blank=True, on_delete=models.SET_NULL)
    postal_prefix = models.CharField(max_length=3, blank=True)    # first 3 characters only
    move_stage = models.CharField(max_length=10, choices=MoveStage.choices, default=MoveStage.ARRIVED)
    arrival_month = models.DateField(null=True, blank=True)
    priorities = models.JSONField(default=list, blank=True)       # up to 3 stage keys
    pace = models.CharField(max_length=10, default="step")        # step | everything


class HouseholdMember(UUIDModel, TimeStamped):
    """No documents, no ID numbers, no birthdates - children are nickname + age range."""
    class Role(models.TextChoices):
        ADULT = "adult"
        CHILD = "child"
        STUDENT = "student"

    household = models.ForeignKey(Household, on_delete=models.CASCADE, related_name="members")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    role = models.CharField(max_length=8, choices=Role.choices)
    nickname = models.CharField(max_length=40)
    relationship = models.CharField(max_length=20, blank=True)
    age_range = models.CharField(max_length=8, blank=True)        # <4, 4-5, 6-9, 10-11, 12-14, 15-17
    immigration_status = models.CharField(max_length=24, blank=True)  # optional; never used for eligibility
    flags = models.JSONField(default=dict, blank=True)            # needs_school, needs_childcare, records_ready...
    in_university_stream = models.BooleanField(default=False)


class HouseholdInvite(UUIDModel):
    household = models.ForeignKey(Household, on_delete=models.CASCADE, related_name="invites")
    code = models.CharField(max_length=12, unique=True)
    expires_at = models.DateTimeField()
    accepted_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)


class MemberProfession(models.Model):
    member = models.ForeignKey(HouseholdMember, on_delete=models.CASCADE, related_name="professions")
    profession = models.ForeignKey("pathways.Profession", on_delete=models.PROTECT)

    class Meta:
        unique_together = [("member", "profession")]
