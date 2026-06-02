#!/usr/bin/env python3
"""
verify_actionables — 验证工具/框架/方法/模型是否真实存在

纯验证工具，不调 LLM API，只查 GitHub + arXiv 免费接口。

用法：
  python3 verify_actionables.py Ctx2Skill Self-play CL-bench GPT-4.1
  python3 verify_actionables.py "LangChain" "AutoGen" "DSPy"
  python3 verify_actionables.py -i tools.txt    # 从文件读取名称列表
  python3 verify_actionables.py -q LangChain    # 静默模式（只输出 JSON）
"""

import argparse
import json
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import quote


def verify_github(name: str) -> dict:
    query = quote(name)
    url = f"https://api.github.com/search/repositories?q={query}+in:name&per_page=3"
    try:
        req = Request(url, headers={"Accept": "application/vnd.github.v3+json", "User-Agent": "hermes-agent"})
        with urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())
            items = data.get("items", [])
            if items:
                top = items[0]
                return {
                    "found": True,
                    "repo": top["full_name"],
                    "stars": top.get("stargazers_count", 0),
                    "url": top["html_url"],
                    "description": (top.get("description") or "")[:120],
                }
            return {"found": False}
    except Exception as e:
        return {"found": False, "error": str(e)}


def verify_arxiv(name: str) -> dict:
    query = quote(name)
    url = f"https://export.arxiv.org/api/query?search_query=all:{query}&max_results=3"
    try:
        req = Request(url, headers={"Accept": "application/atom+xml", "User-Agent": "hermes-agent"})
        with urlopen(req, timeout=10) as resp:
            import re
            content = resp.read().decode()
            entries = re.findall(r"<entry>.*?</entry>", content, re.DOTALL)
            papers = []
            for entry in entries[:3]:
                title = re.search(r"<title>(.*?)</title>", entry)
                if title:
                    papers.append(title.group(1).strip().replace("\n", " ")[:100])
            if papers:
                return {"found": True, "papers": papers}
            return {"found": False}
    except Exception:
        return {"found": False}


def verify_hermes(name: str) -> dict:
    """检查 ~/.claude/skills/ 里有没有同名 skill。"""
    skills_dir = Path.home() / ".claude" / "skills"
    if not skills_dir.exists():
        return {"found": False}
    for skill_dir in skills_dir.iterdir():
        if skill_dir.is_dir() and name.lower() in skill_dir.name.lower():
            return {"found": True, "path": str(skill_dir)}
    return {"found": False}


def verify(name: str, quiet: bool = False) -> dict:
    gh = verify_github(name)
    arxiv = verify_arxiv(name)
    hermes = verify_hermes(name)

    sources = []
    if gh.get("found"):
        sources.append(f"GitHub [{gh['repo']}] ⭐{gh['stars']}")
    if arxiv.get("found"):
        papers = ", ".join(f'"{p[:60]}..."' for p in arxiv["papers"][:2])
        sources.append(f"arXiv: {papers}")
    if hermes.get("found"):
        sources.append(f"Hermes Skill")

    result = {"name": name, "real": bool(sources), "sources": sources}

    if not quiet:
        status = "✅" if sources else "❌"
        print(f"{status} {name}")
        for s in sources:
            print(f"   {s}")

    time.sleep(0.3)  # 避免 GitHub 限速
    return result


def main():
    parser = argparse.ArgumentParser(description="验证工具/框架/方法/模型是否存在")
    parser.add_argument("names", nargs="*", help="要验证的名称（可多个）")
    parser.add_argument("--input", "-i", help="从文件读取名称列表（每行一个）")
    parser.add_argument("--quiet", "-q", action="store_true", help="只输出结果，不打印详情")
    args = parser.parse_args()

    names = []
    if args.input:
        names += [line.strip() for line in Path(args.input).read_text().splitlines() if line.strip()]
    names += [n.strip() for n in args.names if n.strip()]

    if not names:
        print("用法：python3 verify_actionables.py LangChain DSPy Ctx2Skill")
        print("     python3 verify_actionables.py -i tools.txt")
        sys.exit(1)

    results = []
    for name in names:
        r = verify(name, quiet=args.quiet)
        results.append(r)

    real_count = sum(1 for r in results if r["real"])
    print(f"\n汇总：{real_count}/{len(results)} 验证到公开来源", file=sys.stderr)
    print(json.dumps({"results": results, "real_count": real_count, "total": len(results)}, ensure_ascii=False))


if __name__ == "__main__":
    main()