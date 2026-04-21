"""Integration tests for the full data pipeline: YiDa -> Transform -> Kingdee.

Covers requirements DATA-01 through API-03.
"""

import json
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from starlette.testclient import TestClient


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

API_KEY = "test-api-key"
VALID_BODY = {
    "appType": "APP_X8TEST01",
    "formUuid": "FORM-TEST-001",
    "formInstanceIdList": ["inst001", "inst002", "inst003"],
    "systemToken": "sys_token_abc",
    "userId": "user123",
}

# Mock YiDa formData with all required fields populated.
MOCK_FORM_INSTANCES = [
    {
        "formData": {
            "textField_org_number": "ORG001",
            "textField_supplier_number": "SUP001",
            "textField_biztime": "2026-04-21",
            "textField_material_number": "MAT001",
            "numberField_qty": "100",
            "textField_unit_number": "PCS",
            "textField_deliverdate": "2026-05-01",
        },
    },
    {
        "formData": {
            "textField_org_number": "ORG001",
            "textField_supplier_number": "SUP001",
            "textField_biztime": "2026-04-21",
            "textField_material_number": "MAT002",
            "numberField_qty": "200",
            "textField_unit_number": "PCS",
            "textField_deliverdate": "2026-05-01",
        },
    },
    {
        "formData": {
            "textField_org_number": "ORG001",
            "textField_supplier_number": "SUP001",
            "textField_biztime": "2026-04-21",
            "textField_material_number": "MAT003",
            "numberField_qty": "743.86",
            "textField_unit_number": "KG",
            "textField_deliverdate": "2026-05-15",
        },
    },
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_yida_response(errcode: int = 0, errmsg: str = "ok", result=None):
    """Build a mock YiDa API response dict."""
    return {
        "errcode": errcode,
        "errmsg": errmsg,
        "result": result if result is not None else MOCK_FORM_INSTANCES,
    }


def _make_kingdee_response(status: bool = True, data: dict | None = None):
    """Build a mock Kingdee API response dict."""
    if status:
        return {"status": True, "data": data or {"id": "PO-001"}}
    return {"status": False, "message": "Business error"}


def _mock_httpx_response(status_code: int = 200, json_data: dict | None = None):
    """Create a mock httpx.Response."""
    resp = MagicMock(spec=httpx.Response)
    resp.status_code = status_code
    resp.json.return_value = json_data or {}
    resp.text = json.dumps(json_data or {})
    resp.raise_for_status = MagicMock()
    if status_code >= 400:
        resp.raise_for_status.side_effect = httpx.HTTPStatusError(
            f"{status_code}",
            request=MagicMock(),
            response=resp,
        )
    return resp


def _mock_async_client(post_return=None, post_side_effect=None):
    """Create a mock httpx.AsyncClient that works as async context manager.

    The mock is a MagicMock whose return_value (when called as constructor)
    has __aenter__ returning itself and __aexit__ returning False.
    """
    # The instance returned by the constructor (AsyncClient(...))
    instance = MagicMock()
    instance.__aenter__ = AsyncMock(return_value=instance)
    instance.__aexit__ = AsyncMock(return_value=False)

    if post_side_effect is not None:
        instance.post = AsyncMock(side_effect=post_side_effect)
    else:
        instance.post = AsyncMock(return_value=post_return)

    # The class mock: AsyncClient(...) -> instance
    cls_mock = MagicMock(return_value=instance)
    cls_mock._instance = instance  # keep reference for assertions
    return cls_mock


# ---------------------------------------------------------------------------
# API-01 / API-02 -- Request validation tests (via TestClient)
# ---------------------------------------------------------------------------


class TestRequestValidation:
    """POST /api/purchase-order/sync request validation."""

    def test_valid_body_returns_200(self, client: TestClient):
        """Valid request body with mocked external calls returns 200."""
        with (
            patch("app.routers.api.fetch_form_instances", new_callable=AsyncMock, return_value=MOCK_FORM_INSTANCES) as mock_fetch,
            patch("app.routers.api.create_purchase_order", new_callable=AsyncMock, return_value={"success": True, "data": {"id": "PO-001"}, "error": None}),
        ):
            response = client.post(
                "/api/purchase-order/sync",
                json=VALID_BODY,
                headers={"X-API-Key": API_KEY},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        mock_fetch.assert_called_once()

    def test_missing_fields_returns_422(self, client: TestClient):
        """Missing required fields returns 422."""
        response = client.post(
            "/api/purchase-order/sync",
            json={"appType": "APP_TEST"},
            headers={"X-API-Key": API_KEY},
        )
        assert response.status_code == 422

    def test_empty_instance_list_returns_422(self, client: TestClient):
        """Empty formInstanceIdList returns 422."""
        body = {**VALID_BODY, "formInstanceIdList": []}
        response = client.post(
            "/api/purchase-order/sync",
            json=body,
            headers={"X-API-Key": API_KEY},
        )
        assert response.status_code == 422

    def test_too_many_instances_returns_422(self, client: TestClient):
        """formInstanceIdList > 100 items returns 422."""
        body = {**VALID_BODY, "formInstanceIdList": [f"inst{i}" for i in range(101)]}
        response = client.post(
            "/api/purchase-order/sync",
            json=body,
            headers={"X-API-Key": API_KEY},
        )
        assert response.status_code == 422

    def test_no_api_key_returns_401(self, client: TestClient):
        """Request without X-API-Key header returns 401."""
        response = client.post(
            "/api/purchase-order/sync",
            json=VALID_BODY,
        )
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# DATA-01 / DATA-02 -- YiDa data acquisition tests
# ---------------------------------------------------------------------------


class TestYiDaService:
    """YiDa batchGet form data retrieval."""

    @pytest.mark.asyncio
    async def test_fetch_uses_access_token_as_query_param(self):
        """fetch_form_instances passes access_token as query parameter, not header."""
        with (
            patch("app.services.yida_service.dingtalk_token_manager.get_token", new_callable=AsyncMock, return_value="fake_dingtalk_token"),
            patch("app.services.yida_service.httpx.AsyncClient") as mock_client_cls,
        ):
            mock_instance = MagicMock()
            mock_instance.__aenter__ = AsyncMock(return_value=mock_instance)
            mock_instance.__aexit__ = AsyncMock(return_value=False)
            mock_instance.post = AsyncMock(
                return_value=_mock_httpx_response(200, _make_yida_response())
            )
            mock_client_cls.return_value = mock_instance

            from app.services.yida_service import fetch_form_instances

            result = await fetch_form_instances(
                appType="APP_TEST",
                formUuid="FORM-001",
                formInstanceIdList=["inst001"],
                systemToken="token",
                userId="user1",
            )

        # Verify access_token was passed as query param
        call_args = mock_instance.post.call_args
        assert "params" in call_args.kwargs
        assert call_args.kwargs["params"]["access_token"] == "fake_dingtalk_token"
        assert len(result) == 3

    @pytest.mark.asyncio
    async def test_errcode_nonzero_raises_valueerror(self):
        """Non-zero errcode from YiDa API raises ValueError."""
        with (
            patch("app.services.yida_service.dingtalk_token_manager.get_token", new_callable=AsyncMock, return_value="fake_dingtalk_token"),
            patch("app.services.yida_service.httpx.AsyncClient") as mock_client_cls,
        ):
            mock_instance = MagicMock()
            mock_instance.__aenter__ = AsyncMock(return_value=mock_instance)
            mock_instance.__aexit__ = AsyncMock(return_value=False)
            mock_instance.post = AsyncMock(
                return_value=_mock_httpx_response(200, _make_yida_response(errcode=1, errmsg="invalid token"))
            )
            mock_client_cls.return_value = mock_instance

            from app.services.yida_service import fetch_form_instances

            with pytest.raises(ValueError, match="errcode=1"):
                await fetch_form_instances(
                    appType="APP_TEST",
                    formUuid="FORM-001",
                    formInstanceIdList=["inst001"],
                    systemToken="token",
                    userId="user1",
                )


# ---------------------------------------------------------------------------
# XFORM-01 / XFORM-02 / XFORM-03 -- Data transformation tests
# ---------------------------------------------------------------------------


class TestTransform:
    """Field mapping and payload assembly."""

    def test_build_payload_with_3_instances(self):
        """3 instances produce billentry with 3 rows."""
        from app.services.transform import build_kingdee_payload

        result = build_kingdee_payload(MOCK_FORM_INSTANCES)
        assert "data" in result
        assert len(result["data"]) == 1

        header = result["data"][0]
        assert "billentry" in header
        assert len(header["billentry"]) == 3

    def test_header_from_first_instance(self):
        """Header fields come from first instance's formData."""
        from app.services.transform import build_kingdee_payload

        result = build_kingdee_payload(MOCK_FORM_INSTANCES)
        header = result["data"][0]

        assert header["org_number"] == "ORG001"
        assert header["supplier_number"] == "SUP001"
        assert header["biztime"] == "2026-04-21"

    def test_constant_fields_set(self):
        """Constant fields are properly hardcoded."""
        from app.services.transform import build_kingdee_payload

        result = build_kingdee_payload(MOCK_FORM_INSTANCES)
        header = result["data"][0]

        assert header["billtype_number"] == "pm_PurOrderBill_STD_BT_S"
        assert header["biztype_number"] == "110"
        assert header["ownertype"] == "bos_org"
        assert header["linetype_number"] == "010"
        assert header["discounttype"] == "NULL"  # STRING "NULL", not None
        assert header["settlecurrency_number"] == "CNY"
        assert header["paymode"] == "CREDIT"
        assert header["exratetable_number"] == "ERT-01"
        assert header["exchangerate"] == "1"

    def test_entry_org_fields_match_header(self):
        """Entry org fields copy from header org_number value."""
        from app.services.transform import build_kingdee_payload

        result = build_kingdee_payload(MOCK_FORM_INSTANCES)
        header = result["data"][0]

        for entry in header["billentry"]:
            assert entry["entryreqorg_number"] == "ORG001"
            assert entry["entryrecorg_number"] == "ORG001"
            assert entry["entrysettleorg_number"] == "ORG001"
            assert entry["owner_number"] == "ORG001"

    def test_entry_fields_mapped(self):
        """Entry fields are mapped from YiDa formData."""
        from app.services.transform import build_kingdee_payload

        result = build_kingdee_payload(MOCK_FORM_INSTANCES)
        entries = result["data"][0]["billentry"]

        assert entries[0]["material_number"] == "MAT001"
        assert entries[0]["qty"] == "100"
        assert entries[0]["unit_number"] == "PCS"
        assert entries[0]["deliverdate"] == "2026-05-01"

        assert entries[2]["material_number"] == "MAT003"
        assert entries[2]["qty"] == "743.86"

    def test_discounttype_is_string_null(self):
        """discounttype must be the string 'NULL', not JSON null."""
        from app.services.transform import build_kingdee_payload

        result = build_kingdee_payload(MOCK_FORM_INSTANCES)
        header = result["data"][0]

        assert header["discounttype"] == "NULL"
        assert header["discounttype"] is not None

    def test_missing_required_field_raises_valueerror(self):
        """Missing formData fields raise ValueError with field names."""
        from app.services.transform import build_kingdee_payload

        instances = [
            {
                "formData": {
                    "textField_org_number": "ORG001",
                    "textField_supplier_number": "SUP001",
                    "textField_biztime": "2026-04-21",
                    # Missing: textField_material_number
                    "numberField_qty": "100",
                    "textField_unit_number": "PCS",
                    "textField_deliverdate": "2026-05-01",
                },
            },
        ]

        with pytest.raises(ValueError, match="textField_material_number"):
            build_kingdee_payload(instances)

    def test_empty_instance_list_raises_valueerror(self):
        """Empty instance list raises ValueError."""
        from app.services.transform import build_kingdee_payload

        with pytest.raises(ValueError, match="No form instances"):
            build_kingdee_payload([])


# ---------------------------------------------------------------------------
# KING-01 / KING-02 / KING-03 -- Kingdee API call tests
# ---------------------------------------------------------------------------


class TestKingdeeService:
    """Kingdee purchase order creation."""

    @pytest.mark.asyncio
    async def test_correct_headers_sent(self):
        """create_purchase_order sends correct headers (accesstoken, X-KDApi-AppID, x-acgw-identity)."""
        with (
            patch("app.services.kingdee_service.kingdee_token_manager.get_token", new_callable=AsyncMock, return_value="fake_kingdee_token"),
            patch("app.services.kingdee_service.httpx.AsyncClient") as mock_client_cls,
        ):
            mock_instance = MagicMock()
            mock_instance.__aenter__ = AsyncMock(return_value=mock_instance)
            mock_instance.__aexit__ = AsyncMock(return_value=False)
            mock_instance.post = AsyncMock(
                return_value=_mock_httpx_response(200, _make_kingdee_response(True))
            )
            mock_client_cls.return_value = mock_instance

            from app.services.kingdee_service import create_purchase_order

            result = await create_purchase_order({"data": [{"test": True}]})

        # Verify headers
        call_args = mock_instance.post.call_args
        headers = call_args.kwargs.get("headers", {})
        assert headers["accesstoken"] == "fake_kingdee_token"
        assert headers["X-KDApi-AppID"] == "NEIBU"
        assert headers["x-acgw-identity"] == "test_kingdee_identity"
        assert headers["Content-Type"] == "application/json"

        assert result["success"] is True

    @pytest.mark.asyncio
    async def test_401_triggers_force_refresh_and_retry(self):
        """401 response triggers force_refresh + single retry."""
        with (
            patch("app.services.kingdee_service.kingdee_token_manager.get_token", new_callable=AsyncMock, return_value="fake_kingdee_token"),
            patch("app.services.kingdee_service.kingdee_token_manager.force_refresh", new_callable=AsyncMock, return_value="fake_kingdee_token_new") as mock_refresh,
            patch("app.services.kingdee_service.httpx.AsyncClient") as mock_client_cls,
        ):
            mock_instance = MagicMock()
            mock_instance.__aenter__ = AsyncMock(return_value=mock_instance)
            mock_instance.__aexit__ = AsyncMock(return_value=False)

            # First call returns 401, second call succeeds.
            mock_instance.post = AsyncMock(
                side_effect=[
                    _mock_httpx_response(401, {"message": "unauthorized"}),
                    _mock_httpx_response(200, _make_kingdee_response(True)),
                ]
            )
            mock_client_cls.return_value = mock_instance

            from app.services.kingdee_service import create_purchase_order

            result = await create_purchase_order({"data": [{"test": True}]})

        mock_refresh.assert_called_once()
        assert mock_instance.post.call_count == 2
        assert result["success"] is True

        # Verify second call used the refreshed token.
        second_call_headers = mock_instance.post.call_args_list[1].kwargs.get(
            "headers", {}
        )
        assert second_call_headers["accesstoken"] == "fake_kingdee_token_new"

    @pytest.mark.asyncio
    async def test_non_401_error_returns_error_message(self):
        """Non-401 HTTP error returns error message."""
        with (
            patch("app.services.kingdee_service.kingdee_token_manager.get_token", new_callable=AsyncMock, return_value="fake_kingdee_token"),
            patch("app.services.kingdee_service.httpx.AsyncClient") as mock_client_cls,
        ):
            mock_instance = MagicMock()
            mock_instance.__aenter__ = AsyncMock(return_value=mock_instance)
            mock_instance.__aexit__ = AsyncMock(return_value=False)
            mock_instance.post = AsyncMock(
                return_value=_mock_httpx_response(500, {"message": "Internal Server Error"})
            )
            mock_client_cls.return_value = mock_instance

            from app.services.kingdee_service import create_purchase_order

            result = await create_purchase_order({"data": [{"test": True}]})

        assert result["success"] is False
        assert "500" in result["error"]

    @pytest.mark.asyncio
    async def test_kingdee_business_error_returns_failure(self):
        """Kingdee response with status=False returns failure."""
        with (
            patch("app.services.kingdee_service.kingdee_token_manager.get_token", new_callable=AsyncMock, return_value="fake_kingdee_token"),
            patch("app.services.kingdee_service.httpx.AsyncClient") as mock_client_cls,
        ):
            mock_instance = MagicMock()
            mock_instance.__aenter__ = AsyncMock(return_value=mock_instance)
            mock_instance.__aexit__ = AsyncMock(return_value=False)
            mock_instance.post = AsyncMock(
                return_value=_mock_httpx_response(200, _make_kingdee_response(False))
            )
            mock_client_cls.return_value = mock_instance

            from app.services.kingdee_service import create_purchase_order

            result = await create_purchase_order({"data": [{"test": True}]})

        assert result["success"] is False
        assert result["error"] is not None


# ---------------------------------------------------------------------------
# API-03 -- Response format tests (full pipeline via TestClient)
# ---------------------------------------------------------------------------


class TestResponseFormat:
    """Full pipeline response format."""

    def test_success_response_format(self, client: TestClient):
        """Successful sync returns {success: True, data: {...}, error: None}."""
        with (
            patch("app.routers.api.fetch_form_instances", new_callable=AsyncMock, return_value=MOCK_FORM_INSTANCES),
            patch("app.routers.api.create_purchase_order", new_callable=AsyncMock, return_value={"success": True, "data": {"id": "PO-123"}, "error": None}),
        ):
            response = client.post(
                "/api/purchase-order/sync",
                json=VALID_BODY,
                headers={"X-API-Key": API_KEY},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"] is not None
        assert data["error"] is None

    def test_failure_response_format(self, client: TestClient):
        """Failed sync returns {success: False, error: '...', data: None}."""
        with (
            patch("app.routers.api.fetch_form_instances", new_callable=AsyncMock, side_effect=ValueError("YiDa API error: errcode=1, errmsg=fail")),
        ):
            response = client.post(
                "/api/purchase-order/sync",
                json=VALID_BODY,
                headers={"X-API-Key": API_KEY},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert data["error"] is not None
        assert "errcode=1" in data["error"]

    def test_validation_error_in_pipeline(self, client: TestClient):
        """Transform validation error returns failure response."""
        with (
            patch("app.routers.api.fetch_form_instances", new_callable=AsyncMock, return_value=[
                {"formData": {"textField_org_number": "ORG001"}},  # Missing other fields
            ]),
        ):
            response = client.post(
                "/api/purchase-order/sync",
                json=VALID_BODY,
                headers={"X-API-Key": API_KEY},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert "missing" in data["error"].lower()
