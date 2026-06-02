---
name: web-content-archiver
description: "网页内容抓取、保存与完整性检查工作流。支持微信文章、技术文档等网页的批量抓取，自动保存原始 HTML、纯文本和分析报告，并检查图片/代码/链接完整性及广告屏蔽情况。触发：用户提供 URL 并说'抓'/'存'/'存档'/'抓取'；用户直接发来 URL 无其他说明。不适用于：微信文章（→ 用 wechat-archive，workflow 不同）；需要登录态才能访问的页面；长音视频流媒体。"
version: 1.1.0
author: Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [web-scraping, archiving, content-extraction, wechat, html]
    related_skills: [wechat-mp-publishing]
---

# Web Content Archiver

网页内容抓取、保存与完整性检查工作流。

## 触发条件

- 用户提供了网页 URL 要求抓取
- 需要保存文章/代码/图片/链接并检查完整性
- 需要屏蔽广告

## 工作流程

### 1. 抓取页面

#### 1a. 微信文章 — 优先使用 MicroMessenger UA

微信公众号反爬对桌面浏览器 UA 极敏感，`browser_navigate` 几乎必定触发 "环境异常" 验证码。使用 **微信内置浏览器 UA** 可直接绕过：

```bash
curl -sL \
  -A "Mozilla/5.0 (Linux; Android 10; SM-G960U) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36 MicroMessenger/8.0.0" \
  "<URL>" -o /tmp/page_raw.html
```

**Why MicroMessenger UA:** 微信服务器对该 UA 信任度高，不会返回验证码页，直接给出完整文章 HTML。这是经过多次实战验证的最可靠方式。

#### 1b. 通用网页 — 桌面 Chrome UA

非微信网页使用桌面 Chrome UA：

```bash
curl -s -L -A "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36" \
  "<URL>" -o /tmp/page_raw.html
```

#### 1c. SPA 页面 — 浏览器渲染

单页应用（React/Vue/Svelte/Next.js）curl 只能拿到空骨架（如 Modal Docs 仅 32KB 骨架，无正文）。必须用浏览器：

```python
browser_navigate(url="<URL>")
# 然后 browser_console 获取 document.body.innerText
```

**快速判断是否为 SPA：** `wc -c /tmp/page_raw.html` 若 < 50KB 且 `grep '<article>'` 为空，大概率是 SPA。

### 2. 提取正文

#### 2a. 微信文章专用提取

微信文章有固定的 DOM 结构，正文在 `id="js_content"` 的 div 中。

**正文提取 — 必须用 div 平衡算法：**

# --- 正文提取 (正则定位标签 + div 平衡算法) ---
import re as _re

# Step 1: 正则定位 — 跨行标签唯一可靠方案
_tag_match = _re.search(r'<div[^>]+id="js_content"[^>]*>', raw)
content_html = ""
if _tag_match:
    # tag 内含 > 属性分隔符，正常 find('>') 只定位到第一个 >，而非闭合 >
    # 故直接用 match.end() 跳到标签尾，content 从 '>' 之后算起
    content_start = _tag_match.end()
    # Step 2: div 平衡算法（处理嵌套 div，不依赖标签跨行）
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
    # WAP 视图或非标准格式，fallback 到 og:description 解码方案（下节）
    content_html = ""

**行号定位优化（微信文章单行 HTML 场景）：**

微信文章有时将整篇 HTML 压缩为单行（70KB+）。此时 `html.find('id="js_content"')` 仍然有效，但也可以先用 `grep` 确认位置：

```bash
grep -n 'id="js_content"' /tmp/page_raw.html | head -3
# 输出: 3477:  id="js_content" style="visibility: hidden; opacity: 0; ">...
```

```python
# 定位到具体行
import html as html_module

with open('/tmp/page_raw.html', 'r') as f:
    lines = f.readlines()

# 找到包含 js_content 的行
target_line = None
for i, line in enumerate(lines):
    if 'id="js_content"' in line and '<div' in line:
        target_line = i
        break

line = lines[target_line]
# 从该行开始 div 平衡算法
tag_start = line.find('<div id="js_content"')
tag_end = line.find('>', tag_start) + 1
depth = 1
pos = tag_end
content_start = tag_end

while pos < len(line) and depth > 0:
    next_open = line.find('<div', pos)
    next_close = line.find('</div>', pos)
    if next_close == -1:
        break
    if next_open != -1 and next_open < next_close:
        depth += 1
        pos = next_open + 4
    else:
        depth -= 1
        if depth == 0:
            content_html = line[content_start:next_close]
            break
        pos = next_close + 6
```

**元数据提取**（WeChat 特有，按可靠性排序，**raw HTML 场景**）：
```python
import re, html

title = "Unknown"
# Pattern 1: JS variable (原始 HTML 中最可靠，客户端渲染前 h2 通常为空)
t = re.search(r'var msg_title = [\'"](.+?)[\'"]', raw_html)
if t:
    title = html.unescape(t.group(1))

# Pattern 2: og:title / <title> (备用)
if title == "Unknown":
    t = re.search(r'<meta property="og:title" content="([^"]+)"', raw_html)
    if t:
        title = html.unescape(t.group(1))

# Pattern 3: h1/h2 rich_media_title (仅在浏览器渲染后可靠)
if title == "Unknown":
    for pat in [
        r'<h1[^>]*class="rich_media_title[^"]*"[^>]*>(.*?)</h1>',
        r'<h2[^>]*class="rich_media_title[^"]*"[^>]*>(.*?)</h2>',
    ]:
        m = re.search(pat, raw_html, re.DOTALL)
        if m:
            title = re.sub(r'<[^>]+>', '', m.group(1)).strip()
            break

# 公众号名称
nick = "Unknown"
n = re.search(r'var nickname = htmlDecode\("(.+?)"\);', raw_html)
if n:
    nick = html.unescape(n.group(1))
```

