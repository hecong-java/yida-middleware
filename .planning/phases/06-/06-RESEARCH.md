# Phase 6: 宜搭表单组件定义查询与字段映射增强 - Research

**Researched:** 2026-04-25
**Domain:** YiDa component API, type-aware data transformation, multi-step API chaining, React mapping UI
**Confidence:** MEDIUM (core architecture HIGH, YiDa component API format LOW)

## Summary

Phase 6 is the most ambitious enhancement to the middleware, spanning four major capability areas: (1) querying YiDa form component definitions via OpenAPI to replace manual component ID entry with auto-discovered field lists, (2) building a type-aware conversion registry supporting all 22 YiDa component types, (3) extending the single-step Scheme model into a multi-step chained execution engine with four trigger/target combinations, and (4) incorporating the existing Webhook reverse flow into the step chain. The existing codebase provides solid foundations -- DingTalkTokenManager, httpx async patterns, SQLAlchemy+Alembic migrations, FastAPI CRUD endpoints, and an Ant Design React frontend -- but the mapping UI and transform logic require significant refactoring.

**Primary recommendation:** Break the implementation into backend-first waves: database schema + migration, then component sync API + type registry, then multi-step engine, then frontend mapping refactor, then frontend step editor. The YiDa component definition API endpoint format is the highest-risk unknown and must be validated early via manual API call before building integration code.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Use YiDa OpenAPI `GET /v1.0/yida/forms/{formUuid}/components` to fetch component definitions
- **D-02:** On-demand fetch + DB cache (user clicks "sync fields" button, result stored in Scheme JSON field)
- **D-03:** Cache in Scheme table `form_components` JSON field (minimal DB change)
- **D-04:** Incremental merge on re-sync: preserve existing mappings, mark removed fields as warning
- **D-05:** Subform (tableField) components auto-identified -- single API call returns all components
- **D-06:** Display field type icons in frontend; store type info for transform logic
- **D-07:** Block operation on API call failure (ensure data integrity)
- **D-08:** Left side shows all YiDa fields (name + type icon), right side Kingdee field manual input
- **D-09:** Main form fields flat display, subform fields as expandable/collapsible sections
- **D-10:** No required field indicators -- user judges mapping needs
- **D-11:** Constant fields stay in existing scheme config, not in mapping UI
- **D-12:** Extract Kingdee field seed data from existing hardcoded mappings in transform.py
- **D-13:** Seed data inserted via Alembic migration (kingdee_field_catalog table)
- **D-14:** Field catalog is reference-only: dropdown selection + free text input allowed
- **D-15:** No independent management UI for Kingdee field catalog
- **D-16:** Type-aware auto-conversion based on YiDa component type
- **D-17:** Registry pattern: dict mapping component type to conversion function
- **D-18:** Full support for 22 YiDa component types
- **D-19:** Complex types (employee, department, multiSelect, subform) get dedicated strategies
- **D-20:** Unknown types fall back to raw text passthrough (no error)
- **D-21:** Scheme -> Steps data model (one Scheme has many Steps)
- **D-22:** Fixed-order sequential chain, no conditional branching
- **D-23:** Step-to-step data passing: `${stepN.fieldName}` references previous step response
- **D-24:** Each step configures: trigger type, target API path, request field mapping, response field extraction, constant fields, retry count, timeout
- **D-25:** Four trigger/target combos: YiDa->Kingdee, Kingdee Webhook->YiDa, Kingdee Query->YiDa, YiDa Query->Kingdee
- **D-26:** Sequential execution + stop on failure. Per-step retry/timeout (default: 3 retries, 30s timeout)
- **D-27:** YiDa writeback as special step type in chain
- **D-28:** Webhook as trigger step in multi-step chain, not independent
- **D-29:** Kingdee webhook triggers middleware, middleware maps and writes to YiDa
- **D-30:** Single-step test and full-flow test support
- **D-31:** Test uses real YiDa data, shows transformed JSON result
- **D-32:** Independent preview endpoint: `POST /admin/api/schemes/{id}/preview-mapping`
- **D-33:** Extend existing Scheme API -- new endpoints under `/admin/api/schemes/{id}/`
- **D-34:** New endpoints: sync components, get components, single-step preview, full-flow test
- **D-35:** Minimal DB changes: Scheme + `form_components` JSON, new `kingdee_field_catalog` table, new `scheme_steps` table
- **D-36:** Fully backward compatible: new fields optional with defaults, existing single-step schemes auto-migrate to one-step
- **D-37:** Auto-migrate existing schemes: preserve all config, frontend/API compatible
- **D-38:** Step chain editor: visual editor (drag-sort, add/delete steps, configure per-step params)
- **D-39:** Mapping UI refactor: left side full YiDa fields, right side Kingdee input, sync button

