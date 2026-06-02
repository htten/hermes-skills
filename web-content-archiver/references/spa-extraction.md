# SPA 单页应用内容提取

> 实战案例：Modal Docs (https://modal.com/docs/guide) 为 Svelte/Vite SPA，curl 抓取仅获得 32KB 骨架 HTML，正文由 JS 动态渲染。

## 识别信号

- HTML 中大量 `<script>` 标签，尤其含 `modulepreload`、`crossorigin`
- `<body>` 内几乎无可读文本，只有 `<div id="app">` 等占位符
- curl 获取的文件小于 100KB 但页面实际内容丰富

## 实际流程：从 curl 到 browser 的切换决策

**Step 1: curl 探测**
```bash
curl -sL -o /tmp/test.html "<URL>"
wc -c /tmp/test.html          # 若 < 50KB 可疑
# 另一个简单判断：
python3 -c "
with open('/tmp/test.html') as f:
    h = f.read()
    has_article = '<article>' in h or '<main>' in h
    body_text = len(h.split('<body')[1].split('>')[1].split('</body>')[0].strip()) if '<body' in h else 0
    print(f'Has article/main: {has_article}, Body text chars: {body_text}')
"
```

**Step 2: 切换决策**
- `Body text chars` < 500 且无 `<article>`/`<main>` → **SPA，用 browser**
- `Body text chars` > 2000 且有 `<article>` → **静态页，curl 可用**
- 微信文章 → **curl + MicroMessenger UA**

**Step 3: browser 提取**
```python
# 在 execute_code 中
browser_navigate(url="<URL>")
# 等待渲染完成，然后：
browser_console(code="document.body.innerText")  # 或特定区域
```

**Step 4: 清理 UI 渣**
从 `innerText` 获取的内容通常包含导航栏、页脚、侧边栏等。当导航项具有明显特征（大量短句、无标点）时，可用简单启发式过滤：
```python
import re
lines = text.split('\n')
filtered = []
for line in lines:
    line = line.strip()
    if len(line) < 10:
        continue
    if re.match(r'^[A-Za-z0-9\s\-_/]+$', line) and len(line) < 40:
        continue
    filtered.append(line)
clean_text = '\n'.join(filtered)
```

## 实战案例

### Modal Docs (Svelte/Vite SPA)
- curl 获取：32KB 骨架，无 `<article>`，`<body>` 内实质为空
- browser 获取：5422 字符渲染后文本
- 处理：按 `web-content-archiver` skill 的命名规范保存到 `~/wiki/sources/article_003_modal_docs_guide_modal_com_docs_guide.{html,txt,report.md}`

### 微信文章（非 SPA，但特殊处理）
- curl + MicroMessenger UA 获取：完整 HTML（3KB — 3MB 不等）
- 不需要 browser，因为微信服务器直接返回渲染好的 HTML
- 但微信使用 JS 模板加载图片 `data-src`，curl 无法执行 JS，需要备选方案

## 与 curl 方法的选择矩阵

| 场景 | 方法 | 理由 |
|------|------|------|
| 微信公众号文章 | curl + MicroMessenger UA | 绕过验证码，直接获取渲染好的 HTML |
| 静态网站、博客 | curl + 桌面 Chrome UA | 快速、简单、不依赖浏览器 |
| SPA 文档站（Modal、VitePress、Docusaurus、Next.js） | browser + console | JS 渲染必须执行 |
| 重度反爬网站 | browser + 代理 | 需要 residential proxy |

## 提取方法详解

使用 `browser_navigate` 加载页面后，通过 `browser_console` 执行 JS 获取渲染后内容：

```javascript
// 获取完整渲染文本
document.body.innerText

// 获取带结构的 HTML（含标签，可进一步解析）
document.body.innerHTML

// 获取特定区域
document.querySelector('article').innerText
```

**Python 处理脚本（用于 execute_code 环境）：**

```python
from hermes_tools import write_file
import os

url = "https://modal.com/docs/guide"
title = "Introduction | Modal Docs"

# 正文内容已通过 browser_console 获取
# 这里假设 text 变量包含从 innerText 获取的完整文本
text = """...innerText content..."""

base_dir = "/home/htten/wiki/sources"
os.makedirs(base_dir, exist_ok=True)
base_name = "article_003_modal_docs_guide_modal_com_docs_guide"

txt_path = os.path.join(base_dir, f'{base_name}.txt')
write_file(txt_path, f"标题: {title}\n链接: {url}\n\n{text}")
```

## 限制

- `browser_navigate` 可能触发反爬机制（如微信文章的"环境异常"验证码）
- 对于非反爬的 SPA 技术文档（Modal、VitePress、Docusaurus、Next.js 等），browser 方法更可靠
- 内容中会包含导航栏、页脚等 UI 元素，需要手动清理