**去标签得纯文本**：
```python
text = re.sub(r'<[^>]+>', '\n', content_html)
text = html.unescape(text)
lines = [l.strip() for l in text.split('\n') if l.strip()]
clean_text = '\n'.join(lines)
```

#### 2b. 通用网页提取（GitHub / 技术文档 / 博客）

非微信网页的 DOM 结构各异，提取策略需适配：

| 网站类型 | 提取目标 | 备注 |
|---------|---------|-------|
| **GitHub 仓库** | `<article data-testid="readme">` 或 `div[data-target="readme-toc.content"]` | README 在 article 标签内，文件列表在 `tbody.react-directory-row` |
| **技术文档** | `<article>` / `<main>` / 最大文本块 | 优先尝试 article 和 main 标签 |
| **博客** | `article` / `.post-content` / `.entry-content` | 根据常见 CMS 的内容区 class 名匹配 |
| **SPA 单页应用** | `document.body.innerText` (browser 渲染后) | curl 仅获得骨架，正文由 JS 动态渲染，见 2c |

**GitHub 仓库特殊处理：**
- 标题从 `<title>` 或 `<h1>` 提取
- 描述从 `<p class="f4 my-3">` 或 `<meta name="description">`
- README 内容用 article 标签提取，失败时退回整个 `<article>`
- 文件列表从 `tr.react-directory-row` 或 `<a title="...">` 提取
- 代码高亮区域在 `<pre>` / `<code>` 中

参见 `references/generic-extraction.md` 中的详细正则和处理示例。

#### 2c. SPA 单页应用提取

SPA （React/Vue/Svelte/Next.js 等）页面通过 JavaScript 动态渲染内容。`curl` 抓取只能获得空骨架 HTML，需使用浏览器执行 JS 后提取。

**Step 1: 用 browser 加载**
```python
browser_navigate(url="https://example.com/docs")
```

**Step 2: 用 console 获取渲染后内容**
```javascript
// 获取完整渲染文本
document.body.innerText

// 获取带结构的 HTML
document.body.innerHTML

// 获取特定区域
document.querySelector('article').innerText
```

**Step 3: Python 处理保存**
```python
from hermes_tools import write_file
import os

# text 变量包含从 innerText 获取的完整文本
text = """...innerText content..."""

base_dir = "/home/htten/wiki/sources"  # 或 ~/wechat_articles
os.makedirs(base_dir, exist_ok=True)
# 生成名称并保存纯文本...
```

详见 `references/spa-extraction.md`。

### 3. 命名与保存文件

### 3. Naming & Saving Files

**Must save exactly 4 files to disk — never output to chat only.**

```
~/wiki/sources/
  ├── article_<NNN>_<topic>_<id>.html      # raw HTML (3MB+)
  ├── article_<NNN>_<topic>_<id>.txt       # plain text (with frontmatter header)
  ├── article_<NNN>_<topic>_<id>_styled.html # content HTML (js_content, with inline styles)
  └── article_<NNN>_<topic>_<id>_report.md  # integrity report
```

**Frontmatter header for `.txt` files** — automatically added by `fetch_and_archive.py`:
```yaml
---
source: wechat
pubDate: YYYY-MM-DD        # left empty if publish date unknown
url: https://mp.weixin.qq.com/s/...
archivedAt: YYYY-MM-DDTHH:MM:SSZ
articleId: article_XXX     # matches concept沉淀 filename
---

# 文章标题
*公众号名称*

[正文...]
```

**Script usage:**
```bash
python fetch_and_archive.py "<url>" \
  --output-dir ~/wiki/sources \
  --article-id article_026
```

**The 4th file (`_styled.html`) is the content HTML extracted from `js_content` — this preserves images and formatting for later review. Do NOT skip it.**

- `<NNN>`：3 位零填充序列号（001, 002...），按存在的最大序号递增
- `<topic>`：文章主题的英文 slug（小写，下划线连接，限 30 字符），如 `markdown_to_html_claude_code`
- `<id>`：文章唯一标识符：
  - 微信文章：URL 中的 `s/` 后 22 位字符（如 `qOuN1XBX5g0SEPuDJZkJXQ`）
  - GitHub 仓库：`github_<repo>`（如 `github_mattpocock_skills`）
  - 技术文档：用主机名（如 `modal_com_docs_guide`）
- **严禁使用中文字符作为文件名**
- **严禁使用 URL 路径 ID、中文标题、或随意字符串作为文件名主体**

**自动检测序列号（Python）：**
```python
import os, re

base_dir = os.path.expanduser("~/wiki/sources")
os.makedirs(base_dir, exist_ok=True)
existing = [f for f in os.listdir(base_dir) if f.startswith('article_')]
nums = []
for f in existing:
    m = re.match(r'article_(\d+)_', f)
    if m:
        nums.append(int(m.group(1)))
next_num = max(nums) + 1 if nums else 1
seq = f"{next_num:03d}"
```

