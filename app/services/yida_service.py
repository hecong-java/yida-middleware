"""YiDa batchGet form data retrieval and writeback service.

Calls DingTalk new-domain API (api.dingtalk.com) v1.0 with access_token as header.
"""

import json

import httpx
import structlog

from app.auth.dingtalk import dingtalk_token_manager
from app.core.config import settings
from app.services.transform import YIDA_TO_KINGDEE_HEADER_MAP

logger = structlog.get_logger("app.services.yida")

YIDA_BATCH_GET_URL = f"{settings.YIDA_HOST}/v1.0/yida/forms/instances/ids/query"

YIDA_UPSERT_URL = f"{settings.YIDA_HOST}/v1.0/yida/forms/instances/insertOrUpdate"

YIDA_UPDATE_URL = f"{settings.YIDA_HOST}/v1.0/yida/forms/instances"

YIDA_SEARCH_URL = f"{settings.YIDA_HOST}/v1.0/yida/forms/instances/search"

YIDA_COMPONENTS_URL_TEMPLATE = f"{settings.YIDA_HOST}/v1.0/yida/forms/definitions/{{appType}}/{{formUuid}}"


async def fetch_form_instances(
    appType: str,
    formUuid: str,
    formInstanceIdList: list[str],
    systemToken: str,
    userId: str,
) -> list[dict]:
    """Fetch form instance data from YiDa via DingTalk batchGet API.

    Args:
        appType: YiDa application type code.
        formUuid: YiDa form unique identifier.
        formInstanceIdList: List of form instance IDs to query.
        systemToken: YiDa application system token.
        userId: Operator user ID for YiDa API.

    Returns:
        List of form instance dicts, each containing formData.

    Raises:
        ValueError: If YiDa API returns an error.
        httpx.HTTPStatusError: If the HTTP request fails.
    """
    token = await dingtalk_token_manager.get_token()

    headers = {"x-acs-dingtalk-access-token": token}
    body = {
        "appType": appType,
        "formUuid": formUuid,
        "formInstanceIdList": formInstanceIdList,
        "systemToken": systemToken,
        "userId": userId,
        "needFormInstanceValue": True,
    }

    logger.info(
        "yida_batchget_request",
        formUuid=formUuid,
        instanceCount=len(formInstanceIdList),
    )

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(YIDA_BATCH_GET_URL, headers=headers, json=body)
        response.raise_for_status()
        data = response.json()

    # New v1.0 API returns result directly without errcode wrapper.
    # Fallback: also handle old-style errcode response if needed.
    if "errcode" in data:
        errcode = data.get("errcode", -1)
        errmsg = data.get("errmsg", "unknown error")
        if errcode != 0:
            logger.error(
                "yida_batchget_error",
                errcode=errcode,
                errmsg=errmsg,
                formUuid=formUuid,
            )
            raise ValueError(f"YiDa API error: errcode={errcode}, errmsg={errmsg}")
        result = data.get("result", [])
    else:
        result = data.get("result", [])

    logger.info(
        "yida_batchget_success",
        formUuid=formUuid,
        resultCount=len(result),
    )
    return result


async def fetch_form_components(
    formUuid: str,
    appType: str,
    systemToken: str,
    userId: str,
) -> list[dict]:
    """Fetch form component definitions from YiDa via DingTalk OpenAPI.

    Per updated API doc: GET /v1.0/yida/forms/definitions/{appType}/{formUuid}
    Query params: systemToken, userId, language (optional).
    Response: {result: [{label, componentName, fieldId, parentId}, ...]}

    Note: The appType path parameter requires the DingTalk application code
    (e.g. APP_XXXX), NOT the form type (process/default). Falls back to
    settings.YIDA_APP_TYPE if appType looks like a form type.

    Args:
        formUuid: YiDa form unique identifier.
        appType: YiDa application code (e.g. APP_XXXX) or form type.
        systemToken: YiDa application system token.
        userId: Operator user ID for YiDa API.

    Returns:
        List of component definition dicts with fields:
        label, componentName, fieldId, parentId.

    Raises:
        ValueError: If YiDa API returns an error.
        httpx.HTTPStatusError: If the HTTP request fails.
    """
    token = await dingtalk_token_manager.get_token()
    headers = {"x-acs-dingtalk-access-token": token}

    # Use actual app code from config if appType is a form type (process/default)
    actual_app_type = appType
    if appType in ("process", "default", ""):
        actual_app_type = settings.YIDA_APP_TYPE
        if not actual_app_type:
            raise ValueError("YIDA_APP_TYPE not configured — needed for component definitions API")

    url = YIDA_COMPONENTS_URL_TEMPLATE.format(appType=actual_app_type, formUuid=formUuid)
    params = {
        "systemToken": systemToken,
        "userId": userId,
        "language": "zh_CN",
    }

    logger.info("yida_components_request", formUuid=formUuid)

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(url, headers=headers, params=params)
        response.raise_for_status()
        data = response.json()

    # Handle both errcode-style and direct-result responses.
    if "errcode" in data:
        errcode = data.get("errcode", -1)
        errmsg = data.get("errmsg", "unknown error")
        if errcode != 0:
            logger.error(
                "yida_components_error",
                errcode=errcode, errmsg=errmsg, formUuid=formUuid,
            )
            raise ValueError(f"YiDa components API error: errcode={errcode}, errmsg={errmsg}")
        result = data.get("result", [])
    else:
        result = data.get("result", [])

    logger.info("yida_components_success", formUuid=formUuid, componentCount=len(result) if isinstance(result, list) else 0)
    return result if isinstance(result, list) else []


