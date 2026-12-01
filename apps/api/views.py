"""Settle Backend API Views - Public Mobile API & Admin Dashboard API."""
from math import asin, cos, radians, sin, sqrt
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.db.models import Count, Q
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.exceptions import NotFound

from apps.accounts.models import AuthIdentity, Device
from apps.content.models import BlockType, ChecklistItem, ContentBlock, Guide, OfficialSource, Stage, Task, TaskDependency
from apps.core.models import City, ContentStatus, Province
from apps.households.models import Household, HouseholdMember
from apps.layout.models import Collection, CollectionItem, LayoutSection, Screen
from apps.ops.models import AuditLog, ContentReport, ContentUpdateNotice
from apps.partners.models import Offer, Partner
from apps.pathways.models import Pathway, Profession, Regulator
from apps.places.models import Event, FreePass, Place, PlaceCategory
from apps.planner.models import ChecklistTick, MemberTask, Reminder, SavedItem
from apps.planner.rules import tasks_for_province

User = get_user_model()
PUBLISHED = ContentStatus.PUBLISHED


def _km(a_lat, a_lng, b_lat, b_lng):
    dlat, dlng = radians(b_lat - a_lat), radians(b_lng - a_lng)
    h = sin(dlat / 2) ** 2 + cos(radians(a_lat)) * cos(radians(b_lat)) * sin(dlng / 2) ** 2
    return 2 * 6371 * asin(sqrt(h))


# -------------------------------------------------------------------------
# PUBLIC APIS (MOBILE APP)
# -------------------------------------------------------------------------

@api_view(["GET"])
@permission_classes([AllowAny])
def journey(request):
    """Journey screen: every published stage with its tasks for the user's province."""
    province = request.query_params.get("province", "ON")
    tasks = tasks_for_province(province)
    out = []
    for s in Stage.objects.filter(status=PUBLISHED).order_by("sort_order"):
        ts = sorted((t for t in tasks if t.stage_id == s.id), key=lambda t: t.sort_order)
        out.append({
            "id": str(s.id),
            "key": s.key,
            "title": s.title,
            "description": s.description,
            "stream": s.stream,
            "sort_order": s.sort_order,
            "tasks": [{"id": str(t.id), "key": t.key, "title": t.title, "location_mode": t.location_mode, "sort_order": t.sort_order} for t in ts]
        })
    return Response(out)


@api_view(["GET"])
@permission_classes([AllowAny])
def task_detail(request, key):
    """Task screen: same template for every task; blocks decide what shows."""
    province = request.query_params.get("province", "ON")
    task = next((t for t in tasks_for_province(province) if t.key == key), None)
    if not task:
        task = Task.objects.filter(key=key).first()
    if not task:
        raise NotFound("Task not found")

    blocks = [{
        "id": str(b.id),
        "type": b.block_type_id,
        "data": b.data,
        "sort_order": b.sort_order
    } for b in task.blocks.filter(status=PUBLISHED).select_related("block_type").order_by("sort_order")]

    nearby = []
    lat, lng = request.query_params.get("lat"), request.query_params.get("lng")
    if task.location_mode == "nearby" and task.place_category_id and lat and lng:
        try:
            lat, lng = float(lat), float(lng)
            places = Place.objects.filter(status=PUBLISHED, category_id=task.place_category_id, lat__isnull=False)
            nearby = sorted(({"id": str(p.id), "name": p.name, "km": round(_km(lat, lng, p.lat, p.lng), 1), "address": p.address} for p in places),
                            key=lambda x: x["km"])[:10]
        except (ValueError, TypeError):
            pass

    return Response({
        "id": str(task.id),
        "key": task.key,
        "title": task.title,
        "summary": task.summary,
        "stage": task.stage.key if task.stage else None,
        "stage_title": task.stage.title if task.stage else None,
        "province_code": task.province or "All",
        "province": task.province or "All",
        "status": task.status,
        "why": task.why_reasons,
        "location_mode": task.location_mode,
        "blocks": blocks,
        "nearby": nearby,
        "checklist": [{"id": str(c.id), "text": c.text, "per_person": c.per_person, "sort_order": c.sort_order} for c in task.checklist.order_by("sort_order")],
        "official_source": ({
            "id": str(task.source.id),
            "publisher": task.source.publisher,
            "title": task.source.title,
            "url": task.source.url,
            "last_verified": task.source.last_verified,
        } if task.source else None),
    })


