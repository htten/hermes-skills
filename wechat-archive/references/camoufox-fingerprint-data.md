# Camoufox 指纹测试数据（2026-05-26 实测）

## 文章 185：OpenClaw Cron 定时任务
URL: `https://mp.weixin.qq.com/s/yYvYGFx3MeZc6qYK6oJcaw`

### Linux 指纹（当前推荐配置）
```json
{
  "UA": "Mozilla/5.0 (X11; Linux x86_64; rv:135.0) Gecko/20100101 Firefox/135.0",
  "Platform": "Linux x86_64",
  "HardwareConcurrency": 12,
  "Language": "en-US",
  "Screen": "2624x1476",
  "ColorDepth": 24,
  "TouchPoints": 0
}
```
HTTP 200，js_content 185,711 字符，正文 1,531 字 ✅

### 关键发现
1. **`navigator.language` 固定为 `en-US`**：`locale="zh-CN"` 参数只影响 `Intl` API（日期/数字格式化），不改变 JS `navigator.language` 属性。对中文正文抓取无影响。
2. **UA/Platform 一致性原则**：Linux UA + Linux Platform ✅ 一致。无需特别伪装，诚实匹配运行环境即可。
3. **WebGL 在无头环境返回 `none`**：这是正常行为，不影响微信检测通过。
4. **正文 1,531 字**：文章 185 内容较短（产品介绍级），正文无折叠截断。

### 文章 184 指纹（对比）
```json
{
  "UA": "Mozilla/5.0 (X11; Linux x86_64; rv:135.0) Gecko/20100101 Firefox/135.0",
  "Platform": "Linux x86_64",
  "HardwareConcurrency": 8,
  "Language": "en-US",
  "Screen": "3072x1728",
  "WebGL": "none (none)"
}
```
HTTP 200，js_content 184,957 字符，正文 20,307 字 ✅

### 结论
- `os="linux"` + `exclude_addons=list(DefaultAddons)` = 稳定通过微信设备指纹检测
- 文章 184（20K字长文）和文章 185（1.5K字短文）均一次成功
- 不要手动设置 Win32/macOS，诚实匹配环境即可