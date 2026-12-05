from django.urls import include, path
from . import views

urlpatterns = [
    # ElegantoMart API endpoints
    path("", include("apps.mart.urls")),
    # Public endpoints (mobile app)
    path("journey/", views.journey, name="api_journey"),
    path("tasks/<slug:key>/", views.task_detail, name="api_task_detail"),

    # Admin dashboard endpoints
    path("dashboard/stats/", views.dashboard_stats, name="api_dashboard_stats"),

    # Stages
    path("stages/", views.stages_api, name="api_stages"),
    path("stages/<slug:key>/", views.stage_detail_api, name="api_stage_detail"),

    # Tasks
    path("tasks-manage/", views.tasks_api, name="api_tasks_manage"),
    path("tasks-manage/<uuid:task_id>/", views.task_admin_detail, name="api_task_admin_detail"),
    path("tasks-manage/<uuid:task_id>/status/", views.task_change_status, name="api_task_change_status"),
    path("tasks-manage/<uuid:task_id>/blocks/", views.add_task_block, name="api_add_task_block"),
    path("tasks-manage/<uuid:task_id>/checklist/", views.task_checklist_api, name="api_task_checklist"),
    path("tasks-manage/<uuid:task_id>/checklist/<uuid:item_id>/", views.task_checklist_item_api, name="api_task_checklist_item"),

    # Blocks
    path("block-types/", views.block_types_api, name="api_block_types"),
    path("blocks/<uuid:block_id>/", views.block_detail_api, name="api_block_detail"),

    # Places & Locations
    path("places/", views.places_api, name="api_places"),
    path("places/<uuid:place_id>/", views.place_detail_manage_api, name="api_place_detail_manage"),
    path("place-categories/", views.place_categories_api, name="api_place_categories"),
    path("provinces/", views.provinces_api, name="api_provinces"),
    path("cities/", views.cities_api, name="api_cities"),

    # Pathways
    path("pathways/", views.pathways_api, name="api_pathways"),
    path("pathways/<uuid:pathway_id>/", views.pathway_detail_manage_api, name="api_pathway_detail_manage"),

    # Partners & Offers
    path("partners/", views.partners_api, name="api_partners"),
    path("partners/<uuid:partner_id>/", views.partner_detail_manage_api, name="api_partner_detail_manage"),
    path("offers/", views.offers_api, name="api_offers"),

    # Layout & Screens
    path("screens/", views.screens_api, name="api_screens"),

    # Users
    path("users/", views.users_api, name="api_users"),
    path("users/<uuid:user_id>/", views.user_detail_api, name="api_user_detail"),

    # Ops & Quality
    path("ops/reports/", views.content_reports_api, name="api_reports"),
    path("ops/reports/<uuid:report_id>/status/", views.report_update_status, name="api_report_update_status"),
    path("ops/sources/", views.official_sources_api, name="api_sources"),
    path("ops/audit/", views.audit_logs_api, name="api_audit_logs"),
]
