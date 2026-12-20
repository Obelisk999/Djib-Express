from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from accounts import views as acc_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", acc_views.landing, name="landing"),
    path("accounts/", include("accounts.urls")),
    path("dashboard/", include("transactions.urls")),
    path("admin-panel/", include("admin_panel.urls")),
    path("api/v1/", include("api.urls")),          # application Flutter + agent de veille
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