# -------------------------------------------------------------------------
# ADMIN DASHBOARD APIS
# -------------------------------------------------------------------------

@api_view(["GET"])
@permission_classes([AllowAny])
def dashboard_stats(request):
    """Overview statistics and metrics for the admin dashboard."""
    total_users = User.objects.count()
    admin_users = User.objects.exclude(admin_role="").count()
    active_journeys = Household.objects.count()
    
    total_tasks = Task.objects.count()
    published_tasks = Task.objects.filter(status=PUBLISHED).count()
    draft_tasks = Task.objects.filter(status=ContentStatus.DRAFT).count()
    in_review_tasks = Task.objects.filter(status=ContentStatus.IN_REVIEW).count()
    archived_tasks = Task.objects.filter(status=ContentStatus.ARCHIVED).count()

    total_stages = Stage.objects.count()
    total_places = Place.objects.count()
    total_pathways = Pathway.objects.count()
    total_partners = Partner.objects.count()
    total_offers = Offer.objects.count()
    total_reports = ContentReport.objects.count()
    open_reports = ContentReport.objects.filter(status="open").count()
    tasks_completed = MemberTask.objects.filter(state="done").count()

    stages_data = []
    for s in Stage.objects.annotate(task_count=Count("tasks")).order_by("sort_order"):
        stages_data.append({
            "id": str(s.id),
            "key": s.key,
            "title": s.title,
            "stream": s.stream,
            "status": s.status,
            "task_count": s.task_count,
            "sort_order": s.sort_order,
        })

    recent_reports = []
    for r in ContentReport.objects.order_by("-created_at")[:5]:
        recent_reports.append({
            "id": str(r.id),
            "note": r.note,
            "status": r.status,
            "created_at": r.created_at.isoformat(),
        })

    recent_audit = []
    for a in AuditLog.objects.order_by("-created_at")[:5]:
        recent_audit.append({
            "id": a.id,
            "admin": a.admin.email if a.admin else "System",
            "entity_type": a.entity_type,
            "action": a.action,
            "created_at": a.created_at.isoformat(),
        })

    return Response({
        "stats": {
            "registered_users": total_users,
            "admin_staff": admin_users,
            "active_journeys": active_journeys,
            "total_tasks": total_tasks,
            "published_tasks": published_tasks,
            "draft_tasks": draft_tasks,
            "in_review_tasks": in_review_tasks,
            "archived_tasks": archived_tasks,
            "tasks_completed": tasks_completed,
            "stages_count": total_stages,
            "places_count": total_places,
            "pathways_count": total_pathways,
            "partners_count": total_partners,
            "offers_count": total_offers,
            "total_reports": total_reports,
            "open_reports": open_reports,
        },
        "stages": stages_data,
        "recent_reports": recent_reports,
        "recent_audit": recent_audit,
    })


# ---------------- STAGES ----------------
@api_view(["GET", "POST"])
@permission_classes([AllowAny])
def stages_api(request):
    if request.method == "GET":
        stream_filter = request.query_params.get("stream")
        qs = Stage.objects.annotate(task_count=Count("tasks")).order_by("sort_order")
        if stream_filter:
            qs = qs.filter(stream=stream_filter)
        out = [{
            "id": str(s.id),
            "key": s.key,
            "title": s.title,
            "description": s.description,
            "stream": s.stream,
            "status": s.status,
            "sort_order": s.sort_order,
            "task_count": s.task_count,
        } for s in qs]
        return Response(out)

    elif request.method == "POST":
        data = request.data
        stage = Stage.objects.create(
            key=data.get("key"),
            title=data.get("title", ""),
            description=data.get("description", ""),
            stream=data.get("stream", "settling"),
            sort_order=data.get("sort_order", 0),
            status=data.get("status", ContentStatus.DRAFT),
        )
        return Response({"id": str(stage.id), "key": stage.key, "title": stage.title}, status=status.HTTP_201_CREATED)


