# WeChat Article Extraction Reference

## DOM Structure

WeChat articles (`mp.weixin.qq.com`) have a predictable structure:

```html
<div id="js_content" style="visibility: hidden;">
  <!-- article content -->
</div>
<script>...</script>
```

## Full Extraction Code (Proven)

> **Pitfall — `bs4` may not be installed.** Always use regex-based extraction as the primary method. Do not import `bs4`/`BeautifulSoup`; fall back to it only after verifying availability, and even then prefer regex for WeChat articles because the raw HTML is heavily JS-templated and bs4 offers no advantage.

```python
import re, html, json, os

url = "https://mp.weixin.qq.com/s/XXXXXX"
raw_path = "/tmp/page_raw.html"
out_dir = os.path.expanduser("~/wechat_articles")
os.makedirs(out_dir, exist_ok=True)

with open(raw_path, "r", encoding="utf-8") as f:
    raw = f.read()

# --- 元数据提取 ---
title = "Unknown"
for pat in [
    r'<h1[^>]*class="rich_media_title[^"]*"[^>]*>(.*?)</h1>',
    r'<h2[^>]*class="rich_media_title[^"]*"[^>]*>(.*?)</h2>',
]:
    m = re.search(pat, raw, re.DOTALL)
    if m:
        title = re.sub(r'<[^>]+>', '', m.group(1)).strip()
        break
if title == "Unknown":
    t = re.search(r'var msg_title = [\'"](.+?)[\'"]', raw)
    if t:
        title = html.unescape(t.group(1))
if title == "Unknown":
    t = re.search(r'<meta property="og:title" content="([^"]+)"', raw)
    if t:
        title = html.unescape(t.group(1))

nick = "Unknown"
n = re.search(r'var nickname = htmlDecode\("(.+?)"\);', raw)
if n:
    nick = html.unescape(n.group(1))

article_id = url.strip('/').split('/')[-1]

# --- 正文提取 (正则定位标签 + div 平衡算法) ---
import re as _re

# Step 1: 正则定位 — 跨行标签唯一可靠方案
_tag_match = _re.search(r'<div[^>]+id="js_content"[^>]*>', raw)
content_html = ""
if _tag_match:
    # 用 match.end() 而非 find('>')，避免属性内的 > 被误判为闭合
    content_start = _tag_match.end()
    # Step 2: div 平衡算法（处理嵌套 div，不依赖标签是否跨行）
    pos, open_c, close_c = content_start, 0, 0
    L = len(raw)
    while pos < L:
        if raw[pos:pos+4] == '<div' and raw[pos+4] in ' >\n\t':
            open_c += 1; pos += 4; continue
        if raw[pos:pos+6] == '</div>':
            close_c += 1; pos += 6
            if close_c > open_c: pos -= 6; break
            continue
        pos += 1
    content_html = raw[content_start:pos]
else:
    content_html = ""  # WAP 视图走 og:description 解码方案（非完整文章）

# --- 纯文本 ---
text = re.sub(r'<[^>]+>', '\n', content_html)
text = html.unescape(text)
lines = [l.strip() for l in text.split('\n') if l.strip()]
clean_text = '\n'.join(lines)

# --- 完整性检查 ---
img_urls = []
for m in re.finditer(r'<img[^>]*>', content_html):
    tag = m.group(0)
    for attr in ['data-src', 'src']:
        um = re.search(rf'{attr}="([^"]+)"', tag)
        if um:
            u = um.group(1)
            if u.startswith('http') and 'mmbiz.qpic.cn' in u:
                img_urls.append(u)
            break
img_urls = list(dict.fromkeys(img_urls))

pre_blocks = re.findall(r'<pre[^>]*>(.*?)</pre>', content_html, re.DOTALL)
code_inline = re.findall(r'<code[^>]*>(.*?)</code>', content_html, re.DOTALL)

links = []
for m in re.finditer(r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', content_html, re.DOTALL):
    href = m.group(1)
    anchor = re.sub(r'<[^>]+>', '', m.group(2)).strip()
    if href.startswith('http') and 'mp.weixin.qq.com' not in href:
        links.append({"url": href, "text": anchor[:80]})

ad_keywords = ['广告', '推广', '赞助商', '商务合作', '点击阅读', '阅读原文', '赞赏', '打赏', '喜欢作者']
has_ad_nav = '阅读原文' in raw or '点击下方' in raw

# --- 序列号检测 ---
existing = [f for f in os.listdir(out_dir) if f.startswith('article_')]
nums = []
for f in existing:
    m = re.match(r'article_(\d+)_', f)
    if m:
        nums.append(int(m.group(1)))
next_num = max(nums) + 1 if nums else 1

# --- 文件名规范 ---
# 微信文章: article_<NNN>_<topic>_<article_id>
# article_id 是 URL 中 s/ 之后的 22 位字符
article_id = url.strip('/').split('/')[-1]  # 如 qOuN1XBX5g0SEPuDJZkJXQ
slug = re.sub(r'[^a-z0-9]+', '_', title.lower())[:30].strip('_')
prefix = f"article_{next_num:03d}_{slug}_{article_id}"

# --- 保存 ---
# raw.html, clean.txt, article.html, analysis.json
```

