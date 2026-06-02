---
name: wechat-archive
description: "微信文章存档：抓取、折叠/付费检测、存档报告、选题池更新。触发（满足任一）：用户转发微信文章链接；用户提供 mp.weixin.qq.com URL；用户说'存档这个'/'抓'/'存一下'。不适用于：非微信文章（知乎/微博/论坛 → 用 web-content-archiver）；长音频/视频内容抓取；需要微信登录态的私密群文章；公众号运营/发布类任务（→ 用 wechat-mp-publishing）。排除场景：同一账号重复文章（已存档过的，跳过或提示）；安全验证页（large HTML + 大量图片 + 无 js_content → 手动复制）。注意：wappoc_appmsgcaptcha 验证页本身嵌入完整文章内容，应切换 page.content() 提取 js_content，不要直接跳过。"
version: 1.0.0
author: Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [wechat, archiving, content-extraction, paywall, truncation]
    triggers:
      - "微信文章链接"
      - "转发文章"
      - "存档这个"
      - "抓"
---

# WeChat Article Archiver

微信文章存档脚本，自动检测折叠/付费截断。

## ⚠️ MANDATORY FIRST STEP — 收到微信文章链接时

**必须立即加载相关 skill，不允许跳过：**

```
skill_view("wechat-archive")           # 本 skill，首先加载
skill_view("camoufox-wechat-bypass")  # 遇到验证页时同时加载
```

### ⚠️ 判断先于分析原则（htten 强偏好）

**结论必须先给，不允许先分析后结论。**

- ❌ 错误模式：先列"方案一/方案二/方案三"让用户选，最后才说"我推荐方案二"
- ✅ 正确模式：直接说"我推荐方案二，原因是X和Y"，然后再展开分析
- **触发场景**：存档完成后分析文章价值、评估是否入选题池、对比多个选项时
- **htten 原话**："你要完善啊"（在发现我先给选项再给结论后）
- 本规则优先级高于 skill 内的其他任何"先分析后结论"的流程

**绝对禁止的行为（逐一验证，会话结束时自检）：**
- ❌ 用 `browser_navigate` 直接导航微信文章 URL → 触发 `wappoc_appmsgcaptcha` 验证
- ❌ 用 `curl` 直接抓 → 拿到截断内容（正文仅引言）
- ❌ 用 `execute_code` 裸调 `page.goto(url)` → 缺少 cookie 仍被截断
- ❌ 只加载 `web-content-archiver` 而不加载 `wechat-archive` → 缺少 camoufox fallback

**正确流程：** 用 `fetch_and_archive.py`，它内置完整 fallback 链。
```bash
/usr/bin/python3.13 ~/.hermes/skills/productivity/web-content-archiver/scripts/fetch_and_archive.py \
  "<完整URL>" --output-dir ~/wiki/sources --article-id article_XXX
```

## 核心脚本

**当前实际存档命令：**
```bash
/usr/bin/python3.13 ~/.hermes/skills/productivity/web-content-archiver/scripts/fetch_and_archive.py "<url>" \
  --output-dir ~/wiki/sources --article-id article_XXX
```
详情见 `references/current-archive-workflow.md`

## 核心工作流

**当前存档命令（2026-05-26 起生效）：**
```bash
/usr/bin/python3.13 ~/.hermes/skills/productivity/web-content-archiver/scripts/fetch_and_archive.py "<url>" \
  --output-dir ~/wiki/sources --article-id article_XXX
```
详情见 `references/current-archive-workflow.md`

### 历史 Bug 记录（已归档）

Bug 1-9（2026-05-22 到 2026-05-25 修复）已移至 `references/bug-log-archived.md`。
判断标准：修复时间超过 3 个月，且无复发风险。
如需查看历史排查思路，读 `references/bug-log-archived.md`。

### 图片本地化（离线阅读）

存档**自动**包含两个 HTML 版本：
- `.raw.html` — 原始 HTML，图片保持 CDN 外链（需联网）
- `.localized.html` — CDN 图片下载到 `images_{article_id}/` 子目录，src 替换为本地路径，**离线可读**

下载并发数 6，避免微信 CDN 请求限流。失败重试 1 次，最终失败数记入报告 `img_failed` 字段。

### Bug 10（2026-05-26 ✅ 已修复）："环境异常"验证码拦截（Subtype A — 可绕过）

**Subtype A（canvas fingerprint）**：微信设备指纹检测（canvas hash、WebGL vendor、navigator properties），camoufox 的 C++ 引擎级指纹伪造能绕过。

**Subtype B（2026-05-28 新发现 ❌ 不可绕过）**：返回 `mmbizwap:secitptpage/verify.html`，内容为：
- "环境异常，当前环境异常，完成验证后即可继续访问"
- 一个 `去验证` 按钮（class `weui-btn weui-btn_primary`）
- 不需要 canvas 指纹，是**账号级人机验证**，必须人工在真实微信客户端内完成验证
- curl / camoufox 均返回此页面，无法绕过

**区分方式**：
- Subtype A：页面有 JS canvas 挑战或滑动验证
- Subtype B：页面只有"去验证"按钮，无 JS 挑战，微信安全中心触发

**解决方案**：Subtype A → camoufox；Subtype B → **CloakBrowser 可能有更深补丁可绕过**（58个C++补丁，含 automation 信号、CDP input behavior），待实测。仍失败则告知用户手动在微信客户端复制正文，不重试。

### Bug 13（2026-05-30 新增 + 修复）：wappoc_appmsgcaptcha 账号级验证 + fetch_and_archive.py shlex.quote bug
### Bug 13（2026-05-30 新增 + 修复）：wappoc_appmsgcaptcha 账号级验证 + fetch_and_archive.py shlex.quote bug
详情见 `references/fetch-and-archive-bug-2026-05-30.md`。

### Bug 11（2026-05-26 ✅ 已修复）：camoufox 跨 venv 导入问题

**症状**：`from camoufox import AsyncCamoufox` 在 hermes venv（`.venv/bin/python3` = Python 3.11）中报 `ModuleNotFoundError`，但 `pip show camoufox` 显示已安装。

**根因**：camoufox 安装在系统 Python 3.13 site-packages（`/usr/bin/python3.13`），不在 hermes venv 的 Python 3.11 路径下。`pip show` 显示的是系统 Python 3.13 的包位置。

**解决**：使用系统 Python 3.13 调用脚本：
```bash
/usr/bin/python3.13 ~/.hermes/skills/productivity/web-content-archiver/scripts/fetch_and_archive.py "<url>" \
  --output-dir ~/wiki/sources --article-id article_XXX
```

**验证**：
```bash
/usr/bin/python3.13 -c "from camoufox import AsyncCamoufox; print('ok')"
```

### Bug 12（2026-05-27 ✅ 已修复）："未知错误"页面 — curl UA 被拒

新增（2026-06-01）：article_247 存档时，browser-use 第一优先级超时（CDP 端口连接拒绝，30s 超时），自动 fallback 到 camoufox 成功。说明 browser-use 在当前环境中不稳定（CDP 端口冲突或超时），camoufox 仍是最可靠的 fallback。

**Fallback 优先级（2026-06-01 确认）：**
1. browser-use（不稳定，本次超时）
2. camoufox（最可靠，稳定成功）
3. curl + MicroMessenger UA（最后兜底）

---

## 存档文件命名规范（必须遵守）

