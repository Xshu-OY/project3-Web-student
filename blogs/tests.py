from datetime import timedelta
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import BlogPost


class BlogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.author = users.create_user("writer")
        cls.reader = users.create_user("reader")
        cls.admin = users.create_superuser("editor", password=None)
        cls.post = BlogPost.objects.create(owner=cls.author, title="第一篇", text="原稿")

    def setUp(self):
        self.home = reverse("blogs:index")
        self.new = reverse("blogs:new")
        self.edit = reverse("blogs:edit", args=[self.post.pk])

    def test_public_home_orders_all_authors_and_ties(self):
        second = BlogPost.objects.create(owner=self.reader, title="第二篇", text="内容二")
        third = BlogPost.objects.create(owner=self.reader, title="第三篇", text="内容三")
        early = timezone.now() - timedelta(days=1)
        BlogPost.objects.filter(pk__in=[second.pk, third.pk]).update(date_added=early)
        response = self.client.get(self.home)
        self.assertEqual(list(response.context["posts"]), [second, third, self.post])
        for value in ("内容二", "内容三", "原稿", "writer", "reader"):
            self.assertContains(response, value)
        self.assertNotContains(response, self.edit)

    def test_empty_home(self):
        BlogPost.objects.all().delete()
        self.assertContains(self.client.get(self.home), "还没有博文")

    def test_guest_write_requests_redirect(self):
        for url in (self.new, self.edit):
            for method in (self.client.get, self.client.post):
                with self.subTest(url=url, method=method.__name__):
                    self.assertRedirects(method(url), f"{reverse('accounts:login')}?next={url}")
        self.assertEqual(BlogPost.objects.count(), 1)

    def test_register_login_and_logout(self):
        password = "Journal-pass-128%"
        register = reverse("accounts:register")
        logout = reverse("accounts:logout")
        login = reverse("accounts:login")
        self.assertRedirects(self.client.post(register, {
            "username": "classmate", "password1": password, "password2": password,
        }), self.home)
        self.assertContains(self.client.get(self.home), "classmate")
        self.assertRedirects(self.client.post(logout), self.home)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertRedirects(self.client.post(login, {
            "username": "classmate", "password": password, "next": self.new,
        }), self.new)

    def test_invalid_registration_creates_no_user(self):
        result = self.client.post(reverse("accounts:register"), {
            "username": "reader", "password1": "abc", "password2": "def",
        })
        self.assertTrue(result.context["form"].errors)
        self.assertEqual(get_user_model().objects.count(), 3)

    def test_create_assigns_signed_in_owner(self):
        self.client.force_login(self.reader)
        self.assertContains(self.client.get(self.new), "写博文")
        response = self.client.post(self.new, {
            "title": "课堂记录", "text": "新建成功", "owner": self.author.pk,
        })
        self.assertRedirects(response, self.home)
        post = BlogPost.objects.get(title="课堂记录")
        self.assertEqual((post.owner, post.text), (self.reader, "新建成功"))
        self.assertContains(self.client.get(self.home), reverse("blogs:edit", args=[post.pk]))

    def test_owner_edits_in_place(self):
        self.client.force_login(self.author)
        self.assertContains(self.client.get(self.edit), "原稿")
        date = self.post.date_added
        response = self.client.post(self.edit, {"title": "定稿", "text": "已修改"})
        self.assertRedirects(response, self.home)
        self.post.refresh_from_db()
        self.assertEqual((self.post.title, self.post.text, self.post.owner, self.post.date_added),
                         ("定稿", "已修改", self.author, date))
        self.assertEqual(BlogPost.objects.count(), 1)

    def test_other_user_cannot_open_or_save_edit(self):
        self.client.force_login(self.reader)
        self.assertNotContains(self.client.get(self.home), self.edit)
        self.assertEqual(self.client.get(self.edit).status_code, 404)
        self.assertEqual(self.client.post(self.edit, {"title": "改写", "text": "尝试修改"}).status_code, 404)
        self.post.refresh_from_db()
        self.assertEqual((self.post.title, self.post.text, self.post.owner), ("第一篇", "原稿", self.author))

    def test_missing_post(self):
        self.client.force_login(self.author)
        self.assertEqual(self.client.get(reverse("blogs:edit", args=[9999])).status_code, 404)

    def test_invalid_forms_do_not_write(self):
        self.client.force_login(self.author)
        for url in (self.new, self.edit):
            for data in ({}, {"title": "   ", "text": "草稿"}, {"title": "x" * 201, "text": "正文"},
                         {"title": "标题", "text": "   "}):
                with self.subTest(url=url, data=data):
                    response = self.client.post(url, data)
                    self.assertEqual(response.status_code, 200)
                    self.assertTrue(response.context["form"].errors)
        self.post.refresh_from_db()
        self.assertEqual((self.post.title, self.post.text, BlogPost.objects.count()), ("第一篇", "原稿", 1))

    def test_csrf_is_required(self):
        browser = Client(enforce_csrf_checks=True)
        browser.force_login(self.author)
        data = {"title": "测试令牌", "text": "令牌验证"}
        self.assertEqual(browser.post(self.new, data).status_code, 403)
        self.assertEqual(BlogPost.objects.count(), 1)
        browser.get(self.new)
        data["csrfmiddlewaretoken"] = browser.cookies["csrftoken"].value
        self.assertRedirects(browser.post(self.new, data), self.home)

    def test_admin_adds_two_public_posts_once(self):
        for _ in range(2):
            call_command("demo_posts", self.admin.username, stdout=StringIO())
        posts = BlogPost.objects.filter(owner=self.admin)
        self.assertEqual(posts.count(), 2)
        for post in posts:
            self.assertContains(self.client.get(self.home), post.text)

    def test_admin_edit_queryset_respects_ownership(self):
        self.client.force_login(self.admin)
        url = reverse("admin:blogs_blogpost_change", args=[self.post.pk])
        self.client.post(url, {"title": "改写", "text": "新正文", "_save": "1"})
        self.post.refresh_from_db()
        self.assertEqual((self.post.title, self.post.text), ("第一篇", "原稿"))