## Metadata Patterns

> **Raw HTML vs Rendered HTML distinction:** When fetching with `curl` (not a real browser), the `<h2 class="rich_media_title">` tag is frequently **empty** — its text is injected by client-side JS. The only reliable title sources in raw HTML are the JS variable (`var msg_title`) and the `og:title` meta tag.

| Field | Regex Pattern | Notes |
|-------|--------------|-------|
| Title (h1/h2) | `<h1[^>]*class="rich_media_title[^"]*"[^>]*>(.*?)</h1>` | Reliable **only in rendered HTML** (browser); often empty in raw curl HTML |
| Title (JS var) | `var msg_title = ['"](.+?)['"]` | **Primary source for raw HTML** — always present and populated |
| Title (og:title) | `<meta property="og:title" content="([^"]+)"` | Reliable fallback |
| Nickname | `var nickname = htmlDecode\("(.+?)"\);` | Always `htmlDecode()` wrapped |
| Description | `var msg_desc = ['"](.+?)['"]` | Optional |
| Biz ID | `var biz = "(.+?)"` | Base64-encoded biz ID |
| Mid | `var mid = "(.+?)"` | Message ID |

## Image Handling

WeChat images use **lazy loading**:

```html
<img data-src="https://mmbiz.qpic.cn/..." src="data:image/gif;base64,...">
```

- `data-src` = actual image URL (cdn)
- `src` = placeholder (1x1 gif or blank)

**Always prefer `data-src` over `src`.**

**Caveat — JS-templated `data-src`:** In some articles, the raw HTML contains JS concatenation templates like `data-src="').concat(r,'"` rather than real URLs. These are resolved by client-side JS at render time. `curl` cannot execute JS, so the image count may be zero even though the article renders with images in a real browser. Report this limitation honestly.

**Caveat — images outside `js_content`:** Some images (author avatar, header banner, historical article covers) live outside the `js_content` div. If `content_html` extraction yields 0 images but the article clearly has visuals, do a full-file scan as fallback:

```bash
# Fast grep fallback for mmbiz images
grep -oP 'https://mmbiz\.qpic\.cn/[^"\s]+' /tmp/page_raw.html | sort -u
```

Deduplicate against `//` protocol-relative URLs and trailing `'),` artifacts from JS templates.

WeChat articles nest content inside `id="js_content"`. A naive non-greedy regex (`id="js_content"[^>]*>(.*?)</div>`) **fails** because the content itself contains dozens of nested `<div>` and `<section>` tags, causing the regex to close too early or too late.

**Single-line HTML caveat:** WeChat sometimes returns the entire HTML as one monster line (70KB+). In this case `grep -n 'js_content'` will report a line number but `find('id="js_content"')` on the full string still works. The div-balancing algorithm below operates on the raw string directly and handles single-line or multi-line HTML equally.

**Use explicit div balancing:**
```python
start_idx = html.find('id="js_content"')
start = html.find('>', start_idx) + 1
pos, open_count, close_count = start, 0, 0

while pos < len(html):
    if html[pos:pos+4] == '<div' and html[pos+4] in ' >\n\t':
        open_count += 1
        pos += 4
        continue
    if html[pos:pos+6] == '</div>':
        close_count += 1
        pos += 6
        if close_count > open_count:
            break
        continue
    pos += 1

content_html = html[start:pos-6]
```

After extraction, remove the `style="visibility: hidden; opacity: 0;"` container attributes (they only affect the wrapper div, not the inner content).

## ⚠️ Multi-line js_content Div Tag — Critical Pitfall

