# 微信文章截断类型速查（2026-05-30）

## 三种截断类型对比

| 类型 | HTTP 响应 | js_content | HTML 大小 | 图片数 | 根因 | 绕过 |
|------|-----------|-----------|-----------|--------|------|------|
| **WAP 视图** | 200 | ❌ 不存在 | ~50KB | 0-2 | 微信对非微信 UA 返回简化视图 | camoufox |
| **付费折叠** | 200 | ✅ 存在 | 3MB+ | 10+ | 服务端检测到付费内容，主动截断 HTML | ❌ 不可绕过 |
| **登录截断（Bug 13）** | 200 | ✅ 存在但极少 | 3MB+ | 10+ | 服务端 cookie/session 检查，未登录则正文截断 | ❌ 不可绕过 |

## 区分代码

```python
def detect_wechat_truncation_type(html: str) -> str:
    """返回: 'full' | 'wap' | 'paywall' | 'login_gated'"""
    has_js_content = 'id="js_content"' in html
    cn_chars = len(re.findall(r'[\u4e00-\u9fff]', html))

    if not has_js_content:
        return 'wap'
    
    # 提取 js_content 纯文本字数
    m = re.search(r'id="js_content"[^>]*>([\s\S]{0,5000})<div id="stream_article_bottom_area"', html)
    if not m:
        return 'login_gated'  # js_content 存在但匹配不到正文结构
    
    text = re.sub(r'<[^>]+>', ' ', m.group(1))
    text = re.sub(r'\s+', ' ', text).strip()
    js_cn = len(re.findall(r'[\u4e00-\u9fff]', text))
    
    if js_cn < 300:
        return 'login_gated'
    elif js_cn < 5000 and ('阅读原文' in text or '轻触' in text):
        return 'paywall'
    else:
        return 'full'
```

## Bug 13 细节

**URL**: `https://mp.weixin.qq.com/mp/wappoc_appmsgcaptcha?poc_token=...`

**curl 行为**:
- HTTP 302 → 200（最终 2.9MB）
- js_content 存在但仅 ~270 字（引言）
- HTML 含大量 mmbiz CDN 图片链接（预加载欺骗）

**Browser 行为**:
- 直接导航触发 `wappoc_appmsgcaptcha` 验证页
- "去验证" 按钮，账号级人机验证

**关键词**: " MicroMessenger " UA 相同，但 curl 能拿到骨架而 browser 触发验证——说明 `wappoc_appmsgcaptcha` 是账号级 cookie 检查，browser_navigate 触发了额外的 JS 安全检测（可能是页面加载时的 behavior detection）。

**本次 article**: `XsRiISoQpuoX3pSVCFhFDw` — "残酷但真实，运维岗面试听到这些都会被pass"
