# AsyncCamoufox 直接调用模式（2026-05-29 实测）

## 结论

**直接用 `/usr/bin/python3` + `AsyncCamoufox` 比 subprocess + tempfile 模式更简洁可靠。**

```python
#!/usr/bin/env python3
import asyncio
from camoufox import AsyncCamoufox, DefaultAddons

async def fetch_wechat(url: str) -> tuple[str, str]:
    cf = AsyncCamoufox(headless=True, exclude_addons=list(DefaultAddons), os="linux")
    await cf.start()
    page = await cf.browser.new_page()
    await page.set_viewport_size({"width": 390, "height": 844})
    await page.goto(url, timeout=20000)
    await page.wait_for_load_state('networkidle', timeout=20000)
    title = await page.title()
    content = await page.inner_text('body')
    await cf.browser.close()
    return title, content

title, content = asyncio.run(fetch_wechat("https://mp.weixin.qq.com/s/iwCCEbBnKvsAA3NQ2sTm3g"))
print(f"[TITLE] {title}")
print(f"[LENGTH] {len(content)}")
```

## 关键参数（已验证 2026-05-29）

| 参数 | 值 | 说明 |
|------|---|------|
| headless | True | 无头模式 |
| exclude_addons | `list(DefaultAddons)` | 绕过 manifest.json 错误 |
| os | "linux" | 诚实匹配运行环境 |
| viewport | 390x844 | 移动端视口，正文提取更完整 |
| wait_for_load_state | `networkidle` | 必须等 JS 懒加载全部执行完成；`domcontentloaded` 会截断（5,478 vs 10,185 字） |
| timeout | 20000ms | 20秒超时 |

## 验证命令

```bash
# 验证 camoufox 可导入
/usr/bin/python3 -c "from camoufox import AsyncCamoufox; print('ok')"

# 验证 camoufox-reverse-mcp（若用 MCP 工具）
/usr/bin/python3 -c "from camoufox_reverse_mcp import server; print('OK')"
```

## 与 fetch_and_archive.py 的关系

- `fetch_and_archive.py` 是**完整存档流水线**（curl → 检测 → camoufox fallback → 4文件输出）
- `AsyncCamoufox` 直接调用是**快速单篇抓取**模式，适合已判断需要 camoufox 的场景
- 本 session：微信文章链接 → 直接用 AsyncCamoufox → 直接存档 .md（不经过 fetch_and_archive.py 的 4 文件流水线）

## 本 session 新增存档

- article_032: 《从 0 搭建 Cowrie 蜜罐，并分析真实 SSH 攻击日志》
- 公众号: Original sewer（攻防自留地）
- 评分: ★★★★（实战细节 + 真实攻击日志，可入选题池）
- 关键内容: Cowrie 搭建步骤 + 真实攻击行为分析（公钥后门、挖矿木马、弱口令爆破统计）