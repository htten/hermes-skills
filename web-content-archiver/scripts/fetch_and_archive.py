#!/usr/bin/env python3
"""
Web Content Archiver - Fetch, save, and analyze web pages.
Usage: python fetch_and_archive.py <url> [--output-dir ~/web_archives]
"""

import argparse
import json
import os
import re
import sys
import html as html_module
from pathlib import Path
from urllib.parse import urlparse

import subprocess


def fetch_page(url: str, output_path: str) -> str:
    """Fetch page with full MicroMessenger UA (avoids WeChat device fingerprint)."""
    ua = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36 "
        "MicroMessenger/7.0.20.1780(0x6700703F);WindowsWechat(0x64010000) NetType/WIFI WebP/0.4.1 Trombone/None/None"
    )
    cmd = [
        "curl", "-s", "-L", "--max-time", "20",
        "-A", ua,
        "-H", "Accept-Encoding: gzip, deflate, br",
        "-H", "Accept-Language: zh-CN,zh;q=0.9,en;q=0.8",
        "-H", "Referer: https://mp.weixin.qq.com/",
        "-o", output_path, url
    ]
    subprocess.run(cmd, check=True)
    with open(output_path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def extract_metadata_from_plaintext(text: str) -> tuple[str, str, str]:
    """Extract title/nickname/date from camoufox plain text fallback output.
    Expected format (lines):
      标题（第一行大字）
      公众号名-副标题
      日期 时分 时区
      标题重复
      ...
    Returns: (title, nickname, pub_date) — any field may be Unknown.
    """
    lines = text.split('\n')
    # Strip empty/blank lines at start
    content_lines = [l.strip() for l in lines if l.strip()]

    title = "Unknown"
    nick = "Unknown"
    pub_date = ""

    if content_lines:
        title = content_lines[0]

    if len(content_lines) > 1:
        # Second line often "公众号名-副标题" or "公众号名"
        raw_nick = content_lines[1]
        # Split on common separators; take first segment as nickname
        for sep in ['-', '—', '–', '|', '：', ':']:
            if sep in raw_nick:
                nick = raw_nick.split(sep)[0].strip()
                break
        else:
            nick = raw_nick

    # Date pattern: "2026年5月20日 23:59 北京" or similar
    date_pat = re.search(
        r'(\d{4}年\d{1,2}月\d{1,2}日\s+\d{1,2}:\d{2}(?:\s+\S+)?)',
        text
    )
    if date_pat:
        pub_date = date_pat.group(1)

    return title, nick, pub_date


def _fetch_page_camoufox_async(url: str, output_path: str) -> str:
    """Fetch via camoufox anti-fingerprint browser (needs system Python 3.13 with camoufox installed).
    The active venv (.venv) may not have camoufox — use /usr/bin/python3.13 as the interpreter."""
    import subprocess, tempfile, shlex
    tmp = tempfile.NamedTemporaryFile(suffix=".py", mode="w", delete=False)
    tmp_path = tmp.name
    tmp.write(f"""
import asyncio, re
from camoufox import AsyncCamoufox, DefaultAddons

URL = {repr(url)}

def _looks_like_verification_page(text):
    if not text or len(text) > 5000:
        return False
    keywords = ['环境异常', '请完成验证', '验证', 'wappoc_appmsgcaptcha', 'secitptpage', '未登录', '请在微信中打开']
    return any(k in text for k in keywords)

def _extract_js_content(html):
    m = re.search(r'<div[^>]+id="js_content"[^>]*>(.*?)</div>', html, re.DOTALL)
    if not m:
        return ''
    text = re.sub(r'<[^>]+>', ' ', m.group(1))
    # Inside the f-string template: r'\s+' here (1 backslash in source)
    # → writes r'\s+' to temp file (1 backslash) → subprocess sees 3-char regex matching whitespace
    return re.sub(r'\s+', ' ', text).strip()

async def t():
    cf = AsyncCamoufox(headless=True, exclude_addons=list(DefaultAddons), os='linux')
    await cf.start()
    page = await cf.browser.new_page()
    await page.set_viewport_size({{'width': 390, 'height': 844}})
    await page.goto(URL, timeout=60000)
    try:
        await page.wait_for_load_state('networkidle', timeout=60000)
    except Exception:
        await page.wait_for_load_state('domcontentloaded', timeout=30000)
    content = await page.inner_text('body')
    # L2 fallback: inner_text may return verification prompt; raw HTML embeds full js_content
    if _looks_like_verification_page(content):
        html = await page.content()
        extracted = _extract_js_content(html)
        if extracted and len(extracted) > 200:
            content = extracted
    await cf.browser.close()
    print(content, end='', flush=True)

asyncio.run(t())
""")
    tmp.close()
    try:
        result = subprocess.run(["/usr/bin/python3.13", tmp_path], capture_output=True, text=True, timeout=60)
    finally:
        Path(tmp_path).unlink(missing_ok=True)
    if result.returncode != 0:
        raise RuntimeError(f"camoufox exited with code {result.returncode}: {result.stderr}")
    content = result.stdout
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)
    return content


