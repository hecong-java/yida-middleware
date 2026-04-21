# Phase 3: Data Flow Engine - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-21
**Phase:** 03-data-flow-engine
**Areas discussed:** YiDa API Parameters, Data Grouping Strategy, Field Mapping Approach, Error Handling Strategy

---

## YiDa API Parameters

| Option | Description | Selected |
|--------|-------------|----------|
| All from request body | All 5 params (appType, formUuid, formInstanceIdList, systemToken, userId) come from request body. Most flexible. | ✓ |
| Config + request | appType, systemToken, userId in .env config; formUuid and formInstanceIdList from request. Less flexible but simpler connector config. | |
| Mostly config, only IDs from request | appType, systemToken, userId, formUuid all in .env; only formInstanceIdList from request. Simplest connector but requires redeploy to change form. | |

**User's choice:** All from request body
**Notes:** User preferred maximum flexibility — YiDa connector passes everything. This updates the API-01 contract beyond what ROADMAP originally specified.

---

## Data Grouping Strategy

| Option | Description | Selected |
|--------|-------------|----------|
| Full grouping logic | Group by supplier+org+date, produce multiple purchase orders per request. More robust but more complex. | |
| Single group per request | Assume all instances share same header fields, form one purchase order. Matches PROJECT.md "同批次假设". | ✓ |
| Validate + single group | Validate header consistency across instances, return 422 if they differ. Safety net without full grouping. | |

**User's choice:** Single group per request
**Notes:** Demo-stage simplification. All instances in one request belong to one purchase order.

---

## Field Mapping Approach

| Option | Description | Selected |
|--------|-------------|----------|
| Map from real YiDa field IDs | Use actual component identifiers (textField_xxx). User provides field IDs at implementation time. | ✓ |
| Use descriptive names | Use Chinese names (供应商编码, 物料编码) as YiDa keys. Match pseudocode but may not reflect real data. | |
| Configurable mapping dict | Define mapping as Python dict/config for Phase 2 upgrade. Future-proof but overkill for Demo. | |

**User's choice:** Map from real YiDa field IDs
**Notes:** User wants accurate mapping based on actual form field identifiers. Will provide field IDs during implementation.

---

## Error Handling Strategy

| Option | Description | Selected |
|--------|-------------|----------|
| Fail-fast whole request | Any failure returns error immediately. No partial success. Simplest. | ✓ |
| Skip bad, submit valid ones | Skip invalid instances, return partial success. More complex response model. | |
| Collect all errors, then fail | Validate all instances first, return all errors at once. Never calls Kingdee if any invalid. | |

**User's choice:** Fail-fast whole request
**Notes:** Simple error model for Demo. Validates all instances before calling Kingdee API.

---

## Response Format

| Option | Description | Selected |
|--------|-------------|----------|
| Flat response | {success: bool, error: str|null, data: object|null}. Simple, matches API-03. | ✓ |
| Detailed diagnostic response | Richer details with formUuid, instanceCount, elapsed_ms. Over-engineered for Demo. | |

**User's choice:** Flat response
**Notes:** Clean and simple. Data field contains Kingdee response on success.

---

## Claude's Discretion

- Exact YiDa formData parsing details
- httpx client reuse pattern
- Mapping dict file location
- Logging granularity
- Number type conversion details

## Deferred Ideas

None — discussion stayed within phase scope
