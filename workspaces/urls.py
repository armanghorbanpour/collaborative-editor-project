from django.urls import path
from . import views
urlpatterns = [
    path("dashboard/", views.dashboard, name="dashboard"),
    path("dashboard/access-requests/", views.my_access_requests, name="my_access_requests"),
    path("rooms/join/", views.join_by_link, name="join_by_link"),
    path("rooms/new/", views.create_room, name="create_room"),
    path("rooms/<uuid:room_id>/join/", views.join_room, name="join_room"),
    path("rooms/<uuid:room_id>/", views.editor, name="editor"),
    path("rooms/<uuid:room_id>/delete/", views.delete_room, name="delete_room"),
    path("rooms/<uuid:room_id>/requests/<int:request_id>/", views.review_access_request, name="review_access_request"),
    path("rooms/<uuid:room_id>/members/<int:user_id>/remove/", views.remove_member, name="remove_member"),
    path("rooms/<uuid:room_id>/files/new/", views.create_file, name="create_file"),
    path("rooms/<uuid:room_id>/files/<int:file_id>/delete/", views.delete_file, name="delete_file"),
    path("rooms/<uuid:room_id>/files/<int:file_id>/rename/", views.rename_file, name="rename_file"),
    path("rooms/<uuid:room_id>/files/<int:file_id>/save/", views.save_file_content, name="save_file_content"),
    path("rooms/<uuid:room_id>/files/<int:file_id>/download/", views.download_file, name="download_file"),
    path("rooms/<uuid:room_id>/members/<int:user_id>/unban/", views.unban_member, name="unban_member"),
    path("rooms/<uuid:room_id>/info/", views.room_info, name="room_info"),
]
