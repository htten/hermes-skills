# fetch_and_archive.py Bug 记录（2026-05-30）

## Bug: shlex.quote(url) 在 py script 中导致语法错误

**文件：** `fetch_and_archive.py` 第 83-116 行（`_fetch_page_camoufox_async`）

**问题：** URL 通过 f-string 注入 Python 脚本时：
```python
tmp.write(f"""
...
await page.goto({shlex.quote(url)})
...
""")
```
`shlex.quote('https://...')` 对纯 URL（无空格）返回原值不加引号 → 生成的脚本中 `page.goto(https://...)` 语法错误。

**根因：** `shlex.quote()` 设计用于 shell 命令行，不适合 Python 代码字符串插入。

**修复：** 用 `repr(url)` 替代 `shlex.quote(url)`：
```python
URL = {repr(url)}
...
await page.goto(URL, timeout=20000)
```

**验证：** 修复后 camoufox fallback 正常执行。

## Bug 13 新增：wappoc_appmsgcaptcha — Login-gated content（账号级验证）

**场景：** article_243（`XsRiISoQpuoX3pSVCFhFDw`）

**行为链条：**
1. `curl` → HTTP 200，3MB+ HTML，js_content 仅 129 字（引言截断）
2. `camoufox` fallback → 同样 129 字（无 cookie，微信服务端截断）
3. `CloakBrowser Docker` → 同样截断
4. `browser_navigate` → 触发 `wappoc_appmsgcaptcha` 验证页（"环境异常"）

**根因：** 文章设置了账号级阅读权限，微信在 HTTP 层对未登录请求返回截断 HTML。
不是指纹问题，不是 paywall，是**服务端登录态检测**。

**判断特征：**
- curl 响应大 HTML（MB 级）但 js_content 字数极少（<200 字）
- camoufox 返回同样截断内容（Firefox cookie ≠ 微信 cookie）
- browser_navigate 触发 `wappoc_appmsgcaptcha` 验证

**处理：** 告知用户手动在微信客户端复制全文，不重试。

**Never 重试的工具：** browser_navigate / curl / camoufox / CloakBrowser / scrapling
**全部都失败，原因是同一个**（无微信 cookie），换个工具不会改变结果。
