from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods

from .forms import BlogPostForm
from .models import BlogPost


@require_GET
def index(request):
    posts = BlogPost.objects.select_related("owner").all()
    return render(request, "blogs/index.html", {"posts": posts})


@login_required
@require_http_methods(["GET", "POST"])
def new_post(request):
    form = BlogPostForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        post = form.save(commit=False)
        post.owner = request.user
        post.save()
        return redirect("blogs:index")
    return render(request, "blogs/form.html", {"form": form, "heading": "写博文", "action": "发布"})


@login_required
@require_http_methods(["GET", "POST"])
def edit_post(request, pk):
    # 归属检查同时覆盖打开编辑页和提交修改，两条路径共用同一规则。
    post = get_object_or_404(BlogPost, pk=pk, owner=request.user)
    form = BlogPostForm(request.POST if request.method == "POST" else None, instance=post)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("blogs:index")
    return render(request, "blogs/form.html", {"form": form, "heading": "编辑博文", "action": "保存修改"})