- 微信文章存档：使用 `article_{NNN}_{topic}_{id}` 格式，zero-padded 序号，无中文
- 文件名模板：`article_XXX_account_topic_raw.html`（raw）、`_clean.txt`（纯文本）、`.html`（styled）、`_analysis.json`（分析）、`_report.md`（报告）
- 不合格示例：`mp.weixin.qq.com_s_XXXXXXXXX_raw.html`（原始抓取文件名）→ 必须重命名为规范名
- 手动 rename 脚本：
```python
import os
src = '/home/htten/wiki/sources'
old_prefix = f'{src}/mp.weixin.qq.com_s_XXXXXXXXX'
new_prefix = f'{src}/article_XXX_topic_account'
for f in os.listdir(src):
    if f.startswith(old_prefix.replace(src+'/','')):
        suffix = f[len('mp.weixin.qq.com_s_XXXXXXXXX'):]
        os.rename(f'{src}/{f}', f'{src}/article_XXX_topic_account{suffix}')
```

**git commit 规范**：存档完成后 `git add sources/article_XXX*` + `git commit -m "archive: article_XXX title"`

**触发场景**：部分微信文章返回 HTTP 200 但内容是"未知错误，请稍后再试"错误页（非 WAP，非 paywall），curl UA 被微信设备指纹检测拦截。

**根因**：微信对非微信客户端请求返回通用错误页，与"环境异常"不同——内容存在，只是 curl UA 被拒。

**解决方案**：curl 失败后自动 fallback 调 camoufox（反指纹浏览器），能成功抓取。

**验证（2026-05-27）**：
- curl → `未知错误` 页面
- camoufox → ✅ 完整，3,238字，12张图片
- 文章：`article_211`（我给AI装了80多个Skill最后真正常用的是这一个）

**Fallback 逻辑**：
```
fetch_with_curl() → 检查 js_content 存在
  → 存在 → 返回结果
  → 不存在 → fetch_with_camoufox() → 返回结果（via_camoufox=True 标记）
```

**camoufox fallback 限制**：返回 inner_text body，无 HTML 结构，无法提取标题/日期元数据（`title=（需补充标题）`，`date=未知`），图片本地化跳过。

**CloakBrowser Docker（2026-05-30 落地）：**
- 问题：直接 `pip install` + 运行，Chromium 二进制从 GitHub Releases 下载超时
- 解法：Docker 镜像 `cloakhq/cloakbrowser` 已 pull，可在 Docker 内运行 stealth Chromium
- 集成方式：在 `fetch_and_archive.py` 中添加 `_fetch_page_cloakbrowser_docker()`，接在 camoufox fallback 之后作为二级备选
- 实测 article_239：2,464 字（vs camoufox 2,398 字），微信对两者均返回 WAP 视图，字数几乎一致

**Fallback 优先级（2026-05-31 更新，2026-06-01 调整）：**
1. browser-use（真实 Chromium，设备指纹 + JS 渲染一步到位）
2. camoufox（C++ 指纹引擎，快速启动）
3. CloakBrowser Docker（stealth Chromium，隔离环境）
4. curl + MicroMessenger UA（最后兜底，Header 层检测覆盖，速度最快）

**说明**：原优先级以 curl 开头，但 curl 仅覆盖 HTTP Header 层，无法绕过设备指纹拦截。调整后 browser-use 作为第一优先级，确保最高成功率。curl 保留为最后兜底。

**触发场景**：用户发来微信文章链接，直接用 `curl -sL` 抓取，返回 18KB 拦截页（`secitptpage/verify.html`）。

**根因**：微信设备指纹检测（canvas hash、WebGL vendor、navigator properties）会拦截非微信客户端请求，包括裸 curl。`wappoc_appmsgcaptcha` 验证页是**账号级人机验证**，必须人工在真实微信客户端内完成验证或通过 camoufox 反指纹浏览器绕过。

**错误行为**：
1. 直接 `curl URL` → 收到 18KB 验证页
2. 用 `browser_navigate` 直接导航 → 同样触发 captcha
3. 没有意识到需要调用 camoufox fallback

**正确工作流**：
```bash
# 正确做法：始终用 fetch_and_archive.py，它内置了 curl + camoufox fallback
/usr/bin/python3.13 ~/.hermes/skills/productivity/web-content-archiver/scripts/fetch_and_archive.py \
  "<url>" --output-dir ~/wiki/sources --article-id article_XXX
```

**为什么 skill 不能绕过**：skill 已经内置了完整工作流（curl → js_content 检查 → camoufox fallback），但我直接用 curl 命令行绕过了 skill，等于白放弃了已经调试好的 fallback 逻辑。

**验证结果**：
- `curl` → 环境异常（18KB captcha）
- `fetch_and_archive.py`（camoufox fallback）→ ✅ 完整抓取（6,515字 / 1,532字）

**已确认的 captcha 类型**：
- `wappoc_appmsgcaptcha?poc_token=` — 账号级验证，camoufox 可绕过
- `secitptpage/verify.html`（"环境异常"）— 设备指纹检测，部分情况 camoufox 可绕过，部分需人工验证

**验证前置原则（2026-06-01）**：
- 推荐任何外部服务/API/方案前，必须先 curl 验证可达性，HTTP:000 = 网络不通，解法作废
- 微信文章验证码：Jina AI 在当前网络环境不可达（HTTP:000），无替代路径

**wappoc_appmsgcaptcha 状态（2026-06-01 修正）**：`wappoc_appmsgcaptcha?poc_token=` → camoufox 可绕过（实测 article_245：17KB 完整抓取）。之前标注"手动复制"是错的。

### Never 规则（2026-05-29 新增强化）

- **Never 用裸 curl 或 browser_navigate 直接抓微信文章** → 触发"环境异常"验证页
  - 本 session 实测：裸 curl → "环境异常"（18KB）；camoufox → ✅ 成功（3.7MB 完整正文）
  - 正确：调 camoufox 反指纹浏览器（`/usr/bin/python3.13` + `AsyncCamoufox`，不在 hermes venv Python 3.11 路径下）
- **Never 在 inner_text() 返回验证提示文案时就判定抓取失败** → 验证页 HTML 本身嵌入完整 js_content，切到 page.content() 提取
  - 错误判断：inner_text 返回"环境异常，请完成验证" → 停止 → 失败
  - 正确判断：inner_text 返回验证提示 → 立即切换 page.content() → 从原始 HTML 提取 js_content → 完整则存档

## 核心抓取代码（已验证 2026-05-26）

**触发场景**：`fetch_and_archive.py` 接受的是**完整 URL**，不是 bare article ID。
- ❌ 错误：`fetch_and_archive.py "VYOE77q6LVRCicob4Ssa3Q"` → `CalledProcessError: Command '['curl', ...]' returned non-zero exit status 6`（curl 把 article ID 当 URL，发出 DNS 查询失败）
- ✅ 正确：`fetch_and_archive.py "https://mp.weixin.qq.com/s/VYOE77q6LVRCicob4Ssa3Q"` → 正常抓取

**根因**：`subprocess.run(['curl', '-s', '-L', ..., url])` 其中 `url` 直接作为命令行参数，如果只是 `VYOE77q6LVRCicob4Ssa3Q`（无协议无域名），curl 认为是非法 hostname，exit status 6。

**规则**：调用 `fetch_and_archive.py` 时，URL 必须以 `https://mp.weixin.qq.com/s/` 开头，不能只传 article ID。

## 存档工作流（微信文章）

**触发条件**：用户发来微信文章链接（`mp.weixin.qq.com/s/...`）

**Step 0 — 先加载 wechat-archive skill（不许跳过）：** 收到微信文章链接时，**立即**加载 `wechat-archive` skill 和 `camoufox-wechat-bypass` skill，再执行任何操作。不允许：直接用 curl / browser_navigate / execute_code 先试。

