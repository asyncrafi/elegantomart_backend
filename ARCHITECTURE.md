# Settle backend - architecture

Django 5 + Django REST Framework + PostgreSQL. One Django project (`config`), ten small apps (`apps/*`).
All content is data managed from the admin dashboard; the iPhone app only reads published rows.

## Apps (who owns what)
| app | owns | notes |
|---|---|---|
| core | Province, City, Translation, base classes (UUID, status, timestamps) | `Publishable` = draft / in_review / published / archived |
| accounts | User (app users + admin staff via `admin_role`), AuthIdentity (Apple/Google/email), Device (APNs), ConsentLog | OTP, Apple, Google sign-in are the only third-party auth |
| content | Stage, Task, TaskDependency, ChecklistItem, OfficialSource, BlockType, ContentBlock, Guide | the heart: tasks + the block system |
| layout | Screen, LayoutSection, Collection, CollectionItem | what each main screen (Home, Journey, Explore) contains |
| places | PlaceCategory, Place, Event, FreePass | service offices (nearby search) + explore places in one table |
| partners | Partner, Offer | always sponsored, inactive until a deal is signed |
| pathways | Profession, Regulator, Pathway | licensing pathways (certificates/steps/free help are blocks) |
| households | Household, HouseholdMember, HouseholdInvite, MemberProfession | no documents / ID numbers / birthdates |
| planner | MemberTask, ChecklistTick, Reminder, SavedItem, PlanChange + `rules.py` | personal plan + rules engine |
| ops | AuditLog, ContentReport, ContentUpdateNotice, ExportJob, DeletionJob | review queue, export, account deletion |
| api | views/serializers/urls only (no models) | split into `public/` (mobile) and `dashboard/` (admin) as it grows |

## How the pieces connect
1. Admin creates a `Task` under a `Stage`, adds `ContentBlock`s (glance, steps, nearby, official_source...), `ChecklistItem`s, and `Place`s for its `PlaceCategory`. Status -> published.
2. User signs up -> `Household` + `HouseholdMember`s. `planner.rules.generate_plan(household)` creates `MemberTask` rows (rule match + province variant pick).
3. App calls `GET /api/v1/journey/` -> published stages (any number) with tasks. `GET /api/v1/tasks/<key>/?province=BC&lat=..&lng=..` -> task + ordered blocks + checklist + nearby places.
4. The app draws each block with the component named in `BlockType.app_component`. Different data per screen = different blocks, not different code.
5. User actions write `MemberTask.state`, `ChecklistTick`, `Reminder`; "report outdated" writes `ContentReport` for the admin queue.

## Rules of the system
- Delete in admin = `status=archived`. Only `published` rows leave the API.
- Province variants = extra `Task` rows with the same `key` and `province` set (BC/QC/MB). Default row has `province=""`.
- Order everywhere: Official source -> Free help -> Sponsored.
- Location: the phone sends a rough position per request; the server never stores it. `Place.lat/lng` are placeholders until `coord_verified=True`.
- Seeded service offices and offers are DRAFT (design sample data). Explore places, tasks, pathways, passes, events, guides are published.

## Run it with Docker (Recommended)
Follows the same architecture as `hrai-project`:

### Development
```bash
# 1. Copy env file (customise ports/keys if needed)
cp .env.example .env

# 2. Build and start containers (PostgreSQL + Django Web)
docker compose up -d --build

# 3. Seed initial content data
docker compose exec web python manage.py seed_settle

# 4. Create an admin superuser
docker compose exec web python manage.py createsuperuser

# Access API at http://localhost:8001/api/v1/journey/
# Access Django Admin at http://localhost:8001/admin/
```

### Production / VPS Deployment
For deploying to VPS behind Nginx with Let's Encrypt SSL and Gunicorn:
```bash
docker compose -f docker-compose.prod.yml up -d --build
```
Includes:
- Resource limits (CPU & RAM caps)
- Automated database readiness check and auto-migrations on startup (`entrypoint.sh`)
- Nginx reverse proxy with static/media file caching and SSL/Certbot challenge configuration
- Gunicorn WSGI workers


## Re-extract seed from the design
    python tools/extract_from_design.py <canvas>/project   # rewrites seed/seed_data.json

## Next to build (in this order)
1. Auth: Apple/Google/email-OTP endpoints + JWT (djangorestframework-simplejwt), `Device` registration.
2. Onboarding endpoints: create Household/Members, call `generate_plan`.
3. Public API: stages, task detail (done), places/nearby, explore lists (`layout` sections + collections), search.
4. Plan endpoints: mark done / snooze / not for me, checklist ticks, reminders (+ Celery beat -> APNs).
5. Dashboard API (DRF viewsets, role-checked by `User.admin_role`, writes `AuditLog`) - or keep Django admin for MVP.
6. Jobs: source monitor (hash official pages), export, deletion (purge + revoke Apple token), recalculation.
7. Rules: author real `Task.rule` JSON (seeded tasks have `{}` = everyone) and `applies_to`.