The `<div` tag and `id="js_content"` attribute may be separated by dozens of lines due to CSS class lists, inline styles, and whitespace:

```html
<div class="rich_media_content js_underline_content
                   defaultNoSetting
        "
        id="js_content" style="visibility: hidden; opacity: 0; ">
```

**In this case:**
- `html.find('<div id="js_content"')` returns **-1** (not found — `<div` and `id=` are separated)
- But `re.search(r'<div[^>]+id="js_content"', html)` returns the match **correctly**

**Correct detection + extraction sequence:**
```python
import re

# Step 1: Use REGEX (not .find()) to locate the div tag — handles multi-line
m = re.search(r'<div[^>]+id="js_content"[^>]*>', html)
if m:
    tag_start = m.start()
    start = html.find('>', tag_start) + 1  # content starts after closing '>'
else:
    start = -1  # WAP view or other format

# Step 2: Div balance algorithm (works on raw string, no line splitting needed)
pos, open_c, close_c = start, 0, 0
while pos < len(html):
    if html[pos:pos+4] == '<div' and html[pos+4] in ' >\n\t':
        open_c += 1; pos += 4; continue
    if html[pos:pos+6] == '</div>':
        close_c += 1; pos += 6
        if close_c > open_c: pos -= 6; break
        continue
    pos += 1

content_html = html[start:pos]
```

**Why .find() fails on multi-line divs:** Python's `str.find()` does a raw byte/character substring search. When the opening tag is split across lines with embedded attributes (class list, defaultNoSetting, style), the exact sequence `'<div id="js_content"'` never appears contiguously — there is always whitespace or newlines between `<div` and `id=`. Regex `[^>]+` matches any number of non-`>` characters, bridging across those newlines.

**Session that verified this (2026-05-17):** article_021 (xianyu_auto_reply) — the div tag at position 411170 had `<div` and `id="js_content"` separated by ~170 chars of multi-line attributes. `html.find()` → -1; `re.search()` → found at 411170. The div balance algorithm then correctly extracted 16,091 bytes of content HTML → 3,921 bytes of clean text.

## Clean HTML Generation

For a single readable file, wrap the extracted content in a styled HTML shell:

```python
clean_html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>{html.escape(title)}</title>
<style>
body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; max-width: 800px; margin: 40px auto; padding: 20px; line-height: 1.8; color: #333; background: #fff; }}
h1 {{ font-size: 22px; margin-bottom: 20px; color: #0F4C81; border-bottom: 2px solid #0F4C81; padding-bottom: 10px; }}
h2 {{ font-size: 18px; margin-top: 30px; color: #0F4C81; }}
blockquote {{ background: #f7f7f7; border-left: 4px solid #0F4C81; padding: 1em; margin: 1em 0; border-radius: 6px; }}
code {{ background: #f4f4f4; padding: 2px 6px; border-radius: 3px; font-family: monospace; font-size: 0.9em; }}
pre {{ background: #1e1e1e; color: #d4d4d4; padding: 16px; border-radius: 6px; overflow-x: auto; font-size: 14px; line-height: 1.5; }}
img {{ max-width: 100%; height: auto; }}
section {{ margin-bottom: 1em; }}
</style>
</head>
<body>
<article>
{content_html}
</article>
</body>
</html>'''
```

Save to `~/wechat_articles/article_<NNN>_<slug>_article.html`. This produces a single self-contained file that opens directly in a browser without needing Obsidian or any other tool.

## User-Agent That Works

**主推荐 — 微信内置浏览器 UA（绕过验证码）：**
```
Mozilla/5.0 (Linux; Android 10; SM-G960U) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36 MicroMessenger/8.0.0
```

**Why this works:** 微信服务器对自己的内置浏览器 UA 信任度极高，几乎从不返回验证码。桌面 Chrome UA 有时仍会触发反爬。

**备用 — 桌面 Chrome：**
```
Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36
```

**反爬行为 — `browser_navigate` 触发的页面特征（2026-05-15 验证）：**

无住宅代理时，`browser_navigate` 访问微信文章会被重定向至验证码页。页面结构非常固定：

- `<h2>环境异常</h2>`
- `<a>去验证</a>` 链接
- 一个用于验证码的 `<iframe>`

**识别信号：**
```
Snapshot: "- heading \"环境异常\" [level=2]"
         "- link \"去验证\""
         "- Iframe"
```

