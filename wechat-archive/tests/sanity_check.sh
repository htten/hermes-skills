#!/bin/bash
# wechat-archive sanity check
# 门禁规则：exit 1 → skill 不注册；exit 0 → 通过

set -e

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NAME="$(basename "$SKILL_DIR")"

echo "[$NAME] Sanity check..."

# 1. SKILL.md 存在
if [[ ! -f "$SKILL_DIR/SKILL.md" ]]; then
    echo "FAIL: SKILL.md not found"
    exit 1
fi

# 2. 核心脚本存在（scripts/ 下）
if [[ ! -d "$SKILL_DIR/scripts" ]]; then
    echo "FAIL: scripts/ directory missing"
    exit 1
fi

# 3. 依赖命令（wechat-archive 实际用到）
for cmd in curl python3; do
    if ! command -v "$cmd" &>/dev/null; then
        echo "FAIL: required command '$cmd' not found"
        exit 1
    fi
done

echo "[$NAME] PASS"
exit 0