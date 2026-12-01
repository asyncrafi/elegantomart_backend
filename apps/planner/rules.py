"""
Starter rules engine. A Task.rule looks like:
  {"all": [{"field": "member.flags.needs_school", "op": "eq", "value": true},
           {"field": "household.move_stage", "op": "in", "value": ["arrived", "settled"]}]}
Empty rule {} = everyone. Supported ops: eq, ne, in, not_in, truthy.
Province variants are NOT rules: for each task key the engine picks the row whose
province matches the household, else the default row (province == "").
"""
from django.db import transaction
from apps.content.models import Task
from apps.core.models import ContentStatus
from .models import MemberTask


def _get(path, ctx):
    obj = ctx
    for part in path.split("."):
        obj = obj.get(part) if isinstance(obj, dict) else getattr(obj, part, None)
        if obj is None:
            return None
    return obj


def _cond(c, ctx):
    v, op, want = _get(c["field"], ctx), c.get("op", "eq"), c.get("value")
    return {"eq": v == want, "ne": v != want, "in": v in (want or []), "not_in": v not in (want or []),
            "truthy": bool(v)}[op]


def rule_matches(rule, household, member):
    if not rule:
        return True
    ctx = {"household": household, "member": member}
    ok_all = all(_cond(c, ctx) for c in rule.get("all", []))
    ok_any = any(_cond(c, ctx) for c in rule["any"]) if rule.get("any") else True
    return ok_all and ok_any


def tasks_for_province(province):
    by_key = {}
    for t in Task.objects.filter(status=ContentStatus.PUBLISHED).select_related("stage"):
        if t.province in ("", province):
            cur = by_key.get(t.key)
            if cur is None or (t.province == province and cur.province == ""):
                by_key[t.key] = t
    return list(by_key.values())


@transaction.atomic
def generate_plan(household):
    """Create missing MemberTask rows for every member. Safe to re-run (used for recalculation)."""
    created = []
    tasks = tasks_for_province(household.province)
    for member in household.members.all():
        for t in tasks:
            if t.applies_to and t.applies_to != member.role:
                continue
            if not rule_matches(t.rule, household, member):
                continue
            mt, new = MemberTask.objects.get_or_create(member=member, task=t, defaults={"why": t.why_reasons})
            if new:
                created.append(mt)
    return created