@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([AllowAny])
def stage_detail_api(request, key):
    stage = Stage.objects.filter(key=key).first()
    if not stage:
        raise NotFound("Stage not found")

    if request.method == "GET":
        tasks = [{
            "id": str(t.id),
            "key": t.key,
            "title": t.title,
            "province_code": t.province or "All",
            "province": t.province or "All",
            "status": t.status,
            "sort_order": t.sort_order,
            "location_mode": t.location_mode,
        } for t in stage.tasks.order_by("sort_order")]
        return Response({
            "id": str(stage.id),
            "key": stage.key,
            "title": stage.title,
            "description": stage.description,
            "stream": stage.stream,
            "status": stage.status,
            "sort_order": stage.sort_order,
            "tasks": tasks,
        })

    elif request.method == "PATCH":
        data = request.data
        for field in ["title", "description", "stream", "status", "sort_order"]:
            if field in data:
                setattr(stage, field, data[field])
        stage.save()
        return Response({"id": str(stage.id), "key": stage.key, "status": "updated"})

    elif request.method == "DELETE":
        stage.status = ContentStatus.ARCHIVED
        stage.save()
        return Response({"status": "archived"})


# ---------------- TASKS ----------------
@api_view(["GET", "POST"])
@permission_classes([AllowAny])
def tasks_api(request):
    if request.method == "GET":
        qs = Task.objects.select_related("stage", "source").annotate(
            checklist_count=Count("checklist", distinct=True)
        ).order_by("stage__sort_order", "sort_order")

        stage_filter = request.query_params.get("stage")
        province_filter = request.query_params.get("province")
        status_filter = request.query_params.get("status")
        q = request.query_params.get("q")

        if stage_filter:
            qs = qs.filter(stage__key=stage_filter)
        if province_filter is not None:
            if province_filter == "default" or province_filter == "" or province_filter == "All":
                pass
            else:
                qs = qs.filter(province=province_filter)
        if status_filter:
            qs = qs.filter(status=status_filter)
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(summary__icontains=q) | Q(key__icontains=q))

        out = []
        for t in qs:
            out.append({
                "id": str(t.id),
                "key": t.key,
                "title": t.title,
                "summary": t.summary,
                "stage_key": t.stage.key if t.stage else "",
                "stage_title": t.stage.title if t.stage else "",
                "province_code": t.province or "All",
                "province": t.province or "All",
                "status": t.status,
                "location_mode": t.location_mode,
                "sort_order": t.sort_order,
                "checklist_count": t.checklist_count,
                "blocks_count": t.blocks.count(),
                "source_title": t.source.title if t.source else None,
            })
        return Response(out)

    elif request.method == "POST":
        data = request.data
        stage = Stage.objects.filter(key=data.get("stage_key")).first()
        prov = data.get("province") or data.get("province_code")
        if prov in ["All", "all", None]:
            prov = ""
        task = Task.objects.create(
            key=data.get("key"),
            title=data.get("title", ""),
            summary=data.get("summary", ""),
            stage=stage,
            province=prov,
            location_mode=data.get("location_mode", "none"),
            status=data.get("status", ContentStatus.DRAFT),
            sort_order=data.get("sort_order", 0),
            why_reasons=data.get("why", []),
        )
        return Response({"id": str(task.id), "key": task.key, "title": task.title}, status=status.HTTP_201_CREATED)