**Step 1 — 抓取顺序**：
```bash
# 1. 首选：fetch_and_archive.py（内置 curl + camoufox fallback）
/usr/bin/python3.13 ~/.hermes/skills/productivity/web-content-archiver/scripts/fetch_and_archive.py \
  "<完整URL>" --output-dir ~/wiki/sources --article-id article_XXX

# 2. 备选：直接调 AsyncCamoufox（当 fetch_and_archive.py 失败且原文中无 js_content）
# 用 /usr/bin/python3.13，详见 camoufox-wechat-bypass skill
```

**Step 2 — 验证内容完整性**：读取 `.txt` 文件，检查前 50 行是否完整、末尾是否有收尾（"写在最后"/"GitHub:"等），无收尾=正文截断，需重抓。

**Step 3 — 检测验证页类型**：
| 响应特征 | 类型 | 处理 |
|---------|------|------|
| 18KB 左右，`secitptpage/verify.html` | 设备指纹检测 | camoufox 可绕过 |
| 18KB 左右，`wappoc_appmsgcaptcha?poc_token=` | 账号级人机验证 | camoufox 可绕过 |
| `未知错误，请稍后再试` | UA 被拒 | camoufox 可绕过 |

**验证页抓取关键（2026-06-01 补全）**：
遇到验证页时，**不要**直接判定失败。验证页 HTML 本身嵌入了完整文章内容，切换到 `page.content()` 拿原始 HTML 即可提取正文。`inner_text()` 在验证页返回的是提示文案，不是文章。

```python
# 错误：inner_text 在验证页返回提示文案，不是文章正文
content = await page.inner_text('body')  # → "环境异常，请完成验证"

# 正确：page.content() 拿到原始 HTML，其中嵌入了完整 js_content
html = await page.content()
# → <div id="js_content">...完整文章HTML...</div>
```

**判断逻辑**：
```
page.goto(url)
→ wait_for_load_state('networkidle')
→ page.inner_text('body')
  → 包含"验证"/"环境异常"等关键词
    → 不要停！立即切换 page.content()
    → 从原始 HTML 中提取 id="js_content" 的内容
    → 完整则存档，缺失则告知手动复制
```

**Step 4 — 存档**：原始 HTML + 纯文本 + styled HTML + 存档报告，4 个文件缺一不可。

**Step 4.5 — 自检（强制）**：跑 `check_archive_completeness.py` 确认未停在验证页：

**输入形式（两种都支持，2026-06-01 修复后）**：
- 短形式：`article_254`（推荐，简洁）
- 长形式：`article_254_topic_account`（含 topic 和 URL 短 ID）

```bash
# 推荐用短形式（避免和路径中的下划线产生歧义）
python3 ~/.hermes/skills/knowledge-management/wechat-archive/scripts/check_archive_completeness.py article_NNN
```

- ✅ PASS → 继续 Step 5
- ❌ FAIL → 根据脚本输出修复（通常是 L2 fallback 漏跑：raw.html 有 js_content 但 clean.txt 是验证页文案）

**坑点（2026-06-01 教训）**：如果传长形式 `article_254_topic_account`，脚本会用 `{article_id}_*` glob 匹配，要求下一个字符是 `_`。但 styled.html 文件是 `article_254_topic_account.html`（无下划线在 .html 前），会假报"缺 styled.html"。已 patch 脚本，glob 改为 `{article_id}*` + 边界过滤（next char 必须是 `_` 或 `.`），两种形式都正确。但**推荐用短形式**，避免误读。

**触发**：Step 4 完成后、Step 5 之前，**必跑**。agent 报告"抓取失败"前**必跑**。

**Step 5 — 立即评估**：读 `.txt` → 判断价值 → 决定是否入选题池。

## GitHub 项目类文章工作流

## 核心抓取代码（已验证 2026-05-26）

```python
# /usr/bin/python3 — 系统 Python 3.13，不是 hermes venv
from camoufox import AsyncCamoufox, DefaultAddons
import asyncio

async def fetch_wechat(url: str) -> tuple[str, str]:
    """返回 (title, content)
    
    关键参数:
    - networkidle: 必须用 networkidle 而非 domcontentloaded，确保懒加载资源（图片/JS）全部就位后提取正文
    - viewport 390x844: 匹配移动端视口，正文提取更完整
    """
    cf = AsyncCamoufox(headless=True, exclude_addons=list(DefaultAddons), os="linux")
    await cf.start()
    page = await cf.browser.new_page()
    await page.set_viewport_size({"width": 390, "height": 844})
    resp = await page.goto(url)
    # 必须等 networkidle，否则正文可能截断（部分 JS 懒加载未执行）
    await page.wait_for_load_state('networkidle', timeout=20000)
    title = await page.title()
    content = await page.inner_text('body')
    await cf.browser.close()
    return title, content

title, content = asyncio.run(fetch_wechat(
    "https://mp.weixin.qq.com/s/eJ6gzVAO-4lAilAQd-SIuw"
))
print(len(content))  # 20328
```

**关键点：**
- `os="linux"` — 诚实匹配运行环境（不推荐硬伪装 Win32/macOS）
- `exclude_addons=list(DefaultAddons)` — 绕过 manifest.json 错误（无头环境必需）
- `locale="zh-CN"` 只影响 Intl API，不改变 `navigator.language`（camoufox 默认 Firefox language 是 `en-US`，对微信中文正文抓取无影响）
- 微信"环境异常"验证是设备指纹检测，camoufox 的 C++ 引擎级指纹伪造能绕过
- 普通 curl/browser 无法处理，因为没有配套指纹环境

指纹实测数据见：`references/camoufox-fingerprint-data.md`
**验证**：文章 184（`eJ6gzVAO-4lAilAQd-SIuw`）用此方法成功抓取 20,328 字完整正文，绕过"环境异常"验证。

## 输出
- `.raw.html` — 原始 HTML（CDN 图片外链）
- `.localized.html` — 本地化 HTML（图片已下载，离线可读）
- `images_{article_id}/` — 下载的图片文件
- `.txt` — 纯文本正文
- `_report.md` — 分析报告（含折叠检测、图片下载结果）

## 自动检测逻辑

完整判断规则：

| 情况 | 条件 | 标识 | 操作 |
|------|------|------|------|
| 完整文章 | `js_content` 存在且 `cn_chars >= 1500` | ✅ 完整 | 正常存档 |
| WAP 视图 | `js_content` 不存在 | ⚠️ blocked_js_content | 告知用户手动复制 |
| 付费折叠 | `cn_chars < 1500` 含"阅读原文"按钮 | ⚠️ collapsed | 告知用户手动复制 |
| 服务端主动截断 | `js_content` 存在但 `cn_chars < 1500`，HTML 大 (3MB+)，无按钮，有 mmbiz 图 | ⚠️ server_truncated | 告知用户手动复制 |
| 文章过短 | 总字数 < 3000 且不属于上述三种截断 | ⚠️ short | 评估公众号价值后存档 |

## 存档后操作

1. 查看 `_report.md` 的评分和公众号价值评估
2. **自动更新选题池**：评分 ≥ ★★★★ → 立即追加到 `wiki/drafts/mp-drafts.md`（无需询问）；★★★☆☆ 存档但不入选题池，除非用户明确说"要"
3. 需手动复制的文章 → 告知用户手动复制全文
4. **高价值文章主动推荐**：如果文章揭示了可落地的工具或方法，主动推荐"这篇文章的XXX可以关注"，不等用户要求

### 软广判断标准（2026-05-24 修正）

**三元判断法：软广动机 × 工具真实性 × 内容一手洞察**

| 情况 | 软广动机 | 工具真实 | 有一手洞察 | 结果 |
|------|---------|---------|-----------|------|
| 纯软广 | ✅ 有 | ❌ 或虚构 | ❌ 无 | 只存档不入选 |
| 软广+工具真实 | ✅ 有 | ✅ 真实 | ❌ 无 | 只存档不入选 |
| 软广+工具真实+有一手洞察 | ✅ 有 | ✅ 真实 | ✅ 有 | **可入选选题池** |
| 真实工具推荐 | ❌ 无 | ✅ 真实 | ✅ 有 | 正常入选 |