### Claude's Discretion
- YiDa component definition API specific parameters and response format (needs actual debugging)
- Type conversion registry implementation details
- Step chain editor specific interaction design (drag method, connector style)
- Step-to-step data passing reference syntax (e.g. `${step1.supplierId}` or other)
- kingdee_field_catalog table specific field definitions
- scheme_steps table specific field definitions and relationships
- Migration script implementation
- Frontend step chain editor component selection

### Deferred Ideas (OUT OF SCOPE)
- Conditional branching in multi-step chain
- Multi-ERP system adaptation (WangDianTong, data platform)
- Kingdee field catalog management UI (CRUD)
- Step parallel execution
</user_constraints>

<phase_requirements>
## Phase Requirements

This phase is not mapped to specific requirement IDs in REQUIREMENTS.md. The 39 decisions (D-01 through D-39) in CONTEXT.md serve as the requirement specifications. Key implementation areas:

| Area | Decisions | Research Support |
|------|-----------|------------------|
| Component definition fetch & cache | D-01 to D-07 | DingTalkTokenManager reuse, YiDa API pattern, DB JSON field |
| Mapping UI enhancement | D-08 to D-11 | Ant Design Form refactor, field type icon mapping |
| Kingdee field catalog | D-12 to D-15 | Alembic seed data, dropdown + free text pattern |
| Type-aware transformation | D-16 to D-20 | 22 component types catalog, registry pattern |
| Multi-step chaining | D-21 to D-27 | scheme_steps table, sequential executor, data passing |
| Webhook integration | D-28 to D-29 | Existing webhook_service.py pattern |
| Testing capability | D-30 to D-32 | Preview endpoint, real data flow |
| Backend API | D-33 to D-34 | Extend schemes.py endpoints |
| Database changes | D-35 to D-37 | Alembic migration, backward compat |
| Frontend | D-38 to D-39 | React step editor, mapping refactor |
</phase_requirements>

## Standard Stack

### Core (Existing, Verified)

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| FastAPI | 0.115+ | Backend framework | Already in use, async support, auto OpenAPI docs [VERIFIED: codebase] |
| SQLAlchemy | 2.0+ | Async ORM | Already in use with aiosqlite [VERIFIED: codebase] |
| Alembic | current | DB migrations | Already configured with one migration [VERIFIED: codebase] |
| httpx | 0.28+ | Async HTTP client | Used for all YiDa/Kingdee API calls [VERIFIED: codebase] |
| Pydantic v2 | 2.10+ | Request/response validation | FastAPI integration [VERIFIED: codebase] |
| React | 19.2.5 | Frontend framework | [VERIFIED: package.json] |
| Ant Design | 6.3.6 | UI component library | [VERIFIED: package.json] |
| @ant-design/pro-components | 2.8.10 | Pro layout components | [VERIFIED: package.json] |
| react-router-dom | 7.14.2 | Client routing | [VERIFIED: package.json] |
| axios | 1.15.2 | HTTP client | [VERIFIED: package.json] |
| TypeScript | 6.0.2 | Type safety | [VERIFIED: package.json] |
| structlog | 24.0+ | Structured logging | [VERIFIED: codebase] |
| aiosqlite | current | SQLite async driver | [VERIFIED: config.py DATABASE_URL] |

### Supporting (Already Present)

| Library | Purpose | When to Use |
|---------|---------|-------------|
| @ant-design/icons | Icon components | Field type icons in mapping UI |
| python-jose | JWT handling | Existing admin auth |

### New Dependencies (Phase 6 Needs)

| Library | Purpose | When to Use | Confidence |
|---------|---------|-------------|------------|
| @dnd-kit/core + @dnd-kit/sortable | Drag-and-drop for step chain editor | Step reordering in chain editor UI | HIGH -- most popular React DnD library [ASSUMED] |

