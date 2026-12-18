from django.urls import path

from . import views


urlpatterns = [
    path("rooms/<uuid:room_id>/execute/", views.run_code, name="run_code"),
]
