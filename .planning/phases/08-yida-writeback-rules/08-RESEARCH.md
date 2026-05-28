# Phase 8: 宜搭表单回写规则模块 - Research

**Researched:** 2026-05-28
**Domain:** Yida approval callback handling + form field writeback + independent rule management module
**Confidence:** MEDIUM (approval callback payload format requires verification)

## Summary

Phase 8 implements an independent "writeback rule" module that responds to Yida approval callbacks and updates form fields with fixed values. The core flow is: Yida approval triggers a POST to `/api/yida-writeback/webhook/{token}`, middleware looks up the rule by token, constructs formData from field_mapping_json, calls `yida_service.update_form_instance()`, and logs to WritebackLog.

Key technical insights:
- **yida_service.update_form_instance()** already exists (PUT /v1.0/yida/forms/instances) -- direct reuse
- **fetch_form_components()** already exists -- reuse for field selector in admin UI
- **Admin CRUD pattern** in schemes.py is directly reusable (Pydantic + SQLAlchemy async)
- **Webhook router pattern** in webhook.py shows how to create an unauthenticated external endpoint
- **Approval callback payload format** is the biggest unknown -- need Yida process approval callback documentation to verify D-02 (formUuid + formInstanceId in payload)

## User Constraints (from CONTEXT.md)

### Locked Decisions
- D-01: 仅支持审批通过（agree）事件
- D-02: 回调载荷含完整信息（formUuid + formInstanceId）
- D-03: 独立 token 路径 `/api/yida-writeback/webhook/{token}`
- D-04: 随机 UUID v4 作为 token
- D-05: 仅固定值映射 `{"fieldId": "固定值"}`
- D-06: 仅主表字段写入
- D-07: 独立 WritebackRule 表，不关联 Scheme
- D-08: 逻辑删除 (is_active)
- D-09: 独立 WritebackLog 表
- D-10: 独立一级菜单 "回写规则"
- D-11: 列表 + 弹窗编辑
- D-12: 左右双栏映射布局（参考 Mappings.tsx）

### WritebackRule Table Structure
- `id`: String(36), primary key (UUID)
- `name`: String(100)
- `yida_app_type`: String(100)
- `yida_form_uuid`: String(200)
- `yida_system_token`: String(200)
- `yida_user_id`: String(100)
- `webhook_token`: String(36), unique UUID v4
- `field_mapping_json`: JSON `{"fieldId": "固定值", ...}`
- `is_active`: Boolean, default True
- `created_at`, `updated_at`: DateTime

### WritebackLog Table Structure
- `id`: Integer, autoincrement
- `rule_id`: String(36), FK to WritebackRule
- `form_instance_id`: String(200)
- `updated_fields`: JSON
- `api_response`: JSON
- `status`: String (success/failed/error)
- `triggered_at`: DateTime

### Execution Flow
1. Yida approval → POST `/api/yida-writeback/webhook/{token}`
2. Lookup rule by token (webhook_token column)
3. Extract formInstanceId from payload
4. Parse field_mapping_json → construct formData dict
5. Call yida_service.update_form_instance()
6. Write WritebackLog audit record
7. Return JSON response

### Claude's Discretion
- 左右双栏映射的具体组件实现
- 弹窗编辑的具体表单字段布局
- 列表页的分页、搜索、排序功能
- 日志查看界面的展示格式
- 错误处理的具体策略

### Deferred
- 子表单字段写入
- 多事件类型支持
- 动态引用映射
- 回写规则与 Scheme 关联

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| WritebackRule CRUD | API Backend | -- | Admin API under /admin/api with JWT |
| Webhook endpoint | API Backend | -- | External-facing /api/yida-writeback/ path, no API key |
| Yida API call | API Backend | -- | yida_service.update_form_instance() already exists |
| WritebackLog persistence | Database | -- | Independent audit table |
| Field selector UI | Frontend | -- | Left-right dual-column layout, reuses component fetch logic |
| Rule list UI | Frontend | -- | Ant Design Table + Modal editor |
| Webhook token routing | API Backend | -- | FastAPI path parameter |

## Standard Stack

### Backend (reuse existing)
| Library | Version | Purpose |
|---------|---------|---------|
| FastAPI | 0.115+ | Already in use |
| SQLAlchemy 2.0 async | existing | Already in use |
| Pydantic v2 | existing | Already in use |
| httpx | existing | Already in use |
| structlog | existing | Already in use |