**Installation:**
```bash
# Frontend only -- no new backend dependencies needed
cd app/frontend && npm install @dnd-kit/core @dnd-kit/sortable @dnd-kit/utilities
```

**Note:** The backend has all required dependencies already. The only new dependency is the frontend DnD library for the step chain editor drag-sort feature.

## Architecture Patterns

### Current Architecture (to extend, not replace)

```
app/
├── admin/
│   ├── auth.py          # JWT verification
│   └── schemes.py       # Scheme CRUD + mapping endpoints
├── auth/
│   ├── api_key.py       # YiDa inbound auth
│   ├── dingtalk.py      # DingTalkTokenManager singleton
│   └── webhook.py       # HMAC webhook verification
├── core/
│   └── config.py        # Pydantic BaseSettings
├── db/
│   ├── base.py          # SQLAlchemy Base
│   ├── engine.py        # Async session factory
│   └── models.py        # ORM models (Scheme, SyncLog, AdminUser, etc.)
├── models/
│   └── schemas.py       # Pydantic request/response models
├── routers/
│   ├── api.py           # Main sync endpoint
│   └── webhook.py       # Webhook receiver
├── services/
│   ├── kingdee_service.py   # Kingdee API calls
│   ├── transform.py         # Field mapping + payload assembly
│   ├── yida_service.py      # YiDa API calls
│   ├── webhook_service.py   # Webhook event processor
│   ├── alert_service.py     # DingTalk alerts
│   └── idempotency.py       # Dedup cache
└── frontend/
    └── src/
        ├── pages/Schemes/
        │   ├── List.tsx        # Scheme list
        │   ├── Create.tsx      # Create/edit scheme
        │   └── Mappings.tsx    # Field mapping config
        └── services/api.ts     # Axios API client
```

### Phase 6 New/Modified Files

```
app/
├── db/
│   └── models.py                    # ADD: form_components on Scheme, NEW: SchemeStep, KingdeeFieldCatalog
├── services/
│   ├── transform.py                 # REFACTOR: type-aware registry, step-level mapping
│   ├── yida_service.py              # ADD: fetch_form_components()
│   └── step_executor.py             # NEW: multi-step chain execution engine
├── admin/
│   └── schemes.py                   # EXTEND: new endpoints (sync-components, preview, test)
├── routers/
│   └── api.py                       # MODIFY: support multi-step execution
├── frontend/src/
│   ├── pages/Schemes/
│   │   ├── Mappings.tsx             # REFACTOR: auto-populated YiDa fields, type icons
│   │   └── StepEditor.tsx           # NEW: step chain editor component
│   └── services/api.ts              # EXTEND: new API methods
alembic/versions/
│   └── xxx_add_form_components_and_steps.py  # NEW migration
```

### Pattern 1: YiDa API Call (established, to follow for new endpoint)
**What:** All YiDa API calls follow: get token from DingTalkTokenManager -> build headers with x-acs-dingtalk-access-token -> httpx.AsyncClient POST/GET -> handle errcode/response
**When to use:** New `fetch_form_components()` function
**Example:**
```python
# Source: app/services/yida_service.py (existing pattern)
async def fetch_form_components(
    formUuid: str,
    appType: str,
    systemToken: str,
    userId: str,
) -> dict:
    token = await dingtalk_token_manager.get_token()
    headers = {"x-acs-dingtalk-access-token": token}
    # GET /v1.0/yida/forms/{formUuid}/components
    url = f"{settings.YIDA_HOST}/v1.0/yida/forms/{formUuid}/components"
    params = {
        "appType": appType,
        "systemToken": systemToken,
        "userId": userId,
    }
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(url, headers=headers, params=params)
        response.raise_for_status()
        data = response.json()
    # Handle response -- format needs verification via actual API call
    return data
```

