from django.contrib import admin
from django.utils.html import format_html

from .models import Event, EventStatus


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    """Настройка отображения событий в админ-панели."""

    list_display = (
        "id",
        "name",
        "event_date",
        "category",
        "user",
        "status",
        "is_completed",
        "status_badge",
    )
    list_display_links = ("id", "name")
    list_filter = (
        "status",
        "is_completed",
        "category",
        "user",
        "event_date",
    )
    search_fields = (
        "name",
        "user__name",
        "category__name",
    )
    list_editable = ("status", "is_completed")
    date_hierarchy = "event_date"
    ordering = ("event_date", "name")
    list_per_page = 20

    fieldsets = (
        (
            "Основная информация",
            {
                "fields": (
                    "name",
                    "event_date",
                    "status",
                    "is_completed",
                ),
            },
        ),
        (
            "Привязка к сущностям",
            {
                "fields": (
                    "category",
                    "user",
                ),
            },
        ),
    )

    @admin.display(description="Индикатор")
    def status_badge(self, obj):
        colors = {
            EventStatus.PLANNED: "#0d6efd",
            EventStatus.COMPLETED: "#198754",
            EventStatus.CANCELLED: "#dc3545",
        }
        color = colors.get(obj.status, "#6c757d")
        return format_html(
            '<span style="color: {}; font-weight: bold;">● {}</span>',
            color,
            obj.get_status_display(),
        )
