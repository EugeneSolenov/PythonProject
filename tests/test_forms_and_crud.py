import os
import shutil
import tempfile
from datetime import date, timedelta
import django
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "family_calendar.settings")
django.setup()

from categories.models import Category                    # noqa: E402
from events.forms import EventFilterForm, EventForm        # noqa: E402
from events.models import Event, EventStatus              # noqa: E402
from users.models import User                              # noqa: E402

TEMP_MEDIA_ROOT = tempfile.mkdtemp(prefix="test_media_")


@override_settings(MEDIA_ROOT=TEMP_MEDIA_ROOT)
class FormsAndCRUDTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(TEMP_MEDIA_ROOT, ignore_errors=True)
        super().tearDownClass()

    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(
            name="Семейные дела",
            description="Быт, совместные поездки и встречи",
            icon="🏡",
        )
        cls.user = User.objects.create(
            name="Евгений Соленов",
            email="eugene.solenov@example.com",
        )
        cls.event = Event.objects.create(
            user=cls.user,
            category=cls.category,
            name="Покупка подарков",
            event_date=date.today() + timedelta(days=7),
            status=EventStatus.PLANNED,
            is_completed=False,
        )

    def setUp(self):
        self.client = Client()

    def test_filter_form_valid(self):
        """Проверка валидации формы фильтрации с корректными данными."""
        form_data = {
            "date": str(date.today()),
            "category": self.category.id,
            "user": self.user.id,
            "status": "PLANNED",
            "sort": "name_asc",
        }
        form = EventFilterForm(data=form_data)
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data["category"], self.category)
        self.assertEqual(form.cleaned_data["user"], self.user)

    def test_filter_form_invalid_date(self):
        """Проверка обработки некорректной даты в форме фильтрации."""
        form_data = {"date": "invalid-date-format"}
        form = EventFilterForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn("date", form.errors)

    def test_event_form_validation_min_length(self):
        """Проверка валидатора clean_name на минимальную длину."""
        form_data = {
            "name": "A",
            "event_date": str(date.today()),
            "category": self.category.id,
            "user": self.user.id,
            "status": EventStatus.PLANNED,
        }
        form = EventForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn("name", form.errors)

    def test_event_form_clean_duplicate_conflict(self):
        """Проверка бизнес-валидации: запрет дубликата активного события."""
        form_data = {
            "name": "Покупка подарков",
            "event_date": str(self.event.event_date),
            "category": self.category.id,
            "user": self.user.id,
            "status": EventStatus.PLANNED,
        }
        form = EventForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn("уже запланировано активное событие", str(form.errors))

    def test_event_form_edit_self_not_conflicting(self):
        """Редактирование не считает запись конфликтующей с собой."""
        form_data = {
            "name": "Покупка подарков",
            "event_date": str(self.event.event_date),
            "category": self.category.id,
            "user": self.user.id,
            "status": EventStatus.PLANNED,
            "is_completed": False,
        }
        form = EventForm(data=form_data, instance=self.event)
        self.assertTrue(form.is_valid(), form.errors)

    def test_event_create_get_and_post(self):
        """Проверка GET и POST при создании события через веб-форму."""
        # GET
        url = reverse("events:create")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "events/event_form.html")

        # POST
        image_content = (
            b"GIF89a\x01\x00\x01\x00\x00\x00\x00!\xf9\x04\x01\x00\x00\x00"
            b"\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;"
        )
        image = SimpleUploadedFile(
            "test_event.gif", image_content, content_type="image/gif"
        )

        post_data = {
            "name": "Генеральная уборка",
            "event_date": str(date.today() + timedelta(days=3)),
            "category": self.category.id,
            "user": self.user.id,
            "status": EventStatus.PLANNED,
            "image": image,
        }
        response = self.client.post(url, post_data)
        self.assertEqual(response.status_code, 302)
        created_event = Event.objects.get(name="Генеральная уборка")
        self.assertEqual(created_event.user, self.user)
        self.assertTrue(bool(created_event.image))

    def test_event_edit_get_and_post(self):
        """Проверка GET и POST при редактировании события."""
        url = reverse("events:edit", kwargs={"event_id": self.event.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Покупка подарков")

        post_data = {
            "name": "Покупка новогодних подарков (обновлено)",
            "event_date": str(self.event.event_date),
            "category": self.category.id,
            "user": self.user.id,
            "status": EventStatus.PLANNED,
        }
        response = self.client.post(url, post_data)
        self.assertEqual(response.status_code, 302)
        self.event.refresh_from_db()
        self.assertEqual(
            self.event.name, "Покупка новогодних подарков (обновлено)"
        )

    def test_event_cancel_post(self):
        """Проверка отмены события (изменение статуса на CANCELLED)."""
        url = reverse("events:cancel", kwargs={"event_id": self.event.id})
        # GET показывает подтверждение
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "events/event_confirm_cancel.html")

        # POST отменяет
        response = self.client.post(url)
        self.assertEqual(response.status_code, 302)
        self.event.refresh_from_db()
        self.assertEqual(self.event.status, EventStatus.CANCELLED)

    def test_event_delete_post(self):
        """Проверка удаления события (только POST)."""
        temp_event = Event.objects.create(
            user=self.user,
            category=self.category,
            name="Временное событие для удаления",
            event_date=date.today(),
        )
        url = reverse("events:delete", kwargs={"event_id": temp_event.id})

        # GET не удаляет объект
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Event.objects.filter(id=temp_event.id).exists())

        # POST удаляет объект
        response = self.client.post(url)
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Event.objects.filter(id=temp_event.id).exists())

    def test_missing_event_returns_404(self):
        """Проверка возврата 404 для несуществующих объектов."""
        urls = [
            reverse("events:detail", kwargs={"event_id": 99999}),
            reverse("events:edit", kwargs={"event_id": 99999}),
            reverse("events:cancel", kwargs={"event_id": 99999}),
            reverse("events:delete", kwargs={"event_id": 99999}),
        ]
        for url in urls:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 404)
