# Семейный календарь — Веб-приложение на Django (ПР5, ПР6, ПР7, ПР9, ПР10, ПР11, ПР13)

Индивидуальный сквозной учебный проект по дисциплине «Технологии разработки приложений на базе фреймворков».
Проект представляет собой менеджер персональных и семейных событий, напоминаний и памятных дат с консольным интерфейсом (ПР1–ПР3), веб-интерфейсом на базе Django с шаблонами DTL (ПР5 и ПР6), слоем реляционной базы данных SQLite (ПР7), объектно-реляционным слоем **Django ORM** (ПР9), кастомизированной **административной панелью Django** с расширенным ORM (ПР10) и полнофункциональным слоем **веб-форм Django** с CRUD-операциями и медиафайлами (ПР11).

---

## 1. Назначение проекта

«Семейный календарь» — приложение для учёта важных дат, семейных праздников, учебных дедлайнов и повседневных дел нескольких пользователей.
Проект развивается поэтапно:
- **ПР1–ПР3**: консольное приложение, модульная структура, объектная модель (`Event`, `User`), хранение данных в JSON, автоматические тесты;
- **ПР5**: добавление веб-слоя на Django: HTTP-запросы/ответы, трехуровневая маршрутизация URL, view-функции, обработка ошибок 404, подключение Bootstrap;
- **ПР6**: перевод веб-интерфейса на **Django Template Language (DTL)**: базовый шаблон, наследование, включаемые компоненты (`{% include %}`), пространства имён URL, фильтры шаблонов, передача контекста, статические файлы (CSS, JS, логотип);
- **ПР7**: внедрение слоя реляционной базы данных **SQLite**: проектирование таблиц, первичных и внешних ключей (`FOREIGN KEY`), модуль подключения `db/database.py` (`PRAGMA foreign_keys = ON`), скрипт импорта данных `db/import_json.py`, 12 SQL-запросов (`sql/queries.sql`), поиск по дате и страница статистики;
- **ПР9**: переход слоя доступа к данным на **Django ORM**: разработка моделей `Category`, `User`, `Event`, настройка связей `ForeignKey` (`on_delete=PROTECT/CASCADE`, `related_name`), миграции данных из SQLite (`db/import_sqlite_to_orm.py`), QuerySet API, фильтрация, исключение записей (`exclude`), поиск через `Q`-объекты, сортировка, агрегация (`aggregate`, `annotate`), пагинация (`Paginator`) с `{% querystring %}`;
- **ПР10**: кастомизация **административной панели Django** и продвинутый ORM: регистрация моделей `Category`, `User`, `Event` через `ModelAdmin`, настройка `list_display`, `list_filter`, `search_fields`, `list_editable`, `date_hierarchy`, `fieldsets`, цветных индикаторов статуса, перечисление `TextChoices` (`EventStatus`), кастомный менеджер `EventManager` и `EventQuerySet` (`active`, `completed`, `cancelled`, `upcoming`), канонические адреса `get_absolute_url()`, глобальный контекстный процессор `calendar_context`, суперпользователь `admin`, интеграция `django-debug-toolbar`;
- **ПР11**: реализация слоя **форм Django (Form и ModelForm)**: форма фильтрации `EventFilterForm`, формы создания и редактирования `EventForm` и `CategoryForm`, валидация данных (`clean_name()`, предотвращение конфликтов дубликатов в `clean()`), CRUD-представления (`event_create`, `event_edit`, `event_cancel`, `event_delete`), строгая защита от CSRF (`{% csrf_token %}`), загрузка и отображение медиафайлов/изображений событий (`ImageField`, `MEDIA_ROOT`, `MEDIA_URL`, `enctype="multipart/form-data"`);
- **ПР13**: перевод представлений на **классы представлений (CBV)** (`TemplateView`, `ListView`, `DetailView`, `CreateView`, `UpdateView`, `DeleteView`) и унификация рутинных операций (заголовков страниц, пагинации по 5 элементов, дополнительного контекста) с помощью примеси `DataMixin` (`family_calendar/utils.py`).

---

## 2. Используемые технологии

- **Python 3.14**
- **Django 5.2**
- **Django ORM** (QuerySet, Manager, Q-объекты, TextChoices, aggregate, annotate, Paginator)
- **Django Admin** (кастомизация ModelAdmin, fieldsets, list_display, list_filter, search_fields)
- **Django Forms & ModelForm** (валидация, чистка данных, CSRF-защита)
- **Pillow 12.3** (обработка и загрузка изображений)
- **django-debug-toolbar** (профилирование и оптимизация SQL-запросов)
- **Миграции Django** (`makemigrations`, `migrate`, `showmigrations`)
- **SQLite 3 & SQL** (хранение данных в `db.sqlite3` и `data/calendar.sqlite`)
- **Django Template Language (DTL)**
- **HTML5 & CSS3**
- **Bootstrap 5.3** (адаптивная сетка, компоненты форм и карточек)
- **JavaScript** (клиентская динамика)
- **pytest** (58 автоматизированных тестов)
- **flake8** (статический анализ кода по стандарту PEP 8)
- **Git** (контроль версий)