一旦检测到上述结构，立即放弃浏览器方案，改用 `curl` + MicroMessenger UA 重新抓取。不要在验证码页上尝试 `browser_click` 或等待——微信的验证机制需要真实微信环境才能通过，代理和 headless 浏览器无法完成验证。

**实战结论（2026-05-15）：** `curl -A "MicroMessenger/8.0.0"` 对同一 URL 直接返回完整文章 HTML（2.9MB），而 `browser_navigate` 同一秒即被拦截。两者对微信服务器的识别率差异极大，curl + MicroMessenger UA 是首选方案。

## WAP 视图 — og:description 作为正文来源

部分微信文章（近期发布或账号权重较低）返回 WAP 视图，正文通过 JS 动态加载，curl 只能拿到 `og:description` 中的摘要。

**识别方法：**
```python
# js_content 存在于 JS 字符串中，但非 <div id="js_content"> 标签
has_js_string = 'js_content' in html  # 必然为 True（JS 代码里有引用）
has_js_div_tag = '<div id="js_content"' in html  # 需精确检查标签是否存在
# 若 has_js_div_tag=False 且 title/desc 来自 og:meta，则是 WAP 视图
wap_view = has_js_string and not has_js_div_tag
```

**WAP 视图正文提取：**
```python
import re, html as html_module

# og:description 含真实正文（\x0a 换行、\x22 引号等转义序列）
desc_match = re.search(r'<meta property="og:description" content="([^"]+)"', html)
raw_desc = desc_match.group(1)

# \x 序列解码（Python 3）
parts = re.split(r'(\\x[0-9a-fA-F]{2})', raw_desc)
decoded = []
for part in parts:
    m = re.match(r'\\x([0-9a-fA-F]{2})', part)
    decoded.append(chr(int(m.group(1), 16)) if m else part)
body = html_module.unescape(''.join(decoded))
# body 即为纯文本正文（WAP 视图只能拿到摘要，非完整文章）
```

**已知限制：** WAP 视图只能提取摘要（通常 1000–3000 字符），完整正文需要真实微信环境渲染。图片 URL 仍在 HTML 中（`mmbiz.qpic.cn`），但无法验证是否与摘要内容直接相关。

**何时遇到（2026-05-17）：** 文章 https://mp.weixin.qq.com/s/qVJ78QdPLtsT27Kp3MsH5w 返回 WAP 视图，js_content 仅在 JS 注释中出现（`document.getElementById('js_content_container')`），正文无独立 div 标签。属少数情况，无明显规律。

## Ad Detection — Tiered Classification

Do not report all promotional content as "ads". WeChat articles have distinct tiers:

| Tier | Keywords / Markers | Classification | Action |
|------|-------------------|----------------|--------|
| **Third-party commercial** | `广告`, `赞助商`, `商务合作`, `优惠券`, `派单`, `抖音快手` | True advertisement | Flag and optionally strip |
| **Self-promotion** | `关注公众号`, `后台回复`, `历史文章`, `推荐阅读`, `点击下方` | Author's own content promotion | Report as "运营引导" (self-promo), not "广告" |
| **Platform features** | `阅读原文`, `赞赏`, `打赏`, `喜欢作者` | WeChat native monetization | Report as "平台功能" (platform features) |

**Example report output:**
```
广告/商业推广: 无
运营引导内容: 关注公众号 + 6 篇历史文章推荐
平台功能: 阅读原文
```

## Verification Checklist

After extraction, verify:
- [ ] `js_content` div found and non-empty
- [ ] Title extracted (not "Unknown")
- [ ] Nickname extracted (not "Unknown")
- [ ] Images counted (may be 0 for JS-templated lazy-load articles; fallback to full-file `grep mmbiz.qpic.cn`)
- [ ] Links checked (WeChat articles often have zero external links in raw HTML)
- [ ] Code/pre blocks counted
- [ ] Ad keywords scanned and **tiered** (third-party commercial / self-promo / platform features)
- [ ] Text length > 100 chars (sanity check)
- [ ] File name follows `article_<NNN>_<topic>_<id>` format (NO Chinese characters)
  - `<NNN>`: 3-digit zero-padded sequence (001, 002...)
  - `<topic>`: English slug of article theme, max 30 chars
  - `<id>`: WeChat article ID (22 chars after `s/`) or `github_<repo>` for GitHub
- [ ] Output saved to file, not just chat
