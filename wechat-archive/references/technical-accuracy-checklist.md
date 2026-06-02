# Technical Accuracy Checklist for WeChat MP Articles

## Rule

Before finalizing any article containing installation commands, CLI usage, or API references, verify them against the actual upstream docs or the user's known environment.

## Corrected Cases (Session History)

| Article | Wrong Command | Correct Command | Source |
|---------|--------------|-----------------|--------|
| Hermes Agent 深度使用报告 | `pip install hermes-agent` | `uv tool install hermes-agent` or source install (`git clone` + `uv pip install -e .`) | User corrected: "pip install 不是官方方式" |

## Verification Protocol

1. **PyPI check** — Does `pip install <package>` actually resolve to the intended project? Many tools (especially AI/Agent frameworks) do NOT publish to PyPI or use a different package name.
2. **Official docs check** — Search the project's README or official docs for the canonical installation command.
3. **User environment check** — Does the user already have the tool installed? What method did they use? (e.g., this user installs Hermes via `uv tool install`, never `pip`)
4. **Version check** — Does the command work with the current version? Flags and subcommands change between versions.

## If Unsure

1. Remove the specific command and replace with a generic description (e.g., "按项目官方文档安装")
2. Search the web or the user's environment to confirm the exact command
3. Flag the line for the user to verify before publishing

## Never Fabricate

Common failure modes:
- Inventing `pip install <tool>` when the project does not publish to PyPI
- Referencing tools or flags that do not exist in the current version
- Citing API endpoints or parameters without checking the official documentation
