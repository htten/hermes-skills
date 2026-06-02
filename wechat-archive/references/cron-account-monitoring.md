# Cron 监控公众号新文章

**触发场景**：cron 任务监控特定公众号（已知 biz 和 nickname）是否有新文章。

## 工作流（2026-06-01 实测验证）

### Step 1 — 拒绝 Sogou account search

```bash
# 不要用 type=1（account search），对 "进朱者赤" 等字形敏感名字返回 0 结果
# 搜狗会把 "进朱者赤" 误识别为 "进朱者赐"，永远搜不到
curl -s "https://weixin.sogou.com/weixin?type=1&query=进朱者赤&ie=utf8"
# → "暂无与'进朱者赐'相关的官方认证订阅号"
```

**根因**：搜狗 account search 对字符字形（特别是 "赤" vs "赐" 这类同形异字）极敏感。

### Step 2 — 从已有存档文章提取 nav 字段

**首选方法**：从该公众号的任意一篇已存档 raw HTML 提取 `next_article_link`：

```python
import re, zlib, os

sources_dir = '/home/htten/wiki/sources/'
files = sorted([f for f in os.listdir(sources_dir) 
                if f.startswith('article_') and f.endswith('.raw.html')])

for f in files:
    with open(sources_dir + f, 'rb') as fp:
        raw = fp.read()
    try:
        html = zlib.decompress(raw, 16 + zlib.MAX_WBITS).decode('utf-8', errors='replace')
    except Exception:
        html = raw.decode('utf-8', errors='replace')
    
    # 确认是该公众号
    if '进朱者赤' not in html and 'MzIwMjY2NDE0MQ==' not in html:
        continue
    
    # 提取 nav 字段（兼容新旧两种格式）
    next_m = (re.search(r"next_article_link\s*:\s*'([^']*)'", html) or
              re.search(r'window\.__article_next_link\s*=\s*"([^"]+)"', html))
    next_link = next_m.group(1) if next_m else None
    
    if not next_link:  # 空字符串 = 当前文章是账号最新
        print(f"{f}: 已是最新的，无新文章")
        break
    else:
        print(f"{f}: next = {next_link}")
```

**判断逻辑**：
- `next_article_link` = `''`（空）→ 账号无新文章，结束
- `next_article_link` 非空 → 继续抓取 `next_article_link` 指向的文章

### Step 3 — 跨多个存档文件去重

同一个 article ID 经常被多次存档（不同时间的重试、命名变体）：
- `article_133_qdnbKai0YHERpAnpg84Oeg.raw.html`
- `article_147_qdnbKai0YHERpAnpg84Oeg.未知.raw.html`
- `article_245_qdnbKai0YHERpAnpg84Oeg.202604.raw.html`

**关键**：从**文件名**提取 article ID（不是从 HTML 解析），按 article ID 去重：

```python
def get_article_id(filename):
    base = filename.rsplit('.raw.html', 1)[0]
    parts = base.split('_')
    return parts[-1] if len(parts) >= 3 else base
```

### Pitfall — glob pattern mismatch（2026-06-01 实测）

**坑点**：`glob.glob('article_*_raw.html')` **不会匹配** `article_245_xxx.202604.raw.html`（中间夹了 `.YYYYMM.` 段），会漏掉绝大多数存档。

**实测数据**：
- `glob('article_*_raw.html')` → 17 个文件
- `glob('*.raw.html') + glob('*_raw.html')`（合并去重）→ 176 个文件

**正确扫描方式**（任选其一）：

```python
# 方式 1：os.listdir + endswith 过滤（参考 Step 1 的写法，稳）
files = [f for f in os.listdir(sources_dir) if f.endswith('.raw.html')]

# 方式 2：合并两种 glob（兼容 `article_NNN_xxx_raw.html` 和 `article_NNN_xxx.YYYYMM.raw.html`）
import glob
files = sorted(set(
    glob.glob(f'{sources_dir}/*.raw.html') +
    glob.glob(f'{sources_dir}/*_raw.html')
))
```

**触发场景**：写监控/清理/统计脚本时扫描 `~/wiki/sources/`，必须用上述两种方式之一。**不要**直接 `glob('article_*_raw.html')`。

### Step 4 — 无新文章时返回 [SILENT]

cron 任务应严格遵循：
```python
if not new_articles:
    print("[SILENT]")  # 系统会自动抑制消息投递
    return
```

## 实战案例：监控 "进朱者赤"（biz=MzIwMjY2NDE0MQ==）

| 已存档 article ID | 状态 |
|------------------|------|
| qdnbKai0YHERpAnpg84Oeg | 最新（next_article_link = ''） |

**结论**：2026-06-01 检查时无新文章，cron 返回 [SILENT]。

## 已知局限

- `next_article_link` 字段名/格式可能因微信版本而变化（当前观察到两种格式）
- 公众号如果被封禁/迁移，所有 nav 字段可能丢失
- 同一 article ID 跨多次存档的"最新"判断需要按 mtime 排序后取最晚那份
