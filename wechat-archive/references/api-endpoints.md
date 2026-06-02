# WeChat MP API Endpoints Reference

## Authentication

### Get Access Token
```
GET https://api.weixin.qq.com/cgi-bin/token?grant_type=client_credential&appid=<APPID>&secret=<APPSECRET>
```
Response: `{"access_token":"...","expires_in":7200}`

## Media

### Upload Permanent Material (for draft thumbnails)
```
POST https://api.weixin.qq.com/cgi-bin/material/add_material?access_token=<TOKEN>&type=thumb
Content-Type: multipart/form-data
Body: media=@/path/to/image.png
```
Response: `{"media_id":"...","url":"..."}`

**Type values:** `image`, `voice`, `video`, `thumb`
For draft article thumbnails, use `type=thumb`.

### Upload Temporary Media
```
POST https://api.weixin.qq.com/cgi-bin/media/upload?access_token=<TOKEN>&type=<TYPE>
```
**NOT valid for draft thumbnails.** Use `add_material` instead.

## Drafts

### Add Draft
```
POST https://api.weixin.qq.com/cgi-bin/draft/add?access_token=<TOKEN>
Content-Type: application/json; charset=utf-8
```
Request body:
```json
{
  "articles": [{
    "title": "...",
    "author": "...",
    "digest": "...",
    "content": "<html>...</html>",
    "content_source_url": "",
    "thumb_media_id": "...",
    "need_open_comment": 1,
    "only_fans_can_comment": 0
  }]
}
```
Response: `{"media_id":"..."}`

## Publishing

### Submit for Publishing
```
POST https://api.weixin.qq.com/cgi-bin/freepublish/submit?access_token=<TOKEN>
Content-Type: application/json
Body: {"media_id":"<DRAFT_MEDIA_ID>"}
```

**Personal subscription accounts:** Returns `{"errcode":48001,"errmsg":"api unauthorized"}`. Manual publish required via admin console.

## Common Error Codes

| Code | Meaning | Fix |
|------|---------|-----|
| 40164 | IP not in whitelist | Add server IP to MP admin console whitelist |
| 40007 | Invalid media_id | Use `add_material?type=thumb` instead of `media/upload` |
| 48001 | API unauthorized | Personal subscription accounts cannot auto-publish |
| 44002 | Empty POST data | Check Content-Type is JSON and body is not empty |
| 45003 | Title size out of limit | Title too long. **Chinese titles are especially restrictive** (~14-17 chars may fail). Use a short ASCII placeholder for API submission, then edit the title in the MP admin console before publishing. |
| 45110 | Author size out of limit | Author name too long. Keep under ~5-6 chars. Use a short placeholder like "Agent", then edit in the admin console. |
| 40001 | Invalid access token | Token expired or wrong appid/secret |
