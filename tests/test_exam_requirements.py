"""Дополнительные проверки по требованиям зачёта."""
from datetime import timedelta

import pytest
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.staticfiles import finders
from django.urls import reverse
from django.utils import timezone

from blog.forms import PostForm
from blog.models import Category, Comment, Location, Post
from blog.views import posts_with_details

pytestmark = pytest.mark.django_db


@pytest.fixture
def exam_data(django_user_model):
    author = django_user_model.objects.create_user(username='exam+author@x')
    other = django_user_model.objects.create_user(username='exam_other')
    category = Category.objects.create(title='Учёба', slug='study')
    location = Location.objects.create(name='Кампус')
    return author, other, category, location


def make_post(exam_data, **kwargs):
    author, _, category, location = exam_data
    values = dict(author=author, category=category, location=location,
                  title='Учебная запись', text='Текст',
                  pub_date=timezone.now() - timedelta(days=1))
    values.update(kwargs)
    return Post.objects.create(**values)


def detail_url(post):
    return reverse('blog:post_detail', kwargs={'post_id': post.pk})


def test_exam_form_fields():
    fields = PostForm().fields
    assert {'is_published', 'pub_date', 'image'} <= set(fields)
    assert 'author' not in fields
    assert 'created_at' not in fields


def test_exam_publish_toggle(client, exam_data):
    author, other, category, location = exam_data
    client.force_login(author)
    payload = dict(title='Черновик', text='Текст',
                   pub_date='2020-01-01T10:00',
                   category=category.pk, location=location.pk)
    response = client.post(reverse('blog:create_post'), payload)
    post = Post.objects.get(title='Черновик')
    assert response.status_code == 302
    assert response.url == reverse('blog:profile',
                                   kwargs={'username': author.username})
    assert not post.is_published
    assert client.get(detail_url(post)).status_code == 200
    client.force_login(other)
    assert client.get(detail_url(post)).status_code == 404
    client.force_login(author)
    payload['is_published'] = 'on'
    response = client.post(reverse('blog:edit_post', args=[post.pk]), payload)
    assert response.url == detail_url(post)
    post.refresh_from_db()
    assert post.is_published
    client.logout()
    assert client.get(detail_url(post)).status_code == 200


def test_exam_future_and_profile(client, exam_data):
    author, other, _, _ = exam_data
    post = make_post(exam_data, pub_date=timezone.now() + timedelta(days=1))
    profile_url = reverse('blog:profile', kwargs={'username': author.username})
    client.force_login(author)
    assert post in client.get(profile_url).context['page_obj'].object_list
    assert client.get(detail_url(post)).status_code == 200
    client.force_login(other)
    assert post not in client.get(profile_url).context['page_obj'].object_list
    assert client.get(detail_url(post)).status_code == 404
    assert not posts_with_details().filter(pk=post.pk).exists()


def test_exam_pagination_and_counts(client, exam_data):
    author, other, category, _ = exam_data
    stamp = timezone.now() - timedelta(days=1)
    posts = [make_post(exam_data, title=f'Пост {i}', pub_date=stamp)
             for i in range(11)]
    Comment.objects.create(post=posts[-1], author=other, text='Первый')
    Comment.objects.create(post=posts[-1], author=author, text='Второй')
    assert posts_with_details().first().comment_count == 2
    urls = [reverse('blog:index'),
            reverse('blog:profile', kwargs={'username': author.username}),
            reverse('blog:category_posts', args=[category.slug])]
    for url in urls:
        page1 = client.get(url).context['page_obj']
        assert len(page1.object_list) == 10
        assert page1.object_list[0].pk == posts[-1].pk
        assert page1.object_list[0].comment_count == 2
        page2 = client.get(url, {'page': 2}).context['page_obj']
        assert len(page2.object_list) == 1
        assert page2.object_list[0].pk == posts[0].pk


def test_exam_permissions_and_comment_binding(client, exam_data):
    author, other, _, _ = exam_data
    post = make_post(exam_data)
    another = make_post(exam_data)
    comment = Comment.objects.create(post=post, author=author, text='Свой')
    client.force_login(other)
    for name in ('edit_post', 'delete_post'):
        response = client.post(reverse('blog:' + name, args=[post.pk]))
        assert response.status_code == 302
        assert response.url == detail_url(post)
    for name in ('edit_comment', 'delete_comment'):
        response = client.post(reverse('blog:' + name,
                                       args=[post.pk, comment.pk]))
        assert response.url == detail_url(post)
        assert client.get(reverse('blog:' + name,
                                  args=[another.pk, comment.pk])).status_code == 404
    assert Comment.objects.filter(pk=comment.pk).exists()
    assert Post.objects.filter(pk=post.pk).exists()
    client.logout()
    assert client.get(reverse('blog:create_post')).status_code == 302


def test_exam_foreign_keys(exam_data):
    author, other, category, location = exam_data
    post = make_post(exam_data)
    comment = Comment.objects.create(post=post, author=other, text='Текст')
    category.delete()
    location.delete()
    post.refresh_from_db()
    assert post.category_id is None and post.location_id is None
    author.delete()
    assert not Post.objects.filter(pk=post.pk).exists()
    assert not Comment.objects.filter(pk=comment.pk).exists()


def test_exam_admin_and_assets(django_user_model):
    assert all(admin.site.is_registered(model)
               for model in (Category, Location, Post, Comment))
    registered = admin.site._registry[django_user_model]
    assert isinstance(registered, UserAdmin)
    assert 'password' not in registered.list_display
    assert finders.find('img/logo.png')
    assert finders.find('css/bootstrap.min.css')



def test_exam_deleted_category_does_not_break_author_pages(client, exam_data):
    author, other, category, location = exam_data
    post = make_post(exam_data)
    category.delete()
    post.refresh_from_db()
    assert post.category_id is None
    profile_url = reverse('blog:profile', kwargs={'username': author.username})
    client.force_login(author)
    for url in (profile_url, detail_url(post)):
        response = client.get(url)
        assert response.status_code == 200
        assert 'Без категории' in response.content.decode()
    client.force_login(other)
    assert client.get(detail_url(post)).status_code == 404
    assert post not in client.get(profile_url).context['page_obj'].object_list
    client.logout()
    assert client.get(detail_url(post)).status_code == 404


def test_exam_combined_queryset_flag(exam_data):
    author, other, _, _ = exam_data
    public = make_post(exam_data, title='Публикация')
    hidden = make_post(exam_data, title='Черновик', is_published=False)
    Comment.objects.create(post=hidden, author=other, text='Текст')
    assert list(posts_with_details()) == [public]
    all_posts = posts_with_details(author.posts.all(), published_only=False)
    assert all_posts.get(pk=hidden.pk).comment_count == 1
    assert all_posts.get(pk=public.pk).comment_count == 0
