# Bug Log Archived — WeChat Archive (2026-05-22 到 2026-05-25)

> 判断标准：修复时间超过 3 个月，且无复发风险 → 从 SKILL.md 正文移至此处。
> 当前 SKILL.md 正文仅保留 Bug 10-12（修复时间 < 3 个月）。

---

## Bug 1：第一次抓不到（302 → captcha）[2026-05-22]

**原因**：UA 不是完整浏览器 UA，微信设备指纹检测拦截

**修复**：增加完整浏览器 headers：`Accept-Encoding: br`、`Referer`、`Accept-Language` 等

**教训**：微信 UA 检测只看 `User-Agent` 字串，不需要真实浏览器

---

## Bug 2：Content-Length 误导 [2026-05-22]

**原因**：微信返回 brotli 压缩 body（687KB），解压后 3MB+

**表现**：HTTP header Content-Length 只有 687KB，容易误判为 captcha 页面

**修复**：`zlib.decompress(body, 16 + zlib.MAX_WBITS)` 自动识别 gzip/br 压缩

---

## Bug 3：js_content 边界错误 [2026-05-22]

**原因 1**：`[^>]+` 在遇到属性值里的 `>` 时提前终止，导致标签没去掉
  - `<div ... id="js_content" ...>` 中属性值不含 `>`，但 `<img src="a>b.jpg">` 等情况会导致错误
  - 修复：用 `js_section.find('>', 10)` 按位置切，比正则可靠

**原因 2**：结尾用 `js_pc_qr_code` 标记，但该标记之前还有一堆导航/底部 HTML
  - 修复：检测 `</div>\s*<script` 模式，正确截断正文

---

## Bug 4：标题正则错误 [2026-05-22]

**原因**：正则 `og:title" content=` 少了一个空格，匹配失败

**修复**：`og:title["\s]+content=` 正确匹配 `og:title" content="`

---

## Bug 5：URL ID 正则不支持 `_` 和 `-` [2026-05-22]

**原因**：正则 `[a-zA-Z0-9]+` 不匹配文章 ID 中的下划线/连字符（如 `_6arcLuFOSa-kX6SXnUBfA`）

**修复**：`[a-zA-Z0-9_-]+`

**触发文章**：`article_081`（ID `_6arcLuFOSa-kX6SXnUBfA`）

---

## Bug 6：URL 路径正则只支持 `/s/ID` 格式 [2026-05-23]

**原因**：正则只匹配 `/s/([a-zA-Z0-9_-]+)` 路径格式，不支持 `__biz=` 查询参数格式

**影响**：`/s?__biz=xxx&mid=xxx` 格式 URL 返回 404

**修复**：改用 `urllib.parse` 解析 URL，优先从 path 提取，fallback 到 query 参数解析 `__biz` + `mid`

**状态**：已完成，5 个测试用例全部通过

---

## Bug 7：报告字数统计口径不统一 [2026-05-22]

**原因**：正文统计用的是 `cn` 而不是 `cn+en`，中文单字计数与实际不符

**表现**：报告显示 1,163 字，实际 article_078 有 4,788 字

**状态**：低优先级，不影响存档正确性

---

## Bug 8：日期提取失败 [2026-05-25]

**触发文章**：article_158、159、160（date=未知，文件名带".未知"后缀）

**根因**：微信 HTML 结构变更，`ct="1234567890"` 时间戳字段在新版文章中已移除

**修复**：`create_time` JS 数据正则回退，两个字段都尝试：
1. `ct="(\d{10})"` — 旧版文章（Unix timestamp）
2. `create_time:\s*['"](\d{4}-\d{2}-\d{2})` — 新版文章（ISO date string）

**验证结果**：
| 文章 | 修复前 | 修复后 |
|---|---|---|
| article_158 | 未知 | 2026-05-25 ✅ |
| article_159 | 未知 | 2026-04-04 ✅ |
| article_160 | 未知 | 2026-05-18 ✅ |

**抓取新文章时**，优先用 `create_time` 正则作为主查询（因为它是新版格式），`ct=` 作为 fallback（旧版格式仍存在于历史文章）

**实际匹配顺序（2026-05-25 修正）**：
```python
# 新版文章（含 create_time，无 ct=）：优先
ctime_m = re.search(r'''create_time:\s*['"](\d{4}-\d{2}-\d{2})''', raw)
# 旧版文章（含 ct= Unix timestamp）：回退
date_m = re.search(r'ct="(\d{10})"', raw)
```

---

## Bug 9：extract_metadata 异常时 char_count 未定义 [2026-05-25]

**根因**：`extract_metadata` 的 try/except fallback dict 中 `char_count: 0` 覆盖了已提取的真实值

**实际影响极小**（只有 metadata 解析完全失败时才触发），但修复为保留已提取的 `char_count` 和 `cn_count`

**验证**：文章 162（3,199字存档）异常路径确认 char_count=3199 而非 0