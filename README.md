# 纸间 · Django 多用户博客

`Blog` 是项目配置包，`blogs` 负责博文，`accounts` 负责用户注册与认证。访客可阅读所有博文，登录用户可发布并修改自己的文章。首页按首次发布时间从早到晚展示，编辑后仍保留原位置。

## 1. 在 Windows 上启动

解压完整项目包，进入含有 `manage.py` 的 `Project3_Blog` 目录，在 PowerShell 依次运行。目标版本为 Python 3.12 和 Django 5.2.8；数据库使用 Python 自带的 SQLite。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver
```

项目包附带实际演示后的 SQLite 数据库，首次启动即可匿名阅读三篇文章。创建管理员时请使用新的用户名，例如 myadmin。所有样例账号均未预置可用密码。若要使用已有的 blog_admin 登录后台，可用同一解释器执行 `manage.py changepassword blog_admin`，自行设置密码。浏览器打开 `http://127.0.0.1:8000/`。本地开发服务器默认只监听回环地址；按 Ctrl+C 停止。macOS/Linux 用 `python3 -m venv .venv` 创建环境，随后以 `.venv/bin/python` 替换上述解释器路径。

若已下载本次的 wheels 文件夹，安装依赖这一步可以离线执行：

```powershell
.\.venv\Scripts\python.exe -m pip install --no-index --find-links "$HOME\wheels" -r requirements.txt
```

## 2. 完成课件演示

1. 打开 `http://127.0.0.1:8000/admin/`，用超级用户登录，在“博客 → 博文 → 增加”中填两次标题和正文，分别保存。作者和时间自动记录。退出并访问首页，确认两篇全文均可见。
2. 在首页注册普通账号 A。点击“写博文”，输入“课堂记录”和“第一次发布”，发布后回到首页。点击自己的“编辑博文”，把正文改为“第二次校订”。保留该编辑页的网址；检查首页只出现一条更新后的记录。
3. 切换到另一个普通账号 B。B 能读 A 的文章；访问先前保存的编辑页会得到 404。切回 A，原文仍为“第二次校订”。
4. 退出登录，直接打开 `/posts/new/`，观察浏览器转入带 `next` 参数的登录页。开发者工具 Network 可查看请求地址和状态码。

也可在第二个终端通过本地后台表单自动录入两篇示例。若管理员名为 `myadmin`，运行以下命令（用户名不同时替换最后一项）。此命令在本机进程内访问 Django Admin 新增视图并提交 CSRF 令牌，已有同作者、同标题记录会跳过。演示数据保存在刚迁移的本地数据库中。

```powershell
.\.venv\Scripts\python.exe manage.py demo_posts myadmin
```

## 3. 页面与返回结果

| 地址 | 方法和访问者 | 功能 |
| --- | --- | --- |
| `/` | GET，公开 | 显示全部文章的作者、时间和全文；仅作者看到自己的编辑链接 |
| `/accounts/register/` | GET / POST，公开 | 展示注册表单；校验成功后创建账号并登录 |
| `/accounts/login/` | GET / POST，公开 | 登录，可返回原先请求的页面 |
| `/accounts/logout/` | POST | 结束会话，返回首页 |
| `/posts/new/` | GET / POST，须登录 | 空表、字段校验、绑定当前用户、保存并返回首页 |
| `/posts/<pk>/edit/` | GET / POST，仅作者 | 先以主键和作者取记录；预填或更新同一行 |
| `/admin/` | 管理员 | 后台录入并维护自己的博文 |

成功展示为 200，成功保存后为 302 跳转。无效表单留在当前页并显示字段错误；非作者和缺失记录的前台编辑请求均返回 404。启用 CSRF 检查时，缺少令牌的写请求会收到 403。

## 4. 代码在哪里

| 文件或目录 | 职责 |
| --- | --- |
| `Blog/settings.py`、`Blog/urls.py` | 配置应用、SQLite、认证跳转、时区和路由 |
| `blogs/models.py`、`blogs/migrations/` | BlogPost 字段、作者外键、排序及初始建表操作 |
| `blogs/forms.py`、`blogs/views.py` | 仅接收标题和正文；处理公共列表、新增、作者编辑 |
| `blogs/admin.py`、`blogs/management/commands/demo_posts.py` | 注册后台、自动记录作者；用后台表单写入两篇示例 |
| `accounts/`、`templates/registration/` | 注册、登录和退出 |
| `templates/base.html`、`blogs/templates/`、`blogs/static/` | 共享导航、列表与表单页、响应式样式 |
| `blogs/tests.py` | 账号、排序、表单、权限、CSRF 和后台的 Django 集成测试 |
| `evidence/` | 检查记录以及对应的复现说明 |

`BlogPost.title` 最长 200 字符；`text` 为必填长文本；`date_added` 在第一次保存时自动设置；`owner` 外键指向用户。首页一次关联查询读取作者。编辑将现有对象传给 `BlogPostForm(instance=post)`，因此正常修改不会插入重复记录。

## 5. 验证

在含 `manage.py` 的目录运行：

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py test blogs -v 2
```

Django 测试使用临时测试数据库，结束后自动清理。测试覆盖作者正常提交、非作者 GET/POST 与数据库原文、同时间文章排序、空列表、无效输入和管理后台录入。实际执行结果及其适用范围见 `evidence/` 和实验报告。

## 6. 本次实际结果

在 Python 3.12.0、Django 5.2.8、SQLite 3.42.0 上，系统检查通过，初始迁移与模型一致，13 项 Django 集成测试全部通过。另一轮演示使用四个独立的 Django 测试客户端，开启 CSRF 校验，经真实视图、模板及 SQLite 完成操作。管理员两次提交后台表单，writer_a 修改自己的文章，reader_b 的编辑 GET 和 POST 均返回 404。读回第 3 条记录时，正文仍为“第二次校订”。

| 文件 | 内容 |
| --- | --- |
| `db.sqlite3` | 演示后清理会话和密码的快照。三篇文章已就绪；修改该库只影响你的本地副本。 |
| `evidence/http-demo.json` | 12 项关键请求的身份、地址、状态码和重定向位置，以及写入前后从数据库读取的字段。 |
| `evidence/django-tests.txt` | 13 项集成测试的完整运行输出。 |
| `evidence/public-home.html` | 匿名 GET 的真实 HTML，已内嵌相同样式，双击可查看。使用登录、编辑等交互请启动站点。 |
| `report/main.tex`、`report/实验报告.pdf` | 可编辑的学校模板源码与编译结果。用 XeLaTeX 编译 main.tex。 |

如要从空库重做，可将源码解压到一个新文件夹，将该副本的 `db.sqlite3` 重命名为 `db.demo.sqlite3`，然后从 `migrate` 开始执行第 1、2 节。此后首页从零篇开始，便于观察每次保存对应的新增记录。

要复现 12 项请求与数据库前后对照，可在激活项目环境后运行 `python evidence/replay.py`。脚本使用新建的内存数据库，输出 JSON，保留项目附带的数据快照。