**判断触发信号（软广动机）：**
- 文章标题/开头暗示"留言送资料/工具"
- 大量引用其他公众号/课程/社群内容而非一手实践
- 工具列表中混入了作者自己创建的 repo 但包装成第三方推荐
- 标题含"吐血整理/全网最全/赶紧收藏"等情绪化词汇

**工具真实性始终验证，不因软广判断跳过验证。**
胡编名称 + 软广动机 = 直接过滤。
软广动机 + 真实工具 + 无一手洞察 = 只存档不入选。

### 价值判断标准

- ★★★★★：独特洞察 + 可操作，优先写公众号
- ★★★★：有借鉴价值但非独家，选题池
- ★★★☆☆：有参考价值，无独特洞察，不选题池
- 通用入门/重复内容（多模型配置类）/标题党（纳瓦尔Prompt式包装）/用权威情绪包装常识 → 直接过滤，不选题池

#### ⚠️ 同主题去重预检（2026-06-02 新增，必做）

**判定价值前先 grep `wiki/concepts/` 和 `wiki/sources/` 查同主题是否已深挖**：

```bash
# 概念卡查重
ls ~/wiki/concepts/ | grep -iE "<主题关键词>"
# 存档目录查同主题
ls ~/wiki/sources/ | grep -iE "<主题关键词>" | awk -F_ '{print $1"_"$2}' | sort -u
```

**自动封顶 ★★★★ 规则**（必读，避免被推翻）：

| 同主题存在情况 | 评级封顶 | 角色定位 |
|----------------|----------|----------|
| 已深挖（概念卡 ≥150 行 **或** 一手翻译版已存） | ★★★★ | 补充维度 |
| 已浅存档（<100 行 / 仅摘要） | ★★★★~★★★★★ | 看是否补一手数据 |
| 首次出现 | 正常评级 | 可 ★★★★★ |

**封顶 ★★★★ 的破例条件**（可给 ★★★★★，三者满足其一）：
- 作者披露一手实验数据 / 真实生产事故
- 包含可复现 benchmark / 内部代号工具
- 揭示已存档版本**完全没覆盖**的新维度（且这个维度有可操作性）

**反例（article_258，2026-06-02）**：Anthropic Zero Trust 框架 = 同一份 PDF 的二手解读，article_231 已是赛博禅心翻译版。**主题匹配 htten 求职方向 ≠ 5 星理由**。正确评级 ★★★★（补充素材），不是 ★★★★★。本会话就因初判 ★★★★★ 被用户质疑，诚实复评后修正。

**Pitfall（必读）**：用户求职方向（SRE / 平台安全 / 私有化交付）相关主题**不应自动给 5 星**。主题匹配度决定"是否值得存档"，不是"几颗星"。两类判定要分开。

**存档即纠错**：若已写入 mp-drafts.md 的星级错误，按 htten 偏好"诚实盲区标注 > 100% PASS 声明"立即 patch 卡片并重 commit，不要等用户再问。

### 工具推荐类文章的额外核实

如果文章内容是"X个工具推荐"、"最值得装的Y个工具"、"工具清单"，存档后**必须**用 `verify_actionables.py` 逐一核实工具名称是否真实存在。

如果文章是**技术操作类**（含大量工具/框架名称），如网络配置、系统搭建、安全加固等，也要主动验证。**不限于"工具推荐"标签文章**。

```bash
# 用法：验证工具名称（无需 API key）
python3 ~/.hermes/scripts/verify_actionables.py Tailscale WireGuard Fail2Ban
```

- **真实工具** → 正常记录
- **胡编名称** → 在存档报告中注明"该工具在 Skills Hub / GitHub 中不存在，疑似营销文虚构"，并在回复中告知用户

### GitHub 项目类文章的 README 优先原则

**本规则优先级高于文章内容本身。**

当微信文章介绍某个 GitHub 项目（工具、框架、技能包）时，文章**只是索引**，项目才是内容源。

**核心原则（2026-05-25 确立）：**
- 微信文章 = 二手信息，有信息衰减，不值得花时间精读
- GitHub README = 一手信息，无损失，代码示例/决策树全在这里
- 写进 wiki 的是项目本身的核心知识点（代码示例、决策树），不是文章摘要

**触发条件（满足任一即触发）：**
- 文章标题含 GitHub 仓库名（如 `humanlayer/12-factor-agents`）
- 文章提到"这个项目" "那个工具"
- 文章是"XX 个工具盘点/推荐"类

**标准工作流（2026-05-25 确立）：**
```
文章存档完成
  → 读 txt 前50行，判断是否提到 GitHub 项目
  → 提到 → 立即从 GitHub API 查 README（不读中文转述）
  → 提取核心代码示例/决策树/关键洞察
  → 写 wiki/concepts/<项目名>.md（一手信息）
  → 文章内容仅作"项目背景/用途"参考
  → 存档报告注明：项目已深挖，wiki 有原文知识点
```

**⚠️ 软广+真实工具必做三事实验证（2026-06-01 新增，article_256 教训）：**

自媒体传播某厂成果时，常见三类事实失真。**发现文章提到"榜单/排行"或"性能对比"或"产品发布"时，必须**回 README 核验这三项：

| 失真类型 | 典型表现 | 核验方法 |
|---------|---------|---------|
| **榜单名写错** | "AA-Index"（虚构缩写）| README 引用的榜单/排名机构名，web 搜索原始名 |
| **对比对象替换** | "比英伟达 Megatron 快 10%" | README 性能表的基线列名（"vs Megatron-LM" 还是 "vs 昇腾原生"）|
| **时间线超前** | "已发布/已开源" | README 当前版本支持列表 + Roadmap 章节 |

**article_256 ForgeTrain 实测：**
- 文章 "AA-Index" → 实际是 **Artificial Analysis** 开放权重小模型榜（自定义缩写）
- 文章 "比英伟达 Megatron 快 10%" → 实际是 H100 MFU 44.13% vs Megatron-LM ~40%（同行对比，非国产 vs 英伟达）
- 文章 "MiniCPM5-1B 已发布" → 实际在 README **Roadmap**（v0.1.0 仅支持 MiniCPM4-0.5B/4-8B）

**为什么重要**：这些失真在微信生态极常见（自媒体写作模式：抓新闻稿 + 加情绪化标题），但不影响工具本身真实。如果不核验，会把"软广叙事"当成"技术事实"写进 wiki，污染知识库。

**核验后必做**：在 `wiki/concepts/<项目名>.md` 顶部加"核心定位"对照表（文章说法 vs README 一手），把失真透明记录。这是 wiki 用户判断"这个项目是噱头还是有真东西"的关键信号。

**⚠️ GitHub repo 核实顺序（2026-06-01 新增）：**
- **第一步**：查官方 org/repo（`Tencent/TencentDB-Agent-Memory`），不要先查第三方 fork（`CHzqb/TencentDB-Agent-Memory-hermes`）
- 第三方 fork 不等于官方实现，可能有信息损失或版本差异
- 示例：article_252 的 TencentDB-Agent-Memory 项目，`CHzqb/TencentDB-Agent-Memory-hermes` 是第三方适配版，但官方 `Tencent/TencentDB-Agent-Memory` README 已有完整的 Hermes 集成说明，应以官方为准
- **验证方法**：`gh repo view <org>/<repo>` → README 内容即为一手信息

**已验证真实工具（本次发现）：**
- article_116：Tailscale (GitHub 31,876⭐)、WireGuard (GitHub 754⭐)、Fail2Ban (GitHub 17,821⭐)、UFW (GitHub 46⭐)、Debian (GitHub 225⭐) — 全部真实

