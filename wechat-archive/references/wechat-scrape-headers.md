# 微信文章抓取 HTTP Headers 参考

## 完整浏览器 UA（MicroMessenger 模式）

微信 UA 检测只认完整字串，不需要真实浏览器。必须包含 `MicroMessenger/7.0` 版本号和 WindowsWechat 标识：

```
Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 MicroMessenger/7.0.20.1780(0x6700703F);WindowsWechat(0x64010000) NetType/WIFI WebP/0.4.1 Trombone/None/None
```

## 完整请求头字典

```python
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 MicroMessenger/7.0.20.1780(0x6700703F);WindowsWechat(0x64010000) NetType/WIFI WebP/0.4.1 Trombone/None/None",
    "Accept-Encoding": "gzip, deflate, br",      # 必须含 br，微信返回 brotli 压缩
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8", # 中文优先
    "Referer": "https://mp.weixin.qq.com/",
    "Connection": "keep-alive",
}
```

## 已知问题

- UA 太简陋（如简单 curl UA）→ 302 跳转到设备指纹验证页 → 抓不到正文
- 缺少 `Accept-Encoding: br` → 无法解压 brotli 响应 → 存储压缩后的垃圾数据
- 文章 URL ID 可含 `_` 和 `-`（如 `_6arcLuFOSa-kX6SXnUBfA`）→ 正则要用 `[a-zA-Z0-9_-]+`
