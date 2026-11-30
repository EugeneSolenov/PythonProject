from django.shortcuts import render
from django.views.generic import TemplateView

from categories.models import Category
from events.models import Event
from family_calendar.utils import DataMixin


class HomePageView(DataMixin, TemplateView):
    """Главная страница: сводка метрик и ближайшие события через CBV."""

    template_name = "homepage/index.html"
    title_page = "Главная — Семейный календарь"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        total_events = Event.objects.count()
        upcoming_count = Event.objects.active().count()
        completed_count = Event.objects.completed().count()
        categories_count = Category.objects.count()

        recent_events = (
            Event.objects
            .select_related("category", "user")
            .order_by("event_date")[:3]
        )

        return self.get_mixin_context(
            context,
            total_events=total_events,
            upcoming_count=upcoming_count,
            completed_count=completed_count,
            categories_count=categories_count,
            recent_events=recent_events,
        )


def page_not_found(request, exception=None):
    """Кастомный обработчик ошибки 404."""
    return render(request, "404.html", status=404)
