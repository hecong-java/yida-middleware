"""Tests for the logging middleware (app.core.logging)."""

import json
import logging

import structlog


def test_logging_middleware_captures_request(client, caplog):
    """Request to /health produces log output containing method, path, status_code, duration_ms."""
    with caplog.at_level(logging.INFO):
        response = client.get("/health")

    assert response.status_code == 200

    # Find the structured log entry for the /health request.
    # The RequestLoggingMiddleware uses structlog's get_logger("app.access")
    # and logs via logger.info("http_request", method=..., path=..., ...).
    log_records = [r for r in caplog.records if r.name == "app.access"]
    assert len(log_records) > 0, "Expected at least one log record from app.access logger"

    # The getMessage() output contains all the structlog-bound fields as a
    # dict-like string (structlog renders them into the message).
    record = log_records[-1]
    message = record.getMessage()

    # Verify the structured fields are present in the log output
    assert "GET" in message
    assert "/health" in message
    assert "200" in message
    assert "duration_ms" in message


def test_logging_output_is_json(client):
    """Log output from a request is valid JSON (can be parsed by json.loads).

    We capture stderr output by adding a custom handler with JSON formatter,
    then verify the formatted output is parseable JSON.
    """
    import io

    # Add a handler that captures the ProcessorFormatter output (real JSON)
    root_logger = logging.getLogger()
    handler = logging.StreamHandler(io.StringIO())

    # Re-use the same ProcessorFormatter that setup_logging configured
    # (structlog's JSONRenderer is already in the root handler chain)
    # Find the existing handler's formatter
    existing_formatters = [
        h.formatter for h in root_logger.handlers
        if isinstance(h.formatter, structlog.stdlib.ProcessorFormatter)
    ]
    if existing_formatters:
        handler.setFormatter(existing_formatters[0])
    else:
        # Fallback: set up a minimal JSON formatter
        from app.core.logging import setup_logging
        setup_logging("INFO")
        # Re-acquire formatter
        for h in root_logger.handlers:
            if isinstance(h.formatter, structlog.stdlib.ProcessorFormatter):
                handler.setFormatter(h.formatter)
                break

    stream: io.StringIO = handler.stream  # type: ignore[assignment]
    root_logger.addHandler(handler)

    try:
        response = client.get("/health")
        assert response.status_code == 200

        output = stream.getvalue().strip()
        lines = output.splitlines()

        json_found = False
        for line in lines:
            if "/health" in line or "http_request" in line:
                parsed = json.loads(line)
                json_found = True
                assert "method" in parsed
                assert parsed["method"] == "GET"
                assert parsed["path"] == "/health"
                assert parsed["status_code"] == 200
                assert "duration_ms" in parsed
                break

        assert json_found, (
            "Expected at least one JSON-formatted log line containing 'health'. "
            f"Output was:\n{output}"
        )
    finally:
        root_logger.removeHandler(handler)