### 4. 完整性检查

检查以下四项（必须以表格形式输出）：

| 检查项 | 方法 | 标准 |
|--------|------|------|
| **图片** | 提取 `<img>` 的 `src`/`data-src` | 计数 + URL 列表；若正文区为 0，备选 `grep mmbiz.qpic.cn` 全文件搜索 |
| **代码** | 提取 `<code>` / `<pre>` 内容 | 计数 + 样例抽取，确认格式完整 |
| **链接** | 提取 `<a href="...">` | 计数 + URL + 锚文本，检查死链 |
| **广告** | 分级关键词匹配 | 区分三方商业广告 / 自推广 / 平台功能 |
| **商品推荐** | 检测 `mp-common-product` 等组件 | 微信文章特有，记录商品标题 |

图片备选提取（当正文区提取为 0 时）：
```bash
grep -oP 'https://mmbiz\.qpic\.cn/[^"\s]+' /tmp/page_raw.html | sort -u
```

广告分级检测：
```python
ad_third_party = ['广告', '赞助商', '商务合作', '推广', '优惠', '派单']
ad_self_promo   = ['关注公众号', '历史文章', '后台回复', '推荐阅读', '点击下方']
ad_platform     = ['阅读原文', '赞赏', '打赏', '喜欢作者']
product_card    = ['mp-common-product']  # 微信商品卡片
```

报告时分级说明，不一槽子打为"广告"。

### 5. 生成报告

输出 JSON 格式分析报告，包含：
- 标题、来源 URL、来源名称
- 文件大小统计
- 图片/代码/链接 的数量和样例
- 广告检测结果
- 文本统计

### 6. 知识沉淀（POST-ARCHIVE KNOWLEDGE EXTRACTION）

**⚠️ 禁止只存文件不提取知识。** 抓取完成后，正文内容仍存在于当前会话上下文，但 session 结束后不会自动保留。必须显式执行知识沉淀：

1. **阅读并解析正文** — 提取可复用的代码模板、技术事实、工作流、配置参数
2. **选择保存位置**：
   - **技术教程 / 代码片段 / 最佳实践** → 写入 `~/wiki/concepts/<topic>.md`
   - **高频使用的事实 / 用户偏好 / 环境约定** → `memory` 工具
   - **可复用的脚本 / 验证工具** → `~/.hermes/scripts/<name>.py`
3. **确认保存** — 向用户报告已提取的知识点及其保存路径

**触发知识沉淀的典型内容类型：**
| 内容类型 | 沉淀动作 | 目标位置 |
|---------|---------|---------|
| Python/JS/Shell 代码教程 | 提取函数模板 + 场景说明 | `~/wiki/concepts/<topic>-functions.md` |
| 系统配置 / 工具链设置 | 提取配置参数和步骤 | `memory` + `~/wiki/concepts/` |
| 错误排查 / 调试路径 | 记录为 pitfall | 更新相关 skill 的 `references/` |
| 第三方 API / 协议细节 | 记录为参考文档 | 更新相关 skill 的 `references/` |
| 可复用的脚本 / 工具 | 保存可运行代码 | `~/.hermes/scripts/` + skill `scripts/` |

### 6.1 知识沉淀优先原则 ⚠️

> **黄金法则：知识沉淀在文件删除之前。**
>
> 顺序错误会导致不可逆的知识丢失：
> - ❌ 错误：抓取 → 存文件 → 删旧文件 → 知识提取（文件已删，无法读取内容）
> - ✅ 正确：抓取 → 存文件 → **知识提取** → 旧文件清理
>
> 如果只存文件而不提取知识点，等于没做抓取。session 结束后正文内容丢失，用户会问"记忆层吸收了吗？"

### 6.2 旧文件清理

**顺序不可颠倒：** 知识沉淀完成后才能删除旧文件。

当前会话踩过的坑：
- ❌ 错误顺序：抓取 → 存文件 → 删旧文件 → 知识提取（文件已删，内容丢失）
- ✅ 正确顺序：抓取 → 存文件 → 知识提取 → 旧文件清理

若用户要求删除旧文件但知识尚未沉淀，立即停止并先完成沉淀。
如果文件已删除但知识未吸收，基于残留内容（HTML片段、报告）重建知识点。

### 6.3 回复用户

回复必须包含：
- 保存文件的完整路径
- 完整性检查结果表格
- 已提取知识点的保存路径（如适用）
- 已知限制说明（如微信懒加载图片、正文无外链等）

## Bug 12（2026-05-27 ✅ 已修复）："未知错误"页面 — curl UA 被拒 → camoufox fallback

**触发场景**：微信文章返回 HTTP 200 但内容是"未知错误，请稍后再试"（2KB 错误页），curl UA 被微信设备指纹检测拦截。

**根因**：微信对非微信客户端返回通用错误页，内容存在但 UA 被拒。

**解决方案**：curl 失败后自动 fallback 调 camoufox（反指纹浏览器）。

**Fallback 逻辑**：
```
fetch_page() → 检查 raw_html 含 'id="js_content"'
  → 存在 → 正常流程
  → 不存在 → asyncio.run(_fetch_page_camoufox_async())
```

