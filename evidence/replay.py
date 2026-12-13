"""Replay the 12 recorded Django requests in a fresh in-memory database."""
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import secrets
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "Blog.settings")

import django
from django.conf import settings
settings.DATABASES["default"]["NAME"] = ":memory:"
django.setup()

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client

from blogs.management.commands.demo_posts import SAMPLES
from blogs.models import BlogPost


class CSRF(HTMLParser):
    token = None
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "input" and attrs.get("name") == "csrfmiddlewaretoken":
            self.token = attrs["value"]

class Browser:
    def __init__(self):
        self.client = Client(enforce_csrf_checks=True, HTTP_HOST="localhost")
    def fetch(self, path, data=None):
        response = self.client.get(path) if data is None else self.client.post(path, data)
        return response.status_code, response.content.decode("utf-8"), response.headers.get("Location")
    def form(self, path, fields, page=None):
        code, html, _ = self.fetch(page or path)
        assert code == 200, (path,code)
        csrf = CSRF()
        csrf.feed(html)
        assert csrf.token, path
        return self.fetch(path, {**fields,"csrfmiddlewaretoken":csrf.token})

def checked(item, code):
    assert item[0] == code, (item[0], code)
    return item

def main():
    call_command("migrate", verbosity=0)
    users = get_user_model()
    password = secrets.token_urlsafe(30)
    users.objects.create_superuser("blog_admin", password=password)
    admin, author, reader, guest = (Browser() for _ in range(4))
    records = []
    def record(actor, method, path, response, expected):
        status, html, location = checked(response,expected)
        records.append({"actor":actor,"method":method,"path":path,"status":status,"location":location})
        return html
    # Each client keeps its own session cookie and receives fresh CSRF tokens.
    record("blog_admin","POST","/admin/login/",admin.form("/admin/login/",{"username":"blog_admin","password":password,"next":"/admin/"}),302)
    path="/admin/blogs/blogpost/add/"
    for title, text in SAMPLES:
        record("blog_admin","POST",path,admin.form(path,{"title":title,"text":text,"_save":"1"}),302)
    assert BlogPost.objects.filter(owner__username="blog_admin").count() == 2
    for actor, client in (("writer_a",author),("reader_b",reader)):
        record(actor,"POST","/accounts/register/",client.form("/accounts/register/",{"username":actor,"password1":password,"password2":password}),302)
    record("writer_a","POST","/posts/new/",author.form("/posts/new/",{"title":"课堂记录","text":"第一次发布"}),302)
    post = BlogPost.objects.get(owner__username="writer_a",title="课堂记录")
    before = {"id":post.pk,"text":post.text,"owner":post.owner.username,"date_added":post.date_added.isoformat()}
    edit = f"/posts/{post.pk}/edit/"
    edit_html = record("writer_a","GET",edit,author.fetch(edit),200)
    assert "第一次发布" in edit_html
    record("writer_a","POST",edit,author.form(edit,{"title":"课堂记录","text":"第二次校订"}),302)
    public = record("guest","GET","/",guest.fetch("/"),200)
    assert all(title in public for title, _ in SAMPLES) and "第二次校订" in public
    assert [t for t in BlogPost.objects.values_list("title",flat=True)] == [SAMPLES[0][0],SAMPLES[1][0],"课堂记录"]
    record("guest","GET","/posts/new/",guest.fetch("/posts/new/"),302)
    record("reader_b","GET",edit,reader.fetch(edit),404)
    record("reader_b","POST",edit,reader.form(edit,{"title":"读者提交","text":"试图修改"},page="/posts/new/"),404)
    post.refresh_from_db()
    after = {"id":post.pk,"text":post.text,"owner":post.owner.username,"date_added":post.date_added.isoformat()}
    assert after == {**before,"text":"第二次校订"}
    rows=list(BlogPost.objects.values_list("pk","title","owner__username"))
    assert len(rows)==3
    evidence = {"transport":"Django test client: WSGI requests, rendered HTML, SQLite, independent sessions and enforced CSRF","django":django.get_version(),
                "events":records,"before":before,"after_author_edit_and_reader_attempt":after,"public_rows":rows}
    print(json.dumps(evidence, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
