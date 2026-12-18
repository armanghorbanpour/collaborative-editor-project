from django.contrib import admin
from django.urls import include, path
from workspaces import views as workspace_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("", workspace_views.dashboard, name="home"),
    path("", include("workspaces.urls")),
    path("api/execution/", include("execution.urls")),
]
