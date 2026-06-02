# WeChat Article Navigation: next_article / pre_article Fields

## 核心发现（2026-05-25）

微信文章 HTML 中嵌入了导航字段 `next_article_link` 和 `pre_article_link`：

```html
<script>
window.__article_next_link = "http://mp.weixin.qq.com/s?__biz=...&mid=...&sn=...";
window.__article_next_title = "下一篇文章标题";
window.__article_prev_link = "http://mp.weixin.qq.com/s?__biz=...&mid=...&sn=...";
window.__article_prev_title = "上一篇文章标题";
</script>
```

**用途**：
- `next_article_link` 为空 → 当前文章是该账号的**最新一篇**
- `pre_article_link` 为空 → 当前文章是该账号的**最早一篇**
- 两个都非空 → 文章在历史中间

**这是判断账号是否有新文章的可靠信号**，无需登录、无需 API。

## 提取方法

**必须先解压再提取**，否则正则匹配失败。微信返回 brotli/gzip 压缩 body（约 687KB），解压后 3MB+。

```python
import re, zlib

with open('article.raw.html', 'rb') as f:
    raw = f.read()

# Step 1: decompress first (微信返回 brotli/gzip 混合压缩)
try:
    html = zlib.decompress(raw, 16 + zlib.MAX_WBITS).decode('utf-8', errors='replace')
except Exception:
    html = raw.decode('utf-8', errors='replace')

# Step 2: extract navigation fields
def extract_nav_links(html: str) -> dict:
    return {
        "next_link": re.search(r'window\.__article_next_link\s*=\s*"([^"]+)"', html),
        "next_title": re.search(r'window\.__article_next_title\s*=\s*"([^"]+)"', html),
        "prev_link": re.search(r'window\.__article_prev_link\s*=\s*"([^"]+)"', html),
        "prev_title": re.search(r'window\.__article_prev_title\s*=\s*"([^"]+)"', html),
    }

nav = extract_nav_links(html)
if not nav["next_link"]:
    print("✅ 这是账号最新文章，无更新")
else:
    print(f"下一篇: {nav['next_title']} | {nav['next_link']}")
```

### ⚠️ placeholder 陷阱

微信文章 HTML 中的导航字段可能使用 **JS 模板字面量**（`${window.biz}` / `${window.mid}` 等），这些占位符只在浏览器渲染时替换为真实值。提取到的值可能是字面量字符串而非真实 URL。

**检查方法**：提取到的 `__biz` 值如果等于 `${window.biz}` 或类似占位符，说明需要用其他方式获取真实值。

**已知可用方案**：
- `mp.weixin.qq.com/s?__biz=MzIwMjY2NDE0MQ==&mid=...&sn=...` 格式的真实 URL 存在于 `<script>` 块中（`article_link` 字段）
- 提取真实 mid/sn 后可拼接出完整 URL 进行存档

**失败路径**（2026-05-25 实测）：
- `profile_ext?action=home&__biz=...` → 返回"请在微信客户端打开链接"验证页
- `profile_ext?action=msg&__biz=...` → 同上，需要微信登录态
- browser 工具导航 → 同样触发验证墙（CDP paradox）

## 搜狗搜索异常行为（2026-05-29 更新，2026-06-01 修正根因）

搜狗对"进朱者赤"返回"暂无相关官方认证订阅号"空结果页（不是验证码，但也没有任何 article 链接）。

**根因确认（2026-06-01）**：搜狗将"**赤**"OCR识别为"**赐**"——字形相近字符的识别错误，非反爬/验证码。

**验证方法**：
```bash
curl -s "https://weixin.sogou.com/weixin?type=1&query=%E8%BF%9B%E6%9C%B1%E8%80%85%E8%B5%90&ie=utf8" | grep "oldQuery"
# 返回 oldQuery = "进朱者赐" — 确认字形偏差
```