### Frontend (reuse existing)
| Library | Version | Purpose |
|---------|---------|---------|
| React 18 | existing | Already in use |
| Ant Design 5 | existing | Already in use |
| react-router-dom 6 | existing | Already in use |

No new dependencies required.

## Integration Points with Existing Code

### 1. yida_service.update_form_instance() -- REUSE DIRECTLY
**Location:** `app/services/yida_service.py:282-353`
**Signature:**
```python
async def update_form_instance(
    formInstanceId: str,
    form_data: dict,
    appType: str,
    formUuid: str,
    systemToken: str,
    userId: str,
) -> dict:  # Returns {"success": bool, "result/error": str}
```
**Usage in writeback:** Pass field_mapping_json as `form_data`. The function constructs `updateFormDataJson` by JSON-serializing the dict.
**Note:** Function normalizes appType (process/default → YIDA_APP_TYPE). Same normalization applies here.

### 2. yida_service.fetch_form_components() -- REUSE FOR FIELD SELECTOR
**Location:** `app/services/yida_service.py:118-193`
**Signature:**
```python
async def fetch_form_components(
    formUuid: str,
    appType: str,
    systemToken: str,
    userId: str,
) -> list[dict]:  # Returns [{label, componentName, fieldId, parentId}, ...]
```
**Usage:** Admin UI "同步宜搭组件" button fetches field list for left-column selector.

### 3. Admin CRUD pattern -- REFERENCE schemes.py
**Location:** `app/admin/schemes.py`
**Pattern to follow:**
- Pydantic `Create` / `Update` models
- `_to_dict()` serialization helper
- `select()` + scalar_one_or_none() query pattern
- `db.flush()` + `db.refresh()` pattern
- JWT auth via `Depends(verify_admin_token)`

### 4. Webhook router pattern -- REFERENCE webhook.py
**Location:** `app/routers/webhook.py`
**Pattern:**
```python
webhook_router = APIRouter(prefix="/api/kingdee", tags=["webhook"])
# No auth dependency -- external endpoint
# Return: Response(content=json.dumps(result), media_type="application/json")
```
**For writeback:** New router `writeback_router = APIRouter(prefix="/api/yida-writeback", tags=["yida-writeback"])`

### 5. ORM model pattern -- REFERENCE models.py
**Pattern:**
- UUID primary key: `Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))`
- JSON column: `Column(JSON, default=dict)`
- Boolean soft delete: `Column(Boolean, default=True)`
- Timestamps: `Column(DateTime, default=_utcnow)`
- Relationship: `relationship("OtherModel", back_populates="...")`

### 6. Alembic migration pattern -- REFERENCE e77456976e26.py
**Pattern:**
- `_table_exists()` / `_column_exists()` helpers for idempotency
- Foreign key constraints
- Index creation
- Seed data via `op.bulk_insert()`

### 7. Menu navigation pattern -- REFERENCE AppSider.tsx
**Pattern:**
```typescript
export const menuItems: MenuItem[] = [
  { path: '/', name: '仪表板', icon: <DashboardOutlined /> },
  // Add: { path: '/writeback-rules', name: '回写规则', icon: <SyncOutlined /> },
];
```
**Route in App.tsx:** Add new route and page component.

## Key Implementation Details

### Webhook Endpoint Path
```
POST /api/yida-writeback/webhook/{token}
```
**Routing registration in main.py:** Similar to existing `if webhook is not None: app.include_router(...)` pattern.
**No API key auth** -- token is the auth mechanism.

### Payload Assumptions (D-02)

| Field | Expected Source | Risk if Wrong |
|-------|----------------|--------------|
| eventType / action | Should be "COMPLETE" or "agree" | Filter logic breaks |
| formUuid | Yida approval callback | Rule lookup fails |
| formInstanceId | Yida approval callback | update_form_instance() call fails |
| processInstanceId | Yida approval callback | Not needed per D-02 |

**The approval callback payload format is NOT documented in the project.** This is the primary assumption that needs verification. If the payload format differs, the webhook handler needs adjustment.

**Recommended verification:** Set up a temporary logging endpoint to capture a real Yida approval callback, or find Yida process approval callback documentation.

### formData Format for update_form_instance()

The Yida update API expects formData in the format documented in `宜搭接口文档/新增或更新表单实例.md`:
```json
{"fieldId_mn79ji9t": [{"value": "固定值"}]}
```

