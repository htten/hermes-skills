# Camoufox vs CloakBrowser 对比参考

## 核心定位对比

| 维度 | camoufox | CloakBrowser |
|------|---------|-------------|
| 浏览器引擎 | Firefox | **Chromium** |
| 补丁层级 | C++ 指纹伪造 | **58个 C++ 源码补丁** |
| reCAPTCHA v3 | 0.7–0.9 | **0.9**（服务端已验证）|
| Cloudflare Turnstile | Pass | **Pass** |
| Playwright API | ❌ 不支持 | ✅ **原生支持** |
| Browser Profile Manager | ❌ 无 | ✅ 自托管替代 Multilogin/GoLogin |
| 维护状态 | Active 但不稳定 | **Active** |
| Python | ✅ | ✅ |
| JavaScript/Node.js | ❌ | ✅ |

## WeChat 验证页场景分析

### Subtype A（canvas fingerprint）
- camoufox：✅ 可绕过（C++ 引擎级指纹伪造）
- CloakBrowser：✅ 可绕过（同为 C++ 指纹修改）

### Subtype B（账号级人机验证，"环境异常"）
- camoufox：❌ 无法绕过（必须手动复制）
- CloakBrowser：**可能**可绕过——58个 C++ 补丁覆盖更深，包括 automation 信号、CDP input behavior 等

## 在 wechat-archive 工作流中的定位

当前 fallback 链：
```
fetch_with_curl() → 检查 js_content
  → 存在 → 返回
  → 不存在 → fetch_with_camoufox() → 返回（via_camoufox=True）
```

CloakBrowser 可作为**第三层 fallback**：
```
fetch_with_curl() → 检查 js_content
  → 存在 → 返回
  → 不存在 → fetch_with_camoufox() → 返回（via_camoufox=True）
  → 仍失败 → fetch_with_cloakbrowser() → 返回（via_cloakbrowser=True）
```

## 使用方法

### Python（Playwright 原生）
```python
from cloakbrowser import launch

browser = launch(headless=True)
page = browser.new_page()
page.goto("https://mp.weixin.qq.com/s/...")
content = page.inner_text('body')
browser.close()
```

### 集成到 fetch_and_archive.py
```python
async def _fetch_page_cloakbrowser_async(url: str) -> tuple[str, str]:
    """CloakBrowser fallback - Playwright API, no subprocess needed."""
    from cloakbrowser import launch
    browser = launch(headless=True)
    page = browser.new_page()
    await page.goto(url, wait_until='networkidle', timeout=30000)
    title = await page.title()
    content = await page.inner_text('body')
    await browser.close()
    return title, content
```

**注意**：CloakBrowser 返回 inner_text body，无 HTML 结构。图片本地化跳过。标题提取可能失败（显示 Unknown）。

## 关键差异：Playwright API

camoufox 需要通过 `AsyncCamoufox` + asyncio 调用，且不在 hermes venv Python 3.11 路径下（需用 `/usr/bin/python3.13`）。

CloakBrowser 是 Playwright 的直接替代品：
```python
# camoufox 方式
cf = AsyncCamoufox(headless=True, exclude_addons=list(DefaultAddons), os="linux")
await cf.start()
page = await cf.browser.new_page()
await page.goto(url)
content = await page.inner_text('body')
await cf.browser.close()

# CloakBrowser 方式（更简洁）
browser = launch(headless=True)
page = browser.new_page()
page.goto(url)
content = page.inner_text('body')  # 同步 API，无需 asyncio
browser.close()
```

## 限制

- CloakBrowser 需要 200MB+ Chromium 二进制，首次 launch 自动下载
- 在 hermes venv 中的可用性未验证（建议先用 `/usr/bin/python3.13` 测试）
- WeChat Subtype B 是否真能绕过，需实测验证

## 数据来源

- CloakBrowser README (https://github.com/CloakHQ/CloakBrowser)
- 对比表基于双方 README 公开数据
- reCAPTCHA v3 0.9 分数已由 CloakBrowser 服务端验证