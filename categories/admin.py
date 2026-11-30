from django.contrib import admin
from django.db.models import Count

from .models import Category


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """Настройка отображения категорий в админ-панели."""

    list_display = (
        "id",
        "name",
        "icon",
        "description_short",
        "events_count",
    )
    list_display_links = ("id", "name")
    search_fields = ("name", "description")
    ordering = ("name",)
    list_per_page = 20

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .annotate(_events_count=Count("events"))
        )

    @admin.display(description="Описание")
    def description_short(self, obj):
        if len(obj.description) > 50:
            return f"{obj.description[:50]}..."
        return obj.description or "—"

    @admin.display(description="Событий", ordering="_events_count")
    def events_count(self, obj):
        if hasattr(obj, "_events_count"):
            return obj._events_count
        return obj.events.count()
