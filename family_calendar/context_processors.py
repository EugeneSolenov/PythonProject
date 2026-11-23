from categories.models import Category
from events.models import Event


def calendar_context(request):
    """Глобальный контекстный процессор семейного календаря."""
    return {
        "all_categories": Category.objects.all(),
        "total_events_count": Event.objects.count(),
        "active_events_count": Event.objects.active().count(),
    }