The `field_mapping_json` stores `{"fieldId": "固定值"}`. The webhook handler must transform this to the Yida API format:

```python
# field_mapping_json: {"fieldId": "固定值"}
# needed: {"fieldId": [{"value": "固定值"}]}
form_data = {field_id: [{"value": value}] for field_id, value in field_mapping.items()}
```

**Verification needed:** Check if Yida update API accepts `[{value: val}]` format or plain values. The upsert API docs show `[{value: "US"}]` format for array-type values.

### Admin API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | /admin/api/writeback-rules | List all rules |
| POST | /admin/api/writeback-rules | Create rule (auto-generate UUID token) |
| GET | /admin/api/writeback-rules/{id} | Get single rule |
| PUT | /admin/api/writeback-rules/{id} | Update rule |
| DELETE | /admin/api/writeback-rules/{id} | Logical delete (is_active=False) |
| GET | /admin/api/writeback-rules/{id}/logs | Get logs for rule |
| POST | /admin/api/writeback-rules/{id}/sync-components | Sync Yida components |
| GET | /admin/api/writeback-rules/{id}/components | Get cached components |

### Frontend Pages

| Route | Component | Description |
|-------|-----------|-------------|
| /admin/writeback-rules | WritebackRulesListPage | Table + Create/Edit Modal |
| /admin/writeback-rules/:id/edit | WritebackRulesListPage (Modal) | Edit via modal |

**Left-right mapping UI:** Reference `Steps.tsx` `FieldAutoMapping` component pattern. Left column: Yida fields from `fetch_form_components()`. Right column: input for fixed value.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Yida API calls | Custom httpx wrappers | yida_service functions | Token management, error handling already in place |
| ORM models | Manual SQL | SQLAlchemy 2.0 async | Same pattern as existing models |
| Admin API | Express-style handlers | schemes.py pattern | Consistent with codebase conventions |
| UUID generation | custom random string | uuid.uuid4() | Already used for Scheme, SchemeStep IDs |

## Common Pitfalls

### Pitfall 1: Approval Callback Payload Format
**What goes wrong:** Webhook handler fails to extract formInstanceId because the actual callback payload differs from assumptions.
**Why it happens:** D-02 assumes payload contains formUuid and formInstanceId, but actual Yida process callback format was not verified.
**How to avoid:** 
1. Add a temporary logging endpoint before implementing the full flow
2. Capture and inspect a real Yida approval callback payload
3. Compare with assumptions before building the handler
**Warning signs:** formInstanceId extraction returns None or wrong format.

### Pitfall 2: appType Normalization Mismatch
**What goes wrong:** Yida API returns error because appType is not normalized.
**Why it happens:** `update_form_instance()` normalizes appType (process/default → YIDA_APP_TYPE). If rule stores a form type instead of the actual app code, the call fails.
**How to avoid:** Normalize appType before storing in WritebackRule or before calling the function. Same as schemes.py behavior.

### Pitfall 3: formData Format Mismatch
**What goes wrong:** Yida update API rejects the formData format.
**Why it happens:** Field mapping stores simple `{fieldId: value}` but Yida API may expect `{fieldId: [{value: value}]}` or different structure.
**How to avoid:** Reference existing Yida API documentation for update operation. Compare with the existing upsert API format in docs.

### Pitfall 4: Duplicate Writeback Trigger
**What goes wrong:** Yida approval webhook fires multiple times (e.g., retry), causing duplicate writes.
**Why it happens:** Yida may retry failed webhook deliveries.
**How to avoid:** Consider checking WritebackLog for existing entry with same formInstanceId + rule_id combination before processing. Or use the same idempotency pattern as sync_dedup.py.

## Code Examples

### Webhook Handler Pattern (from webhook.py)
```python
# Reference pattern from app/routers/webhook.py
async def yida_writeback_webhook(
    request: Request,
    token: str,
) -> Response:
    body = await request.body()
    # Parse JSON payload
    try:
        payload = await request.json()
    except Exception:
        return Response(content='{"success":false,"error":"Invalid JSON"}', status_code=400, media_type="application/json")
    
    # Process and return
    result = {"success": True}
    return Response(content=json.dumps(result, ensure_ascii=False), media_type="application/json")
```