---

## 3. Модели данных и административная панель (ПР10)

### 3.1. Модели и статусы событий

1. **`Category` (`categories/models.py`)**:
   - `name`, `description`, `icon`, метод `get_absolute_url()`.
2. **`User` (`users/models.py`)**:
   - `name`, `email`.
3. **`Event` (`events/models.py`)**:
   - `name`, `event_date`, `category`, `user`, `status`, `is_completed`, `image`.
   - Перечисление статусов `EventStatus(models.TextChoices)`:
     - `PLANNED` — «Запланировано»
     - `COMPLETED` — «Выполнено»
     - `CANCELLED` — «Отменено»
   - Кастомный `EventManager` и `EventQuerySet`:
     - `.active()` — выборка только актуальных не отменённых событий;
     - `.completed()` — выборка завершённых событий;
     - `.cancelled()` — выборка отменённых событий;
     - `.upcoming()` — выборка предстоящих активных событий;
     - `.for_date(date)` — события на конкретный день;
     - `.for_user(user_id)` / `.for_category(category_id)`.
   - Методы: `complete()`, `cancel()`, `days_until()`, `is_upcoming()`, `get_absolute_url()`.

### 3.2. Административная панель Django (`/admin/`)

- Доступ: суперпользователь `admin` / пароль `adminpass123`.
- `CategoryAdmin`: отображение `id`, `name`, `icon`, `description_short`, вычисляемое поле `events_count`, поиск по названию и описанию.
- `UserAdmin`: отображение `id`, `name`, `email`, вычисляемое поле `events_count`, поиск по имени и email.
- `EventAdmin`: отображение `id`, `name`, `event_date`, `category`, `user`, `status`, `is_completed`, цветной индикатор `status_badge`, фильтры по статусу, дате, категории, пользователю, быстрый поиск и редактирование статусов прямо в списке (`list_editable`).

---

## 4. Веб-формы, CRUD и медиафайлы (ПР11)

### 4.1. Формы (`events/forms.py`)

1. **`EventFilterForm(forms.Form)`**: форма GET-фильтрации по дате, категории (`ModelChoiceField`), члену семьи (`ModelChoiceField`), статусу и сортировке.
2. **`EventForm(forms.ModelForm)`**: форма создания и редактирования событий. Включает поля `name`, `event_date`, `category`, `user`, `status`, `is_completed`, `image`.
   - Валидатор `clean_name()`: проверка минимальной длины названия (не менее 2 символов).
   - Валидатор `clean()`: бизнес-проверка предотвращения дублирования активных событий на одну дату для одного пользователя с корректной обработкой `self.instance.pk`.
3. **`CategoryForm(forms.ModelForm)`**: форма для добавления и изменения категорий.

### 4.2. Пользовательские CRUD-сценарии

- **Создание события (`events:create`)**: страница `/events/create/`, обработка формы с валидацией, загрузкой картинки и редиректом на карточку.
- **Редактирование события (`events:edit`)**: страница `/events/<id>/edit/`, форма с предзаполненными данными экземпляра.
- **Отмена события (`events:cancel`)**: страница `/events/<id>/cancel/`, штатная отмена со сменой статуса на `CANCELLED` через безопасный POST-запрос.
- **Удаление события (`events:delete`)**: страница `/events/<id>/delete/`, удаление из БД только после подтверждения через POST.
- **Загрузка изображений**: загружаемые файлы сохраняются в `media/events/` и раздаются через `MEDIA_URL` в режиме отладки.

---

## 5. Структура проекта

