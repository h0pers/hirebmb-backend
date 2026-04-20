"""
URL configuration for project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from apps.core.sitemaps import StaticViewSitemap
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

sitemaps = {
    "static": StaticViewSitemap,
}

urlpatterns = [
    path(
        "sitemap.xml",
        sitemap,
        {"sitemaps": sitemaps},
        name="django.contrib.sitemaps.views.sitemap",
    ),
    path("secure-admin-panel/", admin.site.urls),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path("payments/", include("apps.payments.urls")),
    path("api/v1/auth/", include("auth_kit.urls")),
    path("api/v1/auth/social/", include("auth_kit.social.urls")),
    path("api/", include("website.api")),
    path("", include("apps.core.urls")),
    path("", include("apps.tracker.urls")),
]

if settings.DEBUG:
    # django-silk urlpatterns
    urlpatterns += [path("silk/", include("silk.urls", namespace="silk"))]

# Serve media files from MEDIA_ROOT. It will only work when DEBUG=True is set.
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
