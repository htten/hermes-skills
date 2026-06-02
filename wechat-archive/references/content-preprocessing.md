# WeChat MP Article HTML Preprocessing

When creating drafts via the WeChat MP API, the `content` field must be preprocessed to match WeChat's supported tag whitelist.

## Supported Tags

`p, br, section, h1-h6, ul, ol, li, strong, b, em, i, span, img, blockquote, pre, code, table, tr, td, th, a`

## Preprocessing Rules

1. **Strip `<style>` and `<script>` blocks entirely**
2. **Replace `<div>` with `<section>`** — `<div>` is not supported by WeChat
3. **Strip all `class`, `id`, and `style` attributes** — inline styles are stripped by WeChat
4. **Remove empty attributes after stripping**

## Python Preprocessing Code

```python
import re

def prepare_wechat_html(raw_html: str) -> str:
    """
    Clean HTML content for WeChat MP draft API.
    """
    # Remove style/script blocks
    html = re.sub(r'<style>.*?</style>', '', raw_html, flags=re.DOTALL)
    html = re.sub(r'<script>.*?</script>', '', html, flags=re.DOTALL)
    
    # Replace div with section
    html = re.sub(r'<div', '<section', html)
    html = re.sub(r'</div>', '</section>', html)
    
    # Strip class, id, style attributes
    html = re.sub(r'\s+class="[^"]*"', '', html)
    html = re.sub(r'\s+id="[^"]*"', '', html)
    html = re.sub(r'\s+style="[^"]*"', '', html)
    
    return html
```

## Full Pipeline (with body extraction)

```python
import re

with open('article.html', 'r', encoding='utf-8') as f:
    html = f.read()

# Extract body content
body_match = re.search(r'<body>(.*?)</body>', html, re.DOTALL)
content_html = body_match.group(1).strip() if body_match else html

# Apply WeChat preprocessing
content_html = re.sub(r'<style>.*?</style>', '', content_html, flags=re.DOTALL)
content_html = re.sub(r'<script>.*?</script>', '', content_html, flags=re.DOTALL)
content_html = re.sub(r'<div', '<section', content_html)
content_html = re.sub(r'</div>', '</section>', content_html)
content_html = re.sub(r'\s+class="[^"]*"', '', content_html)
content_html = re.sub(r'\s+id="[^"]*"', '', content_html)
content_html = re.sub(r'\s+style="[^"]*"', '', content_html)

# Build draft JSON
article_data = {
    "articles": [{
        "title": "Article Title",
        "author": "Author",
        "digest": "One-line summary",
        "content": content_html,
        "content_source_url": "",
        "thumb_media_id": "<THUMB_MEDIA_ID>",
        "need_open_comment": 1,
        "only_fans_can_comment": 0
    }]
}
```

## Pitfall: Body-only vs Full HTML

Do NOT wrap the content in `<html><head>...</head><body>` tags when submitting to the draft API. WeChat only wants the inner body content. The API will reject or misrender full HTML documents.

## Pitfall: Chinese Characters Become Garbled (Mojibake)

**Symptom:** After `draft/add` succeeds, opening the draft in the MP admin console shows garbled Chinese text like `è¿™æ˜¯ä¸€æ®µæµ‹è¯•æ–‡å­—` instead of `这是一段测试文字`.

**Root cause:** The WeChat `draft/add` API endpoint mishandles UTF-8 Chinese characters in the JSON `content` field. Whether you send raw UTF-8 bytes or `\uXXXX` JSON escapes, the backend appears to decode the bytes through the wrong codepage (likely interpreting UTF-8 octets as Latin-1), producing mojibake.

**Solution:** Convert all non-ASCII characters in the HTML content to **numeric HTML entities** (`&#<code>;`) before embedding into JSON. WeChat's editor renders these entities correctly back into the original characters.

```python
def html_entity_encode(text: str) -> str:
    """
    Convert non-ASCII characters to numeric HTML entities.
    ASCII (including HTML tags, CSS, English) passes through unchanged.
    """
    return ''.join(
        f'&#{ord(ch)};' if ord(ch) > 127 else ch
        for ch in text
    )

# Usage
with open('article.html', 'r', encoding='utf-8') as f:
    raw_html = f.read()

# Step 1: Apply standard WeChat preprocessing (div→section, strip styles, etc.)
prepared = prepare_wechat_html(raw_html)

# Step 2: Entity-encode all Chinese / non-ASCII characters
encoded_content = html_entity_encode(prepared)

# Step 3: Build payload (ensure_ascii=True is fine now; entities are ASCII-safe)
payload = {
    "articles": [{
        "title": "Placeholder Title",
        "content": encoded_content,
        # ... other fields
    }]
}
```

**Verification:** After `draft/add`, fetch the draft via `draft/get` and confirm the `content` field contains `&#...;` sequences rather than raw Chinese or garbled bytes.

## Pitfall: Special Characters in JSON

When embedding HTML into JSON, ensure proper escaping:
- `"` inside HTML attributes must be escaped as `\"`
- Newlines should be preserved (the API accepts multiline strings)
- If using the HTML entity encoding workaround above, `json.dumps(data, ensure_ascii=True)` is safe because entities are pure ASCII
