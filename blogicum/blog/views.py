"""Представления приложения блога."""

from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from blog.forms import (
    CommentForm,
    PostForm,
    ProfileForm,
    RegistrationForm,
)
from blog.models import Category, Comment, Post

User = get_user_model()
POSTS_PER_PAGE = 10


class RegistrationView(CreateView):
    """Регистрация нового пользователя."""

    form_class = RegistrationForm
    template_name = "registration/registration_form.html"
    success_url = reverse_lazy("login")


class PostQuerysetMixin:
    """Общие запросы для списков публикаций."""

    @staticmethod
    def get_posts_queryset():
        return Post.objects.select_related(
            "author", "category", "location"
        ).order_by("-pub_date")


class IndexView(PostQuerysetMixin, ListView):
    """Главная страница с лентой публикаций."""

    template_name = "blog/index.html"
    context_object_name = "posts"
    paginate_by = POSTS_PER_PAGE

    def get_queryset(self):
        return self.get_posts_queryset().published()


class CategoryPostsView(PostQuerysetMixin, ListView):
    """Публикации одной категории."""

    template_name = "blog/category.html"
    context_object_name = "posts"
    paginate_by = POSTS_PER_PAGE

    def get_category(self):
        return get_object_or_404(
            Category,
            slug=self.kwargs["slug"],
            is_published=True,
        )

    def get_queryset(self):
        self.category = self.get_category()
        return self.get_posts_queryset().published().filter(
            category=self.category
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if not hasattr(self, "category"):
            self.category = self.get_category()
        context["category"] = self.category
        return context


class ProfileView(PostQuerysetMixin, DetailView):
    """Страница пользователя с его публикациями."""

    model = User
    template_name = "blog/profile.html"
    context_object_name = "profile"
    slug_field = "username"
    slug_url_kwarg = "username"
    paginate_by = POSTS_PER_PAGE

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        posts = self.get_posts_queryset().filter(author=self.object)
        is_owner = (
            self.request.user.is_authenticated
            and self.request.user == self.object
        )
        if not is_owner:
            posts = posts.published()
        paginator = Paginator(posts, self.paginate_by)
        context["page_obj"] = paginator.get_page(
            self.request.GET.get("page")
        )
        return context


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    """Редактирование собственного профиля."""

    model = User
    form_class = ProfileForm
    template_name = "blog/user.html"

    def get_object(self, queryset=None):
        return self.request.user

    def get_success_url(self):
        return reverse(
            "blog:profile", kwargs={"username": self.object.username}
        )


class PostDetailView(DetailView):
    """Отдельная страница публикации."""

    model = Post
    template_name = "blog/detail.html"
    context_object_name = "post"
    pk_url_kwarg = "post_id"

    def get_object(self, queryset=None):
        post = super().get_object(queryset)
        if not post.is_visible_to(self.request.user):
            raise Http404
        return post

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["comments"] = self.object.comments.select_related(
            "author"
        ).order_by("created_at")
        context["form"] = CommentForm()
        return context


class PostCreateView(LoginRequiredMixin, CreateView):
    """Создание новой публикации."""

    model = Post
    form_class = PostForm
    template_name = "blog/create.html"

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse(
            "blog:profile", kwargs={"username": self.object.author.username}
        )


class OnlyAuthorMixin:
    """Пропускает только автора материала."""

    denied_redirect_url = None

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return super().dispatch(request, *args, **kwargs)
        self.object = self.get_object()
        if self.object.author != request.user:
            return redirect(self.get_denied_redirect_url())
        return super().dispatch(request, *args, **kwargs)

    def get_denied_redirect_url(self):
        return self.denied_redirect_url


class PostUpdateView(LoginRequiredMixin, OnlyAuthorMixin, UpdateView):
    """Редактирование публикации."""

    model = Post
    form_class = PostForm
    template_name = "blog/create.html"
    pk_url_kwarg = "post_id"

    def get_denied_redirect_url(self):
        return reverse("blog:post_detail", args=[self.object.pk])

    def get_success_url(self):
        return reverse("blog:post_detail", args=[self.object.pk])


class PostDeleteView(LoginRequiredMixin, OnlyAuthorMixin, DeleteView):
    """Удаление публикации."""

    model = Post
    template_name = "blog/create.html"
    pk_url_kwarg = "post_id"
    success_url = reverse_lazy("blog:index")

    def get_denied_redirect_url(self):
        return reverse("blog:post_detail", args=[self.object.pk])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["form"] = PostForm(instance=self.object)
        return context


class CommentCreateView(LoginRequiredMixin, CreateView):
    """Добавление комментария к публикации."""

    model = Comment
    form_class = CommentForm
    template_name = "blog/detail.html"
    http_method_names = ["post", "options"]

    def dispatch(self, request, *args, **kwargs):
        self.post_object = get_object_or_404(Post, pk=kwargs["post_id"])
        if not self.post_object.is_visible_to(request.user):
            raise Http404
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["post"] = self.post_object
        context["comments"] = self.post_object.comments.select_related(
            "author"
        ).order_by("created_at")
        return context

    def form_valid(self, form):
        form.instance.post = self.post_object
        form.instance.author = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("blog:post_detail", args=[self.post_object.pk])


class CommentUpdateView(LoginRequiredMixin, OnlyAuthorMixin, UpdateView):
    """Редактирование собственного комментария."""

    model = Comment
    form_class = CommentForm
    template_name = "blog/comment.html"
    pk_url_kwarg = "comment_id"

    def get_object(self, queryset=None):
        return get_object_or_404(
            Comment,
            pk=self.kwargs["comment_id"],
            post_id=self.kwargs["post_id"],
        )

    def get_denied_redirect_url(self):
        return reverse("blog:post_detail", args=[self.kwargs["post_id"]])

    def get_success_url(self):
        return reverse("blog:post_detail", args=[self.kwargs["post_id"]])


class CommentDeleteView(LoginRequiredMixin, OnlyAuthorMixin, DeleteView):
    """Удаление собственного комментария."""

    model = Comment
    template_name = "blog/comment.html"
    pk_url_kwarg = "comment_id"

    def get_object(self, queryset=None):
        return get_object_or_404(
            Comment,
            pk=self.kwargs["comment_id"],
            post_id=self.kwargs["post_id"],
        )

    def get_denied_redirect_url(self):
        return reverse("blog:post_detail", args=[self.kwargs["post_id"]])

    def get_success_url(self):
        return reverse("blog:post_detail", args=[self.kwargs["post_id"]])