**camoufox fallback 限制**：返回 inner_text body，无 HTML 结构，标题/nickname 提取失败（显示 Unknown），图片本地化跳过。

**验证**：文章 `article_211`（3,238字）curl → "未知错误"，camoufox → ✅ 完整。

## 已知限制

1. **SPA 页面** — Svelte/React/Vue/Next.js 等单页应用的内容由 JS 动态渲染，curl 仅能获取骨架 HTML。需使用 `browser_navigate` + `browser_console` 获取 `document.body.innerText`，见 2c 节和 `references/spa-extraction.md`
2. **单行 HTML 处理** — 微信有时返回整篇 HTML 作为一行（70KB+）。`grep -n` 可定位行号但行号无实际分隔意义，必须使用字符串索引和 div 平衡算法处理
3. **微信文章图片懒加载** — curl 抓取只能获取 `data-src` URL，无法执行 JS 渲染，需用浏览器才能完整显示；部分文章的图片 URL 不在 `js_content` 内，需全文件 `grep mmbiz.qpic.cn` 备选
4. **反爬验证** — 微信公众号有反爬机制，失败时自动触发 camoufox fallback；仍失败则需用户手动复制
5. **外链检测** — 部分网站使用 JS 动态生成链接，静态抓取可能遗漏
6. **广告识别** — 基于关键词匹配，可能有误报/漏报；不区分三方商业广告、自推广和平台功能

## 当前会话踩过的坑

## 当前会话踩过的坑

### f-string backslash syntax error in execute_code sandbox
`execute_code` uses a sandboxed Python environment (Python 3.13). **F-strings cannot contain backslash escapes in the expression part.** This is valid Python 3.12+ syntax but fails in the sandbox:

```python
# BROKEN in execute_code sandbox
report = f"""...{var_with\nnewline}..."""
# SyntaxError: f-string expression part cannot include a backslash

# FIXED: build the string without embedded backslash escapes
report = """...""" + var + """..."""
# or use a separate variable for the newline character
nl = '\n'
report = f"""...{var}{nl}..."""
```

Always use `chr(10)` or pre-assigned variables for special chars inside f-string expressions in `execute_code`. The terminal tool (`python3.11 << 'PYEOF'`) does not have this restriction — use it as fallback for complex string construction.

### "未知错误"非最终状态 — 换 UA 重试即可

微信文章首次请求有时返回"未知错误，请稍后再试"页面（2KB，title="未知错误"），但 curl 返回 2.9MB+ 完整 HTML——这是中间状态，换 UA 再试通常成功。

**判断信号：**
- 文件 2MB+ 且含完整 HTML 结构
- `id="js_content"` 在 offset 40万+，存在但提取失败
- `js_pc_qr_code` 终止标记也存在

**解法：**
```bash
curl -sL -A "Mozilla/5.0 (Linux; Android 10; SM-G960U) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36 MicroMessenger/8.0.0" \
  "https://mp.weixin.qq.com/s/<ID>" -o /tmp/page.html
wc -c /tmp/page.html        # 确认 2MB+
grep -c 'js_content' /tmp/page.html  # 确认存在
```

### 大 HTML 提取：用 js_pc_qr_code 作终止边界

微信文章 HTML 通常 2–3MB，嵌套 80+ 层 div。`</div>` 平衡算法容易早退（遇到内层 `</div>` 就停），但 `id="js_pc_qr_code"` 是 js_content 的天然终止标记。

```python
import re

with open('/tmp/page.html', 'r', encoding='utf-8', errors='ignore') as f:
    html = f.read()

js_start = html.find('id="js_content"')
qr_start = html.find('id="js_pc_qr_code"')

# js_pc_qr_code 紧跟在 js_content 后面，中间的就是正文
if js_start >= 0 and qr_start > js_start:
    raw = html[js_start:qr_start]
    content_match = re.search(r'>(.+)$', raw, re.DOTALL)
    content = content_match.group(1)
```

**优势**：
- 不依赖 div 计数，不受嵌套影响
- 终止位置 100% 精确（微信固定的 DOM 结构）
- 无需处理 `</div>` 数量判断

某些微信文章服务器返回 WAP 简化视图，与"环境异常"验证码页不同：

- **特征识别**（按检测顺序）：
  1. `curl` 返回 HTTP 200，文件 2MB+（不是 302 重定向到验证码）
  2. `id="js_content"` 不存在
  3. `var msg_title` / `var nickname` 不存在
  4. `og:title` 存在且正确（说明请求成功，只是内容路径不同）
  5. `appmsg_content` 仅出现在 JS 代码中，非 DOM 元素
  6. mmbiz 图片存在于文件但不在内容区（19张 vs 正常文章的上百张）

- **根因**：微信对某些文章返回 WAP 视图，HTML 中无静态正文，内容由动态 import 加载

- **现象**：`grep -n 'id="js_content"'` 无结果，`grep -c mmbiz` 显示少量图片，标题可通过 `og:title` 提取但正文为空

- **无法自动化**：微信 WAP 视图的文章无法通过 curl 或浏览器自动化获取正文内容。用户需手动复制。

