"""
python manage.py seed_settle            # load everything (safe to re-run: updates by key)
python manage.py seed_settle --reset    # wipe content tables first

Loads seed/seed_data.json (extracted from the design) plus reference data below.
Seeded content is a STARTING POINT: edit / publish / archive it in the admin dashboard.
"""
import json
from pathlib import Path

from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from apps.content.models import BlockType, ChecklistItem, ContentBlock, Guide, OfficialSource, Stage, Task, TaskDependency
from apps.core.models import City, Province
from apps.layout.models import Collection, CollectionItem, LayoutSection, Screen
from apps.partners.models import Offer, Partner
from apps.pathways.models import Pathway, Profession, Regulator
from apps.places.models import Event, FreePass, Place, PlaceCategory

PROVINCES = {"AB": "Alberta", "BC": "British Columbia", "MB": "Manitoba", "NB": "New Brunswick",
             "NL": "Newfoundland and Labrador", "NS": "Nova Scotia", "NT": "Northwest Territories", "NU": "Nunavut",
             "ON": "Ontario", "PE": "Prince Edward Island", "QC": "Quebec", "SK": "Saskatchewan", "YT": "Yukon"}
# approximate city centres - used only as placeholder coordinates (coord_verified=False)
CITIES = [("ON", "Mississauga", 43.589, -79.644), ("ON", "Brampton", 43.731, -79.762),
          ("ON", "Toronto", 43.653, -79.383), ("ON", "Niagara Falls", 43.089, -79.084),
          ("BC", "Vancouver", 49.283, -123.121), ("QC", "Montreal", 45.502, -73.567),
          ("MB", "Winnipeg", 49.895, -97.138)]
# approximate coordinates for explore places - verify in admin
EXPLORE_COORDS = {"kariya": (43.5933, -79.6410), "niagara": (43.0896, -79.0849), "pama": (43.6866, -79.7597),
                  "port-credit": (43.5500, -79.5833), "rattray": (43.5222, -79.6075), "riverwood": (43.5578, -79.6717)}

BLOCK_TYPES = [
    ("glance", "At a glance (cost / where / how)", "GlanceCard"),
    ("steps", "Numbered steps", "StepList"),
    ("checklist", "What to bring", "Checklist"),
    ("nearby", "Nearby services map/list", "NearbyList"),
    ("official_source", "Official source + last verified", "SourceFooter"),
    ("free_help", "Free help", "FreeHelpList"),
    ("sponsored", "Sponsored partner section", "SponsoredCard"),
    ("certificates", "Certificates needed", "CertificateList"),
    ("warning", "Disclaimer / warning", "Notice"),
    ("text", "Heading + bullets", "TextBlock"),
    ("actions", "Mark done / remind / not for me", "ActionBar"),
]
# tasks that stay locked until another task is done (from the design notes)
DEPENDENCIES = [("dental-plan", "tax-return"), ("cra", "tax-return")]

SCREENS = {
    "home": ["Today", "Near you"],
    "journey": ["Your journey"],
    "explore": ["Places", "Events", "Free passes", "Offers"],
    "help": ["Help now", "Talk to someone"],
    "me": ["Family", "Settings"],
}


def src(d):
    if not d or not (d.get("publisher") or d.get("title")):
        return None
    key = slugify(f"{d.get('publisher', '')}-{d.get('title', '')}")[:190] or "source"
    obj, _ = OfficialSource.objects.update_or_create(
        key=key, defaults={"publisher": d.get("publisher", "")[:120], "title": d.get("title", "")[:200]})
    return obj


def put_blocks(owner, blocks):
    ct = ContentType.objects.get_for_model(owner)
    ContentBlock.objects.filter(owner_ct=ct, owner_id=owner.pk).delete()
    for i, b in enumerate(blocks or []):
        ContentBlock.objects.create(owner_ct=ct, owner_id=owner.pk, block_type_id=b["type"], sort_order=i,
                                    data=b["data"], status="published")


def has_confirm(*parts):
    return "[confirm" in json.dumps(parts, ensure_ascii=False).lower()


