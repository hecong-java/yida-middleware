"""YiDa batchGet form data retrieval service.

Calls DingTalk old-domain API (oapi.dingtalk.com) with access_token as query parameter.
"""

import httpx
import structlog

from app.auth.dingtalk import dingtalk_token_manager
from app.core.config import settings

logger = structlog.get_logger("app.services.yida")

YIDA_BATCH_GET_URL = f"{settings.DINGTALK_HOST}/topapi/yida/instance/ids/get"
YIDA_COMPONENTS_URL_TEMPLATE = f"{settings.YIDA_HOST}/v1.0/yida/forms/{{formUuid}}/components"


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
        ValueError: If YiDa API returns a non-zero errcode.
        httpx.HTTPStatusError: If the HTTP request fails.
    """
    token = await dingtalk_token_manager.get_token()

    params = {"access_token": token}
    body = {
        "appType": appType,
        "formUuid": formUuid,
        "formInstanceIdList": formInstanceIdList,
        "systemToken": systemToken,
        "userId": userId,
    }

    logger.info(
        "yida_batchget_request",
        formUuid=formUuid,
        instanceCount=len(formInstanceIdList),
    )

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(YIDA_BATCH_GET_URL, params=params, json=body)
        response.raise_for_status()
        data = response.json()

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

    Per D-01: calls GET /v1.0/yida/forms/{formUuid}/components.
    Per D-05: single API call returns main form + subform (tableField) components.

    The API response format is uncertain (documented as needing verification).
    This function returns the raw component list for the caller to parse.
    Handles both possible response formats:
    - Old-style: {errcode: 0, result: [...]}
    - New-style: {result: [...]}

    Args:
        formUuid: YiDa form unique identifier.
        appType: YiDa application type code.
        systemToken: YiDa application system token.
        userId: Operator user ID for YiDa API.

    Returns:
        List of component definition dicts. Each dict is expected to have
        fields like componentId, label, componentType, but the exact format
        is returned as-is from the API for inspection.

    Raises:
        ValueError: If YiDa API returns an error (per D-07: block on failure).
        httpx.HTTPStatusError: If the HTTP request fails.
    """
    token = await dingtalk_token_manager.get_token()
    headers = {"x-acs-dingtalk-access-token": token}
    url = YIDA_COMPONENTS_URL_TEMPLATE.format(formUuid=formUuid)
    params = {
        "appType": appType,
        "systemToken": systemToken,
        "userId": userId,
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