- **处理流程**：检测到 WAP 视图后 → 提取 `og:title` 记录标题 → 告知用户需手动复制 → 不尝试浏览器 fallback（WAP 视图不是验证码，浏览器同样拿不到正文）

### 只存文件不提取知识点（知识沉淀遗漏）

用户纠正：**"抓取是存入文件，没有提取关键知识点保存到 memory 或 QMD？AGI不是会自发全自动的实现吗？"**

抓取后只保存原始 HTML + 纯文本 + 报告，不阅读、不解析、不提取可复用知识，导致 session 结束后内容丢失。用户期望：
1. 抓取完成后主动阅读正文
2. 提取代码模板、技术事实、工作流、配置参数等
3. 根据内容类型写入 `~/wiki/concepts/`（结构化笔记）、`memory`（高频事实）、或 `~/.hermes/scripts/`（可复用脚本）
4. 向用户报告已提取的知识点和保存路径

**解决方案：** 在 skill 工作流程中强制插入 POST-ARCHIVE KNOWLEDGE EXTRACTION 步骤，作为第 5.5 步。具体内容见 SKILL.md 工作流程章节。

### 删除旧文件顺序错误导致知识丢失

用户要求删除旧 HTML 文件时，未先完成知识提取，直接删除文件后才发现内容没有吸收到 wiki。

**关键规则：永远先提取知识，再删除源文件。**

工作流必须是：
1. 阅读 HTML 内容，提取关键知识点
2. 写入 `~/wiki/concepts/<topic>.md`
3. 更新 memory（如需要）
4. **最后**才删除旧文件

已删除的文件（如旧版抓取的 HTML）即使仍有残留内容，也应该基于残留重建知识页。宁可慢一步，不要顺序颠倒。

### 浏览器触发反爬验证码（旧记录，已失效）

~~`browser_navigate` 访问微信文章弹出 "环境异常" 验证码。解决方案：改用 `curl` + 桌面 Chrome User-Agent 直接下载，再用正则/字符串处理提取。~~

**更新（2026-05-17）：curl + MicroMessenger UA 已经完全替代浏览器自动化**：
- 微信服务器对该 UA 信任度高，不会返回验证码页
- 直接获取完整 HTML，div 平衡算法提取正文
- 成功率接近 100%，无需 fallback 到 browser 工具
- 不再有"环境异常"问题

### 正则无法正确匹配嵌套 div

微信文章内容区有 80+ 层嵌套 `<div>`/`</div>`。简单的 `re.search(r'id="js_content"[^>]*>(.*?)</div>', html, re.DOTALL)` 会早退（在第一个内层 `</div>` 就结束）。

**解决方案**：显式计数 `<div>` 开合标签，当 close_count > open_count 时才截断。详见 `references/wechat-extraction.md` 中的 "Content Extraction" 算法。

### 大 HTML 文件导致 Python 正则超时

微信文章的 HTML 通常在 2–3MB+，整个文件可能是一行超长字符串。直接用 Python `re.search` 处理整个文件容易超时。

**解决方案**：
```bash
# 先用 grep/sed 定位目标行号或提取特定区段
grep -n 'id="js_content"' /tmp/page_raw.html
sed -n '3423p' /tmp/page_raw.html > /tmp/target_line.txt
```

```python
# 对单行处理时，先将标签分隔符换行，再匹配
text = raw_html.replace('><', '>\n<')
m = re.search(r'id="js_content"[^>]*>(.*?)</div>', text, re.DOTALL)
```

### BeautifulSoup not available — regex is the only option

`bs4`/`BeautifulSoup` is not guaranteed to be installed in the execution environment. When writing extraction code, **always use regex as the primary method**. Do not write scripts that import `bs4` without a fallback.

**Correct approach:**
```python
# 正确：纯正则，零外部依赖
import re, html
title = re.search(r'var msg_title = [\'"](.+?)[\'"]', raw_html)
```

**Incorrect approach:**
```python
# 错误：假设 bs4 已安装
from bs4 import BeautifulSoup  # ModuleNotFoundError
```

If you must use bs4, verify first:
```python
try:
    from bs4 import BeautifulSoup
except ImportError:
    # fallback to regex
```

For WeChat articles specifically, regex is actually superior to bs4 because the raw HTML contains JS template strings (`data-src="').concat(r,'"`) that bs4 cannot resolve anyway.

### 从 GitHub 安装 Skills 前必须安全审计

用户会要求从 GitHub 仓库安装 skills 前先检测是否安全。不能盲目下载安装。

**审计步骤：**
1. 通过 GitHub API 查看仓库内容结构
2. 检查 scripts/、hooks/ 目录，确认无网络请求、无敏感操作（rm -rf、外发信息等）
3. 检查 package.json、启动脚本等，确认无恶意代码
4. 只提取纯 Markdown 方法论部分，剥离不兼容的插件代码（.claude-plugin、.codex-plugin 等）
5. 无法审计或存疑的仓库，明确告知用户并跳过

**什么是安全的：**
- 纯 Markdown 文件（SKILL.md、README.md、CLAUDE.md）
- 本地文件读取（cat、fs.readFile），无网络请求
- 版本管理脚本（bump-version.sh、sync-to-fork.sh），仅操作本地文件和 git

**什么是危险的（跳过）：**
- 含有网络请求的代码（fetch、curl、axios）
- 含有敏感操作（删除文件、修改系统配置）
- 含有加密/混淆代码
- 无法审查的二进制文件

