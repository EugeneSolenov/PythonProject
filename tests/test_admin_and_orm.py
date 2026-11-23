import os
from datetime import date, timedelta
import django
from django.contrib.admin.sites import site
from django.test import RequestFactory, TestCase
from django.urls import reverse

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "family_calendar.settings")
django.setup()

from categories.models import Category                    # noqa: E402
from events.models import Event, EventStatus              # noqa: E402
from family_calendar.context_processors import (          # noqa: E402
    calendar_context,
)
from users.models import User                              # noqa: E402


class AdminAndORMAdvancedTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(
            name="Учеба и экзамены",
            description="Подготовка к сессии и сдача лабораторных",
            icon="🎓",
        )
        cls.user = User.objects.create(
            name="Алексей Соленов",
            email="alexey.solenov@example.com",
        )
        cls.event_active = Event.objects.create(
            user=cls.user,
            category=cls.category,
            name="Контрольная работа",
            event_date=date.today() + timedelta(days=2),
            status=EventStatus.PLANNED,
            is_completed=False,
        )
        cls.event_completed = Event.objects.create(
            user=cls.user,
            category=cls.category,
            name="Сдача реферата",
            event_date=date.today() - timedelta(days=5),
            status=EventStatus.COMPLETED,
            is_completed=True,
        )
        cls.event_cancelled = Event.objects.create(
            user=cls.user,
            category=cls.category,
            name="Отменённая лекция",
            event_date=date.today() + timedelta(days=1),
            status=EventStatus.CANCELLED,
            is_completed=False,
        )

    def test_admin_registration(self):
        """Проверка регистрации моделей в админ-панели."""
        self.assertIn(Category, site._registry)
        self.assertIn(User, site._registry)
        self.assertIn(Event, site._registry)

    def test_admin_custom_methods(self):
        """Проверка вычисляемых полей и бейджей в ModelAdmin."""
        category_admin = site._registry[Category]
        self.assertEqual(category_admin.events_count(self.category), 3)
        desc = category_admin.description_short(self.category)
        self.assertIn("Подготовка к сессии", desc)

        user_admin = site._registry[User]
        self.assertEqual(user_admin.events_count(self.user), 3)

        event_admin = site._registry[Event]
        badge = event_admin.status_badge(self.event_active)
        self.assertIn("Запланировано", badge)
        self.assertIn("#0d6efd", badge)

    def test_event_manager_and_queryset(self):
        """Проверка кастомных методов QuerySet и Manager."""
        active_events = Event.objects.active()
        self.assertIn(self.event_active, active_events)
        self.assertNotIn(self.event_completed, active_events)
        self.assertNotIn(self.event_cancelled, active_events)

        completed_events = Event.objects.completed()
        self.assertIn(self.event_completed, completed_events)
        self.assertNotIn(self.event_active, completed_events)

        cancelled_events = Event.objects.cancelled()
        self.assertIn(self.event_cancelled, cancelled_events)

        upcoming_events = Event.objects.upcoming()
        self.assertIn(self.event_active, upcoming_events)

        user_events = Event.objects.for_user(self.user.id)
        self.assertEqual(user_events.count(), 3)

        cat_events = Event.objects.for_category(self.category.id)
        self.assertEqual(cat_events.count(), 3)

    def test_get_absolute_url(self):
        """Проверка метода get_absolute_url для моделей."""
        cat_url = reverse(
            "categories:detail", kwargs={"category_id": self.category.id}
        )
        self.assertEqual(self.category.get_absolute_url(), cat_url)

        ev_url = reverse(
            "events:detail", kwargs={"event_id": self.event_active.id}
        )
        self.assertEqual(self.event_active.get_absolute_url(), ev_url)

    def test_context_processor(self):
        """Проверка работы глобального контекстного процессора."""
        request = RequestFactory().get("/")
        ctx = calendar_context(request)
        self.assertIn("all_categories", ctx)
        self.assertIn("total_events_count", ctx)
        self.assertIn("active_events_count", ctx)
        self.assertGreaterEqual(ctx["total_events_count"], 3)
        self.assertGreaterEqual(ctx["active_events_count"], 1)
