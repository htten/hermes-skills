# hermes-skills

Two skills for [Hermes Agent](https://hermes-agent.nousresearch.com/docs), battle-tested for WeChat article archiving and general web content extraction.

## Skills

| Skill | Purpose | Stack |
|------|---------|------|
| [`wechat-archive/`](./wechat-archive/) | Archive WeChat MP articles (mp.weixin.qq.com) with anti-detection fallback chain | Python, Camoufox, browser-use, curl |
| [`web-content-archiver/`](./web-content-archiver/) | General URL → Markdown archiver with completeness checks | Python, requests, BeautifulSoup |

Both skills are designed for **offline-first** work in network-restricted environments (verified against DNS pollution / ISP MITM).

## Install

```bash
# 1. Clone
git clone https://github.com/htten/hermes-skills.git /tmp/hermes-skills
cd /tmp/hermes-skills

# 2. Install
bash install.sh

# 3. (Optional) Set OpenCode Go API key for browser-use LLM fallback
export OPENCODE_API_KEY="<your key from https://opencode.ai/zen/go/>"
# Skip if you only need camoufox/curl fallback chain
```

`install.sh`:
- Checks Python ≥ 3.11
- Checks `~/.hermes/` exists
- Copies both skills to `~/.hermes/skills/`
- Runs `sanity_check.sh` to verify

## Verify

```bash
bash ~/.hermes/skills/wechat-archive/tests/sanity_check.sh
bash ~/.hermes/skills/web-content-archiver/tests/sanity_check.sh
```

## Network notes

Both skills are designed for **DNS-polluted / MITM-active networks** (e.g. mainland China ISPs).

- WeChat anti-detection chain: `curl (UA) → browser-use (CDP) → camoufox (real Chromium fingerprint)`
- WeChat stop rule: **one attempt per host per run** (avoid account ban)
- GitHub access: requires `/etc/hosts` override or DoH (see `wechat-archive/references/network.md`)

## Provenance

These skills were extracted from `~/.hermes/skills/` after weeks of use archiving WeChat articles on a Debian 13 host behind a strict ISP. 14+ known bugs and pitfalls are documented inline in each `SKILL.md`.

## License

MIT
