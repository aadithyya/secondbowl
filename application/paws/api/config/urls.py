from django.conf import settings
from django.urls import include, path, re_path
from assets import views as asset_views
from core import views as core_views
urlpatterns = [re_path(r"^media/(?P<key>[a-z][a-z0-9-]*/[0-9a-f]{32}/(?:thumb|medium|large)\.webp)$", asset_views.serve_public),
    path("api/v1/assets/<str:token>/", asset_views.AssetServe.as_view()),
    path("api/v1/health/", core_views.Health.as_view()),
    path("api/v1/", include("shelters.urls")), path("api/v1/", include("orders.urls")), path("api/v1/", include("receipts.urls")), path("api/v1/", include("accounts.urls")), path("api/v1/", include("onboarding.urls")), path("api/v1/", include("platform_admin.urls")), path("api/v1/", include("notifications.urls"))]
