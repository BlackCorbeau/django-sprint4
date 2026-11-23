"""Модели приложения блога."""

from django.contrib.auth import get_user_model
from django.db import models
from django.utils import timezone

User = get_user_model()


class BaseModel(models.Model):
    """Абстрактная модель с общими полями."""

    created_at = models.DateTimeField(auto_now_add=True)
    is_published = models.BooleanField(default=True)

    class Meta:
        abstract = True


class Category(BaseModel):
    """Категория публикации."""

    title = models.CharField(max_length=150)
    slug = models.SlugField(max_length=150, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name = "категория"
        verbose_name_plural = "категории"

    def __str__(self):
        return self.title


class Location(BaseModel):
    """Местоположение публикации."""

    name = models.CharField(max_length=150)

    class Meta:
        verbose_name = "местоположение"
        verbose_name_plural = "местоположения"

    def __str__(self):
        return self.name


class PostQuerySet(models.QuerySet):
    """Набор запросов публикаций."""

    def published(self):
        """Только опубликованные публикации с опубликованной категорией."""
        return self.filter(
            is_published=True,
            category__is_published=True,
            pub_date__lte=timezone.now(),
        )


class PostManager(models.Manager.from_queryset(PostQuerySet)):
    """Менеджер публикаций."""


class Post(BaseModel):
    """Публикация."""

    title = models.CharField(max_length=200)
    text = models.TextField()
    pub_date = models.DateTimeField(default=timezone.now)
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="posts",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name="posts",
    )
    location = models.ForeignKey(
        Location,
        on_delete=models.CASCADE,
        related_name="posts",
    )
    image = models.ImageField(
        upload_to="posts/",
        blank=True,
        null=True,
    )

    objects = PostManager()

    class Meta:
        verbose_name = "публикация"
        verbose_name_plural = "публикации"
        ordering = ("-pub_date",)

    def __str__(self):
        return self.title

    @property
    def comment_count(self):
        """Количество комментариев к публикации."""
        return self.comments.count()

    def is_visible_to(self, user):
        """Доступна ли публикация указанному пользователю."""
        if (
            self.is_published
            and self.pub_date <= timezone.now()
            and self.category is not None
            and self.category.is_published
        ):
            return True
        return (
            user.is_authenticated
            and (user == self.author or user.is_staff)
        )


class Comment(models.Model):
    """Комментарий к публикации."""

    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name="comments",
    )
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="comments",
    )
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("created_at",)
        verbose_name = "комментарий"
        verbose_name_plural = "комментарии"

    def __str__(self):
        return self.text[:50]
