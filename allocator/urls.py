from django.urls import path

from allocator import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("api/allocate/", views.allocate_api, name="allocate_api"),
]

