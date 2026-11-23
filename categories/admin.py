from django.contrib import admin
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

    @admin.display(description="Описание")
    def description_short(self, obj):
        if len(obj.description) > 50:
            return f"{obj.description[:50]}..."
        return obj.description or "—"

    @admin.display(description="Событий")
    def events_count(self, obj):
        return obj.events.count()
