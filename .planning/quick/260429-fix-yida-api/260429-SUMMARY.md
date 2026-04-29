---
status: complete
quick_id: "260429"
description: Fix code to match updated Yida API docs
date: 2026-04-29
---

# Quick Task Summary: Fix Yida API Integration

## Changes Made

### 1. `app/auth/dingtalk.py` — Remove `grant_type` from token request
- Removed `"grant_type": "client_credentials"` from the access token request body
- The updated DingTalk API (`POST /v1.0/oauth2/accessToken`) only requires `appKey` and `appSecret`

### 2. `app/services/yida_service.py` — Fix form component definitions endpoint
- **URL path:** Changed from `/v1.0/yida/forms/{formUuid}/components` to `/v1.0/yida/forms/definitions/{appType}/{formUuid}`
- **Parameters:** Moved `appType` from query params to URL path; added `language: zh_CN` query param
- **Docstring:** Updated to reflect the correct API path and response fields (`label`, `componentName`, `fieldId`, `parentId`)

## APIs Verified (No Changes Needed)
- `POST /v1.0/yida/forms/instances/search` — matches updated docs
- `POST /v1.0/yida/forms/instances/insertOrUpdate` — matches updated docs
- `POST /v1.0/yida/forms/instances/ids/query` — no doc update provided, kept as-is