### WritebackRule CRUD Serialization Pattern (from schemes.py)
```python
def _writeback_rule_to_dict(rule: WritebackRule) -> dict:
    return {
        "id": rule.id,
        "name": rule.name,
        "yida_app_type": rule.yida_app_type,
        "yida_form_uuid": rule.yida_form_uuid,
        "yida_system_token": rule.yida_system_token,
        "yida_user_id": rule.yida_user_id,
        "webhook_token": rule.webhook_token,
        "field_mapping_json": rule.field_mapping_json or {},
        "is_active": rule.is_active,
        "created_at": rule.created_at.isoformat() if rule.created_at else None,
        "updated_at": rule.updated_at.isoformat() if rule.updated_at else None,
    }
```

### formData Transform Pattern
```python
# field_mapping_json: {"fieldId": "固定值"}
# transform to Yida update API format: {"fieldId": [{"value": "固定值"}]}
def build_form_data_for_update(field_mapping: dict) -> dict:
    """Transform simple field mapping to Yida formData format."""
    form_data = {}
    for field_id, fixed_value in field_mapping.items():
        form_data[field_id] = [{"value": fixed_value}]
    return form_data
```

## Environment Availability

Step 2.6: SKIPPED (no external dependencies beyond existing project stack -- no new tools needed).

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Yida process approval callback contains formUuid and formInstanceId in payload (D-02) | Webhook Handler | Webhook cannot locate the form instance; entire feature fails |
| A2 | Yida update API accepts formData format `{fieldId: [{value: val}]}` | yida_service.update_form_instance() | Yida API rejects the request; fields not written |
| A3 | eventType filter should check for "COMPLETE" action type | Webhook Handler | Wrong events processed or all events rejected |
| A4 | Webhook callback action/event field name is "eventType" or "action" | Webhook Handler | Filter condition never matches |
| A5 | appType stored in WritebackRule will be the actual app code (not form type) | Admin CRUD | Yida API call fails due to appType mismatch |

**Recommendation:** Add a logging webhook endpoint first (before full implementation) to capture and inspect real Yida approval callbacks. Compare the actual payload structure against assumptions before building the handler.

## Open Questions

1. **Yida Process Approval Callback Payload Format**
   - What we know: D-02 assumes payload contains formUuid and formInstanceId directly
   - What's unclear: Exact field names in the callback payload (eventType, action, formUuid, formInstanceId fields)
   - Recommendation: Create a temporary logging endpoint to capture real callbacks, or search for Yida process approval callback documentation

2. **formData Format for update_form_instance()**
   - What we know: yida_service.update_form_instance() exists, form_data param is passed as dict
   - What's unclear: Whether Yida API expects `{fieldId: val}` or `{fieldId: [{value: val}]}`
   - Recommendation: Check existing Yida API docs for update operation, compare with upsert docs

3. **Webhook Token Security**
   - What we know: UUID v4 for token generation
   - What's unclear: Whether UUID v4 is sufficient security for a webhook endpoint, or if additional HMAC verification is needed
   - Recommendation: UUID v4 is sufficient for low-risk internal use; add HMAC if security requirements increase

## Validation Architecture

nyquist_validation is `false` in config.json -- **skipped**.

## Sources

### Primary (HIGH confidence)
- `app/services/yida_service.py` -- update_form_instance(), fetch_form_components() implementation
- `app/db/models.py` -- ORM model patterns
- `app/admin/schemes.py` -- Admin CRUD API patterns
- `app/routers/webhook.py` -- Webhook router pattern
- `app/frontend/src/pages/Schemes/Steps.tsx` -- Field mapping UI pattern
- `alembic/versions/e77456976e26_add_phase6_tables.py` -- Migration script pattern
- `宜搭接口文档/新增或更新表单实例.md` -- Yida API request format

### Secondary (MEDIUM confidence)
- `宜搭接口文档/获取表单组件定义列表.md` -- Component definition API format (partially verified)
- `app/frontend/src/components/AppSider.tsx` -- Menu pattern
- `app/frontend/src/App.tsx` -- Route pattern

### Tertiary (LOW confidence -- needs verification)
- Approval callback payload format: **NOT VERIFIED** -- This is the critical unknown. The project has no Yida process approval callback documentation.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- All libraries already in use
- Architecture: HIGH -- Integration points verified from existing code
- Pitfalls: MEDIUM -- Primary assumption (callback payload format) not verified

**Research date:** 2026-05-28
**Valid until:** 2026-06-28 (assumptions about Yida API format may change with updates)