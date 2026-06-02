# ArchiveBox Admin API Findings

## 凭证
- 地址：`http://192.168.2.80:8000`
- 账号：`htten` / `htten_JK83Xi`（case-sensitive）

## 登录（requests session）

```python
import requests, re

session = requests.Session()
r1 = session.get("http://192.168.2.80:8000/admin/login/")
csrf_token = re.search(r'csrfmiddlewaretoken.*?value="([^"]+)"', r1.text).group(1)
session.post(
    "http://192.168.2.80:8000/admin/login/",
    data={"username": "htten", "password": "htten_JK83Xi",
          "csrfmiddlewaretoken": csrf_token, "next": "/admin/"},
    headers={"Referer": "http://192.168.2.80:8000/admin/login/"},
    allow_redirects=True
)
# 验证：r.text 应含 "Links | Index | ArchiveBox"
```

## 添加 Snapshot（表单提交）

```python
r = session.get("http://192.168.2.80:8000/admin/core/snapshot/add/")
csrf = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', r.text).group(1)
r2 = session.post(
    "http://192.168.2.80:8000/admin/core/snapshot/add/",
    data={"url": "https://mp.weixin.qq.com/s/...",
          "parser": "chrome", "depth": "0",
          "csrfmiddlewaretoken": csrf},
    headers={"Referer": "http://192.168.2.80:8000/admin/core/snapshot/add/"},
    allow_redirects=True
)
# 返回 302 看似成功，但必须检查是否真正入库
```

## 验证入库

```python
r3 = session.get("http://192.168.2.80:8000/admin/core/snapshot/?o=-1")
snap_urls = re.findall(r'value="(https://mp\.weixin\.qq\.com/s/[^"]+)"', r3.text)
print("入库URL列表:", list(set(snap_urls)))
```

## 静默失败模式（2026-05-26）

ArchiveBox 服务器无法访问目标 URL 时：
- POST 返回 302（Location: `/add/`）—— 看似成功
- 但 `/admin/core/snapshot/?o=-1` 中**无新 URL**
- 公网 index 页也无新 URL

这是 ArchiveBox 的静默失败——crawler 拿不到内容，但不报错。

## 公网索引页

- 公开索引：`http://192.168.2.80:8000/public/`
- 管理后台：`http://192.168.2.80:8000/admin/`