@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([AllowAny])
def task_admin_detail(request, task_id):
    task = Task.objects.filter(id=task_id).select_related("stage", "source").first()
    if not task:
        raise NotFound("Task not found")

    if request.method == "GET":
        blocks = [{
            "id": str(b.id),
            "type": b.block_type_id,
            "data": b.data,
            "sort_order": b.sort_order,
            "status": b.status,
        } for b in task.blocks.order_by("sort_order")]

        checklist = [{
            "id": str(c.id),
            "text": c.text,
            "per_person": c.per_person,
            "sort_order": c.sort_order,
        } for c in task.checklist.order_by("sort_order")]

        return Response({
            "id": str(task.id),
            "key": task.key,
            "title": task.title,
            "summary": task.summary,
            "stage_id": str(task.stage.id) if task.stage else None,
            "stage_key": task.stage.key if task.stage else None,
            "stage_title": task.stage.title if task.stage else None,
            "province_code": task.province or "All",
            "province": task.province or "All",
            "status": task.status,
            "location_mode": task.location_mode,
            "place_category_id": task.place_category_id,
            "why": task.why_reasons,
            "sort_order": task.sort_order,
            "source": {
                "id": str(task.source.id),
                "title": task.source.title,
                "publisher": task.source.publisher,
                "url": task.source.url,
            } if task.source else None,
            "blocks": blocks,
            "checklist": checklist,
        })

    elif request.method == "PATCH":
        data = request.data
        for field in ["title", "summary", "status", "location_mode", "sort_order", "why_reasons"]:
            if field in data:
                setattr(task, field, data[field])
        if "province" in data or "province_code" in data:
            prov = data.get("province") or data.get("province_code")
            if prov in ["All", "all", "default"]:
                prov = ""
            task.province = prov
        if "stage_key" in data:
            st = Stage.objects.filter(key=data["stage_key"]).first()
            if st:
                task.stage = st
        task.save()
        return Response({"id": str(task.id), "status": "updated"})

    elif request.method == "DELETE":
        task.status = ContentStatus.ARCHIVED
        task.save()
        return Response({"status": "archived"})


@api_view(["POST"])
@permission_classes([AllowAny])
def task_change_status(request, task_id):
    """Publish or archive a task."""
    task = Task.objects.filter(id=task_id).first()
    if not task:
        raise NotFound("Task not found")
    new_status = request.data.get("status")
    if new_status in [ContentStatus.DRAFT, ContentStatus.IN_REVIEW, ContentStatus.PUBLISHED, ContentStatus.ARCHIVED]:
        task.status = new_status
        task.save()
        return Response({"status": task.status})
    return Response({"error": "Invalid status"}, status=status.HTTP_400_BAD_REQUEST)


@api_view(["POST"])
@permission_classes([AllowAny])
def task_checklist_api(request, task_id):
    task = Task.objects.filter(id=task_id).first()
    if not task:
        raise NotFound("Task not found")
    data = request.data
    item = ChecklistItem.objects.create(
        task=task,
        text=data.get("text", ""),
        per_person=data.get("per_person", True),
        sort_order=data.get("sort_order", task.checklist.count()),
    )
    return Response({"id": str(item.id), "text": item.text, "per_person": item.per_person}, status=status.HTTP_201_CREATED)


@api_view(["PATCH", "DELETE"])
@permission_classes([AllowAny])
def task_checklist_item_api(request, task_id, item_id):
    item = ChecklistItem.objects.filter(id=item_id, task_id=task_id).first()
    if not item:
        raise NotFound("Checklist item not found")
    if request.method == "PATCH":
        data = request.data
        if "text" in data:
            item.text = data["text"]
        if "per_person" in data:
            item.per_person = data["per_person"]
        if "sort_order" in data:
            item.sort_order = data["sort_order"]
        item.save()
        return Response({"id": str(item.id), "status": "updated"})
    elif request.method == "DELETE":
        item.delete()
        return Response({"status": "deleted"})


# ---------------- BLOCKS & BLOCK TYPES ----------------
@api_view(["GET"])
@permission_classes([AllowAny])
def block_types_api(request):
    types = BlockType.objects.all().order_by("key")
    out = [{"key": bt.key, "title": bt.title, "json_schema": bt.json_schema, "app_component": bt.app_component} for bt in types]
    return Response(out)


@api_view(["POST"])
@permission_classes([AllowAny])
def add_task_block(request, task_id):
    task = Task.objects.filter(id=task_id).first()
    if not task:
        raise NotFound("Task not found")
    data = request.data
    bt = BlockType.objects.filter(key=data.get("type")).first()
    if not bt:
        return Response({"error": "Unknown block type"}, status=status.HTTP_400_BAD_REQUEST)
    
    ct = ContentType.objects.get_for_model(Task)
    block = ContentBlock.objects.create(
        owner_ct=ct,
        owner_id=task.id,
        block_type=bt,
        data=data.get("data", {}),
        sort_order=data.get("sort_order", task.blocks.count()),
        status=data.get("status", ContentStatus.PUBLISHED),
    )
    return Response({"id": str(block.id), "type": block.block_type.key}, status=status.HTTP_201_CREATED)