### Pattern 2: Type Conversion Registry (new pattern for Phase 6)
**What:** Dict mapping component type string to conversion function
**When to use:** All field value transformations in build_kingdee_payload()
**Example:**
```python
# Type conversion registry -- D-17
def _convert_text(value): return str(value) if value else ""
def _convert_number(value): return float(value) if value else 0
def _convert_date(value): return _convert_timestamp_to_date(value)
def _convert_employee(value): return value[0] if isinstance(value, list) and value else str(value)  # extract userId
def _convert_department(value): return value[0] if isinstance(value, list) and value else str(value)
def _convert_multiselect(value): return ",".join(value) if isinstance(value, list) else str(value)
def _convert_subform(value): return value  # handled recursively

TYPE_CONVERTERS: dict[str, Callable] = {
    "textField": _convert_text,
    "textareaField": _convert_text,
    "numberField": _convert_number,
    "dateField": _convert_date,
    "radioField": _convert_text,
    "selectField": _convert_text,
    "checkboxField": _convert_multiselect,
    "multiSelectField": _convert_multiselect,
    "employeeField": _convert_employee,
    "departmentField": _convert_department,
    "tableField": _convert_subform,
    # ... remaining types fall through to _convert_text
}

def convert_by_type(value, component_type: str):
    converter = TYPE_CONVERTERS.get(component_type, _convert_text)  # D-20: fallback to text
    return converter(value)
```

### Pattern 3: Step Executor (new for multi-step)
**What:** Sequential chain executor with data passing between steps
**When to use:** When executing a Scheme's steps in order
**Example:**
```python
async def execute_step_chain(
    scheme: Scheme,
    steps: list[SchemeStep],
    trigger_data: dict,
) -> dict:
    context = {"trigger": trigger_data}  # shared context for ${stepN.field} refs
    for idx, step in enumerate(steps):
        step_result = await execute_single_step(step, context)
        context[f"step{idx+1}"] = step_result
        # on failure: respect step retry config, then stop chain
    return context
```

### Anti-Patterns to Avoid
- **Hardcoding mapping dictionaries in transform.py:** The existing `YIDA_TO_KINGDEE_HEADER_MAP` and `YIDA_TO_KINGDEE_ENTRY_MAP` are hardcoded. Phase 6 must use DB-driven mappings from scheme_steps while maintaining backward compatibility for existing schemes that use the old format.
- **Treating component definition API response format as known:** The exact response structure from `GET /v1.0/yida/forms/{formUuid}/components` is unverified. Write a debugging/probe endpoint first, then build the integration. Do not assume field names.
- **Breaking backward compatibility:** Existing single-step schemes must continue to work. The migration must auto-convert old schemes to the new one-step format without data loss.
- **Custom DnD implementation:** Use @dnd-kit for drag-sort, not a hand-rolled solution.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Drag-and-drop step reordering | Custom mouse event handlers | @dnd-kit/core + @dnd-kit/sortable | Handles accessibility, touch, keyboard, edge cases |
| YiDa component type identification | String parsing of component IDs | Component definition API response (componentType field) | YiDa component types are standardized, don't guess from ID prefix |
| Data passing between steps | Custom template engine | Simple `${stepN.fieldName}` string interpolation with regex | Sufficient for fixed-order chains, no need for full expression language |
| JWT auth for new endpoints | New auth middleware | Existing `verify_admin_token` dependency injection | Already working, all new endpoints under `/admin/api/` |
| Database migrations | Manual ALTER TABLE | Alembic migration script | Existing migration framework, proper upgrade/downgrade support |

**Key insight:** The middleware's existing patterns (DingTalkTokenManager, httpx async, Pydantic validation, SQLAlchemy async ORM) are all well-established. Phase 6 should extend these patterns rather than introducing new architectural concepts.

## Common Pitfalls

### Pitfall 1: YiDa Component Definition API Format Unknown
**What goes wrong:** Building integration code based on assumed response format, then discovering the actual API returns a different structure
**Why it happens:** DingTalk open platform documentation is client-rendered (SPA) and cannot be scraped. Web search returned no results for the specific endpoint.
**How to avoid:** Create a probe/debug endpoint first: `POST /admin/api/schemes/{id}/debug-components` that calls the API and returns the raw response for inspection. Only after confirming the format, build the parsing logic.
**Warning signs:** Any code that accesses specific fields from the component definition response without a try/except or defensive .get() pattern.

