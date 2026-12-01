from django.contrib import admin
from .models import MemberTask, ChecklistTick, Reminder, SavedItem, PlanChange

for m in (MemberTask, ChecklistTick, Reminder, SavedItem, PlanChange):
    admin.site.register(m)
