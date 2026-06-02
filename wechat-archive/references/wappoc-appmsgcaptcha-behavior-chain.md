# wappoc_appmsgcaptcha 完整行为链（2026-05-30 实测）

## 现象总览

| 工具 | HTML 大小 | body 纯文本 | js_content | 结论 |
|------|---------|------------|-----------|------|
| curl | 2.9 MB | 119 字节 | ❌ 不存在 | 服务端截断，无正文 |
| camoufox inner_text() | — | 119字节或验证提示文案 | ❌ 不存在 | inner_text 在验证页拿不到正文 |
| **camoufox page.content()** | **2.9 MB** | **—** | **✅ 完整存在** | **原始 HTML 嵌入了完整 js_content** |
| CloakBrowser Docker | 2.9 MB | 119 字节 | ❌ 不存在 | 同 curl，需切到 page.content() |

## 根因

**这是微信服务端对未登录请求的截断行为，不是技术检测：**

1. curl/camoufox/CloakBrowser → 发送 HTTP 请求 → 微信服务端检测到"无微信 cookie" →
   返回完整页面骨架（3MB+）+ **正文区域被截断为 119 字节引言**
2. browser_navigate → 微信安全中心返回 `wappoc_appmsgcaptcha` 验证页（账号级人机挑战）

**关键：** curl 拿到的 2.9MB HTML 是"假完整"——框架存在，但正文被截断。
这不是 paywall（无`阅读原文`按钮），也不是 WAP 视图，而是**登录态检测后的服务端截断**。

## 判断代码

```python
import re

def detect_wappoc_appmsgcaptcha(raw_html: str) -> bool:
    """检测 wappoc_appmsgcaptcha 登录截断"""
    # 特征1: URL 包含 wappoc_appmsgcaptcha
    if 'wappoc_appmsgcaptcha' in raw_html:
        return True
    # 特征2: HTML 巨大但 js_content 极短或不存在
    if len(raw_html) > 1_000_000:  # 1MB+
        m = re.search(r'id="js_content"[^>]*>(.*?)</div>', raw_html, re.DOTALL)
        if m:
            text = re.sub('<[^>]+>', '', m.group(1))
            if len(text.strip()) < 200:
                return True
    return False
```

## 决策树

```
page.goto(url)
→ wait_for_load_state('networkidle')
→ page.inner_text('body')
  → 包含"验证"/"环境异常"等关键词
    → 立即切换 page.content()
    → 从原始 HTML 提取 id="js_content" 内容
    → js_content 字数 > 2000 → 存档成功
    → js_content 字数 < 2000 → 告知手动复制
  → 不含验证关键词，正常正文
    → 存档成功
```

**2026-06-01 修正**：之前结论"账号级验证，所有自动化工具均无法绕过"是**错误的**。
camoufox 的 `page.content()` 能拿到嵌入在验证页 HTML 中的完整 `js_content`，`inner_text()` 失败不代表抓取失败。
真正的失败路径只有一种：**page.content() 也找不到 js_content**（微信对特定文章强制安全验证，正文从未下发）。

## 为什么 CloakBrowser 也失败

CloakBrowser 的 stealth Chromium 模拟的是**普通 Chrome 环境**，不是微信内置浏览器。
微信只认微信客户端的 cookie（Cookie 名称含 `wxuin` / `wxsid` 等微信私有字段）。
Firefox camoufox / Chrome CloakBrowser 的 cookie 完全不被微信认可。

## 已知案例

- article_243（2026-05-30）：curl 2.9MB / body 119字节 / `wappoc_appmsgcaptcha` → 账号级验证
- article_061（2026-05-25）：js_content 2,766 字含"阅读原文" + `wappoc_appmsgcaptcha` 验证