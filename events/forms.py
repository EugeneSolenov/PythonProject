from django import forms

from categories.models import Category
from events.models import Event, EventStatus
from users.models import User


class EventFilterForm(forms.Form):
    """Форма фильтрации и сортировки событий календаря."""

    date = forms.DateField(
        required=False,
        widget=forms.DateInput(
            attrs={
                "type": "date",
                "class": "form-control",
            }
        ),
        label="Дата",
    )
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(),
        required=False,
        empty_label="Все категории",
        widget=forms.Select(attrs={"class": "form-select"}),
        label="Категория",
    )
    user = forms.ModelChoiceField(
        queryset=User.objects.all(),
        required=False,
        empty_label="Все члены семьи",
        widget=forms.Select(attrs={"class": "form-select"}),
        label="Член семьи",
    )
    status = forms.ChoiceField(
        choices=[
            ("", "Все статусы"),
            (EventStatus.PLANNED, "Запланировано"),
            (EventStatus.COMPLETED, "Выполнено"),
            (EventStatus.CANCELLED, "Отменено"),
        ],
        required=False,
        widget=forms.Select(attrs={"class": "form-select"}),
        label="Статус",
    )
    sort = forms.ChoiceField(
        choices=[
            ("date_asc", "По дате (сначала ближайшие)"),
            ("date_desc", "По дате (сначала поздние)"),
            ("name_asc", "По названию (А-Я)"),
            ("category", "По категории"),
            ("user", "По члену семьи"),
        ],
        required=False,
        widget=forms.Select(attrs={"class": "form-select"}),
        label="Сортировка",
    )


class EventForm(forms.ModelForm):
    """Форма создания и редактирования события календаря."""

    class Meta:
        model = Event
        fields = [
            "name",
            "event_date",
            "category",
            "user",
            "status",
            "is_completed",
            "image",
        ]
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Введите название события",
                }
            ),
            "event_date": forms.DateInput(
                attrs={
                    "type": "date",
                    "class": "form-control",
                }
            ),
            "category": forms.Select(attrs={"class": "form-select"}),
            "user": forms.Select(attrs={"class": "form-select"}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "is_completed": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
            "image": forms.FileInput(attrs={"class": "form-control"}),
        }
        labels = {
            "name": "Название события",
            "event_date": "Дата проведения",
            "category": "Категория",
            "user": "Ответственный",
            "status": "Текущий статус",
            "is_completed": "Отметка выполнения",
            "image": "Изображение / памятка",
        }
        help_texts = {
            "name": "Не менее 2 символов.",
            "event_date": "Дата события.",
            "image": "Необязательное фото или изображение события.",
        }

    def clean_name(self):
        name = self.cleaned_data.get("name", "").strip()
        if len(name) < 2:
            raise forms.ValidationError(
                "Название события должно содержать не менее 2 символов."
            )
        return name

    def clean(self):
        cleaned_data = super().clean()
        user = cleaned_data.get("user")
        event_date = cleaned_data.get("event_date")
        name = cleaned_data.get("name")
        status = cleaned_data.get("status")

        if user and event_date and name and status != EventStatus.CANCELLED:
            conflicts = Event.objects.filter(
                user=user,
                event_date=event_date,
                name__iexact=name,
            ).exclude(status=EventStatus.CANCELLED)

            if self.instance.pk:
                conflicts = conflicts.exclude(pk=self.instance.pk)

            if conflicts.exists():
                raise forms.ValidationError(
                    f"У пользователя «{user.name}» уже запланировано "
                    f"активное событие «{name}» на эту дату."
                )
        return cleaned_data


class CategoryForm(forms.ModelForm):
    """Форма создания и редактирования категории."""

    class Meta:
        model = Category
        fields = ["name", "icon", "description"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "icon": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(
                attrs={"class": "form-control", "rows": 3}
            ),
        }