class Command(BaseCommand):
    help = "Seed Settle reference data and content extracted from the design."

    def add_arguments(self, p):
        p.add_argument("--reset", action="store_true", help="delete content tables before seeding")
        p.add_argument("--file", default=str(Path(settings.BASE_DIR) / "seed" / "seed_data.json"))

    @transaction.atomic
    def handle(self, *a, **o):
        data = json.load(open(o["file"], encoding="utf-8"))
        if o["reset"]:
            for m in (ContentBlock, CollectionItem, LayoutSection, Collection, TaskDependency, ChecklistItem, Task,
                      Guide, Stage, Event, FreePass, Place, Offer, Pathway):
                m.objects.all().delete()

        for code, name in PROVINCES.items():
            Province.objects.update_or_create(code=code, defaults={"name": name})
        cities = {}
        for prov, name, lat, lng in CITIES:
            cities[name], _ = City.objects.update_or_create(province_id=prov, name=name, defaults={"lat": lat, "lng": lng})
        for key, title, comp in BLOCK_TYPES:
            BlockType.objects.update_or_create(key=key, defaults={"title": title, "app_component": comp})
        for s in SCREENS:
            Screen.objects.update_or_create(key=s, defaults={"title": s.title()})

        cats = {}
        for c in data["place_categories"]:
            cats[c["key"]], _ = PlaceCategory.objects.update_or_create(key=c["key"], defaults={"title": c["title"]})

        stages = {}
        for s in data["stages"]:
            stages[s["key"]], _ = Stage.objects.update_or_create(
                key=s["key"], defaults={"title": s["title"], "description": s["description"], "stream": s["stream"],
                                        "sort_order": s["sort_order"], "status": "published"})

        n_places = 0
        for t in data["tasks"]:
            task, _ = Task.objects.update_or_create(
                key=t["key"], province=t["province"],
                defaults={"stage": stages[t["stage"]], "title": t["title"], "summary": t["summary"],
                          "location_mode": t["location_mode"], "place_category": cats.get(t["place_category"]),
                          "why_reasons": t["why"], "sort_order": t["sort_order"], "source": src(t["source"]),
                          "needs_confirm": has_confirm(t["blocks"], t["checklist"]),
                          "design_screen": t["design_screen"], "status": "published"})
            put_blocks(task, t["blocks"])
            task.checklist.all().delete()
            for i, c in enumerate(t["checklist"]):
                ChecklistItem.objects.create(task=task, text=c["text"][:240], per_person=c["per_person"], sort_order=i)
            # sample service offices from the design (placeholder names) -> DRAFT until verified
            for sp in t["sample_places"]:
                city = cities.get(sp["city"])
                if not city or not task.place_category:
                    continue
                Place.objects.update_or_create(
                    key=slugify(sp["name"])[:160],
                    defaults={"kind": "service", "category": task.place_category, "name": sp["name"][:200],
                              "city": city, "lat": city.lat, "lng": city.lng, "coord_verified": False,
                              "status": "draft"})
                n_places += 1

        for key, req in DEPENDENCIES:
            a, b = Task.objects.filter(key=key).first(), Task.objects.filter(key=req).first()
            if a and b:
                TaskDependency.objects.get_or_create(task=a, requires=b)

        for p in data["places"]:
            lat, lng = EXPLORE_COORDS.get(p["key"], (None, None))
            obj, _ = Place.objects.update_or_create(
                key="explore-" + p["key"],
                defaults={"kind": "explore", "category": cats["explore-places"], "name": p["name"],
                          "city": cities["Mississauga"], "lat": lat, "lng": lng, "coord_verified": False,
                          "details": p["details"], "source": src(p["source"]), "design_screen": p["design_screen"],
                          "status": "published"})
        for e in data["events"]:
            Event.objects.update_or_create(key="event-" + e["key"], defaults={
                "title": e["title"], "when_text": e["when_text"], "details": e["details"], "city": cities["Mississauga"],
                "source": src(e["source"]), "design_screen": e["design_screen"], "status": "published"})
        for p in data["passes"]:
            obj, _ = FreePass.objects.update_or_create(key="pass-" + p["key"], defaults={
                "title": p["title"], "source": src(p["source"]), "design_screen": p["design_screen"],
                "status": "published"})
            put_blocks(obj, p["blocks"])
        for o in data["offers"]:
            partner, _ = Partner.objects.get_or_create(name=f"[Partner for {o['title']}]", defaults={"active": False})
            obj, _ = Offer.objects.update_or_create(key="offer-" + o["key"], defaults={
                "partner": partner, "title": o["title"], "category": o["category"],
                "design_screen": o["design_screen"], "status": "draft"})  # placeholders: no real deals yet
            put_blocks(obj, o["blocks"])

        for p in data["pathways"]:
            prof, _ = Profession.objects.update_or_create(key=p["key"], defaults={"title": p["title"], "category": p["category"]})
            reg = None
            if p["regulator"]:
                reg, _ = Regulator.objects.get_or_create(name=p["regulator"][:200], province=p["province"])
            obj, _ = Pathway.objects.update_or_create(profession=prof, province=p["province"], defaults={
                "regulated": p["regulated"], "regulator": reg, "source": src(p["source"]),
                "needs_confirm": has_confirm(p["blocks"]), "design_screen": p["design_screen"], "status": "published"})
            put_blocks(obj, p["blocks"])

        for g in data["guides"]:
            obj, _ = Guide.objects.update_or_create(key=g["key"], defaults={
                "title": g["title"], "design_screen": g["design_screen"], "status": "published"})
            put_blocks(obj, g["blocks"])

        # collections that power the Explore lists + layout sections for the main screens
        def collection(key, title, model, prefix, keys):
            col, _ = Collection.objects.update_or_create(key=key, defaults={"title": title, "status": "published"})
            col.items.all().delete()
            ct = ContentType.objects.get_for_model(model)
            for i, k in enumerate(keys):
                obj = model.objects.filter(key=prefix + k).first()
                if obj:
                    CollectionItem.objects.create(collection=col, item_ct=ct, item_id=obj.pk, sort_order=i)
            return col

        cols = {
            "Places": collection("explore-places", "Places to visit", Place, "explore-", [p["key"] for p in data["places"]]),
            "Events": collection("explore-events", "Events", Event, "event-", [e["key"] for e in data["events"]]),
            "Free passes": collection("free-passes", "Free passes", FreePass, "pass-", [p["key"] for p in data["passes"]]),
            "Offers": collection("sponsored-offers", "Offers (sponsored)", Offer, "offer-", [o["key"] for o in data["offers"]]),
        }
        for sk, titles in SCREENS.items():
            screen = Screen.objects.get(key=sk)
            for i, title in enumerate(titles):
                LayoutSection.objects.update_or_create(
                    screen=screen, title=title,
                    defaults={"section_type": "stage_list" if sk == "journey" else "card_row", "sort_order": i,
                              "collection": cols.get(title), "status": "published"})

        self.stdout.write(self.style.SUCCESS(
            f"Seeded: {Stage.objects.count()} stages, {Task.objects.count()} tasks, {ChecklistItem.objects.count()} checklist items, "
            f"{Place.objects.count()} places, {Event.objects.count()} events, {FreePass.objects.count()} passes, "
            f"{Offer.objects.count()} offers, {Pathway.objects.count()} pathways, {Guide.objects.count()} guides, "
            f"{ContentBlock.objects.count()} blocks."))
