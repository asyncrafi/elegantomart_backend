from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from apps.core.models import UUIDModel, TimeStamped


class MemberTask(UUIDModel, TimeStamped):
    """The personal plan: one row per member per applicable task (built by the rules engine)."""
    class State(models.TextChoices):
        TODO = "todo"
        DONE = "done"
        SNOOZED = "snoozed"
        NOT_FOR_ME = "not_for_me"

    member = models.ForeignKey("households.HouseholdMember", on_delete=models.CASCADE, related_name="tasks")
    task = models.ForeignKey("content.Task", on_delete=models.CASCADE)
    state = models.CharField(max_length=10, choices=State.choices, default=State.TODO, db_index=True)
    why = models.JSONField(default=list, blank=True)
    done_at = models.DateTimeField(null=True, blank=True)
    snoozed_until = models.DateTimeField(null=True, blank=True)
    seen_notice = models.ForeignKey("ops.ContentUpdateNotice", null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        unique_together = [("member", "task")]


class ChecklistTick(models.Model):
    member = models.ForeignKey("households.HouseholdMember", on_delete=models.CASCADE)
    item = models.ForeignKey("content.ChecklistItem", on_delete=models.CASCADE)
    ticked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("member", "item")]


class Reminder(UUIDModel):
    member_task = models.ForeignKey(MemberTask, on_delete=models.CASCADE, related_name="reminders")
    fire_at = models.DateTimeField(db_index=True)
    channel = models.CharField(max_length=10, default="push")   # push | email | sms (phase 2)
    sent_at = models.DateTimeField(null=True, blank=True)


class SavedItem(UUIDModel):
    household = models.ForeignKey("households.Household", on_delete=models.CASCADE, related_name="saved")
    item_ct = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    item_id = models.UUIDField()
    item = GenericForeignKey("item_ct", "item_id")

    class Meta:
        unique_together = [("household", "item_ct", "item_id")]


class PlanChange(UUIDModel):
    """Recalculation output: a life event and the diff it caused."""
    household = models.ForeignKey("households.Household", on_delete=models.CASCADE, related_name="plan_changes")
    event = models.CharField(max_length=40)   # new_baby | moved_province | new_job | stage_update
    added = models.JSONField(default=list)
    removed = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)