### Pitfall 2: Backward Compatibility Break During Migration
**What goes wrong:** Existing schemes stop working after migration because the sync endpoint expects the new step-based format
**Why it happens:** The sync endpoint (`POST /api/purchase-order/sync`) currently uses scheme.header_mapping, scheme.entry_mapping directly. After adding scheme_steps, the old fields may be ignored.
**How to avoid:** Dual-path execution in the sync endpoint: if scheme has steps, use step executor; if no steps (legacy), fall back to old header_mapping/entry_mapping path. The migration should create one step per existing scheme, copying the old mappings into step config.
**Warning signs:** After migration, test that an existing scheme with header_mapping/entry_mapping still syncs correctly.

### Pitfall 3: Subform Component Identification
**What goes wrong:** Assuming subform fields are returned separately from main form fields, or that subform components need a separate API call
**Why it happens:** Different form platforms handle nested components differently
**How to avoid:** Per D-05, the component definition API returns all components including subform children in one call. The `tableField` type identifies subforms, and their child components are nested within. Parse the response tree structure accordingly.
**Warning signs:** Code making multiple API calls for subform components.

### Pitfall 4: Type Conversion Edge Cases
**What goes wrong:** YiDa returns unexpected types for "simple" fields (e.g., numberField returning string "123", employeeField returning empty array vs empty string)
**Why it happens:** YiDa API behavior differs from documentation in edge cases
**How to avoid:** Every converter function must handle None, empty string, wrong type, and the documented type. Add defensive type checking in each converter.
**Warning signs:** Converters that assume value is always the documented type without isinstance checks.

### Pitfall 5: Step Chain Data Reference Syntax Collisions
**What goes wrong:** `${step1.fieldName}` syntax in field mapping values conflicts with actual field content containing `${`
**Why it happens:** Template syntax overlaps with business data
**How to avoid:** Use a distinctive prefix like `{{step1.fieldName}}` or `$STEP{1.fieldName}`, or restrict references to a dedicated "source" field in mapping config rather than inline in value fields. The planner should decide on exact syntax.
**Warning signs:** Field mapping values containing `$` being accidentally interpreted as step references.

### Pitfall 6: SQLite JSON Column Performance
**What goes wrong:** Storing component definitions as large JSON blobs in the Scheme table causes slow queries
**Why it happens:** SQLite JSON functions are limited compared to PostgreSQL; large JSON columns require full table scan
**How to avoid:** Keep form_components as a read-only cache (only accessed when loading a specific scheme for editing, not queried/indexed). Never filter or join on JSON column contents.
**Warning signs:** Queries that try to filter schemes by component definition contents.

## Code Examples

### YiDa 22 Component Types (from local documentation)

```
# Source: 宜搭接口文档/创建或更新表单数据格式说明.md
# Complete type -> value format mapping:

textField          -> String
textareaField      -> String  (multi-line, same format)
numberField        -> Number
radioField         -> String  (selected option value)
checkboxField      -> String[]  (array of selected options)
rateField          -> Integer
selectField        -> String  (selected option value)
multiSelectField   -> String[]  (array of selected options)
cascaderField      -> String[]  (ordered cascade path)
dateField          -> Long/String  (millisecond timestamp or string)
dateRangeField     -> String[]  (start timestamp, end timestamp)
imageField         -> JSONArray  (objects with name, url, downloadUrl, previewUrl, size)
attachmentField    -> JSONArray  (objects with name, url, downloadUrl, previewUrl, ext)
employeeField      -> String[]  (array of userId strings)
departmentField    -> String[]  (array of department ID strings)
tableField         -> JSONArray  (array of objects, each is a subform row)
countryRegionField -> JSONArray  (objects with value key)
addressField       -> JSONObject  (address, regionIds, regionText)
citySelectField    -> String[]  (province ID, city ID, district ID)
richTextField      -> String  (HTML content)
hyperlinkField     -> JSONArray  (objects with link, text)
associationField   -> JSONArray  (objects with appType, formUuid, instanceId, title)
```

### Existing Hardcoded Kingdee Field Mapping (extract for seed data)

