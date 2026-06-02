# 微信存档当前实际工作流（2026-05-26）

## 背景

`wechat-archive` skill 的 SKILL.md 中记录了 `~/.hermes/scripts/wechat_archive.py`，但该脚本**不存在**。实际存档工作流是：

1. `fetch_and_archive.py`（`productivity/web-content-archiver` skill）
2. ad-hoc Python 后处理（下载图片、提取 metadata、重命名）

## 实际存档流程（article_179 示例）

### Step 1: fetch_and_archive.py 初步抓取
```bash
python3 ~/.hermes/skills/productivity/web-content-archiver/scripts/fetch_and_archive.py \
  "https://mp.weixin.qq.com/s/5MHtIjOldgzUQNC4CbR3sQ" \
  --output-dir ~/wiki/sources --article-id article_179
```

**问题**：生成的文件名是 `mp.weixin.qq.com_s_<ID>_raw.html`（URL-based），不符合 `article_<NNN>_<topic>_<id>` 命名规范。

### Step 2: ad-hoc Python 后处理

需要做 5 件事：
1. 用 div 平衡算法重新提取 js_content（fetch_and_archive.py 提取质量一般）
2. 从 raw HTML 提取 title/author/pub_date/mid/sn
3. 下载 js_content 中的图片（`data-src` 优先）
4. 生成 `article_<NNN>_<topic>_<id>_localized.html`
5. 清理 fetch_and_archive.py 生成的临时文件

**标准 Python 模板**：
```python
import re, os, html as html_module, subprocess
from pathlib import Path

BASE = "/home/htten/wiki/sources"
URL = "https://mp.weixin.qq.com/s/..."
FILE_ID = "article_179"  # 需预先扫描 max 序号 +1

# 1. fetch 原始 HTML
ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
subprocess.run(["curl", "-s", "-L", "-A", ua, URL, "-o", f"{BASE}/{FILE_ID}_raw.html"], check=True)

with open(f"{BASE}/{FILE_ID}_raw.html", "r", encoding="utf-8", errors="ignore") as f:
    raw_html = f.read()
print(f"Raw HTML: {len(raw_html):,} bytes")

# 2. div 平衡算法提取 js_content
tag_match = re.search(r'<div[^>]+id="js_content"[^>]*>', raw_html)
start = tag_match.end()
pos, open_c, close_c = start, 0, 0
L = len(raw_html)
while pos < L:
    if raw_html[pos:pos+4] == '<div' and raw_html[pos+4] in ' >\n\t':
        open_c += 1; pos += 4; continue
    if raw_html[pos:pos+6] == '</div>':
        close_c += 1; pos += 6
        if close_c > open_c:
            pos -= 6; break
        continue
    pos += 1
js_content = raw_html[start:pos]

# 3. 提取 metadata
title_m = re.search(r'var msg_title = ["\'](.+?)["\']', raw_html)
title = html_module.unescape(title_m.group(1)) if title_m else "Unknown"

author_m = re.search(r'var nickname = htmlDecode\("(.+?)"\)', raw_html)
author = author_m.group(1) if author_m else "Unknown"

ct_m = re.search(r'var ct = (\d+)', raw_html)
if ct_m:
    import datetime
    pub_date = datetime.datetime.fromtimestamp(int(ct_m.group(1))).strftime("%Y-%m-%d")
else:
    pub_date = "Unknown"

mid_m = re.search(r'var mid = "([^"]+)"', raw_html)
mid = mid_m.group(1) if mid_m else ""

# 4. 下载图片
img_urls = []
for img_tag in re.findall(r'<img[^>]*>', js_content):
    for attr in ['data-src', 'src']:
        m = re.search(rf'{attr}=["\']([^"\']+)["\']', img_tag)
        if m and m.group(1) and not m.group(1).startsstart('data:'):
            img_urls.append(m.group(1)); break

img_map = {}
for i, url in enumerate(img_urls, 1):
    fname = f"{FILE_ID}_img_{i:03d}.jpg"
    subprocess.run(["curl", "-s", "-A", ua, url, "-o", f"{BASE}/{fname}"], check=True)
    img_map[url] = fname
    sz = os.path.getsize(f"{BASE}/{fname}")
    print(f"  IMG {i}: {sz:,} bytes")

# 5. 生成 localized HTML
localized = js_content
for url, fname in img_map.items():
    localized = localized.replace(url, fname)
localized = '<!DOCTYPE html>\n<html lang="zh-CN">\n<head>\n<meta charset="UTF-8">\n<title>' + title + '</title>\n</head>\n<body>\n' + localized + '\n</body>\n</html>'
with open(f"{BASE}/{FILE_ID}_localized.html", "w", encoding="utf-8") as f:
    f.write(localized)

# 6. 纯文本 + report
plain = re.sub(r'<[^>]+>', '\n', js_content)
plain = html_module.unescape(plain)
lines = [l.strip() for l in plain.split('\n') if l.strip()]
plain_clean = '\n'.join(lines)

# 7. 清理临时文件
for tmp in [...]:
    if os.path.exists(tmp): os.remove(tmp)
```

## 序号扫描（新增 article 前必做）

```bash
python3 - <<'EOF'
import os, re
base = "/home/htten/wiki/sources"
existing = [f for f in os.listdir(base) if f.startswith('article_')]
nums = [int(re.match(r'article_(\d+)_', f).group(1)) for f in existing if re.match(r'article_(\d+)_', f)]
next_num = max(nums) + 1 if nums else 1
print(f"Next: {next_num:03d}")
EOF
```

## 已知问题

1. `fetch_and_archive.py` 不支持微信 metadata 提取（pub_date 为 Unknown）
2. 文件名是 URL-based，需手动 rename 为 `article_<NNN>_<topic>_<id>`
3. 图片下载不完整（部分 URL 丢失）
4. `ct=` 字段不可靠，部分文章无此字段需 fallback