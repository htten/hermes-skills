# Article De-duplication Pattern

When two archived articles cover the **same tool/topic by the same author or series**, compare before deciding which to keep.

## De-duplication Decision Matrix

| Signal | Action |
|--------|--------|
| Same tool + same author + different length | Keep the **longer, more detailed** version |
| Same tool + article B is a subset of article A | Keep A, move B to Trash |
| Same tool + articles are independent takes | Both may be worth keeping (different angles) |
| Same series (Part 1/2/3) by same author | Keep all — each has unique content |
| Same URL hash / same `mid` | Keep one, move duplicates to Trash |

## RTK Case Study (article_121 vs article_123)

```
article_121 — 1,741 chars, 4 code blocks, basic RTK intro
article_123 — 2,884 chars, 6 code blocks, same tool (rtk-ai/rtk)
```

**Decision:** article_123 is 66% longer and 50% more code blocks — more comprehensive. article_121 was moved to `~/.local/share/Trash/files/`.

**Verification:**
```bash
# Before archiving, check if tool already has an article
grep -i "rtk\|rtk-ai" ~/wiki/sources/*.txt | wc -l
# If count > 0, compare lengths before creating new archive
```

## Trashed Articles

When moving to Trash, record in the draft pool or notes:
- Original path
- Reason for removal
- What superseded it

This prevents re-archiving the same content later and thinking it's new.

## Trigger

When `wechat_archive.py` is run, if the article URL's `mid` or `idx` matches an existing article in `~/wiki/sources/`, flag it as a potential duplicate before archiving.