@api_view(["PATCH", "DELETE"])
@permission_classes([AllowAny])
def block_detail_api(request, block_id):
    block = ContentBlock.objects.filter(id=block_id).first()
    if not block:
        raise NotFound("Block not found")
    if request.method == "PATCH":
        if "data" in request.data:
            block.data = request.data["data"]
        if "sort_order" in request.data:
            block.sort_order = request.data["sort_order"]
        if "status" in request.data:
            block.status = request.data["status"]
        block.save()
        return Response({"status": "updated"})
    elif request.method == "DELETE":
        block.delete()
        return Response({"status": "deleted"})


# ---------------- PLACES & SERVICES ----------------
@api_view(["GET", "POST"])
@permission_classes([AllowAny])
def places_api(request):
    if request.method == "GET":
        qs = Place.objects.select_related("category", "city", "source").order_by("name")
        kind = request.query_params.get("kind")
        category = request.query_params.get("category")
        if kind:
            qs = qs.filter(kind=kind)
        if category:
            qs = qs.filter(category__key=category)

        # Map category_id -> linked tasks for display
        tasks_by_cat = {}
        for t in Task.objects.exclude(place_category_id__isnull=True).only("id", "title", "place_category_id"):
            tasks_by_cat.setdefault(t.place_category_id, []).append({"id": str(t.id), "title": t.title})

        out = [{
            "id": str(p.id),
            "key": p.key,
            "kind": p.kind,
            "category": p.category.title if p.category else "",
            "category_key": p.category.key if p.category else "",
            "name": p.name,
            "city": p.city.name if p.city else "",
            "address": p.address,
            "lat": p.lat,
            "lng": p.lng,
            "coord_verified": p.coord_verified,
            "phone": p.phone,
            "website": p.website,
            "status": p.status,
            "linked_tasks": tasks_by_cat.get(p.category_id, []),
        } for p in qs]
        return Response(out)

    elif request.method == "POST":
        d = request.data
        cat_key = d.get("category_key")
        cat = PlaceCategory.objects.filter(key=cat_key).first() if cat_key else None
        task_id = d.get("task_id")
        task = Task.objects.filter(id=task_id).first() if task_id else None

        if not cat and task and task.place_category:
            cat = task.place_category
        if not cat and cat_key:
            cat, _ = PlaceCategory.objects.get_or_create(
                key=cat_key,
                defaults={"title": cat_key.replace("-", " ").title()[:80]},
            )
        if not cat:
            cat = PlaceCategory.objects.first()

        city = City.objects.filter(name=d.get("city")).first()
        place = Place.objects.create(
            key=d.get("key"),
            kind=d.get("kind", "service"),
            category=cat,
            name=d.get("name"),
            city=city,
            address=d.get("address", ""),
            lat=d.get("lat"),
            lng=d.get("lng"),
            phone=d.get("phone", ""),
            website=d.get("website", ""),
            status=d.get("status", ContentStatus.DRAFT),
        )

        if task and cat:
            task.place_category = cat
            task.location_mode = "nearby"
            task.save(update_fields=["place_category", "location_mode"])

        return Response({"id": str(place.id), "name": place.name}, status=status.HTTP_201_CREATED)


