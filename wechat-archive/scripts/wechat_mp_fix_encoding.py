#!/usr/bin/env python3
"""
Fix WeChat MP draft encoding issue by converting non-ASCII chars to HTML entities.

Problem: WeChat draft/add API mishandles UTF-8 Chinese, causing mojibake.
Solution: Convert all non-ASCII characters to numeric HTML entities (&#<code>;).

Usage:
    python3 wechat_mp_fix_encoding.py article.html [draft.json]
"""

import sys
import re
import json


def html_entity_encode(text: str) -> str:
    """Convert non-ASCII characters to numeric HTML entities."""
    return ''.join(
        f'&#{ord(ch)};' if ord(ch) > 127 else ch
        for ch in text
    )


def prepare_wechat_html(raw_html: str) -> str:
    """Clean HTML content for WeChat MP draft API."""
    html = re.sub(r'<style>.*?</style>', '', raw_html, flags=re.DOTALL)
    html = re.sub(r'<script>.*?</script>', '', html, flags=re.DOTALL)
    html = re.sub(r'<div', '<section', html)
    html = re.sub(r'</div>', '</section>', html)
    html = re.sub(r'\s+class="[^"]*"', '', html)
    html = re.sub(r'\s+id="[^"]*"', '', html)
    html = re.sub(r'\s+style="[^"]*"', '', html)
    return html


def extract_body(html: str) -> str:
    """Extract body content from full HTML document."""
    body_match = re.search(r'<body[^>]*>(.*?)</body>', html, re.DOTALL)
    if body_match:
        return body_match.group(1).strip()
    html = re.sub(r'<head>.*?</head>', '', html, flags=re.DOTALL)
    html = re.sub(r'</?html[^>]*>', '', html)
    html = re.sub(r'</?head[^>]*>', '', html)
    return html.strip()


def extract_title(html: str) -> str:
    """Extract title from HTML."""
    title_match = re.search(r'<title>(.*?)</title>', html, re.DOTALL)
    return title_match.group(1).strip() if title_match else "Untitled"


def fix_article_for_wechat(input_path: str, output_path: str = None) -> dict:
    """
    Read an HTML article, preprocess for WeChat MP, and encode non-ASCII chars.
    Returns the draft payload dict.
    """
    with open(input_path, 'r', encoding='utf-8') as f:
        raw_html = f.read()

    title = extract_title(raw_html)
    body_html = extract_body(raw_html)
    prepared = prepare_wechat_html(body_html)
    encoded_content = html_entity_encode(prepared)
    encoded_title = html_entity_encode(title)

    payload = {
        "articles": [{
            "title": encoded_title,
            "author": "Agent",
            "digest": "",
            "content": encoded_content,
            "content_source_url": "",
            "thumb_media_id": "",
            "need_open_comment": 1,
            "only_fans_can_comment": 0
        }]
    }

    if output_path:
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

    return payload


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} <input.html> [output.json]")
        sys.exit(1)

    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None

    payload = fix_article_for_wechat(input_file, output_file)
    print(f"Title: {payload['articles'][0]['title'][:80]}")
    print(f"Content length: {len(payload['articles'][0]['content'])} chars")
    if output_file:
        print(f"Saved to: {output_file}")