```python
# Source: app/services/transform.py lines 29-51
# Header fields for kingdee_field_catalog seed data:
HEADER_SEED = {
    "supplier_number": {"label": "供应商编码", "required": True, "category": "header"},
    "biztime": {"label": "订单日期", "required": True, "category": "header", "type": "Date"},
    "lyw8_mulcombofield": {"label": "下单部门编码", "required": False, "category": "header"},
    "operator_operatornumber": {"label": "采购专员编码", "required": False, "category": "header"},
    "paycondition_number": {"label": "付款条件编码", "required": False, "category": "header"},
    "billno": {"label": "采购单号", "required": False, "category": "header"},
    "trdbillno": {"label": "来源单号", "required": False, "category": "header"},
    # Constant fields (from _CONSTANT_FIELDS):
    "org_number": {"label": "采购组织编码", "required": True, "category": "header", "constant": True},
    "billtype_number": {"label": "单据类型编码", "required": True, "category": "header", "constant": True},
    "biztype_number": {"label": "业务类型编码", "required": True, "category": "header", "constant": True},
    "settlecurrency_number": {"label": "结算币别", "required": True, "category": "header", "constant": True},
    "istax": {"label": "是否含税", "required": False, "category": "header", "constant": True},
    "paymode": {"label": "付款方式", "required": True, "category": "header", "constant": True},
    "exratetable_number": {"label": "汇率表编码", "required": True, "category": "header", "constant": True},
    "exchangerate": {"label": "汇率", "required": True, "category": "header", "constant": True},
}

ENTRY_SEED = {
    "material_number": {"label": "物料编码", "required": True, "category": "entry"},
    "qty": {"label": "数量", "required": True, "category": "entry", "type": "Decimal"},
    "unit_number": {"label": "采购单位编码", "required": True, "category": "entry"},
    "priceandtax": {"label": "含税单价", "required": False, "category": "entry", "type": "Decimal"},
    "warehouse_number": {"label": "仓库编码", "required": False, "category": "entry"},
    "taxrateid_number": {"label": "税率编码", "required": False, "category": "entry"},
    # Constant entry fields:
    "ownertype": {"label": "货主类型", "required": True, "category": "entry", "constant": True},
    "linetype_number": {"label": "行类型编码", "required": True, "category": "entry", "constant": True},
    "discounttype": {"label": "折扣方式", "required": True, "category": "entry", "constant": True},
    # Org entry fields:
    "entryreqorg_number": {"label": "需求组织编码", "required": True, "category": "entry", "org_copy": True},
    "entryrecorg_number": {"label": "收料组织编码", "required": True, "category": "entry", "org_copy": True},
    "entrysettleorg_number": {"label": "结算组织编码", "required": True, "category": "entry", "org_copy": True},
    "owner_number": {"label": "货主编码", "required": True, "category": "entry", "org_copy": True},
    "deliverdate": {"label": "交货日期", "required": True, "category": "entry", "type": "Date"},
}
```

### Database Migration Skeleton (Alembic)

```python
# New tables and columns needed:

# 1. Add form_components JSON column to schemes table
# Column: form_components = Column(JSON, default=dict)

# 2. New table: scheme_steps
class SchemeStep(Base):
    __tablename__ = "scheme_steps"
    id = Column(String(36), primary_key=True)
    scheme_id = Column(String(36), ForeignKey("schemes.id"), nullable=False, index=True)
    step_order = Column(Integer, nullable=False)  # execution order
    name = Column(String(100), default="")
    # Trigger type: "yida_trigger", "kingdee_webhook", "kingdee_query", "yida_query"
    trigger_type = Column(String(50), nullable=False)
    # Target: "kingdee_api", "yida_writeback", etc.
    target_type = Column(String(50), nullable=False)
    target_api_path = Column(String(200), default="")
    # Field mappings for this step
    field_mapping = Column(JSON, default=dict)  # {kingdee_field: yida_component_id}
    response_mapping = Column(JSON, default=dict)  # fields to extract from response
    constant_fields = Column(JSON, default=dict)
    # Execution config
    retry_count = Column(Integer, default=3)
    timeout_seconds = Column(Integer, default=30)
    # Subform config (per step, may differ from scheme-level)
    subform_component_id = Column(String(100), default="")
    entry_id_yida_field = Column(String(100), default="")
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

# 3. New table: kingdee_field_catalog
class KingdeeFieldCatalog(Base):
    __tablename__ = "kingdee_field_catalog"
    id = Column(Integer, primary_key=True, autoincrement=True)
    field_name = Column(String(200), nullable=False, unique=True)
    label = Column(String(200), default="")
    category = Column(String(20), nullable=False)  # "header" or "entry"
    field_type = Column(String(50), default="String")  # String, Date, Decimal, Boolean
    is_required = Column(Boolean, default=False)
    is_constant = Column(Boolean, default=False)
    default_value = Column(String(200), default="")
    description = Column(Text, default="")
```