def _fetch_page_cloakbrowser_docker(url: str, output_path: str) -> str:
    """Fetch via CloakBrowser Docker (stealth Chromium, Playwright API).
    Falls back to camoufox when Docker is unavailable."""
    import subprocess, shlex
    script = f"""
import re
from cloakbrowser import launch
browser = launch(headless=True)
page = browser.new_page()
resp = page.goto({repr(url)}, timeout=60000)
print('STATUS:', resp.status)
try:
    page.wait_for_load_state('networkidle', timeout=60000)
except Exception:
    page.wait_for_load_state('domcontentloaded', timeout=30000)

def _looks_like_verification_page(text):
    if not text or len(text) > 5000:
        return False
    keywords = ['环境异常', '请完成验证', '验证', 'wappoc_appmsgcaptcha', 'secitptpage', '未登录', '请在微信中打开']
    return any(k in text for k in keywords)

def _extract_js_content(html):
    m = re.search(r'<div[^>]+id="js_content"[^>]*>(.*?)</div>', html, re.DOTALL)
    if not m:
        return ''
    text = re.sub(r'<[^>]+>', ' ', m.group(1))
    # Inside the f-string template: r'\s+' here (1 backslash in source)
    # → writes r'\s+' to temp file → subprocess sees 3-char regex matching whitespace
    return re.sub(r'\s+', ' ', text).strip()

content = page.inner_text('body')
# L2 fallback: inner_text may return verification prompt; raw HTML embeds full js_content
if _looks_like_verification_page(content):
    html = page.content()
    extracted = _extract_js_content(html)
    if extracted and len(extracted) > 200:
        content = extracted
print('CONTENT_LEN:', len(content))
print('---CONTENT---')
print(content, end='', flush=True)
browser.close()
"""
    result = subprocess.run(
        ["docker", "run", "--rm", "cloakhq/cloakbrowser", "python3", "-c", script],
        capture_output=True, text=True, timeout=90
    )
    if result.returncode != 0:
        raise RuntimeError(f"CloakBrowser Docker exited with code {result.returncode}: {result.stderr}")
    # Parse STATUS and CONTENT_LEN from stdout
    stdout = result.stdout
    status = None
    content = ""
    for line in stdout.split('\n'):
        if line.startswith('STATUS:'):
            status = line.split(':', 1)[1].strip()
        elif line.startswith('CONTENT_LEN:'):
            pass  # just for reference
        elif line.startswith('---CONTENT---'):
            content = '\n'.join(stdout.split('\n')[stdout.split('\n').index(line)+1:])
            break
    if not content:
        content = stdout  # fallback: use entire stdout
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)
    return content


