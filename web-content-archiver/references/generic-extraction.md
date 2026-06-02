# Generic Web Extraction Reference

## GitHub Repository Extraction

GitHub pages are heavily JS-rendered. `curl` only gets the server-rendered HTML shell, but for repositories this is usually sufficient — README and file list are in the initial HTML.

### README Extraction

Try patterns in this order:
```python
readme_html = ""
for pat in [
    r'<article[^>]*data-testid="readme"[^>]*>(.*?)</article>',
    r'<div[^>]*data-target="readme-toc\.content"[^>]*>(.*?)</div>\s*</div>\s*</div>\s*</article>',
    r'<div[^>]*class="Box-body readme[^"]*"[^>]*>(.*?)</div>\s*</div>',
]:
    m = re.search(pat, raw_html, re.DOTALL)
    if m:
        readme_html = m.group(1)
        break
# Final fallback: any <article>
if not readme_html:
    m = re.search(r'<article[^>]*>(.*?)</article>', raw_html, re.DOTALL)
    if m:
        readme_html = m.group(1)
```

### Metadata Extraction

```python
# Title from <title>
title = html.unescape(re.sub(r'<[^>]+>', '', re.search(r'<title>(.+?)</title>', raw_html, re.DOTALL).group(1))).strip()

# Description from <p class="f4 my-3"> or meta
desc = ""
m = re.search(r'<p class="f4 my-3"[^>]*>(.*?)</p>', raw_html, re.DOTALL)
if m:
    desc = re.sub(r'<[^>]+>', '', m.group(1)).strip()
if not desc:
    m = re.search(r'<meta name="description" content="([^"]+)"', raw_html)
    if m:
        desc = html.unescape(m.group(1))
```

### File List Extraction

```python
files = []
# Pattern 1: react-directory-row rows
rows = re.findall(r'<tr[^>]*class="[^"]*react-directory-row[^"]*"[^>]*>(.*?)</tr>', raw_html, re.DOTALL)
for row in rows:
    nm = re.search(r'title="([^"]+)"', row)
    lk = re.search(r'href="(/user/repo/blob/[^"]+)"', row)  # adjust user/repo
    if nm:
        files.append({"name": nm.group(1), "path": "https://github.com" + lk.group(1) if lk else ""})

# Pattern 2: fallback link extraction
if not files:
    links = re.findall(r'<a[^>]*href="(/user/repo/blob/[^"]+)"[^>]*title="([^"]+)"', raw_html)
    for path, name in links:
        files.append({"name": name, "path": "https://github.com" + path})
```

### Code Blocks & Links

```python
# Code in <pre> within README
code_blocks = re.findall(r'<pre[^>]*>(.*?)</pre>', readme_html or raw_html, re.DOTALL)

# External links (exclude github.com itself)
links = []
for href, anchor in re.findall(r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', readme_html or raw_html, re.DOTALL):
    if href.startswith('http') and 'github.com' not in href:
        text = re.sub(r'<[^>]+>', '', anchor).strip()
        links.append({"url": href, "text": text[:80]})

# Images (mostly shields badges)
img_urls = [u for u in re.findall(r'<img[^>]*src="([^"]+)"[^>]*>', readme_html or raw_html) if u.startswith('http')]
img_urls = list(dict.fromkeys(img_urls))
```

### Security Audit Checklist (for skill installation)

Before installing any code from a GitHub repo:

1. **List repo contents** via GitHub API: `https://api.github.com/repos/{owner}/{repo}/contents/`
2. **Check scripts/** and hooks/ directories for malicious code
3. **Read package.json** (if exists) for suspicious dependencies or scripts
4. **Check .opencode/plugins/**, .claude-plugin/, .codex-plugin/ for plugin code
5. **Safe patterns**: local file reads, version bumps, git operations
6. **Danger patterns**: network requests, shell commands with `rm -rf`, encoded/obfuscated code
7. **If unverifiable**: skip and report to user

## Generic Article Extraction

For non-GitHub, non-WeChat pages:

1. Try `<article>` tag
2. Try `<main>` tag
3. Try `<div class="post-content">` / `<div class="entry-content">`
4. Use largest text block heuristic

```python
# Largest text block heuristic
from bs4 import BeautifulSoup  # if available
soup = BeautifulSoup(raw_html, 'lxml')
candidates = []
for tag in soup.find_all(['article', 'main', 'div']):
    text = tag.get_text(strip=True)
    if len(text) > 500:
        candidates.append((len(text), text, str(tag)))
candidates.sort(reverse=True)
if candidates:
    content_html = candidates[0][2]
```
