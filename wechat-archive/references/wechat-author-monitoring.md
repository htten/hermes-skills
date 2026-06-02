# WeChat Author Monitoring Architecture

## 核心约束：微信文章列表无法通过服务器端 API 获取

### 失败路径（不要重复）

| 方法 | 结果 | 原因 |
|------|------|------|
| `mp/profile_ext?action=home` | HTTP 404 / "请在微信客户端打开链接" | 微信封堵服务器端访问公众号主页 |
| `mp/appmsg/list` | errcode 200003 invalid session | API 需要客户端 cookie（device fingerprint + client-side session），CDP cookie 无法复用 |
| `mpsynd?action=author` | HTTP 404 | 页面已下线 |
| 裸爬（curl/scrapling） | 环境异常验证码 | 微信设备指纹检测 |
| CDP cookie 复用（Python requests） | latin-1 编码错误 + invalid session | 微信服务端校验客户端会话令牌 |
| **搜狗微信搜索** | `antispider/?antip=wx_sh2` 验证码页 | 搜狗反爬，curl 返回 200 但无文章链接 |
| **RSSHub 公用实例** | rsshub.app / api.rsshub.app → HTTP 000（被墙）；rsshub.rssforever.com → 503 | 国内封锁 + 实例不稳定 |
| **RSSHub 自部署** | Docker registry 401 Unauthorized | 国内镜像 registry 需要认证，无法拉取 rsshub 镜像 |
| **CDP 导航 profile_ext** | "Open link in Weixin." 空页面 | 即使在真实 Edge 中，profile_ext 也强制微信客户端验证，CDP 无法绕过 |
| **CDP 导航已知文章 URL** | "环境异常" 验证墙 | wechat_archive.py（裸爬）能绕过，CDP 反而触发更严的设备指纹检测 |

### 成功路径

**CDP 浏览器内导航**（需跳板机 + Edge remote debugging）：
```
1. 从文章页提取 biz 值：`Runtime.evaluate` → `document.querySelector('#js_content').dataset.biz`
2. 构建历史文章列表 URL：`https://mp.weixin.qq.com/mp/profile_ext?action=history&__biz={biz}`
3. 在 CDP browser 中导航到该 URL
4. 滚动页面加载更多文章（微信历史消息为分页加载）
5. 用 CDP DOM 查询提取文章列表（标题/链接/日期）
```
⚠️ **已知限制**：profile_ext 在 Edge 中也显示"Open link in Weixin"，CDP 无法绕过微信客户端验证。即使 session 有效的 CDP tab，访问 profile_ext 也会被拦截。

**监控 cron 方案**（当前唯一可行）：
```
- 每4小时通过搜狗微信搜索 author:"{author}" 检查新文章
- 发现新文章 → wechat_archive.py 存档
- 搜狗反爬触发时：当次检查静默跳过（SILENT）
- 缺陷：只能发现新文章，无法获取历史全量列表
```

### 可用工具

- **wechat_archive.py**：单篇文章存档，可绕过微信验证墙（自带完整浏览器 headers）。成功验证于 article_133。
- **CDP**：通过 Edge remote debugging 获取 cookie、提取 biz、导航页面、DOM 遍历文章列表。

## Author Monitoring 工作流

### 触发条件
用户说"抓取某作者全部历史文章"或"监控某公众号"。

### 步骤

```
1. 获取 author biz：
   - 已有文章 → 从 HTML/og:title 提取 `__biz` 参数
   - 无文章 → 用 CDP 在微信搜索该作者，从搜索结果页提取 biz

2. 获取历史文章列表（CDP 导航）：
   - 导航到 `mp.weixin.qq.com/mp/profile_ext?action=history&__biz={biz}`
   - 等待页面加载（可能显示"请在微信客户端打开链接"）
   - 如失败，改用 Baidu 搜索"site:mp.weixin.qq.com {author_name}" 找文章链接

3. 批量存档：
   - 文章链接列表 → 逐篇调用 wechat_archive.py
   - 每篇存档后调用 wechat-article-quality skill 评估

4. 监控新文章（cron）：
   - 写一个 cron job 每小时检查该 biz 是否有新文章
   - cron 需完全自包含（session 不跨 context）
```

### 技术细节

- **biz 解码**：`MzIwMjY2NDE0MQ==` → base64 decode → `3202664141`
- **CDP 获取 biz**：`Runtime.evaluate` → `document.querySelector('#js_content').dataset.biz` 或从 og 标签提取
- **CDP 获取 token**：`Runtime.evaluate` → `window.wx.token`
- **CDP 获取 cookies**：Network.getAllCookies → 导出 Netscape 格式

## 已知有效的信息源

- wechat_archive.py：单篇文章存档（已验证 article_133，933KB HTML，12,020 字，★★★★★）
- CDP browser：唯一能获取公众号历史文章列表的路径（在 Edge 中导航到 profile_ext）
- Baidu 搜索：用 article tab 执行搜索，找文章链接（不直接显示公众号主页）

## 当前状态（2026-05-24）

- 目标作者：进朱者赤（Jin），biz=`MzIwMjY2NDE0MQ==`（3202664141）
- 已存档：1 篇（article_133）
- 批量抓取历史文章列表：受阻（微信 API 需要客户端会话，CDP 导航到 profile_ext 显示"请在微信客户端打开链接"）
- 剩余可行方案：在 Edge 中通过 Baidu 搜索找到该作者其他文章链接，逐篇存档