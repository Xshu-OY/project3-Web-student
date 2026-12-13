from django.urls import path
from . import views

app_name = "blogs"
urlpatterns = [
    path("", views.index, name="index"),
    path("posts/new/", views.new_post, name="new"),
    path("posts/<int:pk>/edit/", views.edit_post, name="edit"),
]
