"""Корневой файл маршрутов проекта."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from blog.views import RegistrationView

handler404 = "pages.views.page_not_found"
handler403 = "pages.views.permission_denied"
handler500 = "pages.views.server_error"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("auth/", include("django.contrib.auth.urls")),
    path(
        "auth/registration/",
        RegistrationView.as_view(),
        name="registration",
    ),
    path("", include("blog.urls")),
    path("pages/", include("pages.urls")),
]

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
