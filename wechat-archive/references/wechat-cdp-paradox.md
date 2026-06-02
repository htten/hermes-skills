# 微信 CDP 浏览器 paradox：curl 成功 vs CDP 拦截

## 现象

| 方式 | 结果 |
|------|------|
| CDP 导航 Edge 浏览器 → `mp.weixin.qq.com/s/ID` | ❌ 环境异常验证墙 |
| curl + 完整浏览器 UA → 同 URL | ✅ 成功抓取 |

## 根因分析

### 不是 IP/TLS 指纹/浏览器真实性问题

- 同一出口 IP（SSH 跳板），curl 成功
- Edge 浏览器 TLS 指纹是真实的 Windows 证书链
- wechat_archive.py（curl）能成功，说明不需要真实浏览器

### 行为检测才是分水岭

微信不只在 TCP/TLS 层做设备指纹检测，还在 HTTP 请求里埋了端到端签名逻辑：
- 正常浏览：微信客户端内置签名算法随请求发出
- CDP 导航：Edge 发起请求，但**缺少微信客户端行为特征**
- curl 裸爬（UA 完整）：微信判断"可能是真实用户禁用了 JS"，走宽松通道

**行为特征缺失**（CDP 独有）：
- 鼠标移动轨迹（加速/减速曲线）
- 键盘输入时序（非均匀间隔）
- 滚动行为（有惯性）
- 标签页切换顺序
- `navigator.webdriver = true`（CDP/Puppeteer/Selenium 通用标志）

### curl 成功的合理解释

wechat_archive.py 加上完整浏览器 UA + Accept-Encoding: br 后能成功，说明：
1. 验证主要基于 HTTP header（UA、Accept-Encoding）
2. 不依赖 JS 渲染结果（curl 完全没有 JS 执行）
3. 微信对"不完整但 UA 正确"的请求走了宽松通道，而不是对"完整浏览器"的直接信任

## 教训

- **CDP browser ≠ 绕过反爬的银弹** — 真实浏览器在自动化控制下反而更容易被行为分析识别
- **裸爬的 UA 完整性是关键** — 不是真实浏览器，而是请求看起来像从真实浏览器发出的
- **验证与 JS 渲染无关** — 微信的检测在 HTTP 层独立执行，不需要 JS 执行来完成检测

## 结论

如果要绑过微信反爬，靠谱路径是：
1. **完整浏览器 UA**（已验证：wechat_archive.py 方案）
2. **TLS 指纹正确**（requests/curl 的指纹会被识别）
3. **行为特征**（当前无解，CDP 方案不适用）

不要用 CDP 控制真实浏览器去抓微信文章——既慢又会被拦截。直接用 curl + 完整 UA 是最可靠的方案。