def _fetch_page_browser_use(url: str, output_path: str) -> str:
    """Fetch via browser-use (Playwright-based browser automation) + OpenCode Go LLM.
    browser-use uses real Chromium with authentic browser fingerprinting,
    useful as a first-priority fallback for WeChat articles.
    LLM: OpenCode Go (https://opencode.ai/zen/go/v1/chat/completions), model kimi-k2.6."""
    import subprocess, tempfile, os
    # OpenCode Go API credentials (read from env; set OPENCODE_API_KEY, or browser-use path will fail and fall back to camoufox / curl)
    OPENCODE_API_KEY = os.environ.get("OPENCODE_API_KEY", "")
    OPENCODE_BASE_URL = "https://opencode.ai/zen/go/v1"
    OPENCODE_MODEL = "kimi-k2.6"  # OpenCode Go tier, $10/mo, 5750 req/week

    tmp = tempfile.NamedTemporaryFile(suffix=".py", mode="w", delete=False)
    tmp_path = tmp.name
    tmp.write(f"""
import asyncio
import os
from browser_use import Agent, Browser
from browser_use.llm.openai.chat import ChatOpenAI

async def main():
    llm = ChatOpenAI(
        model="{OPENCODE_MODEL}",
        api_key="{OPENCODE_API_KEY}",
        base_url="{OPENCODE_BASE_URL}",
    )
    browser = Browser(enable_default_extensions=False)
    # IMPORTANT: fail fast on WeChat CAPTCHA — do NOT attempt solve, exit immediately.
    # Detection keywords: tcaptcha, wappoc, 去验证, 验证, captcha, slider, 滑动
    # When detected: print __CAPTCHA_FAIL__ and exit.
    agent = Agent(
        task='Navigate to this URL and return the full page text content. '
             'IMPORTANT: If you encounter any WeChat verification page (look for '
             'tcaptcha, wappoc_appmsgcaptcha, "去验证", "滑动验证", "人机验证", '
             'id="js_verify", id="tcaptcha_drag_button", or any CAPTCHA/slider UI), '
             'print the exact string __CAPTCHA_FAIL__ and exit immediately without '
             'attempting to solve it. Do not wait, do not retry, do not try to solve. '
             'Exit now and let the next fallback handler take over. '
             'URL: {url}',
        llm=llm,
        browser=browser,
    )
    result = await agent.run()
    content = str(result)
    print(content, end='', flush=True)

asyncio.run(main())
""")
    tmp.close()
    try:
        result = subprocess.run(
            ["/home/htten/.hermes/venv-browser-use/bin/python", tmp_path],
            capture_output=True, text=True, timeout=300
        )
    finally:
        Path(tmp_path).unlink(missing_ok=True)
    if result.returncode != 0:
        raise RuntimeError(f"browser-use exited with code {result.returncode}: {result.stderr}")
    content = result.stdout
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)
    return content


