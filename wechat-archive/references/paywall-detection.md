# 微信折叠/付费截断检测

## 三种截断模式（2026-05-27 新增第三种）

| 模式 | js_content | HTML大小 | mmbiz图片 | 阅读原文 | 特征 |
|------|-------------|---------|-----------|---------|------|
| **WAP 视图** | 不存在 | ~50KB | 有/无 | 无 | 微信返回简化视图，正文完全缺失 |
| **付费折叠** | 存在但截断 | 3MB+ | 大量 | 有，在前30% | `阅读原文` 按钮在正文内部，付费内容被截 |
| **服务端主动截断**（新） | 存在且正常闭合 | 3MB+ | 大量 | 无 | HTML 完整（含图），但 js_content 文本仅 500-1000 字，微信对高阅读量内容主动截断，camoufox 也无法绕过 |

**检测逻辑（优先级：WAP → 付费折叠 → 服务端截断）：**
```python
def detect_truncation_type(html: str, cn_chars: int) -> str:
    if 'id="js_content"' not in html:
        return "WAP视图"       # 微信返回简化版，需手动复制
    if '阅读原文' in html:
        return "付费折叠"       # 付费内容，需手动复制
    if cn_chars < 1500 and 'mmbiz.qpic.cn' in html:
        return "服务端主动截断"  # 高阅读量文章被微信截断，camoufox 也无法绕过
    return "完整文章"
```

**已知案例：**
- `article_214` — npm供应链投毒解析，HTML 3.7MB，mmbiz图片大量，js_content 文本仅 744 cn_chars，无 `阅读原文` 按钮，camoufox 全量 HTML 抓取后文本与服务端截断一致

**关键结论：**
三类截断均为**微信服务端行为**，curl 和 camoufox 均无法绕过。不要重复尝试换工具。检测到前三者之一后直接告知用户手动复制。

---

## 检测函数

```python
import re, html as html_module

def extract_js_content_text(raw: str) -> tuple[str, int]:
    """Extract js_content text and return (text, chinese_char_count)."""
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
    """Detect if article is paywall-folded."""
    text, cn_chars = extract_js_content_text(raw)
    has_button = '阅读原文' in text or '轻触' in text
    paywall = cn_chars < 3000 and has_button
    result = {
        "cn_chars": cn_chars,
        "has_paywall_button": has_button,
        "paywall_detected": paywall,
        "text_preview": text[:200] if text else "",
    }
    if paywall:
        marker_idx = text.find('阅读原文')
        if marker_idx > 0:
            result["message"] = (
                f"付费折叠。正文仅 {cn_chars} 字，'阅读原文'出现在 {marker_idx}/{len(text)} ({marker_idx/len(text):.1%}) 处。"
                "需用户手动复制。"
            )
        else:
            result["message"] = f"付费折叠。正文仅 {cn_chars} 字，内容被截断。需用户手动复制。"
    else:
        result["message"] = f"完整文章，{cn_chars} 字，无折叠。"
    return result
```

## 判断规则

```
完整文章:           cn_chars >= 3000
WAP 视图:          js_content 不存在
付费折叠:           cn_chars < 3000 AND '阅读原文' 存在
服务端主动截断:      cn_chars < 1500 AND js_content存在 AND 无'阅读原文' AND mmbiz图片存在
需手动复制:         WAP 视图 OR 付费折叠 OR 服务端主动截断
```

## 已知案例

- `article_048` — js_content 仅 1,804 字，`阅读原文` 出现在 13% 处，付费折叠
- `article_049` — js_content ~10,678 字，完整无截断
- `article_214` — HTML 3.7MB，js_content 仅 744 cn_chars，无按钮，mmbiz图片大量，服务端主动截断（2026-05-27 新增）