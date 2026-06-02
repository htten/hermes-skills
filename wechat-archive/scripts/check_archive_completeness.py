#!/usr/bin/env python3
"""
抓取完整性自检脚本（2026-06-01 新增）

执行时机：wechat 抓取任务完成后 / agent 报告"抓取失败"前必跑
目的：强制 agent 不要在 inner_text 返回验证提示时就报失败

检查项：
1. 4 文件是否齐全（raw.html / clean.txt / analysis.json / styled.html 或 localized.html）
2. clean.txt 是否包含验证提示文案（如果是 = 抓取失败，需要切 page.content 重抓）
3. clean.txt 字数 < 500（可能是截断/验证页）
4. raw.html 是否包含 id="js_content"（如果 inner_text 失败但 raw.html 有 js_content，agent 漏了 L2 fallback）

用法：
    python3 check_archive_completeness.py <article_id>
    # 例：python3 check_archive_completeness.py article_253
"""
import re
import sys
from pathlib import Path

VERIFICATION_KEYWORDS = [
    "环境异常", "请完成验证", "wappoc_appmsgcaptcha",
    "secitptpage", "未登录", "请在微信中打开", "未知错误，请稍后再试"
]

MIN_CONTENT_CHARS = 500  # 低于此字数认为截断或验证页


def check_archive(article_id: str) -> int:
    """Check archive completeness.

    Accepts BOTH short form (article_254) and long form (article_254_topic_account).
    Glob pattern matches `article_id*` then filters to exact boundary (next char must
    be `_` or `.`) to avoid false matches like article_2540 when input is article_254.
    """
    sources_dir = Path.home() / "wiki" / "sources"
    candidates = list(sources_dir.glob(f"{article_id}*"))
    # Boundary filter: next char after article_id must be `_` (long form) or `.` (styled file)
    matches = [
        c for c in candidates
        if len(c.name) == len(article_id) or c.name[len(article_id)] in ('_', '.')
    ]

    if not matches:
        print(f"❌ FAIL: 找不到 {article_id} 任何文件")
        return 1

    # 找 4 个核心文件
    raw_html = next((p for p in matches if p.name.endswith("_raw.html")), None)
    clean_txt = next((p for p in matches if p.name.endswith("_clean.txt")), None)
    analysis_json = next((p for p in matches if p.name.endswith("_analysis.json")), None)
    styled_html = next(
        (p for p in matches if p.name.endswith(".html") and not p.name.endswith("_raw.html")),
        None
    )

    issues = []
    fixes = []

    # 1. 4 文件齐全性
    missing = []
    if not raw_html: missing.append("raw.html")
    if not clean_txt: missing.append("clean.txt")
    if not analysis_json: missing.append("analysis.json")
    if not styled_html: missing.append("styled.html/localized.html")
    if missing:
        issues.append(f"4 文件不齐全，缺: {', '.join(missing)}")

    # 2. clean.txt 包含验证提示文案
    if clean_txt:
        text = clean_txt.read_text(encoding="utf-8", errors="ignore")
        for kw in VERIFICATION_KEYWORDS:
            if kw in text:
                issues.append(f"clean.txt 包含验证提示文案 '{kw}'")
                fixes.append(
                    f"  → agent 用了 inner_text 拿到验证页就停了。"
                    f" 正确做法：raw_html 存在且含 js_content → 切 L2 提取。"
                    f" 重跑：fetch_and_archive.py {article_id.split('_')[1]} 即可，"
                    f" 脚本已自动 fallback。"
                )
                break

        # 3. 字数检查
        cn_chars = len(re.findall(r"[\u4e00-\u9fff]", text))
        if cn_chars < MIN_CONTENT_CHARS:
            issues.append(f"clean.txt 仅 {cn_chars} 个中文字符（阈值 {MIN_CONTENT_CHARS}）")
            fixes.append("  → 可能是截断/验证页/短文章。检查 raw.html 是否有完整 js_content。")

    # 4. raw.html 包含 js_content 但 clean.txt 看起来是验证页
    if raw_html and clean_txt:
        raw = raw_html.read_text(encoding="utf-8", errors="ignore")
        if 'id="js_content"' in raw and any(kw in clean_txt.read_text(encoding="utf-8", errors="ignore") for kw in VERIFICATION_KEYWORDS):
            issues.append("raw.html 含 js_content 但 clean.txt 是验证页文案 = L2 fallback 漏跑")
            fixes.append(
                "  → 严重违规：原始 HTML 有完整正文但 agent 没用。"
                f" 修复：跑 extract_from_raw.py {raw_html.name} 重新生成 clean.txt"
            )

    # 输出报告
    print(f"=== {article_id} 自检报告 ===\n")
    if not issues:
        print("✅ PASS: 4 文件齐全，clean.txt 不含验证提示，字数正常")
        return 0

    print(f"❌ FAIL: 发现 {len(issues)} 个问题：\n")
    for i, issue in enumerate(issues, 1):
        print(f"  {i}. {issue}")
    if fixes:
        print("\n修复建议：")
        for fix in fixes:
            print(fix)
    return 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("用法: python3 check_archive_completeness.py <article_id>")
        print("例:   python3 check_archive_completeness.py article_253")
        sys.exit(2)
    sys.exit(check_archive(sys.argv[1]))
