from django.db.models import Count
from django.views.generic import DetailView, ListView

from categories.models import Category
from family_calendar.utils import DataMixin


class CategoryListView(DataMixin, ListView):
    """Список категорий событий с подсчётом числа событий через CBV."""

    model = Category
    template_name = "categories/category_list.html"
    context_object_name = "categories"
    title_page = "Категории — Семейный календарь"
    paginate_by = None

    def get_queryset(self):
        return (
            Category.objects
            .annotate(events_count=Count("events"))
            .order_by("name")
        )


class CategoryDetailView(DataMixin, DetailView):
    """Детальная информация о категории и список её событий через CBV."""

    model = Category
    template_name = "categories/category_detail.html"
    context_object_name = "category"
    pk_url_kwarg = "category_id"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        category_events = (
            self.object.events
            .select_related("user", "category")
            .order_by("event_date")
        )
        return self.get_mixin_context(
            context,
            title=f"{self.object.name} — Семейный календарь",
            events=category_events,
        )