@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([AllowAny])
def place_detail_manage_api(request, place_id):
    place = Place.objects.filter(id=place_id).first()
    if not place:
        raise NotFound("Place not found")
    if request.method == "GET":
        return Response({
            "id": str(place.id),
            "key": place.key,
            "kind": place.kind,
            "category_key": place.category.key if place.category else "",
            "category": place.category.title if place.category else "",
            "name": place.name,
            "city": place.city.name if place.city else "",
            "address": place.address,
            "lat": place.lat,
            "lng": place.lng,
            "coord_verified": place.coord_verified,
            "phone": place.phone,
            "website": place.website,
            "status": place.status,
        })
    elif request.method == "PATCH":
        d = request.data
        for field in ["name", "address", "phone", "website", "status", "lat", "lng"]:
            if field in d:
                setattr(place, field, d[field])
        if "category_key" in d:
            cat = PlaceCategory.objects.filter(key=d["category_key"]).first()
            if cat:
                place.category = cat
        if "city" in d:
            c = City.objects.filter(name=d["city"]).first()
            if c:
                place.city = c
        place.save()
        if d.get("task_id") and place.category:
            task = Task.objects.filter(id=d["task_id"]).first()
            if task:
                task.place_category = place.category
                task.location_mode = "nearby"
                task.save(update_fields=["place_category", "location_mode"])
        return Response({"id": str(place.id), "status": "updated"})
    elif request.method == "DELETE":
        place.status = ContentStatus.ARCHIVED
        place.save()
        return Response({"status": "archived"})


@api_view(["GET"])
@permission_classes([AllowAny])
def place_categories_api(request):
    cats = PlaceCategory.objects.annotate(place_count=Count("places")).order_by("title")
    out = [{"id": c.id, "key": c.key, "title": c.title, "icon": c.icon, "place_count": c.place_count} for c in cats]
    return Response(out)