### 临时文件名错误

使用 URL 路径 ID（如 `XBhqZWSdkLgJu0rPTzw3xw`）或中文标题作为文件名，打破了已有的 `article_001`、`article_002` 序列命名体系。用户回复：**“题目还没修改好，怎么做事不做好？”**

**解决方案：**
1. 保存前先扫描 `~/wechat_articles/article_*` 或 `~/wiki/sources/article_*`，找出最大序号
2. 新文件必须使用 `article_<NNN>_<slug>` 格式
3. **slug 生成必须过滤中文字符** — 使用 `re.sub(r'[^\w\s]', '', title)` 或拼音转换
4. 如果已经错误命名，立即 `mv` 重命名并更新 analysis.json 内的 `files` 字段
5. **不要等用户提醒才修**

**自动检测序列号的代码（Python）：**
```python
import os, re

out_dir = os.path.expanduser("~/wechat_articles")
existing = [f for f in os.listdir(out_dir) if f.startswith('article_')]
nums = []
for f in existing:
    m = re.match(r'article_(\d+)_', f)
    if m:
        nums.append(int(m.group(1)))
next_num = max(nums) + 1 if nums else 1
prefix = f"article_{next_num:03d}_wechat_{article_id}"
# 然后用 prefix 生成 4 个文件名
```

**安全的 slug 生成（中文标题场景）：**
```python
import re

def slugify(t):
    # 移除所有非字母数字空白字符（包括中文）
    t = re.sub(r'[^\x00-\x7F]', '', t)  # 先移除所有非 ASCII（中文等）
    t = re.sub(r'[^\w\s]', '', t)       # 再移除非字母数字下划线空白
    t = re.sub(r'\s+', '_', t.strip()).lower()
    return t[:30] or "article"           # 保底值防止空串

# 示例: "收费NAS音乐软件做不到的事..." → "nas_"
# 中文被完全过滤，可能过短 — 需结合手动指定英文主题
```

**当 slug 含中文或过滤后过短时的处理：**
- 方案 A: 用 `pypinyin` 库转拼音（需安装）
- 方案 B: 手动指定英文主题词（如 `audiomuse_docker_nas`）✓ 推荐
- 方案 C: 用文章核心关键词的英文翻译

**推荐方案 B** — 在提取阶段人工判断主题，比自动翻译更准确。

**错误命名后的修正：**
若已用中文或错误格式命名，立即重命名：
```bash
cd ~/wiki/sources
old="article_011_收费nas音乐软件做不到的事这个开源_docker_做到了极_5e_D4R_sjzfpNgC6h2hpEg"
new="article_011_audiomuse_docker_nas_5e_D4R_sjzfpNgC6h2hpEg"
mv "${old}.html" "${new}.html"
mv "${old}.txt"  "${new}.txt"
mv "${old}_report.md" "${new}_report.md"
```

### 从 GitHub 安装 Skills 前必须安全审计

用户会要求从 GitHub 仓库安装 skills 前先检测是否安全。不能盲目下载安装。

**审计步骤：**
1. 通过 GitHub API 查看仓库内容结构
2. 检查 scripts/、hooks/ 目录，确认无网络请求、无敏感操作（rm -rf、外发信息等）
3. 检查 package.json、启动脚本等，确认无恶意代码
4. 只提取纯 Markdown 方法论部分，剥离不兼容的插件代码（.claude-plugin、.codex-plugin 等）
5. 无法审计或存疑的仓库，明确告知用户并跳过

**什么是安全的：**
- 纯 Markdown 文件（SKILL.md、README.md、CLAUDE.md）
- 本地文件读取（cat、fs.readFile），无网络请求
- 版本管理脚本（bump-version.sh、sync-to-fork.sh），仅操作本地文件和 git

**什么是危险的（跳过）：**
- 含有网络请求的代码（fetch、curl、axios）
- 含有敏感操作（删除文件、修改系统配置）
- 含有加密/混淆代码
- 无法审查的二进制文件

### 临时文件名错误

使用 URL 路径 ID（如 `XBhqZWSdkLgJu0rPTzw3xw`）或中文标题作为文件名，打破了已有的 `article_001`、`article_002` 序列命名体系。用户回复：**“题目还没修改好，怎么做事不做好？”**

**解决方案：**
1. 保存前先扫描 `~/wechat_articles/article_*` 或 `~/wiki/sources/article_*`，找出最大序号
2. 新文件必须使用 `article_<NNN>_<slug>` 格式
3. **slug 生成必须过滤中文字符** — 使用 `re.sub(r'[^\w\s]', '', title)` 或拼音转换
4. 如果已经错误命名，立即 `mv` 重命名并更新 analysis.json 内的 `files` 字段
5. **不要等用户提醒才修**

**自动检测序列号的代码（Python）：**
```python
import os, re

out_dir = os.path.expanduser("~/wechat_articles")
existing = [f for f in os.listdir(out_dir) if f.startswith('article_')]
nums = []
for f in existing:
    m = re.match(r'article_(\d+)_', f)
    if m:
        nums.append(int(m.group(1)))
next_num = max(nums) + 1 if nums else 1
prefix = f"article_{next_num:03d}_wechat_{article_id}"
# 然后用 prefix 生成 4 个文件名
```

