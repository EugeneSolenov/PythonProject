from datetime import date
from django.contrib import messages
from django.db.models import Count, Max, Min, Q
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    TemplateView,
    UpdateView,
)

from categories.models import Category
from events.forms import EventFilterForm, EventForm
from events.models import Event, EventStatus
from family_calendar.utils import DataMixin
from users.models import User


class EventListView(DataMixin, ListView):
    """Список событий с фильтрацией, сортировкой и пагинацией через CBV."""

    model = Event
    template_name = "events/event_list.html"
    context_object_name = "events"
    title_page = "События — Семейный календарь"
    paginate_by = 5
    allow_empty = True

    def _get_filter_form(self):
        if not hasattr(self, "_filter_form"):
            self._filter_form = EventFilterForm(self.request.GET or None)
        return self._filter_form

    def get_queryset(self):
        filter_form = self._get_filter_form()
        events_qs = Event.objects.select_related("category", "user")
        self._filter_error = None
        sort = "date_asc"

        if filter_form.is_bound and filter_form.is_valid():
            cd = filter_form.cleaned_data
            if cd.get("date"):
                events_qs = events_qs.filter(event_date=cd["date"])
            if cd.get("category"):
                events_qs = events_qs.filter(category=cd["category"])
            if cd.get("user"):
                events_qs = events_qs.filter(user=cd["user"])
            if cd.get("status"):
                events_qs = events_qs.filter(status=cd["status"])
            sort = cd.get("sort") or "date_asc"
        elif filter_form.is_bound and not filter_form.is_valid():
            self._filter_error = (
                "Проверьте корректность введённых параметров фильтрации."
            )
            raw_date = self.request.GET.get("date", "").strip()
            if raw_date:
                try:
                    d = date.fromisoformat(raw_date)
                    events_qs = events_qs.filter(event_date=d)
                except ValueError:
                    self._filter_error = (
                        "Некорректный формат даты (ожидается ГГГГ-ММ-ДД)"
                    )
            raw_cat = self.request.GET.get("category", "").strip()
            if raw_cat.isdigit():
                events_qs = events_qs.filter(category_id=int(raw_cat))
            raw_user = self.request.GET.get("user", "").strip()
            if raw_user.isdigit():
                events_qs = events_qs.filter(user_id=int(raw_user))
            raw_status = self.request.GET.get("status", "").strip()
            if raw_status in (
                EventStatus.PLANNED,
                EventStatus.COMPLETED,
                EventStatus.CANCELLED,
            ):
                events_qs = events_qs.filter(status=raw_status)
            elif raw_status == "active":
                events_qs = events_qs.active()
            elif raw_status == "completed":
                events_qs = events_qs.completed()
            sort = self.request.GET.get("sort", "date_asc").strip()
        else:
            sort = self.request.GET.get("sort", "date_asc").strip()

        sort_fields = {
            "date_asc": ["event_date", "pk"],
            "date": ["event_date", "pk"],
            "date_desc": ["-event_date", "-pk"],
            "-date": ["-event_date", "-pk"],
            "name_asc": ["name", "event_date"],
            "name": ["name", "event_date"],
            "category": ["category__name", "event_date"],
            "user": ["user__name", "event_date"],
        }
        self._current_sort = sort
        ordering = sort_fields.get(sort, ["event_date", "pk"])
        return events_qs.order_by(*ordering)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        paginator = context.get("paginator")
        total_count = (
            paginator.count if paginator is not None else len(self.object_list)
        )
        return self.get_mixin_context(
            context,
            filter_form=self._get_filter_form(),
            total_count=total_count,
            selected_date=self.request.GET.get("date", ""),
            selected_category=self.request.GET.get("category", ""),
            selected_user=self.request.GET.get("user", ""),
            selected_status=self.request.GET.get("status", ""),
            sort=getattr(self, "_current_sort", "date_asc"),
            error=getattr(self, "_filter_error", None),
        )