# ---------------- PATHWAYS ----------------
@api_view(["GET", "POST"])
@permission_classes([AllowAny])
def pathways_api(request):
    if request.method == "GET":
        qs = Pathway.objects.select_related("profession", "regulator").order_by("profession__title")
        out = [{
            "id": str(p.id),
            "profession": p.profession.title,
            "noc_code": p.profession.noc_code,
            "category": p.profession.category,
            "province_code": p.province,
            "province": p.province,
            "regulated": p.regulated,
            "regulator": p.regulator.name if p.regulator else None,
            "status": p.status,
        } for p in qs]
        return Response(out)
    elif request.method == "POST":
        from django.utils.text import slugify
        d = request.data
        title = (d.get("profession_title") or d.get("profession") or "").strip()
        if not title:
            return Response({"detail": "Profession title is required."}, status=status.HTTP_400_BAD_REQUEST)
        prov = (d.get("province") or d.get("province_code") or "ON").upper()[:2]
        prof_key = (d.get("profession_key") or slugify(title) or "profession")[:50]

        prof, created = Profession.objects.get_or_create(
            key=prof_key,
            defaults={
                "title": title,
                "noc_code": d.get("noc_code", ""),
                "category": d.get("category", ""),
            },
        )
        if not created and d.get("noc_code") and not prof.noc_code:
            prof.noc_code = d.get("noc_code", "")
            prof.save(update_fields=["noc_code"])

        if Pathway.objects.filter(profession=prof, province=prov).exists():
            return Response(
                {"detail": f"A pathway for '{prof.title}' in {prov} already exists."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        reg = None
        reg_name = (d.get("regulator_name") or d.get("regulator") or "").strip()
        if reg_name:
            reg, _ = Regulator.objects.get_or_create(name=reg_name[:200], province=prov)

        pathway = Pathway.objects.create(
            profession=prof,
            province=prov,
            regulated=d.get("regulated", True),
            regulator=reg,
            status=d.get("status", ContentStatus.PUBLISHED),
        )
        return Response({"id": str(pathway.id)}, status=status.HTTP_201_CREATED)


@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([AllowAny])
def pathway_detail_manage_api(request, pathway_id):
    pathway = Pathway.objects.filter(id=pathway_id).first()
    if not pathway:
        raise NotFound("Pathway not found")
    if request.method == "GET":
        return Response({
            "id": str(pathway.id),
            "profession": pathway.profession.title,
            "profession_key": pathway.profession.key,
            "noc_code": pathway.profession.noc_code,
            "category": pathway.profession.category,
            "province": pathway.province,
            "regulated": pathway.regulated,
            "regulator": pathway.regulator.name if pathway.regulator else None,
            "status": pathway.status,
        })
    elif request.method == "PATCH":
        d = request.data
        if "regulated" in d:
            pathway.regulated = d["regulated"]
        if "status" in d:
            pathway.status = d["status"]
        if "province" in d:
            pathway.province = d["province"]
        prof_changed = False
        if "profession_title" in d and d["profession_title"].strip():
            pathway.profession.title = d["profession_title"].strip()
            prof_changed = True
        if "noc_code" in d:
            pathway.profession.noc_code = d["noc_code"].strip()
            prof_changed = True
        if prof_changed:
            pathway.profession.save()
        if "regulator_name" in d:
            reg_name = (d["regulator_name"] or "").strip()
            if reg_name:
                reg, _ = Regulator.objects.get_or_create(name=reg_name[:200], province=pathway.province)
                pathway.regulator = reg
            else:
                pathway.regulator = None
        pathway.save()
        return Response({"id": str(pathway.id), "status": "updated"})
    elif request.method == "DELETE":
        pathway.delete()
        return Response({"status": "deleted"})


# ---------------- PARTNERS & OFFERS ----------------
@api_view(["GET", "POST"])
@permission_classes([AllowAny])
def partners_api(request):
    if request.method == "GET":
        partners = Partner.objects.annotate(offer_count=Count("offers")).order_by("name")
        out = [{
            "id": str(p.id),
            "name": p.name,
            "registered_ref": p.registered_ref,
            "active": p.active,
            "offer_count": p.offer_count,
        } for p in partners]
        return Response(out)
    elif request.method == "POST":
        d = request.data
        partner = Partner.objects.create(
            name=d.get("name"),
            registered_ref=d.get("registered_ref", ""),
            active=d.get("active", False)
        )
        return Response({"id": str(partner.id), "name": partner.name}, status=status.HTTP_201_CREATED)


@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([AllowAny])
def partner_detail_manage_api(request, partner_id):
    partner = Partner.objects.filter(id=partner_id).first()
    if not partner:
        raise NotFound("Partner not found")
    if request.method == "GET":
        return Response({
            "id": str(partner.id),
            "name": partner.name,
            "registered_ref": partner.registered_ref,
            "active": partner.active,
        })
    elif request.method == "PATCH":
        d = request.data
        if "name" in d:
            partner.name = d["name"]
        if "registered_ref" in d:
            partner.registered_ref = d["registered_ref"]
        if "active" in d:
            partner.active = d["active"]
        partner.save()
        return Response({"id": str(partner.id), "status": "updated"})
    elif request.method == "DELETE":
        partner.active = False
        partner.save()
        return Response({"status": "deactivated"})


@api_view(["GET", "POST"])
@permission_classes([AllowAny])
def offers_api(request):
    if request.method == "GET":
        offers = Offer.objects.select_related("partner", "city").order_by("title")
        out = [{
            "id": str(o.id),
            "partner": o.partner.name,
            "title": o.title,
            "category": o.category,
            "city": o.city.name if o.city else "All",
            "code": o.code,
            "link": o.link,
            "ends_at": o.ends_at,
            "status": o.status,
        } for o in offers]
        return Response(out)
    elif request.method == "POST":
        d = request.data
        partner = Partner.objects.filter(id=d.get("partner_id")).first()
        offer = Offer.objects.create(
            partner=partner,
            title=d.get("title"),
            category=d.get("category", ""),
            code=d.get("code", ""),
            link=d.get("link", ""),
            status=d.get("status", ContentStatus.DRAFT),
        )
        return Response({"id": str(offer.id), "title": offer.title}, status=status.HTTP_201_CREATED)


# ---------------- LAYOUT & SCREENS ----------------
@api_view(["GET"])
@permission_classes([AllowAny])
def screens_api(request):
    screens = Screen.objects.prefetch_related("sections").all()
    out = []
    for s in screens:
        sections = [{
            "id": str(sec.id),
            "section_type": sec.section_type,
            "title": sec.title,
            "sort_order": sec.sort_order,
            "status": sec.status,
        } for sec in s.sections.order_by("sort_order")]
        out.append({"id": s.id, "key": s.key, "title": s.title, "sections": sections})
    return Response(out)


# ---------------- USERS & STAFF ----------------
@api_view(["GET", "POST"])
@permission_classes([AllowAny])
def users_api(request):
    if request.method == "GET":
        qs = User.objects.order_by("-date_joined")
        role_filter = request.query_params.get("role")
        if role_filter == "admin":
            qs = qs.exclude(admin_role="")
        elif role_filter:
            qs = qs.filter(admin_role=role_filter)
        out = [{
            "id": str(u.id),
            "username": u.username,
            "email": u.email,
            "admin_role": u.admin_role or "App User",
            "is_staff": u.is_staff,
            "is_active": u.is_active,
            "date_joined": u.date_joined.strftime("%Y-%m-%d"),
        } for u in qs[:100]]
        return Response(out)
    elif request.method == "POST":
        d = request.data
        username = d.get("username") or d.get("email")
        u = User.objects.create_user(
            username=username,
            email=d.get("email"),
            password=d.get("password") or "SettlePass2026!",
            admin_role=d.get("admin_role", "editor"),
            is_staff=True if d.get("admin_role") else False
        )
        return Response({"id": str(u.id), "email": u.email, "admin_role": u.admin_role}, status=status.HTTP_201_CREATED)


@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([AllowAny])
def user_detail_api(request, user_id):
    u = User.objects.filter(id=user_id).first()
    if not u:
        raise NotFound("User not found")
    if request.method == "GET":
        return Response({
            "id": str(u.id),
            "email": u.email,
            "username": u.username,
            "admin_role": u.admin_role,
            "is_active": u.is_active,
        })
    elif request.method == "PATCH":
        d = request.data
        if "admin_role" in d:
            u.admin_role = d["admin_role"]
        if "is_active" in d:
            u.is_active = d["is_active"]
        if "first_name" in d:
            u.first_name = d["first_name"]
        if "last_name" in d:
            u.last_name = d["last_name"]
        u.save()
        return Response({"id": str(u.id), "status": "updated"})
    elif request.method == "DELETE":
        u.is_active = False
        u.save()
        return Response({"status": "deactivated"})


# ---------------- OPS & REPORTS ----------------
@api_view(["GET"])
@permission_classes([AllowAny])
def content_reports_api(request):
    reports = ContentReport.objects.order_by("-created_at")
    out = [{
        "id": str(r.id),
        "note": r.note,
        "status": r.status,
        "created_at": r.created_at.strftime("%Y-%m-%d %H:%M"),
    } for r in reports]
    return Response(out)


@api_view(["POST"])
@permission_classes([AllowAny])
def report_update_status(request, report_id):
    report = ContentReport.objects.filter(id=report_id).first()
    if not report:
        raise NotFound("Report not found")
    new_status = request.data.get("status")
    if new_status in ["open", "verified", "fixed", "dismissed"]:
        report.status = new_status
        report.save()
        return Response({"status": report.status})
    return Response({"error": "Invalid status"}, status=status.HTTP_400_BAD_REQUEST)


@api_view(["GET"])
@permission_classes([AllowAny])
def official_sources_api(request):
    sources = OfficialSource.objects.order_by("publisher", "title")
    out = [{
        "id": str(s.id),
        "key": s.key,
        "title": s.title,
        "publisher": s.publisher,
        "url": s.url,
        "last_verified": s.last_verified,
        "content_hash": s.content_hash,
    } for s in sources]
    return Response(out)


@api_view(["GET"])
@permission_classes([AllowAny])
def audit_logs_api(request):
    logs = AuditLog.objects.order_by("-created_at")[:50]
    out = [{
        "id": l.id,
        "admin": l.admin.email if l.admin else "System",
        "entity_type": l.entity_type,
        "action": l.action,
        "created_at": l.created_at.strftime("%Y-%m-%d %H:%M"),
    } for l in logs]
    return Response(out)


# ---------------- REFERENCE CONFIG ----------------
@api_view(["GET"])
@permission_classes([AllowAny])
def provinces_api(request):
    provs = Province.objects.filter(active=True).order_by("name")
    return Response([{"code": p.code, "name": p.name} for p in provs])


@api_view(["GET"])
@permission_classes([AllowAny])
def cities_api(request):
    cities = City.objects.filter(active=True).select_related("province").order_by("name")
    return Response([{"id": c.id, "name": c.name, "province": c.province.code, "lat": c.lat, "lng": c.lng} for c in cities])