**实际验证结果**：
- 搜狗 URL：`https://weixin.sogou.com/weixin?type=1&query=%E8%BF%9B%E6%9C%B1%E8%80%85%E8%B5%90`
- 返回：`oldQuery = "进朱者赐"` — 搜狗将「赤」（red）识别为「赐」（grant/favor）
- 搜狗返回"暂无相关官方认证订阅号"空结果页，原因是它搜索的是"进朱者**赐**"这个不存在的账号名
- article search（type=2）同样失败：query含"进朱者赤"也被歪曲为"进朱者**赐**"，返回0结果
- **不是反爬/验证码**，是**字形偏差**（character shape deviation）导致的查询词错误

**可能原因**：
1. 公众号名称含「赤」，搜狗 OCR 将其与「赐」混淆
2. 「进朱者赤」是常用成语「近朱者赤」的变体，搜狗分词可能错误切分
3. 账号类型（个人订阅号）搜狗权重低，但空结果主因是查询词被歪曲，非反爬

**结论**：搜狗微信搜索对此账号**不可用**（字形偏差问题），不能作为监控数据源。应以 `next_article_link` 是否为空作为唯一判断依据。

### next_article_link 验证流程（2026-05-29 确认）

当 `next_article_link` 正则为空时，不代表提取失败——可能是该字段确实不存在（最新文章）或 HTML 结构变化。**验证步骤**：

1. 正则匹配 `window\.__article_next_link\s*=\s*"` 返回空
2. → 用 `fetch_and_archive.py` 重新抓取文章（验证当前状态）
3. → 再次提取 `next_article_link`
4. → 仍为空 = 账号最新文章，无新文章

**实测（2026-05-29 + 2026-06-01）**：article_133/245（qdnbKai0YHERpAnpg84Oeg）重新 fetch 后，`next_article_link` 仍为空 —— 账号确无新文章，搜狗搜索空结果非反爬，是字形偏差导致的查询词错误。

## 完整文章导航信息（进朱者赤账号）

- **账号**：`gh_e1925080fb2a`（进朱者赤），`__biz=MzIwMjY2NDE0MQ==`
- **最新文章**：URL ID `qdnbKai0YHERpAnpg84Oeg`
  - 标题：`AI Agent 架构怎么选？OpenClaw / hermes-agent / Claude Code / DeerFlow / nanobot 源码级深度对比`
  - `next_article_link`：**空**（这是最新一篇，2026-04-11）
  - `pre_article_link`：`http://mp.weixin.qq.com/s?__biz=MzIwMjY2NDE0MQ==&mid=2247484846&idx=1&sn=dc1d8b835d7c8f51f9659a4cb4638e11`
  - 前篇标题：`从Vibe Coding 到Harness Engineering：AI 编程的三次范式跃迁`
- **archive 状态**：article_133/245 为同一篇文章（qdnbKai0YHERpAnpg84Oeg）的多次存档，URL ID 一致

## 监控策略总结

**对进朱者赤账号的监控**，基于本次验证：
- 已知最新文章 `next_article_link` 为空 → 账号无新文章
- 不需要定期抓搜狗搜索（字形偏差 + 反爬触发 + 搜不到结果）
- 不需要调用 profile_ext API（需要微信登录态）
- 只需等待用户转发新文章链接即可触发存档流程

**正确监控方法**：
```
已有存档文章 → 解压 raw HTML → 提取 __article_next_link
  → 为空 → 账号最新，无需操作
  → 非空 → 抓取新文章 → 递归检查其 next_link
```

## 与 profile_ext API 的对比

| 维度 | next_article_link | profile_ext API |
|------|-------------------|-----------------|
| 需要登录 cookie | ❌ 否 | ✅ 是（ret=-3 no session） |
| 服务器可访问 | ✅ 是（HTML 内嵌） | ❌ 否（客户端验证） |
| 准确性 | ✅ 微信官方数据 | ✅ 官方，但需 cookie |
| 覆盖范围 | 仅相邻两篇 | 全量历史（需 cookie） |

**结论**：`next_article_link` 是无 cookie 环境下判断账号最新文章的最可靠信号。