class DataMixin:
    """Примесь для унификации заголовков, пагинации и контекста CBV."""

    title_page = None
    paginate_by = 5
    extra_context = {}

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if self.title_page:
            self.extra_context = {
                **self.extra_context,
                "title": self.title_page,
            }

    def get_mixin_context(self, context, **kwargs):
        """Добавляет заголовок и дополнительные параметры в контекст."""
        if (
            self.title_page
            and "title" not in context
            and "title" not in kwargs
        ):
            context["title"] = self.title_page
        context.update(kwargs)
        return context
