from app.services.parser.parser_service import ParserService


def test_parser_handles_json_log_line() -> None:
    parser = ParserService()
    events = parser.parse([
        '{"timestamp":"2026-04-05T10:00:00Z","service":"payment-service","env":"prod","message":"database timeout on checkout","trace_id":"tr-1","status":500}'
    ])
    assert events[0].source_type == "json"
    assert events[0].service == "payment-service"
    assert events[0].status_code == 500
    assert events[0].trace_id == "tr-1"


def test_parser_handles_nginx_log_line() -> None:
    parser = ParserService()
    events = parser.parse([
        '10.0.0.5 - - [05/Apr/2026:10:10:10 +0000] "GET /checkout HTTP/1.1" 503 612 "-" "curl/8.0" trace_id=req-1 service=api-gateway env=prod'
    ])
    assert events[0].source_type == "nginx"
    assert events[0].status_code == 503
    assert events[0].method == "GET"
    assert events[0].path == "/checkout"
    assert events[0].service == "api-gateway"
