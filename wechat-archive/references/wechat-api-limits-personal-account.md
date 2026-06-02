# 微信个人订阅号 API 发布权限说明

**结论：个人订阅号（未认证）不支持任何官方 API 发布接口。**

## 账号类型与 API 权限对照

| 账号类型 | `draft/add` | `freepublish/submit` | 素材管理 | 账号认证 |
|---------|-------------|---------------------|---------|---------|
| **服务号（企业认证）** | ✅ | ✅ | ✅ | ✅ |
| **订阅号（已认证，300元/年）** | ❌ | ❌ | 部分 | ✅ |
| **个人订阅号（未认证）** | ❌ | ❌ | ❌ | ❌ |

## 验证结果

调用 `freepublish/submit` 和 `draft/add` 均返回错误码 `48001`，含义：

> `48001`: "api unauthorized hint: [xxx] hints: [req_id: xxx]"
> （该 API 不支持当前账号类型）

**根因：这两个接口属于服务号 API 范畴，不对订阅号开放。**

- `article_007`（微信服务号官方 API 文档）中包含 `draft/add` 和 `freepublish/submit` 接口定义
- 同一份文档，个人订阅号调用返回 48001

## lobehub wechat-article-publisher 验证

GitHub 项目 `lobehub/skill` 中的 `wechat-article-publisher-skill` 封装的是标准微信官方 API（`draft/add`、`freepublish/submit`），**不能绕过个人订阅号的权限限制**。

## 已知案例

- **HTTEN（个人订阅号）**：`freepublish` 返回 48001，API 发布接口全 404
- **lobehub wechat-article-publisher**：标准官方 API 封装，同一账号类型下同样无效

## 实际可行方案

1. **手动后台操作** — 免费，当前可用方式
2. **微信认证（300元/年）** — 升级后是否解锁订阅号 API 存疑（微信对不同类型账号 API 限制复杂）
3. **注册服务号** — 企业主体，API 全解锁，但需要营业执照或资质证书
4. **第三方工具（lobehub / AlexLaoBai）** — 同样是官方 API 封装，依赖相同账号权限

## 关键结论

微信**不存在**个人订阅号可用的 API 发布接口。任何调用 `draft/add`、`freepublish/submit` 的工具，在个人订阅号下都会返回 48001，与工具实现无关。
