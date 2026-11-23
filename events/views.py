from datetime import date
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Max, Min, Q
from django.shortcuts import get_object_or_404, redirect, render

from categories.models import Category
from events.forms import EventFilterForm, EventForm
from events.models import Event, EventStatus
from users.models import User


def events(request):
    """Список событий календаря с фильтрацией через форму и пагинацией."""
    filter_form = EventFilterForm(request.GET or None)
    events_qs = Event.objects.select_related("category", "user")

    selected_date = None
    selected_category = None
    selected_user = None
    selected_status = None
    sort = "date_asc"
    error = None

    if filter_form.is_bound and filter_form.is_valid():
        cd = filter_form.cleaned_data
        selected_date = cd.get("date")
        selected_category = cd.get("category")
        selected_user = cd.get("user")
        selected_status = cd.get("status")
        sort = cd.get("sort") or "date_asc"

        if selected_date:
            events_qs = events_qs.filter(event_date=selected_date)
        if selected_category:
            events_qs = events_qs.filter(category=selected_category)
        if selected_user:
            events_qs = events_qs.filter(user=selected_user)
        if selected_status:
            events_qs = events_qs.filter(status=selected_status)
    elif filter_form.is_bound and not filter_form.is_valid():
        error = "Проверьте корректность введённых параметров фильтрации."
        # Обработка строковых параметров для обратной совместимости
        raw_date = request.GET.get("date", "").strip()
        if raw_date:
            try:
                d = date.fromisoformat(raw_date)
                events_qs = events_qs.filter(event_date=d)
            except ValueError:
                error = "Некорректный формат даты (ожидается ГГГГ-ММ-ДД)"
        raw_cat = request.GET.get("category", "").strip()
        if raw_cat.isdigit():
            events_qs = events_qs.filter(category_id=int(raw_cat))
        raw_user = request.GET.get("user", "").strip()
        if raw_user.isdigit():
            events_qs = events_qs.filter(user_id=int(raw_user))
        raw_status = request.GET.get("status", "").strip()
        if raw_status == "active":
            events_qs = events_qs.active()
        elif raw_status == "completed":
            events_qs = events_qs.completed()
        sort = request.GET.get("sort", "date_asc").strip()
    else:
        # Несвязанная форма: проверяем GET-параметр sort
        sort = request.GET.get("sort", "date_asc").strip()

    # Сортировка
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
    ordering = sort_fields.get(sort, ["event_date", "pk"])
    events_qs = events_qs.order_by(*ordering)

    # Пагинация
    total_count = events_qs.count()
    paginator = Paginator(events_qs, 5)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "events": page_obj,
        "page_obj": page_obj,
        "filter_form": filter_form,
        "total_count": total_count,
        "selected_date": request.GET.get("date", ""),
        "selected_category": request.GET.get("category", ""),
        "selected_user": request.GET.get("user", ""),
        "selected_status": request.GET.get("status", ""),
        "sort": sort,
        "categories": Category.objects.order_by("name"),
        "users": User.objects.order_by("name"),
        "error": error,
    }
    return render(request, "events/event_list.html", context)


def event_detail(request, event_id):
    """Детальная карточка события по идентификатору через Django ORM."""
    event = (
        Event.objects
        .select_related("category", "user")
        .filter(pk=event_id)
        .first()
    )

    days_left = event.days_until() if event is not None else None

    context = {
        "event": event,
        "days_left": days_left,
    }
    return render(
        request,
        "events/event_detail.html",
        context,
        status=404 if event is None else 200,
    )


def event_create(request):
    """Создание нового события календаря через ModelForm."""
    if request.method == "POST":
        form = EventForm(request.POST, request.FILES)
        if form.is_valid():
            event = form.save()
            messages.success(
                request, f"Событие «{event.name}» успешно создано!"
            )
            return redirect("events:detail", event_id=event.id)
    else:
        form = EventForm()

    return render(
        request,
        "events/event_form.html",
        {
            "form": form,
            "title": "Создание нового события",
            "button_text": "Создать событие",
        },
    )


def event_edit(request, event_id):
    """Редактирование существующего события через ModelForm."""
    event = get_object_or_404(Event, id=event_id)
    if request.method == "POST":
        form = EventForm(request.POST, request.FILES, instance=event)
        if form.is_valid():
            event = form.save()
            messages.success(
                request, f"Событие «{event.name}» успешно обновлено!"
            )
            return redirect("events:detail", event_id=event.id)
    else:
        form = EventForm(instance=event)

    return render(
        request,
        "events/event_form.html",
        {
            "form": form,
            "event": event,
            "title": f"Редактирование события: {event.name}",
            "button_text": "Сохранить изменения",
        },
    )


def event_cancel(request, event_id):
    """Отмена события (изменение статуса на CANCELLED). Только POST."""
    event = get_object_or_404(Event, id=event_id)
    if request.method == "POST":
        event.cancel()
        messages.info(request, f"Событие «{event.name}» отменено.")
        return redirect("events:detail", event_id=event.id)

    return render(
        request,
        "events/event_confirm_cancel.html",
        {"event": event},
    )


def event_delete(request, event_id):
    """Удаление события из базы данных. Только POST."""
    event = get_object_or_404(Event, id=event_id)
    if request.method == "POST":
        event_name = event.name
        event.delete()
        messages.warning(request, f"Событие «{event_name}» удалено.")
        return redirect("events:list")

    return render(
        request,
        "events/event_confirm_delete.html",
        {"event": event},
    )


def search_events(request):
    """Поиск событий по дате и/или строковому запросу через Django ORM."""
    search_date = request.GET.get("date", "").strip()
    query = request.GET.get("q", "").strip()
    events_found = []

    if search_date or query:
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

        events_found = events_qs.order_by("event_date", "name")

    return render(
        request,
        "events/search.html",
        {
            "search_date": search_date,
            "query": query,
            "events": events_found,
        },
    )


def statistics(request):
    """Статистика календаря на основе Django ORM (aggregate, annotate)."""
    summary = Event.objects.aggregate(
        total_events=Count("id"),
        active_events=Count(
            "id",
            filter=Q(is_completed=False) & ~Q(status=EventStatus.CANCELLED),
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

    context = {
        "summary": summary,
        "category_stats": category_stats,
        "user_stats": user_stats,
        "popular_categories": popular_categories,
    }
    return render(request, "events/statistics.html", context)