async def search_form_instance_by_billno(
    billno: str,
    appType: str,
    formUuid: str,
    systemToken: str,
    userId: str,
) -> str | None:
    """Search YiDa form instance by billno to get the formInstanceId.

    Uses the YiDa search API with ``searchFieldJson`` to find the instance
    matching the given purchase order number.

    Args:
        billno: Purchase order number to search for.
        appType: YiDa application type code.
        formUuid: YiDa form unique identifier.
        systemToken: YiDa application system token.
        userId: Operator user ID for YiDa API.

    Returns:
        Form instance ID string if found, else None.
    """
    token = await dingtalk_token_manager.get_token()

    headers = {"x-acs-dingtalk-access-token": token}

    billno_mapping = YIDA_TO_KINGDEE_HEADER_MAP.get("billno", ("serialNumberField_mn79ji9t", False))
    billno_yida_id = billno_mapping[0] if isinstance(billno_mapping, tuple) else billno_mapping

    search_field = json.dumps({billno_yida_id: billno}, ensure_ascii=False)

    body = {
        "appType": appType,
        "systemToken": systemToken,
        "userId": userId,
        "formUuid": formUuid,
        "searchFieldJson": search_field,
        "currentPage": 1,
        "pageSize": 10,
    }

    logger.info("yida_search_request", billno=billno)

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(YIDA_SEARCH_URL, headers=headers, json=body)
        response.raise_for_status()
        data = response.json()

    if "errcode" in data:
        errcode = data.get("errcode", -1)
        if errcode != 0:
            errmsg = data.get("errmsg", "unknown error")
            logger.error("yida_search_error", errcode=errcode, errmsg=errmsg, billno=billno)
            return None

    result_list = data.get("result", [])
    if not result_list:
        logger.warning("yida_search_not_found", billno=billno)
        return None

    # result is a list of matching instances; take the first one.
    instance_id = result_list[0].get("formInstanceId", "")
    logger.info("yida_search_found", billno=billno, formInstanceId=instance_id)
    return instance_id or None


def _build_billno_search_condition(billno: str) -> str:
    """Build searchCondition in YiDa insertOrUpdate array format.

    Format reference:
        [{"key":"componentId","value":"value","type":"TEXT","operator":"eq","componentName":"SerialNumber"}]
    """
    billno_mapping = YIDA_TO_KINGDEE_HEADER_MAP.get("billno", ("serialNumberField_mn79ji9t", False))
    billno_yida_id = billno_mapping[0] if isinstance(billno_mapping, tuple) else billno_mapping

    return json.dumps([{
        "key": billno_yida_id,
        "value": billno,
        "type": "TEXT",
        "operator": "eq",
        "componentName": "SerialNumber",
    }], ensure_ascii=False)


