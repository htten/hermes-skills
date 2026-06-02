# High-Quality WeChat Technical Article Structure

This reference documents the article structure pattern that consistently passes quality gates for production-grade technical content on WeChat MP.

## The Pattern (6-Section Architecture)

Derived from analyzing top-performing Chinese technical articles (e.g., IM architecture deep-dives, production system case studies).

### 1. Problem Statement (问题先行)

**Do NOT start with features or tutorials.** Start with why this is hard in production.

Structure:
- Hook: A real failure story or surprising cost (e.g., "朋友两周后关掉了Agent")
- The gap: What looks simple in demo but breaks in production
- The 5 production pain points (bulleted, each with a bold lead)

Example leads:
- "费用是隐性的"
- "幻觉是危险的"
- "工具是臃肿的"
- "状态是集中的"
- "故障是盲目的"

### 2. Semantic Definitions (语义定义)

Before diving into solutions, clarify what you are actually building. Use a comparison table.

| 模式 | 语义 | 优点 | 风险 |
|------|------|------|------|
| 模式A | ... | ... | ... |
| 模式B | ... | ... | ... |

This prevents architecture discussions from drifting.

### 3. Architecture Layering (架构分层)

Present components as a table with two columns: **组件 | 职责**.

Rules:
- 4-6 components max per architecture
- Each component name is a noun (router, gateway, orchestrator, store)
- Each responsibility is a single sentence with a verb
- Add a "为什么一定要解耦" subsection with before/after contrast

### 4. Data Model Design (数据模型)

Include actual code/schema, but as **design skeletons** not full implementations:

- SQL CREATE TABLE with 5-8 columns max
- YAML config snippets with comments
- Markdown分层示例 (SOUL.md / TASK.md / CONTEXT.md)

After each code block, add a **设计要点** bullet list (3-4 bullets).

### 5. Safety Boundaries (安全边界)

Don't just say "add read-only mode." Present a zero-trust permission model:

- 默认只读
- 写操作需二次确认
- 可逆操作先备份
- 时间窗口限制

For each boundary, explain the production incident that justifies it.

### 6. Observability (监控运营)

End with a metrics table:

| 指标 | 说明 | 告警阈值 |
|------|------|----------|
| metric_name | description | threshold |

Then add cost analysis guidance:
- 哪个任务是成本大户
- 哪个工具被调用最多次
- 哪个模型性价比最差

## Quality Red Flags (用户反复拒绝的原因)

These patterns consistently trigger "没有价值和深度不够":

1. **Feature listing without problem framing** — "我有三个场景" reads like a product manual
2. **No data or specific numbers** — "成本下降很多" is vague; "从3000降到800" is credible
3. **No architecture diagram/table** — walls of text without structural visualization
4. **No code or config** — pure prose feels shallow for technical audiences
5. **No production incident stories** — "我曾经因为没做这一步..." creates trust
6. **Generic conclusions** — "总之很有用" vs "插件是功能，架构是能力"

## Applying the Humanizer Skill

After drafting the structured article, run a humanizer pass:

1. Remove AI signposting ("让我们深入探讨", "首先")
2. Replace "is a testament to" with simple copulas
3. Add one personal anecdote per major section
4. Vary sentence length: short punchy sentences mixed with longer explanatory ones
5. Include a moment of uncertainty ("I don't know how to feel about this")

## CTA Design

Effective CTAs for WeChat MP:
- Offer a downloadable template/config/diagram
- Ask a specific question in comments (not "欢迎交流")
- Use keyword replies: "回复'架构图'获取本文设计图"
