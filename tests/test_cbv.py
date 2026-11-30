import os
from datetime import date, timedelta
import django
from django.test import Client, TestCase
from django.urls import reverse
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    TemplateView,
    UpdateView,
)

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "family_calendar.settings")
django.setup()

from categories.models import Category                    # noqa: E402
from categories.views import (                            # noqa: E402
    CategoryDetailView,
    CategoryListView,
)
from events.models import Event, EventStatus              # noqa: E402
from events.views import (                                # noqa: E402
    EventCancelView,
    EventCreateView,
    EventDeleteView,
    EventDetailView,
    EventListView,
    EventSearchView,
    EventUpdateView,
    StatisticsView,
)
from family_calendar.utils import DataMixin               # noqa: E402
from homepage.views import HomePageView                   # noqa: E402
from users.models import User                              # noqa: E402


class CBVAndMixinTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(
            name="Спорт и здоровье",
            description="Тренировки и прогулки",
            icon="🏃",
        )
        cls.user = User.objects.create(
            name="Иван Соленов",
            email="ivan.cbv@example.com",
        )
        for i in range(1, 8):
            Event.objects.create(
                user=cls.user,
                category=cls.category,
                name=f"Пробежка №{i}",
                event_date=date.today() + timedelta(days=i),
                status=EventStatus.PLANNED,
            )

    def setUp(self):
        self.client = Client()

    def test_cbv_inheritance_and_datamixin(self):
        """Проверка наследования CBV от стандартных классов и DataMixin."""
        self.assertTrue(issubclass(HomePageView, DataMixin))
        self.assertTrue(issubclass(HomePageView, TemplateView))

        self.assertTrue(issubclass(EventListView, DataMixin))
        self.assertTrue(issubclass(EventListView, ListView))

        self.assertTrue(issubclass(EventDetailView, DataMixin))
        self.assertTrue(issubclass(EventDetailView, DetailView))

        self.assertTrue(issubclass(EventCreateView, DataMixin))
        self.assertTrue(issubclass(EventCreateView, CreateView))

        self.assertTrue(issubclass(EventUpdateView, DataMixin))
        self.assertTrue(issubclass(EventUpdateView, UpdateView))

        self.assertTrue(issubclass(EventDeleteView, DataMixin))
        self.assertTrue(issubclass(EventDeleteView, DeleteView))

        self.assertTrue(issubclass(EventCancelView, DataMixin))
        self.assertTrue(issubclass(EventSearchView, ListView))
        self.assertTrue(issubclass(StatisticsView, TemplateView))
        self.assertTrue(issubclass(CategoryListView, ListView))
        self.assertTrue(issubclass(CategoryDetailView, DetailView))

    def test_datamixin_context_and_titles(self):
        """Проверка формирования заголовка и контекста через DataMixin."""
        response = self.client.get(reverse("homepage:index"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["title"], "Главная — Семейный календарь"
        )

        response = self.client.get(reverse("events:list"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["title"], "События — Семейный календарь"
        )

        response = self.client.get(reverse("events:create"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["title"], "Создание нового события"
        )

    def test_listview_pagination_and_filter_preservation(self):
        """Проверка постраничного вывода ListView и сохранения фильтров."""
        url = reverse("events:list")
        response = self.client.get(
            url, {"category": self.category.id, "page": 2}
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["is_paginated"])
        self.assertEqual(response.context["page_obj"].number, 2)
        self.assertEqual(len(response.context["events"]), 2)
        self.assertContains(response, f"category={self.category.id}")

    def test_statistics_displays_category_and_user_names(self):
        """Проверка отображения имён категорий и пользователей в статистике."""
        response = self.client.get(reverse("events:statistics"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Спорт и здоровье")
        self.assertContains(response, "Иван Соленов")
        self.assertContains(response, "ivan.cbv@example.com")

    def test_flash_messages_rendered_in_base_template(self):
        """Проверка отображения сообщений django.contrib.messages."""
        url = reverse("events:create")
        response = self.client.post(
            url,
            {
                "name": "Событие с уведомлением",
                "event_date": str(date.today() + timedelta(days=10)),
                "category": self.category.id,
                "user": self.user.id,
                "status": EventStatus.PLANNED,
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "успешно создано!")