class EventDetailView(DataMixin, DetailView):
    """Детальная карточка события по идентификатору через CBV DetailView."""

    model = Event
    template_name = "events/event_detail.html"
    context_object_name = "event"
    pk_url_kwarg = "event_id"

    def get_queryset(self):
        return Event.objects.select_related("category", "user")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(
            context,
            title=f"{self.object.name} — Семейный календарь",
            days_left=self.object.days_until(),
        )


class EventCreateView(DataMixin, CreateView):
    """Создание нового события календаря через CBV CreateView."""

    model = Event
    form_class = EventForm
    template_name = "events/event_form.html"
    title_page = "Создание нового события"

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(
            self.request,
            f"Событие «{self.object.name}» успешно создано!",
        )
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(
            context,
            button_text="Создать событие",
        )


class EventUpdateView(DataMixin, UpdateView):
    """Редактирование существующего события через CBV UpdateView."""

    model = Event
    form_class = EventForm
    template_name = "events/event_form.html"
    pk_url_kwarg = "event_id"

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(
            self.request,
            f"Событие «{self.object.name}» успешно обновлено!",
        )
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(
            context,
            title=f"Редактирование события: {self.object.name}",
            button_text="Сохранить изменения",
        )


class EventCancelView(DataMixin, DetailView):
    """Отмена события (изменение статуса на CANCELLED). Только POST."""

    model = Event
    template_name = "events/event_confirm_cancel.html"
    context_object_name = "event"
    pk_url_kwarg = "event_id"
    title_page = "Отмена события"

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        self.object.cancel()
        messages.info(request, f"Событие «{self.object.name}» отменено.")
        return redirect("events:detail", event_id=self.object.id)


class EventDeleteView(DataMixin, DeleteView):
    """Удаление события из базы данных через CBV DeleteView."""

    model = Event
    template_name = "events/event_confirm_delete.html"
    context_object_name = "event"
    pk_url_kwarg = "event_id"
    title_page = "Удаление события"
    success_url = reverse_lazy("events:list")

    def form_valid(self, form):
        event_name = self.object.name
        response = super().form_valid(form)
        messages.warning(self.request, f"Событие «{event_name}» удалено.")
        return response


class EventSearchView(DataMixin, ListView):
    """Поиск событий по дате и/или строковому запросу через CBV ListView."""

    model = Event
    template_name = "events/search.html"
    context_object_name = "events"
    title_page = "Поиск событий — Семейный календарь"
    paginate_by = None

    def get_queryset(self):
        search_date = self.request.GET.get("date", "").strip()
        query = self.request.GET.get("q", "").strip()

        if not (search_date or query):
            return Event.objects.none()

        events_qs = Event.objects.select_related("category", "user")

        if search_date:
            try:
                parsed_date = date.fromisoformat(search_date)
                events_qs = events_qs.filter(event_date=parsed_date)
            except ValueError:
                pass

        if query:
            events_qs = events_qs.filter(
                Q(name__icontains=query)
                | Q(category__name__icontains=query)
                | Q(user__name__icontains=query)
            )

        return events_qs.order_by("event_date", "name")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(
            context,
            search_date=self.request.GET.get("date", "").strip(),
            query=self.request.GET.get("q", "").strip(),
        )


class StatisticsView(DataMixin, TemplateView):
    """Статистика календаря на основе Django ORM через CBV TemplateView."""

    template_name = "events/statistics.html"
    title_page = "Статистика — Семейный календарь"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        summary = Event.objects.aggregate(
            total_events=Count("id"),
            active_events=Count(
                "id",
                filter=(
                    Q(is_completed=False) & ~Q(status=EventStatus.CANCELLED)
                ),
            ),
            completed_events=Count("id", filter=Q(is_completed=True)),
            earliest_date=Min("event_date"),
            latest_date=Max("event_date"),
        )

        category_stats = (
            Category.objects
            .annotate(events_count=Count("events"))
            .order_by("-events_count", "name")
        )

        user_stats = (
            User.objects
            .annotate(events_count=Count("events"))
            .order_by("-events_count", "name")
        )

        popular_categories = [
            cat for cat in category_stats if cat.events_count > 1
        ]

        return self.get_mixin_context(
            context,
            summary=summary,
            category_stats=category_stats,
            user_stats=user_stats,
            popular_categories=popular_categories,
        )