def extract_wechat_content(raw_html: str) -> tuple[str, str, str]:
    """Extract WeChat article content using div balancing.
    Returns: (content_html, title, nickname)
    """
    # --- Title extraction (most reliable first) ---
    title = "Unknown"
    for pat in [
        r'<h1[^>]*class="rich_media_title[^"]*"[^>]*>(.*?)</h1>',
        r'<h2[^>]*class="rich_media_title[^"]*"[^>]*>(.*?)</h2>',
    ]:
        m = re.search(pat, raw_html, re.DOTALL)
        if m:
            title = re.sub(r'<[^>]+>', '', m.group(1)).strip()
            break

    if title == "Unknown":
        t = re.search(r'var msg_title = [\'"](.+?)[\'"]', raw_html)
        if t:
            title = html_module.unescape(t.group(1))

    if title == "Unknown":
        t = re.search(r'<meta property="og:title" content="([^"]+)"', raw_html)
        if t:
            title = html_module.unescape(t.group(1))

    if title == "Unknown":
        t = re.search(r'<title>(.*?)</title>', raw_html, re.DOTALL)
        if t:
            title = html_module.unescape(t.group(1)).strip()

    # --- Nickname ---
    nick = "Unknown"
    n = re.search(r'var nickname = htmlDecode\("(.+?)"\);', raw_html)
    if n:
        nick = html_module.unescape(n.group(1))

    # --- Content extraction with div balancing ---
    # Always use re.search() for div tag — .find() fails on multi-line divs
    # Verified 2026-05-17: article_021 .find() returned -1, re.search() found it
    tag_match = re.search(r'<div[^>]+id="js_content"[^>]*>', raw_html)
    if not tag_match:
        return "", title, nick
    start = tag_match.end()
    pos, open_count, close_count = start, 0, 0
    L = len(raw_html)
    while pos < L:
        if raw_html[pos:pos+4] == '<div' and raw_html[pos+4] in ' >\n\t':
            open_count += 1; pos += 4; continue
        if raw_html[pos:pos+6] == '</div>':
            close_count += 1; pos += 6
            if close_count > open_count:
                pos -= 6
                break
            continue
        pos += 1
    content_html = raw_html[start:pos]
    return content_html, title, nick


def extract_generic_content(raw_html: str) -> tuple[str, str, str]:
    """Fallback for non-WeChat pages."""
    title = "Unknown"
    t = re.search(r'<title>(.*?)</title>', raw_html, re.DOTALL)
    if t:
        title = html_module.unescape(t.group(1)).strip()

    # Try article/main tags
    m = re.search(r'<article[^>]*>(.*?)</article>', raw_html, re.DOTALL)
    if m:
        return m.group(1), title, "Unknown"

    m = re.search(r'<main[^>]*>(.*?)</main>', raw_html, re.DOTALL)
    if m:
        return m.group(1), title, "Unknown"

    m = re.search(r'<body[^>]*>(.*?)</body>', raw_html, re.DOTALL)
    if m:
        return m.group(1), title, "Unknown"

    return raw_html, title, "Unknown"


def extract_content(raw_html: str, url: str) -> tuple[str, str, str, str]:
    """Extract main content from HTML. Supports WeChat articles.
    Returns: (content_html, clean_text, title, nickname)
    """
    if "mp.weixin.qq.com" in url:
        content_html, title, nick = extract_wechat_content(raw_html)
    else:
        content_html, title, nick = extract_generic_content(raw_html)

    # Strip tags for clean text
    text = re.sub(r'<[^>]+>', '\n', content_html)
    text = html_module.unescape(text)
    lines = [l.strip() for l in text.split('\n') if l.strip()]
    clean_text = '\n'.join(lines)
    return content_html, clean_text, title, nick


def generate_frontmatter(url: str, title: str, nick: str, pub_date: str, article_id: str) -> str:
    """Generate YAML frontmatter for the clean text file."""
    from datetime import datetime, timezone
    archived_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    slug = slugify_title(title)
    frontmatter_lines = [
        "---",
        f"source: wechat",
        f"pubDate: {pub_date}",
        f"url: {url}",
        f"archivedAt: {archived_at}",
        f"articleId: {article_id}",
        "---",
        "",
        f"# {title}",
        f"*{nick}*",
        "",
    ]
    return "\n".join(frontmatter_lines)


def slugify_title(title: str) -> str:
    """Generate ASCII-only slug from title, removing Chinese chars."""
    import re
    # Remove non-ASCII (Chinese, emoji, etc.)
    slug = re.sub(r'[^\x00-\x7F]', '', title)
    # Remove non-word chars, collapse spaces
    slug = re.sub(r'[^\w\s]', '', slug)
    slug = re.sub(r'\s+', '_', slug.strip()).lower()
    return slug[:30] or "article"