**常见虚构模式：**
1. 文章将已有工具起新名字，或把插件/脚本包装成独立工具名称
2. 用权威背书（"Naval转发"、"Anthropic官方"）包装第三方开源项目
3. 通用提示词包装成"神级武器"

本次发现：
- `article_058`：Multi-Agent Kanban、RTK-Hermes 均为虚构名称
- `article_090`："纳瓦尔转发"是营销背书，该 Prompt 本质是标准提示词工程技巧
- `article_093`："Anthropic Managed Agents"非官方产品，是第三方开源项目 `rogeriochaves/open-managed-agents`

**Info source skepticism 框架：** 工具推荐/AI趋势内容先问"谁受益"——AI公司（估值动机）、咨询公司（36亿AI咨询收入）、媒体（点击率驱动）。同一现象预期方向相反的分歧比单一预测可靠（NBER数据）。

### 文章导航字段：next_article / pre_article（2026-05-25）

微信文章 HTML 中嵌入导航信息，用于判断账号最新/最老文章。

**⚠️ 必须先解压再提取**：微信返回 brotli/gzip 压缩 body（约 687KB），解压后 3MB+。直接对原始 bytes 正则匹配会失败。

**判断格式**：检查 raw 头 2 字节 → `1f 8b` = gzip（`zlib.decompress(raw, 16+zlib.MAX_WBITS)`）→ `1f 8b` 不是 brotli，brotli 头是 `ce 1f` 或类似。本地存档文件实测是 gzip。

```python
import re, zlib

with open('article.raw.html', 'rb') as f:
    raw = f.read()

# Step 1: decompress first
try:
    html = zlib.decompress(raw, 16 + zlib.MAX_WBITS).decode('utf-8', errors='replace')
except Exception:
    html = raw.decode('utf-8', errors='replace')

# Step 2: extract navigation fields
# 实际格式（2026-06-01 实测 article_133 raw HTML）：
#   next_article_link: '',        # 旧版是 window.__article_next_link = "..."
#   next_article_title: '',
# 两个格式都可能出现，要兼容：
NAV_PATTERNS = [
    # 新版（JSON 风格，单引号）
    (r"next_article_link\s*:\s*'([^']*)'", 'next_link'),
    (r"next_article_title\s*:\s*'([^']*)'", 'next_title'),
    (r"prev_article_link\s*:\s*'([^']*)'", 'prev_link'),
    (r"prev_article_title\s*:\s*'([^']*)'", 'prev_title'),
    # 旧版（window.__ 风格，双引号）
    (r'window\.__article_next_link\s*=\s*"([^"]+)"', 'next_link'),
    (r'window\.__article_next_title\s*=\s*"([^"]+)"', 'next_title'),
    (r'window\.__article_prev_link\s*=\s*"([^"]+)"', 'prev_link'),
    (r'window\.__article_prev_title\s*=\s*"([^"]+)"', 'prev_title'),
]

def extract_nav_links(html: str) -> dict:
    out = {}
    for pat, key in NAV_PATTERNS:
        m = re.search(pat, html)
        out[key] = m.group(1) if m else None
    return out
```

**判断规则**：
- `next_article_link` 为空（`''` 或 null）→ 当前文章是账号**最新一篇**，无需再检查新文章
- `pre_article_link` 为空 → 当前文章是账号**最早一篇**

**实际格式示例（article_133 raw HTML 实测）：**
```javascript
{
  next_article_link: '',
  next_article_title: '',
  ...
}
```
两个连续单引号 `''` = 空字符串 = 当前文章是账号最新一篇。

**正确监控方法（2026-06-01 确认）**：
1. **首选**：`next_article_link` 从已有存档文章提取 — 可靠，无需网络请求
2. **备选**：搜狗微信搜索 — 对账号名**字形偏差**敏感，"进朱者赤"→"进朱者**赐**"（字形相近但不同），导致 account search 返回 0 结果

**字形偏差案例（2026-06-01）**：监控「进朱者赤」时，搜狗 account search（type=1, query=进朱者赤）返回"暂无相关官方认证订阅号"空结果页，但 article search（type=2）也返回 0 结果。实测从存档 raw HTML 提取 `__article_next_link` 为空 → 账号确无新文章。

**工作流**：存档任意一篇文章 → 检查 `next_article_link` 是否为空
- 为空 → 账号无新文章，结束
- 非空 → 继续存档下一篇文章（递归）

详见：`references/wechat-next-article-discovery.md`

## 存档后必做：质量评估

- **wechat-scrape.sh**（`~/bin/wechat-scrape.sh`）— 首选，浏览器完整 UA 请求头 + 自动解压验 content，避免设备指纹拦截
- **curl**（默认）— 仅限有完整浏览器 UA 时可靠（见 `references/wechat-scrape-headers.md`）
- **scrapling**（备用）— 仅用于 curl 失败时小概率补救。headless 浏览器对微信验证页无效，勿抱期望
- **browser 工具** — 备用，但微信会触发"环境异常"验证码，对折叠无效

## Bug 12（2026-05-27 ✅ 已修复）："未知错误"页面 — curl UA 被拒

**触发场景**：部分微信文章返回 HTTP 200 但内容是"未知错误，请稍后再试"错误页（非 WAP，非 paywall），curl UA 被微信设备指纹检测拦截。

**根因**：微信对非微信客户端请求返回通用错误页，与"环境异常"不同——内容存在，只是 curl UA 被拒。

**解决方案**：curl 失败后自动 fallback 调 camoufox（反指纹浏览器），能成功抓取。

**验证（2026-05-27）**：
- curl → `未知错误` 页面
- camoufox → ✅ 完整，3,238字，12张图片
- 文章：`article_211`（我给AI装了80多个Skill最后真正常用的是这一个）

**Fallback 逻辑**：
```
fetch_with_curl() → 检查 js_content 存在
  → 存在 → 返回结果
  → 不存在 → fetch_with_camoufox() → 返回结果（via_camoufox=True 标记）
```

**camoufox fallback 限制**：返回 inner_text body，无 HTML 结构，无法提取标题/日期元数据（`title=（需补充标题）`，`date=未知`），图片本地化跳过。

## 已知限制

**现象**：存档报告 `_report.md` 的 `images: N` 字段小于实际下载数。

| 文章 | 报告数字 | 实际文件数 | 原因 |
|------|---------|-----------|------|
| article_135 | 21 | 82 | 每个 CDN URL 同时返回原图 + 缩略图两种尺寸 |
| article_133 | 3 | 3 | 下载正常 |
| article_137 | 4 | 4 | 下载正常 |

**根因**：`save_report()` 用正则从 HTML 提取 `<img>` 标签数（`meta['images']`），未使用 `download_images()` 返回的 `img_downloaded` 字段。微信 CDN 对同一 URL 返回两种尺寸（`mmbiz.qpic.cn/mmbiz_jpg/...` 原图 + `mmbiz.qpic.cn/mmbiz_jpg/...?wx_fmt=...&size=...` 缩略图），写入磁盘时生成两个独立文件（MD5 hash 不同）。

**不影响存档质量**，只是报告数字具有误导性。`download_images()` 本身工作正常。

**修复方案**（低优先级）：在 `save_report()` 中将 `img_downloaded` / `img_failed` 字段写入报告元数据，替换 `images: {meta['images']}`。

### CDP 浏览器 paradox（重要）
真实 Edge 浏览器通过 CDP 导航微信文章 URL → 触发"环境异常"验证墙；wechat_archive.py（curl + 完整浏览器 UA）→ 成功抓取。