**安全的 slug 生成（中文标题场景）：**
```python
import re

def slugify(t):
    # 移除所有非字母数字空白字符（包括中文）
    t = re.sub(r'[^\x00-\x7F]', '', t)  # 先移除所有非 ASCII（中文等）
    t = re.sub(r'[^\w\s]', '', t)       # 再移除非字母数字下划线空白
    t = re.sub(r'\s+', '_', t.strip()).lower()
    return t[:30] or "article"           # 保底值防止空串

# 示例: "收费NAS音乐软件做不到的事..." → "nas_"
# 中文被完全过滤，可能过短 — 需结合手动指定英文主题
```

**当 slug 含中文或过滤后过短时的处理：**
- 方案 A: 用 `pypinyin` 库转拼音（需安装）
- 方案 B: 手动指定英文主题词（如 `audiomuse_docker_nas`）✓ 推荐
- 方案 C: 用文章核心关键词的英文翻译

**推荐方案 B** — 在提取阶段人工判断主题，比自动翻译更准确。

**错误命名后的修正：**
若已用中文或错误格式命名，立即重命名：
```bash
cd ~/wiki/sources
old="article_011_收费nas音乐软件做不到的事这个开源_docker_做到了极_5e_D4R_sjzfpNgC6h2hpEg"
new="article_011_audiomuse_docker_nas_5e_D4R_sjzfpNgC6h2hpEg"
mv "${old}.html" "${new}.html"
mv "${old}.txt"  "${new}.txt"
mv "${old}_report.md" "${new}_report.md"
```

### SPA 页面 curl 抓取仅获得骨架

Modal Docs 等 SPA 页面使用 Svelte/Vite 渲染，curl 抓取只得到 32KB 空骨架 HTML，正文内容由 JavaScript 动态渲染。使用 `browser_navigate` 加载后，通过 `browser_console` 执行 `document.body.innerText` 获取完整渲染文本。

**解决方案：**
1. 识别 SPA 信号：HTML 中大量 `<script modulepreload>`、`<body>` 内无可读内容
2. 切换到 `browser_navigate` 加载页面
3. 用 `browser_console` 执行 `document.body.innerText` 获取渲染后内容
4. 将返回的 innerText 作为正文处理

详见 `references/spa-extraction.md`。

### 单行 HTML 导致行号定位失效

微信文章有时返回的是一行超长 HTML（70KB+）。`grep -n 'js_content'` 能找到行号，但直接按行号读取并 `split('\n')` 后处理会失败——整个内容在同一行，没有换行符可以断行。

**解决方案：** div 平衡算法直接在原始字符串上操作，不依赖换行符。`html.find('id="js_content"')` 找到索引后，从该索引开始平衡 `<div>` / `</div>` 数量即可。

### 循环错误未立即修正

见 `scripts/fetch_and_archive.py`

### execute_code 变量作用域（重要）

`execute_code` 工具每次执行是**独立沙箱**，变量不跨调用保留。常见错误：

```python
# 第一次调用
content_html = raw[start:pos]
clean_text = '\n'.join(lines)
# save... 但 clean_text 未返回

# 第二次调用 — clean_text 未定义！
for ext, content in [
    ('.html', raw),
    ('.txt', clean_text),  # ❌ NameError: clean_text not defined
]:
```

**修复：** 所有提取逻辑写在一个脚本里，不拆分调用。用 `terminal` + heredoc（`python3.11 << 'PYEOF'`）代替多次 `execute_code`。

### f-string 包含反斜杠

Python 3.12+ 禁止 f-string 表达式内使用反斜杠：

```python
# ❌ SyntaxError
report = f"""...{len(re.findall(r'<img...', content_html))}"""

# ✅ 正确：先提取变量，再用 f-string
imgs = len(re.findall(r'<img...', content_html))
report = f"""...{imgs}"""
```

## Anti-Bot Extraction Reference (absorbed from web-scraping)

This section captures the narrow-but-critical anti-bot and WeChat-specific extraction knowledge.

### curl with User-Agent spoofing

Many platforms (especially WeChat) block headless browsers but accept requests from mobile app user agents.

```bash
# WeChat articles: use the MicroMessenger mobile UA
curl -s -L -A "Mozilla/5.0 (Linux; Android 10; SM-G960U) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36 MicroMessenger/8.0.0" "URL"
```

Save to file first, then inspect:
```bash
curl -s -L -A "..." "URL" -o /tmp/page.html && wc -c /tmp/page.html
```

### Pitfalls

**Browser automation blocked:** `browser_navigate` often triggers WeChat's "environment abnormal" CAPTCHA. Do not rely on it for WeChat articles.

**Single-line HTML payloads:** WeChat articles may place the entire article content (`id="js_content"`) on a **single line** exceeding 60KB. Standard multi-line `sed`/`grep` extraction fails.

**Workaround**: Target the specific line directly:
```bash
grep -n 'id="js_content"' /tmp/page.html
sed -n '3423p' /tmp/page.html > /tmp/content.txt
```

**Python timeouts on large files:** Parsing large HTML with Python via `terminal` often exceeds timeout limits. Use `execute_code` instead for reliable processing.

### Verification

