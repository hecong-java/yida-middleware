# Phase 3: Data Flow Engine - Context

**Gathered:** 2026-04-21
**Status:** Ready for planning

<domain>
## Phase Boundary

The complete end-to-end data pipeline — receive YiDa trigger, query form data, transform to Kingdee format, submit purchase order, return result. Covers DATA-01 through DATA-02 (YiDa data acquisition), XFORM-01 through XFORM-03 (field mapping and JSON assembly), KING-01 through KING-03 (Kingdee API call), API-01 through API-03 (sync endpoint). Deployment and live testing are Phase 4.

</domain>

<decisions>
## Implementation Decisions

### YiDa API Request Contract
- **D-01:** All five YiDa batchGet parameters come from the request body: `appType`, `formUuid`, `formInstanceIdList`, `systemToken`, `userId` — updates API-01 from ROADMAP (originally only formUuid + formInstanceIdList)
- **D-02:** Request model (Pydantic) validates all five fields as required strings; `formInstanceIdList` is `list[str]` with min_length=1, max_length=100 (YiDa batchGet single-query limit per doc)

### Data Grouping Strategy
- **D-03:** Single group per request — all instances in one request share the same header fields (supplier, org, date, etc.) and form one purchase order. No multi-group grouping logic for Demo stage (matches PROJECT.md "同批次假设")
- **D-04:** First instance's header fields are used as the purchase order header; all instances contribute one billentry row each

### Field Mapping Approach
- **D-05:** Map from real YiDa form field IDs (e.g., `textField_xxx`, `numberField_xxx`) to Kingdee purchase order fields — user will provide actual field IDs at implementation time
- **D-06:** Use a clear mapping dictionary (e.g., `YIDA_TO_KINGDEE_HEADER_MAP` and `YIDA_TO_KINGDEE_ENTRY_MAP`) so field IDs are easy to update without touching transformation logic
- **D-07:** Kingdee constant fields (billtype_number, biztype_number, ownertype, discounttype, etc.) are hardcoded as defaults — not mapped from YiDa

### Error Handling Strategy
- **D-08:** Fail-fast the whole request on any error — no partial success. If any instance has invalid data or Kingdee API fails, return error immediately
- **D-09:** Validate all YiDa form instances before building the Kingdee payload — check required fields exist and are non-empty
- **D-10:** Kingdee API 401 triggers token refresh via `force_refresh()` and single retry (established in Phase 2, D-08)
- **D-11:** Kingdee API non-401 errors return the error message from Kingdee's response directly to the caller

### Response Format
- **D-12:** Flat response format: `{"success": bool, "error": str|null, "data": object|null}` — per API-03
- **D-13:** On success: `data` contains Kingdee response body (successCount, result). On failure: `error` contains human-readable message

### Service Module Organization
- **D-14:** Three service modules: `app/services/yida_service.py` (YiDa batchGet call), `app/services/transform.py` (field mapping + JSON assembly), `app/services/kingdee_service.py` (Kingdee API call with headers)
- **D-15:** Pydantic models in `app/models/schemas.py` — request model (SyncPurchaseOrderRequest) and response model (SyncPurchaseOrderResponse)
- **D-16:** Endpoint in `app/routers/api.py` — replace the placeholder `/test` endpoint with `/purchase-order/sync`

### Claude's Discretion
- Exact YiDa formData parsing details (how component IDs appear in the JSON)
- httpx client reuse pattern (per-call vs module singleton)
- Mapping dict file location (in transform.py or separate constants file)
- Logging granularity within the pipeline (info per step vs debug)
- Number type conversion details (YiDa strings to Kingdee Decimal strings)

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### YiDa Data Acquisition
- `宜搭接口文档/批量获取表单实例数据.md` — YiDa batchGet API spec: endpoint URL, request params (appType, formUuid, systemToken, userId, formInstanceIdList), response structure (formData, formInstanceId), 100-record limit
- `宜搭接口文档/HTTP连接器开发文档.md` — YiDa HTTP connector configuration guide: how YiDa triggers the middleware, body format, header injection

### Kingdee Purchase Order API
- `金蝶接口文档/采购订单新增.md` — Full Kingdee purchase order spec: required header fields (accesstoken, X-KDApi-AppID, x-acgw-identity), data/billentry field definitions, complete request/response examples, error codes (500, 401, 603, 404)
- `金蝶接口文档/OpenAPI调用流程.md` — Kingdee API conventions: response contract (status/errorCode/message), header requirements, access_token placement, Nginx underscore header warning

### Technical Proposal
- `项目立项与技术方案.md` — Original architecture: data flow pseudocode, field mapping examples, grouping logic description, token lifecycle, module structure

### Project Constraints
- `.planning/PROJECT.md` — Tech stack (Python 3.10+, FastAPI, httpx, Pydantic), Kingdee AppID=NEIBU, token 2-hour validity, Demo-stage constraints
- `.planning/REQUIREMENTS.md` — DATA-01 through API-03 acceptance criteria

### Prior Phase Context
- `.planning/phases/01-project-foundation/01-CONTEXT.md` — Config management (D-04 unified Settings, D-07 all config values including KINGDEE_IDENTITY), logging design (D-11 auth failures = WARNING), directory structure, `/api/` prefix
- `.planning/phases/02-authentication-layer/02-CONTEXT.md` — Token managers API (get_token, force_refresh), API Key protection via Depends on `/api/` router, 401 retry pattern, integration points for Phase 3

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `app/auth/kingdee.py` — `KingdeeTokenManager` with `get_token()` and `force_refresh()`. Module singleton `kingdee_token_manager` ready for injection into kingdee_service
- `app/auth/dingtalk.py` — `DingTalkTokenManager` with `get_token()`. Module singleton `dingtalk_token_manager` ready for injection into yida_service
- `app/auth/__init__.py` — Exports both token managers for clean imports
- `app/core/config.py` — `Settings` class with KINGDEE_HOST, KINGDEE_IDENTITY, YIDA_HOST already defined. May need new fields (appType, systemToken, userId) if any move to config later
- `app/core/logging.py` — structlog with `get_logger()` pattern. Ready for service-level logging
- `app/routers/api.py` — APIRouter with `/api` prefix and `Depends(verify_api_key)` — new endpoints auto-protected
- `app/routers/health.py` — Simple health check router pattern to follow

### Established Patterns
- Module-level singletons for services (both token managers follow this)
- structlog.get_logger("app.module.submodule") for structured logging
- FastAPI Depends for route-level auth injection
- APIRouter for route grouping
- Pydantic BaseSettings for config — D-04 unified Settings class
- httpx.AsyncClient with timeout=30.0 for outbound HTTP calls

### Integration Points
- `app/services/` — Empty directory, ready for yida_service.py, transform.py, kingdee_service.py
- `app/models/` — Empty directory, ready for schemas.py
- `app/routers/api.py` — Replace `/test` placeholder with `/purchase-order/sync`
- `app/main.py` — May need to register new routers if services have init hooks (likely not needed)

</code_context>

<specifics>
## Specific Ideas

- User will provide actual YiDa form field IDs (component identifiers like `textField_xxx`) at implementation time — the mapping dict must be easy to update
- Tech proposal section 2.3 has detailed pseudocode for the data flow, field mappings, and grouping logic — serves as implementation reference
- Kingdee精简请求示例 (minimal required fields) in the API doc is the target payload structure for Demo

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 03-data-flow-engine*
*Context gathered: 2026-04-21*
