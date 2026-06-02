# Docker 镜像拉取失败诊断与加速方案

> 来源会话: 2026-05-15 AudioMuse-AI 部署
> 问题: ghcr.io (GitHub Container Registry) 3.1GB 镜像下载反复超时

## 症状识别

| 现象 | 含义 |
|------|------|
| `failed to copy: read tcp ...: read: connection reset by peer` | 远端主动断开，大层传输超时 |
| 下载进度到 100+MB 后卡住/重置 | 连接不稳定，无断点续传 |
| `docker pull` 耗时 >10min 仍未完成 | 镜像过大或网络受限 |

## 诊断步骤

### 1. 评估镜像大小

```bash
# 通过 registry API 获取 manifest，计算总大小
curl -sL "https://ghcr.io/token?service=ghcr.io&scope=repository:OWNER/REPO:pull" \
  | grep -o '"token":"[^"]*"' | sed 's/.*:"//' | sed 's/"$//' \
  | xargs -I{} curl -s -H "Authorization: Bearer {}" \
    -H "Accept: application/vnd.oci.image.index.v1+json" \
    "https://ghcr.io/v2/OWNER/REPO/manifests/TAG"
```

然后获取具体 platform 的 manifest，累加 `size` 字段。

**AudioMuse-AI 实测**: `latest` amd64 约 **3.1 GB**。

### 2. 检查 registry-mirror 是否覆盖目标 registry

```bash
curl -sI "https://docker.1panel.live/v2/OWNER/REPO/manifests/TAG"
# 404 = 该 mirror 不代理 ghcr.io，只能直连
```

**关键认知**: 国内配置的 20+ mirrors 主要加速 **docker.io** (Docker Hub)，**不覆盖 ghcr.io / quay.io / k8s.gcr.io** 等第三方 registry。

### 3. 降低并发下载

```bash
sudo python3 -c "
import json
with open('/etc/docker/daemon.json', 'r') as f:
    d = json.load(f)
d['max-concurrent-downloads'] = 1
d['max-concurrent-uploads'] = 1
with open('/etc/docker/daemon.json', 'w') as f:
    json.dump(d, f, indent=2)
"
sudo systemctl reload docker
```

效果有限，对 ghcr.io 直连超时无本质改善。

## 可行方案（按优先级）

| 方案 | 条件 | 操作 |
|------|------|------|
| **A. 代理/VPN** | 有可用 HTTPS_PROXY | `export HTTPS_PROXY=http://proxy:port && docker pull ...` |
| **B. 异地机器导出** | 有能连 ghcr.io 的机器 | `docker pull ... && docker save -o tar && scp` |
| **C. skopeo 断点续传** | 可安装 skopeo | `skopeo copy --retry-times 5 docker://... dir:...` |
| **D. 夜间重试** | 无其他选择 | 网络低谷期 `docker pull`，拼概率 |

## 镜像导出/导入命令

```bash
# 能连 ghcr.io 的机器上
docker pull ghcr.io/neptunehub/audiomuse-ai:latest
docker save ghcr.io/neptunehub/audiomuse-ai:latest -o audiomuse-ai.tar
# 传输到目标机器...

# 目标机器上
docker load -i audiomuse-ai.tar
cd ~/audiomuse && docker compose up -d
```

## 已知大镜像清单（会话积累）

| 镜像 | 大小 | 来源 |
|------|------|------|
| ghcr.io/neptunehub/audiomuse-ai:latest | ~3.1 GB | GitHub Container Registry |
