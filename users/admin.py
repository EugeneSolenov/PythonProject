from django.contrib import admin
from django.db.models import Count

from .models import User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    """Настройка отображения пользователей в админ-панели."""

    list_display = (
        "id",
        "name",
        "email",
        "events_count",
    )
    list_display_links = ("id", "name")
    search_fields = ("name", "email")
    ordering = ("name",)
    list_per_page = 20

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .annotate(_events_count=Count("events"))
        )

    @admin.display(description="Событий", ordering="_events_count")
    def events_count(self, obj):
        if hasattr(obj, "_events_count"):
            return obj._events_count
        return obj.events.count()