这不是 IP/TLS/浏览器真实性问题，而是**行为检测**：CDP 控制的请求缺少真实用户的行为特征（鼠标轨迹、键盘时序、滚动惯性），微信判断"自动化控制"而非"真实用户"。

同时说明验证在 HTTP 层独立于 JS 渲染执行——curl 成功意味着验证主要基于 UA + header，而非 JS 指纹。

详见：`references/wechat-cdp-paradox.md`

## 微信验证页类型（补充）

| 验证页 | URL 特征 | 原因 | 能否绕过 |
|--------|----------|------|----------|
| **环境异常** | `/mp/wap_index?action=…` | 设备指纹检测，headless 浏览器触发 | ❌ 无法绕过 |
| **wappoc_appmsgcaptcha** | `/mp/wappoc_appmsgcaptcha?poc_token=…` | 付费/会员内容账号级权限验证 | ❌ 无法绕过（需登录 cookie） |

两种验证都返回 HTTP 200，内容是验证码 HTML，scrapling 的 `StealthyFetcher`（solve_cloudflare=True）**只能解决 Cloudflare JS 挑战，对微信验证页无效**。

### 第三类：安全验证页（2026-05-25 新增）

**触发特征：** 文章 HTML 很大（>200KB）且含 10+ 张图片，但 `id="js_content"` 不存在，正文为空。

**根因：** 微信对特定文章 ID 强制弹出安全验证，HTTP 200 返回验证页 HTML（不是 WAP 视图，不是 paywall）。

**识别代码：**
```python
def detect_security_verification(raw_html: str) -> bool:
    """安全验证页特征：无js_content + 无<section>标签 + 大量图片（CDN预加载）"""
    has_js_content = 'id="js_content"' in raw_html
    has_sections = '<section' in raw_html
    img_count = raw_html.count('mmbiz.qpic.cn')  # 验证页通常有大量预加载CDN图片
    return (not has_js_content and not has_sections and img_count > 5)
```

**处理流程：**
```
抓取成功（large HTML + many imgs）
  → detect_security_verification(html)
  → True → 直接告知"需手动复制"，不继续解析
  → 立即终止，不浪费CDN配额下载图片
```

**已知案例：** article_142（Claude Code 源码，528KB raw HTML，16张图片已下载但正文为空，"Claude Code 源码：故意做得很保守"）。

---

### 检测优先级

```
抓取返回 → js_content存在?
  → YES → paywall_detect()
  → NO  → has_img_but_no_section?
       → YES → 安全验证页（手动复制）
       → NO  → WAP视图（手动复制）
```

## 文章系列/续作识别案例

## 微信发布（MP Publishing）

> Absorbed from `wechat-mp-publishing` (2026-05-30 consolidation).

### 核心能力

通过微信公众平台 API 发布文章到公众号。覆盖：Token 获取、图片上传、草稿创建、发布流程。支持订阅号和服务号。

### 前提条件

- 公众号（订阅号或服务号）
- AppID + AppSecret（公众平台 → 开发 → 基本配置）
- 服务器 IP 在白名单中（开发 → 基本配置 → IP白名单）

### 完整工作流

#### Step 1 — 获取 Access Token

```bash
curl -s "https://api.weixin.qq.com/cgi-bin/token?grant_type=client_credential&appid=<APPID>&secret=<APPSECRET>"
```

返回：`{"access_token": "...", "expires_in": 7200}`

**注意**：IP 白名单错误（errcode 40164）— 需将服务器 IPv4 加入白名单。

#### Step 2 — 上传封面图（必须是 thumb 类型）

```bash
curl -s -F "media=@cover.png" \
  "https://api.weixin.qq.com/cgi-bin/material/add_material?access_token=<TOKEN>&type=thumb"
```

返回：`{"media_id": "...", "url": "..."}`

**关键**：草稿必须用 `add_material?type=thumb`，`media/upload` 或 `media/uploadimg` 会返回 media_id 错误（40007）。

#### Step 3 — HTML 预处理

微信草稿 API 对 HTML 标签有严格限制：
- 允许标签：`p, br, section, h1-h6, ul, ol, li, strong, b, em, i, span, img, blockquote, pre, code, table, tr, td, th, a`
- `<div>` → `<section>`（div 不支持）
- 去除所有 `class`, `id`, `style` 属性
- 去除 `<style>` 和 `<script>` 块

**重要**：`draft/add` 可能返回 HTTP 200 但 `freepublish/submit` 会因 `<style>` 标签失败（errcode 47001）。必须在提交前清理所有 `<style>` 块。

#### Step 4 — 中文编码陷阱（Mojibake）

**症状**：草稿保存成功，但 MP 管理后台打开显示乱码 `è¿™æ˜¯...`

**根因**：`draft/add` 的 JSON `content` 字段对 UTF-8 中文处理错误。

**解决方案**：将所有非 ASCII 字符转为数字 HTML 实体（`&#<code>;`）后再嵌入 JSON。

使用辅助脚本一键完成：
```bash
python3 ~/.hermes/skills/social-media/wechat-mp-publishing/scripts/wechat_mp_fix_encoding.py \
  article.html draft.json
```

#### Step 5 — 创建草稿

```bash
curl -s -X POST \
  -H "Content-Type: application/json; charset=utf-8" \
  -d @article.json \
  "https://api.weixin.qq.com/cgi-bin/draft/add?access_token=<TOKEN>"
```

`article.json` 结构：
```json
{
  "articles": [{
    "title": "Article Title",
    "author": "Author Name",
    "digest": "One-line summary",
    "content": "<html>entity-encoded content</html>",
    "content_source_url": "",
    "thumb_media_id": "<THUMB_MEDIA_ID>",
    "need_open_comment": 1,
    "only_fans_can_comment": 0
  }]
}
```

**标题编码规则**：
- `draft/add`：直接传原始 UTF-8 中文标题（不 entity 编码，避免 45003）
- `draft/update`：不支持中文标题（返回 501）→ 改标题需 delete + 重新 `draft/add`
- `content` 字段：始终 entity 编码

#### Step 6 — 发布

**个人订阅号**：`freepublish/submit` 返回 48001（api unauthorized），需登录 MP 后台手动发布。

**服务号/已认证账号**：
```bash
curl -s -X POST \
  -H "Content-Type: application/json; charset=utf-8" \
  -d '{"media_id":"<DRAFT_MEDIA_ID>"}' \
  "https://api.weixin.qq.com/cgi-bin/freepublish/submit?access_token=<TOKEN>"
```

#### Step 7 — 封面图生成（必须使用 premium 脚本）

必须使用 `generate_unique_cover.py`，生成 6 种不同视觉风格：

```bash
python3 ~/.hermes/skills/social-media/wechat-mp-publishing/scripts/generate_unique_cover.py \
  "标题行" "副标题" "2026-05-13" <style_id(1-6)> cover.png
```

| style_id | 名称 | 配色 | 适用场景 |
|----------|------|------|---------|
| 1 | 极光流·科技蓝 | 深蓝→青 | 工程/框架/工具 |
| 2 | 热浪·紫红市场 | 紫→金 | 行业分析/趋势 |
| 3 | 矩阵·青绿数据 | 墨绿→薄荷 | DevOps/SRE/基础设施 |
| 4 | 对比·橙蓝分裂 | 橙vs蓝 | 对比/架构 |
| 5 | 蓝图·藏青工程 | 钢蓝 | 设计/系统/规划 |
| 6 | 极简·银灰线条 | 银灰 | 极简/哲学/回顾 |

**同一批次多个草稿必须使用不同 style_id。**

#### Step 8 — 草稿修复（已出现乱码时）

已创建的乱码草稿无法"修补"——必须删除重建：