### Frontend Mapping UI Refactor Sketch

```tsx
// New MappingsPage layout:
// 1. "Sync Fields" button at top -> calls POST /admin/api/schemes/{id}/sync-components
// 2. Left column: YiDa fields from scheme.form_components
//    - Each field shows: label, componentId, type icon
//    - Main form fields flat list
//    - Subform fields in collapsible Collapse.Panel
// 3. Right column: Kingdee field input
//    - AutoComplete with kingdee_field_catalog as options
//    - Also allows free text input (D-14)
// 4. Save mapping button at bottom

// Key data structure for form_components (expected from API):
interface FormComponent {
  componentId: string;      // e.g. "textField_mn79ji9x"
  label: string;            // e.g. "供应商编码"
  componentType: string;    // e.g. "textField", "numberField", "tableField"
  required: boolean;
  children?: FormComponent[]; // for tableField (subform children)
}
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Hardcoded mapping dicts | DB-driven scheme mappings | Phase 4 | transform.py accepts mapping params |
| Manual component ID input | Auto-discovered component list | Phase 6 | UI shows all available fields |
| Single-step YiDa->Kingdee | Multi-step chain with 4 trigger types | Phase 6 | Major execution engine refactor |
| No type awareness | Type-aware conversion registry | Phase 6 | Automatic handling of 22 types |
| Separate webhook handling | Webhook as step in chain | Phase 6 | Unified execution model |

**Deprecated/outdated:**
- `YIDA_TO_KINGDEE_HEADER_MAP` and `YIDA_TO_KINGDEE_ENTRY_MAP` in transform.py: These hardcoded dicts are the source for seed data extraction but should not be used for new schemes after migration. They remain as fallback for schemes with no steps.
- `_CONSTANT_FIELDS`, `_ENTRY_CONSTANT_FIELDS`, `_ENTRY_ORG_FIELDS`: Move to scheme-level config (already partially done in Phase 4).

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | YiDa component definition API returns a list of component objects with fields: componentId, label, componentType, required, children (for tableField) | Component Definition API | HIGH -- may need significant parsing refactor if response structure differs |
| A2 | @dnd-kit is the best choice for step chain drag-sort editor | Frontend Step Editor | LOW -- other DnD libraries exist but @dnd-kit is standard |
| A3 | The component definition API uses GET method with query parameters (appType, systemToken, userId) similar to other YiDa APIs | YiDa API Call Pattern | MEDIUM -- may be POST or have different auth |
| A4 | SQLite JSON column can handle storing ~50-100 component definitions per scheme without performance issues | Database Design | LOW -- JSON blobs are small and not queried/indexed |
| A5 | Step data passing via `${stepN.fieldName}` syntax with simple regex substitution is sufficient | Step Executor | LOW -- no complex expressions needed per D-22 (fixed order, no conditions) |
| A6 | The existing webhook_service.py can be refactored to work as a step type without breaking existing webhook flow | Webhook Integration | MEDIUM -- need to ensure backward compat during migration |

## Open Questions (RESOLVED)

1. **YiDa Component Definition API Response Format**
   - What we know: Endpoint is `GET /v1.0/yida/forms/{formUuid}/components`, needs DingTalk access_token
   - What was unclear: Exact request parameters (query params vs body?), response structure (field names, nesting, pagination), whether subform children are nested or flat
   - **Resolution:** Plan 02 Task 1 implements `fetch_form_components()` with defensive response handling (supports both `errcode`-style and direct-result responses). The function returns raw component list for the caller to inspect. The sync-components endpoint in Plan 04 returns raw results for inspection. Runtime verification will confirm actual format.

2. **Step Chain Editor Frontend Component Choice**
   - What we know: Need drag-sort for step reordering, per-step config forms
   - What was unclear: Whether to use a linear list with drag handles or a visual flowchart-style editor
   - **Resolution:** Plan 06 uses @dnd-kit/sortable with a linear card list with drag handles, aligned with D-38 "drag-sort". Each step is a Card with inline name editing, trigger/target badges, and an expandable config panel. Visual flowchart deferred (in CONTEXT.md deferred list).

3. **Existing Scheme Migration Strategy**
   - What we know: D-36 requires backward compatibility, D-37 requires auto-migration
   - What was unclear: Whether to migrate on Alembic upgrade (data migration in migration script) or lazily on first access
   - **Resolution:** Plan 01 Task 2 uses Alembic data migration. The upgrade function creates one SchemeStep per existing scheme, merging header_mapping + entry_mapping into the step's field_mapping. The sync endpoint (Plan 04 Task 2) has dual-path execution: steps path if scheme_steps exist, legacy path if not.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python 3.10+ | Backend runtime | Assumed | 3.10+ | -- |
| Node.js | Frontend build | Assumed | -- | -- |
| SQLite | Database | Confirmed | aiosqlite | -- |
| DingTalk API access | Component definition sync | Needs testing | -- | Debug endpoint first |
| Kingdee API access | Step executor (Kingdee target steps) | Confirmed (existing) | -- | -- |

**Missing dependencies with no fallback:**
- DingTalk API access for the component definition endpoint must be confirmed during implementation. The existing DingTalkTokenManager and credentials should work since the endpoint is on the same api.dingtalk.com domain.

**Missing dependencies with fallback:**
- None identified.

## Sources

### Primary (HIGH confidence)
- `app/services/transform.py` -- Complete mapping dictionaries, conversion functions, payload assembly logic [VERIFIED: codebase]
- `app/services/yida_service.py` -- YiDa API call patterns, token usage, httpx async pattern [VERIFIED: codebase]
- `app/db/models.py` -- Current Scheme model structure, all ORM models [VERIFIED: codebase]
- `app/admin/schemes.py` -- CRUD endpoint patterns, Pydantic models [VERIFIED: codebase]
- `app/routers/api.py` -- Sync endpoint flow, scheme loading, multi-service orchestration [VERIFIED: codebase]
- `app/routers/webhook.py` -- Webhook endpoint, signature verification pattern [VERIFIED: codebase]
- `app/services/webhook_service.py` -- Webhook processing pipeline [VERIFIED: codebase]
- `app/auth/dingtalk.py` -- DingTalkTokenManager singleton pattern [VERIFIED: codebase]
- `app/frontend/src/pages/Schemes/Mappings.tsx` -- Current mapping UI [VERIFIED: codebase]
- `app/frontend/src/pages/Schemes/Create.tsx` -- Scheme creation form [VERIFIED: codebase]
- `app/frontend/src/services/api.ts` -- API client [VERIFIED: codebase]
- `app/frontend/src/App.tsx` -- Router configuration [VERIFIED: codebase]
- `宜搭接口文档/创建或更新表单数据格式说明.md` -- All 22 YiDa component types documented [VERIFIED: local doc]
- `金蝶接口文档/采购订单新增.md` -- Kingdee purchase order field reference [VERIFIED: local doc]
- `alembic/versions/ca54f4d15382_initial_tables.py` -- Migration framework established [VERIFIED: codebase]

### Secondary (MEDIUM confidence)
- `app/core/config.py` -- All settings, DATABASE_URL pattern [VERIFIED: codebase]
- `.planning/phases/06-/06-CONTEXT.md` -- 39 decisions from user discussion [VERIFIED: context document]

### Tertiary (LOW confidence)
- YiDa component definition API (`GET /v1.0/yida/forms/{formUuid}/components`) response format -- could not be verified, DingTalk docs are client-rendered SPA [UNVERIFIED: needs browser access or test call]
- @dnd-kit suitability for step chain editor -- based on general React ecosystem knowledge [ASSUMED]

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- all libraries verified in codebase, no new backend deps
- Architecture: HIGH -- existing patterns well-documented, new patterns follow established conventions
- Pitfalls: MEDIUM -- YiDa component API format is highest-risk unknown
- Database design: HIGH -- straightforward extension of existing schema
- Frontend design: MEDIUM -- step editor complexity is significant but patterns exist in Ant Design ecosystem

**Research date:** 2026-04-25
**Valid until:** 2026-05-25 (stable tech stack, YiDa API may evolve)
