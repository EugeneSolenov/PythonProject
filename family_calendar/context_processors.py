from django.db.models import Count, Q

from categories.models import Category
from events.models import Event, EventStatus


def calendar_context(request):
    """Глобальный контекстный процессор семейного календаря."""
    counts = Event.objects.aggregate(
        total=Count("id"),
        active=Count(
            "id",
            filter=Q(is_completed=False) & ~Q(status=EventStatus.CANCELLED),
        ),
    )
    return {
        "all_categories": Category.objects.all(),
        "total_events_count": counts["total"],
        "active_events_count": counts["active"],
    }