After curl, confirm success by checking:
- HTTP exit code 0
- File size > 0
- Presence of `js_content`, `msg_title`, or expected content markers

```bash
grep -o 'var msg_title = .*' /tmp/page.html | head -1
```

### 执行环境差异（execute_code vs terminal）

`execute_code` 使用 Python 3.13 沙箱，**f-string 表达式内不能包含反斜杠转义**，这会导致语法错误：

```python
# 沙箱中报错: f-string expression part cannot include a backslash
report = f"""...{var_with\n_newline}..."""

# 正确做法：用 chr(10) 或预定义变量
nl = '\n'
report = f"""...{var}{nl}..."""
```

terminal 工具（`python3.11 << 'PYEOF'`）无此限制，复杂字符串构造可回退到 terminal。

### GitHub 仓库抓取（2 文件，非 4 文件）

GitHub 仓库的结构与微信文章不同，**只保存 2 个文件，不保存 4 个**：

```
~/wiki/sources/
  └── article_<NNN>_github_<repo>.html   # 仓库主页 HTML（含文件列表）
  └── article_<NNN>_github_<repo>.txt    # README.md 内容
```

**id 格式：** `github_<repo>`（如 `github_colbymchenry_codegraph`）

**抓取流程：**
```bash
# 1. 仓库主页
curl -sL -A "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 ..." \
  "https://github.com/<owner>/<repo>" -o /tmp/repo.html

# 2. API 获取元数据（stars, language, license, description）
curl -sL "https://api.github.com/repos/<owner>/<repo>" -o /tmp/repo_api.json

# 3. README.md
curl -sL "https://raw.githubusercontent.com/<owner>/<repo>/main/README.md" -o /tmp/readme.md
# 备选：/main → /master
```

**元数据提取：**
```python
import json
d = json.load(open('/tmp/repo_api.json'))
stars = d['stargazers_count']
lang = d['language']
desc = d['description']
license = d['license']['name'] if d.get('license') else 'none'
```

**命名流程：**
```python
# 扫描现有序号
existing = [f for f in os.listdir(base) if f.startswith('article_')]
nums = [int(re.match(r'article_(\d+)_', f).group(1)) for f in existing if re.match(r'article_(\d+)_', f)]
next_num = max(nums) + 1 if nums else 1
seq = f"{next_num:03d}"
article_id = f"github_{owner}_{repo}"  # e.g. "github_colbymchenry_codegraph"
prefix = f"article_{seq}_{article_id}"
```

**知识沉淀：** 提取架构设计、核心特性、性能数据到 `~/wiki/concepts/<repo>.md`。

## 参考文档
- `references/opencode-systemd-service.md` — OpenCode Web 开机自启 systemd service 配置（含密码设置、故障排除）
- `references/wechat-extraction.md` — 微信文章专用提取模式、元数据字段、图片懒加载处理
- `references/generic-extraction.md` — GitHub 仓库、技术文档等通用网页的提取策略和正则示例
- `references/spa-extraction.md` — SPA 单页应用（Svelte/React/Vue/Next.js）的浏览器提取方法
- `references/docker-registry-mirrors.md` — Docker 镜像拉取失败诊断与加速方案
- `wechat-mp-publishing` skill — 抓取后的内容如需发布到微信公众号

## Never 规则（违反即失败条件）

> 每条 Never 规则背后是一个真实踩坑。错误发生后立即补规则，不要等下次重蹈。

### 微信文章抓取
- **Never 用非 MicroMessenger UA 抓取微信文章** → 反爬触发"环境异常"，返回不完整内容  
  - 正确：`curl -A "Mozilla/5.0 ... MicroMessenger/8.0.0" "URL"`  
  - 错误：默认 UA 或 Chrome UA

### 知识沉淀顺序
- **Never 先删文件再提取知识** → 文件删除后内容丢失，不可逆  
  - 正确：抓取 → 存文件 → **知识提取** → 旧文件清理
- **Never 只存文件不提取知识点** → session 结束后正文内容丢失，等于没做抓取

### 文件命名
- **Never 在文件名中使用中文字符** → 违反命名规范  
  - 正确：`article_192_claude_code_best_pra_SS8MYHKC4ISpkclL2PxCkg.txt`  
  - 错误：中文标题作为文件名主体

### 提取逻辑
- **Never 在 execute_code 沙箱中使用 f-string 包含反斜杠** → SyntaxError  
  - 正确：先提取变量再引用，或用 `chr(10)` 代替 `\n`
- **Never 跨 execute_code 调用拆分提取逻辑** → 变量不跨调用保留，第二次必然 NameError  
  - 正确：所有逻辑写在一个脚本里
- **Never 导入 bs4/BeautifulSoup** → 不保证已安装，只用正则

### GitHub Skills 安装
- **Never 安装未通过安全审计的 GitHub skill** → 可能有恶意代码  
  - 必须检查 scripts/ 目录网络请求、敏感操作  
  - 只提取纯 Markdown 方法论，跳过所有插件代码

### GitHub 仓库抓取数量
- **Never 为 GitHub 仓库保存 4 个文件** → 只保存 2 个（.html + .txt）

## Related Skills

- `wechat-mp-publishing` — 将抓取内容发布到微信公众号。该技能包含 HTML 预处理管道、高质量文章结构模板参考（`references/quality-article-structure.md`）以及发布工作流。
