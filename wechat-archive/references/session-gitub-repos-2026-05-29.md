# 本 session GitHub Repo 速查

## fangpin/lark-agent-bridge
- URL: https://github.com/fangpin/lark-agent-bridge
- Stars: ~少量
- 定位: 飞书/ Lark 机器人，桥接本地 Claude Code / Cursor Agent 到飞书聊天界面
- 协议: 未知
- **结论**: 属于"本地 agent 桥接到飞书"方向，与之前看的 Channel Bridge（云端 Serverless）不同。用户若有飞书+本地 agent 场景可关注。

---

## HKUDS/CLI-Anything
- URL: https://github.com/HKUDS/CLI-Anything
- Stars: 41,236 | Forks: 3,903
- 语言: Python ≥3.10
- 定位: 为任意软件生成 AI Agent 可调用的 CLI 封装，7-phase 生成流水线
- 支持: Claude Code / Pi / OpenClaw / OpenCode / Codex 等 15+ 平台
- Hub生态: `pip install cli-anything-hub` → `cli-hub install <name>` 浏览安装已有 CLI
- **结论**: 有落地场景（OpenClaw 用户 + 桌面软件调用需求），41K Stars。**目前无具体任务，暂观望。**

---

## Lum1104/Understand-Anything
- URL: https://github.com/Lum1104/Understand-Anything
- Stars: 44,407 | Forks: 3,550
- 语言: TypeScript
- 定位: 代码库 → 交互式知识图谱，multi-agent pipeline（6个 specialized agents）
- 命令: `/understand` `/understand-dashboard` `/understand-chat` `/understand-diff`
- 技术: Tree-sitter（结构化）+ LLM（语义）混合
- **结论**: 功能与 **CodeGraph MCP 重叠**（两者都做代码索引+图谱）。44K Stars，视觉效果 impress。**目前无具体任务，暂观望。**

---

## CloakHQ/CloakBrowser
- URL: https://github.com/CloakHQ/CloakBrowser
- Stars: 22,381 | Forks: 1,781
- 语言: Python / JavaScript
- 定位: 源码级 C++ 补丁 stealth Chromium，Playwright 原生替代，58个指纹补丁
- 关键优势: reCAPTCHA v3 分数 0.9（人类水平），Playwright API 原生支持
- **结论**: **wechat-archive 潜在第三层 fallback**，待 camoufox Subtype B 失败时优先测试。有具体使用场景价值。

---

## 工具关联关系

```
CodeGraph MCP (已完成 home 目录全量索引)
    ↓ 功能重叠（代码索引+图谱）
Understand-Anything (44K Stars) ← 同类，无需落地
CLI-Anything (41K Stars) ← 已有 OpenClaw 插件市场，可关注
    ↓ 功能互补（深度反爬）
CloakBrowser (22K Stars) ← wechat-archive 备选 fallback
    ↓ 同类竞争
camoufox (Firefox/C++ 指纹) ← 当前主力 fallback
```

## 经验教训

GitHub repo 分析不需要存档 4 文件，只存档 2 文件（HTML + README.txt）到 `~/wiki/sources/article_NNN_github_<repo>.*`。