async def update_form_instance(
    formInstanceId: str,
    form_data: dict,
    appType: str,
    formUuid: str,
    systemToken: str,
    userId: str,
) -> dict:
    """Update a YiDa form instance directly by formInstanceId via PUT API.

    Uses ``PUT /v1.0/yida/forms/instances`` to update an existing form
    instance identified by its formInstanceId. This bypasses the need
    for searchCondition which does not support serialNumberField.

    Args:
        formInstanceId: YiDa form instance ID to update.
        form_data: Transformed YiDa formData dict.
        appType: YiDa application type code.
        formUuid: YiDa form unique identifier.
        systemToken: YiDa application system token.
        userId: Operator user ID for YiDa API.

    Returns:
        Dict with success boolean and result/error info.
    """
    token = await dingtalk_token_manager.get_token()

    headers = {"x-acs-dingtalk-access-token": token}

    form_data_str = json.dumps(form_data, ensure_ascii=False)

    body = {
        "appType": appType,
        "formUuid": formUuid,
        "formInstanceId": formInstanceId,
        "systemToken": systemToken,
        "userId": userId,
        "updateFormDataJson": form_data_str,
    }

    logger.info("yida_update_request", formInstanceId=formInstanceId)

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.put(YIDA_UPDATE_URL, headers=headers, json=body)
        if response.status_code >= 400:
            error_body = response.text
            logger.error(
                "yida_update_http_error",
                status=response.status_code,
                body=error_body,
                formInstanceId=formInstanceId,
            )
            return {"success": False, "error": f"YiDa update HTTP {response.status_code}: {error_body}"}
        data = response.json()

    # Handle errcode-style response.
    if "errcode" in data:
        errcode = data.get("errcode", -1)
        if errcode != 0:
            errmsg = data.get("errmsg", "unknown error")
            logger.error("yida_update_error", errcode=errcode, errmsg=errmsg, formInstanceId=formInstanceId)
            return {"success": False, "error": f"YiDa update error: {errmsg}"}

    result = data.get("result", True)
    logger.info("yida_update_success", formInstanceId=formInstanceId, result=result)
    return {"success": True, "result": result}


async def writeback_kingdee_changes(
    billno: str,
    form_data: dict,
    appType: str,
    formUuid: str,
    systemToken: str,
    userId: str,
    formInstanceId: str | None = None,
) -> dict:
    """Write Kingdee order data back to YiDa.

    When ``formInstanceId`` is provided, uses the PUT update API directly
    (preferred — works reliably without searchCondition limitations).

    When ``formInstanceId`` is not provided, falls back to the insertOrUpdate
    API with searchCondition matching by billno.

    Args:
        billno: Purchase order number (used as search key for fallback).
        form_data: Transformed YiDa formData dict.
        appType: YiDa application type code.
        formUuid: YiDa form unique identifier.
        systemToken: YiDa application system token.
        userId: Operator user ID for YiDa API.
        formInstanceId: Optional YiDa form instance ID for direct update.

    Returns:
        Dict with success boolean and result/error info.
    """
    # Preferred path: direct update by formInstanceId.
    if formInstanceId:
        return await update_form_instance(
            formInstanceId=formInstanceId,
            form_data=form_data,
            appType=appType,
            formUuid=formUuid,
            systemToken=systemToken,
            userId=userId,
        )

    # Fallback: insertOrUpdate with searchCondition by billno.
    token = await dingtalk_token_manager.get_token()

    headers = {"x-acs-dingtalk-access-token": token}

    form_data_str = json.dumps(form_data, ensure_ascii=False)
    search_condition = _build_billno_search_condition(billno)

    body = {
        "appType": appType,
        "formUuid": formUuid,
        "systemToken": systemToken,
        "userId": userId,
        "formDataJson": form_data_str,
        "searchCondition": search_condition,
    }

    logger.info("yida_writeback_request_fallback", billno=billno)

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(YIDA_UPSERT_URL, headers=headers, json=body)
        if response.status_code >= 400:
            error_body = response.text
            logger.error(
                "yida_writeback_http_error",
                status=response.status_code,
                body=error_body,
                billno=billno,
            )
            return {"success": False, "error": f"YiDa upsert HTTP {response.status_code}: {error_body}"}
        data = response.json()

    # New v1.0 API returns result directly; fallback to errcode style.
    if "errcode" in data:
        errcode = data.get("errcode", -1)
        if errcode != 0:
            errmsg = data.get("errmsg", "unknown error")
            logger.error("yida_writeback_error", errcode=errcode, errmsg=errmsg, billno=billno)
            return {"success": False, "error": f"YiDa upsert error: {errmsg}"}
        instance_id = data.get("result", "")
    else:
        instance_id = data.get("result", "")

    logger.info("yida_writeback_success", billno=billno, instanceId=instance_id)
    return {"success": True, "instance_id": instance_id}
