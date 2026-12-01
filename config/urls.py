from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),          # MVP admin dashboard (swap for your own DRF dashboard later)
    path("api/v1/", include("apps.api.urls")),
]
