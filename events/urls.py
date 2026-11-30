from django.urls import path
from . import views

app_name = "events"

urlpatterns = [
    path("", views.EventListView.as_view(), name="list"),
    path("create/", views.EventCreateView.as_view(), name="create"),
    path("search/", views.EventSearchView.as_view(), name="search"),
    path("statistics/", views.StatisticsView.as_view(), name="statistics"),
    path(
        "<int:event_id>/",
        views.EventDetailView.as_view(),
        name="detail",
    ),
    path(
        "<int:event_id>/edit/",
        views.EventUpdateView.as_view(),
        name="edit",
    ),
    path(
        "<int:event_id>/cancel/",
        views.EventCancelView.as_view(),
        name="cancel",
    ),
    path(
        "<int:event_id>/delete/",
        views.EventDeleteView.as_view(),
        name="delete",
    ),
]
