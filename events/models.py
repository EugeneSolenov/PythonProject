from datetime import date
from django.db import models
from django.urls import reverse

from categories.models import Category
from users.models import User


class EventStatus(models.TextChoices):
    PLANNED = "PLANNED", "Запланировано"
    COMPLETED = "COMPLETED", "Выполнено"
    CANCELLED = "CANCELLED", "Отменено"


class EventQuerySet(models.QuerySet):
    """Пользовательский QuerySet с методами фильтрации."""

    def active(self):
        """Актуальные (не завершённые и не отменённые) события."""
        return self.filter(
            is_completed=False,
        ).exclude(status=EventStatus.CANCELLED)

    def completed(self):
        """Завершённые события."""
        return self.filter(
            models.Q(is_completed=True)
            | models.Q(status=EventStatus.COMPLETED)
        )

    def cancelled(self):
        """Отменённые события."""
        return self.filter(status=EventStatus.CANCELLED)

    def for_date(self, target_date):
        """События на указанную дату."""
        return self.filter(event_date=target_date)

    def upcoming(self, today=None):
        """Предстоящие активные события."""
        d = today or date.today()
        return self.active().filter(event_date__gte=d)

    def for_user(self, user_id):
        """События выбранного пользователя."""
        return self.filter(user_id=user_id)

    def for_category(self, category_id):
        """События выбранной категории."""
        return self.filter(category_id=category_id)


class EventManager(models.Manager):
    """Пользовательский менеджер модели событий."""

    def get_queryset(self):
        return EventQuerySet(self.model, using=self._db)

    def active(self):
        return self.get_queryset().active()

    def completed(self):
        return self.get_queryset().completed()

    def cancelled(self):
        return self.get_queryset().cancelled()

    def for_date(self, target_date):
        return self.get_queryset().for_date(target_date)

    def upcoming(self, today=None):
        return self.get_queryset().upcoming(today)

    def for_user(self, user_id):
        return self.get_queryset().for_user(user_id)

    def for_category(self, category_id):
        return self.get_queryset().for_category(category_id)


class Event(models.Model):
    """Модель события семейного календаря."""

    EventStatus = EventStatus

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="events",
        verbose_name="Пользователь",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="events",
        verbose_name="Категория",
    )
    name = models.CharField(
        max_length=200,
        verbose_name="Название события",
    )
    event_date = models.DateField(
        verbose_name="Дата события",
    )
    status = models.CharField(
        max_length=20,
        choices=EventStatus.choices,
        default=EventStatus.PLANNED,
        verbose_name="Статус события",
    )
    is_completed = models.BooleanField(
        default=False,
        verbose_name="Событие завершено",
    )
    image = models.ImageField(
        upload_to="events/",
        blank=True,
        null=True,
        verbose_name="Изображение события",
    )

    objects = EventManager()

    class Meta:
        ordering = ["event_date", "pk"]
        verbose_name = "Событие"
        verbose_name_plural = "События"

    def __str__(self):
        status_label = self.get_status_display()
        cat_name = self.category.name if self.category else ""
        return f"{self.name} — {self.event_date} ({cat_name}, {status_label})"

    def save(self, *args, **kwargs):
        # Синхронизация is_completed и status
        if self.is_completed and self.status == EventStatus.PLANNED:
            self.status = EventStatus.COMPLETED
        elif self.status == EventStatus.COMPLETED:
            self.is_completed = True
        elif self.status in (EventStatus.PLANNED, EventStatus.CANCELLED):
            self.is_completed = False
        super().save(*args, **kwargs)

    def complete(self):
        """Помечает событие как выполненное."""
        self.status = EventStatus.COMPLETED
        self.is_completed = True
        self.save(update_fields=["status", "is_completed"])

    def mark_completed(self):
        """Синоним complete для обратной совместимости."""
        self.complete()

    def cancel(self):
        """Отменяет событие."""
        self.status = EventStatus.CANCELLED
        self.is_completed = False
        self.save(update_fields=["status", "is_completed"])

    def days_until(self, today=None):
        """Количество дней до события."""
        current_date = today or date.today()
        return (self.event_date - current_date).days

    def is_upcoming(self, today=None):
        """Проверяет, является ли событие предстоящим."""
        is_planned = self.status == EventStatus.PLANNED
        return self.days_until(today) >= 0 and is_planned

    def get_absolute_url(self):
        """Возвращает канонический URL карточки события."""
        return reverse("events:detail", kwargs={"event_id": self.pk})

    @property
    def category_icon(self):
        """Иконка категории для шаблонов."""
        return self.category.icon if self.category else ""

    @property
    def user_name(self):
        """Имя ответственного пользователя для шаблонов."""
        return self.user.name if self.user else ""

    @property
    def user_email(self):
        """Email ответственного пользователя для шаблонов."""
        return self.user.email if self.user else ""
