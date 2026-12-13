# 验证记录

- django-tests.txt 记录实际运行 `python manage.py test blogs -v 2` 的输出。13 个测试方法全部通过。
- http-demo.json 记录开启 CSRF 的 Django 测试客户端演示。blog_admin 登录管理员后台并连续录入两篇示例，writer_a 发布并编辑第 3 篇，reader_b 在另一会话中访问和提交编辑，游客独立访问首页。每个状态码均取自实际响应。
- public-home.html 来自演示中的游客首页，内嵌项目 CSS 便于离线阅读。HTML 中链接指向运行中的站点路由。
- 数据库快照位于项目根目录，收录三篇演示文章。交付前已清理会话并禁用样例账号密码。
- 在项目根目录依次运行 `python manage.py check`、`python manage.py makemigrations --check --dry-run` 和 `python manage.py test blogs -v 2` 即可复核。浏览器人工复现步骤详见项目 README。

要复现 12 项请求与数据库前后对照，可在激活项目环境后运行 `python evidence/replay.py`。脚本使用新建的内存数据库，输出 JSON，保留项目附带的数据快照。