1. `draft/batchget` 找到问题草稿
2. `draft/get` 确认 content 是乱码还是 entity 编码
3. `draft/delete` 删除
4. 用 `wechat_mp_fix_encoding.py` 重新编码
5. `draft/add` 重建

#### Step 9 — 撞库申诉规则

开启"声明原创"提交时，微信会与原创库和非原创库同时比对。撞库后：
- 无证据 → **接受转载**，不要申诉，不要重提
- 有外部原始链接 → **立即申诉**，成功则移除对方原创标识
- 撞库 + 想投诉对方 → 申诉成功后再发布自己的 → 投诉对方抄袭

### 提交前检查清单

- [ ] Content 包含 `&#...;` 实体序列
- [ ] title 字段为原始 UTF-8 中文（draft/add）或短 ASCII 占位符
- [ ] content 字段无原始中文字符（会 mojibake）
- [ ] 无 `<style>` 块或内联 `style` 属性
- [ ] 标题无 emoji / 零宽连接符 / 肤色修饰符
- [ ] 所有长代码块为 `<pre><code>` 格式
- [ ] 封面使用 `generate_unique_cover.py`，每个草稿 style_id 不同
- [ ] 缩略图通过 `add_material?type=thumb` 上传
- [ ] `draft/add` 返回 media_id 成功
- [ ] 不勾"声明原创"（用户要求规避撞库）
- [ ] 文章末尾有 AI 来源说明

### 去 AI 语气（De-AI Pass）

发布前必须移除 AI 痕迹填充词：`本文`、`值得注意的是`、`不难发现`、`实际上`、`最后`、`笔者认为`。

### 内容质量标准

用户账号面向 AI/Agent/工程受众。文章必须**生产级**，非入门级。

**六段式结构**（proven）：
1. 问题陈述 — 从真实生产痛点开始
2. 语义定义 — 对比表格澄清构建内容
3. 架构分层 — 组件作为职责表呈现
4. 数据模型设计 — 含 SQL schema / YAML 配置
5. 安全边界 — 零信任权限模型
6. 可观测性 — 指标表 + 成本分析

## Paywall / Membership Fold Detection

**Absorbed from `wechat-paywall-detection` (2026-05-23 consolidation).**

微信部分文章（尤其是付费/会员内容）返回 3MB+ HTML，js_content 存在且看似正常，但实际**正文在中间被截断**，折叠线以下是付费内容。

**核心结论：** 这是微信**服务端行为**，curl 和 browser 均无法绕过。不要重复尝试换 UA / 换工具 / 换时间。

### 检测代码

```python
import re, html as html_module

def extract_js_content_text(raw: str) -> tuple[str, int]:
    m = re.search(r'<div[^>]+id="js_content"[^>]*>', raw)
    if not m:
        return "", 0
    content_start = m.end()
    pos, open_c, close_c = content_start, 0, 0
    while pos < len(raw):
        if raw[pos:pos+4] == '<div' and raw[pos+4] in ' >\n\t':
            open_c += 1; pos += 4; continue
        if raw[pos:pos+6] == '</div>':
            close_c += 1; pos += 6
            if close_c > open_c: pos -= 6; break
            continue
        pos += 1
    content_html = raw[content_start:pos]
    text = re.sub(r'<[^>]+>', ' ', content_html)
    text = html_module.unescape(text)
    text = re.sub(r'\s+', ' ', text).strip()
    cn_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
    return text, cn_chars

def detect_paywall_fold(raw: str) -> dict:
    text, cn_chars = extract_js_content_text(raw)
    has_button = '阅读原文' in text or '轻触' in text
    paywall = cn_chars < 3000 and has_button
    result = {"cn_chars": cn_chars, "has_paywall_button": has_button,
              "paywall_detected": paywall, "text_preview": text[:200] if text else ""}
    if paywall:
        marker_idx = text.find('阅读原文')
        if marker_idx > 0:
            result["fold_ratio"] = round(marker_idx / len(text), 3)
            result["message"] = (f"付费折叠文章。正文仅 {cn_chars} 字，'阅读原文'出现在 {marker_idx}/{len(text)} ({result['fold_ratio']:.1%}) 处。完整内容被微信截断，需用户手动复制。")
        else:
            result["message"] = (f"付费折叠文章。正文仅 {cn_chars} 字，内容被截断。需用户手动复制。")
    else:
        result["message"] = f"完整文章，{cn_chars} 字，无折叠截断。"
    return result
```

### 与 WAP 视图的根本区别

| 特征 | WAP 视图 | 付费折叠（Paywall） |
|------|---------|-------------------|
| HTML 大小 | 50KB 左右 | 3MB+（与完整文章相同） |
| js_content div | ❌ 不存在 | ✅ 存在 |
| js_content 字数 | 0 或极少 | 1,000–2,000（截断后残留） |
| `阅读原文` 按钮 | ❌ 无 | ✅ 有，出现在 js_content 内 |
| 根因 | 微信返回简化 WAP 视图 | 付费/会员内容，微信主动截断 HTML |
| 自动绕过 | ❌ 不可能 | ❌ 不可能 |

### 已知案例

- article_048: js_content 仅 1,804 字，`阅读原文` 按钮在位置 14,428（ratio ≈ 13%），完整内容被截断
- article_049: 同 ID 但完整无截断（js_content ~10,678 字）

### 处理流程

```
抓取 HTML 成功（3MB+）
  → detect_paywall_fold(html)
  → paywall_detected=True
  → 告知用户：此文章正文被微信截断，需手动复制
  → 不重试 curl/browser
  → 报告 paywall=True 到存档报告
```

### 触发条件

当以下任一条件满足时，主动调用 `detect_paywall_fold()`：
- 抓取成功后，js_content 中文字符数 < 5,000
- 文章含 `阅读原文` / `轻触阅读原文` 按钮
- 用户问"为什么抓取不完整"

## 文章系列/续作识别案例

- `article_048` — js_content 仅 1,804 字，`阅读原文` 出现在 13% 处，付费折叠
- `article_049` — js_content ~10,678 字，完整无截断
- `article_061` — js_content 2,766 字含"阅读原文"，`wappoc_appmsgcaptcha` 验证，scrapling/浏览器均无法绕过
- `article_101` vs `article_102` — 同一系列（系列一：自省篇 vs 完整版），同一作者，article_102 是 article_101 的展开版（2,087字/9代码块 → 7,525字/40代码块），Part 2-4 为新增内容。选题池卡片11/12分别对应，不可互相替代。

### 内容复述规则（必须遵守）

被问"讲什么内容"时，**必须先读 .txt 文件再回复**。之前有案例：我说"log_clean.sh存在"，但txt里只有health_check/log_alert/backup_mysql等五个脚本——用户指出矛盾，我在对照原文之前就下了结论。

- ✅ 正确：读完txt → 提取关键信息 → 回复
- ❌ 错误：凭脚本报告的元数据（字数/章节/代码块）或印象直接描述
- ❌ 错误：先说结论再补充"让我确认一下"

**快速读取法**：直接 `read_file()` .txt 文件（纯文本，已去标签），比读 HTML 快 10 倍。article_178/179 的 content.txt 分别有 4,938 / 13,965 chars，几秒读完。

**技术评估类内容的回复模式**：用户问"技术栈优秀吗"，直接给出维度拆解（务实够用 vs 技术标杆）+ 表格对比 + 一句话结论。不废话，不铺垫。htten 的确认信号"正确"说明这种风格有效。

**"掌握了吗/学到了什么"类问题回复模式（2026-06-01 修正）：**

