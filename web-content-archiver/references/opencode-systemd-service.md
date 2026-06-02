# OpenCode Web systemd Service

## 场景

在服务器上设置 OpenCode Web 开机自启，绑定 `127.0.0.1:4096`（仅本机访问，安全）。

## 前提条件

找到 OpenCode 二进制路径：
```bash
find ~ -name "opencode" -type f 2>/dev/null
# 通常在: /home/<user>/.opencode/bin/opencode
```

## Service 文件

路径：`~/.config/systemd/user/opencode-web.service`

```ini
[Unit]
Description=OpenCode Web

[Service]
ExecStart=/home/htten/.opencode/bin/opencode web --hostname 127.0.0.1 --port 4096
Restart=always
RestartSec=5
Environment=PATH=/usr/local/bin:/usr/bin:/bin
Environment=OPENCODE_SERVER_PASSWORD=<your-password>

[Install]
WantedBy=default.target
```

**注意：**
- 使用 `--hostname` 而非 `--host`（`opencode web --help` 显示参数名）
- 用户级 systemd 使用 `--user` 标志，不需要 sudo
- `OPENCODE_SERVER_PASSWORD` 设置访问密码（不设置则无认证）

## 启用步骤

```bash
# 1. 重载 systemd
systemctl --user daemon-reload

# 2. 启用开机自启
systemctl --user enable opencode-web

# 3. 启动服务
systemctl --user start opencode-web

# 4. 检查状态
systemctl --user status opencode-web

# 5. 重启（如修改了 service 文件）
systemctl --user restart opencode-web
```

## 验证

```bash
# 检查是否运行
systemctl --user status opencode-web
# 期望: Active: active (running)

# 测试访问（本地）
curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:4096/
# 期望: 401（需要密码）或 200（如无密码）
```

## 故障排除

### 服务启动失败 (exit-code)
```bash
# 查看详细日志
journalctl --user -u opencode-web -n 50

# 手动运行命令测试
/home/htten/.opencode/bin/opencode web --hostname 127.0.0.1 --port 4096
```

### 常见错误
- `status=127` — 二进制路径错误，检查 `ExecStart` 路径
- `status=1/FAILURE` — 参数错误，确认用 `--hostname` 而非 `--host`

## 来源

本 Reference 来源于 2026-05-17 session，为 htten 配置 opencode-web 时创建。