```text
PythonProject/
├── manage.py                          # Точка входа для команд управления Django
├── requirements.txt                   # Зависимости проекта
├── README.md                          # Документация проекта (ПР5–ПР11)
├── pytest.ini                         # Конфигурация для запуска тестов pytest
├── .flake8                            # Конфигурация статического анализатора flake8
├── db.sqlite3                         # База данных Django ORM (SQLite)
├── media/                             # Каталог загружаемых медиафайлов (ПР11)
│   └── events/                        # Загруженные изображения событий
│
├── family_calendar/                   # Пакет конфигурации Django-проекта
│   ├── settings.py                    # Настройки (Apps, Middleware, Media, Context Processors)
│   ├── urls.py                        # Корневой маршрутизатор, медиа-раздача, admin.site
│   ├── context_processors.py          # Глобальный контекстный процессор (ПР10)
│   ├── asgi.py
│   └── wsgi.py
│
├── homepage/                          # Django-приложение: Главная страница
│   ├── views.py                       # index, page_not_found
│   ├── urls.py                        # namespace 'homepage'
│   └── templates/homepage/index.html  # Главная страница (сводка метрик, ближайшие события)
│
├── events/                            # Django-приложение: События календаря
│   ├── models.py                      # Модель Event, EventStatus(TextChoices), EventManager (ПР10, ПР11)
│   ├── forms.py                       # EventFilterForm, EventForm, CategoryForm (ПР11)
│   ├── admin.py                       # Настройка EventAdmin в Django Admin (ПР10)
│   ├── views.py                       # events (фильтрация), event_create, event_edit, event_cancel, event_delete, search, statistics
│   ├── urls.py                        # namespace 'events'
│   ├── migrations/
│   │   ├── 0001_initial.py            # Создание модели Event
│   │   ├── 0002_event_status.py       # Добавление поля status (TextChoices, ПР10)
│   │   └── 0003_event_image.py        # Добавление поля image (ImageField, ПР11)
│   └── templates/events/
│       ├── event_list.html            # Список событий с фильтрацией через форму и пагинацией
│       ├── event_detail.html          # Карточка события с фото, статусом и кнопками действий
│       ├── event_form.html            # Форма создания и редактирования (Bootstrap 5, CSRF)
│       ├── event_confirm_cancel.html  # Страница подтверждения отмены события
│       ├── event_confirm_delete.html  # Страница подтверждения удаления события
│       ├── search.html                # Поиск по дате и тексту
│       ├── statistics.html            # Аналитика на основе ORM
│       └── includes/
│           ├── event_card.html        # Карточка события с превью фото и действиями
│           └── event_status.html      # Бейдж статуса
│
├── categories/                        # Django-приложение: Категории событий
│   ├── models.py                      # Модель Category, get_absolute_url()
│   ├── admin.py                       # Настройка CategoryAdmin в Django Admin (ПР10)
│   ├── views.py                       # categories, category_detail
│   └── templates/categories/          # Шаблоны категорий
│
├── users/                             # Django-приложение: Пользователи
│   ├── models.py                      # Модель User
│   ├── admin.py                       # Настройка UserAdmin в Django Admin (ПР10)
│   └── views.py
│
├── templates/                         # Общепроектные шаблоны
│   ├── base.html                      # Базовый каркас с навигацией и футером
│   ├── 404.html                       # Страница ошибки 404
│   └── includes/
│       └── navigation.html            # Навигационное меню сайта со ссылкой создания
│
├── tests/                             # Автоматизированные тесты pytest (55 тестов)
│   ├── test_calendar.py               # Тесты логики событий (ПР1–ПР3)
│   ├── test_categories.py             # Тесты моделей категорий
│   ├── test_database.py               # Тесты реляционного слоя SQLite (ПР7)
│   ├── test_main.py                   # Тесты консольного интерфейса
│   ├── test_users.py                  # Тесты пользователей
│   ├── test_views.py                  # Тесты Django view-функций
│   ├── test_orm.py                    # Тесты Django ORM (ПР9)
│   ├── test_admin_and_orm.py          # Тесты админки, TextChoices, QuerySet, Manager (ПР10)
│   └── test_forms_and_crud.py         # Тесты форм, валидации, CRUD и загрузки файлов (ПР11)
│
└── reports/                           # Официальные отчёты docx с титульными листами
    ├── create_reports.py              # Скрипт генерации отчётов по всем работам
    ├── Отчет_ПР10_Соленов.docx        # Отчёт по ПР10 (Админка и ORM)
    ├── Отчет_ПР11_Соленов.docx        # Отчёт по ПР11 (Формы Django)
    └── tasks/                         # Методические указания и шаблоны
```

---

## 6. Запуск и проверка проекта

### Запуск веб-сервера Django:
```bash
python manage.py runserver
```
- Веб-интерфейс: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- Административная панель: [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/) (логин `admin`, пароль `adminpass123`)

### Управление миграциями:
```bash
python manage.py makemigrations
python manage.py migrate
python manage.py showmigrations
```

### Проверка конфигурации проекта:
```bash
python manage.py check
```
Завершается без ошибок: `System check identified no issues (0 silenced)`.

### Запуск автоматических тестов (pytest):
```bash
pytest -v
```
Все **58 тестов** (консольные сценарии, SQLite, ORM, админка, TextChoices, формы, валидаторы, CRUD, CBV, `DataMixin` и безопасность CSRF) выполняются успешно (100% pass).

### Проверка стиля кода (flake8):
```bash
flake8 . --extend-exclude=venv
```
Полное соответствие стандарту PEP 8 (0 предупреждений и ошибок).

### Генерация официальных отчётов:
```bash
python reports/create_reports.py
```
Формирует актуальные docx-отчёты с официальным титульным листом `Template_Тит_лист` в каталоге `reports/`.
