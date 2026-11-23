from django.contrib import admin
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

    @admin.display(description="Событий")
    def events_count(self, obj):
        return obj.events.count()
