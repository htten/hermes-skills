# 工具验证工作流

## 核心教训（2026-05-24）

**错误的方案**：让 LLM 从文章中提取工具/框架名称 → 10+ 次 API 调用，幻觉风险高，还需要 API key。

**正确的方案**：
1. 我直接在对话中读 `article_*.txt` → 提取工具/框架/方法名称
2. 用 `verify_actionables.py` 查 GitHub/arXiv → 验证真实性
3. 全程**零 LLM API 调用**，零 API key 依赖

## 工作流定义

```
存档 article_XXX
  → 我读 txt，直接告诉你提取结果（"文章提到的工具：Tailscale、WireGuard..."）
  → 你把名称发给我
  → 我调 verify_actionables.py 验证
  → 汇总报告（真实 / 疑似虚构）
```

## verify_actionables.py 不需要 API key

只调用 GitHub Search API + arXiv API，两个都是免费公开接口，不需要任何认证。

## 为什么不用 LLM 做提取

LLM 生成 JSON 的问题：
1. JSON 中的 `{` `}` 与 Python `.format()` 冲突（已修复用 `string.Template`，但仍是雷区）
2. LLM 提取可能遗漏、虚构或张冠李戴
3. 我读原文直接告诉你，比强制 LLM 生成 JSON 更准确、更快

## 已验证的真实工具库

| 工具 | Stars | 来源 |
|------|-------|------|
| Tailscale | 31,876 | GitHub |
| WireGuard | 754 | GitHub |
| Fail2Ban | 17,821 | GitHub |
| UFW | 46 | GitHub |
| Debian | 225 | GitHub |
| Ctx2Skill | 223 | GitHub + arXiv |
| CL-bench | 553 | GitHub + arXiv |
| LangChain | 137,479 | GitHub |