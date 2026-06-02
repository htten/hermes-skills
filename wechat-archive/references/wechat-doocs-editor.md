# Doocs 微信 Markdown 编辑器速查（2026-05-26）

**地址：** `http://192.168.2.80:58080/`（本地架设，开源项目）

## 渲染机制

Doocs 使用**纯 inline style + CSS 变量**，无 class 名。

```html
<section style="
  --md-primary-color: #0F4C81;
  text-align: left;
  line-height: 1.75;
  font-family: -apple-system-font, BlinkMacSystemFont, Helvetica Neue, PingFang SC, Hiragino Sans GB, Microsoft YaHei UI, Microsoft YaHei, Arial, sans-serif;
  font-size: 16px;
">
  <h2 data-heading="true" style="--md-primary-color: #0F4C81; ...; display: table; padding: 0 0.2em; margin: 4em auto 2em; color: #fff; background: var(--md-primary-color); ...">标题</h2>
  <p style="--md-primary-color: #0F4C81; ...; margin: 1.5em 8px; letter-spacing: 0.1em; color: hsl(var(--foreground))">正文</p>
</section>
```

## 关键样式

| 元素 | 样式 |
|------|------|
| 标题 h2 | `background: var(--md-primary-color)` (蓝色 `#0F4C81`) + 白色 + 居中 + `display: table` |
| 段落 p | `margin: 1.5em 8px; letter-spacing: 0.1em;` |
| 外层 | `--md-primary-color: #0F4C81` CSS 变量 |
| 字重 | `hsl(var(--foreground))` — 依赖 CSS 变量，微信可能失效 |

## ⚠️ 兼容性警告

Doocs 预览区渲染正常，但以下样式在**微信草稿箱**可能失效：

1. `hsl(var(--foreground))` — CSS 变量引用，复制到微信后变透明/黑色
2. `var(--md-primary-color)` — 同上
3. `letter-spacing: 0.1em` on `<p>` — 与 wechat-paragraph-rendering.md 结论矛盾

**实测 Doocs 输出结构（预览区）：**
- 所有元素带重复的内联 style（`--md-primary-color` 等）
- `<p>` 直接带 `margin: 1.5em 8px; letter-spacing: 0.1em`
- 与成功方案 `section 外层 + p margin: 0 0 24px` 结构不同

**验证方法：** 复制 Doocs 输出的 HTML 到微信草稿箱，检查手机端渲染。

## Doocs 作为工具的定位

- **优点：** 实时预览、Markdown 编辑、代码高亮、图片上传一体化 Web UI
- **缺点：** 输出含 CSS 变量依赖，直接复制到微信可能渲染失效
- **建议：** Doocs 作为排版参考/验证工具，最终 HTML 仍需按 `wechat-paragraph-rendering.md` 规范清理后推送

## 相关文件

- `references/wechat-paragraph-rendering.md` — 微信草稿箱段落渲染结论（成功方案）
- `social-media/mp-article-format/SKILL.md` — 排版 skill（含联用规范）