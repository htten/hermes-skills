# 微信段落渲染结论（2026-05-26）

**来源文章：** article_174 vs article_175 vs article_170 排版对比实测

## 核心发现

微信草稿箱对 class 名**完全不识别**，两种主流方案均已验证失败：

| 方案 | 来源 | 验证结果 |
|------|------|----------|
| inline style（`margin: 1.5em 8px`） | article_171 | ❌ 段落叠在一起 |
| class写法（`p.p` + `section.container`） | article_175 | ❌ 段落完全不显示 |

**成功方案：** article_170 的外层 `section` + 内层 `<p style="margin: 0 0 24px">` 组合。

## 验证过程

### article_171（失败）
```html
<section style="font-size:16px;line-height:1.75">
  <p style="margin:1.5em 8px;letter-spacing:0.1em" class="p">段落内容</p>
</section>
```
→ 段落叠在一起，手机端显示异常

### article_175（失败）
```html
<section class="container">
  <p class="p">段落内容</p>
</section>
```
→ 段落完全不显示，class 被微信过滤

### article_170（成功）
```html
<section style="font-size:17px;line-height:2;color:#2d2d2d;word-break:break-word;letter-spacing:0.8px;">
  <p style="margin: 0 0 24px; font-size: 16px; line-height: 26px; color: #424B5D;">段落内容</p>
</section>
```
→ 段落间距正常显示 ✅

## 关键规则

1. **不要用 class** — 微信草稿箱不识别任何 class 名
2. **不要在 `<p>` 上用 padding-top/bottom** — 会导致段落消失
3. **用 `<p style="margin: 0 0 24px">`** — 段落间距正常显示
4. **外层 section 设置字号/行高/颜色** — `<p>` 只负责段落间距

## 错误写法（导致段落消失）

```html
<!-- ❌ padding-top/bottom 导致段落消失 -->
<p style="padding-top: 8px; padding-bottom: 8px; margin: 0; font-size: 16px; line-height: 26px; color: #424B5D;">

<!-- ❌ class 名微信不识别 -->
<section class="container">
  <p class="p">正文</p>
</section>

<!-- ❌ inline style 的 margin 写法微信不识别 -->
<p style="margin: 1.5em 8px; letter-spacing: 0.1em;">
```

## 正确写法

```html
<section style="font-size: 16px; color: #424B5D; line-height: 1.6; letter-spacing: 1px; word-spacing: 3px; word-break: break-word; font-family: Georgia, 'PingFang SC', Cambria, serif;">
  <p style="margin: 0 0 24px;">段落内容</p>
  <p style="margin: 0 0 24px;">第二段</p>
</section>
```

## 不要在 `<p>` 标签上加的属性

- `padding-top` / `padding-bottom` — 导致段落消失
- `word-spacing` / `letter-spacing` — 放在外层 section
- `font-family` — 放在外层 section
- `data-tool`、`data-pm-slice`、`data-website` — 微信内部追踪属性，不应出现

## 外层 section 样式模板

```html
<section style="
  font-size: 16px;
  color: #424B5D;
  line-height: 1.6;
  letter-spacing: 1px;
  word-spacing: 3px;
  word-break: break-word;
  font-family: Georgia, 'PingFang SC', Cambria, serif;
">
  [内容]
</section>
```

## 完整发布级 HTML 模板

```html
<section style="font-size: 16px; color: #424B5D; line-height: 1.6; word-spacing: 3px; letter-spacing: 1px; word-break: break-word; text-align: left; font-family: Georgia, 'PingFang SC', Cambria, serif; margin-top: 0; padding: 0;">
  <p style="margin: 0 0 24px;">第一段正文内容</p>
  <p style="margin: 0 0 24px;">第二段正文内容</p>

  <h2 style="font-size: 20px; font-weight: bold; color: #e7642b; margin: 28px 0 16px;">二级标题</h2>
  <p style="margin: 0 0 24px;">段落内容</p>

  <blockquote style="border-left: 3px solid rgba(0,0,0,0.4); padding: 10px 10px 10px 20px; margin: 12px 0; box-shadow: 0 1px 2px -2px rgba(0,0,0,.16),0 3px 6px 0 rgba(0,0,0,.12),0 5px 12px 4px rgba(0,0,0,.09);">
    <p style="margin: 0; font-size: 14px; line-height: 24px; color: #424B5D;">引用内容</p>
  </blockquote>

  <pre style="margin: 12px 0; border-radius: 5px; overflow-x: auto;"><code style="display: block; padding: 16px; background: #272822; color: #ddd; font-family: 'Courier New', Consolas, Monaco, Menlo, monospace; font-size: 13px; line-height: 1.6;">代码内容</code></pre>
</section>
```