def generate_clean_html(content_html: str, title: str) -> str:
    """Generate a readable single-file HTML with basic styling."""
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>
body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; max-width: 800px; margin: 40px auto; padding: 20px; line-height: 1.8; color: #333; background: #fff; }}
h1 {{ font-size: 22px; margin-bottom: 20px; color: #0F4C81; border-bottom: 2px solid #0F4C81; padding-bottom: 10px; }}
h2 {{ font-size: 18px; margin-top: 30px; color: #0F4C81; }}
blockquote {{ background: #f7f7f7; border-left: 4px solid #0F4C81; padding: 1em; margin: 1em 0; border-radius: 6px; }}
code {{ background: #f4f4f4; padding: 2px 6px; border-radius: 3px; font-family: monospace; font-size: 0.9em; }}
pre {{ background: #1e1e1e; color: #d4d4d4; padding: 16px; border-radius: 6px; overflow-x: auto; font-size: 14px; line-height: 1.5; }}
img {{ max-width: 100%; height: auto; }}
section {{ margin-bottom: 1em; }}
</style>
</head>
<body>
<article>
{content_html}
</article>
</body>
</html>"""


def analyze(content_html: str, raw_html: str, url: str, title: str, nick: str) -> dict:
    """Analyze images, code, links, ads."""
    # --- Images (deduplicated) ---
    img_tags = re.findall(r'<img[^>]*>', content_html)
    img_urls = []
    seen_imgs = set()
    for img in img_tags:
        for attr in ['data-src', 'src']:
            match = re.search(rf'{attr}=["\']([^"\']+)["\']', img)
            if match:
                url_val = match.group(1)
                if url_val not in seen_imgs and not url_val.startswith('data:'):
                    seen_imgs.add(url_val)
                    img_urls.append(url_val)
                break

    # Fallback: full-file mmbiz scan if content_html yields 0
    if len(img_urls) == 0:
        mmbiz = re.findall(r'https://mmbiz\.qpic\.cn/[^"\s\')]+', raw_html)
        for u in mmbiz:
            if u not in seen_imgs:
                seen_imgs.add(u)
                img_urls.append(u)

    # --- Links (deduplicated) ---
    a_tags = re.findall(r'<a[^>]*>.*?</a>', content_html, re.DOTALL)
    links = []
    seen_links = set()
    for a in a_tags:
        href = re.search(r'href=["\']([^"\']+)["\']', a)
        text = re.sub(r'<[^>]+>', '', a)
        if href:
            url_val = href.group(1)
            if url_val not in seen_links:
                seen_links.add(url_val)
                links.append({"url": url_val, "text": text.strip()[:50]})

    # --- Code blocks ---
    code_tags = re.findall(r'<code[^>]*>.*?</code>', content_html, re.DOTALL)
    pre_tags = re.findall(r'<pre[^>]*>.*?</pre>', content_html, re.DOTALL)
    code_samples = [re.sub(r'<[^>]+>', '', c)[:40] for c in code_tags[:10]]

    # --- Ads detection — tiered ---
    ad_third_party = ['广告', '推广', '赞助商', '商务合作', '优惠刵', '派单', '抖音快手']
    ad_self_promo = ['关注公众号', '历史文章', '后台回复', '推荐阅读', '点击下方']
    ad_platform = ['阅读原文', '赞赏', '打赏', '喜欢作者']

    scan_target = content_html + raw_html[:50000]
    found_third = [kw for kw in ad_third_party if kw in scan_target]
    found_self = [kw for kw in ad_self_promo if kw in scan_target]
    found_plat = [kw for kw in ad_platform if kw in scan_target]

    return {
        "title": title,
        "source_url": url,
        "source_nickname": nick,
        "raw_html_size": len(raw_html),
        "content_html_size": len(content_html),
        "images": {"count": len(img_urls), "urls": img_urls[:20]},
        "links": {"count": len(links), "extracted": links[:20]},
        "code_blocks": {"count": len(code_tags) + len(pre_tags), "samples": code_samples},
        "ads_check": {
            "third_party": {"found": found_third, "has": len(found_third) > 0},
            "self_promo": {"found": found_self, "has": len(found_self) > 0},
            "platform": {"found": found_plat, "has": len(found_plat) > 0},
            "conclusion": (
                "未发现明显广告" if not (found_third or found_self or found_plat)
                else f"三方商业: {found_third}; 自推广: {found_self}; 平台功能: {found_plat}"
            )
        },
        "text_stats": {"char_count": len(re.sub(r'<[^>]+>', '', content_html)), "line_count": len(content_html.split('\n'))}
    }


def save_files(base_path: str, raw_html: str, clean_text: str, clean_html: str, analysis: dict, article_id: str = "", pub_date: str = ""):
    """Save all artifacts. clean_text gets frontmatter header."""
    os.makedirs(os.path.dirname(base_path) or ".", exist_ok=True)
    with open(f"{base_path}_raw.html", "w", encoding="utf-8") as f:
        f.write(raw_html)

    # Add frontmatter to clean text
    frontmatter = generate_frontmatter(
        url=analysis["source_url"],
        title=analysis["title"],
        nick=analysis["source_nickname"],
        pub_date=pub_date,
        article_id=article_id
    )
    with open(f"{base_path}_clean.txt", "w", encoding="utf-8") as f:
        f.write(frontmatter + clean_text)

    with open(f"{base_path}.html", "w", encoding="utf-8") as f:
        f.write(clean_html)
    with open(f"{base_path}_analysis.json", "w", encoding="utf-8") as f:
        json.dump(analysis, f, ensure_ascii=False, indent=2)


def main():
    parser = argparse.ArgumentParser(description="Fetch and archive web content")
    parser.add_argument("url", help="Target URL")
    parser.add_argument("--output-dir", default="~/web_archives", help="Output directory")
    parser.add_argument("--id", help="Custom ID for filenames")
    parser.add_argument("--article-id", default="", help="Article ID for frontmatter (e.g. article_026)")
    args = parser.parse_args()

    out_dir = os.path.expanduser(args.output_dir)
    os.makedirs(out_dir, exist_ok=True)

    # Generate ID from URL or custom
    if args.id:
        file_id = args.id
    else:
        parsed = urlparse(args.url)
        path_part = parsed.path.strip("/").replace("/", "_")[-30:] or "index"
        file_id = f"{parsed.netloc}_{path_part}"

    raw_path = os.path.join(out_dir, f"{file_id}_raw.html")

    print(f"🔍 Fetching {args.url} ...")
    raw_html = fetch_page(args.url, raw_path)
    print(f"   Raw HTML: {len(raw_html):,} bytes")

    # WeChat article fetching — priority: browser-use (real Chromium) > camoufox > CloakBrowser > curl
    # browser-use handles device fingerprint + JS rendering + MCP in one pass
    # curl is last resort (HTTP header-level only, fails on device fingerprint blocks)
    via_browser_use = False
    via_camoufox = False
    via_cloakbrowser = False
    via_curl = False

    if "mp.weixin.qq.com" in args.url:
        if 'id="js_content"' not in raw_html:
            # Primary: browser-use (real Chromium, authentic fingerprint)
            import warnings
            warnings.warn("js_content missing — trying browser-use first")
            try:
                raw_html = _fetch_page_browser_use(args.url, raw_path)
                via_browser_use = True
                # Fail fast: if browser-use hit CAPTCHA, skip to next fallback immediately
                if "__CAPTCHA_FAIL__" in raw_html:
                    warnings.warn("browser-use hit CAPTCHA (fail-fast) — skipping to camoufox")
                    via_browser_use = False
                    raw_html = None  # will trigger next handler below
                else:
                    print(f"   browser-use: {len(raw_html):,} bytes")
            except Exception as e:
                warnings.warn(f"browser-use failed: {e}")
                raw_html = None

            # If browser-use hit CAPTCHA or failed, try next handler
            if raw_html is None:
                # Secondary: camoufox (C++ fingerprint engine)
                try:
                    raw_html = _fetch_page_camoufox_async(args.url, raw_path)
                    via_camoufox = True
                    print(f"   camoufox: {len(raw_html):,} bytes")
                except Exception as e2:
                    warnings.warn(f"camoufox failed: {e2}")
                    # Third: CloakBrowser Docker (stealth Chromium)
                    try:
                        raw_html = _fetch_page_cloakbrowser_docker(args.url, raw_path)
                        via_cloakbrowser = True
                        print(f"   CloakBrowser Docker: {len(raw_html):,} bytes")
                    except Exception as e3:
                        warnings.warn(f"CloakBrowser Docker failed: {e3}")
                        # Last resort: curl + MicroMessenger UA (header-level only, low success rate)
                        try:
                            raw_html = fetch_page(args.url, raw_path)
                            via_curl = True
                            print(f"   curl (MicroMessenger UA): {len(raw_html):,} bytes")
                        except Exception as e4:
                            warnings.warn(f"curl fallback also failed: {e4}")

    # If all fetchers failed or hit CAPTCHA, raw_html is still None — abort
    if raw_html is None:
        raise RuntimeError(f"All fetchers failed or hit CAPTCHA for {args.url}")

    print("✏️  Extracting content ...")
    pub_date = ""
    if via_camoufox or via_cloakbrowser or (via_browser_use and raw_html is not None):
        # All three return plain text — no HTML structure, use as-is
        content_html = ""
        clean_text = raw_html
        title, nick, pub_date = extract_metadata_from_plaintext(raw_html)
    else:
        content_html, clean_text, title, nick = extract_content(raw_html, args.url)
        pub_date = ""
    print(f"   Title: {title}")
    print(f"   Source: {nick}")
    print(f"   Pub date: {pub_date or '(unknown)'}")
    print(f"   Clean text: {len(clean_text):,} chars, {len(clean_text.split(chr(10)))} lines")

    print("📊 Analyzing ...")
    analysis = analyze(content_html, raw_html, args.url, title, nick)

    print("🎨 Generating clean HTML ...")
    if via_camoufox or via_cloakbrowser or via_browser_use:
        # Plain text → wrap as <pre> for readability
        clean_html = f"<!DOCTYPE html>\n<html lang='zh-CN'>\n<head>\n<meta charset='UTF-8'>\n<title>{title}</title>\n<style>\nbody {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; max-width: 800px; margin: 40px auto; padding: 20px; line-height: 1.8; color: #333; }}\npre {{ white-space: pre-wrap; word-break: break-word; }}\n</style>\n</head>\n<body>\n<h1>{title}</h1>\n<p><em>{nick}</em>{' · ' + pub_date if pub_date else ''}</p>\n<pre>{clean_text}</pre>\n</body>\n</html>"
    else:
        clean_html = generate_clean_html(content_html, title)

    base_path = os.path.join(out_dir, file_id)
    save_files(base_path, raw_html, clean_text, clean_html, analysis, article_id=args.article_id, pub_date=pub_date)

    print(f"\n✅ Saved to {out_dir}:")
    print(f"   {file_id}_raw.html")
    print(f"   {file_id}.html          (styled, readable)")
    print(f"   {file_id}_clean.txt")
    print(f"   {file_id}_analysis.json")
    print(f"\n📈 Analysis:")
    print(f"   Title: {analysis['title']}")
    print(f"   Source: {analysis['source_nickname']}")
    print(f"   Images: {analysis['images']['count']}")
    print(f"   Links: {analysis['links']['count']}")
    print(f"   Code blocks: {analysis['code_blocks']['count']}")
    print(f"   Ads: {analysis['ads_check']['conclusion']}")


if __name__ == "__main__":
    main()
