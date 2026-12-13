"""Populate a private classroom database through the Django admin add form."""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.test import Client
from django.urls import reverse

from blogs.models import BlogPost

SAMPLES = (
    ("第一篇手记：打开首页", "第一次运行站点，首页把每位作者的手记按发布时间排在一起。"),
    ("第二篇手记：编辑之后", "修改正文时保留原发布时间，读者仍能按原顺序读到这篇记录。"),
)


class Command(BaseCommand):
    help = "以已有超级用户名义，通过本地 Django 后台表单录入两篇示例短文。"

    def add_arguments(self, parser):
        parser.add_argument("username", help="已通过 createsuperuser 创建的本地管理员")

    @transaction.atomic
    def handle(self, *args, **options):
        admin = get_user_model().objects.filter(
            username=options["username"], is_superuser=True, is_staff=True, is_active=True,
        ).first()
        if admin is None:
            raise CommandError("请先使用 createsuperuser 创建启用的管理员账号。")
        client = Client(enforce_csrf_checks=True, HTTP_HOST="localhost")
        client.force_login(admin)
        add_url = reverse("admin:blogs_blogpost_add")
        for title, text in SAMPLES:
            if BlogPost.objects.filter(owner=admin, title=title).exists():
                self.stdout.write(f"已存在：{title}")
                continue
            if client.get(add_url).status_code != 200:
                raise CommandError("无法打开后台新增页。")
            response = client.post(add_url, {
                "title": title, "text": text, "_save": "1",
                "csrfmiddlewaretoken": client.cookies["csrftoken"].value,
            })
            if response.status_code != 302 or not BlogPost.objects.filter(owner=admin, title=title).exists():
                raise CommandError(f"后台表单未保存：{title}")
            self.stdout.write(f"后台录入：{title}")
        client.logout()