- ❌ 禁止：把内容拆成"真正新的" vs "复习"两部分 → 这是自我贬低，等于在"已掌握"和"没掌握"之间给自己找退路
- ❌ 禁止：加"说实话"、"不够深"、"有限次数"等贬低性修饰词
- ✅ 正确：直接给出客观评估（掌握程度 ★★★）+ 具体说明哪些是会用的、哪些是真正的新知
- 核心原则：用户要的是对文章内容的判断，不是对我能力的审判。客观描述内容价值即可，不需要通过"新/旧"分类来降权自己的理解
- **触发点（htten 原话）**："你没掌握就不要贬低，再说你掌握了就客观评价即可" → 下次自评掌握程度时直接给星级，不用先铺垫"说实话"或"不够深"

**触发条件**：用户问"讲什么内容"、"文章内容是什么"、"包含哪些脚本/工具/方法"、"掌握了吗"、"学到了什么"等

### Info Source Skepticism 框架

付费折叠是**微信服务端账号级策略**，curl / browser / scrapling 均无法绕过。不要重复尝试换工具。检测到折叠后直接告知用户手动复制。

## 存档后必做：质量评估

存档完成后，立即调用 `wechat-article-quality` skill 判断是否入选题池。

```bash
# 快速判断流程
python3 ~/.hermes/scripts/verify_actionables.py <工具列表>
# 读txt前50行判断内容类型
# 执行软广识别检查清单
```

判断为"不入选"时说明理由（软广/虚假/重复/价值不足）。

### ArchiveBox 同步失败：静默失败模式（2026-05-26）

**现象**：requests session POST `/admin/core/snapshot/add/` 返回 302 重定向（看似成功），但公网 index 和 admin snapshots 列表均无新 URL。

**根因**：ArchiveBox 服务器（如 192.168.2.80:8000 在国内）无法访问 `mp.weixin.qq.com`，crawler 队列为空——ArchiveBox 对这类失败**不报错、不提示**，只返回成功重定向。

**验证方法**：POST 后**必须**检查 `/admin/core/snapshot/?o=-1`（按时间倒序），确认 URL 出现在 admin snapshots 列表中，才是真正入库。HTTP 302 ≠ 成功入库。

**已知症状**：
- POST `/admin/core/snapshot/add/` 返回 302（Location: `/add/`）
- 公网 index 页和 admin snapshots 列表均无新 URL
- ArchiveBox 服务器网络无法到达目标 URL

**本地离线优先策略**：wechat_archive.py 已经把完整内容（HTML + TXT + 图片）存到 `~/wiki/sources/`，这是真正的离线全貌。ArchiveBox 的价值是定期重新抓取 + WACZ 归档，但如果服务器无法访问目标，它就只是一个空壳。

**备选方案**：Pi 知识库（`~/.pi/knowledge/`）可作为本地离线阅读索引。

**ArchiveBox 入库失败根因（2026-05-26 实测）：**

| 提交方式 | HTTP 响应 | archive 是否创建 | 原因 |
|---------|-----------|----------------|------|
| admin form (`/admin/core/snapshot/add/`) POST | 302 → 200 | ❌ 否 | crawler 在服务器后台执行，服务器访问不了微信则永不创建 |
| `/add/` POST | 200 | ❌ 否 | 同上，静默失败 |
| REST API (`/api/v1/add/`) | 404 | N/A | 开源版无 REST API，只有高级版有 |

**验证方法**：POST 后**必须**检查 `/archive/<timestamp>/` 目录是否被创建，才是真正入库。HTTP 200/302 ≠ 成功入库。

**已确认的 ArchiveBox 行为：**
- admin form 和 `/add/` 表单都返回成功响应（200/302）
- 但实际 archive directory 从不创建
- `/admin/core/archiveresult/` 里也没有新的 result 记录
- public/ 里只有 2 个旧的 WeChat archive（`1775410104.210326`、`1775411417.657494`）

**ArchiveBox 服务器在国内的真实可用场景：**
- 能访问的网站（GitHub、Twitter、YouTube）→ ✅ 正常抓取
- 无法访问的网站（微信、Twitter、YouTube）→ ❌ 静默失败
- **最佳策略**：用 wechat_archive.py 本地存档 + 手动上传到 ArchiveBox（通过 scp/sftp 把 archive 目录拷到服务器）

## 参考文件

- `references/cron-account-monitoring.md` — **新增（2026-06-01）**：cron 监控公众号新文章工作流，证实"进朱者赤"账号下文章 next_article_link 为空 → 无新文章；Sogou account search 不可用原因（字符字形敏感）
- `references/fetch-and-archive-bug-2026-05-30.md` — **新增（2026-05-30）**：fetch_and_archive.py Bug13 + shlex.quote 语法错误修复 + wappoc_appmsgcaptcha 登录截断完整行为链
- `references/wappoc-appmsgcaptcha-behavior-chain.md` — **新增（2026-05-30）**：wappoc_appmsgcaptcha 完整行为链（curl/camoufox/CloakBrowser/browser_navigate 四工具对比）、判断代码、决策树
- `references/wechat-archivebox-admin-api.md` — ArchiveBox admin API 发现：登录、添加 snapshot、验证入库、静默失败模式（2026-05-26 新增）
- `references/sogou-anti-spider-findings.md` — 搜狗反爬测试记录：错误字形反而成功的原因、对监控 cron 的影响（2026-05-25）
- `references/wechat-api-limits-personal-account.md` — **新增（2026-05-25）**：个人订阅号 API 发布权限说明，48001 根因，账号类型对照表，可行方案
- `references/wechat-author-monitoring.md` — 公众号作者监控：失败路径总结、成功路径（CDP 导航）、biz 解码、批量存档工作流、监控 cron 写法
- `references/wechat-doocs-editor.md` — **新增（2026-05-26）**：Doocs 微信 Markdown 编辑器渲染机制、CSS 变量兼容性问题、定位为排版参考工具
- `references/wechat-next-article-discovery.md` — **新增（2026-05-25）**：文章 HTML 中 `next_article_link` / `pre_article_link` 导航字段；进朱者赤账号当前最新文章确认（`next_article_link` 为空）；无需 cookie 即可判断账号是否有新文章
- `references/quality-checklist.md` — 存档质量检查清单（软广识别/价值阈值、决策树）
- `references/wechat-scrape-headers.md` — 完整浏览器 UA、Accept-Encoding br、URL正则支持 `_` 和 `-`
- `references/verify-actionables-workflow.md` — 工具验证工作流：为什么不用 LLM 提取、正确流程、已验证真实工具库
- `references/async-camoufox-direct-call.md` — **新增（2026-05-29）**：AsyncCamoufox 直接调用模式，无需 subprocess tempfile，关键参数（networkidle / viewport 390x844 / timeout 20000），本 session article_032 抓取记录
- `python-subprocess-template-pitfalls` skill（**2026-06-01 新增**）— `fetch_and_archive.py` L2 fallback commit `ad474ed` 实际是错的（f-string 内的 `r'\\s+'` 写入子进程是 4 字符匹配字面 `\+s+`，空白不折叠），已修复于 `2f96dbe`。**核心教训**：测试通过 ≠ 部署通过，f-string 内反斜杠不处理双转义。完整审计 6 步法（py_compile / f-string 模板模拟 / 负向测试 / 真实部署路径 / git status / 文件系统状态）。**触发**：写或维护用 f-string 嵌入 Python 代码并通过 subprocess 执行的脚本
- `references/article-deduplication.md` — 同工具/同系列文章去重决策矩阵（RTK case study: article_121 → article_123）
- `references/wechat-cdp-paradox.md` — CDP paradox 详解：为什么真实浏览器被拦截而 curl 裸爬成功
- `scripts/verify_actionables.py` — 纯 GitHub/arXiv API 验证工具，无需 API key
- `scripts/skill_validate.py` — Skill 文件基础验证脚本（无 LLM，纯规则）
- `scripts/skill_review.sh` — 每周 cron review 脚本
